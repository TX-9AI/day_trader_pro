#!/usr/bin/env python3
"""
day_trader_pro/tests/check_broker_session.py  v1.1
v1.1  2026-12-27  dtp r628 / CRED.1 — morning_check v1.9 calls a box "ok" only with an oauth/token 200 since the bot's
      start (the 13.x SDK logs "TastyTrade session established" before any exchange). BS1's log carries one
      POST /oauth/token 200 after the last start, so BS2's recovered / reports cases stay ok and test what they tested;
      BS7's record shape adds tok_last, tok_at, tok_ok_at, tok_n and the reason words add "oauth/token refused". The
      new states themselves (unproven, a refused token) are tests/check_cred_watch.py CW1-CW2. None dropped.
v1.0  2026-12-24  dtp r619 / BROKER.1 (REC-20261223-6). 12-23 the 09:19 morning check read "9/9 up, HEAD bddad4c, all
      GREEN" fifteen minutes after both LIVE boxes (QQQ, SPX) logged "boot sweep [..] BLOCKED: no broker session" and
      "Broker reconcile unavailable". tools/morning_check v1.6 reads each box's broker session from its bot.log (on the
      box, read only) since the current bot's start and reads RED for a LIVE box without one, AMBER for a paper box.
No box, no Telegram, no router: the fleet, ssh and calendar are fakes; BS1/BS2 run the REAL shipped box script through
bash on this host against a scratch HOME holding a synthetic bot.log (no real log, no real account).
  BS1  the real box script on a 12-23-shaped LIVE log: state fail, the reason words (boot sweep blocked: no broker
       session, broker reconcile unavailable, invalid_grant, Client secret mismatch), 2 failure lines, the start is
       today's LAST "Service mode" line; NOTHING of a log line leaves the box (a fake account number, a fake token and
       the exception text are absent from the whole output)
  BS2  the real box script: a clean boot sweep / "Broker reports" after a failure -> ok (the latest line wins); a
       failure before the latest restart does not count; a start line only yesterday -> nostart; no bot.log -> nolog;
       a start today with no broker line -> none; a paper chain fetch refused with invalid_grant -> fail
  BS3  control, the 12-23 shape: 9 boxes up, QQQ + SPX LIVE in fail, seven paper boxes ok -> rc 1, one critical line
       naming QQQ and SPX "NO BROKER SESSION", "broker LIVE 0/2 ok", never "all GREEN"
  BS4  a paper box in fail -> AMBER: rc 0, kind info, "AMBER:" in the line and in the report, never "all GREEN"
  BS5  a LIVE box with no broker line since its start -> RED; a paper box with none -> a note only (all GREEN); no
       start line today / no bot.log -> AMBER; a box whose answer carries no broker record -> RED
  BS6  every box ok (two LIVE) -> rc 0, info, "broker LIVE 2/2 ok, all GREEN"
  BS7  the record that leaves a box holds only: mode, started, state, last_ok, last_bad, bad, why; why holds only the
       fixed reason words
BORN RED on fdaf2e5 (r618): morning_check v1.5 has no BOX_BROKER, no broker_verdict, and reads 12-23 all GREEN.
Run:  python3 tests/check_broker_session.py
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)
os.environ["DTP_NOTIFY_CAPTURE"] = "1"

FAILS = []
TMP = tempfile.mkdtemp(prefix="check_broker_session_")
DAY = "2026-12-23"
HEAD = "a" * 40
ACCT = "5WZ98765"                     # a fake account number: must never leave the box script
TOKEN = "rt_FAKE_SECRET_7f3a"          # a fake token in a log line: must never leave the box script
REASONS = {"boot sweep blocked: no broker session", "broker reconcile unavailable", "broker read failed",
           "invalid_grant", "broker sent an HTML error page", "boot sweep blocked", "Client secret mismatch",
           "Grant deactivated", "Grant revoked", "oauth/token refused"}


def ck(cid, ok, why=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {cid}" + ("" if ok else f"  {why}"))
    if not ok:
        FAILS.append(cid)


def L(ts, lvl, name, msg):
    return "%s [%-5s] %s: %s\n" % (ts, lvl, name, msg)


START_LIVE = "Service mode: LIVE | QQQ | risk=$1050/trade | catastrophic_loss_cap=$3000"
START_PAPER = "Service mode: PAPER | TSLA | risk=$1050/trade"
ACCT_LOADED = "TastyTrade account loaded: " + ACCT
BLOCKED = ("[guard] boot sweep [QQQ] BLOCKED: no broker session (TastytradeError) — no live entry posts until a sweep "
           "comes back clean")
RECON = ("Broker reconcile unavailable (Couldn't parse response: {'error_code': 'invalid_grant', 'error_description': "
         "'Client secret mismatch'} refresh_token=%s) — DB-only recovery, closed nothing." % TOKEN)
CLEAN = "[guard] boot sweep [QQQ] clean: 0 working order(s)"
REPORTS = "Broker reports 0 open option position(s)"
TOK200 = 'HTTP Request: POST https://api.tastyworks.com/oauth/token "HTTP/1.1 200 OK"'      # v1.1


def box_run(log_text):
    """The REAL shipped wake command through bash, HOME = a scratch dir holding options-trader/bot.log (or none)."""
    import morning_check as M
    home = tempfile.mkdtemp(prefix="home_", dir=TMP)
    os.makedirs(os.path.join(home, "options-trader"))
    if log_text is not None:
        with open(os.path.join(home, "options-trader", "bot.log"), "w", encoding="utf-8") as fh:
            fh.write(log_text)
    cmd = M._ship(M.wake_script(DAY))
    p = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=60,
                       env={"HOME": home, "PATH": "/usr/bin:/bin"})
    w = M._tagged(p.stdout, "WAKE_STATUS") or {}
    return w.get("broker"), p.stdout + p.stderr


def wake_rec(broker):
    r = {"feed": "active", "bot": "active", "head": HEAD, "refused": 0, "bad502": 0, "pins": 0, "assign_age_s": 300,
         "timers": ["candle-logger.timer", "midnight-halt.timer"]}
    if broker is not None:
        r["broker"] = broker
    return r


def brk(mode, state, why=(), bad=0):
    return {"mode": mode, "started": "2026-12-23 14:04:31", "state": state, "last_ok": None,
            "last_bad": "2026-12-23 14:04:36" if state == "fail" else None, "bad": bad, "why": list(why)}


def run_wake(recs):
    import morning_check as M
    posts = []
    states = {s: "running" for s in recs}
    with contextlib.redirect_stdout(io.StringIO()):
        rc = _main(M, posts, recs, states)
    return rc, posts


def _main(M, posts, recs, states):
    return M.main(["--step", "wake", "--day", DAY], post_fn=lambda k, t: posts.append((k, t)),
                route_alive_fn=lambda: True, trading_fn=lambda d: True,
                fleet_fn=lambda: [(s, "10.0.0.%d" % i, st) for i, (s, st) in enumerate(sorted(states.items()))],
                map_fn=lambda targets, command, timeout=None: {
                    s: (0, "WAKE_STATUS %s\n" % json.dumps(recs[s]), "") for s, _ip in targets},
                journal_fn=lambda u: "[assign] DXLINK ASSIGNMENT written 9/9 box(es) over 4 node(s) in 1 pass(es)",
                alive_fn=lambda: True, main_head=HEAD, behind_fn=lambda a, b: False, report_dir=TMP)


def main():
    import morning_check as M
    print("check_broker_session — the 09:19 wake run tests each box's broker session (REC-20261223-6)")
    if not hasattr(M, "BOX_BROKER") or not hasattr(M, "broker_verdict"):
        print("  FAIL  BS1-BS7  morning_check has no BOX_BROKER / broker_verdict")
        print("\nRED — 7 failed: BS1 BS2 BS3 BS4 BS5 BS6 BS7")
        return 1

    # BS1 — the 12-23 shape on the real box script
    log = (L("2026-12-22 20:00:00", "INFO", "__main__", START_LIVE)
           + L("2026-12-22 20:00:01", "INFO", "data.tasty_client", ACCT_LOADED)
           + L("2026-12-23 14:03:40", "INFO", "__main__", START_LIVE)
           + L("2026-12-23 14:03:44", "ERROR", "execution.order_guard", BLOCKED)
           + L("2026-12-23 14:04:31", "INFO", "__main__", START_LIVE)
           + L("2026-12-23 14:04:32", "INFO", "httpx2", TOK200)
           + L("2026-12-23 14:04:33", "INFO", "data.tasty_client", ACCT_LOADED)
           + L("2026-12-23 14:04:36", "ERROR", "execution.order_guard", BLOCKED)
           + L("2026-12-23 14:04:36", "ERROR", "__main__", RECON))
    b1, out1 = box_run(log)
    ck("BS1", isinstance(b1, dict) and b1.get("state") == "fail" and b1.get("mode") == "LIVE"
       and b1.get("started") == "2026-12-23 14:04:31" and b1.get("bad") == 2
       and set(b1.get("why") or []) == {"broker reconcile unavailable", "invalid_grant", "Client secret mismatch"}
       and b1.get("last_bad") == "2026-12-23 14:04:36"
       and ACCT not in out1 and TOKEN not in out1 and "TastytradeError" not in out1 and "DB-only" not in out1,
       "record %r leak acct=%s token=%s" % (b1, ACCT in out1, TOKEN in out1))

    # BS2 — latest wins, restart resets, the other states
    rec_log = log + L("2026-12-23 14:10:03", "INFO", "execution.order_guard", CLEAN)
    b_ok, _ = box_run(rec_log)
    rep_log = log + L("2026-12-23 14:20:03", "INFO", "data.tasty_client", REPORTS)
    b_rep, _ = box_run(rep_log)
    restart_log = log + L("2026-12-23 14:29:41", "INFO", "__main__", START_LIVE)
    b_rs, _ = box_run(restart_log)
    b_ns, _ = box_run(L("2026-12-22 20:00:00", "INFO", "__main__", START_LIVE)
                      + L("2026-12-22 20:00:05", "ERROR", "execution.order_guard", BLOCKED))
    b_nl, _ = box_run(None)
    paper_fail = (L("2026-12-23 14:04:48", "INFO", "__main__", START_PAPER)
                  + L("2026-12-23 17:48:19", "ERROR", "data.options_chain",
                      "Failed to fetch chain for TSLA: Couldn't parse response: {'error_code': 'invalid_grant', "
                      "'error_description': 'Grant deactivated'}"))
    b_pf, _ = box_run(paper_fail)
    got = {"recovered": (b_ok or {}).get("state"), "reports": (b_rep or {}).get("state"),
           "restart": (b_rs or {}).get("state"), "restart_bad": (b_rs or {}).get("bad"),
           "nostart": (b_ns or {}).get("state"), "nolog": (b_nl or {}).get("state"),
           "paper": ((b_pf or {}).get("state"), (b_pf or {}).get("mode"), sorted((b_pf or {}).get("why") or []))}
    ck("BS2", got == {"recovered": "ok", "reports": "ok", "restart": "none", "restart_bad": 0, "nostart": "nostart",
                      "nolog": "nolog", "paper": ("fail", "PAPER", ["Grant deactivated", "invalid_grant"])},
       "got %r" % got)

    # BS3 — control, the 12-23 shape
    paper_ok = brk("PAPER", "ok")
    recs3 = {s: wake_rec(paper_ok) for s in ("AMZN", "CVX", "GOOGL", "NFLX", "SOFI", "TSLA", "UNH")}
    recs3["QQQ"] = wake_rec(b1)
    recs3["SPX"] = wake_rec(brk("LIVE", "fail", ["boot sweep blocked: no broker session"], 1))
    rc3, p3 = run_wake(recs3)
    t3 = p3[0][1] if p3 else ""
    ck("BS3", rc3 == 1 and len(p3) == 1 and p3[0][0] == "critical" and "QQQ [LIVE]: NO BROKER SESSION" in t3
       and "SPX [LIVE]: NO BROKER SESSION" in t3 and "broker LIVE 0/2 ok" in t3 and "all GREEN" not in t3
       and "9/9 up" in t3, "rc %s %r" % (rc3, p3))

    # BS4 — a paper box failing is AMBER
    recs4 = {"QQQ": wake_rec(brk("LIVE", "ok")), "TSLA": wake_rec(b_pf), "CVX": wake_rec(paper_ok)}
    rc4, p4 = run_wake(recs4)
    t4 = p4[0][1] if p4 else ""
    rep4 = open(os.path.join(TMP, DAY + ".txt"), encoding="utf-8").read().rsplit("== %s wake" % DAY, 1)[-1]
    ck("BS4", rc4 == 0 and p4 and p4[0][0] == "info" and "AMBER: TSLA [PAPER]: NO BROKER SESSION" in t4
       and "all GREEN" not in t4 and "RED" not in t4 and "broker LIVE 1/1 ok" in t4 and "AMBER" in rep4,
       "rc %s %r" % (rc4, p4))

    # BS5 — none / nostart / nolog / missing
    rc5a, p5a = run_wake({"QQQ": wake_rec(brk("LIVE", "none")), "CVX": wake_rec(paper_ok)})
    rc5b, p5b = run_wake({"QQQ": wake_rec(brk("LIVE", "ok")), "CVX": wake_rec(brk("PAPER", "none"))})
    rep5b = open(os.path.join(TMP, DAY + ".txt"), encoding="utf-8").read().rsplit("== %s wake" % DAY, 1)[-1]
    rc5c, p5c = run_wake({"QQQ": wake_rec(brk("LIVE", "ok")), "CVX": wake_rec(b_ns), "UNH": wake_rec(b_nl)})
    rc5d, p5d = run_wake({"QQQ": wake_rec(brk("LIVE", "ok")), "CVX": wake_rec(None)})
    t5 = [p[0][1] if p else "" for p in (p5a, p5b, p5c, p5d)]
    ck("BS5", rc5a == 1 and "QQQ [LIVE]: NO BROKER SESSION proven" in t5[0] and p5a[0][0] == "critical"
       and rc5b == 0 and "all GREEN" in t5[1] and "CVX: paper, no broker line" in rep5b
       and rc5c == 0 and "AMBER: CVX: no bot start line" in t5[2] and "UNH: no readable bot.log" in t5[2]
       and rc5d == 1 and "CVX: broker session not reported" in t5[3],
       "rcs %s %s %s %s | %r" % (rc5a, rc5b, rc5c, rc5d, t5))

    # BS6 — all ok
    rc6, p6 = run_wake({"QQQ": wake_rec(brk("LIVE", "ok")), "SPX": wake_rec(brk("LIVE", "ok")),
                        "CVX": wake_rec(paper_ok)})
    ck("BS6", rc6 == 0 and p6 and p6[0][0] == "info" and "broker LIVE 2/2 ok, all GREEN" in p6[0][1], "%r" % p6)

    # BS7 — the record's shape
    keys_ok = all(isinstance(b, dict) and set(b) == {"mode", "started", "state", "last_ok", "last_bad", "bad", "why",
                                                    "tok_last", "tok_at", "tok_ok_at", "tok_n"}
                  for b in (b1, b_ok, b_rs, b_ns, b_nl, b_pf))
    why_ok = all(set(b.get("why") or []) <= REASONS for b in (b1, b_ok, b_rs, b_ns, b_pf))
    ck("BS7", keys_ok and why_ok, "keys %s why %s" % (keys_ok, why_ok))

    if FAILS:
        print("\nRED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
        return 1
    print("\nGREEN — the 09:19 wake run reads every box's broker session: a LIVE box without one is RED, a paper box "
          "AMBER, and no log line leaves the box (BS1-BS7)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:                                   # noqa: BLE001
        print(f"\nRED — the gate could not run: {type(exc).__name__}: {exc}")
        sys.exit(1)
