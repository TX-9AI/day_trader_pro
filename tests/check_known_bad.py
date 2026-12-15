#!/usr/bin/env python3
"""
day_trader_pro/tests/check_known_bad.py — v1.0
v1.0  2026-12-13  dtp r612 / RPT.35 (REC-20261203-8) — new. known_bad.py v1.0 and eod_conductor_v2 v2.23: a flagged
      known-bad row holds the conductor's two report steps (never the close) until it is resolved and released.
      Offline: a temp store, the close's steps stubbed; no box, no S3, no notify.

  KB1  the store: a flag is open; a resolve closes it; a re-flag after the resolve reopens it; a malformed line is
       skipped and counted
  KB2  a resolve of a trade id with no open flag is refused (LookupError; CLI rc 3); a flag without a reason is rc 2
  KB3  release: refused while a flag is open (runner never called), refused when nothing was held, runs the runner
       exactly once when held + resolved (rc 0, "released" recorded), a second release is refused
  KB4  a runner that raises -> rc 4 and the release may be retried (only rc 0 counts as released)
  KB5  _run_close with an open flag for today: run_reports is NOT called, REPORTS HELD is logged, a "held" event names
       the row, the notify carries "REPORTS HELD" and the release command, the rc is the close's (0, nothing HELD UP)
  KB6  _run_close with no flag (or only resolved ones): run_reports is called once, with today's date
  KB7  a dry run reads no flag and runs no report
  KB8  run_reports holds pnl_s3.collect then eod_analysis.run, in that order, and _run_close calls neither directly
BORN RED on c4a68a0 (r610): known_bad.py does not exist and eod_conductor_v2 v2.22 has no run_reports.

Run:  python3 tests/check_known_bad.py
"""
import contextlib
import io
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

_fails, _n = [], [0]


def ck(cid, ok, detail=""):
    _n[0] += 1
    print(("  PASS  " if ok else "  FAIL  ") + cid + (f"   [{detail}]" if detail and not ok else ""))
    if not ok:
        _fails.append(cid)


DAY = "2026-10-27"


def main() -> int:
    try:
        import known_bad as K
        import eod_conductor_v2 as C
    except Exception as exc:                                    # noqa: BLE001
        print(f"  FAIL  import: {exc}")
        print("FAILED: KB1 KB2 KB3 KB4 KB5 KB6 KB7 KB8")
        return 1

    with tempfile.TemporaryDirectory() as tmp:
        st = os.path.join(tmp, "kb")
        K.flag(DAY, "cvx", "006f6eca", "EOD.3 booked at intrinsic 1.25", store=st)
        o1 = [f["trade_id"] for f in K.open_flags(DAY, store=st)]
        K.resolve(DAY, "006f6eca", "corrected to 4.28 on the box and in the warehouse", store=st)
        o2 = K.open_flags(DAY, store=st)
        K.flag(DAY, "CVX", "006f6eca", "still wrong", store=st)
        o3 = [f["trade_id"] for f in K.open_flags(DAY, store=st)]
        with open(os.path.join(st, f"{DAY}.jsonl"), "a") as f:
            f.write("not json\n{\"no_event\": 1}\n")
        s = K.state(DAY, store=st)
        ck("KB1", o1 == ["006f6eca"] and o2 == [] and o3 == ["006f6eca"] and s["malformed"] == 2
           and K.state(DAY, store=st)["open"][0]["symbol"] == "CVX", f"{o1} {o2} {o3} {s['malformed']}")

        st2 = os.path.join(tmp, "kb2")
        try:
            K.resolve(DAY, "nope", "x", store=st2)
            refused = False
        except LookupError:
            refused = True
        K.STORE_DIR, saved = st2, K.STORE_DIR
        with contextlib.redirect_stdout(io.StringIO()):
            rc_cli = K.main(["resolve", DAY, "nope", "x"])
            rc_bad = K.main(["flag", DAY, "CVX", "t1", "  "])
        K.STORE_DIR = saved
        ck("KB2", refused and rc_cli == 3 and rc_bad == 2, f"{refused} {rc_cli} {rc_bad}")

        st3 = os.path.join(tmp, "kb3")
        calls = []
        run = calls.append
        K.flag(DAY, "CVX", "a1", "bad", store=st3)
        with contextlib.redirect_stdout(io.StringIO()):
            r_open = K.release(DAY, runner=run, store=st3)
            K.resolve(DAY, "a1", "fixed", store=st3)
            r_noheld = K.release(DAY, runner=run, store=st3)
            K.mark_held(DAY, ["a1"], store=st3)
            r_ok = K.release(DAY, runner=run, store=st3)
            r_again = K.release(DAY, runner=run, store=st3)
        ck("KB3", (r_open, r_noheld, r_ok, r_again) == (3, 3, 0, 3) and calls == [DAY]
           and K.state(DAY, store=st3)["released"], f"{(r_open, r_noheld, r_ok, r_again)} {calls}")

        st4 = os.path.join(tmp, "kb4")
        K.mark_held(DAY, [], store=st4)

        def boom(_d):
            raise RuntimeError("s3 down")
        with contextlib.redirect_stdout(io.StringIO()):
            r_fail = K.release(DAY, runner=boom, store=st4)
            r_retry = K.release(DAY, runner=lambda d: None, store=st4)
        ck("KB4", r_fail == 4 and r_retry == 0, f"{r_fail} {r_retry}")

        # KB5-KB7 — the conductor, every step of the close stubbed
        class A:
            settle = 0
            no_takedown = False

        def drive(store, dry=False):
            seen = {"reports": [], "notify": []}
            saved = {n: getattr(C, n) for n in ("stop_trading", "drain_and_verify", "copy_botlogs", "takedown",
                                                "run_reports", "_notify")}
            C.stop_trading = lambda s, d: None
            C.drain_and_verify = lambda s, d: {x: {"verdict": "OK"} for x in s}
            C.copy_botlogs = lambda s, day, d: None
            C.takedown = lambda res, d, en, botlogs=None: (sorted(res), [])
            C.run_reports = lambda day: seen["reports"].append(day)
            C._notify = lambda m: seen["notify"].append(m)
            K.STORE_DIR, ks = store, K.STORE_DIR
            out = io.StringIO()
            try:
                with contextlib.redirect_stdout(out):
                    rc = C._run_close(["CVX", "QQQ"], DAY, dry, A())
            finally:
                K.STORE_DIR = ks
                for n, v in saved.items():
                    setattr(C, n, v)
            return rc, seen, out.getvalue()

        st5 = os.path.join(tmp, "kb5")
        K.flag(DAY, "CVX", "006f6eca", "EOD.3 intrinsic", store=st5)
        rc, seen, log = drive(st5)
        held = [e for e in K.events(DAY, store=st5)[0] if e["event"] == "held"]
        ck("KB5", rc == 0 and seen["reports"] == [] and "HELD: 1 known-bad" in log
           and held and held[0]["trade_ids"] == ["006f6eca"]
           and any("REPORTS HELD" in m and f"known_bad.py release {DAY}" in m for m in seen["notify"]),
           f"rc={rc} reports={seen['reports']} held={held} notify={seen['notify'][:1]}")

        st6 = os.path.join(tmp, "kb6")
        rc6a, seen6a, _ = drive(st6)
        K.flag(DAY, "CVX", "z9", "bad", store=st6)
        K.resolve(DAY, "z9", "fixed", store=st6)
        rc6b, seen6b, _ = drive(st6)
        ck("KB6", rc6a == 0 and seen6a["reports"] == [DAY] and rc6b == 0 and seen6b["reports"] == [DAY],
           f"{seen6a['reports']} {seen6b['reports']}")

        rc7, seen7, _ = drive(st5, dry=True)
        ck("KB7", seen7["reports"] == [] and not any("REPORTS HELD" in m for m in seen7["notify"]),
           f"{seen7}")

    src = open(os.path.join(ROOT, "eod_conductor_v2.py"), encoding="utf-8").read()
    rr = src.split("def run_reports(", 1)[1].split("\ndef ", 1)[0] if "def run_reports(" in src else ""
    rc_body = src.split("def _run_close(", 1)[1].split("\ndef ", 1)[0]
    ck("KB8", rr and 0 < rr.find("pnl_s3.collect") < rr.find("eod_analysis.run(")
       and "pnl_s3" not in rc_body and "eod_analysis" not in rc_body and "run_reports(date)" in rc_body)

    print()
    if _fails:
        print("FAILED: " + " ".join(_fails))
        return 1
    print(f"ALL PASS ({_n[0]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
