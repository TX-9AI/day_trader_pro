#!/usr/bin/env python3
"""
day_trader_pro/tools/fleet_power_audit.py  v1.3

v1.3  2026-12-21  dtp r618 / BOX.10 (the operator 2026-12-21: "page me when a box
      fails to shut down"). THIS AUDIT IS THE OFF-BOX VANTAGE POINT BOX.10 ASKED
      FOR: the box's midnight_halt cannot prove its own halt (a zero from
      `shutdown -h now` only means it was scheduled), EC2's state can. The audit
      already paged a box up outside the window, but every hour (up to nine pages
      a night for one box), through Telegram direct instead of the router, and
      its non-zero exit made the :43 stall check push "dtp-power-audit.service
      failed" for the same box again. Now, under --notify only:
        - ONE PAGE PER BOX PER INCIDENT. An incident is (instance id, EC2 launch
          time); logs/power_paged.json remembers what was paged; a box seen
          stopped (an early shutdown, the halt working) clears its entry, so it
          never pages and its next unexpected run is a new incident.
        - EVENT-DRIVEN, NEVER ON SILENCE: only a box EC2 reports RUNNING pages.
          No "the halt did not report" alarm exists.
        - EXCUSED (silent, not recorded, so the next run decides): 09:15-16:30 ET
          on weekdays (as before); a box acked for today (study dispatch,
          fleet_backtest, --ack; as before); every box while
          /tmp/claude-fleet.lock is held (the close, a bake or wake, the study
          dispatcher's wake / release); 00:00-00:15 ET (the midnight halt may
          still be stopping the box).
        - After midnight the line says what failed: "still running past the
          00:00 ET midnight halt".
        - EC2 unreadable: one "cannot read fleet state" page per night (the
          night of a 00:20 run is the evening before), never per box, and no
          box is ever paged on a failed read.
        - Delivery through control's alert router when it is alive, Telegram
          direct when not (morning_check.deliver, as the live check does).
        - Exit code: 0 once the page is delivered or was already sent; 1 only
          when a page could not be delivered (the stall check then carries it).
          Without --notify nothing changes: rc 1 on a flagged box, no state.
      dtp-power-audit.timer: 00..08:05 becomes 00:20 + 01..08:05 (the operator
      reinstalls it: tools/install_power_audit.sh). Gate tests/check_halt_watch.py.

v1.2  2026-11-08  dtp r530 / OPS.76 — A BOX THAT STOPPED ITSELF IS RECORDED AS
      ITS OWN CLASS. 2026-11-08 00:00 ET QQQ's midnight backstop powered it
      off from inside the OS; nothing went through ec2ops.stop(), so the
      ledger still ended in START and "who left it that way" had no answer.
      Every run now reads EC2's own stop reason for each STOPPED box whose
      ledger still ends in START and appends one row: HALT (the box shut
      itself down - StateReason Client.InstanceInitiatedShutdown, e.g. the
      midnight backstop) or XSTOP (stopped outside ec2ops - the console,
      another identity), timed by EC2's transition time. Written once: the
      next run sees the HALT/XSTOP as the last event and writes nothing.

v1.1  2026-09-25  r425 / OPS.49 — SELF-EXPIRING ACKNOWLEDGEMENTS, so a box that
      is up ON PURPOSE stops nagging without anyone muting the watcher.
      🔴 BUILT THE NIGHT v1.0 SHIPPED, because v1.0's first real run flagged two
      brand-new boxes the operator had just attached deliberately and would have
      repeated it hourly until 08:00 ET. An alert that fires ~12 times for a
      known-good condition is how a true alert gets ignored — §17, and the whole
      reason ALERT_SPEC exists in this repo.
      🔑 AN ACK IS DATED AND DIES BY ITSELF. It covers one ET day, so the
      quietening is never permanent and nobody has to remember to undo it; an
      expired ack is IGNORED AND SAID OUT LOUD rather than silently dropped,
      because "why did this stop alerting" must always have an answer on screen.

v1.0  2026-09-24  r424 / OPS.48 — WHO IS STILL UP, AND WHO LEFT THEM THAT WAY.

  🔴 THIS IS THE HALF THAT WOULD HAVE CAUGHT THE INCIDENT. On 2026-09-24 an
  agent woke SPX for a one-minute diagnostic, ran four commands against it and
  moved on; the box sat running for 2h40m after the conductor had already
  closed the day, and nothing anywhere noticed. The ledger in ec2ops answers
  "who started it" AFTER someone thinks to ask. This answers "is anything up
  that should not be" WITHOUT anyone asking, which is the difference between a
  record and a control.

  🔑 THE RULE IT ENFORCES: a box woken outside the conductor's cycle is the
  responsibility of whoever woke it, and stays visible until it is stopped.

  ⚠️ §0.5 — IT NAMES WHAT IT CANNOT SEE. The ledger only records power changes
  that went through ec2ops. A box started from the AWS console, from another
  identity, or by anything that never imported ec2ops leaves NO row, and this
  tool says so explicitly rather than reporting a confident "started by:
  unknown". An audit that cannot distinguish "nobody started it" from "I cannot
  see who started it" is the plausible-silence class this repo keeps paying for.

Exit codes:  0 = nothing running out of window   1 = orphan(s) found
"""
import argparse
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import config          # noqa: E402
import ec2ops          # noqa: E402

try:
    import ettime      # noqa: E402
except Exception:      # noqa: BLE001
    ettime = None

# The conductor closes the day at 16:05 ET. Anything still up well after that,
# on a day the fleet was meant to be down, is what we are hunting.
RTH_OPEN_MIN = 9 * 60 + 15      # 09:15 ET — the orchestrator's wake
RTH_DONE_MIN = 16 * 60 + 30     # 16:30 ET — conductor has had time to finish

ACK_PATH = os.environ.get(
    "OT_POWER_ACK", os.path.join(ROOT, "logs", "power_ack.txt"))

# r618 / BOX.10 — one page per box per incident, remembered here (written under --notify only).
PAGED_PATH = os.environ.get(
    "OT_POWER_PAGED", os.path.join(ROOT, "logs", "power_paged.json"))
# A held fleet lock means the close, a bake or wake, or the study dispatcher is
# moving boxes right now: nothing is paged while it is held; the next run decides.
EXCUSE_LOCKS = ("/tmp/claude-fleet.lock",)
PROC_LOCKS = "/proc/locks"
# The box's midnight_halt fires at 00:00 ET; until 00:15 its shutdown may still be
# in progress, so a box seen running then is left to the 00:20 run.
HALT_MIN = 0
HALT_GRACE_END_MIN = 15

ROW = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) ET\s+"
    r"(?P<action>START|STOP|HALT|XSTOP)(?P<mock>\s+MOCK)?\s+(?P<ids>\S+)\s+"
    r"caller=(?P<caller>\S+)\s+pid=(?P<pid>\d+)\s+argv=(?P<argv>.*)$")


def _now_et():
    if ettime is not None:
        return ettime.now_et()
    import datetime
    from zoneinfo import ZoneInfo
    return datetime.datetime.now(ZoneInfo("America/New_York"))


def read_acks(path, today):
    """-> ({symbol: reason} live today, [(symbol, day) expired]).

    Format, one per line:  SYMBOL  YYYY-MM-DD  free-text reason
    ⚠️ An ack for a PAST day is not silently discarded — it is returned so the
    audit can say it lapsed. A suppression that vanishes without a word is the
    same failure as an alert that never fires.
    """
    live, expired = {}, []
    if not os.path.exists(path):
        return live, expired
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split(None, 2)
            if len(parts) < 2:
                continue
            sym, day = parts[0].upper(), parts[1]
            reason = parts[2] if len(parts) > 2 else ""
            if day >= today:
                live[sym] = f"{day} {reason}".strip()
            else:
                expired.append((sym, day))
    return live, expired


def read_ledger(path):
    """-> {instance_id: [rows]} newest last. Missing file is NOT an error."""
    by_id = {}
    if not os.path.exists(path):
        return by_id, False
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = ROW.match(line.strip())
            if not m:
                continue
            for iid in m.group("ids").split(","):
                by_id.setdefault(iid, []).append(m.groupdict())
    return by_id, True


def last_power_event(rows):
    """The most recent START with no STOP after it, else None."""
    if not rows:
        return None
    last = rows[-1]
    return last if last["action"] == "START" else None


def record_unseen_stops(fleet, ledger, path):
    """For each STOPPED box whose ledger's last row is a START, append EC2's stop as a HALT or
    XSTOP row (ec2ops.record_observed_stop) and return [(sym, iid, class, code, when_et)].
    A box with no ledger rows, or whose last row is already a stop of any class, is left alone,
    so a row is written once and a box never stopped through the ledger is not invented into it."""
    out = []
    for sym in sorted(fleet):
        r = fleet[sym]
        if not isinstance(r, dict) or r.get("state") != "stopped":
            continue
        iid = r.get("instance_id", "")
        rows = ledger.get(iid, [])
        if not rows or rows[-1]["action"] != "START":
            continue
        code = r.get("state_reason_code", "")
        reason = r.get("state_transition_reason", "")
        cls = ec2ops.record_observed_stop(path, iid, code, reason, "fleet_power_audit")
        out.append((sym, iid, cls, code, ec2ops.transition_time_et(reason)))
    return out


def held_locks(paths=None, proc_locks=None):
    """-> [path] of EXCUSE_LOCKS some process holds now (read from /proc/locks; never takes a lock)."""
    try:
        from control_watch import lock_holders
    except Exception:                                          # noqa: BLE001
        return []
    out = []
    for p in (EXCUSE_LOCKS if paths is None else paths):
        try:
            if lock_holders(p, proc_locks or PROC_LOCKS):
                out.append(p)
        except Exception:                                      # noqa: BLE001
            pass
    return out


def night_of(now):
    """The ET evening a run belongs to: 17:05 and the 00:20 after it are one night."""
    return f"{(now - datetime.timedelta(hours=12)):%Y-%m-%d}"


def load_paged(path):
    try:
        with open(path, encoding="utf-8") as fh:
            st = json.load(fh)
        if isinstance(st, dict):
            st.setdefault("paged", {})
            return st
    except (OSError, ValueError):
        pass
    return {"paged": {}, "unreadable_night": ""}


def save_paged(path, st):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(st, fh, indent=1, sort_keys=True)
    os.replace(tmp, path)


def page(text, deliver_fn=None):
    """One critical line to the operator -> True when it was handed on. Through control's alert router when it is
    alive, else Telegram direct (morning_check.deliver). Under the notify capture switch (DTP_NOTIFY_CAPTURE=1, a
    tests/ script) it is captured by notify.send and reaches nobody, never the router's live outbox."""
    try:
        if deliver_fn is not None:
            deliver_fn("critical", text)
            return True
        import notify
        if notify._in_test():
            return bool(notify.send(text))
        import morning_check
        morning_check.deliver("critical", text)
        return True
    except Exception as exc:                                   # noqa: BLE001
        print(f"  \u26a0\ufe0f page failed ({type(exc).__name__}: {exc}) "
              f"\u2014 the finding above still stands")
        return False


def main(argv=None, deliver_fn=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--log", default=ec2ops.POWER_LOG, help="power ledger path")
    ap.add_argument("--quiet", action="store_true",
                    help="print only when something is wrong (timer-friendly)")
    ap.add_argument("--in-window-ok", action="store_true",
                    help="treat 09:15-16:30 ET as expected-up (default)")
    ap.add_argument("--notify", action="store_true",
                    help="send a Telegram alert when a box is up out of window")
    ap.add_argument("--ack", metavar="SYM[,SYM]",
                    help="acknowledge boxes as intentionally up FOR TODAY (ET)")
    ap.add_argument("--ack-reason", default="", help="why, recorded with --ack")
    ap.add_argument("--ack-file", default=ACK_PATH, help="acknowledgement file")
    ap.add_argument("--paged-file", default=PAGED_PATH,
                    help="incidents already paged (read and written under --notify only)")
    a = ap.parse_args(argv)

    now = _now_et()
    today = f"{now:%Y-%m-%d}"

    if a.ack:
        d = os.path.dirname(a.ack_file)
        if d:
            os.makedirs(d, exist_ok=True)
        with open(a.ack_file, "a", encoding="utf-8") as fh:
            for sym in [x.strip().upper() for x in a.ack.split(",") if x.strip()]:
                fh.write(f"{sym} {today} {a.ack_reason}\n".rstrip() + "\n")
                print(f"  acknowledged {sym} for {today} ET"
                      + (f" — {a.ack_reason}" if a.ack_reason else ""))
        print("  (acks cover ONE ET day and expire by themselves)")
        return 0

    minutes = now.hour * 60 + now.minute
    weekday = now.weekday() < 5
    in_window = weekday and RTH_OPEN_MIN <= minutes <= RTH_DONE_MIN

    config.MOCK_AWS = False
    try:
        fleet = ec2ops.describe_by_tag()
    except Exception as exc:                                   # noqa: BLE001
        # r618 / BOX.10 — A FAILED READ IS NOT A BOX THAT FAILED TO STOP. Nothing
        # is paged per box; under --notify one "cannot read" line per night.
        why = f"{type(exc).__name__}: {str(exc)[:160]}"
        print(f"fleet power audit — {now:%Y-%m-%d %H:%M} ET: CANNOT READ FLEET STATE ({why})")
        if not a.notify:
            return 2
        st = load_paged(a.paged_file)
        night = night_of(now)
        if st.get("unreadable_night") == night:
            print(f"  already said once for the night of {night}")
            return 0
        ok = page(f"\u26a0\ufe0f FLEET POWER — cannot read EC2 state ({now:%H:%M} ET): "
                  f"{why}. Whether a box failed to shut down is UNKNOWN until a read works; "
                  f"said once for the night of {night}.", deliver_fn)
        if ok:
            st["unreadable_night"] = night
            save_paged(a.paged_file, st)
            return 0
        return 1
    running = {s: r for s, r in fleet.items()
               if isinstance(r, dict) and r.get("state") == "running"}

    ledger, ledger_exists = read_ledger(a.log)
    acks, expired = read_acks(a.ack_file, today)
    if a.notify:
        clear_stopped(a.paged_file, fleet)

    # r530 / OPS.76 — a STOPPED box whose ledger still ends in START was stopped
    # by something other than ec2ops. EC2 says what; record it once, as its own class.
    observed = record_unseen_stops(fleet, ledger, a.log)

    # r618 / BOX.10 — a held fleet lock (the close, a bake or wake, the study
    # dispatcher) excuses every box for this run; the next run decides. A paging
    # decision only (--notify): the hand-run report is unchanged.
    locks = held_locks() if (a.notify and not in_window) else []
    orphans, unexplained, acked, lock_excused = [], [], [], []
    for sym in sorted(running):
        iid = running[sym].get("instance_id", "")
        ev = last_power_event(ledger.get(iid, []))
        if in_window:
            continue                      # expected up; nothing to say
        if sym in acks:
            acked.append((sym, acks[sym]))
            continue
        if locks:
            lock_excused.append(sym)
            continue
        if ev is None:
            unexplained.append((sym, iid))
        else:
            orphans.append((sym, iid, ev))

    # 🔴 `orphans or unexplained` WAS WRONG AND UNDERCOUNTED. Python's `or`
    # returns the FIRST TRUTHY OPERAND, so with 1 orphan and 1 unexplained box
    # this reported "1 box(es)" while printing two — a number that is correct
    # about the wrong object, which is OPS.43's exact shape and the hardest
    # kind to catch because nothing about it reads as broken.
    bad = orphans + unexplained
    if a.quiet and not bad and not observed:
        return 0

    print(f"fleet power audit — {now:%Y-%m-%d %H:%M} ET "
          f"({'INSIDE' if in_window else 'OUTSIDE'} the 09:15-16:30 ET window)")
    print(f"  fleet {len(fleet)} box(es) · running {len(running)}"
          + (f" · {', '.join(sorted(running))}" if running else ""))
    if not ledger_exists:
        print(f"  ⚠️  no ledger at {a.log} — it is written on the first power "
              f"change through ec2ops; nothing here is attributable yet")

    for sym, iid, cls, code, when in observed:
        what = ("SELF-HALTED: the box shut itself down (e.g. the midnight backstop)"
                if cls == ec2ops.SELF_HALT else
                f"STOPPED OUTSIDE ec2ops (console or another identity; EC2 code {code or 'none'})")
        print(f"  \u2139\ufe0f  {sym} ({iid}) {what} at {when or 'an unknown time'} ET "
              f"\u2014 recorded as {cls} in the ledger")
    for sym, why in acked:
        print(f"  \u2713 {sym} running, ACKNOWLEDGED for today ({why})")
    if lock_excused:
        print(f"  \u2713 {', '.join(lock_excused)} running while {', '.join(locks)} is held "
              f"(the close, a bake or wake, or the study dispatcher) \u2014 the next run decides")
    for sym, day in expired:
        print(f"  \u26a0\ufe0f  ack for {sym} LAPSED on {day} — it covers one ET "
              f"day and is no longer suppressing anything")

    if in_window:
        print("  inside the trading window — running boxes are expected")
        return 0

    for sym, iid, ev in orphans:
        print(f"  🔴 {sym} ({iid}) STILL RUNNING, no stop since it was woken")
        print(f"       started {ev['ts']} ET by caller={ev['caller']} "
              f"pid={ev['pid']}")
        print(f"       argv: {ev['argv'][:140]}")
    for sym, iid in unexplained:
        print(f"  🔴 {sym} ({iid}) STILL RUNNING — and NOT IN THE LEDGER.")
        print("       Nothing that went through ec2ops started it: an AWS "
              "console start, another identity, or a path that bypasses the")
        print("       chokepoint. This is a gap in what the ledger can see, "
              "not proof that nobody started it.")

    if bad:
        print(f"\n  {len(bad)} box(es) running outside the window. Stop them, or "
              f"record why they are up.")
        if a.notify:
            # 🔑 A WATCHER, NOT A STATUS SCREEN. r422 built a footprint report
            # and DROPPED it for exactly this reason: a report you must
            # remember to open is the wrong shape for a failure that gives no
            # warning. The same logic that made the crash-loop sentinel push to
            # the phone applies here.
            # 🔴 A TEST OF AN ALERT PATH MUST NEVER REACH A REAL PHONE (2026-09-24:
            # a heredoc sent a live Telegram). page() honours DTP_NOTIFY_CAPTURE=1.
            return notify_incidents(a, now, minutes, fleet, orphans, unexplained, deliver_fn)
        return 1
    print("  nothing running outside the window")
    return 0


def missed_halt(now, minutes, rec, ev):
    """True when this run is after midnight (before the 09:15 wake) and the box has been up since before today's
    00:00 ET, i.e. the midnight halt should have stopped it. A box woken after midnight is not called a halt failure."""
    if minutes >= RTH_OPEN_MIN:
        return False
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    lt = (rec or {}).get("launch_time") or ""
    if lt:
        try:
            t = datetime.datetime.fromisoformat(lt.replace("Z", "+00:00"))
            if t.tzinfo is not None:
                return t < midnight
        except ValueError:
            pass
    if ev is not None:
        return ev["ts"] < f"{midnight:%Y-%m-%d %H:%M:%S}"
    return True                       # no start time at all: it was up at midnight as far as anything can tell


def clear_stopped(path, fleet):
    """A box seen stopped ends its incident (an early shutdown or a working halt pages nothing, ever). Writes only
    when an entry is removed."""
    st = load_paged(path)
    paged = st.setdefault("paged", {})
    gone = [r.get("instance_id", "") for r in fleet.values()
            if isinstance(r, dict) and r.get("state") == "stopped" and r.get("instance_id", "") in paged]
    for iid in gone:
        paged.pop(iid, None)
    if gone:
        save_paged(path, st)


def notify_incidents(a, now, minutes, fleet, orphans, unexplained, deliver_fn=None):
    """r618 / BOX.10 — page each flagged box ONCE per incident (instance id + EC2 launch time). -> exit code:
    0 when every new incident was delivered (or none was new), 1 when a page could not be delivered."""
    st = load_paged(a.paged_file)
    paged = st.setdefault("paged", {})
    flagged = [(sym, iid, ev) for sym, iid, ev in orphans] + [(sym, iid, None) for sym, iid in unexplained]
    new = []
    for sym, iid, ev in flagged:
        key = (fleet.get(sym) or {}).get("launch_time") or (ev["ts"] if ev else "") or "unledgered"
        if paged.get(iid) != key:
            new.append((sym, iid, ev, key))
    if HALT_MIN <= minutes < HALT_GRACE_END_MIN and new:
        print(f"  {now:%H:%M} ET: the midnight halt may still be stopping "
              f"{', '.join(x[0] for x in new)} \u2014 the 00:20 run decides; nothing paged")
        save_paged(a.paged_file, st)
        return 0
    if not new:
        if flagged:
            print("  already paged for this incident \u2014 not paged again")
        save_paged(a.paged_file, st)
        return 0
    halted = [x for x in new if missed_halt(now, minutes, fleet.get(x[0]) or {}, x[2])]
    head = (f"\U0001F534 FLEET POWER \u2014 {len(halted)} box(es) FAILED TO SHUT DOWN at the 00:00 ET "
            f"midnight halt ({now:%H:%M} ET)" if halted else
            f"\U0001F534 FLEET POWER \u2014 {len(new)} box(es) up outside the window ({now:%H:%M} ET)")
    if halted and len(halted) < len(new):
        head += f"; {len(new) - len(halted)} more up outside the window"
    lines = [head]
    for x in new:
        sym, iid, ev, key = x
        tag = " \u2014 STILL RUNNING PAST THE MIDNIGHT HALT" if x in halted else ""
        if ev is not None:
            lines.append(f"\u2022 {sym} woken {ev['ts']} ET by {ev['caller']} \u2014 never stopped{tag}")
        else:
            lines.append(f"\u2022 {sym} running, NOT in the ledger "
                         f"(console start or a path that bypasses ec2ops){tag}")
    lines.append(("The halt failed, was held (HOLD flag) or never ran; the box bills until it is stopped. "
                  if halted else "") + "Stop them, or record why they are up. One page per box until it stops.")
    if not page("\n".join(lines), deliver_fn):
        save_paged(a.paged_file, st)
        return 1
    for sym, iid, ev, key in new:
        paged[iid] = key
    save_paged(a.paged_file, st)
    print("  \u2705 paged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
