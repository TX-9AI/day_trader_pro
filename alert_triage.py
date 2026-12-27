#!/usr/bin/env python3
"""
day_trader_pro/alert_triage.py — v1.5
v1.5  2026-12-27  dtp r629 / ROUTE.4 — THE ORDER GUARD'S THREE OTHER RED PAGES CLASSIFY CRITICAL (REC-20261129-8 control
      half, APPROVED-to-build 2026-11-29, cash protection). CRIT_RE also names, copied from OTV5 e8296fd
      execution/order_guard.py (each page starts "\U0001F534 ORDER GUARD"):
        "ORDER GUARD .. FILLED after an error"                  _resolve_one: a suspect order the broker FILLED,
                                                                 not in the DB (no new entry on the instrument)
        "ORDER GUARD .. leftover working order(s) .. FILLED before the cancel"   the boot sweep: a leftover order that
                                                                 filled first, a position the DB did not record
        "ORDER GUARD .. restart could not clear its working orders"   the boot sweep BLOCKED: no entries until clean
      so they are CRITICAL: feed "now", claude_must_look, P0 in the router (alert_router v0.5.7 carries the same three).
      The guard's amber "restart found N leftover working order(s) and cancelled them" (it says "part-filled", never
      "FILLED before the cancel") and its green "working-order sweep now clean" stay OTHER. Nothing else moves. Gate NEW
      tests/check_guard_pages.py G1-G5.
v1.4  2026-12-04  dtp r598 / BLIND.2 — A BLIND LIVE BOX IS CRITICAL AFTER 120 s, A FEED RESTART IS PROVEN BY FRESH BARS,
      AND A DEAD dxLink NODE IS LEFT AT ONCE (INCIDENT BLIND_20261203; REC-20261203-9 control half, -10, -11). At 09:37 ET
      12-03 node 129.153.134.53 died under NFLX (LIVE) and SPX; their one BOT IS BLIND page (blind 45s, no position)
      was info; RESTART_FEED ran once at 09:41 and wrote "done" because `systemctl is-active` passed; the probe's
      "DXLINK NODE 129.153.134.53 DOWN" (09:39) was an info line; both boxes stayed blind until 15:45.
      (1) NEW type BLIND_LIVE: a BLD with no open position from a LIVE box (paper_box() false), not a drill, blind_for_s
          > BLIND_LIVE_CRIT_S (120 s, the box's OTV5 r176 alert_route.BLIND_LIVE_CRIT_S) and stamped in RTH -> class
          critical, feed now, notify; action RESTART_FEED as a BLIND (the box sends these pages itself from OTV5 r176:
          the > 120 s page and a re-raise every 15 min). Control does not wait for the box: Triage keeps each box's
          open blind episode (first BLIND .. SIGHT / BOT_UP) and tick() (its own thread, TICK_S) raises a LIVE box's
          episode CRITICAL once it is blind > 120 s + BLIND_LIVE_SLACK_S (30 s: the box's own page first) in RTH, with
          no position or with one - inbox notify, one critical line "Control: <SYM> [LIVE] blind N s .. critical".
      (2) RESTART_FEED IS VERIFIED: after the restart, the box's newest 1m bar (feed_store.db candles ?mode=ro, any
          symbol: the one socket carries them all) is read every VERIFY_POLL_S until it is within FRESH_BAR_S (180 s,
          the box's BARS_STALE limit) of the box's clock, for at most VERIFY_S (120 s); a SIGHT from the box counts.
          Fresh -> "done - fresh 1m bar N s old". Still blind -> the node is REASSIGNED (tools/dxlink_assign.py
          reassign(): this box to the least-loaded probe-UP node other than its own), the feed restarted AGAIN and
          verified again: fresh -> "recovered" (a recovered line); still blind -> a CRITICAL "still blind after
          recovery" line carrying the investigation (feed_facts(): the box's candle-feed journal of the last 6 min,
          read-only, reduced on control to the nodes dialled and how each failed - nothing else is forwarded). The
          whole sequence is ONE action against the box's cooldown / daily limit; flatness is proven first, as before.
      (3) on_node_down(ip): the router hands over the probe's "DXLINK NODE <ip> DOWN" line; in RTH (and with no kill
          file) every box on that node (last connected or assigned today) is reassigned AT ONCE on its own thread
          (dxlink_assign.reassign(avoid=[ip])), once per node per NODE_DOWN_GAP_S; the boxes move on their next dial.
      Gate tests/check_alert_triage.py v1.4 T1 T4 T8 T22-T27 (T25 replays 12-03's NFLX / SPX inbox).
v1.3  2026-12-03  dtp r597 / ROUTE.4 — THE STOP ESCALATION PAGE IS A TRANSIENT TOO. The operator, 2026-12-03 (REC-
      20261203-2): "I'm still getting unusual alerts when the bot is walking the order ladder. It freaks out when we
      don't get a fill on the first or second rung. That's expected behavior". OTV5 exit_engine's LIVE.6 stop pages
      ("LIVE stop <ref> (<reason>): stop escalation: N unfilled passes - at the bid X (LIVE.6)", ".. no fresh bid -
      MARKET", "N passes unfilled - crossing with a MARKET order") were OTHER and reached the group feed (12-02 NFLX
      da5b1fc0). NEW STOP_ESC_RE (word for word): classify -> TRANSIENT (class transient, feed hold), so the router
      folds it into the trade's close line or, unresolved, escalates it as before; stop_escalation(text) -> "the bid"
      / "the ask" / "market" / None names where it went; REF_RE also reads "LIVE stop <ref>". Nothing else moves.
v1.2  2026-12-01  dtp r592 / ROUTE.3 — EVERY ALERT HAS A CLASS: CRITICAL, TRANSIENT, ROUTINE OR INFO. The operator,
      2026-12-01, after CVX 9bc79f50's "LIVE close NOT FILLED .. position stays OPEN; re-pricing and retrying" reached
      Telegram AFTER the "CVX CLOSED" it was resolved by (3 s later): "I want them triaged, bundled & or
      investigated"; "the routine ones should come from you & the emergency ones should come to us both at the same".
      NEW event type TRANSIENT (TRANSIENT_RE, OTV5 65e09a1's exit_engine retry pages word for word: LIVE close NOT
      FILLED by deadline / UNFILLED at deadline / REJECTED .. retry loop engaged / REFUSED .. re-prices and retries /
      NO MARK .. retrying each tick / the kept close order could not be read / reply lost .. UNREADABLE; position_
      manager's "Exit NOT confirmed"): feed "hold" - the router holds it TRANSIENT_HOLD_S for the close of the same
      trade and folds the two into one message, else escalates it to critical. alert_class() maps every event type to
      its class (critical / transient / routine / info). CRIT_RE also carries OTV5 r171 (58b0142) alert_route v5.2's
      three box-side additions word for word: "no longer holds .. NO new close" (exit_engine's lost-gone page, "Check
      the broker"), "STILL NOT FILLED after" (exit_engine v5.31's 90 s net for a close still open) and "control not
      acking" (the box's control-down notice); the box sends these direct, control dedups and follows up. Its
      recovery line "control acking again" (CTL_UP_RE) is info: the router folds the fleet's into one line.
      trade_ref() reads the 8-character trade id from the record or
      from the page's words (the retry pages carry no ref field). Nothing else moves; a CRITICAL page is CRITICAL
      first (a retry page that also names a halt stays critical). Gate tests/check_alert_triage.py v1.2 T18-T19.
v1.1  2026-11-29  dtp r589 / ROUTE.2 — THE CASH-CRITICAL PAGES OF OTV5 X1 AND THE ORDER GUARD ARE CRITICAL, AND AN
      ADOPTION ON A LIVE BOX IS CRITICAL. Before QQQ's first cash session (Mon 2026-11-30) four box pages that mean money
      at the broker with no plan reached control as ordinary alerts: the three below come as code MSG (OTHER, grouped,
      P1) and an adoption as code ADP (TRADE, P2). CRIT_RE now also names, copied from OTV5 2810f7a (r165):
        "BOOKING FAILED AFTER A LIVE FILL"      main.py _x1_booking_failed (a confirmed live fill whose booking raised)
        "ORDER GUARD [..] .. still unresolved after"   execution/order_guard.py _give_up_check (a suspect order the
                                                guard gave up on; the page says "still unresolved", the log
                                                "UNRESOLVED"); the guard's other ORDER GUARD pages are unchanged
        "UNRECORDED POSITION at the broker"     main.py _intraday_adopt's deferral page
      so they classify CRITICAL: feed "now", claude_must_look. An ADP record is CRITICAL unless the record itself says
      the box is paper (`mode` PAPER, else `paper` true); a record with neither (every OTV5 r165 ADP: no meta) is
      CRITICAL. Nothing else moves. The router (v0.4.1) honours feed "now". Gate tests/check_alert_triage.py v1.1 T15-T17.
v1.0  2026-11-08  dtp r540 / ROUTE.1 — CONTROL TRIAGES EACH ALERT AS IT ARRIVES, BY EVENT TYPE. NOTHING POLLS A BOX.
      The operator, 2026-11-08, on the per-minute triage timer (deleted in dtp r539): "It should be reactionary, by
      event type—not run every minute looking for problems. The telegram alerts should be flowing to control—that's
      your 'notification' when something happens. You get the message instead of the operator & you decide how to
      triage that whilst queuing the feed the operator sees."
      The boxes already hand every alert to control (OTV5 notifications/alert_route, PAGE.2): the pager streams each
      `[alert]` line and alert_router.ingest_alert() owns it. The router now calls Triage.on_event() for every alert
      it takes (live, not replayed), which:
        1. CLASSIFIES it (classify(): one EVENT TYPE per alert, the table POLICY below);
        2. WRITES it to the inbox, data/alert_router/inbox/<ET day>.jsonl (one JSON line per event and per action
           result; `notify: true` on the lines Claude must look at). The Claude session follows it with Monitor
           (`tail -F` + grep '"notify": true'); the nightly review reads the whole day;
        3. ACTS, when the type has an action, on a worker thread (the router's loop never waits): only the actions on
           the list the operator approved 2026-11-02, only on a box PROVEN FLAT by a fresh read-only trades.db read
           (unknown is never flat), at most one action per box per ACTION_COOLDOWN_S, MAX_ACTIONS_PER_BOX_DAY a day,
           and none while the kill-switch file exists. Before acting it posts "working" (the line joins the
           operator's BLIND message), after it "recovered" or a failure line (critical, and `notify` in the inbox).
        4. SAYS WHAT THE OPERATOR SEES (feed()): "now" (critical words, a box with positions, a failed action), "hold"
           (v1.2: a retried live close, held for its resolution),
           "group" (the router's normal grouped queue), "digest" (UP / DN inside the scheduled 09:15 wake and the
           close: one message for the whole wave, DIGEST_HOLD_S). Nothing is suppressed: a box's BOT IS BLIND and
           every money-at-risk alert still goes out at once (the box sends those direct itself; the router dedups).
      Approved actions built here (operator 2026-11-02; "Open positions come first in every triage"):
        RESTART_FEED   a flat box BLIND still blind after BLIND_GRACE_S, while at most FLEET_BLIND_MAX boxes are
                       blind (more is a feed-side outage a restart cannot cure: reported, not acted on):
                       `sudo systemctl restart candle-feed` on that box. A box refused by the dxlink session limit is
                       NOT restarted (it switches node itself, FEED.13; a redial adds to the load) - inbox notify.
        START_BOT      a flat box's optionsbot DOWN in RTH, outside the wake / close / halt windows and not a
                       requested stop, with no UP within DOWN_GRACE_S: `sudo systemctl start optionsbot`.
        PURGE          a DISK alert outside RTH on a flat box: the box's own warehouse/retention_purge.py (retention
                       rules already in code; never trade data). In RTH the purge would stop the feed, so a disk alert
                       in RTH is the operator's (forwarded now, inbox notify).
      Not built (stays report-and-ask): standing a flat box down to free a dxlink slot for a box holding a position
      (the 11-02 connection-triage ruling) - it stops an instance during RTH and gets its own change.
"""
import collections
import json
import os
import queue
import re
import threading
import time
from datetime import datetime

import config

__version__ = "1.5"

STATE_DIR = os.path.join(config.DATA_DIR, "alert_router")
KILL_FILE = "TRIAGE_OFF"                # in STATE_DIR: present -> classify and write the inbox, act on nothing
BLIND_GRACE_S = 90.0                    # a box may heal itself (FEED.13 switches node fast); act only after this
DOWN_GRACE_S = 60.0
ACTION_COOLDOWN_S = 600.0
MAX_ACTIONS_PER_BOX_DAY = 3
DIGEST_HOLD_S = 240.0                   # the 09:15 wake brings 14 boxes up over ~3 min: one message for the wave
SSH_BUDGET_S = 40
FLEET_BLIND_MAX = 3                     # more boxes blind at once = an outage at the feed, not a stuck box
BLIND_LIVE_CRIT_S = 120.0               # v1.4: a LIVE box blind longer than this in RTH is critical (OTV5 r176 parity)
BLIND_LIVE_SLACK_S = 30.0               # v1.4: control's own escalation waits this past it for the box's own page
TICK_S = 5.0                            # v1.4: the episode clock
VERIFY_S = 120.0                        # v1.4: a restarted feed must show a fresh 1m bar within this
VERIFY_POLL_S = 15.0
FRESH_BAR_S = 180.0                     # v1.4: "fresh" = the newest 1m bar this close to the box's clock (BARS_STALE)
NODE_DOWN_GAP_S = 300.0                 # v1.4: one reassign per DOWN node per this

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:                                                          # noqa: BLE001
    ET = None

CRIT_CODES = {"HCF", "EXR", "SLC", "RCU"}
CRIT_RE = re.compile(r"EMERGENCY|CATASTROPHIC|HALT|KILL[ _-]?SWITCH|RECONCILE MISMATCH|could not be cancelled|"
                     r"LONE SHORT|GO TO TASTYTRADE NOW|"
                     # v1.1 (ROUTE.2): OTV5 r165's cash-critical pages, word for word (main.py, execution/order_guard.py)
                     r"BOOKING FAILED AFTER A LIVE FILL|ORDER GUARD\b[^\n]*\bstill unresolved after|"
                     r"UNRECORDED POSITION at the broker|"
                     # v1.2 (ROUTE.3): OTV5 r171 58b0142 alert_route v5.2's own three, word for word (the lost-gone
                     # close "Check the broker", exit_engine's 90 s net, the box's control-down notice)
                     r"no longer holds\b[^\n]*\bNO new close|STILL NOT FILLED after|control not acking|"
                     # v1.5 (ROUTE.4): the order guard's other three red pages, word for word (OTV5 e8296fd
                     # execution/order_guard.py: _resolve_one's fill after an error, sweep_working's filled leftover
                     # and _boot_result's blocked restart)
                     r"ORDER GUARD\b[^\n]*\bFILLED after an error|"
                     r"ORDER GUARD\b[^\n]*\bleftover working order\(s\)[^\n]*\bFILLED before the cancel|"
                     r"ORDER GUARD\b[^\n]*\brestart could not clear its working orders", re.IGNORECASE)
# v1.2: the box's control-down notice and its recovery line (OTV5 r171 alert_route control_watch_tick)
CTL_DOWN_RE = re.compile(r"control not acking", re.IGNORECASE)
CTL_UP_RE = re.compile(r"control acking again", re.IGNORECASE)
# v1.2 (ROUTE.3): a live close the box is still working on - it says it retries. OTV5 65e09a1 execution/exit_engine.py
# _alert_live_exit_once pages (each prefixed by the box with a siren) and position_manager's Exit NOT confirmed.
TRANSIENT_RE = re.compile(r"LIVE close NOT FILLED by deadline|LIVE close UNFILLED at deadline|"
                          r"LIVE close REJECTED\b[^\n]*retry loop engaged|"
                          r"LIVE close REFUSED\b[^\n]*re-prices and retries|"
                          r"LIVE close [0-9a-f]{6,8}: (?:NO MARK\b[^\n]*retrying each tick|the kept close order\b"
                          r"[^\n]*could not be read|reply lost and the broker's book is UNREADABLE|reply lost, no order "
                          r"in the book, and the positions are UNREADABLE)|Exit NOT confirmed for [0-9a-f]{6,8}")
# v1.3 (ROUTE.4): OTV5 exit_engine's LIVE.6 stop escalation pages, word for word (the floor-policy stop walking to the
# touch, then MARKET). Expected ladder behaviour: held and folded into the close like a retry, escalated if unresolved.
STOP_ESC_RE = re.compile(r"LIVE stop [0-9a-f]{6,8} \([^\n]*\): (?:stop escalation: \d+ unfilled passes|"
                         r"\d+ passes unfilled - crossing with a MARKET order)")
REF_RE = re.compile(r"(?:LIVE close(?: NOT FILLED by deadline| UNFILLED at deadline| REJECTED| REFUSED|"
                    r" STILL NOT FILLED after \d+ s)?|Exit NOT confirmed for|LIVE stop)\s+([0-9a-f]{8})\b")
DISK_RE = re.compile(r"\bDISK\b", re.IGNORECASE)
REFUSED_RE = re.compile(r"SESSION_LIMIT|sessions has exceeded", re.IGNORECASE)
NODE_DOWN_RE = re.compile(r"\bDXLINK NODE (\d{1,3}(?:\.\d{1,3}){3}) DOWN\b")   # v1.4: tools/dxlink_probe.update()
REQUESTED_STOP_RE = re.compile(r"shutdown|requested|SIGTERM|midnight|halt|self[_ -]?close|eod|instance stop|update|"
                               r"restart", re.IGNORECASE)

# EVENT TYPE -> (action, operator feed, claude must look)
POLICY = collections.OrderedDict([
    ("CRITICAL",     (None,           "now",    True)),    # HCF EXR SLC RCU, emergency/halt/kill/broker words, ADP live
    ("BLIND_OPEN",   (None,           "now",    True)),    # BLIND with positions: never touched
    ("BLIND_LIVE",   ("RESTART_FEED", "now",    True)),    # v1.4: a LIVE box blind > 120 s in RTH, no position
    ("BLIND",        ("RESTART_FEED", "group",  False)),   # flat box blind
    ("REFUSED",      (None,           "group",  True)),    # the box switches node itself (FEED.13); a redial adds load
    ("SIGHT",        (None,           "group",  False)),   # sight restored: closes the episode
    ("DISK",         ("PURGE",        "now",    True)),    # PURGE only outside RTH on a flat box
    ("BOT_DOWN",     ("START_BOT",    "group",  False)),   # START_BOT only unexpected, in RTH, flat
    ("BOT_UP",       (None,           "group",  False)),
    ("TRANSIENT",    (None,           "hold",   False)),   # v1.2: a live close being retried (held, folded/escalated)
    ("TRADE",        (None,           "group",  False)),   # ENT EXT RCV PHN, ADP on a paper box
    ("SUMMARY",      (None,           "group",  False)),   # SUM ORF
    ("OTHER",        (None,           "group",  False)),   # MSG and anything new
])


def et(ts=None):
    t = time.time() if ts is None else ts
    return datetime.fromtimestamp(t, ET) if ET else datetime.fromtimestamp(t)


def _hm(ts):
    d = et(ts)
    return d.hour * 60 + d.minute


def in_rth(ts):
    hm = _hm(ts)
    return 9 * 60 + 30 <= hm < 16 * 60


def scheduled_window(ts):
    """The fleet's own ups and downs: the 09:15 wake, the close and the midnight halt."""
    hm = _hm(ts)
    return 9 * 60 + 10 <= hm < 9 * 60 + 35 or 15 * 60 + 55 <= hm < 17 * 60 or hm < 30 or hm >= 23 * 60 + 50


def paper_box(rec):
    """v1.1: True only when the record itself says its box is paper (`mode` PAPER, else `paper` true). No field, or a
    value that is neither, is not paper: an adoption is read as live until the box says otherwise."""
    mode = rec.get("mode")
    if isinstance(mode, str) and mode.strip():
        return mode.strip().upper() == "PAPER"
    return rec.get("paper") is True


def blind_live(rec):
    """v1.4: a BLD from a LIVE box (paper_box false), not a drill, blind_for_s > BLIND_LIVE_CRIT_S, stamped in RTH."""
    try:
        if paper_box(rec) or rec.get("drill") is True:
            return False
        if float(rec.get("blind_for_s") or 0.0) <= BLIND_LIVE_CRIT_S:
            return False
        return in_rth(float(rec.get("ts")))
    except (TypeError, ValueError):
        return False


def classify(rec):
    code = str(rec.get("code") or "MSG").upper()
    text = str(rec.get("text") or "")
    if code in CRIT_CODES or CRIT_RE.search(text):
        return "CRITICAL"
    if code == "ADP" and not paper_box(rec):                    # v1.1: an adoption on a live (or unsaid) box
        return "CRITICAL"
    if TRANSIENT_RE.search(text) or STOP_ESC_RE.search(text):  # v1.2; v1.3 the stop escalation
        return "TRANSIENT"
    if code == "DSK" or DISK_RE.search(text):
        return "DISK"
    if code == "BLD":
        if isinstance(rec.get("open"), int) and rec["open"] > 0:
            return "BLIND_OPEN"
        if REFUSED_RE.search(str(rec.get("cause", "")) + " " + text):
            return "REFUSED"
        return "BLIND_LIVE" if blind_live(rec) else "BLIND"              # v1.4
    if code == "SEE":
        return "SIGHT"
    if code == "DN":
        return "BOT_DOWN"
    if code == "UP":
        return "BOT_UP"
    if code in ("ENT", "EXT", "RCV", "ADP", "PHN"):
        return "TRADE"
    if code in ("SUM", "ORF"):
        return "SUMMARY"
    return "OTHER"


# v1.2 (ROUTE.3): the operator's four classes. critical: page now (the box pages it itself too) and investigate;
# transient: hold for its resolution; routine: bundle; info: the router's usual grouping.
CLASS_OF = {"CRITICAL": "critical", "BLIND_OPEN": "critical", "BLIND_LIVE": "critical", "TRANSIENT": "transient",
            "TRADE": "routine",
            "BLIND": "info", "REFUSED": "info", "SIGHT": "info", "DISK": "info", "BOT_DOWN": "info", "BOT_UP": "info",
            "SUMMARY": "info", "OTHER": "info"}


def alert_class(rec):
    """-> critical | transient | routine | info (v1.2). A pure function of the record: the router uses it even with
    no triage (a replay, a triage that raised)."""
    return CLASS_OF.get(classify(rec), "info")


def stop_escalation(text):
    """v1.3: where a LIVE.6 stop escalation page says the stop went: "the bid" / "the ask" / "market"; None if the
    words are not a stop escalation page."""
    t = str(text or "")
    if not STOP_ESC_RE.search(t):
        return None
    if "MARKET" in t:
        return "market"
    m = re.search(r"- at the (bid|ask)\b", t)
    return ("the " + m.group(1)) if m else "the touch"


def trade_ref(rec):
    """The record's 8-character trade id: its ref field, else the id a retry page names in its words. '' if none."""
    ref = str(rec.get("ref") or "").strip()[:8]
    if ref:
        return ref
    m = REF_RE.search(str(rec.get("text") or ""))
    return m.group(1) if m else ""


FLAT_CMD = ("python3 -c \"import sqlite3,os;c=sqlite3.connect('file:'+os.path.expanduser('~/options-trader/trades.db')"
            "+'?mode=ro',uri=True);print('OPEN',c.execute(\\\"select count(*) from trades where status='open'\\\")"
            ".fetchone()[0])\"")
ACTION_CMD = {
    "RESTART_FEED": "sudo systemctl restart candle-feed && sleep 20 && systemctl is-active candle-feed",
    "START_BOT": "sudo systemctl start optionsbot && sleep 10 && systemctl is-active optionsbot",
    "PURGE": "cd ~/options-trader && timeout 900 python3 warehouse/retention_purge.py; echo rc=$?",
}
# v1.4: the box's newest 1m bar and its own clock, read-only (the feed store OTV5 data/candle_feed.py writes)
BARS_CMD = ("python3 -c \"import sqlite3,os,time;c=sqlite3.connect('file:'+os.path.expanduser('~/options-trader/data/"
            "feed_store.db')+'?mode=ro',uri=True,timeout=5);r=c.execute(\\\"select max(ts_epoch_ms) from candles where "
            "interval='1m'\\\").fetchone()[0];print('BARS',r if r is not None else -1,round(time.time(),3))\"")
# v1.4: the feed's dial lines of the last 6 min (read-only); reduced on control by feed_facts() - nothing else is used
FEED_CMD = ("journalctl -u candle-feed --since -6min --no-pager -q -o cat | grep -E 'FEED\\.1[356] dxlink node "
            "[0-9.]+ for|feed stream error on dxlink node|UPGRADE_REFUSED|CERT_MISMATCH|NODE_UNREACHABLE|connected on "
            "dxlink node' | tail -40 | cut -c1-300")


def bars_age(out):
    """-> seconds between the box's clock and its newest 1m bar (BARS_CMD's line), or None when unreadable / none."""
    m = re.search(r"BARS (-?\d+(?:\.\d+)?) (\d+(?:\.\d+)?)", out or "")
    if not m or float(m.group(1)) < 0:
        return None
    return float(m.group(2)) - float(m.group(1)) / 1000.0


def feed_facts(out):
    """v1.4: the feed journal lines (FEED_CMD) reduced to plain facts: each node dialled, how often, and how it failed;
    whether any connected. Only IPv4 addresses and fixed words leave this function."""
    tried, how, conn = collections.OrderedDict(), {}, []
    for ln in (out or "").splitlines():
        m = re.search(r"dxlink node (\d{1,3}(?:\.\d{1,3}){3}) for .*\((.*)\)\s*$", ln)
        if m:
            tried[m.group(1)] = tried.get(m.group(1), 0) + 1
            continue
        m = re.search(r"(?:on dxlink node|dxlink node) (\d{1,3}(?:\.\d{1,3}){3})", ln)
        ip = m.group(1) if m else None
        if not ip:
            continue
        if "connected on dxlink node" in ln:
            conn.append(ip)
        elif "CERTIFICATE_VERIFY_FAILED" in ln or "CERT_MISMATCH" in ln:
            how[ip] = "TLS certificate not the host's"
        elif "HTTP 502" in ln or "upgrade HTTP" in ln or "UPGRADE_REFUSED" in ln:
            c = re.search(r"HTTP (\d{3})", ln)
            how[ip] = "upgrade HTTP %s" % (c.group(1) if c else "error")
        elif "NODE_UNREACHABLE" in ln or "ConnectTimeout" in ln or "ConnectError" in ln:
            how[ip] = "no answer"
        elif "SESSION_LIMIT" in ln or "sessions has exceeded" in ln:
            how[ip] = "session limit"
        else:
            how.setdefault(ip, "dropped")
    if not tried and not how and not conn:
        return "no dial lines in the feed journal (last 6 min)"
    parts = ["%s x%d (%s)" % (ip, n, how.get(ip, "?")) for ip, n in tried.items()]
    parts += ["%s (%s)" % (ip, w) for ip, w in how.items() if ip not in tried]
    return "dials in the last 6 min: %s; %s" % ("; ".join(parts) or "-",
                                                "connected on %s" % conn[-1] if conn else "no connection")


class Triage:
    """One per router. on_event() is called under the router's lock and only queues; a worker thread acts."""

    def __init__(self, post_status=None, ip_of=None, ssh=None, state_dir=None, clock=time.time, sleep=time.sleep,
                 open_n=None, log=None, start=True, reassign=None, spawn=None):
        self.state_dir = state_dir or STATE_DIR
        self.clock, self.sleep = clock, sleep
        self.log = log or (lambda m: None)
        self._post = post_status
        self._ip_of = ip_of
        self._ssh = ssh
        self._ssh_injected = ssh is not None   # v1.4: a gate's ssh - the real fleet is never reassigned then
        self.open_n = open_n or (lambda box: 0)
        self.last_action = {}                  # box -> ts
        self.count = collections.Counter()    # (day, box) -> actions
        self.seen = {}                         # (box, type) -> ts of the newest event (SEE / UP clear a pending act)
        self.blind = set()                     # boxes blind now (BLIND / BLIND_OPEN / REFUSED until SIGHT)
        self.q = queue.Queue()
        self.lock = threading.Lock()
        self.worker = None
        self.episodes = {}                     # v1.4: box -> {"since", "live", "crit", "open"} (open blind episode)
        self.node_down = {}                    # v1.4: ip -> ts of the last reassign it caused
        self._reassign_fn = reassign           # v1.4: (syms, avoid, why) -> {sym: {"from", "to", "ok"}}
        self._spawn = spawn                    # v1.4: fn(callable) - None: a daemon thread
        self.assign_lock = threading.Lock()
        if start:
            self.worker = threading.Thread(target=self._loop, name="alert-triage", daemon=True)
            self.worker.start()
            threading.Thread(target=self._tick_loop, name="alert-triage-tick", daemon=True).start()

    # ── the inbox ────────────────────────────────────────────────────────────────────────────────────────────────
    def inbox_path(self, ts=None):
        return os.path.join(self.state_dir, "inbox", et(ts).strftime("%Y-%m-%d") + ".jsonl")

    def write(self, row):
        try:
            p = self.inbox_path(row.get("ts"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        except Exception as e:                                         # noqa: BLE001
            self.log("inbox not written (%s)" % type(e).__name__)

    # ── feed and classification ─────────────────────────────────────────────────────────────────────────────────
    def feed(self, rec, now=None):
        """What the operator sees for this alert: now | group | digest."""
        now = self.clock() if now is None else now
        typ = classify(rec)
        mode = POLICY[typ][1]
        if typ in ("BOT_UP", "BOT_DOWN") and scheduled_window(now):
            return "digest"
        return mode

    def on_event(self, box, rec):
        now = self.clock()
        typ = classify(rec)
        action, feed, must = POLICY[typ]
        if typ in ("BOT_UP", "BOT_DOWN") and scheduled_window(now):
            feed = "digest"
        with self.lock:
            self.seen[(box, typ)] = now
            if typ in ("BLIND", "BLIND_OPEN", "BLIND_LIVE", "REFUSED"):
                self.blind.add(box)
                self._episode_open(box, typ, rec, now)
            elif typ in ("SIGHT", "BOT_UP"):
                self.blind.discard(box)
                self.episodes.pop(box, None)
        planned = self._plan(box, typ, rec, now) if action else None
        self.write({"ts": round(now, 3), "kind": "event", "box": box, "type": typ, "code": rec.get("code"),
                    "id": rec.get("id"), "via": rec.get("via"), "open": rec.get("open"), "feed": feed,
                    "action": planned or None, "notify": bool(must), "cls": CLASS_OF.get(typ, "info"),
                    "ref": trade_ref(rec) or None,
                    "text": str(rec.get("text", ""))[:300]})
        if planned:
            self.q.put((box, typ, planned, now, rec))
        return typ, feed, planned

    # ── v1.4: blind episodes, the LIVE escalation, node down ─────────────────────────────────────────────────────
    def _episode_open(self, box, typ, rec, now):
        """Under self.lock. The episode starts at the box's blind start (now - blind_for_s of its first page)."""
        try:
            bf = float(rec.get("blind_for_s") or 0.0)
        except (TypeError, ValueError):
            bf = 0.0
        ep = self.episodes.get(box)
        if ep is None or et(ep["since"]).date() != et(now).date():
            ep = self.episodes[box] = {"since": now - max(bf, 0.0), "live": not paper_box(rec), "crit": False,
                                       "open": rec.get("open")}
        if typ in ("BLIND_LIVE", "BLIND_OPEN"):
            ep["crit"] = True                  # the box said it (critical, direct): control does not say it again

    def tick(self, now=None):
        """v1.4 — raise each LIVE box's open blind episode critical once it is blind > BLIND_LIVE_CRIT_S +
        BLIND_LIVE_SLACK_S in RTH (unless the box already sent its own critical page). -> boxes raised. Never raises."""
        raised = []
        try:
            now = self.clock() if now is None else now
            if not in_rth(now):
                return raised
            with self.lock:
                for box, ep in list(self.episodes.items()):
                    if et(ep["since"]).date() != et(now).date():
                        self.episodes.pop(box, None)
                        continue
                    if ep["live"] and not ep["crit"] and now - ep["since"] > BLIND_LIVE_CRIT_S + BLIND_LIVE_SLACK_S:
                        ep["crit"] = True
                        raised.append((box, now - ep["since"], ep.get("open")))
            for box, blind_for, n_open in raised:
                self.write({"ts": round(now, 3), "kind": "escalation", "box": box, "type": "BLIND_LIVE",
                            "cls": "critical", "feed": "now", "notify": True, "open": n_open,
                            "text": "LIVE box blind %.0f s in RTH" % blind_for})
                self._status("critical", "%s [LIVE] blind %.0f s in RTH%s - a live box that cannot see is critical; "
                             "control is recovering its feed" % (box, blind_for, "" if n_open else ", no position"),
                             [box], {"cause": "BARS_STALE"})
        except Exception as e:                                         # noqa: BLE001
            self.log("triage tick failed (%s)" % type(e).__name__)
        return [b for b, _bf, _o in raised]

    def _tick_loop(self):
        while True:
            self.sleep(TICK_S)
            self.tick()

    def on_node_down(self, ip, now=None, text=""):
        """v1.4 — the probe says `ip` went DOWN. In RTH, with no kill file, every box on it is reassigned at once (own
        thread), once per node per NODE_DOWN_GAP_S. -> "reassigning" | "outside RTH" | "off" | "recent". Never raises."""
        try:
            now = self.clock() if now is None else now
            why = None
            if os.path.exists(os.path.join(self.state_dir, KILL_FILE)):
                why = "off"
            elif not in_rth(now):
                why = "outside RTH"
            else:
                with self.lock:
                    if now - self.node_down.get(ip, -1e18) < NODE_DOWN_GAP_S:
                        why = "recent"
                    else:
                        self.node_down[ip] = now
            self.write({"ts": round(now, 3), "kind": "node_down", "node": ip, "notify": why is None,
                        "result": "reassigning every box on it" if why is None else "not acted on (%s)" % why,
                        "text": str(text)[:200]})
            if why is not None:
                return why

            def _go():
                res = self._reassign([], [ip], "dxLink node %s DOWN (control's probe)" % ip)
                moved = {s: r for s, r in res.items() if r.get("to")}
                self.write({"ts": round(self.clock(), 3), "kind": "action", "action": "REASSIGN", "node": ip,
                            "result": "moved %s" % (", ".join("%s %s -> %s%s" % (s, r.get("from"), r.get("to"),
                                                                                  "" if r.get("ok") else " (write failed)")
                                                              for s, r in sorted(moved.items())) or "no box was on it"),
                            "notify": bool(moved)})
                if moved:
                    self._status("working", "dxLink node %s is DOWN - moved %s to another node" % (
                        ip, ", ".join("%s -> %s" % (s, r.get("to")) for s, r in sorted(moved.items()))),
                        sorted(moved), {"cause": ""})
            (self._spawn or self._spawn_thread)(_go)
            return "reassigning"
        except Exception as e:                                         # noqa: BLE001
            self.log("node-down handling failed (%s)" % type(e).__name__)
            return "failed"

    @staticmethod
    def _spawn_thread(fn):
        threading.Thread(target=fn, name="alert-triage-reassign", daemon=True).start()

    def _reassign(self, syms, avoid, why):
        """-> {sym: {"from", "to", "ok"}}; serialised; never raises."""
        try:
            with self.assign_lock:
                if self._reassign_fn is not None:
                    return self._reassign_fn(syms, avoid, why) or {}
                if self._ssh_injected:                 # an injected ssh (a gate) never reaches the real fleet
                    self.log("reassign skipped: injected ssh and no reassign function")
                    return {}
                import sys as _sys
                tools = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools")
                if tools not in _sys.path:
                    _sys.path.insert(0, tools)
                import dxlink_assign
                return dxlink_assign.reassign(syms=syms, avoid=avoid, why=why) or {}
        except Exception as e:                                         # noqa: BLE001
            self.log("reassign failed (%s)" % type(e).__name__)
            return {}

    def _verify(self, box, ip, t0):
        """v1.4 — (fresh, age): the box's newest 1m bar read every VERIFY_POLL_S for at most VERIFY_S; a SIGHT from the
        box after t0 counts as fresh."""
        end = self.clock() + VERIFY_S
        age = None
        while True:
            with self.lock:
                if self.seen.get((box, "SIGHT"), 0) >= t0:
                    return True, age
            rc, out, _err = self._run(ip, BARS_CMD)
            a = bars_age(out) if rc == 0 else None
            if a is not None:
                age = a
                if a <= FRESH_BAR_S:
                    return True, a
            if self.clock() >= end:
                return False, age
            self.sleep(min(VERIFY_POLL_S, max(0.0, end - self.clock())))

    @staticmethod
    def _age_s(age):
        return "unreadable" if age is None else "%.0f s" % age

    def _plan(self, box, typ, rec, now):
        """-> the action to try, or None (and why goes in the log)."""
        action = POLICY[typ][0]
        if os.path.exists(os.path.join(self.state_dir, KILL_FILE)):
            return None
        if self.open_n(box):
            return None                         # the router believes it holds a position: never touched
        if action == "START_BOT":
            if not in_rth(now) or scheduled_window(now) or REQUESTED_STOP_RE.search(
                    str(rec.get("cause", "")) + " " + str(rec.get("text", ""))):
                return None
        if action == "PURGE" and in_rth(now):
            return None
        if action == "RESTART_FEED" and len(self.blind) > FLEET_BLIND_MAX:
            return None
        return action

    # ── acting ──────────────────────────────────────────────────────────────────────────────────────────────────
    def _loop(self):
        while True:
            item = self.q.get()
            if item is None:
                return
            try:
                self.act(*item)
            except Exception as e:                                     # noqa: BLE001
                self.log("triage action failed (%s: %s)" % (type(e).__name__, str(e)[:120]))

    def stop(self):
        self.q.put(None)

    def _wait_grace(self, box, typ, action, t0):
        """Wait out the grace period; -> False when the box healed itself (SEE after a BLIND, UP after a DN)."""
        grace = BLIND_GRACE_S if action == "RESTART_FEED" else DOWN_GRACE_S if action == "START_BOT" else 0.0
        heal = {"RESTART_FEED": "SIGHT", "START_BOT": "BOT_UP"}.get(action)
        end = t0 + grace
        while self.clock() < end:
            self.sleep(min(5.0, max(0.0, end - self.clock())))
            with self.lock:
                if heal and self.seen.get((box, heal), 0) >= t0:
                    return False
        with self.lock:
            return not (heal and self.seen.get((box, heal), 0) >= t0)

    def act(self, box, typ, action, t0, rec):
        day = et(t0).strftime("%Y-%m-%d")
        if not self._wait_grace(box, typ, action, t0):
            self.write({"ts": round(self.clock(), 3), "kind": "action", "box": box, "action": action,
                        "result": "not needed - the box healed itself", "notify": False})
            return "healed"
        with self.lock:
            wide = action == "RESTART_FEED" and len(self.blind) > FLEET_BLIND_MAX
        if wide:
            self.write({"ts": round(self.clock(), 3), "kind": "action", "box": box, "action": action,
                        "result": "not taken - %d boxes blind: a feed-side outage" % len(self.blind), "notify": True})
            return "outage"
        with self.lock:
            last = self.last_action.get(box, 0.0)
            if self.clock() - last < ACTION_COOLDOWN_S or self.count[(day, box)] >= MAX_ACTIONS_PER_BOX_DAY:
                why = "cooldown" if self.clock() - last < ACTION_COOLDOWN_S else "daily limit"
                self.write({"ts": round(self.clock(), 3), "kind": "action", "box": box, "action": action,
                            "result": "skipped (%s) - the operator's" % why, "notify": True})
                self._status("critical", "%s still %s; %s not retried (%s) - needs a look" % (
                    box, typ.lower(), action.lower().replace("_", " "), why), [box], rec)
                return "limited"
            self.last_action[box] = self.clock()
            self.count[(day, box)] += 1
        ip = self._ip(box)
        if not ip:
            return self._fail(box, action, "no address (EC2 not running?)", rec)
        rc, out, _err = self._run(ip, FLAT_CMD)
        m = re.search(r"OPEN (\d+)", out or "")
        if rc != 0 or not m:
            return self._fail(box, action, "could not prove the box flat - left alone", rec)
        if int(m.group(1)) > 0:
            self.write({"ts": round(self.clock(), 3), "kind": "action", "box": box, "action": action,
                        "result": "not taken - %s open position(s)" % m.group(1), "notify": True})
            return "holding"
        self._status("working", "%s on %s (flat)" % (action.lower().replace("_", " "), box), [box], rec)
        rc, out, err = self._run(ip, ACTION_CMD[action], timeout=960 if action == "PURGE" else SSH_BUDGET_S + 30)
        ok = rc == 0 and ("active" in (out or "") if action != "PURGE" else "rc=0" in (out or "")
                          or "rc=4" in (out or ""))
        if not ok:
            return self._fail(box, action, "rc %s %s" % (rc, (out or err or "").strip()[-80:]), rec)
        if action == "RESTART_FEED":                                   # v1.4: proven by fresh bars, not is-active
            return self._recover(box, ip, t0, rec)
        self.write({"ts": round(self.clock(), 3), "kind": "action", "box": box, "action": action, "result": "done",
                    "notify": False})
        if action == "PURGE":
            self._status("info", "%s: retention purge done after a disk alert" % box, [box], rec)
        return "done"

    def _recover(self, box, ip, t0, rec):
        """v1.4 — after a restart: verify; still blind -> reassign the node, restart again, verify; still blind ->
        critical with the investigation. -> "done" | "recovered" | "still_blind" | "failed"."""
        fresh, age = self._verify(box, ip, t0)
        if fresh:
            self.write({"ts": round(self.clock(), 3), "kind": "action", "box": box, "action": "RESTART_FEED",
                        "result": "done - fresh 1m bar %s old" % self._age_s(age) if age is not None else
                        "done - sight restored", "notify": False})
            return "done"
        self.write({"ts": round(self.clock(), 3), "kind": "action", "box": box, "action": "RESTART_FEED",
                    "result": "restart did not restore sight - newest 1m bar %s old after %.0f s" % (
                        self._age_s(age), VERIFY_S), "notify": True})
        self._status("working", "%s still blind after the feed restart (newest 1m bar %s old) - moving it to another "
                     "dxLink node" % (box, self._age_s(age)), [box], rec)
        res = self._reassign([box], [], "%s still blind after a feed restart" % box).get(box) or {}
        moved = "%s -> %s" % (res.get("from") or "?", res.get("to")) if res.get("to") else "no other node up"
        self.write({"ts": round(self.clock(), 3), "kind": "action", "box": box, "action": "REASSIGN",
                    "result": moved + ("" if res.get("ok") or not res.get("to") else " (write FAILED)"),
                    "notify": True})
        t1 = self.clock()
        rc, out, err = self._run(ip, ACTION_CMD["RESTART_FEED"], timeout=SSH_BUDGET_S + 30)
        if not (rc == 0 and "active" in (out or "")):
            return self._fail(box, "RESTART_FEED", "second restart rc %s %s" % (rc, (out or err or "").strip()[-80:]),
                              rec)
        fresh, age2 = self._verify(box, ip, t1)
        if fresh:
            self.write({"ts": round(self.clock(), 3), "kind": "action", "box": box, "action": "RESTART_FEED",
                        "result": "recovered after reassign %s + restart - fresh 1m bar %s old" % (
                            moved, self._age_s(age2)), "notify": True})
            self._status("recovered", "%s sees again after node %s and a second feed restart" % (box, moved), [box],
                         rec)
            return "recovered"
        rc, out, _err = self._run(ip, FEED_CMD)
        facts = feed_facts(out) if rc == 0 else "feed journal unreadable (rc %s)" % rc
        self.write({"ts": round(self.clock(), 3), "kind": "action", "box": box, "action": "RESTART_FEED",
                    "result": "FAILED - still blind after recovery (newest 1m bar %s old); %s" % (
                        self._age_s(age2), facts), "notify": True})
        self._status("critical", "%s STILL BLIND after recovery: feed restarted twice, node %s, newest 1m bar %s old. "
                     "Investigation: %s. Needs a look" % (box, moved, self._age_s(age2), facts), [box], rec)
        return "still_blind"

    def _fail(self, box, action, why, rec):
        self.write({"ts": round(self.clock(), 3), "kind": "action", "box": box, "action": action,
                    "result": "FAILED - " + why, "notify": True})
        self._status("critical", "%s: %s failed - %s" % (box, action.lower().replace("_", " "), why), [box], rec)
        return "failed"

    def _status(self, kind, text, boxes, rec):
        try:
            if self._post is None:
                import alert_router
                self._post = alert_router.post_status
            self._post(kind, "Control: " + text, boxes=boxes, cause=str(rec.get("cause") or ""))
        except Exception as e:                                         # noqa: BLE001
            self.log("status not posted (%s)" % type(e).__name__)

    def _ip(self, box):
        try:
            if self._ip_of is None:
                import fleet
                return next((ip for s, ip, st in fleet.get_fleet(only=[box]) if st == "running" and ip), None)
            return self._ip_of(box)
        except Exception:                                              # noqa: BLE001
            return None

    def _run(self, ip, cmd, timeout=SSH_BUDGET_S):
        if self._ssh is None:
            import ssh_util
            self._ssh = ssh_util.ssh_run
        return self._ssh(ip, cmd, timeout=timeout)
