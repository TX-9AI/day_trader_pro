#!/usr/bin/env python3
"""
day_trader_pro/tests/check_recap_holiday.py  v1.0
v1.0  2026-12-27  dtp r630 / RECAP.3 (REC-20261129-9; Saturday brief 2026-12-26 R5). tools/daily_recap.sh read
      ${DAILY_RECAP_NOW:0:10} with no default under set -u in its SKIP branch; the timer never sets DAILY_RECAP_NOW, so a
      weekday holiday (2026-12-25 17:00 ET) died "unbound variable" before its SKIPPED ledger line. v1.6 defaults it.
The REAL wrapper runs through bash in a scratch folder; the planner is a stand-in python (the wrapper's existing
DAILY_RECAP_PY) that answers "SKIP ..." as the real one does on a holiday, so the result never depends on today's date.
No claude, no PDF, no systemctl, no network; the real ledger and log are never touched.
  H1  no DAILY_RECAP_NOW (the timer's environment) on a skip day: exit 0, ONE "SKIPPED day=<today ET> not-a-trading-day"
      ledger line, no "unbound variable", the planner asked once with no --now, no session started
  H2  DAILY_RECAP_NOW=2026-12-25T17:00 (the gate's clock): "SKIPPED day=2026-12-25", exit 0 (unchanged behaviour)
  H3  every ${DAILY_RECAP_NOW...} expansion in the wrapper carries a default (":-"), or is a plain one on a line that
      first tests [ -n "${DAILY_RECAP_NOW:-}" ] &&; and the wrapper parses (bash -n)
  H4  the REAL planner (tools/daily_recap.py plan) on 2027-01-01 17:00 ET and 2026-12-25 17:00 ET answers SKIP
      not-a-trading-day: the holidays the timer will meet take the SKIP branch H1 proves
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WRAP = os.path.join(ROOT, "tools", "daily_recap.sh")
HELPER = os.path.join(ROOT, "tools", "daily_recap.py")
FAILS, RAN = [], []
SB = tempfile.mkdtemp(prefix="check_recap_holiday_")


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg}")
    if not ok:
        FAILS.append(n)


def write(p, s, mode=None):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as fh:
        fh.write(s)
    if mode:
        os.chmod(p, mode)


def today_et():
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
    except Exception:                                          # noqa: BLE001
        return subprocess.run(["bash", "-c", "TZ=America/New_York date +%F"], capture_output=True,
                              text=True).stdout.strip()


def run(now=None):
    d = tempfile.mkdtemp(dir=SB)
    calls = os.path.join(d, "calls")
    fake_py = os.path.join(d, "fakepy")
    write(fake_py, "#!/bin/bash\necho \"$*\" >> %s\ncase \"$2\" in plan) echo \"SKIP not-a-trading-day 2026-12-25 "
          "(Fri)\" ;; *) echo \"UNEXPECTED $*\" ;; esac\n" % calls, 0o755)
    fake_claude = os.path.join(d, "fakeclaude")
    write(fake_claude, "#!/bin/bash\necho CLAUDE >> %s\n" % calls, 0o755)
    env = {k: v for k, v in os.environ.items() if not k.startswith("DAILY_RECAP_") and k != "VERTIGO_UNATTENDED"}
    env.update(DAILY_RECAP_PY=fake_py, DAILY_RECAP_CLAUDE=fake_claude, DAILY_RECAP_BRIEF_PY=fake_py,
               DAILY_RECAP_REVIEWS=os.path.join(d, "rev"), DAILY_RECAP_OUT=os.path.join(d, "out"),
               DAILY_RECAP_NOTES=os.path.join(d, "notes"), DAILY_RECAP_QUEUE=os.path.join(d, "q.md"),
               DAILY_RECAP_LOG=os.path.join(d, "log"), DAILY_RECAP_LEDGER=os.path.join(d, "ledger"),
               DAILY_RECAP_WORK_ROOT=os.path.join(d, "work"), DAILY_RECAP_SYSTEMCTL=fake_claude,
               DAILY_RECAP_POST=fake_claude, DAILY_RECAP_REPOS=os.path.join(d, "norepo"), DAILY_RECAP_POLL_S="1")
    for k in ("rev", "out", "notes", "work"):
        os.makedirs(os.path.join(d, k), exist_ok=True)
    if now:
        env["DAILY_RECAP_NOW"] = now
    r = subprocess.run(["bash", WRAP], capture_output=True, text=True, env=env, timeout=120)
    led = open(os.path.join(d, "ledger")).read() if os.path.exists(os.path.join(d, "ledger")) else ""
    cl = open(calls).read() if os.path.exists(calls) else ""
    return r, led, cl


def main():
    # H1
    r, led, cl = run(None)
    td = today_et()
    lines = [x for x in led.splitlines() if x.strip()]
    ok1 = (r.returncode == 0 and len(lines) == 1 and ("SKIPPED day=%s not-a-trading-day" % td) in lines[0]
           and "unbound variable" not in (r.stdout + r.stderr) and cl.count("plan") == 1 and "--now" not in cl
           and "CLAUDE" not in cl)
    ck("H1", ok1, "rc %s ledger %r calls %r err %r" % (r.returncode, led, cl, r.stderr[-200:]))
    # H2
    r, led, cl = run("2026-12-25T17:00")
    ck("H2", r.returncode == 0 and "SKIPPED day=2026-12-25 not-a-trading-day" in led and "--now 2026-12-25T17:00" in cl,
       "rc %s ledger %r calls %r" % (r.returncode, led, cl))
    # H3
    src = open(WRAP).read()
    code = "\n".join(ln for ln in src.splitlines() if not ln.lstrip().startswith("#"))
    bare = [m.group(0) for ln in code.splitlines() for m in re.finditer(r"\$\{DAILY_RECAP_NOW(?!:-)[^}]*\}", ln)
            if not ('[ -n "${DAILY_RECAP_NOW:-}" ] &&' in ln and m.group(0) == "${DAILY_RECAP_NOW}")]
    bn = subprocess.run(["bash", "-n", WRAP], capture_output=True, text=True)
    ck("H3", not bare and bn.returncode == 0, "expansions without a default %r; bash -n rc %s" % (bare, bn.returncode))
    # H4
    got = {}
    for now in ("2027-01-01T17:00", "2026-12-25T17:00"):
        p = subprocess.run([sys.executable, HELPER, "plan", "--now", now], capture_output=True, text=True, timeout=120)
        got[now] = p.stdout.strip()
    ck("H4", all(v.startswith("SKIP not-a-trading-day " + k[:10]) for k, v in got.items()), "%r" % got)

    shutil.rmtree(SB, ignore_errors=True)
    print()
    if FAILS:
        print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
        return 1
    print("GREEN — the daily recap writes its SKIPPED line on a weekday holiday with no test clock (H1-H4)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:                                   # noqa: BLE001
        print(f"\nRED — the gate could not run: {type(exc).__name__}: {exc}")
        sys.exit(1)
