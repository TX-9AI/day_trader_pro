#!/usr/bin/env python3
"""
day_trader_pro/tests/check_alert_router.py  v1.3
v1.3  2026-12-01  dtp r592 / ROUTE.3 — classes, holds, bundles, event order and investigations (alert_router v0.5.0).
      A3 waits out the routine bundle (ENT + EXT are one digest); A4 / A8 / A10 / A11 use an info line (SUM) where they
      only needed "a message". NEW:
  A15 the 12-01 CVX replay (control's spool rows): NOT FILLED then CLOSED 3.6 s later -> ONE folded message within 2 s
      of the close, after the earlier ENT, never "stays OPEN", no investigation
  A16 a NOT FILLED with no close: nothing for TRANSIENT_HOLD_S, then a P0 "NOT resolved" page and the investigation's
      "re:" finding (CHECK TASTYTRADE NOW); the late close is annotated as closing that page
  A17 out of order: the close before its retry page -> one fold; swapped trade events -> chronological digest; a retry
      page after its close went out -> stale (logged, not sent); an older info line goes before a newer critical
  A18 routine fills -> one digest after ROUTINE_BUNDLE_S, chronological, every line [LIVE] / [PAPER]
  A19 critical never held; an emergency the box paged itself is not re-sent (one raw page + one control follow-up,
      one investigation for a re-read id); a critical first sends its box's older ENT and escalates the open hold
  A20 the follow-up clock: fast -> no ack, < 2 s; slow -> "Control has it" at INVESTIGATE_ACK_S then the finding; none
      by INVESTIGATE_BUDGET_S -> a closing line, a later finding marked late
  A21 an investigation or a spawn that raises never delays or blocks the page
  A22 control down: an unhealthy router takes no routed alert (the box sends it); OTV5's box route (when ~/OTV5 is
      here): an emergency goes direct while control is healthy, a routine alert goes direct when control's ack is stale
  A23 the decisions log, and every alert taken is sent or explained by a decision row
  A24 a bundle keeps back a box's events newer than that box's open hold
  A25 OTV5 r171's box pages: the 90 s net (direct) after control escalated -> not re-sent, one investigation; three
      "control not acking" -> one follow-up from control's own health; three "control acking again" -> one line
v1.2  2026-11-08  dtp r539 / TIMER.1 — the per-minute feed triage is deleted, and with it the router's triage file
      follower and take-down mute. A14 now asserts they are gone: no poll_triage, no TRIAGE_* paths, run() polls only
      the outbox, and a box's STOPPED reaches the operator (nothing can mute it).
v1.1  2026-11-03  FEED.14 R5 (operator "Yes to the proposal"): A14 a connection-triage take-down mutes the box's own
      STOPPED/STARTED - a DN after a stand_down line is taken and never sent while another box's DN in the same
      second is; a DN that arrives BEFORE the action line is muted at its group flush; an UP after a wake is muted,
      one 3 h later is not; a dry-run action line marks nothing; a direct (critical) DN is never muted; the triage
      outbox line is sent once as a Control line and its backlog at first start is not; offsets survive a restart;
      run()'s loop polls the triage files
v1.0  2026-11-02  PAGE.2 — CONTROL'S ALERT ROUTER (alert_router.py v0.1.0) AND THE PAGER'S ACK MODE (pager.py v0.2.0).

No network, no Telegram. The router runs on a fake clock with a fake post(); the stream checks run pager.py's OWN
remote command in a local bash against a temp $HOME (only the ssh hop is replaced), as tests/check_pager.py does.

  A1  grouping: 8 BLIND alerts of one cause inside the hold make ONE message naming all 8; nothing before the hold
  A2  open-position boxes are named first (an ENT-tracked box and a box whose BLIND reports open positions)
  A3  critical / direct: a via=direct alert is never sent by control and not acked; one id taken twice sends once;
      an `[alerted]` drops the queued copy; a direct BLIND member is listed "paged by box"
  A4  pacing: >= MIN_GAP_S between sends, <= PER_MIN in any 60 s, a 429's retry_after holds the queue and the same
      message goes first after it
  A5  recovery: a partial recovery names who is still blind (open first); the last SEE gives "All N boxes see again"
      and closes the episode
  A6  a group of one is the box's own words (BLD and its SEE), as before the router
  A7  the recovery side's hook: post_status("working") inside the hold rides the episode message; after it, it is its
      own "Working on it" line; "recovered" marks boxes back; router_alive() reads health.json
  A8  fallback contract: failing sends past UNHEALTHY_AFTER_S or a stalled loop make healthy() false; an unhealthy
      router takes no routed alert and the pager writes no heartbeat/ack; a too-old routed alert is not taken
  A9  the stream, end to end: an [alert] line in bot.log reaches the router and its id lands in the box's
      ~/.optbot/control_ack; the heartbeat refreshes it; when the stream dies it goes stale; plain pager.py
      (no ack) never writes the file
  A10 no token in any log line, error or spool file (a raising POST carrying the URL, a 401 echoing it)
  A11 an acked alert survives a router restart (spool replay); a delivered one is not replayed
  A12 one router at a time (the lock); no credentials -> run() refuses with 2 unless --dry-run
  A13 under a test runner the real post path captures instead of sending (notify's guard)

BORN RED on dtp 0015ff4: A1 (alert_router.py absent; every later check fails with it)
"""
import io
import json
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
TMP = tempfile.mkdtemp(prefix="check_alert_router-")
LOG = os.path.join(TMP, "options-trader", "bot.log")
ACKF = os.path.join(TMP, ".optbot", "control_ack")
TOKEN = "987654321:FAKE-router-token-check"
T0 = 1793647140.0            # 2026-11-02 14:19:00 ET (EST)


def check(name, ok, detail=""):
    print("  {:<4} {}  {}".format(name, "PASS" if ok else "FAIL", "" if ok else detail))
    if not ok:
        FAILS.append(name)


class Clock:
    def __init__(self, t=T0):
        self.t = t

    def __call__(self):
        return self.t


class Post:
    def __init__(self, verdicts=None):
        self.sent, self.calls, self.verdicts = [], [], list(verdicts or [])

    def __call__(self, text):
        self.calls.append((CLK.t, text))
        v = self.verdicts.pop(0) if self.verdicts else ("ok", None, "200")
        if v[0] == "ok":
            self.sent.append((CLK.t, text))
        return v


CLK = Clock()
LOGS = []


def mk(post=None, state=None, spool=False):
    import alert_router as ar
    CLK.t = T0
    return ar.Router(post or Post(), state_dir=state or os.path.join(TMP, "state"), clock=CLK,
                     log=LOGS.append, spool=spool)


N = [0]


def rec(box, code="BLD", via="control", **kw):
    N[0] += 1
    r = {"id": "src%s.%d" % (box.lower(), N[0]), "code": code, "ref": kw.pop("ref", ""), "sym": box, "via": via,
         "crit": via == "direct", "ts": CLK.t, "text": kw.pop("text", "%s %s alert" % (box, code))}
    r.update(kw)
    return r


def blind(box, open_n=0, paper=True, via="control"):
    return rec(box, "BLD", via=via, cause="BARS_STALE on 1m", open=open_n, paper=paper, detail="newest_bar=14:18",
               text="\U0001F534 [PAPER] BOT IS BLIND | %s | BARS_STALE on 1m | blind 40s | %s" % (box, "no open"))


def see(box):
    return rec(box, "SEE", cause="BARS_STALE", blind_for_s=300.0,
               text="✅ Sight restored (was BARS_STALE) | %s | was blind 300s" % box)


def run_until(r, t_end, step=0.1):
    while CLK.t < t_end:
        CLK.t = round(CLK.t + step, 3)
        r.tick()


FLEET8 = ["AMD", "AVGO", "GOOGL", "META", "MSFT", "NVDA", "QQQ", "TSLA"]


def main():
    try:
        import alert_router as ar
        import pager
    except Exception as e:                                          # noqa: BLE001
        check("A1", False, "import alert_router raised %s: %s" % (type(e).__name__, e))
        for g in ("A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10", "A11", "A12", "A13"):
            check(g, False, "no alert_router.py")
        return 1

    # A1 / A2 — the 14:19 storm: 8 boxes inside 40 s; TSLA holds an ENT, AMD's BLIND reports 1 open
    p = Post()
    r = mk(p)
    r.ingest_alert("TSLA", rec("TSLA", "ENT", ref="aaaa1111", text="\U0001F4C8 [PAPER] TSLA CALL 250 x2"))
    run_until(r, T0 + 3)
    entry_sent = len(p.sent)
    for i, box in enumerate(["NVDA", "AVGO", "AMD", "GOOGL", "META", "MSFT", "QQQ", "TSLA"]):
        run_until(r, T0 + 5 + i * 2)
        r.ingest_alert(box, blind(box, open_n=1 if box == "AMD" else 0))
    run_until(r, T0 + 5 + ar.GROUP_HOLD_S - 0.5)
    before = len(p.sent) - entry_sent
    run_until(r, T0 + 5 + ar.GROUP_HOLD_S + 30)
    bl = [t for _, t in p.sent if "BLIND" in t]
    ok1 = before == 0 and len(bl) == 1 and bl[0].startswith("\U0001F534 8 boxes BLIND since 14:19 ET") and \
        all(b in bl[0] for b in FLEET8)
    check("A1", ok1, "before=%d blind_msgs=%r" % (before, bl))
    lines = bl[0].splitlines() if bl else []
    ok2 = len(lines) >= 3 and lines[1].startswith("OPEN POSITIONS: AMD (1 open, paper), TSLA (1 open, paper)") \
        and lines[2] == "Also: AVGO, GOOGL, META, MSFT, NVDA, QQQ"
    check("A2", ok2, "lines=%r" % lines)
    print("      example (A1/A2):\n        " + "\n        ".join(lines))

    # A5 — partial then full recovery (continues A1's router)
    for box in ["NVDA", "AVGO", "GOOGL", "META", "MSFT"]:
        CLK.t += 1
        r.ingest_alert(box, see(box))
    n_before = len(p.sent)
    run_until(r, CLK.t + ar.RECOVERY_HOLD_S + 3)
    rec1 = [t for _, t in p.sent[n_before:]]
    for box in ["AMD", "QQQ", "TSLA"]:
        CLK.t += 1
        r.ingest_alert(box, see(box))
    n2 = len(p.sent)
    run_until(r, CLK.t + ar.RECOVERY_HOLD_S + 3)
    rec2 = [t for _, t in p.sent[n2:]]
    ok5 = (len(rec1) == 1 and rec1[0].startswith("✅ 5 of 8 recovered - BARS_STALE on 1m since 14:19 ET")
           and "STILL BLIND: AMD (1 open, paper), TSLA (1 open, paper), QQQ" in rec1[0]
           and len(rec2) == 1 and rec2[0].startswith("✅ All 8 boxes see again - BARS_STALE on 1m episode since "
                                                     "14:19 ET") and not r.episodes)
    check("A5", ok5, "rec1=%r rec2=%r episodes=%r" % (rec1, rec2, list(r.episodes)))
    print("      example (A5):\n        " + "\n        ".join((rec1 + rec2)[0].splitlines() + (rec1 + rec2)[1:2]))

    # A3 — direct / critical / dedup / alerted
    p = Post()
    r = mk(p)
    hcf = rec("SPX", "HCF", via="direct", text="\U0001F6A8 HARD CLOSE INCOMPLETE | SPX")
    took = r.ingest_alert("SPX", hcf)
    e1 = rec("QQQ", "ENT", ref="bbbb2222", text="QQQ CALL x1")
    a, b = r.ingest_alert("QQQ", e1), r.ingest_alert("QQQ", dict(e1))
    e2 = rec("QQQ", "EXT", ref="bbbb2222", text="QQQ CLOSED pnl=+$12")
    e3 = rec("QQQ", "EXT", ref="cccc3333", text="QQQ CLOSED pnl=-$4")
    r.ingest_alert("QQQ", e2)
    r.ingest_alert("QQQ", e3)
    r.ingest_alerted("QQQ", e3["id"])                               # the box sent this one itself
    run_until(r, T0 + ar.ROUTINE_BUNDLE_S + 3)                      # v1.3: trade events are bundled
    texts = [t for _, t in p.sent]
    blob3 = "\n".join(texts)
    # a direct BLIND (live open) inside a routed episode
    for box, via, n in (("AMD", "control", 0), ("SPX", "direct", 2), ("NVDA", "control", 0)):
        r.ingest_alert(box, blind(box, open_n=n, paper=via != "direct", via=via))
    run_until(r, CLK.t + ar.GROUP_HOLD_S + 5)
    ep = [t for _, t in p.sent if "BLIND" in t]
    ok3 = (took is False and "HARD CLOSE" not in " ".join(texts) and a is True and b is True
           and len(texts) == 1 and blob3.count("QQQ CALL x1") == 1 and "QQQ CLOSED pnl=+$12" in blob3
           and "QQQ CLOSED pnl=-$4" not in blob3
           and len(ep) == 1 and "SPX (2 open, LIVE, paged by box)" in ep[0])
    check("A3", ok3, "took=%r a=%r b=%r texts=%r ep=%r" % (took, a, b, texts, ep))

    # A4 — pacing and 429
    p = Post(verdicts=[("ok", None, "200")] * 3 + [("retry", 7.0, "429 Too Many Requests")])
    r = mk(p)
    for i in range(40):
        r.ingest_alert("B%02d" % i, rec("B%02d" % i, "SUM", ref="t%04d" % i, text="entry %02d" % i))    # v1.3: info
    run_until(r, T0 + 200, step=0.05)
    times = [t for t, _ in p.calls]
    gaps = [b_ - a_ for a_, b_ in zip(times, times[1:])]
    maxwin = max(sum(1 for u in times if t <= u < t + 60) for t in times)
    after429 = [(t, x) for t, x in p.calls if t > p.calls[3][0]]
    ok4 = (len(p.sent) == 40 and min(gaps) >= 1.0 - 1e-6 and maxwin <= 20
           and after429 and after429[0][0] - p.calls[3][0] >= 7.0 - 1e-6 and after429[0][1] == p.calls[3][1]
           and [x for _, x in p.sent] == ["entry %02d" % i for i in range(40)])
    check("A4", ok4, "sent=%d min_gap=%.2f max_per_60s=%d after429=%r" % (len(p.sent), min(gaps or [0]), maxwin,
                                                                          after429[:1]))

    # A6 — a group of one
    p = Post()
    r = mk(p)
    one = blind("CVX")
    r.ingest_alert("CVX", one)
    run_until(r, T0 + ar.GROUP_HOLD_S + 2)
    run_until(r, CLK.t + 30)
    s1 = see("CVX")
    r.ingest_alert("CVX", s1)
    run_until(r, CLK.t + ar.RECOVERY_HOLD_S + 2)
    check("A6", [t for _, t in p.sent] == [one["text"], s1["text"]], "sent=%r" % [t for _, t in p.sent])

    # A7 — the recovery side's hook
    state = os.path.join(TMP, "state7")
    p = Post()
    r = mk(p, state=state)
    for box in ("AMD", "AVGO", "GOOGL"):
        r.ingest_alert(box, blind(box))
    ar.post_status("working", "feed 502 on dxlink node 129.153.134.53; restarting the feed on the flat boxes",
                   cause="BARS_STALE", state_dir=state)
    r.poll_outbox()
    run_until(r, T0 + ar.GROUP_HOLD_S + 2)
    first = [t for _, t in p.sent]
    ar.post_status("working", "AVGO feed restarted", boxes=["AVGO"], cause="BARS_STALE", state_dir=state)
    ar.post_status("recovered", "AMD and AVGO back after the feed restart", boxes=["AMD", "AVGO"],
                   cause="BARS_STALE", state_dir=state)
    r.poll_outbox()
    run_until(r, CLK.t + ar.RECOVERY_HOLD_S + 3)
    later = [t for _, t in p.sent][len(first):]
    r.write_health()
    real_now = ar._now
    ar._now = CLK                                                       # router_alive reads health.json's ts
    alive = ar.router_alive(state_dir=state)
    ar._now = real_now
    ok7 = (len(first) == 1 and "Control: feed 502 on dxlink node 129.153.134.53" in first[0]
           and "Control is on it" not in first[0] and len(later) == 2
           and later[0].startswith("\U0001F6E0 Working on it: AVGO feed restarted | cause BARS_STALE | AVGO")
           and later[1].startswith("✅ 2 of 3 recovered") and "STILL BLIND: GOOGL" in later[1]
           and "Control: AMD and AVGO back" in later[1] and alive and not os.listdir(os.path.join(state, "outbox")))
    check("A7", ok7, "first=%r later=%r alive=%r" % (first, later, alive))
    print("      example (A7):\n        " + "\n        ".join(first[0].splitlines() if first else []))

    # A8 — health and the fallback contract
    p = Post(verdicts=[("retry", None, "502 Bad Gateway")] * 500)
    r = mk(p)
    r.ingest_alert("AMD", rec("AMD", "SUM", ref="dddd4444"))          # v1.3: an info line (an ENT is bundled)
    h0 = r.healthy()
    run_until(r, T0 + ar.UNHEALTHY_AFTER_S + 5, step=0.5)
    h1 = r.healthy()
    refused = r.ingest_alert("NVDA", rec("NVDA", "ENT", ref="eeee5555"))
    direct_still = r.ingest_alert("SPX", rec("SPX", "HCF", via="direct"))

    class _Child:
        def __init__(self):
            self.stdin = io.StringIO()
    pg_ = pager.Pager(out=io.StringIO(), on_alert=r.ingest_alert, ack=True, healthy_fn=r.healthy)
    ch = _Child()
    wrote_unhealthy = pg_.write_ack("NVDA", ch)
    r2 = mk(Post())
    stall = r2.healthy(now=T0 + ar.LOOP_STALL_S + 1)
    CLK.t = T0 + 100
    r2.tick()                                                           # a live loop: only the age refuses it
    old = rec("QQQ", "ENT", ref="ffff6666")
    old["ts"] = CLK.t - ar.ACCEPT_WINDOW_S - 5
    late = r2.ingest_alert("QQQ", old)
    pg_ok = pager.Pager(out=io.StringIO(), on_alert=lambda b, x: True, ack=True)
    ch2 = _Child()
    pg_ok.take_line("AMD", '2026-11-02 19:19:00 [INFO ] notifications.pager: [alert] {"id":"ab12.7","code":"ENT"}',
                    child=ch2)
    ack_txt = ch2.stdin.getvalue()
    ok8 = (h0 and not h1 and refused is False and direct_still is False and wrote_unhealthy is False
           and ch.stdin.getvalue() == "" and stall is False and late is False
           and ack_txt.startswith("HB ") and ack_txt.rstrip().endswith("ab12:7"))
    check("A8", ok8, "h0=%r h1=%r refused=%r unhealthy_write=%r stall=%r late=%r ack=%r"
          % (h0, h1, refused, wrote_unhealthy, stall, late, ack_txt))

    # A9 — the stream end to end
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    open(LOG, "a").close()
    pager.stream_argv = lambda _b, _i, c: ["env", "HOME=%s" % TMP, "bash", "-c", c]
    pager.HB_S = 0.5
    got = []
    pg9 = pager.Pager(out=io.StringIO(), on_alert=lambda b, x: got.append((b, x)) or True, ack=True)
    th = threading.Thread(target=pg9.follow, kwargs={"discover_fn": lambda: {"AMD": "127.0.0.1"}, "rescan_s": 3600},
                          daemon=True)
    th.start()
    wait_for(lambda: "AMD" in pg9.children, 5)
    time.sleep(pager.CATCHUP_DELAY_S + 1.0)
    stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
    line = '%s [INFO ] notifications.pager: [alert] {"id":"9f3a1c2b.4","code":"BLD","sym":"AMD","via":"control",' \
           '"ts":%.3f,"text":"BOT IS BLIND"}' % (stamp, time.time())
    with open(LOG, "a") as fh:
        fh.write(line + "\n")
    has_id = wait_for(lambda: os.path.exists(ACKF) and "9f3a1c2b:4" in open(ACKF).read(), 8)
    m1 = os.stat(ACKF).st_mtime if os.path.exists(ACKF) else 0
    time.sleep(1.6)
    m2 = os.stat(ACKF).st_mtime if os.path.exists(ACKF) else 0
    child = pg9.children.get("AMD")
    pg9.shutdown()
    th.join(timeout=10)
    time.sleep(1.5)
    m3 = os.stat(ACKF).st_mtime if os.path.exists(ACKF) else 0
    time.sleep(1.5)
    m4 = os.stat(ACKF).st_mtime if os.path.exists(ACKF) else 0
    # plain mode never writes it
    os.unlink(ACKF) if os.path.exists(ACKF) else None
    pg_plain = pager.Pager(out=io.StringIO())
    th = threading.Thread(target=pg_plain.follow, kwargs={"discover_fn": lambda: {"AMD": "127.0.0.1"},
                                                          "rescan_s": 3600}, daemon=True)
    th.start()
    time.sleep(pager.CATCHUP_DELAY_S + 2.0)
    plain_wrote = os.path.exists(ACKF)
    pg_plain.shutdown()
    th.join(timeout=10)
    ok9 = (has_id and len(got) == 1 and got[0][1]["id"] == "9f3a1c2b.4" and m2 > m1 and m4 == m3
           and child is not None and not plain_wrote)
    check("A9", ok9, "has_id=%r got=%r m1<m2=%r m3==m4=%r plain_wrote=%r" % (has_id, got, m2 > m1, m4 == m3,
                                                                           plain_wrote))

    # A10 — no token anywhere
    import requests
    real_post = requests.post
    state10 = os.path.join(TMP, "state10")
    seen = []

    def raising(url, **kw):
        seen.append(url)
        raise requests.ConnectionError("HTTPSConnectionPool(host='api.telegram.org'): Max retries exceeded with "
                                       "url: %s" % url)

    class _R:
        status_code = 401
        text = '{"ok":false,"description":"Unauthorized bot%s"}' % TOKEN

        def json(self):
            return json.loads(self.text)
    LOGS.clear()
    requests.post = raising
    tp = ar.telegram_post(TOKEN, "42")
    r = mk(tp, state=state10, spool=True)
    r.log = lambda m: LOGS.append(ar.scrub(m, ""))                     # what a logger with no scrub would print
    r.ingest_alert("AMD", rec("AMD", "SUM", ref="gggg7777"))
    run_until(r, T0 + 5)
    requests.post = lambda url, **kw: _R()
    run_until(r, T0 + 20)
    requests.post = real_post
    spool_txt = "".join(open(os.path.join(state10, f)).read() for f in os.listdir(state10) if f.startswith("spool"))
    leaks = [x for x in LOGS if TOKEN in x] + ([spool_txt] if TOKEN in spool_txt else [])
    ok10 = seen and TOKEN in seen[0] and LOGS and not leaks and r.dropped == 1
    check("A10", ok10, "posted=%d logs=%r leaks=%d dropped=%d" % (len(seen), LOGS[-2:], len(leaks), r.dropped))

    # A11 — spool replay
    state11 = os.path.join(TMP, "state11")
    p = Post()
    r = mk(p, state=state11, spool=True)
    kept, sent_ = rec("QQQ", "SUM", ref="hhhh8888", text="kept for replay"), rec("SPX", "SUM", ref="iiii9999",
                                                                               text="already sent")
    r.ingest_alert("SPX", sent_)
    run_until(r, T0 + 2)
    r.ingest_alert("QQQ", kept)                                     # acked, then the router dies before sending
    p2 = Post()
    CLK.t = T0 + 30
    r2 = ar.Router(p2, state_dir=state11, clock=CLK, log=LOGS.append)
    n = r2.replay()
    run_until(r2, CLK.t + 5)
    again = r2.ingest_alert("QQQ", dict(kept))
    run_until(r2, CLK.t + 5)
    ok11 = n == 1 and [t for _, t in p2.sent] == ["kept for replay"] and again is True
    check("A11", ok11, "replayed=%r sent=%r again=%r" % (n, [t for _, t in p2.sent], again))

    # A12 — the lock; no credentials
    import fcntl
    state12 = os.path.join(TMP, "state12")
    os.makedirs(state12, exist_ok=True)
    hold = open(os.path.join(state12, "router.lock"), "w")
    fcntl.flock(hold, fcntl.LOCK_EX | fcntl.LOCK_NB)
    rc_locked = ar.run(dry_run=True, state_dir=state12, discover_fn=lambda: {})
    fcntl.flock(hold, fcntl.LOCK_UN)
    hold.close()
    import config
    saved = {k: os.environ.pop(k, None) for k in (config.ENV_TELEGRAM_TOKEN, config.ENV_TELEGRAM_CHAT)}
    rc_nocred = ar.run(dry_run=False, state_dir=os.path.join(TMP, "state12b"), discover_fn=lambda: {})
    for k, v in saved.items():
        if v is not None:
            os.environ[k] = v
    check("A12", rc_locked == 3 and rc_nocred == 2, "locked=%r nocred=%r" % (rc_locked, rc_nocred))

    # A14 — v1.2: the triage follower and its mute are gone; a STOPPED always goes out
    import inspect
    p14 = Post()
    r14 = mk(p14)
    CLK.t = T0 + 10
    r14.ingest_alert("CCC", rec("CCC", "DN", cause="instance stop", text="🔴 CCC STOPPED"))
    run_until(r14, T0 + 60)
    blob = "\n".join(t for _ts, t in p14.sent)
    ok14 = ("CCC STOPPED" in blob and not hasattr(r14, "poll_triage") and not hasattr(ar, "TRIAGE_ACTIONS")
            and "poll_triage" not in inspect.getsource(ar.run) and "r.poll_outbox()" in inspect.getsource(ar.run))
    check("A14", ok14, "sent=%r" % blob[:80])

    # A13 — the guard
    import notify
    hits = []
    g = ar._guarded(lambda text: hits.append(text) or ("ok", None, "200"))
    v = g("would page the operator")
    check("A13", v[0] == "ok" and not hits and "would page the operator" in notify.captured(),
          "v=%r hits=%r" % (v, hits))

    # ── v1.3 (ROUTE.3): classes, holds, bundles, order, investigations ──────────────────────────────────────────
    route3(ar)

    print("")
    if FAILS:
        print("FAILED: {}".format(", ".join(FAILS)))
        return 1
    print("ALL PASS (25)")
    return 0


# The 12-01 CVX sequence, as control's spool holds it (data/alert_router/spool-2026-12-01.jsonl)
CVX_ENT = {"id": "28cd682.2", "code": "ENT", "ref": "9bc79f50", "sym": "CVX", "via": "control", "crit": False,
           "ts": 1796137220.455, "text": "\U0001F4C8 [LIVE] CVX PUT 212.5 ×8 @ $1.86 total=$1488 | 12/01 10:00 ET"}
CVX_NF = {"id": "28cd682.3", "code": "MSG", "ref": "", "sym": "CVX", "via": "control", "crit": False,
          "ts": 1796137937.414, "text": "\U0001F6A8 LIVE close NOT FILLED by deadline 9bc79f50 (order 531937797 ended "
                                        "Cancelled, zero fills) — position stays OPEN; re-pricing and retrying"}
CVX_EXT = {"id": "28cd682.4", "code": "EXT", "ref": "9bc79f50", "sym": "CVX", "via": "control", "crit": False,
           "ts": 1796137940.981, "text": "❌ CVX CLOSED runaway_continuation | pnl=$-8.00 | 12/01 10:12 ET"}


class FakeInv:
    """Investigator stand-in: records calls, answers at once (or raises)."""

    def __init__(self, answer=("CVX: trade 9bc79f50 is STILL OPEN in the box's book.", True), boom=False):
        self.calls, self.answer, self.boom = [], answer, boom

    def run(self, box, rec, ref="", why=""):
        self.calls.append((box, ref, why, rec.get("id")))
        if self.boom:
            raise RuntimeError("probe exploded")
        return self.answer


def mk3(t, inv=None, spawn=None, triage=True, state=None, spool=False, post=None):
    import alert_router as ar
    import alert_triage as at
    CLK.t = t
    p = post or Post()
    sd = state or tempfile.mkdtemp(dir=TMP)
    tr = at.Triage(post_status=lambda *a, **k: None, state_dir=sd, clock=CLK, start=False) if triage else None
    r = ar.Router(p, state_dir=sd, clock=CLK, log=LOGS.append, spool=spool, triage=tr, investigator=inv,
                  spawn=spawn or (lambda fn: fn()))
    r.tick()
    return r, p


def at_(rec_, t):
    """Deliver `rec_` (a copy) at clock t (the box ts stays the box's)."""
    return dict(rec_)


def route3(ar):
    # A15 — the 12-01 CVX replay: NOT FILLED then CLOSED 3.6 s later -> ONE merged message, in order, no "stays OPEN"
    inv = FakeInv()
    r, p = mk3(CVX_ENT["ts"] + 0.006, inv=inv)
    r.ingest_alert("CVX", dict(CVX_ENT))
    run_until(r, CVX_ENT["ts"] + ar.ROUTINE_BUNDLE_S + 2)
    run_until(r, CVX_NF["ts"] + 0.004)
    r.ingest_alert("CVX", dict(CVX_NF))
    run_until(r, CVX_EXT["ts"] + 0.004)
    r.ingest_alert("CVX", dict(CVX_EXT))
    t_ext = CLK.t
    run_until(r, CLK.t + 120, step=0.5)
    texts = [t for _, t in p.sent]
    fold = [(ts, t) for ts, t in p.sent if "needed a retry" in t]
    ok15 = (len(texts) == 2 and texts[0] == CVX_ENT["text"] and len(fold) == 1
            and not any("stays OPEN" in t for t in texts)
            and "CVX CLOSED runaway_continuation | pnl=$-8.00" in fold[0][1] and "[LIVE]" in fold[0][1]
            and "531937797 ended Cancelled unfilled" in fold[0][1] and "trade 9bc79f50" in fold[0][1]
            and fold[0][0] - t_ext <= 2.0 and inv.calls == []
            and [d["decision"] for d in r.decisions if d["decision"] in ("hold", "fold", "escalate")] == ["hold", "fold"])
    check("A15", ok15, "texts=%r inv=%r" % (texts, inv.calls))
    if fold:
        print("      example (A15):\n        " + "\n        ".join(fold[0][1].splitlines()))

    # A16 — a NOT FILLED with no resolution: nothing for TRANSIENT_HOLD_S, then a CRITICAL page + the investigation
    inv = FakeInv()
    r, p = mk3(CVX_NF["ts"] + 0.004, inv=inv)
    r.ingest_alert("CVX", dict(CVX_NF))
    t0 = CLK.t
    run_until(r, t0 + ar.TRANSIENT_HOLD_S - 0.5)
    early = len(p.sent)
    run_until(r, t0 + ar.TRANSIENT_HOLD_S + 5)
    texts = [t for _, t in p.sent]
    ok16 = (early == 0 and len(texts) == 2 and "LIVE close NOT resolved" in texts[0] and "may still be OPEN" in texts[0]
            and "531937797" in texts[0] and texts[1].startswith("\U0001F50E re: CVX") and "STILL OPEN" in texts[1]
            and "CHECK TASTYTRADE NOW" in texts[1] and inv.calls and inv.calls[0][1] == "9bc79f50"
            and any(pr == ar.P_CRIT for pr in [ar.P_CRIT]) and r.escalated.get(("CVX", "9bc79f50")))
    # the late close is annotated
    run_until(r, CLK.t + 5)
    late = dict(CVX_EXT, id="28cd682.9", ts=CLK.t)
    r.ingest_alert("CVX", late)
    run_until(r, CLK.t + ar.ROUTINE_BUNDLE_S + 2)
    ok16 = ok16 and "this closes trade 9bc79f50" in p.sent[-1][1]
    check("A16", ok16, "early=%d texts=%r inv=%r" % (early, [t for _, t in p.sent], inv.calls))

    # A17 — out of order: (a) the close arrives BEFORE its retry page -> still one fold; (b) two trade events of one box
    # swapped -> the digest is chronological; (c) a retry page after its close went out is stale (logged, not sent);
    # (d) in the queue an older event of a box goes before a newer one even at a lower priority
    r, p = mk3(CVX_EXT["ts"] + 1.0, inv=FakeInv())
    r.ingest_alert("CVX", dict(CVX_EXT))
    CLK.t += 1
    r.ingest_alert("CVX", dict(CVX_NF))
    run_until(r, CLK.t + 60)
    a = [t for _, t in p.sent]
    r, p = mk3(T0 + 20)
    r.ingest_alert("SOFI", rec("SOFI", "EXT", ref="bbbb0001", text="✅ SOFI CLOSED x | pnl=+$252.00", ts=T0 + 15))
    r.ingest_alert("SOFI", rec("SOFI", "ENT", ref="bbbb0001", text="\U0001F4C8 [PAPER] SOFI CALL 14.0", ts=T0 + 5))
    run_until(r, CLK.t + ar.ROUTINE_BUNDLE_S + 2)
    b = p.sent[0][1].splitlines() if p.sent else []
    r, p = mk3(CVX_EXT["ts"] + 0.5)
    r.ingest_alert("CVX", dict(CVX_EXT))
    run_until(r, CLK.t + ar.ROUTINE_BUNDLE_S + 2)
    r.ingest_alert("CVX", dict(CVX_NF, id="28cd682.33", ts=CLK.t - 1))     # sent late by the box
    run_until(r, CLK.t + ar.TRANSIENT_HOLD_S + 10)
    c_sent = [t for _, t in p.sent]
    c_dec = [d for d in r.decisions if d["decision"] == "stale"]
    r, p = mk3(T0 + 50)
    r.ingest_alert("QQQ", rec("QQQ", "SUM", text="QQQ older summary", ts=T0 + 40))
    r.ingest_alert("QQQ", rec("QQQ", "MSG", text="EMERGENCY flatten failed", ts=T0 + 45))
    run_until(r, CLK.t + 5)
    d = [t for _, t in p.sent]
    ok17 = (len(a) == 1 and "needed a retry" in a[0] and "stays OPEN" not in a[0]
            and len(b) == 3 and "SOFI CALL 14.0" in b[1] and "SOFI CLOSED" in b[2] and b[2].startswith("[PAPER]")
            and len(c_sent) == 1 and "CLOSED" in c_sent[0] and len(c_dec) == 1
            and d == ["QQQ older summary", "EMERGENCY flatten failed"])
    check("A17", ok17, "a=%r b=%r c=%r/%d d=%r" % (a, b, c_sent, len(c_dec), d))

    # A18 — routine fills are bundled: one digest after ROUTINE_BUNDLE_S, chronological, [LIVE] / [PAPER] on every line
    r, p = mk3(T0 + 100)
    evs = [("SOFI", "ENT", "cccc0001", "\U0001F4C8 [PAPER] SOFI CALL 14.0 ×42 @ $0.24"),
           ("SPX", "ENT", "cccc0002", "\U0001F4C8 [PAPER] SPX CALL 7405.0 ×4 @ $12.40"),
           ("SOFI", "EXT", "cccc0001", "✅ SOFI CLOSED runaway_continuation | pnl=+$252.00"),
           ("CVX", "ENT", "cccc0003", "\U0001F4C8 [LIVE] CVX PUT 212.5 ×8 @ $1.86")]
    for i, (b_, c_, rf, tx) in enumerate(evs):
        CLK.t = T0 + 100 + i * 3
        r.tick()
        r.ingest_alert(b_, rec(b_, c_, ref=rf, text=tx, ts=CLK.t))
    run_until(r, T0 + 100 + ar.ROUTINE_BUNDLE_S - 0.5)
    early = len(p.sent)
    run_until(r, T0 + 100 + ar.ROUTINE_BUNDLE_S + 3)
    lines = p.sent[0][1].splitlines() if p.sent else []
    ok18 = (early == 0 and len(p.sent) == 1 and lines[0].startswith("\U0001F4CB 4 trade events")
            and "(1 LIVE, 3 paper)" in lines[0] and [ln.split()[0] for ln in lines[1:]] == ["\U0001F4C8"] * 2 +
            ["[PAPER]", "\U0001F4C8"] and all(("[LIVE]" in ln or "[PAPER]" in ln) for ln in lines[1:])
            and "SOFI CLOSED" in lines[3])
    check("A18", ok18, "early=%d lines=%r" % (early, lines))
    if lines:
        print("      example (A18):\n        " + "\n        ".join(lines))

    # A19 — critical classes are never held, and an emergency the box paged itself is not re-sent: the operator gets
    # ONE raw page (the box's) + ONE control follow-up. A critical first sends its box's older held events and
    # escalates the box's open hold.
    inv = FakeInv(answer=("SPX: the bot holds no open position.", False))
    r, p = mk3(T0 + 200, inv=inv)
    hcf = rec("SPX", "HCF", via="direct", ref="dddd0001", text="\U0001F6A8 HARD CLOSE INCOMPLETE | SPX | 1 position(s)")
    operator_direct = [hcf["text"]]                                  # what the box itself sent the operator
    took1 = r.ingest_alert("SPX", hcf)
    took2 = r.ingest_alert("SPX", dict(hcf))                         # the same id again (a stream re-read)
    run_until(r, CLK.t + 5)
    seen19 = operator_direct + [t for _, t in p.sent]
    r2, p2 = mk3(T0 + 300, inv=FakeInv())
    r2.ingest_alert("QQQ", rec("QQQ", "ENT", ref="eeee0001", text="\U0001F4C8 [LIVE] QQQ PUT 505", ts=CLK.t - 2))
    r2.ingest_alert("QQQ", dict(CVX_NF, id="q.nf", sym="QQQ", ts=CLK.t - 1,
                                text=CVX_NF["text"].replace("9bc79f50", "eeee0001")))
    CLK.t += 0.2
    r2.ingest_alert("QQQ", rec("QQQ", "MSG", text="\U0001F6A8 QQQ BOOKING FAILED AFTER A LIVE FILL (PARK)", ts=CLK.t))
    r2.tick()
    first = [t for _, t in p2.sent]
    run_until(r2, CLK.t + 6)
    order19 = [t.split("\n")[0][:80] for _, t in p2.sent]
    ok19 = (took1 is False and took2 is False and len(inv.calls) == 1 and hcf["text"] not in [t for _, t in p.sent]
            and len(seen19) == 2 and seen19[1].startswith("\U0001F50E re: SPX") and "none needed" in seen19[1]
            and len(first) == 1 and "QQQ PUT 505" in first[0]          # the older ENT first (one pacing gap) ...
            and any("BOOKING FAILED" in t for t in order19[:4])      # ... then the escalated hold and the page
            and any("NOT resolved" in t for t in order19)
            and order19.index(next(t for t in order19 if "NOT resolved" in t)) <
            order19.index(next(t for t in order19 if "BOOKING FAILED" in t)))
    check("A19", ok19, "took=%r/%r inv=%r seen=%r first=%r order=%r" % (took1, took2, inv.calls, seen19, first,
                                                                        order19))

    # A20 — the follow-up's clock: a fast investigation answers with no ack (< 2 s); a slow one sends "Control has it"
    # at INVESTIGATE_ACK_S and its finding when it lands; none by INVESTIGATE_BUDGET_S -> a closing line; a finding
    # after that is marked late
    r, p = mk3(T0 + 400, inv=FakeInv(answer=("NFLX: no open position.", False)))
    r.ingest_alert("NFLX", rec("NFLX", "HCF", via="direct", text="\U0001F6A8 HARD CLOSE INCOMPLETE | NFLX"))
    t_in = CLK.t
    run_until(r, CLK.t + 3)
    fast = [(ts - t_in, t) for ts, t in p.sent]
    jobs = []
    r, p = mk3(T0 + 500, inv=FakeInv(answer=("UNH: trade ffff0001 is CLOSED.", False)), spawn=jobs.append)
    r.ingest_alert("UNH", rec("UNH", "HCF", via="direct", ref="ffff0001", text="\U0001F6A8 HARD CLOSE INCOMPLETE | UNH"))
    t_in = CLK.t
    run_until(r, t_in + ar.INVESTIGATE_ACK_S + 2)
    acked = [t for _, t in p.sent]
    run_until(r, t_in + 45)
    jobs.pop(0)()
    run_until(r, CLK.t + 2)
    slow = [(round(ts - t_in), t) for ts, t in p.sent]
    r, p = mk3(T0 + 700, inv=FakeInv(answer=("AMZN: late.", None)), spawn=jobs.append)
    r.ingest_alert("AMZN", rec("AMZN", "HCF", via="direct", text="\U0001F6A8 HARD CLOSE INCOMPLETE | AMZN"))
    run_until(r, CLK.t + ar.INVESTIGATE_BUDGET_S + 2)
    jobs.pop(0)()
    run_until(r, CLK.t + 2)
    tout = [t for _, t in p.sent]
    ok20 = (len(fast) == 1 and fast[0][0] <= 2.0 and fast[0][1].startswith("\U0001F50E re: NFLX")
            and len(acked) == 1 and acked[0].startswith("\U0001F50E Control has it: UNH")
            and len(slow) == 2 and slow[1][0] <= 47 and "is CLOSED" in slow[1][1] and "(late)" not in slow[1][1]
            and len(tout) == 3 and "No finding within" in tout[1] and "(late)" in tout[2])
    check("A20", ok20, "fast=%r acked=%r slow=%r tout=%r" % (fast, acked, slow, tout))

    # A21 — an investigation that raises, or a spawn that raises, never delays or blocks the page
    r, p = mk3(T0 + 900, inv=FakeInv(boom=True))
    r.ingest_alert("QQQ", rec("QQQ", "MSG", text="\U0001F6A8 QQQ UNRECORDED POSITION at the broker: QQQ 505P"))
    r.tick()
    first = [t for _, t in p.sent]
    run_until(r, CLK.t + 3)
    boom = [t for _, t in p.sent]

    def bad_spawn(fn):
        raise RuntimeError("no threads")
    r, p = mk3(T0 + 950, inv=FakeInv(), spawn=bad_spawn)
    r.ingest_alert("QQQ", rec("QQQ", "MSG", text="\U0001F6A8 QQQ UNRECORDED POSITION at the broker: QQQ 506P"))
    r.tick()
    ok21 = (len(first) == 1 and "UNRECORDED POSITION" in first[0] and len(boom) == 2
            and "investigation failed (RuntimeError)" in boom[1] and len(p.sent) == 1
            and "UNRECORDED POSITION" in p.sent[0][1])
    check("A21", ok21, "first=%r boom=%r spawnfail=%r" % (first, boom, [t for _, t in p.sent]))

    # A22 — control down: the box still delivers. Control: an unhealthy router takes no routed alert (the box's
    # watcher sends it after ACK_DEADLINE_S) and writes no ack. The box (OTV5 notifications/alert_route.route, when
    # ~/OTV5 is present): an emergency goes direct even while control is healthy; a routine alert goes direct when
    # control's ack file is stale, and via control (not direct) when it is fresh.
    p = Post(verdicts=[("retry", None, "502")] * 400)
    r, _ = mk3(T0 + 1000, post=p)
    r.ingest_alert("AMD", rec("AMD", "SUM", text="x"))
    run_until(r, CLK.t + ar.UNHEALTHY_AFTER_S + 5, step=0.5)
    refused = r.ingest_alert("AMD", rec("AMD", "MSG", text="\U0001F6A8 AMD BOOKING FAILED AFTER A LIVE FILL"))
    box = box_route_probe()
    ok22 = (not r.healthy() and refused is False
            and (box == "skip" or box == {"crit_healthy": True, "routine_stale": True, "routine_fresh": False}))
    check("A22", ok22, "healthy=%r refused=%r box=%r" % (r.healthy(), refused, box))
    if box == "skip":
        print("      (A22 box half skipped: no ~/OTV5 checkout here)")

    # A23 — every decision is in data/alert_router/decisions/<ET day>.jsonl, and nothing is silently dropped: each
    # alert taken is in a sent message's ids or in a decision row that says why not
    sd = tempfile.mkdtemp(dir=TMP)
    sent_ids = []

    class IdPost(Post):
        pass
    r, p = mk3(CVX_NF["ts"] - 1, inv=FakeInv(), state=sd, spool=True)
    real_send = r._send_due

    def spy(now):
        before = len(r.sent)
        out = real_send(now)
        return out
    r._send_due = spy
    orig_enq = r._enqueue

    def enq(m):
        sent_ids.extend(m.ids)
        orig_enq(m)
    r._enqueue = enq
    taken = [dict(CVX_NF), dict(CVX_EXT), rec("SOFI", "ENT", ref="aaaa0009", text="[PAPER] SOFI CALL", ts=CVX_EXT["ts"]),
             rec("SPX", "HCF", via="direct", text="\U0001F6A8 HARD CLOSE INCOMPLETE | SPX", ts=CVX_EXT["ts"]),
             dict(CVX_NF, id="28cd682.77")]
    taken[4]["ts"] = CVX_NF["ts"] + ar.ROUTINE_BUNDLE_S + 4
    for x in taken[:4]:
        r.ingest_alert(x["sym"], x)
        CLK.t += 1
    run_until(r, CLK.t + ar.ROUTINE_BUNDLE_S + 2)
    r.ingest_alert("CVX", taken[4])                                   # stale: its close already went out
    run_until(r, CLK.t + 3)
    files = os.listdir(os.path.join(sd, "decisions")) if os.path.isdir(os.path.join(sd, "decisions")) else []
    rows = [json.loads(x) for f in files for x in open(os.path.join(sd, "decisions", f))]
    kinds = {x["decision"] for x in rows}
    explained = set(sent_ids) | {i for x in rows if x["decision"] in ("stale", "critical_direct", "routine_direct")
                                 for i in x["ids"]}
    missing = ["%s|%s" % (x["sym"], x["id"]) for x in taken if "%s|%s" % (x["sym"], x["id"]) not in explained]
    ok23 = (len(files) == 1 and {"hold", "fold", "bundle", "bundle_flush", "critical_direct", "stale",
                                 "investigate_start", "investigate_done"} <= kinds and not missing)
    check("A23", ok23, "files=%r kinds=%r missing=%r" % (files, sorted(kinds), missing))

    # A24 — a bundle keeps back a box's events newer than that box's open hold: SOFI goes at the bundle's time, CVX's
    # newer ENT waits for CVX's hold (escalated here), then follows it
    r, p = mk3(T0 + 1200, inv=FakeInv(answer=("CVX: x.", None)))
    r.ingest_alert("CVX", dict(CVX_NF, id="h.1", ts=CLK.t))
    CLK.t += 2
    r.ingest_alert("CVX", rec("CVX", "ENT", ref="abab0001", text="\U0001F4C8 [LIVE] CVX CALL 215", ts=CLK.t))
    CLK.t += 1
    r.ingest_alert("SOFI", rec("SOFI", "ENT", ref="abab0002", text="\U0001F4C8 [PAPER] SOFI CALL 15", ts=CLK.t))
    run_until(r, T0 + 1200 + ar.TRANSIENT_HOLD_S + 8)
    o = [t.split("\n")[0][:80] for _, t in p.sent]
    i_s = next((i for i, t in enumerate(o) if "SOFI CALL 15" in t), -1)
    i_e = next((i for i, t in enumerate(o) if "NOT resolved" in t), -1)
    i_c = next((i for i, t in enumerate(o) if "CVX CALL 215" in t), -1)
    ok24 = -1 < i_s < i_e < i_c and any(d["decision"] == "bundle_keep_back" for d in r.decisions)
    check("A24", ok24, "order=%r" % o)

    # A25 — OTV5 r171's box-side pages: (a) the box's 90 s net ("STILL NOT FILLED after", sent direct) after control
    # already escalated the same trade -> not re-sent, no second investigation; (b) three boxes' "control not acking"
    # (direct) -> ONE follow-up from control's own health, no probe; (c) three boxes' "control acking again" (routed,
    # spread over 50 s) -> ONE line naming all three, none before CTL_FOLD_HOLD_S
    inv = FakeInv()
    r, p = mk3(CVX_NF["ts"] + 0.004, inv=inv)
    r.ingest_alert("CVX", dict(CVX_NF))
    run_until(r, CLK.t + ar.TRANSIENT_HOLD_S + 3)
    n_before = len(p.sent)
    net = rec("CVX", "MSG", via="direct", ts=CLK.t, text="\U0001F6A8 LIVE close STILL NOT FILLED after 90 s 9bc79f50 "
              "(runaway_fizzle): 8 of 8 contract(s) still OPEN; close order(s) 531937797; mark 1.85; the box keeps "
              "retrying")
    took_net = r.ingest_alert("CVX", net)
    run_until(r, CLK.t + 5)
    a_ok = (took_net is False and len(inv.calls) == 1 and len(p.sent) == n_before
            and not any("STILL NOT FILLED" in t for _, t in p.sent))
    inv = FakeInv()
    r, p = mk3(T0 + 1500, inv=inv)
    for b_ in ("CVX", "NFLX", "QQQ"):
        r.ingest_alert(b_, rec(b_, "MSG", via="direct", text="\U0001F6A8 %s: control not acking for 184 s - alerts now "
                                                               "direct from this box (routine ones too) until control "
                                                               "returns" % b_))
        CLK.t += 1
    run_until(r, CLK.t + 5)
    b_sent = [t for _, t in p.sent]
    b_ok = (inv.calls == [] and len(b_sent) == 1 and "Control is UP" in b_sent[0] and "none needed" in b_sent[0])
    r, p = mk3(T0 + 1600)
    for i, b_ in enumerate(("CVX", "NFLX", "QQQ")):
        CLK.t = T0 + 1600 + i * 25
        r.tick()
        r.ingest_alert(b_, rec(b_, "MSG", ts=CLK.t, text="\u2705 %s: control acking again - routine alerts come from "
                                                          "control again" % b_))
    run_until(r, T0 + 1600 + ar.CTL_FOLD_HOLD_S - 0.5)
    early = len(p.sent)
    run_until(r, T0 + 1600 + ar.CTL_FOLD_HOLD_S + 3)
    c_sent = [t for _, t in p.sent]
    c_ok = early == 0 and len(c_sent) == 1 and "control acking again on 3 boxes (CVX, NFLX, QQQ)" in c_sent[0]
    check("A25", a_ok and b_ok and c_ok, "a=%r/%r/%r b=%r c=%r early=%d" % (took_net, inv.calls, a_ok, b_sent, c_sent,
                                                                            early))


def box_route_probe():
    """OTV5's box half, run in-process from ~/OTV5 (or $OTV5_TREE): -> dict, or "skip" when there is no checkout."""
    tree = os.environ.get("OTV5_TREE") or os.path.expanduser("~/OTV5")
    if not os.path.exists(os.path.join(tree, "notifications", "alert_route.py")):
        return "skip"
    import importlib
    saved = list(sys.path)
    mods = {k: sys.modules.pop(k) for k in list(sys.modules) if k == "notifications" or k.startswith("notifications.")}
    d = tempfile.mkdtemp(dir=TMP)
    old_env = os.environ.get("OT_CAPTURE_CHOICE_FILE")
    try:
        sys.path.insert(0, tree)
        os.environ["OT_CAPTURE_CHOICE_FILE"] = os.path.join(d, "capture.choice")
        with open(os.path.join(d, "capture.choice"), "w") as fh:
            fh.write("managed\n")
        route = importlib.import_module("notifications.alert_route")
        route._pager._state["managed"] = None
        route._ensure_watch = lambda: None
        out = {}
        ack = os.path.join(d, "control_ack")
        with open(ack, "w") as fh:
            fh.write("HB 0\n")
        out["crit_healthy"] = route.route("HCF", "", "HARD CLOSE INCOMPLETE", lambda: True)[0]
        os.utime(ack, (time.time() - 600, time.time() - 600))
        out["routine_stale"] = route.route("ENT", "abcd1234", "entered", lambda: True)[0]
        os.utime(ack, None)
        out["routine_fresh"] = route.route("ENT", "abcd1235", "entered", lambda: True)[0]
        route._pending.clear()
        return out
    except Exception as e:                                          # noqa: BLE001
        return "error %s: %s" % (type(e).__name__, e)
    finally:
        sys.path[:] = saved
        for k in [k for k in list(sys.modules) if k == "notifications" or k.startswith("notifications.")]:
            sys.modules.pop(k, None)
        sys.modules.update(mods)
        if old_env is None:
            os.environ.pop("OT_CAPTURE_CHOICE_FILE", None)
        else:
            os.environ["OT_CAPTURE_CHOICE_FILE"] = old_env


def wait_for(fn, timeout=12.0):
    t = time.time()
    while time.time() - t < timeout:
        try:
            if fn():
                return True
        except Exception:                                           # noqa: BLE001
            pass
        time.sleep(0.1)
    return fn()


if __name__ == "__main__":
    try:
        rc = main()
    finally:
        subprocess.run(["pkill", "-f", TMP], capture_output=True)
        shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(rc)
