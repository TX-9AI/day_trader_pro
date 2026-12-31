#!/usr/bin/env python3
"""
day_trader_pro/tools/scoreboard_weekly.py  v1.1
v1.1  2026-12-30  dtp r640 / BRIEF.14 (control's half of OTV5 r246 FADE.3) — A PAPER-ONLY SETUP IS SCORED IN PAPER, NEVER
      LIVE. FADE (the 15:45 trend fade, SPX, OTV5 box flag fade = paper_only) is read from the trade files beside PARK
      and Runaway (PAPER_ONLY = config.PAPER_SETUPS), but only into part 2 (a "FADE paper (SPX only)" row, week and
      since, no index / equity split) and part 4 (one "FADE (paper, SPX only)" proposal line), and only on a week whose
      Friday is on or after its first day; a FADE row is never a LIVE book, whatever its paper_trade says. An earlier
      week's page is byte-identical.
v1.0  2026-12-27  dtp r636 / SCORE.3 — THE SATURDAY LIVE SCOREBOARD: EACH WEEK TURNED INTO ONE P&L DECISION PER SETUP.
      The operator approved the build 2026-12-27 (scoreboard = top priority, 12-04: "win rate, better entries & less
      giveback"; L-134 showed SPX's total rests on 3 trades). One deterministic page that the Saturday brief embeds
      verbatim at its top (tools/saturday_brief.sh v2.6 runs this before the session and splices the page in after it,
      so no model computes a number on it). Four parts:
        1. LIVE (cash): every (symbol, setup) book with a cash row since cash began (2026-11-30), QQQ and SPX x PARK and
           RunawayContinuation always listed; per book THE WEEK and SINCE 11-30: n, W% beside the payoff ratio (average
           win / |average loss|), gross, fees, net = gross - fees, EV a trade (gross; fees beside, never inside) with
           its day-bootstrap 90% interval (whole trade days resampled, 5,000 draws, seed 1), and the net without the
           book's three largest trades (L-134). The cash trade days per symbol are named (QQQ was paper 12-09..12-18:
           those rows are paper and sit in part 2, as the row says).
        2. PAPER (labelled paper): the fleet's paper rows of PARK and RunawayContinuation by setup, the same columns,
           with the index (QQQ/SPX) and equity split beside. A paper row on a cash box's day (a walled setup) is paper
           and counts here; an after_cap row (cash would never have opened it) never counts and is one line.
        3. FORWARD READS that came due in the week (Mon..the brief's Saturday) or are due next week, from the study
           queue (~/reviews/WEEKEND_STUDIES.md, study_dispatch.parse_queue: DONE <day> with a sealed forward span,
           FORWARD to <day>, a dated SHORT extension) and ~/reviews/schedule/leads.tsv (FORWARD* leads by the date in
           decision_read; leads decided in the week): source, id, setup, read date, state, verdict. Overdue reads from
           earlier weeks are one line of ids.
        4. PROPOSALS: one line per live book and per paper setup, KEEP / CHANGE / CUT with a one-line reason, from the
           data by one fixed rule (propose()): n below MIN_N (8) -> KEEP (too few to decide); the cumulative CI90
           entirely below zero, or a forward read in the window whose verdict says CUT for that setup -> CUT; a
           forward PASS (TUNE / TRIM) for that setup -> CHANGE (adopt per the read); a cumulative EV below zero with an
           interval spanning zero -> CHANGE (look for a change; not a cut); else KEEP (a bad week never cuts: the week
           is named when it was red). The brief proposes; the operator decides.
      Source: ~/reviews/trades/<day>.csv (written by the nightly review from the warehouse through OTV5
      tests/warehouse_source.mainline(): the OTV4TEST fleet's rows are already out), the as-cash rule review_kit.split
      per file (its day's box_modes), market_calendar for the sessions (a 13:00 half day is never a session). Read only:
      local files, no S3 write, no broker, no environment printed; no config or env knob.

Usage:
  python3 tools/scoreboard_weekly.py [--fri YYYY-MM-DD] [--md F] [--json F] [--trades DIR] [--leads F] [--queue F]
  --fri defaults to the newest Friday before today (ET); the week is that Monday..Friday, reads count to Saturday.
"""
import argparse
import csv
import glob
import json
import os
import random
import re
import sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import market_calendar  # noqa: E402
import ettime  # noqa: E402  (today_et: the one ET clock boundary)
sys.path.insert(0, HERE)
import review_kit as RK  # noqa: E402  (split: the one as-cash rule; is_paper)
import study_dispatch as SD  # noqa: E402  (parse_queue, item_setups: the queue's own reader)

VERSION = "1.0"
HOME = os.path.expanduser("~")
TRADES = os.path.join(HOME, "reviews", "trades")
LEADS = os.path.join(HOME, "reviews", "schedule", "leads.tsv")
QUEUE = os.path.join(HOME, "reviews", "WEEKEND_STUDIES.md")
CASH_START = "2026-11-30"                 # QQQ cash from Mon 2026-11-30 (OTV5 r161); the running totals start here
PARK, RUNAWAY = "PARK", "RunawayContinuation"
SETUPS = (PARK, RUNAWAY)
FADE = "FADE"
try:                                      # v1.1: the paper-only setups and their first day (config.PAPER_SETUPS)
    import config as _CFG  # noqa: E402
    PAPER_ONLY = {k: v[1] for k, v in getattr(_CFG, "PAPER_SETUPS", {}).items()}
    PAPER_BOX = {k: v[0] for k, v in getattr(_CFG, "PAPER_SETUPS", {}).items()}
except Exception:                         # noqa: BLE001 - unreadable: none
    PAPER_ONLY, PAPER_BOX = {}, {}
INDEX = ("QQQ", "SPX")
EQUITIES = "Equities"                     # every non-index cash row, one book per setup (its symbols named)
SHORT = {PARK: "PARK", RUNAWAY: "Runaway", FADE: "FADE"}
MIN_N = 8                                 # below this many cumulative trades a book is never cut or changed
TOP_K = 3                                 # L-134: the total without the three largest trades
BOOT_N, BOOT_SEED, CI_LO, CI_HI = 5000, 1, .05, .95
KEEP, CHANGE, CUT = "KEEP", "CHANGE", "CUT"
RULE = ("A CUT needs the forward evidence or the cumulative CI90 below zero, never one bad week; fewer than %d "
        "cumulative trades decide nothing. These are PROPOSALS from the data; the operator decides." % MIN_N)
_ISO = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")
_MD = re.compile(r"~\s*(\d\d)-(\d\d)\b")
_DONE = re.compile(r"^DONE (\d{4}-\d\d-\d\d)\b\s*[—-]*\s*(.*)$", re.S)
_FWD = re.compile(r"^FORWARD to (\d{4}-\d\d-\d\d)\b(.*)$", re.S)
_SHORT_AT = re.compile(r"^\s*[—-]+\s*(\d{4}-\d\d-\d\d): SHORT\b")


# ── the trades ─────────────────────────────────────────────────────────────────────────────────────────────────────
def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def load(lo, hi, trades_dir=TRADES):
    """-> (rows, file days) for the trade files dated lo..hi. A row: day, sym, strat, pnl (the mark), fee, live (cash),
    book (review_kit.split per file: headline | after_cap | paper_on_cash). Only PARK and RunawayContinuation."""
    rows, days = [], []
    for p in sorted(glob.glob(os.path.join(trades_dir, "20??-??-??.csv"))):
        d = os.path.basename(p)[:10]
        if not lo <= d <= hi:
            continue
        days.append(d)
        with open(p, encoding="utf-8", newline="") as fh:
            raw = list(csv.DictReader(fh))
        for r, bk in zip(raw, RK.split(raw, modes=RK.modes_for_file(p))):
            if r.get("strategy") not in SETUPS and not (r.get("strategy") in PAPER_ONLY
                                                        and d >= PAPER_ONLY[r["strategy"]]):   # v1.1: from its day
                continue
            rows.append({"day": d, "sym": (r.get("sym") or "").upper(), "strat": r["strategy"],
                         "pnl": _f(r.get("pnl_usd")), "fee": _f(r.get("fee")),
                         "live": not RK.is_paper(r) and r["strategy"] not in PAPER_ONLY,     # v1.1: never live
                         "book": bk, "tid": r.get("trade_id", "")})
    return rows, days


def boot90(rows, n=BOOT_N, seed=BOOT_SEED):
    """Day-bootstrap 90% interval of EV a trade (gross): the rows' trade days resampled whole; None under 2 days."""
    days = sorted({x["day"] for x in rows})
    if len(days) < 2:
        return None
    by = {d: [x["pnl"] for x in rows if x["day"] == d] for d in days}
    rnd = random.Random(seed)
    s = []
    for _ in range(n):
        v = [p for d in (rnd.choice(days) for _ in days) for p in by[d]]
        s.append(sum(v) / len(v))
    s.sort()
    return [round(s[int(CI_LO * n)], 2), round(s[int(CI_HI * n)], 2)]


def stats(rows):
    """n, wins, win rate, payoff (avg win / |avg loss|), gross, fees, net, EV (gross a trade), CI90, net w/o top 3."""
    n = len(rows)
    wins = [x["pnl"] for x in rows if x["pnl"] > 0]
    losses = [x["pnl"] for x in rows if x["pnl"] < 0]
    gross = sum(x["pnl"] for x in rows)
    fees = sum(x["fee"] for x in rows)
    net = gross - fees
    top = sorted(rows, key=lambda x: x["pnl"], reverse=True)[:TOP_K]
    if wins and losses:
        payoff = round((sum(wins) / len(wins)) / abs(sum(losses) / len(losses)), 2)
    else:
        payoff = None
    return {"n": n, "wins": len(wins), "losses": len(losses), "days": len({x["day"] for x in rows}),
            "win_rate": round(100.0 * len(wins) / n, 1) if n else None, "payoff": payoff,
            "payoff_note": "" if payoff is not None else ("no loss" if wins else ("no win" if losses else "")),
            "gross": round(gross, 2), "fees": round(fees, 2), "net": round(net, 2),
            "ev": round(gross / n, 2) if n else None, "ci90": boot90(rows),
            "net_ex_top3": round(net - sum(x["pnl"] - x["fee"] for x in top), 2) if n > TOP_K else None,
            "top3": [round(x["pnl"], 2) for x in top]}


# ── the forward reads ──────────────────────────────────────────────────────────────────────────────────────────────
def _setup_of(it):
    got, _why = SD.item_setups(it)
    if got:
        return ",".join(SHORT.get(x, x) for x in got)
    t = it.get("title", "") + " " + it.get("text", "")[:400]
    return ",".join(SHORT[s] for s in SETUPS if SHORT[s].lower() in t.lower()) or "-"


def _cell(s, k=90):
    s = " ".join(str(s or "").replace("|", "/").split())
    return s if len(s) <= k else s[:k - 1].rstrip() + "…"


def _verdict(rest):
    """'— FAIL, KEEP: On the ...' -> 'FAIL, KEEP'."""
    rest = rest.strip().lstrip("—-").strip()
    head = rest.split(":", 1)[0] if ":" in rest[:60] else rest
    return _cell(head, 60)


def queue_reads(text, mon, sat, next_lo, next_hi):
    """-> (rows, overdue). rows: {src, id, setup, date, state, verdict}."""
    rows, overdue = [], []
    for it in SD.parse_queue(text):
        st = it["status"].strip()
        m = _DONE.match(st)
        if m:
            d = m.group(1)
            forward = "Sealed span: FORWARD" in it["text"] or "sealed" in m.group(2)[:200].lower()
            if mon <= d <= sat and forward:
                rows.append({"src": "queue", "id": it["id"], "setup": _setup_of(it), "date": d, "state": "READ",
                             "verdict": _verdict(m.group(2))})
            continue
        m = _FWD.match(st)
        if not m:
            continue
        b, rest = m.group(1), m.group(2)
        sh = _SHORT_AT.match(rest)
        if sh and mon <= sh.group(1) <= sat:
            rows.append({"src": "queue", "id": it["id"], "setup": _setup_of(it), "date": sh.group(1), "state": "READ",
                         "verdict": "SHORT, extended FORWARD to %s" % b})
        elif mon <= b <= sat:
            rows.append({"src": "queue", "id": it["id"], "setup": _setup_of(it), "date": b,
                         "state": "DUE, NOT READ", "verdict": "-"})
        elif next_lo <= b <= next_hi:
            rows.append({"src": "queue", "id": it["id"], "setup": _setup_of(it), "date": b, "state": "DUE NEXT WEEK",
                         "verdict": "-"})
        elif b < mon:
            overdue.append((it["id"], b))
    return rows, overdue


def _lead_date(text, opened):
    """The read date in a decision_read: its first ISO date, else a '~MM-DD' read in the year that puts it on or after
    the lead's opening; None when it names none (a count bar such as '20 index fires')."""
    m = _ISO.search(text or "")
    if m:
        return m.group(1)
    m = _MD.search(text or "")
    if not m:
        return None
    y = int((opened or "2026")[:4])
    for yy in (y, y + 1):
        try:
            d = date(yy, int(m.group(1)), int(m.group(2))).isoformat()
        except ValueError:
            return None
        if d >= (opened or ""):
            return d
    return None


def lead_reads(path, mon, sat, next_lo, next_hi):
    """-> (rows, overdue, interim). FORWARD* leads by their decision_read date (a lead with no dated read that was
    updated in the week is interim: named, never a read)."""
    rows, overdue, interim = [], [], []
    if not os.path.exists(path):
        return rows, overdue, interim
    with open(path, encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            lid, status = (r.get("id") or "").strip(), (r.get("status") or "").strip()
            if not lid:
                continue
            last = (r.get("last_progress") or "").strip()[:10]
            setup = ",".join(SHORT[s] for s in SETUPS if SHORT[s].lower() in (r.get("lead") or "").lower()) or "-"
            if status.upper().startswith("FORWARD"):
                d = _lead_date(r.get("decision_read"), (r.get("opened") or "").strip())
                if d and mon <= d <= sat:
                    rows.append({"src": "lead", "id": lid, "setup": setup, "date": d,
                                 "state": "DUE" + (" (updated %s)" % last if mon <= last <= sat else ", NOT READ"),
                                 "verdict": _cell(r.get("progress_note"), 70) if mon <= last <= sat else "-"})
                elif d and next_lo <= d <= next_hi:
                    rows.append({"src": "lead", "id": lid, "setup": setup, "date": d, "state": "DUE NEXT WEEK",
                                 "verdict": "-"})
                elif d and d < mon:
                    overdue.append((lid, d))
                elif mon <= last <= sat:
                    interim.append(lid)
    return rows, overdue, interim


# ── the proposal ───────────────────────────────────────────────────────────────────────────────────────────────────
def _money(x):
    return "n/a" if x is None else ("-$%s" % format(abs(x), ",.0f") if x < 0 else "+$%s" % format(x, ",.0f"))


def _ci(c):
    return "n/a" if not c else "[%s, %s]" % (_money(c[0]), _money(c[1]))


def propose(cum, week, reads, setup):
    """-> (KEEP|CHANGE|CUT, reason). The one rule (module docstring part 4). `reads` are the window's forward rows."""
    short = SHORT[setup]
    mine = [r for r in reads if r["state"] == "READ" and short in r["setup"].split(",")]
    cut_read = [r for r in mine if re.search(r"\bCUT\b", r["verdict"])]
    pass_read = [r for r in mine if re.search(r"\bPASS\b", r["verdict"]) and not re.search(r"\bFAIL\b", r["verdict"])]
    n = cum["n"]
    if n == 0:
        return KEEP, "no trade since %s: nothing to decide" % CASH_START[5:]
    if cut_read:
        return CUT, "forward read %s says %s" % (cut_read[0]["id"], cut_read[0]["verdict"])
    if n < MIN_N:
        return KEEP, "n=%d < %d: too few to decide; keep collecting" % (n, MIN_N)
    if cum["ci90"] and cum["ci90"][1] < 0:
        return CUT, "cumulative EV %s CI90 %s is entirely below zero (n=%d)" % (_money(cum["ev"]), _ci(cum["ci90"]), n)
    if pass_read:
        return CHANGE, "forward read %s %s: adopt per the read" % (pass_read[0]["id"], pass_read[0]["verdict"])
    if cum["ev"] is not None and cum["ev"] < 0:
        return CHANGE, ("cumulative EV %s CI90 %s spans zero (n=%d): unproven, look for a change; not a cut"
                        % (_money(cum["ev"]), _ci(cum["ci90"]), n))
    why = "cumulative EV %s CI90 %s (n=%d)" % (_money(cum["ev"]), _ci(cum["ci90"]), n)
    if cum["net_ex_top3"] is not None and cum["net_ex_top3"] < 0:
        why += "; net without the top 3 is %s: the edge rests on 3 trades" % _money(cum["net_ex_top3"])
    if week["n"] and week["net"] < 0:
        why += "; the week was red (%s, n=%d), one week never cuts" % (_money(week["net"]), week["n"])
    return KEEP, why


# ── the score ──────────────────────────────────────────────────────────────────────────────────────────────────────
def last_friday(today=None):
    if today is None:
        today = date.fromisoformat(ettime.today_et())          # the ET boundary (tests/test_ettime T4)
    d = today - timedelta(days=1)
    while d.weekday() != 4:
        d -= timedelta(days=1)
    return d.isoformat()


def week_sessions(mon, fri):
    out, notes, x = [], [], date.fromisoformat(mon)
    while x.isoformat() <= fri:
        if market_calendar.is_trading_day(x) and not market_calendar.is_half_day(x):
            out.append(x.isoformat())
        elif market_calendar.is_trading_day(x):
            notes.append("%s half day (not a session)" % x.isoformat()[5:])
        else:
            notes.append("%s closed" % x.isoformat()[5:])
        x += timedelta(days=1)
    return out, notes


def score(fri, trades_dir=TRADES, leads=LEADS, queue=QUEUE):
    f = date.fromisoformat(fri)
    mon = (f - timedelta(days=4)).isoformat()
    sat = (f + timedelta(days=1)).isoformat()
    next_lo, next_hi = (f + timedelta(days=3)).isoformat(), (f + timedelta(days=7)).isoformat()
    rows, file_days = load(CASH_START, fri, trades_dir)
    sess, sess_notes = week_sessions(mon, fri)
    missing = [d for d in sess if d not in file_days]
    in_week = [x for x in rows if mon <= x["day"] <= fri]
    live = [x for x in rows if x["live"]]
    paper = [x for x in rows if not x["live"] and x["book"] != RK.AFTER_CAP]
    after_cap = [x for x in rows if not x["live"] and x["book"] == RK.AFTER_CAP]
    # the forward reads
    qrows, qover = [], []
    if os.path.exists(queue):
        with open(queue, encoding="utf-8") as fh:
            qrows, qover = queue_reads(fh.read(), mon, sat, next_lo, next_hi)
    lrows, lover, interim = lead_reads(leads, mon, sat, next_lo, next_hi)
    reads = sorted(qrows + lrows, key=lambda r: ({"READ": 0}.get(r["state"], 1 if
                   r["state"].startswith("DUE") and "NEXT" not in r["state"] else 2), r["date"], r["id"]))
    # the live books: QQQ and SPX x both setups always; any equity cash rows as one EQUITIES book per setup
    eq_syms = sorted({x["sym"] for x in live} - set(INDEX))
    books = []
    for s in list(INDEX) + ([EQUITIES] if eq_syms else []):
        for st in SETUPS:
            cum = [x for x in live if (x["sym"] == s if s != EQUITIES else x["sym"] not in INDEX) and x["strat"] == st]
            if s == EQUITIES and not cum:
                continue
            wk = [x for x in cum if mon <= x["day"] <= fri]
            c, w = stats(cum), stats(wk)
            dec, why = propose(c, w, reads, st)
            last = max((x["day"] for x in cum), default="")
            if last and last < mon:
                why += "; no cash trade since %s (not trading cash now)" % last[5:]
            books.append({"sym": s, "setup": st, "week": w, "cum": c, "proposal": dec, "reason": why,
                          "syms": sorted({x["sym"] for x in cum}) if s == EQUITIES else [s]})
    cash_days = {s: sorted({x["day"] for x in live if x["sym"] == s}) for s in list(INDEX) + eq_syms}
    psetups = []
    for st in SETUPS + tuple(s for s, d0 in PAPER_ONLY.items() if d0 <= fri):    # v1.1: from its first day on
        cum = [x for x in paper if x["strat"] == st]
        wk = [x for x in cum if mon <= x["day"] <= fri]
        c, w = stats(cum), stats(wk)
        dec, why = propose(c, w, reads, st)
        psetups.append({"setup": st, "week": w, "cum": c, "proposal": dec, "reason": why,
                        **({"paper_only": True} if st in PAPER_ONLY else {}),
                        "split": {g: {"week": stats([x for x in wk if (x["sym"] in INDEX) == (g == "index")]),
                                      "cum": stats([x for x in cum if (x["sym"] in INDEX) == (g == "index")])}
                                  for g in ("index", "equity")}})
    return {"version": VERSION, "fri": fri, "mon": mon, "sat": sat, "next": [next_lo, next_hi],
            "cash_start": CASH_START, "sessions": sess, "session_notes": sess_notes, "missing": missing,
            "week_rows": len(in_week), "live": books, "cash_days": cash_days, "paper": psetups,
            "paper_on_cash": sum(1 for x in paper if x["book"] == RK.PAPER_ON_CASH),
            "after_cap": {"n": len(after_cap), "gross": round(sum(x["pnl"] for x in after_cap), 2)},
            "reads": reads, "overdue": sorted(qover + lover, key=lambda t: (t[1], t[0])), "interim": sorted(interim),
            "rule": RULE}


# ── the page ───────────────────────────────────────────────────────────────────────────────────────────────────────
def _pct(x):
    return "-" if x is None else "%.0f%%" % x


def _payoff(s):
    return "%.2f" % s["payoff"] if s["payoff"] is not None else (s["payoff_note"] or "-")


def _row(label, window, s):
    if not s["n"]:
        return "| %s | %s | 0 | - | - | - | - | - | - | - |" % (label, window)
    return "| %s | %s | %d | %s | %s | %s | %s | %s | %s %s | %s |" % (
        label, window, s["n"], _pct(s["win_rate"]), _payoff(s), _money(s["gross"]), "$%s" % format(s["fees"], ",.0f"),
        _money(s["net"]), _money(s["ev"]), _ci(s["ci90"]), _money(s["net_ex_top3"]) if s["net_ex_top3"] is not None
        else "n/a (n<=3)")


HEAD = ("| book | window | n | W% | payoff | gross | fees | net | EV/trade [CI90] | net w/o top 3 |\n"
        "|---|---|---|---|---|---|---|---|---|---|")


def _lab(b):
    if b["sym"] == EQUITIES:
        return "Equities %s (%s)" % (SHORT[b["setup"]], " ".join(b["syms"]))
    return "%s %s" % (b["sym"], SHORT[b["setup"]])


def _days(ds):
    if not ds:
        return "no cash trade"
    return "%d cash trade day%s, %s..%s" % (len(ds), "" if len(ds) == 1 else "s", ds[0][5:], ds[-1][5:])


def render_md(sc):
    wk = "%s..%s" % (sc["mon"][5:], sc["fri"][5:])
    L = ["## LIVE SCOREBOARD — week %s..%s" % (sc["mon"], sc["fri"]), "",
         "scoreboard_weekly v%s · sessions %s%s · cumulative = since cash began %s" % (
             sc["version"], ", ".join(d[5:] for d in sc["sessions"]) or "none",
             (" (" + "; ".join(sc["session_notes"]) + ")") if sc["session_notes"] else "", sc["cash_start"]), "",
         "Every figure at the mark (pnl_usd, the ladder's fill, mark or better). EV/trade is gross with fees beside, "
         "never inside; its interval is a day-bootstrap 90% (5,000 draws, seed 1). W% sits beside the payoff ratio "
         "(average win / |average loss|). \"net w/o top 3\" drops the book's three largest trades (L-134).", "",
         "**Rule: %s**" % sc["rule"], ""]
    if sc["missing"]:
        L += ["NOT MEASURED: no trades file for %s." % ", ".join(sc["missing"]), ""]
    L += ["### LIVE (cash) by symbol and setup", "", HEAD]
    for b in sc["live"]:
        lab = _lab(b)
        L.append(_row(lab, "week " + wk, b["week"]))
        L.append(_row(lab, "since " + sc["cash_start"][5:], b["cum"]))
    L += ["", "Cash days: " + "; ".join("%s %s" % (s, _days(d)) for s, d in sc["cash_days"].items())
          + ". A symbol's paper days are paper rows and count in PAPER below (QQQ was paper 12-09..12-18).", ""]
    L += ["### PAPER (fleet, paper rows only; not cash) by setup", "", HEAD]
    for p in sc["paper"]:
        lab = "%s paper" % SHORT[p["setup"]] + (" (%s only)" % PAPER_BOX.get(p["setup"], "?")
                                                if p.get("paper_only") else "")
        L.append(_row(lab, "week " + wk, p["week"]))
        L.append(_row(lab, "since " + sc["cash_start"][5:], p["cum"]))
        if p.get("paper_only"):
            continue
        for g in ("index", "equity"):
            L.append(_row("· %s %s" % (lab, g), "since " + sc["cash_start"][5:], p["split"][g]["cum"]))
    L += ["", "Paper rows on a cash box's day (a walled setup) counted here: %d. After the paper breaker would have "
          "popped (after_cap, never counted): n=%d, %s." % (sc["paper_on_cash"], sc["after_cap"]["n"],
                                                              _money(sc["after_cap"]["gross"])), ""]
    L += ["### FORWARD READS (due %s..%s, or next week %s..%s)" % (sc["mon"][5:], sc["sat"][5:], sc["next"][0][5:],
                                                                    sc["next"][1][5:]), ""]
    if sc["reads"]:
        L += ["| source | id | setup | read date | state | verdict |", "|---|---|---|---|---|---|"]
        for r in sc["reads"]:
            L.append("| %s | %s | %s | %s | %s | %s |" % (r["src"], r["id"], r["setup"], r["date"], r["state"],
                                                          r["verdict"]))
    else:
        L.append("No forward read came due this week or is due next week.")
    if sc["overdue"]:
        L += ["", "OVERDUE from earlier weeks (FORWARD past its date, still unread): " +
              ", ".join("%s (%s)" % (i, d[5:] if d[:4] == sc["fri"][:4] else d) for i, d in sc["overdue"]) + "."]
    if sc["interim"]:
        L += ["", "Forward leads updated this week with no read due: %s." % ", ".join(sc["interim"])]
    L += ["", "### PROPOSALS — one line per setup (the brief proposes; the operator decides)", ""]
    for b in sc["live"]:
        L.append("- **%s (live): %s** — %s" % (_lab(b), b["proposal"], b["reason"]))
    for p in sc["paper"]:
        L.append("- **%s (%s): %s** — %s" % (SHORT[p["setup"]], "paper, %s only" % PAPER_BOX.get(p["setup"], "?") if p.get("paper_only") else
                                               "paper fleet", p["proposal"], p["reason"]))
    L.append("")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description="the Saturday live scoreboard (read only)")
    ap.add_argument("--fri", default=None, help="the week's Friday (default: the newest Friday before today, ET)")
    ap.add_argument("--trades", default=TRADES)
    ap.add_argument("--leads", default=LEADS)
    ap.add_argument("--queue", default=QUEUE)
    ap.add_argument("--md", default=None)
    ap.add_argument("--json", default=None)
    a = ap.parse_args(argv)
    fri = a.fri or last_friday()
    if date.fromisoformat(fri).weekday() != 4:
        print("scoreboard_weekly: --fri %s is not a Friday" % fri, file=sys.stderr)
        return 2
    sc = score(fri, a.trades, a.leads, a.queue)
    md = render_md(sc)
    if a.md:
        with open(a.md, "w", encoding="utf-8") as fh:
            fh.write(md)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(sc, fh, indent=1)
    if not a.md:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
