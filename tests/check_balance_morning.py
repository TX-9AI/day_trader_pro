#!/usr/bin/env python3
"""
day_trader_pro/tests/check_balance_morning.py  v1.0
v1.0  2026-12-27  dtp r626 / BAL.2 (REC-20261226-1) — new. OTV5 r228 (BAL.1) makes a LIVE box log one
      "[balance-continuity] START verdict=... reasons=..." line at every start and one "... EOD verdict=..." line after
      the close (the operator's concern: the account's funds used to buy crypto and moved off the exchange). The 09:19
      wake run of tools/morning_check v1.8 reads them (on the box, read only) and reports GREEN / RED / AMBER per LIVE box.
No box, no Telegram, no router: the fleet, ssh and calendar are fakes; BM1/BM2 run the REAL shipped box script through
bash on this host against a scratch HOME holding a synthetic bot.log (no real log, no real account).
  BM1  the real box script on a LIVE log: today's START GREEN since the bot's start and yesterday's EOD GREEN are read;
       NOTHING else of a line leaves the box (the dollar amounts, a fake account number and a fake token are absent from
       the whole output)
  BM2  the real box script: a START before the latest restart does not count (none); a reason word outside the fixed
       list is dropped; an EOD line written today (after 00:00 ET) is not "the last close"; no bot.log -> nothing
  BM3  control: a LIVE box's START RED money_movement -> rc 1, one critical line naming "BALANCE: START verdict RED"
       and the reason, "balance LIVE 1/2 GREEN", never "all GREEN"
  BM4  the last close's EOD RED (cash_gap) on a LIVE box -> RED even with a START GREEN
  BM5  a LIVE box with no START verdict since its start, a NOPRIOR and an UNREAD -> AMBER each: rc 0, kind info, "AMBER:"
       in the line, never "all GREEN"
  BM6  two LIVE boxes GREEN and a paper box carrying a RED record (paper is skipped) -> rc 0, info, "balance LIVE 2/2
       GREEN, ... all GREEN"; an answer with no balance record says nothing (the BROKER.1 fixtures stay as they were)
  BM7  the record that leaves a box holds only start / eod, each only verdict / at / reasons, the reasons only the
       fixed words; when the OTV5 tree carries utils/balance_continuity.py, its VERDICTS and REASONS are the reader's
BORN RED on r625: morning_check v1.7 has no BOX_BALANCE / balance_verdict.
Run:  python3 tests/check_balance_morning.py
"""
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)
os.environ["DTP_NOTIFY_CAPTURE"] = "1"

FAILS = []
TMP = tempfile.mkdtemp(prefix="check_balance_morning_")
DAY = "2026-12-28"
HEAD = "b" * 40
ACCT = "5WZ98765"
TOKEN = "rt_FAKE_SECRET_9c1d"
REASONS = {"money_movement", "crypto", "unrecognised", "cash_gap", "pnl_gap"}


def ck(cid, ok, why=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {cid}" + ("" if ok else f"  {str(why)[:600]}"))
    if not ok:
        FAILS.append(cid)


def L(ts, lvl, name, msg):
    return "%s [%-5s] %s: %s\n" % (ts, lvl, name, msg)


START_LIVE = "Service mode: LIVE | QQQ | risk=$1050/trade | catastrophic_loss_cap=$3000"
BAL_START = ("[balance-continuity] START verdict=%s reasons=%s | cash $10,000.37 (prior close $10,000.00 at 2026-12-24 "
             "16:01 ET) nlv $10,000.37 | change +$0.37 = transactions +$0.37 | gap +$0.00 (tol $0.01)")
BAL_EOD = ("[balance-continuity] EOD verdict=%s reasons=%s | cash $10,000.00 nlv $10,000.00 | day change +$147.78 | "
           "cash gap +$0.00 (tol $1.03)")


def box_run(log_text):
    import morning_check as M
    home = tempfile.mkdtemp(prefix="home_", dir=TMP)
    os.makedirs(os.path.join(home, "options-trader"))
    if log_text is not None:
        with open(os.path.join(home, "options-trader", "bot.log"), "w", encoding="utf-8") as fh:
            fh.write(log_text)
    p = subprocess.run(["bash", "-c", M._ship(M.wake_script(DAY))], capture_output=True, text=True, timeout=60,
                       env={"HOME": home, "PATH": "/usr/bin:/bin"})
    w = M._tagged(p.stdout, "WAKE_STATUS") or {}
    return w.get("balance"), p.stdout + p.stderr


def rec(mode, start=None, eod=None, with_balance=True):
    r = {"feed": "active", "bot": "active", "head": HEAD, "refused": 0, "bad502": 0, "pins": 0, "assign_age_s": 300,
         "timers": ["candle-logger.timer", "midnight-halt.timer"],
         "broker": {"mode": mode, "started": DAY + " 14:15:31", "state": "ok", "last_ok": DAY + " 14:15:40",
                    "last_bad": None, "bad": 0, "why": []}}
    if with_balance:
        r["balance"] = {"start": start, "eod": eod}
    return r


def v(verdict, reasons=(), at=DAY + " 14:15:50"):
    return {"verdict": verdict, "at": at, "reasons": list(reasons)}


def run_wake(recs):
    import morning_check as M
    posts = []
    with contextlib.redirect_stdout(io.StringIO()):
        rc = M.main(["--step", "wake", "--day", DAY], post_fn=lambda k, t: posts.append((k, t)),
                    route_alive_fn=lambda: True, trading_fn=lambda d: True,
                    fleet_fn=lambda: [(s, "10.0.0.%d" % i, "running") for i, s in enumerate(sorted(recs))],
                    map_fn=lambda targets, command, timeout=None: {
                        s: (0, "WAKE_STATUS %s\n" % json.dumps(recs[s]), "") for s, _ip in targets},
                    journal_fn=lambda u: "[assign] DXLINK ASSIGNMENT written 3/3 box(es) over 2 node(s) in 1 pass(es)",
                    alive_fn=lambda: True, main_head=HEAD, behind_fn=lambda a, b: False, report_dir=TMP)
    return rc, posts


def main():
    import morning_check as M
    print("check_balance_morning — the 09:19 wake run reads each LIVE box's balance-continuity verdict (REC-20261226-1)")
    if not hasattr(M, "BOX_BALANCE") or not hasattr(M, "balance_verdict"):
        print("  FAIL  BM1-BM7  morning_check has no BOX_BALANCE / balance_verdict")
        print("\nRED — 7 failed: BM1 BM2 BM3 BM4 BM5 BM6 BM7")
        return 1
    # the boxes log in UTC: 00:00 ET on 12-28 = 05:00 UTC
    log1 = (L("2026-12-24 21:00:03", "INFO", "utils.balance_continuity", BAL_EOD % ("GREEN", "-"))
            + L(DAY + " 14:15:31", "INFO", "__main__", START_LIVE)
            + L(DAY + " 14:15:33", "INFO", "data.tasty_client", "TastyTrade account loaded: " + ACCT)
            + L(DAY + " 14:15:34", "ERROR", "x", "refresh_token=%s" % TOKEN)
            + L(DAY + " 14:15:50", "INFO", "utils.balance_continuity", BAL_START % ("GREEN", "-")))
    b1, out1 = box_run(log1)
    ck("BM1", isinstance(b1, dict) and (b1.get("start") or {}).get("verdict") == "GREEN"
       and (b1.get("eod") or {}).get("verdict") == "GREEN" and b1["start"].get("reasons") == []
       and "$10,000" not in out1 and "147.78" not in out1 and ACCT not in out1 and TOKEN not in out1,
       "%r / %s" % (b1, out1[-300:]))

    log2 = (L(DAY + " 14:15:31", "INFO", "__main__", START_LIVE)
            + L(DAY + " 14:15:50", "INFO", "utils.balance_continuity", BAL_START % ("RED", "money_movement,secret_word"))
            + L(DAY + " 15:00:00", "INFO", "utils.balance_continuity", BAL_EOD % ("RED", "cash_gap"))
            + L(DAY + " 15:10:00", "INFO", "__main__", START_LIVE))
    b2, _o = box_run(log2)
    log3 = (L(DAY + " 14:15:31", "INFO", "__main__", START_LIVE)
            + L(DAY + " 14:15:50", "INFO", "utils.balance_continuity", BAL_START % ("RED", "money_movement,secret_word")))
    b3, _o = box_run(log3)
    b4, _o = box_run(None)
    ck("BM2", b2 == {"start": None, "eod": None} and (b3 or {}).get("start", {}).get("reasons") == ["money_movement"]
       and b4 == {"start": None, "eod": None}, "%r %r %r" % (b2, b3, b4))

    rc3, p3 = run_wake({"QQQ": rec("LIVE", v("RED", ["money_movement"])), "SPX": rec("LIVE", v("GREEN")),
                        "TSLA": rec("PAPER")})
    t3 = p3[0][1] if p3 else ""
    ck("BM3", rc3 == 1 and p3 and p3[0][0] == "critical" and "QQQ [LIVE]: BALANCE: START verdict RED" in t3
       and "money_movement" in t3 and "balance LIVE 1/2 GREEN" in t3 and "all GREEN" not in t3, "rc %s %r" % (rc3, p3))

    rc4, p4 = run_wake({"QQQ": rec("LIVE", v("GREEN"), v("RED", ["cash_gap"], "2026-12-24 21:01:05")),
                        "SPX": rec("LIVE", v("GREEN"))})
    t4 = p4[0][1] if p4 else ""
    ck("BM4", rc4 == 1 and "QQQ [LIVE]: BALANCE: the last close's EOD verdict RED" in t4 and "cash_gap" in t4,
       "rc %s %r" % (rc4, p4))

    rc5, p5 = run_wake({"QQQ": rec("LIVE", None), "SPX": rec("LIVE", v("NOPRIOR")), "IWM": rec("LIVE", v("UNREAD"))})
    t5 = p5[0][1] if p5 else ""
    ck("BM5", rc5 == 0 and p5 and p5[0][0] == "info" and "AMBER:" in t5 and "all GREEN" not in t5 and "RED" not in t5
       and "QQQ [LIVE]: no balance-continuity START verdict" in t5 and "SPX [LIVE]: balance START NOPRIOR" in t5
       and "IWM [LIVE]: balance START UNREAD" in t5 and "balance LIVE 0/3 GREEN" in t5, "rc %s %r" % (rc5, p5))

    rc6, p6 = run_wake({"QQQ": rec("LIVE", v("GREEN"), v("GREEN")), "SPX": rec("LIVE", v("GREEN")),
                        "TSLA": rec("PAPER", v("RED", ["crypto"]))})
    rc6b, p6b = run_wake({"QQQ": rec("LIVE", with_balance=False), "TSLA": rec("PAPER", with_balance=False)})
    t6 = p6[0][1] if p6 else ""
    t6b = p6b[0][1] if p6b else ""
    ck("BM6", rc6 == 0 and p6[0][0] == "info" and "balance LIVE 2/2 GREEN, all GREEN" in t6 and rc6b == 0
       and "broker LIVE 1/1 ok, all GREEN" in t6b and "balance" not in t6b, "%r %r" % (p6, p6b))

    shapes = [b for b in (b1, b2, b3, b4) if isinstance(b, dict)]
    keys_ok = all(set(b) == {"start", "eod"} for b in shapes) and all(
        set(x) == {"verdict", "at", "reasons"} and set(x["reasons"]) <= REASONS
        for b in shapes for x in (b["start"], b["eod"]) if x is not None)
    otv5 = os.path.join(M.OTV5, "utils", "balance_continuity.py")
    vocab, note = True, "OTV5 tree without utils/balance_continuity.py (r228 not landed there): vocabulary not compared"
    if os.path.exists(otv5):
        src = open(otv5, encoding="utf-8").read()
        mv = re.search(r"^VERDICTS = \(([^)]*)\)", src, re.M)
        mr = re.search(r"^REASONS = \(([^)]*)\)", src, re.M)
        ov = set(re.findall(r'"([A-Z]+)"', mv.group(1))) if mv else set()
        orr = set(re.findall(r'"([a-z_]+)"', mr.group(1))) if mr else set()
        bal_re = re.search(r"verdict=\(([A-Z|]+)\)", M.BOX_BALANCE)
        vocab = ov == set(bal_re.group(1).split("|")) and orr == REASONS and \
            set(re.findall(r'"([a-z_]+)"', M.BOX_BALANCE.split("_BAL_REASONS = (", 1)[1].split(")", 1)[0])) == REASONS
        note = "OTV5 VERDICTS %s REASONS %s" % (sorted(ov), sorted(orr))
    ck("BM7", keys_ok and vocab, "keys %s vocab %s %s" % (keys_ok, vocab, note))
    print("        (%s)" % note)
    print()
    if FAILS:
        print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
        return 1
    print("GREEN — the 09:19 wake run reads each LIVE box's balance-continuity verdict: RED on money movement or a "
          "mismatch, AMBER when absent (7 checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
