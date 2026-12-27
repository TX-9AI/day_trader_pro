#!/usr/bin/env python3
"""
day_trader_pro/tools/review_kit.py — v1.10
v1.10 2026-12-27  dtp r632 / QSTREAM.1 — QUOTE AND GREEKS SERIES ARE STREAMED IN MEMORY, NEVER DOWNLOADED (REC-20261215-4,
      operator-approved 2026-12-16: at 16:44 ET on 12-15 the nightly review downloaded a quote_series partition for the
      decay replay into its WORK directory, 979M, and filled control's disk to "No space left on device"). NEW `quotes
      DAY SYM OSYM[,OSYM..] HH:MM HH:MM [--table quote_series|greeks_series]`: lists raw/<table>/dt=DAY/sym=SYM/, keeps
      only the objects whose key epoch-ms (the batch's end) can hold the ET window (the previous key's is its start), reads
      each body into memory one object at a time (gunzipped in memory for .gz), keeps only the named contracts inside the
      window, and prints compact CSV rows (osym,ts,bid,ask for quote_series; osym,ts,price,iv for greeks_series) on stdout
      and one meta line (objects listed / read, bytes) on stderr. It opens no file for writing and never downloads to
      disk (no download_file / download_fileobj, no WORK, no /tmp). nightly_review.prompt v1.13 sends every raw/ replay
      (the decay replay included) through it. rc 0 rows printed (or none in the window), 2 bad arguments, 3 the read failed.
      Gate tests/check_quote_stream.py Q1-Q7.
v1.9  2026-12-01  dtp r591 / MODE.1 — A TRADE IS BOOKED BY THE MODE IN FORCE AT ITS ENTRY, NOT THE DAY'S LAST MODE LINE
      (REC-20261130-4; the operator, 2026-11-30: "Yes to all"). On 2026-11-30 NFLX, UNH and CVX ran PAPER all session and
      were restarted LIVE at 16:00 ET for 12-01; box_modes took the day's LAST "Service mode" line, so the three read as
      cash boxes for 11-30: CVX's +$24.00 paper Runaway (PAPER-1BC90E50) went to paper-on-cash instead of the headline,
      and their cash start read 11-30, not 12-01. box_modes now returns a Modes dict: {SYM: the SESSION's mode} - LIVE
      when a LIVE line was in force at any moment of the regular session (09:30 ET to the close, 13:00 on a half day),
      else PAPER; a box whose only start lines come after the close is absent - and Modes.timeline {SYM: [(epoch,
      mode)]}, every timestamped Service mode line of the day (else the "OptionsBot [MODE] STARTED" markers), read at
      the box clock (UTC: the extract's "14:15:30" carries the alert ts of 14:15:30 UTC). split() books each paper row by
      the line in force at its entry_time: LIVE -> PAPER_ON_CASH, PAPER -> as before (HEADLINE / AFTER_CAP); a cash row
      makes its own segment (the stretch between two mode lines) cash, so a missing restart line can never put a paper row
      beside a cash fill into the headline. A row with no entry_time, before the day's first line, or a box with no
      timestamped line, keeps the day rule (the session mode, else a cash row that day). Readers unchanged: the daily
      recap's as-cash block, saturday_long 2A (its cash days and so each symbol's cash start), the C1-C5 books, runaway_watch,
      weekly_facts and daily_brief all call split / box_modes. Gate tests/check_as_cash.py v1.5 A12-A13.
v1.8  2026-11-23  dtp r581 / REFUSE.1 — A FIRE THAT DID NOT TRADE SAYS WHY. The 11-23 review read the refused fires as
      possible fill failures: OTV5 opens a plan TRIGGERED at each fire, an entry the bot refuses links no trade, the next
      fire closes it "superseded — never filled", and the last of a chain stays TRIGGERED (QQQ cfe099c9 09:53:48, SPX
      e1fe67d1 09:41:48) - while the refusal reason sits in S3 signal_journal (event disposition, outcome
      gate_block:commit_abandoned, sizing_rejected insufficient_capital ..., pin_proximity ...). NEW `refusals DAY`: every
      plan that fired and booked no trade (TRIGGERED, superseded — never filled, or WIPED_BY_RESTART; no trade_ids),
      joined to its own tick's disposition (same box, setup and side, within JOIN_S), written to
      ~/reviews/refusals/DAY.csv (REFUSAL_COLS) with one summary line per box, setup and side; the reason is the
      disposition's outcome, and "no fill" is printed ONLY when the tick has no disposition. Read only (S3 reads).
v1.7  2026-11-22  dtp r578 / CAP.11 (control's half of OTV5 r151) — THE REPORTS READ THE AS-CASH ROWS. OTV5 r151 makes the
      daily catastrophic cap RECORD ONLY on a paper box (the operator, 2026-11-22: "Is there any way we can make the
      catastrophic cap only apply to cash? As in, there's no harm in letting paper run & we can just note if the breaker
      would have popped."; "Yes"): it notes the would-be trip (circuit_breaker_events daily_cap_would_pop) and tags every
      trade opened while it stands after_cap = 1; and on a cash box OGAP books paper beside the cash rows (OTV5 r150,
      paper_trade = 1). ONE RULE, here, that every report calls (book_of / split): per box and day, a paper row on a CASH
      box's day (box_modes: the day's "Service mode: LIVE" start line from the conductor's bot-log extract, so a cash box
      that traded nothing still counts; else the presence of a cash row) is PAPER_ON_CASH (OGAP's own evaluation lines, never a cash headline), else an
      after_cap row is AFTER_CAP (the extra paper after the breaker, shown beside, never in a headline figure), else the
      row is HEADLINE ("as cash would have traded"). A blank paper_trade (a CSV before this revision) reads paper, a
      blank after_cap reads not after the cap, so every day before OTV5 r151 is HEADLINE throughout and every figure,
      CSV row and theory is byte-identical. `trades` carries paper_trade and after_cap as two new TRAILING columns
      (nothing dropped) and, in a real run, writes the day's breaker events (~/reviews/breaker/DAY.csv, from S3
      raw/circuit_breaker, the would-pop record included; never in the trades folder). `window`, the OGAP line,
      `giveback` and `hunt` use the headline rows; `window` prints one "extra paper after the breaker" line (n, net,
      the window to date and the day) and the OGAP line its own extra. Every CSV header unchanged.
v1.6  2026-11-19  dtp r566 / MARK.1 — THE WINDOW LEADS WITH THE MARK, AND ONLY THE MARK IS DISCUSSED. The operator,
      2026-11-19: "I don't give a rat shit what the bid-ask is. Mark is the worst buy or sell we accept." and "I just
      want the brief to reflect how we actually trade—which is the ladder." The entry ladder never fills worse than
      the mark, so pnl_usd (the ladder's fill, mark or better) is the one basis. `window` prints the mark block first
      and alone (n, realized, EV, its day-bootstrap interval, fees beside, ex worst setup / symbol, without 10-26,
      post-decay), then the theories table SORTED BY THE MARK EV with the ask/bid figure as one trailing data
      column ("x n" and "x EV"), never a headline. No spread-cost line and no unpriced list are printed. Columns are
      never dropped: window()['exec'], the trade CSVs' four exec columns and the exec columns of window_ev.csv and
      theories.csv are all kept and written as before (trailing data). Fees stay beside, never inside EV.
v1.5  2026-11-14  dtp (OGAP.1) — OGAP IS ON ITS OWN LINE. The operator, 2026-11-14: "let's design & paper trade the OGAP on
      QQQ" (D3: its own line, outside the 10-26..11-27 benchmark). load_window leaves strategy OGAP out, so window_ev.csv,
      theories.csv and "ex worst setup" are byte-identical on every day OGAP did not trade; `window` prints one OGAP line
      (n, total, EV a row, fees beside) after the theories. Nothing else changes.
v1.4  2026-11-14  dtp r557 / AM.1's reporting half — THE WINDOW LEADS WITH THE EXECUTABLE BASIS (buy at the ask, sell at
      the bid), THE MARK BESIDE IT. The operator, 2026-11-14: "fix the top 10 today" (the amnesty bucket's AM.1).
      WITHDRAWN AS THE LEAD BY v1.6 (the mark is the only basis); the columns stay. OTV5 r111 adds four trade columns
      (entry_exec_premium, exit_exec_premium, pnl_exec_usd, would_fill_live); history 10-26..r111 comes from
      ~/reviews/exec_basis_backfill.csv (OTV5 tools/backfill_exec_basis.py, by trade_id). The trade CSVs carry the
      four columns (appended; nothing dropped). `window` prints the executable figures FIRST (n priced, realized, EV,
      its day-bootstrap interval, ex worst setup and symbol, every theory) and the mark beside; a row with no
      executable price is counted and named, never priced at the mark. window_ev.csv and theories.csv gain their exec
      columns AFTER the old ones (a file on the old header is migrated in place, every old cell kept). pnl_usd stays
      the mark. Giveback stays on the mark: it compares the peak MARK with the booked mark, and there is no
      executable peak to compare with.
v1.3v1.3  2026-11-14  dtp r555 / AM.10 — A BLANK-FEE ROW'S ESTIMATE CAPS EQUITY COMMISSION AT $10 A LEG (est_fee), as OTV5
      tests/fees.py does; SPX stays uncapped. 87 SOFI contracts were estimated $108.75 against about $31 real.
v1.2  2026-11-09  dtp r544 / RETIRE.5 — T3's label is said plainly: the GEX pin butterfly is removed (OTV5 r103), so
      "T3 no GEXPin/PARK" now drops PARK and the fly's window history (its last trade 2026-11-03). The key stays
      byte-identical (it is ~/reviews/scripts/theories.py's label and theories.csv's t3_ev column); no number moves.
v1.1  2026-11-07  dtp r525 / RPT.37 — TWO NIGHTLY TRACKS: GIVEBACK WITHOUT PARK, AND HUNT BY CALL AND PUT. The operator,
      2026-11-07: "Yes, to 2 & 3" (the Saturday recap: the giveback ratio both with and without PARK's green-to-red
      trades - 49% overall, nearer 40% without; and Hunt calls +$6,842 / 71% win against puts -$196 / 39%).
      giveback.csv gains six columns AFTER its seven (every old column kept, in place): giveback_pct,
      giveback_ex_park_usd, peak_open_ex_park_usd, giveback_ex_park_pct, green_to_red_ex_park_n,
      green_to_red_ex_park_usd. A file still on the seven-column header is migrated in place (old rows keep their
      cells; the new ones are filled by `backfill` or left empty). NEW hunt DAY: LiquidityHunt split by side (long =
      call, short = put), the day and the window to date: n, net, win %, EV a trade, fees BESIDE (never inside;
      estimated where the row has none, counted in fees_est); upserts hunt_side.csv. NEW backfill FROM TO: every
      day with a trades CSV - the new giveback columns appended to the RECORDED row (its seven cells are never
      rewritten; a recomputed cell that differs is printed as a MISMATCH) and the hunt rows.
v1.0  2026-11-07  dtp r524 / RPT.36 — THE NIGHTLY REVIEW'S MECHANICAL HALF, SO AN UNATTENDED SESSION CANNOT DRIFT ON IT.
      The nightly post-RTH review (~/reviews/YYYY-MM-DD.md) was a session-only CronCreate job: it expired after 7 days
      (last fire 11-02) and was fixed in UTC, so after the 11-01 DST change it fired at 15:20 ET, before the close.
      11-04/11-05 were written late by hand and 11-06 not at all. tools/nightly_review.sh (the systemd timer's
      script) now runs the review headless; this file is every number in it that has exactly one right answer, so
      the session writes prose around figures it did not compute ad hoc. The operator, 2026-11-07: "Yes, on the timer".

SUBCOMMANDS (every one reads only; the CSV writers REPLACE the day's rows, so a re-run never double-appends):
  due [--now ISO]      the trading session whose review is due: the latest trading day D (market_calendar, 7 days
                       back) with now_et >= close(D) + DUE_AFTER_MIN (close 16:00 ET, 13:00 on a half day). Prints D,
                       or nothing (exit 1) when none is due. A weekend, a holiday and a pre-close run name the
                       previous session, never "today".
  trades DAY           the day's closed trades from the S3 warehouse (OTV5 tests/warehouse_source.load_trades,
                       OTV4TEST rows dropped by warehouse_source.mainline), exit date in ET == DAY, written to
                       ~/reviews/trades/DAY.csv (the existing columns, in order, plus mfe_premium at the end); the
                       fee column from the control fee model (fees_bridge.trade_fee, the figure the 10-26..11-03
                       window rows carry), empty when the model cannot price a row.
                       v1.7: paper_trade and after_cap trail the row (OTV5 r151), and a real run also writes the day's
                       breaker events (S3 raw/circuit_breaker) to ~/reviews/breaker/DAY.csv (BREAKER_COLS); a failed read
                       says NOT READ and leaves the trades file standing.
  refusals DAY         v1.8: the day's fires that booked no trade (plan_ledger, no trade_ids), each with its tick's
                       signal_journal disposition as the refusal reason ("no fill" only when there is none), to
                       ~/reviews/refusals/DAY.csv and one line per box, setup and side.
  window DAY           the window 10-26..DAY from ~/reviews/trades/20*.csv: n, realized, EV a trade with a
                       day-bootstrap 95% interval (seed 7, 20,000 draws), fees BESIDE (the row's fee, else the
                       estimate $1.25 a contract, $2.47 on SPX, marked estimated), EV ex the worst setup and ex the
                       worst symbol, without 10-26, post-decay (11-02..), and every theories.py filter. Upserts the
                       day's row in window_ev.csv and theories.csv.
  giveback DAY         the daily giveback (operator 2026-10-29) from ~/reviews/trades/DAY.csv; upserts giveback.csv.
                       Same formula as ~/reviews/scripts/giveback.py v1.0.
  hunt DAY             v1.1: LiquidityHunt by side (call = long, put = short), the day and the window to date, fees
                       beside; upserts hunt_side.csv.
  backfill FROM TO     v1.1: for every day FROM..TO with ~/reviews/trades/DAY.csv: the six ex-PARK giveback columns
                       onto the recorded giveback row (recorded cells kept; differences printed) and the hunt rows.
  quotes DAY SYM OSYM[,OSYM..] HH:MM HH:MM [--table quote_series|greeks_series]
                       v1.10: the named contracts' quote (or greeks) series inside the ET window, STREAMED from S3 in
                       memory, one object at a time, as CSV on stdout; nothing is ever written to disk.
  upsert FILE DAY ROWS  replace FILE's rows whose first column is DAY with the CSV rows in ROWS (header included,
                       must match FILE's header exactly). The one door for the other nightly CSVs. A row whose first
                       cell is not a date (giveback.csv's '--help' row, 11-07) is dropped on every rewrite.

NEVER: a box read, a wake, an S3 write, a network call except the S3 reads in `trades`, `refusals` and `quotes`, a
download of a warehouse object to disk, or a fee inside EV.
"""
import bisect
import csv
import glob
import json
import os
import random
import re
import statistics as st
import sys
from datetime import date, datetime, time, timedelta
from datetime import timezone
from zoneinfo import ZoneInfo

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
import market_calendar  # noqa: E402

ET = ZoneInfo("America/New_York")
REVIEWS = os.environ.get("DTP_REVIEWS_DIR", os.path.expanduser("~/reviews"))
OTV5_TESTS = os.environ.get("DTP_OTV5_TESTS", os.path.expanduser("~/OTV5/tests"))
WINDOW_START = "2026-10-26"
POST_DECAY = "2026-11-02"
OUTLIER_DAY = "2026-10-26"      # the operator's outlier day, reported "without" beside the window
DUE_AFTER_MIN = 40               # the review is due 40 min after the close (16:40 ET, 13:40 on a half day)
LOOKBACK_DAYS = 7
BOOT_N, BOOT_SEED = 20000, 7
FEE_EST, FEE_EST_SPX = 1.25, 2.47
FEE_EST_EQUITY_COMMISSION, FEE_EST_EQUITY_CAP = 1.00, 10.00   # AM.10: the card caps equity commission per leg


def est_fee(sym, contracts):
    """A blank-fee row's estimate. AM.10 (2026-11-14): equity options cap the $1.00/contract opening commission
    at $10 a leg (OTV5 tests/fees.py EQUITY_COMMISSION_CAP_PER_LEG); the rest of FEE_EST (clearing, ORF, TAF, SEC)
    stays per contract. SPX is a broad-based index option: no cap. v<=r553 charged 87 SOFI contracts $108.75
    against about $31 real."""
    c = float(contracts)
    if str(sym).upper() == "SPX":
        return c * FEE_EST_SPX
    return min(c * FEE_EST_EQUITY_COMMISSION, FEE_EST_EQUITY_CAP) + c * (FEE_EST - FEE_EST_EQUITY_COMMISSION)
TRADE_COLS = ["sym", "trade_id", "strategy", "direction", "contracts", "entry_premium", "exit_premium", "pnl_usd",
              "entry_time", "exit_time", "exit_reason", "fee", "mfe_premium",
              # v1.4 (AM.1, OTV5 r111): the executable basis, appended; empty on rows before r111
              "entry_exec_premium", "exit_exec_premium", "pnl_exec_usd", "would_fill_live",
              # v1.7 (CAP.11, OTV5 r151): the row's book, appended; paper_trade 1 = paper (0 = cash), after_cap 1 = a
              # paper trade opened while the record-only cap stood tripped; empty on rows written before
              "paper_trade", "after_cap"]
BREAKER_COLS = ["sym", "event_time", "reason", "session_losses", "notes"]      # v1.7: ~/reviews/breaker/DAY.csv
HEADLINE, AFTER_CAP, PAPER_ON_CASH = "headline", "after_cap", "paper_on_cash"   # v1.7: the three books of a row
WOULD_POP = "daily_cap_would_pop"            # v1.7: OTV5 r151's record-only breaker row (circuit_breaker_events.reason)


def _truthy(v):
    return str("" if v is None else v).strip().lower() in ("1", "1.0", "true")


def is_paper(r):
    """v1.7: paper_trade 0 is cash; anything else (1, blank on an old CSV) is paper - the schema's default is 1."""
    v = r.get("paper_trade")
    return not (v is not None and str(v).strip().lower() in ("0", "0.0", "false"))


def is_after_cap(r):
    """v1.7: after_cap 1 only; blank or absent (every row before OTV5 r151) is not after the cap."""
    return _truthy(r.get("after_cap"))


class Modes(dict):
    """v1.9 (MODE.1) - {SYM: the session's mode} with .timeline {SYM: [(epoch, mode)]} (box_modes). A plain dict passed
    as `modes` (a caller's own day map) has no timeline and keeps the day rule."""

    def __init__(self, *a, timeline=None, **k):
        super().__init__(*a, **k)
        self.timeline = timeline or {}


_LINE_TS = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)")
BOX_CLOCK = timezone.utc          # v1.9: the boxes log at UTC (bot.log 14:15:30 = the alert's ts 1796048130, 09:15 ET)
SESSION_OPEN = time(9, 30)


def _line_epoch(ln):
    m = _LINE_TS.match(ln)
    if not m:
        return None
    try:
        return datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").replace(tzinfo=BOX_CLOCK).timestamp()
    except ValueError:
        return None


def entry_epoch(r):
    """v1.9: a row's entry_time as an epoch (an ISO stamp; one with no offset is UTC, the warehouse's), else None."""
    v = str(r.get("entry_time") or "").strip()
    if not v:
        return None
    try:
        t = datetime.fromisoformat(v.replace("Z", "+00:00"))
    except ValueError:
        return None
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp()


def session_mode(timeline, day):
    """v1.9: LIVE if a LIVE line was in force at any moment of `day`'s regular session, PAPER if only PAPER was, None
    when no line was in force before the close (the box started after it)."""
    d = date.fromisoformat(str(day)[:10])
    t_open = datetime.combine(d, SESSION_OPEN, ET).timestamp()
    t_close = close_et(d).timestamp()
    seen = set()
    for t, mode in timeline:
        if t <= t_open:
            seen = {mode}                        # the line in force at the open (a later one before it replaces it)
        elif t < t_close:
            seen.add(mode)
    return "LIVE" if "LIVE" in seen else ("PAPER" if seen else None)


def box_modes(day, botlogs=None):
    """v1.7 (CAP.11), v1.9 (MODE.1) - Modes {SYM: "LIVE" | "PAPER"} for `day` from the conductor's bot-log extracts
    (~/reviews/daily_brief/botlogs/DAY/SYM.txt, eod_conductor_v2 v2.20), with .timeline {SYM: [(epoch, mode)]}: the
    day's "Service mode: LIVE|PAPER" lines, else its "OptionsBot [LIVE|PAPER] STARTED" markers. The day's value is the
    SESSION's mode (session_mode: LIVE when LIVE was in force at any moment of the regular session); lines with no
    timestamp keep v1.7's rule (the last line). A box with neither (no extract, NOT READ, no start that day, or only
    starts after the close) is absent: split then falls back to the presence of a cash row. Never raises."""
    d = os.path.join(botlogs or os.path.join(REVIEWS, "daily_brief", "botlogs"), str(day))
    out, tls = {}, {}
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return Modes()
    for fn in names:
        if not fn.endswith(".txt"):
            continue
        svc = start = None
        svc_tl, start_tl = [], []
        try:
            for ln in open(os.path.join(d, fn), encoding="utf-8", errors="replace"):
                for mode in ("LIVE", "PAPER"):
                    if ": Service mode: %s " % mode in ln or ln.rstrip().endswith(": Service mode: %s" % mode):
                        svc = mode
                        t = _line_epoch(ln)
                        if t is not None:
                            svc_tl.append((t, mode))
                    if "OptionsBot [%s] STARTED" % mode in ln:
                        start = mode
                        t = _line_epoch(ln)
                        if t is not None:
                            start_tl.append((t, mode))
        except OSError:
            continue
        sym = fn[:-4].upper()
        tl = sorted(svc_tl) if svc else sorted(start_tl)
        if tl:
            tls[sym] = tl
            try:
                m = session_mode(tl, day)
            except ValueError:
                m = svc or start
            if m:
                out[sym] = m
        elif svc or start:
            out[sym] = svc or start
    return Modes(out, timeline=tls)


def modes_for_file(path):
    """v1.7: box_modes for a trade CSV ~/reviews/trades/DAY.csv: the extracts of its day under the same reviews root
    (daily_brief/botlogs/DAY/), so a fixture tree carries its own."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(path)))
    return box_modes(os.path.basename(path)[:10], os.path.join(root, "daily_brief", "botlogs"))


def split(rows, sym_key="sym", day_of=None, modes=None):
    """v1.7 (CAP.11) - THE ONE RULE. -> [book] for `rows` (one book per row, in order): PAPER_ON_CASH for a paper row
    on a CASH box's day (OGAP's paper beside or instead of a cash box's trades), else AFTER_CAP for a row tagged
    after_cap, else HEADLINE. A box is a cash box that day when `modes` ({SYM: LIVE|PAPER}, box_modes: the day's own
    start lines, so a cash box that traded nothing still counts) says LIVE, or when it has a cash row that day (the
    fallback, and always decisive). `day_of(row)` gives the day (default: one day, every row).
    v1.9 (MODE.1): when `modes` carries a timeline (box_modes) and the row an entry_time at or after the box's first
    line that day, the row's own segment decides instead: the line in force at its entry says LIVE, or a cash row was
    opened in the same segment."""
    day_of = day_of or (lambda r: "")
    live = {str(k).upper() for k, v in (modes or {}).items() if str(v).upper() == "LIVE"}
    cash = {(str(r.get(sym_key) or "").upper(), day_of(r)) for r in rows if not is_paper(r)}
    cash |= {(str(r.get(sym_key) or "").upper(), day_of(r)) for r in rows
             if str(r.get(sym_key) or "").upper() in live}
    # v1.9 (MODE.1): the mode in force at each row's entry - the segment (index of the last timestamped line at or
    # before the entry) of that box's timeline; None keeps the day rule above
    tl = getattr(modes, "timeline", None) or {}
    keys = {s: [t for t, _m in v] for s, v in tl.items()}

    def seg(r):
        sym = str(r.get(sym_key) or "").upper()
        t = entry_epoch(r) if sym in tl else None
        i = bisect.bisect_right(keys[sym], t) - 1 if t is not None else -1
        return (sym, i) if i >= 0 else None
    segs = [seg(r) for r in rows]
    cash_seg = {g for r, g in zip(rows, segs) if g is not None and not is_paper(r)}
    out = []
    for r, g in zip(rows, segs):
        if g is not None:
            on_cash = tl[g[0]][g[1]][1] == "LIVE" or g in cash_seg
        else:
            on_cash = (str(r.get(sym_key) or "").upper(), day_of(r)) in cash
        if is_paper(r) and on_cash:
            out.append(PAPER_ON_CASH)
        elif is_after_cap(r):
            out.append(AFTER_CAP)
        else:
            out.append(HEADLINE)
    return out


def book_of(rows, sym_key="sym", day_of=None, modes=None):
    """v1.7: -> {book: [rows]} (split() grouped), each book present even when empty."""
    g = {HEADLINE: [], AFTER_CAP: [], PAPER_ON_CASH: []}
    for r, b in zip(rows, split(rows, sym_key, day_of, modes)):
        g[b].append(r)
    return g


def _csv_rows(path):
    """v1.7: one trades CSV's rows, each with its book (`_book`), split per the file's own day."""
    rows = list(csv.DictReader(open(path)))
    for r, b in zip(rows, split(rows, modes=modes_for_file(path))):
        r["_book"] = b
    return rows
EXEC_BACKFILL = os.path.join(REVIEWS, "exec_basis_backfill.csv")
WINDOW_HDR_V1 = "date,trades,realized,fees,ev_per_trade,ev_ex_worst_setup,worst_setup,ev_ex_worst_symbol,worst_symbol"
WINDOW_HDR = WINDOW_HDR_V1 + (",trades_exec,realized_exec,ev_exec_per_trade,ev_exec_lo,ev_exec_hi,ev_exec_ex_worst_setup,"
                              "worst_setup_exec,ev_exec_ex_worst_symbol,worst_symbol_exec,exec_unpriced_n")
THEORY_HDR_V1 = "date,baseline_n,baseline_ev,t1_ev,t2_ev,t3_ev,t1t2_ev,t1t3_ev,all3_ev"
THEORY_HDR = THEORY_HDR_V1 + ",baseline_exec_n,baseline_exec_ev,t1_exec_ev,t2_exec_ev,t3_exec_ev,t1t2_exec_ev,t1t3_exec_ev,all3_exec_ev"
GIVEBACK_HDR_V1 = "date,trades,giveback_usd,peak_open_usd,realized_on_green_usd,green_to_red_n,green_to_red_usd"
GIVEBACK_HDR = GIVEBACK_HDR_V1 + (",giveback_pct,giveback_ex_park_usd,peak_open_ex_park_usd,giveback_ex_park_pct,"
                                  "green_to_red_ex_park_n,green_to_red_ex_park_usd")          # v1.1: six appended
PARK = "PARK"
OGAP = "OGAP"          # v1.5 (OGAP.1): its own line
HUNT = "LiquidityHunt"
HUNT_HDR = ("date,side,n,net,win_pct,ev_per_trade,fees,fees_est,cum_n,cum_net,cum_win_pct,cum_ev_per_trade,cum_fees,"
            "cum_fees_est")
OTV4TEST_SYMS = ("AAL",)        # warehouse_source.mainline already drops OTV4TEST at `trades`; a guard for old CSVs


def _day(s):
    """An ISO date or SystemExit(2) naming what was passed - never a row keyed on '--help' (giveback.csv, 11-07)."""
    try:
        return date.fromisoformat(s).isoformat()
    except (TypeError, ValueError):
        raise SystemExit("review_kit: not a date (YYYY-MM-DD): %r" % (s,))


# ── due ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def close_et(d):
    return datetime.combine(d, time(13, 0) if market_calendar.is_half_day(d) else time(16, 0), ET)


def due(now=None):
    """-> the ISO trading day whose review is due at `now` (aware datetime), or None."""
    now = (now or datetime.now(ET)).astimezone(ET)
    for back in range(LOOKBACK_DAYS + 1):
        d = now.date() - timedelta(days=back)
        if market_calendar.is_trading_day(d) and now >= close_et(d) + timedelta(minutes=DUE_AFTER_MIN):
            return d.isoformat()
    return None


# ── trades ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def et_date(iso):
    return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone(ET).date().isoformat()


def trade_rows(day, recs, fee_of=None):
    """Warehouse records -> the review CSV rows closed on `day` (ET), sorted by entry time. `fee_of(rec)` -> the
    fee model's figure (fees_bridge.trade_fee) or None; None leaves the cell empty and `window` estimates it."""
    out = []
    for r in recs:
        if r.get("pnl_usd") in (None, "") or not r.get("exit_time") or et_date(r["exit_time"]) != day:
            continue
        row = {c: r.get(c) for c in TRADE_COLS}
        row["sym"] = r.get("symbol")
        fee = fee_of(r) if fee_of else None
        row["fee"] = "" if fee is None else round(fee, 6)
        out.append({k: ("" if v is None else v) for k, v in row.items()})
    out.sort(key=lambda x: (str(x["entry_time"]), str(x["sym"])))
    return out


def cmd_trades(day, recs=None, fee_of=None, breaker_of=None):
    _given = recs is not None
    if fee_of is None:
        import fees_bridge
        fee_of = fees_bridge.trade_fee if fees_bridge.available() else (lambda r: None)
        if not fees_bridge.available():
            print("fee model unavailable (%s): fees left empty, estimated by `window`" % fees_bridge.FEES_ERR)
    if recs is None:
        sys.path.insert(0, OTV5_TESTS)
        import warehouse_source as ws
        # the dt= partition is the push date (UTC): a close after 19:00 ET lands in the next day's partition
        nxt = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
        raw, _meta = ws.load_trades([day, nxt])
        recs, dropped = ws.mainline(raw)
        if dropped:
            print("OTV4TEST rows dropped: %s" % dropped)
    real_run = breaker_of is None and not _given
    rows = trade_rows(day, recs, fee_of)
    path = os.path.join(REVIEWS, "trades", day + ".csv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=TRADE_COLS)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)
    print("%s: %d closed trades -> %s" % (day, len(rows), path))
    # v1.7 (CAP.11): the day's breaker events (a paper box's would-pop record, a cash box's hit), beside the trades
    if breaker_of is not None or real_run:
        try:
            ev = breaker_rows(day, (breaker_of or breaker_from_warehouse)(day))
            write_breaker(day, ev)
        except Exception as e:                   # noqa: BLE001 - the trades file stands; the recap says NOT READ
            print("breaker events NOT READ for %s (%s: %s)" % (day, type(e).__name__, e))
    return rows


def breaker_from_warehouse(day):
    """v1.7: raw/circuit_breaker records for `day` and the next push date (a late push lands in the next dt=), as
    dicts with `box`; dtp warehouse_reader.read_prefix, the S3 read `trades` already makes."""
    import warehouse_reader as wr
    s3 = wr._client()
    nxt = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
    out = []
    for d in (day, nxt):
        for sym, env in wr.read_prefix(s3, "circuit_breaker", d):
            b = dict(env.get("record") or {})
            b["box"] = sym
            out.append(b)
    return out


def breaker_rows(day, recs):
    """v1.7: breaker records -> the day's rows (event_time in ET == day; OTV4TEST boxes out), sorted, de-duplicated."""
    out, seen = [], set()
    for r in recs:
        sym = str(r.get("box") or r.get("symbol") or "").upper()
        t = r.get("event_time")
        if not t or sym in OTV4TEST_SYMS:
            continue
        try:
            if et_date(t) != day:
                continue
        except ValueError:
            continue
        key = (sym, str(t), str(r.get("reason") or ""))
        if key in seen:
            continue
        seen.add(key)
        out.append({"sym": sym, "event_time": t, "reason": r.get("reason") or "",
                    "session_losses": "" if r.get("session_losses") is None else r.get("session_losses"),
                    "notes": r.get("notes") or ""})
    out.sort(key=lambda x: (str(x["event_time"]), x["sym"]))
    return out


def write_breaker(day, rows):
    path = os.path.join(REVIEWS, "breaker", day + ".csv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=BREAKER_COLS)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)
    print("%s: %d breaker event(s) -> %s (%d would-pop)" % (day, len(rows), path,
                                                          sum(1 for r in rows if r["reason"] == WOULD_POP)))
    return path


def read_breaker(day):
    """v1.7: the day's breaker rows from ~/reviews/breaker/DAY.csv, or None when the file was never written."""
    path = os.path.join(REVIEWS, "breaker", day + ".csv")
    if not os.path.exists(path):
        return None
    return list(csv.DictReader(open(path)))


# ── refusals (v1.8, REFUSE.1) ───────────────────────────────────────────────────────────────────────────────────────
REFUSAL_COLS = ["sym", "strategy", "direction", "plan_id", "fired_et", "state", "terminal_reason", "outcome", "reason"]
NO_FILL = "no fill"          # printed ONLY when the fire's tick has no signal_journal disposition
JOIN_S = 2.0                 # a disposition joins a plan when its ts_et is within 2 s of the plan's created_ts (same tick)


def _ids(v):
    if v in (None, "", "[]"):
        return []
    try:
        x = json.loads(v) if isinstance(v, str) else v
        return list(x or [])
    except ValueError:
        return [v]


def fired_unfilled(plans):
    """v1.8: the plans that FIRED and booked no trade. OTV5 strategy/plan.py opens a plan TRIGGERED at the fire; one whose
    entry is refused links no trade and is closed 'superseded — never filled' at the next fire, or stays TRIGGERED (the
    last of a chain), or is CANCELLED WIPED_BY_RESTART at a boot."""
    out = []
    for p in plans:
        if _ids(p.get("trade_ids")):
            continue
        st, tr = str(p.get("state") or "").upper(), str(p.get("terminal_reason") or "")
        if st == "TRIGGERED" or "never filled" in tr or tr == "WIPED_BY_RESTART":
            out.append(p)
    return out


def _reason(outcome, rec):
    """the disposition's outcome, with its detail when the record carries one in a field of its own."""
    det = [str(rec.get(k)) for k in ("reason", "detail", "message", "error") if rec.get(k) not in (None, "")]
    det = [x for x in det if x not in outcome]
    return outcome + ((" " + "; ".join(det)) if det else "")


def refusal_rows(day, plans, dispositions):
    """v1.8: each fired-unfilled plan joined to its tick's signal_journal disposition (same box, strategy and direction,
    ts_et within JOIN_S of created_ts, the nearest). reason = the disposition's outcome; NO_FILL only when none exists.
    `dispositions`: dicts as the journal writes them (ts_et, outcome, signal{strategy, direction}) plus `box`."""
    by = {}
    for d in dispositions:
        sig = d.get("signal") or {}
        try:
            t = datetime.fromisoformat(str(d.get("ts_et"))).timestamp()
        except ValueError:
            continue
        k = (str(d.get("box") or d.get("symbol") or "").upper(), str(sig.get("strategy") or ""),
             str(sig.get("direction") or ""))
        by.setdefault(k, []).append((t, d))
    out = []
    for p in fired_unfilled(plans):
        sym = str(p.get("symbol") or "").upper()
        if sym in OTV4TEST_SYMS:
            continue
        c = float(p.get("created_ts") or 0)
        if datetime.fromtimestamp(c, ET).date().isoformat() != day:
            continue
        key = (sym, str(p.get("strategy") or ""), str(p.get("direction") or ""))
        near = [(abs(t - c), d) for t, d in by.get(key, []) if abs(t - c) <= JOIN_S]
        d = min(near, key=lambda x: x[0])[1] if near else None
        oc = str(d.get("outcome") or "") if d else ""
        out.append({"sym": sym, "strategy": p.get("strategy") or "", "direction": p.get("direction") or "",
                    "plan_id": p.get("plan_id") or "",
                    "fired_et": datetime.fromtimestamp(c, ET).strftime("%H:%M:%S"),
                    "state": p.get("state") or "", "terminal_reason": p.get("terminal_reason") or "",
                    "outcome": oc, "reason": _reason(oc, d) if oc else NO_FILL})
    out.sort(key=lambda r: (r["fired_et"], r["sym"], r["plan_id"]))
    return out


def refusal_lines(rows):
    """v1.8: one line per box, setup and side: fires, the span, each reason with its count, the last plan's state."""
    g = {}
    for r in sorted(rows, key=lambda r: (r["sym"], r["strategy"], r["direction"], r["fired_et"])):
        g.setdefault((r["sym"], r["strategy"], r["direction"]), []).append(r)
    out = []
    for (s, st, dr), rs in g.items():
        kinds = {}                               # reason kind (its first word) -> [count, first full reason]
        for r in rs:
            k = kinds.setdefault(r["reason"].split(" ")[0] if r["reason"] != NO_FILL else NO_FILL, [0, r["reason"]])
            k[0] += 1
        last = rs[-1]
        out.append("%s %s %s: %d fire(s) %s-%s, none traded; %s; last plan %s %s" % (
            s, st, dr, len(rs), rs[0]["fired_et"], last["fired_et"],
            ", ".join(("%s x%d" % (k, n)) + ((" (first: %s)" % ex) if ex != k else "")
                      for k, (n, ex) in sorted(kinds.items(), key=lambda kv: -kv[1][0])), last["plan_id"][:8],
            last["state"] + (" " + last["terminal_reason"] if last["terminal_reason"] else "")))
    return out


def refusals_from_warehouse(day):
    """v1.8: the day's plan ledger (dtp warehouse_reader.load_derived) and, for each fired-unfilled plan, the
    signal_journal objects of its tick only (keys are named by the record's epoch ms: listed, then fetched by second)."""
    import warehouse_reader as wr
    s3 = wr._client()
    plans, _meta = wr.load_derived("plan_ledger", [day], s3=s3)
    want = {}
    for p in fired_unfilled(plans):
        c = float(p.get("created_ts") or 0)
        want.setdefault(str(p.get("symbol") or "").upper(), set()).update(
            range(int(c - JOIN_S) - 1, int(c + JOIN_S) + 2))
    nxt = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
    out = []
    pg = s3.get_paginator("list_objects_v2")
    for sym, secs in sorted(want.items()):
        for d in (day, nxt):
            for page in pg.paginate(Bucket=wr.BUCKET, Prefix="%s/signal_journal/dt=%s/sym=%s/" % (wr.PREFIX, d, sym)):
                for o in page.get("Contents", []) or []:
                    try:
                        sec = int(o["Key"].rsplit("/", 1)[1].split("-")[0]) // 1000
                    except ValueError:
                        continue
                    if sec not in secs:
                        continue
                    env = json.loads(s3.get_object(Bucket=wr.BUCKET, Key=o["Key"])["Body"].read())
                    rec = dict(env.get("record") or {})
                    if (rec.get("event") or env.get("event")) != "disposition":
                        continue
                    rec["box"] = sym
                    out.append(rec)
    return plans, out


def write_refusals(day, rows):
    path = os.path.join(REVIEWS, "refusals", day + ".csv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=REFUSAL_COLS)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)
    return path


def read_refusals(day):
    """v1.8: the day's rows from ~/reviews/refusals/DAY.csv, or None when `refusals DAY` never wrote it."""
    path = os.path.join(REVIEWS, "refusals", day + ".csv")
    if not os.path.exists(path):
        return None
    return list(csv.DictReader(open(path)))


def cmd_refusals(day, source=None):
    plans, disp = (source or refusals_from_warehouse)(day)
    rows = refusal_rows(day, plans, disp)
    path = write_refusals(day, rows)
    nf = sum(1 for r in rows if r["reason"] == NO_FILL)
    print("%s: %d fire(s) that booked no trade, %d with a refusal reason, %d no fill (no disposition) -> %s"
          % (day, len(rows), len(rows) - nf, nf, path))
    for ln in refusal_lines(rows):
        print("  " + ln)
    return rows


# ── upsert ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def upsert(path, day, header, lines):
    """Replace every row of `day` in `path` with `lines` (CSV text rows, no header). Keeps every other row and the
    file's own header; refuses a header mismatch (a dropped or reordered column) rather than rewrite the file."""
    day = _day(day)
    old = open(path).read().splitlines() if os.path.exists(path) else [header]
    if old and old[0] != header:
        raise SystemExit("review_kit: %s header is %r, expected %r - not rewritten" % (path, old[0], header))
    keep = [l for l in old[1:] if l and l.split(",", 1)[0] != day and l.split(",", 1)[0][:1].isdigit()]
    rows = sorted(keep + list(lines), key=lambda l: l.split(",", 1)[0])
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        fh.write(header + "\n")
        for l in rows:
            fh.write(l + "\n")
    os.replace(tmp, path)
    return len(rows)


def cmd_upsert(path, day, rows_path):
    text = open(rows_path).read().splitlines()
    hdr = open(path).read().splitlines()[0] if os.path.exists(path) else text[0]
    if text[0] != hdr:
        raise SystemExit("review_kit: %s header %r does not match %s's %r" % (rows_path, text[0], path, hdr))
    lines = [l for l in text[1:] if l.strip()]
    bad = [l for l in lines if l.split(",", 1)[0] != _day(day)]
    if bad:
        raise SystemExit("review_kit: %d row(s) in %s are not for %s" % (len(bad), rows_path, day))
    n = upsert(path, day, hdr, lines)
    print("%s: %d row(s) for %s, %d rows total" % (path, len(lines), day, n))


# ── window ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def _theories():
    sys.path.insert(0, os.path.join(REVIEWS, "scripts"))
    import theories
    return theories


def load_exec_backfill(path=None):
    """v1.4: trade_id -> (pnl_exec_usd or None, why_not) from OTV5's back-fill CSV; {} when the file is absent."""
    path = path or os.path.join(REVIEWS, "exec_basis_backfill.csv")    # resolved at call time (REVIEWS may move)
    out = {}
    if os.path.exists(path):
        for r in csv.DictReader(open(path)):
            ok = str(r.get("priced", "")).strip() == "1" and r.get("pnl_exec_usd") not in (None, "")
            out[r["trade_id"]] = (float(r["pnl_exec_usd"]) if ok else None, r.get("why_not") or "not priced")
    return out


def load_window(cut):
    T = _theories()
    bf = load_exec_backfill()
    rows = []
    for f in sorted(glob.glob(os.path.join(REVIEWS, "trades", "20*.csv"))):
        for r in _csv_rows(f):
            if r.get("pnl_usd") in (None, "") or not r.get("entry_time"):
                continue
            if r.get("strategy") == OGAP:              # v1.5 (OGAP.1): its own line, never in the benchmark
                continue
            if r["_book"] != HEADLINE:                 # v1.7 (CAP.11): as cash would have traded; extras beside
                continue
            x = T.norm(r["sym"], r["strategy"], r["pnl_usd"], r["entry_time"])
            if not (WINDOW_START <= x["day"] <= cut):
                continue
            # v1.4 (AM.1): the executable P&L from the row (OTV5 r111+), else the back-fill; never the mark
            x["tid"] = r.get("trade_id") or ""
            if r.get("pnl_exec_usd") not in (None, ""):
                x["pnl_exec"], x["exec_why"] = float(r["pnl_exec_usd"]), ""
            elif x["tid"] in bf:
                x["pnl_exec"], x["exec_why"] = bf[x["tid"]]
            else:
                x["pnl_exec"], x["exec_why"] = None, "no executable price on the row or in the back-fill"
            if r.get("fee") not in (None, ""):
                x["fee"], x["est"] = float(r["fee"]), False
            else:
                x["fee"], x["est"] = est_fee(r["sym"], r["contracts"]), True
            rows.append(x)
    return rows


def extra_rows(cut, ogap=False):
    """v1.7 (CAP.11) - the extra paper after the breaker through `cut`: every AFTER_CAP row (OGAP's when `ogap`, else
    every other setup's), in load_window's shape (pnl, day, fee). Never in a headline figure."""
    T = _theories()
    out = []
    for f in sorted(glob.glob(os.path.join(REVIEWS, "trades", "20*.csv"))):
        for r in _csv_rows(f):
            if r["_book"] != AFTER_CAP or r.get("pnl_usd") in (None, "") or not r.get("entry_time"):
                continue
            if (r.get("strategy") == OGAP) != bool(ogap):
                continue
            x = T.norm(r["sym"], r["strategy"], r["pnl_usd"], r["entry_time"])
            if not ((WINDOW_START if not ogap else "") <= x["day"] <= cut):
                continue
            x["fee"] = float(r["fee"]) if r.get("fee") not in (None, "") else est_fee(r["sym"], r["contracts"])
            out.append(x)
    return out


def ogap_rows(cut):
    """v1.5 (OGAP.1) - every OGAP row through `cut` (its own line), in load_window's shape. v1.7 (CAP.11): as cash
    would have counted the box's cap: an OGAP opened after a paper box's breaker would have popped is an extra
    (extra_rows(ogap=True)); OGAP's paper rows on a cash box are its own evaluation and stay in."""
    T = _theories()
    out = []
    for f in sorted(glob.glob(os.path.join(REVIEWS, "trades", "20*.csv"))):
        for r in _csv_rows(f):
            if r.get("strategy") != OGAP or r.get("pnl_usd") in (None, "") or not r.get("entry_time"):
                continue
            if r["_book"] == AFTER_CAP:
                continue
            x = T.norm(r["sym"], r["strategy"], r["pnl_usd"], r["entry_time"])
            if x["day"] > cut:
                continue
            x["fee"] = float(r["fee"]) if r.get("fee") not in (None, "") else est_fee(r["sym"], r["contracts"])
            out.append(x)
    return out


def boot(rows, n=BOOT_N, seed=BOOT_SEED, key="pnl"):
    """Day-bootstrap 95% interval of EV a trade (whole days resampled with replacement)."""
    days = sorted({x["day"] for x in rows})
    if len(days) < 2:
        return None, None
    by = {d: [x[key] for x in rows if x["day"] == d] for d in days}
    rnd = random.Random(seed)
    s = []
    for _ in range(n):
        v = [p for d in (rnd.choice(days) for _ in days) for p in by[d]]
        s.append(sum(v) / len(v))
    s.sort()
    return s[int(.025 * n)], s[int(.975 * n)]


def _ex_worst(rows, key, val="pnl"):
    g = {}
    for x in rows:
        g[x[key]] = g.get(x[key], 0.0) + x[val]
    if not g:
        return "", 0.0
    worst = min(g, key=g.get)
    rest = [x for x in rows if x[key] != worst]
    return worst, (sum(x[val] for x in rest) / len(rest) if rest else 0.0)


def window(cut):
    """-> dict of the window figures through `cut` (fees beside, never inside)."""
    cut = _day(cut)
    T = _theories()
    rows = load_window(cut)
    if not rows:
        raise SystemExit("review_kit: no trades in the window through %s" % cut)
    n, tot = len(rows), sum(x["pnl"] for x in rows)
    lo, hi = boot(rows)
    ws, evs = _ex_worst(rows, "strat")
    wy, evy = _ex_worst(rows, "sym")
    th = {}
    for lab, f in T.FILTERS:
        p = [x["pnl"] for x in rows if f(x)]
        th[lab] = (len(p), (st.mean(p) if p else 0.0), sum(p))
    no = [x for x in rows if x["day"] != OUTLIER_DAY]
    pd = [x for x in rows if x["day"] >= POST_DECAY]
    # v1.4 (AM.1): the executable basis, on the rows that carry it; the rest are counted and named
    er = [x for x in rows if x.get("pnl_exec") is not None]
    un = [(x["tid"], x["exec_why"]) for x in rows if x.get("pnl_exec") is None]
    te = sum(x["pnl_exec"] for x in er)
    elo, ehi = boot(er, key="pnl_exec") if er else (None, None)
    ews, eevs = _ex_worst(er, "strat", "pnl_exec")
    ewy, eevy = _ex_worst(er, "sym", "pnl_exec")
    the = {}
    for lab, f in T.FILTERS:
        p = [x["pnl_exec"] for x in er if f(x)]
        the[lab] = (len(p), (st.mean(p) if p else 0.0), sum(p))
    exe = dict(n=len(er), total=te, mark_total=sum(x["pnl"] for x in er), ev=(te / len(er) if er else 0.0), lo=elo, hi=ehi, worst_setup=ews,
               ev_ex_setup=eevs, worst_sym=ewy, ev_ex_sym=eevy, theories=the, unpriced=un,
               no_outlier=(sum(1 for x in er if x["day"] != OUTLIER_DAY),
                           sum(x["pnl_exec"] for x in er if x["day"] != OUTLIER_DAY)),
               post_decay=(sum(1 for x in er if x["day"] >= POST_DECAY),
                           sum(x["pnl_exec"] for x in er if x["day"] >= POST_DECAY)))
    xa = extra_rows(cut)                          # v1.7 (CAP.11): the extra paper after the breaker, beside
    extra = dict(n=len(xa), total=sum(x["pnl"] for x in xa), fees=sum(x["fee"] for x in xa),
                 day_n=sum(1 for x in xa if x["day"] == cut), day_total=sum(x["pnl"] for x in xa if x["day"] == cut))
    return dict(cut=cut, n=n, total=tot, ev=tot / n, lo=lo, hi=hi, fees=sum(x["fee"] for x in rows), exec=exe,
                after_cap=extra,
                fees_est=sum(x["fee"] for x in rows if x["est"]), worst_setup=ws, ev_ex_setup=evs, worst_sym=wy,
                ev_ex_sym=evy, theories=th, no_outlier=(len(no), sum(x["pnl"] for x in no)),
                post_decay=(len(pd), sum(x["pnl"] for x in pd)), days=len({x["day"] for x in rows}))


def _ev(th, lab):
    return th[lab][1]


def _f(v):
    return "n/a" if v is None else "%+.2f" % v


def _cell(v):
    return "" if v is None else "%.2f" % v


def migrate_header(path, v1, new):
    """v1.4: a CSV on header v1 gains the columns `new` adds AFTER v1's, empty, every row kept as it was (the
    giveback rule, generalised). Any other header that is not `new` is refused later by upsert."""
    if not os.path.exists(path):
        return False
    lines = open(path).read().splitlines()
    if not lines or lines[0] != v1:
        return False
    extra = "," * (new.count(",") - v1.count(","))
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        fh.write(new + "\n")
        for l in lines[1:]:
            if l and l.split(",", 1)[0][:1].isdigit():
                fh.write(l + extra + "\n")
    os.replace(tmp, path)
    print("  %s: migrated to the v1.4 header (%d column(s) appended, %d rows kept)"
          % (os.path.basename(path), new.count(",") - v1.count(","), len(lines) - 1))
    return True


def cmd_window(cut, write=True):
    w = window(cut)
    th = w["theories"]
    e = w["exec"]
    lo, hi = _f(w["lo"]), _f(w["hi"])
    # v1.6 (MARK.1): the mark is the basis (the ladder's fill, mark or better); the ask/bid figure is a trailing
    # data column of the theories table only, never a headline
    print("window %s..%s AT THE MARK (the ladder's fill, mark or better): %d trades over %d days, realized %+.2f, EV %+.2f"
          " a trade, 95%% day-bootstrap [%s, %s]" % (WINDOW_START, w["cut"], w["n"], w["days"], w["total"], w["ev"], lo, hi))
    print("  fees beside (never inside): %.2f, of which estimated %.2f" % (w["fees"], w["fees_est"]))
    xa = w["after_cap"]                          # v1.7 (CAP.11): headline = as cash would have traded
    print("  extra paper after the breaker (paper boxes keep trading past the would-be cap; not in any figure here): "
          "window n=%d net %+.2f, fees beside %.2f | this day n=%d net %+.2f" % (xa["n"], xa["total"], xa["fees"],
                                                                                xa["day_n"], xa["day_total"]))
    print("  ex worst setup (%s) %+.2f | ex worst symbol (%s) %+.2f" % (w["worst_setup"], w["ev_ex_setup"],
                                                                         w["worst_sym"], w["ev_ex_sym"]))
    n0, t0 = w["no_outlier"]
    n1, t1 = w["post_decay"]
    print("  without %s: n=%d %+.2f EV %+.2f | post-decay (%s..): n=%d %+.2f EV %+.2f" % (
        OUTLIER_DAY, n0, t0, (t0 / n0 if n0 else 0), POST_DECAY, n1, t1, (t1 / n1 if n1 else 0)))
    print("  theories, sorted by the mark EV (trailing data columns x n / x EV: not for prose):")
    for lab, (n, ev, tot) in sorted(th.items(), key=lambda kv: -kv[1][1]):
        xn, xev, _xt = e["theories"].get(lab, (0, 0.0, 0.0))
        print("  %-38s n=%4d EV %+8.2f total %+10.2f | x n=%4d x EV %+8.2f" % (lab, n, ev, tot, xn, xev))
    og = ogap_rows(w["cut"])
    if og:
        _t = sum(x["pnl"] for x in og)
        print("  OGAP (its own line, never in the window): n=%d total %+.2f EV %+.2f a row, fees beside %.2f" % (
            len(og), _t, _t / len(og), sum(x["fee"] for x in og)))
    ox = extra_rows(w["cut"], ogap=True)
    if ox:
        print("  OGAP extra paper after the breaker (not in its line): n=%d net %+.2f" % (len(ox),
                                                                                   sum(x["pnl"] for x in ox)))
    if write:
        wp, tp = os.path.join(REVIEWS, "window_ev.csv"), os.path.join(REVIEWS, "theories.csv")
        migrate_header(wp, WINDOW_HDR_V1, WINDOW_HDR)
        migrate_header(tp, THEORY_HDR_V1, THEORY_HDR)
        et = e["theories"]
        upsert(wp, w["cut"], WINDOW_HDR, [
            "%s,%d,%.2f,%.2f,%.2f,%.2f,%s,%.2f,%s" % (w["cut"], w["n"], w["total"], w["fees"], w["ev"],
                                                      w["ev_ex_setup"], w["worst_setup"], w["ev_ex_sym"],
                                                      w["worst_sym"])
            + ",%d,%.2f,%.2f,%s,%s,%.2f,%s,%.2f,%s,%d" % (e["n"], e["total"], e["ev"], _cell(e["lo"]), _cell(e["hi"]),
                                                         e["ev_ex_setup"], e["worst_setup"], e["ev_ex_sym"],
                                                         e["worst_sym"], len(e["unpriced"]))])
        upsert(tp, w["cut"], THEORY_HDR, [
            "%s,%d,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f" % (
                w["cut"], w["n"], w["ev"], _ev(th, "T1 no SPX"), _ev(th, "T2 no entries after 10:01"),
                _ev(th, "T3 no GEXPin/PARK"),   # v1.2: the fly is history (OTV5 r103) - T3 = no PARK, no fly history
                _ev(th, "T1+T2"), _ev(th, "T1+T3"), _ev(th, "T1+T2+T3"))
            + ",%d,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f" % (
                e["n"], e["ev"], _ev(et, "T1 no SPX"), _ev(et, "T2 no entries after 10:01"),
                _ev(et, "T3 no GEXPin/PARK"), _ev(et, "T1+T2"), _ev(et, "T1+T3"), _ev(et, "T1+T2+T3"))])
        print("  window_ev.csv and theories.csv: row %s replaced" % w["cut"])
    return w


# ── giveback ────────────────────────────────────────────────────────────────────────────────────────────────────────
def giveback(day, rows):
    """Operator 2026-10-29. peak = max(mfe_premium, exit_premium); giveback = (max(peak, entry) - max(exit, entry))
    x contracts x 100; peak_open = max(0, peak - entry) x contracts x 100; green-to-red = peak above entry and a loss."""
    out = []
    for r in rows:
        if not r.get("exit_premium") or r.get("pnl_usd") in ("", None):
            continue
        e, x, c = float(r["entry_premium"]), float(r["exit_premium"]), int(float(r["contracts"]))
        pk = max(float(r.get("mfe_premium") or x), x)
        pnl = float(r["pnl_usd"])
        out.append(dict(sym=r["sym"], strat=r["strategy"], pnl=pnl, peak_open=max(0.0, pk - e) * c * 100,
                        giveback=(max(pk, e) - max(x, e)) * c * 100, g2r=(pk > e and pnl < 0)))
    g2r = [r for r in out if r["g2r"]]
    xp = [r for r in out if r["strat"] != PARK]
    xg = [r for r in xp if r["g2r"]]
    gb, pk = sum(r["giveback"] for r in out), sum(r["peak_open"] for r in out)
    xgb, xpk = sum(r["giveback"] for r in xp), sum(r["peak_open"] for r in xp)
    return dict(n=len(out), giveback=gb, peak_open=pk,
                kept=sum(r["pnl"] for r in out if r["peak_open"] > 0), g2r_n=len(g2r),
                g2r_usd=sum(r["pnl"] for r in g2r), rows=out,
                pct=(100.0 * gb / pk if pk else None), x_giveback=xgb, x_peak_open=xpk,
                x_pct=(100.0 * xgb / xpk if xpk else None), x_g2r_n=len(xg), x_g2r_usd=sum(r["pnl"] for r in xg))


def _pct(v):
    return "" if v is None else "%.2f" % v


def giveback_cells_v1(day, g):
    return "%s,%d,%.2f,%.2f,%.2f,%d,%.2f" % (day, g["n"], g["giveback"], g["peak_open"], g["kept"], g["g2r_n"],
                                            g["g2r_usd"])


def giveback_cells_new(g):
    return "%s,%.2f,%.2f,%s,%d,%.2f" % (_pct(g["pct"]), g["x_giveback"], g["x_peak_open"], _pct(g["x_pct"]),
                                        g["x_g2r_n"], g["x_g2r_usd"])


def migrate_giveback(path):
    """v1.1 — a giveback.csv on the seven-column header gains the six new columns, empty, every row kept as it was.
    Any other header that is not the current one is refused (upsert's rule)."""
    if not os.path.exists(path):
        return False
    lines = open(path).read().splitlines()
    if not lines or lines[0] != GIVEBACK_HDR_V1:
        return False
    extra = "," * (GIVEBACK_HDR.count(",") - GIVEBACK_HDR_V1.count(","))
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        fh.write(GIVEBACK_HDR + "\n")
        for l in lines[1:]:
            if l and l.split(",", 1)[0][:1].isdigit():
                fh.write(l + extra + "\n")
    os.replace(tmp, path)
    print("  giveback.csv: migrated to the v1.1 header (six columns appended, %d rows kept)" % (len(lines) - 1))
    return True


def cmd_giveback(day, write=True):
    day = _day(day)
    path = os.path.join(REVIEWS, "trades", day + ".csv")
    rows = _csv_rows(path)
    if rows and "mfe_premium" not in rows[0]:
        raise SystemExit("review_kit: %s has no mfe_premium column - run `review_kit.py trades %s` first" % (path, day))
    rows = [r for r in rows if r["_book"] == HEADLINE]       # v1.7 (CAP.11): as cash would have traded
    g = giveback(day, rows)
    print("%s: n=%d giveback $%.2f of a $%.2f peak open profit (%s%%), realized on those $%.2f; green-to-red %d for $%.2f"
          % (day, g["n"], g["giveback"], g["peak_open"], _pct(g["pct"]) or "n/a", g["kept"], g["g2r_n"],
             g["g2r_usd"]))
    print("  without PARK: giveback $%.2f of $%.2f (%s%%); green-to-red %d for $%.2f"
          % (g["x_giveback"], g["x_peak_open"], _pct(g["x_pct"]) or "n/a", g["x_g2r_n"], g["x_g2r_usd"]))
    by = {}
    for r in g["rows"]:
        by.setdefault(r["strat"], [0, 0.0])
        by[r["strat"]][0] += 1
        by[r["strat"]][1] += r["giveback"]
    print("  by setup: " + "; ".join("%s $%.0f (n %d)" % (k, v[1], v[0]) for k, v in
                                     sorted(by.items(), key=lambda kv: -kv[1][1])))
    if write:
        gp = os.path.join(REVIEWS, "giveback.csv")
        migrate_giveback(gp)
        upsert(gp, day, GIVEBACK_HDR, [giveback_cells_v1(day, g) + "," + giveback_cells_new(g)])
    return g


# ── hunt by side (v1.1) ─────────────────────────────────────────────────────────────────────────────────────────────
def _trade_files(cut):
    return [f for f in sorted(glob.glob(os.path.join(REVIEWS, "trades", "20*.csv")))
            if WINDOW_START <= os.path.basename(f)[:10] <= cut]


def hunt_rows(cut):
    """-> [{day, side, pnl, fee, est}] for every closed LiquidityHunt trade 10-26..cut, side call (long) / put (short)."""
    out = []
    for f in _trade_files(cut):
        day = os.path.basename(f)[:10]
        for r in _csv_rows(f):
            if r.get("strategy") != HUNT or r.get("pnl_usd") in (None, "") or r.get("sym") in OTV4TEST_SYMS:
                continue
            if r["_book"] != HEADLINE:                 # v1.7 (CAP.11): as cash would have traded
                continue
            d = (r.get("direction") or "").lower()
            side = "call" if d in ("long", "call") else "put" if d in ("short", "put") else None
            if side is None:
                raise SystemExit("review_kit: %s %s has direction %r - neither long nor short" % (f, r.get("trade_id"),
                                                                                                    d))
            if r.get("fee") not in (None, ""):
                fee, est = float(r["fee"]), False
            else:
                fee, est = est_fee(r.get("sym"), r["contracts"]), True
            out.append(dict(day=day, side=side, pnl=float(r["pnl_usd"]), fee=fee, est=est))
    return out


def _agg(xs):
    n = len(xs)
    net = sum(x["pnl"] for x in xs)
    return dict(n=n, net=net, win=(100.0 * sum(1 for x in xs if x["pnl"] > 0) / n if n else None),
                ev=(net / n if n else None), fees=sum(x["fee"] for x in xs),
                fees_est=sum(x["fee"] for x in xs if x["est"]))


def hunt(day):
    day = _day(day)
    rows = hunt_rows(day)
    res = {}
    for side in ("call", "put"):
        res[side] = (_agg([x for x in rows if x["side"] == side and x["day"] == day]),
                     _agg([x for x in rows if x["side"] == side]))
    return res


def hunt_lines(day, res):
    def f(v):
        return "" if v is None else "%.2f" % v
    out = []
    for side in ("call", "put"):
        a, c = res[side]
        out.append("%s,%s,%d,%.2f,%s,%s,%.2f,%.2f,%d,%.2f,%s,%s,%.2f,%.2f" % (
            day, side, a["n"], a["net"], f(a["win"]), f(a["ev"]), a["fees"], a["fees_est"],
            c["n"], c["net"], f(c["win"]), f(c["ev"]), c["fees"], c["fees_est"]))
    return out


def cmd_hunt(day, write=True):
    day = _day(day)
    res = hunt(day)
    for side in ("call", "put"):
        a, c = res[side]
        print("%s Hunt %-4s day: n=%d net %+.2f win %s%% EV %s | window: n=%d net %+.2f win %s%% EV %s | fees beside "
              "%.2f (window %.2f, est %.2f)" % (day, side, a["n"], a["net"], _pct(a["win"]) or "n/a",
                                                  _pct(a["ev"]) or "n/a", c["n"], c["net"], _pct(c["win"]) or "n/a",
                                                  _pct(c["ev"]) or "n/a", a["fees"], c["fees"], c["fees_est"]))
    if write:
        upsert(os.path.join(REVIEWS, "hunt_side.csv"), day, HUNT_HDR, hunt_lines(day, res))
    return res


# ── backfill (v1.1) ─────────────────────────────────────────────────────────────────────────────────────────────────
def cmd_backfill(frm, to):
    frm, to = _day(frm), _day(to)
    gp = os.path.join(REVIEWS, "giveback.csv")
    migrate_giveback(gp)
    rec = {}
    if os.path.exists(gp):
        for l in open(gp).read().splitlines()[1:]:
            if l and l[:1].isdigit():
                rec[l.split(",", 1)[0]] = l
    mism = []
    days = [os.path.basename(f)[:10] for f in _trade_files(to) if os.path.basename(f)[:10] >= frm]
    for day in days:
        rows = [r for r in _csv_rows(os.path.join(REVIEWS, "trades", day + ".csv")) if r["_book"] == HEADLINE]
        g = giveback(day, rows)
        mine = giveback_cells_v1(day, g)
        old = rec.get(day)
        if old:
            v1 = ",".join(old.split(",")[:GIVEBACK_HDR_V1.count(",") + 1])
            if v1 != mine:
                mism.append((day, v1, mine))
                print("  MISMATCH %s giveback: recorded %s | recomputed %s (recorded kept)" % (day, v1, mine))
        else:
            v1 = mine
        upsert(gp, day, GIVEBACK_HDR, [v1 + "," + giveback_cells_new(g)])
        upsert(os.path.join(REVIEWS, "hunt_side.csv"), day, HUNT_HDR, hunt_lines(day, hunt(day)))
        print("  %s: giveback ex-PARK %s%% of %s%%; hunt rows written" % (day, _pct(g["x_pct"]) or "n/a",
                                                                     _pct(g["pct"]) or "n/a"))
    print("backfill %s..%s: %d day(s), %d giveback mismatch(es)" % (frm, to, len(days), len(mism)))
    return days, mism



# ── quotes (v1.10, QSTREAM.1) ───────────────────────────────────────────────────────────────────────────────────────
QS_TABLES = ("quote_series", "greeks_series")
_QS_NUM = rb'(-?[0-9.eE+-]+|null|NaN)'


def qs_pattern(table, osyms):
    """The flat-record regex for the named contracts (OTV5's push records: streamer_symbol, ts_epoch, then the values)."""
    alt = b"|".join(re.escape(s.encode()) for s in sorted(osyms))
    head = rb'\{"streamer_symbol": ?"(' + alt + rb')", ?"ts_epoch": ?' + _QS_NUM + rb'[^{}]*?'
    if table == "quote_series":
        return re.compile(head + rb'"bid_price": ?' + _QS_NUM + rb', ?"ask_price": ?' + _QS_NUM)
    return re.compile(head + rb'"price": ?' + _QS_NUM + rb', ?"volatility": ?' + _QS_NUM)


def _qs_f(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def qs_select(keys, t0, t1):
    """keys [(key, size)] -> the ones that can hold [t0, t1]: a key's leading epoch-ms is its batch's END, the previous
    key's its start; a key with no epoch is always read."""
    timed = []
    for k, sz in keys:
        try:
            timed.append((int(k.rsplit("/", 1)[-1].split("-", 1)[0].split(".", 1)[0]) / 1000.0, k, sz))
        except ValueError:
            timed.append((None, k, sz))
    timed.sort(key=lambda x: (x[0] is None, x[0] or 0))
    sel, prev = [], float("-inf")
    for e, k, sz in timed:
        if e is None or (e >= t0 and prev <= t1):
            sel.append((k, sz))
        if e is not None:
            prev = e
    return sel


def qs_stream(s3, bucket, prefix, table, day, sym, osyms, t0, t1):
    """-> ({osym: [[ts, a, b], ...]}, meta). Each object's body is read into memory, parsed and dropped before the next;
    nothing is written anywhere."""
    import gzip
    pat = qs_pattern(table, osyms)
    pre = f"{prefix}/{table}/dt={day}/sym={sym}/"
    keys = []
    for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=pre):
        keys += [(o["Key"], int(o.get("Size", 0) or 0)) for o in pg.get("Contents", []) or []]
    sel = qs_select(keys, t0, t1)
    out = {s: {} for s in osyms}
    nb = 0
    for k, _sz in sel:
        body = s3.get_object(Bucket=bucket, Key=k)["Body"].read()
        if k.endswith(".gz"):
            body = gzip.decompress(body)
        nb += len(body)
        for m in pat.finditer(body):
            ts = _qs_f(m.group(2))
            if ts is not None and t0 <= ts <= t1:
                out[m.group(1).decode()][ts] = [ts, _qs_f(m.group(3)), _qs_f(m.group(4))]
        del body
    meta = {"prefix": pre, "objs_listed": len(keys), "objs_read": len(sel),
            "bytes_read": sum(s for _k, s in sel), "raw_bytes": nb}
    return {s: sorted(v.values()) for s, v in out.items()}, meta


def cmd_quotes(rest, s3=None, bucket=None, prefix=None, out=None, err=None):
    """v1.10: `quotes DAY SYM OSYM[,OSYM..] HH:MM HH:MM [--table T]` -> rc (0 printed, 2 bad arguments, 3 read failed)."""
    out, err = out or sys.stdout, err or sys.stderr
    a, table = list(rest), "quote_series"
    if "--table" in a:
        i = a.index("--table")
        table = a[i + 1] if i + 1 < len(a) else ""
        del a[i:i + 2]
    try:
        if len(a) != 5 or table not in QS_TABLES:
            raise ValueError("usage")
        day, sym, osyms, h0, h1 = _day(a[0]), a[1], [x for x in a[2].split(",") if x], a[3], a[4]
        d = date.fromisoformat(day)
        t0 = datetime.combine(d, time.fromisoformat(h0), ET).timestamp()
        t1 = datetime.combine(d, time.fromisoformat(h1), ET).timestamp()
        if not osyms or t1 < t0:
            raise ValueError("usage")
    except (ValueError, SystemExit):
        print("  usage: review_kit.py quotes DAY SYM OSYM[,OSYM..] HH:MM HH:MM [--table quote_series|greeks_series]",
              file=err)
        return 2
    try:
        if s3 is None:
            import warehouse_reader as wr
            s3, bucket, prefix = wr._client(), wr.BUCKET, wr.PREFIX
        rows, meta = qs_stream(s3, bucket, prefix or "raw", table, day, sym, osyms, t0, t1)
    except Exception as exc:                                                    # noqa: BLE001
        print(f"  quotes NOT READ: {type(exc).__name__}: {str(exc)[:200]}", file=err)
        return 3
    cols = "bid,ask" if table == "quote_series" else "price,iv"
    print(f"osym,ts,{cols}", file=out)
    n = 0
    for s in osyms:
        for ts, x, y in rows.get(s, []):
            print(f"{s},{ts:.3f},{'' if x is None else x},{'' if y is None else y}", file=out)
            n += 1
    print(f"  quotes {table} {day} {sym}: {n} row(s) from {meta['objs_read']} of {meta['objs_listed']} object(s), "
          f"{meta['bytes_read']} bytes streamed in memory (nothing written to disk)", file=err)
    return 0


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if not a or a[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd, rest = a[0], a[1:]
    if cmd == "due":
        now = None
        if rest[:1] == ["--now"] and len(rest) > 1:
            now = datetime.fromisoformat(rest[1])
            now = now if now.tzinfo else now.replace(tzinfo=ET)
        d = due(now)
        if d:
            print(d)
            return 0
        return 1
    if cmd == "trades" and len(rest) == 1:
        cmd_trades(_day(rest[0]))
        return 0
    if cmd == "refusals" and len(rest) == 1:
        cmd_refusals(_day(rest[0]))
        return 0
    if cmd == "window" and len(rest) == 1:
        cmd_window(rest[0])
        return 0
    if cmd == "giveback" and len(rest) == 1:
        cmd_giveback(rest[0])
        return 0
    if cmd == "hunt" and len(rest) == 1:
        cmd_hunt(rest[0])
        return 0
    if cmd == "backfill" and len(rest) == 2:
        cmd_backfill(rest[0], rest[1])
        return 0
    if cmd == "quotes":
        return cmd_quotes(rest)
    if cmd == "upsert" and len(rest) == 3:
        cmd_upsert(rest[0], rest[1], rest[2])
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
