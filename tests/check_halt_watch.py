#!/usr/bin/env python3
"""
day_trader_pro/tests/check_halt_watch.py  v1.0
v1.0  2026-12-21  dtp r618 / BOX.10 (the operator 2026-12-21: "page me when a box fails to shut down"). The box's
      midnight_halt cannot prove its own halt (a zero from `shutdown -h now` only means it was scheduled); the fleet
      power audit (tools/fleet_power_audit.py v1.3, dtp-power-audit.timer) reads EC2 from control and pages ONE
      line per box per incident, only for a box EC2 reports RUNNING, never on silence. Every check drives the REAL
      fleet_power_audit.main(--notify) on a scratch ledger, ack file, paged file and lock, with the clock and EC2
      faked and delivery captured by a fake deliver_fn: nothing reaches the router, Telegram or the live logs/.
  HW1  running and unexcused at 00:20 ET, up since the evening: exactly one critical page, it names the box and the
       midnight halt, the incident (instance id + launch time) is recorded, rc 0
  HW2  the same incident at 01:05 and 02:05: no second page, rc 0 (and the unit is not left failed)
  HW3  stopped (an early-shutdown night, or the halt worked): no page, rc 0; a stopped box clears its incident, so
       its next run (a new launch time) pages once again
  HW4  excused, silent and NOT recorded (the next run decides): 10:00 ET on a weekday (in window); a box acked for
       today; every box while the fleet lock is held; the 00:05 run (the halt may still be stopping it)
  HW5  EC2 unreadable: no box page; one "cannot read" line per night across 17:05, 00:20 and 01:05 (one night),
       one more the next night; without --notify rc 2 and nothing written
  HW6  a page that cannot be delivered: rc 1 and the incident is NOT recorded, so the next run pages it
  HW7  a box woken after midnight (02:00) is paged as "up outside the window", never as a failed halt
  HW8  without --notify nothing changes: rc 1 on a flagged box, no paged file, lock state not read
  HW9  the units: dtp-power-audit.timer fires 00:20 and 01..08:05 and 17..23:05 ET and no longer 00..08:05; the
       service still runs --quiet --notify; tools/install_power_audit.sh installs both and parses
  HW10 ec2ops.describe_by_tag carries launch_time (ISO text) from a fake EC2 client, '' when EC2 gives none
BORN RED on bbf15ba (r617): fleet_power_audit v1.2 has no --paged-file, no deliver_fn, pages every hour.
Run:  python3 tests/check_halt_watch.py
"""
import contextlib
import datetime
import io
import json
import os
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ["DTP_NOTIFY_CAPTURE"] = "1"          # belt and braces: every page below goes to a fake deliver_fn

ET = ZoneInfo("America/New_York")
FAILS = []


def ck(cid, ok, why=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {cid}" + ("" if ok else f"  {why}"))
    if not ok:
        FAILS.append(cid)


def at(y, mo, d, h, mi):
    return datetime.datetime(y, mo, d, h, mi, tzinfo=ET)


class Box:
    """A scratch world: ledger, ack file, paged file, a fleet lock path and a fake /proc/locks."""

    def __init__(self, fpa):
        self.fpa = fpa
        self.dir = tempfile.mkdtemp(prefix="haltwatch_")
        self.led = os.path.join(self.dir, "fleet_power.log")
        self.ack = os.path.join(self.dir, "ack.txt")
        self.paged = os.path.join(self.dir, "paged.json")
        self.lock = os.path.join(self.dir, "fleet.lock")
        self.proc = os.path.join(self.dir, "proc_locks")
        open(self.lock, "a").close()
        open(self.proc, "w").close()
        with open(self.led, "w", encoding="utf-8") as fh:
            fh.write("2026-12-21 17:15:02 ET  START  i-cvx  caller=study_dispatch.py:480:wake  pid=11  argv=x\n")
        self.sent = []

    def hold_lock(self, on):
        s = os.stat(self.lock)
        with open(self.proc, "w", encoding="utf-8") as fh:
            if on:
                fh.write("1: FLOCK  ADVISORY  WRITE 4242 %02x:%02x:%d 0 EOF\n"
                         % (os.major(s.st_dev), os.minor(s.st_dev), s.st_ino))

    def deliver(self, kind, text):
        self.sent.append((kind, text))

    def run(self, now, fleet, notify=True, describe_raises=None, deliver=None, extra=()):
        fpa = self.fpa
        saved = (fpa._now_et, fpa.ec2ops.describe_by_tag, getattr(fpa, "EXCUSE_LOCKS", None),
                 getattr(fpa, "PROC_LOCKS", None))
        fpa._now_et = lambda: now
        if describe_raises is not None:
            def boom(*a, **k):
                raise describe_raises
            fpa.ec2ops.describe_by_tag = boom
        else:
            fpa.ec2ops.describe_by_tag = lambda *a, **k: json.loads(json.dumps(fleet))
        fpa.EXCUSE_LOCKS, fpa.PROC_LOCKS = (self.lock,), self.proc
        before = len(self.sent)
        args = ["--log", self.led, "--ack-file", self.ack, "--paged-file", self.paged, "--quiet"] + list(extra)
        if notify:
            args.append("--notify")
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                rc = fpa.main(args, deliver_fn=deliver or self.deliver)
        except (TypeError, SystemExit, Exception) as exc:    # noqa: BLE001 - a base without r618 reads as red, per check
            rc = f"raised {type(exc).__name__}"
        finally:
            fpa._now_et, fpa.ec2ops.describe_by_tag, fpa.EXCUSE_LOCKS, fpa.PROC_LOCKS = saved
        return rc, self.sent[before:], buf.getvalue()

    def state(self):
        try:
            with open(self.paged, encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError):
            return None


def fleet(cvx="running", launch="2026-12-21T22:15:20+00:00", others="stopped"):
    out = {s: {"instance_id": "i-" + s.lower(), "state": others, "launch_time": "2026-12-21T14:10:00+00:00"}
           for s in ("QQQ", "SPX", "NFLX", "UNH", "AMZN", "SOFI", "TSLA", "GOOGL")}
    out["CVX"] = {"instance_id": "i-cvx", "state": cvx, "launch_time": launch}
    return out


def main():
    import fleet_power_audit as fpa
    import ec2ops

    # HW1 / HW2 — one page per incident
    w = Box(fpa)
    rc1, s1, _ = w.run(at(2026, 12, 22, 0, 20), fleet())
    body = s1[0][1] if s1 else ""
    st = w.state() or {}
    ck("HW1", rc1 == 0 and len(s1) == 1 and s1[0][0] == "critical" and "CVX" in body
       and "FAILED TO SHUT DOWN" in body and "midnight halt" in body
       and (st.get("paged") or {}).get("i-cvx") == "2026-12-21T22:15:20+00:00",
       f"rc={rc1} pages={len(s1)} body={body[:120]!r} state={st}")
    rc2, s2, out2 = w.run(at(2026, 12, 22, 1, 5), fleet())
    rc3, s3, _ = w.run(at(2026, 12, 22, 2, 5), fleet())
    ck("HW2", rc2 == 0 and rc3 == 0 and not s2 and not s3 and "CVX" in out2,
       f"rc={rc2},{rc3} repeat pages={len(s2) + len(s3)}")

    # HW3 — stopped is silent; stopping ends the incident; a new run of the box is a new incident
    w3 = Box(fpa)
    rca, sa, _ = w3.run(at(2026, 12, 22, 0, 20), fleet(cvx="stopped"))
    rcb, sb, _ = w3.run(at(2026, 12, 21, 17, 5), fleet(cvx="stopped"))
    w3.run(at(2026, 12, 22, 0, 20), fleet())                         # paged once
    w3.run(at(2026, 12, 22, 1, 5), fleet(cvx="stopped"))             # operator stopped it: incident ends
    cleared = "i-cvx" not in ((w3.state() or {}).get("paged") or {})
    rcc, sc, _ = w3.run(at(2026, 12, 22, 3, 5), fleet(launch="2026-12-22T07:40:00+00:00"))
    ck("HW3", rca == 0 and rcb == 0 and not sa and not sb and cleared and rcc == 0 and len(sc) == 1,
       f"stopped rc={rca},{rcb} pages={len(sa) + len(sb)}; cleared={cleared}; new incident pages={len(sc)}")

    # HW4 — excused windows are silent and not recorded
    w4 = Box(fpa)
    r_in, s_in, _ = w4.run(at(2026, 12, 22, 10, 0), fleet())
    with open(w4.ack, "w", encoding="utf-8") as fh:
        fh.write("CVX 2026-12-21 study_dispatch sd20261221T1715\n")
    r_ack, s_ack, _ = w4.run(at(2026, 12, 21, 19, 5), fleet())
    os.remove(w4.ack)
    w4.hold_lock(True)
    r_lk, s_lk, _ = w4.run(at(2026, 12, 21, 21, 5), fleet())
    w4.hold_lock(False)
    r_gr, s_gr, _ = w4.run(at(2026, 12, 22, 0, 5), fleet())
    unrecorded = "i-cvx" not in ((w4.state() or {}).get("paged") or {})
    r_after, s_after, _ = w4.run(at(2026, 12, 22, 0, 20), fleet())
    ck("HW4", not (s_in or s_ack or s_lk or s_gr) and unrecorded and (r_in, r_ack, r_lk, r_gr) == (0, 0, 0, 0)
       and len(s_after) == 1,
       f"in-window={len(s_in)} acked={len(s_ack)} lock={len(s_lk)} 00:05={len(s_gr)} recorded={not unrecorded} "
       f"then 00:20 pages={len(s_after)}")

    # HW5 — EC2 unreadable: one line per night, never per box
    w5 = Box(fpa)
    err = RuntimeError("RequestLimitExceeded")
    runs = [w5.run(t, None, describe_raises=err)
            for t in (at(2026, 12, 21, 17, 5), at(2026, 12, 22, 0, 20), at(2026, 12, 22, 1, 5))]
    night1 = [m for r in runs for m in r[1]]
    rc_n2, s_n2, _ = w5.run(at(2026, 12, 22, 17, 5), None, describe_raises=err)
    w5b = Box(fpa)
    rc_cli, s_cli, _ = w5b.run(at(2026, 12, 22, 0, 20), None, notify=False, describe_raises=err)
    ck("HW5", len(night1) == 1 and "cannot read" in night1[0][1] and "CVX" not in night1[0][1]
       and all(r[0] == 0 for r in runs) and len(s_n2) == 1 and rc_n2 == 0
       and rc_cli == 2 and not s_cli and w5b.state() is None,
       f"night1 pages={len(night1)} rcs={[r[0] for r in runs]} night2={len(s_n2)} cli rc={rc_cli}")

    # HW6 — undelivered page: rc 1, not recorded, paged next run
    w6 = Box(fpa)

    def broken(kind, text):
        raise OSError("outbox not writable")
    rc_f, _, _ = w6.run(at(2026, 12, 22, 0, 20), fleet(), deliver=broken)
    rec = "i-cvx" in ((w6.state() or {}).get("paged") or {})
    rc_r, s_r, _ = w6.run(at(2026, 12, 22, 1, 5), fleet())
    ck("HW6", rc_f == 1 and not rec and rc_r == 0 and len(s_r) == 1,
       f"rc={rc_f} recorded={rec} retry rc={rc_r} pages={len(s_r)}")

    # HW7 — woken after midnight: not a halt failure. (a) EC2's launch time decides over an older ledger START;
    # (b) with no launch time the ledger's START decides
    bodies = []
    for led_ts, launch in (("2026-12-21 17:15:02", "2026-12-22T07:00:12+00:00"), ("2026-12-22 02:00:10", "")):
        w7 = Box(fpa)
        with open(w7.led, "w", encoding="utf-8") as fh:
            fh.write(f"{led_ts} ET  START  i-cvx  caller=fleet.py:1:wake  pid=12  argv=x\n")
        _, s7, _ = w7.run(at(2026, 12, 22, 3, 5), fleet(launch=launch))
        bodies.append(s7[0][1] if len(s7) == 1 else "")
    ck("HW7", all(b and "outside the window" in b and "FAILED TO SHUT DOWN" not in b and "MIDNIGHT HALT" not in b
                  for b in bodies), f"bodies={[b[:90] for b in bodies]!r}")

    # HW8 — the hand-run report is unchanged
    w8 = Box(fpa)
    w8.hold_lock(True)
    rc8, s8, _ = w8.run(at(2026, 12, 21, 20, 30), fleet(), notify=False)
    ck("HW8", rc8 == 1 and not s8 and w8.state() is None, f"rc={rc8} pages={len(s8)} state={w8.state()}")

    # HW9 — the units and the installer
    tdir = os.path.join(ROOT, "tools")
    timer = open(os.path.join(tdir, "dtp-power-audit.timer"), encoding="utf-8").read()
    cal = [l.split("=", 1)[1].strip() for l in timer.splitlines() if l.startswith("OnCalendar=")]
    svc = open(os.path.join(tdir, "dtp-power-audit.service"), encoding="utf-8").read()
    inst = os.path.join(tdir, "install_power_audit.sh")
    itxt = open(inst, encoding="utf-8").read() if os.path.exists(inst) else ""
    parses = os.path.exists(inst) and subprocess.run(["bash", "-n", inst]).returncode == 0
    ck("HW9", sorted(cal) == sorted(["*-*-* 17..23:05:00 America/New_York", "*-*-* 00:20:00 America/New_York",
                                     "*-*-* 01..08:05:00 America/New_York"])
       and "fleet_power_audit.py --quiet --notify" in svc and parses
       and "dtp-power-audit.timer" in itxt and "dtp-power-audit.service" in itxt and "daemon-reload" in itxt,
       f"OnCalendar={cal} installer parses={parses}")

    # HW10 — describe_by_tag carries launch_time
    class FakeEC2:
        def describe_instances(self, Filters=None):
            return {"Reservations": [{"Instances": [
                {"InstanceId": "i-a", "State": {"Name": "running"},
                 "LaunchTime": datetime.datetime(2026, 12, 22, 4, 59, tzinfo=datetime.timezone.utc),
                 "Tags": [{"Key": "Name", "Value": "CVX"}]},
                {"InstanceId": "i-b", "State": {"Name": "stopped"}, "Tags": [{"Key": "Name", "Value": "QQQ"}]}]}]}
    real = ec2ops._ec2
    import config
    mock = config.MOCK_AWS
    try:
        ec2ops._ec2 = lambda *a, **k: FakeEC2()
        config.MOCK_AWS = False
        got = ec2ops.describe_by_tag()
    finally:
        ec2ops._ec2, config.MOCK_AWS = real, mock
    ck("HW10", got.get("CVX", {}).get("launch_time") == "2026-12-22T04:59:00+00:00"
       and got.get("QQQ", {}).get("launch_time") == "",
       f"{ {k: v.get('launch_time') for k, v in got.items()} }")

    if FAILS:
        print(f"\nRED — {len(FAILS)} failed: {' '.join(FAILS)}")
        return 1
    print("\nGREEN — a box still RUNNING when it should be down pages once per incident; stopped, excused and "
          "unreadable nights do not page per box (HW1-HW10)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:                                   # noqa: BLE001
        print(f"\nRED — the gate could not run: {type(exc).__name__}: {exc}")
        sys.exit(1)
