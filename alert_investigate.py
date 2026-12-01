#!/usr/bin/env python3
"""
day_trader_pro/alert_investigate.py — v1.0
v1.0  2026-12-01  dtp r592 / ROUTE.3 — CONTROL INVESTIGATES A CRITICAL ALERT, READ ONLY, AND ANSWERS IT.
      The operator, 2026-12-01: "I want them triaged, bundled & or investigated"; "the emergency ones should come to us
      both at the same so if anything happens to you (AWS problem, etc) I won't be left in the dark. But if you're up,
      I'll be waiting for your response to any critical alerts I receive directly from the bots".
      alert_router.py v0.5.0 starts one Investigation per critical alert (and per retried live close that did not
      resolve inside its window) on a daemon thread; the page itself never waits for it. Two steps, both bounded:
        1. probe(): ONE ssh to the box (fleet address, ssh_util.ssh_run, PROBE_TIMEOUT_S) running PROBE_PY, which
           reads ~/options-trader/trades.db with ?mode=ro (the trade by its 8-character ref, the box's open rows) and
           the optionsbot journal from 90 s before to 60 s after the alert (last JOURNAL_LINES lines). Nothing is
           written on the box; secrets are redacted on the box and again here. facts() turns it into one plain
           paragraph (closed / STILL OPEN / no row; how many open positions the bot holds).
        2. explain(): when CLAUDE_ON, a headless `claude -p` through tools/alert_investigate_claude.sh (which starts
           claude through tools/claude_auth.sh: the OAuth token goes to the claude child only), with the redacted
           evidence in the prompt, no write / shell / web tool (--allowedTools Read, an empty scratch cwd), a hard
           CLAUDE_TIMEOUT_S, at most CLAUDE_MAX_DAY a day. It writes 2-4 sentences: what happened, is money at risk,
           is anything still open, what the operator should do. Its output is scrubbed (account numbers, KEY=VALUE
           lines, tokens) and cut to FINDING_MAX chars; anything empty or failed leaves the facts alone.
      A failure anywhere is a sentence in the finding ("the box could not be read: ..."), never an exception, and never
      delays the page: the router sends the page first and the finding after (it acks "Control has it" first when the
      finding is slow, and gives up at its own budget).
"""
import base64
import os
import re
import subprocess
import tempfile
import threading
import time

__version__ = "1.0"

HERE = os.path.dirname(os.path.abspath(__file__))
PROBE_TIMEOUT_S = 30           # the one ssh read (connect + command)
CLAUDE_TIMEOUT_S = 60          # the headless read; the router's whole budget is INVESTIGATE_BUDGET_S (100 s)
CLAUDE_ON = True               # the plain-English read after the facts (a failure falls back to the facts)
CLAUDE_MAX_DAY = 20            # headless reads a day (quota; criticals are rare)
JOURNAL_LINES = 40
FINDING_MAX = 900
CLAUDE_SCRIPT = os.path.join(HERE, "tools", "alert_investigate_claude.sh")

# Run on the box as `python3 - REF TS` (stdin = this program, base64 over ssh: no quoting). Read only.
PROBE_PY = r'''
import json, os, re, sqlite3, subprocess, sys
ref, ts = (sys.argv[1] if len(sys.argv) > 1 else ""), float(sys.argv[2] if len(sys.argv) > 2 else 0)
RED = [(re.compile(r"(bearer)\s+\S+", re.I), r"\1 [REDACTED]"),
       (re.compile(r"((token|secret|passw(or)?d|api[_-]?key|authorization|credential)[A-Za-z_]*\s*[=:]\s*)(?!bearer\b)[^\s,;]+", re.I), r"\1[REDACTED]"),
       (re.compile(r"\b[0-9][A-Z]{2}[0-9]{5}\b"), "[ACCT]"),
       (re.compile(r"(account(?:[ _-]?(?:number|no|id))?\s*[=:#]?\s*)[A-Z0-9]{6,}", re.I), r"\1[ACCT]")]
def red(s):
    for rx, to in RED:
        s = rx.sub(to, s)
    return s
out = {"ref": ref}
KEEP = ("trade_id", "symbol", "strategy", "option_side", "strike", "contracts", "entry_premium", "exit_premium",
        "pnl_usd", "status", "exit_reason", "entry_time", "exit_time", "paper_trade", "live_exit_state", "order_id",
        "exit_order_id", "exit_fill_ts")
try:
    c = sqlite3.connect("file:" + os.path.expanduser("~/options-trader/trades.db") + "?mode=ro", uri=True, timeout=5)
    c.row_factory = sqlite3.Row
    if ref:
        rows = c.execute("select * from trades where trade_id like ? order by rowid desc limit 2", (ref + "%",)).fetchall()
        out["trade"] = [{k: r[k] for k in r.keys() if k in KEEP} for r in rows]
    op = c.execute("select * from trades where status='open'").fetchall()
    out["open"] = [{k: r[k] for k in r.keys() if k in ("trade_id", "symbol", "option_side", "strike", "contracts",
                                                         "paper_trade", "live_exit_state")} for r in op]
except Exception as e:
    out["db_error"] = "%s: %s" % (type(e).__name__, str(e)[:120])
try:
    j = subprocess.run(["journalctl", "-u", "optionsbot", "--no-pager", "-o", "short-iso", "--since", "@%d" % int(ts - 90),
                        "--until", "@%d" % int(ts + 60)], capture_output=True, text=True, timeout=10).stdout
    out["journal"] = [red(x)[:300] for x in j.splitlines()[-__JL__:]]
except Exception as e:
    out["journal_error"] = type(e).__name__
print("PROBE " + json.dumps(out, default=str))
'''.replace("__JL__", str(JOURNAL_LINES))

_SCRUB = [(re.compile(r"(bearer)\s+\S+", re.I), r"\1 [REDACTED]"),
          (re.compile(r"((token|secret|passw(or)?d|api[_-]?key|authorization|credential)[A-Za-z_]*\s*[=:]\s*)"
                      r"(?!bearer\b)[^\s,;]+", re.I), r"\1[REDACTED]"),
          (re.compile(r"sk-ant-[A-Za-z0-9_-]+"), "[REDACTED]"),
          (re.compile(r"\b\d{6,}:[A-Za-z0-9_-]{20,}\b"), "[REDACTED]"),            # a Telegram bot token
          (re.compile(r"\b[0-9][A-Z]{2}[0-9]{5}\b"), "[ACCT]"),                     # a tastytrade account number
          (re.compile(r"(account(?:[ _-]?(?:number|no|id))?\s*[=:#]?\s*)[A-Z0-9]{6,}", re.I), r"\1[ACCT]"),
          (re.compile(r"^\s*(?:export\s+)?[A-Z][A-Z0-9_]{2,}=.*$", re.M), "")]      # an environment line


def scrub(text):
    s = str(text or "")
    for rx, to in _SCRUB:
        s = rx.sub(to, s)
    return re.sub(r"\n{3,}", "\n\n", s).strip()


def probe_cmd(ref, ts):
    """The ONE remote command: the probe program base64-decoded into python3's stdin. Refs are hex, ts a number."""
    ref = re.sub(r"[^0-9a-fA-F]", "", str(ref or ""))[:8]
    b64 = base64.b64encode(PROBE_PY.encode()).decode()
    return "echo %s | base64 -d | timeout 25 nice -n 10 python3 - '%s' %d" % (b64, ref, int(float(ts or 0)))


def parse_probe(out):
    import json
    for ln in reversed(str(out or "").splitlines()):
        if ln.startswith("PROBE "):
            try:
                return json.loads(ln[6:])
            except Exception:                                                  # noqa: BLE001
                return None
    return None


def _money(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return "?"
    return ("-$%.2f" % -f) if f < 0 else ("+$%.2f" % f)


def _et(iso):
    """A box timestamp (ISO, UTC unless it says otherwise) as HH:MM:SS ET; '?' when unreadable."""
    try:
        from datetime import datetime, timezone
        from zoneinfo import ZoneInfo
        d = datetime.fromisoformat(str(iso))
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.astimezone(ZoneInfo("America/New_York")).strftime("%H:%M:%S ET")
    except Exception:                                                          # noqa: BLE001
        return "?"


def facts(box, ref, pr, err=""):
    """One plain paragraph from a probe (or why there is none). -> (text, at_risk: True | False | None unknown)."""
    if pr is None:
        return ("%s could not be read (%s) - check the box and TastyTrade." % (box, err or "no answer"), None)
    parts, risk = [], None
    if pr.get("db_error"):
        parts.append("the trade book could not be read (%s)" % pr["db_error"][:80])
    trades = pr.get("trade") or []
    if ref:
        if trades:
            t = trades[0]
            mode = "paper" if str(t.get("paper_trade")) in ("1", "True", "true") else "LIVE"
            if str(t.get("status")).lower() == "open":
                parts.append("trade %s (%s %s %s x%s) is STILL OPEN in the box's book (exit state %s)"
                             % (ref, mode, t.get("option_side") or "", t.get("strike") or "", t.get("contracts") or "?",
                                t.get("live_exit_state") or "-"))
                risk = True
            else:
                parts.append("trade %s (%s) is %s in the box's book: %s, pnl %s at %s"
                             % (ref, mode, str(t.get("status") or "?").upper(), str(t.get("exit_reason") or "-")[:60],
                                _money(t.get("pnl_usd")), _et(t.get("exit_time"))))
                risk = False
        elif not pr.get("db_error"):
            parts.append("no trade %s in the box's book" % ref)
    opn = pr.get("open")
    if isinstance(opn, list):
        live = [o for o in opn if str(o.get("paper_trade")) not in ("1", "True", "true")]
        if opn:
            parts.append("the bot holds %d open position(s) (%d LIVE): %s" % (
                len(opn), len(live), ", ".join(str(o.get("trade_id", ""))[:8] for o in opn[:6])))
            if risk is None:
                risk = bool(live)
        else:
            parts.append("the bot holds no open position")
            if risk is None:
                risk = False
    if pr.get("journal_error"):
        parts.append("journal unreadable (%s)" % pr["journal_error"])
    return ("%s: %s." % (box, "; ".join(parts) if parts else "nothing read"), risk)


class Investigator:
    """run(box, rec, ref, why) -> (finding text, at_risk). Never raises. Injectable for gates."""

    def __init__(self, ssh=None, ip_of=None, claude=None, clock=time.time, log=None, claude_on=None):
        self._ssh, self._ip_of, self._claude = ssh, ip_of, claude
        self.clock = clock
        self.log = log or (lambda m: None)
        self.claude_on = CLAUDE_ON if claude_on is None else claude_on
        self.lock = threading.Lock()
        self.claude_day = {}

    def _ip(self, box):
        try:
            if self._ip_of is not None:
                return self._ip_of(box)
            import fleet
            return next((ip for s, ip, st in fleet.get_fleet(only=[box]) if st == "running" and ip), None)
        except Exception:                                                      # noqa: BLE001
            return None

    def probe(self, box, ref, ts):
        ip = self._ip(box)
        if not ip:
            return None, "no address (EC2 not running?)"
        try:
            if self._ssh is None:
                import ssh_util
                self._ssh = ssh_util.ssh_run
            rc, out, err = self._ssh(ip, probe_cmd(ref, ts), timeout=PROBE_TIMEOUT_S)
        except Exception as e:                                                 # noqa: BLE001
            return None, type(e).__name__
        pr = parse_probe(out)
        if pr is None:
            return None, "ssh rc %s %s" % (rc, scrub(err or "")[-80:])
        return pr, ""

    def _claude_ok(self):
        day = time.strftime("%Y-%m-%d", time.localtime(self.clock()))
        with self.lock:
            n = self.claude_day.get(day, 0)
            if n >= CLAUDE_MAX_DAY:
                return False
            self.claude_day[day] = n + 1
            return True

    def explain(self, box, rec, why, fact_text, pr):
        """-> the headless read (scrubbed, cut) or '' on any failure / timeout / quota."""
        if not self.claude_on or not self._claude_ok():
            return ""
        import json
        evidence = scrub(json.dumps({k: v for k, v in (pr or {}).items()}, default=str))[:6000]
        prompt = (
            "You are control's alert investigator for an options-trading bot fleet. A box raised an alert the operator "
            "also saw. Using ONLY the evidence below, write 2-4 plain sentences for the operator: what happened; is "
            "money at risk; is any position still open; what (if anything) the operator should do now. No preamble, "
            "no markdown, no account numbers, no environment values, never guess beyond the evidence.\n\n"
            "BOX: %s\nWHY CONTROL LOOKED: %s\nALERT: %s\nFACTS: %s\nEVIDENCE (redacted probe: the trade row, the open "
            "rows, the bot journal around the alert):\n%s\n" % (box, why, scrub(rec.get("text", ""))[:600], fact_text,
                                                                 evidence))
        try:
            if self._claude is not None:
                out = self._claude(prompt, CLAUDE_TIMEOUT_S)
            else:
                out = self._run_claude(prompt)
        except Exception as e:                                                 # noqa: BLE001
            self.log("investigation: claude failed (%s)" % type(e).__name__)
            return ""
        out = scrub(out)
        return out[:FINDING_MAX].strip()

    def _run_claude(self, prompt):
        work = tempfile.mkdtemp(prefix="alert_inv_")
        try:
            pf = os.path.join(work, "prompt.txt")
            with open(pf, "w", encoding="utf-8") as fh:
                fh.write(prompt)
            env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "USER", "LANG", "TERM")}
            p = subprocess.run(["bash", CLAUDE_SCRIPT, pf, str(CLAUDE_TIMEOUT_S)], cwd=work, env=env,
                               capture_output=True, text=True, timeout=CLAUDE_TIMEOUT_S + 15)
            return p.stdout if p.returncode == 0 else ""
        except Exception:                                                      # noqa: BLE001
            return ""
        finally:
            if work.startswith(tempfile.gettempdir() + "/alert_inv_"):
                import shutil
                shutil.rmtree(work, ignore_errors=True)

    def run(self, box, rec, ref="", why=""):
        try:
            ts = float(rec.get("ts") or self.clock())
        except (TypeError, ValueError):
            ts = self.clock()
        try:
            pr, err = self.probe(box, ref, ts)
            text, risk = facts(box, ref, pr, err)
        except Exception as e:                                                 # noqa: BLE001
            pr, text, risk = None, "%s: the probe failed (%s) - check the box and TastyTrade." % (box, type(e).__name__), None
        read = ""
        try:
            read = self.explain(box, rec, why, text, pr)
        except Exception:                                                      # noqa: BLE001
            read = ""
        return (scrub(text) + (("\n" + read) if read else ""))[:FINDING_MAX + 400], risk
