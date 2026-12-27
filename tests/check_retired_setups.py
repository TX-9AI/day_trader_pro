#!/usr/bin/env python3
"""
day_trader_pro/tests/check_retired_setups.py  v1.0
v1.0  2026-12-27  dtp r634 / SETUPS.1 (REC-20261128-17). Only PARK and RunawayContinuation trade; LiquidityHunt and OGAP
      were retired after the 2026-11-23 session and ORBStrategy on 2026-10-12. config v0.5.0 holds the one list
      (LIVE_SETUPS, RETIRED_SETUPS, setups_on(day)); tools/daily_brief v1.14 names only the setups that could trade on
      the brief's day. RS2-RS4 run the REAL daily_brief under its own venv (SKIP, said, when this host has none).
  RS1  config: LIVE_SETUPS is PARK + RunawayContinuation; RETIRED_SETUPS holds ORBStrategy 2026-10-12, LiquidityHunt and
       OGAP 2026-11-24; setups_on: a day from 11-24 (and None) -> the live two; 11-23 -> + Hunt and OGAP; 10-09 -> + ORB
  RS2  the brief's setups for 2026-12-28: cash strategies PARK + Runaway, entry windows Runaway 09:35-10:30 and PARK
       11:01-11:03 only (no "Hunt", no OGAP window), day-totals rows PARK, Runaway
  RS3  the brief's sizing sentence for 2026-12-28 names "strategies PARK and Runaway" and neither Hunt nor OGAP nor
       OGAP's own rule; for 2026-11-23 (both still traded) it names "PARK, Runaway, Hunt and OGAP" and OGAP's rule
  RS4  for 2026-11-23 the windows still read "Runaway / Hunt" and OGAP 09:46-10:32: an older day reads as it did
  RS5  the brief keeps no live tuple of its own: no CASH_STRATEGIES / ENTRY_WINDOWS / WINDOW_SETUPS assignment, no
       "Runaway, Hunt and OGAP" or "Hunt and OGAP" literal, and every entry-window and cash-strategy read goes through
       entry_windows(day) / cash_strategies(day) (the cash re-scale's own test included)
  RS6  reporting only: no module but config.py and tools/daily_brief.py reads RETIRED_SETUPS / LIVE_SETUPS /
       setups_on (no wake, bake, close, deploy or box path)
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
BRIEF_PY = "/home/ubuntu/venvs/daily_brief/bin/python"
FAILS, RAN = [], []


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg}")
    if not ok:
        FAILS.append(n)


def brief_probe():
    tmp = tempfile.mkdtemp(prefix="check_retired_setups_")
    script = os.path.join(tmp, "p.py")
    with open(script, "w") as fh:
        fh.write("import sys, json\nsys.path.insert(0, %r)\nimport daily_brief as DB\nout = {}\n"
                 "for d in ('2026-12-28', '2026-11-23'):\n"
                 "    out[d] = {'cash': list(DB.cash_strategies(d)), 'win': DB.entry_windows(d), "
                 "'rows': DB.setup_rows(d), 'size': DB.sizing_note(d)}\n"
                 "print(json.dumps(out))\n" % os.path.join(REPO, "tools"))
    pr = subprocess.run([BRIEF_PY, script], capture_output=True, text=True, timeout=300, cwd=tmp,
                        env=dict(os.environ, MPLCONFIGDIR=os.path.join(tmp, "mpl")))
    return json.loads(pr.stdout.strip().splitlines()[-1]) if pr.returncode == 0 and pr.stdout.strip() else \
        {"err": pr.stderr[-400:]}


def main():
    import config as C
    on = getattr(C, "setups_on", None)
    live2 = ("PARK", "RunawayContinuation")
    ok1 = (getattr(C, "LIVE_SETUPS", None) == live2
           and getattr(C, "RETIRED_SETUPS", None) == {"ORBStrategy": "2026-10-12", "LiquidityHunt": "2026-11-24",
                                                      "OGAP": "2026-11-24"}
           and on is not None and on("2026-12-28") == live2 and on("2026-11-24") == live2 and on(None) == live2
           and on("2026-11-23") == live2 + ("LiquidityHunt", "OGAP")
           and on("2026-10-09") == live2 + ("ORBStrategy", "LiquidityHunt", "OGAP"))
    ck("RS1", ok1, "LIVE %r RETIRED %r" % (getattr(C, "LIVE_SETUPS", None), getattr(C, "RETIRED_SETUPS", None)))

    if not os.path.exists(BRIEF_PY):
        for n in ("RS2", "RS3", "RS4"):
            ck(n, True, "SKIP - no daily brief venv on this host")
    else:
        got = brief_probe()
        new, old = got.get("2026-12-28") or {}, got.get("2026-11-23") or {}
        ck("RS2", new.get("cash") == ["PARK", "RunawayContinuation"]
           and new.get("win") == [["09:35", "10:30", "Runaway"], ["11:01", "11:03", "PARK"]]
           and new.get("rows") == ["PARK", "Runaway"], "%r" % (new or got))
        sz_n, sz_o = new.get("size", ""), old.get("size", "")
        ck("RS3", "strategies PARK and Runaway." in sz_n and "Hunt" not in sz_n and "OGAP" not in sz_n
           and "strategies PARK, Runaway, Hunt and OGAP." in sz_o and "OGAP's own rule" in sz_o,
           "new %r old %r" % (sz_n[:160], sz_o[:160]))
        ck("RS4", old.get("win") == [["09:35", "10:30", "Runaway / Hunt"], ["09:46", "10:32", "OGAP"],
                                     ["11:01", "11:03", "PARK"]]
           and old.get("rows") == ["PARK", "Runaway", "Hunt", "OGAP"], "%r" % old)

    src = open(os.path.join(REPO, "tools", "daily_brief.py"), encoding="utf-8").read()
    code = "\n".join(ln for ln in src.splitlines() if not ln.lstrip().startswith("#"))
    body = code.split('"""', 2)[-1]
    bad = [p for p in (r"^CASH_STRATEGIES\s*=", r"^ENTRY_WINDOWS\s*=", r"^WINDOW_SETUPS\s*=", r"Runaway, Hunt and OGAP",
                       r"Hunt and OGAP", r"\bENTRY_WINDOWS\b", r"\bCASH_STRATEGIES\b") if re.search(p, body, re.M)]
    ck("RS5", not bad and body.count("entry_windows(day)") >= 2 and "cash_strategies(day)" in body
       and "setup_rows(day)" in body and "sizing_note(day)" in body
       and 'r.get("strategy") not in cash_strategies(day)' in body, "found %r" % bad)

    rx = re.compile(r"RETIRED_SETUPS|LIVE_SETUPS|setups_on\(")
    hits = set()
    for dp, dn, fn in os.walk(REPO):
        dn[:] = [d for d in dn if d not in (".git", "__pycache__", "venv", ".venv", "tests", "data", "logs", "reports",
                                            "trades", "ohlc", "var")]
        for f in fn:
            if f.endswith((".py", ".sh")):
                p = os.path.join(dp, f)
                try:
                    if rx.search(open(p, encoding="utf-8", errors="replace").read()):
                        hits.add(os.path.relpath(p, REPO))
                except OSError:
                    pass
    ck("RS6", hits == {"config.py", "tools/daily_brief.py"}, "readers %r" % sorted(hits))

    print()
    if FAILS:
        print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
        return 1
    print("GREEN — the brief names only the setups that could trade that day, from config's one list (RS1-RS6)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:                                   # noqa: BLE001
        print(f"\nRED — the gate could not run: {type(exc).__name__}: {exc}")
        sys.exit(1)
