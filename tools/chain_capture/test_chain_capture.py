#!/usr/bin/env python3
"""Offline tests for chain_capture.py (no broker, no S3, no network). Run: python3 test_chain_capture.py"""
import asyncio
import csv
import datetime as dt
import gzip
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chain_capture as CC  # noqa: E402

DAY = dt.date(2026, 12, 7)          # a Monday


def occ(root, exp, right, k):
    return f"{root:<6}{exp:%y%m%d}{right}{int(round(k * 1000)):08d}"


def make_nested(sym, spot, root=None, settle="PM"):
    root = root or sym
    exps = []
    for dte in (0, 1, 4, 11, 17, 18, 25, 39, 60, 95, 119, 125, 200, 284, 410, 774):
        e = DAY + dt.timedelta(days=dte)
        etype = "Regular" if e.day >= 15 and e.day <= 21 and e.weekday() == 4 else "Weekly"
        strikes = []
        k = round(spot * 0.6)
        while k <= spot * 1.4:
            strikes.append({"strike-price": str(k), "call": occ(root, e, "C", k), "put": occ(root, e, "P", k),
                            "call-streamer-symbol": f".{root}{e:%y%m%d}C{k}",
                            "put-streamer-symbol": f".{root}{e:%y%m%d}P{k}"})
            k += 5
        exps.append({"expiration-type": etype, "expiration-date": e.isoformat(), "days-to-expiration": dte,
                     "settlement-type": settle, "strikes": strikes})
    return [{"underlying-symbol": sym, "root-symbol": root, "option-chain-type": "Standard",
             "shares-per-contract": 100, "expirations": exps}]


def make_fixture(d, names_spots, missing=()):
    os.makedirs(os.path.join(d, "nested"), exist_ok=True)
    md = {}
    p = CC.parse([])
    for sym, spot in names_spots.items():
        md[sym] = {"mark": spot, "bid": spot - 0.01, "ask": spot + 0.01}
        if sym in missing:
            continue
        nested = make_nested(sym, spot)
        with open(os.path.join(d, "nested", f"{sym}.json"), "w") as f:
            json.dump(nested, f)
        for c in CC.select_contracts(nested, spot, DAY, p):
            T = max(c["dte"], 1) / 365.0
            px = CC.bs_price(c["right"], spot, c["strike"], T, 0.04, 0.30)
            if px < 0.05:
                continue                                       # unquoted far wing
            md[c["occ"]] = {"bid": round(px * 0.98, 2), "ask": round(px * 1.02, 2), "mark": round(px, 2),
                            "volume": 10, "open-interest": 100, "updated-at": "2026-12-07T21:00:10Z"}
    with open(os.path.join(d, "market_data.json"), "w") as f:
        json.dump(md, f)


class Clock:
    def __init__(self, t):
        self.t = t

    def now(self):
        return self.t

    async def sleep(self, s):
        self.t += dt.timedelta(seconds=s)


def go(p, broker, sink, names, clock):
    return asyncio.run(CC.run(p, broker, sink, names, DAY, now=clock.now, sleep=clock.sleep))


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = os.path.join(self.tmp.name, "fx")
        self.out = os.path.join(self.tmp.name, "out")

    def tearDown(self):
        self.tmp.cleanup()

    def p(self, *extra):
        return CC.parse(["--rps", "0", "--structure-rps", "0", *extra])

    # selection
    def test_expiry_rule(self):
        p = self.p()
        keep = lambda dte, et="Weekly": CC.keep_expiry(dte, DAY + dt.timedelta(days=dte), et, p)  # noqa: E731
        self.assertTrue(keep(0) and keep(1) and keep(11))           # <= 14 DTE: every expiry
        self.assertTrue(keep(18))                                   # 12-25 is a Friday
        self.assertFalse(keep(17))                                  # a Thursday past 14 DTE
        self.assertTrue(keep(17, "Regular"))
        self.assertFalse(keep(125) or keep(200))                    # the gap between 120 d and LEAPS
        self.assertTrue(keep(284) and keep(774))                    # LEAPS
        self.assertFalse(keep(-1))

    def test_band(self):
        p = self.p()
        cs = CC.select_contracts(make_nested("AAPL", 200.0), 200.0, DAY, p)
        self.assertTrue(cs)
        self.assertTrue(all(160 <= c["strike"] <= 240 for c in cs))
        self.assertEqual({c["right"] for c in cs}, {"C", "P"})
        self.assertNotIn(125, {c["dte"] for c in cs})

    # model
    def test_iv_round_trip_and_greeks(self):
        for right in "CP":
            px = CC.bs_price(right, 100, 105, 0.25, 0.04, 0.32)
            iv = CC.implied_vol(right, px, 100, 105, 0.25, 0.04)
            self.assertAlmostEqual(iv, 0.32, places=4)
            d, g, th, vg = CC.greeks(right, 100, 105, 0.25, 0.04, iv)
            self.assertTrue(0 < d < 1 if right == "C" else -1 < d < 0)
            self.assertTrue(g > 0 and vg > 0 and th < 0)
        self.assertIsNone(CC.implied_vol("C", 0.5, 100, 90, 0.25, 0.04))     # below intrinsic
        self.assertIsNone(CC.implied_vol("C", 0.0, 100, 90, 0.25, 0.04))

    def test_am_settlement_shortens_T(self):
        snap = dt.datetime(2026, 12, 7, 21, 0, tzinfo=dt.timezone.utc)
        e = dt.date(2026, 12, 18)
        self.assertLess(CC.years_to_expiry(snap, e, "AM"), CC.years_to_expiry(snap, e, "PM"))

    def test_creds_parse_never_other_keys(self):
        lines = io.StringIO('Environment="TT_CLIENT_SECRET=abc"\nEnvironment=TT_REFRESH_TOKEN=def\n'
                            'Environment="TELEGRAM_TOKEN=zzz"\nExecStart=/x\n')
        self.assertEqual(CC.read_creds(lines), {"TT_CLIENT_SECRET": "abc", "TT_REFRESH_TOKEN": "def"})

    def test_universe_file(self):
        # dtp r614: the shipped universe is the roster list (REC-20261206-4), and it is the default
        u = CC.load_universe(os.path.join(os.path.dirname(CC.__file__), "universe_roster.txt"))
        self.assertEqual(u, ["QQQ", "SPX", "AMZN", "CVX", "GOOGL", "NFLX", "SOFI", "TSLA", "UNH", "SMH", "XLK", "DIA"])
        self.assertEqual(CC.parse([]).universe, os.path.join(os.path.dirname(CC.__file__), "universe_roster.txt"))

    # end to end (fixture)
    def test_end_to_end_waits_then_writes(self):
        make_fixture(self.fx, {"SPY": 600.0, "AAPL": 200.0})
        clock = Clock(dt.datetime(2026, 12, 7, 20, 30, tzinfo=dt.timezone.utc))      # 15:30 ET
        m = go(self.p(), CC.FixtureBroker(self.fx), CC.LocalSink(self.out), ["SPY", "AAPL"], clock)
        self.assertEqual(m["rc"], 0)
        self.assertEqual(m["phase_b_start_utc"], "2026-12-07T21:00:15Z")             # waited to 16:00:15 ET
        base = os.path.join(self.out, "study/swing_chains/dt=2026-12-07")
        self.assertTrue(os.path.exists(os.path.join(base, "manifest.json")))
        with gzip.open(os.path.join(base, "sym=AAPL.csv.gz"), "rt") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(list(rows[0].keys()), CC.COLUMNS)
        self.assertEqual(len(rows), m["per_name"]["AAPL"]["rows"])
        priced = [r for r in rows if r["iv"]]
        self.assertTrue(priced)
        for r in priced:
            self.assertEqual(r["greeks_src"], "bs_q0")
            self.assertAlmostEqual(float(r["spot"]), 200.0)
        atm = [r for r in priced if r["strike"] == "200.0" and r["dte"] == "39"]
        self.assertTrue(atm and all(abs(float(r["iv"]) - 0.30) < 0.02 for r in atm))
        unq = [r for r in rows if not r["mark"]]
        self.assertTrue(all(r["iv"] == "" for r in unq))                             # no quote -> no greeks

    def test_refuses_second_run_same_day(self):
        make_fixture(self.fx, {"SPY": 600.0})
        clock = Clock(dt.datetime(2026, 12, 7, 21, 0, 15, tzinfo=dt.timezone.utc))
        sink = CC.LocalSink(self.out)
        self.assertEqual(go(self.p(), CC.FixtureBroker(self.fx), sink, ["SPY"], clock)["rc"], 0)
        self.assertEqual(go(self.p(), CC.FixtureBroker(self.fx), sink, ["SPY"], clock)["rc"], 3)

    def test_missing_chain_is_partial_and_named(self):
        make_fixture(self.fx, {"SPY": 600.0, "ZZZ": 50.0}, missing=("ZZZ",))
        clock = Clock(dt.datetime(2026, 12, 7, 21, 0, 15, tzinfo=dt.timezone.utc))
        m = go(self.p(), CC.FixtureBroker(self.fx), CC.LocalSink(self.out), ["SPY", "ZZZ", "NOQ"], clock)
        self.assertEqual(m["rc"], 5)
        self.assertEqual(m["per_name"]["ZZZ"]["status"], "no_chain")
        self.assertEqual(m["per_name"]["NOQ"]["status"], "no_underlying_quote")
        self.assertEqual(m["per_name"]["SPY"]["status"], "ok")

    def test_deadline_skips_late_names(self):
        make_fixture(self.fx, {"SPY": 600.0})
        clock = Clock(dt.datetime(2026, 12, 7, 21, 25, tzinfo=dt.timezone.utc))    # 16:25 ET, past 16:20
        m = go(self.p(), CC.FixtureBroker(self.fx), CC.LocalSink(self.out), ["SPY"], clock)
        self.assertEqual(m["per_name"]["SPY"]["status"], "skipped_deadline")

    def test_batches_respect_100(self):
        seen = []

        class B(CC.FixtureBroker):
            async def market_data(self, equities=(), indices=(), options=()):
                seen.append(len(equities) + len(indices) + len(options))
                return await super().market_data(equities, indices, options)
        make_fixture(self.fx, {"SPY": 600.0})
        clock = Clock(dt.datetime(2026, 12, 7, 21, 0, 15, tzinfo=dt.timezone.utc))
        go(self.p(), B(self.fx), CC.LocalSink(self.out), ["SPY"], clock)
        self.assertTrue(max(seen) <= 100 and len(seen) > 3)

    def test_index_goes_as_index(self):
        got = {}

        class B(CC.FixtureBroker):
            async def market_data(self, equities=(), indices=(), options=()):
                if indices:
                    got.setdefault("idx", []).extend(indices)
                if equities:
                    got.setdefault("eq", []).extend(equities)
                return await super().market_data(equities, indices, options)
        make_fixture(self.fx, {"SPX": 6000.0, "SPY": 600.0})
        clock = Clock(dt.datetime(2026, 12, 7, 21, 0, 15, tzinfo=dt.timezone.utc))
        go(self.p(), B(self.fx), CC.LocalSink(self.out), ["SPX", "SPY"], clock)
        self.assertIn("SPX", got["idx"])
        self.assertNotIn("SPX", got["eq"])

    def test_session_close(self):
        try:
            import pandas_market_calendars  # noqa: F401
        except ImportError:
            self.skipTest("no pandas_market_calendars here (the box venv has it)")
        self.assertIs(CC.session_close(dt.date(2026, 12, 25)), False)
        self.assertEqual(CC.session_close(dt.date(2026, 12, 24)), dt.time(13, 0))
        self.assertEqual(CC.session_close(dt.date(2026, 12, 7)), dt.time(16, 0))

    def test_cli_broker_run_needs_creds_stdin(self):
        self.assertEqual(CC.main(["--dry-run", "--out", self.out]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=1)
