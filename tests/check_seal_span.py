#!/usr/bin/env python3
"""
day_trader_pro/tests/check_seal_span.py  v1.1
v1.1  2026-12-09  dtp r609 / SEAL.2 (REC-20261209-7, operator-approved 2026-12-09). Pins seal_span v1.1. BORN RED on
      050ea78 at S7 S8.
  S7  THE AUDIT READS THE CANONICAL LINE ONLY: an item re-sealed FORWARD 2026-12-10..12-23 that still carries its old
      "Sealed: 2027-02-08..2027-03-05" Days text and "was FORWARD to 2027-03-05" status is NOT listed by future_spans
      (its line starts the next session); an item with only free text (2027-01-04 "from" seal) still is; and the
      audit and used_days agree on what each item holds
  S8  extend_forward: 2026-12-10..12-23 + 10 -> 20 sessions cumulative (12-24 half day, 12-25 and 01-01 holidays
      skipped), the "- Sealed span: FORWARD" line names the new span and the cap; at 30 it returns None, and a
      span of 25 grows by 5 only
v1.0  2026-12-09  dtp r608 / SEAL.1 (REC-20261208-8, operator-approved 2026-12-09) — new. Pins tools/seal_span.py v1.0
      and daily_recap v1.10: a new queue item's sealed span is an unused PAST span inside the warehouse window, else a
      FORWARD window starting the next session, never a far-future one. The 12-08 recap queued WS.54 sealed
      2028-07-03..08-25 and WS.55 2028-08-28..10-20 (each after the earlier items' spans): blind n=0, forwarded ~20
      months. Fixture queues only; no S3, no box, no session. BORN RED on e15643f (S1 S2 S3 S4 S5).

  S1  the picker takes the LATEST run of N unused past sessions: never DAY, never a day a queue item sealed (a full
      range, a year-less range, an open "from X" seal), never before 2026-10-26, never a half day
  S2  no unused past run of N: FORWARD, the next N sessions from the session after DAY (2026-11-27 / 12-24 half days
      skipped), the line says FORWARD and "starting tomorrow"; never a 2027+ start for a 2026-12 day
  S3  THE 12-08 WALK: a queue holding WS.53-WS.55's 2028 spans and two Runaway proposals whose "days" name no dates:
      append writes each a "- Sealed span:" line, the first the latest unused past run, the second a different
      (non-overlapping) span, no date in either item after the next session; parse_queue reads both OPEN
  S4  validate refuses a proposal whose "days" names 2028-07-03..2028-08-25 ("a sealed span in the future") and
      queues its clean sibling; a re-run of append adds nothing
  S5  future_spans lists WS.54 and WS.55 from the 12-08 text and not a year-less "08-28..09-03" outside a seal clause
  S6  the prompt asks for sealed_sessions and no sealed dates (prompt v1.12); the old "normally forward sessions after
      DAY" rule is gone
"""
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
sys.path.insert(0, ROOT)
sys.path.insert(0, TOOLS)
TMP = tempfile.mkdtemp(prefix="check_seal_span_")
FAILS, RAN = [], []


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg[:400]}")
    if not ok:
        FAILS.append(n)


try:
    import seal_span as SS
except Exception as e:                       # noqa: BLE001 — absent on the base: the checks that need it are red
    SS, SS_ERR = None, "%s: %s" % (type(e).__name__, e)
import daily_recap as DR                     # noqa: E402
import market_calendar as MC                 # noqa: E402
import study_dispatch as SD                  # noqa: E402

DAY = "2026-12-09"
TOMORROW = "2026-12-10"
ISO = re.compile(r"\b20\d\d-\d\d-\d\d\b")

HEAD = """# WEEKEND STUDIES

## QUEUE

"""
ITEM = """### WS.%d — fixture %d
- Status: %s
- Days: %s

"""


def queue(rows, tail="## DONE\n(none)\n"):
    return HEAD + "".join(ITEM % (n, n, st, days) for n, st, days in rows) + tail


def sess(a, b):
    out, x = [], date.fromisoformat(a)
    while x <= date.fromisoformat(b):
        if MC.is_trading_day(x) and not MC.is_half_day(x):
            out.append(x.isoformat())
        x = date.fromordinal(x.toordinal() + 1)
    return out


def proposal(title, **over):
    p = {"title": title, "hypothesis": "h", "evidence": "the day: -$100.00", "data": "warehouse, mainline()",
         "blind": "the seal the appender writes, run once", "change": "one gate", "why": "two trades, window n=190",
         "arms": "A = the book; B = the gate", "model": "1m marks, exits at the 1m mark",
         "positive_control": "arm A reproduces booked pnl_usd within 5%",
         "days": "Design: every session in the window outside the sealed span; FORWARD if the sealed span holds fewer "
                 "than 40 Runaway trades. It must hold without 2026-12-09.",
         "pass_bar": "EV/trade beats A with a day-bootstrap 95% interval; prune ledger",
         "outcome": "TUNE (the gate) or KEEP", "setup": "RunawayContinuation", "sealed_sessions": 5}
    p.update(over)
    return p


def notes(props):
    return {"revision": "r", "headline": ["h"], "day_note": ["d"], "symbols": {}, "section1_close": ["c"],
            "studies_intro": ["i"], "studies": [], "study_recs": [], "proposals_intro": ["p"], "proposals": props,
            "code_intro": ["c"], "code": [], "cash_verdict": ["v"],
            "maintenance": {"id": "HYG.9", "backlog": "OTV5", "title": "t", "what": "w", "why": "y", "risk": "r",
                            "proof": "p", "when": "weekday", "when_reason": "control-side"}, "sources": ["s"]}


# the 12-08 queue shape: earlier past seals, open "from" seals, and the walked-forward 2028 spans
WALK = queue([
    (13, "DONE 2026-11-21 — FAIL", "Design 10-26..11-06. Sealed: 2026-11-09..2026-11-20, scored once."),
    (38, "OPEN", "Design 10-26..12-03. Sealed 12-04..12-18 Runaway sessions, scored once."),
    (53, "FORWARD to 2028-06-30 — n=0", "Design: 2026-10-26 through the last session before the seal (including "
         "2026-12-07). Sealed: 2028-02-28..2028-06-30, forward sessions no prior queue item has sealed, scored once."),
    (54, "FORWARD to 2028-08-25 — the sealed span 2028-07-03..2028-08-25 holds 0 trades",
         "Design: 2026-10-26 through the last session before the seal (including 2026-12-08). Sealed: "
         "2028-07-03..2028-08-25, the next span no queue item has sealed, forward sessions scored once."),
    (55, "FORWARD to 2028-10-20 — n=0", "Design: 2026-10-26 through the last session before the seal (including "
         "2026-12-08). Sealed: 2028-08-28..2028-10-20, the next span no queue item has sealed after the proposal "
         "above, forward sessions scored once."),
])


def s1():
    if SS is None:
        return ck("S1", False, "tools/seal_span.py missing (%s)" % SS_ERR)
    q = queue([(1, "DONE", "Sealed: 2026-11-30..2026-12-04, scored once."),
               (2, "OPEN", "Sealed days 11-16..11-20 (year-less)."),
               (3, "FORWARD to 2027-01-08", "Sealed: index PARK sessions from 2026-12-07 on, scored once.")])
    r = SS.pick(q, DAY, 5)
    used = set(sess("2026-11-30", "2026-12-04")) | set(sess("2026-11-16", "2026-11-20")) | set(sess("2026-12-07", DAY))
    # back from 12-08: 12-07..12-08 and 11-30..12-04 sealed; 11-27 (half) and 11-26 (holiday) are no sessions; 11-23..25
    # is a run of 3 before 11-16..20 (sealed) breaks it, so the latest run of 5 is 11-09..11-13
    exp = sess("2026-11-09", "2026-11-13")
    ok = (r["kind"] == "past" and r["sessions"] == exp and not (set(r["sessions"]) & used)
          and DAY not in r["sessions"] and min(r["sessions"]) >= SS.WINDOW_START
          and "2026-11-27" not in r["sessions"] and r["line"].startswith("Sealed span: 2026-11-09..2026-11-13"))
    r2 = SS.pick(queue([]), DAY, 10)
    ok2 = r2["kind"] == "past" and r2["sessions"] == sess("2026-11-01", "2026-12-08")[-10:]
    ck("S1", ok and ok2, "picked %s (want %s..%s); empty queue %s..%s" % (
        r["line"][:90], exp[0], exp[-1], r2["start"], r2["end"]))


def s2():
    if SS is None:
        return ck("S2", False, "tools/seal_span.py missing (%s)" % SS_ERR)
    q = queue([(1, "OPEN", "Sealed: every Runaway fire from 2026-10-26 on, scored once.")])
    r = SS.pick(q, DAY, 15)
    exp = []
    x = date.fromisoformat(DAY)
    while len(exp) < 15:
        x = date.fromordinal(x.toordinal() + 1)
        if MC.is_trading_day(x) and not MC.is_half_day(x):
            exp.append(x.isoformat())
    r3 = SS.pick(queue([(2, "OPEN", "Sealed: 2026-11-16..2026-11-16.")]), DAY, 20)   # longest unsealed run is 15
    ok = (r["kind"] == "forward" and r["sessions"] == exp and r["start"] == TOMORROW and "2026-12-24" not in exp
          and "FORWARD" in r["line"] and "starting tomorrow" in r["line"] and r["end"] < "2027-02-01"
          and r3["kind"] == "forward" and r3["start"] == TOMORROW)
    ck("S2", ok, "%s | 20 around a sealed 11-16: %s %s..%s" % (r["line"][:120], r3["kind"], r3["start"], r3["end"]))


def s3_s4():
    qp = os.path.join(TMP, "WEEKEND_STUDIES.md")
    open(qp, "w").write(WALK)
    n = notes([proposal("Runaway fires far into the run"), proposal("Runaway early exit at five minutes")])
    try:
        new, ids, why = DR.append(WALK, DAY, n)
    except Exception as e:                   # noqa: BLE001
        new, ids, why = WALK, {}, "%s: %s" % (type(e).__name__, e)
    blocks = [new.split("### %s " % w, 1)[-1].split("\n### ", 1)[0].split("\n## DONE", 1)[0]
              for w in ids.values()] if ids else []
    lines = [re.findall(r"^- Sealed span: .*$", b, re.M) for b in blocks]
    late = [d for b in blocks for d in ISO.findall(b) if d > TOMORROW]
    spans = []
    for ls in lines:
        m = re.search(r"(\d{4}-\d\d-\d\d)\.\.(\d{4}-\d\d-\d\d)", ls[0]) if ls else None
        spans.append(set(sess(m.group(1), m.group(2))) if m else None)
    # unsealed past in WALK: 10-26..11-06 and 11-23..12-03 (11-09..20 and 12-04..18 are sealed; the 2028 spans are not past)
    first_ok = bool(spans) and spans[0] is not None and spans[0] == set(sess("2026-11-23", "2026-12-03")[-5:])
    disjoint = len(spans) == 2 and None not in spans and not (spans[0] & spans[1])
    parsed = {it["id"]: it["status"] for it in SD.parse_queue(new)}
    ok3 = (len(ids) == 2 and all(len(ls) == 1 for ls in lines) and not late and first_ok and disjoint
           and all(parsed.get(w, "").startswith("OPEN") for w in ids.values()))
    ck("S3", ok3, "ids %s (%s); sealed lines %s; dates after %s: %s" % (
        sorted(ids.values()), why, [ls[0][:70] if ls else None for ls in lines], TOMORROW, sorted(set(late))[:4]))

    bad = proposal("Runaway late fire skip", days="Design: 2026-10-26..2026-12-08. Sealed: 2028-07-03..2028-08-25, "
                   "the next span no queue item has sealed.")
    good = proposal("Runaway premarket extreme wait")
    n4 = notes([bad, good])
    fatal, refused, _mp = DR.validate(n4, WALK, DAY)
    try:
        new4, ids4, _w = DR.append(WALK, DAY, n4)
        again, ids4b, why4b = DR.append(new4, DAY, n4)
    except Exception as e:                   # noqa: BLE001
        new4, ids4, ids4b, why4b, again = WALK, {}, {"err": 1}, "%s" % e, ""
    blk4 = (new4.split("### %s " % ids4[1], 1)[-1].split("\n## DONE", 1)[0]) if 1 in ids4 else ""
    ok4 = (not fatal and 0 in refused and any("future" in r for r in refused[0]) and 1 not in refused
           and list(ids4) == [1] and "- Sealed span:" in blk4 and not [d for d in ISO.findall(blk4) if d > TOMORROW]
           and not ids4b and again == new4)
    ck("S4", ok4, "refused %s; queued %s; re-run %s (%s)" % (refused, ids4, ids4b, why4b))


def s5():
    if SS is None:
        return ck("S5", False, "tools/seal_span.py missing (%s)" % SS_ERR)
    q = WALK.replace("## DONE", "### WS.11 — era\n- Status: DONE — excluding 08-28..09-03 gives n=87\n\n## DONE")
    fut = SS.future_spans(q, DAY)
    ids = sorted({r[0] for r in fut})
    ok = ("WS.54" in ids and "WS.55" in ids and "WS.53" in ids and "WS.11" not in ids and "WS.13" not in ids
          and "WS.38" not in ids and ("WS.54", "2028-07-03", "2028-08-25") in fut)
    ck("S5", ok, "future spans: %s" % fut)


def s6():
    pr = re.sub(r"\s+", " ", open(os.path.join(TOOLS, "daily_recap.prompt"), encoding="utf-8").read())
    ok = ("daily_recap.prompt v1.12" in pr and '"sealed_sessions"' in pr and "NAME NO SEALED DATES" in pr
          and "normally forward sessions after DAY" not in pr)
    ck("S6", ok, "prompt v1.12 / sealed_sessions / no sealed dates / old rule gone")


def s7():
    if SS is None:
        return ck("S7", False, "tools/seal_span.py missing (%s)" % SS_ERR)
    q = HEAD + """
### WS.46 — Runaway second entry
- Status: FORWARD to 2026-12-23 — re-sealed after the r608 fix (was FORWARD to 2027-03-05).
- Days: Design: 10-26..11-30. Sealed: 2027-02-08..2027-03-05, forward sessions no prior queue item has sealed.
- Sealed span: FORWARD 2026-12-10..2026-12-23 (the next 10 sessions from 2026-12-10)
- Note 2026-12-09: re-sealed; the old seal 2027-02-08..2027-03-05 is superseded.

### WS.44 — Runaway released fire
- Status: FORWARD to 2027-02-04 — waiting.
- Days: Design 10-26..11-25. Sealed: Runaway sessions from 2027-01-04, scored once.

## DONE
(none)
"""
    fut = SS.future_spans(q, DAY)
    ids = sorted({r[0] for r in fut})
    used = SS.used_days(q, DAY)
    ok = (ids == ["WS.44"] and ("WS.44", "2027-01-04", "open") in fut
          and date(2026, 12, 10) in used and date(2027, 2, 8) not in used)
    ck("S7", ok, "future spans %s (want WS.44 only; WS.46's legacy 2027 text ignored); 2027-02-08 used: %s"
       % (fut, date(2027, 2, 8) in used))


def s8():
    if SS is None or not hasattr(SS, "extend_forward"):
        return ck("S8", False, "seal_span has no extend_forward")
    e = SS.extend_forward("2026-12-10", "2026-12-23", 10, 30, day="2026-12-23")
    first = sess("2026-12-10", "2026-12-23")
    ok = (len(first) == 10 and e and len(e["sessions"]) == 20 and e["sessions"][:10] == first
          and e["added"] == e["sessions"][10:] and not {"2026-12-24", "2026-12-25", "2027-01-01"} & set(e["sessions"])
          and e["line"].startswith("Sealed span: FORWARD 2026-12-10..%s (20 sessions" % e["end"]) and "cap 30" in e["line"])
    e2 = SS.extend_forward("2026-12-10", e["end"], 10, 30) if e else None
    e3 = SS.extend_forward(e2["start"], e2["end"], 10, 30) if e2 else "x"
    big = SS.extend_forward("2026-12-10", (e2 or {}).get("sessions", ["2026-12-10"] * 25)[24], 10, 30) if e2 else None
    ok2 = e2 and len(e2["sessions"]) == 30 and e3 is None and big and len(big["added"]) == 5
    ck("S8", bool(ok and ok2), "%s; 30 -> %s; 25 + %s" % (e and e["line"][:90], e3, big and len(big["added"])))


def main():
    print("check_seal_span v1.1 on %s" % ROOT)
    s1()
    s2()
    s3_s4()
    s5()
    s6()
    s7()
    s8()
    shutil.rmtree(TMP, ignore_errors=True)
    if FAILS:
        print("FAIL (%d of %d): %s" % (len(FAILS), len(RAN), " ".join(FAILS)))
        return 1
    print("ALL PASS (%d)" % len(RAN))
    return 0


if __name__ == "__main__":
    sys.exit(main())
