#!/usr/bin/env python3
"""tests/check_warehouse_coverage.py — v1.0
A HALF DAY'S PLAN CHECKS ARE SILENT, NOT A GAP; AND EVERY STREAM IN THE BUCKET IS DECLARED.

v1.0  2026-11-29 — dtp r588 / R2 of the Saturday brief 2026-11-28 (warehouse_coverage v1.13). The operator, 2026-11-28:
      "The Sunday work list & briefing recommendations are a yes". On the 11-27 half day --streams read
      `derived_plan_check MISS: ALL 9 live` and `derived_strategy_note MISS: ALL 9 live`; an S3 LIST on 11-29 found 0
      objects for both under dt=2026-11-27 and dt=2026-11-28 while derived_plan_tick (the same pusher) landed on every
      box: nothing was written because no setup is asked on a half day (OTV5 r145). Six bucket streams read
      ❓ UNDECLARED every day, and UNDECLARED counts as a stream-day that needs an answer.

  W1  the 11-27 half day: derived_plan_check / derived_strategy_note absent on every box, derived_plan_tick present
      -> HALF_DAY, no missing box, not a stream-day to answer; 12-24 grades the same
  W2  CONTROL, a full day (11-25): the same absence is still a GAP naming every box
  W3  CONTROL, the half day: a box absent from derived_plan_tick is still a GAP naming it (the pusher is graded)
  W4  the six are declared: chain_listing, chain_rest, market_metrics, option_candles_runs, candles_full and
      corporate_events are in STREAM_POLICY and none reads UNDECLARED; chain_listing / chain_rest / market_metrics are
      EVERY (a box missing on a full day is a GAP naming it, and on the half day too)
  W5  option_candles_runs, candles_full and corporate_events are CONDITIONAL and say why (the run manifest graded by
      morning_check; no dt= partition)
  W6  report_streams on an 11-27 bucket (half day, the six present): exit 0, the HALF_DAY note printed, no ❓ line;
      the same bucket on 11-25 (a full day) exits 1

Drives the real check_streams / report_streams against the FakeS3 from test_stream_coverage. Born red on f334cfe at
W1, W4, W5, W6 (W2, W3 are controls and pass on both).
Run:  python3 tests/check_warehouse_coverage.py
"""
import contextlib
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
FAILED = []
SIX = ("chain_listing", "chain_rest", "market_metrics", "option_candles_runs", "candles_full", "corporate_events")
BAD = ("GAP", "UNDECLARED", "RESOLVED")


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  — {detail}" if detail else ""))
    if not ok:
        FAILED.append(name.split()[0])


def main():
    import warehouse_coverage as wc
    from test_stream_coverage import FakeS3

    HALF, FULL, XMAS = "2026-11-27", "2026-11-25", "2026-12-24"
    want = ["QQQ", "SPX", "UNH"]

    def bucket_for(day, drop=(), short=None):
        """The 11-27 shape: every EVERY stream on every box, plan_check / strategy_note on none, the six present
        (candles_full / corporate_events have no dt= partition, so nothing under dt=<day>)."""
        every = [s for s, p in wc.STREAM_POLICY.items() if p[0].startswith("EVERY")] + ["derived_plan_tick"]
        b = {}
        for s in set(every) | set(SIX):
            if s in ("derived_plan_check", "derived_strategy_note", "candles_full", "corporate_events"):
                b[s] = {day: {}}
            elif s in drop:
                b[s] = {day: {x: 2 for x in want if x != short}}
            else:
                b[s] = {day: {x: 2 for x in want}}
        return b

    def rows(b, day):
        return {r["stream"]: r for r in wc.check_streams(FakeS3(b), day, want)["rows"]}

    # W1
    try:
        r1 = rows(bucket_for(HALF), HALF)
        rx = rows(bucket_for(XMAS), XMAS)
        pc, sn = r1.get("derived_plan_check", {}), r1.get("derived_strategy_note", {})
        ok1 = all(r.get("verdict") == "HALF_DAY" and not r.get("missing")
                  for r in (pc, sn, rx.get("derived_plan_check", {}), rx.get("derived_strategy_note", {})))
        check("W1 the half day's plan_check / strategy_note -> HALF_DAY, no missing box (11-27 and 12-24)",
              ok1 and r1.get("derived_plan_tick", {}).get("verdict") == "OK",
              f"plan_check={pc.get('verdict')} {pc.get('missing')} note={pc.get('verdict') and pc.get('note', '')[:40]!r} "
              f"strategy_note={sn.get('verdict')} 12-24={rx.get('derived_plan_check', {}).get('verdict')}")
    except Exception as e:                                   # noqa: BLE001
        check("W1 the half day's plan_check / strategy_note -> HALF_DAY", False, f"{type(e).__name__}: {e}")

    # W2
    r2 = rows(bucket_for(FULL), FULL)
    check("W2 CONTROL: a full day with no plan_check is still a GAP naming every box",
          r2.get("derived_plan_check", {}).get("verdict") == "GAP"
          and sorted(r2["derived_plan_check"].get("missing") or []) == want
          and r2.get("derived_strategy_note", {}).get("verdict") == "GAP",
          f"plan_check={r2.get('derived_plan_check', {}).get('verdict')} "
          f"{r2.get('derived_plan_check', {}).get('missing')}")

    # W3
    r3 = rows(bucket_for(HALF, drop=("derived_plan_tick",), short="UNH"), HALF)
    check("W3 CONTROL: a stopped pusher on the half day is still a GAP on derived_plan_tick",
          r3.get("derived_plan_tick", {}).get("verdict") == "GAP"
          and r3["derived_plan_tick"].get("missing") == ["UNH"],
          f"plan_tick={r3.get('derived_plan_tick', {}).get('verdict')} {r3.get('derived_plan_tick', {}).get('missing')}")

    # W4
    pol = {s: (wc.STREAM_POLICY.get(s) or ("",))[0] for s in SIX}
    r4u = rows(bucket_for(HALF), HALF)
    und = [s for s in SIX if r4u.get(s, {}).get("verdict") == "UNDECLARED"]
    r4 = rows(bucket_for(FULL, drop=("chain_rest",), short="SPX"), FULL)
    r4h = rows(bucket_for(HALF, drop=("market_metrics",), short="QQQ"), HALF)
    check("W4 the six are declared; chain_listing / chain_rest / market_metrics are EVERY and graded",
          all(pol[s] for s in SIX) and not und
          and all(pol[s] == "EVERY" for s in ("chain_listing", "chain_rest", "market_metrics"))
          and r4.get("chain_rest", {}).get("verdict") == "GAP" and r4["chain_rest"].get("missing") == ["SPX"]
          and r4h.get("market_metrics", {}).get("verdict") == "GAP" and r4h["market_metrics"].get("missing") == ["QQQ"],
          f"policy={pol} undeclared={und} chain_rest={r4.get('chain_rest', {}).get('verdict')} "
          f"market_metrics(half)={r4h.get('market_metrics', {}).get('verdict')}")

    # W5
    notes = {s: (wc.STREAM_POLICY.get(s) or ("", "", ""))[2].lower() for s in SIX}
    check("W5 option_candles_runs / candles_full / corporate_events are CONDITIONAL and say why",
          all(pol[s] == "CONDITIONAL" for s in ("option_candles_runs", "candles_full", "corporate_events"))
          and "morning_check" in notes["option_candles_runs"]
          and "no dt= partition" in notes["candles_full"] and "no dt= partition" in notes["corporate_events"],
          f"policy={[pol[s] for s in SIX[3:]]}")

    # W6
    wc._members = lambda: list(want)
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        rc_half = wc.report_streams(FakeS3(bucket_for(HALF)), [HALF])
    txt = out.getvalue()
    out2 = io.StringIO()
    with contextlib.redirect_stdout(out2), contextlib.redirect_stderr(out2):
        rc_full = wc.report_streams(FakeS3(bucket_for(FULL)), [FULL])
    check("W6 report_streams: the 11-27 bucket exits 0 with the half-day note and no ❓; 11-25's exits 1",
          rc_half == 0 and "half day (13:00 close)" in txt and "❓" not in txt and rc_full == 1,
          f"rc_half={rc_half} rc_full={rc_full} ❓={txt.count('❓')} note={'half day (13:00 close)' in txt}")

    print("GREEN" if not FAILED else f"RED — {len(FAILED)} failed: {', '.join(FAILED)}")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
