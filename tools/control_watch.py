#!/usr/bin/env python3
"""
day_trader_pro/tools/control_watch.py — v1.1
v1.1  2026-12-24  dtp r620 / BLIND.3 (REC-20261223-9) — ROUTER-WATCH NO LONGER FAILS ON A BLIND EPISODE ITS BOX HAS
      LEFT. 12-23 it failed 94 times from 12:58 to 16:04 ET on 11 BOT IS BLIND alerts the router took and never closed,
      though every box ticked again after its 12:53 restart (alert_router v0.5.6 now closes them itself). undelivered()
      no longer counts a BLD or SEE the router took when the same box has since sent a SEE (it sees again) or an UP (a
      fresh bot process) - such an alert is over, not owed - which also covers spools written before v0.5.6 and a
      router not yet restarted onto it. Every other alert the router took and did not deliver within UNDELIVERED_S
      still counts, and the watch's confirm / push / remind / recovered behaviour and its rc are unchanged.
v1.0  2026-12-03  dtp r596 / WATCH.1 — CONTROL'S MUST-NOT-MISS CHECKS RUN ON SYSTEMD TIMERS, NOT IN ONE CLAUDE SESSION.
      The operator, 2026-12-01: "Then we need to harden your persistence as well"; "yours and dev-pro's approach should
      be similar, if not identical in principle"; on the outside heartbeat: "You convinced me", "No preference, go
      ahead" (REC-20261201-3, REC-20261201-4 item 2). Until now the 09:27 live-box check, the cash-alert watcher and
      the hourly stall check were session-only crons and background loops inside the interactive Claude session: a
      session restart, a sign-in expiry or control's session being down silently dropped them. Four plain steps, each
      a oneshot on its own timer (tools/dtp-*.timer, installed by tools/install_control_watch.sh), no Claude:
        live-check  (09:27 ET, trading days)  every box, read-only over ssh: EC2 running, optionsbot active, the mode
                    of today's start ("Service mode: LIVE|PAPER", else the "OptionsBot [MODE] STARTED" marker) against
                    the mode the box last ran before today (its own bot.log / bot.log.1; the conductor's extract of the
                    previous session when the box log has none), HEAD = OTV5 main (docs-only behind is a note),
                    the trades table's column count against the fleet's widest, Tracebacks in bot.log since today's
                    start and in the optionsbot journal since then; and control's alert router alive. Writes today's
                    modes to var/control_watch/live-<day>.json (the heartbeat's LIVE list). A problem -> ONE critical
                    push (morning_check.deliver: the router when alive, else Telegram direct); none -> one OK line in
                    var/control_watch/live-check-<day>.log and the journal, nothing sent.
        router-watch (every 2 min, 09:25 ET to 5 min after the close, trading days)  the thin watchdog that
                    replaces the session's inbox follower: since r592 the router escalates and investigates criticals
                    itself, so this only asks whether THE ROUTER is alive and processing - health.json fresh
                    (ROUTER_STALE_S) and healthy, and no alert it took via=control (spool "in") left without a "done"
                    for UNDELIVERED_S (7 min; the longest hold is the 240 s wake/close digest - 11-22..12-03 max 241 s).
                    A problem seen on two runs in a row -> one critical push, ALWAYS straight to Telegram (a stalling
                    router must not carry its own alarm), one reminder after REMIND_S, one "recovered" line when it
                    clears (through the router).
        stall       (hourly at :43)  a holder of /tmp/claude-heavy.lock or /tmp/claude-fleet.lock (read from
                    /proc/locks) older than its limit and holding on two checks in a row; a dtp-* unit in the failed
                    state (once per failure); a planned.tsv row of today past its end by PLANNED_GRACE_MIN that is not
                    marked DONE / CANCELLED / MOVED / SKIPPED. Anything new -> one info push; nothing -> a log line.
        heartbeat   (every 5 min, 09:30 ET to the close, trading days; half days end 13:00)  the OUTSIDE watchdog's
                    ping: ONE HTTPS GET (HEARTBEAT_TIMEOUT_S 5 s) to the Healthchecks.io URL in SSM SecureString
                    /otv/control/healthcheck_ping_url (us-east-2, the tools/claude_auth.sh pattern), sent ONLY when the
                    router's health.json is fresh and healthy AND every LIVE box (live-<day>.json; else every box the
                    router follows) took an ack line within HEARTBEAT_ACK_S 300 s (health.json "acked", alert_router
                    v0.5.1; a router started before r596 has none, so its "followed" list stands in, said once a day).
                    No box or broker call. A missing parameter or AccessDenied -> skipped, ONE log line a day.
      🔑 THE URL IS A SECRET. Held in a local variable for the one request, never printed, logged, written or put in
      argv; the aws CLI's stderr is read only to classify the failure (AccessDenied / ParameterNotFound / other) and
      is never repeated; an exception is logged by its type name only. Every log line passes scrub() (URLs and
      key=value secrets out). A gate never fetches the real parameter: under a test runner with no CONTROL_WATCH_AWS
      no fetch is made.
      Failure isolation: each step is its own unit and process; a step that raises logs one line and exits 2 without
      touching the others; nothing here writes to a box, the broker or the router's state (posts go through the
      router's outbox like every other sender).
Run:  python3 tools/control_watch.py live-check|router-watch|stall|heartbeat [--day YYYY-MM-DD] [--no-post]
"""
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, time as dtime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ettime  # noqa: E402

__version__ = "1.0"

STATE_DIR = os.environ.get("DTP_CONTROL_WATCH_DIR", os.path.join(ROOT, "var", "control_watch"))
PLANNED_TSV = os.environ.get("DTP_PLANNED_TSV", os.path.expanduser("~/reviews/schedule/planned.tsv"))
ROUTER_STALE_S = 60.0
UNDELIVERED_S = 420.0
REMIND_S = 1800.0
WATCH_LEAD_MIN = 5            # router-watch runs from 5 min before the open to 5 min after the close
HEARTBEAT_ACK_S = 300.0
HEARTBEAT_TIMEOUT_S = 5.0
SSM_TIMEOUT_S = 10
SSM_PARAM = "/otv/control/healthcheck_ping_url"
SSM_REGION = "us-east-2"
LOCK_LIMITS = (("/tmp/claude-heavy.lock", 4 * 3600.0), ("/tmp/claude-fleet.lock", 90 * 60.0))
PLANNED_GRACE_MIN = 30
PLANNED_CLOSED_RE = re.compile(r"\b(DONE|CANCELL?ED|MOVED|SKIPPED|DROPPED|POSTPONED|SUPERSEDED)\b", re.IGNORECASE)
OPEN_T = dtime(9, 30)


# ── shared ───────────────────────────────────────────────────────────────────────────────────────────────────────────
_SCRUB = [(re.compile(r"https?://\S+"), "<url>"),
          (re.compile(r"(?i)\b([A-Z0-9_]*(TOKEN|SECRET|PASSWORD|ACCOUNT_NUMBER|KEY)[A-Z0-9_]*)\s*[=:]\s*\S+"), r"\1=<redacted>")]


def scrub(text):
    s = str(text)
    for rx, rep in _SCRUB:
        s = rx.sub(rep, s)
    return s


def now_et():
    return ettime.now_et()


def _state_path(name):
    return os.path.join(STATE_DIR, name)


def log(job, day, text, echo=True):
    line = "%s %s" % (datetime.now(ettime.ET).strftime("%H:%M:%S"), scrub(text))
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(_state_path("%s-%s.log" % (job, day)), "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        pass
    if echo:
        print(line, flush=True)


def load_state(name, default=None):
    try:
        with open(_state_path(name), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {} if default is None else default


def save_state(name, obj):
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        tmp = _state_path("." + name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, indent=1, sort_keys=True)
        os.replace(tmp, _state_path(name))
    except OSError:
        pass


def session(d, trading_fn=None, half_fn=None):
    """-> (open, close) aware ET datetimes for date d, or None when d is not a trading day. Half day closes 13:00."""
    import market_calendar
    trading_fn = trading_fn or market_calendar.is_trading_day
    half_fn = half_fn or market_calendar.is_half_day
    if not trading_fn(d):
        return None
    close = dtime(13, 0) if half_fn(d) else dtime(16, 0)
    return (datetime.combine(d, OPEN_T, ettime.ET), datetime.combine(d, close, ettime.ET))


def push(kind, text, deliver_fn=None, direct=False):
    """One line to the operator: control's router when alive, Telegram direct when not (morning_check.deliver).
    direct=True always goes straight to Telegram (a router that is stalling must not carry its own alarm)."""
    if deliver_fn is None:
        import morning_check
        if direct:
            return morning_check.deliver(kind, scrub(text)[:900], alive_fn=lambda: False)
        deliver_fn = morning_check.deliver
    if direct:
        return deliver_fn(kind, scrub(text)[:900], direct=True)
    return deliver_fn(kind, scrub(text)[:900])


def read_health(router_dir=None):
    import alert_router
    try:
        with open(os.path.join(router_dir or alert_router.STATE_DIR, "health.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def router_ok(health, now_ts, max_age=ROUTER_STALE_S):
    """-> (ok, why)."""
    if not health:
        return False, "no health.json"
    age = now_ts - float(health.get("ts") or 0)
    if age > max_age:
        return False, "health.json %.0f s old" % age
    if not health.get("healthy"):
        return False, "router reports itself unhealthy (failing sends or a stalled loop)"
    return True, "fresh %.0f s, healthy" % age


# ── live-check (09:27) ──────────────────────────────────────────────────────────────────────────────────────────────
# Runs on each box: read-only, prints one tagged JSON line, never an environment block or a credential.
BOX_LIVE = r'''
import json, os, re, sqlite3, subprocess
H = os.path.expanduser("~/options-trader")
def sh(c):
    try:
        return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=25).stdout.strip()
    except Exception as e:
        return "ERR %s" % type(e).__name__
o = {"bot": sh("systemctl is-active optionsbot"), "head": sh("git -C %s rev-parse HEAD" % H)}
rx = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\S* .*?(?:: Service mode: (LIVE|PAPER)\b|OptionsBot \[(LIVE|PAPER)\] STARTED)")
svc_before, mark_before, svc_today, mark_today = [], [], [], []
tb, start_line = 0, None
for name in ("bot.log.1", "bot.log"):
    p = os.path.join(H, name)
    if not os.path.exists(p):
        continue
    with open(p, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            m = rx.match(ln)
            if not m:
                if start_line is not None and "Traceback" in ln:
                    tb += 1                      # counted after today's latest start only
                continue
            ts, svc, mark = m.group(1), m.group(2), m.group(3)
            today = ts >= CUT
            if svc:
                (svc_today if today else svc_before).append((ts, svc))
            else:
                (mark_today if today else mark_before).append((ts, mark))
            if today:
                start_line, tb = ts, 0
today = svc_today or mark_today
before = svc_before or mark_before
o["mode"] = today[-1][1] if today else None
o["mode_ts"] = today[-1][0] if today else None
o["starts_today"] = len(today)
o["expected"] = before[-1][1] if before else None
o["tb_log"] = tb
if o["mode_ts"]:
    j = sh("journalctl -u optionsbot --since '%s' --no-pager -o cat 2>/dev/null" % o["mode_ts"])
    o["tb_journal"] = sum(1 for l in j.splitlines() if "Traceback" in l)
else:
    o["tb_journal"] = 0
try:
    c = sqlite3.connect("file:%s?mode=ro" % os.path.join(H, "trades.db"), uri=True, timeout=5)
    o["cols"] = len(c.execute("PRAGMA table_info(trades)").fetchall())
    c.close()
except Exception as e:
    o["cols"] = None
    o["cols_err"] = type(e).__name__
print("LIVE_STATUS " + json.dumps(o))
'''


def _cut_utc(day):
    """Today 00:00 ET as the boxes' UTC log stamp."""
    d = datetime.strptime(day, "%Y-%m-%d").date()
    t = datetime.combine(d, dtime(0, 0), ettime.ET).astimezone(ettime.UTC)
    return t.strftime("%Y-%m-%d %H:%M:%S")


def _prev_session_modes(day, trading_fn=None, botlogs=None):
    """The conductor's extract of the previous session: {SYM: the last mode line of that day}."""
    try:
        import market_calendar
        import review_kit
        trading_fn = trading_fn or market_calendar.is_trading_day
        d = datetime.strptime(day, "%Y-%m-%d").date()
        for _ in range(10):
            d -= timedelta(days=1)
            if trading_fn(d):
                break
        m = review_kit.box_modes(d.isoformat(), botlogs)
        tl = getattr(m, "timeline", {}) or {}
        return {s: (tl[s][-1][1] if tl.get(s) else v) for s, v in dict(m).items()}
    except Exception:                                                       # noqa: BLE001
        return {}


def live_check(day, fleet_fn=None, map_fn=None, main_head=None, behind_fn=None, alive_fn=None, prev_modes=None):
    """-> (problems, notes, modes {SYM: mode}, ok_line)."""
    import morning_check
    script = "CUT = %r\n" % _cut_utc(day) + BOX_LIVE
    recs, res = morning_check.fan_out(morning_check._ship(script), fleet_fn, map_fn)
    if main_head is None:
        _rc, main_head = morning_check.git("rev-parse", "HEAD")
    behind_fn = behind_fn or morning_check.docs_only_behind
    if prev_modes is None:
        prev_modes = _prev_session_modes(day)
    problems, notes, modes, cols = [], [], {}, {}
    for sym, st in recs:
        if st != "running":
            problems.append("%s: EC2 %s" % (sym, st))
            continue
        rc, out, err = res.get(sym, (255, "", "no answer"))
        w = morning_check._tagged(out, "LIVE_STATUS")
        if w is None:
            problems.append("%s: no answer (rc %s)" % (sym, rc))
            continue
        bad = []
        if w.get("bot") != "active":
            bad.append("optionsbot %s" % w.get("bot"))
        mode, exp = w.get("mode"), w.get("expected") or prev_modes.get(sym)
        if mode:
            modes[sym] = mode
        if not mode:
            bad.append("no start line today (no Service mode / STARTED since 00:00 ET)")
        elif exp and mode != exp:
            bad.append("started %s, but it last ran %s - confirm (expected if you flipped it)" % (mode, exp))
        elif not exp:
            notes.append("%s: no earlier mode line to compare (started %s)" % (sym, mode))
        head = w.get("head") or ""
        if main_head and head != main_head:
            if head and behind_fn(head, main_head):
                notes.append("%s: HEAD %s behind main by docs only" % (sym, head[:7]))
            else:
                bad.append("HEAD %s != main %s" % (head[:7] or "?", main_head[:7]))
        if w.get("cols") is None:
            bad.append("trades table unreadable (%s)" % w.get("cols_err", "?"))
        else:
            cols[sym] = int(w["cols"])
        tb = int(w.get("tb_log") or 0) + int(w.get("tb_journal") or 0)
        if tb:
            bad.append("%d Traceback(s) since today's start (bot.log %s, journal %s)"
                       % (tb, w.get("tb_log"), w.get("tb_journal")))
        if bad:
            problems.append("%s: %s" % (sym, "; ".join(bad)))
    if cols:
        widest = max(cols.values())
        for sym, n in sorted(cols.items()):
            if n < widest:
                problems.append("%s: trades table has %d columns, the fleet's widest %d" % (sym, n, widest))
    if alive_fn is None:
        import alert_router
        alive_fn = alert_router.router_alive
    if not alive_fn():
        problems.append("control: alert router not alive (health.json stale or unhealthy)")
    up = sum(1 for _s, st in recs if st == "running")
    live = sorted(s for s, m in modes.items() if m == "LIVE")
    paper = sorted(s for s, m in modes.items() if m == "PAPER")
    ok = ("LIVE CHECK 09:27 OK: %d/%d up; LIVE %s; PAPER %s; HEAD %s; trades cols %s; router alive"
          % (up, len(recs), " ".join(live) or "-", " ".join(paper) or "-", (main_head or "?")[:7],
             (max(cols.values()) if cols else "?")))
    return problems, notes, modes, ok


def cmd_live_check(day, no_post=False, trading_fn=None, deliver_fn=None, **inject):
    d = datetime.strptime(day, "%Y-%m-%d").date()
    if session(d, trading_fn, inject.pop("half_fn", None)) is None:
        log("live-check", day, "LIVE CHECK: %s is not a trading day - nothing checked" % day)
        return 0
    problems, notes, modes, ok = live_check(day, **inject)
    save_state("live-%s.json" % day, {"ts": round(time.time(), 3), "modes": modes,
                                      "live": sorted(s for s, m in modes.items() if m == "LIVE")})
    for n in notes:
        log("live-check", day, "note " + n)
    if problems:
        text = "🔴 LIVE CHECK 09:27: %d problem(s): %s" % (len(problems), " | ".join(problems))
        log("live-check", day, text)
        if not no_post:
            push("critical", text, deliver_fn)
        return 1
    log("live-check", day, ok)
    return 0


# ── router-watch ────────────────────────────────────────────────────────────────────────────────────────────────────
BLIND_CODES = ("BLD", "SEE")       # v1.1: an episode's alerts, over once the box sends a later SEE or UP
OVERTAKE_CODES = ("SEE", "UP")


def undelivered(router_dir, day, now_ts, max_age=UNDELIVERED_S):
    """Alerts the router took (spool "in", via=control) with no "done" for longer than max_age -> [(box, code, at)].
    v1.1: a BLD / SEE whose box has since sent a SEE or an UP is over, not owed, and is not counted."""
    p = os.path.join(router_dir, "spool-%s.jsonl" % day)
    ins, done, back = {}, set(), {}
    try:
        with open(p, encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if r.get("t") == "in":
                    rec = r.get("rec") or {}
                    if rec.get("code") in OVERTAKE_CODES:               # v1.1: the box's latest SEE / UP
                        back[r.get("box")] = max(back.get(r.get("box"), 0.0), float(r.get("at") or 0))
                    if rec.get("via", "control") == "direct":
                        continue
                    ins.setdefault("%s|%s" % (r.get("box"), rec.get("id")),
                                   (r.get("box"), rec.get("code"), float(r.get("at") or 0)))
                elif r.get("t") == "done":
                    done.update(r.get("ids") or [])
    except OSError:
        return []
    return sorted((v for k, v in ins.items() if k not in done and now_ts - v[2] > max_age
                   and not (v[1] in BLIND_CODES and back.get(v[0], 0.0) > v[2])), key=lambda v: v[2])


def router_problems(router_dir, day, now_ts):
    h = read_health(router_dir)
    ok, why = router_ok(h, now_ts)
    out = [] if ok else ["alert router: " + why]
    late = undelivered(router_dir, day, now_ts)
    if late:
        b, c, at = late[0]
        out.append("alert router: %d alert(s) taken but not delivered for over %d min (oldest %s %s at %s ET)"
                   % (len(late), UNDELIVERED_S // 60, b, c, datetime.fromtimestamp(at, ettime.ET).strftime("%H:%M:%S")))
    return out


def cmd_router_watch(day, now=None, no_post=False, trading_fn=None, half_fn=None, deliver_fn=None, router_dir=None):
    import alert_router
    router_dir = router_dir or alert_router.STATE_DIR
    now = now or now_et()
    d = datetime.strptime(day, "%Y-%m-%d").date()
    sess = session(d, trading_fn, half_fn)
    if sess is None:
        return 0
    lead = timedelta(minutes=WATCH_LEAD_MIN)
    if not (sess[0] - lead <= now <= sess[1] + lead):
        return 0
    now_ts = now.timestamp()
    st = load_state("router-watch.json")
    if st.get("day") != day:
        st = {"day": day, "bad_runs": 0, "pushed_at": 0, "reminded": False}
        log("router-watch", day, "router watch: first run of the day")
    probs = router_problems(router_dir, day, now_ts)
    if probs:
        st["bad_runs"] = int(st.get("bad_runs", 0)) + 1
        text = "🔴 CONTROL ROUTER STALLED: " + " | ".join(probs) + \
            " - boxes page direct after 45 s without control's ack; control is checking"
        if st["bad_runs"] == 1:
            log("router-watch", day, "problem (1st run, confirming next run): " + " | ".join(probs))
        elif not st.get("pushed_at"):
            log("router-watch", day, text)
            if not no_post:
                push("critical", text, deliver_fn, direct=True)
            st["pushed_at"] = now_ts
        elif not st.get("reminded") and now_ts - float(st["pushed_at"]) >= REMIND_S:
            log("router-watch", day, "STILL " + text)
            if not no_post:
                push("critical", "STILL " + text, deliver_fn, direct=True)
            st["reminded"] = True
    else:
        if st.get("pushed_at"):
            msg = "✅ control's alert router is processing again (health fresh, nothing undelivered)"
            log("router-watch", day, msg)
            if not no_post:
                push("info", msg, deliver_fn)
        elif st.get("bad_runs"):
            log("router-watch", day, "cleared on the confirming run - nothing sent")
        st.update(bad_runs=0, pushed_at=0, reminded=False)
    save_state("router-watch.json", st)
    return 1 if probs else 0


# ── stall (hourly) ──────────────────────────────────────────────────────────────────────────────────────────────────
def lock_holders(path, proc_locks="/proc/locks"):
    """-> [pid] holding a flock on path (matched by device + inode in /proc/locks)."""
    try:
        s = os.stat(path)
    except OSError:
        return []
    want = (os.major(s.st_dev), os.minor(s.st_dev), s.st_ino)
    out = []
    try:
        with open(proc_locks, encoding="utf-8") as fh:
            for ln in fh:
                f = ln.split()
                if len(f) < 6 or "->" in f[1]:
                    continue
                try:
                    maj, mnr, ino = f[5].split(":")
                    key = (int(maj, 16), int(mnr, 16), int(ino))
                except ValueError:
                    continue
                if key == want:
                    out.append(int(f[4]))
    except OSError:
        pass
    return sorted(set(out))


def proc_age(pid, now_ts=None):
    """Seconds since pid started (from /proc/uptime, as ps etimes does; btime drifts on a VM), or None."""
    try:
        with open("/proc/%d/stat" % pid) as fh:
            start_ticks = int(fh.read().rsplit(")", 1)[1].split()[19])
        with open("/proc/uptime") as fh:
            up = float(fh.read().split()[0])
        return up - start_ticks / os.sysconf("SC_CLK_TCK")
    except Exception:                                                       # noqa: BLE001
        return None


def proc_cmd(pid):
    try:
        with open("/proc/%d/cmdline" % pid, "rb") as fh:
            return scrub(" ".join(x.decode("utf-8", "replace") for x in fh.read().split(b"\0") if x))[:90]
    except OSError:
        return "?"


def failed_units(run=None):
    """-> {unit: state-change stamp} for dtp-* units in the failed state."""
    run = run or (lambda a: subprocess.run(a, capture_output=True, text=True, timeout=20).stdout)
    out = {}
    try:
        for ln in run(["systemctl", "list-units", "dtp-*", "--state=failed", "--plain", "--no-legend",
                       "--no-pager"]).splitlines():
            u = ln.split()[0] if ln.split() else ""
            if u.startswith("dtp-"):
                out[u] = run(["systemctl", "show", "-p", "StateChangeTimestamp", "--value", u]).strip()
    except Exception:                                                       # noqa: BLE001
        pass
    return out


def planned_overruns(day, now, path=None, grace_min=PLANNED_GRACE_MIN):
    """planned.tsv rows dated `day` whose end (HH:MM ET) passed more than grace_min ago and that are not closed."""
    out = []
    try:
        with open(path or PLANNED_TSV, encoding="utf-8", errors="replace") as fh:
            rows = [l.rstrip("\n") for l in fh if l.strip() and not l.startswith("#")]
    except OSError:
        return out
    for row in rows:
        f = row.split("\t")
        if len(f) < 4 or f[0].strip() != day:
            continue
        end = f[2].strip().lstrip("~")
        if not re.match(r"^\d{1,2}:\d\d$", end):
            continue
        hh, mm = (int(x) for x in end.split(":"))
        end_dt = datetime.combine(datetime.strptime(day, "%Y-%m-%d").date(), dtime(min(hh, 23), mm), ettime.ET)
        if now - end_dt <= timedelta(minutes=grace_min) or PLANNED_CLOSED_RE.search(f[3]):
            continue
        out.append(("%s-%s" % (f[1].strip(), end), f[3].strip()[:80]))
    return out


def cmd_stall(day, now=None, no_post=False, deliver_fn=None, locks=LOCK_LIMITS, proc_locks="/proc/locks",
              units_fn=None, planned=None):
    now = now or now_et()
    now_ts = now.timestamp()
    st = load_state("stall.json", {"holders": {}, "units": {}, "planned": []})
    new, holders, prev = [], {}, (st.get("holders") or {})
    for path, limit in locks:
        for pid in lock_holders(path, proc_locks):
            age = proc_age(pid, now_ts)
            key = "%s|%d" % (path, pid)
            holders[key] = prev.get(key, "seen")
            # flagged only when the same pid held it at the previous check too (a long WAIT for the lock is not a hold)
            if key in prev and age is not None and age > limit and prev[key] != "pushed":
                new.append("%s held %.1f h by pid %d (%s), limit %.1f h"
                           % (os.path.basename(path), age / 3600, pid, proc_cmd(pid), limit / 3600))
                holders[key] = "pushed"
    units = (units_fn or failed_units)()
    seen_units = st.get("units") or {}
    for u, stamp in sorted(units.items()):
        if seen_units.get(u) != stamp:
            new.append("%s failed (%s)" % (u, stamp or "?"))
    seen_planned = set(st.get("planned") or [])
    for key, text in planned_overruns(day, now, planned):
        k = "%s %s %s" % (day, key, text[:40])
        if k not in seen_planned:
            new.append("planned %s past its end, not marked DONE: %s" % (key, text))
            seen_planned.add(k)
    save_state("stall.json", {"holders": holders, "units": units, "planned": sorted(seen_planned)[-200:]})
    if new:
        text = "⏱ CONTROL STALL CHECK: " + " | ".join(new)
        log("stall", day, text)
        if not no_post:
            push("info", text, deliver_fn)
        return 1
    log("stall", day, "stall check OK: %d lock holder(s) within limits, no failed dtp unit, no planned overrun"
        % len(holders))
    return 0


# ── heartbeat (every 5 min in RTH) ──────────────────────────────────────────────────────────────────────────────────
def fetch_ping_url(aws=None, run=None):
    """-> (url, None) or (None, why). why: AccessDenied | ParameterNotFound | not-fetched-in-test | error. The aws
    CLI's stderr is only classified, never returned or logged; the value never leaves this function but as `url`."""
    aws = aws or os.environ.get("CONTROL_WATCH_AWS")
    if not aws:
        import notify
        if notify._in_test():
            return None, "not-fetched-in-test"
        aws = "aws"
    run = run or subprocess.run
    try:
        p = run([aws, "ssm", "get-parameter", "--region", SSM_REGION, "--name", SSM_PARAM, "--with-decryption",
                 "--query", "Parameter.Value", "--output", "text"], capture_output=True, text=True,
                timeout=SSM_TIMEOUT_S, stdin=subprocess.DEVNULL)
    except Exception as e:                                                  # noqa: BLE001
        return None, "error (%s)" % type(e).__name__
    err = p.stderr or ""
    if p.returncode != 0:
        if "AccessDenied" in err:
            return None, "AccessDenied"
        if "ParameterNotFound" in err:
            return None, "ParameterNotFound"
        return None, "error (aws rc %d)" % p.returncode
    url = "".join((p.stdout or "").split())
    if not url.startswith("https://") or url == "None":
        return None, "error (the stored value is not an https URL)"
    return url, None


def http_get(url, timeout=HEARTBEAT_TIMEOUT_S):
    """-> HTTP status (int) or the exception's type name. Never raises; never logs the URL."""
    import urllib.request
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "otv-control-heartbeat/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:                 # noqa: S310 - https only
            return int(getattr(r, "status", 0) or r.getcode())
    except Exception as e:                                                  # noqa: BLE001
        code = getattr(e, "code", None)
        return int(code) if isinstance(code, int) else type(e).__name__


def heartbeat_gate(health, live, now_ts, ack_s=HEARTBEAT_ACK_S):
    """-> (ok, why, used_followed). live: the LIVE boxes of today (None = unknown -> every box the router follows)."""
    ok, why = router_ok(health, now_ts)
    if not ok:
        return False, "router: " + why, False
    followed = set(health.get("followed") or [])
    acked = health.get("acked")
    if acked is None:
        need = sorted(live) if live is not None else sorted(followed)
        miss = [b for b in need if b not in followed]
        return (not miss), ("not followed: " + " ".join(miss) if miss else "ok (followed)"), True
    need = sorted(live) if live is not None else sorted(followed | set(acked))
    miss = [b for b in need if now_ts - float(acked.get(b) or 0) > ack_s]
    return (not miss), ("no ack within %d s: %s" % (ack_s, " ".join(miss)) if miss else "ok"), False


def cmd_heartbeat(day, now=None, trading_fn=None, half_fn=None, router_dir=None, fetch_fn=None, get_fn=None):
    now = now or now_et()
    d = datetime.strptime(day, "%Y-%m-%d").date()
    sess = session(d, trading_fn, half_fn)
    if sess is None or not (sess[0] <= now <= sess[1]):
        return 0
    now_ts = now.timestamp()
    st = load_state("heartbeat.json")
    if st.get("day") != day:
        st = {"day": day}
    live_state = load_state("live-%s.json" % day, {})
    live = live_state.get("live") if isinstance(live_state.get("live"), list) else None
    ok, why, used_followed = heartbeat_gate(read_health(router_dir), live, now_ts)
    if used_followed and not st.get("followed_said"):
        log("heartbeat", day, "heartbeat: health.json has no per-box acks (router before r596) - using its followed list")
        st["followed_said"] = True
    if not ok:
        if st.get("last_skip") != why:
            log("heartbeat", day, "heartbeat: NOT sent - " + why)
        st["last_skip"] = why
        save_state("heartbeat.json", st)
        return 0
    url, fail = (fetch_fn or fetch_ping_url)()
    if url is None:
        if not st.get("url_said"):
            log("heartbeat", day, "heartbeat: ping URL unavailable (%s) - pings skipped quietly today" % fail)
            st["url_said"] = fail
        save_state("heartbeat.json", st)
        return 0
    code = (get_fn or http_get)(url)
    url = None
    st.pop("last_skip", None)
    if code == 200:
        if not st.get("sent"):
            log("heartbeat", day, "heartbeat: first ping of the day sent (HTTP 200)")
        st["sent"] = int(st.get("sent", 0)) + 1
    else:
        log("heartbeat", day, "heartbeat: ping failed (%s) - not retried" % code)
    save_state("heartbeat.json", st)
    return 0


# ── main ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in ("live-check", "router-watch", "stall", "heartbeat"):
        print(__doc__.strip().splitlines()[-1])
        return 2
    step = argv[0]
    day = argv[argv.index("--day") + 1] if "--day" in argv else ettime.today_et()
    no_post = "--no-post" in argv
    try:
        if step == "live-check":
            return cmd_live_check(day, no_post=no_post)
        if step == "router-watch":
            return cmd_router_watch(day, no_post=no_post)
        if step == "stall":
            return cmd_stall(day, no_post=no_post)
        return cmd_heartbeat(day)
    except Exception as exc:                                                # noqa: BLE001
        log(step, day, "%s: the step itself failed: %s" % (step, type(exc).__name__))
        if step == "live-check" and not no_post:
            try:
                push("critical", "🔴 LIVE CHECK 09:27 COULD NOT RUN (%s) - check the boxes by hand" % type(exc).__name__)
            except Exception:                                               # noqa: BLE001
                pass
        return 2


if __name__ == "__main__":
    sys.exit(main())
