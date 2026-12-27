#!/usr/bin/env python3
"""
verify_creds_remote.py — RUNS ON EACH TRADING BOX. Pushed + executed by the
control-side rotate_tokens.py (--verify, or auto after a rotation). v1.2 —
2026-12-26 (VER.2).

v1.2  2026-12-26  dtp r627 (VER.2) — THE TASTYTRADE CHECK MAKES THE BOT'S TOKEN EXCHANGE, AND A NEW BOTLOG
      CHECK READS THE BOT'S OWN LATEST oauth/token ANSWER. 2026-12-23 the broker reset the OAuth app's client
      secret; from 11:10 ET every box's bot logged POST /oauth/token -> 400 invalid_grant ("Client secret
      mismatch", then "Grant deactivated") until the 12:53 rotation, and devtools item 63 (rotate_tokens
      --verify) said TASTYTRADE: SUCCESS. Why: on the boxes' tastytrade 13.x SDK `Session(secret, token)`
      contacts nobody (session_expiration = 0; the exchange happens lazily on the first request) and
      `Account.get` is a COROUTINE: called bare it returned an unawaited coroutine, raised nothing and sent
      nothing, and `getattr(account, "account_number", None) or acct` fell back to the unit's own number, so
      the "match" compared the unit with itself. v1.1 passed with ANY strings in TT_* - it never touched the
      network (the bot fixed the same trap with sdk_result in OTV4TEST r242 B0; this script never got it).
      Now:
        TASTYTRADE  the credentials are those of the RUNNING bot process (/proc/<optionsbot MainPID>/environ,
                    read with sudo, values kept in memory), else the bot unit's Environment= lines (bot not
                    running), else the shell env - the source is named, and a unit that differs from the
                    running process says "restart pending" (values compared in memory, never printed). The
                    exchange is FORCED: Session(...).refresh(force=True) - the bot's own POST /oauth/token
                    (grant_type refresh_token, the same client secret and refresh token) - then Account.get
                    AWAITED in the same loop; PASS only when the broker returns an account object whose
                    account_number equals the unit's (no fallback to the unit's value). A refusal names only
                    fixed words (invalid_grant / invalid_client and the three known descriptions) and the HTTP
                    status, never the response text.
        BOTLOG      (runs with the TT group) reads ~/options-trader/bot.log (bot.log.1 first if present) from
                    the current bot's start (its last "Service mode: LIVE|PAPER" line) and grades the LATEST
                    POST /oauth/token status logged since then: 200 -> SUCCESS; 400 / 401 -> FAIL (credential
                    refused); any other status -> FAIL (unproven); no exchange since the start, no start line,
                    no bot.log, or the bot not running -> FAIL. Prints only stamps (ET), status codes and counts.
                    --botlog-wait S polls up to S seconds for the first exchange after a start (rotate_tokens
                    passes it to the auto-verify that follows a restart).

v1.1  2026-10-26  dtp (VER.1) — THE GITHUB CHECK KNOWS AN OTV5 BOX NEVER PUSHES. The
      operator's run at 10:20 ET on the first OTV5 paper day: 13 of 14 boxes
      "GITHUB: FAIL — GitHub vars missing" and the one SUCCESS (SOFI) was the box
      still carrying a stale GITHUB_REPO=TX-9AI/OTV4TEST and a token. An OTV5 box
      holds NO token by design (bootstrap: GITHUB_TOKEN empty unless OT_GIT_PUSH=1),
      so the check now reads the box's own origin and grades:
        no token, GITHUB_REPO absent or == origin, origin public + reachable  -> SUCCESS
        GITHUB_REPO set and != origin                                     -> FAIL (stale)
        a token on a box without OT_GIT_PUSH=1                            -> FAIL (a box never pushes)
        token + push box -> the authenticated call, as v1.0.
      Also: the Telegram probe names the box (it read only the ambient env and sent
      "creds verify — ?"), and `_env` reads quoted Environment="VAR=..." unit lines.
v1.0  2026-07-18.

WHAT IT PROVES (functional, not just "landed"):
  Landing-verification (rotate_tokens --audit) shows a var is SET with the right
  length/last-4. This goes further: it proves the landed values actually WORK,
  by exercising each credential against its real service — READ-ONLY, no trades,
  no messages that matter, nothing that can move money.

  TASTYTRADE (client_secret + refresh_token + account_number):
    v1.2: the bot's own token exchange, FORCED — Session(client_secret,
    refresh_token).refresh(force=True) is the POST /oauth/token the bot's SDK
    makes, with the client secret + refresh token the RUNNING bot holds (its
    /proc environ; else its unit) — then Account.get AWAITED. (v1.1 "mirrored"
    data/tasty_client.py but on tastytrade 13.x that pair sends nothing: the
    Session is lazy and Account.get is a coroutine — it passed with any strings.)
    PASS = the broker accepted the exchange AND returned this account number.
    No balances read: the bot never makes one.

  BOTLOG (with the TT group; v1.2):
    The bot's own latest POST /oauth/token status in bot.log since its current
    start: 200 = SUCCESS, 400/401 = FAIL (refused), anything else or nothing
    logged = FAIL (unproven). Only stamps and status codes are printed.

  TELEGRAM (token + chat_id):
    getMe (proves the bot token is live) + a single sendMessage to chat_id
    (proves the chat id is reachable). One real message: "✅ creds verify".

  GITHUB (token + repo):
    One authenticated API call to /repos/<owner>/<repo>. 200 = token valid and
    has access to the repo the box pulls from. 401/404 = dead or wrong scope.

  (Telegram/GitHub; TT reads the running bot first, v1.2.)
  Reads the vars from THIS PROCESS'S ENVIRONMENT — which systemd populates from
  the same Environment= lines the bot uses — so it tests exactly what the bot
  will get. (The service manager env is inherited when this runs under the same
  user; if a var is missing from the ambient env we read it from the unit.)

OUTPUT CONTRACT:
  Prints one line per credential group: "<GROUP>: SUCCESS" or "<GROUP>: FAIL —
  <reason>". Final line is "VERIFY: SUCCESS" iff every checked group passed,
  else "VERIFY: FAIL". Never prints a secret value. Exit 0 on all-pass, 1 on any
  fail, 2 on setup error.

  --skip-telegram / --skip-github / --skip-tt let the caller narrow the check to
  only the creds that were actually rotated.
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.request
import urllib.error

REPO_DIR = os.path.expanduser("~/options-trader")
BOT_UNIT = "/etc/systemd/system/optionsbot.service"
BOT_SERVICE = "optionsbot"                                   # v1.2 VER.2
BOT_LOG = os.path.join(REPO_DIR, "bot.log")                  # v1.2 VER.2
TT_VARS = ("TT_CLIENT_SECRET", "TT_REFRESH_TOKEN", "TT_ACCOUNT_NUMBER")
# v1.2 VER.2: the only refusal words a verdict may carry (never the response text).
_REFUSAL_WORDS = ("invalid_grant", "invalid_client", "Client secret mismatch", "Grant deactivated", "Grant revoked")


def _env(var):
    """Value from ambient env, falling back to the bot unit's Environment= line
    (so this works whether or not systemd exported it to our process).
    v1.1: the unit writes both Environment=VAR=v and Environment="VAR=v"."""
    v = os.environ.get(var)
    if v:
        return v
    return _unit_env(var)


def _unit_env(var):
    """v1.2 VER.2: the bot unit's own Environment= value for var (no ambient env), or None."""
    try:
        out = subprocess.run(
            ["sudo", "grep", "-E", f'^Environment="?{var}=', BOT_UNIT],
            capture_output=True, text=True, timeout=10).stdout.strip()
        if out:
            line = out.splitlines()[0]
            return line.split("=", 2)[2].rstrip('"') or None
    except Exception:
        pass
    return None


def _origin_repo():
    """owner/repo of the box's own checkout origin (credentials stripped), or None."""
    try:
        url = subprocess.run(["git", "-C", REPO_DIR, "remote", "get-url", "origin"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return None
    import re
    m = re.search(r"github\.com[:/]+([^/]+/[^/]+?)(?:\.git)?/?$", url)
    return m.group(1) if m else None


def _bot_pid():
    """v1.2 VER.2: the running bot's MainPID (str) or None when it is not running."""
    try:
        pid = subprocess.run(["systemctl", "show", "-p", "MainPID", "--value", BOT_SERVICE],
                             capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return None
    return pid if pid.isdigit() and pid != "0" else None


def _proc_env(pid):
    """v1.2 VER.2: {VAR: value} for TT_VARS from /proc/<pid>/environ (sudo; values stay in this process)."""
    try:
        raw = subprocess.run(["sudo", "cat", "/proc/%s/environ" % pid], capture_output=True, timeout=10).stdout
    except Exception:
        return {}
    if isinstance(raw, str):
        raw = raw.encode()
    out = {}
    for item in (raw or b"").split(b"\0"):
        k, sep, v = item.partition(b"=")
        k = k.decode("utf-8", "replace")
        if sep and k in TT_VARS and v:
            out[k] = v.decode("utf-8", "replace")
    return out


def _tt_creds():
    """v1.2 VER.2: the credentials the BOT uses -> ({var: value}, source word, note).
    The running bot process first (what it actually holds), else the bot unit, else the shell env."""
    pid = _bot_pid()
    if pid:
        penv = _proc_env(pid)
        if all(penv.get(v) for v in TT_VARS):
            unit = {v: _unit_env(v) for v in TT_VARS}
            stale = [v for v in TT_VARS if unit.get(v) and unit[v] != penv[v]]
            note = ("; the unit differs from the running bot for %s - restart pending" % ", ".join(stale)
                    if stale else "")
            return penv, "the running bot", note
    unit = {v: _unit_env(v) for v in TT_VARS}
    if all(unit.values()):
        return unit, "the bot unit" + ("" if pid else " (bot not running)"), ""
    amb = {v: os.environ.get(v) for v in TT_VARS}
    return amb, "the shell env (no bot unit values)", ""


def _refusal(e):
    """v1.2 VER.2: what a failed exchange may say - the HTTP status and fixed words only."""
    text = str(e)
    words = [w for w in _REFUSAL_WORDS if w in text]
    code = getattr(getattr(e, "response", None), "status_code", None)
    bits = [type(e).__name__] + (["HTTP %s" % code] if code else []) + words
    return ", ".join(bits)


async def _awaited(x):
    import inspect
    return (await x) if inspect.isawaitable(x) else x


def check_tastytrade():
    """v1.2 VER.2: the bot's token exchange, for real. Session(...) alone contacts nobody on tastytrade 13.x and
    Account.get is a coroutine, so v1.1 passed without a network call. Now refresh(force=True) - POST /oauth/token
    with the bot's client secret + refresh token - then Account.get awaited, in one event loop."""
    creds, source, note = _tt_creds()
    cs, rt, acct = (creds.get(v) for v in TT_VARS)
    if not (cs and rt and acct):
        return False, "TT vars missing from the running bot, its unit and the env"
    try:
        import asyncio
        from tastytrade import Session, Account
    except Exception as e:
        return False, f"tastytrade SDK import failed: {type(e).__name__}"

    async def _go():
        session = Session(cs, rt)
        try:
            refresh = getattr(session, "refresh", None)
            if refresh is None:
                raise RuntimeError("SDK Session has no refresh() - the exchange cannot be forced")
            try:
                r = refresh(force=True)
            except TypeError:
                r = refresh()
            try:
                await _awaited(r)
            except Exception as e:
                return "exchange", e
            try:
                account = await _awaited(Account.get(session, acct))
            except Exception as e:
                return "account", e
            return "ok", account
        finally:
            client = getattr(session, "_client", None)
            try:
                if client is not None and hasattr(client, "aclose"):
                    await client.aclose()
            except Exception:
                pass

    try:
        stage, val = asyncio.run(_go())
    except Exception as e:
        return False, f"token exchange could not run: {_refusal(e)} (creds from {source})"
    if stage == "exchange":
        return False, (f"token exchange REFUSED - POST /oauth/token: {_refusal(val)} "
                       f"(creds from {source}{note})")
    if stage == "account":
        return False, (f"token exchange OK but account {acct[-4:]} fetch failed: {_refusal(val)} "
                       f"(creds from {source}{note})")
    got = getattr(val, "account_number", None)
    if not got:
        return False, f"the broker returned no account number - not proven (creds from {source}{note})"
    if str(got) != str(acct):
        return False, f"account mismatch: unit={acct[-4:]} broker={str(got)[-4:]}"
    return (not note), (f"token exchange (POST /oauth/token) + account fetch OK, acct …{acct[-4:]} "
                        f"(creds from {source}{note})")


# v1.2 VER.2 — the bot's own word: the latest oauth/token status in bot.log since the current bot started.
import re as _re
_START = _re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\S* .*?: Service mode: (LIVE|PAPER)\b")
_TOKEN = _re.compile(r'^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\S* .*POST \S*/oauth/token "HTTP/[0-9.]+ (\d{3})')


def botlog_token_state(paths):
    """-> {mode, started, n, last_status, last_at, last_ok_at, refused} for the LAST bot start found across `paths`
    (oldest first). Only stamps, codes and counts. A missing file is skipped; none readable -> state "nolog"."""
    b = {"state": "nolog", "mode": None, "started": None, "n": 0, "last_status": None, "last_at": None,
         "last_ok_at": None, "refused": 0}
    for path in paths:
        if not os.path.exists(path):
            continue
        if b["state"] == "nolog":
            b["state"] = "nostart"
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                for ln in fh:
                    m = _START.match(ln)
                    if m:
                        b.update(state="started", mode=m.group(2), started=m.group(1), n=0, last_status=None,
                                 last_at=None, last_ok_at=None, refused=0)
                        continue
                    if b["started"] is None or "oauth/token" not in ln:
                        continue
                    t = _TOKEN.match(ln)
                    if t:
                        code = int(t.group(2))
                        b["n"] += 1
                        b["last_status"], b["last_at"] = code, t.group(1)
                        if code == 200:
                            b["last_ok_at"] = t.group(1)
                        elif code in (400, 401):
                            b["refused"] += 1
        except Exception:
            b["state"] = "unreadable"
    return b


def _et(stamp):
    """bot.log stamps are UTC; say them in ET (HH:MM:SS ET), else as UTC."""
    if not stamp:
        return "?"
    try:
        import datetime as _d
        from zoneinfo import ZoneInfo
        t = _d.datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S").replace(tzinfo=_d.timezone.utc)
        return t.astimezone(ZoneInfo("America/New_York")).strftime("%H:%M:%S ET")
    except Exception:
        return stamp[11:19] + " UTC"


def botlog_verdict(b, running=True):
    """-> (ok, detail). PASS only on a 200 as the latest oauth/token status since the current bot started."""
    if not running:
        return False, "the bot is not running - no live token to prove"
    st = b.get("state")
    if st == "nolog":
        return False, "no bot.log"
    if st == "unreadable":
        return False, "bot.log unreadable"
    if st == "nostart" or not b.get("started"):
        return False, "no bot start line in bot.log - the current bot's token is unproven"
    since = "since the bot started %s" % _et(b["started"])
    code = b.get("last_status")
    if code is None:
        return False, "no oauth/token exchange logged %s - unproven" % since
    tail = "%d exchange(s), %d refused, %s" % (b["n"], b["refused"], since)
    if code == 200:
        return True, "latest oauth/token 200 at %s (%s)" % (_et(b["last_at"]), tail)
    last_ok = ("last 200 at %s" % _et(b["last_ok_at"])) if b.get("last_ok_at") else "no 200"
    if code in (400, 401):
        return False, "latest oauth/token %d at %s - the broker REFUSED the bot's credential (%s; %s)" % (
            code, _et(b["last_at"]), last_ok, tail)
    return False, "latest oauth/token %d at %s - unproven (%s; %s)" % (code, _et(b["last_at"]), last_ok, tail)


def check_botlog(wait_s=0, sleep_fn=None, clock=None):
    """v1.2 VER.2: the bot's own latest token answer. wait_s > 0 polls (every 5 s) for the first exchange after a
    start - the auto-verify that follows a rotation's restart."""
    import time as _t
    sleep_fn = sleep_fn or _t.sleep
    clock = clock or _t.monotonic
    paths = [BOT_LOG + ".1", BOT_LOG]
    deadline = clock() + max(0, wait_s)
    while True:
        b = botlog_token_state(paths)
        running = _bot_pid() is not None
        if b.get("last_status") is not None or not running or clock() >= deadline:
            return botlog_verdict(b, running)
        sleep_fn(5)


def check_telegram():
    token = _env("TELEGRAM_TOKEN")
    chat = _env("TELEGRAM_CHAT_ID")
    if not (token and chat):
        return False, "Telegram vars missing"
    # getMe — token liveness
    try:
        with urllib.request.urlopen(
                f"https://api.telegram.org/bot{token}/getMe", timeout=15) as r:
            if json.loads(r.read()).get("ok") is not True:
                return False, "getMe not ok (bad token)"
    except urllib.error.HTTPError as e:
        return False, f"getMe HTTP {e.code} (bad token)"
    except Exception as e:
        return False, f"getMe failed: {type(e).__name__}"
    # sendMessage — chat_id reachability
    try:
        data = urllib.parse.urlencode({
            "chat_id": chat,
            "text": f"✅ creds verify — {_env('OT_INSTRUMENT') or '?'}",
        }).encode()
        with urllib.request.urlopen(
                f"https://api.telegram.org/bot{token}/sendMessage",
                data=data, timeout=15) as r:
            if json.loads(r.read()).get("ok") is not True:
                return False, "sendMessage not ok (bad chat_id)"
    except urllib.error.HTTPError as e:
        return False, f"sendMessage HTTP {e.code} (chat_id?)"
    except Exception as e:
        return False, f"sendMessage failed: {type(e).__name__}"
    return True, "getMe + sendMessage OK"


def check_github():
    token = _env("GITHUB_TOKEN")
    repo = _env("GITHUB_REPO")   # "owner/repo"
    origin = _origin_repo()
    if not origin:
        return False, "origin is not a github.com repo (or unreadable)"
    if repo and repo.lower() != origin.lower():
        return False, f"GITHUB_REPO {repo} != origin {origin} (stale)"
    if token and _env("OT_GIT_PUSH") != "1":
        return False, f"a GitHub token is stored on a pull-only box (OT_GIT_PUSH != 1); origin {origin}"
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "vertigo-creds-verify"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"https://api.github.com/repos/{origin}", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            body = json.loads(r.read())
            if body.get("full_name", "").lower() != origin.lower():
                return True, f"reachable (GitHub names it {body.get('full_name')})"
            if token:
                return True, f"repo {origin} reachable (push box, token valid)"
            return True, f"pull-only, no token (by design); origin {origin} reachable"
    except urllib.error.HTTPError as e:
        if e.code == 401:
            return False, "401 — token invalid/expired"
        if e.code == 404:
            return False, (f"404 — {origin} not reachable"
                           + ("" if token else " without a token (private?)"))
        return False, f"HTTP {e.code}"
    except Exception as e:
        return False, f"request failed: {type(e).__name__}"


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-tt", action="store_true")
    ap.add_argument("--skip-telegram", action="store_true")
    ap.add_argument("--skip-github", action="store_true")
    ap.add_argument("--botlog-wait", type=int, default=0,
                    help="v1.2: seconds to wait for the bot's first oauth/token line after a start")
    args = ap.parse_args(argv)

    checks = []
    if not args.skip_tt:
        checks.append(("TASTYTRADE", check_tastytrade))
        checks.append(("BOTLOG", lambda: check_botlog(args.botlog_wait)))      # v1.2 VER.2
    if not args.skip_telegram:
        checks.append(("TELEGRAM", check_telegram))
    if not args.skip_github:
        checks.append(("GITHUB", check_github))

    if not checks:
        print("VERIFY: SUCCESS (nothing to check)")
        return 0

    all_ok = True
    for name, fn in checks:
        try:
            ok, detail = fn()
        except Exception as e:  # noqa: BLE001 — a check must never crash the run
            ok, detail = False, f"unexpected: {type(e).__name__}"
        print(f"  {name}: {'SUCCESS' if ok else 'FAIL'} — {detail}")
        all_ok = all_ok and ok

    print(f"VERIFY: {'SUCCESS' if all_ok else 'FAIL'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    # urllib.parse used in telegram check
    import urllib.parse  # noqa: E402
    sys.exit(main(sys.argv[1:]))
