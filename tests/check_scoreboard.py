#!/usr/bin/env python3
"""
day_trader_pro/tests/check_scoreboard.py  v1.6
v1.6  2026-12-30  dtp r640 / BRIEF.14 (daily_brief v1.15: the paper-only FADE on the SPX chart, beside the totals,
      and why it did not trade). SB10 wants daily_brief v1.15. Same checks otherwise.
v1.5  2026-12-27  dtp r634 / SETUPS.1 (daily_brief v1.14: the brief names only the setups that could trade that
      day). SB10 wants daily_brief v1.14. Same checks otherwise.
v1.4  2026-12-27  dtp r632 / QSTREAM.1 (nightly_review.prompt v1.13: warehouse series streamed in memory). SB9
      reads the prompt's own version v1.13 and still the v1.12 SCORE.1 step. Same checks otherwise.
v1.3  2026-12-21  dtp r617 / BOXF.10 (daily_brief v1.13: a data-only box is off the brief's roster). SB10 wants daily_brief
      v1.13. Same checks otherwise.
v1.2  2026-12-09  dtp r606 / SCORE.2 (REC-20261207-4; tools/scoreboard.py v1.1, daily_brief v1.12). SB10 wants daily_brief
      v1.12. NEW (BORN RED on 54508cb, r604):
  SB15 PAPER EXIT FILLS: a paper trade with 12-07 UNH's real shape (exit_submit_ts 14:47:03.930, 229 exit orders 2-4 s
       apart, only the last filled, exit_fill_ts 15:01:22.177) -> exit_secs 858.247 (14m18s) and exit_orders 229 from
       the exit rows of ITS trade_id only (another trade's exits and every entry row ignored); START is the earlier of
       exit_submit_ts and the first post; no exit_fill_ts -> the filled order's post + seconds_to_fill; a paper trade
       with no rows -> blank, "no paper_orders"; a live trade -> blank, "live"; exits not read -> "not read";
       group_exits drops entries; p90 is nearest rank (10 values -> the 9th; 1 -> itself; [] -> None); the box and
       FLEET rows of scoreboard.csv carry n_exit_timed / medians / p90; a v1.0 CSV pair (the old headers) is widened
       in place and its old rows kept with the new columns blank; exit_rows() and render_md show per box and FLEET,
       today and since 12-07, "14m18s" and "229"; daily_brief's scoreboard_block renders the exit table (brief venv)
v1.1  2026-12-08  dtp r604 / BRIEF.13 (daily_brief v1.11: every fleet symbol's chart, why no trade). SB10 wants daily_brief
      v1.11. Same checks otherwise.
v1.0  (SB11-SB14 added before the land, the operator 2026-12-04: trend / chop days,
      R multiples, REC-20261204-8)
v1.0  2026-12-04  dtp r601 / SCORE.1 — new. THE DAILY SCOREBOARD (tools/scoreboard.py v1.0): win rate, entry score and
      giveback per box and fleet, per strategy, today + since 2026-12-07 + the baselines (the operator, 2026-12-04:
      "we need a higher win rate, better entries & less giveback"; "Yes"). BORN RED on 8b49390 (r593): no
      tools/scoreboard.py, the prompt v1.11, daily_brief v1.9.

  SB1  THE DEFINITIONS ARE THE STUDY'S: score_trade on CAPTURE_DECOMP_20261204's own inputs (CAPTURE_SHAKEOUT_S2
       episodes.json trade records + m1 bars) gives every one of its 180 trades, and each value equals rows_q.json
       (ES_orig, ES_brk, C_sh, B_sh, XS_end, M, origin) within 1e-9
  SB2  the study's headline medians come back (ES_orig 0.39, ES_brk 0.62, C 54%, B 2%, XS_end 0.03; 88 winners of
       180; 115/180 entries within 0.05 W of the running extreme) and equal the BASELINE constants
  SB3  AN EMPTY DAY: no trades -> no trade rows, one FLEET row per strategy with n 0 (the day is scored), the table
       says "No closed Runaway or PARK trade"; an earlier non-empty run of that day is replaced, not kept
  SB4  A PAPER BOX: a LIVE QQQ winner and a PAPER SPX loser -> trade modes live / paper, FLEET MIXED, per-box modes,
       the fleet table splits live and paper; a paper row on the cash box (QQQ) and an after_cap row are left out and
       counted in the FLEET note (review_kit.split, as cash would have traded)
  SB5  A DAY WITH NO Runaway TRADE: a PARK trade only (orb_range 0.0) is scored from the bars' 09:30-09:34 ORB; the
       Runaway FLEET row is n 0 and the table says "No Runaway trade"
  SB6  a hand-built long: es_brk, es_orig (swing low 3 bars each side), c_share, b_share, xs_end, near_ext equal the
       hand arithmetic; a bar not closed by `now` is not read (closed bars only); no bars -> a winner still counted,
       scores blank with the note
  SB7  IDEMPOTENT: writing the same day twice leaves both CSVs byte-identical and every other day's rows kept
  SB8  RUNNING TOTALS: the since-12-07 rows pool 12-07 and 12-08 trades (medians from the trade rows); a day before
       12-07 says the totals start 2026-12-07
  SB9  the nightly review prompt v1.12 runs step 6 `tools/scoreboard.py DAY` and puts its block first, verbatim
  SB10 daily_brief v1.10 puts scoreboard_block before the analyst headline; in the brief's own venv it renders the
       fixture's tables (no NOT MEASURED) and a missing scoreboard module is one NOT MEASURED line
  SB11 THE DAY TYPE IS L-49's: session_er on ORB_TRAIL_L49_20261204's own bars gives every one of its 180 rows' er
       within 1e-12 and its trend / chop labels; the median over its 95 DESIGN sessions equals ER_THRESHOLD
  SB12 trend vs chop split: a trending session and a choppy one are typed trend / chop, each trade row carries its
       box-session's er and type, and the type table reports win rate, P&L, C, B and R for all / trend / chop
  SB13 R MULTIPLES: R is the risk=$ line in force at the entry (a mid-day change is honoured), else the day's first
       line, else SPX $5,000 / others $1,050 (r_src default); r_mult = pnl / R; average R, average winner R (against
       the 1.0 R target), average loser R and payoff are the hand arithmetic; the baseline row is BASELINE_R
  SB14 REC-20261204-8: daily_brief.load_day_trades books an open trade's _pnl 0.0 with _open True, the sums hold and
       the trade table prints "open" (the brief's venv, the warehouse read stubbed)
"""
import json
import os
import shutil
import statistics as st
import subprocess
import sys
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
STUDY = os.environ.get("DTP_SCORE_STUDY", "/home/ubuntu/reviews/studies/CAPTURE_DECOMP_20261204")
STUDY_DATA = os.environ.get("DTP_SCORE_STUDY_DATA", "/home/ubuntu/reviews/studies/CAPTURE_SHAKEOUT_S2_20261204/data")
BRIEF_PY = "/home/ubuntu/venvs/daily_brief/bin/python"
ET = ZoneInfo("America/New_York")
TMP = tempfile.mkdtemp(prefix="check_scoreboard.")
os.environ["DTP_REVIEWS_DIR"] = os.path.join(TMP, "reviews_unused")
FAILS = []
ALL = ["SB%d" % i for i in range(1, 16)]
L49 = os.environ.get("DTP_SCORE_L49", "/home/ubuntu/reviews/studies/ORB_TRAIL_L49_20261204")
RAN = []


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<5} {'PASS' if ok else 'FAIL'}  {msg}")
    if not ok:
        FAILS.append(n)


sys.path.insert(0, TOOLS)
try:
    import scoreboard as SB
except Exception as e:                                           # noqa: BLE001 - born red: every check fails
    print("  scoreboard not importable: %s: %s" % (type(e).__name__, e))
    SB = None


def at(day, h, m):
    y, mo, d = map(int, day.split("-"))
    return datetime(y, mo, d, h, m, tzinfo=ET).timestamp()


def iso(day, h, m, s=0):
    y, mo, d = map(int, day.split("-"))
    return datetime(y, mo, d, h, m, s, tzinfo=ET).isoformat()


def mkbars(day, spec):
    """spec: {i: (h, l, c)} for minute i after 09:30 (o = previous close)."""
    out, prev = [], None
    for i in sorted(spec):
        h, l, c = spec[i]
        o = prev if prev is not None else c
        out.append((at(day, 9, 30) + 60 * i, o, max(h, o, c), min(l, o, c), c, 1000.0))
        prev = c
    return out


def long_path(day):
    s = {0: (101.0, 100.0, 100.5)}
    for i in range(1, 5):
        s[i] = (100.8, 100.2, 100.5)
    for i in range(5, 10):
        s[i] = (100.5, 100.1, 100.3)
    s[7] = (100.5, 99.8, 100.3)                       # the swing low (3 bars each side)
    s[10] = (101.3, 100.3, 101.2)                     # first close beyond the ORB high 101 -> break at 09:41
    for i in range(11, 91):                           # up to 105 at 11:00
        c = 101.2 + (105.0 - 101.2) * (i - 10) / 80.0
        s[i] = (c + 0.05, c - 0.05, c)
    for i in range(91, 390):                          # back to 103
        c = 105.0 - 2.0 * (i - 90) / 299.0
        s[i] = (c + 0.05, c - 0.05, c)
    return mkbars(day, s)


def rec(sym, strat, direction, pnl, te, tx, ue, paper=1, after_cap=0, orb=(101.0, 100.0), tid=None):
    return {"symbol": sym, "strategy": strat, "direction": direction, "pnl_usd": pnl, "entry_time": te,
            "exit_time": tx, "underlying_entry": ue, "orb_range_high": orb[0], "orb_range_low": orb[1],
            "paper_trade": paper, "after_cap": after_cap, "status": "closed",
            "trade_id": tid or "%s-%s-%s" % (sym, strat, te)}


def read(p):
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""


def main():
    if SB is None:
        for n in ALL:
            ck(n, False, "tools/scoreboard.py missing or broken")
        return finish()
    # ── SB1 / SB2 the study ──
    try:
        Q = json.load(open(os.path.join(STUDY, "rows_q.json")))
        qk = {(r["day"], r["sym"], round(r["te"], 3)): r for r in Q}
        eps = json.load(open(os.path.join(STUDY_DATA, "episodes.json")))
        bars, got, bad, nomatch = {}, [], [], 0
        for e in eps:
            t = e.get("trade")
            if not t or t.get("status") != "closed" or t.get("lineage") != "OTV5":
                continue
            s = e["sym"]
            if s not in bars:
                bars[s] = {d: [(r[0] / 1000.0,) + tuple(r[1:6]) for r in v]
                           for d, v in json.load(open(os.path.join(STUDY_DATA, "m1_%s.json" % s))).items()}
            o = SB.score_trade(t, bars[s][e["day"]], e["day"])
            q = qk.get((e["day"], s, round(SB.ep_of(t["entry_time"]), 3)))
            if q is None:
                nomatch += 1
                continue
            got.append(o)
            for a, b in (("es_orig", "ES_orig"), ("es_brk", "ES_brk"), ("c_share", "C_sh"), ("b_share", "B_sh"),
                         ("xs_end", "XS_end"), ("full_move", "M"), ("origin", "origin")):
                x, y = o.get(a), q.get(b)
                if (x is None) != (y is None) or (x is not None and abs(x - y) > 1e-9):
                    bad.append((e["day"], s, a, x, y))
        ck("SB1", len(got) == 180 == len(Q) and not bad and not nomatch,
           "%d of %d study trades recomputed, %d value(s) differ %s, %d unmatched" % (len(got), len(Q), len(bad),
                                                                                    bad[:2], nomatch))
        med = {a: st.median([x[a] for x in got if x[a] is not None]) for a in
               ("es_orig", "es_brk", "c_share", "b_share", "xs_end")}
        ne = (sum(x["near_ext"] or 0 for x in got), sum(1 for x in got if x["near_ext"] is not None))
        B = SB.BASELINE
        ok2 = (round(med["es_orig"], 2) == B["es_orig"] == 0.39 and round(med["es_brk"], 2) == B["es_brk"] == 0.62
               and round(med["c_share"], 2) == B["c_share"] == 0.54 and round(med["b_share"], 2) == B["b_share"] == 0.02
               and round(med["xs_end"], 2) == B["xs_end"] == 0.03 and sum(x["win"] for x in got) == 88
               and ne == tuple(B["near_ext"]) == (115, 180) and B["win_live"] == (2, 15) and B["win_paper"] == 0.48)
        ck("SB2", ok2, "medians %s; winners %d; near_ext %s" % ({k: round(v, 4) for k, v in med.items()},
                                                               sum(x["win"] for x in got), ne))
    except Exception as e:                                       # noqa: BLE001
        ck("SB1", False, "%s: %s" % (type(e).__name__, e))
        ck("SB2", False, "not run")

    day = "2026-12-08"
    lb = long_path(day)
    nobars = lambda s: []                                         # noqa: E731
    # ── SB3 empty day ──
    try:
        r3 = os.path.join(TMP, "r3")
        rows, left = SB.trade_rows(day, [rec("QQQ", "RunawayContinuation", "long", 50.0, iso(day, 9, 43),
                                             iso(day, 10, 0, 30), 101.6, paper=0)], lambda s: lb)
        SB.write(day, rows, left, r3)
        had = "QQQ" in read(os.path.join(r3, "scoreboard.csv"))
        rows, left = SB.trade_rows(day, [], nobars)
        SB.write(day, rows, left, r3)
        sc = [l for l in read(os.path.join(r3, "scoreboard.csv")).splitlines()[1:] if l.startswith(day)]
        tr = [l for l in read(os.path.join(r3, "scoreboard_trades.csv")).splitlines()[1:] if l.startswith(day)]
        md = SB.render_md(day, r3)
        ck("SB3", had and not tr and len(sc) == 2 and all(",FLEET," in l and ",NONE,0,0," in l for l in sc)
           and "No closed Runaway or PARK trade on %s." % day in md and day in SB.scored_days(r3),
           "rows %s; table note %s" % (sc, "No closed" in md))
    except Exception as e:                                       # noqa: BLE001
        ck("SB3", False, "%s: %s" % (type(e).__name__, e))
    # ── SB4 paper box ──
    try:
        r4 = os.path.join(TMP, "r4")
        recs = [rec("QQQ", "RunawayContinuation", "long", 120.0, iso(day, 9, 43), iso(day, 10, 0, 30), 101.6, paper=0),
                rec("SPX", "RunawayContinuation", "long", -300.0, iso(day, 9, 44), iso(day, 9, 50), 101.7, paper=1),
                rec("QQQ", "RunawayContinuation", "long", 10.0, iso(day, 10, 5), iso(day, 10, 20), 102.0, paper=1),
                rec("SPX", "RunawayContinuation", "long", 40.0, iso(day, 11, 5), iso(day, 11, 20), 104.0, paper=1,
                    after_cap=1)]
        rows, left = SB.trade_rows(day, recs, lambda s: lb)
        SB.write(day, rows, left, r4)
        sc = {tuple(l.split(",")[1:3]): l.split(",") for l in read(os.path.join(r4, "scoreboard.csv")).splitlines()[1:]}
        fl = sc[("FLEET", "Runaway")]
        fleet, boxes, _n = SB.table_rows(day, r4)
        modes = [r[2] for r in fleet if r[0] == "Runaway" and r[1] == "today"]
        bm = {r[0]: r[2] for r in boxes[1:]}
        ok4 = ([r["mode"] for r in rows] == ["live", "paper"] and fl[3] == "MIXED" and fl[4] == "2" and fl[5] == "1"
               and sc[("QQQ", "Runaway")][3] == "LIVE" and sc[("SPX", "Runaway")][3] == "PAPER"
               and modes == ["all", "live", "paper"] and bm == {"QQQ": "live", "SPX": "paper"}
               and "paper_on_cash 1 left out" in fl[SB.SCORE_COLS.index("note")]
               and "after_cap 1 left out" in fl[SB.SCORE_COLS.index("note")])
        ck("SB4", ok4, "modes %s fleet %s table %s boxes %s note %r" % ([r["mode"] for r in rows], fl[3:6], modes, bm,
                                                                        fl[SB.SCORE_COLS.index("note")]))
    except Exception as e:                                       # noqa: BLE001
        ck("SB4", False, "%s: %s" % (type(e).__name__, e))
    # ── SB5 no Runaway ──
    try:
        r5 = os.path.join(TMP, "r5")
        prk = rec("QQQ", "PARK", "long", 75.0, iso(day, 9, 43), iso(day, 10, 0, 30), 101.6, paper=1, orb=(0.0, 0.0))
        rows, left = SB.trade_rows(day, [prk], lambda s: lb)
        SB.write(day, rows, left, r5)
        ref = SB.score_trade(dict(prk, orb_range_high=101.0, orb_range_low=100.0), lb, day)
        sc = {tuple(l.split(",")[1:3]): l.split(",") for l in read(os.path.join(r5, "scoreboard.csv")).splitlines()[1:]}
        md = SB.render_md(day, r5)
        ok5 = (len(rows) == 1 and rows[0]["strategy"] == "PARK" and rows[0]["es_brk"] is not None
               and abs(rows[0]["es_brk"] - ref["es_brk"]) < 1e-12 and abs(rows[0]["orb_w"] - 1.0) < 1e-12
               and sc[("FLEET", "Runaway")][4] == "0" and sc[("FLEET", "PARK")][4] == "1"
               and "No Runaway trade on %s." % day in md and "| PARK | today | paper | 1 |" in md)
        ck("SB5", ok5, "PARK es_brk %s (ORB from bars) vs %s; Runaway FLEET n %s" % (
            rows[0]["es_brk"] if rows else None, ref["es_brk"], sc.get(("FLEET", "Runaway"), ["?"] * 5)[4]))
    except Exception as e:                                       # noqa: BLE001
        ck("SB5", False, "%s: %s" % (type(e).__name__, e))
    # ── SB6 hand arithmetic, closed bars, no bars ──
    try:
        r = rec("QQQ", "RunawayContinuation", "long", 50.0, iso(day, 9, 43), iso(day, 10, 0, 30), 101.6)
        o = SB.score_trade(r, lb, day)
        ext = 105.0 + 0.05                                # bar 90's high
        ux = [b for b in lb if b[0] + 60 <= at(day, 10, 0) + 30][-1][4]
        rx = max(b[2] for b in lb if b[0] + 60 <= at(day, 9, 43))
        M = ext - 101.0
        exp = dict(es_brk=1 - (101.6 - 101.0) / M, es_orig=(ext - 101.6) / (ext - 99.8), c_share=(ext - ux) / M,
                   b_share=(ux - 101.6) / M, xs_end=(ux - 101.6) / (ext - 101.6),
                   near_ext=1 if rx - 101.6 <= 0.05 * 1.0 else 0)
        diff = {k: (o[k], v) for k, v in exp.items() if abs(o[k] - v) > 1e-9}
        cut = SB.score_trade(r, lb, day, now=at(day, 10, 30) + 30)   # bars to 10:29 closed; 10:30 still open
        exp_cut = max(b[2] for b in lb if at(day, 9, 35) <= b[0] and b[0] + 60 <= at(day, 10, 30))
        nb = SB.score_trade(r, [], day)
        ok6 = (not diff and o["origin"] == 99.8 and o["t_break"] == at(day, 9, 41) and abs(cut["ext"] - exp_cut) < 1e-12
               and cut["ext"] < ext and nb["win"] == 1 and nb["es_brk"] is None and nb["note"] == "no 1m bars")
        ck("SB6", ok6, "diff %s; origin %s; END with 10:30 open %.4f (full day %.2f); no bars -> %s" % (
            diff, o.get("origin"), cut.get("ext", 0), ext, nb["note"]))
    except Exception as e:                                       # noqa: BLE001
        ck("SB6", False, "%s: %s" % (type(e).__name__, e))
    # ── SB7 idempotent ──
    try:
        r7 = os.path.join(TMP, "r7")
        r = rec("QQQ", "RunawayContinuation", "long", 50.0, iso(day, 9, 43), iso(day, 10, 0, 30), 101.6)
        d0 = "2026-12-07"
        rows0, _ = SB.trade_rows(d0, [dict(r, entry_time=iso(d0, 9, 43), exit_time=iso(d0, 10, 0, 30))],
                                 lambda s: long_path(d0))
        SB.write(d0, rows0, {}, r7)
        rows, left = SB.trade_rows(day, [r], lambda s: lb)
        SB.write(day, rows, left, r7)
        a = (read(os.path.join(r7, "scoreboard.csv")), read(os.path.join(r7, "scoreboard_trades.csv")))
        SB.write(day, rows, left, r7)
        b = (read(os.path.join(r7, "scoreboard.csv")), read(os.path.join(r7, "scoreboard_trades.csv")))
        ck("SB7", a == b and a[0].count(d0 + ",") == 3 and a[0].count(day + ",") == 3
           and a[1].count(d0 + ",") == 1 and a[1].count(day + ",") == 1 and a[0].splitlines()[0] == SB.BOX_HDR,
           "byte-identical %s; %s rows kept %d" % (a == b, d0, a[0].count(d0 + ",")))
    except Exception as e:                                       # noqa: BLE001
        ck("SB7", False, "%s: %s" % (type(e).__name__, e))
    # ── SB8 running totals ──
    try:
        r8 = os.path.join(TMP, "r8")
        d0 = "2026-12-07"
        w = rec("QQQ", "RunawayContinuation", "long", 50.0, iso(d0, 9, 43), iso(d0, 10, 0, 30), 101.6)
        l_ = rec("SPX", "RunawayContinuation", "long", -50.0, iso(day, 9, 44), iso(day, 9, 50), 101.7)
        rows0, _ = SB.trade_rows(d0, [w], lambda s: long_path(d0))
        SB.write(d0, rows0, {}, r8)
        rows1, _ = SB.trade_rows(day, [l_], lambda s: lb)
        SB.write(day, rows1, {}, r8)
        fleet, boxes, notes = SB.table_rows(day, r8)
        since = [x for x in fleet if x[0] == "Runaway" and x[1] == "since 12-07"]
        exp_med = st.median([rows0[0]["es_orig"], rows1[0]["es_orig"]])
        rows_e, _ = SB.trade_rows("2026-12-04", [], nobars)
        SB.write("2026-12-04", rows_e, {}, r8)
        _f, _b, notes_e = SB.table_rows("2026-12-04", r8)
        ok8 = (len(since) == 1 and since[0][3] == "2" and since[0][4] == "50% (1/2)" and since[0][5] == "%.2f" % exp_med
               and "Running totals start 2026-12-07." in notes_e and not [x for x in _f if x[1].startswith("since")])
        ck("SB8", ok8, "since row %s (expected n 2, 1/2, entry %.2f); before 12-07: %s" % (since, exp_med, notes_e[-1:]))
    except Exception as e:                                       # noqa: BLE001
        ck("SB8", False, "%s: %s" % (type(e).__name__, e))
    # ── SB9 the prompt ──
    pr = " ".join(read(os.path.join(TOOLS, "nightly_review.prompt")).split())
    ck("SB9", "nightly_review.prompt v1.13 (2026-12-27) dtp r632" in pr and "v1.12 dtp r601 / SCORE.1" in pr
       and "6. python /home/ubuntu/day_trader_pro/tools/scoreboard.py DAY" in pr
       and "step 6's markdown block, verbatim, directly under the title paragraph" in pr
       and "Paste that block VERBATIM" in pr, "step 6 + block first")
    # ── SB10 daily_brief ──
    try:
        src = read(os.path.join(TOOLS, "daily_brief.py"))
        i_sb, i_hl = src.find("st.extend(scoreboard_block(day))"), src.find('if notes.get("headline"):')
        ok_src = "daily_brief.py  v1.15" in src and 0 < i_sb < i_hl and "def scoreboard_block(day):" in src
        r10 = os.path.join(TMP, "r10")
        rows, left = SB.trade_rows(day, [rec("QQQ", "RunawayContinuation", "long", 50.0, iso(day, 9, 43),
                                             iso(day, 10, 0, 30), 101.6)], lambda s: lb)
        SB.write(day, rows, left, r10)
        out10 = ""
        if os.path.exists(BRIEF_PY):
            script = os.path.join(TMP, "sb10.py")
            with open(script, "w") as fh:
                fh.write("import sys, json\nsys.path.insert(0, %r)\nimport daily_brief as DB\n"
                         "a = DB.scoreboard_block(%r)\n"
                         "txt = ' '.join(getattr(x, 'text', '') or '' for x in a)\n"
                         "sys.modules['scoreboard'] = None\n"
                         "b = DB.scoreboard_block(%r)\n"
                         "print(json.dumps([len(a), 'NOT MEASURED' in txt, len(b), "
                         "'NOT MEASURED' in (getattr(b[0], 'text', '') or '')]))\n" % (TOOLS, day, day))
            env = dict(os.environ, DTP_REVIEWS_DIR=r10, MPLCONFIGDIR=os.path.join(TMP, "mpl"))
            pr_ = subprocess.run([BRIEF_PY, script], capture_output=True, text=True, timeout=300, env=env,
                                 cwd=TMP)
            out10 = (pr_.stdout.strip().splitlines() or [""])[-1] + " " + pr_.stderr[-300:]
            res = json.loads(pr_.stdout.strip().splitlines()[-1]) if pr_.returncode == 0 and pr_.stdout.strip() else None
            ok_run = bool(res) and res[0] >= 4 and res[1] is False and res[2] == 1 and res[3] is True
        else:
            ok_run, out10 = False, "brief venv %s missing" % BRIEF_PY
        ck("SB10", ok_src and ok_run, "source order %s; brief venv: %s" % (ok_src, out10[:300]))
    except Exception as e:                                       # noqa: BLE001
        ck("SB10", False, "%s: %s" % (type(e).__name__, e))
    more_checks(day, lb)
    return finish()


def chop_path(day):
    s = {}
    for i in range(390):
        c = 100.0 + (0.6 if (i // 5) % 2 else -0.6)          # 5m see-saw: big path, no net move
        s[i] = (c + 0.05, c - 0.05, c)
    return mkbars(day, s)


def more_checks(day, lb):
    import gzip
    # ── SB11 L-49 parity ──
    try:
        sc = json.load(open(os.path.join(L49, "out", "scored.json")))
        B = json.load(gzip.open(os.path.join(L49, "out", "bars.json.gz"), "rt"))
        bad, des = [], {}
        for r in sc["rows"]:
            mine = SB.session_er([tuple(x) + (0.0,) for x in B.get("%s|%s" % (r["day"], r["sym"]), [])], r["day"])
            if (mine is None) != (r["er"] is None) or (mine is not None and abs(mine - r["er"]) > 1e-12) \
                    or (SB.day_type(mine) or "chop") != r["dtype"]:
                bad.append((r["day"], r["sym"], mine, r["er"], r["dtype"]))
            if r["day"] <= "2026-11-13" and mine is not None:
                des[(r["day"], r["sym"])] = mine
        thr = st.median(des.values()) if des else None
        ck("SB11", len(sc["rows"]) == 180 and not bad and len(des) == 95 and thr == SB.ER_THRESHOLD,
           "%d rows, %d differ %s; design sessions %d, median %r vs ER_THRESHOLD %r" % (
               len(sc["rows"]), len(bad), bad[:2], len(des), thr, SB.ER_THRESHOLD))
    except Exception as e:                                       # noqa: BLE001
        ck("SB11", False, "%s: %s" % (type(e).__name__, e))
    # ── SB12 trend vs chop ──
    try:
        r12 = os.path.join(TMP, "r12")
        cb = chop_path(day)
        er_t, er_c = SB.session_er(lb, day), SB.session_er(cb, day)
        recs = [rec("QQQ", "RunawayContinuation", "long", 105.0, iso(day, 9, 43), iso(day, 10, 0, 30), 101.6),
                rec("TSLA", "RunawayContinuation", "long", -210.0, iso(day, 9, 44), iso(day, 9, 50), 100.7)]
        rows, left = SB.trade_rows(day, recs, lambda s: lb if s == "QQQ" else cb)
        SB.write(day, rows, left, r12)
        tr = SB.type_rows(day, r12)
        rt = {(x[0], x[1], x[2]): x for x in tr[1:]}
        md = SB.render_md(day, r12)
        ok12 = (SB.day_type(er_t) == "trend" and SB.day_type(er_c) == "chop" and SB.day_type(None) == ""
                and [r["day_type"] for r in rows] == ["trend", "chop"] and abs(rows[0]["er"] - er_t) < 1e-12
                and rt[("Runaway", "today", "all")][3] == "2" and rt[("Runaway", "today", "trend")][4] == "100% (1/1)"
                and rt[("Runaway", "today", "trend")][5] == "+$105" and rt[("Runaway", "today", "chop")][5] == "-$210"
                and rt[("Runaway", "today", "chop")][4] == "0% (0/1)" and tr[0] == SB.TYPE_HEAD
                and "| Day type |" in md and "Avg winner R (target 1.0)" in md)
        ck("SB12", ok12, "er trend %.3f chop %.3f; rows %s; table %s" % (
            er_t, er_c, [r["day_type"] for r in rows], [rt.get(("Runaway", "today", k), [])[3:6] for k in
                                                        ("all", "trend", "chop")]))
    except Exception as e:                                       # noqa: BLE001
        ck("SB12", False, "%s: %s" % (type(e).__name__, e))
    # ── SB13 R ──
    try:
        bl = os.path.join(TMP, "bl")
        os.makedirs(os.path.join(bl, day))
        with open(os.path.join(bl, day, "QQQ.txt"), "w") as fh:
            fh.write("%s 14:15:29 [INFO ] __main__: Service mode: LIVE | QQQ | risk=$1050/trade | "
                     "catastrophic_loss_cap=$3000 realized net\n" % day)
            fh.write("%s 15:00:00 [INFO ] __main__: Service mode: LIVE | QQQ | risk=$2,000/trade | x\n" % day)
        lines = SB.risk_lines(day, bl)
        recs = [rec("QQQ", "RunawayContinuation", "long", 525.0, iso(day, 9, 43), iso(day, 9, 55), 101.6, paper=0),
                rec("QQQ", "RunawayContinuation", "long", -500.0, iso(day, 10, 5), iso(day, 10, 20), 102.0, paper=0),
                rec("SPX", "RunawayContinuation", "long", 1000.0, iso(day, 9, 44), iso(day, 9, 50), 101.7),
                rec("UNH", "RunawayContinuation", "long", -105.0, iso(day, 9, 45), iso(day, 9, 50), 101.7)]
        rows, _l = SB.trade_rows(day, recs, lambda s: lb, risk=lines)
        rr = [(r["r_usd"], r["r_src"], round(r["r_mult"], 6)) for r in rows]
        a = SB.agg(rows)
        exp = [(1050.0, "log", 0.5), (2000.0, "log", -0.25), (5000.0, "default", 0.2), (1050.0, "default", -0.1)]
        early = SB.risk_of("QQQ", at(day, 9, 0), lines)
        r13 = os.path.join(TMP, "r13")
        SB.write(day, rows, {}, r13)
        tr = SB.type_rows(day, r13)
        allrow = [x for x in tr if x[:3] == ["Runaway", "today", "all"]][0]
        base = tr[-1]
        ok13 = (rr == exp and early == (1050.0, "log") and abs(a["avg_r"] - 0.0875) < 1e-9
                and abs(a["avg_win_r"] - 0.35) < 1e-9 and abs(a["avg_loss_r"] + 0.175) < 1e-9
                and abs(a["payoff"] - 2.0) < 1e-9 and allrow[8:12] == ["+0.09R", "+0.35R below", "-0.17R", "2.00"]
                and base[0] == "baseline" and base[3] == str(SB.BASELINE_R["n"]) and SB.TARGET_R == 1.0
                and SB.BASELINE_R["n"] == 15 and SB.BASELINE_R["wins"] == 2)
        ck("SB13", ok13, "R %s; agg %s; row %s; before the first line %s" % (
            rr, {k: a[k] for k in ("avg_r", "avg_win_r", "avg_loss_r", "payoff")}, allrow[8:12], early))
    except Exception as e:                                       # noqa: BLE001
        ck("SB13", False, "%s: %s" % (type(e).__name__, e))
    # ── SB14 REC-20261204-8 ──
    try:
        if not os.path.exists(BRIEF_PY):
            ck("SB14", False, "brief venv %s missing" % BRIEF_PY)
            return
        script = os.path.join(TMP, "sb14.py")
        with open(script, "w") as fh:
            fh.write("""import sys, json
sys.path.insert(0, %r)
import daily_brief as DB
recs = [dict(symbol="SPX", strategy="PARK", direction="long", pnl_usd=None, entry_time="2026-12-04T15:00:00+00:00",
             exit_time=None, contracts=2, entry_premium=3.0, exit_premium=None, paper_trade=1, trade_id="open1"),
        dict(symbol="QQQ", strategy="RunawayContinuation", direction="long", pnl_usd=120.0, contracts=3,
             entry_time="2026-12-04T14:40:00+00:00", exit_time="2026-12-04T14:50:00+00:00", entry_premium=2.0,
             exit_premium=2.4, paper_trade=1, trade_id="c1", exit_reason="x")]
DB.ws.load_trades = lambda days: (recs, None)
DB.ws.mainline = lambda rows, day_of=None: (rows, 0)
DB.RK.box_modes = lambda day: DB.RK.Modes()
DB.fee_of = lambda r, contracts=None: 1.0
tr, meta, dropped = DB.load_day_trades("2026-12-04")
for i, r in enumerate(tr):
    r["_n"] = i + 1
op = [r for r in tr if r["trade_id"] == "open1"][0]
tot = sum(r["_pnl"] for r in tr)
t = DB.trade_table(tr)
cells = [getattr(c, "text", "") for row in t._cellvalues for c in row]
print(json.dumps([op["_pnl"], op["_open"], tot, cells.count("open")]))
""" % TOOLS)
        pr_ = subprocess.run([BRIEF_PY, script], capture_output=True, text=True, timeout=300,
                             env=dict(os.environ, MPLCONFIGDIR=os.path.join(TMP, "mpl")), cwd=TMP)
        res = json.loads(pr_.stdout.strip().splitlines()[-1]) if pr_.returncode == 0 and pr_.stdout.strip() else None
        ck("SB14", res is not None and res[0] == 0.0 and res[1] is True and res[2] == 120.0 and res[3] >= 2,
           "open trade -> %s (pnl, open, day sum, 'open' cells); err %s" % (res, pr_.stderr[-300:]))
    except Exception as e:                                       # noqa: BLE001
        ck("SB14", False, "%s: %s" % (type(e).__name__, e))
    sb15(day, lb)


def unh_like(day, tid="UNH-T1"):
    """12-07 UNH 8f874ac6's shape: decision 14:47:03.930 (09:47 ET), 229 exit orders, the last filled at +855.3 s,
    booked at 15:01:22.177 UTC (+858.247 s)."""
    t0 = datetime(2026, 12, 7, 9, 47, 3, 930319, tzinfo=ET).timestamp()
    t0 += (at(day, 9, 47) - at("2026-12-07", 9, 47))
    rows = [{"id": 1, "kind": "entry", "trade_id": None, "post_epoch": t0 - 250, "filled": 1, "seconds_to_fill": 0.1}]
    for i in range(229):
        rows.append({"id": i + 4, "kind": "exit", "trade_id": tid, "post_epoch": t0 + i * (854.234 / 228),
                     "filled": 1 if i == 228 else 0, "seconds_to_fill": 1.095 if i == 228 else None})
    rows.append({"id": 900, "kind": "exit", "trade_id": "OTHER", "post_epoch": t0 + 5, "filled": 1,
                 "seconds_to_fill": 0.5})
    sub = datetime.fromtimestamp(t0, ET).isoformat()
    fill = datetime.fromtimestamp(t0 + 858.246972, ET).isoformat()
    return rows, sub, fill, t0


def sb15(day, lb):
    try:
        d7 = "2026-12-07"
        orows, sub, fill, t0 = unh_like(d7)
        ex = SB.group_exits(orows)
        u = rec("UNH", "RunawayContinuation", "short", 0.0, iso(d7, 9, 42, 54), fill, 358.9, paper=1, tid="UNH-T1")
        u.update(exit_submit_ts=sub, exit_fill_ts=fill)
        no_fill_ts = dict(u)
        no_fill_ts.pop("exit_fill_ts")
        late_sub = dict(u, exit_submit_ts=datetime.fromtimestamp(t0 + 0.5, ET).isoformat())
        a1 = SB.exit_fill(u, ex.get("UNH-T1"))
        a2 = SB.exit_fill(no_fill_ts, ex.get("UNH-T1"))
        a3 = SB.exit_fill(late_sub, ex.get("UNH-T1"))
        a4 = SB.exit_fill(dict(u, trade_id="NONE"), ex.get("NONE"))
        a5 = SB.exit_fill(dict(u, paper_trade=0), ex.get("UNH-T1"))
        ok_f = (abs(a1[0] - 858.247) < 0.01 and a1[1:] == (229, "paper_orders")
                and abs(a2[0] - (854.234 + 1.095)) < 0.01 and abs(a3[0] - 858.247) < 0.01
                and a4 == (None, None, "no paper_orders") and a5 == (None, None, "live")
                and sorted(ex) == ["OTHER", "UNH-T1"] and len(ex["UNH-T1"]) == 229
                and SB.p90(list(range(1, 11))) == 9 and SB.p90([7.0]) == 7.0 and SB.p90([]) is None
                and SB.fmt_secs(a1[0]) == "14m18s" and SB.fmt_secs(4.02) == "4.0 s")
        # a v1.0 CSV pair widened in place, the old rows kept
        r15 = os.path.join(TMP, "r15")
        os.makedirs(r15)
        old_tr = "2026-12-05,QQQ,Runaway,live,x1,10.00,1" + "," * 14
        old_bx = "2026-12-05,FLEET,Runaway,LIVE,1,1,1.0000" + "," * 18
        with open(os.path.join(r15, "scoreboard_trades.csv"), "w") as fh:
            fh.write(SB.V10_TRADE_HDR + "\n" + old_tr + "\n")
        with open(os.path.join(r15, "scoreboard.csv"), "w") as fh:
            fh.write(SB.V10_BOX_HDR + "\n" + old_bx + "\n")
        n7 = rec("NFLX", "RunawayContinuation", "long", -14.0, iso(d7, 10, 8, 33), iso(d7, 10, 14, 11), 59.1, paper=1,
                 tid="N7")
        n7.update(exit_submit_ts=iso(d7, 10, 14, 4), exit_fill_ts=iso(d7, 10, 14, 11))
        ex["N7"] = [{"id": 1, "kind": "exit", "trade_id": "N7", "post_epoch": at(d7, 10, 14) + 4.5 + i, "filled": 0}
                    for i in range(3)]
        lv = rec("QQQ", "RunawayContinuation", "long", 50.0, iso(d7, 9, 43), iso(d7, 10, 0, 30), 101.6, paper=0)
        rows, left = SB.trade_rows(d7, [u, n7, lv], lambda s: long_path(d7), exits=ex)
        SB.write(d7, rows, left, r15)
        tr = read(os.path.join(r15, "scoreboard_trades.csv")).splitlines()
        bx = read(os.path.join(r15, "scoreboard.csv")).splitlines()
        nr, _l = SB.trade_rows(d7, [u], lambda s: long_path(d7))
        widened = (tr[0] == SB.TRADE_HDR and bx[0] == SB.BOX_HDR and (old_tr + ",,,") in tr
                   and (old_bx + ",,,,,") in bx)
        byk = {(l.split(",")[1], l.split(",")[2]): dict(zip(SB.SCORE_COLS, l.split(","))) for l in bx[1:]
               if l.startswith(d7)}
        tk = {l.split(",")[1]: dict(zip(SB.SCORE_TRADE_COLS, l.split(","))) for l in tr[1:] if l.startswith(d7)}
        ok_rows = (tk["UNH"]["exit_secs"] == "858.247" and tk["UNH"]["exit_orders"] == "229"
                   and tk["UNH"]["exit_src"] == "paper_orders" and tk["QQQ"]["exit_src"] == "live"
                   and tk["QQQ"]["exit_secs"] == "" and byk[("UNH", "Runaway")]["exit_secs_med"] == "858.247"
                   and byk[("FLEET", "Runaway")]["n_exit_timed"] == "2"
                   and byk[("FLEET", "Runaway")]["exit_orders_p90"] == "229"
                   and nr[0]["exit_src"] == "not read" and nr[0]["exit_secs"] is None)
        xr = SB.exit_rows("2026-12-08", r15)
        xk = {(x[0], x[1]): x for x in xr[1:]}
        md = SB.render_md(d7, r15)
        ok_tab = (xr[0] == SB.EXIT_HEAD and xk.get(("UNH", "since 12-07"), [None] * 8)[3] == "14m18s"
                  and xk[("FLEET", "since 12-07")][2] == "2" and xk[("FLEET", "since 12-07")][6] == "229"
                  and xk[("FLEET", "today")][2] == "0"
                  and "14m18s / 229 order(s) (UNH 12-07)" in xk[("FLEET", "since 12-07")][7]
                  and "| UNH | today | 1 | 14m18s | 14m18s | 229 | 229 |" in md
                  and "Paper exit fills (OTV5 r181 paper_orders)" in md)
        ok_brief, out15 = False, ""
        if os.path.exists(BRIEF_PY):
            script = os.path.join(TMP, "sb15.py")
            with open(script, "w") as fh:
                fh.write("import sys, json\nsys.path.insert(0, %r)\nimport daily_brief as DB\n"
                         "a = DB.scoreboard_block(%r)\n"
                         "cells = [getattr(c, 'text', '') for x in a if hasattr(x, '_cellvalues') "
                         "for row in x._cellvalues for c in row]\n"
                         "txt = ' '.join(getattr(x, 'text', '') or '' for x in a)\n"
                         "print(json.dumps(['14m18s' in cells, 'Exit orders (median)' in cells, "
                         "'NOT MEASURED' in txt, 'paper_orders' in txt]))\n" % (TOOLS, d7))
            pr_ = subprocess.run([BRIEF_PY, script], capture_output=True, text=True, timeout=300,
                                 env=dict(os.environ, DTP_REVIEWS_DIR=r15, MPLCONFIGDIR=os.path.join(TMP, "mpl")),
                                 cwd=TMP)
            res = json.loads(pr_.stdout.strip().splitlines()[-1]) if pr_.returncode == 0 and pr_.stdout.strip() else None
            ok_brief = res == [True, True, False, True]
            out15 = "%s %s" % (res, pr_.stderr[-300:])
        else:
            out15 = "brief venv %s missing" % BRIEF_PY
        ck("SB15", ok_f and widened and ok_rows and ok_tab and ok_brief,
           "fill %s / %s / %s / %s / %s; widened %s; rows %s; table %s; brief %s" % (
               a1, a2, a3, a4, a5, widened, ok_rows, ok_tab, out15))
    except Exception as e:                                       # noqa: BLE001
        import traceback
        ck("SB15", False, "%s: %s %s" % (type(e).__name__, e, traceback.format_exc()[-400:]))


def finish():
    if TMP.startswith(tempfile.gettempdir()) and "check_scoreboard." in TMP:
        shutil.rmtree(TMP, ignore_errors=True)
    miss = [n for n in ALL if n not in RAN]
    if FAILS or miss:
        print("RED — %d of %d: %s%s" % (len(FAILS), len(ALL), ", ".join(FAILS), (" (not run: %s)" % miss) if miss else ""))
        return 1
    print("GREEN — %d of %d" % (len(ALL), len(ALL)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
