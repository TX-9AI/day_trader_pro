#!/usr/bin/env python3
"""
day_trader_pro/tests/check_chain_capture.py  v1.0
v1.0  2026-12-15  dtp r614 / CHAIN.1 (REC-20261206-4, operator-approved 2026-12-12) — new. Pins
      tools/chain_capture_ctl.py v1.0, the four dtp-chain-capture* units, tools/install_chain_capture.sh v1.0 and the
      SOFI payload tools/chain_capture/ (chain_capture.py v0.2, run_on_box.sh v0.2, universe_roster.txt). Offline: a
      fake fleet records every ssh / scp, a fake S3 getter serves manifests; no box, no broker, no S3, no network.
      BORN RED on 8044087 (r613): the tool, the units and the payload are absent.

  CC1   the payload, the tool, the four units and the installer are in the tree; local_digests covers the payload
  CC2   trigger SKIPS a weekend, a holiday (2026-12-25) and a 13:00 half day (2026-12-24) with rc 0 and no box call
  CC3   trigger REFUSES outside 15:00-15:55 ET (rc 3) and a stopped SOFI (rc 7), with no ssh
  CC4   trigger NEVER WRITES TO THE BOX: a missing or drifted copy is refused (rc 4), START never sent, no scp ever
  CC5   trigger happy path at 15:30: exactly the digest read then the detached start (nohup setsid, all three fds
        redirected, '&', universe_roster.txt, --bucket = dtp config.WAREHOUSE_BUCKET); rc 0, one STARTED
        status row
  CC6   install REFUSES inside 09:00-16:45 ET on a session day (rc 6, no box call); at 17:00 it mkdirs, copies the
        three files and verifies them (rc 0); a copy whose sha256 differs is rc 4; --dry-run makes no box call; on a
        Saturday at noon it is allowed
  CC7   check: OK (rc 0), PARTIAL (rc 1), MISSING (rc 1), two missed sessions in a row named, UNREADABLE (rc 2), a
        phase B ending after 16:05 named; a half day SKIPS without reading S3
  CC8   units: trigger Mon..Fri 15:30 America/New_York, check 16:40, Persistent=false, User=ubuntu, ExecStart = the
        control venv + this tree's tool; the installer installs all four and enables the trigger only after the
        payload check
  CC9   no knob, no S3 write, no credential on control: the tool reads no environment, calls get_object only, names no
        TT_ value; run_on_box.sh pipes the unit's two lines straight into python's stdin and takes a one-run lock
  CC10  the payload's own offline tests pass (tools/chain_capture/test_chain_capture.py) and its default universe is
        the roster list (12 names)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
sys.path.insert(0, ROOT)
sys.path.insert(0, TOOLS)
ET = ZoneInfo("America/New_York")
TMP = tempfile.mkdtemp(prefix="check_chain_capture_")
FAILS, RAN = [], []


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<5} {'PASS' if ok else 'FAIL'}  {msg[:400]}")
    if not ok:
        FAILS.append(n)


def read(p):
    try:
        with open(os.path.join(ROOT, p)) as f:
            return f.read()
    except OSError:
        return ""


try:
    import chain_capture_ctl as C
except Exception as e:                       # noqa: BLE001 — absent on the base: every check that needs it is red
    C, C_ERR = None, "%s: %s" % (type(e).__name__, e)


def at(y, m, d, hh, mm):
    return datetime(y, m, d, hh, mm, tzinfo=ET)


class FakeFleet:
    def __init__(self, state="running", remote=None, start_out="STARTED\n", after_copy=None):
        self.state, self.remote, self.start_out, self.after_copy = state, remote, start_out, after_copy
        self.calls = []

    def box(self):
        self.calls.append(("box",))
        return ("10.0.0.9" if self.state == "running" else None), self.state

    def ssh(self, ip, cmd, timeout=60):
        self.calls.append(("ssh", cmd))
        if cmd == C.DIGEST_CMD:
            r = self.remote if self.remote is not None else {}
            return 0, "".join(f"{h}  {n}\n" for n, h in r.items()), ""
        if cmd == C.START_CMD:
            return 0, self.start_out, ""
        return 0, "", ""

    def scp(self, ip, local, remote, timeout=120):
        self.calls.append(("scp", local, remote))
        if self.after_copy is not None:
            self.remote = self.after_copy
        return 0, "", ""


def status_path(tag):
    return os.path.join(TMP, f"{tag}.jsonl")


def rows(tag):
    try:
        with open(status_path(tag)) as f:
            return [json.loads(x) for x in f]
    except OSError:
        return []


def main():
    print("=" * 72)
    print("CHECK CHAIN CAPTURE: the SOFI 15:30 trigger, the 16:40 manifest check, the payload")
    print("=" * 72)
    payload = ["tools/chain_capture/chain_capture.py", "tools/chain_capture/run_on_box.sh",
               "tools/chain_capture/universe_roster.txt"]
    units = ["tools/dtp-chain-capture.service", "tools/dtp-chain-capture.timer",
             "tools/dtp-chain-capture-check.service", "tools/dtp-chain-capture-check.timer"]
    need = payload + units + ["tools/chain_capture_ctl.py", "tools/install_chain_capture.sh"]
    missing = [p for p in need if not os.path.exists(os.path.join(ROOT, p))]
    ok1 = not missing and C is not None
    if ok1:
        try:
            dg = C.local_digests()
            ok1 = sorted(dg) == sorted(C.PAYLOAD) and all(len(v) == 64 for v in dg.values())
        except Exception as e:               # noqa: BLE001
            ok1, missing = False, [f"local_digests: {e}"]
    ck("CC1", ok1, "payload, tool, units, installer present" if ok1 else
       f"missing {missing}" + ("" if C else f"; import: {C_ERR}"))
    if C is None:
        for n in ("CC2", "CC3", "CC4", "CC5", "CC6", "CC7"):
            ck(n, False, "chain_capture_ctl not importable")
    else:
        good = C.local_digests()
        # CC2
        res = []
        for when in (at(2026, 12, 19, 15, 30), at(2026, 12, 25, 15, 30), at(2026, 12, 24, 15, 30)):
            fl = FakeFleet(remote=good)
            rc = C.cmd_trigger(when, fl, status=status_path("cc2"))
            res.append((rc, fl.calls))
        v = [r["verdict"] for r in rows("cc2")]
        ck("CC2", all(rc == 0 and not calls for rc, calls in res) and v == ["SKIP"] * 3,
           f"weekend / holiday / half day -> {[(rc, len(c)) for rc, c in res]} verdicts {v}")
        # CC3
        fl_late = FakeFleet(remote=good)
        rc_late = C.cmd_trigger(at(2026, 12, 15, 16, 10), fl_late, status=status_path("cc3"))
        fl_early = FakeFleet(remote=good)
        rc_early = C.cmd_trigger(at(2026, 12, 15, 14, 0), fl_early, status=status_path("cc3"))
        fl_down = FakeFleet(state="stopped", remote=good)
        rc_down = C.cmd_trigger(at(2026, 12, 15, 15, 30), fl_down, status=status_path("cc3"))
        no_ssh = not any(c[0] == "ssh" for c in fl_late.calls + fl_early.calls + fl_down.calls)
        ck("CC3", rc_late == 3 and rc_early == 3 and rc_down == 7 and no_ssh,
           f"16:10 rc={rc_late}, 14:00 rc={rc_early}, stopped rc={rc_down}, ssh sent={not no_ssh}")
        # CC4
        drifted = dict(good, **{"chain_capture.py": "0" * 64})
        out4 = []
        for remote in ({}, drifted):
            fl = FakeFleet(remote=remote)
            rc = C.cmd_trigger(at(2026, 12, 15, 15, 30), fl, status=status_path("cc4"))
            sent = [c for c in fl.calls if c[0] == "ssh" and c[1] == C.START_CMD]
            scps = [c for c in fl.calls if c[0] == "scp"]
            writes = [c for c in fl.calls if c[0] == "ssh" and c[1] not in (C.DIGEST_CMD,)]
            out4.append((rc, len(sent), len(scps), len(writes)))
        ck("CC4", all(o == (4, 0, 0, 0) for o in out4), f"(rc, starts, scps, other ssh) missing/drifted = {out4}")
        # CC5
        fl = FakeFleet(remote=good)
        rc5 = C.cmd_trigger(at(2026, 12, 15, 15, 30), fl, status=status_path("cc5"))
        seq = [c[1] for c in fl.calls if c[0] == "ssh"]
        sc = C.START_CMD
        detached = all(t in sc for t in ("nohup setsid bash run_on_box.sh", ">/dev/null", "2>&1", "< /dev/null",
                                         "& echo STARTED", "--universe universe_roster.txt",
                                         "--bucket " + __import__("config").WAREHOUSE_BUCKET))
        fl_nf = FakeFleet(remote=good, start_out="")
        rc_nf = C.cmd_trigger(at(2026, 12, 15, 15, 30), fl_nf, status=status_path("cc5b"))
        r5 = rows("cc5")
        ck("CC5", rc5 == 0 and seq == [C.DIGEST_CMD, C.START_CMD] and detached and rc_nf == 5
           and [r["verdict"] for r in r5] == ["STARTED"] and not any(c[0] == "scp" for c in fl.calls),
           f"rc={rc5} ssh={len(seq)} detached={detached} unconfirmed rc={rc_nf} rows={[r['verdict'] for r in r5]}")
        # CC6
        fl_in = FakeFleet(remote=good)
        rc_in = C.cmd_install(at(2026, 12, 15, 12, 0), fl_in, status=status_path("cc6"))
        fl_ok = FakeFleet(remote={}, after_copy=good)
        rc_ok = C.cmd_install(at(2026, 12, 15, 17, 0), fl_ok, status=status_path("cc6"))
        scp_dst = sorted(c[2] for c in fl_ok.calls if c[0] == "scp")
        mk = [c for c in fl_ok.calls if c[0] == "ssh" and c[1].startswith("mkdir -p ~/chain_capture")]
        fl_bad = FakeFleet(remote={}, after_copy=drifted)
        rc_bad = C.cmd_install(at(2026, 12, 15, 17, 0), fl_bad, status=status_path("cc6"))
        fl_dry = FakeFleet(remote={})
        rc_dry = C.cmd_install(at(2026, 12, 15, 17, 0), fl_dry, dry=True, status=status_path("cc6"))
        fl_sat = FakeFleet(remote={}, after_copy=good)
        rc_sat = C.cmd_install(at(2026, 12, 19, 12, 0), fl_sat, status=status_path("cc6"))
        want = sorted(f"chain_capture/{n}" for n in C.PAYLOAD)
        ck("CC6", rc_in == 6 and not fl_in.calls and rc_ok == 0 and scp_dst == want and len(mk) == 1
           and rc_bad == 4 and rc_dry == 0 and not any(c[0] in ("ssh", "scp") for c in fl_dry.calls)
           and rc_sat == 0,
           f"inside rc={rc_in} calls={len(fl_in.calls)}; 17:00 rc={rc_ok} scp={scp_dst}; bad copy rc={rc_bad}; "
           f"dry rc={rc_dry}; Saturday rc={rc_sat}")
        # CC7
        def man(ok, n, end="2026-12-15T21:02:10Z"):
            return json.dumps({"names_ok": ok, "names": n, "rows": 41000, "bytes": 6_100_000,
                               "phase_b_end_utc": end}).encode()
        day = at(2026, 12, 15, 16, 40)
        st = status_path("cc7")
        rc_ok7 = C.cmd_check(day, get=lambda k: ("ok", man(12, 12)), status=st)
        rc_part = C.cmd_check(day, get=lambda k: ("ok", man(10, 12)), status=st)
        rc_unr = C.cmd_check(day, get=lambda k: ("unreadable:AccessDenied", None), status=st)
        st2 = status_path("cc7b")
        rc_m1 = C.cmd_check(at(2026, 12, 14, 16, 40), get=lambda k: ("missing", None), status=st2)
        rc_m2 = C.cmd_check(day, get=lambda k: ("missing", None), status=st2)
        st3 = status_path("cc7c")
        C.cmd_check(day, get=lambda k: ("ok", man(12, 12, "2026-12-15T21:07:40Z")), status=st3)
        got = []
        rc_half = C.cmd_check(at(2026, 12, 24, 16, 40), get=lambda k: got.append(k) or ("missing", None),
                              status=status_path("cc7d"))
        keys = []
        C.cmd_check(day, get=lambda k: keys.append(k) or ("missing", None), status=status_path("cc7e"))
        r7, r7b, r7c = rows("cc7"), rows("cc7b"), rows("cc7c")
        ok7 = (rc_ok7 == 0 and rc_part == 1 and rc_unr == 2 and rc_m1 == 1 and rc_m2 == 1 and rc_half == 0
               and not got and [r["verdict"] for r in r7] == ["OK", "PARTIAL", "UNREADABLE"]
               and "MISSED 2 SESSIONS IN A ROW" in r7b[-1]["msg"] and "MISSED" not in r7b[0]["msg"]
               and r7c[-1].get("late") is True and r7[0].get("late") is False
               and keys == ["study/swing_chains/dt=2026-12-15/manifest.json"])
        ck("CC7", ok7, f"ok={rc_ok7} partial={rc_part} unreadable={rc_unr} missing={rc_m1},{rc_m2} half={rc_half} "
           f"key={keys} late={r7c[-1].get('late') if r7c else None}")
    # CC8
    trig, chk = read("tools/dtp-chain-capture.timer"), read("tools/dtp-chain-capture-check.timer")
    s_trig, s_chk = read("tools/dtp-chain-capture.service"), read("tools/dtp-chain-capture-check.service")
    inst = read("tools/install_chain_capture.sh")
    py = "/home/ubuntu/day_trader_pro/venv/bin/python /home/ubuntu/day_trader_pro/tools/chain_capture_ctl.py"
    ok8 = ("OnCalendar=Mon..Fri *-*-* 15:30:00 America/New_York" in trig and "Persistent=false" in trig
           and "OnCalendar=Mon..Fri *-*-* 16:40:00 America/New_York" in chk and "Persistent=false" in chk
           and f"ExecStart={py} trigger" in s_trig and f"ExecStart={py} check" in s_chk
           and "User=ubuntu" in s_trig and "User=ubuntu" in s_chk
           and all(u in inst for u in ("dtp-chain-capture.service", "dtp-chain-capture.timer",
                                       "dtp-chain-capture-check.service", "dtp-chain-capture-check.timer")))
    # the trigger timer is enabled only inside the branch that follows the payload check
    m = re.search(r"if sudo -u ubuntu .*?\nthen|if sudo -u ubuntu (.|\n)*?; then\n  systemctl enable --now "
                  r"dtp-chain-capture\.timer\n", inst)
    unconditional = [ln for ln in inst.splitlines()
                     if ln.strip().startswith("systemctl enable --now dtp-chain-capture.timer")
                     and not ln.startswith("  ")]
    ok8 = ok8 and bool(m) and not unconditional
    ck("CC8", ok8, "timers 15:30 / 16:40 ET weekdays, not persistent; services run this tree's tool as ubuntu; "
       "trigger enabled only after the payload check" if ok8 else
       f"trigger={trig!r:.120} check={chk!r:.80} gated={bool(m)} unconditional={unconditional}")
    # CC9
    src = read("tools/chain_capture_ctl.py")
    code = "\n".join(ln for ln in src.splitlines() if not ln.lstrip().startswith("#"))
    body = code.split('"""', 2)[-1]                                       # past the module docstring
    rob = read("tools/chain_capture/run_on_box.sh")
    ok9 = (bool(src) and "environ" not in body and "getenv" not in body
           and "get_object" in body and not re.search(r"put_object|upload_file|upload_fileobj|s3 cp|s3 sync|"
                                                       r"copy_object|delete_object", body)
           and "TT_" not in body
           and re.search(r"sudo grep -E '\^Environment=\"\?\(TT_CLIENT_SECRET\|TT_REFRESH_TOKEN\)=' \"\$UNIT\" \\\n"
                         r"\s+\| timeout 75m nice -n 10 \"\$PY\" -I chain_capture\.py --creds-stdin", rob) is not None
           and "flock -n 9" in rob and not re.search(r"echo .*TT_|printf .*TT_|> *\S*cred", rob))
    ck("CC9", ok9, "no env read, GetObject only, no TT_ on control; creds piped unit->stdin; one-run lock"
       if ok9 else "a knob, an S3 write, a credential path or the lock is wrong")
    # CC10
    t = os.path.join(TOOLS, "chain_capture", "test_chain_capture.py")
    ok10, msg10 = False, "payload test missing"
    if os.path.exists(t):
        work = os.path.join(TMP, "payload")
        shutil.copytree(os.path.join(TOOLS, "chain_capture"), work)
        p = subprocess.run([sys.executable, os.path.join(work, "test_chain_capture.py")], cwd=work,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
        tail = (p.stdout + p.stderr).strip().splitlines()[-1:] or [""]
        uni = read("tools/chain_capture/universe_roster.txt")
        names = [x for ln in uni.splitlines() for x in ln.split("#", 1)[0].split()]
        ok10 = p.returncode == 0 and len(names) == 12 and "universe_roster.txt\"))" in \
            read("tools/chain_capture/chain_capture.py").replace("'", '"')
        msg10 = f"payload tests rc={p.returncode} ({tail[0][:80]}); roster names={len(names)}"
    ck("CC10", ok10, msg10)
    shutil.rmtree(TMP, ignore_errors=True)
    print("=" * 72)
    if FAILS:
        print(f"FAILED: {' '.join(FAILS)}")
        return 1
    print(f"ALL PASS ({len(RAN)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
