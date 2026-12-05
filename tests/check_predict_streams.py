#!/usr/bin/env python3
# day_trader_pro/tests/check_predict_streams.py — v1.0
# v1.0 (2026-12-04) — dtp r602 / LOG.4 (OTV5 r179, REC-20261204-1; the operator, 2026-12-04: "Yes. We absolutely have
#   to leverage our predictive compute edge"). CONTROL KNOWS THE FOUR PREDICT-LOG STREAMS THE BOXES NOW PUSH.
#
#   C1  warehouse_cache.PUSH_DAY_FILED holds flush_series, forming_bar_series, tick_series, marks_read_series, and
#       forward_window() scans past the requested day for each (push_series files by the insert day)
#   C2  warehouse_coverage declares each as ("EVERY", "batch", <reason>) - an undeclared stream fails the board
#   C3  tools/warehouse_map MEANING names raw/<table> for each, written by push_series (the two derived ones ns=dseries)
#   C4  when OTV5 (DTP_OTV5_DIR, default ~/OTV5) carries utils/predict_log.py, its s3_push lists name all four - the
#       two halves agree (tests/check_forward_scan_series.py F1 is the full-list diff); NOT RUN before that land
# Born red on r593 (8b49390) at C1 C2 C3.  Run:  python3 tests/check_predict_streams.py
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
OTV5 = os.environ.get("DTP_OTV5_DIR", os.path.expanduser("~/OTV5"))
T4 = ("flush_series", "forming_bar_series", "tick_series", "marks_read_series")
FAILS = []


def check(name, ok, detail=""):
    print("  {:<4} {}  {}".format(name, "PASS" if ok else "FAIL", "" if ok else detail))
    if not ok:
        FAILS.append(name)


def main():
    try:
        import warehouse_cache as WC
        filed = set(getattr(WC, "PUSH_DAY_FILED", ()))
        fw = getattr(WC, "forward_window", None)
        fwd = {t: (fw(t, 1) if fw else 0) for t in T4}
        check("C1", set(T4) <= filed and all(v > 0 for v in fwd.values()),
              f"missing from PUSH_DAY_FILED: {sorted(set(T4) - filed)}; forward_window: {fwd}")
    except Exception as exc:                                    # noqa: BLE001
        check("C1", False, f"{type(exc).__name__}: {exc}")
    try:
        import warehouse_coverage as COV
        reg = None
        for name in dir(COV):
            v = getattr(COV, name)
            if isinstance(v, dict) and "quote_series" in v and "character_axis_sample" in v:
                reg = v
                break
        bad = {t: (reg or {}).get(t) for t in T4 if not (reg and isinstance(reg.get(t), tuple)
                                                         and reg[t][:2] == ("EVERY", "batch") and reg[t][2])}
        check("C2", reg is not None and not bad, f"registry found={reg is not None}; not EVERY/batch: {bad}")
    except Exception as exc:                                    # noqa: BLE001
        check("C2", False, f"{type(exc).__name__}: {exc}")
    try:
        sys.path.insert(0, os.path.join(REPO, "tools"))
        import warehouse_map as WM
        mean = getattr(WM, "MEANING", {})
        bad = []
        for t in T4:
            row = mean.get(f"raw/{t}")
            want = "push_series ns=dseries" if t in ("tick_series", "marks_read_series") else "push_series"
            if not row or not str(row[0]).startswith(want):
                bad.append((t, row))
        check("C3", not bad, f"MEANING rows missing / wrong writer: {bad}")
    except Exception as exc:                                    # noqa: BLE001
        check("C3", False, f"{type(exc).__name__}: {exc}")
    sp = os.path.join(OTV5, "warehouse", "s3_push.py")
    if not os.path.exists(os.path.join(OTV5, "utils", "predict_log.py")):
        print(f"  C4   NOT RUN  ({OTV5} has no utils/predict_log.py yet - OTV5 r179 not landed)")
    else:
        src = open(sp, encoding="utf-8").read()
        got = set()
        for name in ("SERIES_TABLES", "DERIVED_SERIES_TABLES"):
            m = re.search(name + r"\s*=\s*\((.*?)\)", src, re.S)
            if m:
                got |= set(re.findall(r'"([A-Za-z_0-9]+)"', m.group(1)))
        check("C4", set(T4) <= got, f"OTV5 s3_push lacks {sorted(set(T4) - got)}")
    print()
    if FAILS:
        print(f"RED — {len(FAILS)} check(s) failed: {' '.join(FAILS)}")
        return 1
    print("GREEN — all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
