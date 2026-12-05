#!/usr/bin/env python3
"""
day_trader_pro/tools/scoreboard.py — v1.0
v1.0  2026-12-04  dtp r601 / SCORE.1 — THE DAILY SCOREBOARD: WIN RATE, ENTRY SCORE AND GIVEBACK, PER BOX AND FLEET, PER
      STRATEGY, TODAY + SINCE 2026-12-07 + THE BASELINES. The operator, 2026-12-04: "If paper is the problem, we need a
      higher win rate, better entries & less giveback." / "Yes, and I want you working exhaustively to fix those
      parameters. That is our highest priority." and "Yes" to this scoreboard. Read only (S3 warehouse reads).

THE THREE GOALS, ONE CLOSED Runaway / PARK TRADE AT A TIME (definitions are CAPTURE_DECOMP_20261204's code/decomp.py and
code/quality.py, line for line; tests/check_scoreboard.py SB1 recomputes that study's 180-trade population from its own
inputs and requires every value to match rows_q.json):
  (1) WIN RATE = winners / closed trades; a winner is pnl_usd > 0 (a $0 trade is not a winner).
  (2) ENTRY SCORE, trade-oriented, END = the session extreme in the trade direction (1m high / low of the bars from
      09:35 that closed by 15:45; clamped to be no worse than the entry):
        es_orig = (END - entry) / (END - origin): START = the leg origin = the last 1m swing extreme opposite to the
                  trade (3 bars each side) among the bars from 09:30 that closed by the ORB break, else the session
                  extreme before the break; an origin beyond the break level collapses to the break.
        es_brk  = 1 - (entry - break) / (END - break): START = the ORB break level (ORB high long / low short).
      1 = joined at the start, 0 = at the end, negative = beyond it. near_ext (beside it): the entry is within 0.05 W
      (W = ORB width) of the running extreme in the trade direction of the bars closed before the entry.
  (3) GIVEBACK c_share = (END - exit) / (END - break) when END came at or after the exit, else 0: the share of the
      full move left after the exit. b_share = (exit - entry) / (END - break): the capture. xs_end = (exit - entry) /
      (END - entry), the EXIT SCORE. exit = the close of the last 1m bar closed before the exit time.
  The ORB = the 09:30-09:34 1m bars' high / low: the row's orb_range_high / orb_range_low when set (Runaway; equal to
  the bars' on all 180 study trades), else the bars' (PARK rows carry 0.0). The break time = the end of the first bar
  from 09:35 closing beyond the level. A full move <= 0 or no bars: the trade counts in the win rate, its scores are
  blank (note says why). Closed bars only: a bar counts once its minute has ended (and the session extreme only bars
  closed by 15:45). PARK uses the same definitions; the baselines are the Runaway study's.

THE ROWS. A trade counts once, on the ET day of its exit, from the warehouse (OTV5 tests/warehouse_source.load_trades
for the day and the next push date, mainline() drops OTV4TEST; status closed), strategies RunawayContinuation and PARK
only. As cash would have traded (review_kit.split with the day's box_modes): a paper row on a cash box's day and an
after_cap row are left out (counted in the note), exactly as every other report. mode = live (paper_trade 0) or paper.
  ~/reviews/scoreboard_trades.csv  one row per trade (SCORE_TRADE_COLS): the running totals are medians, so they are
                                   recomputed from these rows, never from daily medians.
  ~/reviews/scoreboard.csv         one row per box-day-strategy (SCORE_COLS), plus a FLEET row per day and strategy
                                   (n may be 0: it records that the day was scored).
  Both are upserted through review_kit.upsert: a re-run replaces the day's rows, never appends.

ADDED BEFORE THE LAND (the operator, 2026-12-04; the cash bar: "weather the chop days a little better & take home more
on trend days"; "raise our R value to at least one, bare minimum"):
  DAY TYPE: each box-session is TREND or CHOP by ONE frozen classifier, ORB_TRAIL_L49_20261204's session efficiency
      ratio (code/score.py er): the 1m bars 09:30-16:00 in 5m buckets from 09:30, ER = |last bucket close - first bar
      open| / sum |close_i - close_{i-1}| (close_0 = the 09:30 open), fewer than 30 bars = no type; TREND when ER >=
      ER_THRESHOLD (0.15108..., L-49's design median over 95 sessions, frozen), else CHOP. It reads the whole session
      (hindsight), which is fine after the close. Win rate, P&L, giveback C, capture B and R are shown per type.
  R MULTIPLES: R = the box's configured risk per trade, the "Service mode: .. | SYM | risk=$N/trade" line in force at
      the trade's entry in the conductor's extract (~/reviews/daily_brief/botlogs/DAY/SYM.txt, the box clock UTC; the
      day's first line when the entry is before it), else DEFAULT_R (SPX $5,000, every other box $1,050) with r_src
      default. r_mult = pnl_usd / R. Shown: average R a trade, AVERAGE WINNER R against the 1.0 R target, average
      loser R, payoff = average winner R / |average loser R|; baseline the live trades 11-30..12-04 (BASELINE_R).

Usage:  scoreboard.py DAY [--no-write] [--md PATH]   (score DAY, upsert both CSVs, print the markdown table)
        scoreboard.py --render DAY [--md PATH]        (the table from the CSVs only; no S3)
"""
import csv
import json
import os
import statistics
import sys
import time as _time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import review_kit as RK  # noqa: E402

__version__ = "1.0"
ER_THRESHOLD = 0.15108042207928823   # ORB_TRAIL_L49_20261204: median session ER of its DESIGN block's 95 sessions (frozen)
ER_MIN_BARS = 30
TARGET_R = 1.0                       # the operator, 2026-12-04: "raise our R value to at least one, bare minimum"
DEFAULT_R = {"SPX": 5000.0}          # every other box 1050.0 (the operator's 12-07 sizes) when no risk= line is read
DEFAULT_R_OTHER = 1050.0
ET = ZoneInfo("America/New_York")
STRATS = (("RunawayContinuation", "Runaway"), ("PARK", "PARK"))
SINCE = "2026-12-07"                 # the running totals start the Monday after the cash pause (the operator's goals)
NEAR_EXT_W = 0.05                    # entry within 0.05 W of the running extreme
SWING_K = 3                          # 3 bars each side
FLEET = "FLEET"
SCORE_TRADE_COLS = ["date", "box", "strategy", "mode", "trade_id", "pnl", "win", "es_orig", "es_brk", "near_ext",
                    "c_share", "b_share", "xs_end", "full_move", "orb_w", "note", "r_usd", "r_mult", "r_src", "er",
                    "day_type"]
SCORE_COLS = ["date", "box", "strategy", "mode", "n", "wins", "win_rate", "n_scored", "es_orig_med", "es_brk_med",
              "near_ext_n", "c_med", "b_med", "xs_end_med", "pnl", "n_live", "n_paper", "note", "avg_r", "avg_win_r",
              "avg_loss_r", "payoff", "day_type", "n_trend", "n_chop"]
TRADE_HDR = ",".join(SCORE_TRADE_COLS)
BOX_HDR = ",".join(SCORE_COLS)
# The operator's baselines (2026-12-04): win rate paper 10-27..11-27 ~48%, live 11-30..12-04 2/15; the scores are
# CAPTURE_DECOMP_20261204's medians on its 180 Runaway trades 10-27..12-03 (115/180 trades within 0.05 W of the running extreme; the fire-level count was 74/115).
BASELINE = {"win_paper": 0.48, "win_live": (2, 15), "es_orig": 0.39, "es_brk": 0.62, "near_ext": (115, 180),
            "c_share": 0.54, "b_share": 0.02, "xs_end": 0.03}
# R baseline: the live (cash) Runaway + PARK trades 11-30..12-04, R from each box's risk= line (QQQ $1,050, the equities
# $1,500 to 12-04), measured by this module on 12-04 (15 trades, 2 winners: TSLA +0.40R, QQQ +0.17R; -$2,720.13; 4 on
# trend sessions, 11 on chop).
BASELINE_R = {"n": 15, "wins": 2, "pnl": -2720.13, "avg_r": -0.1514, "avg_win_r": 0.2843, "avg_loss_r": -0.2184,
              "payoff": 1.30, "n_trend": 4, "n_chop": 11}


def reviews_dir():
    return os.environ.get("DTP_REVIEWS_DIR", RK.REVIEWS)


def at(day, h, m):
    y, mo, d = map(int, day.split("-"))
    return datetime(y, mo, d, h, m, tzinfo=ET).timestamp()


def ep_of(s):
    return datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()


def _f(v):
    try:
        return None if v in (None, "") else float(v)
    except (TypeError, ValueError):
        return None


# ── the definitions (CAPTURE_DECOMP decomp.py + quality.py) ───────────────────────────────────────────────────────────
def score_trade(rec, bars, day, now=None):
    """rec: a warehouse trade record; bars: [(start_epoch_s, o, h, l, c, v)] of `day` (any order; RTH). -> dict of
    win / es_orig / es_brk / near_ext / c_share / b_share / xs_end / full_move / orb_w / note (and the study's raw
    terms A B C M ext origin brk ue ux t_break for the parity gate). Scores are None (with note) when unscorable."""
    pnl = _f(rec.get("pnl_usd")) or 0.0
    out = dict(win=1 if pnl > 0 else 0, pnl=pnl, es_orig=None, es_brk=None, near_ext=None, c_share=None,
               b_share=None, xs_end=None, full_move=None, orb_w=None, note="")
    b = sorted(x for x in bars if now is None or x[0] + 60 <= now)      # closed bars only
    if not b:
        out["note"] = "no 1m bars"
        return out
    sg = 1 if str(rec.get("direction") or "").lower() in ("long", "call") else -1
    ue = _f(rec.get("underlying_entry"))
    if not ue:
        out["note"] = "no underlying_entry"
        return out
    te, tx, eod = ep_of(rec["entry_time"]), ep_of(rec["exit_time"]), at(day, 15, 45)
    hi, lo = _f(rec.get("orb_range_high")), _f(rec.get("orb_range_low"))
    if not hi or not lo:                                     # PARK rows carry 0.0: the 09:30-09:34 bars' range
        ob = [x for x in b if at(day, 9, 30) <= x[0] < at(day, 9, 35)]
        if not ob:
            out["note"] = "no ORB bars"
            return out
        hi, lo = max(x[2] for x in ob), min(x[3] for x in ob)
    brk = hi if sg == 1 else lo
    W = hi - lo
    out["orb_w"] = W
    sess = [x for x in b if at(day, 9, 30) <= x[0] and x[0] + 60 <= eod]
    if not sess:
        out["note"] = "no session bars"
        return out
    tb = None
    for x in sess:
        if x[0] >= at(day, 9, 35) and sg * (x[4] - brk) > 0:
            tb = x[0] + 60
            break
    post = [x for x in sess if x[0] >= at(day, 9, 35)]
    if not post:
        out["note"] = "no bars after 09:35"
        return out
    key = (lambda x: x[2]) if sg == 1 else (lambda x: -x[3])
    xb = max(post, key=key)
    ext = xb[2] if sg == 1 else xb[3]
    text = xb[0]
    if sg * (ext - ue) < 0:
        ext, text = ue, te
    pre = [x for x in b if x[0] + 60 <= tx]
    ux = pre[-1][4] if pre else ue
    M = sg * (ext - brk)
    out["full_move"] = M
    run = [x for x in b if at(day, 9, 30) <= x[0] and x[0] + 60 <= te]
    if run and W > 0:
        rx = max(x[2] for x in run) if sg == 1 else min(x[3] for x in run)
        out["near_ext"] = 1 if sg * (rx - ue) <= NEAR_EXT_W * W else 0
    if M <= 0:
        out["note"] = "full move <= 0"
        return out
    A, B = sg * (ue - brk), sg * (ux - ue)
    C = sg * (ext - ux) if text >= tx else 0.0
    out.update(A=A, B=B, C=C, M=M, ext=ext, brk=brk, ue=ue, ux=ux, t_break=tb)
    out["b_share"], out["c_share"] = B / M, C / M
    out["es_brk"] = 1 - A / M
    tbo = tb or te
    pb = [x for x in b if at(day, 9, 30) <= x[0] and x[0] + 60 <= tbo]
    org = None
    for i in range(len(pb) - 4, 2, -1):
        win = pb[i - SWING_K:i + SWING_K + 1]
        if sg == 1 and pb[i][3] <= min(x[3] for x in win):
            org = pb[i][3]
            break
        if sg == -1 and pb[i][2] >= max(x[2] for x in win):
            org = pb[i][2]
            break
    if org is None and pb:
        org = min(x[3] for x in pb) if sg == 1 else max(x[2] for x in pb)
    if org is None or sg * (brk - org) < 0:
        org = brk
    out["origin"] = org
    Mo = sg * (ext - org)
    out["es_orig"] = sg * (ext - ue) / Mo if Mo > 0 else None
    de = sg * (ext - ue)
    out["xs_end"] = B / de if de > 0 else None
    return out


# ── day type (ORB_TRAIL_L49 code/score.py er) and R ────────────────────────────────────────────────────────────────
def session_er(bars, day):
    """L-49's session efficiency ratio of one box-session, or None (fewer than ER_MIN_BARS RTH bars / no path)."""
    b = sorted(x for x in bars if at(day, 9, 30) <= x[0] < at(day, 16, 0))
    if len(b) < ER_MIN_BARS:
        return None
    o930 = at(day, 9, 30)
    five = {}
    for x in b:
        five.setdefault(int((x[0] - o930) // 300), []).append(x)
    closes = [v[-1][4] for _, v in sorted(five.items())]
    op = b[0][1]
    path = sum(abs(c - p) for p, c in zip([op] + closes[:-1], closes))
    return abs(closes[-1] - op) / path if path > 0 else None


def day_type(er):
    return "" if er is None else ("trend" if er >= ER_THRESHOLD else "chop")


def risk_lines(day, botlogs=None):
    """-> {SYM: [(epoch, risk_usd)]} from the day's "Service mode: .. risk=$N/trade" lines (conductor extracts)."""
    import re
    d = os.path.join(botlogs or os.path.join(reviews_dir(), "daily_brief", "botlogs"), str(day))
    out = {}
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return out
    rx = re.compile(r"Service mode: (?:LIVE|PAPER) \| (\w+) \| risk=\$([0-9.,]+)/trade")
    for fn in names:
        if not fn.endswith(".txt"):
            continue
        try:
            for ln in open(os.path.join(d, fn), encoding="utf-8", errors="replace"):
                m = rx.search(ln)
                t = RK._line_epoch(ln) if m else None
                if m and t is not None:
                    out.setdefault(fn[:-4].upper(), []).append((t, float(m.group(2).replace(",", ""))))
        except OSError:
            continue
    return {k: sorted(v) for k, v in out.items()}


def risk_of(sym, te, lines):
    """-> (R in $, source): the line in force at entry epoch te, else the day's first line, else the default."""
    tl = (lines or {}).get(str(sym).upper()) or []
    if tl:
        cur = [r for t, r in tl if t <= te]
        return (cur[-1] if cur else tl[0][1]), "log"
    return DEFAULT_R.get(str(sym).upper(), DEFAULT_R_OTHER), "default"


# ── the warehouse ────────────────────────────────────────────────────────────────────────────────────────────────────
def _ws():
    sys.path.insert(0, RK.OTV5_TESTS)
    import warehouse_source as ws
    return ws


def load_trades(day):
    """-> the day's closed mainline Runaway / PARK records (exit on `day`, ET), and the OTV4TEST drop count."""
    ws = _ws()
    nxt = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
    raw, _meta = ws.load_trades([day, nxt])
    recs, dropped = ws.mainline(raw)
    keep = [r for r in recs if r.get("strategy") in dict(STRATS) and r.get("status") == "closed"
            and r.get("pnl_usd") not in (None, "") and r.get("exit_time") and RK.et_date(r["exit_time"]) == day]
    keep.sort(key=lambda r: (str(r.get("entry_time")), str(r.get("symbol"))))
    return keep, dropped


def load_bars(day, sym, s3=None):
    """raw/candles 1m of one ET day, latest push wins per bar, RTH (09:30-16:00) -> [(start_s, o, h, l, c, v)]."""
    ws = _ws()
    s3 = s3 or ws.client()
    best = {}
    for page in s3.get_paginator("list_objects_v2").paginate(
            Bucket=ws.BUCKET, Prefix="%s/candles/dt=%s/sym=%s/interval=1m/" % (ws.PREFIX, day, sym)):
        for o in page.get("Contents", []) or []:
            try:
                env = json.loads(s3.get_object(Bucket=ws.BUCKET, Key=o["Key"])["Body"].read())
            except Exception:                                    # noqa: BLE001 - a bad object is skipped
                continue
            stamp = str(env.get("pushed_at_utc") or "")
            for r in env.get("record") or []:
                if not isinstance(r, dict) or r.get("interval") not in (None, "1m") or r.get("ts_epoch_ms") is None:
                    continue
                t = int(r["ts_epoch_ms"]) / 1000.0
                if t not in best or stamp >= best[t][0]:
                    best[t] = (stamp, (t, float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]),
                                       float(r.get("volume") or 0.0)))
    return [v for t, (_s, v) in sorted(best.items()) if at(day, 9, 30) <= t < at(day, 16, 0)]


# ── one day ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def _short(strategy):
    return dict(STRATS).get(strategy, strategy)


def trade_rows(day, recs, bars_of, modes=None, now=None, risk=None):
    """recs: warehouse records (closed, exit on day); bars_of(sym) -> bars. -> (rows, left_out) as cash would have
    traded (review_kit.split): PAPER_ON_CASH and AFTER_CAP rows are left out and counted."""
    books = RK.split(recs, sym_key="symbol", modes=modes if modes is not None else RK.Modes())
    rows, left = [], {}
    cache, ers = {}, {}
    for r, bk in zip(recs, books):
        sym = str(r.get("symbol") or "").upper()
        if bk != RK.HEADLINE:
            k = (_short(r.get("strategy")), bk)
            left[k] = left.get(k, 0) + 1
            continue
        if sym not in cache:
            cache[sym] = bars_of(sym)
        s = score_trade(r, cache[sym], day, now=now)
        if sym not in ers:
            ers[sym] = session_er([x for x in cache[sym] if now is None or x[0] + 60 <= now], day)
        r_usd, r_src = risk_of(sym, ep_of(r["entry_time"]), risk)
        rows.append(dict(date=day, box=sym, strategy=_short(r.get("strategy")),
                         mode="paper" if RK.is_paper(r) else "live", trade_id=str(r.get("trade_id") or ""),
                         pnl=s["pnl"], win=s["win"], es_orig=s["es_orig"], es_brk=s["es_brk"],
                         near_ext=s["near_ext"], c_share=s["c_share"], b_share=s["b_share"], xs_end=s["xs_end"],
                         full_move=s["full_move"], orb_w=s["orb_w"], note=s["note"], r_usd=r_usd,
                         r_mult=s["pnl"] / r_usd if r_usd else None, r_src=r_src, er=ers[sym],
                         day_type=day_type(ers[sym])))
    return rows, left


def _med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def agg(rows):
    """-> the aggregate of trade rows (dicts with floats or None)."""
    n = len(rows)
    wins = sum(1 for r in rows if int(r["win"]))
    sc = [r for r in rows if r["es_brk"] is not None]
    ne = [r for r in rows if r["near_ext"] is not None]
    return dict(n=n, wins=wins, win_rate=(wins / n if n else None), n_scored=len(sc),
                es_orig_med=_med([r["es_orig"] for r in rows]), es_brk_med=_med([r["es_brk"] for r in rows]),
                near_ext_n=sum(int(r["near_ext"]) for r in ne), near_ext_of=len(ne),
                c_med=_med([r["c_share"] for r in rows]), b_med=_med([r["b_share"] for r in rows]),
                xs_end_med=_med([r["xs_end"] for r in rows]), pnl=sum(float(r["pnl"]) for r in rows),
                n_live=sum(1 for r in rows if r["mode"] == "live"), n_paper=sum(1 for r in rows if r["mode"] == "paper"),
                **r_agg(rows), n_trend=sum(1 for r in rows if r.get("day_type") == "trend"),
                n_chop=sum(1 for r in rows if r.get("day_type") == "chop"))


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def r_agg(rows):
    rs = [r.get("r_mult") for r in rows if r.get("r_mult") is not None]
    w = [x for r, x in zip(rows, [r.get("r_mult") for r in rows]) if x is not None and int(r["win"])]
    lo = [x for r, x in zip(rows, [r.get("r_mult") for r in rows]) if x is not None and not int(r["win"])]
    aw, al = _mean(w), _mean(lo)
    return dict(avg_r=_mean(rs), avg_win_r=aw, avg_loss_r=al,
                payoff=(aw / abs(al) if aw is not None and al not in (None, 0) else None))


def _mode(a):
    if not a["n"]:
        return "NONE"
    return "LIVE" if not a["n_paper"] else "PAPER" if not a["n_live"] else "MIXED"


def _c(v, nd=4):
    if v is None:
        return ""
    if isinstance(v, float):
        return ("%." + str(nd) + "f") % v
    return str(v)


def _clean(s):
    return str(s or "").replace(",", ";").replace("\n", " ")


def box_lines(day, rows, left=None):
    out = []
    for _full, st in STRATS:
        srows = [r for r in rows if r["strategy"] == st]
        for box in sorted({r["box"] for r in srows}):
            br = [r for r in srows if r["box"] == box]
            out.append(_line(day, box, st, agg(br), "", br[0].get("day_type") or ""))
        a = agg(srows)
        note = "; ".join("%s %d left out" % (k[1], v) for k, v in sorted((left or {}).items()) if k[0] == st)
        out.append(_line(day, FLEET, st, a, note))
    return out


def _line(day, box, st, a, note, dtype=""):
    return ",".join([day, box, st, _mode(a), str(a["n"]), str(a["wins"]), _c(a["win_rate"]), str(a["n_scored"]),
                     _c(a["es_orig_med"]), _c(a["es_brk_med"]), str(a["near_ext_n"]), _c(a["c_med"]), _c(a["b_med"]),
                     _c(a["xs_end_med"]), "%.2f" % a["pnl"], str(a["n_live"]), str(a["n_paper"]), _clean(note),
                     _c(a["avg_r"]), _c(a["avg_win_r"]), _c(a["avg_loss_r"]), _c(a["payoff"]), dtype,
                     str(a["n_trend"]), str(a["n_chop"])])


def trade_lines(rows):
    return [",".join([r["date"], r["box"], r["strategy"], r["mode"], _clean(r["trade_id"]), "%.2f" % r["pnl"],
                      str(r["win"]), _c(r["es_orig"], 6), _c(r["es_brk"], 6), _c(r["near_ext"]), _c(r["c_share"], 6),
                      _c(r["b_share"], 6), _c(r["xs_end"], 6), _c(r["full_move"], 6), _c(r["orb_w"], 6),
                      _clean(r["note"]), _c(r.get("r_usd"), 2), _c(r.get("r_mult"), 6), r.get("r_src") or "",
                      _c(r.get("er"), 6), r.get("day_type") or ""]) for r in rows]


def write(day, rows, left=None, root=None):
    root = root or reviews_dir()
    os.makedirs(root, exist_ok=True)
    RK.upsert(os.path.join(root, "scoreboard_trades.csv"), day, TRADE_HDR, trade_lines(rows))
    RK.upsert(os.path.join(root, "scoreboard.csv"), day, BOX_HDR, box_lines(day, rows, left))


def run(day, write_csv=True, root=None, now=None):
    """Score DAY from the warehouse; upsert both CSVs. -> (rows, left_out)."""
    day = RK._day(day)
    recs, _dropped = load_trades(day)
    ws = _ws()
    s3 = ws.client() if recs else None
    rows, left = trade_rows(day, recs, lambda sym: load_bars(day, sym, s3=s3), modes=RK.box_modes(day),
                            now=now if now is not None else _time.time(), risk=risk_lines(day))
    if write_csv:
        write(day, rows, left, root)
    return rows, left


# ── reading back + the table ─────────────────────────────────────────────────────────────────────────────────────────
def read_trades(root=None):
    p = os.path.join(root or reviews_dir(), "scoreboard_trades.csv")
    if not os.path.exists(p):
        return []
    out = []
    for r in csv.DictReader(open(p, encoding="utf-8", newline="")):
        d = dict(r)
        for k in ("pnl", "es_orig", "es_brk", "c_share", "b_share", "xs_end", "full_move", "orb_w", "r_usd", "r_mult",
                  "er"):
            d[k] = _f(d.get(k))
        d["near_ext"] = None if d.get("near_ext") in (None, "") else int(float(d["near_ext"]))
        d["win"] = int(float(d.get("win") or 0))
        out.append(d)
    return out


def scored_days(root=None):
    p = os.path.join(root or reviews_dir(), "scoreboard.csv")
    if not os.path.exists(p):
        return set()
    return {r["date"] for r in csv.DictReader(open(p, encoding="utf-8", newline="")) if r.get("box") == FLEET}


def _pct(v):
    return "–" if v is None else "%.0f%%" % (100 * v)


def _sc(v):
    return "–" if v is None else "%.2f" % v


def _wr(a):
    return "–" if not a["n"] else "%s (%d/%d)" % (_pct(a["win_rate"]), a["wins"], a["n"])


def _ne(a):
    return "–" if not a["near_ext_of"] else "%d/%d" % (a["near_ext_n"], a["near_ext_of"])


FLEET_HEAD = ["Strategy", "Period", "Mode", "n", "Win rate", "Entry (origin)", "Entry (break)", "At run. extreme",
              "Giveback C", "Capture B", "Exit XS"]
BOX_HEAD = ["Box", "Strategy", "Mode", "Day", "Today win", "Entry o/b", "C / B / XS", "Since %s win" % SINCE[5:],
            "Entry o", "C / XS"]


def table_rows(day, root=None):
    """-> (fleet rows, box rows, notes) for DAY from the CSVs (header rows first). Never reads S3."""
    day = RK._day(day)
    allr = read_trades(root)
    today = [r for r in allr if r["date"] == day]
    since = [r for r in allr if SINCE <= r["date"] <= day]
    fleet = [FLEET_HEAD]
    for _full, st in STRATS:
        t_ = [r for r in today if r["strategy"] == st]
        s_ = [r for r in since if r["strategy"] == st]
        periods = [("today", t_)] + ([("since " + SINCE[5:], s_)] if day >= SINCE else [])
        for lab, rs in periods:
            modes = [("all", rs)] + ([(m, [r for r in rs if r["mode"] == m]) for m in ("live", "paper")]
                                     if {r["mode"] for r in rs} == {"live", "paper"} else [])
            if not rs:
                fleet.append([st, lab, "–", "0", "–", "–", "–", "–", "–", "–", "–"])
                continue
            for m, mr in modes:
                a = agg(mr)
                lab_m = m if m != "all" else ("live" if not a["n_paper"] else "paper" if not a["n_live"] else "all")
                fleet.append([st, lab, lab_m, str(a["n"]), _wr(a), _sc(a["es_orig_med"]), _sc(a["es_brk_med"]),
                              _ne(a), _pct(a["c_med"]), _pct(a["b_med"]), _sc(a["xs_end_med"])])
    B = BASELINE
    fleet.append(["baseline", "Runaway study", "paper / live", "180",
                  "%s paper / %s live (%d/%d)" % (_pct(B["win_paper"]), _pct(B["win_live"][0] / B["win_live"][1]),
                                                  B["win_live"][0], B["win_live"][1]),
                  _sc(B["es_orig"]), _sc(B["es_brk"]), "%d/%d" % B["near_ext"], _pct(B["c_share"]),
                  _pct(B["b_share"]), _sc(B["xs_end"])])
    boxes = [BOX_HEAD]
    keys = sorted({(r["box"], r["strategy"]) for r in today} | {(r["box"], r["strategy"]) for r in since},
                  key=lambda k: (k[1] != "Runaway", k[0]))
    for box, st in keys:
        t = agg([r for r in today if r["box"] == box and r["strategy"] == st])
        s = agg([r for r in since if r["box"] == box and r["strategy"] == st])
        td = sorted({r.get("day_type") or "–" for r in today if r["box"] == box})
        boxes.append([box, st, _mode(t).lower() if t["n"] else _mode(s).lower(), "/".join(td) or "–", _wr(t),
                      "–" if not t["n"] else "%s / %s" % (_sc(t["es_orig_med"]), _sc(t["es_brk_med"])),
                      "–" if not t["n"] else "%s / %s / %s" % (_pct(t["c_med"]), _pct(t["b_med"]), _sc(t["xs_end_med"])),
                      _wr(s) if day >= SINCE else "–", _sc(s["es_orig_med"]) if s["n"] else "–",
                      "%s / %s" % (_pct(s["c_med"]), _sc(s["xs_end_med"])) if s["n"] else "–"])
    notes = []
    if not today:
        notes.append("No closed Runaway or PARK trade on %s." % day)
    elif not [r for r in today if r["strategy"] == "Runaway"]:
        notes.append("No Runaway trade on %s." % day)
    uns = [r for r in today if r["es_brk"] is None]
    if uns:
        notes.append("%d trade(s) in the win rate without scores: %s." % (
            len(uns), "; ".join("%s %s (%s)" % (r["box"], r["strategy"], r["note"] or "no score") for r in uns)))
    if day < SINCE:
        notes.append("Running totals start %s." % SINCE)
    return fleet, boxes, notes


TYPE_HEAD = ["Strategy", "Period", "Day type", "n", "Win rate", "P&L (mark)", "Giveback C", "Capture B", "Avg R",
             "Avg winner R (target %.1f)" % TARGET_R, "Avg loser R", "Payoff"]


def _r(v):
    return "–" if v is None else "%+.2fR" % v


def _money(v):
    return "%s$%s" % ("-" if v < 0 else "+", format(abs(v), ",.0f"))


def type_rows(day, root=None):
    """-> rows (header first): per strategy and period, all / trend / chop: win rate, P&L, C, B and R (avg, winners
    against the 1.0 R target, losers, payoff); then the live 11-30..12-04 R baseline. From the CSV; no S3."""
    day = RK._day(day)
    allr = read_trades(root)
    today = [r for r in allr if r["date"] == day]
    since = [r for r in allr if SINCE <= r["date"] <= day]
    out = [TYPE_HEAD]
    for _full, st in STRATS:
        for lab, rs in [("today", [r for r in today if r["strategy"] == st])] + (
                [("since " + SINCE[5:], [r for r in since if r["strategy"] == st])] if day >= SINCE else []):
            if not rs:
                continue
            for dt_ in ("all", "trend", "chop"):
                sub = rs if dt_ == "all" else [r for r in rs if r.get("day_type") == dt_]
                if dt_ != "all" and not sub:
                    out.append([st, lab, dt_, "0", "–", "–", "–", "–", "–", "–", "–", "–"])
                    continue
                a = agg(sub)
                aw = a["avg_win_r"]
                out.append([st, lab, dt_, str(a["n"]), _wr(a), _money(a["pnl"]), _pct(a["c_med"]), _pct(a["b_med"]),
                            _r(a["avg_r"]), "–" if aw is None else "%s %s" % (_r(aw), "≥ target" if aw >= TARGET_R
                                                                              else "below"),
                            _r(a["avg_loss_r"]), _sc(a["payoff"])])
    BR = BASELINE_R
    out.append(["baseline", "live 11-30..12-04", "all", str(BR["n"]), "13% (2/15)", _money(BR["pnl"]), "–", "–", _r(BR["avg_r"]),
                "%s below" % _r(BR["avg_win_r"]), _r(BR["avg_loss_r"]), _sc(BR["payoff"])])
    return out


def render_md(day, root=None):
    day = RK._day(day)
    if day not in scored_days(root):
        return "## Scoreboard — %s\n\nNOT MEASURED (no scoreboard rows for %s: run tools/scoreboard.py %s)\n" % (
            day, day, day)
    fleet, boxes, notes = table_rows(day, root)

    def md(rows):
        return "\n".join(["| " + " | ".join(rows[0]) + " |", "|" + "---|" * len(rows[0])]
                         + ["| " + " | ".join(r) + " |" for r in rows[1:]])
    out = ["## Scoreboard — %s (win rate, entry, giveback; as cash would have traded)" % day, "", md(fleet), ""]
    if len(boxes) > 1:
        out += [md(boxes), ""]
    out += [md(type_rows(day, root)), ""]
    out += ["Day type: trend when the box-session efficiency ratio (5m bars, whole session) >= %.3f (ORB_TRAIL_L49's "
            "design median, frozen), else chop. R = the box's risk per trade (its risk=$ line); R multiple = P&L at "
            "the mark / R; target: average winner >= %.1fR." % (ER_THRESHOLD, TARGET_R)]
    out += ["Win = pnl > 0. Entry = 1 - (entry - START)/(END - START), START = leg origin / ORB break, END = session "
            "extreme to 15:45 (1 = the start). Giveback C = share of the full move left after the exit; capture B = "
            "share taken; exit XS = (exit - entry)/(END - entry). Medians. Definitions: CAPTURE_DECOMP_20261204."]
    out += notes
    return "\n".join(out) + "\n"


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    md_path = None
    if "--md" in a:
        i = a.index("--md")
        md_path = a[i + 1]
        del a[i:i + 2]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if a else 2
    if a[0] == "--render" and len(a) == 2:
        day = RK._day(a[1])
    else:
        day = RK._day(a[0])
        rows, left = run(day, write_csv="--no-write" not in a)
        print("%s: %d scored trade(s) (%s)%s" % (day, len(rows), ", ".join(
            "%s %d" % (st, sum(1 for r in rows if r["strategy"] == st)) for _f2, st in STRATS),
            ("; left out: %s" % left) if left else ""))
        if "--no-write" in a:
            return 0
    text = render_md(day)
    if md_path:
        with open(md_path, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
