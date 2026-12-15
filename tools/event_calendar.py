#!/usr/bin/env python3
"""
day_trader_pro/tools/event_calendar.py  v1.0
v1.0  2026-12-13  dtp REC-20261206-3 (operator-approved 2026-12-12) — new. A MULTI-YEAR FOMC / CPI / NFP EVENT TABLE
      FOR STUDIES AND THE SWING SCREENER'S EVENT EXCLUSIONS. The only Fed table in hand covered 2026-09-25..12-03.
      data/event_calendar.json holds 2018-01-01..2027-12-31: scheduled FOMC decision days (the statement day = the
      second day of the two-day meeting, with SEP meetings marked), unscheduled / emergency FOMC meetings and FOMC
      notation votes as their own kinds, BLS CPI and Employment Situation (NFP) release days, each with its ET release
      time, its source URL (the JSON's "sources") and a per-kind / per-year coverage block. Every date comes from the
      Board's FOMC calendars / historical pages and press releases or the BLS release archives / schedules (fetched
      2026-12-13; see "sources"."method"); 2026-12-10 CPI and all of 2027 are SCHEDULED rows (status says so).
      RECORD-ONLY, CONTROL-SIDE: no trading code reads this; the bot's Fed-day behaviour is unchanged (the Fed-day
      detector stays dead). Stdlib only. Gate: tests/check_event_calendar.py E1-E12.

API
  events(kind=None, start=None, end=None)   rows sorted by date; kind = one kind, an iterable of kinds, or None (all)
  is_event_day(day, kinds=DEFAULT_KINDS)    True when DAY holds an event of any of KINDS
  kinds_on(day)                             the kinds on DAY (all kinds, notation votes included)
  coverage()                                {kind: {year: count}}
  DEFAULT_KINDS = ("fomc", "fomc_unscheduled", "cpi", "nfp")   (fomc_notation is opt-in)

CLI
  event_calendar.py [--kind K ...] [--start YYYY-MM-DD] [--end YYYY-MM-DD]   list rows (date kind time_et status)
  event_calendar.py --day YYYY-MM-DD                                         the events on one day (exit 1 if none)
  event_calendar.py --coverage                                               counts per kind per year
"""
import argparse
import json
import os
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(os.path.dirname(HERE), "data", "event_calendar.json")
KINDS = ("fomc", "fomc_unscheduled", "fomc_notation", "cpi", "nfp")
DEFAULT_KINDS = ("fomc", "fomc_unscheduled", "cpi", "nfp")
_CACHE = {}


def _iso(d):
    if d is None:
        return None
    if isinstance(d, date):
        return d.isoformat()
    return date.fromisoformat(str(d)).isoformat()      # validates the string


def load(path=None):
    """The whole table (cached per path)."""
    p = path or PATH
    if p not in _CACHE:
        with open(p) as fh:
            _CACHE[p] = json.load(fh)
    return _CACHE[p]


def _kinds(kind):
    if kind is None:
        return set(KINDS)
    ks = {kind} if isinstance(kind, str) else set(kind)
    bad = ks - set(KINDS)
    if bad:
        raise ValueError("unknown kind(s) %s; known: %s" % (sorted(bad), ", ".join(KINDS)))
    return ks


def events(kind=None, start=None, end=None, path=None):
    ks, a, b = _kinds(kind), _iso(start), _iso(end)
    return [r for r in load(path)["events"]
            if r["kind"] in ks and (a is None or r["date"] >= a) and (b is None or r["date"] <= b)]


def kinds_on(day, path=None):
    d = _iso(day)
    return sorted({r["kind"] for r in load(path)["events"] if r["date"] == d})


def is_event_day(day, kinds=DEFAULT_KINDS, path=None):
    ks = _kinds(kinds)
    return any(k in ks for k in kinds_on(day, path))


def coverage(path=None):
    return load(path)["coverage"]["counts"]


def main(argv=None):
    ap = argparse.ArgumentParser(description="FOMC / CPI / NFP event table (record-only, control-side)")
    ap.add_argument("--kind", action="append", choices=KINDS)
    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--day")
    ap.add_argument("--coverage", action="store_true")
    a = ap.parse_args(argv)
    if a.coverage:
        cov = coverage()
        years = sorted({y for v in cov.values() for y in v})
        print("%-17s " % "kind" + " ".join("%4s" % y for y in years))
        for k in KINDS:
            print("%-17s " % k + " ".join("%4d" % cov.get(k, {}).get(y, 0) for y in years))
        return 0
    if a.day:
        rows = events(None, a.day, a.day)
        for r in rows:
            print("%s  %-16s %s  %s" % (r["date"], r["kind"], r["time_et"], r.get("status", "released")))
        if not rows:
            print("%s  no event in the table" % _iso(a.day))
        return 0 if rows else 1
    for r in events(a.kind, a.start, a.end):
        print("%s  %-16s %s  %s" % (r["date"], r["kind"], r["time_et"], r.get("status", "released")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
