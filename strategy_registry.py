# day_trader_pro/strategy_registry.py — v1.15
# v1.15 (2027-01-01) — dtp r643 / REG.1 (control's missing half of OTV5 r246 FADE.3). FADE IS REGISTERED, AS PAPER ONLY. OTV5
#   r246 (landed 2026-12-31 22:14 UTC) added FADE, the 15:45 SPX trend fade (a 15-wide 0DTE SPXW debit spread, one a day,
#   settled at intrinsic, trades row strategy FADE, paper_trade 1, lineage OTV5): box flag `fade` (off | paper_only only,
#   default off; SPX paper_only), plan_state FLAG row, order_router NEVER_LIVE. dtp r640 (its brief half) landed first and
#   never registered it, so code("FADE") was "?FAD", trade_report's PROVENANCE called its rows UNREGISTERED and
#   check_strategy_registry went red at R2 / R11 the moment r246 became OTV5 HEAD. NEW PAPER and PAPER_ONLY: a third,
#   separate table - a setup that trades PAPER ONLY while it is evaluated (config.PAPER_SETUPS names the same set). It
#   decodes (code FADE) and status() reads PAPER_ONLY, never LIVE: it is NOT in REGISTRY (the live set), so no reader that
#   asks status() == LIVE (weekly_facts' live book, fit_readiness' list) counts it, and going cash later (OTV5 FADE.4)
#   moves it to REGISTRY and config's live list. check_strategy_registry v1.9 R13 pins it.
# v1.14 (2026-11-27) — dtp r593 / FLEETCUT.1 — COMMENT ONLY: NVDA, AMD, META, CRM and AVGO were retired 2026-11-27 (the
#   operator terminates the instances) and AAL left config.UNIVERSE; all six STAY in MAIN_BOXES / TEST_BOXES and in
#   OTV5_SINCE, exactly as MU and PLTR did at r455, so the rows they wrote keep their lineage (removing one turns its
#   rows UNKN). config.RETIRED_BOXES is the retirement declaration; tests/test_panel_mirror.py C6 pins this.
# v1.13 (2026-11-23) — dtp r579 / TRIM.2 (control's half of OTV5 r153). LiquidityHunt and OGAP leave REGISTRY for
#   HISTORICAL: OTV5 r153 makes both DORMANT with no switch and no flag key on every box (the operator, 2026-11-23: "The
#   hunt & OGAP are trash. Retire them both after this session today."). Their codes HUNT and OGAP stay, so their
#   warehouse rows (to 2026-11-23) decode as before; the OTV5 code is kept for the purge. check_strategy_registry R11
#   pins the move. Breakout's r556 pattern; the dtp report purge comes later.
# v1.12 (2026-11-22) — dtp r577 / OGAP.4 — COMMENT ONLY: OGAP is no longer "QQQ paper only"; OTV5 r149 paper-trades it
#   on every box (the operator, 2026-11-22: "I honestly want it paper Trading on all of them"), dormant on a live box. Its code, lineage and row are unchanged.
# v1.11 (2026-11-14) — dtp r559 / B5.6 (the 11-14 Saturday brief section 5 item 6). lineages_for is DELETED: no
#   caller anywhere. The lineage data it read (REGISTRY[n][2], HISTORICAL[n][1]) stays; resolve_lineage and
#   box_lineage are the readers. No behaviour change. Gate tests/check_dead_defs_gone.py.
# v1.10 (2026-11-14) — dtp (OGAP.1). OGAP (OTV5 strategy/ogap.py, Park's friend's opening-gap trade, QQQ paper) joins REGISTRY as
#   "OGAP": it is an ACTIVE HOUR plan in OTV5's plan_state.TABLE, so check_strategy_registry R11 needs it here.
# v1.9 (2026-11-14) — dtp r556 / WS.3 TRIM. Breakout leaves REGISTRY for HISTORICAL: OTV5 r110 makes it DORMANT with no
#   switch and takes it off the roster (the operator, 2026-11-14: "Concur"; WS.3: the fitted gates failed blind, window
#   EV -$11.73/trade [-59.33, +41.68], n=120). Its code BRKO stays, so its warehouse rows (to 2026-11-13) decode as
#   before; the OTV5 code is kept for a revisit. check_strategy_registry R11 pins the move.
# v1.8 (2026-11-09) — dtp r544 / RETIRE.5. GEXPinButterfly leaves REGISTRY for HISTORICAL: OTV5 r97 cut it (DORMANT from
#   2026-11-09) and OTV5 r103 removes its code (the operator, 2026-11-08: "I concur on both, in that order"). Its code
#   GEXB stays, so its warehouse rows (to 2026-11-03) decode as before. check_strategy_registry R11 (red since r97) is
#   green again. Nothing else changes.
# v1.7 (2026-11-08) — dtp r538 / RETIRE.3. The TrendCreditSpread history row says its log-only shadow is deleted (OTV5
#   r88; the operator, 2026-11-08: "Delete"); the code TCST stays to decode its historical trades. Nothing else changes.
# v1.6 (2026-10-31) — dtp r519. PARK IS REGISTERED, AND THE REGISTRY LISTS ONLY WHAT TRADES. code("PARK") returned the
#   unregistered tag "?PAR", so every (lineage, code) rollup printed the week's biggest book as ?PAR (Saturday brief
#   2026-10-31 §6, R5). The operator, on R5: "No to PARC & it was never an active strategy. Also, don't list the
#   retired strategies either. They're no longer relevant to this repo." So:
#   - REGISTRY is the LIVE set, and it is exactly OTV5's ACTIVE trading plans (strategy/plan_state.TABLE): Runaway,
#     Breakout, Hunt, the pin fly, and PARK -> "PARK". PARC is NOT registered (its rows, if any, render ?PAR, visibly
#     unregistered, as the operator's ruling wants).
#   - The retired strategies LEAVE it: ORBStrategy (operator 2026-10-12: "We are not bringing it back"), VOLT and
#     ATPButterfly (off 2026-10-02, ROSTER.1), SweepCreditSpread and TrendCreditSpread (2026-10-03: "Retire the sweep
#     & TCS"; TCS runs since OTV5 r57 as a log-only SHADOW that writes shadow_trades.db, never trades), ORCS (2026-10-
#     04: "Retire it on this repo"), IronCondorStrategy (permanently dormant, no entry of its own since OTV4TEST r249),
#     and the r240 pair SweepReversal / ContinuationStrategy.
#   ⚠️ THEY ARE NOT DELETED, AND THIS IS THE TRADE-OFF, STATED. Their trades are in the S3 corpus (ORB alone is 09-02..
#   10-02 on fifteen boxes), and code() is what every rollup prints for them: deleted, every historical ORB row would
#   read "?ORB" and land in trade_report's "UNREGISTERED - add them to strategy_registry" block, telling the reader to
#   re-add what the operator retired. So their codes move to HISTORICAL: a decode table for rows already written, not
#   a list of strategies. Nothing enumerates it as the corpus; status() reads RETIRED; resolve_lineage never read the
#   strategy at all and is unchanged. Gate: tests/check_strategy_registry.py v1.4 R2, R4, R5, R11, R12.
# v1.5 (2026-10-25) — r508 / OPS.73. A BOX THAT IS REPOINTED TO OTV5 IS DECLARED OTV5 FROM ITS REPOINT DAY. The
#   operator, 2026-10-25 (on moving the box map at the repoint): "Yes, that all sounds good". OTV5_SINCE names each box
#   repointed to OTV5 and the first ET day it ran OTV5; box_lineage(box, day) is THE one reader of the box map: OTV5
#   on/after that day, else TEST_BOXES / MAIN_BOXES as before. So an untagged row a box wrote BEFORE its repoint keeps
#   its old engine and one written after it is OTV5 - history is never relabelled. A row with no day keeps the old map.
#   resolve_lineage and warehouse_coverage._lineage_of read it. A tagged row still wins (step 1, unchanged).
# v1.4 (2026-10-25) — r503 / OPS.68. THE THIRD ENGINE IS "OTV5". The OTV5 tree stamps every new trade row
#   lineage "OTV5" from OTV5 r8 on (the operator, 2026-10-25: scrub the test identity "to avoid confusion
#   between where the lineage separates"; on this change: "just send it"). This module's own rule, written
#   for exactly this day: "if a TEST box goes live, do NOT retag its history ... Add a new lineage instead."
#   OTV5 joins LINEAGES, so a tagged OTV5 row resolves to OTV5 at step 1. Without it, step 1 misses and the
#   box map (step 2) labels every legacy-fleet OTV5 row as OTV4 - the contamination resolve_lineage exists
#   to prevent. Rows already tagged OTV4 or TEST keep their tags. ⚠️ THE BOX MAP IS NOT MOVED HERE: it serves
#   only untagged rows and warehouse_coverage's per-box stream grading, and a box changes engine at the
#   managed repoint, not before; moving MAIN_BOXES then is the repoint's follow-up. Gate:
#   tests/check_strategy_registry.py R9.
# v1.3 (2026-10-03) — r460 / OPS.65. REGISTERS OpeningRangeCreditSpread (ORCS),
#   TEST-only: OTV4TEST r203 writes it from 2026-10-05. Operator: "It will be a
#   part of the corpus, if it's running the repo code." Unregistered, its rows
#   would read as a visible ?ORC tag rather than as its own strategy.
# v1.2 (2026-10-03) — r457 / OPS.64. THE PRODUCTION ENGINE IS NAMED "OTV4".
#   Operator: *"Instead of 'MAIN' I would prefer 'OTV4'"*. The value of `MAIN`
#   (the Python name is unchanged so no reader moves) is now "OTV4", which is
#   what otv4's trade_logger stamps on every new row from r457. A row tagged
#   with the legacy literal "MAIN" still resolves to it. MAIN_BOXES/TEST_BOXES
#   remain ONLY for rows written before the producers tagged.
# v1.1 (2026-09-29) — r455 / OPS.62. COMMENT ONLY: a retired box STAYS in
#   MAIN_BOXES. MU and PLTR were terminated 09-29; dropping them would turn
#   every post-epoch row they wrote UNKN in the Saturday MAIN vs TEST.
# v1.0 (2026-09-25) — r426 / OPS.50. ONE REGISTRY FOR TWO ENGINES.
#   Operator, 2026-09-24, on inheriting the TEST boxes: *"we also have
#   different trading strategies that you're going to have to enumerate in the
#   rollup reports. They officially become part of this corpus because they're
#   going to be managed and monitored here."*
#
#   🔴 STRATEGY NAME IS NOT A KEY ANY MORE, AND THAT IS MEASURED RATHER THAN
#   FEARED. Six strategy names exist in BOTH engines and every one of them is
#   different code — md5 differs on all six and the sizes differ by 14-44% in
#   both directions (sweep_credit_spread 106,283B MAIN vs 59,356B TEST;
#   gex_pin_butterfly 51,640B vs 62,858B). TEST also carries a whole *_plan
#   family MAIN does not have. Summing `ORBS` across lineages pools two
#   different designs, which is exactly the error r421 recorded for pre- and
#   post-epoch TrendCreditSpread — except there it was a risk and here the
#   hashes make it a certainty. EVERY per-strategy row is keyed
#   (lineage, code) and the two are NEVER added together.
#
#   🔑 WHY A CODE AT ALL: r202/dtp-r268 — the reader is a phone, Termius wraps
#   at ~60 characters and the trade row is 43. The codes were already here and
#   already four-ish characters; this makes them uniformly FOUR so the column
#   is fixed width, and gives the TEST strategies codes of their own.
#
#   ⚠️ THE TWO COPIES HAD ALREADY DRIFTED. `_STRAT_ABBR` lived in BOTH
#   dtp/trade_report.py (8 entries) and otv4/query.py (10) — the shared 8
#   agreed, but CondorManagement/CMGT and CreditRoll/ROLL existed only in otv4.
#   Nothing noticed. This module is the owner; otv4 mirrors it and
#   check_strategy_registry R5 pins them, the same way test_panel_mirror pins
#   UNIVERSE across three repos.
#
#   ⚠️ AND THE OLD FALLBACK IS THE DEFECT THIS CHANGE EXISTS TO CLOSE. r202's
#   rule is right — an unknown name is TRUNCATED, NEVER DROPPED, because a
#   blank column hides a strategy nobody registered. But `n[:4].upper()` was
#   safe with ONE engine and is not with two: LiquidityHunt renders `LIQU` and
#   Breakout renders `BREA` — not blank, not flagged, just quietly not the code
#   the operator assigned. A WRONG BUT PLAUSIBLE CODE IS WORSE THAN AN OBVIOUS
#   UNKNOWN, so the fallback still renders (never blank) and now renders
#   VISIBLY unregistered, and the rollup names the unmapped set out loud.
"""The strategy corpus: what exists, what it is called, and which engine made it."""

# ── lineages ────────────────────────────────────────────────────────────────
# 🔑 LINEAGE NAMES THE ENGINE. The tag is TEST by the operator's decision
# (2026-09-24), and the tradeoff is recorded here rather than re-argued: I
# proposed LABS because "test" reads as a STATUS, and a status can change — if
# a TEST box is later promoted to live trading, every trade already written
# keeps a tag that now describes the box wrongly. The operator chose TEST for
# legibility, which is the stronger day-to-day argument. ⚠️ THE CONSEQUENCE TO
# WATCH: if a TEST box goes live, do NOT retag its history — the tag records
# WHICH ENGINE produced the trade, and that never changes. Add a new lineage
# instead.
MAIN = "OTV4"          # options-trader-v4 — the production engine (r457: was "MAIN")
TEST = "TEST"          # options-trader    — the second engine (SOFI, AAL)
OTV5 = "OTV5"          # OTV5              — the third engine, stamped from OTV5 r8 (v1.4)
# 🔴 "TEST" IS NOT A LICENCE TO FILTER. The TEST tree is intended to
# SUPERSEDE mainline in place, at which point this tag will label REAL
# PRODUCTION TRADES — correct by this module's own definition, since the tag
# names which ENGINE produced a trade and that never changes, but a trap for
# any reader that reads "TEST" as "not real" and drops it. Nothing here does:
# rows are KEYED by lineage and never excluded, and lineage_block enumerates
# rather than filters. Do not add a "skip TEST" anywhere without the
# operator saying so explicitly — a silently dropped lineage is a silently
# wrong P&L.
UNKNOWN = "UNKN"
LINEAGES = (MAIN, TEST, OTV5)

# 🔴 THE TEST BOXES FIRST EXISTED ON THIS ET DAY. Before it, every trade in the
# corpus came from MAIN by construction, so an untagged old row is provably
# MAIN. On or after it, an untagged row cannot be dated into an engine.
TEST_EPOCH = "2026-09-25"

# ── which engine each box runs — DECLARED, and a STOPGAP ────────────────────
# 🔑 Neither producer writes a `lineage` field yet. Until they do, this map is
# how a row written TODAY gets attributed, and without it every trade from
# 2026-09-25 onward would read UNKN — correct but useless.
# ⚠️ THIS IS A DECLARATION, NOT AN INFERENCE, and the difference matters. It is
# not "SOFI sounds like a test symbol"; it is the operator's statement of which
# boxes run which engine, written down where it can be grepped and corrected.
# The fleet is small and fully enumerated, so this is the instance map's engine
# column and nothing cleverer.
# 🔴 IT IS SUPERSEDED THE MOMENT THE PRODUCERS TAG. resolve_lineage checks the
# RECORD FIRST, so a tagged row ignores this map entirely — which means this
# becomes vestigial rather than wrong, and that is the point. A box that
# changes engine must be moved here until then.
# ⚠️ A BOX THAT IS IN NEITHER LIST RESOLVES TO UNKN AND IS REPORTED. A new box
# nobody declared must not be silently counted as production (§0.5).
TEST_BOXES = ("SOFI", "AAL")
# ⚠️ A RETIRED BOX STAYS HERE. MU and PLTR were terminated 2026-09-29, but their
# history is MAIN; removing them would turn every post-epoch row they wrote UNKN.
# r593: the same for NVDA, AMD, META, CRM and AVGO (retired 2026-11-27) and AAL (TEST_BOXES above).
MAIN_BOXES = ("SPX", "QQQ", "NVDA", "TSLA", "META", "AMZN", "GOOGL", "AMD",
              "AVGO", "MU", "PLTR", "NFLX", "CRM", "UNH", "CVX", "SMH")

# r508 — box -> the first ET day it ran OTV5 (its managed repoint and install). A DECLARATION, like the two lists
# above: a box is added here when it is repointed, not before.
# 2026-10-25: SOFI (fleet.py repoint --sha), NVDA (reinstall), and the other twelve through menu 43 (repoint --sha +
# the full install), all at OTV5 r19 6dc63e2 or earlier OTV5 pins; their first OTV5 session is 2026-10-26.
OTV5_SINCE = {
    "SOFI": "2026-10-25",
    "NVDA": "2026-10-25",
    "AMD": "2026-10-25",
    "AMZN": "2026-10-25",
    "AVGO": "2026-10-25",
    "CRM": "2026-10-25",
    "CVX": "2026-10-25",
    "GOOGL": "2026-10-25",
    "META": "2026-10-25",
    "NFLX": "2026-10-25",
    "QQQ": "2026-10-25",
    "SPX": "2026-10-25",
    "TSLA": "2026-10-25",
    "UNH": "2026-10-25",
}


def box_lineage(box, day=None):
    """The engine a BOX ran on `day` (ET, YYYY-MM-DD), or None for an undeclared box. OTV5 on/after the box's
    OTV5_SINCE day; otherwise the TEST / MAIN declaration. A missing day keeps the older declaration."""
    b = str(box or "").strip().upper()
    since = OTV5_SINCE.get(b)
    d = str(day or "").strip()[:10]
    if since and d and d >= since:
        return OTV5
    if b in TEST_BOXES:
        return TEST
    if b in MAIN_BOXES:
        return MAIN
    return None


LIVE, RETIRED = "live", "retired"
PAPER_ONLY = "paper_only"      # v1.15 (r643): status of a PAPER entry - never LIVE, never cash

# ── the registry: what TRADES ───────────────────────────────────────────────
# code, status, which engines declare it, and what replaced it if retired.
# v1.6 — the LIVE set only, and it is OTV5's ACTIVE trading plans (strategy/plan_state.TABLE, default ACTIVE, HOUR
# category, PARC excluded by ruling). check_strategy_registry R11 pins the two, so a plan switched on or off in OTV5
# turns this red until it is moved here or to HISTORICAL. The lineages say which engines have written the name.
REGISTRY = {
    "RunawayContinuation":  ("RWAY", LIVE,    (MAIN, TEST, OTV5), None),
    # r519 — OTV5's PARK (strategy/park.py, the 11:00 debit held to 15:45). Was the unregistered "?PAR".
    "PARK":                 ("PARK", LIVE,    (OTV5,),            None),
}

# ── paper only: setups under evaluation that never trade cash (v1.15, r643) ─
# 🔑 Not REGISTRY: REGISTRY is the live set every status() == LIVE reader counts. Not HISTORICAL: a PAPER setup trades
# today. The same names as config.PAPER_SETUPS, and exactly the OTV5 setups that cannot go live (a box flag key with no
# `on` value, or execution/order_router.NEVER_LIVE); check_strategy_registry R13 pins all three.
# name -> (code, which engines write it, what it is and why it is paper, by whose ruling)
PAPER = {
    "FADE":                 ("FADE", (OTV5,), "OTV5 r246 FADE.3 (2026-12-31): the 15:45 SPX trend fade, a 15-wide 0DTE SPXW "
                             "debit spread settled at intrinsic; box flag fade = paper_only on SPX, NEVER_LIVE until FADE.4; "
                             "the operator, 2026-12-30: PAPER ONLY on every box, the live SPX box included"),
}

# ── retired: a DECODE TABLE for rows already written, NOT a list ───────────
# 🔴 v1.6 — the operator, 2026-10-31: "don't list the retired strategies either. They're no longer relevant to this
# repo." They are not listed: nothing reads this map as the corpus, and a new retired name goes here only if it has
# rows in the warehouse. But their codes stay decodable, because their trades are history every rollup still reads,
# and code() returning "?ORB" for a month of ORB rows would tell the reader to re-register a retired strategy.
# name -> (code, which engines wrote it, what superseded it or None, when and by whose ruling)
HISTORICAL = {
    "ORBStrategy":          ("ORBS", (MAIN, TEST), None, "retired 2026-10-12, operator: \"We are not bringing it back\""),
    "VOLT":                 ("VOLT", (TEST,),      None, "off 2026-10-02 (ROSTER.1, OTV4TEST r187); STRK.1 retired with it"),
    "ATPButterfly":         ("ATPB", (TEST,),      None, "off 2026-10-02, operator: \"Turn off the ATP\""),
    "GEXPinButterfly":      ("GEXB", (MAIN, TEST, OTV5), None, "cut 2026-11-09 (OTV5 r97), code removed OTV5 r103; operator: \"I concur on both, in that order\""),
    "Breakout":             ("BRKO", (TEST, OTV5),       None, "dormant from 2026-11-16 (OTV5 r110, WS.3 TRIM; code kept); operator: \"Concur\""),
    "LiquidityHunt":        ("HUNT", (TEST, OTV5),       None, "retired 2026-11-23 after the session (OTV5 r153, TRIM.2; code kept for the purge); operator: \"The hunt & OGAP are trash\""),
    # OGAP.1 (2026-11-14) — OTV5's OGAP (strategy/ogap.py), Park's friend's ORB-GAP; paper on every box from OTV5 r149.
    "OGAP":                 ("OGAP", (OTV5,),            None, "retired 2026-11-23 after the session (OTV5 r153, TRIM.2; code kept for the purge); operator: \"Retire them both\""),
    "SweepCreditSpread":    ("SWPT", (MAIN, TEST), None, "retired 2026-10-03, operator: \"Retire the sweep & TCS\""),
    # TCS: retired as a trade 2026-10-03; its OTV5 r57 log-only shadow was deleted by OTV5 r88 (RETIRE.3, 2026-11-08,
    # operator: "Delete") without ever booking a row. The code stays to decode its historical trades.
    "TrendCreditSpread":    ("TCST", (MAIN, TEST), None, "retired 2026-10-03; its log-only shadow deleted OTV5 r88"),
    "OpeningRangeCreditSpread": ("ORCS", (TEST,),  None, "retired 2026-10-04 (PREM.6), operator: \"Retire it on this repo\""),
    "IronCondorStrategy":   ("CNDR", (MAIN, TEST), None, "permanently dormant, no entry of its own (OTV4TEST r249)"),
    # r240 — SUPERSEDED by a strategy rather than abandoned; ContinuationStrategy 9 trades, SweepReversal 1.
    "SweepReversal":        ("SWPR", (MAIN,), "SweepCreditSpread",   "r240"),
    "ContinuationStrategy": ("CONT", (MAIN,), "RunawayContinuation", "r240"),
}

# ── management plans, NOT strategies ────────────────────────────────────────
# 🔑 Operator, 2026-09-25: *"condor management & roll are not separate
# strategies, they are management plans."* They share the strategy column and
# must keep their codes, but they never own a P&L row of their own — a
# management action adjusts a position some STRATEGY opened.
#
# 🔴 AND NO CONDOR HAS EVER FORMED. The operator: *"previously the first leg
# used to count as part of the condor — while technically correct, a vertical
# spread is not a condor."* He is right, and it is measured. All 8
# IronCondorStrategy rows in the pre-epoch warehouse corpus are SINGLE
# VERTICALS: setup_type is 1h_fork_put_credit_spread (5) or
# 1h_fork_call_credit_spread (3); condor_leg_num is 0 on EVERY row so no second
# leg was ever written; upper_strike, lower_strike and center_strike are None on
# every row; ZERO rows carry a four-leg structure; and two rows' exit_reason
# says "(lone 15%)" in the system's own words.
# ⚠️ SO CNDR's 8 TRADES ARE CREDIT VERTICALS WEARING THE CONDOR'S NAME, and
# anyone reading them as condor performance is measuring something else. This
# also explains CMGT and ROLL cleanly: management has never fired because there
# has never been a condor to manage.
# 📊 CMGT and ROLL: 0 occurrences across 20 fleet bundles / 725 trades, in BOTH
# repos. ⚠️ THE TWO CODES ARE THEREFORE UNEXERCISED — carried because dropping a
# code that has never fired is how it comes back wrong, but nothing has ever
# validated them end to end.
MANAGEMENT = {"CondorManagement": "CMGT", "CreditRoll": "ROLL"}

CODES = {n: v[0] for n, v in REGISTRY.items()}
CODES.update({n: v[0] for n, v in HISTORICAL.items()})     # v1.6: history decodes; it is not listed
CODES.update({n: v[0] for n, v in PAPER.items()})          # v1.15: paper only decodes; it is not listed
CODES.update(MANAGEMENT)

UNREGISTERED_PREFIX = "?"


def code(name) -> str:
    """The 4-char code, or a VISIBLY unregistered tag — never blank (r202)."""
    n = str(name or "?").strip()
    if n in CODES:
        return CODES[n]
    return (UNREGISTERED_PREFIX + n[:3].upper()) if n else "?"


def is_registered(name) -> bool:
    return str(name or "").strip() in CODES


def status(name) -> str:
    n = str(name or "").strip()
    e = REGISTRY.get(n)
    if e:
        return e[1]
    if n in PAPER:                          # v1.15 (r643): paper only, never LIVE
        return PAPER_ONLY
    return RETIRED if n in HISTORICAL else UNKNOWN


def superseded_by(name):
    n = str(name or "").strip()
    e = REGISTRY.get(n)
    if e:
        return e[3]
    h = HISTORICAL.get(n)
    return h[2] if h else None


def resolve_lineage(rec, entry_day=None) -> str:
    """The engine that produced a trade.

    🔑 ORDER MATTERS AND IS DELIBERATE:
      1. the record's own tag — always wins, and makes everything below dead
         code the moment both producers ship it;
      2. the DECLARED box->engine map — a fact, not a guess;
      3. the epoch — provable for history, since the TEST boxes did not exist;
      4. UNKN, reported, never silently MAIN.
    ⚠️ Defaulting-to-mine is how a corpus gets contaminated, so there is no
    step that guesses MAIN for a row that could be either.
    """
    rec = rec or {}
    lin = str(rec.get("lineage") or "").strip().upper()
    if lin in LINEAGES:
        return lin
    if lin == "MAIN":                     # r457 — the pre-rename literal
        return MAIN
    box = str(rec.get("symbol") or rec.get("box") or "").strip().upper()
    day = str(entry_day or rec.get("_date") or "").strip()[:10]
    by_box = box_lineage(box, day)          # r508: date-aware (OTV5 from the box's repoint day)
    if by_box:
        return by_box
    if day and day < TEST_EPOCH:
        return MAIN
    return UNKNOWN


def row_key(rec, entry_day=None):
    """(lineage, code) — the ONLY safe key for a per-strategy row."""
    return (resolve_lineage(rec, entry_day), code((rec or {}).get("strategy")))


def label(rec, entry_day=None) -> str:
    """'MAIN/ORBS' — what a rollup row is called."""
    lin, c = row_key(rec, entry_day)
    return f"{lin}/{c}"
