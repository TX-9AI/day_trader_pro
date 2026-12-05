#!/usr/bin/env python3
"""
day_trader_pro/tests/check_forward_scoring.py  v1.0
v1.0  2026-12-03  dtp r596 / WATCH.1 — tools/forward_scoring.py, the nightly forward scorers on timers.
No scorer, no claude, no Telegram: the scorer runs, the claude wrapper's claude, leads.tsv and the summaries are fakes.
  F1   the commands are the session crons' word for word (8 in part 1, 3 in part 2; heavy wrappers on the two PARK
       scorers only, with a bounded lock wait); the lead map is 5,6,7,7,3,3,8,2,2,2 + L-27 / L-29 / L-30b
  F2   one at a time: two threads running scorers never overlap (the forward lock)
  F3   exit 2 is retried ONCE: part 1 waits until 19:30 ET, part 2 45 min after its start; a 0 is never re-run
  F4   leads.tsv: a scorer that scored with a changed status moves last_progress and takes the composed note; an
       unchanged status leaves the row alone; an invalid composed answer keeps the note (last_progress still moves);
       a note for a lead the night did not ask about is dropped;
       every other row is byte for byte the same
  F5   pushes: exit 3 -> ONE critical "SEALED FILE CHANGED"; another failure -> info; exit 2 after the retry pages only
       when the same scorer also had no inputs on the previous night; success -> nothing
  F6   a holiday, a weekend and a half day -> skipped, nothing run
  F7   compose_notes through the REAL tools/alert_investigate_claude.sh with an injected claude: read-only flags,
       no token fetched (auth=stored_login in its log), output validated and scrubbed
"""
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
for p in (ROOT, TOOLS):
    if p not in sys.path:
        sys.path.insert(0, p)
WORK = tempfile.mkdtemp(prefix="check_forward_scoring.")
os.environ["DTP_CONTROL_WATCH_DIR"] = os.path.join(WORK, "state")
os.environ["DTP_FORWARD_LOCK"] = os.path.join(WORK, "fwd.lock")
import forward_scoring as fs  # noqa: E402
import control_watch as cw  # noqa: E402
import ettime  # noqa: E402

ET = ettime.ET
FAILS, N = [], [0]


def check(cid, ok, msg=""):
    N[0] += 1
    print("%s %s %s" % ("PASS" if ok else "FAIL", cid, msg))
    if not ok:
        FAILS.append(cid)


# ── F1 ───────────────────────────────────────────────────────────────────────────────────────────────────────────────
S = "/home/ubuntu/reviews/studies/"
CRON1 = [
    "flock /tmp/claude-heavy.lock env HEAVY_MAX=2500M /home/ubuntu/bin/heavy /home/ubuntu/nq_study/venv/bin/python " + S + "PARK_EXHAUSTION_FOLLOWON_20261126/forward/forward_day.py DAY",
    "flock /tmp/claude-heavy.lock env PYTHONDONTWRITEBYTECODE=1 HEAVY_MAX=2500M /home/ubuntu/bin/heavy /home/ubuntu/nq_study/venv/bin/python " + S + "PARK_S2_20261126/forward/forward_day.py DAY",
    "/home/ubuntu/venvs/daily_brief/bin/python -I " + S + "RUNAWAY_EXIT_CAPTURE_20261126/forward/forward_day.py DAY",
    "/home/ubuntu/venvs/daily_brief/bin/python -I " + S + "RUNAWAY_EXITS_S2_20261126/forward/forward_day.py DAY",
    "/home/ubuntu/venvs/daily_brief/bin/python -I " + S + "SPX_RUNAWAY_EXITS_S2_20261126/forward/forward_day.py DAY",
    "/home/ubuntu/venvs/daily_brief/bin/python -I " + S + "SPX_RUNAWAY_EXITS_S3_20261126/forward/forward_day.py DAY",
    "/home/ubuntu/day_trader_pro/venv/bin/python3 -I " + S + "HOLD_OR_FOLD_20261126/forward/forward_day.py DAY",
    "/home/ubuntu/day_trader_pro/venv/bin/python3 " + S + "RUNAWAY_ENTRY_SKIP_20261126/forward/forward_day.py DAY",
]
CRON2 = ["/home/ubuntu/venvs/daily_brief/bin/python -I " + S + "%s/forward/forward_day.py DAY" % d
         for d in ("FWD_SELECTOR_L27_20261130", "FWD_VIXHOLD_L29_20261130", "FWD_SELECTOR_IB_L30b_20261130")]


def as_cron(argv):
    return " ".join(a for a in argv if a not in ("-w", str(fs.HEAVY_WAIT_S)))


got1 = [as_cron(a) for _l, a, _s, _ld in fs.PARTS["1"]]
got2 = [as_cron(a) for _l, a, _s, _ld in fs.PARTS["2"]]
lmap = {}
for i, (_l, _a, _s, leads) in enumerate(fs.PARTS["1"]):
    for ld in leads:
        lmap[ld] = i + 1
want_map = dict(zip("L-01 L-02 L-05 L-06 L-07 L-08 L-10 L-12 L-13 L-14".split(), [5, 6, 7, 7, 3, 3, 8, 2, 2, 2]))
heavy_ok = all(("-w" in a) == (i < 2) for i, (_l, a, _s, _ld) in enumerate(fs.PARTS["1"]))
check("F1", got1 == CRON1 and got2 == CRON2 and lmap == want_map and heavy_ok and
      [ld for s in fs.PARTS["2"] for ld in s[3]] == ["L-27", "L-29", "L-30b"] and
      all(a[-1] == "DAY" for s in fs.PARTS.values() for _l, a, _s, _ld in s),
      "commands word for word, lead map, heavy wrappers")

# ── F2 one at a time ────────────────────────────────────────────────────────────────────────────────────────────────
active, overlap = [0], [False]
lk = threading.Lock()


class P:
    def __init__(self, rc, out=""):
        self.returncode, self.stdout, self.stderr = rc, out, ""


def slow_run(argv, **kw):
    with lk:
        active[0] += 1
        overlap[0] = overlap[0] or active[0] > 1
    time.sleep(0.2)
    with lk:
        active[0] -= 1
    return P(0)


ths = [threading.Thread(target=fs.run_scorer, args=(["x", "DAY"], "2026-12-03", slow_run)) for _ in range(3)]
[t.start() for t in ths]
[t.join() for t in ths]
check("F2", not overlap[0], "three concurrent scorers never overlap")

# ── fixtures ────────────────────────────────────────────────────────────────────────────────────────────────────────
DAY = "2026-12-03"
studies = os.path.join(WORK, "studies")
LEADS_HDR = "id\topened\tlead\tsource_study\tevidence\tstatus\tnext_step\tdecision_read\tlast_progress\tprogress_note\n"


def mk(n_status):
    shutil.rmtree(studies, ignore_errors=True)
    for name, st in n_status.items():
        os.makedirs(os.path.join(studies, name))
        with open(os.path.join(studies, name, "FORWARD_SUMMARY.md"), "w") as fh:
            fh.write("# FORWARD_SUMMARY - %s\n\n**Status:** NOT DECIDABLE %s\n" % (name, st))


leads = os.path.join(WORK, "leads.tsv")
LEAD_ROWS = ("L-01\t2026-11-26\tSPX lead\tS\tev\tFORWARD\tnext\tread\t2026-12-02\tforward n=2, -840/-1840 (BEST)\n"
             "L-02\t2026-11-26\tSPX S3\tS\tev\tFORWARD\tnext\tread\t2026-12-02\tforward n=2, -1120/-1720 (S3C1)\n"
             "L-99\t2026-11-26\tother\tS\tev\tOPEN\tnext\tread\t2026-11-20\tuntouched note\n")


def write_leads():
    with open(leads, "w") as fh:
        fh.write(LEADS_HDR + LEAD_ROWS)


SC = [("SPX BEST", ["s5", "DAY"], "SPX5", ["L-01"]), ("SPX S3C1", ["s6", "DAY"], "SPX6", ["L-02"])]


class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


def runner(script):
    """script: {argv0: [rc, rc, ...]} consumed per call."""
    calls = []

    def run(argv, **kw):
        calls.append(argv[0])
        return P(script[argv[0]].pop(0), "out")
    return run, calls


fake_claude_ok = os.path.join(WORK, "claude_ok.sh")
with open(fake_claude_ok, "w") as fh:
    fh.write("#!/bin/bash\nprintf 'L-01\\tforward n=3, -900/-1900 (BEST)\\nL-02\\tforward n=3, -1200/-1800 (S3C1)\\n'\n")
fake_claude_bad = os.path.join(WORK, "claude_bad.sh")
with open(fake_claude_bad, "w") as fh:
    fh.write("#!/bin/bash\necho 'Here are the notes:'\nprintf 'L-77\\tforward n=1\\nL-01\\tnot a forward note\\n'\n")


def night(script, part="2", t=None, claude=fake_claude_ok, retry=True, status=None):
    cw_dir = os.environ["DTP_CONTROL_WATCH_DIR"]
    run, calls = runner(script)
    slept = []
    pushes = []
    mk(status or {"SPX5": "3/20", "SPX6": "3/20"})
    clk = Clock(t or datetime(2026, 12, 3, 18, 49, tzinfo=ET))
    rc = fs.score_night(part, DAY, run=run, sleep=lambda s: slept.append(s), now_fn=clk, retry=retry,
                        claude_sh=claude, studies=studies, leads_path=leads,
                        deliver_fn=lambda k, txt: pushes.append((k, txt)) or "router", scorers=SC)
    return rc, calls, slept, pushes, cw_dir


# ── F3 retry ────────────────────────────────────────────────────────────────────────────────────────────────────────
shutil.rmtree(os.environ["DTP_CONTROL_WATCH_DIR"], ignore_errors=True)
write_leads()
rc, calls, slept, pushes, _ = night({"s5": [2, 0], "s6": [0]}, part="2")
ok3a = calls == ["s5", "s6", "s5"] and len(slept) == 1 and abs(slept[0] - 2700) < 1 and not pushes
shutil.rmtree(os.environ["DTP_CONTROL_WATCH_DIR"], ignore_errors=True)
write_leads()
rc1, calls1, slept1, pushes1, _ = night({"s5": [2, 2], "s6": [0]}, part="1",
                                        t=datetime(2026, 12, 3, 18, 41, tzinfo=ET))
ok3b = calls1 == ["s5", "s6", "s5"] and abs(slept1[0] - 49 * 60) < 1 and not pushes1
check("F3", ok3a and ok3b, "part 2 waits 45 min, part 1 until 19:30 (%s / %s); one retry only" % (slept, slept1))

# ── F4 leads ────────────────────────────────────────────────────────────────────────────────────────────────────────
shutil.rmtree(os.environ["DTP_CONTROL_WATCH_DIR"], ignore_errors=True)
write_leads()
night({"s5": [0], "s6": [0]})
t1 = open(leads).read()
ok4a = "2026-12-03\tforward n=3, -900/-1900 (BEST)" in t1 and "2026-12-03\tforward n=3, -1200/-1800 (S3C1)" in t1 \
    and "2026-11-20\tuntouched note\n" in t1 and t1.startswith(LEADS_HDR)
write_leads()
night({"s5": [0], "s6": [0]})                                     # same status -> rows untouched
ok4b = open(leads).read() == LEADS_HDR + LEAD_ROWS
shutil.rmtree(os.environ["DTP_CONTROL_WATCH_DIR"], ignore_errors=True)
write_leads()
night({"s5": [0], "s6": [1]}, claude=fake_claude_bad)
t3 = open(leads).read()
ok4c = "2026-12-03\tforward n=2, -840/-1840 (BEST)" in t3 and "2026-12-02\tforward n=2, -1120/-1720 (S3C1)" in t3 \
    and "not a forward note" not in t3 and "L-77" not in t3
hij = os.path.join(WORK, "claude_hijack.sh")
with open(hij, "w") as fh:
    fh.write("#!/bin/bash\nprintf 'L-99\\tforward n=9, hijack\\nL-01\\tforward n=3, ok (BEST)\\n'\n")
ok4d = fs.compose_notes([("L-01", "old", "SPX BEST", "head")], claude_sh=hij) == {"L-01": "forward n=3, ok (BEST)"}
check("F4", ok4a and ok4b and ok4c and ok4d, "composed note applied %s; unchanged status untouched %s; invalid answer kept %s; other ids dropped %s"
      % (ok4a, ok4b, ok4c, ok4d))

# ── F5 pushes ───────────────────────────────────────────────────────────────────────────────────────────────────────
shutil.rmtree(os.environ["DTP_CONTROL_WATCH_DIR"], ignore_errors=True)
write_leads()
rc5, _c, _s, p5, _ = night({"s5": [3], "s6": [0]})
ok5a = rc5 == 1 and len(p5) == 1 and p5[0][0] == "critical" and "SEALED FILE CHANGED" in p5[0][1] and "SPX BEST" in p5[0][1]
rc5b, _c, _s, p5b, _ = night({"s5": [0], "s6": [1]})
ok5b = rc5b == 1 and len(p5b) == 1 and p5b[0][0] == "info" and "SPX S3C1 rc 1" in p5b[0][1]
shutil.rmtree(os.environ["DTP_CONTROL_WATCH_DIR"], ignore_errors=True)
_r, _c, _s, p5c, _ = night({"s5": [2, 2], "s6": [0]})
st = cw.load_state("forward-2.json")
st["no_input"] = {"SPX5": "2026-12-02"}
cw.save_state("forward-2.json", st)
_r, _c, _s, p5d, _ = night({"s5": [2, 2], "s6": [0]})
_r, _c, _s, p5e, _ = night({"s5": [0], "s6": [0]})
ok5c = not p5c and len(p5d) == 1 and "no inputs two nights running: SPX BEST" in p5d[0][1] and not p5e
check("F5", ok5a and ok5b and ok5c, "seal critical %s; failure info %s; two dry nights %s" % (ok5a, ok5b, ok5c))

# ── F6 calendar ─────────────────────────────────────────────────────────────────────────────────────────────────────
TRADING = lambda d: d.weekday() < 5 and d != date(2026, 12, 25)  # noqa: E731
HALF = lambda d: d == date(2026, 11, 27)  # noqa: E731
ran = []
boom = lambda *a, **k: ran.append(a)  # noqa: E731
rcs = [fs.main(["--part", "1", "--day", d], trading_fn=TRADING, half_fn=HALF, run=boom)
       for d in ("2026-12-25", "2026-12-05", "2026-11-27")]
check("F6", rcs == [0, 0, 0] and not ran, "holiday / weekend / half day skipped, nothing run")

# ── F7 the real claude wrapper ──────────────────────────────────────────────────────────────────────────────────────
argsf = os.path.join(WORK, "claude_args")
fake_bin = os.path.join(WORK, "fakeclaude")
with open(fake_bin, "w") as fh:
    fh.write("#!/bin/bash\nprintf '%%s\\n' \"$@\" > %s\n"
             "printf 'L-01\\tforward n=3, -900/-1900 (BEST) TOKEN=abc123\\n'\n" % argsf)
os.chmod(fake_bin, 0o755)
os.environ["ALERT_INVESTIGATE_CLAUDE"] = fake_bin
try:
    notes = fs.compose_notes([("L-01", "forward n=2, -840/-1840 (BEST)", "SPX BEST", "**Status:** 3/20")])
finally:
    os.environ.pop("ALERT_INVESTIGATE_CLAUDE", None)
args = open(argsf).read() if os.path.exists(argsf) else ""
clog = open(os.path.join(cw.STATE_DIR, "forward_claude.log")).read() if os.path.exists(
    os.path.join(cw.STATE_DIR, "forward_claude.log")) else ""
check("F7", notes == {"L-01": "forward n=3, -900/-1900 (BEST) TOKEN=<redacted>"} and "--allowedTools\nRead" in args
      and "auth=stored_login" in clog and "abc123" not in clog,
      "real wrapper: read-only, no token fetch, validated + scrubbed (%s)" % notes)

shutil.rmtree(WORK, ignore_errors=True)
if FAILS:
    print("FAILED: %s" % " ".join(FAILS))
    sys.exit(1)
print("ALL PASS (%d)" % N[0])
