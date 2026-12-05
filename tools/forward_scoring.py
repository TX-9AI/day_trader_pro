#!/usr/bin/env python3
"""
day_trader_pro/tools/forward_scoring.py — v1.0
v1.0  2026-12-03  dtp r596 / WATCH.1 — THE NIGHTLY FORWARD SCORERS RUN ON SYSTEMD TIMERS, NOT AS SESSION CRONS.
      REC-20261201-3 (the operator, 2026-12-01: "Then we need to harden your persistence as well"). The sealed scorers
      the operator approved for forward scoring (2026-11-26: frozen candidates and shadows scored from Mon 11-30;
      2026-11-28 "Yes to the forward study" for L-27 / L-29; 2026-11-29 "For further evaluation? Sure" for L-30b) ran
      from two session-only crons in the interactive Claude session (18:41 and 18:49 ET), which die with the session.
        part 1  (dtp-fwd-score-1.timer, 18:41 ET weekdays)  the 8 scorers of the 18:41 cron, commands word for word
                (the two PARK scorers under flock /tmp/claude-heavy.lock + ~/bin/heavy HEAVY_MAX=2500M; flock -w
                HEAVY_WAIT_S so a long study cannot hold this job past its slot; the others light).
        part 2  (dtp-fwd-score-2.timer, 18:49 ET weekdays)  the 3 hold/fold scorers L-27 / L-29 / L-30b.
      ONE AT A TIME: every scorer runs under /tmp/dtp-forward-score.lock (blocking), so part 2 waits for part 1's
      running scorer, never overlaps it. A full trading session only (a holiday or a 13:00 half day - no trading on half
      days, the operator's 2026-11-22 ruling - is skipped with one line). Exit 2 (no DAY.csv / raw inputs yet) is
      RETRIED ONCE: part 1 at 19:30 ET, part 2 RETRY2_AFTER_S (45 min) after its start; the lock is not held while
      waiting. A scorer is never edited and its seal is never touched.
      leads.tsv: for a scorer that scored (rc 0) and whose FORWARD_SUMMARY status changed since the last night, its
      leads' last_progress becomes DAY and progress_note a short "forward n=.., mark/strict (arm)" line. The notes are
      composed by ONE headless, read-only claude read (tools/alert_investigate_claude.sh: tools/claude_auth.sh's
      token to the claude child only, --allowedTools Read, timeout CLAUDE_TIMEOUT_S) given the summaries' heads; its
      answer is validated (known lead ids, one line, <= 140 characters, starts "forward"); anything else keeps the
      old note and only last_progress moves. leads.tsv is rewritten atomically, other rows byte for byte.
      Pushes (morning_check.deliver; none on success - the daily recap shows the cumulative lines): exit 3 (A SEALED
      FILE CHANGED; the scorer refused) is critical, said plainly; any other failure to run (rc not 0/2, a timeout, the
      heavy lock not free) is one info line; exit 2 after the retry pages only when the same scorer also had no
      inputs on the previous scoring night. Log: var/control_watch/forward-<part>-<day>.log (+ the journal).
Run:  python3 tools/forward_scoring.py --part 1|2 [--day YYYY-MM-DD] [--no-post] [--no-retry] [--no-claude]
"""
import fcntl
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, time as dtime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import control_watch as cw  # noqa: E402
import ettime  # noqa: E402

__version__ = "1.0"

S = "/home/ubuntu/reviews/studies/"
NQ = "/home/ubuntu/nq_study/venv/bin/python"
DB = "/home/ubuntu/venvs/daily_brief/bin/python"
DTP = "/home/ubuntu/day_trader_pro/venv/bin/python3"
HEAVY_WAIT_S = 5400
HEAVY = ["flock", "-w", str(HEAVY_WAIT_S), "/tmp/claude-heavy.lock", "env"]
HEAVY_BIN = "/home/ubuntu/bin/heavy"
SCORE_LOCK = os.environ.get("DTP_FORWARD_LOCK", "/tmp/dtp-forward-score.lock")
LEADS_TSV = os.environ.get("DTP_LEADS_TSV", os.path.expanduser("~/reviews/schedule/leads.tsv"))
SCORER_TIMEOUT_S = 2400
RETRY1_AT = dtime(19, 30)
RETRY2_AFTER_S = 45 * 60
CLAUDE_TIMEOUT_S = 120
NOTE_MAX = 140
DAY = "DAY"

# (label, argv with DAY, the study dir whose FORWARD_SUMMARY.md it writes, leads) - the session crons' commands.
PARTS = {
    "1": [
        ("PARK X1 + shadows", HEAVY + ["HEAVY_MAX=2500M", HEAVY_BIN, NQ,
                                       S + "PARK_EXHAUSTION_FOLLOWON_20261126/forward/forward_day.py", DAY],
         "PARK_EXHAUSTION_FOLLOWON_20261126", []),
        ("PARK stage-2 C1/C2/C3", HEAVY + ["PYTHONDONTWRITEBYTECODE=1", "HEAVY_MAX=2500M", HEAVY_BIN, NQ,
                                           S + "PARK_S2_20261126/forward/forward_day.py", DAY],
         "PARK_S2_20261126", ["L-12", "L-13", "L-14"]),
        ("Runaway wide trails R1/V1/U3.0/H0 + S2-ES",
         [DB, "-I", S + "RUNAWAY_EXIT_CAPTURE_20261126/forward/forward_day.py", DAY],
         "RUNAWAY_EXIT_CAPTURE_20261126", ["L-07", "L-08"]),
        ("Runaway f_D5_F1_CUR", [DB, "-I", S + "RUNAWAY_EXITS_S2_20261126/forward/forward_day.py", DAY],
         "RUNAWAY_EXITS_S2_20261126", []),
        ("SPX BEST + E1A_ORIG", [DB, "-I", S + "SPX_RUNAWAY_EXITS_S2_20261126/forward/forward_day.py", DAY],
         "SPX_RUNAWAY_EXITS_S2_20261126", ["L-01"]),
        ("SPX S3C1", [DB, "-I", S + "SPX_RUNAWAY_EXITS_S3_20261126/forward/forward_day.py", DAY],
         "SPX_RUNAWAY_EXITS_S3_20261126", ["L-02"]),
        ("Hold-or-fold shadows S1/S2", [DTP, "-I", S + "HOLD_OR_FOLD_20261126/forward/forward_day.py", DAY],
         "HOLD_OR_FOLD_20261126", ["L-05", "L-06"]),
        ("Entry-skip 10:00-10:14 shadow", [DTP, S + "RUNAWAY_ENTRY_SKIP_20261126/forward/forward_day.py", DAY],
         "RUNAWAY_ENTRY_SKIP_20261126", ["L-10"]),
    ],
    "2": [
        ("L-27 selector", [DB, "-I", S + "FWD_SELECTOR_L27_20261130/forward/forward_day.py", DAY],
         "FWD_SELECTOR_L27_20261130", ["L-27"]),
        ("L-29 VIX hold", [DB, "-I", S + "FWD_VIXHOLD_L29_20261130/forward/forward_day.py", DAY],
         "FWD_VIXHOLD_L29_20261130", ["L-29"]),
        ("L-30b selector + IB", [DB, "-I", S + "FWD_SELECTOR_IB_L30b_20261130/forward/forward_day.py", DAY],
         "FWD_SELECTOR_IB_L30b_20261130", ["L-30b"]),
    ],
}


def _log(part, day, text):
    cw.log("forward-%s" % part, day, text)


def run_scorer(argv, day, run=None, timeout=SCORER_TIMEOUT_S, lock_path=None):
    """One scorer under the forward lock. -> (rc, tail of its output)."""
    argv = [day if a == DAY else a for a in argv]
    run = run or subprocess.run
    with open(lock_path or SCORE_LOCK, "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            p = run(argv, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
            rc, out = p.returncode, (p.stdout or "") + (p.stderr or "")
        except subprocess.TimeoutExpired:
            rc, out = 124, "timed out after %d s" % timeout
        except OSError as e:
            rc, out = 127, "could not start (%s)" % type(e).__name__
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN)
    return rc, "\n".join(out.strip().splitlines()[-12:])


def summary_head(study, studies=None, lines=30, width=240):
    p = os.path.join(studies or S, study, "FORWARD_SUMMARY.md")
    try:
        with open(p, encoding="utf-8", errors="replace") as fh:
            head = [l.rstrip("\n")[:width] for _i, l in zip(range(lines), fh)]
    except OSError:
        return ""
    return "\n".join(head)


def status_line(head):
    """The line that changes when a session is added: the Status line, else the first 'Sessions'/table row."""
    for l in head.splitlines():
        if "**Status:**" in l or l.startswith("Sessions scored") or l.startswith("sessions "):
            return l.strip()
    rows = [l for l in head.splitlines() if l.startswith("| ") and "---" not in l]
    return rows[1].strip() if len(rows) > 1 else head.strip()[-200:]


# ── leads.tsv ───────────────────────────────────────────────────────────────────────────────────────────────────────
def read_leads(path=None):
    with open(path or LEADS_TSV, encoding="utf-8") as fh:
        return fh.read().splitlines(True)


def current_notes(lines, ids):
    out = {}
    for ln in lines:
        f = ln.rstrip("\n").split("\t")
        if f and f[0] in ids and len(f) >= 10:
            out[f[0]] = f[9]
    return out


def update_leads(day, notes, ids, path=None):
    """last_progress = day for every id in ids; progress_note = notes[id] where given. Atomic; other rows untouched.
    -> the ids changed."""
    path = path or LEADS_TSV
    changed = []
    with open(path + ".lock", "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        lines = read_leads(path)
        out = []
        for ln in lines:
            f = ln.rstrip("\n").split("\t")
            if f and f[0] in ids and len(f) >= 10:
                f[8] = day
                if notes.get(f[0]):
                    f[9] = notes[f[0]]
                ln = "\t".join(f) + ("\n" if ln.endswith("\n") else "")
                changed.append(f[0])
            out.append(ln)
        fd, tmp = tempfile.mkstemp(prefix=".leads.", dir=os.path.dirname(path) or ".")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.writelines(out)
        os.chmod(tmp, os.stat(path).st_mode & 0o777)
        os.replace(tmp, path)
    return changed


NOTE_RE = re.compile(r"^(L-\d+[a-z]?)\t(forward[^\t\n]{2,%d})$" % (NOTE_MAX - 7))


def compose_notes(items, claude_sh=None, timeout=CLAUDE_TIMEOUT_S, run=None):
    """items: [(lead, old note, scorer label, summary head)] -> {lead: note}. One headless read-only claude read;
    a failure or an answer that does not validate -> {} (the old notes stay)."""
    if not items:
        return {}
    ids = {i[0] for i in items}
    parts = ["You write one-line progress notes for a leads tracker from forward-scoring summaries. For EACH lead "
             "below output exactly one line: the lead id, a TAB, then a note in the style of its old note: "
             "'forward n=<counted sessions>, <cumulative diff at the mark>/<strict> (<arm or rule>)'. Use only numbers "
             "printed in the summary. No other text, no markdown, no blank lines.\n"]
    for lead, old, label, head in items:
        parts.append("=== %s (scorer: %s)\nold note: %s\nsummary head:\n%s\n" % (lead, label, old, head))
    prompt = "\n".join(parts)[:100000]
    sh = claude_sh or os.path.join(HERE, "alert_investigate_claude.sh")
    run = run or subprocess.run
    with tempfile.TemporaryDirectory(prefix="fwd-claude-") as d:
        pf = os.path.join(d, "prompt.txt")
        with open(pf, "w", encoding="utf-8") as fh:
            fh.write(prompt)
        env = dict(os.environ, ALERT_INVESTIGATE_LOG=os.path.join(cw.STATE_DIR, "forward_claude.log"))
        try:
            p = run(["bash", sh, pf, str(timeout)], capture_output=True, text=True, timeout=timeout + 30, cwd=d,
                    env=env, stdin=subprocess.DEVNULL)
        except Exception:                                                   # noqa: BLE001
            return {}
    if p.returncode != 0:
        return {}
    out = {}
    for ln in (p.stdout or "").splitlines():
        m = NOTE_RE.match(ln.strip())
        if m and m.group(1) in ids and len(m.group(2)) <= NOTE_MAX:
            out[m.group(1)] = cw.scrub(m.group(2))
    return out


# ── the night ───────────────────────────────────────────────────────────────────────────────────────────────────────
def score_night(part, day, run=None, sleep=time.sleep, now_fn=None, retry=True, use_claude=True, claude_sh=None,
                studies=None, leads_path=None, deliver_fn=None, no_post=False, scorers=None):
    scorers = scorers if scorers is not None else PARTS[part]
    now_fn = now_fn or cw.now_et
    t0 = now_fn()
    res = {}
    for i, (label, argv, study, leads) in enumerate(scorers):
        rc, tail = run_scorer(argv, day, run)
        res[i] = rc
        _log(part, day, "%s: rc %d%s" % (label, rc, "" if rc == 0 else " - " + tail.replace("\n", " / ")[-300:]))
    owed = [i for i, rc in res.items() if rc == 2]
    if owed and retry:
        if part == "1":
            at = datetime.combine(t0.date(), RETRY1_AT, ettime.ET)
        else:
            at = t0 + timedelta(seconds=RETRY2_AFTER_S)
        wait = max(0.0, (at - now_fn()).total_seconds())
        _log(part, day, "inputs not there yet for %d scorer(s); one retry at %s ET"
             % (len(owed), at.strftime("%H:%M")))
        sleep(wait)
        for i in owed:
            label, argv, _study, _leads = scorers[i]
            rc, tail = run_scorer(argv, day, run)
            res[i] = rc
            _log(part, day, "%s (retry): rc %d%s" % (label, rc, "" if rc == 0 else " - " + tail.replace("\n", " / ")[-300:]))
    # leads
    st = cw.load_state("forward-%s.json" % part, {"status": {}, "no_input": {}})
    prev_status, prev_noinput = st.get("status") or {}, st.get("no_input") or {}
    items, move = [], set()
    lines = []
    try:
        lines = read_leads(leads_path)
    except OSError:
        _log(part, day, "leads.tsv unreadable - not updated")
    olds = current_notes(lines, {l for s in scorers for l in s[3]})
    new_status = dict(prev_status)
    for i, (label, _argv, study, leads) in enumerate(scorers):
        if res.get(i) != 0:
            continue
        head = summary_head(study, studies)
        sl = status_line(head)
        if sl and sl == prev_status.get(study):
            continue
        new_status[study] = sl
        for lead in leads:
            if lead in olds:
                move.add(lead)
                items.append((lead, olds[lead], label, head))
    if move and lines:
        notes = compose_notes(items, claude_sh) if use_claude else {}
        try:
            ch = update_leads(day, notes, move, leads_path)
            _log(part, day, "leads.tsv: %s last_progress %s; %d note(s) rewritten%s"
                 % (" ".join(sorted(ch)), day, len(notes), "" if notes or not use_claude else " (no valid composed note: old notes kept)"))
        except OSError as e:
            _log(part, day, "leads.tsv not updated (%s)" % type(e).__name__)
    # pushes
    seal, broke, dry = [], [], []
    new_noinput = {}
    for i, (label, _argv, study, _leads) in enumerate(scorers):
        rc = res.get(i)
        if rc == 3:
            seal.append(label)
        elif rc == 2:
            new_noinput[study] = day
            if prev_noinput.get(study) and prev_noinput[study] != day:
                dry.append(label)
        elif rc != 0:
            broke.append("%s rc %s" % (label, rc))
    st = {"status": new_status, "no_input": new_noinput, "last_day": day}
    cw.save_state("forward-%s.json" % part, st)
    ok = sum(1 for rc in res.values() if rc == 0)
    _log(part, day, "FORWARD part %s %s: %d/%d scored" % (part, day, ok, len(scorers)))
    if seal and not no_post:
        cw.push("critical", "🔴 FORWARD SCORING %s: A SEALED FILE CHANGED - %s refused to score. The seal was not "
                "touched; this needs you." % (day, ", ".join(seal)), deliver_fn)
    if (broke or dry) and not no_post:
        bits = (["failed to run: " + ", ".join(broke)] if broke else []) + \
               (["no inputs two nights running: " + ", ".join(dry)] if dry else [])
        cw.push("info", "FORWARD SCORING part %s %s: %s" % (part, day, "; ".join(bits)), deliver_fn)
    return 1 if (seal or broke) else 0


def main(argv=None, trading_fn=None, half_fn=None, **kw):
    argv = list(sys.argv[1:] if argv is None else argv)
    part = argv[argv.index("--part") + 1] if "--part" in argv else None
    if part not in PARTS:
        print("usage: forward_scoring.py --part 1|2 [--day YYYY-MM-DD] [--no-post] [--no-retry] [--no-claude]")
        return 4
    day = argv[argv.index("--day") + 1] if "--day" in argv else ettime.today_et()
    import market_calendar
    d = datetime.strptime(day, "%Y-%m-%d").date()
    if not (trading_fn or market_calendar.is_trading_day)(d) or (half_fn or market_calendar.is_half_day)(d):
        _log(part, day, "FORWARD part %s: %s is not a full trading session - skipped" % (part, day))
        return 0
    try:
        return score_night(part, day, retry="--no-retry" not in argv, use_claude="--no-claude" not in argv,
                           no_post="--no-post" in argv, **kw)
    except Exception as exc:                                                # noqa: BLE001
        _log(part, day, "FORWARD part %s: the job itself failed (%s)" % (part, type(exc).__name__))
        if "--no-post" not in argv:
            try:
                cw.push("info", "FORWARD SCORING part %s %s could not run (%s)" % (part, day, type(exc).__name__))
            except Exception:                                               # noqa: BLE001
                pass
        return 2


if __name__ == "__main__":
    sys.exit(main())
