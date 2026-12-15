#!/usr/bin/env python3
"""
day_trader_pro/tests/check_candles_full_daily.py  v1.0
v1.0  2026-12-13  dtp REC-20261206-2 (operator-approved 2026-12-12; OTVpro finding C2) — new. Pins
      tools/candles_full_daily.py v1.0: raw/candles_full daily bars are split-adjusted except the CLOSE of the last
      pre-split session; the control-side reader finds and re-adjusts it (the S3 objects stay unadjusted). Fixtures
      only: the real NVDA / NFLX bars around their splits as the warehouse holds them; no S3, no network, stdlib only.
      BORN RED on c4a68a0 (no tool: every check).

  C1   NVDA 2024-06-04..06-12 (the warehouse's own numbers): exactly one fix, 2024-06-07, rule A, field close,
       ratio 10, 1208.65 -> 120.865; no other session touched; open / high / low / volume of that bar unchanged
  C2   NFLX 2025-11-11..11-19: exactly one fix, 2025-11-14 close 1112.6 -> 111.26, ratio 10 (10:1, from the numbers:
       1112.6 / sqrt(115.46 * 110.37) = 9.86, nearest candidate 10)
  C3   a REAL 8% gap (close +8% and holds) and an 8% one-day spike that reverses are NOT flagged; neither is a 2x day
       whose close equals its high, nor a +60% / -40% earnings session, nor the real VIX 2024-12-16..12-20 (the 12-18
       FOMC spike: open 15.57, high 28.32, low 14.82, close 27.62; neighbours 15.87 / 24.09 disagree), which v1.0's
       first build flagged as 2:1 / 1:2 in the live --check
  C4   rule B: a whole session on the pre-split basis (O/H/L/C x4 against agreeing neighbours) -> one fix, ratio 4,
       prices / 4, vwap / 4, volume x 4
  C5   reverse split: a close at 1/10 of its bar (outside the bar's range, 1:10) -> ratio 0.1, close x 10
  C6   the last session (one neighbour): an unadjusted close is still found by the in-bar reference
  C7   neighbours that disagree (a real level shift either side) never make a rule-B fix
  C8   match_ratio: tolerance 0.10 in ln; 9.86 -> 10, 1.08 -> None, 1.0 -> None (no split), 7.0 -> None, 0.1 -> 0.1
  C9   parse_csv drops the zero placeholder rows, keys bars on the UTC date and keeps the latest pulled_at for a day
       seen twice; pick_pull takes the newest full pull over a newer `_recent`, and a `_recent` only when alone
  C10  --check: exit 1 naming each unadjusted session ("UNADJUSTED NVDA 2024-06-07 split 10:1"), exit 0 on a clean
       series, exit 2 on a read failure (load stubbed, offline); the docstring says the S3 objects stay unadjusted
"""
import contextlib
import io
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
FAILS, RAN = [], []


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg[:400]}")
    if not ok:
        FAILS.append(n)


try:
    import candles_full_daily as CF
    ERR = ""
except Exception as e:                       # noqa: BLE001 — absent on the base: every check is red
    CF, ERR = None, "%s: %s" % (type(e).__name__, e)


def bars(spec):
    return [dict(day=d, open=o, high=h, low=l, close=c, volume=v, vwap=w) for d, o, h, l, c, v, w in spec]


# raw/candles_full/interval=1d/sym=NVDA/pulled=2026-12-12_swingu.csv.gz (identical in pulled=2026-11-08)
NVDA = bars([
    ("2024-06-04", 115.72, 116.6, 114.04, 116.44, 178055920.0, 115.2636),
    ("2024-06-05", 118.35, 122.45, 117.47, 122.44, 213387880.0, 120.3634),
    ("2024-06-06", 124.09, 125.59, 118.32, 120.94, 295212030.0, 120.9627),
    ("2024-06-07", 119.79, 121.69, 118.02, 1208.65, 187951860.0, 120.0168),
    ("2024-06-10", 120.35, 123.1, 117.01, 121.65, 185921384.0, 121.1277),
    ("2024-06-11", 121.77, 122.87, 118.74, 120.91, 132064254.0, 120.8134),
    ("2024-06-12", 123.05, 126.88, 122.57, 125.27, 168481459.0, 125.2608)])
# raw/candles_full/interval=1d/sym=NFLX/pulled=2026-11-08.csv.gz
NFLX = bars([
    ("2025-11-11", 111.88, 113.92, 111.28, 113.66, 14836220.0, 113.0175),
    ("2025-11-12", 113.82, 116.43, 112.83, 115.75, 19552580.0, 115.0370),
    ("2025-11-13", 115.74, 116.73, 114.57, 115.46, 18731850.0, 115.4333),
    ("2025-11-14", 114.33, 114.33, 110.72, 1112.6, 22784150.0, 111.9436),
    ("2025-11-17", 110.75, 111.85, 109.55, 110.37, 13417768.0, 110.5695),
    ("2025-11-18", 110.19, 115.25, 109.2, 114.05, 22938747.0, 113.0518),
    ("2025-11-19", 112.93, 113.34, 108.61, 109.96, 16369717.0, 110.3891)])


def flat(n, px=100.0, start=1):
    return [dict(day="2025-03-%02d" % (start + i), open=px, high=px * 1.01, low=px * 0.99, close=px,
                 volume=1e6, vwap=px) for i in range(n)]


def main():
    print("CHECK CANDLES_FULL DAILY (REC-20261206-2)")
    if CF is None:
        for n in ["C%d" % i for i in range(1, 11)]:
            ck(n, False, "tools/candles_full_daily.py missing: " + ERR)
        print("FAILED: " + " ".join(FAILS))
        return 1

    # C1
    new, fx = CF.readjust(NVDA)
    ok = (len(fx) == 1 and fx[0]["day"] == "2024-06-07" and fx[0]["rule"] == "A" and fx[0]["fields"] == ["close"]
          and fx[0]["ratio"] == 10.0 and abs(new[3]["close"] - 120.865) < 1e-9
          and all(new[3][f] == NVDA[3][f] for f in ("open", "high", "low", "volume", "vwap"))
          and all(new[i] == NVDA[i] for i in range(len(NVDA)) if i != 3) and NVDA[3]["close"] == 1208.65)
    ck("C1", ok, "fixes=%s" % [(f["day"], f["rule"], f["fields"], f["ratio"]) for f in fx])

    # C2
    new, fx = CF.readjust(NFLX)
    est = 1112.6 / math.sqrt(115.46 * 110.37)
    ok = (len(fx) == 1 and fx[0]["day"] == "2025-11-14" and fx[0]["fields"] == ["close"] and fx[0]["ratio"] == 10.0
          and abs(new[3]["close"] - 111.26) < 1e-9 and 9.8 < est < 9.9)
    ck("C2", ok, "ratio from the numbers %.2f; fixes=%s" % (est, [(f["day"], f["ratio"]) for f in fx]))

    # C3
    gap = flat(6)
    for b in gap[3:]:
        b.update(open=108.0, high=109.0, low=107.0, close=108.0, vwap=108.0)
    spike = flat(5)
    spike[2].update(open=100.0, high=108.5, low=99.5, close=108.0)
    dbl = flat(5)
    dbl[2].update(open=50.0, high=100.0, low=50.0, close=100.0)
    for b in dbl[3:]:
        b.update(open=100.0, high=101.0, low=99.0, close=100.0)
    for b in dbl[:2]:
        b.update(open=50.0, high=50.5, low=49.5, close=50.0)
    earn = flat(5)
    earn[2].update(open=150.0, high=165.0, low=148.0, close=160.0)
    earn[3].update(open=100.0, high=101.0, low=95.0, close=96.0)
    vix = bars([("2024-12-16", 14.37, 14.69, 13.99, 14.69, None, None),
                ("2024-12-17", 14.98, 15.94, 14.78, 15.87, None, None),
                ("2024-12-18", 15.57, 28.32, 14.82, 27.62, None, None),
                ("2024-12-19", 21.61, 24.12, 20.16, 24.09, None, None),
                ("2024-12-20", 24.14, 26.51, 17.82, 18.36, None, None)])
    hits = {k: CF.find_unadjusted(v) for k, v in (("gap", gap), ("spike", spike), ("2x", dbl), ("earn", earn),
                                                  ("vix", vix))}
    ck("C3", not any(hits.values()), "hits=%s" % {k: [f["day"] for f in v] for k, v in hits.items() if v})

    # C4
    s = flat(5)
    s[2].update(open=400.0, high=404.0, low=396.0, close=401.0, vwap=400.0, volume=250000.0)
    new, fx = CF.readjust(s)
    ok = (len(fx) == 1 and fx[0]["rule"] == "B" and fx[0]["ratio"] == 4.0 and new[2]["open"] == 100.0
          and new[2]["close"] == 100.25 and new[2]["vwap"] == 100.0 and new[2]["volume"] == 1e6)
    ck("C4", ok, "fixes=%s new=%s" % ([(f["rule"], f["ratio"], f["fields"]) for f in fx], new[2]))

    # C5
    s = flat(5)
    s[2]["close"] = 10.0
    new, fx = CF.readjust(s)
    ok = len(fx) == 1 and fx[0]["ratio"] == 0.1 and abs(new[2]["close"] - 100.0) < 1e-9 and CF.ratio_label(0.1) == "1:10"
    ck("C5", ok, "fixes=%s" % [(f["fields"], f["ratio"]) for f in fx])

    # C6
    s = flat(4)
    s[-1]["close"] = 500.0
    fx = CF.find_unadjusted(s)
    ck("C6", len(fx) == 1 and fx[0]["day"] == s[-1]["day"] and fx[0]["ratio"] == 5.0,
       "fixes=%s" % [(f["day"], f["ratio"]) for f in fx])

    # C7
    s = flat(5)
    s[2].update(open=200.0, high=202.0, low=198.0, close=200.0)
    for b in s[3:]:
        b.update(open=400.0, high=404.0, low=396.0, close=400.0)
    fx = CF.find_unadjusted(s)
    ck("C7", not [f for f in fx if f["rule"] == "B"], "fixes=%s" % [(f["day"], f["rule"]) for f in fx])

    # C8
    m = [CF.match_ratio(x) for x in (9.86, 1.08, 1.0, 7.0, 0.1)]
    ck("C8", m == [10.0, None, None, None, 0.1] and CF.TOL_LN == 0.10, "got %s" % m)

    # C9
    hdr = "event_symbol,time,open,high,low,close,volume,vwap,pulled_at\n"
    txt = hdr + ("X{=d},1672531200000,0,0,0,0,,,2026-11-09T01:00:00\n"
                 "X{=d},1717718400000,1,2,0.5,1.5,10,1.2,2026-11-09T01:00:00\n"
                 "X{=d},1717718400000,1,2,0.5,1.7,10,1.2,2026-12-12T01:00:00\n"
                 "X{=d},1717632000000,1,2,0.5,1.4,10,1.2,2026-11-09T01:00:00\n")
    rows = CF.parse_csv(txt)
    p = "raw/candles_full/interval=1d/sym=X/pulled="
    ok = ([r["day"] for r in rows] == ["2024-06-06", "2024-06-07"] and rows[1]["close"] == 1.7
          and CF.pick_pull([p + "2026-11-08.csv.gz", p + "2026-12-11_recent.csv.gz", p + "2026-12-12_swingu.csv.gz",
                            p + "2026-12-13_recent.csv.gz"]) == p + "2026-12-12_swingu.csv.gz"
          and CF.pick_pull([p + "2026-12-11_recent.csv.gz"]) == p + "2026-12-11_recent.csv.gz"
          and CF.pick_pull([]) is None)
    ck("C9", ok, "days=%s" % [(r["day"], r["close"]) for r in rows])

    # C10
    real = CF.load

    def run(args, fake):
        CF.load = fake
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = CF.main(args)
        finally:
            CF.load = real
        return rc, buf.getvalue()

    def boom(sym, s3=None):
        raise RuntimeError("no S3 in the gate")
    r1, o1 = run(["--check", "NVDA"], lambda sym, s3=None: (p + "2026-12-12_swingu.csv.gz", NVDA))
    r2, o2 = run(["--check", "Q"], lambda sym, s3=None: (p + "2026-11-08.csv.gz", flat(5)))
    r3, o3 = run(["--check", "Z"], boom)
    doc = CF.__doc__ or ""
    ok = (r1 == 1 and "UNADJUSTED NVDA 2024-06-07 split 10:1" in o1 and r2 == 0 and "OK" in o2 and r3 == 2
          and "READ FAILED" in o3 and "S3 objects STAY UNADJUSTED" in doc and "box-side fix (capture_all) is NOT built" in doc)
    ck("C10", ok, "rc %s/%s/%s: %s" % (r1, r2, r3, o1.strip()[:160]))

    print(("ALL PASS (%d)" % len(RAN)) if not FAILS else "FAILED: " + " ".join(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
