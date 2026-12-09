# day_trader_pro/orchestrator.py — v0.9.1
# v0.9.1 (2026-12-09) — dtp r607 / WAKE.2. THE PARITY READ WAITS FOR A BOX STILL BOOTING (REC-20261207-6). The parity
#   check runs the moment EC2 reports "running", which is BEFORE the box has booted: the bots start at 09:15:21-:33 ET
#   and the read went out at ~09:15:2x, one try with no retry, so the first box asked (AMZN, first in sorted order) or a
#   slow booter (NFLX 12-04, optionsbot up at 09:15:33 against 09:15:23 for the rest) read "no HEAD" although it was
#   on the right code (11-30, 12-01, 12-07 AMZN; 12-04 NFLX; the 09:19 morning check read 119a0a7 on all 9 on 12-07).
#   _fleet_parity now re-asks each box with no HEAD every PARITY_RETRY_EVERY_S (5 s) until PARITY_RETRY_S (90 s)
#   after the first pass, re-reading the fleet IPs for a box that had none; a box that answers on a retry is
#   confirmed; one that never answers is still a GAP, named with the wait: "no HEAD from: AMZN (after 90 s of
#   retries)". A box that did not reach running is not retried. Gate tests/check_wake_roster.py v1.1 W7c.
# v0.9.0 (2026-12-05) — dtp r599 / WAKE.1. NO FLOOR, NO DISCRETIONARY: EVERY TAGGED INSTANCE WAKES AND TRADES. The
#   operator, 2026-12-04 10:02 ET: "No floor. No discretionary. Every tagged instance wakes & trades." (REC-20261204-5,
#   his "Yes" ~10:30 ET.) (1) The wake set is instance_registry.roster(): the boxes tagged
#   config.FLEET_TAG_KEY=FLEET_TAG_VALUE (control refused by name, pins honoured), always. A discovery that raises or
#   returns nothing wakes the LAST KNOWN tagged set (data/last_tagged_fleet.json, written after every good discovery)
#   and pages the operator CRITICAL (tools/morning_check.deliver: the alert router when alive, else Telegram direct);
#   with no last known file it wakes config.UNIVERSE and pages. The ALWAYS_ON floor (SPX + QQQ) that a blind morning
#   used to wake is GONE - never a subset. If the EC2 name lookup also fails, the saved instance IDs are started. (2) A
#   tagged box outside config.UNIVERSE wakes and trades; it is named (warning only). (3) The wake page reads ONE
#   roster - "morning wake: 9 of 9 tagged boxes" - with no floor / discovered split, and the parity line counts every
#   woken box: a box that returned no HEAD is a GAP ("parity: 8 of 9 confirmed on <sha> (vs origin)" + "no HEAD
#   from: NFLX"), where it read 8/8. (4) The struck r431 functions _load_selection and _push_brief_flags, the
#   reporter-path fallbacks and _report_date_et are DELETED with selector.py, config.ALWAYS_ON, MAX_DISCRETIONARY and
#   the selection model setting; the stale prose went with them (git history keeps the record). Gates:
#   tests/check_wake_roster.py (NEW), check_no_brief_prior v1.1, check_orchestrator_doc v1.2, check_fleet_discovery v1.2.
# v0.8.3 (2026-11-22) — dtp r575 / HALF.2. THE HALF-DAY BANNER SAYS NO TRADING TODAY. The operator, 2026-11-22: "Yes,
#   just treat them as bank holidays. No trading." OTV5 r145 (HALF.1) opens nothing on a 13:00 half day; the boxes still
#   wake and record data. The banner's second line said exits would fire after the bell (true before OTV5 r268, stale
#   since); it now reads "No trading today: the bots open nothing (OTV5 r145). The boxes record data only." The wake is
#   unchanged. Gate tools/check_half_day_banner.py v1.2.
# v0.8.2 (2026-11-14) — dtp r559 / B5.6 (the 11-14 Saturday brief section 5 item 6). _fmt_score is DELETED: no
#   caller anywhere in dtp, OTV5, the units, the timers or the prompts. No behaviour change.
#   Gate tests/check_dead_defs_gone.py.
# v0.8.1 (2026-10-25) — (CTL.1) — THE PARITY LINE'S CONTROL TWIN IS `~/OTV5`. CONTROL_REPO defaulted to
#   `~/options-trader-v3`, which does not exist on control, so `_fleet_parity` never found a `.git`, never asked
#   origin, and every wake's parity line read "vs consensus" - a fleet uniformly behind origin read as 14/14 in step.
#   The fleet runs OTV5 (r508 OTV5_SINCE 2026-10-25) and control's checkout of it is ~/OTV5. DTP_CONTROL_REPO still
#   overrides.
# v0.8.0 (2026-09-26) — r431 / OPS.55. The morning path stopped delivering the brief's prior to the boxes (nothing on
#   a box read it since otv4 r152); the ack lost its rank column. Its two functions were struck, then deleted at r599.
# v0.7.0 (2026-09-24) — r423 / OPS.47. The wake became the boxes carrying the fleet tag (the operator: "if there's 15
#   in the instance map then wake 15, if there's 20 then wake 20"); config.UNIVERSE stopped gating the wake. Its
#   discovery-failure floor was removed at r599.
# v0.6.1 (2026-09-20) — r409 / DOC.27. The module prose stopped contradicting its changelog (gate check_orchestrator_doc).
# v0.6.0 (2026-09-07) — dtp r319 / DEP.12. The morning message carries a HALF DAY banner above the wake list
#   (Telegram-safe: no angle brackets, no ampersand - r290).
# v0.5.0 (2026-09-05) — dtp r287 / TZ.1 — the naive `today` here asked a UTC box and rolled at 20:00 ET
#   (19:00 in winter), so anything run after that silently asked for TOMORROW and came
#   back empty. It now goes through `ettime`, the one ET/UTC boundary.
# v0.4.0 (2026-07-30) — FLEET PARITY AT WAKE. One line in the morning ack saying whether the woken boxes are on the
#   code you think they are. Compares to ORIGIN via the control twin when present, else to fleet CONSENSUS. Reports
#   drift rather than pulling: an auto-pull at 09:15 deploys whatever sits on origin, unverified, fifteen minutes
#   before the open (the 07-28 continuation rewire took out the 07-29 open). r599: a box with no HEAD is a gap.
# v0.3.x / v0.2.x / v0.1.x (2026-07) — report-driven selection and its fallbacks; all removed (r423, r431, r599).
"""
Morning spool-up. Runs on the control server on a pre-market systemd timer
(dtp-morning.timer, ~09:15 ET) and wakes THE ROSTER so it is up and warming
its feed before the 09:30 open.

Flow:
  0. Master switch (control_state) — no-op if control is DISABLED.
  1. Trading-day gate (skip weekends/holidays) unless --no-gate.
  2. The roster (instance_registry.roster): every live EC2 instance tagged
     config.FLEET_TAG_KEY=config.FLEET_TAG_VALUE, except config.REPORTER_TAG
     which is refused BY NAME. Every tagged instance wakes and trades
     (the operator, 2026-12-04: "No floor. No discretionary."). A tagged box
     outside config.UNIVERSE wakes too and is named.
     If discovery raises or returns nothing: the LAST KNOWN tagged roster
     (data/last_tagged_fleet.json) wakes and the operator is paged CRITICAL;
     with no last known roster, config.UNIVERSE wakes and the operator is
     paged. Never a subset of the roster.
  3. Resolve to instance IDs and start them (unless --dry-run/--mock).
  4. Confirm they reach 'running'; page on any that don't.
  5. Telegram the morning wake (always sends; a silent failed morning is the
     worst outcome): "morning wake: N of M tagged boxes", the half-day banner,
     one line per box, and the parity line (every woken box counted; a box
     that returned no HEAD is a gap).

config.UNIVERSE is the REPORTING universe (the morning brief) and the last
resort when no roster has ever been seen; it never narrows the wake.

    dtp-morning.timer    ~09:15 ET   this file

CLI:
  python orchestrator.py --mock --no-gate     # full offline spool-up
  python orchestrator.py --dry-run --no-gate   # real reads, no start
  python orchestrator.py                       # scheduled morning run
"""

import argparse
import sys
import time as _time

import config
import os as _os
import control_state
import ec2ops
import instance_registry
import market_calendar
import notify
import ettime                                            # noqa: E402


# r599 / WAKE.1 — the CRITICAL page for a blind discovery. None = tools/morning_check.deliver (the alert router when
# it is alive, else Telegram direct); a gate injects its own (kind, text) callable.
PAGE_FN = None

_SOURCE_WORDS = {
    "tag": "tagged boxes",
    "last_known": "boxes from the LAST KNOWN tagged roster",
    "universe": "boxes from config.UNIVERSE (no tagged roster known)",
}


def _page_critical(text):
    """One CRITICAL line to the operator through the existing path. Never raises. -> how it went."""
    try:
        if PAGE_FN is not None:
            PAGE_FN("critical", text)
            return "injected"
        if getattr(config, "MOCK_AWS", False):
            notify.send("🔴 " + text)          # mock prints; a test runner captures
            return "mock"
        tools = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "tools")
        if tools not in sys.path:
            sys.path.insert(0, tools)
        import morning_check
        return morning_check.deliver("critical", text)
    except Exception as exc:                                   # noqa: BLE001
        try:
            notify.send(f"🔴 {text} (the router path failed: {type(exc).__name__})")
        except Exception:                                      # noqa: BLE001
            pass
        return "direct"


def _roster_page(roster, wake_list):
    """The CRITICAL text for a wake that is not the live tagged set ("" when it is)."""
    if roster["source"] == "tag":
        return ""
    names = " ".join(wake_list)
    if roster["source"] == "last_known":
        used = (f"waking the LAST KNOWN tagged roster: {len(wake_list)} boxes, saved {roster['saved_at']} "
                f"({names})")
    else:
        used = f"there is no last known roster, so waking config.UNIVERSE: {len(wake_list)} boxes ({names})"
    return (f"CRITICAL morning wake: fleet discovery by tag {config.FLEET_TAG_KEY}={config.FLEET_TAG_VALUE} "
            f"{roster['why']}; {used}. A box tagged since then is NOT woken - check EC2 and the tags.")


def _resolve(wake_list, roster):
    """-> (resolved {sym: iid}, missing [sym]). The EC2 name lookup first (as always); if it raises, the instance IDs
    the roster carries (the tag records, or the last known file's saved IDs)."""
    try:
        return instance_registry.resolve(wake_list)
    except Exception as exc:                                   # noqa: BLE001
        print(f"  ⚠️ instance lookup FAILED ({type(exc).__name__}) — using the roster's saved instance IDs")
        fleet = roster.get("fleet") or {}
        resolved = {s: fleet[s]["instance_id"] for s in wake_list
                    if (fleet.get(s) or {}).get("instance_id")}
        return resolved, [s for s in wake_list if s not in resolved]


def run(dry_run=False, gate=True):
    # 0. Master switch
    if not control_state.is_enabled():
        print("Control is DISABLED — orchestrator no-op. "
              "(python control_state.py enable to turn on)")
        return 0

    # 1. Trading-day gate
    if gate and not market_calendar.is_trading_day():
        print("Not a trading day; nothing to do.")
        return 0

    # 2. THE ROSTER (r599 / WAKE.1). The operator, 2026-12-04: "No floor. No discretionary. Every tagged instance
    #    wakes & trades." The tag is the roster; a blind discovery wakes the last roster it saw (else
    #    config.UNIVERSE) and pages CRITICAL. Never a subset.
    roster = instance_registry.roster()
    wake_list = sorted(roster["fleet"])
    source = roster["source"]
    if source == "tag":
        print(f"  fleet discovered by tag "
              f"{config.FLEET_TAG_KEY}={config.FLEET_TAG_VALUE}: "
              f"{len(wake_list)} box(es)")
    else:
        print(f"  ⚠️ {instance_registry.roster_note(roster)}")
    unlisted = [s for s in wake_list if s not in config.UNIVERSE]
    if unlisted:
        # A tagged box outside the reporting UNIVERSE wakes and trades (r599); it is named because the brief
        # will not cover it until UNIVERSE follows the tags.
        print(f"  ⚠️ tagged and woken but NOT in the reporting UNIVERSE: "
              f"{' '.join(unlisted)}")
    print(f"Wake list ({len(wake_list)}): {wake_list}")
    page = _roster_page(roster, wake_list)
    if page:
        print(f"  paging: {_page_critical(page)}")

    # 3. Resolve to instance IDs
    resolved, missing = _resolve(wake_list, roster)
    if missing:
        notify.send("⚠️ *day_trader_pro* could not resolve instances for: "
                    f"{', '.join(missing)}. Check tags / run reconcile.")

    # 4. Start
    ids = list(resolved.values())
    if dry_run:
        print(f"[DRY-RUN] would start {len(ids)} instance(s): {resolved}")
        reached = {i: True for i in ids}
    else:
        ec2ops.start(ids)
        reached = ec2ops.wait_state(ids, "running")

    not_running = [iid for iid, ok in reached.items() if not ok]

    # 4c. v0.4.0 — fleet/origin parity, reported not enforced (see _fleet_parity)
    _parity = ""
    try:
        _parity = _fleet_parity(resolved, reached)
    except Exception as _pe:                       # noqa: BLE001
        _parity = f"  parity: check failed ({type(_pe).__name__})"
    print(_parity)

    # 5. Morning ack (always sends). The parity line rides ALONG WITH IT rather
    #    than only to stdout — under systemd stdout is journald, i.e. invisible
    #    unless someone goes looking, which defeats the point of the check.
    _ack = _format_ack(wake_list, source, resolved, missing, reached, dry_run, unlisted)
    if _parity:
        _ack = f"{_ack}\n{_parity.strip()}"
    notify.send(_ack)

    if not_running:
        notify.send("🚨 *day_trader_pro* these instances did NOT reach running "
                    f"within {config.START_CONFIRM_TIMEOUT}s: {not_running}")
        return 1
    return 0


BOX_REPO = _os.environ.get("DTP_BOX_REPO", "options-trader")   # box-side checkout
# r607 / WAKE.2: how long the parity read keeps re-asking a box that gave no HEAD
# (the boxes finish booting 5-20 s after EC2 says "running"), and how often.
PARITY_RETRY_S = 90
PARITY_RETRY_EVERY_S = 5
_sleep = _time.sleep                                     # seams for the gate
_now = _time.monotonic
CONTROL_REPO = _os.environ.get("DTP_CONTROL_REPO",
                               "~/OTV5")                         # control-side twin (CTL.1: was the absent v3)


def _fleet_parity(resolved, reached):
    """v0.4.0 — one line telling you whether the boxes that will trade today are
    on the code you think they are.

    WHY: nothing surfaced fleet/origin drift at wake time. A box quietly left
    behind a deploy would trade all session on old code and say nothing.

    WHY NOT AUTO-PULL AT WAKE: a pull at 09:15 deploys whatever happens to sit
    on origin, unverified, fifteen minutes before the open. That is exactly how
    the 07-28 continuation rewire took out the 07-29 open. Report drift; let the
    deploy stay deliberate.

    r599 / WAKE.1 — EVERY WOKEN BOX IS COUNTED. The denominator is every box the
    wake resolved; a box that returned no HEAD (or did not reach running) is a
    GAP, named, never dropped from the count: "parity: 8 of 9 confirmed on
    <sha> (vs origin)" + "no HEAD from: NFLX". It read "8/8" on 2026-12-04.
    r607 / WAKE.2 — A BOX STILL BOOTING IS RE-ASKED. EC2 says "running" 5-20 s
    before the box answers ssh; a box with no HEAD is re-asked every
    PARITY_RETRY_EVERY_S until PARITY_RETRY_S, and only then named a gap
    ("no HEAD from: AMZN (after 90 s of retries)"). AMZN read "no HEAD" on
    11-30, 12-01 and 12-07 (first in sorted order) while on the right code.
    Never raises, never blocks the wake — informational.
    """
    if getattr(config, "MOCK_AWS", False):
        return "  [mock] parity check skipped (no SSH)"
    try:
        import ssh_util
        import fleet
        ip_by_sym = {s: ip for s, ip, st in fleet.get_fleet()
                     if st == "running" and ip}
    except Exception as exc:                       # noqa: BLE001
        return f"  parity: UNAVAILABLE ({type(exc).__name__})"

    total = len(resolved)
    heads, no_head, down = {}, [], []

    def _read(sym):
        ip = ip_by_sym.get(sym)
        if not ip:
            return None
        try:
            rc, out, _ = ssh_util.ssh_run(
                ip, f"git -C ~/{BOX_REPO} rev-parse HEAD", timeout=10)
            h = (out or "").strip()
            if rc == 0 and len(h) >= 7:
                return h[:7]
        except Exception:                          # noqa: BLE001
            pass
        return None

    for sym, iid in sorted(resolved.items()):
        if not reached.get(iid):
            down.append(sym)
            continue
        h = _read(sym)
        if h:
            heads[sym] = h
        else:
            no_head.append(sym)

    # r607 / WAKE.2 — "running" is not "booted". A box asked in its first seconds
    # refuses ssh; re-ask the boxes with no HEAD until the window closes.
    waited = False
    if no_head and PARITY_RETRY_S > 0:
        waited = True
        deadline = _now() + PARITY_RETRY_S
        while no_head and _now() < deadline:
            _sleep(min(PARITY_RETRY_EVERY_S, max(0.0, deadline - _now())))
            if any(s not in ip_by_sym for s in no_head):
                try:
                    ip_by_sym.update({s: ip for s, ip, st in fleet.get_fleet()
                                      if st == "running" and ip})
                except Exception:                  # noqa: BLE001
                    pass
            for sym in list(no_head):
                if _now() >= deadline:
                    break
                h = _read(sym)
                if h:
                    heads[sym] = h
                    no_head.remove(sym)

    def _gaps():
        g = ""
        if no_head:
            g += f"\n  \u26a0 no HEAD from: {', '.join(sorted(no_head))}"
            if waited:
                g += f" (after {PARITY_RETRY_S} s of retries)"
        if down:
            g += f"\n  \u26a0 not running: {', '.join(sorted(down))}"
        return g

    if not heads:
        return f"  parity: 0 of {total} confirmed (no box answered)" + _gaps()

    # Expected = origin, when the control twin can tell us. Falls back to fleet
    # CONSENSUS, which still catches an odd box out even with no control repo.
    expected, basis = None, "consensus"
    ctl = _os.path.expanduser(CONTROL_REPO)
    if _os.path.isdir(_os.path.join(ctl, ".git")):
        try:
            import subprocess
            r = subprocess.run(["git", "-C", ctl, "ls-remote", "origin", "HEAD"],
                               capture_output=True, text=True, timeout=15)
            if r.returncode == 0 and r.stdout.strip():
                expected, basis = r.stdout.split()[0][:7], "origin"
        except Exception:                          # noqa: BLE001
            pass                                   # offline: consensus still works
    if expected is None:
        from collections import Counter
        expected = Counter(heads.values()).most_common(1)[0][0]

    agree = [s for s, h in heads.items() if h == expected]
    drift = {s: h for s, h in heads.items() if h != expected}
    line = f"  parity: {len(agree)} of {total} confirmed on {expected} (vs {basis})"
    if drift:
        line += ("\n  \u26a0 BEHIND/AHEAD: "
                 + ", ".join(f"{s}({h})" for s, h in sorted(drift.items())))
    return line + _gaps()


def _short(iid):
    return iid[-5:] if iid else "?????"


def _format_ack(wake_list, source, resolved, missing, reached, dry_run, unlisted=()):
    """Per-server morning message: what woke, and whether it came up.

    r599 / WAKE.1 — ONE ROSTER. The title counts the boxes that came up against the roster: "morning wake: 9 of 9
    tagged boxes" (dry run: resolved). A wake from the last known roster or from config.UNIVERSE says so in the
    title (the CRITICAL page went separately). No floor / discovered split: there is no floor.
    """
    verb = "Would wake" if dry_run else "Woke"
    if dry_run:
        up = sum(1 for s in wake_list if s in resolved)
    else:
        up = sum(1 for s in wake_list if s in resolved and reached.get(resolved[s]))
    what = _SOURCE_WORDS.get(source, "boxes")
    lines = [f"*day_trader_pro — morning wake: {up} of {len(wake_list)} {what}*"]
    if dry_run:
        lines.append("_(dry run — nothing was actually started)_")
    # ── HALF-DAY BANNER (r319 / DEP.12) ────────────────────────────────────
    # Operator, 2026-09-07: a banner ABOVE the symbols list. It sits here,
    # before the wake list, so it is the first thing under the title.
    # 🔴 IT INFORMS; IT CHANGES NOTHING HERE. v0.8.3 (dtp r575): a 13:00 half
    # day is a non-trading day by the operator's ruling (2026-11-22: "Yes, just
    # treat them as bank holidays. No trading."); OTV5 r145 (HALF.1) refuses every
    # opening all session, so the boxes wake and record data only. The old
    # second line (exits fire after the bell, DEP.12) went stale at OTV5 r268.
    # ⚠️ TELEGRAM-SAFE: no angle brackets and no ampersand. r290 cost a day to
    # a single "<" in a sent message.
    if market_calendar.is_half_day():
        lines.append("⚠️ *HALF DAY — the market closes 13:00 ET.*")
        lines.append("_No trading today: the bots open nothing (OTV5 r145). "
                     "The boxes record data only._")
    lines.append(f"*{verb} {len(resolved)} server(s):*")

    for s in wake_list:
        if s not in resolved:
            continue
        iid = resolved[s]
        mark = "•" if dry_run else ("✅" if reached.get(iid) else "🚨")
        tag = " [not in UNIVERSE]" if s in unlisted else ""
        lines.append(f"  {mark} {s}{tag} `{_short(iid)}`")

    if missing:
        lines.append(f"⚠️ Unresolved (no live instance): {', '.join(missing)}")
    return "\n".join(lines)


def main(argv):
    p = argparse.ArgumentParser(description="day_trader_pro morning spool-up (every tagged box)")
    p.add_argument("--mock", action="store_true",
                   help="force full offline mock (AWS+Telegram)")
    p.add_argument("--dry-run", action="store_true",
                   help="real reads, but do not start instances")
    p.add_argument("--no-gate", action="store_true",
                   help="skip the trading-day gate")
    args = p.parse_args(argv[1:])

    if args.mock:
        config.set_mock(True)

    return run(dry_run=args.dry_run, gate=not args.no_gate)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
