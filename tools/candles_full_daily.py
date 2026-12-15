#!/usr/bin/env python3
"""
day_trader_pro/tools/candles_full_daily.py  v1.0
v1.0  2026-12-13  dtp REC-20261206-2 (operator-approved 2026-12-12; OTVpro finding C2) — new. THE WAREHOUSE'S DAILY
      BARS, SPLIT-CHECKED AND RE-ADJUSTED ON READ. raw/candles_full interval=1d (OTV5 tools/capture_all.py, DXLink
      `{=d,tho=true}`) is split-adjusted EXCEPT the CLOSE of the last pre-split session: NVDA 2024-06-07 close 1208.65
      (O/H/L 119.79 / 121.69 / 118.02, neighbour closes 120.94 / 121.65: 10:1) and NFLX 2025-11-14 close 1112.6
      (O/H/L 114.33 / 114.33 / 110.72, neighbour closes 115.46 / 110.37: 10:1). Its open, high, low, volume and vwap
      ARE adjusted. CONTROL CANNOT REWRITE S3 (read-only role; the box pusher writes it), so this is the control-side
      half: the S3 objects STAY UNADJUSTED; readers that load daily bars through load() / readjust() get them fixed,
      and `--check` names every unadjusted session (exit 1). The box-side fix (capture_all) is NOT built.

DETECTION (pure, offline: find_unadjusted / readjust). Split ratios R in SPLIT_RATIOS (2 3 4 5 8 10 15 20) and their
reverses 1/R. A ratio x "matches" R when |ln x - ln R| <= TOL_LN (0.10, about +-10.5%; the nearest two candidates,
8 and 10, are ln 1.25 = 0.223 apart, so a match is never ambiguous; a real 8% gap is ln 1.08 = 0.077 from 1 and
0.62 from 2, never a match).
  Rule A, one field: a price field (open / high / low / close) that lies FAR OUTSIDE the range of the bar's other
         three fields (at least OUTSIDE_LN = ln 2 - TOL_LN, about 1.81x, above their max or below their min: the VIX
         2024-12-18 FOMC bar, high 28.32 over a 15.57 open, is 1.03x beyond its close and never matches) and whose
         ratio to the reference level matches R. The
         reference is the geometric mean of the previous and next sessions' closes when both exist and agree
         (|ln(next/prev)| <= NEIGHBOUR_LN, 0.25), else the median of the bar's other three fields. Fix: that field
         divided by R. Volume is left alone (a one-field defect means the rest of the bar is adjusted, as observed).
  Rule B, whole bar: every one of open / high / low / close matches the same R against the agreeing neighbours'
         reference (a whole session left on the pre-split basis). Fix: open / high / low / close / vwap divided by R
         and volume multiplied by R (volume inverse).
The first and last sessions have one neighbour: Rule A still applies (in-bar reference); Rule B needs both.

S3 (thin layer): load(sym) reads the newest FULL pull (raw/candles_full/interval=1d/sym=<SYM>/pulled=<day>[...].csv.gz,
a `_recent` pull holds only a few sessions and is used only when nothing else exists), drops zero placeholder rows,
and keys each bar on its UTC date (DXLink daily bars are stamped 00:00 UTC). Read-only; boto3 only in this layer.

CLI
  candles_full_daily.py SYM                 the fixes for SYM's newest full pull (exit 0)
  candles_full_daily.py --check SYM [...]   one line per unadjusted session; exit 1 when any, 2 when a read fails
Gate: tests/check_candles_full_daily.py C1-C10 (fixtures only, no S3).
"""
import csv
import gzip
import io
import math
import os
import sys
from datetime import datetime, timezone

SPLIT_RATIOS = (2, 3, 4, 5, 8, 10, 15, 20)
TOL_LN = 0.10
NEIGHBOUR_LN = 0.25
OUTSIDE_LN = math.log(2) - TOL_LN          # rule A: at least ~1.81x beyond the bar's other three fields
PRICE = ("open", "high", "low", "close")


def match_ratio(x):
    """The split ratio (R or 1/R as a float) that x matches within TOL_LN, else None."""
    if not x or x <= 0:
        return None
    lx = math.log(x)
    for r in SPLIT_RATIOS:
        for cand in (float(r), 1.0 / r):
            if abs(lx - math.log(cand)) <= TOL_LN:
                return cand
    return None


def _gm(a, b):
    return math.sqrt(a * b)


def _median(v):
    v = sorted(v)
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


def _neighbour_ref(rows, i):
    if 0 < i < len(rows) - 1:
        p, n = rows[i - 1]["close"], rows[i + 1]["close"]
        if p > 0 and n > 0 and abs(math.log(n / p)) <= NEIGHBOUR_LN:
            return _gm(p, n)
    return None


def find_unadjusted(rows):
    """rows: [{day, open, high, low, close, volume[, vwap]}] sorted by day. -> [fix dict] (does not modify rows).
    A fix: {day, rule ('A' one field / 'B' whole bar), fields, ratio (the R divided out), before {f: v}}."""
    fixes = []
    for i, b in enumerate(rows):
        if any(not b.get(f) or b[f] <= 0 for f in PRICE):
            continue
        nref = _neighbour_ref(rows, i)
        if nref is not None:                                        # Rule B: the whole bar on another basis
            rs = [match_ratio(b[f] / nref) for f in PRICE]
            if rs[0] is not None and rs[0] != 1.0 and all(r == rs[0] for r in rs):
                fl = list(PRICE) + [f for f in ("vwap",) if b.get(f)] + ["volume"]
                fixes.append(dict(day=b["day"], rule="B", fields=fl, ratio=rs[0], before={f: b.get(f) for f in fl}))
                continue
        bad = []
        for f in PRICE:                                             # Rule A: one field outside its own bar
            others = [b[g] for g in PRICE if g != f]
            if min(others) <= b[f] <= max(others):
                continue
            bound = max(others) if b[f] > max(others) else min(others)
            if abs(math.log(b[f] / bound)) < OUTSIDE_LN:            # only just outside its bar: a real wide bar
                continue
            ref = nref if nref is not None else _median(others)
            r = match_ratio(b[f] / ref)
            if r is not None and r != 1.0:
                bad.append((f, r))
        if bad:
            for r in sorted({r for _f, r in bad}):
                fl = [f for f, rr in bad if rr == r]
                fixes.append(dict(day=b["day"], rule="A", fields=fl, ratio=r, before={f: b[f] for f in fl}))
    return fixes


def readjust(rows):
    """-> (new rows, fixes): a re-adjusted copy (price fields / R; volume * R on a whole-bar fix)."""
    out = [dict(b) for b in rows]
    fixes = find_unadjusted(rows)
    at = {b["day"]: b for b in out}
    for fx in fixes:
        b = at[fx["day"]]
        for f in fx["fields"]:
            if f == "volume":
                b[f] = b[f] * fx["ratio"] if b.get(f) else b.get(f)
            else:
                b[f] = round(b[f] / fx["ratio"], 6)
        fx["after"] = {f: b.get(f) for f in fx["fields"]}
    return out, fixes


def ratio_label(r):
    return ("%d:1" % round(r)) if r >= 1 else ("1:%d" % round(1 / r))


def describe(sym, fx):
    return "%s %s split %s rule %s: %s" % (
        sym, fx["day"], ratio_label(fx["ratio"]), fx["rule"],
        ", ".join("%s %s -> %s" % (f, fx["before"].get(f), (fx.get("after") or {}).get(f, "?")) for f in fx["fields"]))


# ── S3 (thin, read-only) ────────────────────────────────────────────────────────────────────────────────────────
def parse_csv(text):
    """candles_full csv text -> rows sorted by UTC day; zero placeholder rows dropped; a day seen twice keeps the
    latest pulled_at."""
    best = {}
    for r in csv.DictReader(io.StringIO(text)):
        try:
            day = datetime.fromtimestamp(int(float(r["time"])) / 1000, tz=timezone.utc).date().isoformat()
            bar = {f: float(r[f]) for f in PRICE}
        except (KeyError, ValueError, TypeError):
            continue
        if bar["close"] <= 0:
            continue
        for f in ("volume", "vwap"):
            try:
                bar[f] = float(r.get(f) or 0) or None
            except ValueError:
                bar[f] = None
        bar["day"] = day
        pa = str(r.get("pulled_at") or "")
        if day not in best or pa >= best[day][0]:
            best[day] = (pa, bar)
    return [best[d][1] for d in sorted(best)]


def pick_pull(keys):
    """The newest full pull among candles_full 1d keys (a `_recent` pull only when nothing else exists)."""
    ks = sorted((k for k in keys if "/pulled=" in k), key=lambda k: k.rsplit("pulled=", 1)[1])
    full = [k for k in ks if "_recent" not in k.rsplit("pulled=", 1)[1]]
    return (full or ks or [None])[-1]


def load(sym, s3=None):
    """-> (key, rows) for SYM's newest full 1d pull. Read-only."""
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.dirname(here))
    import warehouse_reader as wr                       # bucket / prefix / client conventions
    s3 = s3 or wr._client()
    pre = "%s/candles_full/interval=1d/sym=%s/" % (wr.PREFIX, sym)
    keys = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=wr.BUCKET, Prefix=pre):
        keys += [o["Key"] for o in page.get("Contents", []) or []]
    key = pick_pull(keys)
    if key is None:
        raise LookupError("no raw/candles_full interval=1d pull for %s" % sym)
    body = s3.get_object(Bucket=wr.BUCKET, Key=key)["Body"].read()
    return key, parse_csv(gzip.decompress(body).decode())


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    check = "--check" in argv
    syms = [a.upper() for a in argv if not a.startswith("--")]
    if not syms:
        print(__doc__.split("CLI", 1)[1].split("Gate:", 1)[0].rstrip())
        return 2
    rc = 0
    for sym in syms:
        try:
            key, rows = load(sym)
        except Exception as e:                                      # noqa: BLE001
            print("%s READ FAILED: %s: %s" % (sym, type(e).__name__, e))
            rc = 2
            continue
        _new, fixes = readjust(rows)
        span = "%s..%s" % (rows[0]["day"], rows[-1]["day"]) if rows else "empty"
        if not fixes:
            print("%s OK: no unadjusted session in %d bars %s (%s)" % (sym, len(rows), span, key.rsplit("/", 1)[1]))
        for fx in fixes:
            print(("UNADJUSTED " if check else "FIX ") + describe(sym, fx) + "  (%s)" % key.rsplit("/", 1)[1])
        if fixes and check and rc == 0:
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
