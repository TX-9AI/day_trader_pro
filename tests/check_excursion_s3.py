#!/usr/bin/env python3
"""tests/check_excursion_s3.py — v1.0
THE EXCURSION REPORT READS ONE DAY FROM THE WAREHOUSE, WITH OR WITHOUT A LOCAL BUNDLE (excursion_report v4.0).

v1.0  2026-11-29 — dtp r588 / R5 of the Saturday brief 2026-11-28. The operator, 2026-11-28: "The Sunday work list &
      briefing recommendations are a yes". The brief's excursion line found no source for 11-25 or 11-27: control keeps
      no trades/<day>/ DBs, and the default path reads neither reports/warehouse/ nor S3.

  X1  --warehouse with reports/warehouse/fleet_trades_<day>.json present reads it and never asks S3; all 3 fixture
      trades are reported, the source line names the WAREHOUSE
  X2  with no local bundle it rebuilds the day from S3 (warehouse_reader.build, stubbed here: called ONCE, for that
      day), reports the same 3 trades, names s3, and writes no bundle into reports/warehouse/
  X3  an S3 failure exits 1 with a sentence naming the day and the S3 read, never a traceback
  X4  --warehouse with --since, or with --bundles-dir, is REFUSED (rc 2) before any read
  X5  the report lands on excursions_<day>_bundle_warehouse.txt (the nightly's warehouse name), never the local run's
      excursions_<day>.txt
  X6  CONTROL: the default path is unchanged - no DBs, no root bundle, a warehouse bundle present -> rc 1 "nothing
      collected" (test_eod_excursion_source A), and S3 is never asked

Drives excursion_report.main() in process (sys.argv set, SystemExit caught) with DTP_REPORTS_DIR in a scratch folder
and _s3_bundle replaced, so no network is touched. Born red on f334cfe at X1-X5 (no --warehouse there).
Run:  python3 tests/check_excursion_s3.py
"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FAILED = []
DAY = "2026-11-25"


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  — {detail}" if detail else ""))
    if not ok:
        FAILED.append(name.split()[0])


def trade(tid, sym, strat, entry, exitp, mfe, mae, reason):
    return {"trade_id": tid, "symbol": sym, "box": sym, "strategy": strat, "status": "closed",
            "entry_time": f"{DAY} 09:45:00", "exit_time": f"{DAY} 10:15:00", "mode": "paper",
            "entry_premium": entry, "exit_premium": exitp, "max_premium_seen": mfe, "min_premium_seen": mae,
            "contracts": 1, "pnl_usd": (exitp - entry) * 100.0, "paper_trade": 1, "exit_reason": reason,
            "setup_type": strat, "option_type": "call"}


ROWS = [trade("t1", "QQQ", "RunawayContinuation", 1.00, 1.80, 2.10, 0.85, "continuation_trail"),
        trade("t2", "SPX", "PARK", 0.80, 0.60, 1.05, 0.55, "max_loss_floor_25pct"),
        trade("t3", "TSLA", "RunawayContinuation", 0.40, 0.10, 0.52, 0.09, "max_loss_floor_25pct")]


def load(reports):
    os.environ["DTP_REPORTS_DIR"] = reports
    spec = importlib.util.spec_from_file_location("_er_x", os.path.join(ROOT, "excursion_report.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.TRADES_DIR = os.path.join(reports, "no_trades_here")
    return m


def run(m, *args):
    out, err = io.StringIO(), io.StringIO()
    old = sys.argv
    sys.argv = ["excursion_report.py", "--date", DAY] + list(args)
    rc = 0
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            m.main()
    except SystemExit as e:
        rc = e.code if isinstance(e.code, int) else 1
    except Exception as e:                                   # noqa: BLE001
        rc = "raised %s: %s" % (type(e).__name__, e)
    finally:
        sys.argv = old
    return rc, out.getvalue(), err.getvalue()


def main():
    tmp = tempfile.mkdtemp(prefix="check_excursion_s3_")
    try:
        calls = []

        def stub_ok(day):
            calls.append(day)
            return {"meta": {"date_et": day}, "trades": ROWS}, "s3://bucket/raw/trades/dt=%s/" % day

        def stub_never(day):
            calls.append(("UNEXPECTED", day))
            raise AssertionError("S3 asked")

        def stub_fail(day):
            calls.append(day)
            raise RuntimeError("NoCredentialsError: Unable to locate credentials")

        # X1 — a local warehouse bundle
        r1 = os.path.join(tmp, "x1")
        os.makedirs(os.path.join(r1, "warehouse"))
        with open(os.path.join(r1, "warehouse", f"fleet_trades_{DAY}.json"), "w") as fh:
            json.dump({"meta": {}, "trades": ROWS}, fh)
        try:
            m = load(r1)
            has = hasattr(m, "_s3_bundle")
            m._s3_bundle = stub_never
            rc1, o1, e1 = run(m, "--warehouse")
        except Exception as e:                               # noqa: BLE001
            has, rc1, o1, e1 = False, "load %s" % e, "", ""
        check("X1 --warehouse reads the local warehouse bundle and never asks S3",
              has and rc1 == 0 and "3 trade(s) with telemetry" in o1 and "WAREHOUSE" in o1 and not calls,
              f"rc={rc1} calls={calls} head={o1.splitlines()[0][:70] if o1 else e1.strip()[:90]!r}")

        # X2 — no local bundle: S3
        calls.clear()
        r2 = os.path.join(tmp, "x2")
        os.makedirs(r2)
        m = load(r2)
        m._s3_bundle = stub_ok
        rc2, o2, e2 = run(m, "--warehouse")
        check("X2 no local bundle -> the day rebuilt from S3 once, 3 trades, s3 named, no bundle written",
              rc2 == 0 and calls == [DAY] and "3 trade(s) with telemetry" in o2 and "s3://" in o2
              and not os.path.exists(os.path.join(r2, "warehouse", f"fleet_trades_{DAY}.json")),
              f"rc={rc2} calls={calls} src={[ln for ln in o2.splitlines() if ln.startswith('source:')][:1]}")

        # X3 — S3 failure
        calls.clear()
        r3 = os.path.join(tmp, "x3")
        os.makedirs(r3)
        m = load(r3)
        m._s3_bundle = stub_fail
        rc3, o3, e3 = run(m, "--warehouse")
        check("X3 an S3 failure exits 1 naming the day and the S3 read, no traceback",
              rc3 == 1 and DAY in e3 and "S3 read failed" in e3 and "Traceback" not in e3 + o3,
              f"rc={rc3} err={e3.strip()[:120]!r}")

        # X4 — refusals
        calls.clear()
        m = load(r2)
        m._s3_bundle = stub_ok
        rc4a, _o, e4a = run(m, "--warehouse", "--since", "2026-11-23")
        rc4b, _o, e4b = run(m, "--warehouse", "--bundles-dir", os.path.join(r2, "warehouse"))
        check("X4 --warehouse with --since or --bundles-dir is REFUSED (rc 2) before any read",
              rc4a == 2 and rc4b == 2 and "REFUSED" in e4a and not calls,
              f"rc={rc4a},{rc4b} calls={calls}")

        # X5 — the output file
        check("X5 the report lands on excursions_<day>_bundle_warehouse.txt, never excursions_<day>.txt",
              os.path.exists(os.path.join(r2, f"excursions_{DAY}_bundle_warehouse.txt"))
              and os.path.exists(os.path.join(r1, f"excursions_{DAY}_bundle_warehouse.txt"))
              and not os.path.exists(os.path.join(r2, f"excursions_{DAY}.txt"))
              and not os.path.exists(os.path.join(r1, f"excursions_{DAY}.txt")),
              f"x2 files={sorted(os.listdir(r2))}")

        # X6 — CONTROL: the default path
        calls.clear()
        m = load(r1)
        if hasattr(m, "_s3_bundle"):
            m._s3_bundle = stub_never
        rc6, o6, e6 = run(m)
        check("X6 CONTROL: no flag, no DBs, no root bundle -> rc 1 'nothing collected', S3 never asked",
              rc6 == 1 and "nothing collected for that day" in e6 and not calls,
              f"rc={rc6} calls={calls} err={e6.strip()[:80]!r}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("GREEN" if not FAILED else f"RED — {len(FAILED)} failed: {', '.join(FAILED)}")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
