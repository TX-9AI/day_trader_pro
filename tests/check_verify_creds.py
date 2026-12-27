#!/usr/bin/env python3
"""
day_trader_pro/tests/check_verify_creds.py  v1.0
v1.0  2026-12-26  dtp r627 (VER.2) — devtools item 63 (rotate_tokens --verify) proves what the bots use: the bot's
      own token exchange with the running bot's credentials, and the bot's own latest oauth/token status.

WHY. 2026-12-23 the broker reset the OAuth app's client secret. From 11:10 ET every box's bot logged
POST /oauth/token -> 400 invalid_grant ("Client secret mismatch", then "Grant deactivated") until the 12:53
rotation, and item 63 said TASTYTRADE: SUCCESS. On the boxes' tastytrade 13.x SDK, Session(secret, token) sends
nothing (the exchange is lazy) and Account.get is a coroutine: verify_creds_remote v1.1 called it bare, got an
unawaited coroutine, and `getattr(account, "account_number", None) or acct` compared the unit's number with itself.
It passed with any strings. The fake SDK below behaves like 13.x: lazy Session, async refresh, async Account.get.

  VC1  the 12-23 trap: a refused exchange (400 invalid_grant, Grant deactivated) -> TASTYTRADE FAIL, says REFUSED
  VC2  an accepted exchange -> SUCCESS; refresh(force=True) ran BEFORE Account.get, with the bot's secret + token,
       and Account.get was awaited (the broker's account_number checked, not the unit's)
  VC3  the broker returns no account number -> FAIL (no fallback to the unit's value)
  VC4  the credentials are the RUNNING bot's (/proc environ) over the unit; a unit that differs says "restart
       pending" (FAIL); the bot not running -> the unit, said so
  VC5  BOTLOG grades the latest oauth/token status since the current bot start: 200 PASS; 400/401 FAIL refused;
       503 FAIL unproven; nothing since the start, no start line, no bot.log, bot not running -> FAIL;
       bot.log.1 is read before bot.log
  VC6  main(): BOTLOG runs with the TT group (and --skip-tt drops both); VERIFY: SUCCESS needs BOTLOG;
       --botlog-wait polls until the first exchange after a start, then stops
  VC7  no secret, token or account number ever reaches a verdict, even when the broker's error text carries one
  VC8  rotate_tokens: the post-push verify of a TT rotation passes --botlog-wait and a longer ssh budget; the
       standalone verify (item 63) passes neither; a box passes only on "VERIFY: SUCCESS"
  VC9  stamps are said in ET (bot.log writes UTC); the BOTLOG detail carries only stamps, codes and counts
"""
import asyncio
import importlib.util
import io
import os
import sys
import tempfile
import types
from contextlib import redirect_stdout

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
FAILS = []
SECRET = "csSECRETvalue0000111122223333"
TOKEN = "rtTOKENvalue4444555566667777"
ACCT = "5WZ98761"
UNIT_SECRET = "csOLDunitVALUE99998888"


def check(name, ok, detail=""):
    print("  {:<4} {}  {}".format(name, "PASS" if ok else "FAIL", str(detail)[:230]))
    if not ok:
        FAILS.append(name)


def load():
    spec = importlib.util.spec_from_file_location("vcr_" + str(len(FAILS)) + str(id(object())),
                                                  os.path.join(REPO, "verify_creds_remote.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class FakeErr(Exception):
    pass


def fake_sdk(refuse=False, acct_back=ACCT, calls=None):
    """A tastytrade 13.x look-alike: Session sends nothing on construction; refresh and Account.get are async."""
    calls = calls if calls is not None else []
    mod = types.ModuleType("tastytrade")

    class Session:
        def __init__(self, secret, token, **kw):
            calls.append(("init", secret, token))
            self.session_expiration = 0.0

        async def refresh(self, force=False):
            calls.append(("refresh", force))
            if refuse:
                raise FakeErr("Couldn't parse response: {'error_code': 'invalid_grant', 'error_description': "
                              "'Grant deactivated', 'echo': '%s %s %s'}" % (SECRET, TOKEN, ACCT))
            self.session_expiration = 9e12

    class Account:
        def __init__(self, n):
            if n is not None:
                self.account_number = n

        @classmethod
        async def get(cls, session, number):
            calls.append(("account", number, session.session_expiration > 0))
            return cls(acct_back)

    mod.Session, mod.Account = Session, Account
    sys.modules["tastytrade"] = mod
    return calls


def wire(m, proc=None, unit=None, pid="4242"):
    """Credentials: the running bot's /proc env, the unit, and the parent's _env (so v1.1 gets values too)."""
    proc = {"TT_CLIENT_SECRET": SECRET, "TT_REFRESH_TOKEN": TOKEN, "TT_ACCOUNT_NUMBER": ACCT} if proc is None else proc
    unit = dict(proc) if unit is None else unit
    m._env = lambda v: unit.get(v)
    if hasattr(m, "_bot_pid"):
        m._bot_pid = lambda: pid
        m._proc_env = lambda p: dict(proc) if p else {}
        m._unit_env = lambda v: unit.get(v)


def tt(m):
    try:
        return m.check_tastytrade()
    except Exception as e:                                   # noqa: BLE001
        return False, "crashed: %s" % type(e).__name__


L_START = "2026-12-23 14:29:41 [INFO ] __main__: Service mode: LIVE | QQQ | risk=$1050/trade\n"
L_START2 = "2026-12-23 17:54:05 [INFO ] __main__: Service mode: LIVE | QQQ | risk=$1050/trade\n"
L_SESS = "2026-12-23 14:29:41 [INFO ] data.tasty_client: TastyTrade session established\n"


def tok(stamp, code, words="OK"):
    return ('%s [INFO ] httpx2: HTTP Request: POST https://api.tastyworks.com/oauth/token "HTTP/1.1 %d %s"\n'
            % (stamp, code, words))


def botlog(m, files, running=True):
    """files: {name: text}; writes them to a scratch dir as BOT_LOG(.1); returns check_botlog()."""
    d = tempfile.mkdtemp()
    try:
        for name, text in files.items():
            with open(os.path.join(d, name), "w") as fh:
                fh.write(text)
        m.BOT_LOG = os.path.join(d, "bot.log")
        m._bot_pid = (lambda: "4242") if running else (lambda: None)
        return m.check_botlog(0)
    except Exception as e:                                   # noqa: BLE001
        return False, "crashed: %s %s" % (type(e).__name__, e)
    finally:
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
        os.rmdir(d)


def main():
    print("check_verify_creds")
    m = load()
    verdicts = []

    # VC1 - the 12-23 trap
    calls = fake_sdk(refuse=True)
    wire(m)
    ok, d = tt(m)
    verdicts.append(d)
    check("VC1", (not ok) and "REFUSED" in d and "invalid_grant" in d and "Grant deactivated" in d, d)

    # VC2 - accepted; refresh forced, before the awaited Account.get, with the bot's values
    calls = fake_sdk()
    wire(m)
    ok, d = tt(m)
    verdicts.append(d)
    order = [c[0] for c in calls]
    acct_call = [c for c in calls if c[0] == "account"]
    check("VC2", ok and ("init", SECRET, TOKEN) in calls and ("refresh", True) in calls
          and order.index("refresh") < order.index("account") and acct_call and acct_call[0][2] is True
          and "oauth/token" in d, "%s calls=%s" % (d, order))

    # VC3 - no account number back -> no fallback
    fake_sdk(acct_back=None)
    wire(m)
    ok, d = tt(m)
    verdicts.append(d)
    fake_sdk(acct_back="5WZ00000")
    wire(m)
    ok2, d2 = tt(m)
    verdicts.append(d2)
    check("VC3", (not ok) and (not ok2) and "mismatch" in d2, "%s | %s" % (d, d2))

    # VC4 - the running bot's credentials win; unit drift says restart pending; bot down -> the unit
    calls = fake_sdk()
    wire(m, unit={"TT_CLIENT_SECRET": UNIT_SECRET, "TT_REFRESH_TOKEN": TOKEN, "TT_ACCOUNT_NUMBER": ACCT})
    ok_a, d_a = tt(m)
    used_a = [c for c in calls if c[0] == "init"]
    calls = fake_sdk()
    wire(m, unit={"TT_CLIENT_SECRET": UNIT_SECRET, "TT_REFRESH_TOKEN": TOKEN, "TT_ACCOUNT_NUMBER": ACCT}, pid=None)
    ok_b, d_b = tt(m)
    used_b = [c for c in calls if c[0] == "init"]
    calls = fake_sdk()
    wire(m)
    ok_c, d_c = tt(m)
    verdicts += [d_a, d_b, d_c]
    check("VC4", used_a == [("init", SECRET, TOKEN)] and (not ok_a) and "restart pending" in d_a
          and "running bot" in d_a and used_b == [("init", UNIT_SECRET, TOKEN)] and "not running" in d_b
          and ok_c and "running bot" in d_c, "%s | %s | %s" % (d_a, d_b, d_c))

    # VC5 - BOTLOG
    base = L_START + L_SESS + tok("2026-12-23 14:29:42", 200) + tok("2026-12-23 15:50:04", 200)
    r_ok = botlog(m, {"bot.log": base})
    r_400 = botlog(m, {"bot.log": base + tok("2026-12-23 16:10:03", 400, "Bad Request")})
    r_401 = botlog(m, {"bot.log": base + tok("2026-12-23 16:10:03", 401, "Unauthorized")})
    r_503 = botlog(m, {"bot.log": base + tok("2026-12-23 16:10:03", 503, "Service Unavailable")})
    r_restart_ok = botlog(m, {"bot.log": base + tok("2026-12-23 16:10:03", 400) + L_START2
                              + tok("2026-12-23 17:54:06", 200)})
    r_restart_none = botlog(m, {"bot.log": base + L_START2 + L_SESS})
    r_nostart = botlog(m, {"bot.log": tok("2026-12-23 14:29:42", 200)})
    r_nolog = botlog(m, {})
    r_down = botlog(m, {"bot.log": base}, running=False)
    r_rolled = botlog(m, {"bot.log.1": L_START + tok("2026-12-23 14:29:42", 200),
                          "bot.log": tok("2026-12-23 16:10:03", 400)})
    verdicts += [x[1] for x in (r_ok, r_400, r_401, r_503, r_restart_ok, r_restart_none, r_nostart, r_nolog,
                                r_down, r_rolled)]
    check("VC5", r_ok[0] and (not r_400[0]) and "REFUSED" in r_400[1] and (not r_401[0]) and "REFUSED" in r_401[1]
          and (not r_503[0]) and "unproven" in r_503[1] and r_restart_ok[0] and (not r_restart_none[0])
          and "unproven" in r_restart_none[1] and (not r_nostart[0]) and (not r_nolog[0])
          and (not r_down[0]) and "not running" in r_down[1] and (not r_rolled[0]) and "REFUSED" in r_rolled[1],
          " | ".join(str(x) for x in (r_ok, r_400, r_503, r_restart_none, r_rolled)))

    # VC6 - main() wiring and --botlog-wait
    m6 = load()
    fake_sdk()
    wire(m6)
    m6.check_telegram = lambda: (True, "t")
    m6.check_github = lambda: (True, "g")
    seen = {}
    m6.check_botlog = lambda wait_s=0, **k: (seen.setdefault("wait", wait_s), (False, "latest oauth/token 400"))[1]
    out = io.StringIO()
    try:
        with redirect_stdout(out):
            rc = m6.main(["--botlog-wait", "7"])
    except SystemExit as e:                                  # v1.1 has no --botlog-wait
        rc = "exit %s" % e.code
    txt = out.getvalue()
    out2 = io.StringIO()
    with redirect_stdout(out2):
        m6.main(["--skip-tt"])
    txt2 = out2.getvalue()
    # polling: no exchange on poll 1, one on poll 2
    m7 = load()
    d7 = tempfile.mkdtemp()
    m7.BOT_LOG = os.path.join(d7, "bot.log")
    open(m7.BOT_LOG, "w").write(L_START + L_SESS)
    m7._bot_pid = lambda: "4242"
    sleeps = []
    t = [0.0]

    def fsleep(s):
        sleeps.append(s)
        t[0] += s
        open(m7.BOT_LOG, "a").write(tok("2026-12-23 14:29:50", 200))
    try:
        ok7, d7v = m7.check_botlog(30, sleep_fn=fsleep, clock=lambda: t[0])
    except Exception as e:                                   # noqa: BLE001
        ok7, d7v = False, "crashed %s" % type(e).__name__
    os.remove(m7.BOT_LOG)
    os.rmdir(d7)
    check("VC6", rc == 1 and "BOTLOG: FAIL" in txt and "VERIFY: FAIL" in txt and seen.get("wait") == 7
          and "BOTLOG" not in txt2 and "TASTYTRADE" not in txt2 and ok7 and len(sleeps) == 1,
          "rc=%s wait=%s sleeps=%s %s" % (rc, seen.get("wait"), sleeps, d7v))

    # VC7 - nothing secret in any verdict
    leaks = [v for v in verdicts if any(x in str(v) for x in (SECRET, TOKEN, ACCT, UNIT_SECRET, SECRET[-8:],
                                                              TOKEN[-8:]))]
    check("VC7", not leaks, "%d verdict(s) carried a secret / token / full account number" % len(leaks))

    # VC8 - rotate_tokens wiring
    sys.modules.setdefault("tastytrade", types.ModuleType("tastytrade"))
    try:
        import rotate_tokens as rt
        f_push = rt._verify_flags_for(["TT_CLIENT_SECRET"])
        f_tg = rt._verify_flags_for(["TELEGRAM_TOKEN"])
        f_alone = rt._verify_flags_for(None)
        budgets = []
        rt.ssh_util = types.SimpleNamespace(ssh_run=lambda ip, cmd, timeout=None: (budgets.append(timeout), (0, "", ""))[1])
        rt.verify_box("QQQ", "10.0.0.1", "eA==", f_push)
        rt.verify_box("QQQ", "10.0.0.1", "eA==", f_alone)
        res = {"QQQ": (0, "  BOTLOG: FAIL - x\nVERIFY: FAIL", ""), "SPX": (0, "VERIFY: SUCCESS", "")}
        rt.verify_box = lambda s, ip, b, f: res[s]
        o8 = io.StringIO()
        with redirect_stdout(o8):
            rc8 = rt.run_verify([("QQQ", "1", "running"), ("SPX", "2", "running")], [], "eA==")
        ok8 = ("--botlog-wait" in f_push and "--botlog-wait" not in f_tg and f_alone == []
               and budgets[0] > budgets[1] and rc8 == 1 and "1 SUCCESS, 1 FAIL" in o8.getvalue())
        d8 = "push=%s tg=%s alone=%s budgets=%s rc=%s" % (f_push, f_tg, f_alone, budgets, rc8)
    except Exception as e:                                   # noqa: BLE001
        ok8, d8 = False, "crashed: %s %s" % (type(e).__name__, e)
    check("VC8", ok8, d8)

    # VC9 - ET stamps, only stamps / codes / counts in BOTLOG
    noisy = L_START + tok("2026-12-23 14:29:42", 200) + (
        '2026-12-23 16:10:03 [INFO ] httpx2: HTTP Request: POST https://api.tastyworks.com/oauth/token '
        '"HTTP/1.1 400 Bad Request" %s %s\n' % (SECRET, ACCT))
    r9 = botlog(m, {"bot.log": noisy})
    check("VC9", "11:10:03 ET" in r9[1] and "09:29:42 ET" in r9[1] and SECRET not in r9[1] and ACCT not in r9[1]
          and "https" not in r9[1], r9[1])

    sys.modules.pop("tastytrade", None)
    print("")
    if FAILS:
        print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
        return 1
    print("GREEN — item 63 makes the bot's token exchange with the running bot's credentials and reads the bot's "
          "own latest oauth/token status (9 checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
