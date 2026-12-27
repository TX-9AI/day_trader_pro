#!/usr/bin/env python3
"""
day_trader_pro/tests/check_cred_watch.py  v1.0
v1.0  2026-12-27  dtp r628 / CRED.1. 2026-12-23 every box's bot got 400 invalid_grant on POST /oauth/token from 11:10 to
      12:53 ET after the broker reset the app's client secret, and nothing paged for 1 h 45 min. tools/control_watch v1.2
      runs a cred step on the router-watch timer (every 2 min, 09:15 ET to the close) that pages once per episode when
      2+ running boxes, or one LIVE box on 2 checks in a row, show 400/401 as their latest oauth/token status since the
      bot's start, and says when it ends; tools/morning_check v1.9 stops calling a box's broker session ok without an
      oauth/token 200 since the start (BROKER.1's false OK: the 13.x SDK logs "TastyTrade session established" first).
No box, no Telegram, no router, no network: the fleet, ssh and calendar are fakes; CW1 and CW3 run the REAL shipped box
scripts through bash on a scratch HOME holding a synthetic bot.log (a fake systemctl answers "active"; no real log, no
real account).
  CW1  BROKER.1, the real wake script: "TastyTrade session established" + "account loaded" with no exchange -> unproven;
       only a 503 -> unproven; a 200 -> ok; a 400 after the 200 -> fail with "oauth/token refused"; a restart resets the
       token fields; nothing of a log line leaves the box (a fake account number and token are absent)
  CW2  BROKER.1, control: a LIVE box unproven -> AMBER "UNPROVEN" (rc 0, info, "broker LIVE 0/1 ok", never all GREEN);
       a paper box unproven -> AMBER too
  CW3  the real cred box script: built from verify_creds_remote.botlog_token_state's own source and regexes; prints
       one CRED_STATUS record of exactly {bot, tok{state mode started n last_status last_at last_ok_at refused}} for the
       LAST start (bot.log.1 read first); no log text, account number or token in its output
  CW4  cred_read: 400/401 with the bot active -> refused; 200 -> ok; no exchange since the start, a 503, no start line or
       no answer -> unproven; the bot inactive or the EC2 stopped -> down (not counted)
  CW5  the fleet page: 2 refused on one check -> ONE critical "FLEET CREDENTIAL REFUSED" naming each box with its code
       and ET stamp, the counts and the fix (menu 65, rotate client secret and grant); still refused -> nothing more;
       one paper box refused -> no page
  CW6  one LIVE box refused: the 1st check pages nothing, the 2nd in a row pages "LIVE BOX CREDENTIAL REFUSED", a 3rd
       neither pages again nor closes (a LIVE box still refused holds the episode); a LIVE box refused, then 200, then
       refused -> no page; a paper box alone never pages
  CW7  the close: all back at 200 -> one info "FLEET CREDENTIAL OK AGAIN" with the span and the peak; a box mid-restart
       (no exchange yet) keeps its refused mark, so the episode does not close on it; one paper box left refused -> the
       close names it; a later episode pages again
  CW8  the window: before 09:15 ET, a holiday -> no fan-out; after the close with an episode open -> one "watch over"
       line, no fan-out, not carried; a half day ends at 13:00; a new day starts clean
  CW9  wiring: main router-watch runs the router check and then the cred step; a cred step that raises -> one log line,
       rc 2, the router state still saved; a router step that raises still runs the cred step; nothing pushed, logged
       or saved holds a log line, a token or an account number
  CW10 the 12-23 timeline (the journals' own stamps for all nine boxes, bot logs cut at each check every 2 min from
       11:00 to 13:00 ET): ONE page at 11:12 (QQQ + SPX refused from 11:10:03 / 11:10:05), no other page through the
       12:47-12:48 restarts, ONE close at 12:56 - the first check after the last box's 12:54:21 200 (at 12:54:00 five
       boxes had not restarted yet)
BORN RED on 24b2872 (r627): control_watch v1.1 has no cred step and morning_check v1.8 calls "session established" ok.
Run:  python3 tests/check_cred_watch.py
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, os.path.join(ROOT, "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)
os.environ["DTP_NOTIFY_CAPTURE"] = "1"
TMP = tempfile.mkdtemp(prefix="check_cred_watch_")
os.environ["DTP_CONTROL_WATCH_DIR"] = os.path.join(TMP, "state")
os.environ.pop("CONTROL_WATCH_AWS", None)

import ettime  # noqa: E402

FAILS = []
DAY = "2026-12-23"
ACCT = "5WZ98765"
TOKEN = "rt_FAKE_SECRET_7f3a"
FAKEBIN = os.path.join(TMP, "bin")
os.makedirs(FAKEBIN)
with open(os.path.join(FAKEBIN, "systemctl"), "w") as _fh:
    _fh.write("#!/bin/sh\necho active\n")
os.chmod(os.path.join(FAKEBIN, "systemctl"), 0o755)


def ck(cid, ok, why=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {cid}" + ("" if ok else f"  {why}"))
    if not ok:
        FAILS.append(cid)


def L(ts, name, msg, lvl="INFO"):
    return "%s [%-5s] %s: %s\n" % (ts, lvl, name, msg)


def TOK(ts, code):
    word = {200: "OK", 400: "Bad Request", 401: "Unauthorized", 503: "Service Unavailable"}[code]
    return L(ts, "httpx2", 'HTTP Request: POST https://api.tastyworks.com/oauth/token "HTTP/1.1 %d %s"' % (code, word))


def START(ts, mode="LIVE", sym="QQQ"):
    return L(ts, "__main__", "Service mode: %s | %s | risk=$1050/trade" % (mode, sym))


ESTAB = "TastyTrade session established for " + ACCT
LOADED = "TastyTrade account loaded: " + ACCT
GRANT = ("Couldn't parse response: {'error_code': 'invalid_grant', 'error_description': 'Client secret mismatch'} "
         "refresh_token=" + TOKEN)


def home_with(log, log1=None):
    home = tempfile.mkdtemp(prefix="home_", dir=TMP)
    os.makedirs(os.path.join(home, "options-trader"))
    for name, txt in (("bot.log", log), ("bot.log.1", log1)):
        if txt is not None:
            with open(os.path.join(home, "options-trader", name), "w", encoding="utf-8") as fh:
                fh.write(txt)
    return home


def bash(cmd, home, fake=True):
    p = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=60,
                       env={"HOME": home, "PATH": (FAKEBIN + ":" if fake else "") + "/usr/bin:/bin"})
    return p.stdout + p.stderr, p.stdout


def at(hm, day=DAY):
    h, m = hm.split(":")[:2]
    s = int(hm.split(":")[2]) if hm.count(":") == 2 else 0
    y, mo, d = (int(x) for x in day.split("-"))
    return datetime(y, mo, d, int(h), int(m), s, tzinfo=ettime.ET)


def utc(hm, day=DAY):
    return at(hm, day).astimezone(ettime.UTC).strftime("%Y-%m-%d %H:%M:%S")


def row(sym, cls, mode="PAPER", code=None, hm=None):
    return {"sym": sym, "cls": cls, "mode": mode, "code": code, "at": utc(hm) if hm else None}


def main():
    import control_watch as cw
    import morning_check as M
    import verify_creds_remote as V
    print("check_cred_watch — a fleet credential the broker refuses pages once and says when it ends (CRED.1)")
    if not hasattr(cw, "cmd_cred_watch") or not hasattr(cw, "cred_evaluate"):
        print("  FAIL  CW1-CW10  control_watch has no cred step")
        print("\nRED — 10 failed: CW1 CW2 CW3 CW4 CW5 CW6 CW7 CW8 CW9 CW10")
        return 1

    # CW1 — BROKER.1 on the real wake script
    def wake_broker(log):
        out, so = bash(M._ship(M.wake_script(DAY)), home_with(log), fake=False)
        return (M._tagged(so, "WAKE_STATUS") or {}).get("broker") or {}, out
    base = START("2026-12-23 14:04:31") + L("2026-12-23 14:04:31", "data.tasty_client", ESTAB) \
        + L("2026-12-23 14:04:33", "data.tasty_client", LOADED)
    b_est, o1 = wake_broker(base)
    b_503, o2 = wake_broker(base + TOK("2026-12-23 14:04:34", 503))
    b_200, o3 = wake_broker(base + TOK("2026-12-23 14:04:34", 503) + TOK("2026-12-23 14:04:40", 200))
    b_400, o4 = wake_broker(base + TOK("2026-12-23 14:04:40", 200) + TOK("2026-12-23 16:10:03", 400)
                            + L("2026-12-23 16:10:03", "__main__", GRANT, "ERROR"))
    b_rs, o5 = wake_broker(base + TOK("2026-12-23 16:10:03", 400) + START("2026-12-23 17:54:05")
                           + L("2026-12-23 17:54:05", "data.tasty_client", ESTAB))
    outs = o1 + o2 + o3 + o4 + o5
    got1 = (b_est.get("state"), b_503.get("state"), b_503.get("tok_last"), b_200.get("state"), b_200.get("tok_ok_at"),
            b_400.get("state"), "oauth/token refused" in (b_400.get("why") or []), b_400.get("tok_last"),
            b_rs.get("state"), b_rs.get("tok_last"), b_rs.get("tok_n"))
    ck("CW1", got1 == ("unproven", "unproven", 503, "ok", "2026-12-23 14:04:40", "fail", True, 400,
                       "unproven", None, 0) and ACCT not in outs and TOKEN not in outs and "mismatch'" not in outs,
       "got %r leak %s" % (got1, ACCT in outs or TOKEN in outs))

    # CW2 — BROKER.1 control side
    def wake_rec(b):
        return {"feed": "active", "bot": "active", "head": "a" * 40, "refused": 0, "bad502": 0, "pins": 0,
                "assign_age_s": 300, "timers": ["candle-logger.timer"], "broker": b}

    def run_wake(recs):
        posts = []
        with contextlib.redirect_stdout(io.StringIO()):
            rc = M.main(["--step", "wake", "--day", DAY], post_fn=lambda k, t: posts.append((k, t)),
                        route_alive_fn=lambda: True, trading_fn=lambda d: True,
                        fleet_fn=lambda: [(s, "10.0.0.%d" % i, "running") for i, s in enumerate(sorted(recs))],
                        map_fn=lambda targets, command, timeout=None: {
                            s: (0, "WAKE_STATUS %s\n" % json.dumps(recs[s]), "") for s, _ip in targets},
                        journal_fn=lambda u: "[assign] DXLINK ASSIGNMENT written 2/2 box(es)",
                        alive_fn=lambda: True, main_head="a" * 40, behind_fn=lambda a, b: False, report_dir=TMP)
        return rc, posts
    ok_paper = dict(b_200, mode="PAPER")
    rc2a, p2a = run_wake({"QQQ": wake_rec(b_est), "CVX": wake_rec(ok_paper)})
    rc2b, p2b = run_wake({"QQQ": wake_rec(b_200), "CVX": wake_rec(dict(b_est, mode="PAPER"))})
    t2a, t2b = (p2a[0][1] if p2a else ""), (p2b[0][1] if p2b else "")
    ck("CW2", rc2a == 0 and p2a and p2a[0][0] == "info" and "AMBER: QQQ [LIVE]: broker session UNPROVEN" in t2a
       and "broker LIVE 0/1 ok" in t2a and "all GREEN" not in t2a
       and rc2b == 0 and "AMBER: CVX [PAPER]: broker session UNPROVEN" in t2b and "broker LIVE 1/1 ok" in t2b
       and "all GREEN" not in t2b, "rc %s %r | rc %s %r" % (rc2a, t2a, rc2b, t2b))

    # CW3 — the real cred box script
    import inspect
    scr = cw.cred_script()
    log1 = START("2026-12-23 14:03:40") + TOK("2026-12-23 14:03:41", 200)
    log = (TOK("2026-12-23 14:03:50", 200) + START("2026-12-23 14:04:31") + TOK("2026-12-23 14:04:32", 200)
           + L("2026-12-23 14:04:33", "data.tasty_client", LOADED) + TOK("2026-12-23 16:10:03", 400)
           + L("2026-12-23 16:10:03", "__main__", GRANT, "ERROR") + TOK("2026-12-23 16:11:03", 401))
    out3, so3 = bash(M._ship(scr), home_with(log, log1))
    w3 = M._tagged(so3, "CRED_STATUS") or {}
    tok3 = w3.get("tok") or {}
    out3b, so3b = bash(M._ship(scr), home_with(None, log1))
    tok3b = (M._tagged(so3b, "CRED_STATUS") or {}).get("tok") or {}
    ck("CW3", inspect.getsource(V.botlog_token_state) in scr and repr(V._TOKEN.pattern) in scr
       and repr(V._START.pattern) in scr and set(w3) == {"bot", "tok"} and w3.get("bot") == "active"
       and set(tok3) == set(cw.CRED_KEYS)
       and (tok3["state"], tok3["mode"], tok3["started"], tok3["n"], tok3["last_status"], tok3["last_at"],
            tok3["last_ok_at"], tok3["refused"]) == ("started", "LIVE", "2026-12-23 14:04:31", 3, 401,
                                                     "2026-12-23 16:11:03", "2026-12-23 14:04:32", 2)
       and (tok3b.get("started"), tok3b.get("last_status")) == ("2026-12-23 14:03:40", 200)
       and ACCT not in out3 + out3b and TOKEN not in out3 + out3b and "invalid_grant" not in out3 + out3b,
       "w %r b %r" % (w3, tok3b))

    # CW4 — cred_read classification
    def rec(bot, state, code, mode="PAPER"):
        return "CRED_STATUS " + json.dumps({"bot": bot, "tok": {"state": state, "mode": mode, "started": "x", "n": 1,
                                                                "last_status": code, "last_at": utc("11:10:03"),
                                                                "last_ok_at": None, "refused": 0}})
    answers = {"A": (0, rec("active", "started", 400), ""), "B": (0, rec("active", "started", 401, "LIVE"), ""),
               "C": (0, rec("active", "started", 200), ""), "D": (0, rec("active", "started", None), ""),
               "E": (0, rec("active", "started", 503), ""), "F": (0, rec("active", "nostart", None), ""),
               "G": (255, "", "ssh: connect timed out"), "H": (0, rec("inactive", "started", 400), "")}
    fleet4 = [(s, "10.0.0.%d" % i, "running") for i, s in enumerate("ABCDEFGH")] + [("I", None, "stopped")]
    rows4 = cw.cred_read(lambda: fleet4, lambda targets, command, timeout=None: {s: answers[s] for s, _ in targets})
    cls4 = {r["sym"]: r["cls"] for r in rows4}
    ck("CW4", cls4 == {"A": "refused", "B": "refused", "C": "ok", "D": "unproven", "E": "unproven", "F": "unproven",
                       "G": "unproven", "H": "down", "I": "down"}, "%r" % cls4)

    # CW5 — the fleet page
    now = at("11:12")
    st, out, _l = cw.cred_evaluate({}, [row("QQQ", "refused", "LIVE", 400, "11:10:03"),
                                        row("SPX", "refused", "LIVE", 400, "11:10:05"),
                                        row("CVX", "ok", code=200, hm="11:09:58"), row("TSLA", "unproven"),
                                        row("UNH", "down")], now)
    t5 = out[0][1] if out else ""
    st, out5b, _l = cw.cred_evaluate(st, [row("QQQ", "refused", "LIVE", 400, "11:12:03"),
                                          row("SPX", "refused", "LIVE", 400, "11:12:05"),
                                          row("CVX", "refused", code=400, hm="11:13:58")], at("11:14"))
    st1, out5c, _l = cw.cred_evaluate({}, [row("CVX", "refused", code=400, hm="11:13:58"),
                                           row("QQQ", "ok", "LIVE", 200, "11:13:00")], at("11:14"))
    ck("CW5", len(out) == 1 and out[0][0] == "critical" and "FLEET CREDENTIAL REFUSED: 2 of 4 running" in t5
       and "QQQ[LIVE] 400 at 11:10:03 ET" in t5 and "SPX[LIVE] 400 at 11:10:05 ET" in t5
       and "1 at 200, 2 refused, 1 unproven" in t5 and "menu 65" in t5 and "rotate the client secret and grant" in t5
       and out5b == [] and st.get("open") and out5c == [] and not st1.get("open"),
       "%r | %r | %r" % (out, out5b, out5c))

    # CW6 — one LIVE box, two checks in a row
    s6, a, _ = cw.cred_evaluate({}, [row("QQQ", "refused", "LIVE", 401, "10:00:01"), row("CVX", "ok", code=200)],
                             at("10:02"))
    s6, b, _ = cw.cred_evaluate(s6, [row("QQQ", "refused", "LIVE", 401, "10:03:01"), row("CVX", "ok", code=200)],
                             at("10:04"))
    s6, b2, _ = cw.cred_evaluate(s6, [row("QQQ", "refused", "LIVE", 401, "10:05:01"), row("CVX", "ok", code=200)],
                                 at("10:06"))
    s6b, c1, _ = cw.cred_evaluate({}, [row("SPX", "refused", "LIVE", 400, "10:00:01")], at("10:02"))
    s6b, c2, _ = cw.cred_evaluate(s6b, [row("SPX", "ok", "LIVE", 200, "10:03:01")], at("10:04"))
    s6b, c3, _ = cw.cred_evaluate(s6b, [row("SPX", "refused", "LIVE", 400, "10:05:01")], at("10:06"))
    s6c, pp = {}, []
    for hm in ("10:02", "10:04", "10:06", "10:08"):
        s6c, o = cw.cred_evaluate(s6c, [row("CVX", "refused", code=400, hm="10:00:00"), row("UNH", "ok", code=200)],
                                  at(hm))[:2]
        pp += o
    tb = b[0][1] if b else ""
    ck("CW6", a == [] and len(b) == 1 and b[0][0] == "critical" and "LIVE BOX CREDENTIAL REFUSED: QQQ" in tb
       and "QQQ[LIVE] 401 at 10:03:01 ET" in tb and "menu 65" in tb and b2 == [] and s6.get("open")
       and c1 == c2 == c3 == [] and pp == [],
       "%r %r %r %r %r %r" % (a, b, c1, c2, c3, pp))

    # CW7 — the close
    s7, o7a, _ = cw.cred_evaluate({}, [row("QQQ", "refused", "LIVE", 400, "11:10:03"),
                                       row("SPX", "refused", "LIVE", 400, "11:10:05"),
                                       row("CVX", "refused", code=400, hm="11:13:58")], at("11:14"))
    s7, o7b, _ = cw.cred_evaluate(s7, [row("QQQ", "unproven", "LIVE"), row("SPX", "unproven", "LIVE"),
                                       row("CVX", "ok", code=200, hm="12:53:52")], at("12:54"))
    s7, o7c, _ = cw.cred_evaluate(s7, [row("QQQ", "ok", "LIVE", 200, "12:54:05"),
                                       row("SPX", "ok", "LIVE", 200, "12:54:12"),
                                       row("CVX", "ok", code=200, hm="12:53:52")], at("12:56"))
    s7, o7d, _ = cw.cred_evaluate(s7, [row("QQQ", "ok", "LIVE", 200), row("SPX", "ok", "LIVE", 200),
                                       row("CVX", "ok", code=200)], at("12:58"))
    s7, o7e, _ = cw.cred_evaluate(s7, [row("QQQ", "refused", "LIVE", 400, "14:00:01"),
                                       row("TSLA", "refused", code=400, hm="14:00:02"), row("CVX", "ok", code=200)],
                                  at("14:02"))
    s7, o7f, _ = cw.cred_evaluate(s7, [row("QQQ", "ok", "LIVE", 200, "14:03:00"),
                                       row("TSLA", "refused", code=400, hm="14:03:02"), row("CVX", "ok", code=200)],
                                  at("14:04"))
    tc, tf = (o7c[0][1] if o7c else ""), (o7f[0][1] if o7f else "")
    ck("CW7", len(o7a) == 1 and o7b == [] and len(o7c) == 1 and o7c[0][0] == "info"
       and "FLEET CREDENTIAL OK AGAIN" in tc and "ran 11:14-12:56 ET" in tc and "peak 3" in tc and o7d == []
       and len(o7e) == 1 and o7e[0][0] == "critical" and len(o7f) == 1 and o7f[0][0] == "info"
       and "Still refused: TSLA[PAPER] 400 at 14:03:02 ET" in tf,
       "%r %r %r %r %r %r" % (o7a, o7b, o7c, o7d, o7e, o7f))

    # CW8 — the window
    calls, pushes = [], []

    def fleet8():
        calls.append(1)
        return [("QQQ", "10.0.0.1", "running"), ("SPX", "10.0.0.2", "running")]

    refused8 = lambda t, c, timeout=None: {s: (0, rec("active", "started", 400, "LIVE"), "") for s, _ in t}
    kw = dict(trading_fn=lambda d: d != date(2026, 12, 25), half_fn=lambda d: d == date(2026, 12, 24),
              deliver_fn=lambda k, t: pushes.append((k, t)), fleet_fn=fleet8, map_fn=refused8)
    with contextlib.redirect_stdout(io.StringIO()):
        cw.cmd_cred_watch(DAY, now=at("09:14"), **kw)
        n_pre = len(calls)
        cw.cmd_cred_watch("2026-12-25", now=at("10:00", "2026-12-25"), **kw)
        n_hol = len(calls)
        cw.cmd_cred_watch(DAY, now=at("09:16"), **kw)
        p_open = len(pushes)
        cw.cmd_cred_watch(DAY, now=at("16:02"), **kw)
        n_after, p_after = len(calls), list(pushes)
        cw.cmd_cred_watch(DAY, now=at("16:04"), **kw)
        st8 = cw.load_state("cred-watch.json")
        cw.cmd_cred_watch("2026-12-24", now=at("12:58", "2026-12-24"), **kw)
        n_h1 = len(calls)
        cw.cmd_cred_watch("2026-12-24", now=at("13:02", "2026-12-24"), **kw)
        n_h2, st8b = len(calls), cw.load_state("cred-watch.json")
    ck("CW8", n_pre == 0 and n_hol == 0 and p_open == 1 and n_after == 1 and len(p_after) == 2
       and p_after[1][0] == "info" and "watch over for the day" in p_after[1][1] and "menu 65" in p_after[1][1]
       and len(pushes) == 4 and not st8.get("open") and n_h1 == 2 and n_h2 == 2 and st8b.get("day") == "2026-12-24",
       "pre %s hol %s open %s after %s/%s pushes %r" % (n_pre, n_hol, p_open, n_after, len(p_after), pushes))

    # CW9 — wiring, isolation, no secrets
    order = []
    o_rw, o_cw = cw.cmd_router_watch, cw.cmd_cred_watch
    try:
        cw.cmd_router_watch = lambda day, **k: order.append("router") or 0
        cw.cmd_cred_watch = lambda day, **k: order.append("cred") or 0
        with contextlib.redirect_stdout(io.StringIO()):
            r9a = cw.main(["router-watch", "--day", DAY, "--no-post"])
        cw.cmd_cred_watch = lambda day, **k: (_ for _ in ()).throw(RuntimeError(TOKEN))
        with contextlib.redirect_stdout(io.StringIO()):
            r9b = cw.main(["router-watch", "--day", DAY, "--no-post"])
        cw.cmd_router_watch = lambda day, **k: (_ for _ in ()).throw(ValueError("x"))
        cw.cmd_cred_watch = lambda day, **k: order.append("cred2") or 0
        with contextlib.redirect_stdout(io.StringIO()):
            r9c = cw.main(["router-watch", "--day", DAY, "--no-post"])
            r9d = cw.main(["cred-watch", "--day", DAY, "--no-post"])
    finally:
        cw.cmd_router_watch, cw.cmd_cred_watch = o_rw, o_cw
    sd = os.environ["DTP_CONTROL_WATCH_DIR"]
    blob = "".join(open(os.path.join(sd, f), encoding="utf-8").read() for f in os.listdir(sd)) + repr(pushes)
    ck("CW9", order == ["router", "cred", "router", "cred2", "cred2"] and r9a == 0 and r9b == 2 and r9c == 2
       and r9d == 0 and "cred-watch: the step itself failed: RuntimeError" in blob
       and "router-watch: the step itself failed: ValueError" in blob
       and TOKEN not in blob and ACCT not in blob and "invalid_grant" not in blob,
       "order %r rc %s %s %s %s" % (order, r9a, r9b, r9c, r9d))

    # CW10 — the 12-23 timeline (the nine journals' own stamps, UTC)
    tl = {  # sym: (mode, first 400, 1st restart, its 400, 2nd restart, its 200)
        "AMZN": ("PAPER", "16:14:05", "17:47:41", "17:47:43", "17:53:47", "17:53:48"),
        "CVX": ("PAPER", "16:13:58", "17:47:46", "17:47:48", "17:53:52", "17:53:52"),
        "GOOGL": ("PAPER", "16:14:16", "17:47:51", "17:47:53", "17:53:56", "17:53:57"),
        "NFLX": ("PAPER", "16:14:04", "17:47:57", "17:47:59", "17:54:00", "17:54:01"),
        "QQQ": ("LIVE", "16:10:03", "17:48:03", "17:48:03", "17:54:05", "17:54:05"),
        "SOFI": ("PAPER", "16:13:49", "17:48:07", "17:48:09", "17:54:08", "17:54:09"),
        "SPX": ("LIVE", "16:10:05", "17:48:12", "17:48:12", "17:54:12", "17:54:12"),
        "TSLA": ("PAPER", "16:13:53", "17:48:17", "17:48:19", "17:54:17", "17:54:17"),
        "UNH": ("PAPER", "16:13:57", "17:48:22", "17:48:25", "17:54:21", "17:54:21")}

    def ev(sym):
        m, r1, s1, r2, s2, ok2 = tl[sym]
        d = "2026-12-23 "
        e = [(d + "14:04:31", START(d + "14:04:31", m, sym))]
        t = datetime(2026, 12, 23, 14, 5, 0)
        while t.strftime("%H:%M:%S") < r1:                     # the bot's minute-by-minute exchange, 200 until 11:10
            e.append((t.strftime("%Y-%m-%d %H:%M:%S"), TOK(t.strftime("%Y-%m-%d %H:%M:%S"), 200)))
            t += timedelta(seconds=61)
        t = datetime.strptime(d + r1, "%Y-%m-%d %H:%M:%S")
        while t.strftime("%H:%M:%S") < s1:
            e.append((t.strftime("%Y-%m-%d %H:%M:%S"), TOK(t.strftime("%Y-%m-%d %H:%M:%S"), 400)))
            t += timedelta(seconds=61)
        e += [(d + s1, START(d + s1, m, sym)), (d + r2, TOK(d + r2, 400)), (d + s2, START(d + s2, m, sym))]
        t = datetime.strptime(d + ok2, "%Y-%m-%d %H:%M:%S")
        while t.strftime("%H:%M:%S") < "18:30:00":
            e.append((t.strftime("%Y-%m-%d %H:%M:%S"), TOK(t.strftime("%Y-%m-%d %H:%M:%S"), 200)))
            t += timedelta(seconds=61)
        return sorted(e, key=lambda x: x[0])
    events = {s: ev(s) for s in tl}
    st10, pages = {}, []
    t = at("11:00")
    while t <= at("13:00"):
        cut = t.astimezone(ettime.UTC).strftime("%Y-%m-%d %H:%M:%S")
        rows = []
        for sym in sorted(tl):
            path = os.path.join(TMP, "cw10_%s.log" % sym)
            with open(path, "w", encoding="utf-8") as fh:
                fh.writelines(ln for ts, ln in events[sym] if ts <= cut)
            b = V.botlog_token_state([path])
            code = b.get("last_status")
            cls = "refused" if code in (400, 401) else ("ok" if code == 200 else "unproven")
            rows.append({"sym": sym, "cls": cls, "mode": b.get("mode"), "code": code, "at": b.get("last_at")})
        st10, out, _l = cw.cred_evaluate(st10, rows, t)
        pages += [(t.strftime("%H:%M"), k, x) for k, x in out]
        t += timedelta(minutes=2)
    kinds = [(hm, k) for hm, k, _x in pages]
    ck("CW10", kinds == [("11:12", "critical"), ("12:56", "info")]
       and "2 of 9 running" in pages[0][2] and "QQQ[LIVE] 400 at 11:11:04 ET" in pages[0][2]
       and "SPX[LIVE] 400 at 11:11:06 ET" in pages[0][2]
       and "ran 11:12-12:56 ET" in pages[1][2] and "peak 9" in pages[1][2], "%r" % pages)

    if FAILS:
        print("\nRED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
        return 1
    print("\nGREEN — 2+ refused boxes (or one LIVE box twice) page once with the fix, the episode says when it ends, "
          "and BROKER.1 needs an oauth/token 200 (CW1-CW10)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:                                   # noqa: BLE001
        print(f"\nRED — the gate could not run: {type(exc).__name__}: {exc}")
        sys.exit(1)
