#!/usr/bin/env python3
"""
day_trader_pro/tools/control_watch.py — v1.3
v1.3  2026-12-29  dtp r638 / WATCH.2 (REC-20261228-5) — THE HOURLY STALL CHECK NAMES EVERY dtp UNIT THAT IS STILL
      FAILED, AND NEVER SAYS "no failed dtp unit" WHEN IT DID NOT SEE NONE. 12-25 the daily recap's holiday run failed
      at 22:00 UTC (the set -u SKIP-branch bug r630 fixed); the 17:43 ET check pushed it once, then every hourly line
      until its next good run (12-28 22:05 UTC) read "stall check OK: ... no failed dtp unit", because a unit already
      pushed was dropped from the line, and CONTROL's hourly health read believed it. A read error was also silent: a
      systemctl that failed left an empty list, which printed the same "no failed dtp unit". Now failed_units() reads
      BOTH managers (system, and the ubuntu user manager with XDG_RUNTIME_DIR defaulted to /run/user/<uid>; a user unit
      is named "<unit> (user)") and returns (units, unread): a manager whose systemctl fails or raises is named in
      unread, never read as none. cmd_stall: the push stays once per failure (a new unit or a new failure stamp), but
      EVERY run's line names each failed dtp unit with its stamp - a run with nothing new logs "stall check: nothing
      new, STILL FAILED: <unit> failed (<stamp>, pushed before) ..." - and an unread manager is named on the line
      ("failed dtp units NOT READ: <manager> (<why>)"); "no failed dtp unit" is written only when both managers were
      read and none is failed. rc is unchanged (1 only when something new was pushed). No unit, timer or knob change.
v1.2  2026-12-27  dtp r628 / CRED.1 — A FLEET CREDENTIAL THE BROKER REFUSES PAGES IN MINUTES, NOT NEVER. 2026-12-23 the
      broker reset the OAuth app's client secret: from 11:10 ET every box's bot logged POST /oauth/token 400 invalid_grant
      until the 12:53 rotation, and nothing paged for 1 h 45 min (the paper boxes log only; OTV5 ALRT.3 pages one LIVE
      box from its 10-minute reconcile). The router-watch timer (every 2 min, already firing 09:00-16:58 ET on weekdays)
      now runs a second step after the router check, in its own try (a failing or slow cred step cannot hold the router
      alarm, which is decided and saved first): cred-watch, from the 09:15 wake to the close (13:00 on half days).
      One read-only ssh fan-out (morning_check.fan_out over fleet.get_fleet + ssh_util.ssh_map, CRED_SSH_TIMEOUT_S 30 s)
      ships a stdlib script built from verify_creds_remote.botlog_token_state (r627 VER.2, its own source and regexes,
      not a copy) that prints per box only the bot's unit state and the token record of the CURRENT bot start: mode,
      start stamp, exchange count, latest status + stamp, last 200 stamp, refused count. A box is REFUSED when its bot
      is active and its latest oauth/token status since its last "Service mode" line is 400 or 401; OK on 200; anything
      else (no exchange yet, 5xx, no start line, no answer) is unproven; a stopped bot or EC2 is not counted.
        open   2+ running boxes (paper included) refused on one check, or one LIVE box refused on 2 checks in a row ->
               ONE critical page "FLEET CREDENTIAL REFUSED" (or "LIVE BOX CREDENTIAL REFUSED") naming each refused box
               with its code and ET stamp, the counts, and the likely fix (devtools menu 65 rotate the client secret
               and grant, then 63 to verify). No reminder: one page per episode.
        hold   while open, an unproven box keeps the refused mark it had (a box mid-restart has no exchange yet and is
               not evidence the credential works); a box only clears on its own 200.
        close  fewer than 2 boxes refused and no LIVE box refused -> one "FLEET CREDENTIAL OK AGAIN" line (the router,
               info) with the episode's span and peak, naming any single paper box still refused. An episode still
               open at the close gets one "watch over for the day" line at the first run after it, and is not carried.
      Only symbols, status codes, ET stamps and counts are printed, logged, saved or sent: never a log line, a
      credential or an account number. Each run logs one counts line to cred-watch-<day>.log. No new unit, timer or
      knob: it works at the land. Run alone: control_watch.py cred-watch [--day D] [--no-post].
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
                    state, system or user manager (pushed once per failure, named on every run's line while it stays
                    failed, v1.3); a planned.tsv row of today past its end by PLANNED_GRACE_MIN that is not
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
Run:  python3 tools/control_watch.py live-check|router-watch|cred-watch|stall|heartbeat [--day YYYY-MM-DD] [--no-post]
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

__version__ = "1.3"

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


# ── cred-watch (v1.2 CRED.1: rides the router-watch timer, 09:15 ET to the close) ───────────────────────────────────
CRED_FROM = dtime(9, 15)            # the scheduled fleet wake
CRED_FLEET_MIN = 2                  # running boxes refused on one check -> the fleet page
CRED_LIVE_RUNS = 2                  # checks in a row one LIVE box must be refused -> the live page
CRED_SSH_TIMEOUT_S = 30             # the fan-out budget inside the router-watch unit's 60 s
REFUSED_CODES = (400, 401)
CRED_FIX = ("likely fix: devtools menu 65 (Rotate fleet tokens/secrets - rotate the client secret and grant), "
            "then 63 to verify")
CRED_KEYS = ("state", "mode", "started", "n", "last_status", "last_at", "last_ok_at", "refused")
# Runs on each box after verify_creds_remote.botlog_token_state's own source: read-only, one tagged JSON line of
# stamps, codes and counts. Never a log line, an environment block or a credential.
BOX_CRED = r'''
H = os.path.expanduser("~/options-trader")
try:
    bot = subprocess.run(["systemctl", "is-active", "optionsbot"], capture_output=True, text=True,
                         timeout=10).stdout.strip()
except Exception as e:
    bot = "ERR %s" % type(e).__name__
b = botlog_token_state([os.path.join(H, "bot.log.1"), os.path.join(H, "bot.log")])
print("CRED_STATUS " + json.dumps({"bot": bot, "tok": {k: b.get(k) for k in KEYS}}))
'''


def cred_script():
    """The box script: r627's botlog_token_state (its source and its two regexes) + BOX_CRED."""
    import inspect
    import verify_creds_remote as V
    return ("import json, os, subprocess\nimport re as _re\n_START = _re.compile(%r)\n_TOKEN = _re.compile(%r)\n"
            "KEYS = %r\n" % (V._START.pattern, V._TOKEN.pattern, CRED_KEYS)
            + inspect.getsource(V.botlog_token_state) + BOX_CRED)


def _et_stamp(stamp):
    import verify_creds_remote as V
    return V._et(stamp)


def cred_read(fleet_fn=None, map_fn=None, timeout=CRED_SSH_TIMEOUT_S):
    """-> [{sym, cls, mode, code, at}] for every box in the fleet; cls refused | ok | unproven | down."""
    import morning_check
    recs, res = morning_check.fan_out(morning_check._ship(cred_script()), fleet_fn, map_fn, timeout=timeout)
    rows = []
    for sym, st in recs:
        r = {"sym": sym, "cls": "down", "mode": None, "code": None, "at": None}
        if st == "running":
            rc, out, _err = res.get(sym, (255, "", "no answer"))
            w = morning_check._tagged(out, "CRED_STATUS")
            tok = (w or {}).get("tok") if isinstance(w, dict) else None
            if not isinstance(tok, dict):
                r["cls"] = "unproven"
            elif w.get("bot") != "active":
                r["cls"] = "down"
            else:
                code = tok.get("last_status")
                r.update(mode=tok.get("mode"), code=code, at=tok.get("last_at"))
                if tok.get("state") != "started":
                    r["cls"] = "unproven"
                elif code in REFUSED_CODES:
                    r["cls"] = "refused"
                elif code == 200:
                    r["cls"] = "ok"
                else:
                    r["cls"] = "unproven"
        rows.append(r)
    return rows


def _cred_list(rows, syms, modes):
    out = []
    for r in rows:
        if r["sym"] in syms:
            m = r.get("mode") or modes.get(r["sym"]) or "?"
            if r["cls"] == "refused":
                out.append("%s[%s] %s at %s" % (r["sym"], m, r["code"], _et_stamp(r["at"])))
            else:
                out.append("%s[%s] still refused (now unproven)" % (r["sym"], m))
    return ", ".join(out)


def cred_evaluate(st, rows, now):
    """Pure: (state, rows, now) -> (state, [(kind, text)] to push, log line). One page per episode; a close line."""
    hm = now.strftime("%H:%M")
    running = [r for r in rows if r["cls"] != "down"]
    modes = dict(st.get("modes") or {})
    for r in rows:
        if r.get("mode"):
            modes[r["sym"]] = r["mode"]
    refused = {r["sym"] for r in rows if r["cls"] == "refused"}
    unproven = {r["sym"] for r in rows if r["cls"] == "unproven"}
    n_ok = sum(1 for r in rows if r["cls"] == "ok")
    live_now = {s for s in refused if modes.get(s) == "LIVE"}
    live_prev = set(st.get("live_prev") or [])
    counts = "%d running: %d at 200, %d refused, %d unproven" % (len(running), n_ok, len(refused), len(unproven))
    out = []
    if not st.get("open"):
        live_hit = sorted(live_now & live_prev)
        if len(refused) >= CRED_FLEET_MIN or live_hit:
            if len(refused) >= CRED_FLEET_MIN:
                head = "🔴 FLEET CREDENTIAL REFUSED: %d of %d running boxes' latest oauth/token is 400/401" % (
                    len(refused), len(running))
            else:
                head = ("🔴 LIVE BOX CREDENTIAL REFUSED: %s refused at oauth/token on %d checks in a row"
                        % (" ".join(live_hit), CRED_LIVE_RUNS))
            text = "%s - %s (%s, %s ET). The broker is refusing the bots' TastyTrade credential (client secret or " \
                   "refresh grant); %s." % (head, _cred_list(rows, refused, modes), counts, hm, CRED_FIX)
            out.append(("critical", text))
            st.update(open=True, opened=hm, peak=len(refused), eff=sorted(refused))
            line = "cred: PAGED - " + counts
        else:
            st["eff"] = sorted(refused)
            line = "cred: " + counts + ((" (watching: %s)" % _cred_list(rows, refused, modes)) if refused else "")
    else:
        eff = refused | (unproven & set(st.get("eff") or []))
        live_eff = {s for s in eff if modes.get(s) == "LIVE"}
        st["peak"] = max(int(st.get("peak") or 0), len(eff))
        if len(eff) < CRED_FLEET_MIN and not live_eff:
            left = (" Still refused: %s (one paper box - check it with menu 63)." % _cred_list(rows, eff, modes)) \
                if eff else ""
            text = ("✅ FLEET CREDENTIAL OK AGAIN: %s (%s ET); the episode ran %s-%s ET, peak %d box(es) refused."
                    "%s" % (counts, hm, st.get("opened"), hm, st["peak"], left))
            out.append(("info", text))
            st.update(open=False, opened=None, peak=0)
            line = "cred: CLOSED - " + counts
        else:
            line = "cred: episode open since %s ET, %d held refused - %s" % (st.get("opened"), len(eff), counts)
        st["eff"] = sorted(eff)
    st["live_prev"] = sorted(live_now)
    st["modes"] = modes
    return st, out, line


def cmd_cred_watch(day, now=None, no_post=False, trading_fn=None, half_fn=None, deliver_fn=None,
                   fleet_fn=None, map_fn=None):
    now = now or now_et()
    d = datetime.strptime(day, "%Y-%m-%d").date()
    sess = session(d, trading_fn, half_fn)
    if sess is None:
        return 0
    st = load_state("cred-watch.json")
    if st.get("day") != day:
        if st.get("open"):
            log("cred-watch", day, "cred: %s's episode was still open at its close - not carried" % st.get("day"))
        st = {"day": day, "open": False, "eff": [], "live_prev": [], "modes": {}}
    start = datetime.combine(d, CRED_FROM, ettime.ET)
    if now < start:
        return 0
    if now > sess[1]:
        if st.get("open"):
            text = ("⚠️ FLEET CREDENTIAL watch over for the day with the episode still open (since %s ET, "
                    "%d box(es) held refused at the last check); %s." % (st.get("opened"), len(st.get("eff") or []),
                                                                         CRED_FIX))
            log("cred-watch", day, text)
            if not no_post:
                push("info", text, deliver_fn)
            st.update(open=False, opened=None, peak=0)
            save_state("cred-watch.json", st)
        return 0
    rows = cred_read(fleet_fn, map_fn)
    st, pushes, line = cred_evaluate(st, rows, now)
    log("cred-watch", day, line)
    for kind, text in pushes:
        log("cred-watch", day, text)
        if not no_post:
            push(kind, text, deliver_fn)
    save_state("cred-watch.json", st)
    return 0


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


def _systemctl_run(argv):
    """stdout of one systemctl call; raises on a non-zero rc (a manager that cannot be read is never "none failed")."""
    env = dict(os.environ)
    if "--user" in argv and not env.get("XDG_RUNTIME_DIR"):
        env["XDG_RUNTIME_DIR"] = "/run/user/%d" % os.getuid()
    p = subprocess.run(argv, capture_output=True, text=True, timeout=20, env=env)
    if p.returncode != 0:
        last = ((p.stderr or "").strip().splitlines() or [""])[-1]
        raise RuntimeError("rc %d %s" % (p.returncode, scrub(last)[:80]))
    return p.stdout


FAILED_MANAGERS = (("system", []), ("user", ["--user"]))


def failed_units(run=None):
    """-> ({unit: state-change stamp}, [unread manager notes]) for dtp-* units in the failed state, in the system AND
    the user manager (a user unit is keyed "<unit> (user)"). A manager whose read fails is named in the second item,
    never taken as "none failed" (v1.3 WATCH.2)."""
    run = run or _systemctl_run
    out, unread = {}, []
    for name, flag in FAILED_MANAGERS:
        try:
            lines = run(["systemctl"] + flag + ["list-units", "dtp-*", "--all", "--state=failed", "--plain",
                                                "--no-legend", "--no-pager"]).splitlines()
        except Exception as exc:                                            # noqa: BLE001
            unread.append("%s manager (%s)" % (name, scrub(str(exc))[:80] or type(exc).__name__))
            continue
        for ln in lines:
            f = ln.split()
            u = f[0] if f and f[0] not in ("●", "*") else (f[1] if len(f) > 1 else "")
            if not u.startswith("dtp-"):
                continue
            try:
                stamp = run(["systemctl"] + flag + ["show", "-p", "StateChangeTimestamp", "--value", u]).strip()
            except Exception:                                               # noqa: BLE001
                stamp = ""
            out[u if not flag else "%s (user)" % u] = stamp
    return out, unread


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
    got = (units_fn or failed_units)()
    units, unread = (got if isinstance(got, tuple) else (got, []))
    units = dict(units or {})
    seen_units = st.get("units") or {}
    still = []
    for u, stamp in sorted(units.items()):
        if seen_units.get(u) != stamp:
            new.append("%s failed (%s)" % (u, stamp or "?"))
        else:
            still.append("%s failed (%s, pushed before)" % (u, stamp or "?"))
    tail = []
    if still:
        tail.append("STILL FAILED: " + ", ".join(still))
    if unread:
        tail.append("failed dtp units NOT READ: " + ", ".join(unread))
    seen_planned = set(st.get("planned") or [])
    for key, text in planned_overruns(day, now, planned):
        k = "%s %s %s" % (day, key, text[:40])
        if k not in seen_planned:
            new.append("planned %s past its end, not marked DONE: %s" % (key, text))
            seen_planned.add(k)
    save_state("stall.json", {"holders": holders, "units": units, "planned": sorted(seen_planned)[-200:]})
    if new:
        text = "⏱ CONTROL STALL CHECK: " + " | ".join(new + tail)
        log("stall", day, text)
        if not no_post:
            push("info", text, deliver_fn)
        return 1
    if tail:
        log("stall", day, "stall check: nothing new, %s | %d lock holder(s) within limits, no planned overrun"
            % (" | ".join(tail), len(holders)))
        return 0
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


def run_cred_watch(day, no_post=False):
    """v1.2 CRED.1: the cred step in its own try - a failure is one log line and rc 2, never the router's verdict."""
    try:
        return cmd_cred_watch(day, no_post=no_post)
    except Exception as exc:                                                # noqa: BLE001
        log("cred-watch", day, "cred-watch: the step itself failed: %s" % type(exc).__name__)
        return 2


# ── main ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in ("live-check", "router-watch", "cred-watch", "stall", "heartbeat"):
        print(__doc__.strip().splitlines()[-1])
        return 2
    step = argv[0]
    day = argv[argv.index("--day") + 1] if "--day" in argv else ettime.today_et()
    no_post = "--no-post" in argv
    try:
        if step == "live-check":
            return cmd_live_check(day, no_post=no_post)
        if step == "router-watch":
            try:
                rc = cmd_router_watch(day, no_post=no_post)
            except Exception as exc:                                        # noqa: BLE001
                log(step, day, "%s: the step itself failed: %s" % (step, type(exc).__name__))
                rc = 2
            return max(rc, run_cred_watch(day, no_post))       # v1.2 CRED.1: after the router's verdict is saved
        if step == "cred-watch":
            return run_cred_watch(day, no_post)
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
