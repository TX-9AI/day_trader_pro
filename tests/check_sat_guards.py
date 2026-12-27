#!/usr/bin/env python3
"""
day_trader_pro/tests/check_sat_guards.py  v1.0
v1.0  2026-12-27  dtp r635 / SAT.11 (REC-20261128-19, operator-approved fix-here-first). 11-28 the 03:00 Saturday brief
      session hit the CLI's usage limit ("You've hit your 5-hour limit · resets 10:50am (UTC)"), the 12:45 UTC watchdog
      said ok and the brief came from a rerun by hand. tools/saturday_brief.sh v2.5 counts a brief only when it is whole
      (300+ lines and the four v3 part headers), sets a short one aside as .partial.md, names a usage limit with its
      reset, makes the watchdog wait for that reset before its one retry, and never takes a .partial.md / .failed.md
      as last week's brief.
No real claude, no real ledger, log, marker, failure flag or weekly folder: the REAL wrapper runs through bash with a
fake claude (SATURDAY_BRIEF_CLAUDE) and every path override the wrapper already takes, in a scratch directory; the
watchdog's wait goes to a stub (SATURDAY_BRIEF_SLEEP, gate only) that records the seconds asked for, and its clock is
fixed by SATURDAY_BRIEF_NOW_EPOCH (gate only).
  G1  a 120-line brief -> "PRODUCED_INCOMPLETE lines=120 <the .partial.md>", the brief renamed .partial.md, rc 1; a
      400-line brief missing "## 3. BOT PERFORMANCE", and an 84-line one with all four headers, are incomplete too
  G2  a full brief (300+ lines, the four headers) -> "PRODUCED fallback", rc 0, no .partial.md
  G3  the stand-down: a full brief already there -> STOOD_DOWN, claude never called; a short one already there -> one
      SET_ASIDE line, the run goes on and PRODUCES
  G4  no brief and the usage-limit line in this run's log -> "FAILED usage_limit resets=10:50"; "resets 3pm
      (America/New_York)" -> resets=20:00 (UTC, December); no such line -> "FAILED fallback"; a limit line left in the
      log by an EARLIER run does not count
  G5  the watchdog: a full brief -> ok, no retry; a short brief -> DEGRADED, set aside, one retry, "recovered" only
      when the retry leaves a full brief; a retry that leaves a short one -> "WATCHDOG FAILED" and the failure flag
  G6  the watchdog's wait, on a fixed clock (SATURDAY_BRIEF_NOW_EPOCH = 2026-12-26 08:00 UTC, gate only, so every part
      runs at any hour): today's ledger names a usage limit resetting at 09:00 -> one WAIT line and a sleep of 3720 s
      (2 min past the reset) before the retry; a reset already past -> no sleep; a reset at 18:00 -> the 6 h cap
      (21600 s); yesterday's line is not today's
  G7  PRIOR: with saturday_2026-12-19.md, saturday_2026-12-26.partial.md, saturday_2026-12-26.failed.md and today's
      brief in the folder, --dry names 2026-12-19 as the prior
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SH = os.path.join(ROOT, "tools", "saturday_brief.sh")
FAILS, RAN = [], []
TMP = tempfile.mkdtemp(prefix="check_sat_guards_")
HEADS = ("## 1. TRADING", "## 2. OUR EDGE", "## 3. BOT PERFORMANCE", "## 4. RECOMMENDATIONS")


def ck(n, ok, msg):
    RAN.append(n)
    if not ok:
        FAILS.append(n)
    print("  %s  %s  %s" % ("PASS" if ok else "FAIL", n, msg))


FAKE = r'''#!/bin/bash
D="$(dirname "$(readlink -f "$0")")"
echo call >> "$D/calls"
out="$(printf "%s" "$*" | sed -n "s/.*to exactly this path: \([^ ]*\).*/\1/p" | head -1)"
m="$(cat "$D/mode")"
case "$m" in
  full)  { for h in "1. TRADING" "2. OUR EDGE" "3. BOT PERFORMANCE" "4. RECOMMENDATIONS"; do echo "## $h"; seq 1 80; done; } > "$out" ;;
  short) seq 1 120 > "$out" ;;
  nohead) { for h in "1. TRADING" "2. OUR EDGE" "4. RECOMMENDATIONS"; do echo "## $h"; seq 1 140; done; } > "$out" ;;
  limit) echo "You've hit your 5-hour limit · resets 10:50am (UTC)" ;;
  limit_ny) echo "You've hit your usage limit · resets 3pm (America/New_York)" ;;
  tiny)  { for h in "1. TRADING" "2. OUR EDGE" "3. BOT PERFORMANCE" "4. RECOMMENDATIONS"; do echo "## $h"; seq 1 20; done; } > "$out" ;;
  none) exit 1 ;;
esac
exit 0
'''


class Box:
    """One scratch arrangement: weekly folder, ledger, log, marker, flag, fake claude, sleep stub."""

    def __init__(self, name):
        self.d = os.path.join(TMP, name)
        os.makedirs(os.path.join(self.d, "weekly"))
        os.makedirs(os.path.join(self.d, "anchor"))
        self.claude = os.path.join(self.d, "claude")
        open(self.claude, "w").write(FAKE)
        os.chmod(self.claude, 0o755)
        self.sleep = os.path.join(self.d, "sleep")
        open(self.sleep, "w").write('#!/bin/bash\necho "$1" >> "%s/slept"\n' % self.d)
        os.chmod(self.sleep, 0o755)
        self.out = os.path.join(self.d, "weekly", "saturday_GATE.md")
        self.partial = os.path.join(self.d, "weekly", "saturday_GATE.partial.md")
        # its own stand-in prompt (the fake claude never reads it): check_saturday_brief moves the tree's prompt aside
        # in one case, and the suite runs the two gates side by side
        self.prompt = os.path.join(self.d, "saturday_brief.prompt")
        open(self.prompt, "w").write("SATURDAY BRIEF (gate stand-in prompt)\n")
        self.mode("full")

    def p(self, n):
        return os.path.join(self.d, n)

    def mode(self, m):
        open(self.p("mode"), "w").write(m + "\n")

    def env(self):
        e = {k: v for k, v in os.environ.items() if not k.startswith("SATURDAY_BRIEF_")}
        e.pop("CLAUDE_AUTH_AWS", None)
        e.update(SATURDAY_BRIEF_CLAUDE=self.claude, SATURDAY_BRIEF_LOG=self.p("log"),
                 SATURDAY_BRIEF_LEDGER=self.p("ledger"), SATURDAY_BRIEF_MARKER=self.p("inflight"),
                 SATURDAY_BRIEF_FAILED_FLAG=self.p("FAILED.txt"), SATURDAY_BRIEF_WEEKLY=self.p("weekly"),
                 SATURDAY_BRIEF_OUT=self.out, SATURDAY_BRIEF_ANCHOR=self.p("anchor"),
                 SATURDAY_BRIEF_SMOKE_OUT=self.p("smoke.md"), SATURDAY_BRIEF_SLEEP=self.sleep,
                 SATURDAY_BRIEF_PROMPT=self.prompt)
        return e

    def run(self, *args):
        return subprocess.run(["bash", SH] + list(args), capture_output=True, text=True, timeout=120, env=self.env())

    def read(self, n):
        return open(self.p(n)).read() if os.path.exists(self.p(n)) else ""

    def ledger(self):
        return self.read("ledger").splitlines()

    def calls(self):
        return len(self.read("calls").splitlines())

    def slept(self):
        return [int(x) for x in self.read("slept").split()]


def brief(path, lines=None, heads=HEADS):
    with open(path, "w") as fh:
        if lines is not None:
            fh.write("".join("%d\n" % i for i in range(lines)))
            return
        for h in heads:
            fh.write(h + "\n" + "".join("x %d\n" % i for i in range(90)))


# G1
b = Box("g1")
b.mode("short")
r = b.run()
led = b.ledger()
g1a = (r.returncode == 1 and not os.path.exists(b.out) and os.path.exists(b.partial)
       and any(l.endswith(" PRODUCED_INCOMPLETE lines=120 " + b.partial) for l in led)
       and not any(" PRODUCED fallback" in l for l in led))
b2 = Box("g1b")
b2.mode("nohead")
r2 = b2.run()
g1b = r2.returncode == 1 and os.path.exists(b2.partial) and any("PRODUCED_INCOMPLETE lines=423 " in l for l in b2.ledger())
b3 = Box("g1c")
b3.mode("tiny")
r3 = b3.run()
g1c = r3.returncode == 1 and any("PRODUCED_INCOMPLETE lines=84 " in l for l in b3.ledger())
ck("G1", g1a and g1b and g1c, "a 120-line brief is PRODUCED_INCOMPLETE, set aside, rc 1 (%s, rc %d, %r); 400+ lines "
   "without part 3 too (%s %r); the four headers in 84 lines too (%s)" % (g1a, r.returncode, led[-1:], g1b,
                                                                       b2.ledger()[-1:], g1c))

# G2
b = Box("g2")
r = b.run()
led = b.ledger()
ck("G2", r.returncode == 0 and any(" PRODUCED fallback lines=" in l for l in led) and os.path.exists(b.out)
   and not os.path.exists(b.partial), "a full brief is PRODUCED (rc %d, %r)" % (r.returncode, led[-1:]))

# G3
b = Box("g3")
brief(b.out)
r = b.run()
g3a = r.returncode == 0 and b.calls() == 0 and any(" STOOD_DOWN brief_exists " in l for l in b.ledger())
b2 = Box("g3b")
brief(b2.out, lines=50)
r2 = b2.run()
led2 = b2.ledger()
g3b = (r2.returncode == 0 and b2.calls() == 1 and any(" SET_ASIDE short brief lines=50 " + b2.partial in l for l in led2)
       and any(" PRODUCED fallback" in l for l in led2) and not any("STOOD_DOWN" in l for l in led2)
       and len(open(b2.partial).read().splitlines()) == 50)
ck("G3", g3a and g3b, "a full brief stands the run down, no claude (%s); a short one is set aside and the run "
   "produces (%s, %r)" % (g3a, g3b, led2))

# G4
b = Box("g4")
b.mode("limit")
r = b.run()
g4a = r.returncode == 1 and any(re.search(r" FAILED usage_limit resets=10:50( |$)", l) for l in b.ledger()) \
    and not any("FAILED fallback" in l for l in b.ledger())
b.mode("limit_ny")
b.run()
g4b = any(re.search(r" FAILED usage_limit resets=20:00( |$)", l) for l in b.ledger()[-1:])
b2 = Box("g4c")
b2.mode("none")
open(b2.p("log"), "w").write("old run\nYou've hit your 5-hour limit · resets 10:50am (UTC)\n")
r2 = b2.run()
g4c = r2.returncode == 1 and b2.ledger()[-1:] and " FAILED fallback rc=" in b2.ledger()[-1] \
    and not any("usage_limit" in l for l in b2.ledger())
ck("G4", g4a and g4b and g4c, "the usage limit is named with its UTC reset (%s; New York 3pm -> 20:00 %s); a plain "
   "failure, or a limit line from an earlier run, is FAILED fallback (%s) %r" % (g4a, g4b, g4c, b.ledger()))

# G5
b = Box("g5")
brief(b.out)
r = b.run("--watchdog")
g5a = r.returncode == 0 and b.calls() == 0 and any(" WATCHDOG ok " in l for l in b.ledger())
b2 = Box("g5b")
brief(b2.out, lines=200)
r2 = b2.run("--watchdog")
led2 = b2.ledger()
g5b = (r2.returncode == 0 and b2.calls() == 1 and any("WATCHDOG DEGRADED short brief lines=200" in l for l in led2)
       and any(" WATCHDOG recovered " in l for l in led2) and os.path.exists(b2.partial))
b3 = Box("g5c")
brief(b3.out, lines=200)
b3.mode("short")
r3 = b3.run("--watchdog")
led3 = b3.ledger()
g5c = (r3.returncode == 1 and b3.calls() == 1 and any("WATCHDOG FAILED" in l for l in led3)
       and not any("recovered" in l for l in led3) and os.path.exists(b3.p("FAILED.txt")))
ck("G5", g5a and g5b and g5c, "watchdog: full -> ok, no retry (%s); short -> set aside, one retry, recovered (%s); a "
   "retry that stays short -> FAILED + flag (%s) %r" % (g5a, g5b, g5c, led3))

# G6 - a fixed watchdog clock (SATURDAY_BRIEF_NOW_EPOCH, gate only): 2026-12-26 08:00:00 UTC, every hour of the day
NOW6 = datetime(2026, 12, 26, 8, 0, 0, tzinfo=timezone.utc)


def wd_wait(offset_s):
    bx = Box("g6_%d" % offset_s)
    t = NOW6 + timedelta(seconds=offset_s)
    open(bx.p("ledger"), "w").write("%s FAILED usage_limit resets=%s rc=1\n" % (NOW6.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                                                                 t.strftime("%H:%M"))
                                    + "2026-12-25T09:00:00Z FAILED usage_limit resets=09:00 rc=1\n")  # yesterday, last
    e = bx.env()
    e["SATURDAY_BRIEF_NOW_EPOCH"] = str(int(NOW6.timestamp()))
    rr = subprocess.run(["bash", SH, "--watchdog"], capture_output=True, text=True, timeout=120, env=e)
    return bx, rr


notes = []
bx, rr = wd_wait(3600)
a6 = (bx.slept() == [3720] and any(" WATCHDOG WAIT usage_limit resets=09:00 wait=3720s" in l for l in bx.ledger())
      and bx.calls() == 1 and rr.returncode == 0)
notes.append("1 h: %s slept %s" % (a6, bx.slept()))
bx, rr = wd_wait(-1800)
b6 = bx.slept() == [] and bx.calls() == 1 and not any("WAIT" in l for l in bx.ledger())
notes.append("past: %s slept %s" % (b6, bx.slept()))
bx, rr = wd_wait(10 * 3600)
c6 = bx.slept() == [21600]
notes.append("10 h: %s slept %s" % (c6, bx.slept()))
ck("G6", a6 and b6 and c6, "the watchdog waits 2 min past a pending reset named on today's ledger, capped at 6 h "
   "(clock fixed at 2026-12-26 08:00 UTC; yesterday's line ignored): " + "; ".join(notes))

# G7
b = Box("g7")
w = b.p("weekly")
stamp = subprocess.run(["date", "+%Y-%m-%d"], capture_output=True, text=True).stdout.strip()
for n in ("saturday_2026-12-12.md", "saturday_2026-12-19.md", "saturday_2026-12-26.partial.md",
          "saturday_2026-12-26.failed.md", "saturday_%s.md" % stamp):
    open(os.path.join(w, n), "w").write("x\n")
os.makedirs(os.path.join(w, "saturday_2026-12-19_work"))
r = b.run("--dry")
pr = [l.strip() for l in r.stdout.splitlines() if l.strip().startswith("prior:")]
ck("G7", pr == ["prior:  " + os.path.join(w, "saturday_2026-12-19.md")],
   "PRIOR is the newest saturday_YYYY-MM-DD.md before today, never a .partial/.failed one: %r" % pr)

shutil.rmtree(TMP, ignore_errors=True)
print()
if FAILS:
    print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
    sys.exit(1)
print("GREEN — a Saturday brief counts only when whole, a usage limit waits for its reset before the watchdog's one "
      "retry, and the prior is never a partial (%s)" % " ".join(RAN))
