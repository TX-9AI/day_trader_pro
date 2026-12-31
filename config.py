# day_trader_pro/config.py — v0.6.0
# v0.6.0 (2026-12-30) — dtp r640 / BRIEF.14 (control's half of OTV5 r246 FADE.3). NEW PAPER_SETUPS (setup -> (its box,
#   its first ET day)) and paper_setup_on(setup, day): a setup that trades PAPER ONLY, on every box the cash ones
#   included, while it is evaluated (FADE: the 15:45 trend fade, SPX only, OTV5 box flag fade = paper_only). Never a
#   live setup: not in LIVE_SETUPS, never in the brief's cash re-scale or the live scoreboard books. The daily brief
#   draws its trade on the box's chart and says why it did not trade from its first day on; an older day reads as it
#   did. Reporting only: no box reads this file.
# v0.5.0 (2026-12-27) — dtp r634 / SETUPS.1 (REC-20261128-17, APPROVED-to-build 11-28). ONE LIST OF THE LIVE AND THE
#   RETIRED SETUPS FOR THE REPORTS. Only PARK and RunawayContinuation trade (the operator, 2026-11-23: "The hunt & OGAP
#   are trash. Retire them both after this session today"; ORBStrategy retired for good 2026-10-12: "We are not
#   bringing it back"), but tools/daily_brief.py kept its own tuples naming Hunt and OGAP as live (cash strategies, entry
#   windows, the day-totals rows, the sizing note). NEW LIVE_SETUPS, RETIRED_SETUPS (setup -> the first ET day it no
#   longer trades) and setups_on(day): the live ones plus any retired one still trading on that day, so an older day
#   reads as it did. Reporting only: no box reads this file, nothing about trading changes.
# v0.4.0 (2026-12-21) — dtp r617 / BOXF.10 (control's half of OTV5 r210). DATA_ONLY_BOXES: a box that is TAGGED, WOKEN
#   and RECORDED but never trades. The operator, 2026-12-21: "Consider culling SOFI. We added it to test order fills on
#   a cheap stock. Not to actually day trade it." / "I agree". SOFI's own box flags (OTV5 deploy/box_flags/SOFI park =
#   off, runaway = off) stop its entries; this table takes it off the TRADING reports (the daily brief's roster charts
#   and "why no trade", brief_sigint's traded panel) from its day on. NOT read by the wake, the bake, the close, the
#   harvest, the S3 sweep, the dxlink assignment or the chain capture: SOFI stays in UNIVERSE (the reporting / morning
#   brief list and the wake's last resort) and on the tag. Its history stays in every figure. Box -> ET day.
# v0.3.0 (2026-12-05) — dtp r599 / WAKE.1. NO FLOOR, NO DISCRETIONARY. The operator, 2026-12-04: "No floor. No
#   discretionary. Every tagged instance wakes & trades." (REC-20261204-5.) ALWAYS_ON (the SPX + QQQ floor a blind
#   discovery woke), MAX_DISCRETIONARY and the selection model setting (MODEL / DTP_MODEL, MODEL_MAX_TOKENS /
#   DTP_MODEL_MAX_TOKENS, ENV_ANTHROPIC_KEY, MOCK_LLM / DTP_MOCK_LLM; read only by selector.py) are DELETED with selector.py. The roster is the tag
#   (FLEET_TAG_KEY / FLEET_TAG_VALUE); a blind discovery wakes the last known tagged roster
#   (instance_registry.roster, data/last_tagged_fleet.json), and UNIVERSE is that roster's last resort and the
#   morning brief's list. Pinned by tests/check_wake_roster.py.
# v0.2.0 (2026-11-27) — r593 / FLEETCUT.1. UNIVERSE 15 -> 9: NVDA, AMD, META, CRM and AVGO RETIRED by the operator
#   (2026-11-27: "I'm going to retire those instances now to devote their AWS footprint to the lightweight port. I
#   see no further benefit to starting those boxes.") - the five boxes outside cash book C5; the operator terminates
#   the instances himself. AAL leaves too: it has no box in the instance map (the 11-27 morning brief: "listed with no
#   box, dropped: AAL"); its RETIRED_BOXES day is the day it left this list. Reporting-only as since r423: the wake and the close read the instance map (tag), so a
#   terminated box drops out with no list edit; this is the fallback and the report. NEW RETIRED_BOXES (box -> the
#   ET day it was retired): the one declaration readers use to say RETIRED instead of reading a gone box as quiet.
#   History is KEPT exactly as r455 kept MU/PLTR: all six stay in strategy_registry MAIN_BOXES / TEST_BOXES and join
#   s3_sweep.ALWAYS_KEEP.
#   Pinned by tests/test_panel_mirror.py v1.4 (C1 the nine, C5/C6 history kept).
# v0.1.9 (2026-11-08) — r535 / CONST.1. ONE WAREHOUSE BUCKET AND ONE ENGINE EPOCH. The bucket literal
#   "vertigo-warehouse-tx9ai" was a default in eight dtp modules and the engine epoch "2026-09-01" in two;
#   tools/trades_epoch_strip.py alone read OT_WAREHOUSE_BUCKET where every other site reads OT_S3_BUCKET, so one
#   bucket override would have sent the strip to a different bucket from everything else. WAREHOUSE_BUCKET and
#   ENGINE_EPOCH below are now the only dtp copies; tests/check_const_parity.py pins them to OTV5's (s3_push,
#   warehouse_source, deploy/s3-push.service, tests/trade_report).
# v0.1.8 (2026-09-29) — r455 / OPS.62. UNIVERSE 17 -> 15: MU and PLTR RETIRED
#   by operator ruling (the two worst performers, to preserve feed integrity)
#   and TERMINATED 09-29. Reporting-only as since r423; the wake and the close
#   already read the instance map. Their history is KEPT (s3_sweep
#   ALWAYS_KEEP, strategy_registry MAIN_BOXES). Pinned by test_panel_mirror.
# v0.1.7 (2026-09-24) — r423 / OPS.47. THE FLEET IS DISCOVERED, NOT RECITED —
#   AND `UNIVERSE` NOW MEANS THE MORNING REPORT, NOT THE WAKE. Operator:
#   *"I want that number to be based on however many are in the current
#   instance map"* and *"is it even important at all to have a universe? Yes
#   for the morning report, but no for the waking."* Adds FLEET_TAG_KEY /
#   FLEET_TAG_VALUE (Project=day_trader), the ONE lever that now decides what
#   trades. UNIVERSE 15 -> 17 (AAL, SOFI) and is REPORTING-ONLY. ALWAYS_ON is
#   demoted from "the baseline half of 2+13" to a FLOOR used only when
#   discovery returns nothing; MAX_DISCRETIONARY binds the selector alone.
#   🔴 TAG HYGIENE IS NOW LOAD-BEARING FOR WHAT TRADES: an untagged box does
#   not wake, and a mistagged one would — which is why the control box is
#   refused BY NAME in ec2ops, not by trusting its tags.
# v0.1.6 (2026-09-21) — r406 / OPS.32. ADD SSH_COMMAND_TIMEOUT. How long a
#   remote command may RUN is a different question from how long to wait for a
#   TCP handshake, and until now one constant answered both: ssh_util derived
#   its subprocess budget from SSH_CONNECT_TIMEOUT, so every fleet command that
#   passed no timeout of its own was bounded at 22 seconds. See ssh_util
#   v0.6.0 for the measurement.
"""
Central configuration for the day_trader_pro control server (orchestrator).

Nothing secret lives in this file. Secrets are read from environment
variables at runtime (see the ENV section). This file only holds the
non-secret knobs: the trading universe, region, caps, timing, paths, and
the mock switches used for offline development.

Design intent:
  - The control server auto-discovers instances by their tag "Name".
    You never hardcode instance IDs here; the registry resolves them.
  - The roster is the tag (FLEET_TAG_KEY=FLEET_TAG_VALUE): every tagged
    instance wakes and trades (r599). No floor, no discretionary selection.

v0.1.5 — 2026-08-20 — UNIVERSE pruned 29 -> 15 after the fleet resize. The 14
         terminated boxes were still being scanned, still being counted, and
         still being handed to eod_backfill's sat-out wake every night.
  - Everything can run end-to-end with zero real credentials via MOCK_MODE.
"""

import os

# --------------------------------------------------------------------------
# Region
# --------------------------------------------------------------------------
# Ohio == us-east-2 (matches the console screenshot). Override with DTP_REGION.
REGION = os.environ.get("DTP_REGION", "us-east-2")

# --------------------------------------------------------------------------
# The warehouse (r535 / CONST.1) — the ONE dtp copy of each
# --------------------------------------------------------------------------
# OTV5 owns both (the boxes push to the bucket; the epoch is OTV5 tests/trade_report.ENGINE_EPOCH and
# warehouse_source.DAY_ONE). dtp cannot import OTV5 at runtime from every cwd, so it keeps one copy here and
# tests/check_const_parity.py fails when the two differ.
WAREHOUSE_BUCKET = os.environ.get("OT_S3_BUCKET", "vertigo-warehouse-tx9ai")
ENGINE_EPOCH = os.environ.get("DTP_ENGINE_EPOCH", "2026-09-01")   # epoch 3 (r301): nothing older is pooled

# --------------------------------------------------------------------------
# Trading universe  (tag "Name" on each dedicated EC2 instance == the ticker)
# --------------------------------------------------------------------------
# NOTE: Confirmed-known names from market_brief_v1 are listed first. The list
# is currently short of 30 on purpose — paste your full 30-symbol universe here
# so the tag filter matches your fleet exactly. Order does not matter.
# v0.1.5 (2026-08-20) — THE UNIVERSE IS THE FLEET THAT EXISTS.
#
# The 14 boxes below were TERMINATED on 2026-08-20, not stopped:
#   AAPL COST DIA GLD GS IWM JPM LLY MSFT ORCL SMCI SMH TLT XOM
# They are gone from EC2. Leaving them here did not merely waste a describe
# call — every consumer of this list reasons about boxes that cannot exist:
#
#   · `instance_registry.discover/reconcile` re-scans all 29 by tag Name and
#     prints 14 "no live instance found" lines on every run.
#   · `eod_backfill._missing()` iterates THIS LIST and reports any symbol with
#     no OHLC csv as missing — so all 14 were flagged short every night and
#     handed to the sat-out WAKE, which is the very phase the resize was meant
#     to retire. Pruning here removes that wake BY CONSTRUCTION while leaving
#     the phase's real job intact: a panel box whose harvest genuinely failed.
#   · `wake_and_bake` compares its result count against len(UNIVERSE) and would
#     report a permanent 14-box shortfall.
#   · `fleet.py run --all` (devtools 14, and the feed-maintenance toggle at 58)
#     would keep attempting boxes that are not there.
#
# ⚠️ THIS LIST MIRRORS `market_brief_v1/config.py::PANEL` (the brief's list). Pinned by
# `tests/test_panel_mirror.py` rather than by comment.
#
# r599: UNIVERSE never narrows the wake. It is the morning brief's list and the wake's LAST RESORT - used only when
# fleet discovery fails or returns nothing AND no last known tagged roster has been saved
# (instance_registry.roster). A tagged box outside it wakes and trades (named, so this list can follow the tags).
UNIVERSE = [
    "SPX", "QQQ", "GOOGL", "AMZN",
    "TSLA", "NFLX", "UNH", "CVX",
    "SOFI",
]  # 9 — the REPORTING universe. r423: this no longer decides what wakes.
# 2026-11-27 — r593: NVDA, AMD, META, CRM and AVGO RETIRED (the operator: "I'm going to retire those instances now
# to devote their AWS footprint to the lightweight port. I see no further benefit to starting those boxes.") and
# TERMINATED by the operator; AAL dropped (no box). Their S3 history is KEPT - s3_sweep.ALWAYS_KEEP and
# strategy_registry.MAIN_BOXES / TEST_BOXES, exactly as MU and PLTR below.
# ⚠️ A RETIRED BOX STAYS IN RETIRED_BOXES FOR GOOD. Readers that name boxes (tools/runaway_watch.py) say RETIRED
# for these instead of reading a terminated box as a quiet one. Box -> the ET day it was retired.
RETIRED_BOXES = {
    "MU": "2026-09-29", "PLTR": "2026-09-29",
    "NVDA": "2026-11-27", "AMD": "2026-11-27", "META": "2026-11-27", "CRM": "2026-11-27", "AVGO": "2026-11-27",
    "AAL": "2026-11-27",
}
# 2026-12-21 — r617 (BOXF.10): DATA-ONLY BOXES. Tagged, woken at 09:15, the bot runs and records (feed store, S3 push)
# and SOFI hosts the nightly chain snapshot (r614) - but no setup trades there (OTV5 r210 box flags). Readers that list
# TRADING symbols (tools/daily_brief.fleet_roster, tools/brief_sigint PANEL) leave a data-only box out from its day on
# (an earlier day reads as it did); a symbol that DID trade is always kept. Wake / data readers never read this.
DATA_ONLY_BOXES = {
    "SOFI": "2026-12-21",
}


# 2026-12-27 — r634 (SETUPS.1): the setups the reports name. RETIRED_SETUPS: setup -> the first ET day it no longer
# trades (ORBStrategy: the operator's 10-12 ruling; LiquidityHunt / OGAP: retired after the 11-23 session).
LIVE_SETUPS = ("PARK", "RunawayContinuation")
RETIRED_SETUPS = {
    "ORBStrategy": "2026-10-12",
    "LiquidityHunt": "2026-11-24",
    "OGAP": "2026-11-24",
}


def setups_on(day=None):
    """r634 — the setups that could trade on ET day `day` ("YYYY-MM-DD"; None = today on): LIVE_SETUPS, then each
    retired setup whose retirement day is after `day`, in RETIRED_SETUPS order."""
    old = tuple(s for s, d in RETIRED_SETUPS.items() if day is not None and str(day) < d)
    return LIVE_SETUPS + old


# 2026-12-30 — r640 (BRIEF.14): PAPER-ONLY SETUPS under evaluation (OTV5 box flag <setup> = paper_only; never cash, never
# re-sized as cash, never a live scoreboard book). setup -> (its box, the first ET day it trades on that box).
PAPER_SETUPS = {
    "FADE": ("SPX", "2026-12-31"),
}


def paper_setup_on(setup, day=None):
    """r640 — True when paper-only `setup` trades on ET day `day` ("YYYY-MM-DD"; None = from its first day on)."""
    v = PAPER_SETUPS.get(str(setup or ""))
    return bool(v) and (day is None or str(day) >= v[1])


def data_only_on(sym, day=None):
    """r617 — True when `sym` is a data-only box on ET day `day` ("YYYY-MM-DD"; None = from its day on, i.e. now)."""
    d = DATA_ONLY_BOXES.get(str(sym or "").upper())
    return bool(d) and (day is None or str(day) >= d)


def trading_boxes(syms, day=None):
    """r617 — `syms` without the data-only boxes on `day` (order kept). The TRADING roster; never the wake's."""
    return [s for s in syms if not data_only_on(s, day)]
# 2026-09-29 — MU and PLTR RETIRED (operator: the two worst performers, to
# preserve feed integrity) and TERMINATED. Their S3 history is KEPT — see
# s3_sweep.ALWAYS_KEEP and strategy_registry.MAIN_BOXES.
# SPY intentionally excluded: SPX runs daily and tracks the same underlying,
# so a SPY box would be redundant and is never woken.

# The reporter / control server's own tag Name. It is never woken or stopped.
REPORTER_TAG = os.environ.get("DTP_REPORTER_TAG", "1-REPORTER")

# ── 🔑 r423 — THE FLEET IS DISCOVERED BY TAG, NOT ENUMERATED FROM A LIST ────
# Operator, 2026-09-24: *"I've always wondered whether it's even important at
# all to have a universe, and I would say yes for the morning report, but no
# for the waking."* Correct, and the convention was already on the instances:
# all fifteen trading boxes carry Project=day_trader; the control box and
# QQQ-TEST do not. So the wake asks AWS what exists instead of reciting a list.
# ⚠️ WHAT THIS BUYS: onboarding a box becomes a TAG, not a commit. Launch it
# with this tag and it wakes; remove the tag and it does not. That is also the
# enrolment switch for a fork box joining the fleet.
# ⚠️ AND WHAT IT COSTS, SAID PLAINLY: the tag becomes load-bearing for what
# trades. A stray instance carrying it WILL be woken. Two things bound that —
# REPORTER_TAG is refused by name in ec2ops.describe_by_tag whatever it is
# tagged, and the operator's own provisioning defaults every new box to
# PAPER-ONLY QQQ until he changes it by hand.
FLEET_TAG_KEY = os.environ.get("DTP_FLEET_TAG_KEY", "Project")
FLEET_TAG_VALUE = os.environ.get("DTP_FLEET_TAG_VALUE", "day_trader")

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
# Canonical on-disk layout (repo root, shared with the analysis harness):
#   trades/<date>/<SYM>_trades_<date>.db   — raw per-box trade DBs
#   ohlc/<date>/<SYM>_ohlc_<date>.csv      — raw per-box 1-min tape (harness reads here)
#   reports/                                — FLAT: every aggregate (fleet_trades_*,
#                                             daily_trades_*, replay_*)
TRADES_DIR  = os.path.join(BASE_DIR, "trades")
OHLC_DIR    = os.path.join(BASE_DIR, "ohlc")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
INSTANCE_MAP_PATH = os.path.join(DATA_DIR, "instance_map.json")
MOCK_STATE_PATH = os.path.join(DATA_DIR, "mock_state.json")

# Where market_brief_v1 writes its machine-readable report (via --emit-json).
# Override with DTP_REPORT_JSON to point at the reporter's output location.
REPORT_JSON_PATH = os.environ.get(
    "DTP_REPORT_JSON", os.path.join(DATA_DIR, "report.json")
)

# --------------------------------------------------------------------------
# Timing / behavior
# --------------------------------------------------------------------------
# Seconds to wait for instances to reach "running" after start before paging.
START_CONFIRM_TIMEOUT = int(os.environ.get("DTP_START_TIMEOUT", "180"))
START_POLL_INTERVAL = 10

# --------------------------------------------------------------------------
# Environment variable NAMES for secrets (values never stored here)
# --------------------------------------------------------------------------
ENV_TELEGRAM_TOKEN = "DTP_TELEGRAM_TOKEN"
ENV_TELEGRAM_CHAT = "DTP_TELEGRAM_CHAT_ID"

# --------------------------------------------------------------------------
# Mock switches  (offline development / devtools spool-up)
# --------------------------------------------------------------------------
# MOCK_MODE flips both sub-mocks on (r599: the selection model's MOCK_LLM went
# with selector.py). Any value that isn't "1"/"true" is treated as off.
def _flag(name, default="0"):
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes")

MOCK_MODE = _flag("DTP_MOCK", "0")
MOCK_AWS = MOCK_MODE or _flag("DTP_MOCK_AWS", "0")
MOCK_TELEGRAM = MOCK_MODE or _flag("DTP_MOCK_TELEGRAM", "0")


def set_mock(on: bool = True):
    """Force all mocks on/off at runtime (used by devtools / CLI --mock)."""
    global MOCK_MODE, MOCK_AWS, MOCK_TELEGRAM
    MOCK_MODE = MOCK_AWS = MOCK_TELEGRAM = bool(on)

# --------------------------------------------------------------------------
# SSH pull settings  (control server reads each bot's pnl_today.json)
# --------------------------------------------------------------------------
# The control server SSHes into each running bot at EOD to read its P&L file.
# Private IP is the default: it is stable across stop/start (unlike public IP,
# which changes unless you attach an EIP) and never leaves the VPC.
SSH_KEY_PATH = os.environ.get("DTP_SSH_KEY", os.path.expanduser("~/.ssh/tx-9.pem"))
SSH_USER = os.environ.get("DTP_SSH_USER", "ubuntu")
SSH_USE_PUBLIC_IP = _flag("DTP_SSH_USE_PUBLIC", "0")
SSH_CONNECT_TIMEOUT = int(os.environ.get("DTP_SSH_TIMEOUT", "12"))
# 🔴 HOW LONG A REMOTE COMMAND MAY RUN — A DIFFERENT QUESTION FROM HOW LONG WE
# WAIT FOR A TCP HANDSHAKE, AND UNTIL r406 THEY WERE THE SAME NUMBER.
# `ssh_util.ssh_run` derived its subprocess budget from SSH_CONNECT_TIMEOUT
# (+10), so every fleet command that did not pass its own timeout was bounded
# at 22 seconds — a CONNECT timeout answering a RUNTIME question ([[S3.19]],
# [[OPS.32]]). Measured on control against loopback: `sleep 5` returned in
# 5.2s with rc=0, `sleep 30` was killed at 22.0s with `rc=255 ssh timeout`
# while the remote `sleep` kept running.
# 🔑 45 IS NOT A NUMBER I INVENTED. It is the smallest budget a human had
# already chosen for a real remote command in this tree — `rotate_tokens.py`
# has passed `timeout=45` since it was written — and it covers the 38-second
# manifold board that exposed this (C.44: a constant read by fallback is a
# constant nobody chose).
# ⚠️ AN UNREACHABLE BOX IS NOT SLOWED BY THIS, MEASURED RATHER THAN ASSUMED:
# `-o ConnectTimeout` bounds that case inside ssh itself, and a black-hole IP
# was refused in 12.0s with ssh's own "Connection timed out" both before and
# after. This budget only binds once a box has ACCEPTED the connection.
SSH_COMMAND_TIMEOUT = int(os.environ.get("DTP_SSH_CMD_TIMEOUT", "45"))
# Path to the P&L file on each BOT box, relative to that box's home dir.
EOD_REMOTE_PNL_PATH = os.environ.get("DTP_EOD_REMOTE_PATH", "eod/pnl_today.json")

# --------------------------------------------------------------------------
# Master switch  (control ENABLED vs DISABLED)
# --------------------------------------------------------------------------
# When DISABLED, the orchestrator and EOD sweep no-op (log and exit). This is
# your "control, stay out of the way today" toggle — flip it and run bots by
# hand with zero interference. Backed by data/control_state.json so you can
# toggle it from Termius via devtools without editing code.
CONTROL_STATE_PATH = os.path.join(DATA_DIR, "control_state.json")
