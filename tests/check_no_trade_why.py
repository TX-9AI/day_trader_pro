#!/usr/bin/env python3
"""
day_trader_pro/tests/check_no_trade_why.py  v1.4
v1.4  2026-12-30  dtp r640 / BRIEF.14 (daily_brief v1.15: the paper-only FADE on the SPX chart, beside the totals,
      and why it did not trade). W13 wants daily_brief v1.15. Same checks otherwise.
v1.3  2026-12-27  dtp r634 / SETUPS.1 (daily_brief v1.14: the brief names only the setups that could trade that
      day). W13 wants daily_brief v1.14. Same checks otherwise.
v1.2  2026-12-21  dtp r617 / BOXF.10 (daily_brief v1.13: a data-only box is off the brief's roster). W13 wants daily_brief
      v1.13; its fixtures name no data-only box, so every other assertion is unchanged (the data-only drop is
      tests/check_data_only_boxes.py's).
v1.1  2026-12-09  dtp r606 / SCORE.2 (daily_brief v1.12: the scoreboard block shows the paper exit fills). W13 wants
      daily_brief v1.12. Same checks otherwise.
v1.0  2026-12-08  dtp r604 / BRIEF.13 (REC-20261208-1) — new. The operator, 2026-12-08: every fleet symbol's 5-minute chart
      in the daily brief every day, and for each symbol that did not trade a short plain-English "why no trade". Pins
      tools/no_trade_why.py v1.0 and daily_brief v1.11. Journals are synthetic, written in the exact optionsbot journal
      format the conductor copies (eod_conductor_v2 v2.22); no S3, no box, no AWS call.

  W1  a Runaway fire refused by pin proximity names the fire (direction, count and span), the pin's time and its stated
      reason; a disposition that only repeats the pin is not printed twice
  W2  a Runaway gate block inside the window ("[gate] RunawayContinuation BLOCKED at r — ...: R 0.45 below 1.00") is a
      qualifying plan blocked: the gate in plain English, its time, the direction and the stated reason
  W3  an ORB break that never accepted past the 50% is "no qualifying plan" with the break's side, level and time
  W4  no break in 09:35..runaway_end is "the opening range never broke", with a later break named as after the entry end,
      and a later logged-only fire (OBS.1) named as after the window
  W5  PARK: "[park] SKIP c8_first_hour_extended ..." names the condition and its stated reason; a PARK first_hour_move
      block computes the first-hour move from the bars against config.PARK_MOVE_PCT
  W6  park=off on an index box: "PARK is off on this box"; park=paper_only still explains PARK; ON AN EQUITY BOX (not in
      OTV5 config.PARK_INDEXES) NO PARK LINE AT ALL, whatever its flag or log (the operator, 2026-12-08: moot), while
      Runaway is still explained; park_indexes() reads ("SPX", "QQQ") from the OTV5 config source
  W7  a commit-gate block and a fire whose order never filled (paper strict fill) are named
  W8  the session guard (Entry blocked: <reason>) and the catastrophic cap are named; the routine guards (opening range
      forming, past 15:45) and the premarket rehearsal lines are not
  W9  runaway_end comes from the box's Service mode line (a later end widens the window)
  W10 NOT DETERMINED, never a guess: no journal (before 2026-12-01 and after), an unreadable file, a journal with no line
      for the day, a fire with no refusal anywhere
  W11 marks: the chart marks are time-sorted, one per setup's gate, and a PARK skip suppresses the duplicate PARK gate
  W12 the real 2026-12-07 / 2026-12-04 copies (when on this control): every untraded fleet symbol is determined, SPX 12-07
      names C8 and the after-window fire, GOOGL 12-04 names pin proximity; no equity names PARK, QQQ does
  W13 daily_brief v1.11: the roster helper reads the tagged fleet (DTP_LAST_FLEET_PATH), falls back to the journal
      manifest, keeps a traded symbol; compute() carries roster / untraded / no_trade; section 1 has the untraded block
      after the traded ones and before "Day totals"; facts has "no_trade"
  W14 the brief's venv renders an untraded chart (no trades, marks, windows) to a PNG and a traded chart still renders
"""
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
BRIEF_PY = "/home/ubuntu/venvs/daily_brief/bin/python"
REAL_BOTLOGS = os.path.expanduser("~/reviews/daily_brief/botlogs")
TMP = tempfile.mkdtemp(prefix="check_no_trade_why.")
FAILS, RAN = [], []


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg[:400]}")
    if not ok:
        FAILS.append(n)


sys.path.insert(0, TOOLS)
try:
    import no_trade_why as NTW
except Exception as e:                                           # noqa: BLE001 - born red: every check fails
    print("  no_trade_why not importable: %s: %s" % (type(e).__name__, e))
    NTW = None

DAY = "2026-12-09"


def jl(hm, msg, day=DAY, level="INFO", logger="__main__"):
    """one journal line as the conductor copies it (box clock UTC inside, journal stamp ET with its offset)."""
    h, m = map(int, hm.split(":")[:2])
    s = hm.split(":")[2] if hm.count(":") == 2 else "05"
    return (f"{day}T{h:02d}:{m:02d}:{s}-05:00 ip-10-0-0-1 optionsbot[100]: {day} {h + 5:02d}:{m:02d}:{s} "
            f"[{level:<5}] {logger}: {msg}")


HEAD = [jl("09:15:30", "Service mode: PAPER | XYZ | risk=$1050/trade | catastrophic_loss_cap=$3000 realized net · "
                       "pin_gate=ON · runaway_end=10:30 · x"),
        jl("09:15:30", "[flags] XYZ source=deploy/box_flags/XYZ sha256=abc commit=119a0a740f · park=off · differs: x"),
        jl("09:15:30", "[plans] states — active: CondorManagement(condition), CreditRoll(condition), "
                       "RunawayContinuation(hour) · log: - · dormant: PARK(hour)"),
        jl("09:20:00", "[rehearsal] Entry blocked: opening range still forming (<9:35 ET) — no entries")]


def write(sym, lines, day=DAY, base=None):
    base = base or os.path.join(TMP, "botlogs")
    os.makedirs(os.path.join(base, day), exist_ok=True)
    p = os.path.join(base, day, f"{sym}.journal.gz")
    with gzip.open(p, "wt", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return base


def run(sym, lines, refusals=None, bars=None, day=DAY, move_pct=0.20, indexes=("XYZ",)):
    base = write(sym, lines, day)
    return NTW.explain(day, sym, bars=bars, refusals=refusals or [], move_pct=move_pct, base=base, indexes=indexes)


def txt(r):
    return " ".join(r["lines"])


def bars_move(pct_1030, day=DAY):
    import datetime as dt
    from zoneinfo import ZoneInfo
    et = ZoneInfo("America/New_York")
    d0 = dt.datetime.fromisoformat(day).replace(tzinfo=et)
    out = []
    for i in range(390):
        t = d0.replace(hour=9, minute=30) + dt.timedelta(minutes=i)
        c = 100.0 * (1 + pct_1030 / 100 * min(i, 60) / 60)
        out.append((t, 100.0 if i == 0 else c, c + 0.01, c - 0.01, c, 1000.0))
    return out


def main():
    if NTW is None:
        for n in ["W%d" % i for i in range(1, 15)]:
            ck(n, False, "no_trade_why not importable")
        return finish()
    # W1 pin
    L = HEAD + [jl("10:06:05", "[runaway] FIRE short — buy 285P @ 1.20  floor 0.96 (-20%)  R 1.10  band 1x run 2.0",
                   logger="strategy.runaway_continuation"),
                jl("10:06:05", "[pin] REFUSED RunawayContinuation: price 286.20 is 0.129 EM from pin 287.5 (floor 0.32) "
                               "in a PINNING regime — dealers dampen the move this trade needs"),
                jl("10:20:05", "[runaway] FIRE short — buy 285P @ 1.10  floor 0.88 (-20%)  R 1.10",
                   logger="strategy.runaway_continuation"),
                jl("10:20:05", "[pin] REFUSED RunawayContinuation: price 286.43 is 0.106 EM from pin 287.5 (floor 0.32)")]
    ref = [{"sym": "XYZ", "strategy": "RunawayContinuation", "direction": "short", "fired_et": "10:06:05",
            "outcome": "pin_proximity", "reason": "pin_proximity 0.129 EM from pin 287.5 < 0.32 (PINNING)"}]
    r = run("XYZ", L, ref)
    t = txt(r)
    ck("W1", r["determined"] and "Runaway fired short 2 times, 10:06-10:20" in t and "pin proximity at 10:06" in t
       and "0.129 EM from pin 287.5" in t and "disposition" not in t and "PARK is off on this box" in t, t)
    # W2 gate r
    L = HEAD + [jl("09:38:03", "ORB BREAK LOW (attempt #1): close=361.75 below 361.93 target=359.75 strike=359.75",
                   logger="analysis.orb_engine"),
                jl("09:40:05", "[gate] RunawayContinuation BLOCKED at r — ORB broke short at 361.93, run 1.25 to 360.68, "
                               "50% 360.84: R 0.45 below 1.00", logger="analysis.gate_report")]
    r = run("XYZ", L)
    t = txt(r)
    ck("W2", r["determined"] and "Runaway had a qualifying short plan" in t
       and "reward/risk (R) under the 1.00 minimum at 09:40 (R 0.45 below 1.00)" in t, t)
    # W3 no acceptance
    L = HEAD + [jl("09:37:03", "ORB BREAK HIGH (attempt #1): close=214.95 above 214.91 target=217.14 strike=217.14",
                   logger="analysis.orb_engine"),
                jl("09:41:18", "[plans] RunawayContinuation=HOLD(ORB broke long at 214.91, run 0.06 to 214.97, 50% )",
                   logger="derived.plans"),
                jl("09:43:18", "[plans] RunawayContinuation=HOLD(ORB broke long at 214.91, run 0.03 to 214.94, 50% )",
                   logger="derived.plans")]
    r = run("XYZ", L)
    t = txt(r)
    ck("W3", r["determined"] and "No qualifying Runaway plan: the ORB broke long at 214.91 (09:37)" in t
       and "never accepted past the ORB 50% before the 10:30 entry end" in t and "at best 0.06" in t, t)
    # W4 never broke, late break + late observed fire
    L = HEAD + [jl("10:50:03", "ORB BREAK LOW (attempt #1): close=7228.35 below 7230.83 target=7198 strike=7198",
                   logger="analysis.orb_engine"),
                jl("11:36:04", "[runaway] FIRE short — buy 7200P @ 9.40  floor 7.52 (-20%)  R 3.49",
                   logger="strategy.runaway_continuation"),
                jl("11:36:04", "[observe] LOG-ONLY RunawayContinuation short 7200.0 @ 9.30 stop 0.00 - pin would pass "
                               "(0.134 EM from 7225) - NOT executed (past its entry end; OBS.1)")]
    r = run("XYZ", L)
    t = txt(r)
    ck("W4", r["determined"] and "the opening range never broke between 09:35 and 10:30" in t
       and "first break short at 10:50, after the entry end" in t
       and "After the window it would have fired short at 11:36 (logged only" in t, t)
    # W5 PARK
    HP = [x.replace("park=off", "park=on").replace("dormant: PARK(hour)", "dormant: -").replace(
        "RunawayContinuation(hour) ·", "PARK(hour), RunawayContinuation(hour) ·") for x in HEAD]
    L = HP + [jl("11:01:04", "[park] SKIP c8_first_hour_extended XYZ short - the 10:59 close 7227.80 is already below "
                             "the 09:30-10:29 low 7230.83", logger="strategy.park_plan"),
              jl("11:01:04", "[gate] PARK BLOCKED at c8_first_hour_extended — not this session — c8_first_hour_extended",
                 logger="analysis.gate_report")]
    r = run("XYZ", L)
    t5a = txt(r)
    L = HP + [jl("11:01:05", "[gate] PARK BLOCKED at first_hour_move — not this session — first_hour_move",
                 logger="analysis.gate_report")]
    r2 = run("XYZ", L, bars=bars_move(-0.13), move_pct=0.20)
    t5b = txt(r2)
    ck("W5", "No qualifying PARK plan at 11:01 (short): first hour already extended (C8) — the 10:59 close 7227.80" in t5a
       and "first-hour move too small — the 09:30→10:30 move was −0.13%, under the ±0.20% PARK needs" in t5b
       and "PARK is off" not in t5a, t5a + " || " + t5b)
    # W6 park=off / paper_only
    HO = [x.replace("park=off", "park=paper_only") for x in HEAD]
    r = run("XYZ", HO + [jl("11:01:05", "[gate] PARK BLOCKED at gate_g — not this session — gate_g",
                            logger="analysis.gate_report")])
    t6 = txt(r)
    eq1 = txt(run("XYZ", HEAD, indexes=("SPX", "QQQ")))
    eq2 = txt(run("XYZ", HP + [jl("11:01:05", "[gate] PARK BLOCKED at first_hour_move — not this session — x",
                                  logger="analysis.gate_report")], indexes=("SPX", "QQQ")))
    pix = NTW.park_indexes(os.path.join(TMP, "otv5"))       # absent tree -> the default
    os.makedirs(os.path.join(TMP, "otv5b"), exist_ok=True)
    with open(os.path.join(TMP, "otv5b", "config.py"), "w") as fh:
        fh.write('PARK_INDEXES = ("SPX", "QQQ", "IWM")\n')
    pix2 = NTW.park_indexes(os.path.join(TMP, "otv5b"))
    ck("W6", "the gap gate (direction against the opening gap)" in t6 and "PARK is off" not in t6
       and "PARK is off on this box (park=off)" in txt(run("XYZ", HEAD))
       and "PARK" not in eq1 and "PARK" not in eq2 and "Runaway" in eq1 and "Runaway" in eq2
       and pix == ("SPX", "QQQ") and pix2 == ("SPX", "QQQ", "IWM"), t6 + " || " + eq1 + " || " + eq2)
    # W7 commit + ladder never filled
    L = HEAD + [jl("09:50:05", "[commit] BLOCKED RunawayContinuation short - the short side is ABANDONED (COMMIT.2; "
                               "recorded with the would-be order)", logger="analysis.commitment")]
    t7a = txt(run("XYZ", L))
    L = HEAD + [jl("09:52:05", "[runaway] FIRE long — buy 13.5C @ 0.30  floor 0.24 (-20%)  R 1.2",
                   logger="strategy.runaway_continuation"),
                jl("09:52:06", "[ladder] XYZ  13.5C rung 1 REFUSED (not filled (Cancelled)) — next rung now",
                   logger="execution.entry_engine"),
                jl("09:52:09", "[ladder] XYZ  13.5C rung 2 REFUSED (not filled (Cancelled)) — next rung now",
                   logger="execution.entry_engine")]
    t7b = txt(run("XYZ", L))
    ck("W7", "the commit gate blocked it at 09:50 (the short side is ABANDONED" in t7a
       and "Runaway had a qualifying short plan" in t7a
       and "Runaway fired long at 09:52 but booked nothing — its order was posted 2 time(s) and never filled" in t7b,
       t7a + " || " + t7b)
    # W8 guard + cap, routine ignored
    L = HEAD + [jl("09:31:00", "Entry blocked: opening range still forming (<9:35 ET) — no entries"),
                jl("09:45:00", "Entry blocked: VIX 41.2 above the caution ceiling — no new entries"),
                jl("12:10:00", "Entry blocked: DAILY CATASTROPHIC LOSS CAP reached — no new entries")]
    t8 = txt(run("XYZ", L))
    ck("W8", "The session guard blocked entries at 09:45: VIX 41.2 above the caution ceiling" in t8
       and "catastrophic loss cap stopped entries at 12:10" in t8 and "opening range still forming" not in t8, t8)
    # W9 runaway_end from the Service line
    HL = [x.replace("runaway_end=10:30", "runaway_end=11:00") for x in HEAD]
    L = HL + [jl("10:45:05", "[gate] RunawayContinuation BLOCKED at atr_pct — ORB broke short at 50.0, run 0.2 to 49.8, "
                             "50% 49.9: ATR 0.077% below the 0.08% reachability floor", logger="analysis.gate_report")]
    t9 = txt(run("XYZ", L))
    t9b = txt(run("XYZ", HEAD + L[len(HL):]))
    ck("W9", "the ATR reachability floor at 10:45 (ATR 0.077% below the 0.08% reachability floor)" in t9
       and "11:00 entry end" in t9 and "Runaway had a qualifying" not in t9b, t9 + " || " + t9b)
    # W10 NOT DETERMINED
    e1 = NTW.explain("2026-11-20", "XYZ", base=os.path.join(TMP, "none"), refusals=[])
    e2 = NTW.explain("2026-12-10", "XYZ", base=os.path.join(TMP, "none"), refusals=[])
    bad = os.path.join(TMP, "bad", DAY)
    os.makedirs(bad, exist_ok=True)
    with open(os.path.join(bad, "XYZ.journal.gz"), "wb") as fh:
        fh.write(b"not gzip at all")
    e3 = NTW.explain(DAY, "XYZ", base=os.path.join(TMP, "bad"), refusals=[])
    e4 = run("XYZ", [jl("10:00:00", "x", day="2026-12-08")])
    e5 = run("XYZ", HEAD + [jl("09:52:05", "[runaway] FIRE long — buy 13.5C @ 0.30", logger="strategy.runaway_continuation")])
    ck("W10", all(not e["determined"] for e in (e1, e2, e3, e4, e5))
       and "from 2026-12-01" in txt(e1) and "did not copy it" in txt(e2) and "could not be read" in txt(e3)
       and "holds no line for" in txt(e4) and "NOT DETERMINED" in txt(e5),
       " | ".join(txt(e)[:90] for e in (e1, e2, e3, e4, e5)))
    # W11 marks
    L = HP + [jl("09:38:03", "ORB BREAK LOW (attempt #1): close=1 below 2 target=0 strike=0", logger="analysis.orb_engine"),
              jl("09:40:05", "[gate] RunawayContinuation BLOCKED at r — ORB broke short at 2, run 1 to 1, 50% 1: R 0.4 "
                             "below 1.00", logger="analysis.gate_report"),
              jl("09:41:05", "[gate] RunawayContinuation BLOCKED at contract — ORB broke short at 2: no put",
                 logger="analysis.gate_report"),
              jl("11:01:04", "[park] SKIP c8_first_hour_extended XYZ short - x", logger="strategy.park_plan"),
              jl("11:01:04", "[gate] PARK BLOCKED at c8_first_hour_extended — not this session — c8",
                 logger="analysis.gate_report")]
    mk = run("XYZ", L)["marks"]
    labs = [m[1] for m in mk]
    ck("W11", labs == ["ORB break short", "Runaway blocked: r", "PARK skip: c8_first_hour_extended"]
       and [m[0] for m in mk] == sorted(m[0] for m in mk), str(labs))
    # W12 the real copies
    real = []
    if os.path.exists(os.path.join(REAL_BOTLOGS, "2026-12-07", "SPX.journal.gz")):
        rs = {s: NTW.explain("2026-12-07", s, refusals=[]) for s in ("QQQ", "CVX", "AMZN", "SOFI", "TSLA", "SPX", "GOOGL")}
        g = NTW.explain("2026-12-04", "GOOGL", refusals=[]) if os.path.exists(
            os.path.join(REAL_BOTLOGS, "2026-12-04", "GOOGL.journal.gz")) else {"lines": ["pin proximity (absent)"],
                                                                                "determined": True}
        ok = (all(v["determined"] for v in rs.values()) and "first hour already extended (C8)" in txt(rs["SPX"])
              and "After the window it would have fired short at 11:36" in txt(rs["SPX"])
              and "pin proximity" in txt(g)
              and not any("PARK" in txt(rs[x]) for x in ("CVX", "AMZN", "SOFI", "TSLA", "GOOGL"))
              and "PARK" in txt(rs["QQQ"]))
        real = [f"{k}: {txt(v)[:70]}" for k, v in rs.items()]
        ck("W12", ok, " | ".join(real)[:400])
    else:
        ck("W12", True, "SKIP: no real 2026-12-07 journal copies on this host")
    # W13 + W14 daily_brief
    src = open(os.path.join(TOOLS, "daily_brief.py"), encoding="utf-8").read()
    i_tr = src.find("for s in order:\n        block = [P(f\"{s}  ·  {len(by_sym[s])} trade(s)")
    i_un = src.find("for s in untraded:\n        nt = no_trade.get(s)")
    i_dt = src.find('st.append(P("Day totals", "h2"))')
    ok_src = ("daily_brief.py  v1.15" in src and "import no_trade_why as NTW" in src and "def fleet_roster(day" in src
              and '"roster": roster, "roster_src": roster_src, "untraded": untraded, "no_trade": no_trade' in src
              and '"no_trade": {s: {"lines": v["lines"]' in src and 0 < i_tr < i_un < i_dt)
    out13, out14 = "", ""
    ok13 = ok14 = False
    if os.path.exists(BRIEF_PY):
        lf = os.path.join(TMP, "last_tagged_fleet.json")
        with open(lf, "w") as fh:
            json.dump({"saved_at": "2026-12-09T14:15:00+00:00", "tag": "Project=x",
                       "boxes": {"QQQ": {}, "NFLX": {}, "SPX": {}}}, fh)
        man = os.path.join(TMP, "botlogs", "2026-12-08")
        os.makedirs(man, exist_ok=True)
        with open(os.path.join(man, "journal_manifest.tsv"), "w") as fh:
            fh.write("sym\tstatus\nCVX\tok\nAMZN\tok\n")
        script = os.path.join(TMP, "w13.py")
        with open(script, "w") as fh:
            fh.write(
                "import sys, json, io, datetime as dt\nsys.path.insert(0, %r)\nimport daily_brief as DB\n"
                "DB.NTW.BOTLOG_DIR = %r\n"
                "a = DB.fleet_roster('2026-12-09', ['UNH'])\n"
                "import os\nos.environ['DTP_LAST_FLEET_PATH'] = %r\n"
                "b = DB.fleet_roster('2026-12-08', [])\n"
                "bars = [(dt.datetime(2026,12,9,9,30,tzinfo=DB.ET) + dt.timedelta(minutes=i), 100+i*.01, 100.2+i*.01,"
                " 99.8+i*.01, 100+i*.01, 1000.0) for i in range(390)]\n"
                "m = [(bars[40][0], 'ORB break long'), (bars[60][0], 'Runaway blocked: r')]\n"
                "png = DB.chart('XYZ', bars, [], '2026-12-09', marks=m, windows=['Runaway / Hunt']).getvalue()\n"
                "tr = [{'_in': bars[20][0], '_out': bars[50][0], '_pnl': 10.0, '_n': 1, 'strategy': "
                "'RunawayContinuation', 'underlying_entry': 100.2, 'option_type': 'C', 'strike': 101, '_day': '2026-12-09', 'expiration': "
                "'2026-12-09', 'contracts': 1}]\n"
                "png2 = DB.chart('XYZ', bars, tr, '2026-12-09').getvalue()\n"
                "print(json.dumps([a, b, png[:4] == b'\\x89PNG', len(png) > 5000, png2[:4] == b'\\x89PNG']))\n"
                % (TOOLS, os.path.join(TMP, "botlogs"), lf))
        env = dict(os.environ, MPLCONFIGDIR=os.path.join(TMP, "mpl"), DTP_LAST_FLEET_PATH=os.path.join(TMP, "absent.json"))
        pr = subprocess.run([BRIEF_PY, script], capture_output=True, text=True, timeout=300, env=env, cwd=TMP)
        try:
            res = json.loads(pr.stdout.strip().splitlines()[-1])
            a, b = res[0], res[1]
            ok13 = (a[0] == ["UNH"] and "traded symbols only" in a[1]
                    and b[0] == ["SPX", "QQQ", "NFLX"] and "tagged fleet" in b[1])
            out13 = json.dumps(res[:2])
            ok14 = res[2] and res[3] and res[4]
            out14 = json.dumps(res[2:])
        except Exception as e:                                   # noqa: BLE001
            out13 = out14 = "%s: %s %s" % (type(e).__name__, pr.stdout[-200:], pr.stderr[-400:])
        # the manifest fallback, separately (no tag file at all)
        script2 = os.path.join(TMP, "w13b.py")
        with open(script2, "w") as fh:
            fh.write("import sys, json\nsys.path.insert(0, %r)\nimport daily_brief as DB\nDB.NTW.BOTLOG_DIR = %r\n"
                     "print(json.dumps(DB.fleet_roster('2026-12-08', ['QQQ'])))\n" % (TOOLS, os.path.join(TMP, "botlogs")))
        pr2 = subprocess.run([BRIEF_PY, script2], capture_output=True, text=True, timeout=300, env=env, cwd=TMP)
        try:
            c = json.loads(pr2.stdout.strip().splitlines()[-1])
            ok13 = ok13 and c[0] == ["QQQ", "AMZN", "CVX"] and "journal manifest" in c[1]
            out13 += " | manifest: " + json.dumps(c)
        except Exception as e:                                   # noqa: BLE001
            ok13 = False
            out13 += " | manifest: %s %s" % (type(e).__name__, pr2.stderr[-300:])
    else:
        out13 = out14 = "brief venv %s missing" % BRIEF_PY
    ck("W13", ok_src and ok13, "source %s; %s" % (ok_src, out13))
    ck("W14", ok14, out14)
    return finish()


def finish():
    shutil.rmtree(TMP, ignore_errors=True)
    if FAILS:
        print("FAIL (%d of %d): %s" % (len(FAILS), len(RAN), " ".join(FAILS)))
        return 1
    print("ALL PASS (%d)" % len(RAN))
    return 0


if __name__ == "__main__":
    sys.exit(main())
