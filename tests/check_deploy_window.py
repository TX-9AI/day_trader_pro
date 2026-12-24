#!/usr/bin/env python3
"""
day_trader_pro/tests/check_deploy_window.py  v1.0
v1.0  2026-12-24  dtp r621 / DEPLOY.1 (REC-20261223-10). 12-23 OTV5 r216 was landed and put on the fleet at 09:28-09:30
      ET, across the open. deploy_window.py v1.0 is the one rule (no fleet deploy or restart from the 09:15 wake to the
      close on a trading day unless --live-fault "<reason>", logged); tools/deploy.sh v1.3, wake_and_bake.py v1.13
      (full, bake) and fleet.py v0.16.3 (update, repoint, reinstall) ask it.
Nothing here lands, wakes, restarts or touches a box: the clock is injected, the fleet commands are stubs, deploy.sh is
driven in a scratch copy with a stub guard beside it (DW4) and, for DW8, the real one against an empty HOME; every log
row goes to a scratch file.
  DW1  the window: a trading day 09:15:00-15:59:59 ET is inside, 09:14:59 and 16:00 are not; a half day ends 13:00;
       a holiday and a weekend have none
  DW2  a calendar that raises fails closed: a weekday counts as a full session, a weekend still has none
  DW3  check(): inside with no reason -> refused + one "refused" row (tool, argv, user); a 3-character reason ->
       refused; an 8+ character reason -> allowed + one "live-fault" row carrying it; outside -> allowed, nothing written
  DW4  deploy.sh (a scratch copy, a stub guard beside it): guard rc 3 -> exit 3 before any archive is looked for; rc 0
       -> it goes on (empty HOME: "no .tar"); a guard that crashes -> exit 3 "could not run"; --live-fault "<reason>"
       reaches the guard verbatim (also --live-fault=...); --dry never asks it; an unknown argument and a bare
       --live-fault exit 2 without asking it
  DW5  the CLI: rc 3 inside without a reason, rc 0 with one (row written where DTP_DEPLOY_WINDOW_LOG says), rc 2 on bad
       usage
  DW6  wake_and_bake.run at 09:28 ET: full and bake refused (rc 2, "REFUSED", nothing sent), --force alone refused;
       --live-fault passes the window (reaches its own confirm prompt) with a live-fault row; wake and shutdown never
       consult the window; --dry-run is not refused (it reaches discovery, stubbed); at 16:30 a full run passes with
       no row (EC2 discovery is stubbed to raise: nothing here can reach a box)
  DW7  fleet.main at 09:28 ET: update / repoint / reinstall refused rc 3 with the command never run; with --live-fault
       the command runs and a row is written; repoint --check-only, flash and list are not refused
  DW8  the real tools/deploy.sh with the real deploy_window.py, now, against an empty HOME: exit 3 if now is inside the
       window, else it passes the guard and says "no .tar"
  DW9  not a knob: deploy_window reads no environment variable but DTP_DEPLOY_WINDOW_LOG (where the row goes), and
       config.py names no deploy window setting
BORN RED on fdaf2e5 (r618): no deploy_window.py; deploy.sh ignores arguments; wake_and_bake refuses only full from 09:30.
Run:  python3 tests/check_deploy_window.py
"""
import builtins
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["DTP_NOTIFY_CAPTURE"] = "1"

from zoneinfo import ZoneInfo  # noqa: E402

ET = ZoneInfo("America/New_York")
FAILS = []
TMP = tempfile.mkdtemp(prefix="check_deploy_window_")
LOG = os.path.join(TMP, "deploy_window.jsonl")
os.environ["DTP_DEPLOY_WINDOW_LOG"] = LOG
TRADING = lambda d: d.weekday() < 5 and d not in (date(2026, 12, 25),)      # noqa: E731
HALF = lambda d: d in (date(2026, 12, 24), date(2026, 11, 27))             # noqa: E731


def ck(cid, ok, why=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {cid}" + ("" if ok else f"  {why}"))
    if not ok:
        FAILS.append(cid)


def at(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S").replace(tzinfo=ET)


def rows():
    try:
        return [json.loads(x) for x in open(LOG, encoding="utf-8")]
    except OSError:
        return []


def reset():
    if os.path.exists(LOG):
        os.remove(LOG)


def quiet(fn, *a, **k):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        rc = fn(*a, **k)
    return rc, buf.getvalue()


def main():
    try:
        import deploy_window as DW
    except Exception as exc:                                               # noqa: BLE001
        print("  FAIL  DW1-DW9  no deploy_window: %s" % exc)
        print("\nRED — 9 failed: DW1 DW2 DW3 DW4 DW5 DW6 DW7 DW8 DW9")
        return 1
    DW.LOG_PATH = LOG
    print("check_deploy_window — no fleet deploy or restart from the 09:15 wake to the close (REC-20261223-10)")

    # DW1
    cases = {"2026-12-23 09:14:59": False, "2026-12-23 09:15:00": True, "2026-12-23 12:00:00": True,
             "2026-12-23 15:59:59": True, "2026-12-23 16:00:00": False, "2026-12-24 12:59:00": True,
             "2026-12-24 13:00:00": False, "2026-12-25 10:00:00": False, "2026-12-26 10:00:00": False}
    got = {k: DW.inside(at(k), TRADING, HALF)[0] for k in cases}
    ck("DW1", got == cases, "got %r" % {k: v for k, v in got.items() if v != cases[k]})

    # DW2
    def boom(_d):
        raise RuntimeError("calendar broken")
    ck("DW2", DW.inside(at("2026-12-23 10:00:00"), boom, boom)[0] is True
       and DW.inside(at("2026-12-23 16:10:00"), boom, boom)[0] is False
       and DW.inside(at("2026-12-26 10:00:00"), boom, boom)[0] is False, "fails open")

    # DW3
    reset()
    t = at("2026-12-23 09:28:00")
    a = DW.check("deploy.sh", None, ["x"], now=t, trading_fn=TRADING, half_fn=HALF)
    b = DW.check("deploy.sh", "fix", [], now=t, trading_fn=TRADING, half_fn=HALF)
    c = DW.check("deploy.sh", "QQQ cannot exit: r216 broke the stop path", ["--live-fault", "QQQ"], now=t,
                 trading_fn=TRADING, half_fn=HALF)
    r3 = rows()
    reset()
    d = DW.check("deploy.sh", None, [], now=at("2026-12-23 16:20:00"), trading_fn=TRADING, half_fn=HALF)
    ck("DW3", a[0] is False and "REFUSED" in a[1] and "09:15" in a[1] and b[0] is False and c[0] is True
       and "LIVE-FAULT OVERRIDE" in c[1] and [x["decision"] for x in r3] == ["refused", "refused", "live-fault"]
       and r3[0]["tool"] == "deploy.sh" and r3[0]["argv"] == ["x"] and r3[0].get("user")
       and r3[2]["reason"] == "QQQ cannot exit: r216 broke the stop path" and d == (True, "") and rows() == [],
       "a %r b %r c %r rows %r d %r" % (a, b, c, r3, d))

    # DW4 — deploy.sh with a stub guard
    w = os.path.join(TMP, "dtpcopy")
    os.makedirs(os.path.join(w, "tools"))
    shutil.copy(os.path.join(ROOT, "tools", "deploy.sh"), os.path.join(w, "tools", "deploy.sh"))
    argf, rcf = os.path.join(w, "guard_argv.json"), os.path.join(w, "guard_rc")
    with open(os.path.join(w, "deploy_window.py"), "w") as fh:
        fh.write("import json, os, sys\nd = os.path.dirname(os.path.abspath(__file__))\n"
                 "json.dump(sys.argv[1:], open(os.path.join(d, 'guard_argv.json'), 'w'))\n"
                 "rc = open(os.path.join(d, 'guard_rc')).read().strip()\n"
                 "if rc == 'crash':\n    raise SystemExit(1)\nsys.exit(int(rc))\n")
    home = os.path.join(TMP, "home_empty")
    os.makedirs(home)
    env = {"HOME": home, "PATH": os.environ.get("PATH", "/usr/bin:/bin")}

    def dep(rc, *args):
        if os.path.exists(argf):
            os.remove(argf)
        open(rcf, "w").write(rc)
        p = subprocess.run(["bash", os.path.join(w, "tools", "deploy.sh")] + list(args), capture_output=True,
                           text=True, env=env, timeout=60)
        seen = json.load(open(argf)) if os.path.exists(argf) else None
        return p.returncode, p.stdout + p.stderr, seen
    r_ref = dep("3")
    r_ok = dep("0")
    r_crash = dep("crash")
    r_lf = dep("0", "--live-fault", "SPX stop path broken by r216")
    r_lf2 = dep("0", "--live-fault=SPX stop path broken")
    r_dry = dep("3", "--dry")
    r_unk = dep("0", "--force")
    r_bare = dep("0", "--live-fault")
    ok4 = (r_ref[0] == 3 and "archive" not in r_ref[1] and "no .tar" not in r_ref[1]
           and r_ok[0] == 1 and "no .tar" in r_ok[1] and r_ok[2] == ["--tool", "deploy.sh"]
           and r_crash[0] == 3 and "could not run" in r_crash[1]
           and r_lf[2] == ["--tool", "deploy.sh", "--live-fault", "SPX stop path broken by r216"]
           and r_lf2[2] == ["--tool", "deploy.sh", "--live-fault", "SPX stop path broken"]
           and r_dry[2] is None and r_dry[0] == 1 and "no .tar" in r_dry[1]
           and r_unk[0] == 2 and r_unk[2] is None and r_bare[0] == 2 and r_bare[2] is None)
    ck("DW4", ok4, "ref %s ok %s crash %s lf %s lf2 %s dry %s unk %s bare %s" % (
        r_ref[0], (r_ok[0], r_ok[2]), r_crash[0], r_lf[2], r_lf2[2], (r_dry[0], r_dry[2]), (r_unk[0], r_unk[2]),
        (r_bare[0], r_bare[2])))

    # DW5 — the CLI
    reset()
    real_now = DW.now_et
    DW.now_et = lambda: at("2026-12-23 09:28:00")
    try:
        c1, _ = quiet(DW.main, ["--tool", "deploy.sh"])
        c2, o2 = quiet(DW.main, ["--tool", "deploy.sh", "--live-fault", "QQQ cannot exit, hotfix", "--", "a"])
        c3, _ = quiet(DW.main, ["--live-fault", "x"])
        c4, _ = quiet(DW.main, ["--tool", "deploy.sh", "--bogus"])
    finally:
        DW.now_et = real_now
    r5 = rows()
    ck("DW5", (c1, c2, c3, c4) == (3, 0, 2, 2) and [x["decision"] for x in r5] == ["refused", "live-fault"]
       and r5[1]["argv"] == ["a"] and "LIVE-FAULT OVERRIDE" in o2, "rcs %s rows %r" % ((c1, c2, c3, c4), r5))

    # DW6 — wake_and_bake
    import config
    import notify
    import wake_and_bake as WB
    sent = []
    real_send, real_input, real_dt, real_mock = notify.send, builtins.input, WB.datetime, config.MOCK_AWS
    real_disc = WB._discover

    class Reached(Exception):
        pass

    def no_ec2(_only):
        raise Reached("past the guard and the prompt: discovery would start here")
    WB._discover = no_ec2                     # nothing below may reach EC2
    notify.send = lambda *a, **k: sent.append(a)
    builtins.input = lambda *a, **k: "n"
    config.MOCK_AWS = False

    class FakeDT(datetime):
        T = at("2026-12-23 09:28:00")

        @classmethod
        def now(cls, tz=None):
            return cls.T
    WB.datetime = FakeDT
    try:
        reset()
        f_rc, f_out = quiet(WB.run, only=["QQQ"], mode="full")
        b_rc, b_out = quiet(WB.run, only=["QQQ"], mode="bake")
        x_rc, x_out = quiet(WB.run, only=["QQQ"], mode="full", force=True)
        n_ref = len(rows())
        l_rc, l_out = quiet(WB.run, only=["QQQ"], mode="full", live_fault="QQQ stop path broken, hotfix r217",
                            argv=["--live-fault", "QQQ stop path broken, hotfix r217"])
        n_lf = len(rows())
        w_rc, w_out = quiet(WB.run, only=["QQQ"], mode="wake")
        s_rc, s_out = quiet(WB.run, only=["QQQ"], mode="shutdown")
        try:
            quiet(WB.run, only=["QQQ"], mode="full", dry=True, assume_yes=False)
            d_out = "returned before discovery"
        except Reached:
            d_out = "reached discovery"
        n_after = len(rows())
        FakeDT.T = at("2026-12-23 16:30:00")
        reset()
        e_rc, e_out = quiet(WB.run, only=["QQQ"], mode="full")
        n_eve = len(rows())
    finally:
        notify.send, builtins.input, WB.datetime, config.MOCK_AWS = real_send, real_input, real_dt, real_mock
        WB._discover = real_disc
    ok6 = (f_rc == 2 and "REFUSED" in f_out and b_rc == 2 and "REFUSED" in b_out and x_rc == 2 and "REFUSED" in x_out
           and "--force no longer" in x_out and n_ref == 3 and "LIVE-FAULT" in l_out and "cancelled" in l_out
           and n_lf == 4 and "REFUSED" not in w_out and "REFUSED" not in s_out and d_out == "reached discovery"
           and n_after == 4 and "REFUSED" not in e_out and "cancelled" in e_out and n_eve == 0 and sent == [])
    ck("DW6", ok6, "full %s bake %s force %s rows %s lf %s/%s wake %r shut %r dry %r eve %s/%s sent %r" % (
        f_rc, b_rc, x_rc, n_ref, l_rc, n_lf, w_out[-80:], s_out[-80:], d_out[-80:], e_rc, n_eve, sent))

    # DW7 — fleet.py
    import fleet as FL
    called = []
    saved = {n: getattr(FL, n) for n in ("cmd_update", "cmd_repoint", "cmd_reinstall", "cmd_flash", "cmd_list")}
    FL.cmd_update = lambda *a, **k: called.append("update") or 0
    FL.cmd_repoint = lambda *a, **k: called.append("repoint" + ("-check" if k.get("check_only") else "")) or 0
    FL.cmd_reinstall = lambda *a, **k: called.append("reinstall") or 0
    FL.cmd_flash = lambda *a, **k: called.append("flash") or 0
    FL.cmd_list = lambda *a, **k: called.append("list")
    DW.now_et = lambda: at("2026-12-23 09:28:00")
    config.MOCK_AWS = False
    try:
        reset()
        u, _ = quiet(FL.main, ["fleet.py", "update"])
        rp, _ = quiet(FL.main, ["fleet.py", "repoint", "https://x/OTV5.git", "--sha", "abc1234"])
        ri, _ = quiet(FL.main, ["fleet.py", "reinstall", "https://x/OTV5.git", "--sha", "abc1234", "--only", "QQQ"])
        refused_calls, n_ref7 = list(called), len(rows())
        ul, _ = quiet(FL.main, ["fleet.py", "update", "--only", "QQQ", "--live-fault", "QQQ needs the r217 hotfix now"])
        ck_, _ = quiet(FL.main, ["fleet.py", "repoint", "https://x/OTV5.git", "--check-only"])
        fl, _ = quiet(FL.main, ["fleet.py", "flash", "https://x/OTV5.git", "--sha", "abc1234", "--only", "NEW"])
        ls, _ = quiet(FL.main, ["fleet.py", "list"])
        r7 = rows()
    finally:
        DW.now_et = real_now
        config.MOCK_AWS = real_mock
        for n, f in saved.items():
            setattr(FL, n, f)
    ck("DW7", (u, rp, ri) == (3, 3, 3) and refused_calls == [] and n_ref7 == 3 and ul == 0
       and called == ["update", "repoint-check", "flash", "list"] and r7[-1]["decision"] == "live-fault"
       and r7[-1]["tool"] == "fleet.py update" and len(r7) == 4,
       "rcs %s calls %r rows %r" % ((u, rp, ri, ul, ck_, fl, ls), called, [x["decision"] for x in r7]))

    # DW8 — the real deploy.sh + the real guard, now
    inside_now = DW.inside(DW.now_et())[0]
    reset()
    p = subprocess.run(["bash", os.path.join(ROOT, "tools", "deploy.sh")], capture_output=True, text=True,
                       env={"HOME": home, "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                            "DTP_DEPLOY_WINDOW_LOG": LOG}, timeout=120)
    out8 = p.stdout + p.stderr
    ck("DW8", (p.returncode == 3 and "REFUSED" in out8) if inside_now else (p.returncode == 1 and "no .tar" in out8),
       "inside=%s rc %s %r" % (inside_now, p.returncode, out8[-200:]))

    # DW9 — not a knob
    src = open(os.path.join(ROOT, "deploy_window.py"), encoding="utf-8").read()
    envs = set(re.findall(r"os\.environ(?:\.get)?[\[(]\s*\"([A-Z_]+)\"", src))
    cfg = open(os.path.join(ROOT, "config.py"), encoding="utf-8").read()
    ck("DW9", envs == {"DTP_DEPLOY_WINDOW_LOG"} and not re.search(r"DEPLOY_WINDOW|NO_DEPLOY", cfg),
       "env reads %r" % envs)

    if FAILS:
        print("\nRED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
        return 1
    print("\nGREEN — no fleet deploy or restart from the 09:15 wake to the close without a logged --live-fault reason: "
          "deploy.sh, wake_and_bake full/bake and fleet.py update/repoint/reinstall (DW1-DW9)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:                                   # noqa: BLE001
        print(f"\nRED — the gate could not run: {type(exc).__name__}: {exc}")
        sys.exit(1)
