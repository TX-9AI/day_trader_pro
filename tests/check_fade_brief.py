#!/usr/bin/env python3
"""
day_trader_pro/tests/check_fade_brief.py  v1.1
v1.1  2027-01-01  dtp r641 / BRIEF.15 — RE-POINTED, SAME CHECKS: fade_view v1.1's marker adds one L-143f verdict line per
      candidate under the gate line, so MARKER (FB2, and FB5 / FB6 through it) carries the fixture's three lines (PI2
      PASS rv_iv 1.109, PI1 TAKE gap_fill 0.62, G7 PASS PB_O 0.88). Nothing dropped or weakened; the verdicts' own
      gate is tests/check_fade_verdicts.py.
v1.0  2026-12-30  dtp r640 / BRIEF.14 (control's half of OTV5 r246 FADE.3). FADE, the 15:45 trend fade, is paper-traded on
      the SPX box (box flag fade = paper_only) and the operator will judge it from the daily recap charts. config v0.6.0
      PAPER_SETUPS / paper_setup_on, NEW tools/fade_view.py v1.0, tools/daily_brief.py v1.15, tools/scoreboard_weekly.py
      v1.1. No S3, no box, no real journal: fixture rows, a scratch journal, stubbed loaders; FB5-FB8 run the REAL
      daily_brief (compute, chart, build to a scratch PDF) under its own venv (SKIP, said, when this host has none).
  FB1  config: PAPER_SETUPS == {"FADE": ("SPX", "2026-12-31")}; paper_setup_on FADE False on 12-30, True on 12-31 and
       later; FADE is never a live setup (LIVE_SETUPS, setups_on); fade_view imports nothing outside the stdlib
  FB2  the marker text: PAPER, the side and both strikes, the debit as % of width, SPX 15:44 vs the prior close, the
       16:00 settlement and the P&L, and the gate line of the L-143f prereg record (gap_pts + gap_go, snap_pts +
       snap_sig, gap_fill %, rv vs iv_em + rv_iv, PB_O, debit + debit_pct; n/a for a missing value); the notes' gate
       and settle_rec JSON both read; the prior close from the record's prior_close when there is no DECISION line
  FB3  the day's FADE line: a booked trade; TAKE with no row; TAKE refused by the paper fill; DECLINE with its reason
       and gate; NO PLAN with its reason; no DECISION line; a half day
  FB4  the bot-log read: the journal copy (only lines naming the day), else the extract (an extract with no [fade] line
       is named), else said missing; an older
       day (FADE off, no row) -> None
  FB5  the REAL chart: the SPX chart carries the marker text and the FADE legend entry; QQQ's chart (no fade) none
  FB6  the REAL compute / build on 2026-12-31: the FADE row is in no book (not in the trades, the paper-on-cash rows or
       the cash re-scale), the day total is the cash trade's alone, page one carries "FADE — PAPER (beside, not in the
       day total)" with its P&L and the FADE line, the SPX block the FADE (PAPER) table row; facts() carries "fade"
  FB7  the REAL build, no FADE trade: a DECLINE day says "DECLINE: stale leg", a day with no journal says "no FADE
       decision line in the day's log", a half day says "half day: FADE does not trade"
  FB8  an older day (2026-12-29, before FADE's first day): no "FADE" anywhere in the brief, compute's "fade" None, no
       "fade" key in facts()
  FB9  the weekly scoreboard: FADE only in PAPER ("FADE paper (SPX only)") and its own proposal line, never a LIVE book
       (a FADE row marked cash included); a week before FADE's first day renders byte-identical with or without FADE
       rows in the files
"""
import csv
import gzip
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tools"))
BRIEF_PY = "/home/ubuntu/venvs/daily_brief/bin/python"
FAILS, RAN = [], []

GATE = {"day": "2026-12-31", "prior_close": 6890.0, "spx1544": 6915.2, "d": 1, "side": "P", "K_long": 6900,
        "K_short": 6885, "debit": 4.3, "debit_pct": 0.2867, "gap_pts": 12.3, "gap_go": 0.45, "snap_pts": 8.1,
        "snap_sig": 1.3, "gap_fill": 0.62, "rv": 0.142, "iv_em": 0.128, "rv_iv": 1.109, "PB_O": 0.88,
        "put_mids_1545": {"6900": 9.0, "6885": 4.9}, "schema_version": 1, "source": {"quotes": "quote_series"},
        "na": {"spy_VOLDAY": "no SPY 1m"}}
SREC = {"settle": 6889.5, "payoff": 9.88, "pnl": 558.0, "ev_usd": 554.44, "win": 1, "z_real": -1.2, "mid1555": 9.6,
        "trade_settle_px": 6890.12, "trade_settle_src": "official"}
NOTES = ("fade_rule=fade_1545_v1 variant=A | paper_only (FADE.3 r246) | PUT 6900/6885 debit 4.30 (long ask 9.1 - short "
         "bid 4.8 at 15:45:00) | settle official 6890.12 payoff 9.88 | gate %s | settle_rec %s"
         % (json.dumps(GATE, separators=(",", ":")), json.dumps(SREC, separators=(",", ":"))))
ROW = {"trade_id": "FADE-20261231-SPX", "symbol": "SPX", "strategy": "FADE", "paper_trade": 1, "setup_type": "fade_put",
       "option_side": "put", "direction": "short", "strike": 6900.0, "long_strike": 6900.0, "short_strike": 6885.0,
       "spread_width": 15.0, "contracts": 1, "entry_premium": 4.30, "net_debit": 4.30, "exit_premium": 9.88,
       "pnl_usd": 558.0, "underlying_entry": 6915.2, "expiry": "2026-12-31", "exit_reason": "fade_settled_official",
       "entry_time": "2026-12-31T20:45:00+00:00", "exit_time": "2026-12-31T21:00:00+00:00", "notes": NOTES}
TAKE = "[fade] DECISION 2026-12-31 TAKE PUT 6900/6885 debit 4.30 spx1544 6915.20 prior 6890.00 gate=" + json.dumps(
    GATE, separators=(",", ":"))
MARKER = ["FADE · PAPER (15:45 → 16:00 settle)",
          "PUT spread 6900/6885 · debit 4.30 = 29% of width (implied odds)",
          "SPX 15:44 6,915.20 vs prior close 6,890.00 (+25.20)",
          "16:00 settle 6,890.12 (official close) · payoff 9.88 · P&L +$558.00 PAPER",
          "gap +12.3 (go 0.45) · snap +8.1 (1.30σ) · gap fill 62% · rv 0.142 vs IV 0.128 (rv/iv 1.11) · %B 0.88 · "
          "debit 4.30 (29% of width)",
          "L-143f PI2 RV≥IV: PASS (skip) · rv_iv 1.109 ≥ 1.0",          # v1.1 (r641): one verdict line per candidate
          "L-143f PI1 gap filled: TAKE · gap_fill 0.62 < 0.999",
          "L-143f G7 %B: PASS (skip) · PB_O 0.88 ≥ 0.7339"]


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg}")
    if not ok:
        FAILS.append(n)


def jline(day, hhmmss_et, msg, off="-05:00"):
    return f"{day}T{hhmmss_et}{off} ip-172-31-33-112 optionsbot[688]: {day} 20:45:06 [INFO ] strategy.fade: {msg}\n"


def write_journal(base, day, msgs, sym="SPX"):
    d = os.path.join(base, day)
    os.makedirs(d, exist_ok=True)
    with gzip.open(os.path.join(d, f"{sym}.journal.gz"), "wt", encoding="utf-8") as fh:
        fh.write(f"{day}T09:15:18-05:00 ip-1 systemd[1]: Started optionsbot.service.\n")
        for m in msgs:
            fh.write(jline(day, "15:45:06", m))


# ── the REAL brief under its venv ───────────────────────────────────────────────────────────────────────────────────
PROBE = r'''
import sys, json, gzip, os, datetime as dt
sys.path.insert(0, TOOLS)
import daily_brief as DB
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
STORY, LABELS = [], {}
class Meta:
    listed, read, bad = 1, 1, 0
def bars_for(day, base=6900.0):
    d0 = dt.datetime.fromisoformat(day).replace(hour=9, minute=30, tzinfo=ET)
    import math
    return [(d0 + dt.timedelta(minutes=i), base + 8 * math.sin(i / 40), base + 1 + 8 * math.sin(i / 40),
             base - 1 + 8 * math.sin(i / 40), base + 0.2 + 8 * math.sin(i / 40), 0.0) for i in range(390)]
def mk(r, day, book):
    r = dict(r); r["_day"] = day; r["_book"] = book
    r["_in"] = DB.to_et(r.get("entry_time")); r["_out"] = DB.to_et(r.get("exit_time"))
    r["_fee"] = 2.0; r["_open"] = False; r["_pnl"] = float(r["pnl_usd"]); return r
RUN = {"trade_id": "LIVE-1", "symbol": "SPX", "strategy": "RunawayContinuation", "paper_trade": 0, "option_side": "call",
       "direction": "long", "strike": 6905, "expiry": None, "contracts": 1, "entry_premium": 12.0, "exit_premium": 15.0,
       "pnl_usd": 300.0, "underlying_entry": 6905.0, "exit_reason": "trail", "entry_time": None, "exit_time": None}
def rows_for(day, with_run, with_fade):
    out = []
    if with_run:
        r = dict(RUN, expiry=day, entry_time=day + "T15:00:00+00:00", exit_time=day + "T15:20:00+00:00")
        out.append(mk(r, day, DB.RK.HEADLINE))
    if with_fade:
        out.append(mk(dict(ROW), day, DB.RK.PAPER_ON_CASH))
    return out
CUR = {}
DB.load_day_trades = lambda day: (CUR["rows"], Meta(), {})
DB.load_bars = lambda day, syms, s3=None: ({s: bars_for(day, 6900.0 if s == "SPX" else 600.0) for s in syms},
                                           {s: {"bars": 390, "objects": 1} for s in syms})
DB.load_proxy_volume = lambda day, sym, s3=None: {}
DB.fleet_roster = lambda day, traded=(): (["SPX", "QQQ"], "stub roster")
DB.NTW.explain = lambda day, s, bars=None: {"sym": s, "lines": ["Why no trade: stub."], "determined": True,
                                            "source": "stub", "marks": [], "setups": []}
DB.NTW.BOTLOG_DIR = BOTLOGS
DB.would_pop = lambda day: []
DB.scoreboard_block = lambda day: []
DB.cash_books_rows = lambda day, trades_dir=None: []
DB.runaway_watch_score = lambda day, trades_dir=None: (None, None, "stub")
DB.schedule = lambda now=None: (None, "stub")
DB.lead_progress = lambda day, ledger=None, now=None: (None, "stub")
DB.recommendations = lambda day, ledger=None, now=None: (None, "stub")
_close = DB.plt.close
def cap_close(fig):
    try:
        ttl = fig.axes[0].get_title(loc="left")
        lg = fig.axes[0].get_legend()
        LABELS.setdefault(CUR["day"], []).append({"title": ttl, "texts": [t.get_text() for t in fig.axes[0].texts],
                                                  "legend": [t.get_text() for t in lg.get_texts()] if lg else []})
    except Exception as e:
        LABELS.setdefault(CUR["day"], []).append({"err": repr(e)})
    _close(fig)
DB.plt.close = cap_close
class Cap(DB.SimpleDocTemplate):
    def build(self, flow, **k):
        STORY.extend(flow)
        return super().build(flow, **k)
DB.SimpleDocTemplate = Cap
def cell(c):
    if isinstance(c, (list, tuple)):
        return " ".join(cell(x) for x in c)
    return c.getPlainText() if hasattr(c, "getPlainText") else str(c)
def texts(fl):
    out = []
    for f in fl:
        if hasattr(f, "_content"):
            out += texts(f._content)
        elif hasattr(f, "_cellvalues"):
            for row in f._cellvalues:
                out.append(" | ".join(cell(c) for c in row))
        elif hasattr(f, "getPlainText"):
            out.append(f.getPlainText())
    return out
res = {}
for day, run, fade in SCEN:
    CUR.update(day=day, rows=rows_for(day, run, fade))
    del STORY[:]
    c = DB.compute(day)
    fa = DB.facts(day)
    DB.build(day, None, OUT)
    res[day] = {"trades": [r["trade_id"] for r in c["trades"]], "poc": [r["trade_id"] for r in c["paper_on_cash"]],
                "cash": [x[0]["trade_id"] for x in c["cash_rows"]], "tot_p": c["tot_p"],
                "fade": None if c["fade"] is None else {"status": c["fade"]["status"],
                                                         "rows": [r["trade_id"] for r in c["fade"]["rows"]]},
                "facts_fade": fa.get("fade"), "cash_strats": list(DB.cash_strategies(day)),
                "story": texts(STORY), "charts": LABELS.get(day, [])}
print(json.dumps(res, default=str))
'''


def brief_probe(scen, botlogs):
    tmp = tempfile.mkdtemp(prefix="check_fade_brief_")
    script = os.path.join(tmp, "p.py")
    with open(script, "w", encoding="utf-8") as fh:
        fh.write("TOOLS = %r\nBOTLOGS = %r\nOUT = %r\nSCEN = %r\nROW = %r\n" % (
            os.path.join(REPO, "tools"), botlogs, os.path.join(tmp, "out"), scen, ROW) + PROBE)
    pr = subprocess.run([BRIEF_PY, script], capture_output=True, text=True, timeout=600, cwd=tmp,
                        env=dict(os.environ, MPLCONFIGDIR=os.path.join(tmp, "mpl")))
    if pr.returncode != 0 or not pr.stdout.strip():
        return {"err": pr.stderr[-600:]}
    return json.loads(pr.stdout.strip().splitlines()[-1])


def fb9():
    import scoreboard_weekly as SW
    tmp = tempfile.mkdtemp(prefix="check_fade_brief_sw_")
    cols = ["sym", "trade_id", "strategy", "direction", "contracts", "entry_premium", "exit_premium", "pnl_usd",
            "entry_time", "exit_time", "exit_reason", "fee", "paper_trade", "after_cap"]

    def write(folder, day, rows):
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, day + ".csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            for r in rows:
                w.writerow({k: r.get(k, "") for k in cols})

    def run_row(day, tid, pnl):
        return {"sym": "SPX", "trade_id": tid, "strategy": "RunawayContinuation", "pnl_usd": pnl, "fee": 2,
                "paper_trade": 0, "after_cap": 0, "entry_time": day + "T15:00:00+00:00"}

    def fade_row(day, tid, pnl, paper=1):
        return {"sym": "SPX", "trade_id": tid, "strategy": "FADE", "pnl_usd": pnl, "fee": 2, "paper_trade": paper,
                "after_cap": 0, "entry_time": day + "T20:45:00+00:00"}
    a, b = os.path.join(tmp, "with"), os.path.join(tmp, "without")
    days_old = ["2026-12-21", "2026-12-22", "2026-12-23"]
    for d in days_old:
        write(a, d, [run_row(d, "R" + d, 100), fade_row(d, "F" + d, 50)])
        write(b, d, [run_row(d, "R" + d, 100)])
    for d in ("2027-01-04", "2027-01-05"):
        write(a, d, [run_row(d, "R" + d, 100), fade_row(d, "F" + d, 558, paper=1)])
    write(a, "2027-01-06", [fade_row("2027-01-06", "FX", -430, paper=0)])         # a FADE row marked cash: still paper
    q, ld = os.path.join(tmp, "q.md"), os.path.join(tmp, "leads.tsv")
    md_a = SW.render_md(SW.score("2026-12-25", a, ld, q))
    md_b = SW.render_md(SW.score("2026-12-25", b, ld, q))
    sc = SW.score("2027-01-08", a, ld, q)
    md = SW.render_md(sc)
    live_part = md.split("### LIVE (cash)", 1)[-1].split("### PAPER", 1)[0]
    paper_part = md.split("### PAPER", 1)[-1].split("### FORWARD", 1)[0]
    props = md.split("### PROPOSALS", 1)[-1]
    fp = [p for p in sc["paper"] if p["setup"] == "FADE"]
    ok = (md_a == md_b and "FADE" not in md_a
          and not any(b_["setup"] == "FADE" for b_ in sc["live"]) and "FADE" not in live_part
          and len(fp) == 1 and fp[0]["cum"]["n"] == 3 and fp[0].get("paper_only") is True
          and "| FADE paper (SPX only) | week " in paper_part and "| FADE paper (SPX only) | since " in paper_part
          and "· FADE paper" not in paper_part
          and re.search(r"- \*\*FADE \(paper, SPX only\): (KEEP|CHANGE|CUT)\*\*", props) is not None
          and "FADE (live)" not in props and "FADE (paper fleet)" not in props
          and [b_["cum"]["n"] for b_ in sc["live"] if b_["sym"] == "SPX" and b_["setup"] == "RunawayContinuation"]
          == [len(days_old) + 2])
    ck("FB9", ok, "old weeks identical %s; FADE paper rows %r; live FADE %r" % (
        md_a == md_b, [(p["setup"], p["cum"]["n"]) for p in fp], [b_ for b_ in sc["live"] if b_["setup"] == "FADE"]))


def main():
    import config as C
    on = getattr(C, "paper_setup_on", None)
    ok1 = (getattr(C, "PAPER_SETUPS", None) == {"FADE": ("SPX", "2026-12-31")} and on is not None
           and on("FADE", "2026-12-30") is False and on("FADE", "2026-12-31") is True and on("FADE", "2027-03-01")
           and not on("PARK", "2027-01-04") and "FADE" not in C.LIVE_SETUPS and "FADE" not in C.setups_on("2027-01-04")
           and "FADE" not in C.setups_on(None))
    src = open(os.path.join(REPO, "tools", "fade_view.py"), encoding="utf-8").read()
    imps = set(re.findall(r"^\s*(?:import|from)\s+(\w+)", src, re.M))
    ck("FB1", ok1 and imps <= {"__future__", "gzip", "json", "os", "re"},
       "PAPER_SETUPS %r imports %r" % (getattr(C, "PAPER_SETUPS", None), sorted(imps)))

    import fade_view as FV
    dec = FV.parse_decision(TAKE)
    got = FV.marker_text(ROW, dec).split("\n")
    g2 = FV.gate_line({"gap_pts": -3.24, "gap_go": None, "snap_pts": None, "snap_sig": None, "gap_fill": None,
                       "rv": 0.2, "iv_em": None, "rv_iv": None, "PB_O": None, "debit": None, "debit_pct": None,
                       "na": {"iv_em": "no 09:35 straddle"}})
    g3 = FV.gate_line({"gap_go": "go"})
    nt = FV.parse_notes(NOTES)
    nodec = FV.marker_text(dict(ROW, notes=NOTES.split(" | gate ")[0]), None).split("\n")
    ck("FB2", got == MARKER and g2 == "gap −3.2 (go n/a) · snap n/a (n/aσ) · gap fill n/a · rv 0.200 vs IV n/a (rv/iv "
       "n/a) · %B n/a · debit n/a (n/a of width)" and g3.startswith("gap n/a (go go) · ") and nt.get("gate") == GATE and nt.get("settle_rec") == SREC
       and dec.get("prior") == 6890.0 and dec.get("gate") == GATE
       and nodec[2] == "SPX 15:44 6,915.20 vs prior close n/a (no DECISION line)"
       and nodec[4] == "gate features: not recorded"
       and FV.marker_text(dict(ROW, underlying_entry=None), None).split("\n")[2] == MARKER[2],
       "got %r / %r / %r / %r" % (got if got != MARKER else "ok", g2, g3, nodec))

    D = "2026-12-31"
    s_row = FV.status_line(D, [ROW], [TAKE], "SPX.journal.gz", False)
    s_take = FV.status_line(D, [], [TAKE], "SPX.journal.gz", False)
    s_nf = FV.status_line(D, [], [TAKE, "[fade] 2026-12-31 NOT FILLED (debit above limit) - no trade today"],
                          "SPX.journal.gz", False)
    s_dec = FV.status_line(D, [], ['[fade] DECISION 2026-12-31 DECLINE stale leg gate={"gap_pts":-3.2}'], "j", False)
    s_np = FV.status_line(D, [], ["[fade] DECISION 2026-12-31 NO PLAN no SPX 15:44 bar"], "j", False)
    s_none = FV.status_line(D, [], [], "SPX.journal.gz", False)
    s_half = FV.status_line("2027-11-26", [], [], "half day", True)
    H = "FADE (PAPER, SPX 15:45 trend fade): "
    ok3 = (s_row.startswith(H + "PUT spread 6900/6885 bought at 4.30 debit at 15:45; SPX 15:44 6,915.20 vs prior close "
                            "6,890.00 (+25.20); settled at 6,890.12 (official close) → payoff 9.88, P&L +$558.00 "
                            "(paper, never in the cash figures).")
           and s_take == H + "no trade booked — the 15:45 decision was TAKE PUT 6900/6885 debit 4.30, but no FADE trade "
                             "row reached the warehouse. Gate at 15:44: " + MARKER[4] + "."
           and "but the paper fill refused it (debit above limit)." in s_nf
           and s_dec.startswith(H + "no trade — DECLINE: stale leg (the bot's 15:45 decision). Gate at 15:44: gap −3.2")
           and s_np == H + "no trade — NO PLAN: no SPX 15:44 bar (the bot's 15:45 decision)."
           and s_none == H + "no trade — no FADE decision line in the day's log (SPX.journal.gz)."
           and s_half == H + "half day: FADE does not trade (13:00 ET close).")
    ck("FB3", ok3, "\n        ".join([s_row, s_take, s_nf, s_dec, s_np, s_none, s_half]) if not ok3 else "")

    base = tempfile.mkdtemp(prefix="check_fade_brief_logs_")
    write_journal(base, D, [TAKE, "[fade] DECISION 2026-12-30 DECLINE equal",
                            "[fade] PAPER SETTLED 2026-12-31: 6900/6885 PUT debit 4.30, SPX official 6890.12 -> payoff "
                            "9.88, pnl $+558.00 settle={}"])
    l1, s1 = FV.read_lines(D, "SPX", base)
    os.makedirs(os.path.join(base, "2027-01-05"))
    with open(os.path.join(base, "2027-01-05", "SPX.txt"), "w", encoding="utf-8") as fh:
        fh.write("2027-01-05 20:45:06 [INFO ] strategy.fade: [fade] DECISION 2027-01-05 NO PLAN no prior-session close "
                 "bar\n")
    l2, s2 = FV.read_lines("2027-01-05", "SPX", base)
    l3, s3 = FV.read_lines("2027-01-06", "SPX", base)
    os.makedirs(os.path.join(base, "2027-01-07"))
    with open(os.path.join(base, "2027-01-07", "SPX.txt"), "w", encoding="utf-8") as fh:
        fh.write("2027-01-07 14:15:24 [INFO ] __main__: Service mode: LIVE | SPX\n")
    l5, s5 = FV.read_lines("2027-01-07", "SPX", base)
    ok4 = (len(l1) == 2 and l1[0] == TAKE and s1 == "SPX.journal.gz"
           and l2 == ["[fade] DECISION 2027-01-05 NO PLAN no prior-session close bar"] and s2 == "SPX.txt"
           and l3 == [] and s3 == "no SPX.journal.gz; no SPX.txt"
           and l5 == [] and s5 == "no SPX.journal.gz; SPX.txt has no [fade] line"
           and FV.fade_day("2026-12-29", [], False, False, base) is None
           and FV.fade_day(D, [ROW], True, False, base)["decision"]["verdict"] == "TAKE")
    ck("FB4", ok4, "%r %r / %r %r / %r %r" % (l1, s1, l2, s2, l3, s3))

    if not os.path.exists(BRIEF_PY):
        for n in ("FB5", "FB6", "FB7", "FB8"):
            ck(n, True, "SKIP - no daily brief venv on this host")
    else:
        bl = tempfile.mkdtemp(prefix="check_fade_brief_bl_")
        write_journal(bl, D, [TAKE])
        write_journal(bl, "2027-01-04", ['[fade] DECISION 2027-01-04 DECLINE stale leg gate={"gap_pts":-3.2}'])
        scen = [(D, True, True), ("2027-01-04", False, False), ("2027-01-05", True, False), ("2027-11-26", False, False),
                ("2026-12-29", True, False)]
        got = brief_probe(scen, bl)
        if "err" in got:
            for n in ("FB5", "FB6", "FB7", "FB8"):
                ck(n, False, "probe failed: %s" % got["err"])
        else:
            a = got[D]
            spx = [c for c in a["charts"] if c.get("title", "").startswith("SPX")]
            qqq = [c for c in a["charts"] if c.get("title", "").startswith("QQQ")]
            mk = "\n".join(MARKER)
            ck("FB5", len(spx) == 1 and mk in spx[0]["texts"] and "long 6900P" in spx[0]["texts"]
               and "short 6885P" in spx[0]["texts"] and "FADE paper: 15:45 entry, 16:00 settle" in spx[0]["legend"]
               and len(qqq) == 1 and not any("FADE" in t for t in qqq[0]["texts"] + qqq[0]["legend"]),
               "SPX %r QQQ %r" % (spx, qqq) if not spx or mk not in spx[0].get("texts", []) else "")
            story = a["story"]
            tot = [s for s in story if s.startswith("Day total |")]
            frow = [s for s in story if s.startswith("FADE — PAPER (beside, not in the day total) |")]
            ttab = [s for s in story if s.startswith("F1 | FADE (PAPER) | PUT spread 6900/6885 0DTE | 1 | 15:45:00 @ "
                                                     "4.30 debit | 16:00:00 @ 9.88 settle | fade_settled_official | "
                                                     "+$558.00 |")]
            stat = [s for s in story if s.startswith("FADE (PAPER, SPX 15:45 trend fade): PUT spread 6900/6885")]
            blk = [s for s in story if s.startswith("FADE (paper). PUT spread 6900/6885 bought at 4.30 debit")]
            ff = a["facts_fade"] or {}
            ok6 = (a["trades"] == ["LIVE-1"] and a["poc"] == [] and a["cash"] == ["LIVE-1"]
                   and "FADE" not in a["cash_strats"] and abs(a["tot_p"] - 300.0) < 1e-9
                   and a["fade"]["rows"] == ["FADE-20261231-SPX"]
                   and tot == ["Day total | 1 | 1 | +$300.00 | $2.00 | +$298.00"]
                   and frow == ["FADE — PAPER (beside, not in the day total) | 1 | 1 | +$558.00 | $2.00 | +$556.00"]
                   and len(ttab) == 1 and len(stat) == 1 and len(blk) == 1
                   and not any(s.startswith("Paper rows on a cash box") for s in story)
                   and [t.get("marker") for t in ff.get("trades", [])] == [mk])
            ck("FB6", ok6, "trades %r poc %r cash %r tot %r frow %r tot %r ttab %d stat %d blk %d" % (
                a["trades"], a["poc"], a["cash"], a["tot_p"], frow, tot, len(ttab), len(stat), len(blk)))
            dcl, nol, hlf = got["2027-01-04"]["story"], got["2027-01-05"]["story"], got["2027-11-26"]["story"]
            H = "FADE (PAPER, SPX 15:45 trend fade): "
            ok7 = (any(s.startswith(H + "no trade — DECLINE: stale leg") for s in dcl)
                   and any(s.startswith("FADE (paper). no trade — DECLINE: stale leg") for s in dcl)
                   and any(s == H + "no trade — no FADE decision line in the day's log (no SPX.journal.gz; no SPX.txt)."
                           for s in nol)
                   and any(s == "FADE (paper). no trade — no FADE decision line in the day's log (no SPX.journal.gz; "
                                "no SPX.txt)." for s in nol)
                   and any(s == H + "half day: FADE does not trade (13:00 ET close)." for s in hlf)
                   and not any(s.startswith("FADE — PAPER") for s in dcl + nol + hlf))
            ck("FB7", ok7, "" if ok7 else "decline %r nolog %r half %r" % (
                [s for s in dcl if "FADE" in s], [s for s in nol if "FADE" in s], [s for s in hlf if "FADE" in s]))
            o = got["2026-12-29"]
            ck("FB8", o["fade"] is None and o["facts_fade"] is None and not any("FADE" in s for s in o["story"])
               and not any("FADE" in t for c in o["charts"] for t in c.get("texts", []) + c.get("legend", []))
               and o["trades"] == ["LIVE-1"], "fade %r facts %r FADE lines %r" % (
                   o["fade"], o["facts_fade"], [s for s in o["story"] if "FADE" in s]))
    fb9()

    print()
    if FAILS:
        print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
        return 1
    print("GREEN — the brief draws FADE's paper trade on the SPX chart (side, strikes, debit, SPX vs prior close, the "
          "settlement and P&L, the gate features), carries it beside the totals as PAPER and never as cash, says why on "
          "a day with no FADE trade, keeps it out of the live scoreboard, and leaves an older day unchanged (FB1-FB9)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:                                   # noqa: BLE001
        print(f"\nRED — the gate could not run: {type(exc).__name__}: {exc}")
        sys.exit(1)
