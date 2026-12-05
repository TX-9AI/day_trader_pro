#!/usr/bin/env python3
"""
day_trader_pro/tests/check_pager.py  v1.1
v1.1  2026-12-05  dtp r603 FOLLOW.1 — THE ROUTER FOLLOWS A BOX FROM ITS START, SO ITS BOOT PAGE GOES VIA CONTROL
                  (pager.py v0.3.0; REC-20261125-7). G11 now pins FRESH_WINDOW_S 0 (the ladder is for a stream that was
                  up once, or a box past its fresh window). NEW G15-G20:
  G15 discover() follows a PENDING box with an address as well as a running one; stopped / stopping / no address are not
  G16 a stream that has never come up retries every FRESH_RETRY_S (flat) inside FRESH_WINDOW_S, not on the ladder
  G17 ...with ConnectTimeout=FRESH_CONNECT_TIMEOUT_S; once the stream was up, the configured ConnectTimeout again
  G18 a new START row in the power ledger rescans at once and every FAST_RESCAN_S for FAST_WINDOW_S, then the slow
      rescan again; a STOP row, and START rows already in the ledger at start, do not
  G19 end to end: a box started (ledger START) while the slow rescan sleeps is streamed and its control_ack file
      written within 2 s - before a boot page (12-04: UP 17-35 s after the start)
  G20 ack_first: the epoch of the first ack line down a box's stream, kept while heartbeats move ack_ok; a box that
      leaves discovery and comes back gets a new one
v1.0  2026-10-26  PAGE.1 — CONTROL FOLLOWS THE BOTS' `[page]` LINES (pager.py v0.1.0).

No network. The "box" is a local bash running pager.py's OWN remote command against a temp
$HOME/options-trader/bot.log, so the real tail | grep, the catch-up grep and its markers are what is driven; only
the ssh hop is replaced (pager.stream_argv). EC2 is replaced by a dict (discover_fn).

  G1  pager.py imports; PAGE_CODES is the fixed sixteen-code table
  G2  a page line parses and renders `<SYM> <CODE> [ref] @HH:MM:SS ET` from the UTC stamp (EDT, EST, ",mmm")
  G3  non-page lines are ignored (an ALERT line, another logger's "[page] " text, a bare line)
  G4  a code outside the table is dropped and counted, nothing printed
  G5  a duplicate (box, ts, code, ref) prints once; the same ts with another code prints
  G6  the stream: pages written to bot.log after the start print; pages already in it before the start do not
  G7  a dropped stream reconnects and catches up the pages written while down, without reprinting any
  G8  ...including a page that rotated into bot.log.1 while down
  G9  the remote command lives while its stdin is open and dies (tail with it) when the connection closes
  G10 --once prints only the given ET day's pages, oldest first, from bot.log.1 and bot.log, and returns
  G11 the reconnect backoff doubles from the floor and stops at the ceiling
  G12 the real argv is ssh_util.ssh_argv's (key, BatchMode, accept-new, ConnectTimeout) plus ServerAlive
  G13 SIGTERM: `pager.py` exits 0 promptly and leaves no child running
  G14 Pager.shutdown() ends the follow loop and leaves no stand-in, tail or grep running

BORN RED on dtp 2d8adf9: G1 (pager.py absent; every later check fails with it)
v1.1 BORN RED on the r598 chain tree fda613b (pager.py v0.2.1): G15, G16, G17, G18, G19, G20 (G11 stays green there)
"""
import io
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FAILS = []
TMP = tempfile.mkdtemp(prefix="check_pager-")
LOG = os.path.join(TMP, "options-trader", "bot.log")
CODES = {"UP", "DN", "ENT", "EXT", "SUM", "HCF", "BLD", "SEE", "RCU", "EXR", "SLC", "ADP", "ORF", "PHN", "RCV", "MSG"}


def check(name, ok, detail=""):
    print("  {:<3} {}  {}".format(name, "PASS" if ok else "FAIL", "" if ok else detail))
    if not ok:
        FAILS.append(name)


def pline(ts, code, ref=""):
    return "%s [INFO ] notifications.pager: [page] %s%s" % (ts, code, (" " + ref) if ref else "")


def append(path, *lines):
    with open(path, "a") as fh:
        for ln in lines:
            fh.write(ln + "\n")


def utc(offset_s=0):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(time.time() + offset_s))


class Out(io.StringIO):
    def __init__(self):
        super().__init__()
        self.lk = threading.Lock()

    def write(self, s):
        with self.lk:
            return super().write(s)

    def lines(self):
        with self.lk:
            return [x for x in self.getvalue().splitlines() if x]


def wait_for(fn, timeout=12.0):
    t = time.time()
    while time.time() - t < timeout:
        if fn():
            return True
        time.sleep(0.1)
    return fn()


def local_argv(_box, _ip, command):
    return ["env", "HOME=%s" % TMP, "bash", "-c", command]


def strays():
    """Local processes still holding the fixture log (a tail the stream left behind)."""
    r = subprocess.run(["pgrep", "-af", TMP], capture_output=True, text=True)
    return [ln for ln in r.stdout.splitlines() if "drive.py" not in ln]


def main():
    try:
        import pager
    except Exception as e:                                          # noqa: BLE001
        check("G1", False, "import pager raised %s: %s" % (type(e).__name__, e))
        for g in ("G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "G10", "G11", "G12", "G13", "G14", "G15", "G16",
                  "G17", "G18", "G19", "G20"):
            check(g, False, "no pager.py")
        return 1
    check("G1", set(pager.PAGE_CODES) == CODES, "PAGE_CODES=%r" % sorted(pager.PAGE_CODES))

    # G2 — parse + ET
    o = Out()
    pg = pager.Pager(out=o)
    pg.emit_line("QQQ", pline("2026-10-26 13:31:05", "ENT", "abcd1234"))        # EDT: UTC-4
    pg.emit_line("SPX", pline("2026-11-02 14:31:05,123", "UP"))                 # EST: UTC-5, with ms
    pg.emit_line("NVDA", "2026-10-26 23:59:59,999 [INFO ] notifications.pager: [page] SUM")
    want = ["QQQ ENT abcd1234 @09:31:05 ET", "SPX UP @09:31:05 ET", "NVDA SUM @19:59:59 ET"]
    check("G2", o.lines() == want, "got %r" % o.lines())

    # G3 — non-page lines
    o = Out()
    pg = pager.Pager(out=o)
    junk = ["2026-10-26 13:31:05 [INFO ] notifications.alert_manager: ALERT: OptionsBot STARTED | QQQ",
            "2026-10-26 13:31:05 [INFO ] __main__: operator typed [page] UP here",
            "[page] UP", "", "2026-10-26 13:31:05 [INFO ] notifications.pager: [page] UP extra token"]
    printed = [pg.emit_line("QQQ", ln) for ln in junk]
    check("G3", not any(printed) and o.lines() == [] and all(pager.parse(ln) is None for ln in junk),
          "printed=%r out=%r" % (printed, o.lines()))

    # G4 — unknown code
    o = Out()
    pg = pager.Pager(out=o)
    pg.emit_line("QQQ", pline("2026-10-26 13:31:05", "ZZZ", "x"))
    pg.emit_line("QQQ", pline("2026-10-26 13:31:06", "msg"))
    check("G4", o.lines() == [] and pg.dropped == 2, "out=%r dropped=%d" % (o.lines(), pg.dropped))

    # G5 — dupes
    o = Out()
    pg = pager.Pager(out=o)
    for _ in range(3):
        pg.emit_line("QQQ", pline("2026-10-26 13:31:05", "EXT", "t1"))
    pg.emit_line("QQQ", pline("2026-10-26 13:31:05", "SUM"))
    pg.emit_line("SPX", pline("2026-10-26 13:31:05", "EXT", "t1"))
    check("G5", o.lines() == ["QQQ EXT t1 @09:31:05 ET", "QQQ SUM @09:31:05 ET", "SPX EXT t1 @09:31:05 ET"],
          "got %r" % o.lines())

    # G6..G8 — the live stream, a drop, a catch-up
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    append(LOG, pline(utc(-3600), "UP"), "noise line")                  # before the start: never printed
    pager.stream_argv = local_argv
    pager.BACKOFF_MIN_S = 0.3
    o = Out()
    pg = pager.Pager(out=o)
    th = threading.Thread(target=pg.follow, kwargs={"discover_fn": lambda: {"QQQ": "127.0.0.1"}, "rescan_s": 3600},
                          daemon=True)
    th.start()
    wait_for(lambda: "QQQ" in pg.children, 5)
    time.sleep(pager.CATCHUP_DELAY_S + 1.0)                             # the catch-up has run; the tail is live
    t1 = utc()
    append(LOG, "%s [INFO ] __main__: tick" % t1, pline(t1, "ENT", "aaaa1111"), pline(t1, "ENT", "aaaa1111"),
           pline(t1, "BOGUS"))
    got6 = wait_for(lambda: len(o.lines()) >= 1, 8)
    time.sleep(0.5)
    check("G6", got6 and o.lines() == ["QQQ ENT aaaa1111 @%s ET" % pager.to_et(t1)], "got %r" % o.lines())

    # drop it: kill the stand-in's whole session, write while it is down
    first = pg.children.get("QQQ")
    if first is not None:
        os.killpg(first.pid, signal.SIGKILL)
    wait_for(lambda: pg.children.get("QQQ") is not first, 5)
    t2 = utc(1)
    append(LOG, pline(t2, "EXT", "aaaa1111"))                           # while down, in bot.log
    # rotate while down: bot.log -> bot.log.1, a new bot.log
    os.rename(LOG, LOG + ".1")
    t3 = utc(2)
    append(LOG, pline(t3, "SUM"))
    want7 = ["QQQ ENT aaaa1111 @%s ET" % pager.to_et(t1), "QQQ EXT aaaa1111 @%s ET" % pager.to_et(t2),
             "QQQ SUM @%s ET" % pager.to_et(t3)]
    wait_for(lambda: len(o.lines()) >= 3, 15)
    time.sleep(pager.CATCHUP_DELAY_S + 0.5)
    t4 = utc(3)
    append(LOG, pline(t4, "DN"))                                        # and the tail is live again
    wait_for(lambda: len(o.lines()) >= 4, 8)
    time.sleep(0.5)
    lines = o.lines()
    check("G7", lines[:2] == want7[:2] and lines[3:] == ["QQQ DN @%s ET" % pager.to_et(t4)] and len(lines) == 4
          and len(set(lines)) == len(lines), "got %r" % lines)
    check("G8", len(lines) >= 3 and lines[2] == want7[2], "got %r" % lines)
    pg.shutdown()
    th.join(timeout=10)
    time.sleep(0.5)
    left = strays()
    check("G14", not th.is_alive() and not left, "thread alive=%s strays=%r" % (th.is_alive(), left))

    # G9 — the remote command dies with its connection
    p = subprocess.Popen(local_argv("QQQ", "", pager.remote_command(True)), stdin=subprocess.PIPE,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    time.sleep(2.0)
    alive_open = p.poll() is None
    p.stdin.close()                                                     # what the ssh channel closing looks like
    try:
        p.wait(timeout=5)
        died = True
    except subprocess.TimeoutExpired:
        died = False
        os.killpg(p.pid, signal.SIGKILL)
    time.sleep(0.5)
    left = strays()
    check("G9", alive_open and died and not left, "alive_while_open=%s died_on_close=%s strays=%r"
          % (alive_open, died, left))

    # G10 — --once
    os.unlink(LOG + ".1")
    os.unlink(LOG)
    append(LOG + ".1", pline("2026-10-25 15:00:00", "UP"), pline("2026-10-26 03:59:59", "SUM"),   # 10-25 ET both
           pline("2026-10-26 13:15:01", "UP"))
    append(LOG, pline("2026-10-27 01:00:00", "DN"), pline("2026-10-26 14:00:00", "ENT", "bbbb2222"),
           pline("2026-10-26 14:00:00", "WHAT"), "2026-10-26 14:00:01 [INFO ] __main__: not a page")
    o = Out()
    pg = pager.Pager(out=o)
    t = time.time()
    pg.once({"QQQ": "127.0.0.1"}, day="2026-10-26")
    check("G10", o.lines() == ["QQQ UP @09:15:01 ET", "QQQ ENT bbbb2222 @10:00:00 ET", "QQQ DN @21:00:00 ET"]
          and pg.dropped == 1 and time.time() - t < 10, "got %r dropped=%d" % (o.lines(), pg.dropped))

    # G11 — backoff ladder
    times = []

    def failing(_b, _i, _c):
        times.append(time.time())
        return ["false"]
    pager.stream_argv = failing
    pager.BACKOFF_MIN_S, pager.BACKOFF_MAX_S = 0.1, 0.4
    pager.FRESH_WINDOW_S = 0.0                                      # v1.1: the ladder, not the fresh retry
    pg = pager.Pager(out=Out())
    ev = threading.Event()
    th = threading.Thread(target=pg.follow_box, args=("QQQ", "x", ev), daemon=True)
    th.start()
    wait_for(lambda: len(times) >= 6, 6)
    ev.set()
    th.join(timeout=3)
    gaps = [round(b - a, 2) for a, b in zip(times, times[1:])][:5]
    ok11 = len(gaps) == 5 and 0.08 <= gaps[0] < 0.18 and 0.18 <= gaps[1] < 0.3 and all(0.38 <= g < 0.55
                                                                                        for g in gaps[2:])
    check("G11", ok11, "gaps=%r" % gaps)
    pager.stream_argv = local_argv

    # G12 — the real argv
    import importlib
    import config
    real = importlib.reload(pager)
    argv = real.stream_argv("QQQ", "10.1.2.3", "CMD")
    ok12 = (argv[:2] == ["ssh", "-i"] and argv[2] == config.SSH_KEY_PATH and "BatchMode=yes" in argv
            and "StrictHostKeyChecking=accept-new" in argv and "ConnectTimeout=%d" % config.SSH_CONNECT_TIMEOUT in argv
            and "ServerAliveInterval=30" in argv and argv[-2:] == ["%s@10.1.2.3" % config.SSH_USER, "CMD"])
    check("G12", ok12, "argv=%r" % argv)

    # G13 — SIGTERM on the real entry point (EC2 and ssh replaced by a driver; no network)
    drv = os.path.join(TMP, "drive.py")
    with open(drv, "w") as fh:
        fh.write("import sys; sys.path.insert(0, %r)\n"
                 "import pager\n"
                 "pager.stream_argv = lambda b, i, c: ['env', 'HOME=%s', 'bash', '-c', c]\n"
                 "pager.discover = lambda: {'QQQ': '127.0.0.1', 'SPX': '127.0.0.2'}\n"
                 "sys.exit(pager.main([]))\n" % (ROOT, TMP))
    p = subprocess.Popen([sys.executable, drv], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(3.0)
    p.send_signal(signal.SIGTERM)
    try:
        out, err = p.communicate(timeout=10)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        p.kill()
        out, err = p.communicate()
        rc = "hung"
    time.sleep(0.5)
    left = strays()
    check("G13", rc == 0 and not left and "following" in err, "rc=%r strays=%r err=%r" % (rc, left, err[-200:]))

    follow_checks()

    print("")
    if FAILS:
        print("FAILED: {}".format(", ".join(FAILS)))
        return 1
    print("ALL PASS (20)")
    return 0


def follow_checks():
    """v1.1 (dtp r603 FOLLOW.1): G15-G20 on a freshly loaded pager."""
    import importlib
    import types
    import pager as _p
    pg_mod = importlib.reload(_p)

    # G15 — discover() follows pending as well as running
    fake = types.ModuleType("ec2ops")
    fake.describe_by_tag = lambda: {
        "QQQ": {"state": "running", "private_ip": "10.0.0.1"}, "SPX": {"state": "pending", "private_ip": "10.0.0.2"},
        "CVX": {"state": "stopped", "private_ip": "10.0.0.3"}, "UNH": {"state": "stopping", "private_ip": "10.0.0.4"},
        "TSLA": {"state": "pending", "private_ip": ""}}
    fake.POWER_LOG = os.path.join(TMP, "unused_power.log")
    saved = sys.modules.get("ec2ops")
    sys.modules["ec2ops"] = fake
    try:
        got = pg_mod.discover()
    except Exception as e:                                          # noqa: BLE001
        got = "raised %s" % e
    finally:
        if saved is not None:
            sys.modules["ec2ops"] = saved
        else:
            sys.modules.pop("ec2ops", None)
    check("G15", got == {"QQQ": "10.0.0.1", "SPX": "10.0.0.2"}, "got %r" % (got,))

    # G16 — a never-up stream retries flat inside its fresh window
    times = []

    def failing(_b, _i, _c):
        times.append(time.time())
        return ["false"]
    pg_mod.stream_argv = failing
    pg_mod.BACKOFF_MIN_S, pg_mod.BACKOFF_MAX_S = 0.4, 3.0
    pg_mod.FRESH_RETRY_S, pg_mod.FRESH_WINDOW_S = 0.1, 30.0
    pg = pg_mod.Pager(out=Out())
    ev = threading.Event()
    th = threading.Thread(target=pg.follow_box, args=("QQQ", "x", ev), daemon=True)
    th.start()
    wait_for(lambda: len(times) >= 7, 6)
    ev.set()
    th.join(timeout=5)
    gaps = [round(b - a, 2) for a, b in zip(times, times[1:])][:6]
    check("G16", len(gaps) == 6 and all(g < 0.3 for g in gaps), "gaps=%r" % gaps)

    # G17 — fresh ConnectTimeout, then the configured one once up
    seen, ups = [], [False, True, False]
    pg = pg_mod.Pager(out=Out())
    ev = threading.Event()
    pg_mod.stream_argv = lambda _b, _i, c: ["ssh", "-o", "ConnectTimeout=12", "-o", "BatchMode=yes", "u@h", c]

    def fake_run(_box, argv, _own):
        seen.append(list(argv))
        if len(seen) >= 3:
            ev.set()
        return ups[len(seen) - 1] if len(seen) <= 3 else False
    pg._run_child = fake_run
    pg_mod.FRESH_RETRY_S = 0.05
    pg_mod.BACKOFF_MIN_S = 0.05
    th = threading.Thread(target=pg.follow_box, args=("QQQ", "x", ev), daemon=True)
    th.start()
    th.join(timeout=5)
    fct = "ConnectTimeout=%d" % int(getattr(pg_mod, "FRESH_CONNECT_TIMEOUT_S", -1))
    ok17 = (len(seen) >= 3 and fct in seen[0] and "ConnectTimeout=12" not in seen[0] and fct in seen[1]
            and "ConnectTimeout=12" in seen[2] and fct not in seen[2] and seen[2][-1] == seen[0][-1])
    check("G17", ok17, "argvs=%r" % [a[:5] for a in seen])

    # G18 — the power ledger's START row: rescan now, fast for the window, then slow
    plog = os.path.join(TMP, "fleet_power.log")
    append(plog, "2026-12-04 09:15:04 ET  START  i-old  caller=orchestrator.py:279:main  pid=1  argv=old")
    scans = []
    pg_mod.FAST_RESCAN_S, pg_mod.FAST_WINDOW_S, pg_mod.POWER_POLL_S = 0.3, 2.0, 0.1
    pg = pg_mod.Pager(out=Out())
    th = threading.Thread(target=pg.follow, kwargs={"discover_fn": lambda: scans.append(time.time()) or {},
                                                    "rescan_s": 300.0, "power_log": plog}, daemon=True)
    try:
        th.start()
        time.sleep(1.0)
        n_idle = len(scans)                                         # 1: the start scan only (old START ignored)
        append(plog, "2026-12-05 08:30:00 ET  STOP   i-1  caller=x  pid=2  argv=x")
        time.sleep(0.8)
        n_stop = len(scans)                                         # still 1: a STOP is not a start
        t_start = time.time()
        append(plog, "2026-12-05 09:15:04 ET  START  i-1,i-2  caller=orchestrator.py:279:main  pid=3  argv=o")
        wait_for(lambda: len(scans) > n_stop, 2)
        first = (scans[n_stop] - t_start) if len(scans) > n_stop else None
        time.sleep(2.6)
        n_fast = len(scans)
        time.sleep(1.2)
        n_after = len(scans)
    finally:
        pg.stop.set()
        th.join(timeout=5)
    ok18 = (n_idle == 1 and n_stop == 1 and first is not None and first < 0.5 and n_fast - n_stop >= 5
            and n_after == n_fast)
    check("G18", ok18, "idle=%d stop=%d first=%r fast=%d after=%d" % (n_idle, n_stop, first, n_fast, n_after))

    # G19 — end to end: started box streamed and acked within 2 s of its START row
    pg_mod = importlib.reload(_p)
    pg_mod.stream_argv = local_argv
    ack_file = os.path.join(TMP, ".optbot", "control_ack")
    if os.path.exists(ack_file):
        os.unlink(ack_file)
    plog2 = os.path.join(TMP, "fleet_power2.log")
    append(plog2, "2026-12-04 16:05:00 ET  STOP   i-1  caller=eod  pid=1  argv=eod")
    fleet = {}
    pg = pg_mod.Pager(out=Out(), ack=True)
    th = threading.Thread(target=pg.follow, kwargs={"discover_fn": lambda: dict(fleet), "rescan_s": 300.0,
                                                    "power_log": plog2}, daemon=True)
    try:
        th.start()
        time.sleep(1.0)
        t0 = time.time()
        fleet["QQQ"] = "127.0.0.1"                                  # pending at EC2 the moment the start was asked
        append(plog2, "2026-12-05 09:15:04 ET  START  i-1  caller=orchestrator.py:279:main  pid=3  argv=o")
        wait_for(lambda: os.path.exists(ack_file), 4)
        dt19 = (time.time() - t0) if os.path.exists(ack_file) else None
        first_ack = dict(getattr(pg, "ack_first", {}))
        time.sleep(1.2)
    finally:
        pg.shutdown()
        th.join(timeout=10)
    ok19 = dt19 is not None and dt19 < 2.0 and "QQQ" in first_ack and first_ack["QQQ"] - t0 < 2.0
    check("G19", ok19, "ack after %r s; ack_first=%r" % (dt19, first_ack))

    # G20 — ack_first stays while heartbeats move ack_ok; a returning box gets a new one
    pg_mod.HB_S = 0.3
    fleet2 = {"QQQ": "127.0.0.1"}
    pg = pg_mod.Pager(out=Out(), ack=True)
    th = threading.Thread(target=pg.follow, kwargs={"discover_fn": lambda: dict(fleet2), "rescan_s": 0.5},
                          daemon=True)
    try:
        th.start()
        wait_for(lambda: "QQQ" in getattr(pg, "ack_first", {}), 4)
        f1 = getattr(pg, "ack_first", {}).get("QQQ")
        time.sleep(1.2)
        last1 = pg.ack_ok.get("QQQ")
        f1b = getattr(pg, "ack_first", {}).get("QQQ")
        fleet2.clear()
        wait_for(lambda: "QQQ" not in pg.streams, 4)
        gone = "QQQ" not in getattr(pg, "ack_first", {"QQQ": 1})
        fleet2["QQQ"] = "127.0.0.1"
        wait_for(lambda: getattr(pg, "ack_first", {}).get("QQQ", 0) > (last1 or 0), 4)
        f2 = getattr(pg, "ack_first", {}).get("QQQ")
    finally:
        pg.shutdown()
        th.join(timeout=10)
    ok20 = (f1 is not None and f1b == f1 and last1 is not None and last1 > f1 and gone and f2 is not None
            and f2 > last1)
    check("G20", ok20, "first=%r first_later=%r last=%r gone=%r second=%r" % (f1, f1b, last1, gone, f2))


if __name__ == "__main__":
    try:
        rc = main()
    finally:
        subprocess.run(["pkill", "-f", TMP], capture_output=True)
        shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(rc)
