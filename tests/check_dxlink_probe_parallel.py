#!/usr/bin/env python3
"""
day_trader_pro/tests/check_dxlink_probe_parallel.py  v1.0
v1.0  2026-12-15  dtp r613 / FEED.14b — THE DXLINK PROBE STAYS PARALLEL, ITS OUTPUT STAYS THE v1.3 OUTPUT, AND THE UNIT'S
      TIMEOUT CLEARS ITS WORST CASE. REC-20261214-7: dtp-dxlink-probe.service failed 2026-12-14 16:30 ET (about 22
      nodes probed one after another, 9 dead at the 5 s connect timeout, > TimeoutStartSec=50).

No network: every probe is a fake prober; the unit file is read from the repo (tools/dtp-dxlink-probe.service).
  PP1  run() probes concurrently: 16 nodes of 0.3 s each finish in under half the sequential time, more than one
       probe is in flight at once
  PP2  the pool is bounded: 2 <= WORKERS <= 16, 40 nodes never put more than WORKERS probes in flight
  PP3  the per-node timeout is unchanged: TIMEOUT_S 5 s by default, probe()'s default timeout is TIMEOUT_S, and the
       prober is called once per node with the ip alone (as v1.3 called it)
  PP4  output format and order: the printed lines for a fixed fixture, whose probes COMPLETE in reverse order, equal the
       v1.3 lines pinned below, byte for byte
  PP5  results: the status file written and the transition messages equal the sequential v1.3 computation
       ({ip: prober(ip) for ip in found} through update()) in content and order, over three successive runs
  PP6  tools/dtp-dxlink-probe.service TimeoutStartSec >= the worst case (discovery 30 s + ceil(32 nodes / workers) x
       3 x timeout) + 30 s margin, computed here independently and by dxlink_probe.worst_case_s(); the old 50 fails it
  PP7  the controls: the v1.3 sequential comprehension restored in run() is caught by PP1's test, and a changed print
       format is caught by PP4's test
  PP8  no nodes: run() prints "0 node(s): 0 up" and writes a status file with no nodes
"""
import ast
import contextlib
import importlib.util
import io
import json
import os
import re
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)
os.environ.pop("DTP_DXPROBE_TIMEOUT_S", None)
SRC_PATH = os.path.join(ROOT, "tools", "dxlink_probe.py")
UNIT_PATH = os.path.join(ROOT, "tools", "dtp-dxlink-probe.service")
TMP = tempfile.mkdtemp(prefix="check_dxlink_probe_parallel_")
os.environ["DTP_DXPROBE_VAR"] = TMP
os.environ["DTP_DXPROBE_STATUS"] = os.path.join(TMP, "status.json")
import dxlink_probe as P  # noqa: E402

FAILS, RAN = [], []
DESIGN_NODES, DISCOVERY_S, MARGIN_S = 32, 30, 30


def ck(n, ok, msg):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg}")
    if not ok:
        FAILS.append(n)


def load_variant(src, name):
    spec = importlib.util.spec_from_loader(name, loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__file__ = SRC_PATH
    exec(compile(src, SRC_PATH, "exec"), mod.__dict__)
    return mod


class Meter:
    """A fake prober that sleeps and counts how many probes are in flight at once."""

    def __init__(self, delay, answer=None):
        self.delay, self.answer = delay, answer or {}
        self.lock = threading.Lock()
        self.cur = self.peak = 0
        self.calls = []

    def __call__(self, *a, **kw):
        with self.lock:
            self.calls.append((a, kw))
            self.cur += 1
            self.peak = max(self.peak, self.cur)
        try:
            d = self.delay(a[0]) if callable(self.delay) else self.delay
            time.sleep(d)
            return dict(self.answer.get(a[0]) or {"state": "up", "code": 101, "latency_ms": 12.0,
                                                  "detail": "HTTP/1.1 101 Switching Protocols"})
        finally:
            with self.lock:
                self.cur -= 1


def concurrency(mod, n, delay):
    ips = ["10.9.%d.%d" % (i // 200, i % 200 + 1) for i in range(n)]
    found = {ip: ["seed"] for ip in ips}
    m = Meter(delay)
    t0 = time.monotonic()
    with contextlib.redirect_stdout(io.StringIO()):
        mod.run(dry=True, prober=m, cand=(found, {"seed": "%d node(s)" % n}), now=1000.0,
                status_path=os.path.join(TMP, "conc.json"))
    return time.monotonic() - t0, m


def parallel_ok(mod):
    el, m = concurrency(mod, 16, 0.3)
    return el < 16 * 0.3 / 2 and m.peak > 1, el, m.peak


# ── PP1: parallel ─────────────────────────────────────────────────────────────────────────────────────────────
ok1, el1, pk1 = parallel_ok(P)
ck("PP1", ok1, "16 nodes x 0.3 s: %.2f s (sequential would be 4.8 s), peak in flight %d" % (el1, pk1))

# ── PP2: bounded ──────────────────────────────────────────────────────────────────────────────────────────────
W = getattr(P, "WORKERS", None)
el2, m2 = concurrency(P, 40, 0.05)
_tree = ast.parse(open(SRC_PATH, encoding="utf-8").read())
_pa = [f for f in _tree.body if isinstance(f, ast.FunctionDef) and f.name == "probe_all"]
_pool = bool(_pa) and any(isinstance(c, ast.Attribute) and c.attr == "ThreadPoolExecutor" for c in ast.walk(_pa[0]))
ck("PP2", isinstance(W, int) and 2 <= W <= 16 and 1 < m2.peak <= W and _pool,
   "WORKERS=%s, 40 nodes peak in flight %d, probe_all uses ThreadPoolExecutor: %s" % (W, m2.peak, _pool))

# ── PP3: per-node timeout and call shape unchanged ───────────────────────────────────────────────────────────
import inspect  # noqa: E402
_dflt = inspect.signature(P.probe).parameters["timeout"].default
_shapes = {(len(a), tuple(sorted(kw))) for a, kw in m2.calls}
ck("PP3", P.TIMEOUT_S == 5.0 and _dflt == P.TIMEOUT_S and _shapes == {(1, ())} and len(m2.calls) == 40
   and sorted(a[0] for a, _ in m2.calls) == sorted("10.9.%d.%d" % (i // 200, i % 200 + 1) for i in range(40)),
   "TIMEOUT_S=%s, probe default %s, call shapes %s, %d calls for 40 nodes" % (P.TIMEOUT_S, _dflt, _shapes,
                                                                                 len(m2.calls)))

# ── PP4: the pinned v1.3 output for a fixture whose probes finish in reverse order ───────────────────────────
FIX_ANS = {
    "10.0.0.1": {"state": "up", "code": 101, "latency_ms": 41.26, "detail": "HTTP/1.1 101 Switching Protocols"},
    "10.0.0.2": {"state": "unreachable", "code": None, "latency_ms": None, "detail": "connect: timed out"},
    "10.0.0.3": {"state": "down", "code": 502, "latency_ms": 88.0, "detail": "HTTP/1.1 502 Bad Gateway"},
    "10.0.0.4": {"state": "error", "code": None, "latency_ms": 9.5, "detail": "no status line: 'garbage'"},
    "10.0.0.5": {"state": "unreachable", "code": None, "latency_ms": None,
                 "detail": "tls: [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: hostname mismatch, "
                           "certificate is not valid for 'tasty-openapi-dxlink-md-ws.dxfeed.com'"},
    "10.0.0.6": {"state": "up", "code": 101, "latency_ms": 1203.7, "detail": "HTTP/1.1 101 Switching Protocols"},
}
FIX_FOUND = {"10.0.0.1": ["seed", "dns"], "10.0.0.2": ["seed"], "10.0.0.3": ["s3"], "10.0.0.4": ["auth"],
             "10.0.0.5": ["dns", "status"], "10.0.0.6": ["seed", "s3", "dns", "auth"]}
FIX_NOTES = {"seed": "3 node(s)", "s3": "s3 fleet list unreadable (ClientError)", "dns": "3 node(s)",
             "auth": "2 node(s)"}
_order = sorted(FIX_ANS)
REV_DELAY = lambda ip: 0.05 * (len(_order) - _order.index(ip))  # noqa: E731  - the first node finishes last
GOLDEN = (
    '[dxprobe] 10.0.0.1         up          code=101      41ms  (seed,dns)  HTTP/1.1 101 Switching Protocols\n'
    '[dxprobe] 10.0.0.2         unreachable code=-           -  (seed)  connect: timed out\n'
    '[dxprobe] 10.0.0.3         down        code=502      88ms  (s3)  HTTP/1.1 502 Bad Gateway\n'
    "[dxprobe] 10.0.0.4         error       code=-        10ms  (auth)  no status line: 'garbage'\n"
    '[dxprobe] 10.0.0.5         unreachable code=-           -  (dns,status)  tls: [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: hostn\n'
    '[dxprobe] 10.0.0.6         up          code=101    1204ms  (seed,s3,dns,auth)  HTTP/1.1 101 Switching Protocols\n'
    '[dxprobe] 6 node(s): 2 up | sources: auth 2 node(s); dns 3 node(s); s3 s3 fleet list unreadable (ClientError); seed 3 node(s)\n'
    '[dxprobe] DRY RUN - status file not written\n'
)


def fixture_out(mod):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        mod.run(dry=True, prober=Meter(REV_DELAY, FIX_ANS), cand=(dict(FIX_FOUND), dict(FIX_NOTES)), now=5000.0,
                status_path=os.path.join(TMP, "none.json"))
    return buf.getvalue()


out4 = fixture_out(P)
ck("PP4", out4 == GOLDEN, "fixture output %s the pinned v1.3 lines (%d lines)" % (
    "equals" if out4 == GOLDEN else "DIFFERS FROM", out4.count("\n")))
if out4 != GOLDEN:
    print("      got:\n" + "".join("        " + ln + "\n" for ln in out4.splitlines()))

# ── PP5: status file + messages == the sequential computation, over three runs with transitions ─────────────
sp = os.path.join(TMP, "pp5.json")
ref_prev, ok5, why5 = {}, True, []
rounds = [
    FIX_ANS,
    {ip: (FIX_ANS["10.0.0.2"] if r["state"] == "up" else FIX_ANS["10.0.0.1"]) for ip, r in FIX_ANS.items()},
    {ip: (FIX_ANS["10.0.0.2"] if r["state"] == "up" else FIX_ANS["10.0.0.1"]) for ip, r in FIX_ANS.items()},
]
for k, ans in enumerate(rounds):
    now = 10000.0 + 700.0 * k
    sent = []
    with contextlib.redirect_stdout(io.StringIO()):
        _rc, new, msgs = P.run(dry=False, prober=Meter(REV_DELAY, ans), cand=(dict(FIX_FOUND), dict(FIX_NOTES)),
                               now=now, status_path=sp, enqueue=lambda m, source=None: sent.append(m))
    seq = {ip: dict(ans[ip]) for ip in FIX_FOUND}                    # the v1.3 comprehension
    ref_new, ref_msgs = P.update(ref_prev, seq, now, sources=FIX_FOUND, notes=FIX_NOTES)
    on_disk = json.load(open(sp, encoding="utf-8"))
    ref_disk = json.loads(json.dumps(ref_new, sort_keys=True))
    if not (on_disk == ref_disk and msgs == ref_msgs and sent == ref_msgs
            and list(new["nodes"]) == list(ref_new["nodes"])):
        ok5 = False
        why5.append("run %d differs" % (k + 1))
    ref_prev = ref_new
ck("PP5", ok5 and len(ref_msgs) == len(FIX_ANS),
   "3 runs: status file, message list and node order equal the sequential computation%s; last run %d message(s)"
   % ((" - " + ", ".join(why5)) if why5 else "", len(ref_msgs)))

# ── PP6: the unit's TimeoutStartSec clears the worst case ───────────────────────────────────────────────────
unit = open(UNIT_PATH, encoding="utf-8").read()
_ts = re.findall(r"^\s*TimeoutStartSec\s*=\s*(\d+)\s*$", unit, re.M)
_env_t = re.search(r"DTP_DXPROBE_TIMEOUT_S=([0-9.]+)", unit)          # only the number is read, nothing is printed
T_UNIT = float(_env_t.group(1)) if _env_t else 5.0
_w = W if isinstance(W, int) and W > 0 else 1


def needed(workers, timeout):
    return DISCOVERY_S + -(-DESIGN_NODES // workers) * 3 * timeout + MARGIN_S


_wc = getattr(P, "worst_case_s", None)
WC_MOD = _wc(timeout=T_UNIT) if callable(_wc) else float("inf")      # v1.3 has none: PP6 is red, not a crash


def unit_ok(ts):
    return ts is not None and ts >= needed(_w, T_UNIT) and ts >= WC_MOD + MARGIN_S


ts6 = int(_ts[-1]) if _ts else None
ck("PP6", len(_ts) == 1 and unit_ok(ts6) and not unit_ok(50),
   "unit TimeoutStartSec=%s, needed >= %.0f s (%d nodes / %d workers x 3 x %.0f s + %d s discovery + %d s margin); "
   "module worst_case_s=%.0f; the old 50 rejected: %s" % (ts6, needed(_w, T_UNIT), DESIGN_NODES, _w, T_UNIT,
                                                         DISCOVERY_S, MARGIN_S, WC_MOD,
                                                         not unit_ok(50)))

# ── PP7: the controls ────────────────────────────────────────────────────────────────────────────────────────
src = open(SRC_PATH, encoding="utf-8").read()
seq_src = src.replace("    results = probe_all(found, prober)\n", "    results = {ip: prober(ip) for ip in found}\n", 1)
fmt_src = src.replace('print("[dxprobe] %-16s %-11s code=%-4s', 'print("[dxprobe] %-15s %-11s code=%-4s', 1)
seq_mod = load_variant(seq_src, "dxlink_probe_seq_control") if seq_src != src else None
fmt_mod = load_variant(fmt_src, "dxlink_probe_fmt_control") if fmt_src != src else None
c_seq = seq_mod is not None and not parallel_ok(seq_mod)[0] and fixture_out(seq_mod) == GOLDEN
c_fmt = fmt_mod is not None and fixture_out(fmt_mod) != GOLDEN
ck("PP7", c_seq and c_fmt,
   "v1.3 sequential run() restored: caught by PP1 and still prints the pinned lines (%s); a changed print format: "
   "caught by PP4 (%s)" % (c_seq, c_fmt))

# ── PP8: no nodes ───────────────────────────────────────────────────────────────────────────────────────────
sp8 = os.path.join(TMP, "pp8.json")
buf8 = io.StringIO()
with contextlib.redirect_stdout(buf8):
    rc8, new8, msgs8 = P.run(dry=False, prober=Meter(0), cand=({}, {"seed": "0 node(s)"}), now=9.0, status_path=sp8,
                             enqueue=lambda m, source=None: None)
ck("PP8", rc8 == 0 and "[dxprobe] 0 node(s): 0 up | sources: seed 0 node(s)\n" == buf8.getvalue()
   and json.load(open(sp8))["nodes"] == {} and msgs8 == [],
   "zero nodes: rc %s, output %r" % (rc8, buf8.getvalue().strip()))

print()
if FAILS:
    print(f"RED — {len(FAILS)} of {len(RAN)} check(s) failed: {' '.join(FAILS)}")
    sys.exit(1)
print(f"GREEN — {len(RAN)} checks")
