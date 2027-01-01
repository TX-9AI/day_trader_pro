#!/usr/bin/env python3
"""
day_trader_pro/tests/check_morning_check_sma50.py  v1.0
v1.0  2027-01-01  dtp r642 / MCHK.2 (REC-20261231-5) — new. OTV5 r245 (PARK.11 CONT) retired the r90 PARK_SMA50 shadow:
      park_plan no longer calls shadow_rules.record_park, so no shadow_park_sma50 row is written, while the CONT plan's
      "gap" check still counts as the rule's decisions in OTV5 tools/shadow_rule_status.py. 12-31 11:10 the park run read
      CVX, NFLX and QQQ "PARK_SMA50 RED 39 decisions, 0 rows", paged critical and left dtp-morning-check.service failed.
      tools/morning_check v1.10 retires the test from 2026-12-31 (RETIRED_RULES), by name, never silently.
No box, no Telegram: the fleet, ssh, router and calendar are fakes; the real morning_check.main runs each case.
  S1  the 12-31 11:10 replay (CVX / NFLX / QQQ PARK_SMA50 RED 39/39/38 decisions 0 rows, the rest IDLE): rc 0, one
      "info" line with no RED, "PARK_SMA50 retired (OTV5 r245), not tested" in it, no PARK equity / index split; the
      report's note names the three boxes with their decisions / rows
  S2  a box that reports NO PARK_SMA50 entry at all (and one that reports an empty one): rc 0, info, still named retired
  S3  every other test of the park run still goes RED / critical after the retirement: HUNT_OR_EM RED on a box,
      HUNT_OR_EM rows all unknown, a box with no SHADOW_STATUS, a box EC2 stopped, no box answering
  S4  the 09:50 hunt run after the retirement: a PARK_SMA50 RED entry is not red; HUNT_OR_EM counted as before and a
      HUNT_OR_EM RED still critical; a daily-candles red still critical
  S5  a day before 2026-12-31 reads exactly as v1.9: the same PARK_SMA50 RED is RED / critical and the split is printed
  S6  the retirement is recorded: RETIRED_RULES names PARK_SMA50 -> (2026-12-31, OTV5 r245) and nothing else;
      HUNT_OR_EM is never retired; __version__ 1.10; the header's v1.10 line is dated and names MCHK.2 and OTV5 r245
  S7  r245 writes no replacement (read only, ~/OTV5 or DTP_OTV5_TREE): park_plan.py has no record_park( call and no
      shadow check other than the HUNT one is written by strategy/ (SKIP, named, when the tree is absent)
BORN RED on 24608e1 (r640): morning_check v1.9 has no RETIRED_RULES and reads 12-31 RED / critical.
"""
import contextlib
import io
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)
import morning_check as M  # noqa: E402

FAILS, RAN = [], []
TMP = tempfile.mkdtemp(prefix="check_morning_check_sma50_")
D1231, D0104, D1230 = "2026-12-31", "2027-01-04", "2026-12-30"
BOXES = ["AMZN", "CVX", "GOOGL", "NFLX", "QQQ", "SOFI", "SPX", "TSLA", "UNH"]


def ck(n, ok, msg):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {str(msg)[:400]}")
    if not ok:
        FAILS.append(n)


def rule(status="IDLE", dec=0, rows=0, mix=None):
    return {"status": status, "decisions": dec, "rows": rows, "log_lines": rows, "mix": mix or {}}


def shadow(rules):
    return {"symbol": "?", "status": "RED" if any(v["status"] == "RED" for v in rules.values()) else "GREEN",
            "rules": rules, "errors": []}


def replay_1231():
    recs = {s: shadow({"HUNT_OR_EM": rule(), "PARK_SMA50": rule()}) for s in BOXES}
    for s, d in (("CVX", 39), ("NFLX", 39), ("QQQ", 38)):
        recs[s] = shadow({"HUNT_OR_EM": rule(), "PARK_SMA50": rule("RED", dec=d)})
    return recs


def run(step, day, recs, states=None, bars=None):
    posts = []
    states = states or {s: "running" for s in recs}
    rd = tempfile.mkdtemp(dir=TMP)

    def fleet():
        return [(s, "10.0.0.%d" % i, st) for i, (s, st) in enumerate(sorted(states.items()))]

    def ssh(targets, command, timeout=None):
        return {s: (0, "noise\nSHADOW_STATUS %s\n" % json.dumps(recs[s]), "") for s, _ip in targets if s in recs}
    with contextlib.redirect_stdout(io.StringIO()):
        rc = M.main(["--step", step, "--day", day], post_fn=lambda k, t: posts.append((k, t)),
                    route_alive_fn=lambda: True, trading_fn=lambda d: True, fleet_fn=fleet, map_fn=ssh,
                    script="print(1)", report_dir=rd, bars_fn=bars or (lambda d, s: ([], [], [])),
                    sleep_fn=lambda s: None)
    p = os.path.join(rd, day + ".txt")
    rep = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    return rc, posts, rep


def line(posts):
    return posts[0][1] if posts else ""


try:
    # S1
    rc, posts, rep = run("park", D1231, replay_1231())
    t = line(posts)
    note = [ln for ln in rep.splitlines() if "note" in ln and "PARK_SMA50 retired" in ln]
    ck("S1", rc == 0 and len(posts) == 1 and posts[0][0] == "info" and "RED" not in t
       and "PARK_SMA50 retired (OTV5 r245), not tested" in t and "PARK equity" not in t
       and "PARK_SMA50 0 rows" not in t and "HUNT_OR_EM 0 rows on 0 box(es)" in t
       and len(note) == 1 and all(x in note[0] for x in ("CVX 39/0", "NFLX 39/0", "QQQ 38/0", "9 box(es)"))
       and "RED" not in rep,
       "rc %s posts %r note %r" % (rc, posts, note))

    # S2
    recs2 = {"SPX": shadow({"HUNT_OR_EM": rule()}), "QQQ": shadow({"HUNT_OR_EM": rule("GREEN", 1, 1, {"keep": 1})}),
             "CVX": shadow({"HUNT_OR_EM": rule(), "PARK_SMA50": rule()})}
    rc, posts, rep = run("park", D0104, recs2)
    t = line(posts)
    ck("S2", rc == 0 and posts and posts[0][0] == "info" and "RED" not in t
       and "PARK_SMA50 retired (OTV5 r245), not tested" in t and "HUNT_OR_EM 1 rows on 1 box(es) (keep 1)" in t,
       "rc %s %r" % (rc, t))

    # S3
    base = replay_1231()
    cases = {}
    r = dict(base, SPX=shadow({"HUNT_OR_EM": rule("RED", dec=3), "PARK_SMA50": rule()}))
    cases["hunt RED"] = (run("park", D1231, r), "SPX HUNT_OR_EM: 3 decisions, 0 rows")
    r = dict(base, SPX=shadow({"HUNT_OR_EM": rule("GREEN", 2, 2, {"unknown": 2}), "PARK_SMA50": rule()}))
    cases["unknown"] = (run("park", D1231, r), "HUNT_OR_EM: all 2 rows unknown")
    r = {k: v for k, v in base.items() if k != "UNH"}
    cases["no status"] = (run("park", D1231, r, states={s: "running" for s in BOXES}), "UNH: no SHADOW_STATUS")
    st = {s: "running" for s in BOXES}
    st["TSLA"] = "stopped"
    cases["stopped"] = (run("park", D1231, base, states=st), "TSLA: EC2 stopped")
    cases["none"] = (run("park", D1231, {}, states={"AMZN": "running"}), "no box answered")
    bad = {k: v[1] for k, v in cases.items()
           if not (v[0][0] == 1 and v[0][1] and v[0][1][0][0] == "critical" and v[1] in v[0][1][0][1])}
    ck("S3", not bad, "not red/critical: %s" % {k: line(cases[k][0][1])[-160:] for k in bad})

    # S4
    rc_h, p_h, rep_h = run("hunt", D0104, dict(replay_1231(), AMZN=shadow(
        {"HUNT_OR_EM": rule("GREEN", 2, 2, {"keep": 1, "would_skip": 1}), "PARK_SMA50": rule("RED", dec=5)})))
    rc_hr, p_hr, _r = run("hunt", D0104, dict(replay_1231(), SPX=shadow(
        {"HUNT_OR_EM": rule("RED", dec=4), "PARK_SMA50": rule("RED", dec=5)})))
    rc_b, p_b, _r = run("hunt", D0104, replay_1231(), bars=lambda d, s: (["SPX: raw/candles daily missing"], [], []))
    ck("S4", rc_h == 0 and p_h[0][0] == "info" and "RED" not in line(p_h)
       and "HUNT_OR_EM 2 rows on 1 box(es) (keep 1 would_skip 1)" in line(p_h) and "PARK_SMA50 RED" not in rep_h
       and rc_hr == 1 and p_hr[0][0] == "critical" and "SPX HUNT_OR_EM: 4 decisions" in line(p_hr)
       and "PARK_SMA50:" not in line(p_hr)
       and rc_b == 1 and p_b[0][0] == "critical" and "daily candles RED 1" in line(p_b),
       "hunt %r | hunt red %r | bars %r" % (line(p_h)[-120:], line(p_hr)[-120:], line(p_b)[-120:]))

    # S5
    rc5, p5, _r = run("park", D1230, replay_1231())
    park = {"AMZN": shadow({"HUNT_OR_EM": rule(), "PARK_SMA50": rule("GREEN", 2, 2, {"keep": 1, "would_skip": 1})}),
            "SPX": shadow({"HUNT_OR_EM": rule(), "PARK_SMA50": rule("GREEN", 2, 2, {"keep": 2})})}
    rc5g, p5g, _r = run("park", D1230, park)
    ck("S5", rc5 == 1 and p5[0][0] == "critical" and "CVX PARK_SMA50: 39 decisions, 0 rows" in line(p5)
       and "retired" not in line(p5)
       and rc5g == 0 and "PARK_SMA50 4 rows on 2 box(es)" in line(p5g)
       and "PARK equity keep 1 would_skip 1, index keep 2" in line(p5g) and "retired" not in line(p5g),
       "12-30 %r | split %r" % (line(p5)[-160:], line(p5g)))

    # S6
    src = open(os.path.join(ROOT, "tools", "morning_check.py"), encoding="utf-8").read()
    hdr = src.split('"""', 2)[1]
    v110 = [ln for ln in hdr.splitlines() if ln.startswith("v1.10")]
    ck("S6", getattr(M, "RETIRED_RULES", None) == {"PARK_SMA50": ("2026-12-31", "OTV5 r245")}
       and M.rule_retired("HUNT_OR_EM", "2099-01-01") is None and M.rule_retired("PARK_SMA50", D1230) is None
       and M.rule_retired("PARK_SMA50", D1231) == "OTV5 r245" and M.__version__ == "1.10"
       and "morning_check.py — v1.10" in hdr and len(v110) == 1
       and re.match(r"^v1\.10 +2027-01-01 +dtp r642 / MCHK\.2", v110[0]) and "OTV5 r245" in hdr.split("v1.9")[0],
       "RETIRED_RULES %r version %r v1.10 line %r" % (getattr(M, "RETIRED_RULES", None), M.__version__, v110))

    # S7
    otv5 = os.environ.get("DTP_OTV5_TREE", os.path.expanduser("~/OTV5"))
    pp = os.path.join(otv5, "strategy", "park_plan.py")
    if not os.path.exists(pp):
        print("  S7   SKIP  no OTV5 tree at %s" % otv5)
    else:
        code = "\n".join(ln.split("#", 1)[0] for ln in open(pp, encoding="utf-8").read().splitlines())
        calls = re.findall(r"record_park\s*\(", code)
        writers = []
        for dp, _dn, fns in os.walk(os.path.join(otv5, "strategy")):
            for fn in fns:
                if fn.endswith(".py") and fn != "shadow_rules.py":
                    body = open(os.path.join(dp, fn), encoding="utf-8").read()
                    if re.search(r"record_park\s*\(|shadow_park_sma50", body):
                        writers.append(fn)
        ck("S7", not calls and "park_rules" in code and not [w for w in writers if w != "park_plan.py"],
           "record_park calls in park_plan %d, other writers %s" % (len(calls), writers))
except Exception as exc:                                                    # noqa: BLE001
    ck("CRASH", False, "%s: %s" % (type(exc).__name__, exc))

print()
if FAILS:
    print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
    sys.exit(1)
print("GREEN — the 11:10 park run no longer tests PARK_SMA50 (retired in OTV5 r245) and says so; every other morning "
      "test still goes red (%d checks)" % len(RAN))
