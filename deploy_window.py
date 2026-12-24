#!/usr/bin/env python3
"""
day_trader_pro/deploy_window.py — v1.0
v1.0  2026-12-24  dtp r621 / DEPLOY.1 (REC-20261223-10, operator-approved 2026-12-23) — NO FLEET DEPLOY OR RESTART FROM
      THE 09:15 WAKE TO THE CLOSE ON A TRADING DAY, UNLESS IT REPAIRS A LIVE FAULT. 12-23 OTV5 r216 was landed and
      put on the fleet at 09:28-09:30 ET, across the open, and traded live for the first time minutes later. The old
      guards covered less: wake_and_bake refused only a `full` run, only from 09:30, and `--force` passed it with no
      reason recorded; tools/deploy.sh and `fleet.py update / repoint / reinstall` had no window at all.
      One rule, read by every tool that lands code or restarts the fleet:
        window   a trading day (market_calendar) from 09:15:00 ET (the wake) to the close, 16:00 ET, or 13:00 ET on a
                 half day (market_calendar.is_half_day); a holiday or a weekend has no window. If the calendar cannot
                 be read, a weekday counts as a full session (the guard fails closed, never open).
        inside   refused (rc 3 from the CLI), one "refused" row in logs/deploy_window.jsonl (DTP_DEPLOY_WINDOW_LOG
                 moves the file for a test; it cannot turn the guard off);
                 unless the invocation carries --live-fault "<reason>" (at least MIN_REASON characters): allowed, one
                 "live-fault" row with the reason, the tool, its argv and the user, and the line printed.
        outside  allowed, nothing written.
      A guard flag on each tool, not a config knob: no environment variable, no file, no setting turns it off. Used by
      tools/deploy.sh v1.3, wake_and_bake.py v1.13 (full and bake) and fleet.py v0.16.3 (update, repoint, reinstall).
Run:  python3 deploy_window.py --tool NAME [--live-fault "<reason>"] [-- argv...]   rc 0 allowed, 3 refused, 2 usage
"""
import getpass
import json
import os
import sys
from datetime import datetime, time as dtime

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

__version__ = "1.0"

WAKE = dtime(9, 15)
CLOSE = dtime(16, 0)
HALF_CLOSE = dtime(13, 0)
MIN_REASON = 8
LOG_PATH = os.path.join(ROOT, "logs", "deploy_window.jsonl")
RC_REFUSED = 3


def now_et():
    import ettime
    return ettime.now_et()


def window(d, trading_fn=None, half_fn=None):
    """-> (start, end) ET times of the no-deploy window on date d, or None (no session). Fails closed: a calendar that
    raises makes a weekday a full session."""
    try:
        if trading_fn is None or half_fn is None:
            import market_calendar
            trading_fn = trading_fn or market_calendar.is_trading_day
            half_fn = half_fn or market_calendar.is_half_day
        if not trading_fn(d):
            return None
        return WAKE, (HALF_CLOSE if half_fn(d) else CLOSE)
    except Exception:                                                       # noqa: BLE001
        return (WAKE, CLOSE) if d.weekday() < 5 else None


def inside(now, trading_fn=None, half_fn=None):
    w = window(now.date(), trading_fn, half_fn)
    return bool(w) and w[0] <= now.time() < w[1], w


def _log(row, log_path=None):
    p = log_path or LOG_PATH
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        return True
    except OSError:
        return False


def check(tool, live_fault=None, argv=(), now=None, trading_fn=None, half_fn=None, log_path=None):
    """-> (allowed, message). Inside the window only a --live-fault reason of MIN_REASON+ characters lets it run, and
    both outcomes are logged; outside the window it runs and nothing is written."""
    now = now or now_et()
    ins, w = inside(now, trading_fn, half_fn)
    if not ins:
        return True, ""
    close = w[1].strftime("%H:%M")
    reason = (live_fault or "").strip()
    row = {"ts_et": now.strftime("%Y-%m-%d %H:%M:%S"), "tool": tool, "argv": [str(a) for a in argv][:20],
           "user": _user(), "window": "%s-%s ET" % (WAKE.strftime("%H:%M"), close)}
    if len(reason) >= MIN_REASON:
        row.update(decision="live-fault", reason=reason[:500])
        logged = _log(row, log_path)
        return True, ("LIVE-FAULT OVERRIDE: %s runs inside the no-deploy window (%s-%s ET) to repair a live fault: "
                      "%s%s" % (tool, WAKE.strftime("%H:%M"), close, reason[:200],
                                "" if logged else " (the override could NOT be logged)"))
    row.update(decision="refused", reason=reason[:500])
    _log(row, log_path)
    why = ("a --live-fault reason needs at least %d characters" % MIN_REASON) if reason else \
        "no --live-fault reason was given"
    return False, ("REFUSED: %s is a fleet deploy / restart, and it is %s ET on a trading day - inside the no-deploy "
                   "window from the 09:15 wake to the %s close (REC-20261223-10). Run it after the close; to repair a "
                   "live fault now, re-run with --live-fault \"<what is broken and why this fixes it>\" (%s)."
                   % (tool, now.strftime("%H:%M"), close, why))


def _user():
    try:
        return getpass.getuser()
    except Exception:                                                       # noqa: BLE001
        return "?"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    rest = []
    if "--" in argv:
        i = argv.index("--")
        argv, rest = argv[:i], argv[i + 1:]
    tool, lf = None, None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--tool" and i + 1 < len(argv):
            tool, i = argv[i + 1], i + 2
        elif a == "--live-fault" and i + 1 < len(argv):
            lf, i = argv[i + 1], i + 2
        elif a.startswith("--live-fault="):
            lf, i = a.split("=", 1)[1], i + 1
        else:
            print("deploy_window: unknown argument %r" % a)
            return 2
    if not tool:
        print("usage: deploy_window.py --tool NAME [--live-fault \"<reason>\"] [-- argv...]")
        return 2
    # where the row is written may move (a test's scratch file); whether the guard applies never does
    ok, msg = check(tool, lf, rest, log_path=os.environ.get("DTP_DEPLOY_WINDOW_LOG") or None)
    if msg:
        print("  " + ("🛠 " if ok else "🔴 ") + msg)
    return 0 if ok else RC_REFUSED


if __name__ == "__main__":
    sys.exit(main())
