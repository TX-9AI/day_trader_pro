#!/usr/bin/env python3
"""
day_trader_pro/tests/check_alert_investigate.py  v1.0
v1.0  2026-12-01  dtp r592 / ROUTE.3 — control's read-only investigation of a critical alert (alert_investigate.py v1.0,
      tools/alert_investigate_claude.sh v1.0). No box, no network, no real claude, no token: the probe program runs in
      a local bash against a throwaway HOME, ssh / fleet / claude are injected, the wrapper runs a fake claude.
  I1  the REAL probe command (base64 program into python3) against a throwaway trades.db: the trade by its ref (a
      closed one, then an open one), the open rows; read only (?mode=ro: the db file is unchanged); a journal that
      cannot be read is a field, not a failure
  I2  facts(): CLOSED with pnl -> not at risk; STILL OPEN -> at risk; no row; an unreadable box -> unknown, says check
  I3  scrub(): a tastytrade account number, a Telegram token, an Anthropic key, KEY=VALUE environment lines, bearer and
      password values never survive
  I4  probe_cmd(): a hostile ref is cut to hex (no quote, no shell); the program is base64 (no quoting on the line)
  I5  explain(): the prompt holds no secret from the evidence, the read is scrubbed and cut to FINDING_MAX; a raising
      claude, an empty read and the daily cap all leave the facts alone; claude_on False never calls it
  I6  run(): no address, a raising ssh, an unparsable answer -> a sentence, never an exception
  I7  the wrapper: a fake claude gets the prompt and --allowedTools Read only, its stdout is the finding, nothing is
      fetched (an injected binary, no CLAUDE_AUTH_AWS), a claude past its budget is killed (rc 124, no output)
"""
import os
import sqlite3
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import alert_investigate as A  # noqa: E402

FAILS, RAN = [], []
TMP = tempfile.mkdtemp(prefix="check_alert_investigate_")


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {'' if ok else msg}")
    if not ok:
        FAILS.append(n)


# I1 — the real probe program
home = os.path.join(TMP, "home")
os.makedirs(os.path.join(home, "options-trader"))
db = os.path.join(home, "options-trader", "trades.db")
c = sqlite3.connect(db)
c.execute("CREATE TABLE trades (trade_id TEXT, symbol TEXT, option_side TEXT, strike REAL, contracts INT, "
          "status TEXT, pnl_usd REAL, exit_reason TEXT, exit_time TEXT, paper_trade INT, live_exit_state TEXT, "
          "secret_col TEXT)")
c.execute("INSERT INTO trades VALUES ('9bc79f50-aaaa', 'CVX', 'PUT', 212.5, 8, 'closed', -8.0, "
          "'runaway_continuation', '2026-12-01T15:12:20+00:00', 0, NULL, 'x')")
c.execute("INSERT INTO trades VALUES ('77aa0001-bbbb', 'CVX', 'CALL', 215, 2, 'open', NULL, NULL, NULL, 1, NULL, 'x')")
c.commit()
c.close()
before = open(db, "rb").read()
env = dict(os.environ, HOME=home, PATH="/usr/bin:/bin:" + os.environ.get("PATH", ""))
o = subprocess.run(["bash", "-c", A.probe_cmd("9bc79f50", 1796137937)], capture_output=True, text=True, env=env)
pr = A.parse_probe(o.stdout)
o2 = subprocess.run(["bash", "-c", A.probe_cmd("77aa0001", 1796137937)], capture_output=True, text=True, env=env)
pr2 = A.parse_probe(o2.stdout)
ok1 = (pr is not None and pr["trade"] and pr["trade"][0]["status"] == "closed" and pr["trade"][0]["pnl_usd"] == -8.0
       and "secret_col" not in pr["trade"][0] and len(pr["open"]) == 1 and ("journal" in pr or "journal_error" in pr)
       and pr2 is not None and pr2["trade"][0]["status"] == "open" and open(db, "rb").read() == before)
ck("I1", ok1, "pr=%r err=%r" % (pr, o.stderr[-300:]))

# I2 — facts()
f_closed = A.facts("CVX", "9bc79f50", pr)
f_open = A.facts("CVX", "77aa0001", {"trade": [{"status": "open", "paper_trade": 0, "option_side": "PUT",
                                                "strike": 212.5, "contracts": 8}], "open": [{"trade_id": "77aa0001",
                                                                                             "paper_trade": 0}]})
f_none = A.facts("CVX", "deadbeef", {"trade": [], "open": []})
f_down = A.facts("CVX", "9bc79f50", None, "ssh rc 255")
ok2 = (f_closed[1] is False and "CLOSED" in f_closed[0] and "-$8.00" in f_closed[0] and "10:12:20 ET" in f_closed[0] and "1 open position(s) (0 LIVE)"
       in f_closed[0] and f_open[1] is True and "STILL OPEN" in f_open[0] and "no trade deadbeef" in f_none[0]
       and f_none[1] is False and f_down[1] is None and "could not be read (ssh rc 255)" in f_down[0])
ck("I2", ok2, "%r %r %r %r" % (f_closed, f_open, f_none, f_down))

# I3 — scrub()
dirty = ("account 5WX12345 and acct=5WT99999\nDTP_TELEGRAM_TOKEN=987654321:FAKEFAKEFAKEFAKEFAKEFAKE\n"
         "bot 987654321:AAbbccddeeffgghhiijjkkll in a url\nkey sk-ant-api03-abcdef_123\nAuthorization: Bearer abc.def\n"
         "password=hunter2 done\nexport AWS_SECRET_ACCESS_KEY=zzz")
clean = A.scrub(dirty)
ok3 = not any(x in clean for x in ("5WX12345", "5WT99999", "FAKEFAKE", "AAbbcc", "sk-ant-api03", "abc.def", "hunter2",
                                   "zzz", "DTP_TELEGRAM_TOKEN="))
ck("I3", ok3, repr(clean))

# I4 — probe_cmd()
cmd = A.probe_cmd("9bc'; rm -rf / #", 12)
ok4 = "rm -rf" not in cmd and cmd.endswith("python3 - '9bcf' 12") and "base64 -d" in cmd and "sqlite3" not in cmd
ck("I4", ok4, cmd[-80:])

# I5 — explain()
prompts = []
inv = A.Investigator(claude=lambda p, t: prompts.append(p) or ("CVX closed fine. Account 5WX12345. " + "x" * 3000),
                     clock=lambda: 1796137937.0)
read = inv.explain("CVX", {"text": "page 5WX12345"}, "why", "facts", {"journal": ["token=SEKRIT1 bearer QQQ"]})
inv_raise = A.Investigator(claude=lambda p, t: (_ for _ in ()).throw(RuntimeError("x")))
r_raise = inv_raise.explain("CVX", {"text": "t"}, "w", "f", {})
inv_off = A.Investigator(claude=lambda p, t: prompts.append("OFF") or "no", claude_on=False)
r_off = inv_off.explain("CVX", {"text": "t"}, "w", "f", {})
saved_cap = A.CLAUDE_MAX_DAY
A.CLAUDE_MAX_DAY = 1
inv_cap = A.Investigator(claude=lambda p, t: "read")
caps = [inv_cap.explain("CVX", {"text": "t"}, "w", "f", {}) for _ in range(3)]
A.CLAUDE_MAX_DAY = saved_cap
ok5 = (prompts and "SEKRIT1" not in prompts[0] and "5WX12345" not in prompts[0] and "5WX12345" not in read
       and len(read) <= A.FINDING_MAX and read.startswith("CVX closed fine") and r_raise == "" and r_off == ""
       and "OFF" not in prompts and caps == ["read", "", ""])
ck("I5", ok5, "read=%r raise=%r off=%r caps=%r" % (read[:60], r_raise, r_off, caps))

# I6 — run() never raises
i_noip = A.Investigator(ip_of=lambda b: None, claude_on=False)
t1, k1 = i_noip.run("CVX", {"ts": 1}, ref="9bc79f50")
i_boom = A.Investigator(ip_of=lambda b: "10.0.0.1", ssh=lambda *a, **k: (_ for _ in ()).throw(OSError("x")),
                        claude_on=False)
t2, k2 = i_boom.run("CVX", {"ts": "bad"}, ref="9bc79f50")
i_junk = A.Investigator(ip_of=lambda b: "10.0.0.1", ssh=lambda *a, **k: (255, "", "Permission denied"),
                        claude_on=False)
t3, k3 = i_junk.run("CVX", {}, ref="")
i_ok = A.Investigator(ip_of=lambda b: "10.0.0.1", ssh=lambda ip, cmd, timeout=None: (0, o.stdout, ""),
                      claude=lambda p, t: "Closed for -$8; nothing open live; no action.")
t4, k4 = i_ok.run("CVX", {"ts": 1796137937, "text": "NOT FILLED"}, ref="9bc79f50")
ok6 = ("no address" in t1 and k1 is None and "could not be read (OSError)" in t2 and "ssh rc 255" in t3
       and k4 is False and "CLOSED" in t4 and t4.endswith("no action."))
ck("I6", ok6, "%r %r %r %r" % (t1, t2, t3, t4))

# I7 — the wrapper with a fake claude
fake = os.path.join(TMP, "fakeclaude")
argf = os.path.join(TMP, "args.txt")
with open(fake, "w") as fh:
    fh.write("#!/bin/bash\nprintf '%%s\\n' \"$@\" > %s\nenv | grep -c CLAUDE_CODE_OAUTH_TOKEN >> %s\n"
             "[ -n \"$FAKE_SLEEP\" ] && sleep \"$FAKE_SLEEP\"\necho 'CVX closed; nothing at risk.'\n" % (argf, argf))
os.chmod(fake, 0o755)
pf = os.path.join(TMP, "prompt.txt")
with open(pf, "w") as fh:
    fh.write("THE PROMPT")
wenv = dict(os.environ, ALERT_INVESTIGATE_CLAUDE=fake, ALERT_INVESTIGATE_LOG=os.path.join(TMP, "inv.log"))
wenv.pop("CLAUDE_AUTH_AWS", None)
wenv.pop("CLAUDE_CODE_OAUTH_TOKEN", None)
sh = os.path.join(ROOT, "tools", "alert_investigate_claude.sh")
w1 = subprocess.run(["bash", sh, pf, "10"], capture_output=True, text=True, env=wenv)
args = open(argf).read().splitlines() if os.path.exists(argf) else []
t0 = time.time()
w2 = subprocess.run(["bash", sh, pf, "1"], capture_output=True, text=True, env=dict(wenv, FAKE_SLEEP="5"))
took = time.time() - t0
logtxt = open(os.path.join(TMP, "inv.log")).read() if os.path.exists(os.path.join(TMP, "inv.log")) else ""
ok7 = (w1.returncode == 0 and w1.stdout.strip() == "CVX closed; nothing at risk." and args[:2] == ["-p", "THE PROMPT"]
       and args[2:4] == ["--allowedTools", "Read"] and args[-1] == "0" and "auth=stored_login" in logtxt
       and w2.returncode == 124 and w2.stdout == "" and took < 4.5)
ck("I7", ok7, "rc=%r out=%r args=%r rc2=%r took=%.1f log=%r" % (w1.returncode, w1.stdout, args, w2.returncode, took,
                                                                logtxt[-200:]))

print()
import shutil  # noqa: E402
shutil.rmtree(TMP, ignore_errors=True)
if FAILS:
    print("RED — %s" % ", ".join(FAILS))
    sys.exit(1)
print("GREEN — %d checks" % len(RAN))
