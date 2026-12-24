#!/usr/bin/env python3
"""
day_trader_pro/tests/check_blind_close.py  v1.0
v1.0  2026-12-24  dtp r620 / BLIND.3 (REC-20261223-9). 12-23 dtp-router-watch failed 94 times (12:58-16:04 ET) on 11 BOT
      IS BLIND alerts the router took and never closed: the 09:37 episode had announced all nine boxes and never heard a
      "Sight restored" (they were restarted), so each box's new BLIND at 12:51 joined it silently, never carried, never
      closed. alert_router v0.5.6 closes every alert an episode takes and ends a box's blind on its UP; control_watch
      v1.1 stops counting a BLD / SEE the box has since overtaken with a SEE or an UP.
Every check drives the REAL alert_router.Router with its spool on (a scratch state dir, a fake clock, a fake Telegram
post) and reads the REAL control_watch.undelivered() over the spool it wrote: nothing reaches Telegram or the live
router's state.
  BC1  the 12-23 shape: three boxes BLIND (announced, delivered), each restarted (DN + UP), then each BLIND again ->
       the second BLIND is announced and delivered as a new message, and undelivered() is empty 10 min later
  BC2  a repeat BLIND of a box already announced blind and not recovered: no new message, its id closed
       ("blind_repeat"), nothing owed
  BC3  a box that joins an announced episode and sees again before its own BLIND is announced: its BLIND is never
       sent and is closed ("recovered_before_announce"), nothing owed
  BC4  a box that recovered (recovery line sent) and goes blind again in the same episode is announced again
  BC5  a SEE overtaken by a new BLIND of the same box before the recovery line goes out: the SEE is closed
       ("sight_superseded"), the BLIND is a repeat, nothing owed
  BC6  a single-box episode the box paged itself (BLD via direct) then a SEE via control: the SEE is closed
       ("sight_unannounced") and its BLIND too ("box_paged_itself"), nothing owed, nothing sent
  BC7  control_watch.undelivered() on a pre-v0.5.6 spool (11 BLDs, no done): counted while the boxes are blind; once
       each box sends an UP (or a SEE) later, none counted; a BLD with no later SEE / UP still counted; a non-blind
       alert (ENT) left undelivered is still counted after an UP
  BC8  a restart sends nothing of its own besides the router's usual STARTED digest (no "see again" line) and writes one
       blind_closed decision row (why bot_restarted) per blind box
BORN RED on fdaf2e5 (r618): alert_router v0.5.5 leaves BC1/BC2/BC3/BC5/BC6 owed, BC4 never re-announced; control_watch
v1.0 counts BC7's overtaken BLDs.
Run:  python3 tests/check_blind_close.py
"""
import json
import os
import sys
import tempfile
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ["DTP_NOTIFY_CAPTURE"] = "1"

FAILS = []
TMP = tempfile.mkdtemp(prefix="check_blind_close_")
T0 = 1798048263.0          # 2026-12-23 12:51:03 ET


def ck(cid, ok, why=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {cid}" + ("" if ok else f"  {why}"))
    if not ok:
        FAILS.append(cid)


class Clock:
    t = T0

    def __call__(self):
        return self.t


CLK = Clock()


class Post:
    def __init__(self):
        self.sent = []

    def __call__(self, text):
        self.sent.append((CLK.t, text))
        return "ok", None, "200"


N = [0]


def rec(box, code, via="control", **kw):
    N[0] += 1
    r = {"id": "b%s.%d" % (box.lower(), N[0]), "code": code, "ref": "", "sym": box, "via": via,
         "crit": via == "direct", "ts": CLK.t, "text": kw.pop("text", "%s %s" % (box, code))}
    r.update(kw)
    return r


def bld(box, via="control", secs=45):
    return rec(box, "BLD", via=via, cause="BARS_STALE on 1m", open=0, paper=True, blind_for_s=float(secs),
               text="\U0001F534 [PAPER] BOT IS BLIND | %s | BARS_STALE on 1m | blind %ds" % (box, secs))


def see(box, via="control"):
    return rec(box, "SEE", via=via, cause="BARS_STALE on 1m", blind_for_s=200.0,
               text="✅ Sight restored (was BARS_STALE) | %s | was blind 200s" % box)


def up(box):
    return rec(box, "UP", text="\U0001F680 OptionsBot [PAPER] STARTED | %s | service restart" % box,
               brief="service restart")


def dn(box):
    return rec(box, "DN", text="\U0001F534 OptionsBot STOPPED | %s | systemctl stop/restart" % box)


def world(name):
    import alert_router as ar
    sd = os.path.join(TMP, name)
    os.makedirs(sd)
    CLK.t = T0
    p = Post()
    r = ar.Router(p, state_dir=sd, clock=CLK, log=lambda m: None, spool=True)
    return r, p, sd


def run(r, secs, step=0.5):
    end = CLK.t + secs
    while CLK.t < end:
        CLK.t = round(CLK.t + step, 3)
        r.tick()


def owed(sd, extra_s=0.0):
    import control_watch as cw
    day = datetime.fromtimestamp(CLK.t, cw.ettime.ET).date().isoformat()
    return cw.undelivered(sd, day, CLK.t + extra_s + cw.UNDELIVERED_S + 1)


def closed(sd):
    out = {}
    for f in os.listdir(sd):
        if f.startswith("spool-"):
            for ln in open(os.path.join(sd, f), encoding="utf-8"):
                r = json.loads(ln)
                if r.get("t") == "done" and r.get("closed"):
                    for i in r.get("ids") or []:
                        out[i] = r["closed"]
    return out


def main():
    import alert_router as ar
    import control_watch as cw
    print("check_blind_close — a blind episode closes every alert it took (REC-20261223-9)")
    boxes = ["CVX", "GOOGL", "QQQ"]

    # BC1 — the 12-23 shape
    r, p, sd = world("bc1")
    for b in boxes:
        r.ingest_alert(b, bld(b))
    run(r, 60)
    first = len([t for _t, t in p.sent if "BLIND" in t])
    for b in boxes:
        r.ingest_alert(b, dn(b))
        run(r, 2)
        r.ingest_alert(b, up(b))
    run(r, 240)
    for b in boxes:
        r.ingest_alert(b, bld(b))
    run(r, 120)
    second = [t for _t, t in p.sent if "BLIND" in t][first:]
    left = owed(sd)
    ck("BC1", first == 1 and len(second) == 1 and all(b in second[0] for b in boxes) and left == [],
       "first %d second %r owed %r" % (first, second, left))

    # BC2 — a repeat of an announced blind
    r, p, sd = world("bc2")
    r.ingest_alert("CVX", bld("CVX"))
    run(r, 60)
    n_before = len(p.sent)
    rep = bld("CVX", secs=120)
    r.ingest_alert("CVX", rep)
    run(r, 120)
    ck("BC2", len(p.sent) == n_before and closed(sd).get("CVX|" + rep["id"]) == "blind_repeat" and owed(sd) == [],
       "sent %d->%d closed %r owed %r" % (n_before, len(p.sent), closed(sd), owed(sd)))

    # BC3 — sees again before its announce (a box joining an announced episode waits UPDATE_HOLD_S)
    r, p, sd = world("bc3")
    r.ingest_alert("CVX", bld("CVX"))
    run(r, 60)
    b3 = bld("UNH")
    r.ingest_alert("UNH", b3)
    run(r, 5)
    r.ingest_alert("UNH", see("UNH"))
    run(r, 120)
    blind3 = [t for _t, t in p.sent if "UNH" in t and "BLIND" in t and "STILL" not in t]
    ck("BC3", blind3 == [] and closed(sd).get("UNH|" + b3["id"]) == "recovered_before_announce" and owed(sd) == [],
       "UNH blind sent %r closed %r owed %r" % (blind3, closed(sd), owed(sd)))

    # BC4 — blind again after its recovery: announced again
    r, p, sd = world("bc4")
    for b in ("CVX", "GOOGL"):
        r.ingest_alert(b, bld(b))
    run(r, 60)
    r.ingest_alert("CVX", see("CVX"))
    run(r, 60)
    n4 = len(p.sent)
    r.ingest_alert("CVX", bld("CVX"))
    run(r, 120)
    new4 = [t for _t, t in p.sent[n4:]]
    ck("BC4", any("CVX" in t and "BLIND" in t for t in new4) and owed(sd) == [],
       "after recovery %r owed %r" % (new4, owed(sd)))

    # BC5 — a SEE overtaken by a new BLIND before its recovery line
    r, p, sd = world("bc5")
    for b in ("CVX", "GOOGL"):
        r.ingest_alert(b, bld(b))
    run(r, 60)
    s5 = see("CVX")
    r.ingest_alert("CVX", s5)
    run(r, 3)
    b5 = bld("CVX")
    r.ingest_alert("CVX", b5)
    run(r, 120)
    c5 = closed(sd)
    ck("BC5", c5.get("CVX|" + s5["id"]) == "sight_superseded" and c5.get("CVX|" + b5["id"]) == "blind_repeat"
       and owed(sd) == [], "closed %r owed %r" % (c5, owed(sd)))

    # BC6 — the box paged its blind itself; its SEE via control is closed, not owed
    r, p, sd = world("bc6")
    b6 = bld("SOFI", via="direct")
    r.ingest_alert("SOFI", b6)
    run(r, 60)
    s6 = see("SOFI")
    r.ingest_alert("SOFI", s6)
    run(r, 120)
    ck("BC6", p.sent == [] and closed(sd).get("SOFI|" + s6["id"]) == "sight_unannounced" and owed(sd) == []
       and closed(sd).get("SOFI|" + b6["id"]) == "box_paged_itself",
       "sent %r closed %r owed %r" % (p.sent, closed(sd), owed(sd)))

    # BC7 — the watch on a pre-v0.5.6 spool
    sd7 = os.path.join(TMP, "bc7")
    os.makedirs(sd7)
    day = "2026-12-23"
    rows, eleven = [], ["CVX", "QQQ", "GOOGL", "AMZN", "NFLX", "TSLA", "SOFI", "UNH", "SPX", "QQQ", "SPX"]
    for i, b in enumerate(eleven):
        rows.append({"t": "in", "box": b, "rec": {"id": "x%d" % i, "code": "BLD", "via": "control"}, "at": T0 + i})
    rows.append({"t": "in", "box": "UNH", "rec": {"id": "ent1", "code": "ENT", "via": "control"}, "at": T0 + 20})

    def write(rs):
        with open(os.path.join(sd7, "spool-%s.jsonl" % day), "w", encoding="utf-8") as fh:
            for x in rs:
                fh.write(json.dumps(x) + "\n")
    write(rows)
    late = T0 + 3600
    before = cw.undelivered(sd7, day, late)
    after_rows = rows + [{"t": "in", "box": b, "rec": {"id": "u%s" % b, "code": "UP", "via": "control"},
                          "at": T0 + 170} for b in sorted(set(eleven)) if b not in ("TSLA", "AMZN")]
    after_rows.append({"t": "in", "box": "AMZN", "rec": {"id": "sAMZN", "code": "SEE", "via": "control"},
                       "at": T0 + 160})
    after_rows += [{"t": "done", "ids": ["%s|u%s" % (b, b) for b in sorted(set(eleven))] + ["AMZN|sAMZN"]}]
    write(after_rows)
    after = cw.undelivered(sd7, day, late)
    ck("BC7", len(before) == 12 and sorted((b, c) for b, c, _a in after) == [("TSLA", "BLD"), ("UNH", "ENT")],
       "before %d after %r" % (len(before), after))

    # BC8 — the restart is silent besides the STARTED digest; one decision row per blind box
    r, p, sd = world("bc8")
    for b in boxes:
        r.ingest_alert(b, bld(b))
    run(r, 60)
    n8 = len(p.sent)
    for b in boxes:
        r.ingest_alert(b, up(b))
    run(r, 300)
    new8 = [t for _t, t in p.sent[n8:]]
    rows8 = [d for d in r.decisions if d.get("decision") == "blind_closed" and d.get("why") == "bot_restarted"]
    ck("BC8", len(new8) == 1 and "STARTED" in new8[0] and not any("see again" in t for t in new8)
       and sorted(d["box"] for d in rows8) == sorted(boxes) and not r.episodes,
       "new %r rows %r episodes %r" % (new8, rows8, list(r.episodes)))

    if FAILS:
        print("\nRED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
        return 1
    print("\nGREEN — every alert a blind episode takes is carried or closed, a restarted box is no longer blind, and "
          "router-watch does not fail on an episode its box has left (BC1-BC8)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:                                   # noqa: BLE001
        print(f"\nRED — the gate could not run: {type(exc).__name__}: {exc}")
        sys.exit(1)
