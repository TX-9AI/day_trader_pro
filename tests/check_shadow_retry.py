#!/usr/bin/env python3
"""
day_trader_pro/tests/check_shadow_retry.py  v1.0
v1.0  2026-12-26  dtp r622 / MCHK.1 (REC-20261222-5) — new. The 11:10 park check (and the 09:50 hunt check, the same
      step_shadow) reads each running box's SHADOW_STATUS over one ssh fan-out; an ssh rc 255 made that box RED at once
      and the run critical. tools/morning_check v1.7 asks a box that answered 255 once more, alone, after a short pause,
      and logs the retry. No box, no Telegram: the fleet, ssh, sleep and router are fakes.
  SR1  park: a box whose ssh answers 255 and then answers -> rc 0, "info", no red; the retry asked ONLY that box, after
       one pause of RETRY_PAUSE_S (short: 1-10 s); the report carries the retry note and stdout the "retry" line
  SR2  a second 255 is RED as before ("after one retry"), rc 1, "critical"; exactly one retry (two ssh rounds)
  SR3  any other rc (1) is not retried: no pause, one ssh round, RED as before
  SR4  a box that gave no answer at all in the fan-out is retried like a 255
  SR5  all boxes answer: no pause, one ssh round, no retry note
  SR6  the hunt step retries the same way; the wake step's fan_out (no retry list) never retries
  SR7  the retry's second answer replaces the first (its rows count), and the pause is a fixed constant, not an
       environment knob or a config setting
BORN RED on 6a66c6b (r621): morning_check v1.6 has no retry: SR1-SR5 fail (step_shadow takes no sleep_fn, the run
      cannot run) and SR6 raises (fan_out takes no retry list).
"""
import contextlib
import io
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)
import morning_check as M  # noqa: E402

FAILS, RAN = [], []
TMP = tempfile.mkdtemp(prefix="check_shadow_retry_")
DAY = "2026-12-22"


def ck(n, ok, msg):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg[:400]}")
    if not ok:
        FAILS.append(n)


def shadow(keep=2):
    rules = {"HUNT_OR_EM": {"status": "GREEN", "decisions": 1, "rows": 1, "log_lines": 1, "mix": {"keep": 1}},
             "PARK_SMA50": {"status": "GREEN", "decisions": keep, "rows": keep, "log_lines": keep, "mix": {"keep": keep}}}
    return {"symbol": "?", "status": "GREEN", "rules": rules, "errors": []}


def fleet_of(syms):
    return lambda: [(s, "10.0.0.%d" % i, "running") for i, s in enumerate(syms)]


class Ssh:
    """rounds[i] = {sym: rc | None (no answer) | "ok"}; a sym missing from a round answers ok."""
    def __init__(self, rounds, recs):
        self.rounds, self.recs, self.calls = rounds, recs, []

    def __call__(self, targets, command, timeout=None):
        i = len(self.calls)
        self.calls.append([s for s, _ip in targets])
        plan = self.rounds[i] if i < len(self.rounds) else {}
        out = {}
        for s, _ip in targets:
            v = plan.get(s, "ok")
            if v is None:
                continue
            if v == "ok":
                out[s] = (0, "noise\nSHADOW_STATUS %s\n" % json.dumps(self.recs[s]), "")
            else:
                out[s] = (v, "", "ssh: connect to host 10.0.0.9 port 22: Connection timed out" if v == 255 else "boom")
        return out


def run(step, syms, rounds, recs=None):
    recs = recs or {s: shadow() for s in syms}
    ssh, sleeps, posts = Ssh(rounds, recs), [], []
    buf = io.StringIO()
    rd = tempfile.mkdtemp(dir=TMP)
    with contextlib.redirect_stdout(buf):
        rc = M.main(["--step", step, "--day", DAY], post_fn=lambda k, t: posts.append((k, t)),
                    route_alive_fn=lambda: True, trading_fn=lambda d: True, fleet_fn=fleet_of(syms), map_fn=ssh,
                    script="print(1)", report_dir=rd, bars_fn=lambda d, s: ([], [], []), sleep_fn=sleeps.append)
    rep = open(os.path.join(rd, DAY + ".txt")).read()
    return rc, posts, ssh.calls, sleeps, rep, buf.getvalue()


SY = ["QQQ", "SPX", "AMZN"]
try:
    # SR1
    rc, posts, calls, sleeps, rep, out = run("park", SY, [{"SPX": 255}])
    pause = getattr(M, "RETRY_PAUSE_S", None)
    ck("SR1", rc == 0 and posts and posts[0][0] == "info" and "RED" not in posts[0][1] and len(calls) == 2
       and calls[1] == ["SPX"] and sleeps == [pause] and isinstance(pause, (int, float)) and 1 <= pause <= 10
       and "SPX: ssh rc 255" in rep and "retried once" in rep and "answered" in rep and "retry SPX" in out,
       "rc %s calls %s sleeps %s post %r" % (rc, calls, sleeps, posts[:1]))

    # SR2
    rc, posts, calls, sleeps, rep, out = run("park", SY, [{"SPX": 255}, {"SPX": 255}])
    ck("SR2", rc == 1 and posts and posts[0][0] == "critical" and "SPX: no SHADOW_STATUS (rc 255" in posts[0][1]
       and "after one retry" in posts[0][1] and len(calls) == 2 and len(sleeps) == 1 and "rc 255 again" in rep,
       "rc %s calls %s sleeps %s post %r" % (rc, calls, sleeps, posts[:1]))

    # SR3
    rc, posts, calls, sleeps, rep, out = run("park", SY, [{"SPX": 1}])
    ck("SR3", rc == 1 and len(calls) == 1 and sleeps == [] and "SPX: no SHADOW_STATUS (rc 1" in posts[0][1]
       and "retried" not in rep and "after one retry" not in posts[0][1],
       "rc %s calls %s sleeps %s" % (rc, calls, sleeps))

    # SR4
    rc, posts, calls, sleeps, rep, out = run("park", SY, [{"AMZN": None}])
    ck("SR4", rc == 0 and len(calls) == 2 and calls[1] == ["AMZN"] and len(sleeps) == 1 and "AMZN: ssh rc 255" in rep,
       "rc %s calls %s sleeps %s" % (rc, calls, sleeps))

    # SR5
    rc, posts, calls, sleeps, rep, out = run("park", SY, [{}])
    ck("SR5", rc == 0 and len(calls) == 1 and sleeps == [] and "retried" not in rep and "retry " not in out,
       "rc %s calls %s sleeps %s" % (rc, calls, sleeps))

    # SR6
    rc_h, posts_h, calls_h, sleeps_h, rep_h, _o = run("hunt", SY, [{"QQQ": 255, "SPX": 255}])
    w_ssh, w_sleeps = Ssh([{"SPX": 255}], {s: shadow() for s in SY}), []
    _recs, w_res = M.fan_out("true", fleet_of(SY), w_ssh, sleep_fn=w_sleeps.append)
    ck("SR6", rc_h == 0 and len(calls_h) == 2 and sorted(calls_h[1]) == ["QQQ", "SPX"] and len(sleeps_h) == 1
       and len(w_ssh.calls) == 1 and w_sleeps == [] and w_res["SPX"][0] == 255,
       "hunt rc %s calls %s | wake calls %s" % (rc_h, calls_h, w_ssh.calls))

    # SR7
    recs7 = {s: shadow() for s in SY}
    recs7["SPX"] = shadow(keep=7)
    rc, posts, calls, sleeps, rep, out = run("park", SY, [{"SPX": 255}], recs7)
    src = open(os.path.join(ROOT, "tools", "morning_check.py"), encoding="utf-8").read()
    knob = [ln for ln in src.splitlines() if "RETRY" in ln and ("environ" in ln or "getenv" in ln or "config." in ln)]
    ck("SR7", rc == 0 and "PARK_SMA50 11 rows on 3 box(es)" in posts[0][1] and not knob
       and "\nRETRY_PAUSE_S = " in src,
       "post %r knob %r" % (posts[0][1][:120] if posts else None, knob))
except Exception as exc:                                                    # noqa: BLE001
    ck("CRASH", False, "%s: %s" % (type(exc).__name__, exc))

print()
if FAILS:
    print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
    sys.exit(1)
print("GREEN — a box whose ssh answers 255 is asked once more after a short pause, logged; a second 255 is red "
      "(%d checks)" % len(RAN))
