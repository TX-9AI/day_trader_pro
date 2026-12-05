#!/usr/bin/env python3
"""
day_trader_pro/tests/check_control_watch.py  v1.2
v1.2  2026-12-05  dtp r603 / FOLLOW.1 — W10 reads pager v0.2.1 OR LATER (r603 is v0.3.0; ack_ok unchanged).
v1.1  2026-12-03  dtp r597 / ROUTE.4 — W10 reads alert_router v0.5.1 OR LATER (r597 is v0.5.2; "acked" unchanged).
v1.0  2026-12-03  dtp r596 / WATCH.1 — tools/control_watch.py (live-check, router-watch, stall, heartbeat), its units
      and installer, and the per-box ack stamps (pager v0.2.1 / alert_router v0.5.1) the heartbeat reads.
No box, no Telegram, no SSM, no network: the fleet, ssh, router dir, /proc/locks, systemctl, aws and the GET are
fakes, except W4, which runs the REAL box script through python3 on a throwaway HOME.
  W1   the units: each timer's OnCalendar (09:27 / every 2 min 09-16 / hourly :43 / every 5 min 09-16 / 18:41 / 18:49,
       America/New_York), each service runs the tool as ubuntu, the fwd services reach the user manager (heavy), the
       installer installs and enables all six and parses; systemd-analyze verify when available
  W2   the calendar: a holiday and a weekend skip every step (no fan-out, no fetch); a half day ends the router watch at
       13:05 and the heartbeat at 13:00; before 09:30 the heartbeat sends nothing
  W3   live-check: all well -> rc 0, one OK line, nothing pushed, live-<day>.json names the LIVE boxes; a mode that
       differs from the box's last run, no start today, a short trades table, a Traceback, a HEAD mismatch, a stopped
       box, no answer and a dead router are each named in ONE critical push; docs-only behind is a note
  W4   the real box script on a throwaway HOME: today's mode, the earlier mode (bot.log.1), Tracebacks only after
       today's latest start, the trades column count, read-only (the db is unchanged)
  W5   router-watch: a stale health.json pushes on the 2nd run in a row (not the 1st), once, one reminder after 30 min,
       one "processing again" on recovery; the stall pushes go straight to Telegram (never through the router); an alert taken and not delivered for 7 min is a problem; a "direct" alert
       never is; outside the window nothing runs
  W6   the heartbeat gate: fresh + every LIVE box acked within 300 s -> one GET; stale / unhealthy / a LIVE box not
       acked -> no GET (one log line per reason); no "acked" in health -> the followed list stands in (said once);
       no live list -> every followed box; AccessDenied / ParameterNotFound -> no GET and ONE log line for the day
  W7   no secret anywhere: the real fetch_ping_url through a stub aws (value and stderr carry a sentinel) and the real
       http_get on an exception that names the URL - the sentinel is in no log, state file, stdout or stderr; a gate
       with no CONTROL_WATCH_AWS never fetches; scrub() strips URLs and KEY=value
  W8   failure isolation: a step that raises -> rc 2, one log line (a live-check one pushes "COULD NOT RUN"); a broken
       health.json is a router problem, not a crash; a failing GET is logged and never retried
  W9   stall: a lock holder over its limit pushes on the 2nd sighting only, once; a failed dtp unit once per failure;
       a planned.tsv row of today past its end (+30 min) and not DONE once; closed rows and other days never
  W10  pager.write_ack stamps ack_ok[box] on a good write only; Router.write_health carries "acked"
"""
import io
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import contextlib
from datetime import datetime, date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
for p in (ROOT, TOOLS):
    if p not in sys.path:
        sys.path.insert(0, p)

WORK = tempfile.mkdtemp(prefix="check_control_watch.")
os.environ["DTP_CONTROL_WATCH_DIR"] = os.path.join(WORK, "state")
os.environ.pop("CONTROL_WATCH_AWS", None)
import control_watch as cw  # noqa: E402
import ettime  # noqa: E402

ET = ettime.ET
FAILS = []
N = [0]


def check(cid, ok, msg=""):
    N[0] += 1
    print("%s %s %s" % ("PASS" if ok else "FAIL", cid, msg))
    if not ok:
        FAILS.append(cid)


def at(day, hm):
    h, m = (int(x) for x in hm.split(":"))
    return datetime(*(int(x) for x in day.split("-")), h, m, tzinfo=ET)


def reset_state():
    shutil.rmtree(cw.STATE_DIR, ignore_errors=True)
    os.makedirs(cw.STATE_DIR, exist_ok=True)


def logs_text():
    out = ""
    for root, _d, files in os.walk(cw.STATE_DIR):
        for f in files:
            with open(os.path.join(root, f), encoding="utf-8", errors="replace") as fh:
                out += fh.read()
    return out


TRADING = lambda d: d.weekday() < 5 and d not in (date(2026, 12, 25), date(2026, 11, 26))  # noqa: E731
HALF = lambda d: d in (date(2026, 11, 27), date(2026, 12, 24))  # noqa: E731
DAY = "2026-12-03"


class Pushes(list):
    def __call__(self, kind, text, direct=False):
        self.append((kind, text))
        self.direct = getattr(self, "direct", []) + [direct]
        return "router"


# ── W1 units ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def unit(name):
    with open(os.path.join(TOOLS, name), encoding="utf-8") as fh:
        return fh.read()


want = {"dtp-live-check": ["Mon..Fri *-*-* 09:27:00 America/New_York"],
        "dtp-router-watch": ["Mon..Fri *-*-* 09..16:00/2:00 America/New_York"],
        "dtp-stall-check": ["*-*-* *:43:00 America/New_York"],
        "dtp-heartbeat": ["Mon..Fri *-*-* 09..16:00/5:00 America/New_York"],
        "dtp-fwd-score-1": ["Mon..Fri *-*-* 18:41:00 America/New_York"],
        "dtp-fwd-score-2": ["Mon..Fri *-*-* 18:49:00 America/New_York"]}
ok1, bad1 = True, []
for u, cals in want.items():
    t, s = unit(u + ".timer"), unit(u + ".service")
    got = [l.split("=", 1)[1] for l in t.splitlines() if l.startswith("OnCalendar=")]
    if got != cals:
        ok1 = False; bad1.append("%s %s" % (u, got))
    if "User=ubuntu" not in s or "Type=oneshot" not in s or "WantedBy=timers.target" not in t:
        ok1 = False; bad1.append(u + " shape")
    tool = "forward_scoring.py --part " + u[-1] if u.startswith("dtp-fwd") else "control_watch.py " + \
        {"dtp-live-check": "live-check", "dtp-router-watch": "router-watch", "dtp-stall-check": "stall",
         "dtp-heartbeat": "heartbeat"}[u]
    if "/home/ubuntu/day_trader_pro/tools/" + tool not in s:
        ok1 = False; bad1.append(u + " exec")
    if u.startswith("dtp-fwd") and "XDG_RUNTIME_DIR=/run/user/1000" not in s:
        ok1 = False; bad1.append(u + " no user manager")
    if u == "dtp-heartbeat" and "EnvironmentFile" in s:
        ok1 = False; bad1.append("heartbeat loads .env")
inst = unit("install_control_watch.sh")
ok1 = ok1 and all(u in inst for u in want) and "enable --now" in inst
ok1 = ok1 and subprocess.run(["bash", "-n", os.path.join(TOOLS, "install_control_watch.sh")]).returncode == 0
if shutil.which("systemd-analyze"):
    for u, cals in want.items():
        for c in cals:
            r = subprocess.run(["systemd-analyze", "calendar", c], capture_output=True, text=True)
            if r.returncode != 0:
                ok1 = False; bad1.append("calendar " + c)
check("W1", ok1, "six timers, services, installer %s" % (bad1 or "ok"))


# ── fakes for live-check ─────────────────────────────────────────────────────────────────────────────────────────────
MAIN = "a" * 40


def box(mode="LIVE", expected="LIVE", head=MAIN, cols=108, tb=0, bot="active"):
    return {"bot": bot, "head": head, "mode": mode, "mode_ts": "2026-12-03 14:15:30" if mode else None,
            "starts_today": 1 if mode else 0, "expected": expected, "tb_log": tb, "tb_journal": 0, "cols": cols}


def run_live(boxes, states=None, alive=True, behind=lambda a, b: False, day=DAY):
    recs = [(s, "10.0.0.%d" % i, (states or {}).get(s, "running")) for i, s in enumerate(sorted(boxes))]
    res = {s: (0, "noise\nLIVE_STATUS " + json.dumps(b), "") for s, b in boxes.items() if b is not None}
    seen = {}

    def map_fn(running, cmd, timeout=90):
        seen["cmd"] = cmd
        return res
    pushes = Pushes()
    reset_state()
    rc = cw.cmd_live_check(day, trading_fn=TRADING, half_fn=HALF, deliver_fn=pushes, fleet_fn=lambda: recs,
                           map_fn=map_fn, main_head=MAIN, behind_fn=behind, alive_fn=lambda: alive, prev_modes={})
    return rc, pushes, seen


good = {"QQQ": box(), "CVX": box(), "GOOGL": box("PAPER", "PAPER")}
rc, pushes, seen = run_live(good)
st = cw.load_state("live-%s.json" % DAY)
check("W3a", rc == 0 and not pushes and st.get("live") == ["CVX", "QQQ"] and "LIVE CHECK 09:27 OK" in logs_text()
      and "LIVE CVX QQQ" in logs_text() and "CUT = '2026-12-03 05:00:00'" not in str(seen.get("cmd")),
      "all well -> OK line, no push, live list %s" % st.get("live"))
bad = {"QQQ": box("PAPER", "LIVE"), "CVX": box(None, "LIVE"), "GOOGL": box("PAPER", "PAPER", cols=100),
       "UNH": box(tb=2), "NFLX": box(head="b" * 40), "TSLA": box(), "AMZN": None}
rc, pushes, _ = run_live(bad, states={"TSLA": "stopped"}, alive=False)
txt = pushes[0][1] if pushes else ""
need = ["QQQ: started PAPER, but it last ran LIVE", "CVX: no start line today", "GOOGL: trades table has 100 columns",
        "UNH: 2 Traceback", "NFLX: HEAD bbbbbbb != main", "TSLA: EC2 stopped", "AMZN: no answer",
        "alert router not alive"]
check("W3b", rc == 1 and len(pushes) == 1 and pushes[0][0] == "critical" and all(n in txt for n in need),
      "every problem in ONE critical push (%s)" % [n for n in need if n not in txt])
rc, pushes, _ = run_live({"QQQ": box(head="c" * 40)}, behind=lambda a, b: True)
check("W3c", rc == 0 and not pushes and "behind main by docs only" in logs_text(), "docs-only behind is a note")

# ── W4 the real box script ──────────────────────────────────────────────────────────────────────────────────────────
home = os.path.join(WORK, "home")
ot = os.path.join(home, "options-trader")
os.makedirs(ot)
with open(os.path.join(ot, "bot.log.1"), "w") as fh:
    fh.write("2026-12-02 14:15:30,101 [INFO ] main: Service mode: LIVE (account)\nTraceback (most recent call last):\n")
with open(os.path.join(ot, "bot.log"), "w") as fh:
    fh.write("2026-12-02 21:00:00 [INFO ] x: other\n"
             "2026-12-03 14:15:30 [INFO ] main: Service mode: PAPER\n"
             "Traceback (most recent call last):\n  File x\n"
             "2026-12-03 14:16:30 [INFO ] main: Service mode: LIVE\n"
             "2026-12-03 14:17:00 [ERROR] y: boom\nTraceback (most recent call last):\n")
db = os.path.join(ot, "trades.db")
c = sqlite3.connect(db)
c.execute("create table trades (a, b, c)")
c.commit()
c.close()
before = open(db, "rb").read()
script = "CUT = %r\n" % cw._cut_utc(DAY) + cw.BOX_LIVE
p = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=120,
                   env=dict(os.environ, HOME=home))
import morning_check  # noqa: E402
w = morning_check._tagged(p.stdout, "LIVE_STATUS") or {}
check("W4", w.get("mode") == "LIVE" and w.get("expected") == "LIVE" and w.get("starts_today") == 2 and
      w.get("tb_log") == 1 and w.get("cols") == 3 and open(db, "rb").read() == before and
      cw._cut_utc(DAY) == "2026-12-03 05:00:00",
      "real box script: %s" % {k: w.get(k) for k in ("mode", "expected", "starts_today", "tb_log", "cols")})

# ── W2 calendar ─────────────────────────────────────────────────────────────────────────────────────────────────────
calls = []


def boom(*a, **k):
    calls.append(a)
    raise AssertionError("must not run")


reset_state()
r1 = cw.cmd_live_check("2026-12-25", trading_fn=TRADING, half_fn=HALF, deliver_fn=boom, fleet_fn=boom, map_fn=boom,
                       main_head=MAIN, alive_fn=boom, prev_modes={})
r2 = cw.cmd_heartbeat("2026-12-25", now=at("2026-12-25", "11:00"), trading_fn=TRADING, half_fn=HALF,
                      fetch_fn=boom, get_fn=boom)
r3 = cw.cmd_heartbeat("2026-12-05", now=at("2026-12-05", "11:00"), trading_fn=TRADING, half_fn=HALF,
                      fetch_fn=boom, get_fn=boom)
r4 = cw.cmd_router_watch("2026-12-25", now=at("2026-12-25", "11:00"), trading_fn=TRADING, half_fn=HALF,
                         deliver_fn=boom, router_dir=os.path.join(WORK, "nodir"))
rdir = os.path.join(WORK, "router")
os.makedirs(rdir, exist_ok=True)


def health(ts, healthy=True, followed=("QQQ", "CVX", "GOOGL"), acked=None):
    h = {"ts": ts, "healthy": healthy, "followed": list(followed), "queue": 0}
    if acked is not None:
        h["acked"] = acked
    with open(os.path.join(rdir, "health.json"), "w") as fh:
        json.dump(h, fh)


health(0)                                                     # stale: would be a problem if the watch ran
r5 = cw.cmd_router_watch("2026-11-27", now=at("2026-11-27", "13:06"), trading_fn=TRADING, half_fn=HALF,
                         deliver_fn=boom, router_dir=rdir)
r6 = cw.cmd_heartbeat("2026-11-27", now=at("2026-11-27", "13:05"), trading_fn=TRADING, half_fn=HALF,
                      fetch_fn=boom, get_fn=boom, router_dir=rdir)
r7 = cw.cmd_heartbeat(DAY, now=at(DAY, "09:25"), trading_fn=TRADING, half_fn=HALF, fetch_fn=boom, get_fn=boom,
                      router_dir=rdir)
r8 = cw.cmd_router_watch("2026-11-27", now=at("2026-11-27", "13:04"), trading_fn=TRADING, half_fn=HALF,
                         deliver_fn=Pushes(), router_dir=rdir)
check("W2", not calls and [r1, r2, r3, r4, r5, r6, r7] == [0] * 7 and r8 == 1,
      "holiday / weekend / half-day close / pre-open: nothing runs (calls %d); half day 13:04 still watched" % len(calls))

# ── W5 router-watch ─────────────────────────────────────────────────────────────────────────────────────────────────
reset_state()
pw = Pushes()
t0 = at(DAY, "10:00")
health(t0.timestamp() - 300)
a = cw.cmd_router_watch(DAY, now=t0, trading_fn=TRADING, half_fn=HALF, deliver_fn=pw, router_dir=rdir)
n1 = len(pw)
b = cw.cmd_router_watch(DAY, now=at(DAY, "10:02"), trading_fn=TRADING, half_fn=HALF, deliver_fn=pw, router_dir=rdir)
n2 = len(pw)
cw.cmd_router_watch(DAY, now=at(DAY, "10:04"), trading_fn=TRADING, half_fn=HALF, deliver_fn=pw, router_dir=rdir)
n3 = len(pw)
cw.cmd_router_watch(DAY, now=at(DAY, "10:33"), trading_fn=TRADING, half_fn=HALF, deliver_fn=pw, router_dir=rdir)
cw.cmd_router_watch(DAY, now=at(DAY, "10:35"), trading_fn=TRADING, half_fn=HALF, deliver_fn=pw, router_dir=rdir)
n4 = len(pw)
health(at(DAY, "10:37").timestamp())
cw.cmd_router_watch(DAY, now=at(DAY, "10:37"), trading_fn=TRADING, half_fn=HALF, deliver_fn=pw, router_dir=rdir)
ok5a = (a, b, n1, n2, n3, n4) == (1, 1, 0, 1, 1, 2) and len(pw) == 3 and pw[1][0] == "critical" \
    and "STILL" in pw[1][1] and pw[2][0] == "info" and "processing again" in pw[2][1] \
    and pw.direct == [True, True, False]
check("W5a", ok5a, "stale: 2nd run pushes once, one reminder, one recovery (%s)" % [k for k, _ in pw])
reset_state()
now = at(DAY, "11:00")
health(now.timestamp())
with open(os.path.join(rdir, "spool-%s.jsonl" % DAY), "w") as fh:
    for row in ({"t": "in", "box": "CVX", "rec": {"id": "1", "code": "MSG", "via": "control"}, "at": now.timestamp() - 600},
                {"t": "in", "box": "QQQ", "rec": {"id": "2", "code": "UP", "via": "direct"}, "at": now.timestamp() - 900},
                {"t": "in", "box": "QQQ", "rec": {"id": "3", "code": "EXT", "via": "control"}, "at": now.timestamp() - 900},
                {"t": "done", "ids": ["QQQ|3"], "at": now.timestamp() - 880},
                {"t": "in", "box": "SOFI", "rec": {"id": "4", "code": "ENT", "via": "control"}, "at": now.timestamp() - 60}):
        fh.write(json.dumps(row) + "\n")
late = cw.undelivered(rdir, DAY, now.timestamp())
probs = cw.router_problems(rdir, DAY, now.timestamp())
check("W5b", [x[0] for x in late] == ["CVX"] and len(probs) == 1 and "1 alert(s) taken but not delivered" in probs[0],
      "undelivered via=control only: %s" % late)
os.remove(os.path.join(rdir, "spool-%s.jsonl" % DAY))
import morning_check as _mc  # noqa: E402
_seen = []
_orig = _mc.deliver
_mc.deliver = lambda kind, text, post_fn=None, alive_fn=None, send_fn=None: _seen.append(
    (kind, alive_fn() if alive_fn else "default")) or "x"
try:
    cw.push("critical", "stall", direct=True)
    cw.push("info", "ok")
finally:
    _mc.deliver = _orig
check("W5c", _seen == [("critical", False), ("info", "default")], "a stall push skips the router (direct): %s" % _seen)

# ── W6 heartbeat gate ───────────────────────────────────────────────────────────────────────────────────────────────
now = at(DAY, "10:00").timestamp()
fresh = {"ts": now - 5, "healthy": True, "followed": ["QQQ", "CVX", "GOOGL"],
         "acked": {"QQQ": now - 20, "CVX": now - 100, "GOOGL": now - 900}}
g = [cw.heartbeat_gate(fresh, ["QQQ", "CVX"], now)[0],
     cw.heartbeat_gate(fresh, ["QQQ", "GOOGL"], now)[0],
     cw.heartbeat_gate(dict(fresh, ts=now - 120), ["QQQ"], now)[0],
     cw.heartbeat_gate(dict(fresh, healthy=False), ["QQQ"], now)[0],
     cw.heartbeat_gate(fresh, None, now)[0],
     cw.heartbeat_gate(None, [], now)[0]]
nf = {k: v for k, v in fresh.items() if k != "acked"}
g2 = [cw.heartbeat_gate(nf, ["QQQ"], now), cw.heartbeat_gate(nf, ["SOFI"], now)[0]]
check("W6a", g == [True, False, False, False, False, False] and g2[0][0] and g2[0][2] and not g2[1],
      "gate: %s / followed fallback %s" % (g, g2))
reset_state()
gets = []
health(now - 3, acked={"QQQ": now - 10, "CVX": now - 10})
cw.save_state("live-%s.json" % DAY, {"live": ["QQQ", "CVX"]})
fetch_ok = lambda: ("https://hc-ping.example/SENTINEL-UUID", None)  # noqa: E731
rcs = [cw.cmd_heartbeat(DAY, now=at(DAY, "10:00"), trading_fn=TRADING, half_fn=HALF, router_dir=rdir,
                        fetch_fn=fetch_ok, get_fn=lambda u: gets.append(u) or 200) for _ in range(2)]
sent_ok = len(gets) == 2 and logs_text().count("first ping of the day sent") == 1
health(now - 3, acked={"QQQ": now - 10, "CVX": now - 400})
cw.cmd_heartbeat(DAY, now=at(DAY, "10:00"), trading_fn=TRADING, half_fn=HALF, router_dir=rdir, fetch_fn=fetch_ok,
                 get_fn=lambda u: gets.append(u) or 200)
cw.cmd_heartbeat(DAY, now=at(DAY, "10:00"), trading_fn=TRADING, half_fn=HALF, router_dir=rdir, fetch_fn=fetch_ok,
                 get_fn=lambda u: gets.append(u) or 200)
skip_ok = len(gets) == 2 and logs_text().count("NOT sent - no ack within 300 s: CVX") == 1
check("W6b", sent_ok and skip_ok and rcs == [0, 0], "ping when gated in; CVX not acked -> no ping, one line")
reset_state()
health(now - 3, followed=("QQQ",), acked={"QQQ": now - 10})
for why in ("AccessDenied", "ParameterNotFound"):
    reset_state()
    for _ in range(3):
        cw.cmd_heartbeat(DAY, now=at(DAY, "10:00"), trading_fn=TRADING, half_fn=HALF, router_dir=rdir,
                         fetch_fn=lambda w=why: (None, w), get_fn=lambda u: gets.append(u) or 200)
    check("W6c" if why == "AccessDenied" else "W6d",
          len(gets) == 2 and logs_text().count("ping URL unavailable (%s)" % why) == 1,
          "%s: no GET, one log line for the day" % why)
reset_state()
health(now - 3)
gets2 = []
cw.cmd_heartbeat(DAY, now=at(DAY, "10:00"), trading_fn=TRADING, half_fn=HALF, router_dir=rdir, fetch_fn=fetch_ok,
                 get_fn=lambda u: gets2.append(u) or 200)
cw.cmd_heartbeat(DAY, now=at(DAY, "10:00"), trading_fn=TRADING, half_fn=HALF, router_dir=rdir, fetch_fn=fetch_ok,
                 get_fn=lambda u: gets2.append(u) or 200)
check("W6e", len(gets2) == 2 and logs_text().count("no per-box acks") == 1,
      "no acked map + no live list -> every followed box; said once")

# ── W7 secrets ──────────────────────────────────────────────────────────────────────────────────────────────────────
SENT = "S3CR3T-PING-7f1c"
stub = os.path.join(WORK, "aws_stub")
with open(stub, "w") as fh:
    fh.write("#!/bin/bash\ncase \"$AWS_STUB_MODE\" in\n"
             "  ok) echo 'https://hc-ping.com/%s' ;;\n"
             "  wrapped) printf 'https://hc-ping.com/%s\\n  -tail\\n' ;;\n"
             "  denied) echo 'An error occurred (AccessDeniedException) ... arn:aws:iam::1:role/x %s' >&2; exit 254 ;;\n"
             "  missing) echo 'ParameterNotFound %s' >&2; exit 254 ;;\n"
             "  junk) echo 'None' ;;\n"
             "esac\n" % (SENT, SENT, SENT, SENT))
os.chmod(stub, 0o755)
res7 = {}
for mode in ("ok", "wrapped", "denied", "missing", "junk"):
    os.environ["AWS_STUB_MODE"] = mode
    res7[mode] = cw.fetch_ping_url(aws=stub)
os.environ.pop("AWS_STUB_MODE", None)
ok7 = res7["ok"] == ("https://hc-ping.com/" + SENT, None) and res7["wrapped"][0] == "https://hc-ping.com/%s-tail" % SENT \
    and res7["denied"] == (None, "AccessDenied") and res7["missing"] == (None, "ParameterNotFound") \
    and res7["junk"][0] is None and SENT not in str(res7["junk"])
reset_state()
health(now - 3, followed=("QQQ",), acked={"QQQ": now - 10})
buf_o, buf_e = io.StringIO(), io.StringIO()
os.environ["CONTROL_WATCH_AWS"] = stub
os.environ["AWS_STUB_MODE"] = "ok"


class Boom(Exception):
    pass


def opener_fail(url):
    raise Boom("cannot reach " + url)


import urllib.request  # noqa: E402
real_urlopen = urllib.request.urlopen
urllib.request.urlopen = lambda *a, **k: opener_fail(a[0].full_url)
try:
    with contextlib.redirect_stdout(buf_o), contextlib.redirect_stderr(buf_e):
        cw.cmd_heartbeat(DAY, now=at(DAY, "10:00"), trading_fn=TRADING, half_fn=HALF, router_dir=rdir)
        os.environ["AWS_STUB_MODE"] = "denied"
        health(at("2026-12-04", "10:00").timestamp() - 3, followed=("QQQ",), acked={"QQQ": at("2026-12-04", "10:00").timestamp()})
        cw.cmd_heartbeat("2026-12-04", now=at("2026-12-04", "10:00"), trading_fn=TRADING, half_fn=HALF,
                         router_dir=rdir)
finally:
    urllib.request.urlopen = real_urlopen
    os.environ.pop("CONTROL_WATCH_AWS", None)
    os.environ.pop("AWS_STUB_MODE", None)
everything = logs_text() + buf_o.getvalue() + buf_e.getvalue()
i7 = everything.find(SENT)
if i7 >= 0:
    print("sentinel at:", repr(everything[max(0, i7 - 120):i7 + 40]))
ok7b = SENT not in everything and "ping failed (Boom)" in everything and "hc-ping" not in everything \
    and "unavailable (AccessDenied)" in everything
ok7c = cw.fetch_ping_url() == (None, "not-fetched-in-test")
ok7d = cw.scrub("GET https://hc-ping.com/abc failed TOKEN=xyz") == "GET <url> failed TOKEN=<redacted>"
check("W7", ok7 and ok7b and ok7c and ok7d, "fetch classify %s; no sentinel in logs/stdout/stderr %s; gate no-fetch %s; scrub %s"
      % (ok7, ok7b, ok7c, ok7d))

# ── W8 failure isolation ────────────────────────────────────────────────────────────────────────────────────────────
reset_state()
pushed8 = []
orig_push = cw.push
cw.push = lambda kind, text, deliver_fn=None: pushed8.append((kind, text))
orig_lc, orig_hb = cw.cmd_live_check, cw.cmd_heartbeat
cw.cmd_live_check = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x"))
cw.cmd_heartbeat = lambda *a, **k: (_ for _ in ()).throw(ValueError("y"))
try:
    with contextlib.redirect_stdout(io.StringIO()):
        ra = cw.main(["live-check", "--day", DAY])
        rb = cw.main(["heartbeat", "--day", DAY])
finally:
    cw.cmd_live_check, cw.cmd_heartbeat, cw.push = orig_lc, orig_hb, orig_push
with open(os.path.join(rdir, "health.json"), "w") as fh:
    fh.write("{not json")
pb = cw.router_problems(rdir, DAY, now)
check("W8", ra == 2 and rb == 2 and len(pushed8) == 1 and "COULD NOT RUN" in pushed8[0][1]
      and "live-check: the step itself failed: RuntimeError" in logs_text() and pb == ["alert router: no health.json"]
      and cw.http_get("https://127.0.0.1:1/x", timeout=1) in ("URLError", "ConnectionRefusedError", "TimeoutError", "OSError"),
      "raising steps -> rc 2 + one line; live-check pushes COULD NOT RUN; broken health is a problem")

# ── W9 stall ────────────────────────────────────────────────────────────────────────────────────────────────────────
reset_state()
lockf = os.path.join(WORK, "fake.lock")
open(lockf, "w").close()
s = os.stat(lockf)
pl = os.path.join(WORK, "proc_locks")
with open(pl, "w") as fh:
    fh.write("1: FLOCK  ADVISORY  WRITE %d %02x:%02x:%d 0 EOF\n" % (os.getpid(), os.major(s.st_dev), os.minor(s.st_dev), s.st_ino))
    fh.write("2: POSIX  ADVISORY  WRITE 1 00:1d:999999 0 EOF\n")
ptsv = os.path.join(WORK, "planned.tsv")
with open(ptsv, "w") as fh:
    fh.write("# header\n%s\t10:00\t11:00\tbuild: something\tcontrol\n" % DAY)
    fh.write("%s\t10:00\t11:00\tland x — DONE 10:40\tcontrol\n" % DAY)
    fh.write("%s\t10:00\t13:20\tlater thing\tcontrol\n" % DAY)
    fh.write("2026-12-02\t10:00\t11:00\tyesterday\tcontrol\n")
units = {"dtp-daily-recap.service": "Thu 2026-12-03 17:30:00 EST"}
p9 = Pushes()
kw = dict(no_post=False, deliver_fn=p9, locks=((lockf, 0.0),), proc_locks=pl, units_fn=lambda: dict(units), planned=ptsv)
r9 = [cw.cmd_stall(DAY, now=at(DAY, "13:43"), **kw) for _ in range(3)]
holders = cw.lock_holders(lockf, pl)
t9 = " ".join(t for _k, t in p9)
check("W9", holders == [os.getpid()] and r9 == [1, 1, 0] and len(p9) == 2 and "fake.lock held" in p9[1][1]
      and "dtp-daily-recap.service failed" in p9[0][1] and "planned 10:00-11:00 past its end" in p9[0][1]
      and "land x" not in t9 and "later thing" not in t9 and "yesterday" not in t9,
      "lock on 2nd sighting, failed unit + planned overrun once each (%s)" % [t[:60] for _k, t in p9])

# ── W10 ack stamps ──────────────────────────────────────────────────────────────────────────────────────────────────
import pager  # noqa: E402
import alert_router  # noqa: E402


class Child:
    def __init__(self, fail=False):
        self.fail = fail
        self.stdin = self

    def write(self, s):
        if self.fail:
            raise BrokenPipeError()

    def flush(self):
        pass


pg = pager.Pager(out=io.StringIO(), ack=True)
pg.write_ack("QQQ", Child())
pg.write_ack("CVX", Child(fail=True))
sd = os.path.join(WORK, "rstate")
os.makedirs(sd)
r = alert_router.Router(lambda t: ("ok", None, "x"), state_dir=sd, spool=False)
r.write_health(followed=["QQQ", "CVX"], acked=dict(pg.ack_ok))
h10 = json.load(open(os.path.join(sd, "health.json")))
r.write_health(followed=["QQQ"])
h10b = json.load(open(os.path.join(sd, "health.json")))
check("W10", list(pg.ack_ok) == ["QQQ"] and abs(h10["acked"]["QQQ"] - time.time()) < 5 and "CVX" not in h10["acked"]
      and "acked" not in h10b and tuple(int(x) for x in pager.__version__.split(".")) >= (0, 2, 1)
      and tuple(int(x) for x in alert_router.__version__.split(".")) >= (0, 5, 1),
      "ack_ok on good writes only; health.json acked %s" % h10.get("acked"))

shutil.rmtree(WORK, ignore_errors=True)
if FAILS:
    print("FAILED: %s" % " ".join(FAILS))
    sys.exit(1)
print("ALL PASS (%d)" % N[0])
