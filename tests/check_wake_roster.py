#!/usr/bin/env python3
"""
day_trader_pro/tests/check_wake_roster.py  v1.1
v1.1  2026-12-09  dtp r607 / WAKE.2 (REC-20261207-6) — the parity read re-asks a box still booting. 12-07 the wake read
      "8 of 9 confirmed" + "no HEAD from: AMZN" although AMZN ran 119a0a7: the read went out the moment EC2 said
      "running", one try, before the box answered ssh (AMZN also 11-30, 12-01; NFLX 12-04).
  W7c a box that refuses the first N asks and then answers is CONFIRMED ("9 of 9", no gap); a box that never answers
      is re-asked until PARITY_RETRY_S after the first pass (the last sleep trimmed to the window) and then named "no HEAD from: NFLX (after 90 s of retries)"; the retries sleep
      at most PARITY_RETRY_EVERY_S, never past the window; a box with no IP on the first pass is found on a fleet re-read;
      a box that did not reach running is never asked. Fake clock: no real sleep.
      Born red on c2a846c (r606) at W7c-1 W7c-2 W7c-3 W7c-4 (one try, no retry); W7 / W7b now run on the fake clock
      too, so the gate never sleeps the 90 s window for real.
v1.0  2026-12-05  dtp r599 / WAKE.1 — THE TAG IS THE ROSTER: EVERY TAGGED INSTANCE WAKES AND TRADES.
      The operator, 2026-12-04 10:02 ET: "No floor. No discretionary. Every tagged instance wakes & trades."
      (REC-20261204-5; his "Yes" ~10:30 ET.) Until r599 a discovery that raised or returned nothing woke the
      config.ALWAYS_ON floor (SPX + QQQ), a SUBSET of the roster; the wake page split "floor + discovered"; and the
      parity line counted only the boxes that answered (12-04: NFLX returned no HEAD and the line read 8/8).
  W1  discovery answers -> the wake set IS the tagged set; the roster is saved (data/last_tagged_fleet.json shape);
      no page.
  W2  discovery RAISES -> the LAST KNOWN tagged set wakes (every box, none dropped) and ONE CRITICAL page names it.
  W3  discovery returns NOTHING -> the same.
  W4  no last known roster -> config.UNIVERSE wakes and the CRITICAL page says so.
  W5  a tagged box outside config.UNIVERSE wakes (resolved and started) and is named, warning only; W5b a later blind
      morning wakes it from the saved roster; W5c a hand pin alone is not the roster (tag empty -> last known + page).
  W6  the wake page reads ONE roster: "morning wake: 9 of 9 tagged boxes"; no floor / discovered split.
  W7  parity counts every woken box: a box with no HEAD is a GAP ("parity: 8 of 9 confirmed on <sha>",
      "no HEAD from: NFLX"); a box that did not reach running is a gap too.
  W8  nothing imports or reads the removed names (selector, config.ALWAYS_ON, config.MAX_DISCRETIONARY, the selection
      model setting, _load_selection, _push_brief_flags): every .py of dtp (AST), and import lines in OTV5.
  W9  wake_and_bake._discover(None) and fleet_members() follow the same rule (last known roster on failure).
  W10 the roster file is written atomically (no tmp left) and an empty / corrupt file reads as absent.
  W11 the EC2 name lookup failing on a blind morning -> the saved instance IDs are started.
  W12 a gate or a MOCK run never reads or writes the live roster file (last_fleet_path is None without
      DTP_LAST_FLEET_PATH).
  W14 the roster file (and its tmp) is gitignored, so control's dtp checkout stays clean for the lander.
  W13 the CRITICAL page goes through the existing path: tools/morning_check.deliver("critical", text) (the alert
      router when alive, else Telegram direct); if that path raises, notify.send still carries it.
BORN RED on the r598 chain tree (fda613b): all 17 (W1-W14, W5b, W5c, W7b) - the floor woke SPX + QQQ on a blind discovery,
no page, no saved roster, "2 floor + 7 discovered", the 8/8 parity line, selector.py and config.ALWAYS_ON present. No AWS, no ssh, no Telegram: every boundary is a fake; the roster file lives in a temp dir.
"""
import ast
import contextlib
import io
import json
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["DTP_NOTIFY_CAPTURE"] = "1"
os.environ["OT_FLEET_POWER_LOG"] = os.path.join(tempfile.mkdtemp(prefix="wake_roster_power_"), "fleet_power.log")
os.environ.pop("DTP_LAST_FLEET_PATH", None)

FAILS = []


def ck(tag, ok, msg=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {tag}  {msg if not ok else ''}".rstrip())
    if not ok:
        FAILS.append(tag)


NINE = ["SPX", "QQQ", "GOOGL", "AMZN", "TSLA", "NFLX", "UNH", "CVX", "SOFI"]


def _rec(s):
    return {"instance_id": "i-" + s.lower(), "state": "stopped", "private_ip": "10.0.0.9"}


class Harness:
    """Fakes every boundary orchestrator.run and instance_registry touch."""

    def __init__(self, tmp):
        import config
        import control_state
        import ec2ops
        import instance_registry as ir
        import market_calendar
        import notify
        import orchestrator as orch
        self.m = dict(config=config, cs=control_state, ec2=ec2ops, ir=ir, mc=market_calendar, notify=notify,
                      orch=orch)
        self.path = os.path.join(tmp, "data", "last_tagged_fleet.json")
        self.saved = None

    def __enter__(self):
        m = self.m
        self.saved = dict(
            tag=m["ec2"].describe_by_tag, names=m["ec2"].describe_by_names, start=m["ec2"].start,
            wait=m["ec2"].wait_state, enabled=m["cs"].is_enabled, half=m["mc"].is_half_day,
            send=m["notify"].send, parity=m["orch"]._fleet_parity, page=getattr(m["orch"], "PAGE_FN", None),
            mock=m["config"].MOCK_AWS, uni=list(m["config"].UNIVERSE), load_map=m["ir"].load_map)
        m["config"].MOCK_AWS = False
        m["config"].UNIVERSE = list(NINE)
        os.environ["DTP_LAST_FLEET_PATH"] = self.path
        self.sent, self.pages, self.started = [], [], []
        self.tagged = {s: _rec(s) for s in NINE}
        self.tag_mode = "ok"
        self.names_mode = "ok"

        def _tag(key=None, value=None):
            if self.tag_mode == "raise":
                raise RuntimeError("EC2 DescribeInstances: RequestLimitExceeded")
            if self.tag_mode == "empty":
                return {}
            return {s: dict(r) for s, r in self.tagged.items()}

        def _names(names):
            if self.names_mode == "raise":
                raise RuntimeError("EC2 unavailable")
            return {n: _rec(n) for n in names}

        m["ec2"].describe_by_tag = _tag
        m["ec2"].describe_by_names = _names
        m["ec2"].start = lambda ids: self.started.extend(ids)
        m["ec2"].wait_state = lambda ids, st: {i: True for i in ids}
        m["cs"].is_enabled = lambda: True
        m["mc"].is_half_day = lambda *a, **k: False
        m["notify"].send = lambda text, silent=False: self.sent.append(text)
        m["orch"]._fleet_parity = lambda resolved, reached: "  parity: (faked in this gate)"
        m["orch"].PAGE_FN = lambda kind, text: self.pages.append((kind, text))
        m["ir"].load_map = lambda: {"instances": {}, "updated_at": None}
        return self

    def __exit__(self, *exc):
        m, s = self.m, self.saved
        m["ec2"].describe_by_tag, m["ec2"].describe_by_names = s["tag"], s["names"]
        m["ec2"].start, m["ec2"].wait_state = s["start"], s["wait"]
        m["cs"].is_enabled, m["mc"].is_half_day = s["enabled"], s["half"]
        m["notify"].send, m["orch"]._fleet_parity, m["orch"].PAGE_FN = s["send"], s["parity"], s["page"]
        m["config"].MOCK_AWS, m["config"].UNIVERSE, m["ir"].load_map = s["mock"], s["uni"], s["load_map"]
        os.environ.pop("DTP_LAST_FLEET_PATH", None)
        return False

    def run(self, dry_run=False):
        self.sent, self.pages, self.started = [], [], []
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = self.m["orch"].run(dry_run=dry_run, gate=False)
        except Exception as exc:                                  # noqa: BLE001 - a red, not a crash
            rc = f"raised {type(exc).__name__}: {exc}"
        self.out = buf.getvalue()
        return rc

    def woken(self):
        return sorted(i[2:].upper() for i in self.started)

    def ack(self):
        return next((t for t in self.sent if "morning wake" in t), "")


def main():
    tmp = tempfile.mkdtemp(prefix="wake_roster_")
    with Harness(tmp) as h:
        # ── W1 ───────────────────────────────────────────────────────────────
        rc = h.run()
        saved = json.load(open(h.path)) if os.path.exists(h.path) else {}
        ck("W1 discovery ok -> the tagged set wakes, the roster is saved, no page",
           rc == 0 and h.woken() == sorted(NINE) and sorted(saved.get("boxes") or {}) == sorted(NINE)
           and (saved.get("boxes") or {}).get("NFLX", {}).get("instance_id") == "i-nflx" and not h.pages,
           f"rc={rc} woken={h.woken()} saved={sorted(saved.get('boxes') or {})} pages={h.pages}")

        # ── W6 (on W1's run) ─────────────────────────────────────────────────
        a = h.ack()
        ck("W6 the wake page reads one roster: 'morning wake: 9 of 9 tagged boxes', no floor / discovered split",
           "morning wake: 9 of 9 tagged boxes" in a and "floor" not in a.lower()
           and "discovered" not in a.lower() and all(f" {s} " in a for s in NINE),
           a[:300])

        # ── W2 ───────────────────────────────────────────────────────────────
        h.tag_mode = "raise"
        rc = h.run()
        crit = [t for k, t in h.pages if k == "critical"]
        ck("W2 discovery raises -> the LAST KNOWN tagged set wakes + one CRITICAL page naming it",
           rc == 0 and h.woken() == sorted(NINE) and len(h.pages) == 1 and len(crit) == 1
           and "LAST KNOWN" in crit[0] and "RequestLimitExceeded" in crit[0] and all(s in crit[0] for s in NINE)
           and "LAST KNOWN" in h.ack(),
           f"rc={rc} woken={h.woken()} pages={h.pages} ack={h.ack()[:120]!r}")

        # ── W3 ───────────────────────────────────────────────────────────────
        h.tag_mode = "empty"
        rc = h.run()
        crit = [t for k, t in h.pages if k == "critical"]
        ck("W3 discovery empty -> the LAST KNOWN tagged set wakes + one CRITICAL page",
           rc == 0 and h.woken() == sorted(NINE) and len(crit) == 1 and "returned no tagged boxes" in crit[0]
           and "LAST KNOWN" in crit[0],
           f"rc={rc} woken={h.woken()} pages={h.pages}")

        # ── W4 ───────────────────────────────────────────────────────────────
        if os.path.exists(h.path):
            os.remove(h.path)
        h.m["config"].UNIVERSE = ["SPX", "QQQ", "CVX"]
        rc = h.run()
        crit = [t for k, t in h.pages if k == "critical"]
        ck("W4 no last known roster -> config.UNIVERSE wakes + a CRITICAL page saying so",
           rc == 0 and h.woken() == ["CVX", "QQQ", "SPX"] and len(crit) == 1
           and "no last known roster" in crit[0] and "config.UNIVERSE" in crit[0] and not os.path.exists(h.path),
           f"rc={rc} woken={h.woken()} pages={h.pages}")
        h.m["config"].UNIVERSE = list(NINE)

        # ── W5 ───────────────────────────────────────────────────────────────
        h.tag_mode = "ok"
        h.tagged["NEWBX"] = _rec("NEWBX")
        rc = h.run()
        a = h.ack()
        ck("W5 a tagged box outside UNIVERSE wakes (started) and is named, warning only",
           rc == 0 and "NEWBX" in h.woken() and len(h.woken()) == 10 and not h.pages
           and "NOT in the reporting UNIVERSE: NEWBX" in h.out and "NEWBX [not in UNIVERSE]" in a
           and "morning wake: 10 of 10 tagged boxes" in a,
           f"rc={rc} woken={h.woken()} out_has_warn={'NEWBX' in h.out} ack={a[:160]!r}")
        # and the saved roster follows the tags, so a later blind morning wakes NEWBX too
        h.tag_mode = "raise"
        h.run()
        ck("W5b ...and a later blind morning wakes it from the last known roster",
           "NEWBX" in h.woken() and len(h.woken()) == 10, f"woken={h.woken()}")
        del h.tagged["NEWBX"]

        # ── W5c — a hand pin alone is not the roster: tag empty + one pin -> the last known roster + page ──
        h.tag_mode = "empty"
        h.m["ir"].load_map = lambda: {"instances": {"SPX": {"instance_id": "i-pinned", "state": "x", "pinned": True}},
                                      "updated_at": None}
        h.run()
        ck("W5c a pin alone is not the roster: tag empty + one pin -> the whole last known roster wakes + a page",
           len(h.woken()) == 10 and "PINNED" in h.woken() and "SPX" not in h.woken() and len(h.pages) == 1,
           f"woken={h.woken()} pages={len(h.pages)}")
        h.m["ir"].load_map = lambda: {"instances": {}, "updated_at": None}

        # ── W11 ──────────────────────────────────────────────────────────────
        h.tag_mode, h.names_mode = "raise", "raise"
        rc = h.run()
        ck("W11 the name lookup failing too -> the saved instance IDs are started (every box)",
           h.woken() == sorted(NINE + ["NEWBX"]) and len(h.pages) == 1,
           f"rc={rc} woken={h.woken()} pages={len(h.pages)}")
        h.names_mode = "ok"

        # ── W9 ───────────────────────────────────────────────────────────────
        import instance_registry as ir
        import wake_and_bake
        h.tag_mode = "ok"
        ir.discover_fleet()                                  # roster now the nine
        h.tag_mode = "raise"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            wb = sorted(wake_and_bake._discover(None))
            fm = ir.fleet_members()
        ck("W9 wake_and_bake._discover(None) and fleet_members() follow the roster rule on a blind discovery",
           wb == sorted(NINE) and fm == sorted(NINE) and "LAST KNOWN" in buf.getvalue(),
           f"wake_and_bake={wb} fleet_members={fm}")

        # ── W10 ──────────────────────────────────────────────────────────────
        os.makedirs(os.path.dirname(h.path), exist_ok=True)
        leftovers = [f for f in os.listdir(os.path.dirname(h.path)) if f.endswith(".tmp")]
        with open(h.path, "w") as fh:
            fh.write("{not json")
        _load = getattr(ir, "load_last_fleet", lambda: "ABSENT")
        corrupt = _load()
        with open(h.path, "w") as fh:
            json.dump({"saved_at": "x", "boxes": {}}, fh)
        empty = _load()
        ck("W10 atomic write (no tmp left); a corrupt or empty roster file reads as absent",
           not leftovers and corrupt is None and empty is None, f"tmp={leftovers} corrupt={corrupt} empty={empty}")
        if os.path.exists(h.path):
            os.remove(h.path)

    # ── W12 ──────────────────────────────────────────────────────────────────
    import config
    import instance_registry as ir
    _lfp = getattr(ir, "last_fleet_path", lambda: "ABSENT")
    in_test = _lfp()
    real_mock = config.MOCK_AWS
    config.MOCK_AWS = True
    try:
        os.environ["DTP_NOTIFY_CAPTURE"] = "0"
        mock_path = _lfp()
    finally:
        config.MOCK_AWS = real_mock
        os.environ["DTP_NOTIFY_CAPTURE"] = "1"
    ck("W12 a gate and a MOCK run never touch the live roster file", in_test is None and mock_path is None,
       f"in_test={in_test} mock={mock_path}")

    # ── W13 ──────────────────────────────────────────────────────────────────
    w13()

    # ── W14 ──────────────────────────────────────────────────────────────────
    import subprocess
    rel = os.path.relpath(os.path.join(config.DATA_DIR, getattr(ir, "LAST_FLEET_NAME", "last_tagged_fleet.json")), ROOT)
    ign = [subprocess.run(["git", "-C", ROOT, "check-ignore", "-q", p], capture_output=True).returncode
           for p in (rel, rel + ".4242.tmp")]
    ck("W14 the roster file and its tmp are gitignored (control's checkout stays clean)", ign == [0, 0],
       f"{rel}: check-ignore rc={ign}")

    # ── W7 ───────────────────────────────────────────────────────────────────
    w7()

    # ── W8 ───────────────────────────────────────────────────────────────────
    w8()

    print()
    if FAILS:
        print(f"RED — {len(FAILS)} failed: {' '.join(FAILS)}")
        return 1
    print("GREEN — every tagged box wakes; a blind discovery wakes the last known roster and pages; parity counts gaps")
    return 0


def w13():
    import types
    import config
    import notify
    import orchestrator as orch
    calls, sent = [], []
    fake = types.ModuleType("morning_check")
    fake.deliver = lambda kind, text, **k: calls.append((kind, text)) or "router"
    saved = (sys.modules.get("morning_check"), getattr(orch, "PAGE_FN", None), config.MOCK_AWS, notify.send)
    try:
        sys.modules["morning_check"] = fake
        orch.PAGE_FN, config.MOCK_AWS = None, False
        notify.send = lambda text, silent=False: sent.append(text)
        if not hasattr(orch, "_page_critical"):
            raise AttributeError("orchestrator._page_critical absent")
        how = orch._page_critical("CRITICAL morning wake: test")
        def _boom(kind, text, **k):
            raise OSError("outbox unwritable")
        fake.deliver = _boom
        how2 = orch._page_critical("CRITICAL morning wake: test 2")
    except AttributeError as exc:
        how = how2 = str(exc)
    finally:
        if saved[0] is None:
            sys.modules.pop("morning_check", None)
        else:
            sys.modules["morning_check"] = saved[0]
        orch.PAGE_FN, config.MOCK_AWS, notify.send = saved[1], saved[2], saved[3]
    ck("W13 the page goes via morning_check.deliver('critical', ...); a failing path falls back to notify.send",
       how == "router" and calls == [("critical", "CRITICAL morning wake: test")] and how2 == "direct"
       and any("test 2" in s for s in sent), f"how={how} calls={calls} how2={how2} sent={sent}")


def w7():
    import config
    import fleet
    import ssh_util
    import orchestrator as orch
    resolved = {s: "i-" + s.lower() for s in NINE}
    reached = {i: True for i in resolved.values()}
    ips = {s: f"10.0.1.{n}" for n, s in enumerate(NINE)}
    saved = (fleet.get_fleet, ssh_util.ssh_run, config.MOCK_AWS, orch.CONTROL_REPO,
             getattr(orch, "_sleep", None), getattr(orch, "_now", None))
    clock = [0.0]
    orch._sleep = lambda secs: clock.__setitem__(0, clock[0] + secs)
    orch._now = lambda: clock[0]

    def _ssh(ip, cmd, timeout=None, **k):
        if ip == ips["NFLX"]:
            return 255, "", "timeout"
        return 0, "abcdef1" + "0" * 33 + "\n", ""
    try:
        fleet.get_fleet = lambda only=None: [(s, ips[s], "running") for s in NINE]
        ssh_util.ssh_run = _ssh
        config.MOCK_AWS = False
        orch.CONTROL_REPO = os.path.join(tempfile.mkdtemp(prefix="noctl_"), "absent")   # consensus basis, no git
        line = orch._fleet_parity(resolved, reached)
        reached2 = dict(reached, **{"i-sofi": False})
        line2 = orch._fleet_parity(resolved, reached2)
    finally:
        fleet.get_fleet, ssh_util.ssh_run, config.MOCK_AWS, orch.CONTROL_REPO = saved[:4]
        orch._sleep, orch._now = saved[4], saved[5]
    ck("W7 parity: a box with no HEAD is a GAP - 'parity: 8 of 9 confirmed on abcdef1', 'no HEAD from: NFLX'",
       "parity: 8 of 9 confirmed on abcdef1" in line and "no HEAD from: NFLX" in line and "8/8" not in line,
       repr(line))
    ck("W7b a box that did not reach running is a gap too ('7 of 9', 'not running: SOFI')",
       "parity: 7 of 9 confirmed on abcdef1" in line2 and "not running: SOFI" in line2
       and "no HEAD from: NFLX" in line2, repr(line2))
    w7c()


def w7c():
    """r607 / WAKE.2: a box still booting is re-asked; one that never answers is a gap after the window."""
    import config
    import fleet
    import ssh_util
    import orchestrator as orch
    resolved = {s: "i-" + s.lower() for s in NINE}
    reached = {i: True for i in resolved.values()}
    ips = {s: f"10.0.2.{n}" for n, s in enumerate(NINE)}
    saved = (fleet.get_fleet, ssh_util.ssh_run, config.MOCK_AWS, orch.CONTROL_REPO,
             getattr(orch, "_sleep", None), getattr(orch, "_now", None))
    clock, sleeps, asks = [0.0], [], {}
    sha = "119a0a7" + "0" * 33 + "\n"

    def _sleep(secs):
        sleeps.append(secs)
        clock[0] += secs

    def _ssh_booting(ip, cmd, timeout=None, **k):
        sym = next(s for s, v in ips.items() if v == ip)
        asks[sym] = asks.get(sym, 0) + 1
        clock[0] += 0.5
        if sym == "AMZN" and asks[sym] <= 3:              # 12-07: AMZN refuses until it has booted
            return 255, "", "ssh: connect to host port 22: Connection refused"
        if sym == "NFLX" and kind[0] == "never":
            return 255, "", "ssh: connect to host port 22: Connection refused"
        return 0, sha, ""
    kind = ["boot"]
    fleets = []

    def _fleet(only=None):
        fleets.append(1)
        if kind[0] == "noip" and len(fleets) == 1:       # first read: TSLA has no IP yet
            return [(s, ("" if s == "TSLA" else ips[s]), "running") for s in NINE]
        return [(s, ips[s], "running") for s in NINE]
    out = {}
    try:
        orch._sleep, orch._now = _sleep, (lambda: clock[0])
        fleet.get_fleet, ssh_util.ssh_run, config.MOCK_AWS = _fleet, _ssh_booting, False
        orch.CONTROL_REPO = os.path.join(tempfile.mkdtemp(prefix="noctl_"), "absent")
        if not hasattr(orch, "PARITY_RETRY_S"):
            raise AttributeError("orchestrator.PARITY_RETRY_S absent (one try, no retry)")
        for k in ("boot", "never", "noip", "down"):
            kind[0], clock[0] = k, 0.0
            asks.clear(); sleeps.clear(); fleets.clear()
            r = dict(reached, **{"i-sofi": False}) if k == "down" else reached
            line = orch._fleet_parity(resolved, r)
            out[k] = (line, dict(asks), list(sleeps), clock[0], len(fleets))
    except AttributeError as exc:
        out = {k: (str(exc), {}, [], 0.0, 0) for k in ("boot", "never", "noip", "down")}
    finally:
        fleet.get_fleet, ssh_util.ssh_run, config.MOCK_AWS, orch.CONTROL_REPO = saved[:4]
        orch._sleep, orch._now = saved[4], saved[5]
    win = getattr(orch, "PARITY_RETRY_S", 90)
    every = getattr(orch, "PARITY_RETRY_EVERY_S", 5)
    line, asks_b, sl, _, _ = out["boot"]
    ck("W7c-1 AMZN refuses 3 asks then answers -> 'parity: 9 of 9 confirmed on 119a0a7', no gap",
       "parity: 9 of 9 confirmed on 119a0a7" in line and "no HEAD" not in line and asks_b.get("AMZN") == 4
       and all(asks_b.get(s) == 1 for s in NINE if s != "AMZN") and sl and all(0 < x <= every for x in sl),
       repr((line, asks_b, sl)))
    line, asks_n, sl, t, _ = out["never"]
    ck(f"W7c-2 NFLX never answers -> re-asked until the {win} s window closes, then "
       f"'8 of 9' + 'no HEAD from: NFLX (after {win} s of retries)'",
       "parity: 8 of 9 confirmed on 119a0a7" in line
       and f"no HEAD from: NFLX (after {win} s of retries)" in line
       and asks_n.get("NFLX", 0) > 5 and 4.5 + win <= t <= 4.5 + win + 0.5, repr((line, asks_n.get("NFLX"), t)))
    line, asks_i, _, _, nf = out["noip"]
    ck("W7c-3 a box with no IP on the first pass is found on a fleet re-read and confirmed ('9 of 9')",
       "parity: 9 of 9 confirmed on 119a0a7" in line and asks_i.get("TSLA") == 1 and nf >= 2,
       repr((line, asks_i, nf)))
    line, asks_d, _, _, _ = out["down"]
    ck("W7c-4 a box that did not reach running is never asked or retried ('not running: SOFI', '8 of 9')",
       "parity: 8 of 9 confirmed on 119a0a7" in line and "not running: SOFI" in line
       and "SOFI" not in asks_d and "no HEAD" not in line, repr((line, asks_d)))


GONE_ATTR = {"ALWAYS_ON", "MAX_DISCRETIONARY", "MODEL_MAX_TOKENS", "MOCK_LLM", "ENV_ANTHROPIC_KEY"}
GONE_NAME = {"_load_selection", "_push_brief_flags"}
IMPORT_RE = re.compile(r"^\s*(import\s+selector\b|from\s+selector\s+import\b)", re.M)


def _py_files(top):
    for dp, dn, fn in os.walk(top):
        dn[:] = [d for d in dn if d not in (".git", "venv", ".venv", "__pycache__", "node_modules")]
        for f in fn:
            if f.endswith(".py"):
                yield os.path.join(dp, f)


def w8():
    me = os.path.abspath(__file__)
    bad = []
    if os.path.exists(os.path.join(ROOT, "selector.py")):
        bad.append("selector.py exists")
    for f in _py_files(ROOT):
        if os.path.abspath(f) == me:
            continue
        try:
            tree = ast.parse(open(f, encoding="utf-8", errors="replace").read())
        except SyntaxError:
            continue
        rel = os.path.relpath(f, ROOT)
        for n in ast.walk(tree):
            if isinstance(n, ast.Import) and any(a.name == "selector" for a in n.names):
                bad.append(f"{rel}:{n.lineno} import selector")
            elif isinstance(n, ast.ImportFrom) and (n.module == "selector"
                                                    or any(a.name in GONE_ATTR for a in n.names)
                                                    and n.module in ("config", None)):
                bad.append(f"{rel}:{n.lineno} from {n.module} import ...")
            elif (isinstance(n, ast.Attribute) and n.attr in GONE_ATTR and isinstance(n.value, ast.Name)
                  and n.value.id in ("config", "cfg", "_cfg", "C")):
                bad.append(f"{rel}:{n.lineno} {n.value.id}.{n.attr}")
            elif isinstance(n, ast.Attribute) and n.attr == "MODEL" and isinstance(n.value, ast.Name) \
                    and n.value.id == "config":
                bad.append(f"{rel}:{n.lineno} config.MODEL")
            elif isinstance(n, ast.FunctionDef) and n.name in GONE_NAME and rel == "orchestrator.py":
                bad.append(f"{rel}:{n.lineno} def {n.name}")
            elif (isinstance(n, ast.Attribute) and n.attr in GONE_NAME and isinstance(n.value, ast.Name)
                  and n.value.id in ("orchestrator", "orch")):
                # a gate may PROBE for absence with getattr(); a direct attribute read is a reader
                bad.append(f"{rel}:{n.lineno} {n.value.id}.{n.attr}")
    # OTV5: no python imports dtp's selector. (The frozen otv4 tree is not scanned here - check_no_otv4_deps forbids
    # naming it; it was grepped by hand at build time, 2026-12-04: no reader.)
    for other in ("~/OTV5",):
        top = os.path.expanduser(other)
        if not os.path.isdir(top):
            continue
        for f in _py_files(top):
            try:
                txt = open(f, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            if IMPORT_RE.search(txt) and "day_trader_pro" in txt:
                bad.append(f"{other}/{os.path.relpath(f, top)} imports dtp selector")
    ck("W8 nothing imports or reads selector / ALWAYS_ON / MAX_DISCRETIONARY / the selection model / the struck "
       "functions", not bad, "; ".join(bad[:8]))


if __name__ == "__main__":
    sys.exit(main())
