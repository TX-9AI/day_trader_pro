#!/usr/bin/env python3
"""
day_trader_pro/tests/check_stall_units.py  v1.0
v1.0  2026-12-29  dtp r638 / WATCH.2 (REC-20261228-5) — the hourly stall check names every dtp unit that is still
      failed and never writes "no failed dtp unit" unless both managers were read and none is failed. 12-25 the daily
      recap's holiday run failed at 22:00 UTC; the 17:43 ET check pushed it once, then every hourly line until its
      next good run (12-28 22:05 UTC) read "no failed dtp unit".
No systemd, no Telegram, no network: systemctl is a fake (SU6 runs the real _systemctl_run on stub binaries); the
state and log directory is a throwaway.
  SU1  failed_units reads the system AND the user manager (--user), only failed dtp-* units, a user unit keyed
       "<unit> (user)", each with its StateChangeTimestamp; it returns (units, unread)
  SU2  a manager whose read raises is named in unread ("system manager (...)") and the other manager is still read;
       a failing stamp read keeps the unit with an empty stamp
  SU3  the 12-25 replay through cmd_stall: the first run pushes the failed recap once (rc 1); the next runs push
       nothing (rc 0) but EVERY line names dtp-daily-recap.service as STILL FAILED with its stamp; no line says
       "no failed dtp unit" while it is failed; once it is gone the OK line returns; a new failure stamp pushes again
  SU4  an unread manager: the line says "failed dtp units NOT READ" and names it, never "no failed dtp unit"; a still
       failed unit beside a new finding is named in the same push
  SU5  a failed user-manager unit is pushed once and named "(user)" on the later lines
  SU6  the real _systemctl_run: a non-zero rc raises (never read as none), a --user call gets XDG_RUNTIME_DIR
       /run/user/<uid> when unset (an existing value is kept), and failed_units uses it by default
  SU7  control_watch v1.3 with its dated r638 changelog line
"""
import contextlib
import io
import os
import shutil
import stat
import sys
import tempfile
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
for p in (ROOT, TOOLS):
    if p not in sys.path:
        sys.path.insert(0, p)

WORK = tempfile.mkdtemp(prefix="check_stall_units.")
os.environ["DTP_CONTROL_WATCH_DIR"] = os.path.join(WORK, "state")
os.environ.pop("CONTROL_WATCH_AWS", None)
import control_watch as cw  # noqa: E402
import ettime  # noqa: E402

ET = ettime.ET
FAILS = []
N = [0]
DAY = "2026-12-25"
STAMP = "Fri 2026-12-25 22:00:05 UTC"
RECAP = "dtp-daily-recap.service"


def _crashed(etype, exc, tb):
    import traceback
    traceback.print_exception(etype, exc, tb)
    shutil.rmtree(WORK, ignore_errors=True)
    print("RED — crashed after %d checks (%s: %s); failed before it: %s"
          % (N[0], etype.__name__, str(exc)[:80], " ".join(FAILS) or "none"), flush=True)
    sys.exit(1)


sys.excepthook = _crashed


def check(cid, ok, msg=""):
    N[0] += 1
    print("%s %s %s" % ("PASS" if ok else "FAIL", cid, msg))
    if not ok:
        FAILS.append(cid)


def at(hm, day=DAY):
    h, m = (int(x) for x in hm.split(":"))
    return datetime(*(int(x) for x in day.split("-")), h, m, tzinfo=ET)


def reset_state():
    shutil.rmtree(cw.STATE_DIR, ignore_errors=True)
    os.makedirs(cw.STATE_DIR, exist_ok=True)


def stall_lines():
    out = []
    for root, _d, files in os.walk(cw.STATE_DIR):
        for f in sorted(files):
            if f.startswith("stall-") and f.endswith(".log"):
                with open(os.path.join(root, f), encoding="utf-8", errors="replace") as fh:
                    out += [l.rstrip("\n") for l in fh if l.strip()]
    return out


class Pushes(list):
    def __call__(self, kind, text, direct=False):
        self.append((kind, text))
        return "router"


def fake_run(system, user, fail=(), stamp_fail=()):
    """system / user: {unit: stamp}; fail: managers whose list-units raises; stamp_fail: units whose show raises."""
    calls = []

    def run(argv):
        calls.append(list(argv))
        mgr = "user" if "--user" in argv else "system"
        units = user if mgr == "user" else system
        if "list-units" in argv:
            if mgr in fail:
                raise RuntimeError("rc 1 Failed to connect to bus")
            if "--state=failed" not in argv or "dtp-*" not in argv:
                return ""
            rows = ["%s loaded failed failed some unit" % u for u in units]
            rows.append("other-thing.service loaded failed failed not ours")
            return "\n".join(rows) + "\n"
        if "show" in argv:
            u = argv[-1]
            if u in stamp_fail:
                raise RuntimeError("rc 1")
            return units.get(u, "") + "\n"
        return ""
    run.calls = calls
    return run


def stall(hm, units_fn, pushes, day=DAY):
    with contextlib.redirect_stdout(io.StringIO()):
        return cw.cmd_stall(day, now=at(hm, day), no_post=False, deliver_fn=pushes, locks=(),
                            proc_locks=os.path.join(WORK, "none"), units_fn=units_fn,
                            planned=os.path.join(WORK, "none.tsv"))


# ── SU1 both managers ───────────────────────────────────────────────────────────────────────────────────────────────
r1 = fake_run({RECAP: STAMP}, {"dtp-userjob.service": "Sat 2026-12-26 01:00:00 UTC"})
g1 = cw.failed_units(r1)
lists = [c for c in r1.calls if "list-units" in c]
check("SU1", isinstance(g1, tuple) and len(g1) == 2
      and g1[0] == {RECAP: STAMP, "dtp-userjob.service (user)": "Sat 2026-12-26 01:00:00 UTC"} and g1[1] == []
      and len(lists) == 2 and any("--user" in c for c in lists) and any("--user" not in c for c in lists)
      and all("--state=failed" in c for c in lists),
      "system + user manager read, dtp-* failed only: %s" % (g1,))

# ── SU2 a manager that cannot be read ───────────────────────────────────────────────────────────────────────────────
g2 = cw.failed_units(fake_run({RECAP: STAMP}, {"dtp-userjob.service": "x"}, fail=("system",)))
g2b = cw.failed_units(fake_run({RECAP: STAMP}, {}, stamp_fail=(RECAP,)))
check("SU2", isinstance(g2, tuple) and g2[0] == {"dtp-userjob.service (user)": "x"} and len(g2[1]) == 1
      and g2[1][0].startswith("system manager") and g2b[0] == {RECAP: ""} and g2b[1] == [],
      "unread system manager named, user still read: %s; stamp read fails -> %s" % (g2, g2b))

# ── SU3 the 12-25 replay ────────────────────────────────────────────────────────────────────────────────────────────
reset_state()
p3 = Pushes()
f3 = lambda: cw.failed_units(fake_run({RECAP: STAMP}, {}))  # noqa: E731
rc3 = [stall(hm, f3, p3) for hm in ("17:43", "18:43", "19:43")]
L3 = stall_lines()
rc3b = stall("20:43", lambda: cw.failed_units(fake_run({}, {})), p3)
L3b = stall_lines()
NEW_STAMP = "Mon 2026-12-28 22:00:05 UTC"
rc3c = stall("21:43", lambda: cw.failed_units(fake_run({RECAP: NEW_STAMP}, {})), p3)
check("SU3", rc3 == [1, 0, 0] and len(p3) == 2 and RECAP in p3[0][1] and STAMP in p3[0][1]
      and len(L3) == 3 and all(RECAP in l and STAMP in l for l in L3)
      and all("STILL FAILED" in l for l in L3[1:]) and not any("no failed dtp unit" in l for l in L3)
      and rc3b == 0 and "no failed dtp unit" in L3b[-1] and RECAP not in L3b[-1]
      and rc3c == 1 and NEW_STAMP in p3[1][1],
      "rc %s pushes %d; lines: %s" % (rc3 + [rc3b, rc3c], len(p3), [l[9:90] for l in L3b]))

# ── SU4 unread manager + still failed beside a new finding ──────────────────────────────────────────────────────────
reset_state()
p4 = Pushes()
rc4 = stall("10:43", lambda: cw.failed_units(fake_run({}, {}, fail=("user",))), p4)
L4 = stall_lines()
reset_state()
p4b = Pushes()
stall("10:43", lambda: cw.failed_units(fake_run({RECAP: STAMP}, {})), p4b)
stall("11:43", lambda: cw.failed_units(fake_run({RECAP: STAMP, "dtp-heartbeat.service": "S2"}, {})), p4b)
check("SU4", rc4 == 0 and len(L4) == 1 and "NOT READ" in L4[0] and "user manager" in L4[0]
      and "no failed dtp unit" not in L4[0] and len(p4) == 0
      and len(p4b) == 2 and "dtp-heartbeat.service failed (S2)" in p4b[1][1] and "STILL FAILED" in p4b[1][1]
      and RECAP in p4b[1][1],
      "unread: %s; second push: %s" % ([l[9:110] for l in L4], p4b[-1][1][:120] if p4b else None))

# ── SU5 a user-manager unit ─────────────────────────────────────────────────────────────────────────────────────────
reset_state()
p5 = Pushes()
f5 = lambda: cw.failed_units(fake_run({}, {"dtp-userjob.service": "U1"}))  # noqa: E731
rc5 = [stall(hm, f5, p5) for hm in ("10:43", "11:43")]
L5 = stall_lines()
check("SU5", rc5 == [1, 0] and len(p5) == 1 and "dtp-userjob.service (user) failed (U1)" in p5[0][1]
      and "dtp-userjob.service (user)" in L5[-1] and "STILL FAILED" in L5[-1],
      "user unit: rc %s, %s" % (rc5, [l[9:100] for l in L5]))

# ── SU6 the real _systemctl_run ─────────────────────────────────────────────────────────────────────────────────────
binr = os.path.join(WORK, "bin")
os.makedirs(binr)
env_stub = os.path.join(binr, "envstub")
with open(env_stub, "w") as fh:
    fh.write("#!/bin/sh\necho \"XDG=${XDG_RUNTIME_DIR:-}\"\n")
bad_stub = os.path.join(binr, "badstub")
with open(bad_stub, "w") as fh:
    fh.write("#!/bin/sh\necho 'Failed to connect to bus: No medium found' >&2\nexit 1\n")
for f in (env_stub, bad_stub):
    os.chmod(f, os.stat(f).st_mode | stat.S_IXUSR)
saved = os.environ.pop("XDG_RUNTIME_DIR", None)
try:
    o_user = cw._systemctl_run([env_stub, "--user", "list-units"]).strip()
    o_sys = cw._systemctl_run([env_stub, "list-units"]).strip()
    os.environ["XDG_RUNTIME_DIR"] = "/run/user/keep"
    o_keep = cw._systemctl_run([env_stub, "--user"]).strip()
finally:
    if saved is None:
        os.environ.pop("XDG_RUNTIME_DIR", None)
    else:
        os.environ["XDG_RUNTIME_DIR"] = saved
raised = None
try:
    cw._systemctl_run([bad_stub, "list-units"])
except Exception as exc:  # noqa: BLE001
    raised = str(exc)
_real = cw._systemctl_run
cw._systemctl_run = fake_run({RECAP: STAMP}, {}, fail=("user",))
try:
    g6 = cw.failed_units()
finally:
    cw._systemctl_run = _real
check("SU6", o_user == "XDG=/run/user/%d" % os.getuid() and o_sys == "XDG=" and o_keep == "XDG=/run/user/keep"
      and raised is not None and "rc 1" in raised
      and g6[0] == {RECAP: STAMP} and len(g6[1]) == 1 and g6[1][0].startswith("user manager"),
      "user env %r, system env %r, kept %r, rc!=0 raises %r, default run %s" % (o_user, o_sys, o_keep, raised, g6))

# ── SU7 version ─────────────────────────────────────────────────────────────────────────────────────────────────────
with open(os.path.join(TOOLS, "control_watch.py"), encoding="utf-8") as fh:
    src = fh.read()
check("SU7", cw.__version__ == "1.3" and "day_trader_pro/tools/control_watch.py — v1.3\n" in src
      and "\nv1.3  2026-12-29  dtp r638 / WATCH.2" in src, "control_watch v%s" % cw.__version__)

shutil.rmtree(WORK, ignore_errors=True)
if FAILS:
    print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
    sys.exit(1)
print("GREEN — every failed dtp unit (system or user manager) is named on every stall line while it stays failed, "
      "pushed once per failure, and an unread manager is never \"no failed dtp unit\" (%d checks)" % N[0])
