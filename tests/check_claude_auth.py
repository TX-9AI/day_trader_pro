#!/usr/bin/env python3
"""
day_trader_pro/tests/check_claude_auth.py  v1.0
v1.0  2026-11-30  dtp r590 / AUTH.1 — tools/claude_auth.sh: control's unattended claude jobs (the Saturday brief and
      its watchdog / canary, the daily recap, the nightly review) start claude with the long-lived OAuth token, fetched
      from SSM at run time, in the claude child's environment only; a failed fetch is the stored login, never a
      failed job. Every check drives the helper in bash with a stub aws and a stub claude (tests/claude_auth_fx.py); no
      check reads SSM or sees a real token. BORN RED on dtp bc650c1 (r589): no tools/claude_auth.sh.
  C1  a good fetch: CLAUDE_AUTH_SOURCE oauth_token; the claude child run through claude_auth_run gets exactly the
      token (sha), a plain child after the fetch and a child after claude_auth_forget get none; ONE log line
      "auth=oauth_token" naming the parameter; the stub aws was asked for exactly --region us-east-2 --name
      /otv/control/claude_oauth_token --with-decryption --query Parameter.Value --output text
  C2  the stored value wrapped over two lines with an indent (as stored 2026-11-30) is joined: the child gets the
      whole token, the log says the whitespace was removed
  C3  every failed fetch - aws rc 255 (its stderr holding a token-shaped string), an empty value, "None", a value
      with a non-token character, no aws binary - is stored_login: prepare rc 0, the child gets no token, ONE log
      line "token fetch failed, using stored login", nothing on stdout or stderr
  C4  an injected claude binary with no CLAUDE_AUTH_AWS never fetches (the stub aws on PATH is not called: a gate
      that fakes claude never pulls the real token); the default binary name `claude` fetches through the aws on PATH
  C5  a token already in the caller's environment is unset: after a failed fetch the child gets none (the reported
      stored_login is the truth); a caller running with xtrace on shows no token on stderr (good fetch) and xtrace is
      still on after
  C6  the three wrappers source the helper and start every claude through claude_auth_run after claude_auth_prepare,
      then claude_auth_forget; none passes --bare; the helper is sourced, never executed (no shebang, no exit)
  C7  the token is in no file this check wrote (logs, args, calls) and in no captured stdout / stderr
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOLS = os.path.join(ROOT, "tools")
HELPER = os.path.join(TOOLS, "claude_auth.sh")
sys.path.insert(0, HERE)
import claude_auth_fx as FX  # noqa: E402

FAILS, RAN = [], []
TMP = tempfile.mkdtemp(prefix="check_claude_auth_")
D = os.path.join(TMP, "fx")
F = FX.fakes(D)
LOG = os.path.join(TMP, "job.log")
TEXTS = []


def ck(n, ok, msg):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg}")
    if not ok:
        FAILS.append(n)


def run(script, bin_name="claude", env_extra=None, aws=True, path_aws=False):
    """source the helper, prepare, run the stub claude through claude_auth_run; returns (rc, out, err, src)"""
    env = dict(os.environ)
    env.pop("CLAUDE_CODE_OAUTH_TOKEN", None)
    env.pop("CLAUDE_AUTH_AWS", None)
    if aws:
        env["CLAUDE_AUTH_AWS"] = F["aws"]
    if path_aws:
        env["PATH"] = D + ":" + env["PATH"]
    env.update(env_extra or {})
    body = ('. "%s" || { echo NOHELPER; exit 9; }\n' % HELPER) + script.replace("@BIN@", bin_name) \
        .replace("@LOG@", LOG).replace("@CLAUDE@", F["claude"]).replace("@PROBE@", F["probe"])
    r = subprocess.run(["bash", "-c", body], capture_output=True, text=True, env=env, timeout=60, cwd=TMP)
    TEXTS.extend([r.stdout, r.stderr])
    return r


def fresh(mode="ok"):
    FX.set_mode(D, mode)
    FX.reset(D, "aws_args", "claude_calls", "probe_calls")
    if os.path.exists(LOG):
        os.remove(LOG)


def log():
    return open(LOG).read() if os.path.exists(LOG) else ""


STD = ('claude_auth_prepare "@BIN@" "@LOG@" || echo "PREPARE_RC_NONZERO"; echo "SRC=$CLAUDE_AUTH_SOURCE"\n'
       'claude_auth_run timeout 20 "@CLAUDE@" -p "hello"\n'
       '"@PROBE@"\n'
       'claude_auth_forget\n'
       'claude_auth_run "@CLAUDE@" -p "after forget"\n')
have = os.path.isfile(HELPER)

# ── C1 ──
fresh("ok")
r = run(STD) if have else None
cl = FX.lines(D, "claude_calls")
args = FX.lines(D, "aws_args")
want_args = ("ssm get-parameter --region us-east-2 --name /otv/control/claude_oauth_token --with-decryption "
             "--query Parameter.Value --output text")
ok1 = (have and r.returncode == 0 and "SRC=oauth_token" in r.stdout and len(cl) == 2
       and cl[0] == "SET=yes SHA=" + FX.sha12(FX.TOKEN) and cl[1].startswith("SET=no ")
       and FX.lines(D, "probe_calls") == ["SET=no"] and args == [want_args]
       and log().count("claude auth: auth=oauth_token (SSM /otv/control/claude_oauth_token)") == 1
       and len(log().splitlines()) == 1)
ck("C1", ok1, "good fetch: oauth_token, the claude child alone gets the token (calls %s, probe %s), one log line, "
   "aws args %s" % (cl, FX.lines(D, "probe_calls"), "exact" if args == [want_args] else args))

# ── C2 ──
fresh("wrapped")
r = run(STD) if have else None
cl = FX.lines(D, "claude_calls")
ck("C2", have and "SRC=oauth_token" in r.stdout and cl[:1] == ["SET=yes SHA=" + FX.sha12(FX.TOKEN)]
   and "whitespace in the stored value removed" in log(),
   "a value wrapped over two lines with an indent is joined to the whole token (calls %s)" % cl[:1])

# ── C3 ──
res3 = {}
for mode in ("fail", "empty", "none", "junk", "nobin"):
    fresh("ok" if mode == "nobin" else mode)
    if not have:
        res3[mode] = False
        continue
    r = run(STD, env_extra={"CLAUDE_AUTH_AWS": os.path.join(D, "no_such_aws")} if mode == "nobin" else None)
    cl = FX.lines(D, "claude_calls")
    res3[mode] = (r.returncode == 0 and r.stdout.strip() == "SRC=stored_login" and r.stderr == ""
                  and cl == ["SET=no SHA=" + FX.sha12(""), "SET=no SHA=" + FX.sha12("")]
                  and log().count("token fetch failed, using stored login") == 1 and len(log().splitlines()) == 1)
ck("C3", all(res3.values()), "every failed fetch is the stored login, rc 0, no token, one log line, quiet: %s" % res3)

# ── C4 ──
fresh("ok")
r4a = run(STD, bin_name="/opt/fake/claude", aws=False, path_aws=True) if have else None
a4 = FX.lines(D, "aws_args")
c4a = FX.lines(D, "claude_calls")
inj = (have and "SRC=stored_login" in r4a.stdout and a4 == [] and c4a[:1] == ["SET=no SHA=" + FX.sha12("")]
       and "an injected claude binary; no token fetch" in log())
fresh("ok")
r4b = run(STD, bin_name="claude", aws=False, path_aws=True) if have else None
dflt = (have and "SRC=oauth_token" in r4b.stdout and FX.lines(D, "aws_args") == [want_args]
        and FX.lines(D, "claude_calls")[:1] == ["SET=yes SHA=" + FX.sha12(FX.TOKEN)])
ck("C4", inj and dflt, "an injected binary never fetches (aws calls %d); `claude` fetches through the aws on PATH (%s)"
   % (len(a4), dflt))

# ── C5 ──
fresh("fail")
r5a = run(STD, env_extra={"CLAUDE_CODE_OAUTH_TOKEN": FX.TOKEN[::-1]}) if have else None
c5a = FX.lines(D, "claude_calls")
inherit = have and c5a[:1] == ["SET=no SHA=" + FX.sha12("")] and "SRC=stored_login" in r5a.stdout
fresh("ok")
r5b = run("set -x\n" + STD + 'case $- in *x*) echo XTRACE_STILL_ON ;; esac\n') if have else None
xt = (have and r5b.returncode == 0 and FX.TOKEN not in r5b.stderr and FX.PIECE not in r5b.stderr
      and "XTRACE_STILL_ON" in r5b.stdout and FX.lines(D, "claude_calls")[:1] == ["SET=yes SHA=" + FX.sha12(FX.TOKEN)])
ck("C5", inherit and xt, "an inherited token is dropped on a failed fetch (%s); xtrace shows no token and is restored "
   "(%s)" % (inherit, xt))

# ── C6 ──
src = {n: open(os.path.join(TOOLS, n), encoding="utf-8").read() for n in ("saturday_brief.sh", "daily_recap.sh",
                                                                          "nightly_review.sh")}
per = {}
for n, t in src.items():
    code = "\n".join(l for l in t.splitlines() if not l.lstrip().startswith("#"))
    starts = [l for l in code.splitlines() if re.search(r'"\$CLAUDE_BIN" -p', l)]
    per[n] = (bool(re.search(r'^\. "\$(HERE|\(dirname "\$\(readlink -f "\$0"\)"\))/claude_auth\.sh"', code, re.M))
              and len(starts) >= 1 and all("claude_auth_run " in l for l in starts)
              and code.count("claude_auth_prepare \"$CLAUDE_BIN\" \"$LOG\"") == len(starts)
              and code.count("claude_auth_forget") >= len(starts) + 1 and "--bare" not in code)
hs = open(HELPER, encoding="utf-8").read() if have else ""
hcode = "\n".join(l for l in hs.splitlines() if not l.lstrip().startswith("#"))
helper_ok = (have and not hs.startswith("#!") and not re.search(r"^\s*exit\b", hcode, re.M) and "--bare" not in hcode
             and not re.search(r"echo[^\n]*\$_?CLAUDE_AUTH_TOK|echo[^\n]*\$_tok", hcode)
             and "set -x" not in hcode.replace("&& set -x", ""))
ck("C6", all(per.values()) and helper_ok, "wrappers source the helper and start claude only through it: %s; helper "
   "sourced-only, no --bare, never echoes the token: %s" % (per, helper_ok))

# ── C7 ──
bad = FX.leaks([TMP], TEXTS)
ck("C7", have and not bad, "the token is in no written file and no captured output (%s)" % (bad[:3] or "none"))

shutil.rmtree(TMP, ignore_errors=True)
print()
if FAILS:
    print(f"RED — {len(FAILS)} of {len(RAN)} check(s) failed: {' '.join(FAILS)}")
    sys.exit(1)
print(f"GREEN — {len(RAN)} checks")
