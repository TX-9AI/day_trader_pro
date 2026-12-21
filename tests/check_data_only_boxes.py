#!/usr/bin/env python3
"""
day_trader_pro/tests/check_data_only_boxes.py  v1.0
v1.0  2026-12-21  dtp r617 / BOXF.10 — new. A DATA-ONLY BOX IS OFF THE TRADING REPORTS AND NOWHERE ELSE. The operator,
      2026-12-21: "Consider culling SOFI. We added it to test order fills on a cheap stock. Not to actually day trade
      it." / "I agree": SOFI stops trading (OTV5 r210 box flags), comes off the trading roster and the daily brief, keeps
      its tag, wakes for data and hosts the nightly chain snapshot (r614); its history stays.

  B1  THE DECLARATION: config.DATA_ONLY_BOXES == {"SOFI": "2026-12-21"}; data_only_on is day-aware (False on 12-18,
      True on 12-21 and with no day); trading_boxes(UNIVERSE, 12-21) is the eight, order kept, and on 12-18 all nine;
      UNIVERSE still holds SOFI (nine); SOFI is not in RETIRED_BOXES
  B2  THE DAILY BRIEF'S ROSTER: daily_brief.fleet_roster on 2026-12-21 over a tag file holding SPX QQQ SOFI CVX leaves
      SOFI out and names it ("data-only, not charted: SOFI"); a day SOFI traded keeps it; 2026-12-18 reads as before
      (SOFI charted). Run under the daily brief's venv; SKIP when that venv is absent
  B3  BRIEF_SIGINT: PANEL is the eight trading names (SOFI out), so a SOFI call reads "(not traded)"
  B4  WAKE, DATA AND CHAIN UNTOUCHED: no module but config.py, tools/daily_brief.py and tools/brief_sigint.py reads
      DATA_ONLY_BOXES / data_only_on / trading_boxes (the wake, the bake, the close, the harvest, the backfill, the S3
      sweep, the coverage, the dxlink assignment, the study dispatch, the chain capture never do); chain_capture_ctl's
      BOX is still SOFI and its universe still lists SOFI
  B5  HISTORY KEPT: s3_sweep protects SOFI's objects; strategy_registry still lists SOFI in TEST_BOXES with its
      OTV5_SINCE day (its lineage and its rows stay)
  B6  NOT A KNOB: no module reads a data-only list from the environment; the table is code (a land changes it)
Born red on r614 (5b0fe80): no DATA_ONLY_BOXES (B1-B3 fail).
Run:  venv/bin/python tests/check_data_only_boxes.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tools"))
BRIEF_PY = "/home/ubuntu/venvs/daily_brief/bin/python"
EIGHT = ["SPX", "QQQ", "GOOGL", "AMZN", "TSLA", "NFLX", "UNH", "CVX"]
READERS = {"config.py", "tools/daily_brief.py", "tools/brief_sigint.py"}
FAILED = []


def ck(name, ok, detail=""):
    print("  %-3s %s  %s" % (name, "PASS" if ok else "FAIL", "" if ok else detail))
    if not ok:
        FAILED.append(name)


def main():
    try:
        import config as C
    except Exception as exc:                                    # noqa: BLE001
        print("NOT RUN — config did not import: %s" % exc)
        return 2
    print("check_data_only_boxes")
    do = getattr(C, "DATA_ONLY_BOXES", None)
    on, tb = getattr(C, "data_only_on", None), getattr(C, "trading_boxes", None)

    # B1
    try:
        ok = (do == {"SOFI": "2026-12-21"} and on is not None and tb is not None
              and not on("SOFI", "2026-12-18") and on("SOFI", "2026-12-21") and on("sofi", "2027-01-04") and on("SOFI")
              and not on("QQQ", "2026-12-21")
              and tb(C.UNIVERSE, "2026-12-21") == EIGHT and tb(C.UNIVERSE, "2026-12-18") == EIGHT + ["SOFI"]
              and list(C.UNIVERSE) == EIGHT + ["SOFI"] and "SOFI" not in C.RETIRED_BOXES)
        ck("B1", ok, "DATA_ONLY_BOXES=%r UNIVERSE=%r" % (do, C.UNIVERSE))
    except Exception as e:                                      # noqa: BLE001
        ck("B1", False, "%s: %s" % (type(e).__name__, e))

    # B2
    if not os.path.exists(BRIEF_PY):
        ck("B2", True, "")
        print("      (SKIP: no daily brief venv on this host)")
    else:
        tmp = tempfile.mkdtemp(prefix="check_data_only_boxes_")
        lf = os.path.join(tmp, "last_tagged_fleet.json")
        with open(lf, "w") as fh:
            json.dump({"saved_at": "2026-12-21T14:15:00+00:00", "tag": "Project=x",
                       "boxes": {"SPX": {}, "QQQ": {}, "SOFI": {}, "CVX": {}}}, fh)
        script = os.path.join(tmp, "b2.py")
        with open(script, "w") as fh:
            fh.write("import sys, json\nsys.path.insert(0, %r)\nimport daily_brief as DB\nDB.NTW.BOTLOG_DIR = %r\n"
                     "print(json.dumps([DB.fleet_roster('2026-12-21', []), DB.fleet_roster('2026-12-21', ['SOFI']),"
                     " DB.fleet_roster('2026-12-18', [])]))\n" % (os.path.join(REPO, "tools"), os.path.join(tmp, "bl")))
        env = dict(os.environ, MPLCONFIGDIR=os.path.join(tmp, "mpl"), DTP_LAST_FLEET_PATH=lf)
        pr = subprocess.run([BRIEF_PY, script], capture_output=True, text=True, timeout=300, env=env, cwd=tmp)
        try:
            a, b, c = json.loads(pr.stdout.strip().splitlines()[-1])
            ok = (a[0] == ["SPX", "QQQ", "CVX"] and "data-only, not charted: SOFI" in a[1]
                  and b[0] == ["SPX", "QQQ", "CVX", "SOFI"] and "data-only" not in b[1]
                  and c[0] == ["SPX", "QQQ", "CVX", "SOFI"] and "data-only" not in c[1])
            ck("B2", ok, json.dumps([a, b, c]))
        except Exception as e:                                  # noqa: BLE001
            ck("B2", False, "%s: %s %s" % (type(e).__name__, pr.stdout[-300:], pr.stderr[-600:]))

    # B3
    try:
        import brief_sigint as BS
        ck("B3", BS.PANEL == set(EIGHT), "PANEL=%r" % sorted(BS.PANEL))
    except Exception as e:                                      # noqa: BLE001
        ck("B3", False, "%s: %s" % (type(e).__name__, e))

    # B4
    rx = re.compile(r"DATA_ONLY_BOXES|data_only_on|trading_boxes")
    hits = []
    for dp, dn, fn in os.walk(REPO):
        dn[:] = [d for d in dn if d not in (".git", "__pycache__", "venv", ".venv", "tests", "data", "logs", "reports",
                                            "trades", "ohlc", "var")]
        for f in fn:
            if f.endswith((".py", ".sh")):
                rel = os.path.relpath(os.path.join(dp, f), REPO)
                if rel not in READERS and rx.search(open(os.path.join(dp, f), encoding="utf-8", errors="replace").read()):
                    hits.append(rel)
    try:
        src = open(os.path.join(REPO, "tools", "chain_capture_ctl.py"), encoding="utf-8").read()
        uni = open(os.path.join(REPO, "tools", "chain_capture", "universe_roster.txt"), encoding="utf-8").read().split()
        chain_ok = bool(re.search(r'^BOX = "SOFI"$', src, re.M)) and "SOFI" in uni
    except OSError as e:
        chain_ok, uni = False, str(e)
    ck("B4", not hits and chain_ok, "readers outside the reports: %s; chain ok=%s %s" % (hits, chain_ok, uni))

    # B5
    try:
        import s3_sweep as SW
        import strategy_registry as SR
        ok = (SW._is_protected("SOFI") and "SOFI" in SR.TEST_BOXES and "SOFI" in SR.OTV5_SINCE)
        ck("B5", ok, "protected=%s TEST_BOXES=%r" % (SW._is_protected("SOFI"), SR.TEST_BOXES))
    except Exception as e:                                      # noqa: BLE001
        ck("B5", False, "%s: %s" % (type(e).__name__, e))

    # B6
    envrx = re.compile(r"(environ|getenv)[^\n]*(DATA_ONLY|data_only)")
    ehits = []
    for dp, dn, fn in os.walk(REPO):
        dn[:] = [d for d in dn if d not in (".git", "__pycache__", "venv", ".venv", "tests")]
        for f in fn:
            if f.endswith((".py", ".sh")) and envrx.search(open(os.path.join(dp, f), encoding="utf-8",
                                                                 errors="replace").read()):
                ehits.append(os.path.relpath(os.path.join(dp, f), REPO))
    ck("B6", not ehits, "env reads: %s" % ehits)

    if FAILED:
        print("RED — %d failed: %s" % (len(FAILED), " ".join(FAILED)))
        return 1
    print("GREEN — SOFI is off the trading reports from 2026-12-21 and nowhere else: the wake, data, chain capture and "
          "its history are untouched (B1-B6)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
