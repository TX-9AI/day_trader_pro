#!/usr/bin/env python3
"""
day_trader_pro/known_bad.py — v1.0
v1.0  2026-12-13  dtp r612 / RPT.35 (REC-20261203-8, the operator's yes 2026-12-08) — NEW. THE CONDUCTOR'S REPORTS WAIT
      FOR A FLAGGED KNOWN-BAD ROW'S CORRECTION. 2026-10-27: CVX 006f6eca was booked at 1.25 by EOD.3 and corrected on the
      box and in the warehouse to 4.28 (+$976) AFTER the 16:05 drain, so the conductor's PNL and R_LEDGER reports carried
      the day at -$2,606 while the rebuilt warehouse bundle read -$182. The process rule adopted that night (correct a
      known-bad row BEFORE the reports) had no tooling: nothing told the conductor a row was known bad.

      A known-bad row is FLAGGED here (by the operator or the reviewing agent) the moment it is known; eod_conductor_v2
      v2.23 reads open_flags(day) after the takedown and, when any flag for the day is open, HOLDS the P&L headline and
      the eod_analysis report run (the close itself - drain, verify, takedown - is never held), logs REPORTS HELD and
      sends one line naming the rows. Once every flag for the day is RESOLVED (the row corrected on the box and in the
      warehouse), `release DAY` runs exactly the reports the conductor held (eod_conductor_v2.run_reports) and records
      that it did. Nothing waits under the fleet lock: a hold is a record, not a sleep.

STORE  ~/reviews/known_bad/<DAY>.jsonl, append-only events (never rewritten):
         {"event": "flag",    "day", "symbol", "trade_id", "reason",  "at"}
         {"event": "resolve", "day", "trade_id", "how", "at"}
         {"event": "held",    "day", "trade_ids", "at"}         (written by the conductor)
         {"event": "released","day", "rc", "at"}                (written by release)
       A flag is OPEN until a later resolve names its trade_id. A malformed line is skipped and counted, never fatal.

CLI    known_bad.py flag DAY SYMBOL TRADE_ID "reason"
       known_bad.py resolve DAY TRADE_ID "how it was corrected"
       known_bad.py list [DAY]                 open + resolved flags, held / released state
       known_bad.py release DAY [--dry-run]    run the held reports once no flag for DAY is open (refused otherwise)
Exit codes: 0 ok, 2 bad args, 3 refused (open flags / not held / unknown trade id), 4 the report run failed.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys

STORE_DIR = os.path.expanduser("~/reviews/known_bad")
_DAY_RX = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _path(day: str, store=None) -> str:
    if not _DAY_RX.match(day or ""):
        raise ValueError(f"bad day {day!r} (YYYY-MM-DD)")
    return os.path.join(store or STORE_DIR, f"{day}.jsonl")


def events(day: str, store=None) -> tuple:
    """-> ([event dicts in file order], n_malformed)."""
    p = _path(day, store)
    out, bad = [], 0
    if not os.path.exists(p):
        return out, 0
    with open(p, encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if not ln:
                continue
            try:
                e = json.loads(ln)
                if not isinstance(e, dict) or "event" not in e:
                    raise ValueError
            except ValueError:
                bad += 1
                continue
            out.append(e)
    return out, bad


def _append(day: str, rec: dict, store=None) -> dict:
    p = _path(day, store)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    rec = dict(rec, day=day, at=_now())
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return rec


def state(day: str, store=None) -> dict:
    """-> {"open": [flag], "resolved": [flag + how], "held": bool, "released": bool, "malformed": n}."""
    evs, bad = events(day, store)
    flags, how = {}, {}
    held = released = False
    for e in evs:
        k = e.get("event")
        tid = str(e.get("trade_id") or "")
        if k == "flag" and tid:
            flags[tid] = e
            how.pop(tid, None)                       # a re-flag after a resolve opens it again
        elif k == "resolve" and tid in flags:
            how[tid] = e.get("how", "")
        elif k == "held":
            held, released = True, False
        elif k == "released" and e.get("rc") == 0:
            released = True
    open_ = [f for t, f in flags.items() if t not in how]
    res = [dict(f, how=how[t]) for t, f in flags.items() if t in how]
    return {"open": open_, "resolved": res, "held": held, "released": released, "malformed": bad}


def open_flags(day: str, store=None) -> list:
    """The conductor's question: the day's flags not yet resolved. Never raises (a broken store reads as none open
    and is said so by the caller's log only if it can be read at all)."""
    try:
        return state(day, store)["open"]
    except Exception:                                           # noqa: BLE001
        return []


def flag(day, symbol, trade_id, reason, store=None) -> dict:
    if not str(trade_id).strip() or not str(reason).strip():
        raise ValueError("trade_id and reason are required")
    return _append(day, {"event": "flag", "symbol": str(symbol).upper(), "trade_id": str(trade_id).strip(),
                         "reason": str(reason).strip()}, store)


def resolve(day, trade_id, how, store=None) -> dict:
    st = state(day, store)
    if str(trade_id) not in {f["trade_id"] for f in st["open"]}:
        raise LookupError(f"no open flag for {trade_id} on {day}")
    if not str(how).strip():
        raise ValueError("say how it was corrected")
    return _append(day, {"event": "resolve", "trade_id": str(trade_id), "how": str(how).strip()}, store)


def mark_held(day, trade_ids, store=None) -> dict:
    return _append(day, {"event": "held", "trade_ids": list(trade_ids)}, store)


def hold_line(day, flags) -> str:
    rows = ", ".join(f"{f.get('symbol', '?')} {f.get('trade_id')} ({f.get('reason', '')[:60]})" for f in flags)
    return (f"⚠️ EOD {day}: REPORTS HELD - {len(flags)} known-bad row(s) not yet corrected: {rows}. The close is done. "
            f"Correct the row(s), then: known_bad.py resolve {day} <trade_id> \"how\"; known_bad.py release {day}")


def release(day, runner=None, store=None, dry=False) -> int:
    st = state(day, store)
    if st["open"]:
        print(f"REFUSED: {len(st['open'])} flag(s) for {day} still open: "
              + ", ".join(f["trade_id"] for f in st["open"]))
        return 3
    if not st["held"]:
        print(f"REFUSED: the conductor held no reports for {day} (nothing to release)")
        return 3
    if st["released"]:
        print(f"REFUSED: the held reports for {day} were already released")
        return 3
    if dry:
        print(f"DRY RUN: would run the held reports for {day}")
        return 0
    if runner is None:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import eod_conductor_v2 as C                            # noqa: E402
        runner = C.run_reports
    try:
        runner(day)
        rc = 0
    except Exception as exc:                                    # noqa: BLE001
        print(f"the report run failed: {exc}")
        rc = 4
    _append(day, {"event": "released", "rc": rc}, store)
    print(f"RELEASED {day}: reports {'ran' if rc == 0 else 'FAILED'}")
    return rc


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    try:
        if a[:1] == ["flag"] and len(a) == 5:
            print(json.dumps(flag(a[1], a[2], a[3], a[4])))
            return 0
        if a[:1] == ["resolve"] and len(a) == 4:
            print(json.dumps(resolve(a[1], a[2], a[3])))
            return 0
        if a[:1] == ["release"] and len(a) in (2, 3):
            return release(a[1], dry="--dry-run" in a[2:])
        if a[:1] == ["list"] and len(a) in (1, 2):
            days = [a[1]] if len(a) == 2 else sorted(
                f[:-6] for f in os.listdir(STORE_DIR) if f.endswith(".jsonl")) if os.path.isdir(STORE_DIR) else []
            for d in days:
                st = state(d)
                print(f"{d}  open={len(st['open'])} resolved={len(st['resolved'])} held={st['held']} "
                      f"released={st['released']}" + (f" malformed={st['malformed']}" if st["malformed"] else ""))
                for f in st["open"]:
                    print(f"   OPEN     {f.get('symbol')} {f['trade_id']}  {f.get('reason')}")
                for f in st["resolved"]:
                    print(f"   RESOLVED {f.get('symbol')} {f['trade_id']}  {f.get('how')}")
            return 0
    except LookupError as exc:
        print(f"REFUSED: {exc}")
        return 3
    except ValueError as exc:
        print(f"bad args: {exc}")
        return 2
    print(__doc__.split("CLI", 1)[1].split("Exit codes")[0].strip())
    return 2


if __name__ == "__main__":
    sys.exit(main())
