#!/usr/bin/env python3
# day_trader_pro/warehouse_coverage.py — v1.15
# v1.15 (2026-12-05) — dtp r602 / LOG.4 (OTV5 r179, REC-20261204-1; the operator, 2026-12-04: "Yes. We absolutely
#   have to leverage our predictive compute edge"). Four EVERY / batch streams declared with their push: flush_series and
#   forming_bar_series (the candle feed's flush lattice and forming 1m row, 09:15-16:05 ET) and tick_series /
#   marks_read_series (every main-loop tick and every chain_marks read). Undeclared they would render
#   UNDECLARED and fail the board on their first night.
# v1.14 (2026-12-05) — dtp r599 / WAKE.1. panel()'s fallback is config.UNIVERSE (selector.py, which only re-exported it,
#   is deleted with the floor and the discretionary selector - the operator, 2026-12-04: "No floor. No discretionary.").
#   Still raises on an empty list rather than grading a guess.
# v1.13 (2026-11-29) — dtp r588 / R2 of the Saturday brief 2026-11-28 (the operator, 2026-11-28: "The Sunday work list &
#   briefing recommendations are a yes"). (a) A HALF DAY'S PLAN CHECKS AND STRATEGY NOTES ARE SILENT, NOT A GAP. On
#   2026-11-27 (13:00 close) `derived_plan_check` and `derived_strategy_note` read `MISS: ALL 9 live`. Read on 11-29
#   before this change (S3 LIST, no bodies): 0 objects under dt=2026-11-27 and dt=2026-11-28 for both, against 439 /
#   422 on 11-25, while derived_plan_tick (the same pusher) landed on all 14 boxes that day and on 9 on 11-28 - the
#   pusher ran and had nothing to ship (dt= is the PUSH day, so an 11-27 row left behind would have landed under
#   11-28). OTV5 r145 refuses every entry on a half day at the first gate, so no setup is asked: plan_check rows are
#   written only by an asked plan (strategy/plan.write_row with checks), the INACTIVE row close_tick writes carries
#   none, and strategy_note has writers only in an evaluation. Nothing was written because nothing ran. NEW
#   expectation EVERY_FULL_DAY: EVERY on a full session; on a market_calendar.is_half_day day verdict HALF_DAY
#   (rendered ◇ with HALF_DAY_NOTE, never a failure), whatever landed. derived_plan_tick stays EVERY, so a stopped
#   pusher on a half day is still a GAP. (b) THE SIX UNDECLARED STREAMS ARE DECLARED (each read ❓ UNDECLARED every
#   day, and UNDECLARED counts as a stream-day that needs an answer): chain_listing, chain_rest and market_metrics
#   (the box-side capture timers: every live box every session 11-20..11-27, the half day included) EVERY;
#   option_candles_runs (capture_all's run manifest, dt= the run night; none on 11-23, a lone SPX rerun on 11-26;
#   dtp morning_check v1.5 grades it) CONDITIONAL; candles_full (interval=/sym=/pulled=) and corporate_events
#   (kind=/sym=/pulled=) have no dt= partition, so a day board can never see them: CONDITIONAL, saying so.
#   Gate tests/check_warehouse_coverage.py W1-W6.
# v1.12 (2026-11-08) — dtp r535 / CONST.1 — the bucket is config.WAREHOUSE_BUCKET (the one dtp copy; tests/check_const_parity.py pins it to OTV5's).
# v1.11 (2026-10-31) — dtp r519. derived_gate_disposition IS CONDITIONAL: A DAY WITH NO GATE CHANGE WRITES NONE. The
#   writer is edge-triggered (OTV5 analysis/gate_report.py: a row on BLOCKED, CHANGED or CLEARED, never per tick), and
#   --streams graded it EVERY, so on 2026-10-30 the board read `derived_gate_disposition MISS: SPX`: SPX's loss cap
#   halted entries at 10:00, the capped branch returns before any gate is asked, and its derived_store held 0 rows
#   for the day (47 on 10-29) while the box pushed every other derived stream (Saturday brief 2026-10-31 §1, R7). It
#   now reads "silent on a day with no gate change", the grading derived_level_event has carried since r453. The
#   pusher is still graded: derived_plan_tick / plan_check / strategy_note (same pusher, EVERY) go GAP on a box whose
#   pusher stopped, and a box that pushed nothing is BOX_SILENT. Gate tests/check_gate_disposition_quiet.py Q1-Q4.
#   Operator: "Agree" (2026-10-31, R7).
# v1.10 (2026-10-31) — dtp r517 / SER.1. `--tail`: A STREAM THAT STOPPED EARLY IS NOT COVERED. --streams asks whether a box's
#   partition EXISTS; on 2026-10-30 SPX's quote_series existed and ended at 13:53 ET (QQQ 14:38), because the box-side
#   pusher shipped one 50,000-row object per 5-minute run and fell behind; 10-23 is still cut at 12:56 (SPX), 14:04
#   (QQQ), 14:51 (AMD). check_tail() reads the newest key's top ts (the `<epoch_ms>-<sha>.json` name; LIST only, no
#   bodies) per box per TAIL_STREAMS stream and grades it against the session close minus TAIL_MARGIN_MIN (15:45 ET; a
#   half day's 13:00 close gives 12:45, from market_calendar.is_half_day). TRUNCATED and MISSING are failures, exit 1.
#   Its own mode and exit code, like --streams. eod_analysis v1.7 runs it as the TAIL phase. Gate
#   tests/check_series_tail.py T5-T8. Operator: "yes to all of the prepared solutions" (2026-10-31).
# v1.9 (2026-10-25) — r508 / OPS.73. A STREAM IS GRADED BY THE ENGINE THE BOX RAN THAT DAY. _lineage_of(box, day) reads
#   strategy_registry.box_lineage: a box repointed to OTV5 grades as OTV5 from its repoint day (so the OTV4-only
#   streams, eod and liquidity_ledger, are NOT USED for it, as for TEST) and as its old engine before it.
# v1.8 (2026-10-03) — r457 / OPS.64. THE EXPECTED BOXES ARE THE INSTANCE MAP.
#   panel() read selector.PANEL, so a box untagged and retired showed as a GAP
#   every night until a list edit. It now reads instance_registry's tagged
#   fleet (`_members`, injectable for tests), falling back to selector.PANEL —
#   printed — only when the map cannot be read. The lineage-graded streams
#   name the production engine "OTV4" (strategy_registry v1.2).
# v1.7 (2026-09-29) — r453 / OPS.60. A STREAM ONE ENGINE DOES NOT PRODUCE IS
#   "NOT USED" ON THAT ENGINE'S BOXES, NOT A GAP. `eod` and `liquidity_ledger`
#   were EVERY, so AAL and SOFI (OTV4TEST) read MISS on both every night with 0
#   objects ever: liquidity_ledger's writer was retired at OTV4TEST r122 and
#   derived_level_ledger replaced it; `eod` is a per-box file the close no longer
#   needs, since the conductor's P&L headline reads every box's trades from S3
#   (pnl_s3) and reported AAL/SOFI on 2026-09-28. Operator: "Instead of a
#   failure, have it report as not used." New expectation EVERY_LINEAGE:<L>:
#   graded against boxes of lineage L; every other live box is listed NOT USED,
#   printed each run with the reason. Lineage comes from strategy_registry, so a
#   new test box needs no policy edit. derived_level_event (the TEST level event
#   log, OTV4TEST r128) declared CONDITIONAL — it is silent on a quiet tape.
# v1.6 (2026-09-21) — r413 / OPS.38. `shadow` IS RETIRED ON THE BOARD,
#   BECAUSE THE SILENCE WAS ORDERED RATHER THAN OBSERVED. Operator,
#   2026-09-21: *"I would like the ones that are definitely never gonna
#   resolve to be taken off of here"* — after the close left exactly ONE
#   red on the streams board, `shadow record 0bx MISS: ALL 15 live`, for a
#   service he had disabled fleet-wide the week before.
#   🔑 IT WAS A FALSE ALARM WITH A LONG FUTURE. §17: a condition that is
#   EXPECTED must never reach the channel, or it stops being read and
#   fails the one time it matters. Left alone this fires every night.
#   🔴 AND THE ENTRY CARRIES ITS OWN COUNTER-EVIDENCE ON PURPOSE. r280
#   REFUSED an earlier attempt to call this same stream dead, on measured
#   grounds ([[ASK.2]]); [[S3.13]] deleted 492,945 objects on a wrong
#   dead-stream reading; [[DOC.25]] found a dead-weight list naming EIGHT
#   LIVE STREAMS. The r280 note is struck rather than deleted (r240's
#   precedent) so the next reader sees that this classification has been
#   wrong before, and what makes it right now: a RULING, not a board of
#   zeros. Re-enable the observer and the line goes back.
#   ✅ MEASURED BOTH WAYS: before, `🔴 1 stream-day(s) need an answer`;
#   after, `✅ every EVERY-stream had all expected boxes`, rc=0, with
#   shadow rendering `·` beside its reason rather than vanishing.
#   Gated by tests/check_stream_exemptions.py E1-E3, and E2 is the one
#   that outlives this row: EVERY DEAD entry must carry a revision or a
#   date, so no stream is ever retired without a record again.
# v1.5 (2026-09-05) — dtp r292 / ASK.1. `character_axis_sample` declared,
#   with the otv4 r270 push that ships it. CONDITIONAL rather than EVERY:
#   `character_engine` writes a sample only when an axis value is computable
#   and the write is STRIDED, so a box with a thin session legitimately
#   produces none — grading it EVERY would flag quiet boxes as gaps, which is
#   the mistake r280 corrected for `trades` and `prints`.
#   ⚠️ DECLARED IN THE SAME DELIVERY AS THE PUSH: an undeclared stream renders
#   UNDECLARED and counts as a failure by design, so a push shipping without a
#   policy row turns the board red on its first night — and a new alarm that
#   cries wolf immediately is how an operator learns to stop reading it.
# v1.4 (2026-09-05) — dtp r284. ACCEPTED LOSS: a fourth explanation for an
#      absence, so a permanent gap stops reading as a permanent fault.
#      🔴 THE CASE IT EXISTS FOR, and it is closed rather than hypothetical.
#      QQQ ran out of disk on 2026-09-03 and lost two streams for that day.
#      `eod` is unrecoverable: `pnl_today.json` is a fixed filename and the
#      09-04 session overwrote it. `ohlc` is unrecoverable too: it is
#      date-partitioned so nothing overwrote it, but the directory was never
#      written, and `eod_backfill` came back STILL MISSING because DXFeed
#      history is same-evening only. Both were investigated to a conclusion.
#      ⚠️ WITHOUT THIS THE BOARD CARRIES TWO RED LINES FOREVER, and a permanent
#      red is the one thing that stops a board being read — the same CV.1
#      lesson v1.1 learned on a Sunday and v1.3 learned from `shadow`.
#      🔴 AND THE ALTERNATIVE WAS WORSE. Uploading placeholder objects would
#      have satisfied the check by LYING TO IT: `raw/` is the durable record,
#      an object there is a claim that a box wrote something, and
#      `WAREHOUSE_MAP.md` is generated FROM THE BUCKET precisely so it states
#      what is actually stored rather than what was intended. A synthetic `eod`
#      would be indistinguishable from a real one to every future reader.
#      ⚠️ IT PRINTS EVERY RUN, WITH ITS REASON AND THE DATE IT WAS ACCEPTED.
#      An absence silently deleted from the board is as bad as one that cries
#      wolf — nobody would ever learn the fleet had a hole.
#      ⚠️ AND IT AUDITS ITSELF. If an accepted-loss entry's data ever turns up,
#      the row renders RESOLVED and says to delete the entry. A stale exemption
#      that quietly suppresses a future real gap is exactly the failure this
#      category is supposed to prevent, one level up.
# v1.3 (2026-09-05) — dtp r280. THE POLICY TABLE CORRECTED AGAINST THE BUCKET,
#      WHICH IS WHY v1.2 WAS NOT WIRED INTO THE NIGHTLY CHAIN. First real run,
#      2026-09-01..09-04, raised NINE flags. SEVEN WERE MINE.
#      🔴 (1) `prints` IS NOT WRITTEN BY A CASH INDEX. SPX has no TimeAndSale,
#      and r95 already recorded that `prints` on a cash index renders n/a — I
#      declared the stream EVERY anyway, so it flagged SPX on all four days.
#      Fixed with a per-symbol exception rather than by loosening the stream:
#      a box that legitimately cannot write a stream is a DIFFERENT fact from a
#      stream nobody is graded on, and collapsing them would stop the report
#      noticing the day the other fourteen go quiet.
#      🔴 (2) `trades` IS CONDITIONAL, NOT EVERY. `push_trades` is CDC: a box
#      with no changed rows pushes nothing, so absence means that box took no
#      trades — a market outcome. ⚠️ AND THIS IS CORROBORATED RATHER THAN
#      REASONED: `derived_fire_snapshot` and `derived_plan_ledger` matched the
#      trades count box-for-box on all four days — 15/13/10/12 against trades
#      missing 0/2/5/3 — three independent streams agreeing on which boxes had
#      no fills.
#      🔴 (3) `shadow` IS LIVE, AND THE "NEVER INSTALLED" FINDING IS WRONG.
#      Measured on QQQ 2026-09-05: 32 date directories, newest 2026-09-04, and
#      a shadow systemd unit present. The bucket says the same thing from the
#      other side — `WAREHOUSE_MAP.md` generated 09-01 shows `raw/shadow` at
#      160,978 objects across 7 days, and this run shows 15 boxes pushing it
#      every session. It is reclassified EVERY because that is what it
#      demonstrably is.
#      ⚠️ WHAT THAT COSTS IS RECORDED IN THE BACKLOG, NOT SOFTENED HERE: the
#      2026-08-25 purge deleted 492,945 `raw/shadow` objects as a dead stream,
#      on this belief. It was not dead.
#      🔑 THE REPORT EARNED ITS PLACE ON ITS FIRST RUN AND NOT IN THE WAY
#      INTENDED — it was built to find gaps in the bucket and what it found
#      first was three wrong declarations in its own policy table. That is the
#      argument for having run it by hand before wiring it into the conductor
#      (S3.12), and the argument stands whichever way the next run goes.
# v1.2 (2026-09-05) — dtp r277. PER-STREAM, PER-DAY, PER-BOX COVERAGE (S3.10).
#      ADDITIVE: `--streams`. The VIX report, its verdicts and its exit code are
#      untouched, because a menu item that quietly starts answering a different
#      question is worse than a second item (WH.11's rule).
#      🔑 COVERAGE MEANS TWO DIFFERENT THINGS AND THE REPORT SAYS WHICH. Read
#      from `otv4/warehouse/s3_push.py`: `push_derived` writes ONE OBJECT PER
#      TABLE PER RUN holding a batch (line 959), `push_series` batches at
#      `OT_S3_SERIES_BATCH` = 50,000, and `push_candles` ships high-water
#      batches — while `push_jsonl_tree` and `push_trades` write one object per
#      RECORD. So an object count on `raw/derived_*` counts PUSH RUNS and an
#      object count on `raw/signal_journal` counts rows, and reading the first
#      as the second is how 5,389 `derived_plan_check` objects sat beside
#      2.38M rows with nothing reconciling them. Every row carries its GRAIN.
#      🔴 AND FOR A DERIVED STREAM THIS IS A PUSHER CHECK, NOT A ROW CHECK.
#      `push_derived` files under `datetime.now(ET).date()` — the PUSH day, not
#      the row's day (C.9). A `dt=` partition therefore answers "did this box's
#      pusher run that day" and CANNOT answer "are that day's rows complete".
#      Two questions; conflating them is the trap this mode exists to avoid, so
#      the header states it and every derived row is labelled `pusher`.
#      ⚠️ THE EXPECTATION IS DECLARED PER STREAM, because "absent" is not one
#      fact. `chain_snapshots` is written only by a box that TRADED, `shadow`
#      was NEVER INSTALLED on the v4 fleet, VIX has a single writer by design,
#      and `theo_series`/`underlying_series` were unsubscribed at r118/r125b.
#      Counting any of those as a gap would put a permanent red on the board,
#      which is the one thing that stops a board being read (the CV.1 lesson).
#      ⚠️ A SILENT BOX IS DIAGNOSED ONCE, NOT ONCE PER STREAM. A box that
#      pushed NOTHING that day is reported as BOX_SILENT and its absences are
#      attributed to it rather than counted against twenty streams — the same
#      split v1.0 already makes for VIX between PUSH_DEFECT and OWNER_DOWN,
#      generalised. Those are different diagnoses with different fixes.
#      ⚠️ THE PANEL IS IMPORTED FROM `selector.PANEL`, never retyped. r185
#      records that the fleet count sat wrong on the front page for nine days
#      because one fact lived in three documents; a hardcoded list here would
#      be the fourth. If it cannot be imported the mode FAILS LOUDLY rather
#      than falling back to a guess — a coverage check that skips reports
#      success, which is worth less than none (dtp r250).
#      ⚠️ A STREAM IN THE BUCKET THAT THIS FILE DOES NOT DECLARE is reported as
#      UNDECLARED, never skipped. A tool that quietly shrinks its own scope is
#      as misleading as one that over-reports — v1.1's own finding.
#      ⚠️ PRESENCE IS ONE DELIMITED LIST PER (stream, day) and returns the
#      `sym=` prefixes directly, so a 5-day sweep is tens of calls rather than
#      streams x boxes x days. Object COUNTS need full pagination and are
#      opt-in behind `--counts`; the cheap check is the decisive one.
# v1.1 (2026-08-18) — 🔴 IT CRIED WOLF ON A SUNDAY. v1.0 judged every dt=
#      partition present in the bucket without asking whether that date was a
#      TRADING DAY, so one stray weekend object (2026-08-16, SPX candles=1 —
#      a late flush or a daily bar) manufactured a partition and then a
#      PUSH_DEFECT verdict against a day the market was closed. There were no
#      VIX 1-minute bars to miss. A check that reports a defect on a Sunday
#      trains the operator to skim its output, which is the exact failure the
#      phase exists to prevent (the CV.1 lesson).
#      Two categories added, both REPORTED rather than silently skipped — a
#      tool that quietly shrinks its own scope is as misleading as one that
#      over-reports:
#        NOT_A_SESSION      market_calendar.is_trading_day() is False
#        PARTIAL_BY_DESIGN  before COLLECTION_START, where the first push
#                           shipped whatever history each box still had, so
#                           absence proves nothing (the warehouse reader's
#                           third category, applied here)
#      Neither counts as a failure; neither counts as coverage.
# v1.0 (2026-08-18) — VIX COVERAGE IN THE WAREHOUSE, BEFORE THE SEVER.
#      Once S3 becomes the official store, the control-side copy stops being
#      written and anything absent from the bucket is GONE. VIX is the highest
#      exposure in that transition for one structural reason: every box logs it
#      but `s3_push.push_candles` skips it unless `me == "SPX"` ("SPX owns
#      VIX"), so VIX has ONE writer. Any day SPX does not run, or its candles
#      stage fails, VIX simply does not land — and nothing reports it, because
#      the other 28 boxes skipping VIX is the normal, correct behaviour.
#      This is LIST-only and read-only: no GetObject, no writes, no box access.
#      It answers three questions per date, from the bucket alone:
#        1. did VIX 1m land, and how many objects
#        2. did VIX 1d land
#        3. did SPX push its OWN candles that day
#      (3) is what separates the two diagnoses that must never be confused:
#        · SPX pushed its own candles but no VIX  -> A PUSH DEFECT. Data that
#          existed on the box was not warehoused. Actionable now.
#        · SPX pushed nothing at all              -> SPX WAS DOWN. Explained,
#          still a gap, and the argument for a fallback VIX writer.
#      Deliberately NOT a full multi-stream coverage report — ⬛ SUPERSEDED AT
#      v1.2, which adds `--streams` beside it rather than in place of it.
#      EXPECTED_STREAMS is a table so adding one is a one-line edit, but this
#      ships answering the question that was asked.
#      ⚠️ MARKED IN PLACE, NOT REWRITTEN. Rule 5 forbids leaving a changelog
#      describing behaviour the code no longer has; r240's precedent is that a
#      superseded entry is STRUCK rather than deleted, because the entries are
#      a per-revision record while one a later entry contradicts is a wrong
#      answer rather than history. And the v1.1 sentence was RIGHT when it was
#      written — extending it took a revision, not the one line it predicted,
#      because coverage turned out to mean two different things by stream.
"""
Usage (control box, from ~/day_trader_pro):

  python3 warehouse_coverage.py                     # last 10 sessions
  python3 warehouse_coverage.py --since 2026-08-13  # explicit start
  python3 warehouse_coverage.py --date 2026-08-18   # one day
  python3 warehouse_coverage.py --json out.json     # machine-readable

Exit status: 0 = every checked date has VIX 1m. 1 = at least one date is
missing it. Never raises on an empty bucket — a missing stream is the finding,
not an error, and a tool must not throw when the thing it measures is fixed.
"""

import argparse
import json
import textwrap
import os
import sys
from datetime import date as _date, timedelta

import boto3

import config  # r535: the bucket comes from here
import market_calendar

BUCKET = config.WAREHOUSE_BUCKET
REGION = os.environ.get("OT_S3_REGION", "us-east-2")
PREFIX = os.environ.get("OT_S3_PREFIX", "raw")

# The one stream this tool exists for. A dict, not a hardcode, so extending the
# check to another single-writer stream is one line — but see the header: this
# ships scoped to the question asked.
EXPECTED_STREAMS = {
    "VIX_1m": ("candles", "VIX", "1m"),
    "VIX_1d": ("candles", "VIX", "1d"),
}
OWNER = "SPX"          # the only box permitted to push VIX (s3_push.push_candles)

# The date the warehouse began COLLECTING — earlier partitions exist but are
# partial by construction. Same constant and same reasoning as warehouse_reader.
COLLECTION_START = os.environ.get("OT_WAREHOUSE_START", "2026-08-13")

# ── v1.2 — WHAT EACH STREAM OWES, AND WHAT ONE OBJECT MEANS ────────────────
# Every entry: datatype -> (expectation, grain, note). Read out of
# `otv4/warehouse/s3_push.py`'s own stage list (~line 1162) and the push
# helpers, never assembled from memory.
#
#   EXPECTATION   EVERY        every panel box on a trading day; absence is a gap
#                 OWNER:<SYM>  one writer by design; absence from others is right
#                 EVERY_EXCEPT:<SYM,...>  every panel box that CAN write it. A
#                              box structurally unable to produce a stream is
#                              not a gap and is not silence either — it is a
#                              third fact, and it must not be collapsed into
#                              CONDITIONAL or the report stops noticing the day
#                              the others go quiet
#                 EVERY_FULL_DAY  EVERY on a full session; on a 13:00 half day no setup is asked (OTV5 r145), so
#                              silence is expected and the row reads HALF_DAY, never a gap (v1.13)
#                 CONDITIONAL  only when the event happened; absence proves nothing
#                 DEAD         retired or never installed; absence is correct
#   GRAIN         record       one object per row/line   -> object count IS volume
#                 batch        one object per push RUN   -> object count is RUNS
#                 file         one object per source file
#                 pusher       batch AND `dt=` is the PUSH day (C.9) — this row
#                              can only speak to whether the pusher ran
#
# ⚠️ CONDITIONAL IS NOT A SOFTER "EVERY". It means the tape decides, so the
# report prints what landed and refuses to grade it. Calling a quiet day a gap
# is how a board earns a permanent red and stops being read.
STREAM_POLICY = {
    # r280 — CDC: a box with no changed rows pushes nothing, so absence means
    # that box took no trades. Corroborated box-for-box on 4 days by
    # derived_fire_snapshot and derived_plan_ledger, not reasoned from the code.
    "trades":            ("CONDITIONAL", "record", "CDC — absence means the box took no trades that day"),
    "signal_journal":    ("EVERY", "record", "one object per journal line"),
    "candles":           ("EVERY", "batch",  "high-water per symbol+interval"),
    "ohlc":              ("EVERY", "file",   "one CSV per day"),
    "liquidity_ledger":  ("EVERY_LINEAGE:OTV4", "file",
                          "one JSON per sampled bar. TEST: not used — writer "
                          "retired OTV4TEST r122; derived_level_ledger replaces it"),
    "eod":               ("EVERY_LINEAGE:OTV4", "file",
                          "pnl_today / trades_today. TEST: not used — the close's "
                          "P&L headline reads every box's trades from S3 (pnl_s3)"),
    "greeks_series":     ("EVERY", "batch",  "per-contract greeks"),
    "quote_series":      ("EVERY", "batch",  "per-contract bid/ask"),
    # r280 — SPX is a cash index and publishes no TimeAndSale (r95).
    "prints":            ("EVERY_EXCEPT:SPX", "batch", "TimeAndSale; a cash index publishes none"),
    "last_trade":        ("EVERY", "batch",  "Trade events"),
    "session_summary":   ("EVERY", "batch",  "Summary, prev-day close"),
    "indicator_series":  ("EVERY", "batch",  "ADX/ATR/EMA/VWAP  (ns=dseries)"),
    "fork_series":       ("EVERY", "batch",  "pitchfork state    (ns=dseries)"),
    "surface_series":    ("EVERY", "batch",  "charm/vanna/GEX   (ns=dseries)"),
    # 🔴 r270 / ASK.1 — NEW STREAM, DECLARED WITH ITS PUSH. An undeclared
    # stream renders UNDECLARED and counts as a failure (by design), so a push
    # that ships without a policy row turns the board red on its first night —
    # which is how a new alarm teaches an operator to stop reading it.
    # ⚠️ CONDITIONAL, NOT EVERY: `character_engine` writes a sample only when
    # an axis value is computable, and it is STRIDED (`BASELINE_STRIDE_S`), so
    # a box with a thin session legitimately produces none. Grading it EVERY
    # would flag quiet boxes as gaps — the exact mistake r280 corrected for
    # `trades` and `prints`.
    "character_axis_sample": ("CONDITIONAL", "batch",
                              "raw character axis readings — the corpus the "
                              "bands get fitted from while BANDS_SET=False"),
    # OTV5 r179 (LOG.4) — utils/predict_log, record only; push_series, every session on every box.
    "flush_series":      ("EVERY", "batch",  "candle-feed flush instants + commit (ns=series, r179)"),
    "forming_bar_series": ("EVERY", "batch",  "the forming 1m row each flush upserted (ns=series, r179)"),
    "tick_series":       ("EVERY", "batch",  "every main-loop tick start + its chain read (ns=dseries, r179)"),
    "marks_read_series": ("EVERY", "batch",  "every chain_marks read the bot made (ns=dseries, r179)"),
    "derived_plan_tick":        ("EVERY", "pusher", "the plan spine"),
    # v1.13 — EVERY_FULL_DAY: written only when a setup is ASKED, and on a half day none is (OTV5 r145, every entry
    # refused at the first gate). 2026-11-27: 0 objects on all boxes, the pusher's plan_tick present (see v1.13).
    "derived_plan_check":       ("EVERY_FULL_DAY", "pusher", "one row per VARIABLE per plan per tick"),
    "derived_strategy_note":    ("EVERY_FULL_DAY", "pusher", "one row per strategy EVALUATION"),
    # r519 — CONDITIONAL, as derived_level_event: the writer is edge-triggered (a row on BLOCKED / CHANGED / CLEARED),
    # so a box whose gates never changed verdict - SPX 2026-10-30, capped at 10:00 - writes none. The pusher itself
    # is still graded EVERY by derived_plan_tick / plan_check / strategy_note above.
    "derived_gate_disposition": ("CONDITIONAL", "pusher", "which rung refused, edge-triggered — silent on a day "
                                                          "with no gate change"),
    "derived_level_ledger":     ("EVERY", "pusher", "levels, operator lifecycle"),
    # r453 — the TEST engine's per-bar level EVENT log (OTV4TEST r128, 09-24).
    # CONDITIONAL: a quiet tape writes none; derived_level_ledger is the EVERY check.
    "derived_level_event":      ("CONDITIONAL", "pusher", "TEST level events — silent on a quiet tape"),
    "derived_plan_ledger":      ("CONDITIONAL", "pusher", "a plan must have been declared"),
    "derived_fire_snapshot":    ("CONDITIONAL", "pusher", "written only on a FILL"),
    "derived_character_ledger": ("CONDITIONAL", "pusher", "BANDS_SET=False since r85 — emits no state"),
    "derived_exit_counterfactual": ("CONDITIONAL", "pusher", "only when a flow exit WOULD have fired"),
    "chain_snapshots":   ("CONDITIONAL", "record", "only boxes that TRADED; NOT reconstructible after the session"),
    # v1.13 — the six streams that read ❓ UNDECLARED every day (Saturday brief 2026-11-28 §3A), declared from a LIST
    # of dt=2026-11-20..11-28: OTV5 tools/capture_all.py and the box's capture timers write them, not s3_push.
    "chain_listing":     ("EVERY", "file",   "capture: the day's option chain listing, one object per box"),
    "chain_rest":        ("EVERY", "batch",  "capture: REST chain quotes, one object per chain run"),
    "market_metrics":    ("EVERY", "batch",  "capture: TastyTrade market metrics (IV rank etc.)"),
    "option_candles_runs": ("CONDITIONAL", "file", "capture_all's option-candles run manifest; dt= is the run "
                                                   "night, a cut run resumes later - graded by morning_check"),
    "candles_full":      ("CONDITIONAL", "file", "no dt= partition (interval=/sym=/pulled=): a day board cannot "
                                                 "grade it; its readers list the pulled= keys"),
    "corporate_events":  ("CONDITIONAL", "file", "no dt= partition (kind=/sym=/pulled=): a day board cannot "
                                                 "grade it; its readers list the pulled= keys"),
    "circuit_breaker":   ("CONDITIONAL", "record", "only on a breaker trip"),
    # ⬛ r280 — SUPERSEDED, KEPT BECAUSE IT IS THE WARNING. It read
    # ("EVERY", "record", "...LIVE (r280 corrected 'never installed')") after
    # r280 REFUSED an earlier attempt to call this stream dead: QQQ
    # 2026-09-05 held 32 date dirs with a shadow unit live, and [[ASK.2]]'s
    # premise was falsified on exactly that evidence. **shadow has been
    # wrongly declared DEAD here once already.**
    # 🔴 r413 — DEAD NOW, AND THE DIFFERENCE IS THE WHOLE POINT: THIS IS A
    # DECISION, NOT AN ABSENCE. [[SHD.5]] put the stream on notice — the
    # operator's ruling, *"if it doesn't start producing some utility after
    # this weekend, it's gonna be fucking scrapped"* — and he DISABLED the
    # service fleet-wide in the week of 2026-09-15, stated 2026-09-21. An
    # absence OBSERVED is never grounds for this entry; an absence ORDERED is.
    # ⚠️ THAT DISTINCTION IS NOT PEDANTRY. [[S3.13]] deleted 492,945 raw/shadow
    # objects on a "dead stream" reading that was WRONG, and [[DOC.25]] found
    # a dead-weight list naming EIGHT LIVE STREAMS. Marking a stream DEAD from
    # a board that shows zeros is how both happened.
    # ⚠️ AND IT IS REVERSIBLE BY CONSTRUCTION: re-enable the observer and this
    # line goes back, because the classification records a RULING and not a
    # measurement. The board renders it `·` with this reason, so it is
    # retired-and-visible rather than deleted-and-forgotten.
    "shadow":            ("DEAD", "record", "observer DISABLED fleet-wide w/c 2026-09-15 on the SHD.5 ruling (recorded 2026-09-21, r413) — absence is ORDERED, not observed"),
    "theo_series":       ("DEAD", "batch",  "unsubscribed r118 after it took SPX's chain down"),
    "underlying_series": ("DEAD", "batch",  "published zero events on both symbol spaces (r125b)"),
    "orb_range":         ("DEAD", "record", "retired s3_push v1.8, 2026-08-16"),
    "orb_state":         ("DEAD", "record", "retired s3_push v1.8 — captured zero objects in 30 days"),
}


# ── r284 — ABSENCES THAT WERE INVESTIGATED AND CLOSED ──────────────────────
# (datatype, ET day, box) -> why. One entry per stream-day-box, never a wildcard:
# a rule broad enough to cover "QQQ ohlc, any day" would hide the next outage on
# the same stream, which is the whole risk of an exemption list.
ACCEPTED_LOSS = {
    ("eod", "2026-09-03", "QQQ"):
        "disk full; ~/eod/pnl_today.json is a fixed filename and the 09-04 "
        "session overwrote it (accepted 2026-09-05)",
    ("ohlc", "2026-09-03", "QQQ"):
        "disk full; the date directory was never written and eod_backfill "
        "returned STILL MISSING — DXFeed history is same-evening only "
        "(accepted 2026-09-05)",
}


def _members():
    """r457 — the tagged fleet, sorted, or [] (never the fallback list: panel()
    decides that, so the fallback is reported in one place)."""
    import instance_registry
    return sorted(instance_registry.discover_fleet() or {})


def panel():
    """The trading panel, from its ONE authority.

    🔑 The tagged fleet first; its fallback is `config.UNIVERSE`, named there
    and nowhere else (r185, r599). A copy here would be one more place one fact
    lives, which is how the fleet count sat wrong on the README for nine days.
    Raises rather than defaulting: a coverage report that silently invents its
    own expected set reports success it did not measure (dtp r250).
    """
    try:
        p = list(_members() or [])
        if p:
            return p
    except Exception as exc:                                    # noqa: BLE001
        _log("STREAMS", f"instance map unavailable ({type(exc).__name__}); "
                        f"falling back to config.UNIVERSE")
    import config
    p = list(getattr(config, "UNIVERSE", []) or [])
    if not p:
        raise RuntimeError(
            "config.UNIVERSE is empty and the instance map named no box — there "
            "is no expected set and this mode cannot grade a stream")
    return p


def _stream_days(s3):
    """Every datatype under raw/, and the dt= days each one holds. One
    delimited LIST per level — no bodies, no pagination over objects."""
    out = {}
    pg = s3.get_paginator("list_objects_v2")
    for page in pg.paginate(Bucket=BUCKET, Prefix=f"{PREFIX}/", Delimiter="/"):
        for cp in page.get("CommonPrefixes", []) or []:
            out[cp["Prefix"].rstrip("/").split("/")[-1]] = None
    return sorted(out)


def _boxes(s3, datatype, day):
    """Which `sym=` partitions exist for one stream on one day.

    ⚠️ ONE DELIMITED LIST. The prefixes come back directly, so this does not
    page over objects — which is what makes a multi-stream sweep affordable at
    all. Object COUNTS are a different, far more expensive question and live
    behind `--counts`.
    """
    out = set()
    pg = s3.get_paginator("list_objects_v2")
    for page in pg.paginate(Bucket=BUCKET,
                            Prefix=f"{PREFIX}/{datatype}/dt={day}/",
                            Delimiter="/"):
        for cp in page.get("CommonPrefixes", []) or []:
            part = cp["Prefix"].rstrip("/").split("/")[-1]
            if part.startswith("sym="):
                out.add(part[4:])
    return out


def _base(sym):
    """`NVDA_EXT` is NVDA's own non-RTH tape, not a box of its own.

    🔴 r194's guard did an EXACT string match and proposed deleting the
    extended tape of every panel symbol, because `"NVDA_EXT" != "NVDA"` passed
    straight through. A guard that matches a name FORMAT rather than an
    IDENTITY is not a guard.
    """
    return sym[:-4] if sym.endswith("_EXT") else sym


def _lineage_of(box, day=None):
    """r453 — MAIN unless strategy_registry declares the box TEST. ⚠️ If the
    registry cannot be read, every box grades as MAIN, so a TEST box shows as a
    GAP — loud, never a silently shrunk expectation.
    r508 — `day`: the engine the box ran THAT day (OTV5 from its repoint day)."""
    try:
        import strategy_registry as sr
        return sr.box_lineage(_base(box), day) or sr.MAIN
    except Exception:                                           # noqa: BLE001
        return "OTV4"


def check_streams(s3, day, want, counts=False):
    """One day's per-stream verdict. Pure lookup — no writes, no box access."""
    if not _is_session(day):
        return {"date": day, "verdict": "NOT_A_SESSION", "rows": [], "silent": []}
    partial = day < COLLECTION_START

    seen = {}
    for dtp_ in sorted(set(_stream_days(s3)) | set(STREAM_POLICY)):
        seen[dtp_] = {_base(s) for s in _boxes(s3, dtp_, day)}

    # 🔑 A BOX THAT PUSHED NOTHING IS ONE DIAGNOSIS, NOT TWENTY. Attributing
    # its absences to the box rather than to every stream is the same split
    # v1.0 makes between PUSH_DEFECT and OWNER_DOWN — different fixes.
    pushed_something = set().union(*seen.values()) if seen else set()
    silent = sorted(b for b in want if b not in pushed_something)
    live = [b for b in want if b not in silent]

    rows = []
    for dtp_ in sorted(seen):
        pol = STREAM_POLICY.get(dtp_)
        boxes = seen[dtp_]
        if pol is None:
            rows.append({"stream": dtp_, "expect": "UNDECLARED", "grain": "?",
                         "n": len(boxes), "missing": [],
                         "verdict": "UNDECLARED", "note":
                         "in the bucket and not in STREAM_POLICY — declare it "
                         "or record why it is not expected"})
            continue
        expect, grain, note = pol
        missing = []
        row_not_used = []
        # ⚠️ RESET PER ROW. A first draft read this out of `locals()`, which
        # persists across loop iterations — one accepted stream would have
        # stamped its exemption onto every stream after it.
        accepted_boxes = []
        grade = expect
        if expect == "EVERY_FULL_DAY":                        # v1.13: EVERY, except on a half day
            grade = "HALF_DAY" if _is_half_day(day) else "EVERY"
        if partial:
            verdict = "PARTIAL_BY_DESIGN"
        elif grade == "HALF_DAY":
            verdict = "HALF_DAY"
            note = HALF_DAY_NOTE + " (" + note + ")"
        elif grade == "EVERY" or expect.startswith("EVERY_LINEAGE:"):
            # r453 — EVERY_LINEAGE:<L> is EVERY graded only against boxes of
            # lineage L; every other live box is NOT USED, printed by name with
            # the policy's reason. ⚠️ ONE BRANCH, NOT TWO: a separate branch
            # first dropped the ACCEPTED_LOSS handling below (eod carries a real
            # one, QQQ 2026-09-03) and test_stream_coverage A1-A4c caught it.
            graded = live
            if expect.startswith("EVERY_LINEAGE:"):
                lin = expect.split(":", 1)[1]
                graded = [b for b in live if _lineage_of(b, day) == lin]
                row_not_used = [b for b in live if _lineage_of(b, day) != lin]
            missing = [b for b in graded if b not in boxes]
            # r284 — an absence that was investigated and closed is not a gap.
            excused = [b for b in missing if (dtp_, day, b) in ACCEPTED_LOSS]
            missing = [b for b in missing if b not in excused]
            # ⚠️ AND THE ENTRY AUDITS ITSELF. If the data turned up, the
            # exemption is stale and must be removed rather than left to
            # suppress the next real gap on that stream.
            resolved = [b for b in boxes if (dtp_, day, b) in ACCEPTED_LOSS]
            if resolved:
                verdict = "RESOLVED"
            elif excused and not missing:
                verdict = "ACCEPTED"
            else:
                verdict = "OK" if not missing else "GAP"
            accepted_boxes = excused or resolved
        elif expect.startswith("EVERY_EXCEPT:"):
            # The excused boxes are dropped from the EXPECTED set, never from
            # the report: the stream is still graded, just not against a box
            # that cannot write it.
            excused = set(expect.split(":", 1)[1].split(","))
            missing = [b for b in live if b not in boxes and b not in excused]
            verdict = "OK" if not missing else "GAP"
        elif expect.startswith("OWNER:"):
            owner = expect.split(":", 1)[1]
            if owner in silent:
                verdict = "OWNER_SILENT"
            else:
                missing = [] if owner in boxes else [owner]
                verdict = "OK" if not missing else "GAP"
        elif expect == "CONDITIONAL":
            verdict = "CONDITIONAL"
        else:
            verdict = "DEAD"
        row = {"stream": dtp_, "expect": expect, "grain": grain,
               "n": len(boxes), "missing": missing, "verdict": verdict,
               "note": note,
               "accepted": [(b, ACCEPTED_LOSS[(dtp_, day, b)])
                            for b in accepted_boxes],
               "not_used": row_not_used}
        if counts:
            row["objects"] = sum(
                _count(s3, f"{PREFIX}/{dtp_}/dt={day}/sym={b}/") for b in boxes)
        rows.append(row)
    return {"date": day, "verdict": "PARTIAL_BY_DESIGN" if partial else "JUDGED",
            "rows": rows, "silent": silent}


def report_streams(s3, days, counts=False):
    """-> exit code. Only a GAP on an EVERY stream is a failure."""
    try:
        want = panel()
    except Exception as exc:                                   # noqa: BLE001
        _log("STREAMS", f"🔴 cannot establish the expected box set: {exc}")
        _log("STREAMS", "   refusing to grade coverage against a guessed panel")
        return 2

    _log("STREAMS", f"expected boxes ({len(want)}, from the instance map): "
                    f"{', '.join(want)}")
    # ⚠️ THREE LINES, NOT ONE. This is read over Termius on a phone, where a
    # soft-wrapped sentence is a sentence nobody finishes (r210's 60-character
    # rule), and the grain is the one thing on this report that must be read.
    _log("STREAMS", "GRAIN  record = one object per row -> the count IS volume")
    _log("STREAMS", "       batch  = one object per push RUN -> it is not")
    _log("STREAMS", "       pusher = batch, and dt= is the PUSH day (C.9), so "
                    "this row")
    _log("STREAMS", "                speaks to the PUSHER and never to whether "
                    "that")
    _log("STREAMS", "                day's rows are complete")
    bad = 0
    for day in days:
        d = check_streams(s3, day, want, counts=counts)
        if d["verdict"] == "NOT_A_SESSION":
            _log("STREAMS", f"· {day}  market closed — no session, no streams")
            continue
        head = f"── {day} " + ("(PARTIAL_BY_DESIGN — before "
                               f"{COLLECTION_START})" if d["verdict"] ==
                               "PARTIAL_BY_DESIGN" else "")
        _log("STREAMS", head)
        live_n = [b for b in want if b not in d["silent"]]
        if d["silent"]:
            _log("STREAMS", f"  ⚠️ BOX_SILENT ({len(d['silent'])}): "
                            f"{', '.join(d['silent'])}")
            _log("STREAMS", "     pushed NOTHING at all — their absences are "
                            "attributed here,")
            _log("STREAMS", "     not counted against every stream below")
        for r in d["rows"]:
            mark = {"OK": "✅", "GAP": "🔴", "OWNER_SILENT": "⚠️",
                    "CONDITIONAL": "◇", "DEAD": "·", "ACCEPTED": "▪",
                    "RESOLVED": "❗", "PARTIAL_BY_DESIGN": "◐",
                    "UNDECLARED": "❓", "HALF_DAY": "◇"}[r["verdict"]]
            # ⚠️ WIDTH IS THE CONSTRAINT AND NOT TASTE — this is read over
            # Termius on a phone. The longest declared stream name is
            # `derived_exit_counterfactual` at 27, so the column is 27.
            line = (f"  {mark} {r['stream']:<27} {r['grain']:<6} "
                    f"{r['n']:>2}bx")
            if counts and "objects" in r:
                line += f" {r['objects']:>7,}o"
            if r["missing"]:
                # 🔑 EVERY LIVE BOX MISSING IS A DIFFERENT FINDING FROM ONE BOX
                # MISSING — a stream that stopped landing fleet-wide, against a
                # single box that fell behind — and they have different fixes.
                # Saying so also keeps the line inside a phone screen, which
                # fifteen comma-separated symbols would not.
                if len(r["missing"]) == len(live_n) and live_n:
                    line += f"  MISS: ALL {len(live_n)} live"
                elif len(r["missing"]) > 4:
                    line += (f"  MISS: {len(r['missing'])}/{len(live_n)} "
                             f"({','.join(r['missing'][:3])},...)")
                else:
                    line += f"  MISS: {','.join(r['missing'])}"
            _log("STREAMS", line)
            # ⚠️ THE NOTE GOES ON ITS OWN LINE. Appended, it pushed the widest
            # row past 140 characters, and a line that soft-wraps on a phone is
            # one the operator reconstructs by eye before reading (§19).
            if r["verdict"] in ("CONDITIONAL", "DEAD", "UNDECLARED", "HALF_DAY"):
                for chunk in textwrap.wrap(r["note"], 54):
                    _log("STREAMS", f"       {chunk}")
            # ⚠️ AN ACCEPTED LOSS PRINTS EVERY RUN, WITH ITS REASON. An absence
            # silently removed from the board is as bad as one that cries wolf:
            # nobody would ever learn the fleet had a hole.
            # r453 — NOT USED is printed every run, with its reason: a box
            # dropped from a stream's expectation must stay visible.
            if r.get("not_used"):
                _log("STREAMS", f"       not used: {','.join(r['not_used'])}")
                for chunk in textwrap.wrap(r["note"], 54):
                    _log("STREAMS", f"         {chunk}")
            for b, why in r.get("accepted", []):
                head = ("❗ RESOLVED — data is present; DELETE the entry"
                        if r["verdict"] == "RESOLVED"
                        else "accepted loss")
                _log("STREAMS", f"       {b}: {head}")
                for chunk in textwrap.wrap(why, 54):
                    _log("STREAMS", f"         {chunk}")
            # ⚠️ RESOLVED COUNTS AS SOMETHING TO ANSWER. A stale exemption is
            # exactly what would suppress the next real gap on that stream, so
            # it is not allowed to sit quietly at the bottom of a green board.
            if r["verdict"] in ("GAP", "UNDECLARED", "RESOLVED"):
                bad += 1
    if bad:
        _log("STREAMS", f"🔴 {bad} stream-day(s) need an answer.")
    else:
        _log("STREAMS", "✅ every EVERY-stream had all expected boxes on every "
                        "judged session.")
    return 1 if bad else 0



# ── v1.10 (SER.1) — THE TAIL CHECK ──────────────────────────────────────────
# The streams whose last object must reach the close. quote_series is the one that broke (the heaviest box-side
# series); a tuple so another stream is one entry.
TAIL_STREAMS = ("quote_series",)
TAIL_MARGIN_MIN = 15          # the newest row must be within this many minutes of the close


def _close_et(day):
    """The session close for `day` as an aware ET datetime: 16:00, or 13:00 on a half day."""
    from datetime import datetime as _dt, time as _tm
    from zoneinfo import ZoneInfo
    d = _date.fromisoformat(day)
    hh = 13 if market_calendar.is_half_day(d) else 16
    return _dt.combine(d, _tm(hh, 0), tzinfo=ZoneInfo("America/New_York"))


def _last_key_ts(s3, datatype, day, sym):
    """Epoch seconds of the newest object under one stream/day/box (the key's top ts), or None. LIST only."""
    best = None
    pg = s3.get_paginator("list_objects_v2")
    for page in pg.paginate(Bucket=BUCKET, Prefix=f"{PREFIX}/{datatype}/dt={day}/sym={sym}/"):
        for o in page.get("Contents", []) or []:
            name = o["Key"].rsplit("/", 1)[-1]
            try:
                t = int(name.split("-", 1)[0]) / 1000.0
            except ValueError:
                continue
            best = t if best is None or t > best else best
    return best


def check_tail(s3, day, want, streams=TAIL_STREAMS):
    """-> {"date", "verdict", "need", "rows": [{stream, box, last, verdict}]}. Pure lookup."""
    if not _is_session(day):
        return {"date": day, "verdict": "NOT_A_SESSION", "rows": []}
    from datetime import timedelta as _td
    need = _close_et(day) - _td(minutes=TAIL_MARGIN_MIN)
    rows = []
    for st in streams:
        for b in want:
            t = _last_key_ts(s3, st, day, b)
            if t is None:
                v = "MISSING"
            else:
                v = "OK" if t >= need.timestamp() else "TRUNCATED"
            rows.append({"stream": st, "box": b, "last": t, "verdict": v})
    return {"date": day, "verdict": "JUDGED", "need": need, "rows": rows}


def report_tail(s3, days, want=None):
    """-> exit code: 1 when any box's TAIL_STREAMS stream ends before the close minus the margin, or is absent."""
    from datetime import datetime as _dt
    from zoneinfo import ZoneInfo
    et = ZoneInfo("America/New_York")
    if want is None:
        try:
            want = panel()
        except Exception as exc:                               # noqa: BLE001
            _log("TAIL", f"🔴 cannot establish the expected box set: {exc}")
            return 2
    bad = 0
    for day in days:
        d = check_tail(s3, day, want)
        if d["verdict"] == "NOT_A_SESSION":
            _log("TAIL", f"· {day}  market closed — no session")
            continue
        _log("TAIL", f"── {day}  newest object must reach {d['need'].strftime('%H:%M')} ET")
        for r in d["rows"]:
            last = ("-" if r["last"] is None
                    else _dt.fromtimestamp(r["last"], et).strftime("%H:%M"))
            if r["verdict"] == "OK":
                continue
            bad += 1
            _log("TAIL", f"  🔴 {r['stream']:<14} {r['box']:<6} last {last}  {r['verdict']}")
        ok_n = sum(1 for r in d["rows"] if r["verdict"] == "OK")
        _log("TAIL", f"  {ok_n}/{len(d['rows'])} box-stream(s) reach the close")
    if bad:
        _log("TAIL", f"🔴 {bad} box-stream-day(s) end before the close.")
    else:
        _log("TAIL", "✅ every tail stream reaches the close on every judged session.")
    return 1 if bad else 0


def _log(tag, msg):
    print(f"[{tag:<9}] {msg}")


def _client():
    return boto3.client("s3", region_name=REGION)


def _count(s3, prefix):
    """Objects under a prefix. LIST only — never fetches a body."""
    n = 0
    pg = s3.get_paginator("list_objects_v2")
    for page in pg.paginate(Bucket=BUCKET, Prefix=prefix):
        n += len(page.get("Contents", []) or [])
    return n


def _dt_days(s3, datatype):
    """Every dt= partition present under raw/<datatype>/."""
    days = set()
    pg = s3.get_paginator("list_objects_v2")
    for page in pg.paginate(Bucket=BUCKET, Prefix=f"{PREFIX}/{datatype}/",
                            Delimiter="/"):
        for cp in page.get("CommonPrefixes", []) or []:
            part = cp["Prefix"].rstrip("/").split("/")[-1]
            if part.startswith("dt="):
                days.add(part[3:])
    return sorted(days)


HALF_DAY_NOTE = ("half day (13:00 close): no entries, no setup asked (OTV5 r145) - silent is expected; "
                 "derived_plan_tick still grades the pusher")


def _is_half_day(day):
    """v1.13 — a listed 13:00 early close (the repo's own calendar). Unknown: False, so the day is graded EVERY."""
    try:
        return bool(market_calendar.is_half_day(_date.fromisoformat(day)))
    except Exception:                                          # noqa: BLE001
        return False


def _is_session(day):
    """v1.1 — was the market open? Weekends AND holidays, via the repo's own
    calendar rather than a weekday test, because a holiday looks exactly like
    a defect otherwise."""
    try:
        return market_calendar.is_trading_day(_date.fromisoformat(day))
    except Exception:                                          # noqa: BLE001
        return True        # unknown date format: judge it rather than excuse it


def check_date(s3, day):
    """One date's verdict. Pure lookup — no side effects."""
    row = {"date": day}
    if not _is_session(day):
        # v1.1 — no session, no bars. Reported, not skipped.
        row.update({"VIX_1m": 0, "VIX_1d": 0, "owner_candles": 0,
                    "verdict": "NOT_A_SESSION"})
        return row
    for name, (datatype, sym, interval) in EXPECTED_STREAMS.items():
        row[name] = _count(
            s3, f"{PREFIX}/{datatype}/dt={day}/sym={sym}/interval={interval}/")
    row["owner_candles"] = _count(
        s3, f"{PREFIX}/{datatype}/dt={day}/sym={OWNER}/")
    if day < COLLECTION_START:
        # v1.1 — the first push shipped whatever history survived on each box,
        # so a thin pre-collection date is expected and proves nothing either
        # way. Never a defect, never counted as coverage.
        row["verdict"] = "PARTIAL_BY_DESIGN"
    elif row["VIX_1m"] > 0:
        row["verdict"] = "OK"
    elif row["owner_candles"] > 0:
        row["verdict"] = "PUSH_DEFECT"      # SPX pushed candles, VIX missing
    else:
        row["verdict"] = "OWNER_DOWN"       # SPX pushed nothing that day
    return row


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="VIX coverage in the S3 warehouse (read-only, LIST only)")
    ap.add_argument("--date", default=None, help="check a single YYYY-MM-DD")
    ap.add_argument("--since", default=None, help="check every dt= from this date")
    ap.add_argument("--last", type=int, default=10,
                    help="if neither --date nor --since: the N most recent dt= "
                         "partitions present in the bucket (default 10)")
    ap.add_argument("--json", default="", help="also write the rows to this path")
    ap.add_argument("--streams", action="store_true",
                    help="v1.2 — per-stream, per-day, per-box coverage across "
                         "EVERY declared stream (LIST only)")
    ap.add_argument("--counts", action="store_true",
                    help="with --streams: also count objects per stream-day. "
                         "This PAGES OVER OBJECTS and is much slower; presence "
                         "is the decisive check and counts are the extra.")
    ap.add_argument("--tail", action="store_true",
                    help="v1.10 — the newest object of each TAIL_STREAMS stream per box must reach the close "
                         "minus 15 min (LIST only)")
    args = ap.parse_args(argv)

    try:
        s3 = _client()
        present = _dt_days(s3, "candles")
    except Exception as exc:                                   # noqa: BLE001
        _log("COVERAGE", f"cannot list the bucket: {exc}")
        return 2

    if not present:
        _log("COVERAGE", f"no candle partitions under s3://{BUCKET}/{PREFIX}/candles/")
        return 1

    if args.date:
        days = [args.date]
    elif args.since:
        days = [d for d in present if d >= args.since]
    else:
        days = present[-args.last:]

    # v1.2 — ADDITIVE. `--streams` is its own report with its own exit code;
    # the VIX report below is byte-for-byte the v1.1 behaviour, because a menu
    # item that quietly starts answering a different question is worse than a
    # second item.
    if args.streams:
        return report_streams(s3, days, counts=args.counts)
    if args.tail:
        return report_tail(s3, days)

    rows = [check_date(s3, d) for d in days]    # v1.1 — only two verdicts are failures. NOT_A_SESSION and
    # PARTIAL_BY_DESIGN are explanations, and treating an explanation as a
    # failure is how an alarm stops being read.
    missing = [r for r in rows
               if r["verdict"] in ("PUSH_DEFECT", "OWNER_DOWN")]

    _log("COVERAGE", f"s3://{BUCKET}/{PREFIX}/candles/ — {len(rows)} date(s) checked")
    for r in rows:
        mark = {"OK": "✅", "PUSH_DEFECT": "🔴", "OWNER_DOWN": "⚠️",
                "NOT_A_SESSION": "·", "PARTIAL_BY_DESIGN": "◐"}[r["verdict"]]
        _log("COVERAGE",
             f"  {mark} {r['date']}  VIX 1m={r['VIX_1m']:<4} 1d={r['VIX_1d']:<3} "
             f"{OWNER} candles={r['owner_candles']:<4} {r['verdict']}")

    if missing:
        defects = [r["date"] for r in missing if r["verdict"] == "PUSH_DEFECT"]
        downs = [r["date"] for r in missing if r["verdict"] == "OWNER_DOWN"]
        if defects:
            _log("COVERAGE", f"🔴 PUSH DEFECT on {len(defects)}: {', '.join(defects)} "
                             f"— {OWNER} warehoused its own candles but no VIX. "
                             f"The data existed on the box and did not land.")
        if downs:
            _log("COVERAGE", f"⚠️ {OWNER} pushed nothing on {len(downs)}: "
                             f"{', '.join(downs)} — VIX has a single writer, so "
                             f"those days have no VIX anywhere once control is severed.")
    else:
        _sess = sum(1 for r in rows if r["verdict"] == "OK")
        _skip = len(rows) - _sess
        _log("COVERAGE", f"✅ every trading day checked has VIX 1m in the "
                         f"warehouse ({_sess} session(s); {_skip} not judged — "
                         f"non-session or pre-collection)")

    if args.json:
        try:
            with open(args.json, "w", encoding="utf-8") as fh:
                json.dump({"bucket": BUCKET, "owner": OWNER, "rows": rows}, fh,
                          indent=2)
            _log("COVERAGE", f"wrote {args.json}")
        except Exception as exc:                               # noqa: BLE001
            _log("COVERAGE", f"could not write {args.json}: {exc}")

    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
