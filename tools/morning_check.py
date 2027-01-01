#!/usr/bin/env python3
"""
day_trader_pro/tools/morning_check.py — v1.10
v1.10 2027-01-01  dtp r642 / MCHK.2 (REC-20261231-5) — THE 11:10 PARK RUN NO LONGER TESTS THE RETIRED PARK_SMA50 SHADOW.
      OTV5 r245 (PARK.11 CONT) took the r90 PARK_SMA50 shadow out of PARK (park_plan no longer calls
      shadow_rules.record_park, so no shadow_park_sma50 plan_check row and no "[shadow-rule] PARK_SMA50" log line is
      written), but the CONT plan still writes its "gap" check, which OTV5 tools/shadow_rule_status.py counts as the
      rule's decisions: 12-31 CVX, NFLX and QQQ read "PARK_SMA50 RED 39 decisions, 0 rows", the run paged critical
      and dtp-morning-check.service was left failed. r245 writes no replacement shadow, so the test is RETIRED, not
      re-pointed: NEW RETIRED_RULES {"PARK_SMA50": ("2026-12-31", "OTV5 r245")} and rules_for(step, day). From its
      day the box's PARK_SMA50 entry is read but never tested - no RED, not counted, no "all rows unknown", no
      equity / index split - and the run says so every time: the park line reads "PARK_SMA50 retired (OTV5 r245),
      not tested" in place of its count and the report carries one note naming the boxes that still reported it
      (their decisions / rows). A day before 2026-12-31 reads exactly as v1.9. HUNT_OR_EM, the daily candles, the
      option-candles manifests, the ssh retry and the 09:19 wake run are unchanged.
v1.9  2026-12-27  dtp r628 / CRED.1 — BROKER.1'S "ok" NEEDS AN oauth/token 200 SINCE THE START. On the boxes' tastytrade
      13.x SDK "TastyTrade session established" is logged when the Session object is built, before any token exchange
      (the exchange is lazy), so v1.6 read a box as ok on a credential the broker had never accepted (found by r627
      VER.2). BOX_BROKER now also reads the bot's POST /oauth/token statuses since the current start (the pattern is
      verify_creds_remote._TOKEN, r627, injected by wake_script, not a copy) and the record carries four more fields:
      tok_last (latest status), tok_at, tok_ok_at (latest 200), tok_n. After the read: a latest status of 400 / 401 is
      "fail" with the reason word "oauth/token refused"; an "ok" from broker lines with no 200 since the start becomes
      "unproven". broker_verdict: "unproven" is AMBER for any box (paper or LIVE), its line names the latest status;
      "broker LIVE n/m ok" counts only a proven ok. Everything else in v1.6-v1.8 is unchanged (v1.8 BAL.2's
      BOX_BALANCE ships beside it).
v1.8  2026-12-27  dtp r626 / BAL.2 (REC-20261226-1) — THE 09:19 WAKE RUN READS EACH LIVE BOX'S BALANCE-CONTINUITY VERDICT.
      OTV5 r228 (BAL.1) makes a LIVE box log one "[balance-continuity] START verdict=GREEN|RED|NOPRIOR|UNREAD
      reasons=..." line at every start (today's cash against the stored prior close and every broker transaction since
      it) and one "... EOD verdict=..." line after the close; a RED pages from the box. BOX_WAKE now also ships NEW
      BOX_BALANCE (stdlib, read only, on the box): from bot.log, the latest START verdict since the CURRENT bot's start
      line (the BOX_BROKER rule) and the latest EOD verdict before 00:00 ET (the last close). Only the verdict word, the
      reason words (each from the fixed list OTV5 writes) and the stamps leave the box - never a log line, a dollar
      amount, an account number or a credential. Control, LIVE boxes only (the broker record's mode; a paper box is
      skipped): START RED or the last close's EOD RED = RED ("BALANCE: money movement / mismatch - <reasons>");
      NOPRIOR (no stored prior close: the first live day), UNREAD (a broker read failed: the broker line above and
      OTV5 r220 cover it) or NO verdict line since the bot started = AMBER; GREEN = ok. The one line names
      "balance LIVE g/n GREEN" when a LIVE box reported a balance record. Nothing else changes.
v1.7  2026-12-26  dtp r622 / MCHK.1 (REC-20261222-5) — A BOX WHOSE SSH ANSWERS 255 IS ASKED ONCE MORE BEFORE IT IS RED.
      The 09:50 hunt and 11:10 park runs read each running box's SHADOW_STATUS over one ssh fan-out; a box whose ssh
      exits 255 (the ssh client's own failure: connect refused / reset / timed out, not the script's answer) was RED
      at once, and one dropped connection made the run critical. Now step_shadow passes fan_out a retry list: every
      running box that came back rc 255 (or not at all) is asked again ONCE, alone, after RETRY_PAUSE_S (5 s); its
      second answer replaces the first. A box that answers the retry counts as answered; a second 255 is RED exactly
      as before (the red line adds "after one retry"). Each retry is logged: one "retry" line printed as it happens
      and a note in the run's report ("SYM: ssh rc 255 (...) - retried once after 5s: answered | rc 255 again").
      Any other rc is not retried. The 09:19 wake run is unchanged (fan_out without a retry list behaves as v1.6).
v1.6  2026-12-24  dtp r619 / BROKER.1 (REC-20261223-6) — THE 09:19 WAKE RUN TESTS EVERY BOX'S BROKER SESSION AND READS RED
      WHEN A LIVE BOX HAS NONE. 12-23 09:19 it said "9/9 up, HEAD bddad4c, all GREEN" fifteen minutes after QQQ and SPX
      (LIVE) had logged "boot sweep [..] BLOCKED: no broker session" and "Broker reconcile unavailable": the wake run
      looked at units, HEAD and the feed journal, never at the broker. BOX_WAKE now also reads the box's bot.log (read
      only, on the box) from the CURRENT bot process's start (its last "Service mode: LIVE|PAPER" line since 00:00 ET)
      and reports one "broker" record: the mode, the start stamp and the state the latest broker line leaves it in -
        ok    the latest is a good read: "boot sweep [..] clean", "Broker reports N open option position(s)",
              "TastyTrade account loaded", "TastyTrade session established";
        fail  the latest is a failure: "boot sweep [..] BLOCKED", "Broker reconcile unavailable", "broker read
              failed", "invalid_grant", an HTML error page from the broker;
        none  no broker line since the start; nostart: no start line today; nolog: no bot.log.
      The record carries only stamps, a count and reason WORDS from a fixed list (never a log line, so never an
      account number or a credential; the invalid_grant description only when it is one of three known phrases).
      Control: a LIVE box in "fail" or "none" is RED ("NO BROKER SESSION"; a live start always logs its boot sweep,
      so silence is not proof); a paper box in "fail", and any box with no start line or no bot.log, is AMBER, a
      line in the report and in the one-line message ("AMBER: ..."), kind info, rc 0 unless something else is red;
      a paper box with no broker line yet is a note. A box that reports no broker record is RED. The one line names
      the LIVE boxes' broker state ("broker LIVE 2/2 ok"). Nothing else in the wake, hunt or park runs changes.
v1.5  2026-11-27  dtp r587 / CAP.12 (OTV5 r164) — A CUT OPTION-CANDLES RUN READS "PARTIAL - RESUMES", NOT "DID NOT RUN". OTV5
      capture_all v5.10 writes the run's one manifest at the start (status started), after every chunk (partial: chunks
      done / planned, the contracts still owed per series and day) and at the end (complete), so a run the conductor's
      16:40 ET takedown stops (SPX, 11-24 / 11-25) leaves a key; the box's state file resumes it at the next close. The
      09:50 run now reads the NEWEST manifest of last night's (dt=<session> or the night after): complete -> "N run(s)"
      as before; partial / started -> "N run(s) partial d/p" and a NOTE naming the chunks, the contract-series owed and
      the oldest day owed, "resumes at the next close" - not red; but a day owed OPT_OWED_RED_DAYS (9) or more calendar
      days before the check day is RED (OTV5 asks a day for 12 days, then it is gone). A manifest from before r164 has no
      status and was written only at the end -> complete; one that cannot be read still counts as a run (a note). No
      manifest at all stays RED as in v1.2. Read-only: one more get per box symbol.
v1.4  2026-11-14  dtp r555 / AM.12 — now_et() goes through dtp ettime.now_et (always aware); the naive
      fallback to a zoneless clock is gone (test_ettime T4).
v1.3  2026-11-10  dtp r547 (§5 hygiene) — THE BUCKET COMES FROM config.WAREHOUSE_BUCKET. v1.2 carried its own literal
      default, which check_const_parity P2 (CONST.1, r535) reports red; the value and the OT_S3_BUCKET override are the same.
v1.2  2026-11-09  dtp r545 / CAP.7 — THE 09:50 RUN ALSO ASKS WHETHER LAST NIGHT'S OPTION-CANDLE CAPTURE RAN. On 11-09 the
      conductor said "CAPTURE started" on 14 boxes and nothing ran (its log was root-owned). OTV5 r104's option-candles
      writes one manifest per box per run (raw/option_candles_runs/dt=<ET day>/sym=<box>/); from 2026-11-11 a box symbol
      with no manifest dated the previous session (or the night after it) is RED. The day's option candles are kept by
      TastyTrade only for weeks (the quote candles about two), so a capture that stops has to page the next morning.
v1.1  2026-11-08  dtp r542 / CAP.6 — THE 09:50 RUN ALSO CHECKS THE DAILY CANDLES. The earnings study found the warehouse's
      daily bars "ending 11-04" and nothing had noticed: raw/candles_full had no forward capture, and TastyTrade serves
      the equity RTH daily two sessions late (OTV5 r98 adds capture_all candles-recent at 16:12 ET). Now, for every
      fleet symbol and VIX, the hunt run reads the bucket (list + one small get per symbol, read-only):
        - raw/candles holds the PREVIOUS session's daily bar (under dt=<session>, or dt=<session - 1> for objects pushed
          before OTV5 r98, which filed a daily bar under the evening before) - missing is RED;
        - raw/candles_full interval=1d: the newest pulled object reaches a session no older than 4 sessions back
          (TastyTrade publishes the RTH daily two sessions late) - older is RED;
        - raw/candles_full interval=1d_eth (from 2026-11-10, the first morning after candles-recent's first run): the
          newest pulled object holds the previous session - missing is RED (last night's capture did not run).
      A capture that stalls now pages the next morning instead of waiting for a study to trip over it.
v1.0  2026-11-08  dtp r539 / TIMER.1 — ONE MORNING CHECK ON A TIMER, NOT THREE CHECKS IN A CLAUDE SESSION.
      The operator, 2026-11-08: "On the timers, yes consolidate, clean up and optimize." The 09:19 wake verify and
      the 09:50 / 11:10 shadow-rule checks were session crons: a session restart wiped them, silently. They are
      now one oneshot run by dtp-morning-check.timer at 09:19, 09:50 and 11:10 ET on trading days. Each run does
      the STEP its time picks (or --step names):
        wake  (09:19)  every box: EC2 running, candle-feed + optionsbot active, HEAD = OTV5 main (a box behind by
                       docs-only commits is a note, not a red), no "sessions has exceeded" / 502 in the candle-feed
                       journal since 09:15, no TEMP /etc/hosts pin, today's dxlink_assign.json; and each box's
                       TIMER SET (unit names), so the 14 can be compared - the boxes differing from the majority
                       are named. Control: the 09:16 dtp-dxlink-assign run (a NOT WRITTEN is red) and the alert
                       router alive.
        hunt  (09:50)  OTV5 tools/shadow_rule_status.py shipped to every running box (read-only, since 09:30):
                       HUNT_OR_EM rows / mix / RED per box. And the daily candles in the bucket (v1.1).
        park  (11:10)  the same, PARK_SMA50 since 11:00 (equity and index split), and the HUNT_OR_EM count again.
      The operator 2026-11-08 on the log-only rules: "I want immediate feedback that it's really logging." So
      EVERY run sends one line to the operator through control's alert router (post_status): kind "critical" when
      anything is RED, when a rule's rows are ALL unknown, or when no box answered; "info" otherwise. When the router
      is not alive the line goes straight to Telegram (notify.send) instead, so a dead router cannot swallow it. Each run's
      full report is appended to ~/reviews/morning_check/<day>.txt and its one line is the last line printed.
      rc 0 green, 1 red, 2 could not run. Not a trading day -> one line, rc 0, nothing sent. Read-only on every box.
Run:  python3 tools/morning_check.py [--step wake|hunt|park] [--no-post] [--day YYYY-MM-DD]
"""
import base64
import collections
import json
import os
import subprocess
import sys
import time
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

__version__ = "1.10"

OTV5 = os.environ.get("DTP_OTV5_TREE", os.path.expanduser("~/OTV5"))
REPORT_DIR = os.environ.get("DTP_MORNING_CHECK_DIR", os.path.expanduser("~/reviews/morning_check"))
INDEX = {"SPX", "QQQ", "SPY", "IWM", "NDX", "XSP"}
STEPS = ("wake", "hunt", "park")
RETRY_PAUSE_S = 5           # v1.7 MCHK.1: the one pause before a box whose ssh answered 255 is asked again
# v1.10 MCHK.2: a shadow rule OTV5 stopped writing -> (the first ET day it is not tested, the OTV5 rev that retired it).
# Never dropped silently: from that day the run's line and report name it as retired.
RETIRED_RULES = {"PARK_SMA50": ("2026-12-31", "OTV5 r245")}
SHADOW_RULES = {"hunt": ["HUNT_OR_EM"], "park": ["PARK_SMA50", "HUNT_OR_EM"]}


def rule_retired(rule, day):
    """-> the OTV5 rev that retired `rule` when it is retired on ET `day` (YYYY-MM-DD), else None."""
    r = RETIRED_RULES.get(rule)
    return r[1] if r and day >= r[0] else None


def rules_for(step, day):
    """-> (the rules the step tests on `day`, the step's rules retired on `day`)."""
    rules = SHADOW_RULES.get(step, [])
    return [r for r in rules if not rule_retired(r, day)], [r for r in rules if rule_retired(r, day)]

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:                                                          # noqa: BLE001
    ET = None

# The one thing that runs on a box for the wake step: read-only, never an Environment block.
BOX_WAKE = r'''
import json, os, subprocess
def sh(c):
    try:
        return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=25).stdout.strip()
    except Exception as e:
        return "ERR %s" % type(e).__name__
H = os.path.expanduser("~/options-trader")
o = {}
o["feed"] = sh("systemctl is-active candle-feed")
o["bot"] = sh("systemctl is-active optionsbot")
o["head"] = sh("git -C %s rev-parse HEAD" % H)
j = sh("journalctl -u candle-feed --since '%s 09:15' --no-pager -o cat 2>/dev/null" % DAY)
o["refused"] = sum(1 for l in j.splitlines() if "sessions has exceeded" in l)
o["bad502"] = sum(1 for l in j.splitlines() if "502 Bad Gateway" in l)
o["pins"] = sum(1 for l in open("/etc/hosts") if "TEMP 2026-11-02" in l)
a = os.path.join(H, "data", "dxlink_assign.json")
o["assign_age_s"] = round(__import__("time").time() - os.path.getmtime(a)) if os.path.exists(a) else None
o["timers"] = sorted(l.split()[-2] for l in sh("systemctl list-timers --all --no-legend --no-pager").splitlines()
                     if l.strip() and l.split()[-2].endswith(".timer"))
# v1.6 BROKER.1: the broker session of the CURRENT bot process, from bot.log since its last start line today. Only
# stamps, a count and fixed reason words leave the box: never a log line (account numbers, credentials).
o["broker"] = broker_state(os.path.join(H, "bot.log"), CUT)
# v1.8 BAL.2: the balance-continuity verdicts (OTV5 r228): the verdict word, fixed reason words and stamps only.
o["balance"] = balance_state(os.path.join(H, "bot.log"), CUT)
print("WAKE_STATUS " + json.dumps(o))
'''

# v1.6 BROKER.1 — runs on the box before BOX_WAKE (stdlib only). Good and bad broker lines are fixed substrings of the
# OTV5 log lines (execution/order_guard boot sweep, main reconcile, data/tasty_client); the latest one wins.
BOX_BROKER = r'''
import re as _re
_START = _re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\S* .*?: Service mode: (LIVE|PAPER)\b")
_GOOD = ("Broker reports ", "TastyTrade account loaded", "TastyTrade session established")
_BAD = (("BLOCKED: no broker session", "boot sweep blocked: no broker session"),
        ("Broker reconcile unavailable", "broker reconcile unavailable"),
        ("broker read failed", "broker read failed"),
        ("invalid_grant", "invalid_grant"),
        ("Couldn't parse response: <HTML", "broker sent an HTML error page"))
_GRANT = ("Client secret mismatch", "Grant deactivated", "Grant revoked")
def _kind(ln):
    if "boot sweep [" in ln and "] clean:" in ln:
        return "ok", []
    why = [w for k, w in _BAD if k in ln]
    if "boot sweep [" in ln and "BLOCKED:" in ln and not why:
        why = ["boot sweep blocked"]
    if why:
        why += [g for g in _GRANT if g in ln]
        return "fail", why
    if any(k in ln for k in _GOOD):
        return "ok", []
    return None, []
_TOK = _re.compile(TOKEN_RX)
def broker_state(path, cut):
    b = {"mode": None, "started": None, "state": "nolog", "last_ok": None, "last_bad": None, "bad": 0, "why": [],
         "tok_last": None, "tok_at": None, "tok_ok_at": None, "tok_n": 0}
    if not os.path.exists(path):
        return b
    b["state"] = "nostart"
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                m = _START.match(ln)
                if m:
                    if m.group(1) >= cut:
                        b.update(mode=m.group(2), started=m.group(1), state="none", last_ok=None, last_bad=None,
                                 bad=0, why=[], tok_last=None, tok_at=None, tok_ok_at=None, tok_n=0)
                    continue
                if b["started"] is None:
                    continue
                if "oauth/token" in ln:
                    t = _TOK.match(ln)
                    if t:
                        code = int(t.group(2))
                        b["tok_last"], b["tok_at"], b["tok_n"] = code, t.group(1), b["tok_n"] + 1
                        if code == 200:
                            b["tok_ok_at"] = t.group(1)
                        continue
                k, why = _kind(ln)
                if k == "ok":
                    b["state"], b["last_ok"] = "ok", ln[:19]
                elif k == "fail":
                    b["state"], b["last_bad"], b["why"] = "fail", ln[:19], why
                    b["bad"] += 1
    except Exception as e:
        b["state"], b["why"] = "nolog", ["unreadable %s" % type(e).__name__]
        return b
    if b["started"] is not None and b["tok_last"] in (400, 401):
        if b["state"] != "fail" or (b["last_bad"] or "") < b["tok_at"]:
            b["last_bad"] = b["tok_at"]
        b["state"] = "fail"
        b["bad"] += 1
        b["why"] = b["why"] + (["oauth/token refused"] if "oauth/token refused" not in b["why"] else [])
    elif b["state"] == "ok" and b["tok_ok_at"] is None:
        b["state"] = "unproven"
    return b
'''

# v1.8 BAL.2 — runs on the box after BOX_BROKER (uses its _START). OTV5 r228's line:
#   "[balance-continuity] START|EOD verdict=GREEN|RED|NOPRIOR|UNREAD reasons=a,b|- | <dollars ...>"
# Only the phase, the verdict word, the reason words from the fixed list and the stamps are kept; the rest of the
# line (dollar amounts) never leaves the box.
BOX_BALANCE = r'''
_BAL = _re.compile(r"\[balance-continuity\] (START|EOD) verdict=(GREEN|RED|NOPRIOR|UNREAD) reasons=([a-z_,-]+)")
_BAL_REASONS = ("money_movement", "crypto", "unrecognised", "cash_gap", "pnl_gap")
def balance_state(path, cut):
    b = {"start": None, "eod": None}
    if not os.path.exists(path):
        return b
    started = None
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                m = _START.match(ln)
                if m:
                    if m.group(1) >= cut:
                        started, b["start"] = m.group(1), None
                    continue
                k = _BAL.search(ln)
                if not k:
                    continue
                rec = {"verdict": k.group(2), "at": ln[:19],
                       "reasons": [r for r in k.group(3).split(",") if r in _BAL_REASONS]}
                if k.group(1) == "START" and started is not None:
                    b["start"] = rec
                elif k.group(1) == "EOD" and ln[:19] < cut:
                    b["eod"] = rec
    except Exception:
        pass
    return b
'''


def now_et():
    """AM.12: through the ET boundary helper (dtp ettime.now_et, always aware); no naive fallback."""
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    import ettime
    return ettime.now_et()


def pick_step(dt):
    hm = dt.hour * 60 + dt.minute
    if hm < 9 * 60 + 40:
        return "wake"
    if hm < 11 * 60:
        return "hunt"
    return "park"


def _ship(script, args=""):
    b64 = base64.b64encode(script.encode() if isinstance(script, str) else script).decode()
    return ("f=$(mktemp /tmp/mchk.XXXXXX) && echo %s | base64 -d > $f && python3 $f %s; rc=$?; rm -f $f; exit $rc"
            % (b64, args))


def fan_out(command, fleet_fn=None, map_fn=None, timeout=90, retried=None, sleep_fn=None):
    """-> (records [(sym, state)], {sym: (rc, out, err)}) for the running boxes.
    v1.7 MCHK.1: given a list as `retried`, every running box whose ssh came back rc 255 (or not at all) is asked again
    once, alone, after RETRY_PAUSE_S; its second answer replaces the first, and (sym, first_err, second_rc) is
    appended to `retried`. Without the list nothing is retried (the wake step)."""
    if fleet_fn is None:
        import fleet
        fleet_fn = fleet.get_fleet
    if map_fn is None:
        import ssh_util
        map_fn = ssh_util.ssh_map
    recs = fleet_fn()
    running = [(s, ip) for s, ip, st in recs if st == "running" and ip]
    res = map_fn(running, command, timeout=timeout) if running else {}
    if retried is not None:
        again = [(s, ip) for s, ip in running if res.get(s, (255, "", "no answer"))[0] == 255]
        if again:
            (sleep_fn or time.sleep)(RETRY_PAUSE_S)
            res2 = map_fn(again, command, timeout=timeout)
            for s, _ip in again:
                first = res.get(s, (255, "", "no answer"))
                res[s] = res2.get(s, (255, "", "no answer"))
                retried.append((s, (first[2] or "").strip()[:60], res[s][0]))
                print("  retry %s: ssh rc 255 (%s) - asked once more after %ds: rc %s" % (
                    s, (first[2] or "").strip()[:60], RETRY_PAUSE_S, res[s][0]), flush=True)
    return [(s, st) for s, _ip, st in recs], res


def _tagged(out, tag):
    for line in (out or "").splitlines():
        if line.startswith(tag + " "):
            try:
                return json.loads(line[len(tag) + 1:])
            except ValueError:
                return None
    return None


def git(*a, tree=None):
    p = subprocess.run(["git", "-C", tree or OTV5] + list(a), capture_output=True, text=True, timeout=30)
    return p.returncode, p.stdout.strip()


def docs_only_behind(box_head, main_head, tree=None):
    """True iff every file changed from box_head to main_head is under docs/ (a box needs no update for it)."""
    rc, out = git("diff", "--name-only", box_head, main_head, tree=tree)
    return rc == 0 and all(f.startswith("docs/") for f in out.splitlines() if f.strip())


def control_side(day, journal_fn=None, alive_fn=None):
    """-> (reds, notes) for the 09:16 assignment and the router."""
    reds, notes = [], []
    if journal_fn is None:
        def journal_fn(unit):
            p = subprocess.run(["journalctl", "-u", unit, "--since", day + " 00:00", "--no-pager", "-o", "cat"],
                               capture_output=True, text=True, timeout=30)
            return p.stdout
    j = [l for l in journal_fn("dtp-dxlink-assign.service").splitlines() if "DXLINK ASSIGNMENT" in l]
    if not j:
        reds.append("control: dtp-dxlink-assign wrote no DXLINK ASSIGNMENT line today")
    elif "NOT WRITTEN" in j[-1]:
        reds.append("control: " + j[-1].split("] ", 1)[-1][:160])
    else:
        notes.append("assign: " + j[-1].split("] ", 1)[-1][:120])
    if alive_fn is None:
        import alert_router
        alive_fn = alert_router.router_alive
    if not alive_fn():
        reds.append("control: alert router not alive (health.json stale or unhealthy)")
    return reds, notes


def _cut_utc(day):
    """v1.6: today 00:00 ET as the boxes' UTC log stamp (control_watch._cut_utc, the same rule)."""
    import ettime
    from datetime import time as _t
    d = datetime.strptime(day, "%Y-%m-%d").date()
    return datetime.combine(d, _t(0, 0), ettime.ET).astimezone(ettime.UTC).strftime("%Y-%m-%d %H:%M:%S")


def _et_hm(stamp):
    """A box's UTC log stamp 'YYYY-MM-DD HH:MM:SS' -> 'HH:MM' ET ('?' when unreadable)."""
    try:
        import ettime
        t = datetime.strptime(str(stamp)[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=ettime.UTC)
        return t.astimezone(ettime.ET).strftime("%H:%M")
    except Exception:                                                      # noqa: BLE001
        return "?"


def broker_verdict(sym, b):
    """v1.6 BROKER.1: one box's broker record -> (red or None, amber or None, note or None, short state).
    A LIVE box with a failing or silent broker session is RED; a paper box failing is AMBER."""
    if not isinstance(b, dict):
        return "%s: broker session not reported by the wake script" % sym, None, None, "?"
    st, mode = b.get("state"), b.get("mode")
    why = ", ".join(str(w) for w in (b.get("why") or [])) or "?"
    since = _et_hm(b.get("started")) if b.get("started") else "?"
    if st == "nolog":
        return None, "%s: no readable bot.log - broker session unknown (%s)" % (sym, why), None, "nolog"
    if st == "nostart":
        return None, "%s: no bot start line since 00:00 ET - broker session unknown" % sym, None, "nostart"
    live = mode == "LIVE"
    if st == "fail":
        txt = "%s [%s]: NO BROKER SESSION - %s (latest %s ET, %d failure line(s) since the bot started %s ET)" % (
            sym, mode or "?", why, _et_hm(b.get("last_bad")), int(b.get("bad") or 0), since)
        return (txt, None, None, "FAIL") if live else (None, txt, None, "fail")
    if st == "none":
        if live:
            return ("%s [LIVE]: NO BROKER SESSION proven - no broker line since the bot started %s ET (a live start "
                    "always logs its boot sweep)" % (sym, since)), None, None, "NONE"
        return None, None, "%s: paper, no broker line since the bot started %s ET" % (sym, since), "none"
    if st == "ok":
        return None, None, None, "ok"
    if st == "unproven":                                                   # v1.9 CRED.1
        last = b.get("tok_last")
        return None, ("%s [%s]: broker session UNPROVEN - a good broker line but no oauth/token 200 since the bot "
                      "started %s ET (latest oauth/token %s)" % (sym, mode or "?", since,
                                                                 last if last is not None else "none")), \
            None, "unproven"
    return "%s: broker state %r not understood" % (sym, st), None, None, "?"


def balance_verdict(sym, mode, bal):
    """v1.8 BAL.2: one LIVE box's balance-continuity record -> (red or None, amber or None, short state).
    A paper box (or an answer with no balance record at all) -> (None, None, None): nothing to say."""
    if mode != "LIVE" or not isinstance(bal, dict):
        return None, None, None
    st, eod = bal.get("start"), bal.get("eod")
    if isinstance(eod, dict) and eod.get("verdict") == "RED":
        return ("%s [LIVE]: BALANCE: the last close's EOD verdict RED - money movement / mismatch (%s, %s ET)" % (
            sym, ", ".join(eod.get("reasons") or []) or "?", _et_hm(eod.get("at")))), None, "RED"
    if not isinstance(st, dict):
        return None, ("%s [LIVE]: no balance-continuity START verdict since the bot started (OTV5 r228 logs one at "
                      "every live start)" % sym), "none"
    v, why = st.get("verdict"), ", ".join(st.get("reasons") or []) or "?"
    if v == "RED":
        return ("%s [LIVE]: BALANCE: START verdict RED - money movement / mismatch (%s, %s ET)" % (
            sym, why, _et_hm(st.get("at")))), None, "RED"
    if v == "NOPRIOR":
        return None, "%s [LIVE]: balance START NOPRIOR - no stored prior close yet (the first live close stores one)" \
            % sym, "noprior"
    if v == "UNREAD":
        return None, "%s [LIVE]: balance START UNREAD - the broker read failed (see the broker session)" % sym, \
            "unread"
    if v == "GREEN":
        return None, None, "GREEN"
    return "%s [LIVE]: balance verdict %r not understood" % (sym, v), None, "?"


def wake_script(day):
    """v1.6: the one script the wake step ships to every box (its inputs, the broker reader, the wake read).
    v1.8: and the balance-continuity reader. v1.9: and r627's oauth/token pattern for the broker reader."""
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    import verify_creds_remote                                             # v1.9 CRED.1: r627's oauth/token pattern
    return ("DAY = %r\nCUT = %r\nTOKEN_RX = %r\n" % (day, _cut_utc(day), verify_creds_remote._TOKEN.pattern)
            + BOX_BROKER + BOX_BALANCE + BOX_WAKE)


def step_wake(day, fleet_fn=None, map_fn=None, journal_fn=None, alive_fn=None, main_head=None, behind_fn=None):
    recs, res = fan_out(_ship(wake_script(day)), fleet_fn, map_fn)
    if main_head is None:
        _rc, main_head = git("rev-parse", "HEAD")
    behind_fn = behind_fn or docs_only_behind
    reds, notes, lines = [], [], []
    ambers, live_n, live_ok = [], 0, 0                                     # v1.6 BROKER.1
    bal_n, bal_ok = 0, 0                                                   # v1.8 BAL.2
    timer_sets = {}
    for sym, st in recs:
        if st != "running":
            reds.append("%s: EC2 %s at the wake check" % (sym, st))
            continue
        rc, out, err = res.get(sym, (255, "", "no answer"))
        w = _tagged(out, "WAKE_STATUS")
        if w is None:
            reds.append("%s: no answer (rc %s %s)" % (sym, rc, (err or "").strip()[:60]))
            continue
        bad = []
        if w["feed"] != "active":
            bad.append("candle-feed " + w["feed"])
        if w["bot"] != "active":
            bad.append("optionsbot " + w["bot"])
        if w["head"] != main_head:
            if w["head"] and behind_fn(w["head"], main_head):
                notes.append("%s: HEAD %s is behind main by docs only" % (sym, w["head"][:7]))
            else:
                bad.append("HEAD %s != %s" % ((w["head"] or "?")[:7], main_head[:7]))
        if w["refused"]:
            bad.append("%d session-limit refusal(s)" % w["refused"])
        if w["bad502"]:
            bad.append("%d x 502" % w["bad502"])
        if w["pins"]:
            bad.append("%d TEMP hosts pin(s)" % w["pins"])
        if w["assign_age_s"] is None or w["assign_age_s"] > 3 * 3600:
            notes.append("%s: no dxlink_assign.json from today" % sym)
        timer_sets[sym] = tuple(w["timers"])
        (reds.append("%s: %s" % (sym, ", ".join(bad))) if bad else None)
        b_red, b_amber, b_note, b_short = broker_verdict(sym, w.get("broker"))      # v1.6 BROKER.1
        if b_red:
            reds.append(b_red)
        if b_amber:
            ambers.append(b_amber)
        if b_note:
            notes.append(b_note)
        b = w.get("broker") if isinstance(w.get("broker"), dict) else {}
        if b.get("mode") == "LIVE":
            live_n += 1
            live_ok += 1 if b_short == "ok" else 0
        v_red, v_amber, v_short = balance_verdict(sym, b.get("mode"), w.get("balance"))   # v1.8 BAL.2
        if v_red:
            reds.append(v_red)
        if v_amber:
            ambers.append(v_amber)
        if v_short is not None:
            bal_n += 1
            bal_ok += 1 if v_short == "GREEN" else 0
        lines.append("%-5s feed %-8s bot %-8s %s  timers %d  broker %s %s" % (
            sym, w["feed"], w["bot"], w["head"][:7], len(w["timers"]), b.get("mode") or "-", b_short))
    if timer_sets:
        major, n = collections.Counter(timer_sets.values()).most_common(1)[0]
        notes.append("timers: %d/%d boxes share one set of %d: %s" % (n, len(timer_sets), len(major),
                                                                      " ".join(t[:-6] for t in major)))
        for sym, ts in sorted(timer_sets.items()):
            if ts != major:
                extra, miss = sorted(set(ts) - set(major)), sorted(set(major) - set(ts))
                notes.append("timers: %s differs (+%s -%s)" % (sym, ",".join(extra) or "0", ",".join(miss) or "0"))
    r2, n2 = control_side(day, journal_fn, alive_fn)
    reds += r2
    notes += n2
    up = sum(1 for _s, st in recs if st == "running")
    # v1.6 BROKER.1: the LIVE boxes' broker state rides the line; an AMBER is said, never folded into "all GREEN".
    verdict = "; ".join(x for x in (("RED: " + "; ".join(reds)) if reds else "",
                                    ("AMBER: " + "; ".join(ambers)) if ambers else "") if x) or "all GREEN"
    one = ("MORNING CHECK 09:19 wake: %d/%d up, HEAD %s, broker LIVE %d/%d ok, " % (
        up, len(recs), (main_head or "?")[:7], live_ok, live_n)
        + ("balance LIVE %d/%d GREEN, " % (bal_ok, bal_n) if bal_n else "") + verdict)      # v1.8 BAL.2
    notes = ["AMBER " + a for a in ambers] + notes
    return reds, notes, lines, one


import config  # noqa: E402
BUCKET = config.WAREHOUSE_BUCKET   # CONST.1: one bucket literal, in config.py (check_const_parity P2)
ETH_CHECK_FROM = "2026-11-10"          # the first morning after OTV5 r98's candles-recent first runs (11-09 16:12 ET)
OPT_CHECK_FROM = "2026-11-11"          # the first morning after OTV5 r104's option-candles first runs (the 11-10 close)
OPT_OWED_RED_DAYS = 9                  # v1.5: a partial run still owing a day this old pages (OTV5 asks a day for 12 days)


def _sessions_before(day, n, trading_fn=None):
    """The n trading sessions before `day` (newest first), as dates."""
    from datetime import timedelta
    if trading_fn is None:
        import market_calendar
        trading_fn = market_calendar.is_trading_day
    d, out = datetime.strptime(day, "%Y-%m-%d").date(), []
    while len(out) < n:
        d -= timedelta(days=1)
        if trading_fn(d):
            out.append(d)
    return out


def _utc_ms(d):
    from datetime import timezone
    return int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp() * 1000)


def _d(ms):
    from datetime import timezone
    return datetime.fromtimestamp(ms / 1000, timezone.utc).date()


def _opt_run_status(s3, key):
    """v1.5 -> (status, manifest) for one raw/option_candles_runs object (OTV5 capture_all v5.10: complete / partial /
    started). One from before OTV5 r164 carries no status and was written only at the end -> complete; one that cannot
    be read -> ("unreadable", {}), still a run."""
    import gzip
    try:
        man = json.loads(gzip.decompress(s3.get_object(Bucket=BUCKET, Key=key)["Body"].read()))
    except Exception:                                                      # noqa: BLE001
        return "unreadable", {}
    if not isinstance(man, dict):
        return "unreadable", {}
    return str(man.get("status") or "complete"), man


def daily_bars_check(day, syms, s3=None, trading_fn=None):
    """-> (reds, notes, lines) for the daily candles in the bucket (v1.1). Read-only: list, plus one get per symbol."""
    import csv, gzip, io
    from datetime import timedelta
    if s3 is None:
        import boto3
        s3 = boto3.client("s3", region_name=os.environ.get("DTP_REGION", "us-east-2"))
    prev = _sessions_before(day, 4, trading_fn)
    p_ms, p4_ms = _utc_ms(prev[0]), _utc_ms(prev[3])

    def keys(prefix):
        out, tok = [], None
        while True:
            kw = {"Bucket": BUCKET, "Prefix": prefix}
            if tok:
                kw["ContinuationToken"] = tok
            r = s3.list_objects_v2(**kw)
            out += [o["Key"] for o in r.get("Contents", [])]
            if not r.get("IsTruncated"):
                return out
            tok = r.get("NextContinuationToken")

    def newest_bar(label, sym):
        ks = sorted(k for k in keys("raw/candles_full/interval=%s/sym=%s/" % (label, sym)) if "/pulled=" in k)
        if not ks:
            return None, None
        body = s3.get_object(Bucket=BUCKET, Key=ks[-1])["Body"].read()
        rows = list(csv.DictReader(io.StringIO(gzip.decompress(body).decode())))
        ts = [int(float(r["time"])) for r in rows if (r.get("time") or "").strip()]
        return (max(ts) if ts else None), ks[-1].rsplit("pulled=", 1)[-1][:10]

    reds, notes, lines = [], [], []
    for sym in list(dict.fromkeys(list(syms) + ["VIX"])):
        tops = []
        for dt in (prev[0], prev[0] - timedelta(days=1)):
            for k in keys("raw/candles/dt=%s/sym=%s/interval=1d/" % (dt.isoformat(), sym)):
                try:
                    tops.append(int(k.rsplit("/", 1)[-1].split("-", 1)[0]))
                except ValueError:
                    pass
        feed_ok = any(t >= p_ms for t in tops)
        if not feed_ok:
            reds.append("%s: raw/candles has no daily bar for the %s session" % (sym, prev[0]))
        full, pulled = newest_bar("1d", sym)
        full_ok = full is not None and full >= p4_ms
        if not full_ok:
            reds.append("%s: raw/candles_full 1d newest bar %s (pulled %s) is older than 4 sessions (%s)" % (
                sym, _d(full) if full else "none", pulled or "never", prev[3]))
        eth_txt = "-"
        if day >= ETH_CHECK_FROM:
            eth, epulled = newest_bar("1d_eth", sym)
            eth_txt = str(_d(eth)) if eth else "none"
            if eth is None or eth < p_ms:
                reds.append("%s: raw/candles_full 1d_eth has no %s session (newest %s, pulled %s): last night's "
                            "capture_all candles-recent did not run" % (sym, prev[0], eth_txt, epulled or "never"))
        opt_txt = "-"
        if day >= OPT_CHECK_FROM and sym != "VIX":
            runs = [k for dt in (prev[0], prev[0] + timedelta(days=1))
                    for k in keys("raw/option_candles_runs/dt=%s/sym=%s/" % (dt.isoformat(), sym))]
            opt_txt = "%d run(s)" % len(runs)
            if not runs:
                reds.append("%s: no option-candles run after the %s close (raw/option_candles_runs): last night's "
                            "capture_all option-candles did not run" % (sym, prev[0]))
            else:
                newest = max(runs, key=lambda k: (k.split("/dt=", 1)[-1][:10], k.rsplit("/", 1)[-1]))
                status, man = _opt_run_status(s3, newest)
                if status in ("partial", "started"):
                    owed = [o for o in (man.get("owed") or []) if isinstance(o, dict)]
                    n_owed = sum(int(o.get("contracts") or 0) for o in owed)
                    oldest = min((str(o.get("day")) for o in owed if o.get("day")), default="")
                    opt_txt += " partial %s/%s" % (man.get("chunks_done", "?"), man.get("chunks_planned", "?"))
                    notes.append("%s: option-candles partial after the %s close (%s of %s chunks; %d contract-series "
                                 "owed, oldest %s%s) - resumes at the next close" % (
                                     sym, prev[0], man.get("chunks_done", "?"), man.get("chunks_planned", "?"), n_owed,
                                     oldest or "-", "; " + str(man["error"])[:80] if man.get("error") else ""))
                    if oldest and oldest <= (datetime.strptime(day, "%Y-%m-%d").date()
                                             - timedelta(days=OPT_OWED_RED_DAYS)).isoformat():
                        reds.append("%s: option-candles still owes %s after the %s close (partial %s/%s): it falls out "
                                    "of capture_all's 12-day window soon" % (sym, oldest, prev[0],
                                                                            man.get("chunks_done", "?"),
                                                                            man.get("chunks_planned", "?")))
                elif status == "unreadable":
                    notes.append("%s: option-candles manifest %s unreadable - counted as a run" % (
                        sym, newest.rsplit("/", 1)[-1]))
        lines.append("%-5s daily  feed %s  full_1d %s  1d_eth %s  options %s" % (
            sym, "ok" if feed_ok else "MISSING", _d(full) if full else "none",
            eth_txt, opt_txt))
    return reds, notes, lines


def step_shadow(day, step, fleet_fn=None, map_fn=None, script=None, bars_fn=None, sleep_fn=None):
    since = "09:30" if step == "hunt" else "11:00"
    if script is None:
        with open(os.path.join(OTV5, "tools", "shadow_rule_status.py"), "rb") as fh:
            script = fh.read()
    retried = []                                                            # v1.7 MCHK.1
    recs, res = fan_out(_ship(script, "--day %s --since %s" % (day, since)), fleet_fn, map_fn,
                        retried=retried, sleep_fn=sleep_fn)
    reds, notes, lines = [], [], []
    for sym, err1, rc2 in retried:
        notes.append("%s: ssh rc 255 (%s) - retried once after %ds: %s" % (
            sym, err1, RETRY_PAUSE_S, "rc 255 again" if rc2 == 255 else "answered (rc %s)" % rc2))
    twice = {sym for sym, _e, rc2 in retried if rc2 == 255}
    tot = {"HUNT_OR_EM": collections.Counter(), "PARK_SMA50": collections.Counter()}
    rules, retired = rules_for(step, day)                                   # v1.10 MCHK.2
    seen_retired = collections.defaultdict(list)
    split = {"equity": collections.Counter(), "index": collections.Counter()}
    answered = 0
    for sym, st in recs:
        if st != "running":
            reds.append("%s: EC2 %s" % (sym, st))
            continue
        rc, out, err = res.get(sym, (255, "", "no answer"))
        s = _tagged(out, "SHADOW_STATUS")
        if s is None:
            reds.append("%s: no SHADOW_STATUS (rc %s %s)%s" % (sym, rc, (err or "").strip()[:60],
                                                             " after one retry" if sym in twice else ""))
            continue
        answered += 1
        for rule, v in s.get("rules", {}).items():
            if rule_retired(rule, day):                                     # v1.10 MCHK.2: read, never tested
                seen_retired[rule].append("%s %d/%d" % (sym, v.get("decisions", 0), v.get("rows", 0)))
                continue
            tot.setdefault(rule, collections.Counter()).update(v.get("mix", {}))
            if rule == "PARK_SMA50":
                split["index" if sym in INDEX else "equity"].update(v.get("mix", {}))
            if v.get("status") == "RED":
                reds.append("%s %s: %d decisions, %d rows, %d log lines" % (sym, rule, v.get("decisions", 0),
                                                                           v.get("rows", 0), v.get("log_lines", 0)))
            lines.append("%-5s %-10s %-5s dec %3d rows %3d log %3d %s" % (
                sym, rule, v.get("status"), v.get("decisions", 0), v.get("rows", 0), v.get("log_lines", 0),
                " ".join("%s=%d" % kv for kv in sorted(v.get("mix", {}).items())) or "-"))
        for e in s.get("errors", []):
            notes.append("%s: %s" % (sym, str(e)[:120]))
    if not answered:
        reds.append("no box answered")
    daily_red = []
    if step == "hunt":
        try:
            b_reds, b_notes, b_lines = (bars_fn or daily_bars_check)(day, [s for s, _st in recs])
        except Exception as exc:                                            # noqa: BLE001
            b_reds, b_notes, b_lines = ["daily candles check failed: %s: %s" % (type(exc).__name__, str(exc)[:120])], [], []
        reds += b_reds
        notes += b_notes
        lines += b_lines
        daily_red = b_reds
    for rule in sorted(seen_retired):
        notes.append("%s retired (%s, dtp r642 MCHK.2) - not tested; still reported by %d box(es), decisions/rows: %s"
                     % (rule, rule_retired(rule, day), len(seen_retired[rule]), ", ".join(seen_retired[rule])))
    for rule in rules:
        mix = tot.get(rule, collections.Counter())
        n = sum(mix.values())
        if n and mix.get("unknown", 0) == n:
            reds.append("%s: all %d rows unknown" % (rule, n))
    def fmt(rule):
        mix = tot.get(rule, collections.Counter())
        boxes = sum(1 for l in lines if (" %s " % rule) in l and " rows   0 " not in l)
        return "%s %d rows on %d box(es) (%s)" % (rule, sum(mix.values()), boxes,
                                                 " ".join("%s %d" % kv for kv in sorted(mix.items())) or "none yet")
    head = "MORNING CHECK %s %s: " % ("09:50" if step == "hunt" else "11:10", step)
    body = "; ".join(["%s retired (%s), not tested" % (r, rule_retired(r, day)) for r in retired]
                     + [fmt(r) for r in rules])
    if step == "hunt":
        body += " | daily candles %s" % ("RED %d" % len(daily_red) if daily_red else "ok")
    if step == "park" and "PARK_SMA50" in rules:
        body += " | PARK equity %s, index %s" % (
            " ".join("%s %d" % kv for kv in sorted(split["equity"].items())) or "-",
            " ".join("%s %d" % kv for kv in sorted(split["index"].items())) or "-")
    one = head + body + (" | RED: " + "; ".join(reds) if reds else "")
    return reds, notes, lines, one


def write_report(day, step, reds, notes, lines, one, report_dir=None):
    d = report_dir or REPORT_DIR
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, day + ".txt")
    with open(p, "a", encoding="utf-8") as fh:
        fh.write("\n== %s %s (%s ET) ==\n" % (day, step, now_et().strftime("%H:%M")))
        for l in lines:
            fh.write("  " + l + "\n")
        for r in reds:
            fh.write("  RED   " + r + "\n")
        for n in notes:
            fh.write("  note  " + n + "\n")
        fh.write(one + "\n")
    return p


def deliver(kind, text, post_fn=None, alive_fn=None, send_fn=None):
    """Through control's alert router when it is alive; straight to Telegram (notify.send, control's .env) when it is
    not - a dead router is exactly when this line must not sit in an outbox nobody drains. -> "router" | "direct"."""
    import alert_router
    alive_fn = alive_fn or alert_router.router_alive
    if alive_fn():
        (post_fn or alert_router.post_status)(kind, text)
        return "router"
    if send_fn is None:
        import notify
        send_fn = notify.send
    send_fn(("🔴 " if kind == "critical" else "") + text + " (sent direct: the alert router is not alive)")
    return "direct"


def main(argv=None, post_fn=None, trading_fn=None, route_alive_fn=None, send_fn=None, **inject):
    argv = list(sys.argv[1:] if argv is None else argv)
    def arg(name):
        return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else None
    dt = now_et()
    day = arg("--day") or dt.strftime("%Y-%m-%d")
    step = arg("--step") or pick_step(dt)
    if step not in STEPS:
        print("unknown step %r (wake | hunt | park)" % step)
        return 2
    if trading_fn is None:
        import market_calendar
        trading_fn = market_calendar.is_trading_day
    report_dir = inject.pop("report_dir", None)
    if not trading_fn(datetime.strptime(day, "%Y-%m-%d").date()):
        print("MORNING CHECK %s: %s is not a trading day - nothing checked" % (step, day))
        return 0
    try:
        if step == "wake":
            reds, notes, lines, one = step_wake(day, **inject)
        else:
            reds, notes, lines, one = step_shadow(day, step, **inject)
    except Exception as exc:                                                # noqa: BLE001
        reds, notes, lines = ["the check itself failed: %s: %s" % (type(exc).__name__, str(exc)[:160])], [], []
        one = "MORNING CHECK %s: COULD NOT RUN - %s" % (step, reds[0])
        failed = True
    else:
        failed = False
    for l in lines:
        print("  " + l)
    for r in reds:
        print("  RED   " + r)
    for n in notes:
        print("  note  " + n)
    try:
        write_report(day, step, reds, notes, lines, one, report_dir)
    except OSError as exc:
        print("  note  report not written: %s" % exc)
    if "--no-post" not in argv:
        deliver("critical" if reds else "info", one[:900], post_fn, route_alive_fn, send_fn)
    print(one)
    return 2 if failed else (1 if reds else 0)


if __name__ == "__main__":
    sys.exit(main())
