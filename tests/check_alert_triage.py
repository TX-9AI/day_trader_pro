#!/usr/bin/env python3
"""
day_trader_pro/tests/check_alert_triage.py  v1.4
v1.4  2026-12-04  dtp r598 / BLIND.2 — a blind LIVE box is critical after 120 s, a feed restart is proven by fresh bars,
      a DOWN node is left at once (alert_triage v1.4, alert_router v0.5.3; INCIDENT BLIND_20261203). mk() answers the
      bars read fresh and injects a recording reassign; T1 knows BLIND_LIVE; T4 / T8 read "done - fresh 1m bar".
  T22  BLIND_LIVE: a BLD from a LIVE box, no position, blind 121 s, stamped in RTH -> BLIND_LIVE (critical, feed now,
       notify, RESTART_FEED); 120 s, a paper box, a drill, outside RTH -> BLIND; open > 0 -> BLIND_OPEN; a refusal ->
       REFUSED; the threshold equals OTV5 alert_route.BLIND_LIVE_CRIT_S when an OTV5 tree here carries it
  T23  control's own escalation: a LIVE box's 45 s page opens the episode; tick() raises it critical ONCE when blind >
       150 s in RTH (inbox escalation notify, one critical line); never for a paper box, never outside RTH, not when
       the box already sent its own BLIND_LIVE page, not after SIGHT; yesterday's open episode is dropped
  T24  the recovery: restart -> fresh bar -> "done - fresh 1m bar"; stale -> reassign this box -> second restart ->
       fresh -> "recovered" (REASSIGN row, recovered line); stale throughout -> "still_blind" with ONE critical line
       carrying feed_facts() of the feed journal (the 12-03 NFLX lines: 52.6.43.252 TLS, 129.153.134.53 HTTP 502); a
       SIGHT during the verify counts; the whole sequence is one action (cooldown)
  T25  12-03 REPLAYED (the router's spool records of NFLX, SPX, AMZN, GOOGL, 09:34-09:40 ET; a fake fleet whose node
       129.153.134.53 is dead from 09:37:34 and whose boxes see again one dial (60 s) after control moves them):
       without the probe line, NFLX is critical at 09:41:50 (the 5 s tick after 150 s) and both boxes are moved and
       see again - NFLX by 09:46, SPX (the worker is serial) by 09:50 (12-03: 15:45, and that sight was false); with
       the probe's 09:39:04 "DXLINK NODE 129.153.134.53 DOWN", both are moved at 09:39:04, see again a dial later, the
       restarts are "not needed", nothing is critical, and AMZN / GOOGL (on an up node) stay
  T26  on_node_down: in RTH every box on the node is reassigned once (avoid = [node]); again within 300 s -> recent;
       outside RTH or with the kill file -> nothing; the router hands the probe's own words (dxlink_probe.update()
       rendered) to the triage and still sends the line; a BLIND_LIVE BLD is not a trade investigation, BLIND_OPEN is
  T27  safety: an injected ssh with no reassign function never reaches dxlink_assign; feed_facts forwards only IPs and
       fixed words; BARS_CMD / FEED_CMD only read (?mode=ro, journalctl), no write SQL, no systemctl
v1.3  2026-12-03  dtp r597 / ROUTE.4 — the LIVE.6 stop escalation page is TRANSIENT (alert_triage v1.3).
  T21  OTV5 exit_engine's three LIVE.6 stop pages (the f-strings rendered, the box's siren prefix: at the bid, no fresh
       bid - MARKET, crossing with a MARKET order) classify TRANSIENT, class transient, feed hold, trade_ref() reads
       the id, stop_escalation() says the bid / market; a plain MSG and the retry pages are not stop pages; with an
       OTV5 tree here, the f-string fragments the regex copies are still in execution/exit_engine.py
v1.2  2026-12-01  dtp r592 / ROUTE.3 — classes and parity with OTV5 r171's box list (alert_triage v1.2, alert_router v0.5.0). T1 knows TRANSIENT; T13 waits
      out the routine bundle; T16 an ENT is in the bundle, not the P2 queue.
  T18  every OTV5 65e09a1 live-close retry page (exit_engine _alert_live_exit_once's f-strings rendered, the box's siren
       prefix) and position_manager's Exit NOT confirmed classify TRANSIENT, class transient, feed hold, and
       trade_ref() reads the trade id from the words; the "no longer holds .. Check the broker" page is CRITICAL
       (OTV5 r171), not transient;
       a retry page that also names a critical word stays CRITICAL; a record's own ref wins
  T19  alert_class() over every event type (critical / transient / routine / info), and the inbox line carries cls
       and ref
  T20  PARITY with the box (OTV5 r171 58b0142 notifications/alert_route v5.2, read from $OTV5_TREE, ~/OTV5 or the r171
       build tree, whichever holds v5.2; SKIP with the reason when none does): every alternative of the box's
       CRITICAL_RE is in alert_triage's CRIT_RE (DISK: DISK_RE) and in alert_router's; r171's rendered pages (the
       90 s net, the lost-gone close, control not acking, the ROUTE.2 three) are critical on the box, CRITICAL here and
       P0 in the router's regex; the 90 s net's trade id is read from its words; "control acking again" is not critical
       on either side
v1.1  2026-11-29  dtp r589 / ROUTE.2 — OTV5 r165's cash-critical pages and a live adoption are CRITICAL and sent now
      (alert_triage v1.1, alert_router v0.4.1). The page texts below are OTV5 2810f7a's f-strings rendered with sample
      values (main.py _x1_booking_failed, execution/order_guard.py _give_up_check, main.py _intraday_adopt's deferral).
  T15  each page (code MSG) classifies CRITICAL, feed now, inbox notify; the guard's other ORDER GUARD pages (clean
       sweep, filled-and-booked) and a plain MSG stay OTHER / group
  T16  the router: each page and a live ADP go to the P0 queue, never a group, and the first tick sends them; a plain
       MSG still waits in its group and an ENT stays P2; a router with no triage still sends the three pages at P0;
       a plain MSG a triage calls "now" goes to P0, not a group (the feed alone lifts it)
  T17  ADP: no mode field -> CRITICAL; mode LIVE (any case) -> CRITICAL; mode PAPER or paper true -> TRADE; paper
       false -> CRITICAL; an ADOPTED LONE SHORT is CRITICAL on a paper box too
v1.0  2026-11-08  dtp r540 / ROUTE.1 — control triages each alert by event type as it arrives (alert_triage.py v1.0,
      alert_router.py v0.4.0). No box, no Telegram, no EC2: fake clock, fake ssh, fake status poster.
  T1   classify(): every box code maps to its event type; BLIND with positions, BLIND refused by the session limit,
       disk and critical words are told apart
  T2   feed(): UP / DN in the 09:15 wake and the close -> digest; critical / disk / blind-with-positions -> now
  T3   on_event() writes one inbox line per event (type, feed, action, notify) and Claude's lines carry notify
  T4   a flat box still BLIND after the grace: flat proven by a read-only trades.db read, "working" posted, the feed
       restarted, the inbox says done
  T5   a box that heals itself inside the grace (SIGHT) is not touched
  T6   a box the fresh read finds holding is not touched (inbox notify); an unreadable box is "could not prove flat"
       - critical, untouched; the router's own open count stops the plan before any ssh
  T7   the kill-switch file: the event is still written, nothing is planned
  T8   one action per box per cooldown; the daily limit; both say so to the operator (critical) and the inbox
  T9   more than FLEET_BLIND_MAX boxes blind = a feed-side outage: no restart
  T10  START_BOT only for an unexpected DN in RTH outside the wake / close (a requested stop, 16:05, 08:00: none)
  T11  PURGE only outside RTH; a disk alert in RTH is the operator's
  T12  a failed action is critical and notify
  T14  the REAL flat-check command, run through bash against a throwaway trades.db: OPEN 0, then OPEN 1
  T13  the router: a wake-window UP wave is ONE message after DIGEST_HOLD_S (none at 30 s); a routed alert of a
       critical type goes out at once, ungrouped; a triage that raises costs no alert its delivery; a replay is not
       triaged; run() builds the triage only when it is not a dry run
"""
import json
import os
import sys
import tempfile
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import alert_triage as T  # noqa: E402
import alert_router as ar  # noqa: E402

FAILS, RAN = [], []
TMP = tempfile.mkdtemp(prefix="check_alert_triage_")


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg}")
    if not ok:
        FAILS.append(n)


def at(h, m, day=9):
    return datetime(2026, 11, day, h, m, tzinfo=T.ET).timestamp()


class Clock:
    def __init__(self, t):
        self.t = t
        self.hooks = []                      # (when, fn)

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += max(s, 0.5)
        for when, fn in list(self.hooks):
            if self.t >= when:
                self.hooks.remove((when, fn))
                fn()


def mk(t0, ssh_out=None, open_n=None, sd=None, bars=None, feed_log="", reassign=None):
    """bars(clock_t) -> the box's newest 1m bar epoch (default: fresh, 30 s old)."""
    clk = Clock(t0)
    posts, cmds = [], []
    sd = sd or tempfile.mkdtemp(dir=TMP)
    moves = []

    def ssh(ip, cmd, timeout=None):
        cmds.append(cmd)
        if cmd == T.FLAT_CMD:
            return ssh_out.get("flat", (0, "OPEN 0\n", "")) if ssh_out else (0, "OPEN 0\n", "")
        if cmd == T.BARS_CMD:
            b = bars(clk.t) if bars else clk.t - 30
            return 0, "BARS %d %.3f\n" % (int(b * 1000), clk.t), ""
        if cmd == T.FEED_CMD:
            return 0, feed_log, ""
        return ssh_out.get("act", (0, "active\n", "")) if ssh_out else (0, "active\n", "")

    def _reassign(syms, avoid, why):
        moves.append((list(syms), list(avoid), why, clk.t))
        return reassign(syms, avoid, why) if reassign else {s: {"from": "10.9.9.9", "to": "10.0.0.2", "ok": True}
                                                             for s in syms}
    tr = T.Triage(post_status=lambda k, t, boxes=(), cause="": posts.append((k, t)), ip_of=lambda b: "10.0.0.1",
                  ssh=ssh, state_dir=sd, clock=clk, sleep=clk.sleep, open_n=open_n, start=False, reassign=_reassign,
                  spawn=lambda fn: fn())
    tr.moves = moves
    return tr, clk, posts, cmds, sd


def inbox(sd):
    rows = []
    d = os.path.join(sd, "inbox")
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        rows += [json.loads(x) for x in open(os.path.join(d, f))]
    return rows


def rec(code, text="", **kw):
    r = {"id": kw.pop("id", "a.%s" % code), "code": code, "text": text, "via": kw.pop("via", "control"), "ts": 0}
    r.update(kw)
    return r


# T1
cases = [(rec("HCF", "x"), "CRITICAL"), (rec("MSG", "KILL SWITCH engaged"), "CRITICAL"),
         (rec("BLD", "BOT IS BLIND", open=1), "BLIND_OPEN"), (rec("BLD", "BOT IS BLIND", open=0), "BLIND"),
         (rec("BLD", "BOT IS BLIND", open=0, paper=False, blind_for_s=121.0, ts=at(11, 0)), "BLIND_LIVE"),
         (rec("BLD", "BOT IS BLIND", cause="SESSION_LIMIT on dxlink"), "REFUSED"), (rec("DSK", "DISK 94%"), "DISK"),
         (rec("SEE", "Sight restored"), "SIGHT"), (rec("DN", "OptionsBot STOPPED"), "BOT_DOWN"),
         (rec("UP", "STARTED"), "BOT_UP"), (rec("ENT", "entered"), "TRADE"), (rec("SUM", "summary"), "SUMMARY"),
         (rec("MSG", "something new"), "OTHER"),
         (rec("MSG", "\U0001F6A8 LIVE close NOT FILLED by deadline 9bc79f50 (order 531937797 ended Cancelled, zero "
                     "fills) \u2014 position stays OPEN; re-pricing and retrying"), "TRANSIENT")]
got = [(T.classify(r), want) for r, want in cases]
ck("T1", all(g == w for g, w in got) and set(T.POLICY) == {w for _r, w in cases},
   "mismatches %s" % [(g, w) for g, w in got if g != w])

# T2
tr, clk, *_ = mk(at(9, 16))
f_wake = tr.feed(rec("UP", "STARTED"))
f_mid = tr.feed(rec("UP", "STARTED"), now=at(11, 0))
f_close = tr.feed(rec("DN", "STOPPED"), now=at(16, 5))
f_now = [tr.feed(rec(c, t, open=1)) for c, t in (("HCF", ""), ("DSK", "DISK 93%"), ("BLD", "BLIND"))]
ck("T2", f_wake == "digest" and f_mid == "group" and f_close == "digest" and f_now == ["now"] * 3,
   "%s %s %s %s" % (f_wake, f_mid, f_close, f_now))

# T3
tr, clk, posts, cmds, sd = mk(at(11, 0))
tr.on_event("AMD", rec("HCF", "HARD CLOSE INCOMPLETE"))
tr.on_event("AMD", rec("ENT", "entered", id="a.2"))
rows = inbox(sd)
ck("T3", len(rows) == 2 and rows[0]["type"] == "CRITICAL" and rows[0]["notify"] is True and rows[0]["feed"] == "now"
   and rows[1]["type"] == "TRADE" and rows[1]["notify"] is False and rows[1]["action"] is None and cmds == [],
   "%r" % rows)

# T4
tr, clk, posts, cmds, sd = mk(at(11, 0))
typ, feed, plan = tr.on_event("AMD", rec("BLD", "BOT IS BLIND", open=0, cause="BARS_STALE"))
item = tr.q.get_nowait()
res = tr.act(*item)
rows = inbox(sd)
ck("T4", plan == "RESTART_FEED" and res == "done"
   and cmds == [T.FLAT_CMD, T.ACTION_CMD["RESTART_FEED"], T.BARS_CMD]
   and posts and posts[0][0] == "working" and "restart feed on AMD" in posts[0][1]
   and clk.t - at(11, 0) >= T.BLIND_GRACE_S and rows[-1]["result"].startswith("done - fresh 1m bar"),
   "res %s cmds %s posts %s" % (res, cmds, posts))

# T5
tr, clk, posts, cmds, sd = mk(at(11, 0))
tr.on_event("AMD", rec("BLD", "BOT IS BLIND", open=0))
item = tr.q.get_nowait()
clk.hooks.append((at(11, 0) + 30, lambda: tr.on_event("AMD", rec("SEE", "Sight restored", id="a.see"))))
res = tr.act(*item)
ck("T5", res == "healed" and clk.t < at(11, 0) + T.BLIND_GRACE_S and cmds == [] and posts == [] and inbox(sd)[-1]["result"].startswith("not needed"),
   "res %s cmds %s" % (res, cmds))

# T6
tr, clk, posts, cmds, sd = mk(at(11, 0), ssh_out={"flat": (0, "OPEN 2\n", "")})
tr.on_event("AMD", rec("BLD", "BOT IS BLIND", open=0))
res_h = tr.act(*tr.q.get_nowait())
row_h = inbox(sd)[-1]
tr2, clk2, posts2, cmds2, sd2 = mk(at(11, 0), ssh_out={"flat": (255, "", "ssh timeout")})
tr2.on_event("AMD", rec("BLD", "BOT IS BLIND", open=0))
res_u = tr2.act(*tr2.q.get_nowait())
tr4, _c4, _p4, cmds4, _sd4 = mk(at(11, 0), ssh_out={"flat": (1, "OPEN 0\n", "sqlite3.OperationalError")})
tr4.on_event("AMD", rec("BLD", "BOT IS BLIND", open=0))
res_e = tr4.act(*tr4.q.get_nowait())
tr3, _c3, _p3, cmds3, _sd3 = mk(at(11, 0), open_n=lambda b: 1)
_t, _f, plan3 = tr3.on_event("AMD", rec("BLD", "BOT IS BLIND", open=0))
ck("T6", res_h == "holding" and cmds == [T.FLAT_CMD] and row_h["notify"] is True and "2 open" in row_h["result"]
   and res_u == "failed" and cmds2 == [T.FLAT_CMD] and posts2 and posts2[-1][0] == "critical"
   and "could not prove the box flat" in posts2[-1][1] and res_e == "failed" and cmds4 == [T.FLAT_CMD]
   and plan3 is None and cmds3 == [] and tr3.q.empty(),
   "%s %s %s / %s %s / %s" % (res_h, cmds, row_h, res_u, posts2, plan3))

# T7
tr, clk, posts, cmds, sd = mk(at(11, 0))
open(os.path.join(sd, T.KILL_FILE), "w").close()
_t, _f, plan = tr.on_event("AMD", rec("BLD", "BOT IS BLIND", open=0))
ck("T7", plan is None and tr.q.empty() and len(inbox(sd)) == 1, "plan %s" % plan)

# T8
tr, clk, posts, cmds, sd = mk(at(11, 0))
tr.on_event("AMD", rec("BLD", "BOT IS BLIND", open=0))
r1 = tr.act(*tr.q.get_nowait())
tr.on_event("AMD", rec("BLD", "BOT IS BLIND", open=0, id="a.b2"))
r2 = tr.act(*tr.q.get_nowait())
lim_post = posts[-1]
for k in range(3):                                         # past the cooldown each time: 2 more, then the day's limit
    clk.t += T.ACTION_COOLDOWN_S + 1
    tr.on_event("AMD", rec("BLD", "BOT IS BLIND", open=0, id="a.c%d" % k))
    last = tr.act(*tr.q.get_nowait())
ck("T8", r1 == "done" and r2 == "limited" and lim_post[0] == "critical" and "cooldown" in lim_post[1]
   and last == "limited" and "daily limit" in posts[-1][1] and inbox(sd)[-1]["notify"] is True,
   "%s %s %s %s" % (r1, r2, last, posts[-1]))

# T9
tr, clk, posts, cmds, sd = mk(at(11, 0))
for b in ("AMD", "AVGO", "CRM", "CVX"):
    _t, _f, plan = tr.on_event(b, rec("BLD", "BOT IS BLIND", open=0, id="x." + b))
queued = tr.q.qsize()
ck("T9", plan is None and queued == T.FLEET_BLIND_MAX and cmds == [], "plan %s queued %d" % (plan, queued))

# T10
plans = []
for when, cause in ((at(11, 0), ""), (at(11, 0), "shutdown requested"), (at(16, 5), ""), (at(8, 0), ""),
                    (at(9, 20), "")):
    tr, *_ = mk(when)
    plans.append(tr.on_event("AMD", rec("DN", "OptionsBot STOPPED", cause=cause))[2])
ck("T10", plans == ["START_BOT", None, None, None, None], "%s" % plans)

# T11
tr, *_ = mk(at(17, 30))
p_after = tr.on_event("AMD", rec("DSK", "DISK 94%"))[2]
tr, *_ = mk(at(11, 0))
p_rth = tr.on_event("AMD", rec("DSK", "DISK 94%"))[2]
ck("T11", p_after == "PURGE" and p_rth is None, "%s %s" % (p_after, p_rth))

# T12
tr, clk, posts, cmds, sd = mk(at(11, 0), ssh_out={"act": (1, "failed\n", "")})
tr.on_event("AMD", rec("DN", "OptionsBot STOPPED"))
res = tr.act(*tr.q.get_nowait())
ck("T12", res == "failed" and posts[-1][0] == "critical" and inbox(sd)[-1]["notify"] is True
   and inbox(sd)[-1]["result"].startswith("FAILED"), "%s %s" % (res, posts))


# T13 — the router
class Post:
    def __init__(self):
        self.sent = []

    def __call__(self, text):
        self.sent.append((CLK.t, text))
        return "ok", None, ""


CLK = Clock(at(9, 16))
p = Post()
tr, _c, _p, _cm, sd = mk(at(9, 16))
tr.clock = CLK
r = ar.Router(p, state_dir=os.path.join(TMP, "r13"), clock=CLK, spool=False, triage=tr, log=lambda m: None)
for i, b in enumerate(("AMD", "AVGO", "CRM")):
    r.tick()
    r.ingest_alert(b, rec("UP", "🚀 %s STARTED" % b, id="u%d" % i, ts=CLK.t))
    for _ in range(4):
        CLK.t += 5
        r.tick()
n30 = len(p.sent)                                          # 60 s in: a plain group would have gone at 20 s
while CLK.t < at(9, 16) + ar.DIGEST_HOLD_S + 10:
    CLK.t += 5
    r.tick()
wave = [t for _ts, t in p.sent]
CLK.t = at(11, 0)
r.tick()
r.ingest_alert("NVDA", rec("MSG", "EMERGENCY flatten failed", id="m1", ts=CLK.t))
r.tick()
crit_at_once = any("EMERGENCY flatten failed" in t for _ts, t in p.sent[len(wave):])


class Boom:
    def on_event(self, *a):
        raise RuntimeError("boom")


p2 = Post()
CLK.t = at(11, 0)
r2 = ar.Router(p2, state_dir=os.path.join(TMP, "r13b"), clock=CLK, spool=False, triage=Boom(), log=lambda m: None)
r2.tick()
took = r2.ingest_alert("AMD", rec("ENT", "entered AMD", id="e1", ts=CLK.t))
for _ in range(int(ar.ROUTINE_BUNDLE_S / 2) + 3):           # v1.2: an ENT is bundled ROUTINE_BUNDLE_S
    r2.tick()
    CLK.t += 2
seen = []
r3 = ar.Router(Post(), state_dir=os.path.join(TMP, "r13c"), clock=CLK, spool=False,
               triage=type("S", (), {"on_event": lambda self, b, x: seen.append(b) or ("OTHER", "group", None)})(),
               log=lambda m: None)
r3.ingest_alert("AMD", rec("ENT", "x", id="z1", ts=CLK.t), replay=True)
import inspect  # noqa: E402
src = inspect.getsource(ar.run)
ck("T13", n30 == 0 and len(wave) == 1 and all(b in wave[0] for b in ("AMD", "AVGO", "CRM")) and crit_at_once
   and took is True and any("entered AMD" in t for _ts, t in p2.sent) and seen == []
   and "if not dry_run:" in src and "alert_triage.Triage(" in src,
   "n30 %d wave %r crit %s took %s seen %s" % (n30, wave, crit_at_once, took, seen))

# T14 — the real command line
import sqlite3  # noqa: E402
import subprocess  # noqa: E402
home = os.path.join(TMP, "home")
os.makedirs(os.path.join(home, "options-trader"))
db = os.path.join(home, "options-trader", "trades.db")
c = sqlite3.connect(db)
c.execute("CREATE TABLE trades (trade_id TEXT, status TEXT)")
c.execute("INSERT INTO trades VALUES ('t1', 'closed')")
c.commit()
o0 = subprocess.run(["bash", "-c", T.FLAT_CMD], capture_output=True, text=True, env=dict(os.environ, HOME=home)).stdout
c.execute("INSERT INTO trades VALUES ('t2', 'open')")
c.commit()
c.close()
o1 = subprocess.run(["bash", "-c", T.FLAT_CMD], capture_output=True, text=True, env=dict(os.environ, HOME=home)).stdout
ck("T14", o0.strip() == "OPEN 0" and o1.strip() == "OPEN 1", "%r %r" % (o0, o1))

# T15-T17 — ROUTE.2 (v1.1): OTV5 r165's cash-critical pages and the live adoption
PAGES = {
    "booking": "\U0001F6A8 QQQ BOOKING FAILED AFTER A LIVE FILL (PARK): KeyError: 'fill_price'. The fill is at the "
               "broker with no trades.db row. NO NEW ENTRY OF ANY SETUP this session (this process); the reconcile "
               "adopts and manages the position. Check tastytrade shows ONE position. 11:01 ET",
    "guard": "\U0001F534 ORDER GUARD [QQQ] \u2014 PARK entry: order 412233 on QQQ   261130P00505000 still unresolved "
             "after 120 s (status ROUTED). NO NEW ENTRIES on QQQ; exits unaffected. Reconcile adopts any fill. Check "
             "the order book.",
    "unrecorded": "\u26a0\ufe0f QQQ UNRECORDED POSITION at the broker: QQQ   261130P00505000. A pending booking holds "
                  "the leg; the adopt waits for the order guard. 11:02 ET",
}
NOT_CRIT = {
    "guard_clean": "\u2705 ORDER GUARD [QQQ] \u2014 working-order sweep now clean; entries resume.",
    "guard_booked": "\u2705 ORDER GUARD \u2014 PARK entry: order 412233 filled 1 @ 2.15; booked under PARK.",
    "plain": "something new",
}
ADP_TEXT = ("\U0001F91D OptionsBot ADOPTED POSITION (long) | QQQ | QQQ 505P \u00d71 @ $2.15 | no DB plan \u2014 now "
            "managing after intraday reconcile | 11:02 ET")

tr, clk, posts, cmds, sd = mk(at(11, 0))
got15 = {}
for k, txt in list(PAGES.items()) + list(NOT_CRIT.items()):
    typ, feed, plan = tr.on_event("QQQ", rec("MSG", txt, id="p." + k))
    got15[k] = (typ, feed, inbox(sd)[-1]["notify"], plan)
ok15 = (all(got15[k] == ("CRITICAL", "now", True, None) for k in PAGES)
        and all(got15[k] == ("OTHER", "group", False, None) for k in NOT_CRIT) and cmds == [])
ck("T15", ok15, "%r" % got15)


def _router(triage):
    pp = Post()
    clk = Clock(at(11, 0))
    if triage is not None:
        triage.clock = clk
    rr = ar.Router(pp, state_dir=tempfile.mkdtemp(dir=TMP), clock=clk, spool=False, triage=triage, log=lambda m: None)
    rr.tick()
    return rr, pp


def _where(rr, aid):
    """-> ('queue', prio) | ('group', None) | (None, None) for the alert id `aid` on box QQQ."""
    for prio, _s, m in rr.queue:
        if "QQQ|%s" % aid in m.ids:
            return "queue", prio
    for g in rr.groups.values():
        if any(str(x.get("id")) == aid for x in g.members.values()):
            return "group", None
    if any("QQQ|%s" % aid in e["ids"] for e in rr.bundle):           # v1.2 (ROUTE.3): a routine event
        return "bundle", None
    return None, None


got16, sent16 = {}, {}
cases16 = [(k, "MSG", txt) for k, txt in PAGES.items()] + [("adp", "ADP", ADP_TEXT), ("plain", "MSG", "something new"),
                                                           ("ent", "ENT", "QQQ entered PARK")]
for k, code, txt in cases16:
    rr, pp = _router(mk(at(11, 0))[0])
    rr.ingest_alert("QQQ", rec(code, txt, id="r." + k, ts=at(11, 0)))
    got16[k] = _where(rr, "r." + k)
    rr.tick()
    sent16[k] = any(txt in s for _ts, s in pp.sent)
bare = {}
for k, txt in PAGES.items():
    rr, pp = _router(None)
    rr.ingest_alert("QQQ", rec("MSG", txt, id="b." + k, ts=at(11, 0)))
    bare[k] = _where(rr, "b." + k)
stub = type("Now", (), {"on_event": lambda self, b, x: ("CRITICAL", "now", None)})()     # the router's own CRIT_RE
rr, pp = _router(None)                                                                 # does not know this text:
rr.triage = stub                                                                       # only the feed can lift it
rr.ingest_alert("QQQ", rec("MSG", "a plain message the triage calls now", id="s.1", ts=at(11, 0)))
got16["stub_now"] = _where(rr, "s.1")
ok16 = (all(got16[k] == ("queue", ar.P_CRIT) and sent16[k] for k in list(PAGES) + ["adp"])
        and got16["stub_now"] == ("queue", ar.P_CRIT)
        and got16["plain"] == ("group", None) and not sent16["plain"]
        and got16["ent"] == ("bundle", None)
        and all(bare[k] == ("queue", ar.P_CRIT) for k in PAGES))
ck("T16", ok16, "routed %r sent %r bare %r" % (got16, sent16, bare))

cases17 = [({}, "CRITICAL"), ({"mode": "LIVE"}, "CRITICAL"), ({"mode": "live"}, "CRITICAL"),
           ({"mode": "PAPER"}, "TRADE"), ({"mode": "paper"}, "TRADE"), ({"paper": True}, "TRADE"),
           ({"paper": False}, "CRITICAL"), ({"mode": "LIVE", "paper": True}, "CRITICAL"), ({"mode": ""}, "CRITICAL")]
got17 = [(kw, T.classify(rec("ADP", ADP_TEXT, **kw)), want) for kw, want in cases17]
lone = T.classify(rec("ADP", "\U0001F6A8 ADOPTED LONE SHORT (anomaly) | QQQ | x", mode="PAPER"))
tr, clk, posts, cmds, sd = mk(at(11, 0))
_typ, feed17, _pl = tr.on_event("QQQ", rec("ADP", ADP_TEXT, id="a.live"))
row17 = inbox(sd)[-1]
ck("T17", all(g == w for _kw, g, w in got17) and lone == "CRITICAL" and feed17 == "now" and row17["notify"] is True
   and row17["type"] == "CRITICAL", "%r lone %s feed %s" % ([x for x in got17 if x[1] != x[2]], lone, feed17))

# T18 / T19 — v1.2 (ROUTE.3)
S = "\U0001F6A8 "
RETRY = {
    "not_filled": S + "LIVE close NOT FILLED by deadline 9bc79f50 (order 531937797 ended Cancelled, zero fills) \u2014 "
                      "position stays OPEN; re-pricing and retrying",
    "unfilled": S + "LIVE close UNFILLED at deadline 9bc79f50 order 531937797; cancel failed (Timeout) \u2014 resuming "
                    "same order next tick, position stays OPEN",
    "rejected": S + "LIVE close REJECTED 9bc79f50 order 531937797: price too far \u2014 position stays OPEN; retry loop "
                    "engaged",
    "refused": S + "LIVE close REFUSED 9bc79f50 by the broker: margin \u2014 nothing working; position stays OPEN; the "
                   "next pass re-prices and retries",
    "nomark": S + "LIVE close 9bc79f50: NO MARK for CVX \u2014 nothing posted before the cross (no market order into an "
                  "unknown book); retrying each tick, position stays OPEN",
    "nomark2": S + "LIVE close 9bc79f50: NO MARK and no best case for CVX \u2014 nothing posted before the cross; "
                   "retrying each tick, position stays OPEN",
    "kept": S + "LIVE close 9bc79f50: the kept close order 531937797 could not be read (Timeout) \u2014 nothing posted; "
                "it is re-read next pass, position stays OPEN",
    "lostbook": S + "LIVE close 9bc79f50: reply lost and the broker's book is UNREADABLE (Timeout) \u2014 nothing posts "
                    "until it reads; position stays OPEN",
    "lostpos": S + "LIVE close 9bc79f50: reply lost, no order in the book, and the positions are UNREADABLE (x) \u2014 "
                   "nothing posts until they read; position stays OPEN",
    "notconf": "Exit NOT confirmed for 9bc79f50 (no fill) \u2014 position stays OPEN, will retry",
}
got18 = {k: (T.classify(rec("MSG", t)), T.alert_class(rec("MSG", t)), T.trade_ref(rec("MSG", t))) for k, t in RETRY.items()}
gone = T.classify(rec("MSG", S + "LIVE close 9bc79f50: reply lost, no close order in the book, and the broker no longer "
                             "holds 8 of CVX \u2014 NO new close (it could open a short); the reconcile settles the row. "
                             "Check the broker."))
crit18 = T.classify(rec("MSG", RETRY["not_filled"] + " KILL SWITCH"))
own = T.trade_ref(rec("MSG", RETRY["not_filled"], ref="abcdef12"))
tr, clk, posts, cmds, sd = mk(at(11, 0))
_t, feed18, _p = tr.on_event("CVX", rec("MSG", RETRY["not_filled"], id="tr.1"))
ck("T18", all(v == ("TRANSIENT", "transient", "9bc79f50") for v in got18.values()) and gone == "CRITICAL"
   and crit18 == "CRITICAL" and own == "abcdef12" and feed18 == "hold" and cmds == [],
   "%r gone %s crit %s own %s feed %s" % ({k: v for k, v in got18.items() if v[0] != "TRANSIENT" or v[2] != "9bc79f50"},
                                         gone, crit18, own, feed18))
want19 = {"CRITICAL": "critical", "BLIND_OPEN": "critical", "BLIND_LIVE": "critical", "TRANSIENT": "transient",
          "TRADE": "routine"}
cls19 = {t: T.CLASS_OF.get(t) for t in T.POLICY}
row19 = inbox(sd)[-1]
ok19 = (set(cls19) == set(T.POLICY) and all(cls19[t] == want19.get(t, "info") for t in T.POLICY)
        and T.alert_class(rec("EXT", "x")) == "routine" and T.alert_class(rec("HCF", "x")) == "critical"
        and T.alert_class(rec("ADP", "ADOPTED", mode="PAPER")) == "routine" and T.alert_class(rec("UP", "x")) == "info"
        and row19["cls"] == "transient" and row19["ref"] == "9bc79f50")
ck("T19", ok19, "%r row %r" % (cls19, {k: row19.get(k) for k in ("cls", "ref")}))

# T21 — v1.3 (ROUTE.4): the LIVE.6 stop escalation pages are transient
STOPS = {
    "bid": S + "LIVE stop da5b1fc0 (hard_stop_19% pnl=-28.3%): stop escalation: 2 unfilled passes - at the bid 0.41 "
               "(LIVE.6)",
    "nobid": S + "LIVE stop da5b1fc0 (hard_stop_19% pnl=-28.3%): stop escalation: 3 unfilled passes, no fresh bid - "
                 "MARKET (LIVE.6)",
    "cross": S + "LIVE stop da5b1fc0 (runaway_fizzle: vwap (x)): 3 passes unfilled - crossing with a MARKET order "
                 "(LIVE.6)",
}
got21 = {k: (T.classify(rec("MSG", x)), T.alert_class(rec("MSG", x)), T.trade_ref(rec("MSG", x)),
             T.stop_escalation(x)) for k, x in STOPS.items()}
tr21, _c21, _p21, cmds21, _sd21 = mk(at(11, 0))
_t21, feed21, _a21 = tr21.on_event("NFLX", rec("MSG", STOPS["bid"], id="st.1"))
src21 = None
for tree21 in (os.environ.get("OTV5_TREE") or "", os.path.expanduser("~/OTV5")):
    pth = os.path.join(tree21, "execution", "exit_engine.py") if tree21 else ""
    if pth and os.path.exists(pth):
        src21 = open(pth, encoding="utf-8").read()
        break
frag_ok = src21 is None or all(f in src21 for f in (
    'f"LIVE stop {tid[:8]} ({reason}): {why} (LIVE.6)"', 'why = f"stop escalation: {n} unfilled passes - at the ',
    'f"LIVE stop {tid[:8]} ({reason}): {n} passes unfilled - crossing with a "', '"MARKET order (LIVE.6)"'))
ck("T21", got21 == {"bid": ("TRANSIENT", "transient", "da5b1fc0", "the bid"),
                    "nobid": ("TRANSIENT", "transient", "da5b1fc0", "market"),
                    "cross": ("TRANSIENT", "transient", "da5b1fc0", "market")}
   and feed21 == "hold" and cmds21 == [] and T.stop_escalation(RETRY["not_filled"]) is None
   and T.stop_escalation("NFLX entry rung 2 unfilled") is None and T.classify(rec("MSG", "LIVE stop words")) == "OTHER"
   and frag_ok, "%r feed %s frag %s%s" % (got21, feed21, frag_ok, "" if src21 else " (no OTV5 tree: fragments skipped)"))

# T20 — parity with the box's critical list (OTV5 r171)
import importlib.util  # noqa: E402
import re as _re  # noqa: E402


def _box_route():
    for tree in (os.environ.get("OTV5_TREE"), os.path.expanduser("~/OTV5"), "/home/ubuntu/otv5_builds/alert_direct/w"):
        f = os.path.join(tree or "/nonexistent", "notifications", "alert_route.py")
        if os.path.exists(f) and _re.search(r"alert_route\.py  v5\.([2-9]|\d\d)\b", open(f, encoding="utf-8").read(3000)):
            src = open(f, encoding="utf-8").read()
            m = _re.search(r"^CRITICAL_RE = re\.compile\((.*?)re\.IGNORECASE\)", src, _re.S | _re.M)
            pat = "".join(eval(x) for x in _re.findall(r'r"(?:[^"\\]|\\.)*"', m.group(1)))  # noqa: S307
            return tree, _re.compile(pat, _re.IGNORECASE)
    return None, None


def _alts(p):
    out, depth, cur, i = [], 0, "", 0
    while i < len(p):
        ch = p[i]
        if ch == "\\":
            cur += p[i:i + 2]
            i += 2
            continue
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == "|" and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
        i += 1
    return out + [cur]


tree20, BOX_RE = _box_route()
if BOX_RE is None:
    ck("T20", True, "SKIP - no OTV5 tree with alert_route v5.2 here")
else:
    box_alts = set(_alts(BOX_RE.pattern))
    tri_alts, rt_alts = set(_alts(T.CRIT_RE.pattern)), set(_alts(ar.CRIT_RE.pattern))
    miss_t = sorted(box_alts - tri_alts - {"DISK"})
    miss_r = sorted(box_alts - rt_alts)
    R171 = {
        "net90": "\U0001F6A8 LIVE close STILL NOT FILLED after 90 s 9bc79f50 (runaway_fizzle): 8 of 8 contract(s) still "
                 "OPEN; close order(s) 531937797, 531938160; mark 1.85; last limit 1.85; first attempt 10:12:06 ET (92 s "
                 "ago); the box keeps retrying",
        "lostgone": "\U0001F6A8 LIVE close 9bc79f50: reply lost, no close order in the book, and the broker no longer "
                    "holds 8 of CVX   261205P00212500 \u2014 NO new close (it could open a short); the reconcile settles "
                    "the row. Check the broker.",
        "ctldown": "\U0001F6A8 CVX: control not acking for 184 s - alerts now direct from this box (routine ones too) "
                   "until control returns",
    }
    R171.update({"r2_" + k: v for k, v in PAGES.items()})
    up = "\u2705 CVX: control acking again - routine alerts come from control again"
    bad = {k: (bool(BOX_RE.search(t)), T.classify(rec("MSG", t)), bool(ar.CRIT_RE.search(t))) for k, t in R171.items()}
    bad = {k: v for k, v in bad.items() if v != (True, "CRITICAL", True)}
    ck("T20", not miss_t and not miss_r and not bad and T.trade_ref(rec("MSG", R171["net90"])) == "9bc79f50"
       and not BOX_RE.search(up) and T.classify(rec("MSG", up)) == "OTHER" and not ar.CRIT_RE.search(up),
       "tree %s miss_triage %r miss_router %r bad %r" % (tree20, miss_t, miss_r, bad))

# ── v1.4 (BLIND.2) ───────────────────────────────────────────────────────────────────────────────────────────────
def at3(h, m, s=0):
    return datetime(2026, 12, 3, h, m, int(s), tzinfo=T.ET).timestamp() + (s - int(s))


def bld(box, ts, paper, bf=45.0, open_=0, **kw):
    r = {"id": kw.pop("id", "%s.b%s" % (box, ts)), "code": "BLD", "ref": "", "sym": box, "via": "control",
         "crit": False, "ts": ts, "text": "\U0001F534 %sBOT IS BLIND | %s | BARS_STALE on 1m | blind %.0fs | no open "
         "positions" % ("[PAPER] " if paper else "", box, bf), "cause": "BARS_STALE on 1m", "open": open_,
         "paper": paper, "drill": False, "blind_for_s": bf}
    r.update(kw)
    return r


# T22
g22 = {
    "live121": T.classify(bld("NFLX", at3(9, 41, 33), False, 121.0)),
    "live120": T.classify(bld("NFLX", at3(9, 41, 33), False, 120.0)),
    "paper": T.classify(bld("SPX", at3(9, 41, 33), True, 900.0)),
    "drill": T.classify(bld("NFLX", at3(9, 41, 33), False, 900.0, drill=True)),
    "pre": T.classify(bld("NFLX", at3(9, 20), False, 900.0)),
    "close": T.classify(bld("NFLX", at3(16, 0), False, 900.0)),
    "open": T.classify(bld("NFLX", at3(10, 0), False, 900.0, open_=1)),
    "refused": T.classify(bld("NFLX", at3(10, 0), False, 900.0, cause="SESSION_LIMIT on dxlink")),
    "nots": T.classify(bld("NFLX", "x", False, 900.0)),
}
w22 = {"live121": "BLIND_LIVE", "live120": "BLIND", "paper": "BLIND", "drill": "BLIND", "pre": "BLIND",
       "close": "BLIND", "open": "BLIND_OPEN", "refused": "REFUSED", "nots": "BLIND"}
tr, clk, posts, cmds, sd = mk(at3(9, 41, 33))
typ22, feed22, plan22 = tr.on_event("NFLX", bld("NFLX", at3(9, 41, 33), False, 135.0))
row22 = inbox(sd)[-1]
box_v, box_tree = None, None
for tree in (os.environ.get("OTV5_TREE"), os.path.expanduser("~/OTV5"), "/home/ubuntu/otv5_builds/blind_feed/w"):
    f = os.path.join(tree or "/nonexistent", "notifications", "alert_route.py")
    if os.path.exists(f):
        mm = _re.search(r"^BLIND_LIVE_CRIT_S = ([0-9.]+)", open(f, encoding="utf-8").read(), _re.M)
        if mm:
            box_v, box_tree = float(mm.group(1)), tree
            break
ck("T22", g22 == w22 and typ22 == "BLIND_LIVE" and feed22 == "now" and plan22 == "RESTART_FEED"
   and row22["cls"] == "critical" and row22["notify"] is True and T.alert_class(bld("N", at3(10, 0), False, 200.0))
   == "critical" and (box_v is None or box_v == T.BLIND_LIVE_CRIT_S),
   "got %r plan %s row %s box %s (%s)" % ({k: v for k, v in g22.items() if v != w22[k]}, plan22, row22.get("cls"),
                                          box_v, box_tree or "no OTV5 tree with BLIND_LIVE_CRIT_S - parity skipped"))

# T23
tr, clk, posts, cmds, sd = mk(at3(9, 40, 3))
tr.on_event("NFLX", bld("NFLX", at3(9, 40, 3), False))              # blind since 09:39:18
tr.on_event("SPX", bld("SPX", at3(9, 40, 3), True))
early = tr.tick(at3(9, 41, 47))                                      # 149 s
r23 = tr.tick(at3(9, 41, 49))                                        # 151 s
again = tr.tick(at3(9, 50))
esc = [r for r in inbox(sd) if r.get("kind") == "escalation"]
tr2, clk2, posts2, _c2, sd2 = mk(at3(9, 40, 3))
tr2.on_event("NFLX", bld("NFLX", at3(9, 40, 3), False))
tr2.on_event("NFLX", bld("NFLX", at3(9, 41, 33), False, 135.0, id="n2"))   # the box's own critical page first
own = tr2.tick(at3(9, 42))
tr3, *_ = mk(at3(15, 58))
tr3.on_event("NFLX", bld("NFLX", at3(15, 58), False))
late = tr3.tick(at3(16, 1))
tr4, *_ = mk(at3(10, 0))
tr4.on_event("NFLX", bld("NFLX", at3(10, 0), False))
tr4.on_event("NFLX", rec("SEE", "Sight restored", id="s4"))
healed = tr4.tick(at3(10, 5))
tr5, *_ = mk(at3(15, 59))
tr5.on_event("NFLX", bld("NFLX", at3(15, 59), False))
nextday = tr5.tick(datetime(2026, 12, 4, 9, 33, tzinfo=T.ET).timestamp())
crit23 = [p for p in posts if p[0] == "critical"]
ck("T23", early == [] and r23 == ["NFLX"] and again == [] and len(esc) == 1 and esc[0]["notify"] is True
   and len(crit23) == 1 and "NFLX [LIVE] blind 151 s" in crit23[0][1] and own == [] and late == [] and healed == []
   and nextday == [] and "NFLX" not in tr5.episodes,
   "early %s raised %s again %s esc %d crit %s own %s late %s healed %s nextday %s" % (
       early, r23, again, len(esc), crit23, own, late, healed, nextday))

# T24
FEED_1203 = "\n".join([
    "2026-12-03 14:41:34,764 INFO FEED.13 dxlink node 52.6.43.252 for tasty-openapi-dxlink-md-ws.dxfeed.com (spread by "
    "symbol hash over 15 node(s))",
    "2026-12-03 14:41:34,802 ERROR feed stream error on dxlink node 52.6.43.252: ConnectError: [SSL: "
    "CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for "
    "'tasty-openapi-dxlink-md-ws.dxfeed.com'. (_ssl.c:1032)",
    "2026-12-03 14:43:07,990 INFO FEED.13 dxlink node 129.153.134.53 for tasty-openapi-dxlink-md-ws.dxfeed.com "
    "(control assignment (dtp dxlink_assign v1.2))",
    "2026-12-03 14:43:08,021 ERROR UPGRADE_REFUSED: dxlink node 129.153.134.53 answered the websocket upgrade with HTTP "
    "502 - switching to another known node in 3.4s",
    "2026-12-03 14:43:11,480 INFO FEED.13 dxlink node 52.6.43.252 for tasty-openapi-dxlink-md-ws.dxfeed.com (spread by "
    "symbol hash over 15 node(s))",
    "2026-12-03 14:43:11,517 ERROR feed stream error on dxlink node 52.6.43.252: ConnectError: [SSL: "
    "CERTIFICATE_VERIFY_FAILED] certificate verify failed",
]) + "\n"
T0 = at3(9, 40, 3)
STALE = at3(9, 36)
tr, clk, posts, cmds, sd = mk(T0)                                    # fresh at once
tr.on_event("NFLX", bld("NFLX", T0, False))
r_done = tr.act(*tr.q.get_nowait())
moved_at = {}
tr, clk, posts_b, cmds_b, sd_b = mk(T0, bars=lambda t: (t - 20) if moved_at and t >= moved_at["t"] + 20 else STALE,
                                    reassign=lambda s, a, w: (moved_at.setdefault("t", clk.t),
                                                              {"NFLX": {"from": "129.153.134.53", "to": "23.20.208.187",
                                                                        "ok": True}})[1])
tr.on_event("NFLX", bld("NFLX", T0, False))
r_rec = tr.act(*tr.q.get_nowait())
rows_b = inbox(sd_b)
tr, clk, posts_c, cmds_c, sd_c = mk(T0, bars=lambda t: STALE, feed_log=FEED_1203)
tr.on_event("NFLX", bld("NFLX", T0, False))
r_blind = tr.act(*tr.q.get_nowait())
crit_c = [p for p in posts_c if p[0] == "critical"]
tr.on_event("NFLX", bld("NFLX", T0 + 400, False, 445.0, id="n.re"))  # a re-raise inside the cooldown
r_cool = tr.act(*tr.q.get_nowait())
tr, clk, posts_d, cmds_d, sd_d = mk(T0, bars=lambda t: STALE)
clk.hooks.append((T0 + T.BLIND_GRACE_S + 30, lambda: tr.on_event("NFLX", rec("SEE", "Sight restored", id="sd"))))
tr.on_event("NFLX", bld("NFLX", T0, False))
r_sight = tr.act(*tr.q.get_nowait())
ck("T24", r_done == "done" and r_rec == "recovered"
   and [c for c in cmds_b if c == T.ACTION_CMD["RESTART_FEED"]] == [T.ACTION_CMD["RESTART_FEED"]] * 2
   and any(r.get("action") == "REASSIGN" and "129.153.134.53 -> 23.20.208.187" in r.get("result", "") for r in rows_b)
   and posts_b[-1][0] == "recovered" and r_blind == "still_blind" and len(crit_c) == 1
   and "STILL BLIND after recovery" in crit_c[0][1] and "52.6.43.252 x2 (TLS certificate not the host's)" in crit_c[0][1]
   and "129.153.134.53 x1 (upgrade HTTP 502)" in crit_c[0][1] and "no connection" in crit_c[0][1]
   and r_cool == "limited" and r_sight == "done",
   "done %s rec %s blind %s cool %s sight %s crit %s" % (r_done, r_rec, r_blind, r_cool, r_sight, crit_c))


# T25 — 12-03 replayed
def replay_1203(with_probe):
    """-> (inbox rows, posts, moves, recovered-at {box: ET}, criticals)."""
    clk = Clock(at3(9, 33, 0))
    sd = tempfile.mkdtemp(dir=TMP)
    posts = []
    ips = {"NFLX": "10.1.0.1", "SPX": "10.1.0.2", "AMZN": "10.1.0.3", "GOOGL": "10.1.0.4"}
    box_of = {v: k for k, v in ips.items()}
    node = {"NFLX": "129.153.134.53", "SPX": "129.153.134.53", "AMZN": "23.20.208.187", "GOOGL": "23.20.208.187"}
    moved, seen_at = {}, {}

    def dead(n, t):
        return (n == "129.153.134.53" and t >= at3(9, 37, 34)) or (n == "23.20.208.187" and at3(9, 30) <= t < at3(9, 35, 15))

    def newest(box, t):
        n = node[box]
        if box in moved and not dead(n, t) and t >= moved[box] + 60:   # one dial after the move (12-03: ~60 s)
            return t - 20
        if not dead(n, t) and box not in moved:
            return t - 20
        return {"NFLX": at3(9, 36), "SPX": at3(9, 36), "AMZN": at3(9, 30), "GOOGL": at3(9, 30)}[box]

    def ssh(ip, cmd, timeout=None):
        box = box_of[ip]
        if cmd == T.FLAT_CMD:
            return 0, "OPEN 0\n", ""
        if cmd == T.BARS_CMD:
            b = newest(box, clk.t)
            if b >= clk.t - 30 and box not in seen_at:
                seen_at[box] = clk.t
            return 0, "BARS %d %.3f\n" % (int(b * 1000), clk.t), ""
        if cmd == T.FEED_CMD:
            return 0, FEED_1203, ""
        clk.t += 20                                      # ACTION_CMD's "sleep 20" before is-active
        return 0, "active\n", ""

    moves = []
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import dxlink_assign as DA

    def reassign(syms, avoid, why):
        up = [n for n in ("23.20.208.187", "54.92.131.205", "129.153.134.53") if not dead(n, clk.t)]
        boxes = [{"sym": b, "open": 0, "node": node[b], "assigned": node[b]} for b in sorted(node)]
        picks, _left = DA.plan_reassign(boxes, up, syms=syms, avoid=avoid)
        out = {}
        for s, n in picks.items():
            out[s] = {"from": node[s], "to": n, "ok": True}
            node[s], moved[s] = n, clk.t
        moves.append((sorted(picks.items()), datetime.fromtimestamp(clk.t, T.ET).strftime("%H:%M:%S"), why))
        return out
    tr = T.Triage(post_status=lambda k, t, boxes=(), cause="": posts.append((k, t, clk.t)), ip_of=lambda b: ips[b],
                  ssh=ssh, state_dir=sd, clock=clk, sleep=clk.sleep, start=False, reassign=reassign,
                  spawn=lambda fn: fn())
    rr = ar.Router(Post(), state_dir=tempfile.mkdtemp(dir=TMP), clock=clk, spool=False, triage=tr, log=lambda m: None)
    # 12-03's records (the router's spool: ids, stamps, paper, blind_for_s as the boxes sent them)
    events = [
        (at3(9, 34, 3.908), "GOOGL", bld("GOOGL", at3(9, 34, 3.908), True, id="2a47982.2")),
        (at3(9, 34, 3.959), "AMZN", bld("AMZN", at3(9, 34, 3.959), False, id="2a07983.2")),
        (at3(9, 35, 48.012), "AMZN", rec("SEE", "✅ Sight restored (was BARS_STALE) | AMZN | was blind 149s",
                                         id="2a07983.3", ts=at3(9, 35, 48), cause="BARS_STALE", blind_for_s=149.1)),
        (at3(9, 36, 3.018), "GOOGL", rec("SEE", "✅ Sight restored (was BARS_STALE) | GOOGL | was blind 164s",
                                         id="2a47982.3", ts=at3(9, 36, 3), cause="BARS_STALE", blind_for_s=164.1)),
        (at3(9, 40, 3.015), "NFLX", bld("NFLX", at3(9, 40, 3.015), False, id="2ae7982.2")),
        (at3(9, 40, 3.038), "SPX", bld("SPX", at3(9, 40, 3.038), True, id="2ad797e.2")),
    ]
    status = []
    if with_probe:
        import dxlink_probe as DP
        prev = {"nodes": {"129.153.134.53": {"state": "up", "since": at3(9, 15), "announced": "up", "announced_at": 0,
                                             "pending": "down", "pending_n": 1}}}
        _new, msgs = DP.update(prev, {"129.153.134.53": {"state": "down", "code": 502}}, at3(9, 39, 4))
        status = [(at3(9, 39, 4), {"kind": "info", "text": msgs[0], "boxes": [], "cause": "", "ts": at3(9, 39, 4)})]
    for ts, box, r in events:
        clk.hooks.append((ts, lambda b=box, x=r: rr.ingest_alert(b, x)))
    for ts, st in status:
        clk.hooks.append((ts, lambda s=st: rr.ingest_status(s)))
    t = at3(9, 33)
    while t < at3(10, 5):
        t += 5
        clk.hooks.append((t, lambda tt=t: (rr.tick(), tr.tick(tt), sight())))

    def sight():                                         # the box's latch: SEE once its bars are fresh again
        for b in list(tr.episodes):
            if newest(b, clk.t) >= clk.t - 30:
                rr.ingest_alert(b, rec("SEE", "\u2705 Sight restored | %s" % b, id="see.%s.%d" % (b, clk.t),
                                       ts=clk.t, cause="BARS_STALE"))
    while clk.t < at3(10, 5):
        if not tr.q.empty():
            tr.act(*tr.q.get_nowait())
        else:
            clk.sleep(1.0)
    for b in node:                                       # the boxes' sight, read at the end of the replay window
        if b not in seen_at and newest(b, at3(10, 5)) >= at3(10, 5) - 30:
            seen_at[b] = None
    return inbox(sd), posts, moves, seen_at, node, (status[0][1]["text"] if status else "")


rows_a, posts_a, moves_a, seen_a, node_a, _ = replay_1203(False)
rows_p, posts_p, moves_p, seen_p, node_p, probe_line = replay_1203(True)
fmt = (lambda t: datetime.fromtimestamp(t, T.ET).strftime("%H:%M:%S") if t else "?")
crit_a = [(p[1][:60], fmt(e["ts"])) for p, e in zip([p for p in posts_a if p[0] == "critical"],
                                                    [r for r in rows_a if r.get("kind") == "escalation"])]
res_a = [(r.get("box"), r.get("result", "")[:60], fmt(r["ts"])) for r in rows_a if r.get("kind") == "action"]
res_p = [(r.get("box") or r.get("node"), r.get("result", "")[:70], fmt(r["ts"])) for r in rows_p
         if r.get("kind") in ("action", "node_down")]
nflx_rec = next((r for r in rows_a if r.get("box") == "NFLX" and r.get("result", "").startswith("recovered")), None)
spx_rec = next((r for r in rows_a if r.get("box") == "SPX" and r.get("result", "").startswith("recovered")), None)
ok25a = (nflx_rec is not None and spx_rec is not None and nflx_rec["ts"] <= at3(9, 46) and spx_rec["ts"] <= at3(9, 50)
         and crit_a and "09:41:48" <= crit_a[0][1] <= "09:41:53" and "NFLX [LIVE]" in crit_a[0][0] and len(crit_a) == 1
         and node_a["NFLX"] != "129.153.134.53" and node_a["SPX"] != "129.153.134.53"
         and [r[1][:10] for r in res_a if r[0] in ("GOOGL", "AMZN")] == ["not needed"] * 2)
ok25p = ("DXLINK NODE 129.153.134.53 DOWN" in probe_line and moves_p and moves_p[0][1] == "09:39:04"
         and dict(moves_p[0][0]).keys() == {"NFLX", "SPX"} and node_p["AMZN"] == node_p["GOOGL"] == "23.20.208.187"
         and [r[1][:10] for r in res_p if r[0] in ("NFLX", "SPX")] == ["not needed"] * 2
         and not [p for p in posts_p if p[0] == "critical"])
print("        12-03 replay, no probe line: criticals %s" % crit_a)
print("          actions %s" % res_a)
print("        12-03 replay, probe line at 09:39:04: %s" % moves_p[:1])
print("          actions %s" % res_p)
ck("T25", ok25a and ok25p, "a=%s p=%s" % (ok25a, ok25p))

# T26
tr, clk, posts, cmds, sd = mk(at3(9, 39, 4))
n1 = tr.on_node_down("129.153.134.53")
n2 = tr.on_node_down("129.153.134.53", now=at3(9, 42))
n3 = tr.on_node_down("129.153.134.53", now=at3(9, 44, 5))
tr_o, *_ = mk(at3(17, 0))
n_out = tr_o.on_node_down("129.153.134.53")
tr_k, _ck, _pk, _cmk, sd_k = mk(at3(10, 0))
open(os.path.join(sd_k, T.KILL_FILE), "w").close()
n_off = tr_k.on_node_down("129.153.134.53")
import dxlink_probe as DP  # noqa: E402
_n, msgs26 = DP.update({"nodes": {"9.9.9.9": {"state": "up", "since": 0, "announced": "up", "announced_at": 0,
                                              "pending": "down", "pending_n": 1}}},
                       {"9.9.9.9": {"state": "down", "code": 502}}, at3(10, 0))
handed = []
rr26, pp26 = _router(type("S", (), {"on_event": lambda self, b, x: ("OTHER", "group", None),
                                    "on_node_down": lambda self, ip, now=None, text="": handed.append(ip)})())
rr26.ingest_status({"kind": "info", "text": msgs26[0], "boxes": [], "cause": ""})
rr26.ingest_status({"kind": "info", "text": "DXLINK NODE 9.9.9.8 UP | not-up -> up", "boxes": [], "cause": ""})
sent26 = [m for _p, _s, m in rr26.queue]
inv = []
rr27, _pp = _router(None)
rr27._investigate = lambda box, rec_, now, ref=None, why="": inv.append((box, why))
rr27._place("NFLX", bld("NFLX", at3(9, 41, 33), False, 135.0, via="direct", id="i1"), at3(9, 41, 33), feed="now")
rr27._place("NFLX", bld("NFLX", at3(9, 41, 33), False, 135.0, open_=1, via="direct", id="i2"), at3(9, 41, 33),
            feed="now")
ck("T26", n1 == "reassigning" and tr.moves and tr.moves[0][1] == ["129.153.134.53"] and n2 == "recent"
   and n3 == "reassigning" and len(tr.moves) == 2 and n_out == "outside RTH" and n_off == "off"
   and not tr_o.moves and not tr_k.moves and handed == ["9.9.9.9"] and len(sent26) == 2
   and inv == [("NFLX", "BLIND with open positions")],
   "n %s %s %s out %s off %s moves %s handed %s sent %d inv %s" % (n1, n2, n3, n_out, n_off, tr.moves, handed,
                                                                   len(sent26), inv))

# T27
tr = T.Triage(post_status=lambda *a, **k: None, ip_of=lambda b: "10.0.0.1", ssh=lambda *a, **k: (0, "", ""),
              state_dir=tempfile.mkdtemp(dir=TMP), start=False)
before = "dxlink_assign" in sys.modules and id(sys.modules["dxlink_assign"])
calls27 = []
if "dxlink_assign" in sys.modules:
    _orig = sys.modules["dxlink_assign"].reassign
    sys.modules["dxlink_assign"].reassign = lambda *a, **k: calls27.append(a) or {}
r27 = tr._reassign(["NFLX"], [], "x")
if "dxlink_assign" in sys.modules:
    sys.modules["dxlink_assign"].reassign = _orig
leak = T.feed_facts("2026-12-03 INFO FEED.13 dxlink node 1.2.3.4 for h (token SECRET-abc123 here)\n"
                    "2026-12-03 ERROR feed stream error on dxlink node 1.2.3.4: password=hunter2 CERT_MISMATCH\n")
ro = ("?mode=ro" in T.BARS_CMD and not _re.search(r"insert|update|delete|create|drop|systemctl", T.BARS_CMD, _re.I)
      and T.FEED_CMD.startswith("journalctl -u candle-feed") and "systemctl" not in T.FEED_CMD)
ck("T27", r27 == {} and not calls27 and "SECRET" not in leak and "hunter2" not in leak and "1.2.3.4" in leak and ro,
   "r27 %s calls %s leak %r ro %s" % (r27, calls27, leak, ro))

print()
if FAILS:
    print("RED — %s" % ", ".join(FAILS))
    sys.exit(1)
print("GREEN — %d checks" % len(RAN))
