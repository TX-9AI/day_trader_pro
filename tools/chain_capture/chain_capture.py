#!/usr/bin/env python3
"""
chain_capture.py  v0.2 — INTERIM NIGHTLY OPTION-CHAIN SNAPSHOT FOR THE SWING LANE (CONTROL tool; NOT fleet code).
v0.2 2026-12-15  dtp r614 / CHAIN.1 (REC-20261206-4, operator-approved 2026-12-12: "free nightly chain capture
      roster+SMH/XLK/DIA (no purchase)"). Moved from ~/reviews/tools/chain_capture into dtp tools/chain_capture/ as the
      payload tools/chain_capture_ctl.py installs on SOFI (~/chain_capture). The default --universe is now
      universe_roster.txt (the nine roster boxes + SMH XLK DIA); the 100-name interim list is not shipped. The bucket
      has no default (dtp keeps one bucket literal, in config.py): an S3 run without --bucket exits 2. No other change.
v0.1 2026-12-07  NEW. Operator 12-07 ("Sure, let's do it"): capture the swing universe's chains once a trading day
      until the parked collect box (OTV5 r183 / dtp r600) takes over after the 12-07..12-11 freeze.

WHERE IT RUNS: on ONE fleet box, as a standalone script in ~/chain_capture (outside ~/options-trader, so it is not a
land and touches no OTV5 file). It uses the box venv (tastytrade + boto3 are already there; stdlib for the rest) and
the box's own S3 role. Control holds no broker credential and cannot PutObject.

REST ONLY — NO DXLINK SESSION. The structure comes from /option-chains/{sym}/nested and every quote, mark, volume and
open interest from /market-data/by-type (100 symbols per call, the API's limit). Nothing streams, so the job never
counts against the shared login's streamer-session ceiling. IV and greeks are COMPUTED HERE (Black-Scholes on the
mark, q = 0, r = --rate), the collect-box spec's rule ("Greeks are computed by us"); bid/ask/mark/spot are stored,
so any better model can recompute them later.

PHASES (one process; the credentials come on stdin from the box's optionsbot unit, live in memory only, are never
printed or written):
  A. structure  (paced --structure-rps, default 1/s): nested chain per name -> expiries <= --max-dte plus LEAPS
                (>= --leaps-min-dte), thinned past --thin-after-dte to Fridays + regulars; strikes within --band of the
                underlying's current mark.
  B. snapshot   waits until --at (ET), then the underlyings' quote and every kept contract's quote (paced --rps),
                one gzipped CSV per name, uploaded as soon as it is written (a box stopped mid-run keeps every name
                already done), then manifest.json last.

KEYS: s3://<bucket>/<prefix>/dt=YYYY-MM-DD/sym=<SYM>.csv.gz and .../manifest.json. Existing keys are never
overwritten (a second run the same day refuses).

MODES
  --dry-run            2 names (--names to choose), local files only, never S3.
  --fixture DIR        offline: read nested/<SYM>.json and market_data.json from DIR instead of the broker (tests).
  (default)            the live run: all names, upload to S3.

Exit codes: 0 ok, 2 bad args/creds, 3 refused (keys exist / outside the day), 5 partial (some names failed).
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import datetime as _dt
import gzip
import hashlib
import io
import json
import math
import os
import re
import sys
import time
from zoneinfo import ZoneInfo

VERSION = "0.2"
ET = ZoneInfo("America/New_York")
UTC = _dt.timezone.utc
HERE = os.path.dirname(os.path.abspath(__file__))

DEFAULTS = dict(
    bucket="",                            # dtp r614: no literal here (check_const_parity P2); the control trigger
                                          # passes --bucket from dtp config.WAREHOUSE_BUCKET
    prefix="study/swing_chains",          # day-trader-box may PutObject on study/* (verified 10-24); a new top-level
                                          # prefix would need an IAM change
    max_dte=120, leaps_min_dte=270, band=0.20, thin_after_dte=14,
    batch=100, rps=4.0, structure_rps=1.0, rate=0.04,
    at="16:00:15",                        # after the 15:55 cross and the 15:57 reconcile; see the proposal
    deadline="16:20",                     # phase B stops starting names after this (the conductor starts 16:05)
)
INDEXES = {"SPX", "XSP", "NDX", "RUT", "VIX"}   # /market-data type "index" for the underlying

COLUMNS = ["snap_ts_utc", "underlying", "root", "occ_symbol", "streamer_symbol", "expiry", "dte", "settlement",
           "exp_type", "right", "strike", "bid", "ask", "mark", "last", "bid_size", "ask_size", "volume",
           "open_interest", "quote_updated_at", "spot", "iv", "delta", "gamma", "theta", "vega", "greeks_src"]

_CRED_RE = re.compile(r'^Environment="?(TT_CLIENT_SECRET|TT_REFRESH_TOKEN)=(.*?)"?\s*$')


def log(tag, msg):
    print(f"{_dt.datetime.now(ET):%H:%M:%S} [{tag}] {msg}", flush=True)


# ── credentials: the box's optionsbot unit lines on stdin, memory only ───────────────────────────────────────────────
def read_creds(stream) -> dict:
    out = {}
    for line in stream:
        m = _CRED_RE.match(line.rstrip("\n"))
        if m:
            out[m.group(1)] = m.group(2)
    return out


def load_universe(path) -> list:
    names, seen = [], set()
    with open(path) as f:
        for line in f:
            for tok in line.split("#", 1)[0].split():
                t = tok.strip().upper()
                if t and t not in seen:
                    seen.add(t)
                    names.append(t)
    return names


# ── Black-Scholes (q = 0), IV by bisection on the mark ───────────────────────────────────────────────────────────────
def _ncdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _npdf(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def bs_price(right, S, K, T, r, v):
    if T <= 0 or v <= 0:
        return max(0.0, (S - K) if right == "C" else (K - S))
    sq = v * math.sqrt(T)
    d1 = (math.log(S / K) + (r + 0.5 * v * v) * T) / sq
    d2 = d1 - sq
    if right == "C":
        return S * _ncdf(d1) - K * math.exp(-r * T) * _ncdf(d2)
    return K * math.exp(-r * T) * _ncdf(-d2) - S * _ncdf(-d1)


def implied_vol(right, price, S, K, T, r, lo=1e-4, hi=5.0, tol=1e-6, it=100):
    """None when the price is outside what the model can reach (below the discounted intrinsic, or above hi vol)."""
    if not (price and price > 0 and S > 0 and K > 0 and T > 0):
        return None
    if price < bs_price(right, S, K, T, r, lo) - 1e-9 or price > bs_price(right, S, K, T, r, hi):
        return None
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        if bs_price(right, S, K, T, r, mid) > price:
            hi = mid
        else:
            lo = mid
        if hi - lo < tol:
            break
    return 0.5 * (lo + hi)


def greeks(right, S, K, T, r, v):
    """delta, gamma, theta per calendar day, vega per 1 vol point (0.01)."""
    sq = v * math.sqrt(T)
    d1 = (math.log(S / K) + (r + 0.5 * v * v) * T) / sq
    d2 = d1 - sq
    gamma = _npdf(d1) / (S * sq)
    vega = S * _npdf(d1) * math.sqrt(T) / 100.0
    if right == "C":
        delta = _ncdf(d1)
        theta = (-S * _npdf(d1) * v / (2 * math.sqrt(T)) - r * K * math.exp(-r * T) * _ncdf(d2)) / 365.0
    else:
        delta = _ncdf(d1) - 1.0
        theta = (-S * _npdf(d1) * v / (2 * math.sqrt(T)) + r * K * math.exp(-r * T) * _ncdf(-d2)) / 365.0
    return delta, gamma, theta, vega


def years_to_expiry(snap_utc: _dt.datetime, expiry: _dt.date, settlement: str) -> float:
    t = _dt.time(9, 30) if (settlement or "").upper().startswith("A") else _dt.time(16, 0)
    exp = _dt.datetime.combine(expiry, t, tzinfo=ET)
    return max(0.0, (exp - snap_utc).total_seconds()) / (365.0 * 86400.0)


# ── selection ────────────────────────────────────────────────────────────────────────────────────────────────────────
def keep_expiry(dte: int, expiry: _dt.date, exp_type: str, p) -> bool:
    if dte < 0:
        return False
    if dte >= p.leaps_min_dte:
        return True
    if dte > p.max_dte:
        return False
    if dte <= p.thin_after_dte:
        return True
    return expiry.weekday() == 4 or (exp_type or "").lower().startswith("regular")


def select_contracts(nested_items: list, spot: float, today: _dt.date, p) -> list:
    """[{occ, streamer, root, expiry, dte, settlement, exp_type, right, strike}] for the kept expiries and band."""
    lo, hi = spot * (1 - p.band), spot * (1 + p.band)
    out = []
    for chain in nested_items:
        root = chain.get("root-symbol") or chain.get("root_symbol") or ""
        for ex in chain.get("expirations", []):
            exp = _dt.date.fromisoformat(str(ex.get("expiration-date") or ex.get("expiration_date")))
            dte = (exp - today).days
            etype = ex.get("expiration-type") or ex.get("expiration_type") or ""
            settle = ex.get("settlement-type") or ex.get("settlement_type") or ""
            if not keep_expiry(dte, exp, etype, p):
                continue
            for s in ex.get("strikes", []):
                k = float(s.get("strike-price") or s.get("strike_price"))
                if not (lo <= k <= hi):
                    continue
                for right, a, b in (("C", "call", "call-streamer-symbol"), ("P", "put", "put-streamer-symbol")):
                    occ = s.get(a)
                    if occ:
                        out.append(dict(occ=occ, streamer=s.get(b) or s.get(b.replace("-", "_")) or "", root=root,
                                        expiry=exp, dte=dte, settlement=settle, exp_type=etype, right=right,
                                        strike=k))
    return out


def _f(x):
    try:
        return None if x is None or x == "" else float(x)
    except (TypeError, ValueError):
        return None


def underlying_mark(md: dict):
    for k in ("mark", "mid", "last", "close", "prev-close"):
        v = _f(md.get(k))
        if v and v > 0:
            return v
    bid, ask = _f(md.get("bid")), _f(md.get("ask"))
    return (bid + ask) / 2 if bid and ask else None


def build_rows(name, contracts, md_by_sym, spot, snap_utc, rate) -> list:
    rows = []
    ts = snap_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    for c in contracts:
        q = md_by_sym.get(c["occ"], {})
        bid, ask, mark = _f(q.get("bid")), _f(q.get("ask")), _f(q.get("mark"))
        if mark is None and bid is not None and ask is not None:
            mark = (bid + ask) / 2
        iv = d = g = th = vg = None
        T = years_to_expiry(snap_utc, c["expiry"], c["settlement"])
        if spot and mark and T > 0:
            iv = implied_vol(c["right"], mark, spot, c["strike"], T, rate)
            if iv:
                d, g, th, vg = greeks(c["right"], spot, c["strike"], T, rate, iv)
        rows.append([ts, name, c["root"], c["occ"], c["streamer"], c["expiry"].isoformat(), c["dte"],
                     c["settlement"], c["exp_type"], c["right"], c["strike"], bid, ask, mark, _f(q.get("last")),
                     _f(q.get("bid-size")), _f(q.get("ask-size")), _f(q.get("volume")), _f(q.get("open-interest")),
                     q.get("updated-at", ""), spot,
                     None if iv is None else round(iv, 5), None if d is None else round(d, 5),
                     None if g is None else round(g, 7), None if th is None else round(th, 5),
                     None if vg is None else round(vg, 5), "bs_q0" if iv else ""])
    return rows


def to_csv_gz(rows) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS)
    for r in rows:
        w.writerow(["" if v is None else v for v in r])
    return gzip.compress(buf.getvalue().encode(), compresslevel=9, mtime=0)


# ── the broker side (raw JSON through the SDK's own authenticated client) ────────────────────────────────────────────
class Pacer:
    def __init__(self, rps):
        self.gap = 1.0 / rps if rps > 0 else 0.0
        self.t = 0.0

    async def wait(self):
        now = time.monotonic()
        if now < self.t:
            await asyncio.sleep(self.t - now)
        self.t = max(now, self.t) + self.gap


class LiveBroker:
    def __init__(self, session):
        self.s = session
        self.calls = 0

    async def nested(self, sym):
        self.calls += 1
        data = await self.s._get(f"/option-chains/{sym.replace('/', '%2F')}/nested")
        return data.get("items", [])

    async def market_data(self, equities=(), indices=(), options=()):
        params = {k: list(v) for k, v in (("equity", equities), ("index", indices), ("equity-option", options)) if v}
        self.calls += 1
        data = await self.s._get("/market-data/by-type", params=params)
        return data.get("items", [])


class FixtureBroker:
    """nested/<SYM>.json (the API's items list) + market_data.json ({symbol: item}); no network."""

    def __init__(self, d):
        self.d = d
        self.calls = 0
        with open(os.path.join(d, "market_data.json")) as f:
            self.md = json.load(f)

    async def nested(self, sym):
        self.calls += 1
        p = os.path.join(self.d, "nested", f"{sym}.json")
        if not os.path.exists(p):
            raise RuntimeError(f"no option chain for {sym}")
        with open(p) as f:
            return json.load(f)

    async def market_data(self, equities=(), indices=(), options=()):
        self.calls += 1
        return [dict(self.md[s], symbol=s) for s in (*equities, *indices, *options) if s in self.md]


# ── the sinks ────────────────────────────────────────────────────────────────────────────────────────────────────────
class LocalSink:
    def __init__(self, root):
        self.root = root

    def exists(self, key):
        return os.path.exists(os.path.join(self.root, key))

    def put(self, key, body: bytes, ctype):
        p = os.path.join(self.root, key)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(body)


class S3Sink:
    def __init__(self, bucket, client=None):
        import boto3
        self.b = bucket
        self.c = client or boto3.client("s3")

    def exists(self, key):
        try:
            self.c.head_object(Bucket=self.b, Key=key)
            return True
        except Exception as e:                                          # noqa: BLE001
            code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
            if code in ("404", "NoSuchKey", "NotFound"):
                return False
            raise

    def put(self, key, body: bytes, ctype):
        self.c.put_object(Bucket=self.b, Key=key, Body=body, ContentType=ctype)


# ── the run ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def _chunks(xs, n):
    for i in range(0, len(xs), n):
        yield xs[i:i + n]


def _et_today_at(day, hhmmss):
    parts = [int(x) for x in hhmmss.split(":")]
    return _dt.datetime.combine(day, _dt.time(*parts), tzinfo=ET)


async def run(p, broker, sink, names, day, now=lambda: _dt.datetime.now(UTC), sleep=asyncio.sleep) -> dict:
    base = f"{p.prefix}/dt={day.isoformat()}"
    if sink.exists(f"{base}/manifest.json"):
        log("REFUSE", f"{base}/manifest.json exists - one snapshot per day, nothing overwritten")
        return {"rc": 3}
    rest, struct = Pacer(p.rps), Pacer(p.structure_rps)
    is_idx = {n: n in INDEXES for n in names}

    # phase A: current underlying marks (for the band) + structure
    pre = {}
    for chunk in _chunks(names, p.batch):
        await rest.wait()
        for it in await broker.market_data(equities=[n for n in chunk if not is_idx[n]],
                                           indices=[n for n in chunk if is_idx[n]]):
            pre[it.get("symbol")] = it
    plan, per = {}, {}
    for n in names:
        per[n] = {"status": "pending"}
        spot = underlying_mark(pre.get(n, {}))
        if not spot:
            per[n] = {"status": "no_underlying_quote"}
            continue
        await struct.wait()
        try:
            items = await broker.nested(n)
        except Exception as e:                                          # noqa: BLE001
            per[n] = {"status": "no_chain", "error": f"{type(e).__name__}: {str(e)[:120]}"}
            continue
        plan[n] = select_contracts(items, spot, day, p)
    log("PLAN", f"{len(plan)}/{len(names)} names, {sum(len(v) for v in plan.values())} contracts selected")

    # phase B: wait for the snapshot time, then quotes
    at = _et_today_at(day, p.at)
    deadline = _et_today_at(day, p.deadline)
    wait_s = (at - now()).total_seconds()
    if wait_s > 0 and not p.no_wait:
        log("WAIT", f"{wait_s:.0f} s to {p.at} ET")
        await sleep(wait_s)
    t_start = now()
    spots = {}
    for chunk in _chunks(list(plan), p.batch):
        await rest.wait()
        for it in await broker.market_data(equities=[n for n in chunk if not is_idx[n]],
                                           indices=[n for n in chunk if is_idx[n]]):
            spots[it.get("symbol")] = underlying_mark(it)
    total_rows = total_bytes = 0
    for n, contracts in plan.items():
        if now() > deadline.astimezone(UTC) and not p.no_wait:
            per[n] = {"status": "skipped_deadline"}
            continue
        try:
            md = {}
            for chunk in _chunks([c["occ"] for c in contracts], p.batch):
                await rest.wait()
                for it in await broker.market_data(options=chunk):
                    md[it.get("symbol")] = it
            snap = now()
            spot = spots.get(n) or underlying_mark(pre.get(n, {}))
            rows = build_rows(n, contracts, md, spot, snap, p.rate)
            body = to_csv_gz(rows)
            key = f"{base}/sym={n}.csv.gz"
            if sink.exists(key):
                per[n] = {"status": "exists_skipped", "key": key}
                continue
            sink.put(key, body, "application/gzip")
            quoted = sum(1 for r in rows if r[COLUMNS.index("mark")] is not None)
            per[n] = {"status": "ok", "key": key, "rows": len(rows), "quoted": quoted,
                      "with_iv": sum(1 for r in rows if r[COLUMNS.index("iv")] is not None),
                      "expiries": len({r[5] for r in rows}), "bytes": len(body),
                      "sha256": hashlib.sha256(body).hexdigest(), "spot": spot,
                      "snap_ts_utc": snap.strftime("%Y-%m-%dT%H:%M:%SZ")}
            total_rows += len(rows)
            total_bytes += len(body)
        except Exception as e:                                          # noqa: BLE001
            per[n] = {"status": "error", "error": f"{type(e).__name__}: {str(e)[:160]}"}
    ok = sum(1 for v in per.values() if v.get("status") == "ok")
    manifest = {
        "kind": "swing_chain_snapshot", "tool": f"chain_capture.py v{VERSION}", "date": day.isoformat(),
        "snapshot_at_et": p.at, "phase_b_start_utc": t_start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "phase_b_end_utc": now().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "tastytrade REST /option-chains/{sym}/nested + /market-data/by-type (no DXLink)",
        "greeks": f"Black-Scholes, q=0, r={p.rate}, IV by bisection on mark; blank when unsolvable; recompute from "
                  "bid/ask/spot for any better model",
        "selection": {"max_dte": p.max_dte, "leaps_min_dte": p.leaps_min_dte, "band": p.band,
                      "thin_after_dte": p.thin_after_dte, "thin_rule": "past thin_after_dte keep Fridays + Regular"},
        "host": os.environ.get("OT_INSTRUMENT") or os.uname().nodename, "dry_run": bool(p.dry_run),
        "names": len(names), "names_ok": ok, "rows": total_rows, "bytes": total_bytes,
        "broker_calls": getattr(broker, "calls", None), "columns": COLUMNS,
        "retention": "INTERIM (12-07 until the collect box takes over). Keep indefinitely under study/; not "
                     "warehouse raw/. Labelled post-23/5. Review at 12 months.",
        "per_name": per,
    }
    sink.put(f"{base}/manifest.json", json.dumps(manifest, indent=1, sort_keys=True, default=str).encode(),
             "application/json")
    log("DONE", f"{ok}/{len(names)} names, {total_rows} rows, {total_bytes / 1e6:.2f} MB, "
                f"{manifest['broker_calls']} broker calls -> {base}/")
    manifest["rc"] = 0 if ok == len(names) else 5
    return manifest


def session_close(day):
    """The day's NYSE close (time, ET), False on a non-trading day, None when the calendar is unavailable (the box venv
    has pandas_market_calendars; without it the defaults stand)."""
    try:
        import pandas_market_calendars as mcal
    except Exception:                                                   # noqa: BLE001
        return None
    sch = mcal.get_calendar("NYSE").schedule(start_date=day, end_date=day)
    if sch.empty:
        return False
    return sch.iloc[0]["market_close"].tz_convert(ET).time()


def parse(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    a.add_argument("--universe", default=os.path.join(HERE, "universe_roster.txt"))
    a.add_argument("--names", default="", help="comma list overriding the universe (dry run default: SPY,AAPL)")
    a.add_argument("--dry-run", action="store_true", help="2 names, local files only, never S3")
    a.add_argument("--fixture", default="", help="offline fixture dir (no broker)")
    a.add_argument("--out", default=os.path.join(HERE, "out"), help="local root for --dry-run / --fixture")
    a.add_argument("--creds-stdin", action="store_true", help="read the optionsbot unit's Environment= lines on stdin")
    a.add_argument("--no-wait", action="store_true", help="snapshot now (ignore --at and --deadline)")
    a.add_argument("--date", default="", help="YYYY-MM-DD (default: today ET)")
    for k, v in DEFAULTS.items():
        a.add_argument("--" + k.replace("_", "-"), type=type(v), default=v)
    p = a.parse_args(argv)
    return p


def main(argv=None) -> int:
    p = parse(argv)
    day = _dt.date.fromisoformat(p.date) if p.date else _dt.datetime.now(ET).date()
    names = [n.strip().upper() for n in p.names.split(",") if n.strip()] or load_universe(p.universe)
    if p.dry_run:
        names = names[:2] if p.names else ["SPY", "AAPL"]
        p.no_wait = True
    if not (p.dry_run or p.fixture or p.no_wait):
        sess = session_close(day)
        if sess is False:
            log("REFUSE", f"{day} is not an NYSE trading day")
            return 3
        if sess is not None and sess < _dt.time(16, 0):           # half day: snapshot 15 s after that close
            p.at = f"{sess:%H:%M}:15"
            p.deadline = (_dt.datetime.combine(day, sess) + _dt.timedelta(minutes=20)).strftime("%H:%M")
            log("HALFDAY", f"close {sess:%H:%M} ET -> snapshot {p.at}, deadline {p.deadline}")
    local = p.dry_run or bool(p.fixture)
    if not local and not p.bucket:
        log("ARGS", "an S3 run needs --bucket (the control trigger passes it)")
        return 2
    sink = LocalSink(p.out) if local else S3Sink(p.bucket)
    if p.fixture:
        return asyncio.run(run(p, FixtureBroker(p.fixture), sink, names, day))["rc"]
    if not p.creds_stdin:
        log("ARGS", "a broker run needs --creds-stdin (run_on_box.sh pipes the unit's lines)")
        return 2
    creds = read_creds(sys.stdin)
    if not (creds.get("TT_CLIENT_SECRET") and creds.get("TT_REFRESH_TOKEN")):
        log("CREDS", "TT_CLIENT_SECRET / TT_REFRESH_TOKEN not found on stdin (values never printed)")
        return 2

    async def go():
        from tastytrade import Session
        async with Session(creds["TT_CLIENT_SECRET"], creds["TT_REFRESH_TOKEN"]) as s:
            return await run(p, LiveBroker(s), sink, names, day)
    try:
        return asyncio.run(go())["rc"]
    finally:
        creds.clear()


if __name__ == "__main__":
    sys.exit(main())
