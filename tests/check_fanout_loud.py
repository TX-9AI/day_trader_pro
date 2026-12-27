#!/usr/bin/env python3
"""
day_trader_pro/tests/check_fanout_loud.py  v1.0
v1.0  2026-12-27  dtp r633 / FAN.2 (REC-20261130-3, OTV5 backlog OPS.6). 2026-09-12 a fleet survey ran
      `echo rev=$(git -C ~/options-trader-v4 rev-parse --short HEAD)` and printed an empty rev= on all fifteen boxes and
      "15/15 succeeded": $(...) of a failing command is the empty string and the echo exits 0. fleet.py v0.16.4 cmd_run
      refuses a command naming a control-only path before any ssh, and counts a box whose rc is 0 but whose stderr says
      a path or repo is missing as FAILED.
No box, no ssh, no EC2: get_fleet and _exec are fakes.
  FL1  the OPS.6 command (~/options-trader-v4), and ~/OTV5, $HOME/OTV5, /home/ubuntu/options-trader-v4 forms -> rc 2,
       one REFUSED line naming ~/options-trader, no _exec call and no get_fleet call; ~/options-trader (the box repo)
       and ~/options-trader-v4x-like names that are not the control paths are not refused
  FL2  a box whose git prints "fatal: cannot change to '/home/ubuntu/foo': No such file or directory" with rc 0 ->
       FAILED: its stdout printed, a "rc=0 but stderr says" line, "Done. 8/9 succeeded.", rc 1
  FL3  each missing-path phrase (not a git repository, cannot access, can't cd, No such file or directory) on rc 0 ->
       failed; benign stderr on rc 0 (a warning) -> success
  FL4  a clean run on nine boxes -> "Done. 9/9 succeeded.", rc 0, each box's stdout printed
  FL5  a non-zero rc still prints the box's stdout and the rc line; skipped boxes (--all) still listed
  FL6  the per-box budget still reaches _exec (timeout passed through)
BORN RED on e2f4716 (r628): fleet.py v0.16.3 runs the OPS.6 command and calls rc 0 success whatever stderr says.
Run:  python3 tests/check_fanout_loud.py
"""
import contextlib
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

FAILS = []


def ck(cid, ok, why=""):
    print(("  PASS " if ok else "  FAIL ") + cid + ("" if ok else "  " + why))
    if not ok:
        FAILS.append(cid)


BOXES = ["AMZN", "CVX", "GOOGL", "NFLX", "QQQ", "SOFI", "SPX", "TSLA", "UNH"]


def drive(fleet, command, answers, include_all=False, timeout=None, states=None):
    """answers: {sym: (rc, out, err)}; default (0, "ok <sym>", "")."""
    calls, fleet_calls = [], []
    states = states or {}

    def fake_fleet(only=None):
        fleet_calls.append(only)
        return [(s, "10.0.0.%d" % i, states.get(s, "running")) for i, s in enumerate(BOXES)]

    def fake_exec(sym, ip, cmd, timeout=None):
        calls.append((sym, cmd, timeout))
        return answers.get(sym, (0, "ok %s" % sym, ""))

    old = fleet.get_fleet, fleet._exec
    fleet.get_fleet, fleet._exec = fake_fleet, fake_exec
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc = fleet.cmd_run(command, include_all=include_all, timeout=timeout)
    finally:
        fleet.get_fleet, fleet._exec = old
    return rc, buf.getvalue(), calls, fleet_calls


def main():
    import fleet

    # FL1
    bad_cmds = ["echo rev=$(git -C ~/options-trader-v4 rev-parse --short HEAD)",
                "cat ~/OTV5/config.py", "ls $HOME/OTV5", "git -C /home/ubuntu/options-trader-v4 log -1",
                "cat ${HOME}/options-trader-v4/x"]
    res = [drive(fleet, c, {}) for c in bad_cmds]
    ok1 = all(r[0] == 2 and not r[2] and not r[3] and "REFUSED" in r[1] and "~/options-trader" in r[1] for r in res)
    good = drive(fleet, "git -C ~/options-trader rev-parse --short HEAD", {})
    good2 = drive(fleet, "ls ~/OTV5data ~/options-trader-v40", {})
    ck("FL1", ok1 and good[0] == 0 and len(good[2]) == 9 and good2[0] == 0 and len(good2[2]) == 9,
       "refusals %r good rc %s/%s" % ([(r[0], len(r[2]), r[1][:80]) for r in res], good[0], good2[0]))

    # FL2
    err = "fatal: cannot change to '/home/ubuntu/foo': No such file or directory"
    rc, out, calls, _f = drive(fleet, "echo rev=$(git -C ~/foo rev-parse --short HEAD)",
                               {"QQQ": (0, "rev= host=qqq-box", err)})
    ck("FL2", rc == 1 and "rev= host=qqq-box" in out and "rc=0 but stderr says" in out and "Done. 8/9 succeeded." in out
       and len(calls) == 9, out[-400:])

    # FL3
    phr = ["fatal: not a git repository (or any of the parent directories): .git",
           "ls: cannot access '/home/ubuntu/x': No such file or directory",
           "bash: line 1: cd: /nowhere: No such file or directory", "sh: 1: cd: can't cd to /nowhere",
           "cat: /x: No such file or directory"]
    rcs = [drive(fleet, "true", {"CVX": (0, "", e)})[0] for e in phr]
    benign = drive(fleet, "true", {"CVX": (0, "x", "warning: something deprecated\nPermanently added host")})
    ck("FL3", rcs == [1] * len(phr) and benign[0] == 0 and "Done. 9/9 succeeded." in benign[1],
       "rcs %r benign %r" % (rcs, benign[0]))

    # FL4
    rc, out, calls, _f = drive(fleet, "uptime", {})
    ck("FL4", rc == 0 and "Done. 9/9 succeeded." in out and all(("ok %s" % s) in out for s in BOXES), out[-300:])

    # FL5
    rc, out, calls, _f = drive(fleet, "manifold_health", {"SPX": (1, "board: AMBER", "not green")},
                               include_all=True, states={"SOFI": "stopped"})
    ck("FL5", rc == 1 and "board: AMBER" in out and "rc=1" in out and "skipped (stopped)" in out
       and "Done. 7/8 succeeded." in out, out[-400:])

    # FL6
    rc, out, calls, _f = drive(fleet, "uptime", {}, timeout=77)
    ck("FL6", rc == 0 and calls and all(t == 77 for _s, _c, t in calls), "%r" % calls[:2])

    if FAILS:
        print("\nRED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
        return 1
    print("\nGREEN — a fan-out naming a control-only path is refused before any ssh, and a box that answers rc 0 "
          "while saying a path or repo is missing counts as failed (FL1-FL6)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:                                   # noqa: BLE001
        print(f"\nRED — the gate could not run: {type(exc).__name__}: {exc}")
        sys.exit(1)
