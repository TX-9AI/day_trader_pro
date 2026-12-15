#!/usr/bin/env python3
"""
day_trader_pro/tools/chain_capture_ctl.py  v1.0
v1.0  2026-12-15  dtp r614 / CHAIN.1 (REC-20261206-4, operator-approved 2026-12-12: "free nightly chain capture
      roster+SMH/XLK/DIA (no purchase)"; scheduled 12-15 batch A: "activate chain capture on SOFI 15:30 + control
      timer") — new. The control side of the nightly option-chain snapshot. The capture itself runs ON SOFI with SOFI's
      own broker login and S3 role (tools/chain_capture/, installed at ~/chain_capture, outside ~/options-trader, so it
      is not an OTV5 land and changes nothing the bot runs). Control holds no broker credential and writes nothing to
      S3: it copies the payload once, starts the job, and reads the manifest back.

  install   OPERATOR, ONCE (and after any land that changes tools/chain_capture/). Copies chain_capture.py,
            run_on_box.sh and universe_roster.txt to SOFI:~/chain_capture and verifies each sha256 on the box.
            REFUSED INSIDE THE TRADING WINDOW (09:00-16:45 ET on an NYSE trading day): the box must be up outside it
            (after a bake, or woken for the purpose). --dry-run prints the plan and touches nothing.
  trigger   THE 15:30 ET TIMER (dtp-chain-capture.timer). On a full NYSE session only (a weekend, holiday or 13:00
            half day is a SKIP, rc 0: the boxes are down by 15:30 on a half day). SOFI must be running; the box copy
            must match this tree's payload byte for byte (a drift or a missing copy is REFUSED - the trigger never
            writes to the box); then one ssh starts run_on_box.sh DETACHED and returns. The job builds its plan at
            once (one nested-chain call per name, 1/s) and takes the quotes at 16:00:15 ET over REST; it never opens a
            DXLink session. Accepted only 15:00-15:55 ET, so a late start cannot land on the close.
  check     THE 16:40 ET TIMER (dtp-chain-capture-check.timer). Reads study/swing_chains/dt=<day>/manifest.json
            (S3 GetObject only) and prints one CHAIN_CAPTURE line: OK / PARTIAL / MISSING / UNREADABLE, plus the
            phase-B end time (a run still quoting after 16:05 races the conductor's takedown). Two missed full
            sessions in a row add "MISSED 2 SESSIONS IN A ROW". Record only: no page (alerts are curated); the
            nightly review reads the status file.
  status    print the status file's last ten rows.

Every action appends one JSON row to ~/reviews/chain_capture/status.jsonl. No env knob, no configure.sh item: the box,
the times and the universe are constants here and in the unit files.
Exit codes: 0 ok / skip, 1 check found a miss or a partial day, 2 unreadable manifest, 3 outside the trigger window,
4 payload drift or not installed, 5 the start did not confirm, 6 install inside the trading window, 7 SOFI not running.
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, time as dtime, timedelta
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import shlex                                     # noqa: E402
import config                                    # noqa: E402

ET = ZoneInfo("America/New_York")
BOX = "SOFI"
PAYLOAD_DIR = os.path.join(ROOT, "tools", "chain_capture")
PAYLOAD = ("chain_capture.py", "run_on_box.sh", "universe_roster.txt")
REMOTE_DIR = "chain_capture"                     # relative to the box's home (scp / SFTP-safe, see ssh_util.scp_push)
START_CMD = ("cd ~/chain_capture && nohup setsid bash run_on_box.sh --universe universe_roster.txt "
             f"--bucket {shlex.quote(config.WAREHOUSE_BUCKET)} >/dev/null 2>&1 < /dev/null & echo STARTED")
DIGEST_CMD = "cd ~/chain_capture 2>/dev/null && sha256sum " + " ".join(PAYLOAD)
WINDOW = (dtime(9, 0), dtime(16, 45))            # trading window: no install inside it
TRIGGER_WINDOW = (dtime(15, 0), dtime(15, 55))   # a start outside it is refused
CONDUCTOR_STOP = dtime(16, 5)                    # the conductor stops services at 16:05 ET
MANIFEST_KEY = "study/swing_chains/dt={day}/manifest.json"
STATUS = os.path.expanduser("~/reviews/chain_capture/status.jsonl")


# ── calendar ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def session_kind(day) -> str:
    """'full', 'half' or 'closed' for an ET date (dtp market_calendar)."""
    import market_calendar as MC
    if not MC.is_trading_day(day):
        return "closed"
    return "half" if MC.is_half_day(day) else "full"


def in_window(now, kind) -> bool:
    return kind != "closed" and WINDOW[0] <= now.astimezone(ET).time() < WINDOW[1]


# ── payload ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def local_digests(d=PAYLOAD_DIR) -> dict:
    out = {}
    for n in PAYLOAD:
        with open(os.path.join(d, n), "rb") as f:
            out[n] = hashlib.sha256(f.read()).hexdigest()
    return out


def parse_sha256sum(text) -> dict:
    out = {}
    for line in (text or "").splitlines():
        parts = line.strip().split()
        if len(parts) == 2 and len(parts[0]) == 64:
            out[parts[1].lstrip("*")] = parts[0]
    return out


def drift(local, remote) -> list:
    return [n for n in PAYLOAD if remote.get(n) != local.get(n)]


# ── the box (injectable for the gate) ────────────────────────────────────────────────────────────────────────────────
class Fleet:
    def box(self):
        """(ip, state) of BOX, or (None, 'absent')."""
        import fleet as F
        for s, ip, st in F.get_fleet([BOX]):
            if s == BOX:
                return ip, st
        return None, "absent"

    def ssh(self, ip, cmd, timeout=60):
        import ssh_util
        return ssh_util.ssh_run(ip, cmd, timeout=timeout)

    def scp(self, ip, local, remote, timeout=120):
        import ssh_util
        return ssh_util.scp_push(ip, local, remote, timeout=timeout)


def s3_get(key):
    """(status, bytes|None): 'ok', 'missing' or 'unreadable:<code>'. GetObject only."""
    import boto3
    import config
    try:
        r = boto3.client("s3").get_object(Bucket=config.WAREHOUSE_BUCKET, Key=key)
        return "ok", r["Body"].read()
    except Exception as e:                                              # noqa: BLE001
        code = str(getattr(e, "response", {}).get("Error", {}).get("Code", "") or type(e).__name__)
        if code in ("NoSuchKey", "404", "NotFound"):
            return "missing", None
        return f"unreadable:{code}", None


# ── status rows ──────────────────────────────────────────────────────────────────────────────────────────────────────
def record(row, path=None):
    path = path or STATUS
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")
    except OSError as e:
        print(f"CHAIN_CAPTURE status row not written: {e}")


def read_status(path=None) -> list:
    path = path or STATUS
    rows = []
    try:
        with open(path) as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return rows


def say(action, day, verdict, msg, path=None, **kw):
    line = f"CHAIN_CAPTURE {action} {day} {verdict}" + (f" - {msg}" if msg else "")
    print(line, flush=True)
    record(dict(kw, action=action, day=str(day), verdict=verdict, msg=msg,
                at=datetime.now(ET).strftime("%Y-%m-%dT%H:%M:%S%z")), path)


# ── actions ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def cmd_install(now, fl, dry=False, status=None) -> int:
    day = now.astimezone(ET).date()
    kind = session_kind(day)
    if in_window(now, kind):
        say("install", day, "REFUSED", f"inside the trading window {WINDOW[0]:%H:%M}-{WINDOW[1]:%H:%M} ET; install "
            "outside it (after the conductor / a bake, or before the 09:15 wake)", status)
        return 6
    ip, st = fl.box()
    if st != "running" or not ip:
        say("install", day, "REFUSED", f"{BOX} is {st}; install while it is up outside the trading window", status)
        return 7
    loc = local_digests()
    if dry:
        say("install", day, "DRY", f"would copy {', '.join(PAYLOAD)} to {BOX}:~/{REMOTE_DIR} and verify "
            + " ".join(f"{n}={loc[n][:12]}" for n in PAYLOAD), status)
        return 0
    rc, _o, err = fl.ssh(ip, f"mkdir -p ~/{REMOTE_DIR}/logs")
    if rc != 0:
        say("install", day, "FAILED", f"mkdir on {BOX}: rc={rc} {err.strip()[:160]}", status)
        return 5
    for n in PAYLOAD:
        rc, _o, err = fl.scp(ip, os.path.join(PAYLOAD_DIR, n), f"{REMOTE_DIR}/{n}")
        if rc != 0:
            say("install", day, "FAILED", f"copy {n}: rc={rc} {err.strip()[:160]}", status)
            return 5
    rc, out, _e = fl.ssh(ip, DIGEST_CMD)
    bad = drift(loc, parse_sha256sum(out))
    if bad:
        say("install", day, "FAILED", f"sha256 differs on {BOX} after the copy: {bad}", status)
        return 4
    say("install", day, "INSTALLED", f"{BOX}:~/{REMOTE_DIR} " + " ".join(f"{n}={loc[n][:12]}" for n in PAYLOAD),
        status, digests=loc)
    return 0


def cmd_trigger(now, fl, status=None) -> int:
    et = now.astimezone(ET)
    day = et.date()
    kind = session_kind(day)
    if kind != "full":
        say("trigger", day, "SKIP", f"{'not an NYSE trading day' if kind == 'closed' else '13:00 half day'}; "
            "no capture", status)
        return 0
    if not (TRIGGER_WINDOW[0] <= et.time() <= TRIGGER_WINDOW[1]):
        say("trigger", day, "REFUSED", f"{et:%H:%M} ET is outside the trigger window "
            f"{TRIGGER_WINDOW[0]:%H:%M}-{TRIGGER_WINDOW[1]:%H:%M} ET", status)
        return 3
    ip, st = fl.box()
    if st != "running" or not ip:
        say("trigger", day, "MISS", f"{BOX} is {st}", status)
        return 7
    rc, out, err = fl.ssh(ip, DIGEST_CMD)
    bad = drift(local_digests(), parse_sha256sum(out))
    if bad:
        say("trigger", day, "REFUSED", f"{BOX}:~/{REMOTE_DIR} does not match this tree ({', '.join(bad)}); run "
            "`chain_capture_ctl.py install` outside the trading window", status)
        return 4
    rc, out, err = fl.ssh(ip, START_CMD)
    if rc != 0 or "STARTED" not in (out or ""):
        say("trigger", day, "FAILED", f"start on {BOX}: rc={rc} {(err or out or '').strip()[:160]}", status)
        return 5
    say("trigger", day, "STARTED", f"run_on_box.sh detached on {BOX}; quotes at 16:00:15 ET", status)
    return 0


def _prev_full_session(day):
    d = day - timedelta(days=1)
    for _ in range(10):
        if session_kind(d) == "full":
            return d
        d -= timedelta(days=1)
    return None


def cmd_check(now, get=s3_get, status=None) -> int:
    day = now.astimezone(ET).date()
    kind = session_kind(day)
    if kind != "full":
        say("check", day, "SKIP", "no capture expected", status)
        return 0
    key = MANIFEST_KEY.format(day=day.isoformat())
    st, body = get(key)
    rc, verdict, msg, extra = 1, "MISSING", f"no manifest at {key}", {}
    if st.startswith("unreadable"):
        rc, verdict, msg = 2, "UNREADABLE", f"{key}: {st}"
    elif st == "ok":
        try:
            m = json.loads(body)
            ok, n = int(m.get("names_ok", 0)), int(m.get("names", 0))
            end = m.get("phase_b_end_utc", "")
            end_et = ""
            if end:
                end_et = datetime.strptime(end, "%Y-%m-%dT%H:%M:%SZ").replace(
                    tzinfo=ZoneInfo("UTC")).astimezone(ET).strftime("%H:%M:%S")
            late = bool(end_et) and end_et > CONDUCTOR_STOP.strftime("%H:%M:%S")
            verdict = "OK" if (n and ok == n) else "PARTIAL"
            rc = 0 if verdict == "OK" else 1
            msg = (f"names_ok={ok}/{n} rows={m.get('rows')} bytes={m.get('bytes')} phase_b_end={end_et or '?'} ET"
                   + (" (after the 16:05 conductor stop: a takedown can cut it)" if late else ""))
            extra = {"names_ok": ok, "names": n, "rows": m.get("rows"), "bytes": m.get("bytes"),
                     "phase_b_end_et": end_et, "late": late}
        except (ValueError, TypeError) as e:
            rc, verdict, msg = 2, "UNREADABLE", f"{key}: bad manifest ({e})"
    if verdict == "MISSING":
        prev = _prev_full_session(day)
        prev_rows = [r for r in read_status(status) if r.get("action") == "check" and r.get("day") == str(prev)]
        if prev_rows and prev_rows[-1].get("verdict") == "MISSING":
            msg += f"; MISSED 2 SESSIONS IN A ROW ({prev} and {day})"
    say("check", day, verdict, msg, status, **extra)
    return rc


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description="control side of the nightly SOFI option-chain capture (dtp r614)")
    a.add_argument("action", choices=("install", "trigger", "check", "status"))
    a.add_argument("--dry-run", action="store_true", help="install: print the plan, touch nothing")
    p = a.parse_args(argv)
    now = datetime.now(ET)
    if p.action == "install":
        return cmd_install(now, Fleet(), dry=p.dry_run)
    if p.action == "trigger":
        return cmd_trigger(now, Fleet())
    if p.action == "check":
        return cmd_check(now)
    for r in read_status()[-10:]:
        print(json.dumps(r, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
