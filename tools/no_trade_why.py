#!/usr/bin/env python3
"""
day_trader_pro/tools/no_trade_why.py  v1.1  -  "why no trade" for a fleet symbol that booked nothing on a day.
v1.1  2026-12-26  dtp r623 / WHY.1 (REC-20261224-2) — A SETUP THE HALF-DAY RULE BLOCKED SAYS "half day, entries blocked".
      On 2026-12-24 (a 13:00 half day) all eight symbols' lines gave a tape reason ("the ORB broke long ... but price
      never accepted past the ORB 50%") though no plan could enter: every box logged, each minute from 09:17,
      "[plans] PARK=INACTIVE(entry blocked: half day (13:00 ET close) ...) · RunawayContinuation=INACTIVE(entry
      blocked: half day ...)", and an inactive plan writes no HOLD line, so "never accepted" was not true (five had
      accepted past the 50% in the window; SPX at 09:41). scan() now records, PER SETUP, the times its [plans] state
      read INACTIVE(entry blocked: half day ...). A setup so blocked inside its own window (Runaway 09:35 to its entry
      end, PARK 10:59-11:10) gets "Runaway: half day, entries blocked - ..." / "PARK: half day, entries blocked - ..."
      in place of its usual explanation, followed by a tape note that is true without a running plan (Runaway: the
      first ORB break in the window, from the box's own ORB BREAK line; PARK: the 09:30-10:30 move from the 1m bars).
      KEYED ON THE LOGGED REASON, NOT ON THE DATE: OTV5 HALF.1 is to allow Runaway on a half day and keep PARK
      blocked, so a Runaway that ran is explained as usual while PARK says blocked. dtp market_calendar.is_half_day is
      read beside it only to say "13:00 ET half day", or to say the calendar does not list the day as one.
v1.0  2026-12-08  dtp r604 / BRIEF.13 (REC-20261208-1) — NEW. The operator, 2026-12-08: show the 5-minute chart for
      EVERY fleet symbol every day, "even when nothing traded, so I can judge whether we should have taken a trade",
      and for each symbol that did not trade a short plain-English "why no trade" line: which gate blocked a qualifying
      plan (time, direction, the gate's own stated reason) or "no qualifying plan" (which condition failed).

      THE SOURCE IS THE BOX'S OWN FULL-DAY optionsbot JOURNAL that eod_conductor_v2 (v2.22, JOURNAL.1) copies to control
      at every close: ~/reviews/daily_brief/botlogs/<day>/<SYM>.journal.gz. The warehouse cannot answer this: Runaway's
      "has not run away" state and the pin / commit refusals are written only to the bot log (strategy_note has no such
      rows), and signal_journal carries a disposition only for a plan that FIRED. Where a fire booked nothing, that
      disposition (~/reviews/refusals/<day>.csv, review_kit `refusals`, the nightly review) is read beside the journal.
      The 1m bars give the one number the PARK gate line does not print: the first-hour move.

      PARK is explained ONLY on an index box (OTV5 config.PARK_INDEXES, read from the OTV5 tree): on an equity box PARK
      not running is moot and no PARK line is printed (the operator, 2026-12-08). Runaway is explained on every box.
      Read only, standard library only (gzip, re, csv). Never raises: an unreadable or absent journal is a reason
      "NOT DETERMINED" naming the file, never a guess. Lines it reads (every one a fixed OTV5 log format):
        [flags] SYM ... park=on|off|paper_only            (PARK on this box or not)
        Service mode: ... runaway_end=HH:MM                (Runaway's last entry minute)
        [plans] states — active: ...                       (which setups were active)
        ORB BREAK HIGH|LOW (attempt #n): close=X above|below Y
        [plans] ... RunawayContinuation=HOLD(ORB broke long at X, run R to P ...)   (the "has not run away" state)
        [gate] <Setup> BLOCKED at <gate> — <stated reason>
        [park] SKIP <condition> SYM <dir> - <stated reason>
        [runaway] FIRE <dir> — ...  /  [plan] <Setup> TAKE ...
        [pin] REFUSED <Setup>: <stated reason>
        [commit] BLOCKED <Setup> <dir> - <stated reason>
        [observe] LOG-ONLY <Setup> <dir> ... NOT executed (past its entry end ...)
        Sizing rejected: <why>  /  [size] <Setup> REFUSED ...  /  [ladder] ... REFUSED (...)
        Entry blocked: <reason>  (the session guard: catastrophic cap, VIX / caution, half day ...)
      Gate tests/check_no_trade_why.py W1-W14; v1.1 tests/check_half_day_why.py HW1-HW8.
        [plans] PARK=INACTIVE(entry blocked: half day ...) · RunawayContinuation=INACTIVE(...)   (v1.1, per setup)
"""
from __future__ import annotations

import csv
import datetime as dt
import gzip
import os
import re
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
BOTLOG_DIR = os.path.expanduser("~/reviews/daily_brief/botlogs")
REFUSALS_DIR = os.path.expanduser("~/reviews/refusals")
RUNAWAY = "RunawayContinuation"
RUNAWAY_END_DEFAULT = "10:30"           # OTV5 config ENTRY_WINDOWS (RUNAWAY_END, fixed since r68)
RUNAWAY_START = "09:35"
PARK_WINDOW = ("11:01", "11:03")        # OTV5 config ENTRY_WINDOWS["PARK"]
PARK_MOVE_PCT_DEFAULT = 0.20            # OTV5 config.PARK_MOVE_PCT; read from the OTV5 tree when it is there
JOURNAL_SINCE = "2026-12-01"            # eod_conductor_v2 v2.22 (JOURNAL.1, dtp r591) copies the full journal from here

# the journal line: "<iso with offset> <host> optionsbot[pid]: <box stamp> [LEVEL ] logger: message"
LINE = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:?\d{2})\s+\S+\s+\S+?:\s+"
                  r"(?:\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?:,\d+)?\s+)?\[(\w+)\s*\]\s+([^:]+):\s(.*)$")
FLAGS_PARK = re.compile(r"^\[flags\] \S+ .*?\bpark=(\w+)")
SVC_END = re.compile(r"^Service mode: .*?\brunaway_end=(\d{1,2}:\d{2})")
STATES = re.compile(r"^\[plans\] states — active: (.*?)(?: · |$)")
ORB_BREAK = re.compile(r"^ORB BREAK (HIGH|LOW) \(attempt #\d+\): close=([\d.]+) (?:above|below) ([\d.]+)")
HOLD = re.compile(r"RunawayContinuation=HOLD\(ORB broke (long|short) at ([\d.]+), run (-?[\d.]+) to ([\d.]+)")
GATE = re.compile(r"^\[gate\] (\S+) BLOCKED at (\S+) — (.*)$")
PARK_SKIP = re.compile(r"^\[park\] SKIP (\S+) \S+ (long|short) - (.*)$")
FIRE = re.compile(r"^\[runaway\] FIRE (long|short) — (.*)$")
TAKE = re.compile(r"^\[plan\] (\S+)\s+TAKE\s+(.*)$")
PIN = re.compile(r"^\[pin\] REFUSED (\S+): (.*)$")
COMMIT = re.compile(r"^\[commit\] BLOCKED (\S+) (long|short) - (.*)$")
OBSERVE = re.compile(r"^\[observe\] LOG-ONLY (\S+) (long|short) .*? - (pin would (?:pass|REFUSE)[^-]*)- NOT executed "
                     r"\((.*?)\)")
SIZING = re.compile(r"^Sizing rejected: (.*)$")
SIZE = re.compile(r"^\[size\] (\S+) REFUSED(.*)$")
LADDER = re.compile(r"^\[ladder\] .*? REFUSED \((.*?)\)")
ENTRY_BLOCKED = re.compile(r"^Entry blocked: (.*)$")
HALF_BLOCKED = re.compile(r"(?:^\[plans\] |· )(\w+)=INACTIVE\(entry blocked: half day\b")   # v1.1 WHY.1, per setup
CAP = re.compile(r"catastrophic (?:loss )?cap (?:hit|reached)|^\[capped\]", re.I)
ENTRY_BLOCKED_ROUTINE = ("opening range still forming", "past 15:45 ET hard close", "outside RTH")

GATE_WORDS = {      # the gate's name in plain English; the gate's own stated reason always follows
    "r": "reward/risk (R) under the 1.00 minimum",
    "atr_pct": "the ATR reachability floor",
    "contract": "no contract clears its own spread",
    "pin": "pin proximity",
    "commit": "the commit gate",
    "first_hour_move": "first-hour move too small",
    "gate_g": "the gap gate (direction against the opening gap)",
    "pair_agrees": "the pair (QQQ) first hour did not agree",
    "commitment": "the commitment leans were against",
    "c8_first_hour_extended": "first hour already extended (C8)",
    "entry_window": "outside the entry window",
}


def _hm(t):
    return t.strftime("%H:%M")


def journal_path(day, sym, base=None):
    return os.path.join(base or BOTLOG_DIR, day, f"{sym}.journal.gz")


def park_move_pct(otv5=None):
    """OTV5 config.PARK_MOVE_PCT read from the source text (no import: OTV5's config pulls the whole bot)."""
    p = os.path.join(os.path.expanduser(otv5 or os.environ.get("DTP_CONTROL_REPO", "~/OTV5")), "config.py")
    try:
        m = re.search(r"^PARK_MOVE_PCT\s*=\s*([\d.]+)", open(p, encoding="utf-8").read(), re.M)
        return float(m.group(1)) if m else PARK_MOVE_PCT_DEFAULT
    except OSError:
        return PARK_MOVE_PCT_DEFAULT


PARK_INDEXES_DEFAULT = ("SPX", "QQQ")    # OTV5 config.PARK_INDEXES; read from the OTV5 tree when it is there


def park_indexes(otv5=None):
    """OTV5 config.PARK_INDEXES read from the source text: the boxes PARK can trade on. On every other (equity) box PARK
    not running is moot, so no PARK reason is printed there (the operator, 2026-12-08)."""
    p = os.path.join(os.path.expanduser(otv5 or os.environ.get("DTP_CONTROL_REPO", "~/OTV5")), "config.py")
    try:
        m = re.search(r"^PARK_INDEXES\s*=\s*\(([^)]*)\)", open(p, encoding="utf-8").read(), re.M)
        got = tuple(re.findall(r"[\"']([A-Z0-9.]+)[\"']", m.group(1))) if m else ()
        return got or PARK_INDEXES_DEFAULT
    except OSError:
        return PARK_INDEXES_DEFAULT


def read_journal(path):
    """-> [(et_datetime, level, logger, message)] or raises OSError / EOFError (the caller names it)."""
    out = []
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            m = LINE.match(raw.rstrip("\n"))
            if not m:
                continue
            iso = m.group(1)
            if re.search(r"[+-]\d{4}$", iso):
                iso = iso[:-2] + ":" + iso[-2:]
            try:
                t = dt.datetime.fromisoformat(iso).astimezone(ET)
            except ValueError:
                continue
            out.append((t, m.group(2), m.group(3).strip(), m.group(4)))
    return out


def scan(lines, day):
    """-> the facts of one box-day from its journal lines (RTH-relevant only; the premarket rehearsal is skipped)."""
    f = {"park_mode": None, "runaway_end": RUNAWAY_END_DEFAULT, "active": None, "breaks": [], "holds": [],
         "gates": [], "park_skips": [], "fires": [], "pins": [], "commits": [], "observes": [], "sizing": [],
         "ladder": [], "blocked": [], "cap": [], "lines": 0, "half_blocked": {}}
    seen_gate = set()
    for t, _lvl, _lg, msg in lines:
        if t.date().isoformat() != day:
            continue
        f["lines"] += 1
        m = FLAGS_PARK.match(msg)
        if m:
            f["park_mode"] = m.group(1)
            continue
        m = SVC_END.match(msg)
        if m:
            h, mi = m.group(1).split(":")
            f["runaway_end"] = f"{int(h):02d}:{mi}"
            continue
        m = STATES.match(msg)
        if m:
            f["active"] = [x.split("(")[0].strip() for x in m.group(1).split(",") if x.strip()]
            continue
        if msg.startswith("[rehearsal]") or not (dt.time(9, 30) <= t.time() < dt.time(16, 0)):
            continue
        if msg.startswith("[plans] ") and "entry blocked: half day" in msg:     # v1.1 WHY.1
            for setup in HALF_BLOCKED.findall(msg):
                f["half_blocked"].setdefault(setup, []).append(t)
            continue
        m = ORB_BREAK.match(msg)
        if m:
            f["breaks"].append((t, "long" if m.group(1) == "HIGH" else "short", float(m.group(3))))
            continue
        m = HOLD.search(msg)
        if m:
            f["holds"].append((t, m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4))))
        m = GATE.match(msg)
        if m:
            k = (m.group(1), m.group(2))
            if k not in seen_gate:
                seen_gate.add(k)
                f["gates"].append((t, m.group(1), m.group(2), m.group(3)))
            continue
        m = PARK_SKIP.match(msg)
        if m:
            f["park_skips"].append((t, m.group(1), m.group(2), m.group(3)))
            continue
        m = FIRE.match(msg)
        if m:
            f["fires"].append((t, RUNAWAY, m.group(1), m.group(2)))
            continue
        m = TAKE.match(msg)
        if m and m.group(1) != RUNAWAY:          # Runaway's TAKE repeats its FIRE line
            d = "long" if " buy " in m.group(2) and re.search(r"\d+C\b", m.group(2)) else (
                "short" if re.search(r"\d+P\b", m.group(2)) else "")
            f["fires"].append((t, m.group(1), d, m.group(2)))
            continue
        m = PIN.match(msg)
        if m:
            f["pins"].append((t, m.group(1), m.group(2)))
            continue
        m = COMMIT.match(msg)
        if m:
            f["commits"].append((t, m.group(1), m.group(2), m.group(3)))
            continue
        m = OBSERVE.match(msg)
        if m:
            f["observes"].append((t, m.group(1), m.group(2), m.group(3).strip(), m.group(4)))
            continue
        m = SIZING.match(msg) or SIZE.match(msg)
        if m:
            f["sizing"].append((t, msg))
            continue
        m = LADDER.match(msg)
        if m:
            f["ladder"].append((t, m.group(1)))
            continue
        if CAP.search(msg):
            f["cap"].append((t, msg))
            continue
        m = ENTRY_BLOCKED.match(msg)
        if m and not any(x in m.group(1) for x in ENTRY_BLOCKED_ROUTINE):
            f["blocked"].append((t, m.group(1)))
    return f


def _first(rows, pred=lambda r: True):
    for r in rows:
        if pred(r):
            return r
    return None


def _clip(s, n=150):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1] + "…"


def _stated(reason):
    """the gate's stated reason without the repeated ORB preamble ("ORB broke ..., 50% X: R 0.45 below 1.00")."""
    r = str(reason)
    if r.startswith("ORB broke") and ": " in r:
        r = r.rsplit(": ", 1)[1]
    if r.startswith("not this session — "):
        r = ""
    return r


def first_hour_move(bars):
    """|10:30 1m close / 09:30 1m open - 1| in percent, signed; None without the bars (park.py's own construction)."""
    if not bars:
        return None
    o = bars[0][1]
    c = [b[4] for b in bars if b[0].time() <= dt.time(10, 30)]
    if not c or not o:
        return None
    return (c[-1] / o - 1) * 100


def _runaway_lines(f, refusals, end):
    endt = dt.time(*map(int, end.split(":")))
    inwin = lambda t: dt.time(9, 35) <= t.time() < endt          # noqa: E731
    fires = [x for x in f["fires"] if x[1] == RUNAWAY]
    fire_in = [x for x in fires if inwin(x[0])]
    out = []
    if fire_in:
        t, _s, d, _txt = fire_in[0]
        why = []
        p = _first(f["pins"], lambda r: r[1] == RUNAWAY and r[0] >= t - dt.timedelta(seconds=30))
        if p:
            why.append(f"pin proximity at {_hm(p[0])}: {_clip(p[2], 120)}")
        c = _first(f["commits"], lambda r: r[1] == RUNAWAY and r[0] >= t - dt.timedelta(seconds=30))
        if c:
            why.append(f"commit gate at {_hm(c[0])}: {_clip(c[3], 110)}")
        s = _first(f["sizing"], lambda r: r[0] >= t - dt.timedelta(seconds=30))
        if s:
            why.append(f"sizing at {_hm(s[0])}: {_clip(s[1], 100)}")
        lad = [x for x in f["ladder"] if x[0] >= t - dt.timedelta(seconds=30)]
        if lad:
            why.append(f"its order was posted {len(lad)} time(s) and never filled")
        for r in refusals:
            rs = str(r.get("reason") or "")
            if r.get("strategy") != RUNAWAY or not rs or rs == "no fill":
                continue
            if (p and rs.startswith("pin")) or (c and rs.startswith("commit")):
                break                                    # the journal line above already says it
            why.append(f"disposition {str(r.get('fired_et', ''))[:5]}: {_clip(rs, 100)}")
            break
        if not why and any(r.get("strategy") == RUNAWAY for r in refusals):
            why.append("the fire booked no trade and its tick wrote no disposition (no fill)")
        n = len(fire_in)
        span = f"at {_hm(t)}" if n == 1 else f"{n} times, {_hm(t)}-{_hm(fire_in[-1][0])}"
        out.append(f"Runaway fired {d} {span} but booked nothing — " + ("; ".join(why) if why else
                   "the refusal is not in the journal (NOT DETERMINED)") + ".")
        return out, True
    g = _first(f["gates"], lambda r: r[1] == RUNAWAY and inwin(r[0]))
    pin = _first(f["pins"], lambda r: r[1] == RUNAWAY and inwin(r[0]))
    com = _first(f["commits"], lambda r: r[1] == RUNAWAY and inwin(r[0]))
    blocks = sorted([x for x in (
        (g[0], f"blocked at {GATE_WORDS.get(g[2], g[2])} at {_hm(g[0])}" + (f" ({_stated(g[3])})" if _stated(g[3]) else ""),
         _dir_of(g[3])) if g else None,
        (pin[0], f"pin proximity refused it at {_hm(pin[0])} ({_clip(pin[2], 120)})", "") if pin else None,
        (com[0], f"the commit gate blocked it at {_hm(com[0])} ({_clip(com[3], 100)})", com[2]) if com else None)
        if x], key=lambda x: x[0])
    if blocks:
        d = next((b[2] for b in blocks if b[2]), "")
        out.append("Runaway had a qualifying " + (d + " " if d else "") + "plan — " + "; then ".join(b[1] for b in blocks)
                   + f"; nothing else qualified before the {end} entry end.")
        return out, True
    brk = _first(f["breaks"], lambda r: inwin(r[0]))
    holds = [h for h in f["holds"] if inwin(h[0])]
    late_fire = fires[0] if fires else None
    late_obs = _first(f["observes"], lambda r: r[1] == RUNAWAY)
    if brk or holds:
        d = (holds[0][1] if holds else brk[1])
        lvl = (holds[0][2] if holds else brk[2])
        bt = brk[0] if brk else holds[0][0]
        best = max((h[3] for h in holds if h[1] == d), default=None)
        s = (f"No qualifying Runaway plan: the ORB broke {d} at {lvl:,.2f} ({_hm(bt)}) but price never accepted past "
             f"the ORB 50% before the {end} entry end")
        if best is not None:
            s += (f" (at best {best:,.2f} beyond the break level)" if best > 0 else
                  " (it never held beyond the break level)")
        out.append(s + ".")
    else:
        later = _first(f["breaks"])
        s = f"No qualifying Runaway plan: the opening range never broke between {RUNAWAY_START} and {end}"
        if later:
            s += f" (first break {later[1]} at {_hm(later[0])}, after the entry end)"
        out.append(s + ".")
    if late_obs:
        out.append(f"After the window it would have fired {late_obs[2]} at {_hm(late_obs[0])} (logged only: "
                   f"{_clip(late_obs[4], 40)}; {late_obs[3]}).")
    elif late_fire and not inwin(late_fire[0]):
        out.append(f"After the window it fired {late_fire[2]} at {_hm(late_fire[0])} (outside the entry window, "
                   f"never executed).")
    return out, True


def _dir_of(reason):
    m = re.search(r"ORB broke (long|short)", str(reason))
    return m.group(1) if m else ""


def _park_lines(f, bars, move_pct, refusals):
    out = []
    near = lambda t: dt.time(10, 59) <= t.time() <= dt.time(11, 10)             # noqa: E731
    fire = _first(f["fires"], lambda r: r[1] == "PARK")
    if fire:
        why = []
        for r in refusals:
            if r.get("strategy") == "PARK":
                why.append(f"disposition: {_clip(r.get('reason'), 100)}")
                break
        lad = [x for x in f["ladder"] if x[0] >= fire[0] - dt.timedelta(seconds=30)]
        if lad:
            why.append(f"its order was posted {len(lad)} time(s) and never filled")
        out.append(f"PARK fired {fire[2]} at {_hm(fire[0])} but booked nothing — "
                   + ("; ".join(why) if why else "the refusal is not in the journal (NOT DETERMINED)") + ".")
        return out
    skips = [s for s in f["park_skips"] if near(s[0])]
    gates = [g for g in f["gates"] if g[1] == "PARK" and near(g[0])]
    if skips:
        t, cond, d, txt = skips[0]
        out.append(f"No qualifying PARK plan at {_hm(t)} ({d}): {GATE_WORDS.get(cond, cond)} — {_clip(txt, 140)}.")
    elif gates:
        t, _s, cond, txt = gates[0]
        s = f"No qualifying PARK plan at {_hm(t)}: {GATE_WORDS.get(cond, cond)}"
        if cond == "first_hour_move":
            mv = first_hour_move(bars)
            if mv is not None:
                s += (f" — the 09:30→10:30 move was {mv:+.2f}%".replace("-", "−") +
                      f", under the ±{move_pct:.2f}% PARK needs")
        elif _stated(txt):
            s += f" — {_clip(_stated(txt), 120)}"
        out.append(s + ".")
    else:
        mv = first_hour_move(bars)
        out.append("PARK wrote no decision in its 11:01-11:03 window (NOT DETERMINED from the journal"
                   + (f"; the first-hour move was {mv:+.2f}%".replace("-", "−") if mv is not None else "") + ").")
    return out


def _calendar_half(day, half_fn=None):
    """dtp market_calendar.is_half_day(day) -> True / False, or None when the calendar cannot be read."""
    try:
        if half_fn is None:
            import sys
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            if root not in sys.path:
                sys.path.append(root)
            import market_calendar
            half_fn = market_calendar.is_half_day
        return bool(half_fn(dt.date.fromisoformat(day)))
    except Exception:                                            # noqa: BLE001
        return None


def _half_line(setup, times, day, half_fn, tape):
    """v1.1 WHY.1: the line for a setup the half-day rule blocked inside its window, then a tape note."""
    cal = _calendar_half(day, half_fn)
    s = (f"{setup}: half day, entries blocked — its plan logged \"entry blocked: half day\" from {_hm(times[0])}"
         + (" (a 13:00 ET half day)" if cal else
            f" (the dtp calendar does not list {day} as a half day)" if cal is False else "") + ".")
    return s + (" Tape: " + tape if tape else "")


def _half_in(f, setup, pred):
    return [t for t in f["half_blocked"].get(setup, []) if pred(t)]


def explain(day, sym, bars=None, journal=None, refusals=None, move_pct=None, base=None, indexes=None, half_fn=None):
    """-> {"sym", "lines": [str], "determined": bool, "source": str}. Never raises.
    `journal`: a list of read_journal tuples (tests) or None to read <base>/<day>/<SYM>.journal.gz.
    `refusals`: the day's ~/reviews/refusals rows for this symbol (None = read the file)."""
    src = journal_path(day, sym, base)
    if journal is None:
        if not os.path.exists(src):
            why = (f"no journal copy {os.path.basename(src)} for {day}" + (
                " (the close copies the full journal from 2026-12-01, JOURNAL.1)" if day < JOURNAL_SINCE else
                " (the close did not copy it)"))
            return {"sym": sym, "lines": [f"Why no trade: NOT DETERMINED — {why}."], "determined": False,
                    "source": "none", "marks": []}
        try:
            journal = read_journal(src)
        except (OSError, EOFError, ValueError) as exc:
            return {"sym": sym, "lines": [f"Why no trade: NOT DETERMINED — the journal copy could not be read "
                                          f"({type(exc).__name__})."], "determined": False, "source": "unreadable",
                    "marks": []}
    if refusals is None:
        refusals = read_refusals(day, sym)
    try:
        f = scan(journal, day)
    except Exception as exc:                                     # noqa: BLE001
        return {"sym": sym, "lines": [f"Why no trade: NOT DETERMINED — the journal scan failed "
                                      f"({type(exc).__name__})."], "determined": False, "source": "journal",
                "marks": []}
    if f["lines"] == 0:
        return {"sym": sym, "lines": [f"Why no trade: NOT DETERMINED — the journal copy holds no line for {day}."],
                "determined": False, "source": "journal", "marks": []}
    lines = []
    if f["cap"]:
        lines.append(f"The daily catastrophic loss cap stopped entries at {_hm(f['cap'][0][0])}.")
    for t, why in f["blocked"][:1]:
        lines.append(f"The session guard blocked entries at {_hm(t)}: {_clip(why, 120)}.")
    active = f["active"]
    run_on = active is None or RUNAWAY in active
    endt = dt.time(*map(int, f["runaway_end"].split(":")))
    run_half = _half_in(f, RUNAWAY, lambda t: dt.time(9, 35) <= t.time() < endt)     # v1.1 WHY.1
    if run_on and run_half:
        brk = _first(f["breaks"], lambda r: dt.time(9, 35) <= r[0].time() < endt)
        tape = (f"the ORB broke {brk[1]} at {brk[2]:,.2f} ({_hm(brk[0])})." if brk else
                f"the opening range did not break between {RUNAWAY_START} and {f['runaway_end']}.")
        lines.append(_half_line("Runaway", f["half_blocked"][RUNAWAY], day, half_fn, tape))
    elif run_on:
        rl, _ok = _runaway_lines(f, refusals or [], f["runaway_end"])
        lines.extend(rl)
    else:
        lines.append("Runaway is not active on this box.")
    pm = f["park_mode"]
    is_index = sym.upper() in (indexes if indexes is not None else park_indexes())
    park_on = is_index and ((pm in ("on", "paper_only")) or (active is not None and "PARK" in active))
    park_half = _half_in(f, "PARK", lambda t: dt.time(10, 59) <= t.time() <= dt.time(11, 10))   # v1.1 WHY.1
    if park_on and park_half:
        mv = first_hour_move(bars)
        tape = (f"the 09:30→10:30 move was {mv:+.2f}%.".replace("-", "−") if mv is not None else "")
        lines.append(_half_line("PARK", f["half_blocked"]["PARK"], day, half_fn, tape))
    elif park_on:
        lines.extend(_park_lines(f, bars, move_pct if move_pct is not None else park_move_pct(), refusals or []))
    elif is_index and pm == "off":
        lines.append("PARK is off on this box (park=off).")
    # an equity box: no PARK line at all (PARK is index-only; the operator, 2026-12-08: "moot")
    det = not any("NOT DETERMINED" in x for x in lines)
    return {"sym": sym, "lines": lines, "determined": det, "source": "journal",
            "marks": [m for m in marks(f) if is_index or "PARK" not in m[1]],
            "setups": (["Runaway"] if run_on else []) + (["PARK"] if park_on else [])}


def marks(f):
    """-> [(et_datetime, label)] for the chart: the first ORB break, each setup's first gate block, each fire, the
    PARK skip and any late (logged-only) fire. At most one mark a kind and setup; time-sorted."""
    out = []
    if f["breaks"]:
        t, d, _l = f["breaks"][0]
        out.append((t, f"ORB break {d}"))
    skipped = {cond for _t, cond, _d, _x in f["park_skips"]}
    done = set()
    for t, s, g, _r in f["gates"]:
        if s in done or (s == "PARK" and g in skipped):      # one mark a setup; a PARK skip says it already
            continue
        done.add(s)
        out.append((t, f"{'Runaway' if s == RUNAWAY else s} blocked: {g}"))
    for t, s, d, _x in f["fires"][:1]:
        out.append((t, f"{'Runaway' if s == RUNAWAY else s} fired {d}"))
    for t, s, _x in f["pins"][:1]:
        out.append((t, "pin refused"))
    for t, s, d, _x in f["commits"][:1]:
        out.append((t, "commit blocked"))
    for t, cond, d, _x in f["park_skips"][:1]:
        out.append((t, f"PARK skip: {cond}"))
    return sorted(out, key=lambda x: x[0])


def read_refusals(day, sym, base=None):
    p = os.path.join(base or REFUSALS_DIR, day + ".csv")
    try:
        with open(p, encoding="utf-8") as fh:
            return [r for r in csv.DictReader(fh) if str(r.get("sym") or "").upper() == sym.upper()]
    except OSError:
        return []


if __name__ == "__main__":                                       # a manual read: no_trade_why.py DAY SYM [SYM ...]
    import sys
    d = sys.argv[1]
    for s_ in sys.argv[2:]:
        r_ = explain(d, s_)
        print(f"{s_}: " + " ".join(r_["lines"]))
