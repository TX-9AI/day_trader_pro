#!/usr/bin/env python3
"""
day_trader_pro/tests/check_half_day_why.py  v1.0
v1.0  2026-12-26  dtp r623 / WHY.1 (REC-20261224-2) — new. On the 2026-12-24 half day the brief's "why no trade" gave a
      tape reason for all eight symbols though the half-day rule blocked every entry (each box logged "[plans]
      PARK=INACTIVE(entry blocked: half day ...) · RunawayContinuation=INACTIVE(entry blocked: half day ...)").
      tools/no_trade_why v1.1 keys the line on that logged reason, PER SETUP. Journals are synthetic, in the exact
      optionsbot journal format the conductor copies; the calendar is injected. No S3, no box, no AWS call.
  HW1  both setups logged INACTIVE(entry blocked: half day) in their windows (index box): one "Runaway: half day,
       entries blocked" line and one "PARK: half day, entries blocked" line, the "from" time, "13:00 ET half day";
       no "No qualifying" / "never accepted" / "PARK wrote no decision" text
  HW2  the tape note follows: Runaway names the first ORB break in its window (side, level, time); PARK the 09:30-10:30
       move from the 1m bars; a window with no break says the range did not break
  HW3  KEYED PER SETUP, NOT ON THE DATE (OTV5 HALF.1: Runaway allowed, PARK blocked): on a calendar half day where only
       PARK logged the block, Runaway is explained as usual (its gate block) and PARK says blocked
  HW4  a calendar half day with NO logged half-day block (a Runaway that ran): nothing says "half day, entries blocked"
  HW5  an equity box: the Runaway half-day line, and still no PARK line at all
  HW6  the logged block on a day the calendar does not list as a half day still says blocked, and names the mismatch
  HW7  a block logged only OUTSIDE the setup's window (Runaway after its entry end) does not replace its explanation;
       a premarket [rehearsal] line never counts
  HW8  the real 2026-12-24 copies (when on this control): every untraded symbol reads "Runaway: half day, entries
       blocked", SPX and QQQ also "PARK: half day, entries blocked", none says "never accepted past the ORB 50%"
BORN RED on 6a66c6b (r621): no_trade_why v1.0 reads no per-setup half-day block and takes no calendar (HW1-HW8 fail).
"""
import datetime as dt
import gzip
import os
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import no_trade_why as NTW  # noqa: E402

TMP = tempfile.mkdtemp(prefix="check_half_day_why.")
REAL = os.path.expanduser("~/reviews/daily_brief/botlogs")
FAILS, RAN = [], []
DAY = "2026-12-24"
HALF = "entry blocked: half day (13:00 ET close) — no en"


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg[:400]}")
    if not ok:
        FAILS.append(n)


def jl(hm, msg, day=DAY, logger="__main__"):
    h, m = map(int, hm.split(":")[:2])
    s = hm.split(":")[2] if hm.count(":") == 2 else "05"
    return (f"{day}T{h:02d}:{m:02d}:{s}-05:00 ip-10-0-0-1 optionsbot[100]: {day} {h + 5:02d}:{m:02d}:{s} "
            f"[INFO ] {logger}: {msg}")


def head(sym, park="paper_only", day=DAY):
    return [jl("09:15:30", f"Service mode: PAPER | {sym} | risk=$1050/trade · runaway_end=10:30 · x", day),
            jl("09:15:30", f"[flags] {sym} source=deploy/box_flags/{sym} sha256=abc commit=1 · park={park} runaway=on", day),
            jl("09:15:30", "[plans] states — active: CondorManagement(condition), CreditRoll(condition), PARK(hour), "
                           "RunawayContinuation(hour) · log: - · dormant: Breakout(hour)", day),
            jl("09:16:29", "[rehearsal] Entry blocked: half day (13:00 ET close) — no entries today (r145)", day)]


def plans(setups, day=DAY, start=(9, 17), end=(16, 5)):
    """the box's [plans] line each minute: each named setup INACTIVE(entry blocked: half day ...)."""
    out, t = [], dt.datetime(2000, 1, 1, *start)
    while (t.hour, t.minute) <= end:
        body = " · ".join(f"{s}=INACTIVE({HALF})" for s in setups)
        out.append(jl(t.strftime("%H:%M:13"), "[plans] " + body, day, logger="derived.plans"))
        t += dt.timedelta(minutes=1)
    return out


def brk(hm, side, lvl, day=DAY):
    return jl(hm, f"ORB BREAK {'HIGH' if side == 'long' else 'LOW'} (attempt #1): close={lvl + 1:.2f} "
                  f"{'above' if side == 'long' else 'below'} {lvl:.2f}", day, logger="strategy.orb")


def bars_move(pct, day=DAY):
    et = ZoneInfo("America/New_York")
    d0 = dt.datetime.fromisoformat(day).replace(tzinfo=et)
    out = []
    for i in range(210):
        t = d0.replace(hour=9, minute=30) + dt.timedelta(minutes=i)
        c = 100.0 * (1 + pct / 100 * min(i, 60) / 60)
        out.append((t, 100.0 if i == 0 else c, c + 0.01, c - 0.01, c, 1000.0))
    return out


def run(sym, lines, day=DAY, half=True, bars=None, indexes=("SPX", "QQQ")):
    base = os.path.join(TMP, "botlogs")
    os.makedirs(os.path.join(base, day), exist_ok=True)
    with gzip.open(os.path.join(base, day, f"{sym}.journal.gz"), "wt", encoding="utf-8") as fh:
        fh.write("\n".join(sorted(lines, key=lambda x: x[:25])) + "\n")
    try:
        r = NTW.explain(day, sym, bars=bars, refusals=[], move_pct=0.20, base=base, indexes=indexes,
                        half_fn=lambda d: half)
    except Exception as exc:                                                # noqa: BLE001 - that check fails, not all
        return "EXCEPTION %s: %s" % (type(exc).__name__, exc), {"determined": False, "setups": []}
    return " ".join(r["lines"]), r


BAD = ("No qualifying", "never accepted", "PARK wrote no decision", "never broke")
try:
    # HW1 / HW2
    t1, r1 = run("SPX", head("SPX") + plans(["PARK", "RunawayContinuation"]) + [brk("09:37:00", "long", 7407.86)],
                 bars=bars_move(0.35))
    ck("HW1", "Runaway: half day, entries blocked" in t1 and "PARK: half day, entries blocked" in t1
       and "from 09:30" in t1 and "13:00 ET half day" in t1 and not any(b in t1 for b in BAD) and r1["determined"], t1)
    t2, _ = run("QQQ", head("QQQ") + plans(["PARK", "RunawayContinuation"]), bars=None)
    ck("HW2", "Tape: the ORB broke long at 7,407.86 (09:37)" in t1 and "the 09:30→10:30 move was +0.35%" in t1
       and "the opening range did not break between 09:35 and 10:30" in t2, t1 + " || " + t2)

    # HW3 HALF.1 shape: Runaway ran (gate block), PARK blocked
    gate = jl("09:41:05", "[gate] RunawayContinuation BLOCKED at r — ORB broke long at 7407.86, 50% 7395.00: R 0.45 "
                          "below 1.00", logger="derived.plans")
    t3, _ = run("SPX", head("SPX") + plans(["PARK"]) + [brk("09:37:00", "long", 7407.86), gate], bars=bars_move(0.1))
    ck("HW3", "Runaway had a qualifying long plan" in t3 and "reward/risk" in t3
       and "Runaway: half day" not in t3 and "PARK: half day, entries blocked" in t3, t3)

    # HW4 half day, no logged block at all
    hold = jl("09:50:05", "[plans] PARK=WAIT(x) · RunawayContinuation=HOLD(ORB broke long at 7407.86, run 2.10 to 7410.0)",
              logger="derived.plans")
    t4, _ = run("SPX", head("SPX") + [brk("09:37:00", "long", 7407.86), hold])
    ck("HW4", "half day, entries blocked" not in t4 and "No qualifying Runaway plan" in t4, t4)

    # HW5 equity box
    t5, r5 = run("AMZN", head("AMZN", park="on") + plans(["PARK", "RunawayContinuation"]) + [brk("09:38:00", "short", 274.45)])
    ck("HW5", "Runaway: half day, entries blocked" in t5 and "Tape: the ORB broke short at 274.45 (09:38)" in t5
       and "PARK" not in t5 and "PARK" not in r5.get("setups", []), t5)

    # HW6 calendar mismatch
    t6, _ = run("SPX", head("SPX", day="2026-12-22") + plans(["PARK", "RunawayContinuation"], day="2026-12-22"),
                day="2026-12-22", half=False)
    ck("HW6", "Runaway: half day, entries blocked" in t6 and "does not list 2026-12-22 as a half day" in t6
       and "13:00 ET half day" not in t6, t6)

    # HW7 outside the window / rehearsal only
    t7, _ = run("SPX", head("SPX") + plans(["RunawayContinuation"], start=(10, 45), end=(10, 50))
                + [brk("09:37:00", "long", 7407.86)])
    t7b, _ = run("NFLX", head("NFLX") + [brk("09:36:00", "long", 65.38)], indexes=())
    ck("HW7", "Runaway: half day" not in t7 and "No qualifying Runaway plan" in t7
       and "half day, entries blocked" not in t7b, t7 + " || " + t7b)

    # HW8 the real 12-24 copies
    rd = os.path.join(REAL, DAY)
    if not os.path.isdir(rd):
        ck("HW8", True, "SKIP: no real 2026-12-24 copies on this host")
    else:
        syms = sorted(f.split(".")[0] for f in os.listdir(rd) if f.endswith(".journal.gz") and not f.startswith("SOFI"))
        got = {}
        for s_ in syms:
            try:
                got[s_] = " ".join(NTW.explain(DAY, s_, refusals=[])["lines"])
            except Exception as exc:                                        # noqa: BLE001
                got[s_] = "EXCEPTION %s" % type(exc).__name__
        bad = [s for s, v in got.items() if "Runaway: half day, entries blocked" not in v or "never accepted" in v
               or (s in ("SPX", "QQQ") and "PARK: half day, entries blocked" not in v)]
        ck("HW8", len(syms) >= 8 and not bad, "%d symbols; wrong: %s" % (len(syms), {s: got[s][:160] for s in bad}))
except Exception as exc:                                                    # noqa: BLE001
    ck("CRASH", False, "%s: %s" % (type(exc).__name__, exc))
finally:
    shutil.rmtree(TMP, ignore_errors=True)

print()
if FAILS:
    print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
    sys.exit(1)
print("GREEN — a setup the half-day rule blocked says \"half day, entries blocked\", keyed per setup on its logged "
      "reason (%d checks)" % len(RAN))
