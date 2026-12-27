#!/usr/bin/env python3
"""
day_trader_pro/tests/check_scoreboard_weekly.py  v1.0
v1.0  2026-12-27  dtp r636 / SCORE.3 (operator-approved build 2026-12-27). tools/scoreboard_weekly.py v1.0 writes the
      Saturday LIVE SCOREBOARD (live cash by symbol and setup, paper by setup, the week's forward reads, one KEEP /
      CHANGE / CUT proposal per setup) and tools/saturday_brief.sh v2.6 runs it before the session and splices it in
      verbatim under the brief's title after it.
No real data, no real claude, no real ledger: a scratch trades folder, queue and leads file; the REAL wrapper through
bash with a fake claude, a stand-in scorer (SATURDAY_BRIEF_SCOREBOARD, gate only) and every path override it takes.
  W1  the columns of one book recomputed by hand: n, W%, payoff (avg win / |avg loss|), gross, fees, net = gross -
      fees, EV (gross a trade), net without the top 3 (None at n <= 3)
  W2  the interval is a day-bootstrap 90% (5th / 95th of 5,000 seeded draws, whole days), inside review_kit's 95%,
      none under 2 days
  W3  the split: cash rows (paper_trade 0) only in LIVE; paper rows (a paper row on a cash box's day included) in
      PAPER; an after_cap row never counted, one line; Hunt rows and rows before 2026-11-30 never read; QQQ and SPX x
      PARK and Runaway always listed; equity cash rows as one Equities book per setup naming the symbols
  W4  the week: Monday..Friday sessions from market_calendar (a half day and a holiday named, never sessions); a
      session with no trades file is NOT MEASURED by date
  W5  forward reads: DONE in the week with a sealed span -> READ with its verdict; a dated SHORT in the week -> READ,
      extended; FORWARD to a day in the week -> DUE, NOT READ; next week -> DUE NEXT WEEK; earlier -> OVERDUE; a lead's
      "~MM-DD" read takes the year after its opening; an undated forward lead updated in the week is interim only; a
      non-forward lead is never listed
  W6  the proposal rule: n < 8 KEEP; cumulative CI90 below zero CUT; a forward read saying CUT CUT; a forward PASS
      CHANGE; EV < 0 spanning zero CHANGE (never CUT); a red week on a positive book KEEP and says one week never cuts;
      a FAIL, KEEP read changes nothing
  W7  the page: the four parts in order, the rule line, paper labelled, fees beside EV (gross | fees | net | EV
      columns), every live and paper proposal line
  W8  the wrapper: the stand-in page lands VERBATIM between the markers under the title and above the INDEX, an old
      block is replaced (one block), "SCOREBOARD inserted lines=N", PRODUCED, and the session's run parameters name
      SCOREBOARD with the page's path
  W9  a failing scorer -> a NOT MEASURED block naming rc=3 is inserted, "SCOREBOARD not_measured rc=3", PRODUCED
  W10 a short brief is set aside untouched (no block, no "SCOREBOARD inserted")
  W11 a gate run with no stand-in never runs the scorer ("not run (gate)"); the prompt and spec v3.6 name it, its rule
      and that the session never copies it
"""
import csv
import importlib.util
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SH = os.path.join(ROOT, "tools", "saturday_brief.sh")
FAILS, RAN = [], []
TMP = tempfile.mkdtemp(prefix="check_scoreboard_weekly_")
sys.path.insert(0, os.path.join(ROOT, "tools"))
_spec = importlib.util.spec_from_file_location("scoreboard_weekly", os.path.join(ROOT, "tools", "scoreboard_weekly.py"))
SW = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(SW)
import review_kit as RK  # noqa: E402


def ck(n, ok, msg):
    RAN.append(n)
    if not ok:
        FAILS.append(n)
    print("  %s  %s  %s" % ("PASS" if ok else "FAIL", n, msg))


# ── the fixture ───────────────────────────────────────────────────────────────────────────────────────────────────
COLS = ["sym", "trade_id", "strategy", "direction", "contracts", "entry_premium", "exit_premium", "pnl_usd",
        "entry_time", "exit_time", "exit_reason", "fee", "paper_trade", "after_cap"]
R, P = "RunawayContinuation", "PARK"
ROWS = {   # day -> (sym, strategy, pnl, fee, paper_trade, after_cap)
    "2026-11-25": [("QQQ", R, 5000, 5, 0, 0)],                                  # before cash began: never read
    "2026-12-01": [("QQQ", R, 100, 5, 0, 0)],
    "2026-12-02": [("QQQ", R, -50, 5, 0, 0), ("AMZN", R, -30, 3, 0, 0)],
    "2026-12-07": [("QQQ", R, 300, 5, 0, 0)],
    "2026-12-14": [("QQQ", R, 40, 5, 0, 0), ("QQQ", P, -100, 4, 0, 0), ("QQQ", P, 60, 2, 1, 0),
                   ("TSLA", P, 200, 6, 1, 0), ("QQQ", "LiquidityHunt", 777, 1, 0, 0)],
    "2026-12-15": [("QQQ", R, -20, 5, 0, 0), ("SPX", P, -80, 6, 1, 0)],
    "2026-12-16": [("QQQ", R, 10, 5, 0, 0), ("NFLX", R, 50, 4, 1, 0), ("NFLX", R, 999, 4, 1, 1)],
    "2026-12-18": [],
}
FRI = "2026-12-18"
TRD = os.path.join(TMP, "reviews", "trades")
os.makedirs(TRD)
for d, rows in ROWS.items():
    with open(os.path.join(TRD, d + ".csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLS)
        for i, (s, st, pnl, fee, pap, ac) in enumerate(rows):
            w.writerow([s, "t%s%d" % (d[-2:], i), st, "long", 1, 1, 1, pnl, d + "T10:00:00", d + "T11:00:00", "x",
                        fee, pap, ac])

QUEUE = """# WEEKEND STUDIES
## QUEUE

### WS.90 — read in the week, sealed
- Status: DONE 2026-12-16 — FAIL, KEEP: On the 10 sealed sessions it lost.
- Setup: RunawayContinuation
- Sealed span: FORWARD 2026-12-01..2026-12-15

### WS.91 — a design DONE, not a forward read
- Status: DONE 2026-12-15 — PASS, TUNE: On the design days it helped.
- Setup: PARK

### WS.92 — a dated SHORT in the week
- Status: FORWARD to 2027-01-11 — 2026-12-17: SHORT on the sealed 2026-12-01..2026-12-16 (too few); extended.
- Setup: RunawayContinuation

### WS.93 — due in the week, unread
- Status: FORWARD to 2026-12-16 — frozen and forwarded.
- Setup: PARK

### WS.94 — due next week
- Status: FORWARD to 2026-12-23 — frozen and forwarded.
- Setup: RunawayContinuation

### WS.95 — overdue from before
- Status: FORWARD to 2026-12-04 — frozen and forwarded.
- Setup: PARK

### WS.96 — far ahead
- Status: FORWARD to 2027-02-01 — frozen.
- Setup: PARK

## DONE
"""
QP = os.path.join(TMP, "WEEKEND_STUDIES.md")
open(QP, "w").write(QUEUE)
LEADS = [
    ["L-01", "2026-11-26", "SPX Runaway exits", "S", "e", "FORWARD", "n", "~50 sessions", "2026-12-16", "n=9 interim"],
    ["L-50", "2026-12-01", "PARK floor", "S", "e", "FORWARD", "n", "read 2026-12-17", "2026-12-17", "n=12, +40/trade"],
    ["L-51", "2026-12-10", "Runaway timing", "S", "e", "FORWARD-SHADOW", "n", "15 sessions (~12-22)", "2026-12-10", "x"],
    ["L-52", "2026-12-10", "PARK gap", "S", "e", "FORWARD", "n", "2026-12-11", "2026-12-10", "x"],
    ["L-53", "2026-11-20", "Runaway old", "S", "e", "FORWARD", "n", "(~01-06)", "2026-11-20", "x"],
    ["L-60", "2026-12-14", "Runaway design", "S", "e", "CLOSED-FAIL", "n", "op: no", "2026-12-15", "x"],
]
LP = os.path.join(TMP, "leads.tsv")
with open(LP, "w", newline="") as fh:
    w = csv.writer(fh, delimiter="\t")
    w.writerow(["id", "opened", "lead", "source_study", "evidence", "status", "next_step", "decision_read",
                "last_progress", "progress_note"])
    w.writerows(LEADS)

SC = SW.score(FRI, TRD, LP, QP)
book = {(b["sym"], b["setup"]): b for b in SC["live"]}
paper = {p["setup"]: p for p in SC["paper"]}

# W1 - one book by hand
q = book[("QQQ", R)]["cum"]
w1 = (q["n"] == 6 and q["wins"] == 4 and q["win_rate"] == 66.7 and q["payoff"] == round(112.5 / 35, 2)
      and q["gross"] == 380 and q["fees"] == 30 and q["net"] == 350 and q["ev"] == round(380 / 6, 2)
      and q["net_ex_top3"] == 350 - (295 + 95 + 35))
qw = book[("QQQ", R)]["week"]
w1b = (qw["n"] == 3 and qw["gross"] == 30 and qw["fees"] == 15 and qw["net"] == 15 and qw["payoff"] == 1.25
       and qw["net_ex_top3"] is None)
ck("W1", w1 and w1b, "QQQ Runaway since 11-30: n 6, W 66.7%%, payoff 3.21, gross 380, fees 30, net 350, EV 63.33, net "
   "w/o top 3 -75; the week n 3, payoff 1.25, no ex-top-3 at n<=3 (got %s / %s)" % (
       {k: q[k] for k in ("n", "win_rate", "payoff", "net", "ev", "net_ex_top3")},
       {k: qw[k] for k in ("n", "payoff", "net", "net_ex_top3")}))


# W2 - the 90% day bootstrap
def ref90(rows):
    days = sorted({x["day"] for x in rows})
    by = {d: [x["pnl"] for x in rows if x["day"] == d] for d in days}
    rnd = random.Random(1)
    s = []
    for _ in range(5000):
        v = [p for d in (rnd.choice(days) for _ in days) for p in by[d]]
        s.append(sum(v) / len(v))
    s.sort()
    return [round(s[250], 2), round(s[4750], 2)]


_rows = [{"day": d, "pnl": p} for d, p in (("a", 100), ("b", -50), ("c", 300), ("d", 40), ("e", -20), ("f", 10))]
_c90 = SW.boot90(_rows)
_l95, _h95 = RK.boot(_rows)
ck("W2", _c90 == ref90(_rows) and _l95 <= _c90[0] <= _c90[1] <= _h95 and SW.boot90(_rows[:1]) is None
   and q["ci90"] == ref90([{"day": d, "pnl": p} for d, p in (("01", 100), ("02", -50), ("07", 300), ("14", 40),
                                                            ("15", -20), ("16", 10))]),
   "CI90 %s = the 5th/95th of 5,000 seeded whole-day draws, inside the 95%% [%.2f, %.2f]; one day -> none"
   % (_c90, _l95, _h95))

# W3 - the split
qp = book[("QQQ", P)]["cum"]
eq = [b for b in SC["live"] if b["sym"] == SW.EQUITIES]
pp, pr = paper[P]["cum"], paper[R]["cum"]
w3 = (qp["n"] == 1 and qp["gross"] == -100                       # the paper QQQ PARK row is not cash
      and set(book) >= {("QQQ", P), ("QQQ", R), ("SPX", P), ("SPX", R)} and book[("SPX", R)]["cum"]["n"] == 0
      and len(eq) == 1 and eq[0]["setup"] == R and eq[0]["syms"] == ["AMZN"] and eq[0]["cum"]["gross"] == -30
      and pp["n"] == 3 and pp["gross"] == 180 and pp["fees"] == 14 and SC["paper_on_cash"] == 1
      and paper[P]["split"]["index"]["cum"]["n"] == 2 and paper[P]["split"]["equity"]["cum"]["n"] == 1
      and pr["n"] == 1 and pr["gross"] == 50 and SC["after_cap"] == {"n": 1, "gross": 999}
      and all(b["cum"]["gross"] < 5000 for b in SC["live"]))
ck("W3", w3, "cash rows only in LIVE (QQQ PARK n %d), paper incl. 1 on a cash day (PARK paper n %d gross %s), "
   "after_cap %s apart, no Hunt / pre-11-30 row, Equities = %s" % (qp["n"], pp["n"], pp["gross"], SC["after_cap"],
                                                                   [(b["setup"], b["syms"]) for b in eq]))

# W4 - the week's sessions; a half day and a holiday
_s25, _n25 = SW.week_sessions("2026-12-21", "2026-12-25")
ck("W4", SC["sessions"] == ["2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"]
   and SC["missing"] == ["2026-12-17"] and _s25 == ["2026-12-21", "2026-12-22", "2026-12-23"]
   and any("12-24 half day" in x for x in _n25) and any("12-25 closed" in x for x in _n25)
   and "NOT MEASURED: no trades file for 2026-12-17" in SW.render_md(SC),
   "sessions %s, missing %s; week of 12-21: %s %s" % (SC["sessions"], SC["missing"], _s25, _n25))

# W5 - forward reads
rd = {(r["src"], r["id"]): r for r in SC["reads"]}
w5 = (rd.get(("queue", "WS.90"), {}).get("state") == "READ" and rd[("queue", "WS.90")]["verdict"] == "FAIL, KEEP"
      and ("queue", "WS.91") not in rd
      and rd.get(("queue", "WS.92"), {}).get("verdict") == "SHORT, extended FORWARD to 2027-01-11"
      and rd[("queue", "WS.92")]["date"] == "2026-12-17"
      and rd.get(("queue", "WS.93"), {}).get("state") == "DUE, NOT READ"
      and rd.get(("queue", "WS.94"), {}).get("state") == "DUE NEXT WEEK"
      and ("queue", "WS.96") not in rd and ("WS.95", "2026-12-04") in SC["overdue"]
      and rd.get(("lead", "L-50"), {}).get("state", "").startswith("DUE (updated 2026-12-17")
      and rd[("lead", "L-50")]["verdict"] == "n=12, +40/trade"
      and rd.get(("lead", "L-51"), {}).get("state") == "DUE NEXT WEEK" and rd[("lead", "L-51")]["date"] == "2026-12-22"
      and ("L-52", "2026-12-11") in SC["overdue"] and SW._lead_date("(~01-06)", "2026-11-20") == "2027-01-06"
      and SC["interim"] == ["L-01"] and ("lead", "L-60") not in rd and ("lead", "L-53") not in rd)
ck("W5", w5, "reads %s; overdue %s; interim %s" % (sorted("%s:%s" % (k[1], v["state"]) for k, v in rd.items()),
                                                    SC["overdue"], SC["interim"]))


# W6 - the rule
def S(n, ev, ci, ex=None):
    return {"n": n, "ev": ev, "ci90": ci, "net_ex_top3": ex, "net": ev * n if ev is not None else 0}


WK0 = S(0, None, None)
fail_read = [{"state": "READ", "setup": "Runaway", "id": "WS.1", "verdict": "FAIL, KEEP"}]
cases = [
    (SW.propose(S(5, -500, [-900, -100]), WK0, [], R)[0], SW.KEEP, "n<8"),
    (SW.propose(S(12, -60, [-110, -5]), WK0, [], R)[0], SW.CUT, "CI90 below 0"),
    (SW.propose(S(12, -60, [-110, 5]), WK0, [], R)[0], SW.CHANGE, "EV<0 spanning"),
    (SW.propose(S(12, 40, [-10, 90]), WK0, [{"state": "READ", "setup": "PARK", "id": "WS.9",
                                              "verdict": "PASS, TUNE"}], P)[0], SW.CHANGE, "forward PASS"),
    (SW.propose(S(12, 40, [-10, 90]), WK0, [{"state": "READ", "setup": "PARK", "id": "WS.9",
                                              "verdict": "PASS, TUNE"}], R)[0], SW.KEEP, "PASS of another setup"),
    (SW.propose(S(12, 40, [5, 90]), WK0, [{"state": "READ", "setup": "Runaway", "id": "L-9",
                                            "verdict": "FAIL, CUT the setup"}], R)[0], SW.CUT, "forward CUT"),
    (SW.propose(S(12, 40, [-10, 90]), WK0, fail_read, R)[0], SW.KEEP, "FAIL, KEEP read"),
    (SW.propose(S(12, 40, [-10, 90]), WK0, [{"state": "DUE NEXT WEEK", "setup": "Runaway", "id": "WS.2",
                                              "verdict": "PASS"}], R)[0], SW.KEEP, "an unread row is not evidence"),
    (SW.propose(S(0, None, None), WK0, [], P)[0], SW.KEEP, "n=0"),
]
_red = SW.propose(S(12, 40, [-10, 90], -200), {"n": 4, "net": -900, "ev": -225}, [], R)
ck("W6", all(a == b for a, b, _ in cases) and _red[0] == SW.KEEP and "one week never cuts" in _red[1]
   and "rests on 3 trades" in _red[1],
   "%s; a red week on a positive book: %s" % (", ".join("%s=%s" % (why, a) for a, b, why in cases), _red))

# W7 - the page
md = SW.render_md(SC)
_parts = ["## LIVE SCOREBOARD — week 2026-12-14..2026-12-18", "### LIVE (cash) by symbol and setup",
          "### PAPER (fleet, paper rows only; not cash) by setup", "### FORWARD READS", "### PROPOSALS"]
_pos = [md.find(x) for x in _parts]
w7 = (all(p >= 0 for p in _pos) and _pos == sorted(_pos) and "**Rule: A CUT needs the forward evidence or the "
      "cumulative CI90 below zero, never one bad week" in md
      and "| book | window | n | W% | payoff | gross | fees | net | EV/trade [CI90] | net w/o top 3 |" in md
      and "| QQQ Runaway | since 11-30 | 6 | 67% | 3.21 | +$380 | $30 | +$350 | +$63 " in md
      and "- **QQQ PARK (live): KEEP**" in md and "- **SPX Runaway (live): KEEP**" in md
      and "- **Equities Runaway (AMZN) (live): KEEP**" in md and "- **PARK (paper fleet): KEEP**" in md
      and "- **Runaway (paper fleet): KEEP**" in md and "| PARK paper | since 11-30 | 3 |" in md
      and "after_cap, never counted): n=1, +$999" in md and "WS.95 (12-04)" in md)
ck("W7", w7, "the four parts in order, the rule, gross | fees | net | EV columns, paper labelled, every proposal line "
   "(positions %s)" % _pos)

# ── W8-W11: the real wrapper ──────────────────────────────────────────────────────────────────────────────────────
FAKE = r'''#!/bin/bash
D="$(dirname "$(readlink -f "$0")")"
printf "%s" "$*" > "$D/args"
out="$(printf "%s" "$*" | sed -n "s/.*to exactly this path: \([^ ]*\).*/\1/p" | head -1)"
m="$(cat "$D/mode")"
case "$m" in
  full|old)
    { echo "# SATURDAY BRIEF — GATE"
      [ "$m" = old ] && { echo "<!-- LIVE SCOREBOARD BEGIN (tools/scoreboard_weekly.py, inserted verbatim by saturday_brief.sh) -->"; echo "STALE PAGE"; echo "<!-- LIVE SCOREBOARD END -->"; }
      echo "INDEX: 1A .. 4"
      for h in "1. TRADING" "2. OUR EDGE" "3. BOT PERFORMANCE" "4. RECOMMENDATIONS"; do echo "## $h"; seq 1 80; done; } > "$out" ;;
  short) { echo "# SHORT"; seq 1 50; } > "$out" ;;
esac
exit 0
'''
PAGE = "## LIVE SCOREBOARD — week GATE\n\n| book | n |\n|---|---|\n| QQQ Runaway | 3 |\n\n- **QQQ Runaway (live): KEEP** — gate\n"
STUB = '''import sys
a = sys.argv[1:]
md = a[a.index("--md") + 1]
if "%s" == "fail":
    sys.exit(3)
open(md, "w").write(%r)
'''


class Box:
    def __init__(self, name, scorer="ok", stand_in=True):
        self.d = os.path.join(TMP, name)
        os.makedirs(os.path.join(self.d, "weekly"))
        os.makedirs(os.path.join(self.d, "anchor"))
        self.claude = os.path.join(self.d, "claude")
        open(self.claude, "w").write(FAKE)
        os.chmod(self.claude, 0o755)
        self.stub = os.path.join(self.d, "scorer.py")
        open(self.stub, "w").write(STUB % (scorer, PAGE))
        self.stand_in = stand_in
        self.out = os.path.join(self.d, "weekly", "saturday_GATE.md")
        self.prompt = os.path.join(self.d, "saturday_brief.prompt")
        open(self.prompt, "w").write("SATURDAY BRIEF (gate stand-in prompt)\n")
        self.mode("full")

    def p(self, n):
        return os.path.join(self.d, n)

    def mode(self, m):
        open(self.p("mode"), "w").write(m + "\n")

    def run(self):
        e = {k: v for k, v in os.environ.items() if not k.startswith("SATURDAY_BRIEF_")}
        e.pop("CLAUDE_AUTH_AWS", None)
        e.update(SATURDAY_BRIEF_CLAUDE=self.claude, SATURDAY_BRIEF_LOG=self.p("log"),
                 SATURDAY_BRIEF_LEDGER=self.p("ledger"), SATURDAY_BRIEF_MARKER=self.p("inflight"),
                 SATURDAY_BRIEF_FAILED_FLAG=self.p("FAILED.txt"), SATURDAY_BRIEF_WEEKLY=self.p("weekly"),
                 SATURDAY_BRIEF_OUT=self.out, SATURDAY_BRIEF_ANCHOR=self.p("anchor"),
                 SATURDAY_BRIEF_SMOKE_OUT=self.p("smoke.md"), SATURDAY_BRIEF_PROMPT=self.prompt,
                 SATURDAY_BRIEF_SLEEP="true")
        if self.stand_in:
            e["SATURDAY_BRIEF_SCOREBOARD"] = self.stub
        return subprocess.run(["bash", SH], capture_output=True, text=True, timeout=180, env=e)

    def read(self, n):
        return open(self.p(n)).read() if os.path.exists(self.p(n)) else ""


B_ = "<!-- LIVE SCOREBOARD BEGIN (tools/scoreboard_weekly.py, inserted verbatim by saturday_brief.sh) -->"
E_ = "<!-- LIVE SCOREBOARD END -->"

# W8
b = Box("w8")
r = b.run()
brief = open(b.out).read() if os.path.exists(b.out) else ""
lines = brief.splitlines()
_blk = brief.split(B_ + "\n", 1)[-1].split(E_, 1)[0] if B_ in brief else ""
w8a = (r.returncode == 0 and lines[:1] == ["# SATURDAY BRIEF — GATE"] and lines[1:2] == [B_]
       and _blk == "\n" + PAGE + "\n" and brief.find(E_) < brief.find("INDEX: 1A .. 4") < brief.find("## 1. TRADING")
       and "SCOREBOARD inserted lines=%d %s" % (PAGE.count("\n"), b.out) in b.read("ledger")
       and "PRODUCED fallback" in b.read("ledger")
       and "SCOREBOARD  the live scoreboard (read it; never copy it into the brief): %s" % os.path.join(
           b.d, "weekly", "saturday_GATE_work", "scoreboard_weekly.md") in b.read("args"))
b2 = Box("w8b")
b2.mode("old")
r2 = b2.run()
brief2 = open(b2.out).read() if os.path.exists(b2.out) else ""
w8b = (r2.returncode == 0 and brief2.count(B_) == 1 and brief2.count(E_) == 1 and "STALE PAGE" not in brief2
       and PAGE in brief2)
ck("W8", w8a and w8b, "the page verbatim between the markers under the title, above the INDEX, ledger SCOREBOARD "
   "inserted + PRODUCED, SCOREBOARD in the run parameters (%s); an old block replaced, one block (%s)" % (w8a, w8b))

# W9
b = Box("w9", scorer="fail")
r = b.run()
brief = open(b.out).read() if os.path.exists(b.out) else ""
ck("W9", r.returncode == 0 and "## LIVE SCOREBOARD — NOT MEASURED" in brief and "scoreboard_weekly.py rc=3" in brief
   and "SCOREBOARD not_measured rc=3" in b.read("ledger") and "PRODUCED fallback" in b.read("ledger")
   and brief.count(B_) == 1,
   "a failing scorer: a NOT MEASURED block naming rc=3, the ledger says so, the brief is still PRODUCED")

# W10
b = Box("w10")
b.mode("short")
r = b.run()
part = os.path.join(b.d, "weekly", "saturday_GATE.partial.md")
ptxt = open(part).read() if os.path.exists(part) else ""
ck("W10", r.returncode == 1 and ptxt.startswith("# SHORT") and B_ not in ptxt
   and "SCOREBOARD inserted" not in b.read("ledger") and "PRODUCED_INCOMPLETE" in b.read("ledger"),
   "a short brief is set aside untouched, no block, no SCOREBOARD inserted")

# W11
b = Box("w11", stand_in=False)
r = b.run()
brief = open(b.out).read() if os.path.exists(b.out) else ""
pr = open(os.path.join(ROOT, "tools", "saturday_brief.prompt"), encoding="utf-8").read()
spec = open(os.path.join(ROOT, "docs", "SATURDAY_BRIEF.md"), encoding="utf-8").read()
w11a = (r.returncode == 0 and B_ not in brief and "SCOREBOARD" not in b.read("ledger")
        and "SCOREBOARD  the live scoreboard (read it; never copy it into the brief): not run (gate)" in b.read("args"))
w11b = ("tools/scoreboard_weekly.py" in pr and "VERBATIM at the top of the brief" in pr
        and "never copy the scoreboard into the brief" in pr and "KEEP / CHANGE / CUT" in pr
        and "a cut needs the forward\n  evidence or the cumulative CI90 below zero, never one bad week" in pr
        and "spec (v3.6)" in pr and spec.startswith("# THE SATURDAY BRIEF — spec v3.6\n")
        and "**v3.6 · 2026-12-27 · dtp r636 (SCORE.3)**" in spec and "`tools/scoreboard_weekly.py` v1.0" in spec
        and "never one bad week" in spec)
ck("W11", w11a and w11b, "no stand-in in a gate run -> the scorer never runs, not run (gate) (%s); prompt and spec "
   "v3.6 name it and its rule (%s)" % (w11a, w11b))

shutil.rmtree(TMP, ignore_errors=True)
print()
if FAILS:
    print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
    sys.exit(1)
print("GREEN — the live scoreboard: cash and paper books by setup with W%%, payoff, fees beside, a 90%% day-bootstrap "
      "EV and the total without the top 3, the week's forward reads, one KEEP/CHANGE/CUT proposal per setup by one "
      "rule, spliced verbatim under the Saturday brief's title (%d checks)" % len(RAN))
