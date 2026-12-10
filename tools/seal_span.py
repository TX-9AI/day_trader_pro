#!/usr/bin/env python3
"""
day_trader_pro/tools/seal_span.py  v1.1
v1.1  2026-12-09  dtp r609 / SEAL.2 (REC-20261209-7, operator-approved 2026-12-09). TWO CHANGES FOR THE FORWARD
      BLIND READ (study_dispatch v1.11). (1) THE AUDIT READS THE CANONICAL LINE ONLY: future_spans() read the whole
      item text, so after the 12-09 re-seal it still listed WS.46..WS.57 at their old 2027-2029 spans (the legacy
      Days / Status free text the items keep); it now reads an item's "- Sealed span:" line(s) only, when it has one,
      exactly as used_days does (one helper, seal_text()); an item with no such line is still read from its free text.
      (2) extend_forward(start, end, by, cap): the next `by` sessions after END appended to the forward span
      START..END, cumulative and capped at `cap` (MAX_SESSIONS, 30) sessions in all; it returns the new end, the
      session list and the item's new "- Sealed span:" line, or None at the cap. Gate: tests/check_seal_span.py v1.1
      S7 (red on 050ea78) and S8.
v1.0  2026-12-09  dtp r608 / SEAL.1 (REC-20261208-8, operator-approved 2026-12-09) — new. THE SEALED SPAN OF A NEW
      QUEUE ITEM IS PICKED BY CODE: AN UNUSED PAST SPAN INSIDE THE WAREHOUSE WINDOW, ELSE A FORWARD WINDOW STARTING
      TOMORROW. Before this the daily recap's headless session wrote each item's sealed days as free text under the
      prompt rule "sealed days that NO prior study in the queue has used, normally forward sessions after DAY", and the
      dispatcher sealed that text verbatim. Each new item had to clear every earlier item's FORWARD span, so the spans
      walked forward one block per item: WS.46 2027-02-08.., WS.47 2027-03-08.., ... WS.53 2028-02-28..06-30, WS.54
      2028-07-03..08-25, WS.55 2028-08-28..10-20, and WS.56 / WS.57 ("the next span no queue item has sealed") were
      resolved by their study agents to 2028-10-23..12-15 and 2028-12-18..2029-02-09. Every blind read was n=0 and
      every item forwarded ~2 years.
      pick(queue_text, day, sessions) walks back from the session before DAY (DAY is the motivating evidence) to
      WINDOW_START (2026-10-26, the warehouse's OTV5 window) and returns the LATEST run of `sessions` consecutive
      trading sessions (13:00 half days are non-trading by the operator's ruling) that no queue item has sealed
      (used_days). With no such run it returns the next `sessions` sessions starting the trading day after DAY,
      labelled FORWARD and saying why; a forward window never moves past tomorrow for another item's sake.
      used_days reads every "Sealed span:" line this module writes and the legacy free-text sealed ranges
      ("Sealed: 2027-02-08..2027-03-05", "sealed days 11-30..12-18", "Sealed: index PARK sessions from 2026-12-21",
      "every PARK trade from 2026-11-30"): a range or a "from" date within SEAL_CONTEXT characters after a word
      starting "seal"; a year-less MM-DD takes the year that puts it nearest DAY (a range's end takes its start's
      year, rolling one year on when it would fall before the start); an open "from X" seal holds X through DAY.
      An item that carries a "- Sealed span:" line is read from that line only. future_spans(queue_text, day) lists
      the item ids whose sealed span starts after the next trading day (the audit; tests/check_seal_span.py S5).
"""
import os
import re
import sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import market_calendar        # noqa: E402

WINDOW_START = "2026-10-26"     # the warehouse's OTV5 window (review_kit.WINDOW_START)
DEFAULT_SESSIONS = 10           # two trading weeks when a proposal does not say how many it needs
MIN_SESSIONS, MAX_SESSIONS = 3, 30
SEAL_CONTEXT = 140              # how far after a "seal" word a date range still belongs to it
CANON = "Sealed span"           # the line render writes: "- Sealed span: <a>..<b> (...)"

_D = r"(?:(\d{4})-)?(\d{1,2})-(\d{1,2})"
RANGE_RX = re.compile(_D + r"\s*(?:\.\.|–|—|to|through)\s*" + _D)
FROM_RX = re.compile(r"\bfrom\s+" + _D + r"(?!\s*(?:\.\.|–|—|to\b|through\b))")
SEAL_RX = re.compile(r"\bseal", re.I)
HEAD_RX = re.compile(r"^#{3,4} (WS\.\d+[a-z]?)\b", re.M)


def is_session(d):
    """A trading day that is not a 13:00 half day (the operator, 2026-11-22: half days are bank holidays)."""
    return market_calendar.is_trading_day(d) and not market_calendar.is_half_day(d)


def next_session(d):
    x = d + timedelta(days=1)
    while not is_session(x):
        x += timedelta(days=1)
    return x


def prev_session(d):
    x = d - timedelta(days=1)
    while not is_session(x):
        x -= timedelta(days=1)
    return x


def _mk(y, m, d, ref_year=None, near=None):
    """A year-less MM-DD takes ref_year (a range's end: its start's year) or the year that puts it nearest `near`."""
    m, d = int(m), int(d)
    try:
        if y or ref_year:
            return date(int(y) if y else ref_year, m, d)
        near = near or date.fromisoformat(WINDOW_START)
        return min((date(near.year + k, m, d) for k in (-1, 0, 1)), key=lambda x: abs((x - near).days))
    except ValueError:
        return None


def _days(a, b):
    out, x = set(), a
    while x <= b and len(out) < 2000:
        out.add(x)
        x += timedelta(days=1)
    return out


def item_spans(text, day):
    """-> [(start, end)] sealed date ranges named in one item's text (end None for an open "from X" seal)."""
    spans = []
    for s in SEAL_RX.finditer(text):
        seg = text[s.start(): s.start() + SEAL_CONTEXT]
        seg = re.split(r"\n(?=- |#)", seg)[0]          # never run into the next field or item
        r = RANGE_RX.search(seg)
        f = FROM_RX.search(seg)
        if r and (not f or r.start() <= f.start()):
            a = _mk(r.group(1), r.group(2), r.group(3), near=day)
            b = _mk(r.group(4), r.group(5), r.group(6), ref_year=a.year if a and not r.group(4) else None, near=day)
            if a and b and b < a and not r.group(4):
                b = _mk(a.year + 1, r.group(5), r.group(6))
            if a and b and a <= b:
                spans.append((a, b))
        elif f:
            a = _mk(f.group(1), f.group(2), f.group(3), near=day)
            if a:
                spans.append((a, None))
    return spans


def items(queue_text):
    """-> [(id, text)] for every '### WS.n' / '#### WS.na' block in the file (QUEUE and DONE)."""
    hs = list(HEAD_RX.finditer(queue_text))
    return [(h.group(1), queue_text[h.start(): hs[k + 1].start() if k + 1 < len(hs) else len(queue_text)])
            for k, h in enumerate(hs)]


def seal_text(txt):
    """The part of one item's text that records its seal: its "- Sealed span:" line(s) when it has any (an item this
    module sealed: the line is the record, and the legacy Days / Status text it keeps is history), else all of it."""
    canon = [ln for ln in txt.splitlines() if ln.startswith("- %s:" % CANON)]
    return "\n".join(canon) if canon else txt


def used_days(queue_text, day):
    day = date.fromisoformat(str(day))
    used = set()
    for _iid, txt in items(queue_text) or [("", queue_text)]:
        for a, b in item_spans(seal_text(txt), day):
            used |= _days(a, b if b else day)
    return used


def pick(queue_text, day, sessions=None, window_start=WINDOW_START):
    """-> {kind: "past"|"forward", start, end, sessions: [iso], line: the item's "- Sealed span:" text}."""
    day = date.fromisoformat(str(day))
    n = sessions if isinstance(sessions, int) and not isinstance(sessions, bool) else DEFAULT_SESSIONS
    n = max(MIN_SESSIONS, min(MAX_SESSIONS, n))
    used = used_days(queue_text, day)
    lo = date.fromisoformat(window_start)
    run, x = [], prev_session(day)
    while x >= lo:
        if x in used:
            run = []
        else:
            run.insert(0, x)
            if len(run) == n:
                iso = [d.isoformat() for d in run]
                return {"kind": "past", "start": iso[0], "end": iso[-1], "sessions": iso,
                        "line": "%s: %s..%s (%d past sessions in the warehouse that no earlier queue item holds; "
                                "design = every other session %s..%s; scored once, now)"
                                % (CANON, iso[0], iso[-1], n, window_start, day.isoformat())}
        x = prev_session(x)
    fwd, x = [], day
    while len(fwd) < n:
        x = next_session(x)
        fwd.append(x.isoformat())
    return {"kind": "forward", "start": fwd[0], "end": fwd[-1], "sessions": fwd,
            "line": "%s: FORWARD %s..%s (the next %d sessions, starting tomorrow: no unused run of %d past sessions "
                    "in the warehouse %s..%s; scored once at the %s close)"
                    % (CANON, fwd[0], fwd[-1], n, n, window_start, prev_session(day).isoformat(), fwd[-1])}


def future_spans(queue_text, day):
    """-> [(id, start, end)] items whose sealed span starts after the trading day after DAY."""
    day = date.fromisoformat(str(day))
    tomorrow = next_session(day)
    out = []
    for iid, txt in items(queue_text):
        for a, b in item_spans(seal_text(txt), day):       # v1.1: the canonical line only, as used_days
            row = (iid, a.isoformat(), b.isoformat() if b else "open")
            if a > tomorrow and row not in out:
                out.append(row)
    return out


def sessions_between(start, end):
    """-> [iso] every session START..END inclusive (half days and holidays are no sessions)."""
    a, b = date.fromisoformat(str(start)), date.fromisoformat(str(end))
    out, x = [], a if is_session(a) else next_session(a)
    while x <= b:
        out.append(x.isoformat())
        x = next_session(x)
    return out


def extend_forward(start, end, by=DEFAULT_SESSIONS, cap=MAX_SESSIONS, day=None):
    """v1.1 -> {start, end, sessions, added, line} for the forward span START..END grown by the next `by` sessions
    after END, cumulative and capped at `cap` sessions in all; None when START..END already holds `cap` sessions."""
    have = sessions_between(start, end)
    room = min(by, cap - len(have))
    if room <= 0:
        return None
    added, x = [], date.fromisoformat(str(end))
    while len(added) < room:
        x = next_session(x)
        added.append(x.isoformat())
    allx = have + added
    return {"start": allx[0], "end": allx[-1], "sessions": allx, "added": added,
            "line": "%s: FORWARD %s..%s (%d sessions: the sealed %s..%s was short of the pass bar's minimum count, so "
                    "the next %d sessions were added%s, cumulative, cap %d; the FROZEN finalist is unchanged; scored "
                    "once at the %s close)" % (CANON, allx[0], allx[-1], len(allx), have[0] if have else start,
                                               have[-1] if have else end, len(added),
                                               " on %s" % day if day else "", cap, allx[-1])}


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="the sealed-span picker (read only)")
    ap.add_argument("--queue", default=os.path.expanduser("~/reviews/WEEKEND_STUDIES.md"))
    ap.add_argument("--day", required=True)
    ap.add_argument("--sessions", type=int, default=DEFAULT_SESSIONS)
    ap.add_argument("--future", action="store_true", help="list items whose sealed span starts after tomorrow")
    a = ap.parse_args()
    q = open(a.queue, encoding="utf-8").read()
    if a.future:
        for row in future_spans(q, a.day):
            print("%s %s..%s" % row)
    else:
        print(pick(q, a.day, a.sessions)["line"])
