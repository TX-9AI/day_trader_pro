#!/usr/bin/env python3
# day_trader_pro/alert_router.py — v0.5.7
# v0.5.7 (2026-12-27) — dtp r629 / ROUTE.4 (REC-20261129-8 control half, APPROVED-to-build 11-29: cash protection) —
#   THE ORDER GUARD'S THREE OTHER RED PAGES ARE CRITICAL HERE TOO. OTV5 execution/order_guard.py (e8296fd) pages
#   "ORDER GUARD — <what>: order <id> FILLED after an error and is NOT in the DB" (_resolve_one: a suspect order the
#   broker filled), "ORDER GUARD [<sym>] — leftover working order(s) <ids> FILLED before the cancel" (the boot sweep: a
#   position the DB did not record) and "ORDER GUARD [<sym>] — restart could not clear its working orders (<why>). NO
#   ENTRIES" (the boot sweep BLOCKED). Each means money or an order at the broker the box cannot account for, and each
#   reached control as an ordinary MSG: grouped GROUP_HOLD_S at P1. CRIT_RE now carries all three, word for word as
#   alert_triage v1.5's (P0, never grouped, with or without a triage). The guard's amber "restart found N leftover
#   working order(s) and cancelled them" (its "part-filled" is not "FILLED before the cancel") and its green "sweep now
#   clean" stay ordinary. Nothing else moves. Gate NEW tests/check_guard_pages.py G1-G5; check_alert_router v1.8 (A31's
#   version pin follows v0.5.7).
# v0.5.6 (2026-12-24) — dtp r620 / BLIND.3 — A BLIND EPISODE LETS GO OF EVERY ALERT IT TOOK, AND A RESTARTED BOX IS NO
#   LONGER BLIND (REC-20261223-9). 12-23 dtp-router-watch failed 94 times from 12:58 to 16:04 ET on 11 BOT IS BLIND
#   alerts the router had taken (spool "in") and never closed (no "done"), though every box ticked again after its
#   12:53 restart. The 09:37 BARS_STALE episode had announced all nine boxes and never heard a "Sight restored" (the
#   boxes were restarted, and a fresh bot never says it sees again), so at 12:51 each box's new BLIND joined an episode
#   that already counted it blind and announced: _blind() kept the record and scheduled nothing, the id was never
#   carried by a message and never closed, and the episode sat until its 3-hour idle close at 15:53. Now:
#     (1) every BLD an episode takes is owed a close (Episode.pending_ids): it rides the announce message (closed on
#         send, as before), or it is closed in the spool ("done" with "closed": <why>, never sent) when the episode
#         lets the box go without announcing it - a REPEAT BLIND of a box already announced blind ("blind_repeat";
#         the operator already has it), a box that sees again before its announce ("recovered_before_announce"), a
#         SEE that a new BLIND supersedes before its recovery line ("sight_superseded"), a single-box SEE the
#         operator never heard the blind of ("sight_unannounced"), and a BLIND the box paged itself
#         ("box_paged_itself");
#     (2) a box's "OptionsBot STARTED" (UP) ends its blind in every episode: a fresh process is not blind until it
#         says so, so its owed ids close ("bot_restarted"), it leaves the announced set, and its next BLIND is
#         announced again ("+1 more BLIND"); nothing is sent for the restart itself (the UP digest says it);
#     (3) a box that recovered and goes blind again in the same episode is announced again (it left the announced set
#         at its recovery; before, it was silently re-counted).
#   Each close is one decision row (blind_closed). Nothing else moves: what is sent, when, and to whom are as v0.5.5.
#   The router-watch half (tools/control_watch v1.1) stops counting a BLIND or SEE the box has since overtaken with a
#   SEE or an UP, for spools written before this. Gate NEW tests/check_blind_close.py BC1-BC8.
# v0.5.5 (2026-12-09) — dtp r605 / SENDLOG.1 — THE LOG SAYS WHETHER A TELEGRAM RETRY DELIVERED (REC-20261204-12). A send
#   that failed and was retried left only "send failed (..); retry N" lines, so nobody could tell from the log whether
#   the message ever reached the operator. _send_due() now logs, with the alert id(s) (box|id, else the message label):
#     on a success after one or more failures:  "sent after N attempt(s) [ids] (label): <text>"
#     on the final failure (fatal or past DELIVERY_DEADLINE_S):  "NOT sent after N attempt(s) - DROPPED (why) [ids]
#       (label): <text>"  (it replaces the old "DROPPED after N attempt(s)" line, same moment, same counter)
#   and each "send failed (..); retry N" line carries the same [ids]. A first-try success stays silent (as before).
#   Logging only: no pacing, retry, backoff, drop or spool behaviour changes. Gate tests/check_alert_router.py v1.6 A31.
# v0.5.4 (2026-12-05) — dtp r603 / FOLLOW.1 — THE ROUTER FOLLOWS A BOX FROM ITS START (REC-20261125-7). pager v0.3.0
#   rescans at once and every 2 s for 180 s after a START row in the power ledger, follows pending boxes, and retries a
#   booting box's stream every 1 s, so the first ack line reaches the box before its bot pages UP and the 09:15 boot
#   pages go via control (12-04: followed at 09:19:25, nine UP pages direct). health.json carries "first_acked"
#   {box: epoch of the first ack line down its current stream} beside "acked", for the morning ack-before-UP read.
#   run() still hands the pager discover_fn=None in service, which turns the power-ledger watch on. Nothing else moves.
# v0.5.3 (2026-12-04) — dtp r598 / BLIND.2 — THE PROBE'S "NODE DOWN" REACHES THE TRIAGE, AND A BLIND LIVE BOX IS NOT A
#   TRADE INVESTIGATION (INCIDENT BLIND_20261203; REC-20261203-11). ingest_status(): a status line naming "DXLINK NODE
#   <ip> DOWN" (tools/dxlink_probe.update's words) is handed to Triage.on_node_down(ip) (alert_triage v1.4: in RTH every
#   box on that node is reassigned at once) and is still sent as before. _place(): a BLD the triage calls critical is
#   investigated (alert_investigate: trades.db + journal) only when it is BLIND_OPEN (positions) - a BLIND_LIVE (a LIVE
#   box blind > 120 s, no position; re-raised every 15 min by OTV5 r176) is the triage's feed recovery, whose own
#   investigation is the feed journal, so 24 re-raises do not spend 24 claude reads. Nothing else moves.
# v0.5.2 (2026-12-03) — dtp r597 / ROUTE.4 — A RESOLVED RETRY IS SILENT, AND AN ESCALATED TRADE GETS ONE ALL-CLEAR. The
#   operator, 2026-12-03 (REC-20261203-2): "I'm still getting unusual alerts when the bot is walking the order ladder.
#   It freaks out when we don't get a fill on the first or second rung. That's expected behavior--we're not always
#   gonna secure advantages fills, but it doesn't mean we're gonna stop trying to get them". 12-02 NFLX da5b1fc0 and
#   CVX 1389cf90, 12-03 QQQ 278cb050 each sent a separate "close needed a retry" message, and NFLX's LIVE.6 "stop
#   escalation: 2 unfilled passes - at the bid 0.41" went to the group feed; 12-03 SOFI 3d5e3def was escalated at
#   40 s and investigated, the box's 90 s net followed, and its close 15 s later said nothing about the page.
#     - a held retry whose trade closes is FOLDED INTO THE CLOSE LINE in the routine digest: "[LIVE] ❌ NFLX CLOSED ..
#       · close took 2 tries · stop escalated to the bid" - no message of its own (decision "fold", every id kept).
#     - the LIVE.6 stop escalation page (alert_triage v1.3 STOP_ESC_RE: TRANSIENT) is held like a retry: it joins the
#       trade's hold (or opens one) and folds as "· stop escalated to the bid / the ask / market"; unclosed after
#       TRANSIENT_HOLD_S it is escalated exactly as a retry is (P0 + investigation).
#     - a transient page of a trade control already escalated is part of that escalation (decision
#       "hold_after_escalation", not sent, not re-escalated).
#     - ALL-CLEAR: the close of a trade control escalated, or paged critical about (the box's 90 s net, a hard close
#       ..), sends ONE "✅ resolved: <SYM> <ref> closed <qty> @ <price> (<n> s after the alert) · pnl=.." line at once,
#       in box order, in place of its digest line (qty and the entry premium from the trade's ENT, the price derived from
#       the pnl; decision "resolved"); an investigation still open for that trade is closed silently and a finding that
#       lands after the all-clear is logged, not sent (decision "finding_after_resolved").
#   Unchanged: an unresolved retry at 40 s -> P0 + investigation; the box's "STILL NOT FILLED after 90 s" direct page is
#   deduped (critical_direct) with one investigation; criticals are never held; the per-box order. Gate
#   tests/check_alert_router.py v1.4 A15-A17 rewritten, NEW A26-A29 (the 12-02 / 12-03 replays).
# v0.5.1 (2026-12-03) — dtp r596 / WATCH.1 — health.json CARRIES "acked": {box: epoch of the last ack line the pager
#   wrote down that box's stream} (pager v0.2.1), so control's outside heartbeat (tools/control_watch.py heartbeat)
#   can require every LIVE box to have heard control within 5 minutes without calling a box. Nothing else changes.
# v0.5.0 (2026-12-01) — dtp r592 / ROUTE.3 — TRIAGED, BUNDLED, INVESTIGATED, IN ORDER. 12-01 10:12 CVX 9bc79f50: the box
#   paged "LIVE close NOT FILLED by deadline .. position stays OPEN; re-pricing and retrying" (a MSG: grouped 20 s)
#   and 3.6 s later "CVX CLOSED .. pnl=$-8.00" (an EXT: P2, sent at once), so Telegram showed "stays OPEN" AFTER the
#   close. The operator: "I want them triaged, bundled & or investigated"; "the routine ones should come from you &
#   the emergency ones should come to us both at the same ... if you're up, I'll be waiting for your response to any
#   critical alerts I receive directly from the bots". Every alert now has a CLASS (alert_triage.alert_class, a pure
#   function, so a replay or a raising triage still classes it):
#     critical   (CRIT_RE / the triage's "now" / HCF EXR SLC RCU / a live ADP / BLIND with positions): never held.
#                The box pages it itself (via=direct; dedup by id, as before) or control sends it at P0 (via=control);
#                either way control INVESTIGATES it (alert_investigate.py: one read-only ssh probe + a headless claude
#                read, on a thread) and sends the answer, "re: <alert>": the finding, money at risk or not, the action.
#                If no finding by INVESTIGATE_ACK_S a short "Control has it, investigating" goes first; at
#                INVESTIGATE_BUDGET_S without one, a "no finding in time - check TastyTrade" line closes it.
#     transient  (a live close the box says it is retrying): HELD TRANSIENT_HOLD_S for the close of the same trade
#                (EXT, same box, same 8-character ref). Resolved -> ONE message ("CVX close needed a retry: first
#                close order 531937797 ended Cancelled unfilled; the retry closed it 4 s later" + the CLOSED line),
#                sent at once in event order. Unresolved -> escalated to critical (P0 page + investigation). A retry page
#                that arrives after its trade's close was already delivered is not sent (decision "stale").
#     routine    (ENT EXT RCV PHN, a paper ADP): BUNDLED ROUTINE_BUNDLE_S into one digest, chronological, each line
#                labelled [LIVE] / [PAPER]; a single event is its own words with the label.
#     info       everything else: the router's existing grouping (UP / DN / MSG groups, BLIND episodes, digest).
#   ORDER: every queued message carries its events' box timestamps; a message is never sent while an older event of
#   the same box waits in the queue (the older goes first), a critical first pulls its box's older held events into
#   the queue, and a bundle keeps back a box's events newer than that box's open hold. Every hold / fold / bundle /
#   escalation / stale / investigation decision is a line in data/alert_router/decisions/<ET day>.jsonl.
#   OTV5 r171's box half: "no longer holds .. NO new close", "STILL NOT FILLED after" (the box's 90 s net) and
#   "control not acking" are critical here too (the box sends them direct; control dedups and follows up: a 90 s net
#   whose trade control already investigated is one investigation; "control not acking" is answered from control's
#   own health, once for the fleet), and the boxes' "control acking again" lines fold into ONE line (CTL_FOLD_HOLD_S).
#   Gate tests/check_alert_router.py v1.3 A15-A24, tests/check_alert_investigate.py.
# v0.4.1 (2026-11-29) — dtp r589 / ROUTE.2 — A TRIAGE "now" IS SENT NOW. alert_triage v1.1 reads OTV5 r165's
#   cash-critical pages (BOOKING FAILED AFTER A LIVE FILL, the order guard's "still unresolved after", UNRECORDED
#   POSITION at the broker) and an adoption on a live box (ADP) as CRITICAL, feed "now". Until now _place ignored the
#   feed except for the digest hold: a MSG was grouped GROUP_HOLD_S at P1 and an ADP queued at P2. _place now treats
#   feed "now" as it treats CRIT_RE: never grouped, P0. CRIT_RE carries the same three phrases (the triage's
#   regex, word for word), so a router with no triage (or a triage that raised) still sends them at P0. BLIND / SIGHT
#   episodes, direct copies, the digest and pacing are unchanged. Gate tests/check_alert_triage.py v1.1 T16.
# v0.4.0 (2026-11-08) — dtp r540 / ROUTE.1 — EVERY ALERT CONTROL TAKES IS TRIAGED BY ITS EVENT TYPE, AS IT ARRIVES.
#   The operator, 2026-11-08: "The telegram alerts should be flowing to control—that's your 'notification' when
#   something happens. You get the message instead of the operator & you decide how to triage that whilst queuing the
#   feed the operator sees." ingest_alert() hands each live (not replayed) alert to alert_triage.Triage.on_event():
#   the event goes to the inbox (data/alert_router/inbox/<day>.jsonl, which the Claude session follows), an approved
#   recovery runs on the triage's own thread for a flat box, and the alert's FEED decides its place in this queue:
#   "digest" holds the 09:15 wake's and the close's UP / DN for DIGEST_HOLD_S so the wave is one message. A critical
#   type already goes out at P0 ungrouped (CODE_PRIO / CRIT_RE) and BLIND episodes are unchanged. --dry-run builds no
#   triage (it acts on nothing and writes no inbox).
# v0.3.0 (2026-11-08) — dtp r539 / TIMER.1 — THE TRIAGE FILE FOLLOWER IS REMOVED WITH THE TRIAGE. The operator,
#   2026-11-08, on the per-minute dtp-feed-triage timer: "I absolutely hate it ... It should be reactionary, by event
#   type—not run every minute looking for problems." tools/feed_triage.py is deleted, so nothing writes
#   var/feed_triage/actions.jsonl or outbox.jsonl: poll_triage(), its offsets file, and v0.2.0's take-down mute
#   (which only that action log could arm, and which never fired - the triage ran --dry-run throughout) are removed.
#   dxlink_probe / dxlink_assign / morning_check post their lines through post_status() like every other sender.
# v0.2.0 (2026-11-03) — PAGE.2 + FEED.14 R5 — A TRIAGE TAKE-DOWN IS ONE LINE, NOT A STOPPED AND A STARTED ALERT.
#   The operator, 2026-11-02: "I don't need to see blind box alerts if it's a contingency take-down"; 2026-11-03 "Yes
#   to the proposal" (ruling R5: the router mutes STOPPED/STARTED for take-downs). poll_triage() follows dtp r521's
#   connection-triage files: var/feed_triage/actions.jsonl (DTP_TRIAGE_LOG) and var/feed_triage/outbox.jsonl
#   (DTP_TRIAGE_OUTBOX), the same paths feed_triage.py writes. Every takedown_intent / stand_down / wake /
#   close_wake line marks its box; a box's own DN (STOPPED) or UP (STARTED) alert from TAKEDOWN_LEAD_S before to
#   TAKEDOWN_MUTE_S after a mark is MUTED - taken (acked, so the box does not send it either), spooled and logged on
#   control as "muted", never sent - checked when its group flushes, GROUP_HOLD_S after it arrives, so a box line
#   that comes before the action line is still caught. The triage's own outbox message is the one summary line, sent as a Control
#   status line. A box's alert sent direct (critical / fallback) cannot be muted and is not. Offsets persist in
#   triage_offsets.json; a first start skips the outbox backlog and re-reads the last TAKEDOWN_MUTE_S of actions.
# v0.1.0 (2026-11-02) — PAGE.2 — CONTROL DELIVERS THE FLEET'S ALERTS: ONE PACED, PRIORITISED, GROUPED TELEGRAM QUEUE.
#   2026-11-02 09:30 and 14:19 ET a dxFeed node failure made 3, then 8+, boxes each send "BOT IS BLIND" inside a minute.
#   The operator, 2026-10-30: "I like the idea of control being informed if an issue before I find out about it,
#   because Claude code can take appropriate actions to recover the affected boxes ... while simultaneously organizing
#   the alerts and letting me know you are working on the problem"; 2026-11-02: "we need that message routing slash
#   queue triage more than ever".
#   The box half is OTV5 r71 (notifications/alert_route v5.0): a managed box writes every alert as `[alert] {json}` in
#   bot.log and sends it itself only when it is critical (always; this side dedups) or when control's ack file is
#   stale. pager.py v0.2.0 streams those lines here (ack=True) and writes this router's heartbeats and acks back to
#   each box. This router:
#     - OWNS an alert once it is SPOOLED (data/alert_router/spool-<ET date>.jsonl, flushed + fsync) and only then acks
#       it; a restart replays what was acked and not yet sent (REPLAY_S).
#     - GROUPS: BLD by cause into one episode message ("8 boxes BLIND since 14:19 ET - BARS_STALE on 1m"), boxes
#       holding open positions named first; later boxes join as one update per UPDATE_HOLD_S; SEE closes the episode
#       with one recovery message (partial recoveries name who is still blind, open first). UP, DN and same-text MSG
#       alerts collapse the same way (GROUP_HOLD_S). A group of one is sent as the box's own words.
#     - DEDUPS: an alert the box sent itself (via=direct: critical or fallback) is recorded and never re-sent; a
#       `[alerted] <id>` drops a queued copy; one id is taken once.
#     - PRIORITISES: P0 critical words not yet delivered and any group naming an open position, P1 blind/sight/stops/
#       status lines, P2 trades, P3 startups/summaries/the rest; FIFO inside a priority.
#     - PACES: at least MIN_GAP_S between sends and at most PER_MIN in any 60 s (Telegram: about 1 message a second to
#       one chat, 20 a minute to a group), a 429's retry_after holds the whole queue, 5xx/timeouts back off 2-60 s, a
#       message is DROPPED (logged by its first 80 characters) only after DELIVERY_DEADLINE_S.
#     - GOES QUIET WHEN IT CANNOT DELIVER: healthy() is false after UNHEALTHY_AFTER_S of failed sends or a stalled
#       loop; the pager then writes no heartbeat and no ack, and every box sends its own alerts within 45 s.
#     - TAKES STATUS LINES from the recovery side through the outbox (post_status(): one JSON file per line in
#       data/alert_router/outbox/, written tmp + rename): "working" joins the matching episode's message (or goes
#       alone), "recovered" marks boxes recovered, "info"/"critical" go alone. router_alive() reads health.json.
#   Credentials: the control Telegram pair in DTP_TELEGRAM_TOKEN / DTP_TELEGRAM_CHAT_ID (config.ENV_TELEGRAM_*, the
#   explicit exception: Telegram only), read at start and never printed; every logged error is scrubbed of the token.
#   Without them `run` refuses (exit 2) unless --dry-run, which prints and NEVER ACKS (boxes keep sending). One router
#   at a time (flock on data/alert_router/router.lock; a second exits 3). Not installed: install_alert_router.sh.
#   Gate: tests/check_alert_router.py.
"""Control's alert router: follow the fleet's [alert] lines and deliver them as one paced, grouped Telegram queue.

    python alert_router.py run [--dry-run]                      # follow every running box until SIGTERM
    python alert_router.py post --kind working --boxes AMD,AVGO --cause BARS_STALE "restarting the feed on AVGO"
    python alert_router.py status                               # health.json, queue depth, open episodes

The recovery side (a sub-agent, dxlink_probe, dxlink_assign, morning_check) posts through post_status() / `post`; it never needs
Telegram credentials.
"""

import argparse
import collections
import heapq
import itertools
import json
import os
import re
import signal
import sys
import threading
import time
from datetime import datetime

import alert_triage
import config
import ettime

__version__ = "0.5.7"

STATE_DIR = os.path.join(config.DATA_DIR, "alert_router")

GROUP_HOLD_S = 20.0          # the first alert of a cause waits this long for the rest of the fleet
DIGEST_HOLD_S = 240.0        # v0.4.0: an UP / DN in the wake or close window waits this long (one message per wave)
UPDATE_HOLD_S = 45.0         # boxes joining an announced episode are batched into one update per this
RECOVERY_HOLD_S = 20.0       # sight-restored lines are batched this long before the recovery message
EPISODE_IDLE_S = 3 * 3600.0  # an episode with no activity for this long is closed without a message
MIN_GAP_S = 1.1              # between any two sends
PER_MIN = 18                 # sends in any rolling 60 s (Telegram's group-chat limit is 20)
REQUEST_TIMEOUT_S = 10.0
DELIVERY_DEADLINE_S = 900.0
BACKOFF_START_S, BACKOFF_CAP_S = 2.0, 60.0
RETRY_AFTER_CAP_S = 120.0
UNHEALTHY_AFTER_S = 90.0     # failing sends for this long -> stop acking, boxes send their own
LOOP_STALL_S = 15.0
ACCEPT_WINDOW_S = 28.0       # a via=control alert older than this (box clock) is the box's own by now: not taken
REPLAY_S = 900.0
OUTBOX_MAX_AGE_S = 900.0
MAX_TEXT = 4000
TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"

GROUP_CODES = {"UP", "DN", "MSG"}           # collapse by (code, cause / text shape)
EPISODE_CODES = {"BLD"}                     # collapse into an episode that SEE closes
P_CRIT, P_HIGH, P_TRADE, P_LOW = 0, 1, 2, 3
CODE_PRIO = {"BLD": P_HIGH, "SEE": P_HIGH, "DN": P_HIGH, "HCF": P_CRIT, "EXR": P_CRIT, "SLC": P_CRIT, "RCU": P_CRIT,
             "ENT": P_TRADE, "EXT": P_TRADE, "RCV": P_TRADE, "ADP": P_TRADE, "PHN": P_TRADE,
             "UP": P_LOW, "SUM": P_LOW, "ORF": P_LOW, "MSG": P_HIGH}
CRIT_RE = re.compile(r"EMERGENCY|CATASTROPHIC|HALT|KILL[ _-]?SWITCH|DISK|RECONCILE MISMATCH|could not be cancelled|"
                     r"LONE SHORT|GO TO TASTYTRADE NOW|"
                     # v0.4.1 (ROUTE.2): the same three phrases as alert_triage v1.1 (OTV5 r165's page texts)
                     r"BOOKING FAILED AFTER A LIVE FILL|ORDER GUARD\b[^\n]*\bstill unresolved after|"
                     r"UNRECORDED POSITION at the broker|"
                     # v0.5.0 (ROUTE.3): OTV5 r171 alert_route v5.2's own three, as alert_triage v1.2
                     r"no longer holds\b[^\n]*\bNO new close|STILL NOT FILLED after|control not acking|"
                     # v0.5.7 (ROUTE.4): the order guard's other three red pages (OTV5 execution/order_guard.py), as
                     # alert_triage v1.5, word for word
                     r"ORDER GUARD\b[^\n]*\bFILLED after an error|"
                     r"ORDER GUARD\b[^\n]*\bleftover working order\(s\)[^\n]*\bFILLED before the cancel|"
                     r"ORDER GUARD\b[^\n]*\brestart could not clear its working orders", re.IGNORECASE)
STATUS_KINDS = ("working", "recovered", "info", "critical")

# v0.5.0 (ROUTE.3) windows
TRANSIENT_HOLD_S = 40.0      # a retried live close waits this long for its trade's close before it is escalated
ROUTINE_BUNDLE_S = 30.0      # trade fills / closes gathered into one digest
INVESTIGATE_ACK_S = 20.0     # no finding by then -> "Control has it, investigating" goes out first
INVESTIGATE_BUDGET_S = 100.0  # no finding by then -> "no finding in time" closes it (the operator's target: < 2 min)
INVESTIGATE_DEDUP_S = 600.0  # one investigation per box + trade (or alert shape) per this
INVESTIGATE_MAX_DAY = 40
INVESTIGATE_PARALLEL = 2
CLOSED_MEMORY_S = 900.0      # a close remembered this long (a late retry page of a closed trade is stale)
ALERTED_MEMORY_S = 8 * 3600.0  # v0.5.2: an escalated / critical trade awaits its all-clear this long
ENT_INFO_MAX = 2000          # v0.5.2: entries' quantity + premium kept (oldest dropped)
CTL_FOLD_HOLD_S = 75.0       # the fleet's "control acking again" lines (each box confirms CONTROL_UP_CONFIRM_S 60 s
                             # after its own ack refresh) are gathered this long into one line
TAG_RE = re.compile(r"\[(LIVE|PAPER)\]")
ENT_QTY_RE = re.compile(r"\u00d7(\d+) @ \$(\d+(?:\.\d+)?)")          # v0.5.2: "×139 @ $0.07" (OTV5 send_entry_alert)
PNL_RE = re.compile(r"pnl=([+-]?)\$([+-]?\d+(?:\.\d+)?)")
OPEN_QTY_RE = re.compile(r"(\d+) of (\d+) contract")                  # the box's 90 s net: "139 of 139 contract(s)"



def _now():
    return time.time()


def et_hm(ts):
    return datetime.fromtimestamp(float(ts), ettime.ET).strftime("%H:%M")


def scrub(text, token):
    text = str(text)
    return text.replace(token, "<token>") if token else text


def _shape(text, box):
    """A MSG alert's grouping key: its words with the box symbol, numbers and clock times blanked."""
    t = str(text or "")
    if box:
        t = t.replace(box, "{SYM}")
    t = re.sub(r"\d+(?:[.:]\d+)*", "#", t)
    return re.sub(r"\s+", " ", t).strip()[:160]


def _ids_tag(m, cap=6):
    """v0.5.5: the alert ids a queued message carries, for the send log: "[QQQ|28cd682.3, ..]" (at most cap, then
    "+N more"); "[no id]" for a message control made itself with none (the label then names it)."""
    ids = [str(i) for i in (m.ids or [])]
    if not ids:
        return "[no id]"
    more = " +%d more" % (len(ids) - cap) if len(ids) > cap else ""
    return "[%s%s]" % (", ".join(ids[:cap]), more)


# ── the queue entry ─────────────────────────────────────────────────────────────────────────────────────────────────
class Msg:
    __slots__ = ("text", "prio", "ids", "enq", "attempts", "backoff", "not_before", "label", "ev")

    def __init__(self, text, prio, ids=(), enq=None, label="", ev=None):
        self.text = text if len(text) <= MAX_TEXT else text[:MAX_TEXT - 12] + "\n…(cut)"
        self.prio, self.ids, self.label = prio, list(ids), label
        self.enq = _now() if enq is None else enq
        self.attempts, self.backoff, self.not_before = 0, BACKOFF_START_S, 0.0
        self.ev = dict(ev or {})                      # v0.5.0: box -> the oldest box timestamp of its events here


class Group:
    """UP / DN / MSG: one cause, one window, one message."""

    def __init__(self, key, code, first_ts, due):
        self.key, self.code, self.first_ts, self.due = key, code, first_ts, due
        self.members = collections.OrderedDict()      # box -> rec


class Episode:
    """One BLIND cause: who went blind when, who came back, what has been said."""

    def __init__(self, key, cause, now):
        self.key, self.cause, self.start, self.last = key, cause, now, now
        self.blind = collections.OrderedDict()        # box -> rec (currently blind)
        self.ever = collections.OrderedDict()         # box -> first rec (every box of the episode)
        self.recovered = collections.OrderedDict()    # box -> (ts, blind_for_s)
        self.announced = set()                        # boxes the operator has been told are blind
        self.due_announce = None
        self.due_recover = None
        self.pending_recover = collections.OrderedDict()   # box -> SEE rec (or status)
        self.notes = []                               # status lines waiting to ride the next message
        self.sent_any = False
        self.pending_ids = collections.OrderedDict()  # v0.5.6: box -> [box|id] of BLDs no message has carried yet


class Router:
    def __init__(self, post, state_dir=None, clock=_now, log=None, spool=True, triage=None, investigator=None,
                 spawn=None):
        self.post = post                              # post(text) -> ("ok"|"retry"|"fatal", retry_after|None, why)
        self.state_dir = state_dir or STATE_DIR
        self.clock = clock
        self.log = log or (lambda m: print("alert_router: %s" % m, file=sys.stderr, flush=True))
        self.spool_on = spool
        self.lock = threading.RLock()
        self.taken = {}                               # (box, id) -> "routed" | "direct"
        self.direct_done = set()                      # (box, id) the box delivered itself
        self.open = {}                                # box -> {"refs": set, "n": int|None, "n_ts": float, "live": bool}
        self.groups = {}
        self.episodes = {}
        self.queue = []
        self.seq = itertools.count()
        self.sent_times = collections.deque()
        self.hold_until = 0.0
        self.last_send = 0.0
        self.fail_since = None
        self.last_tick = clock()
        self.sent = []                                # (ts, label, text) — what went out, for tests and status
        self.dropped = 0
        self.triage = triage                          # alert_triage.Triage (v0.4.0) or None
        # v0.5.0 (ROUTE.3)
        self.investigator = investigator              # alert_investigate.Investigator or None (no follow-ups)
        self.spawn = spawn or self._spawn_thread
        self.inv_sem = threading.Semaphore(INVESTIGATE_PARALLEL)
        self.holds = collections.OrderedDict()        # (box, ref | "id:"+id) -> hold dict
        self.bundle = []                              # routine entries {ts, seq, box, text, ids, ref, code}
        self.bundle_due = None
        self.ref_mode, self.box_mode = {}, {}         # (box, ref) / box -> "LIVE" | "PAPER"
        self.closed = {}                              # (box, ref) -> {"ts", "t_in", "sent": bool}
        self.escalated = {}                           # (box, ref) -> clock of the escalation page
        self.alerted = {}                             # v0.5.2: (box, ref) -> box ts of the first page escalated/critical
        self.ent_info = {}                            # v0.5.2: (box, ref) -> (contracts, entry premium) from its ENT
        self.inv = {}                                 # key -> investigation dict
        self.inv_day = collections.Counter()
        self.decisions = collections.deque(maxlen=4000)
        self.ev_seq = itertools.count()
        self._replaying = False
        if self.spool_on:
            os.makedirs(self.state_dir, exist_ok=True)

    # ── health ──────────────────────────────────────────────────────────────────────────────────────────────────────
    def healthy(self, now=None):
        now = self.clock() if now is None else now
        with self.lock:
            if now - self.last_tick > LOOP_STALL_S:
                return False
            return self.fail_since is None or now - self.fail_since < UNHEALTHY_AFTER_S

    # ── open positions ──────────────────────────────────────────────────────────────────────────────────────────────
    def _note_open(self, box, rec, now):
        o = self.open.setdefault(box, {"refs": set(), "n": None, "n_ts": 0.0, "live": False})
        code, ref = rec.get("code"), rec.get("ref") or ""
        if code == "UP":                              # a fresh process: its resumed positions page RCV after this
            o["refs"].clear()
            o["n"] = None
        elif code == "ENT" and ref:
            o["refs"].add(ref)
        elif code == "EXT" and ref:
            o["refs"].discard(ref)
            if o["n"]:
                o["n"] -= 1
        elif code in ("RCV", "HCF", "ADP"):
            o["refs"].add(ref or ("%s-%s" % (code, rec.get("id"))))
        if isinstance(rec.get("open"), int):
            o["n"], o["n_ts"] = rec["open"], now
            if "paper" in rec:
                o["live"] = not rec.get("paper")
        if "[LIVE]" in str(rec.get("text", "")):
            o["live"] = True
        m = TAG_RE.search(str(rec.get("text", "")))       # v0.5.0: the trade's / box's mode for the digest labels
        if code == "ENT" and ref:                         # v0.5.2: the all-clear's quantity and entry premium
            q = ENT_QTY_RE.search(str(rec.get("text", "")))
            if q:
                self.ent_info[(box, ref[:8])] = (int(q.group(1)), float(q.group(2)))
        if m:
            if code == "ENT" and ref:
                self.ref_mode[(box, ref[:8])] = m.group(1)
            elif code == "UP":
                self.box_mode[box] = m.group(1)

    def open_n(self, box):
        """The larger of the box's last reported count (a BLIND names it) and the ENT/EXT-tracked set: when the two
        disagree the box is treated as holding a position, because naming a flat box first costs nothing and
        burying a box with a position costs the operator the minute that matters."""
        o = self.open.get(box)
        if not o:
            return 0
        return max(o["n"] or 0, len(o["refs"]))

    def order(self, boxes):
        """Open-position boxes first (most open first), then the rest by name."""
        return sorted(boxes, key=lambda b: (0 if self.open_n(b) else 1, -self.open_n(b), b))

    def _tag(self, box, rec=None):
        n = self.open_n(box)
        if not n:
            return box
        live = self.open.get(box, {}).get("live")
        extra = ", paged by box" if rec is not None and rec.get("via") == "direct" else ""
        return "%s (%d open, %s%s)" % (box, n, "LIVE" if live else "paper", extra)

    # ── intake ──────────────────────────────────────────────────────────────────────────────────────────────────────
    def ingest_alert(self, box, rec, replay=False):
        """One [alert] from `box`. -> True when control now owns its delivery (the pager acks it)."""
        now = self.clock()
        aid = str(rec.get("id", ""))
        key = (box, aid)
        with self.lock:
            if key in self.taken:
                return self.taken[key] == "routed"
            via = rec.get("via", "control")
            if via == "control" and not replay:
                try:
                    age = now - float(rec.get("ts", now))
                except (TypeError, ValueError):
                    age = 0.0
                if age > ACCEPT_WINDOW_S:
                    self.taken[key] = "late"
                    self.log("%s: alert %s is %.0fs old - the box sends it; not taken" % (box, aid, age))
                    return False
            if via == "control" and not self.healthy(now) and not replay:
                return False                          # do not take what we cannot deliver; the box will
            if self.spool_on and not replay:
                if not self._spool({"t": "in", "box": box, "rec": rec}):
                    return False
            self.taken[key] = "routed" if via == "control" else "direct"
            if via != "control":
                self.direct_done.add(key)
            self._note_open(box, rec, now)
            feed = "group"
            if self.triage is not None and not replay:
                try:
                    _typ, feed, _act = self.triage.on_event(box, rec)
                except Exception as e:                # noqa: BLE001 - triage never costs an alert its delivery
                    self.log("%s: triage failed (%s); delivered as usual" % (box, type(e).__name__))
            self._place(box, rec, now, feed=feed)     # an UP/DN is held GROUP_HOLD_S (a digest DIGEST_HOLD_S)
            return via == "control"

    def ingest_alerted(self, box, aid):
        """The box sent `aid` itself (control did not ack in time)."""
        with self.lock:
            self.direct_done.add((box, str(aid)))
            if self.spool_on:
                self._spool({"t": "done", "ids": ["%s|%s" % (box, aid)]})

    def _place(self, box, rec, now, feed="group"):
        code = rec.get("code", "MSG")
        if code == "UP":                              # v0.5.6: a fresh bot process is not blind until it says so
            self._end_blind_on_start(box, now)
        now_crit = feed == "now" or bool(CRIT_RE.search(rec.get("text", "")))     # v0.4.1: the triage's "now"
        cls = self._class(rec, now_crit)                                         # v0.5.0
        if code in EPISODE_CODES:
            if cls == "critical" and self._blind_open(rec):    # BLIND with positions: as before + a follow-up
                self._investigate(box, rec, now, why="BLIND with open positions")
            return self._blind(box, rec, now)
        if code == "SEE":
            return self._sight(box, rec, now)
        if cls == "critical":
            return self._critical(box, rec, now)
        if cls == "transient":
            return self._transient(box, rec, now)
        if cls == "routine":
            return self._routine(box, rec, now)
        if alert_triage.CTL_UP_RE.search(str(rec.get("text", ""))):    # v0.5.0: the fleet's recovery lines -> one
            gk = ("CTLUP", "")
            if gk not in self.groups:
                self.groups[gk] = Group(gk, "CTLUP", now, now + CTL_FOLD_HOLD_S)
            self.groups[gk].members[box] = rec
            self._decide("ctl_up_fold", box, ["%s|%s" % (box, rec.get("id"))], via=rec.get("via"))
            return None
        if code in GROUP_CODES and rec.get("via") == "control" and not now_crit:
            gk = (code, (rec.get("cause") or "") if code != "MSG" else _shape(rec.get("text"), box))
            g = self.groups.get(gk)
            if g is None:
                g = self.groups[gk] = Group(gk, code, now, now + (DIGEST_HOLD_S if feed == "digest" else GROUP_HOLD_S))
            g.members[box] = rec
            return None
        if rec.get("via") != "control":
            return None                               # the box delivered it; nothing to send
        prio = CODE_PRIO.get(code, P_LOW)
        if now_crit:
            prio = P_CRIT
        self._enqueue(Msg(rec.get("text", ""), prio, ["%s|%s" % (box, rec.get("id"))], now, label=code,
                          ev={box: self._ets(rec, now)}))
        return None

    # ── v0.5.0 (ROUTE.3): classes, holds, the routine bundle, investigations ───────────────────────────────────────
    def _class(self, rec, now_crit=False):
        if now_crit:
            return "critical"
        try:
            return alert_triage.alert_class(rec)
        except Exception:                                       # noqa: BLE001 - an unknown record keeps the old path
            return "info"

    @staticmethod
    def _blind_open(rec):
        """v0.5.3: a BLD the triage types BLIND_OPEN (not BLIND_LIVE); an unreadable record keeps the old path."""
        try:
            return alert_triage.classify(rec) != "BLIND_LIVE"
        except Exception:                                       # noqa: BLE001
            return True

    @staticmethod
    def _ref(rec):
        try:
            return alert_triage.trade_ref(rec)
        except Exception:                                       # noqa: BLE001
            return str(rec.get("ref") or "")[:8]

    def _ets(self, rec, now):
        try:
            return float(rec.get("ts"))
        except (TypeError, ValueError):
            return now

    def _decide(self, decision, box="", ids=(), **kw):
        row = {"at": round(self.clock(), 3), "decision": decision, "box": box, "ids": list(ids)}
        row.update({k: v for k, v in kw.items() if v is not None})
        self.decisions.append(row)
        if not self.spool_on:
            return
        try:
            d = datetime.fromtimestamp(self.clock(), ettime.ET).date().isoformat()
            dd = os.path.join(self.state_dir, "decisions")
            os.makedirs(dd, exist_ok=True)
            with open(os.path.join(dd, "%s.jsonl" % d), "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        except Exception as e:                                  # noqa: BLE001
            self.log("decision not written (%s)" % type(e).__name__)

    def _mode(self, box, rec, ref=""):
        t = str(rec.get("text", ""))
        m = TAG_RE.search(t)
        if m:
            return m.group(1)
        if ref and (box, ref) in self.ref_mode:
            return self.ref_mode[(box, ref)]
        if "LIVE close" in t or "LIVE stop" in t:
            return "LIVE"
        return self.box_mode.get(box) or ("LIVE" if self.open.get(box, {}).get("live") else "")

    def _tagged(self, box, rec, ref=""):
        t = str(rec.get("text", ""))
        if TAG_RE.search(t):
            return t
        mode = self._mode(box, rec, ref)
        return ("[%s] %s" % (mode, t)) if mode else t

    def _critical(self, box, rec, now):
        ets = self._ets(rec, now)
        self._flush_box(box, now, before=ets, escalate_holds=True)
        aid = "%s|%s" % (box, rec.get("id"))
        if rec.get("via") != "control":
            self._decide("critical_direct", box, [aid], note="the box paged it; control follows up",
                         text=str(rec.get("text", ""))[:120])
        else:
            self._decide("critical_now", box, [aid], text=str(rec.get("text", ""))[:120])
            self._enqueue(Msg(rec.get("text", ""), P_CRIT, [aid], now, label=rec.get("code", "MSG"), ev={box: ets}))
        ref = self._ref(rec)
        if ref:                                       # v0.5.2: its close earns the all-clear
            self.alerted.setdefault((box, ref), ets)
            q = OPEN_QTY_RE.search(str(rec.get("text", "")))
            if q and (box, ref) not in self.ent_info:
                self.ent_info[(box, ref)] = (int(q.group(2)), None)
        self._investigate(box, rec, now, why="critical alert")          # after the page: it never goes first
        return None

    def _transient(self, box, rec, now):
        ref = self._ref(rec)
        ets = self._ets(rec, now)
        aid = "%s|%s" % (box, rec.get("id"))
        key = (box, ref) if ref else (box, "id:%s" % rec.get("id"))
        # out of order: its close already reached control and waits in the digest -> folded into that line
        if ref:
            for e in self.bundle:
                if e["box"] == box and e["code"] == "EXT" and e["ref"] == ref:
                    e.setdefault("held", []).append(rec)
                    e["ids"].append(aid)
                    e["suffix"] = self._suffix(e["held"])
                    self._decide("fold", box, list(e["ids"]), ref=ref, note="its close arrived first; folded into "
                                 "the close line", suffix=e["suffix"].strip(), text=str(rec.get("text", ""))[:160])
                    return None
            if (box, ref) in self.escalated or (box, ref) in self.alerted:
                self._decide("hold_after_escalation", box, [aid], ref=ref, note="the trade was already escalated; "
                             "this page is part of that escalation, not sent", text=str(rec.get("text", ""))[:160])
                self._spool({"t": "done", "ids": [aid], "suppressed": True})
                return None
            c = self.closed.get((box, ref))
            if c is not None and c.get("sent"):
                self._decide("stale", box, [aid], ref=ref, note="the close of this trade was already delivered; "
                             "the retry page is not sent", text=str(rec.get("text", ""))[:160])
                self._spool({"t": "done", "ids": [aid], "suppressed": True})
                return None
        h = self.holds.get(key)
        if h is not None:                             # a second retry page of the same trade rides the first hold
            h["recs"].append(rec)
            h["ids"].append(aid)
            self._decide("hold_join", box, [aid], ref=ref or None)
            return None
        self.holds[key] = {"box": box, "ref": ref, "recs": [rec], "ids": [aid], "t_in": now, "ts": ets,
                           "due": now + TRANSIENT_HOLD_S}
        self._decide("hold", box, [aid], ref=ref or None, window_s=TRANSIENT_HOLD_S,
                     text=str(rec.get("text", ""))[:160])
        return None

    def _routine(self, box, rec, now):
        code = str(rec.get("code") or "")
        ref = str(rec.get("ref") or "")[:8]
        ets = self._ets(rec, now)
        aid = "%s|%s" % (box, rec.get("id"))
        held = None
        if code == "EXT":
            hkey = (box, ref) if ref and (box, ref) in self.holds else next(
                (k for k, h in self.holds.items() if h["box"] == box and not h["ref"]), None)
            if hkey is not None:
                held = self.holds.pop(hkey)
            if ref:
                self.closed[(box, ref)] = {"ts": ets, "t_in": now, "sent": rec.get("via") != "control"}
            if ref and ((box, ref) in self.escalated or (box, ref) in self.alerted):
                return self._resolved(box, ref, rec, ets, now, held)          # v0.5.2: the all-clear
        if rec.get("via") != "control":
            if held is not None:                      # v0.5.2: the box sent its close itself; the retry stays silent
                self._decide("fold", box, list(held["ids"]) + [aid], ref=ref or None, note="the box sent the close "
                             "itself; the retry page is not sent", suffix=self._suffix(held["recs"]).strip())
                self._spool({"t": "done", "ids": list(held["ids"]), "suppressed": True})
                return None
            self._decide("routine_direct", box, [aid], note="the box sent it itself")
            return None
        e = {"ts": ets, "seq": next(self.ev_seq), "box": box, "rec": rec, "note": "", "ids": [aid], "ref": ref,
             "code": code}
        if held is not None:                          # v0.5.2: the resolved retry rides its close line, no message
            e["held"] = list(held["recs"])
            e["ids"] = list(held["ids"]) + [aid]
            e["suffix"] = self._suffix(e["held"])
            self._decide("fold", box, list(e["ids"]), ref=ref or None, gap_s=round(max(0.0, ets - held["ts"]), 1),
                         suffix=e["suffix"].strip(), note="folded into the close line of the routine digest")
        self.bundle.append(e)
        if self.bundle_due is None:
            self.bundle_due = now + ROUTINE_BUNDLE_S
        self._decide("bundle", box, [aid], ref=ref or None, due_in_s=round(self.bundle_due - now, 1))
        return None

    @staticmethod
    def _retry_summary(text):
        t = str(text or "")
        m = re.search(r"order (\d+) ended (\w+)", t)
        if "NOT FILLED" in t or "UNFILLED" in t:
            return ("first close order %s ended %s unfilled" % (m.group(1), m.group(2))) if m else \
                "the first close order did not fill by its deadline"
        if "REJECTED" in t:
            return "the first close order was rejected"
        if "REFUSED" in t:
            return "the broker refused the first close"
        if "NO MARK" in t:
            return "there was no mark for the first close"
        if "could not be read" in t or "reply lost" in t:
            return "the first close's state could not be read"
        if "Exit NOT confirmed" in t:
            return "the first exit was not confirmed"
        return "the first close attempt did not complete"

    @staticmethod
    def _suffix(recs):
        """v0.5.2: what a resolved transient adds to its close line: " · close took N tries" (N = retry pages + 1)
        and " · stop escalated to the bid / the ask / market" (the furthest a LIVE.6 page said)."""
        tries, stop = 0, None
        for r in recs:
            try:
                where = alert_triage.stop_escalation(r.get("text"))
            except Exception:                                   # noqa: BLE001
                where = None
            if where:
                stop = where if stop != "market" else stop
            else:
                tries += 1
        out = ""
        if tries:
            out += " \u00b7 close took %d tries" % (tries + 1)
        if stop:
            out += " \u00b7 stop escalated to %s" % stop
        return out

    def _resolved(self, box, ref, rec, ets, now, held=None):
        """v0.5.2: the close of a trade control escalated (or paged critical about): ONE all-clear line, at once, in
        the box's order, in place of its digest line. Its open investigation closes silently."""
        aid = "%s|%s" % (box, rec.get("id"))
        t_alert = self.alerted.pop((box, ref), None)
        esc = self.escalated.pop((box, ref), None)
        if t_alert is None:
            t_alert = held["ts"] if held else (esc if esc is not None else ets)
        ids = (list(held["ids"]) if held else []) + [aid]
        text = str(rec.get("text", ""))
        qty, prem = self.ent_info.get((box, ref), (None, None))
        m = PNL_RE.search(text)
        pnl = None
        if m:
            try:
                pnl = float(m.group(2)) * (-1.0 if m.group(1) == "-" else 1.0)
            except ValueError:
                pnl = None
        what = "closed"
        if qty:
            what += " %d" % qty
            if prem is not None and pnl is not None:
                what += " @ $%.2f" % max(0.0, prem + pnl / (qty * 100.0))
        line = "\u2705 resolved: %s %s %s (%.0f s after the alert)" % (box, ref, what, max(0.0, ets - t_alert))
        if m:
            line += " \u00b7 pnl=%s" % m.group(0)[4:]
        for k, inv in self.inv.items():
            if inv["box"] == box and inv["ref"] == ref and not inv["done"]:
                inv["done"], inv["resolved"] = True, True
                self._decide("investigate_resolved", box, [], ref=ref, note="the trade closed; no ack / timeout line")
            elif inv["box"] == box and inv["ref"] == ref:
                inv["resolved"] = True
        if self.closed.get((box, ref)) is not None:
            self.closed[(box, ref)]["sent"] = True
        self._flush_box(box, now, before=ets, escalate_holds=False)
        self._decide("resolved", box, ids, ref=ref, after_s=round(max(0.0, ets - t_alert), 1), via=rec.get("via"),
                     text=line)
        self._enqueue(Msg(line, P_HIGH, ids, now, label="resolved", ev={box: ets}))
        return None

    def _escalate(self, key, now, why="unresolved"):
        h = self.holds.pop(key, None)
        if h is None:
            return
        box, ref = h["box"], h["ref"]
        first = h["recs"][0]
        waited = now - h["t_in"]
        if ref:
            self.escalated[(box, ref)] = now
            self.alerted.setdefault((box, ref), h["ts"])
        routed = any(r.get("via") == "control" for r in h["recs"])
        body = "\nBox: ".join(str(r.get("text", "")).strip() for r in h["recs"] if r.get("via") == "control") \
            if routed else "(the box paged this itself)"
        try:
            stop_only = all(alert_triage.stop_escalation(r.get("text")) for r in h["recs"])
        except Exception:                                       # noqa: BLE001
            stop_only = False
        said = "escalated its stop" if stop_only else "said it was retrying"
        text = ("\U0001F6A8 %s LIVE close NOT resolved %.0f s after the box %s (trade %s) - the "
                "position may still be OPEN.\nBox: %s\nControl is investigating; the finding follows." % (
                    self._tag(box), waited, said, ref or "?", body))
        self._decide("escalate", box, h["ids"], ref=ref or None, waited_s=round(waited, 1), why=why)
        self._enqueue(Msg(text, P_CRIT, h["ids"], now, label="escalate", ev={box: h["ts"]}))
        self._investigate(box, first, now, ref=ref, why="a retried live close still unresolved after %.0f s" % waited)

    def _flush_box(self, box, now, before=None, escalate_holds=False):
        """Bring `box`'s held events older than `before` into the queue now (a critical or a fold must not overtake
        them). Bundle entries go as one message, group members as their own words; open holds escalate when asked."""
        lim = float("inf") if before is None else before
        mine = [e for e in self.bundle if e["box"] == box and e["ts"] <= lim]
        if mine:
            self.bundle = [e for e in self.bundle if e not in mine]
            self._emit_bundle(mine, now, why="ahead of a newer %s event" % box)
            if not self.bundle:
                self.bundle_due = None
        for gk, g in list(self.groups.items()):
            m = g.members.get(box)
            if m is not None and self._ets(m, now) <= lim:
                g.members.pop(box)
                ids = ["%s|%s" % (box, m.get("id"))]
                self._enqueue(Msg(m.get("text", ""), CODE_PRIO.get(g.code, P_LOW), ids, now, label=g.code,
                                  ev={box: self._ets(m, now)}))
                self._decide("group_flush_early", box, ids)
                if not g.members:
                    del self.groups[gk]
        if escalate_holds:
            for k in [k for k, h in self.holds.items() if h["box"] == box and h["ts"] <= lim]:
                self._escalate(k, now, why="a critical alert from the same box")

    def _emit_bundle(self, entries, now, why=""):
        entries = [e for e in sorted(entries, key=lambda e: (e["ts"], e["seq"]))
                   if not all(tuple(i.split("|", 1)) in self.direct_done for i in e["ids"])]
        if not entries:
            return
        ids = [i for e in entries for i in e["ids"]]
        ev = {}
        for e in entries:
            ev[e["box"]] = min(ev.get(e["box"], e["ts"]), e["ts"])
        for e in entries:
            if e["code"] == "EXT" and e["ref"] and (e["box"], e["ref"]) in self.closed:
                self.closed[(e["box"], e["ref"])]["sent"] = True
        for e in entries:                             # labelled at the flush: an ENT that arrived late still names it
            tx = self._tagged(e["box"], e["rec"], e["ref"])
            if e.get("held") and not TAG_RE.search(tx):        # v0.5.2: a folded close of a LIVE retry / stop page
                tx = "[%s] %s" % (self._mode(e["box"], e["held"][0], e["ref"]) or "LIVE", tx)
            e["text"] = tx + e.get("suffix", "") + e.get("note", "")
        if len(entries) == 1:
            text = entries[0]["text"]
        else:
            nl = sum(1 for e in entries if "[LIVE]" in e["text"])
            np_ = sum(1 for e in entries if "[PAPER]" in e["text"])
            head = "\U0001F4CB %d trade events %s-%s ET (%d LIVE, %d paper)" % (
                len(entries), et_hm(entries[0]["ts"]), et_hm(entries[-1]["ts"]), nl, np_)
            text = head + "\n" + "\n".join(e["text"] for e in entries)
        self._decide("bundle_flush", "", ids, n=len(entries), why=why or None)
        self._enqueue(Msg(text, P_TRADE, ids, now, label="bundle", ev=ev))

    def _tick_v5(self, now):
        for k in [k for k, h in self.holds.items() if now >= h["due"]]:
            self._escalate(k, now)
        if self.bundle_due is not None and now >= self.bundle_due:
            held_ts = {}
            for h in self.holds.values():
                held_ts[h["box"]] = min(held_ts.get(h["box"], h["ts"]), h["ts"])
            go = [e for e in self.bundle if not (e["box"] in held_ts and e["ts"] > held_ts[e["box"]])]
            keep = [e for e in self.bundle if e not in go]
            self.bundle = keep
            if go:
                self._emit_bundle(go, now)
            if keep:
                self._decide("bundle_keep_back", "", [i for e in keep for i in e["ids"]],
                             note="newer than the same box's open hold")
                self.bundle_due = min(h["due"] for h in self.holds.values()) + 0.5 if self.holds else now
            else:
                self.bundle_due = None
        for k in [k for k, c in self.closed.items() if now - c["t_in"] > CLOSED_MEMORY_S]:
            del self.closed[k]
        for k in [k for k, ts in self.alerted.items() if now - ts > ALERTED_MEMORY_S]:     # v0.5.2
            del self.alerted[k]
            self.escalated.pop(k, None)
        while len(self.ent_info) > ENT_INFO_MAX:
            del self.ent_info[next(iter(self.ent_info))]
        for k, inv in list(self.inv.items()):
            if inv["done"]:
                if now - inv["start"] > INVESTIGATE_DEDUP_S:
                    del self.inv[k]
                continue
            if not inv["acked"] and now - inv["start"] >= INVESTIGATE_ACK_S:
                inv["acked"] = True
                self._decide("investigate_ack", inv["box"], [], ref=inv["ref"] or None)
                self._enqueue(Msg("\U0001F50E Control has it: %s - investigating (%s); the finding follows." % (
                    inv["label"], inv["why"]), P_CRIT, [], now, label="inv-ack"))
            if now - inv["start"] >= INVESTIGATE_BUDGET_S:
                inv["done"], inv["timed_out"] = True, True
                self._decide("investigate_timeout", inv["box"], [], ref=inv["ref"] or None)
                self._enqueue(Msg("\U0001F50E re: %s\nNo finding within %.0f s (the box could not be read in time). "
                                  "Action: check TastyTrade and the box." % (inv["label"], INVESTIGATE_BUDGET_S),
                                  P_CRIT, [], now, label="inv-timeout"))

    @staticmethod
    def _spawn_thread(fn):
        threading.Thread(target=fn, name="alert-investigate", daemon=True).start()

    def _investigate(self, box, rec, now, ref=None, why=""):
        if alert_triage.CTL_DOWN_RE.search(str(rec.get("text", ""))) and not self._replaying:
            return self._answer_ctl_down(box, rec, now)
        ref = self._ref(rec) if ref is None else ref
        key = (box, ref or _shape(rec.get("text"), box)[:80])
        if self._replaying:
            self._decide("investigate_skip", box, [], ref=ref or None, note="a spool replay after a restart")
            return
        try:
            if alert_triage.classify(rec) == "DISK":            # a disk page is the triage's PURGE path, not a trade
                return
        except Exception:                                       # noqa: BLE001
            pass
        label = "%s %s" % (box, re.sub(r"\s+", " ", str(rec.get("text", ""))).strip()[:90])
        if self.investigator is None:
            self._decide("investigate_off", box, [], ref=ref or None, note="no investigator (dry run / gate)")
            return
        old = self.inv.get(key)
        if old is not None and now - old["start"] < INVESTIGATE_DEDUP_S:
            self._decide("investigate_dedup", box, [], ref=ref or None)
            return
        day = datetime.fromtimestamp(now, ettime.ET).date().isoformat()
        if self.inv_day[day] >= INVESTIGATE_MAX_DAY:
            self._decide("investigate_cap", box, [], ref=ref or None)
            return
        self.inv_day[day] += 1
        inv = {"box": box, "ref": ref, "start": now, "acked": False, "done": False, "timed_out": False,
               "label": label, "why": why, "ets": self._ets(rec, now)}
        self.inv[key] = inv
        self._decide("investigate_start", box, [], ref=ref or None, why=why)
        rec = dict(rec)

        def work():
            with self.inv_sem:
                try:
                    text, risk = self.investigator.run(box, rec, ref=ref, why=why)
                except Exception as e:                          # noqa: BLE001 - a failure is a sentence, not a crash
                    text, risk = "%s: the investigation failed (%s)." % (box, type(e).__name__), None
            self.finding(key, text, risk)
        try:
            self.spawn(work)
        except Exception as e:                                  # noqa: BLE001
            inv["done"] = True
            self._decide("investigate_failed", box, [], why=type(e).__name__)

    def _answer_ctl_down(self, box, rec, now):
        """A box's "control not acking" page: the answer is control's own health, sent once for the fleet."""
        key = ("*", "ctl-down")
        old = self.inv.get(key)
        if old is not None and now - old["start"] < INVESTIGATE_DEDUP_S:
            self._decide("investigate_dedup", box, [], note="control-down notice: answered once for the fleet")
            return
        self.inv[key] = {"box": box, "ref": "", "start": now, "acked": True, "done": False, "timed_out": False,
                         "label": "%s control not acking" % box, "why": "control-down notice",
                         "ets": self._ets(rec, now)}
        self._decide("investigate_start", box, [], why="control-down notice (control's own health)")
        last = ("%.0f s ago" % (now - self.last_send)) if self.last_send else "none yet"
        ok = self.healthy(now)
        self.finding(key, "Control is %s: it received this page at %s ET; Telegram queue %d, last send %s. %s" % (
            "UP" if ok else "DEGRADED", et_hm(now), len(self.queue), last,
            "Routine alerts come from control again once each box sees its ack (a 'control acking again' line "
            "follows)." if ok else "Control cannot deliver reliably; the boxes keep sending direct."),
            False if ok else None)

    def finding(self, key, text, risk):
        """An investigation's answer. Sent as "re: <alert>"; P0 unless it says no money is at risk."""
        now = self.clock()
        with self.lock:
            inv = self.inv.get(key)
            if inv is None:
                return
            late = inv["done"]
            inv["done"] = True
            if inv.get("resolved"):                   # v0.5.2: the trade closed and the all-clear went; logged only
                self._decide("finding_after_resolved", inv["box"], [], ref=inv["ref"] or None, risk=risk,
                             took_s=round(now - inv["start"], 1), finding=str(text)[:300],
                             note="the trade closed before the finding; not sent")
                return
            action = {True: "Action: CHECK TASTYTRADE NOW - money may be at risk.",
                      False: "Action: none needed - nothing is at risk.",
                      None: "Action: check TastyTrade and the box."}[risk if risk in (True, False) else None]
            msg = "\U0001F50E re: %s%s\n%s\n%s" % (inv["label"], " (late)" if late else "", str(text).strip(), action)
            self._decide("investigate_done", inv["box"], [], ref=inv["ref"] or None, risk=risk,
                         took_s=round(now - inv["start"], 1), late=late, finding=str(text)[:300])
            self._enqueue(Msg(msg, P_HIGH if risk is False else P_CRIT, [], now, label="finding",
                              ev={inv["box"]: inv["ets"] + 0.0005}))       # after the alert it answers

    def _episode_for(self, box=None, cause=None, boxes=()):
        """The open episode matching a box, a box set or a cause (prefix either way)."""
        cands = list(self.episodes.values())
        for ep in cands:
            if box and box in ep.blind:
                return ep
        for ep in cands:
            if boxes and set(boxes) & set(ep.ever):
                return ep
        if cause:
            c = str(cause).lower()
            for ep in cands:
                e = ep.cause.lower()
                if e.startswith(c) or c.startswith(e):
                    return ep
        return None

    def _close_ids(self, ids, why, box="", **kw):
        """v0.5.6: alerts the router took and will never carry in a message are closed in the spool ("done" +
        "closed": why), so nothing it took is left owed. One decision row per close."""
        ids = [i for i in ids if i]
        if not ids:
            return
        self._spool({"t": "done", "ids": list(ids), "closed": why})
        self._decide("blind_closed", box, ids, why=why, **kw)

    def _end_blind_on_start(self, box, now):
        """v0.5.6: a box's UP (a fresh bot process) ends its blind in every episode; its owed ids close."""
        for ep in list(self.episodes.values()):
            if box not in ep.blind:
                continue
            ep.blind.pop(box, None)
            ep.last = now
            ids = list(ep.pending_ids.pop(box, []))
            sup = ep.pending_recover.pop(box, None)
            if sup and sup.get("id"):
                ids.append("%s|%s" % (box, sup.get("id")))
            ep.announced.discard(box)
            if ids:
                self._close_ids(ids, "bot_restarted", box, cause=ep.cause)
            else:                                     # nothing owed (its BLIND went out): the record only
                self._decide("blind_closed", box, [], why="bot_restarted", cause=ep.cause)
            self.log("%s: bot restarted - no longer blind in the %s episode (%d still blind)"
                     % (box, ep.cause, len(ep.blind)))

    def _blind(self, box, rec, now):
        cause = rec.get("cause") or "UNKNOWN"
        ep = self.episodes.get(("BLD", cause))
        if ep is None:
            ep = self.episodes[("BLD", cause)] = Episode(("BLD", cause), cause, now)
        ep.last = now
        aid = "%s|%s" % (box, rec.get("id"))
        sup = ep.pending_recover.pop(box, None)                     # v0.5.6: a SEE this BLIND overtakes is closed
        if sup and sup.get("id"):
            self._close_ids(["%s|%s" % (box, sup.get("id"))], "sight_superseded", box, cause=cause)
        if box in ep.blind and box in ep.announced:                 # v0.5.6: a repeat of a blind already announced
            ep.blind[box] = rec
            self._close_ids([aid], "blind_repeat", box, cause=cause)
            return
        if box in ep.recovered:                                     # v0.5.6: blind again after its recovery: say so
            ep.announced.discard(box)
        ep.blind[box] = rec
        ep.ever.setdefault(box, rec)
        ep.recovered.pop(box, None)
        ep.pending_ids.setdefault(box, []).append(aid)
        if not ep.announced and ep.due_announce is None:
            ep.due_announce = now + GROUP_HOLD_S
        elif ep.announced and box not in ep.announced and ep.due_announce is None:
            ep.due_announce = now + UPDATE_HOLD_S

    def _sight(self, box, rec, now):
        ep = self._episode_for(box=box)
        if ep is None:
            if rec.get("via") == "control":
                self._enqueue(Msg(rec.get("text", ""), P_HIGH, ["%s|%s" % (box, rec.get("id"))], now, label="SEE"))
            return
        ep.last = now
        ep.pending_recover[box] = rec
        if ep.due_recover is None:
            ep.due_recover = now + RECOVERY_HOLD_S

    def ingest_status(self, st):
        """A line from the recovery side: {"kind", "text", "boxes", "cause", "ts"}."""
        now = self.clock()
        kind = st.get("kind") if st.get("kind") in STATUS_KINDS else "info"
        text = str(st.get("text", "")).strip()
        boxes = [str(b) for b in (st.get("boxes") or [])]
        m = alert_triage.NODE_DOWN_RE.search(text)                     # v0.5.3: the probe's node DOWN -> reassign
        if m and self.triage is not None and not self._replaying:
            try:
                self.triage.on_node_down(m.group(1), text=text)
            except Exception as e:                                     # noqa: BLE001 - the line is still sent
                self.log("node-down hand-off failed (%s)" % type(e).__name__)
        with self.lock:
            ep = self._episode_for(cause=st.get("cause"), boxes=boxes) if (st.get("cause") or boxes) else None
            if kind == "working" and ep is not None and not ep.announced:
                ep.notes.append(text)                 # rides the episode's first message
                return
            if kind == "recovered" and ep is not None:
                for b in boxes or list(ep.blind):
                    if b in ep.blind:
                        ep.pending_recover[b] = {"via": "status", "text": text}
                if text:
                    ep.notes.append(text)
                if ep.due_recover is None:
                    ep.due_recover = now + RECOVERY_HOLD_S
                return
            icon = {"working": "\U0001F6E0", "recovered": "✅", "critical": "\U0001F6A8"}.get(kind, "ℹ️")
            head = {"working": "Working on it", "recovered": "Recovered", "critical": "CONTROL",
                    "info": "Control"}[kind]
            who = (" | " + ", ".join(self._tag(b) for b in self.order(boxes))) if boxes else ""
            cause = (" | cause " + str(st.get("cause"))) if st.get("cause") else ""
            prio = P_CRIT if kind == "critical" or any(self.open_n(b) for b in boxes) else P_HIGH
            self._enqueue(Msg("%s %s: %s%s%s" % (icon, head, text, cause, who), prio, [], now, label="status"))

    # ── the clock ───────────────────────────────────────────────────────────────────────────────────────────────────
    def tick(self, now=None):
        """Flush every due group / episode message into the queue, then send what pacing allows."""
        now = self.clock() if now is None else now
        with self.lock:
            self.last_tick = now
            self._tick_v5(now)                        # v0.5.0: holds, the routine bundle, investigation clocks
            for gk in [k for k, g in self.groups.items() if now >= g.due]:
                self._flush_group(self.groups.pop(gk), now)
            for ek, ep in list(self.episodes.items()):
                if ep.due_announce is not None and now >= ep.due_announce:
                    self._announce(ep, now)
                if ep.due_recover is not None and now >= ep.due_recover:
                    self._recover(ep, now)
                if not ep.blind and ep.due_announce is None and ep.due_recover is None:
                    del self.episodes[ek]
                elif now - ep.last > EPISODE_IDLE_S:
                    self.log("episode %s idle %.0f min; closed (still blind: %s)"
                             % (ep.cause, (now - ep.last) / 60, ", ".join(ep.blind)))
                    del self.episodes[ek]
        self._send_due(now)

    def _flush_group(self, g, now):
        if g.code == "CTLUP":                         # v0.5.0: one line for the fleet; box-direct copies not re-sent
            routed = [b for b in sorted(g.members) if g.members[b].get("via") == "control"]
            if not routed:
                return
            boxes = sorted(g.members)
            self._enqueue(Msg("\u2705 control acking again on %d box%s (%s) - routine alerts come from control again"
                              % (len(boxes), "" if len(boxes) == 1 else "es", ", ".join(boxes)), P_HIGH,
                              ["%s|%s" % (b, g.members[b].get("id")) for b in routed], now, label="ctl-up",
                              ev={b: self._ets(g.members[b], now) for b in routed}))
            return
        boxes = self.order(list(g.members))
        ids = ["%s|%s" % (b, g.members[b].get("id")) for b in boxes]
        if len(boxes) == 1:
            rec = g.members[boxes[0]]
            self._enqueue(Msg(rec.get("text", ""), CODE_PRIO.get(g.code, P_LOW), ids, now, label=g.code,
                              ev={boxes[0]: self._ets(rec, now)}))
            return
        when = et_hm(g.first_ts)
        if g.code == "UP":
            head = "\U0001F680 %d boxes STARTED %s ET%s" % (len(boxes), when,
                                                             (" (%s)" % g.key[1]) if g.key[1] else "")
            body = ["%s %s" % (self._tag(b), g.members[b].get("brief") or "") for b in boxes]
            text = head + "\n" + "\n".join(x.rstrip() for x in body)
        elif g.code == "DN":
            head = "\U0001F534 %d boxes STOPPED %s ET%s" % (len(boxes), when,
                                                             (" - " + g.key[1]) if g.key[1] else "")
            text = head + "\n" + self._listing(boxes, g.members)
        else:
            sample = g.members[boxes[0]].get("text", "")
            text = ("%d boxes, same alert since %s ET:\n" % (len(boxes), when)) + self._listing(boxes, g.members) + \
                   "\n" + sample.replace(boxes[0], "{SYM}")
        prio = P_CRIT if any(self.open_n(b) for b in boxes) and g.code != "UP" else CODE_PRIO.get(g.code, P_LOW)
        self._enqueue(Msg(text, prio, ids, now, label="group-" + g.code,
                          ev={b: self._ets(g.members[b], now) for b in boxes}))

    def _listing(self, boxes, members=None):
        opened = [b for b in boxes if self.open_n(b)]
        rest = [b for b in boxes if not self.open_n(b)]
        lines = []
        if opened:
            lines.append("OPEN POSITIONS: " + ", ".join(self._tag(b, (members or {}).get(b)) for b in opened))
        if rest:
            lines.append(("Also: " if opened else "") + ", ".join(rest))
        return "\n".join(lines)

    def _announce(self, ep, now):
        new = [b for b in ep.blind if b not in ep.announced]
        ep.due_announce = None
        if not new:
            return
        recs = {b: ep.blind[b] for b in new}
        boxes = self.order(new)
        ids = [i for b in boxes for i in (ep.pending_ids.pop(b, None) or ["%s|%s" % (b, recs[b].get("id"))])]
        routed = [b for b in boxes if recs[b].get("via") == "control"]
        first = not ep.announced
        ep.announced.update(new)
        notes, ep.notes = ep.notes, []
        if first and len(boxes) == 1 and not notes:
            if routed:                               # a group of one: the box's own words
                self._enqueue(Msg(recs[boxes[0]].get("text", ""), P_HIGH, ids, now, label="BLD"))
            else:                                    # v0.5.6: the box paged it itself; nothing it sent stays owed
                self._close_ids(ids, "box_paged_itself", boxes[0], cause=ep.cause)
            ep.sent_any = ep.sent_any or bool(routed)
            return
        if not routed and not notes and len(boxes) == 1:
            self._close_ids(ids, "box_paged_itself", boxes[0], cause=ep.cause)    # v0.5.6
            return                                    # the box paged it itself
        since = et_hm(min(float(ep.ever[b].get("ts", ep.start)) for b in ep.ever))
        if first:
            head = "\U0001F534 %d box%s BLIND since %s ET - cause %s" % (len(boxes), "" if len(boxes) == 1 else "es",
                                                                         since, ep.cause)
        else:
            head = "\U0001F534 +%d more BLIND (%s, since %s ET; %d blind now): " % (
                len(boxes), ep.cause, since, len(ep.blind))
        details = {str(recs[b].get("detail") or "") for b in boxes}
        lines = [head, self._listing(boxes, recs)]
        if len(details) == 1 and details != {""}:
            lines.append("detail: " + details.pop())
        for n in notes:
            lines.append("Control: " + n)
        if first and not notes:
            lines.append("Control is on it; updates follow.")
        prio = P_CRIT if any(self.open_n(b) for b in boxes) else P_HIGH
        ep.sent_any = True
        self._enqueue(Msg("\n".join(lines), prio, ids, now, label="episode-BLD"))

    def _recover(self, ep, now):
        back = list(ep.pending_recover)
        recs = dict(ep.pending_recover)
        ep.pending_recover.clear()
        ep.due_recover = None
        for b in back:
            rec = ep.blind.pop(b, None)
            if rec is not None:
                ep.recovered[b] = (now, recs[b].get("blind_for_s"))
            ep.announced.discard(b)                   # v0.5.6: a later BLIND of this box is announced again
            owed = ep.pending_ids.pop(b, None)        # v0.5.6: it sees again before anyone was told it was blind
            if owed:
                self._close_ids(owed, "recovered_before_announce", b, cause=ep.cause)
        ids = ["%s|%s" % (b, recs[b].get("id")) for b in back if recs[b].get("id")]
        notes, ep.notes = ep.notes, []
        if len(ep.ever) == 1 and not notes:
            b = back[0] if back else None
            if b and recs[b].get("via") == "control" and ep.sent_any:
                self._enqueue(Msg(recs[b].get("text", ""), P_HIGH, ids, now, label="SEE"))
            elif b and recs[b].get("via") == "control" and not ep.sent_any:
                # the operator never heard of it from here; the box paged both. v0.5.6: its SEE is closed, not owed
                self._close_ids(ids, "sight_unannounced", b, cause=ep.cause)
            return
        if not back and not notes:
            return
        since = et_hm(min(float(ep.ever[b].get("ts", ep.start)) for b in ep.ever))
        if not ep.blind:
            mins = max(0.0, (now - ep.start) / 60.0)
            head = "✅ All %d boxes see again - %s episode since %s ET (%.0f min)" % (len(ep.ever), ep.cause,
                                                                                        since, mins)
        else:
            head = "✅ %d of %d recovered - %s since %s ET" % (len(ep.recovered), len(ep.ever), ep.cause, since)
        lines = [head]
        if back:
            lines.append("back now: " + ", ".join(self._tag(b) for b in self.order(back)))
        if ep.blind:
            lines.append("STILL BLIND: " + ", ".join(self._tag(b) for b in self.order(list(ep.blind))))
        for n in notes:
            lines.append("Control: " + n)
        prio = P_CRIT if any(self.open_n(b) for b in ep.blind) else P_HIGH
        self._enqueue(Msg("\n".join(lines), prio, ids, now, label="episode-SEE"))

    # ── the queue ───────────────────────────────────────────────────────────────────────────────────────────────────
    def _enqueue(self, m):
        heapq.heappush(self.queue, (m.prio, next(self.seq), m))

    def _oldest_first(self, item, now):
        """-> the queued entry to send instead of `item`: one holding an OLDER event of a box `item` speaks for (the
        oldest such, recursively), as long as it is sendable now; else `item`."""
        seen = set()
        while True:
            m = item[2]
            if not m.ev or id(m) in seen:
                return item
            seen.add(id(m))
            best = None
            for it in self.queue:
                o = it[2]
                if o is m or not o.ev or now < o.not_before:
                    continue
                for b, t in m.ev.items():
                    if b in o.ev and o.ev[b] < t and (best is None or o.ev[b] < best[0]):
                        best = (o.ev[b], it)
            if best is None:
                return item
            item = best[1]

    def pending(self):
        with self.lock:
            return len(self.queue)

    def _all_direct(self, m):
        return bool(m.ids) and all(tuple(i.split("|", 1)) in self.direct_done for i in m.ids)

    def _send_due(self, now):
        """Send at most one message per call, when pacing allows. Called every loop tick."""
        with self.lock:
            while self.queue and self._all_direct(self.queue[0][2]):
                _p, _s, m = heapq.heappop(self.queue)
                self.log("dropped a queued %s: the box delivered it itself" % m.label)
                self._spool({"t": "done", "ids": m.ids})
            if not self.queue:
                return False
            if now < self.hold_until or now - self.last_send < MIN_GAP_S:
                return False
            while self.sent_times and now - self.sent_times[0] >= 60.0:
                self.sent_times.popleft()
            if len(self.sent_times) >= PER_MIN:
                return False
            prio, seq, m = self.queue[0]
            if now < m.not_before:
                return False
            item = self._oldest_first(self.queue[0], now)             # v0.5.0: never newer before older, per box
            self.queue.remove(item)
            heapq.heapify(self.queue)
            prio, seq, m = item
        try:
            verdict, wait, why = self.post(m.text)
        except Exception as e:                                  # noqa: BLE001
            verdict, wait, why = "retry", None, "%s: %s" % (type(e).__name__, e)
        with self.lock:
            self.last_send = now
            self.sent_times.append(now)
            m.attempts += 1
            if verdict == "ok":
                self.fail_since = None
                if m.attempts > 1:                      # v0.5.5: a retry that delivered says so, with its ids
                    self.log("sent after %d attempt(s) %s (%s): %s" % (m.attempts, _ids_tag(m), m.label,
                                                                     m.text[:80].replace("\n", " ")))
                self.sent.append((now, m.label, m.text))
                self._spool({"t": "done", "ids": m.ids})
                return True
            if self.fail_since is None:
                self.fail_since = now
            if verdict == "fatal" or now - m.enq >= DELIVERY_DEADLINE_S:
                self.dropped += 1
                self.log("NOT sent after %d attempt(s) - DROPPED (%s) %s (%s): %s" % (
                    m.attempts, why, _ids_tag(m), m.label, m.text[:80].replace("\n", " ")))
                self._spool({"t": "done", "ids": m.ids, "dropped": True})
                return False
            if wait is not None:
                self.hold_until = now + min(float(wait), RETRY_AFTER_CAP_S)     # a 429 holds the whole queue
            else:
                m.not_before = now + m.backoff
                m.backoff = min(m.backoff * 2, BACKOFF_CAP_S)
            self.log("send failed (%s); retry %d %s" % (why, m.attempts, _ids_tag(m)))
            heapq.heappush(self.queue, (prio, seq, m))
        return False

    # ── the spool ───────────────────────────────────────────────────────────────────────────────────────────────────
    def _spool_path(self, now=None):
        d = datetime.fromtimestamp(now or self.clock(), ettime.ET).date().isoformat()
        return os.path.join(self.state_dir, "spool-%s.jsonl" % d)

    def _spool(self, row):
        if not self.spool_on:
            return True
        try:
            row = dict(row, at=round(self.clock(), 3))
            with open(self._spool_path(), "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=True, separators=(",", ":")) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
            return True
        except Exception as e:                                  # noqa: BLE001
            self.log("spool write failed (%s); not acking" % type(e).__name__)
            return False

    def replay(self):
        """Re-take what an earlier run acked and did not send (within REPLAY_S). -> how many."""
        now = self.clock()
        rows = []
        for path in sorted(p for p in os.listdir(self.state_dir) if p.startswith("spool-"))[-2:]:
            try:
                with open(os.path.join(self.state_dir, path), encoding="utf-8") as fh:
                    rows += [json.loads(ln) for ln in fh if ln.strip()]
            except Exception:                                   # noqa: BLE001
                continue
        done = set()
        for r in rows:
            if r.get("t") == "done":
                done.update(r.get("ids") or [])
        n = 0
        for r in rows:
            if r.get("t") != "in" or now - float(r.get("at", 0)) > REPLAY_S:
                continue
            rec, box = r.get("rec") or {}, r.get("box")
            if "%s|%s" % (box, rec.get("id")) in done:
                with self.lock:
                    self.taken[(box, str(rec.get("id")))] = "routed"
                continue
            self._replaying = True
            try:
                self.ingest_alert(box, rec, replay=True)
            finally:
                self._replaying = False
            n += 1
        return n

    # ── the outbox (the recovery side's door) ───────────────────────────────────────────────────────────────────────
    def poll_outbox(self, outbox=None):
        outbox = outbox or os.path.join(self.state_dir, "outbox")
        try:
            names = sorted(n for n in os.listdir(outbox) if n.endswith(".json"))
        except FileNotFoundError:
            return 0
        n = 0
        for name in names:
            path = os.path.join(outbox, name)
            try:
                with open(path, encoding="utf-8") as fh:
                    st = json.load(fh)
                os.unlink(path)
            except Exception:                                   # noqa: BLE001
                continue
            if self.clock() - float(st.get("ts", self.clock())) > OUTBOX_MAX_AGE_S:
                self.log("outbox line too old (%s); not sent" % str(st.get("text", ""))[:60])
                continue
            self._spool({"t": "st", "st": st})
            self.ingest_status(st)
            n += 1
        return n

    def write_health(self, followed=(), acked=None, first_acked=None):
        try:
            h = {"ts": round(self.clock(), 3), "healthy": self.healthy(), "queue": self.pending(),
                 "episodes": [{"cause": e.cause, "blind": list(e.blind), "recovered": list(e.recovered)}
                              for e in list(self.episodes.values())],
                 "followed": sorted(followed), "dropped": self.dropped, "pid": os.getpid(),
                 "holds": len(self.holds), "bundle": len(self.bundle),
                 "investigations": sum(1 for i in list(self.inv.values()) if not i["done"])}
            if acked is not None:                               # v0.5.1: the outside heartbeat's per-box gate
                h["acked"] = {str(b): round(float(v), 3) for b, v in dict(acked).items()}
            if first_acked is not None:                         # v0.5.4: the boot check's ack-before-UP read
                h["first_acked"] = {str(b): round(float(v), 3) for b, v in dict(first_acked).items()}
            tmp = os.path.join(self.state_dir, "health.json.tmp")
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(h, fh)
            os.replace(tmp, os.path.join(self.state_dir, "health.json"))
        except Exception:                                       # noqa: BLE001
            pass


# ── the recovery side's interface ───────────────────────────────────────────────────────────────────────────────────
_post_n = itertools.count()


def post_status(kind, text, boxes=(), cause="", state_dir=None):
    """Queue one status line for the operator through control's router. kind: working | recovered | info | critical.
    boxes: the symbols it is about (open-position boxes are named first by the router); cause: the episode's cause
    (BARS_STALE, ...) so a "working" line joins the BLIND message it belongs to. -> the outbox file written.
    Needs no credentials; never sends anything itself."""
    if kind not in STATUS_KINDS:
        raise ValueError("kind must be one of %s" % ", ".join(STATUS_KINDS))
    outbox = os.path.join(state_dir or STATE_DIR, "outbox")
    os.makedirs(outbox, exist_ok=True)
    now = _now()
    name = "%.6f-%d-%d.json" % (now, os.getpid(), next(_post_n))
    tmp = os.path.join(outbox, "." + name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"kind": kind, "text": str(text), "boxes": [str(b) for b in boxes], "cause": str(cause or ""),
                   "ts": now}, fh)
    os.replace(tmp, os.path.join(outbox, name))
    return os.path.join(outbox, name)


def router_alive(state_dir=None, max_age_s=30.0):
    """True iff a router wrote health.json within max_age_s and called itself healthy."""
    try:
        with open(os.path.join(state_dir or STATE_DIR, "health.json"), encoding="utf-8") as fh:
            h = json.load(fh)
        return bool(h.get("healthy")) and _now() - float(h.get("ts", 0)) <= max_age_s
    except Exception:                                           # noqa: BLE001
        return False


# ── Telegram, control's pair ────────────────────────────────────────────────────────────────────────────────────────
def telegram_post(token, chat_id, timeout=REQUEST_TIMEOUT_S):
    """-> post(text) for Router. Plain text (no parse_mode can fail on a P&L line). Never logs the token."""
    import requests

    def post(text):
        try:
            r = requests.post(TELEGRAM_API.format(token=token), json={"chat_id": chat_id, "text": text},
                              timeout=timeout)
        except Exception as e:                                  # noqa: BLE001
            return "retry", None, scrub("%s: %s" % (type(e).__name__, e), token)
        code = getattr(r, "status_code", 0)
        if code == 200:
            return "ok", None, "200"
        body = scrub(getattr(r, "text", ""), token)[:160]
        if code == 429:
            try:
                wait = float((r.json().get("parameters") or {}).get("retry_after"))
            except Exception:                                   # noqa: BLE001
                wait = 5.0
            return "retry", wait, "429 %s" % body
        if 400 <= code < 500 and code != 408:
            return "fatal", None, "%d %s" % (code, body)
        return "retry", None, "%d %s" % (code, body)

    return post


def _guarded(post):
    """The notify.py test guard: under a test runner nothing reaches Telegram."""
    import notify

    def g(text):
        if notify._in_test():
            notify._CAPTURED.append(text)
            return "ok", None, "captured"
        return post(text)
    return g


def run(dry_run=False, state_dir=None, discover_fn=None, stop=None):
    import fcntl
    import pager
    state_dir = state_dir or STATE_DIR
    os.makedirs(state_dir, exist_ok=True)
    lockf = open(os.path.join(state_dir, "router.lock"), "w")
    try:
        fcntl.flock(lockf, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("alert_router: another router holds %s; exiting" % os.path.join(state_dir, "router.lock"),
              file=sys.stderr)
        return 3
    token = os.environ.get(config.ENV_TELEGRAM_TOKEN, "")
    chat = os.environ.get(config.ENV_TELEGRAM_CHAT, "")
    if dry_run:
        def post(text):
            print("----- [alert_router dry-run] -----\n%s\n" % text, flush=True)
            return "ok", None, "dry-run"
    elif not (token and chat):
        print("alert_router: %s / %s not set; refusing to take alerts I cannot send (use --dry-run to watch)"
              % (config.ENV_TELEGRAM_TOKEN, config.ENV_TELEGRAM_CHAT), file=sys.stderr)
        return 2
    else:
        post = _guarded(telegram_post(token, chat))

    def log(m):
        print("alert_router: %s" % scrub(m, token), file=sys.stderr, flush=True)

    r = Router(post, state_dir=state_dir, log=log)
    n = r.replay()
    if n:
        log("replayed %d acked-but-unsent alert(s) from the spool" % n)
    if not dry_run:                                             # v0.4.0: triage after the replay, live alerts only
        import alert_triage
        r.triage = alert_triage.Triage(
            post_status=lambda kind, text, boxes=(), cause="": post_status(kind, text, boxes, cause, state_dir),
            state_dir=state_dir, open_n=r.open_n, log=log)
        try:                                                    # v0.5.0: read-only follow-ups to critical alerts
            import alert_investigate
            r.investigator = alert_investigate.Investigator(log=log)
        except Exception as e:                                  # noqa: BLE001 - no investigator never stops a page
            log("no investigator (%s); critical pages go out without a follow-up" % type(e).__name__)
    pg = pager.Pager(out=open(os.devnull, "w"), on_alert=r.ingest_alert, on_alerted=r.ingest_alerted,
                     ack=not dry_run, healthy_fn=r.healthy)
    stop = stop or threading.Event()

    def _stop(_s, _f):
        stop.set()
        pg.stop.set()
    try:
        signal.signal(signal.SIGTERM, _stop)
        signal.signal(signal.SIGINT, _stop)
    except ValueError:
        pass                                                    # not the main thread (a test)
    follower = threading.Thread(target=pg.follow, kwargs={"discover_fn": discover_fn}, name="router-pager",
                                daemon=True)
    follower.start()
    last_health = 0.0
    while not stop.is_set():
        r.poll_outbox()
        r.tick()
        if time.time() - last_health >= 5.0:
            r.write_health(followed=list(pg.streams), acked=dict(pg.ack_ok), first_acked=dict(pg.ack_first))
            last_health = time.time()
        stop.wait(0.25)
    pg.stop.set()
    follower.join(timeout=10)
    end = time.time() + 5
    while r.pending() and time.time() < end:
        r.tick()
        time.sleep(0.25)
    r.write_health()
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Control's alert router (PAGE.2).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    rp = sub.add_parser("run")
    rp.add_argument("--dry-run", action="store_true", help="print instead of sending; never acks a box")
    pp = sub.add_parser("post")
    pp.add_argument("--kind", default="info", choices=STATUS_KINDS)
    pp.add_argument("--boxes", default="")
    pp.add_argument("--cause", default="")
    pp.add_argument("text")
    sub.add_parser("status")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        return run(dry_run=a.dry_run)
    if a.cmd == "post":
        boxes = [b for b in a.boxes.split(",") if b]
        print(post_status(a.kind, a.text, boxes=boxes, cause=a.cause))
        if not router_alive():
            print("alert_router: no healthy router in the last 30 s - the line waits in the outbox (15 min)",
                  file=sys.stderr)
        return 0
    try:
        with open(os.path.join(STATE_DIR, "health.json"), encoding="utf-8") as fh:
            print(fh.read())
    except FileNotFoundError:
        print("no health.json: the router has not run")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
