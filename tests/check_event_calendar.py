#!/usr/bin/env python3
"""
day_trader_pro/tests/check_event_calendar.py  v1.0
v1.0  2026-12-13  dtp REC-20261206-3 (operator-approved 2026-12-12) — new. Pins tools/event_calendar.py v1.0 and
      data/event_calendar.json: the multi-year FOMC / CPI / NFP study table. Offline, stdlib only (runs under the venv
      and bare python3). BORN RED on c4a68a0 (no tool, no table: every check).

  E1   the tool imports and the table loads: schema, use says record-only, a source block per kind with only
       federalreserve.gov / bls.gov URLs and a method, a coverage block
  E2   every row: an ISO date inside 2018-01-01..2027-12-31, a known kind, an HH:MM ET time; sorted by (date, kind);
       (date, kind) unique
  E3   no weekend row except an unscheduled meeting flagged weekend (2020-03-15, a Sunday); fomc / cpi / nfp never
  E4   coverage: the counts block equals the rows; each year 2018-2027 holds 8 scheduled FOMC decisions (2020: 7, the
       March 17-18 meeting cancelled), 12 CPI and 12 NFP releases (2025: 11 each, the shutdown)
  E5   FOMC anchors: 2024-12-18 and 2025-12-10 (SEP), 2024-11-07 (post-election Thursday), month-spanning
       2023-02-01 / 2018-08-01 / 2024-05-01, 2026-12-09 released; every 2027 row SCHEDULED; no 2025-08-22 decision
  E6   every scheduled FOMC row is the SECOND day of a two-day meeting (date == the meeting's end) at 14:00; a released
       row names its press release monetaryYYYYMMDD* whose date is the row's date
  E7   unscheduled / notation kept apart: 2019-10-11 11:00, 2020-03-03 10:00, 2020-03-15 17:00 are fomc_unscheduled;
       2020-03-23 is fomc_notation and NOT an event day under the default kinds, an event day with fomc_notation
  E8   CPI: 2024-12-11 released; the 2025 shutdown shifts 2025-10-24 and 2025-12-18 present, no 2025-11 release;
       2026-12-10 scheduled; every CPI row 08:30
  E9   NFP: 2024-12-06 released; 2025-11-20 (reference 2025-09) and 2025-12-16 present, no 2025-10 release;
       2027-12-03 scheduled; every NFP row 08:30
  E10  the API: events() filters by kind / span (inclusive, date or string), an unknown kind raises ValueError,
       kinds_on() lists a day's kinds, is_event_day() takes a date object
  E11  the CLI: --day on an event day exits 0 naming the kind, on a quiet day exits 1; --coverage prints every kind
  E12  record-only: no module outside tools/ and tests/ names event_calendar (the bot's Fed behaviour is untouched)
"""
import contextlib
import io
import json
import os
import re
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
sys.path.insert(0, TOOLS)
FAILS, RAN = [], []


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg[:400]}")
    if not ok:
        FAILS.append(n)


try:
    import event_calendar as EC
    T = EC.load()
    ERR = ""
except Exception as e:                       # noqa: BLE001 — absent on the base: every check is red
    EC, T, ERR = None, None, "%s: %s" % (type(e).__name__, e)


def rows(kind=None):
    return [r for r in T["events"] if kind is None or r["kind"] == kind]


def one(d, kind):
    hit = [r for r in T["events"] if r["date"] == d and r["kind"] == kind]
    return hit[0] if len(hit) == 1 else None


def main():
    print("CHECK EVENT CALENDAR (REC-20261206-3)")
    if EC is None:
        for n in ["E%d" % i for i in range(1, 13)]:
            ck(n, False, "tools/event_calendar.py or data/event_calendar.json missing: " + ERR)
        print("FAILED: " + " ".join(FAILS))
        return 1

    # E1
    src = T.get("sources", {})
    urls = [u for k in ("fomc", "cpi", "nfp") for u in src.get(k, {}).get("urls", [])]
    ok = (set(src) >= {"fomc", "cpi", "nfp"} and all(src[k].get("method") for k in ("fomc", "cpi", "nfp"))
          and urls and all(re.match(r"https://www\.(federalreserve|bls)\.gov/", u) for u in urls)
          and "record-only" in T.get("use", "").lower() and "counts" in T.get("coverage", {})
          and isinstance(T.get("events"), list) and T["span"] == ["2018-01-01", "2027-12-31"])
    ck("E1", ok, "%d source urls, %d rows" % (len(urls), len(T.get("events", []))))

    # E2
    bad = [r for r in T["events"] if not (re.fullmatch(r"\d{4}-\d\d-\d\d", r["date"]) and r["kind"] in EC.KINDS
                                          and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", r["time_et"])
                                          and "2018-01-01" <= r["date"] <= "2027-12-31")]
    keys = [(r["date"], r["kind"]) for r in T["events"]]
    ck("E2", not bad and keys == sorted(keys) and len(keys) == len(set(keys)),
       "bad=%s sorted=%s unique=%s" % (bad[:2], keys == sorted(keys), len(keys) == len(set(keys))))

    # E3
    wk = [r for r in T["events"] if date.fromisoformat(r["date"]).weekday() > 4]
    ck("E3", [(r["date"], r["kind"]) for r in wk] == [("2020-03-15", "fomc_unscheduled")]
       and all(r.get("weekend") for r in wk), "weekend rows: %s" % [(r["date"], r["kind"]) for r in wk])

    # E4
    cov, miss = EC.coverage(), []
    for k in EC.KINDS:
        for y in range(2018, 2028):
            n = sum(1 for r in rows(k) if r["date"][:4] == str(y))
            if cov.get(k, {}).get(str(y)) != n:
                miss.append("%s %d counts %s != rows %d" % (k, y, cov.get(k, {}).get(str(y)), n))
            want = {"fomc": 7 if y == 2020 else 8, "cpi": 11 if y == 2025 else 12,
                    "nfp": 11 if y == 2025 else 12}.get(k)
            if want is not None and n != want:
                miss.append("%s %d has %d, want %d" % (k, y, n, want))
    ck("E4", not miss, "; ".join(miss) or "fomc 8/yr (2020 7), cpi + nfp 12/yr (2025 11)")

    # E5
    a = {d: one(d, "fomc") for d in ("2024-12-18", "2025-12-10", "2024-11-07", "2023-02-01", "2018-08-01",
                                     "2024-05-01", "2026-12-09")}
    y27 = [r for r in rows("fomc") if r["date"][:4] == "2027"]
    ok = (all(a.values()) and a["2024-12-18"]["sep"] and a["2025-12-10"]["sep"]
          and a["2026-12-09"].get("status") == "released"
          and len(y27) == 8 and all(r["status"].startswith("scheduled") for r in y27)
          and one("2025-08-22", "fomc") is None)
    ck("E5", ok, "missing=%s 2027=%d" % ([d for d, r in a.items() if not r], len(y27)))

    # E6
    bad = []
    for r in rows("fomc"):
        end = r["meeting"].split("/")[-1]
        if not (r["two_day"] and r.get("second_day") and end == r["date"] and r["time_et"] == "14:00"):
            bad.append(r["date"])
        if r.get("status") == "released":
            m = re.fullmatch(r"monetary(\d{4})(\d\d)(\d\d)\w?", r.get("statement", ""))
            if not m or "%s-%s-%s" % m.groups() != r["date"]:
                bad.append(r["date"] + " statement")
    ck("E6", not bad, "bad=%s" % bad[:5])

    # E7
    u = {d: one(d, "fomc_unscheduled") for d in ("2019-10-11", "2020-03-03", "2020-03-15")}
    ok = (all(u.values()) and [u[d]["time_et"] for d in sorted(u)] == ["11:00", "10:00", "17:00"]
          and one("2020-03-23", "fomc_notation") is not None
          and not EC.is_event_day("2020-03-23") and EC.is_event_day("2020-03-23", ("fomc_notation",))
          and "fomc_notation" not in EC.DEFAULT_KINDS)
    ck("E7", ok, "unscheduled=%s" % {d: (r or {}).get("time_et") for d, r in u.items()})

    # E8
    c = rows("cpi")
    ok = (one("2024-12-11", "cpi") and one("2025-10-24", "cpi") and one("2025-12-18", "cpi")
          and not [r for r in c if r["date"][:7] == "2025-11"]
          and (one("2026-12-10", "cpi") or {}).get("status") == "scheduled"
          and all(r["time_et"] == "08:30" for r in c))
    ck("E8", bool(ok), "%d CPI rows" % len(c))

    # E9
    n = rows("nfp")
    ok = (one("2024-12-06", "nfp") and (one("2025-11-20", "nfp") or {}).get("reference_month") == "2025-09"
          and one("2025-12-16", "nfp") and not [r for r in n if r["date"][:7] == "2025-10"]
          and (one("2027-12-03", "nfp") or {}).get("status") == "scheduled"
          and all(r["time_et"] == "08:30" for r in n))
    ck("E9", bool(ok), "%d NFP rows" % len(n))

    # E10
    try:
        f = EC.events("fomc", "2024-01-01", date(2024, 12, 31))
        mix = EC.events(["cpi", "nfp"], "2025-12-01", "2025-12-31")
        try:
            EC.events("fed")
            raised = False
        except ValueError:
            raised = True
        ok = (len(f) == 8 and f[0]["date"] == "2024-01-31" and f[-1]["date"] == "2024-12-18"
              and [(r["date"], r["kind"]) for r in mix] == [("2025-12-16", "nfp"), ("2025-12-18", "cpi")]
              and raised and EC.kinds_on("2025-12-10") == ["fomc"]
              and EC.is_event_day(date(2025, 12, 18)) and not EC.is_event_day(date(2025, 12, 17)))
        ck("E10", ok, "2024 fomc=%d dec-2025 cpi/nfp=%s" % (len(f), [r["date"] for r in mix]))
    except Exception as e:                   # noqa: BLE001
        ck("E10", False, "%s: %s" % (type(e).__name__, e))

    # E11
    def cli(args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = EC.main(args)
        return rc, buf.getvalue()
    r1, o1 = cli(["--day", "2025-12-10"])
    r2, o2 = cli(["--day", "2025-12-13"])
    r3, o3 = cli(["--coverage"])
    ck("E11", r1 == 0 and "fomc" in o1 and r2 == 1 and r3 == 0 and all(k in o3 for k in EC.KINDS),
       "rc %s/%s/%s" % (r1, r2, r3))

    # E12
    users = []
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in (".git", "venv", "__pycache__", "tools", "tests")]
        for x in fn:
            if x.endswith(".py"):
                p = os.path.join(dp, x)
                try:
                    if "event_calendar" in open(p, errors="replace").read():
                        users.append(os.path.relpath(p, ROOT))
                except OSError:
                    pass
    ck("E12", not users, "readers outside tools/tests: %s" % users)

    print(("ALL PASS (%d)" % len(RAN)) if not FAILS else "FAILED: " + " ".join(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
