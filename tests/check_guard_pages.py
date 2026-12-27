#!/usr/bin/env python3
"""
day_trader_pro/tests/check_guard_pages.py  v1.0
v1.0  2026-12-27  dtp r629 / ROUTE.4 (REC-20261129-8 control half). OTV5's order guard pages three more red texts that
      mean money or an order at the broker the box cannot account for - "FILLED after an error" (a suspect order the
      broker filled, not in the DB), "leftover working order(s) .. FILLED before the cancel" (the boot sweep found a
      leftover that filled first) and "restart could not clear its working orders" (the boot sweep is BLOCKED). They
      reached control as ordinary MSGs, grouped at P1. alert_triage v1.5 and alert_router v0.5.7 carry all three in
      CRIT_RE. No box, no Telegram, no network: fake clock, fake ssh, fake poster.
  G1  classify(): each rendered page (OTV5 e8296fd execution/order_guard.py's f-strings with sample values, the red
      circle prefix) is CRITICAL; the guard's amber "restart found N leftover working order(s) and cancelled them"
      (it says "part-filled") and green "sweep now clean" stay OTHER; the same words without "ORDER GUARD" stay OTHER
  G2  Triage.on_event(): each page -> type CRITICAL, feed now, inbox notify, class critical; no ssh, no action
  G3  the router: each page goes to the P0 queue (never a group) and the first tick sends it - with the triage and
      with no triage object at all (the router's own class: alert_triage.alert_class, beside its CRIT_RE); the amber
      sweep line still waits in its group
  G4  the three alternatives are word for word the same in both CRIT_REs, and every triage alternative is in the
      router's (parity: either side alone still pages)
  G5  source parity with the box: where an OTV5 tree is here (OTV5_TREE, ~/OTV5), execution/order_guard.py still writes
      each anchor phrase this gate renders (SKIP, with the reason, when no tree holds the file)
"""
import os
import re
import sys
import tempfile
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import alert_triage as T  # noqa: E402
import alert_router as ar  # noqa: E402

FAILS, RAN = [], []
TMP = tempfile.mkdtemp(prefix="check_guard_pages_")
RED, AMB, GRN, DASH = "\U0001F534 ", "⚠️ ", "✅ ", "—"

# OTV5 e8296fd execution/order_guard.py, rendered with sample values
PAGES = {
    "filled_after_error": RED + "ORDER GUARD " + DASH + " PARK entry: order 531937797 FILLED after an error and is NOT "
                          "in the DB. No new entry on this instrument; reconcile adopts it.",
    "leftover_filled": RED + "ORDER GUARD [QQQ] " + DASH + " leftover working order(s) 531937797, 531938160 FILLED "
                       "before the cancel: a position the DB did not record. Broker reconcile adopts it.",
    "leftover_filled_off": RED + "ORDER GUARD [SPX] " + DASH + " leftover working order(s) 77 FILLED before the cancel: "
                           "a position the DB did not record. OT_BROKER_RECONCILE is OFF " + DASH + " nothing adopts "
                           "it; entries stay blocked.",
    "restart_blocked": RED + "ORDER GUARD [QQQ] " + DASH + " restart could not clear its working orders (broker read "
                       "failed: Timeout). NO ENTRIES until it can; exits are unaffected. Check the order book.",
}
NOT_CRIT = {
    "amber_cancelled": AMB + "ORDER GUARD [QQQ] " + DASH + " restart found 2 leftover working order(s) and cancelled "
                       "them before posting anything. If one had part-filled, reconcile adopts the position.",
    "green_clean": GRN + "ORDER GUARD [QQQ] " + DASH + " working-order sweep now clean; entries resume.",
    "no_guard_prefix": "QQQ order 531937797 FILLED after an error (a log line, not the guard's page)",
    "plain": "something new",
}
NEW_ALTS = (r"ORDER GUARD\b[^\n]*\bFILLED after an error",
            r"ORDER GUARD\b[^\n]*\bleftover working order\(s\)[^\n]*\bFILLED before the cancel",
            r"ORDER GUARD\b[^\n]*\brestart could not clear its working orders")
ANCHORS = ("FILLED after an error", "leftover working order(s)", "FILLED \"", "before the cancel",
           "restart could not clear its working orders", "ORDER GUARD")


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg}")
    if not ok:
        FAILS.append(n)


def at(h, m):
    return datetime(2026, 12, 28, h, m, tzinfo=T.ET).timestamp()


class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += max(s, 0.5)


class Post:
    def __init__(self, clk):
        self.sent, self.clk = [], clk

    def __call__(self, text):
        self.sent.append((self.clk.t, text))
        return "ok", None, ""


def rec(code, text, **kw):
    r = {"id": kw.pop("id", "a.%s" % code), "code": code, "text": text, "via": "control", "ts": at(11, 0)}
    r.update(kw)
    return r


def triage(clk, sd, cmds):
    def ssh(ip, cmd, timeout=None):
        cmds.append(cmd)
        return 0, "", ""
    return T.Triage(post_status=lambda *a, **k: None, ip_of=lambda b: "10.0.0.1", ssh=ssh, state_dir=sd, clock=clk,
                    sleep=clk.sleep, open_n=None, start=False, reassign=lambda *a: {}, spawn=lambda fn: fn())


def inbox(sd):
    import json
    rows, d = [], os.path.join(sd, "inbox")
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        rows += [json.loads(x) for x in open(os.path.join(d, f))]
    return rows


def where(rr, aid):
    for prio, _s, m in rr.queue:
        if "QQQ|%s" % aid in m.ids:
            return "queue", prio
    for g in rr.groups.values():
        if any(str(x.get("id")) == aid for x in g.members.values()):
            return "group", None
    if any("QQQ|%s" % aid in e["ids"] for e in rr.bundle):
        return "bundle", None
    return None, None


def alts(p):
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


def main():
    # G1
    g1 = {k: T.classify(rec("MSG", t)) for k, t in list(PAGES.items()) + list(NOT_CRIT.items())}
    ck("G1", all(g1[k] == "CRITICAL" for k in PAGES) and all(g1[k] == "OTHER" for k in NOT_CRIT), "%r" % g1)

    # G2
    clk, cmds = Clock(at(11, 0)), []
    sd = tempfile.mkdtemp(dir=TMP)
    tr = triage(clk, sd, cmds)
    g2 = {}
    for k, t in PAGES.items():
        typ, feed, plan = tr.on_event("QQQ", rec("MSG", t, id="g2." + k))
        row = inbox(sd)[-1]
        g2[k] = (typ, feed, row.get("notify"), T.alert_class(rec("MSG", t)), plan)
    ck("G2", all(v == ("CRITICAL", "now", True, "critical", None) for v in g2.values()) and cmds == [], "%r" % g2)

    # G3
    g3, sent3, bare3 = {}, {}, {}
    for k, t in list(PAGES.items()) + [("amber", NOT_CRIT["amber_cancelled"])]:
        clk = Clock(at(11, 0))
        pp = Post(clk)
        tr = triage(clk, tempfile.mkdtemp(dir=TMP), [])
        rr = ar.Router(pp, state_dir=tempfile.mkdtemp(dir=TMP), clock=clk, spool=False, triage=tr, log=lambda m: None)
        rr.tick()
        rr.ingest_alert("QQQ", rec("MSG", t, id="g3." + k))
        g3[k] = where(rr, "g3." + k)
        rr.tick()
        sent3[k] = any(t in s for _ts, s in pp.sent)
        clk2 = Clock(at(11, 0))
        rb = ar.Router(Post(clk2), state_dir=tempfile.mkdtemp(dir=TMP), clock=clk2, spool=False, triage=None,
                       log=lambda m: None)
        rb.tick()
        rb.ingest_alert("QQQ", rec("MSG", t, id="g3b." + k))
        bare3[k] = where(rb, "g3b." + k)
    ok3 = (all(g3[k] == ("queue", ar.P_CRIT) and sent3[k] and bare3[k] == ("queue", ar.P_CRIT) for k in PAGES)
           and g3["amber"] == ("group", None) and not sent3["amber"] and bare3["amber"] == ("group", None))
    ck("G3", ok3, "routed %r sent %r bare %r" % (g3, sent3, bare3))

    # G4
    ta, ra = set(alts(T.CRIT_RE.pattern)), set(alts(ar.CRIT_RE.pattern))
    ck("G4", all(a in ta and a in ra for a in NEW_ALTS) and not (ta - ra),
       "missing triage %r router %r; triage-only %r" % ([a for a in NEW_ALTS if a not in ta],
                                                         [a for a in NEW_ALTS if a not in ra], sorted(ta - ra)))

    # G5
    src = None
    for tree in (os.environ.get("OTV5_TREE"), os.path.expanduser("~/OTV5")):
        f = os.path.join(tree or "/nonexistent", "execution", "order_guard.py")
        if os.path.exists(f):
            src = (tree, open(f, encoding="utf-8").read())
            break
    if src is None:
        ck("G5", True, "SKIP - no OTV5 tree with execution/order_guard.py here")
    else:
        miss = [a for a in ANCHORS if a not in src[1]]
        pages = len(re.findall(r"_page\(f\"\U0001F534 ORDER GUARD", src[1]))
        ck("G5", not miss and pages >= 3, "tree %s missing %r red guard pages %d" % (src[0], miss, pages))

    print()
    if FAILS:
        print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
        return 1
    print("GREEN — the order guard's filled-after-error, filled-leftover and blocked-restart pages are CRITICAL in the "
          "triage and P0 in the router (G1-G5)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:                                   # noqa: BLE001
        print(f"\nRED — the gate could not run: {type(exc).__name__}: {exc}")
        sys.exit(1)
