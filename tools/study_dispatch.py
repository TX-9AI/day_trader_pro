#!/usr/bin/env python3
"""
day_trader_pro/tools/study_dispatch.py  v1.14
v1.14 2026-12-29  dtp r639 / SD.9 (REC-20261228-8) — A PRE-REGISTERED AMENDMENT FROZEN BESIDE A SEALED STUDY SHIPS
      WITH ITS FORWARD BLIND READ, VERIFIED, AND THE RESULT SAYS WHICH ONE WAS APPLIED. WS.38's positive control
      compares fill time with plan fire time, which voids valid trades since live cash (11 of the 13 sealed dropped
      trades, 2.0-18.0 s fire-to-fill); AMENDMENT_A1.md (+ AMENDMENT_A1.sha256, code design_a1.py with its sha256 in
      the text) was frozen 2026-12-28 23:02 UTC beside the frozen files, before the read due at the 2027-01-06 close.
      The blind kit shipped only the folder's .py and README.md, and the brief said to use the pass bar and positive
      control exactly as SEAL.txt writes them, so the read would have run the voiding rule. Now (blind_amendments)
      every top-level AMENDMENT_*.md in the frozen folder must have its AMENDMENT_*.sha256 (the sha256sum line; a
      name in it must be the .md), the .md must hash to it, an orphan .sha256 is refused, and every code file the
      amendment names as `file`, sha256 `hex` must sit in the folder and hash to it; anything else REFUSES the read
      (blind_items: the existing critical "A SEALED FILE CHANGED" push, nothing run, queue untouched; build_blind_kit
      re-checks at launch and raises). build_blind_kit ships each amendment, its .sha256 and its named code into
      ctx/studies/<folder>/ read-only, outside the ctx size caps, and records the shipped names in the item's blind
      record. BLIND_BRIEF: pre-registered amendments in ../ctx/studies/<folder>/AMENDMENT_*.md frozen before this
      read take precedence over SEAL.txt where they say so; the agent checks the sha256 of the code an amendment
      names before running it (a mismatch is INCOMPLETE, never a run of other code) and lists what it applied in
      RESULT.json "amendments_applied". validate_blind: with amendments shipped, "amendments_applied" must be a list
      naming only shipped amendments (missing or unknown -> INVALID); with none shipped it must be absent or empty;
      the accepted RESULT records "amendments_shipped" and "amendments_applied", and blind_close logs them. No
      knob. Gate NEW tests/check_amendments.py AM1-AM9; check_forward_reads and check_study_dispatch unchanged and
      green.
v1.13 2026-12-28  dtp r637 / SD.8 — A COUNT-ONLY SHORT IS EXTENDED, NOT RE-DISPATCHED EVERY NIGHT. A forward blind read
      that is SHORT on the pass bar's minimum count alone scores nothing: WS.41 (run sd20261227T0716) came back SHORT,
      n 11 of the 15 its bar needs, "sessions_scored": [], ev and ci null, and the fifteen sessions it counted in
      "sessions_read_for_count". validate_blind refused it "INVALID (sessions_scored is empty)", so blind_close ->
      reseal_forward never ran, the item stayed due on the same span and would wake a box every night for nothing.
      Now validate_blind accepts an empty "sessions_scored" ONLY for a SHORT that (count_only_short) lists its read
      days in "sessions_read_for_count" (non-empty, every day inside the sealed span), carries "short_of", and scored
      nothing (ev null, ci null or all null); it then takes the normal blind_close -> reseal_forward path (the fixed
      BLIND_EXTEND = 10 sessions, cumulative, inside seal_span.MAX_SESSIONS = 30). Any other empty "sessions_scored"
      (a PASS or FAIL, a SHORT with no read days, a read day outside the span, an EV or CI given, no "short_of") is
      INVALID as before. The blind brief says a count-only SHORT leaves "sessions_scored" empty, lists its read days
      in "sessions_read_for_count" and sets ev and ci to null. No knob. Gate tests/check_forward_reads.py v1.1
      FR10-FR12; check_study_dispatch unchanged and green.
v1.12 2026-12-27  dtp r631 / SD.7 (Saturday brief 2026-12-26 R4 (a) and (b); REC-20261124-1/-2, REC-20261208-3,
      REC-20261209-1) — EVERY DUE FORWARD READ CAN BE SEEN AND RUN, AND AN AGENT THAT ENDS ITS TURN EARLY IS RESUMED.
      (1) THE SPAN. The forward blind read ran only an item whose queue text carried "- Sealed span: FORWARD a..b"
      AND whose frozen folder's SEAL carried FROZEN_SHA256. Six sealed reads were past their dates unread (WS.31,
      WS.32, WS.38, WS.40, WS.41, WS.42: their sealed days are written in words - "Sealed: every PARK trade from
      2026-11-30", "Sealed 12-04..12-18" - with a "Status: FORWARD to <b>"), and every item frozen FORWARD since
      2026-12-10 (WS.59-WS.73: the canonical line, but the design run's SEAL, written before the finalist existed,
      has no FROZEN_SHA256) would have been REFUSED at its date with a false "A SEALED FILE CHANGED" push (WS.59 on
      12-29). Now (legacy_forward_span) an item with no canonical line takes b from its Status "FORWARD to b" and a
      from its own words - the "- Days:" line's "Sealed" clause (a range's start, or "from <date>"), else its
      Status's "sessions from <date>" - the sealed days unchanged. A due item whose named folder has no forward seal
      is ADOPTED (adopt_check) only on proof that the finalist was frozen blind: SEAL.txt == SEAL.control.txt,
      FROZEN.json == FROZEN.control.json, FROZEN.ack's "FROZEN_RECEIVED <time> <sha>" names sha256(FROZEN.control.json),
      and that ack is after the seal and before the span's first session opened (a 09:30 ET; an ack after it is
      named OVERDUE "not provably blind", never scored and never pushed as tampering); then (adopt_seal, the
      same writer as a SHORT's re-seal) the old SEAL pair is kept as *.superseded_<YYYYMMDD>, a read-only forward
      pair pinning FROZEN_SHA256 and SPAN FORWARD a..b is written, a status.txt line, and for a worded item the
      queue gains its "- Sealed span: FORWARD a..b" line and a dated Note. A failed proof is REFUSED as before
      (critical push, nothing scored, queue untouched). A FORWARD item past its date that still cannot be read (no
      folder, no readable start, or a control-only item) is named OVERDUE in the run's NOT MEASURED and by `plan`,
      never silent. A due item's frozen folder is the earliest named folder whose SEAL spans the queue's span: a blind
      read's own folder keeps a copy of the seal it was shipped, so after a SHORT extension (WS.44, WS.48, WS.50-53,
      re-sealed 12-23 to 01-11) the latest folder by name was that stale copy and the 01-11 read would have been
      REFUSED. `plan` prints, read-only, what a run would do with each due read (ready / would re-seal /
      REFUSED / waiting for the warehouse). --no-update-queue never adopts.
      (2) THE RUNNER. WS.46 was INVALID on 12-23, 12-24 and 12-25 and WS.44 on 12-23: the agent started its replay
      in the background, ended its turn ("I'll wait for it to finish"), and claude -p exited 0 with no RESULT.json.
      The runner now starts claude with CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1 (no background job, no Monitor wait)
      and its own --session-id; when claude exits 0 with no RESULT.json and more than 120 s are left, it stops any
      leftover job of the agent (a process whose cwd is the work dir, never the runner) and resumes THAT session
      (--resume, RUNNER_RESUMES = 2 at most, inside the same RUN_S budget) with RESUME_PROMPT, each logged
      "RESUME n" in status.txt; a timeout or a failed exit is never resumed. Both briefs say: foreground only, never
      end the turn while a job of yours runs, stop only after RESULT.json. Fixed constants, no knob.
      Not in this rev (R4 (c), (d)): how an item's positive control is computed and striking WS.16 are queue/design
      decisions, not dispatcher code. Gate NEW tests/check_forward_reads.py FR1-FR9; check_study_dispatch v1.10
      unchanged and green.
v1.11 2026-12-09  dtp r609 / SD.6 (REC-20261209-7, operator-approved 2026-12-09) — THE FORWARD BLIND READ. Nothing
      scored a completed FORWARD seal: the dispatcher ran OPEN items only, and a manual flip back to OPEN would go
      through the full HOW (a new SEAL, a new FROZEN.json), so the agent could re-design. WS.46..WS.57 are re-sealed
      FORWARD 2026-12-10..2026-12-23 and nothing would have read them at the 12-23 close. Now every `run` (the same
      nightly / Friday timer, tools/friday_studies.sh; no unit change) first selects the DUE forward items: Status
      "FORWARD to ..." and a "- Sealed span: FORWARD a..b" line (the last one) whose b is on or before today and in
      the warehouse (ops.in_warehouse(b): an object under raw/candles/dt=b/, read with control's own read-only role).
      Per due item (due_blind_items, blind_precheck), BEFORE any box is taken: the item's frozen folder (the
      studies/<ID>_<date> its text names whose SEAL carries FROZEN_SHA256) must hold SEAL.txt == SEAL.control.txt
      byte for byte, FROZEN.json == FROZEN.control.json, sha256(FROZEN.control.json) == SEAL's FROZEN_SHA256 line,
      a FROZEN.ack naming that sha, and SEAL's "SPAN FORWARD a..b" == the queue's span. Any mismatch REFUSES the
      item (state "REFUSED (...)", NOT MEASURED, a critical push through morning_check.deliver; the queue is not
      touched). A due item runs first, on a box, like any item, with a BLIND kit (build_blind_kit): work/ holds ONLY
      the existing SEAL.txt, FROZEN.json and FROZEN.ack, read-only (no new SEAL is written, make_seal is never
      called for it); ctx/ the frozen folder's own code + README (its blind.py where one exists) and the shared
      tools, read-only; no queue file, no HOW block. The brief (BLIND_BRIEF) says: score the frozen finalist against
      arm A on the sealed sessions a..b only, with the item's pass bar and positive control; never write FROZEN.json,
      no design, no tuning, no past window; a pass bar minimum count not met -> "SHORT". Accepted only if
      (validate_blind): the SEAL and FROZEN.json that come back are the shipped bytes; RESULT.json was first seen on
      control after the span's close (b 16:00 ET) and after the launch; verdict PASS / FAIL / SHORT (FORWARD, or
      anything else, is a re-design path and is refused); "sessions_scored" is non-empty and inside a..b. Then
      (blind_close): PASS / FAIL -> DONE <date> — <verdict>, <outcome> as today; SHORT under 30 sessions -> the span
      grows by the next 10 sessions (seal_span.extend_forward; cumulative, cap seal_span.MAX_SESSIONS = 30), the
      queue's "- Sealed span:" line is replaced, Status "FORWARD to <new end>", a dated Note, the old SEAL.txt /
      SEAL.control.txt renamed *.superseded_<YYYYMMDD> and a new pair written (make_forward_seal: FROZEN_SHA256
      pinned, SPAN FORWARD a..<new end>), read-only, a status.txt line; SHORT at 30 -> DONE <date> — UNDERPOWERED,
      KEEP. RESULT.json is written in the existing format (RESULT_KEYS; window_ev / window_ci copied from the
      frozen folder's own RESULT.json when the blind read leaves them out) plus mode "forward_blind_read", span,
      frozen_sha256. Never routed to OTVpro. Gate: tests/check_study_dispatch.py v1.10 FB1-FB8 (red on 050ea78).
v1.10 2026-11-24  dtp r582 / SD.5 — EVERY ITEM GETS THE SHARED STUDY TOOLS. The kit shipped a prior study folder only
      when the item's own text named it (`studies/<name>` or a backticked `<name>_<dddd>`): WS.14 named the pricer
      folder on its Data line and got it; WS.33 (11-23) did not, rebuilt a weaker pricer on the box and went
      INVALID; WS.36's fill model was soft without WS.19's fill kit; every item skipped the C1-C4 report because
      ~/reviews/cash_candidates_20261121 is outside studies/ and was never shipped. Now SHARED_CTX (one constant,
      one line per tool, paths under ~/reviews) ships with EVERY item, read-only, at ../ctx/<path>, before the
      item's own prior folders and inside CTX_TOTAL_MAX; the brief lists them and says to use them, not rebuild.
      Every ctx walk skips the CTX_SKIP_DIRS caches (__pycache__, cache, ws1415_cache, tape: WS.19's 47 MB tape
      would otherwise eat the cap). The operator, 2026-11-24: "Yes". Gate: tests/check_study_dispatch.py v1.9 C1-C4.
v1.9  2026-11-22  dtp r573 / SD.4 — THE FRIDAY RUN NEVER CLAIMS OR STOPS A BOX THAT WAS RUNNING WHEN IT STARTED.
      v1.8 gave that rule to `--nightly` only, so the Friday 17:15 run could still claim a box the conductor HELD
      (a drain that did not verify) or one the operator is on, and stop an idle running box as "idle unclaimed".
      Now both modes take ONE snapshot of the fleet at the first pick (running_at_start): a box running then and
      not this run's own is never claimed (no ssh, no wake, no claim file) and never stopped, on every later pick
      too; `--nightly` keeps v1.8's wider skip (any running box that is not this run's). Friday's idle stop is
      left only for a box that came up after the start and was not taken. Gate: tests/check_study_dispatch.py
      v1.8 N8 (red on r572); A1b, A2, A3 and H3 re-pointed to the rule.
v1.8  2026-11-22  dtp r572 / SD.3 — THE QUEUE RUNS EVERY WEEKNIGHT TOO, AT MOST THREE AT A TIME, PARK AND RUNAWAY FIRST.
      The operator, 2026-11-21: "Our studies going forward now should primarily focus on maximizing the PNL on those
      two trade set ups [PARK and Runaway] ... That should be our number one focus on our nightly studies. I say
      nightly because the amount of studies that I wanna try is gonna take more than a weekend to find the answer."
      · `run --nightly` (tools/friday_studies.sh, Mon-Thu after the daily recap, deadline 07:30 ET the next morning):
        at most NIGHTLY_MAX_PARALLEL (3) items run at once (a freed box takes the next item, so the night is not
        capped at three items, only at three agents in parallel); a box that is RUNNING when the run starts is not
        claimed and not stopped (the conductor HOLDS a box whose drain did not verify, and the operator may be on
        one); nothing idle is stopped. NIGHTLY_MAX_PARALLEL is a constant here, never a config key or env knob: on
        2026-11-15 eleven parallel agents used up the operator's plan. Friday (no --nightly) is unchanged: one item
        per box, idle boxes stopped.
      · PRIORITY. An item declares its setup on ONE line in its own text (the parent's text for a sub-item):
        `- Setup: PARK`, `- Setup: RunawayContinuation` or `- Setup: Runaway, Hunt` (the format the 2026-11-22 queue
        items WS.25-WS.36 carry). The names are SETUP_NAMES' keys exactly (case and spelling),
        comma-separated; `fleet` means no one setup. An item whose line names PARK or Runaway runs first (tier 0);
        everything else after (tier 1), each tier in queue order, so `- Depends:` still decides within it. No line,
        two lines, or a name outside the list is tier 1 and `plan` says why. The title is never read for this.
v1.7  2026-11-21  dtp r568 / SD.2 — THE POLL READS A BOX WHOSE STUDY HAS NOT FINISHED. The operator, 2026-11-21: "We
      definitely want those missed studies today." The poll ran `stat` on SEAL.txt FROZEN.json RESULT.json
      AMENDMENTS.txt; the last two do not exist until late, so stat exited 1 and the poll read rc 1 as an unreachable
      box: no FROZEN.ack was ever sent, all seven 11-20 items (WS.13-WS.19) stopped INCOMPLETE and seven boxes were
      held to the deadline (the 11-21 Saturday brief R2). poll_cmd() ends with "; true", so only ssh's own failure
      reads as unreachable. tests/check_study_dispatch.py v1.6 P1-P2 run the real command under bash.
v1.6  2026-11-19  dtp r567 / SD.1 — A SUB-ITEM STATUS WITH "]" IN IT IS READ AND REWRITTEN WHOLE. The operator,
      2026-11-19: "Yes, fix the bug". The sub-item pattern read the status as "no ] up to the ] at the end of the
      line", so it stopped at the first "]", and a status carrying an interval ("-$606/trade [-882, -177]") never
      matched: WS.6a-6d fell back to the parent's OPEN and the Friday
      11-20 dispatch would have re-run four items that are FORWARD to 11-27 (WS.6d already ran twice, folders
      _20261113 and _20261114). set_status had the same pattern, so a rewrite APPENDED a second [Status: ...]
      instead of replacing the first. A greedy ".* up to the last ]" is not enough: WS.6d's status sits
      mid-line, followed by "Hypothesis: ...", so nothing anchors it to the end of the line. _status_spans() now
      scans brackets by depth: every "[Status: " group ends at its balancing "]", wherever it sits on the line
      (an unbalanced group runs to the last "]" on the line). The LAST group is the status (an older append left
      the newest one last); set_status replaces that group in place and drops any earlier ones, or appends one
      when the line has none. tests/check_study_dispatch.py v1.5 B1-B4 (red on r566).
v1.5  2026-11-15  dtp r563 / B5.10 (hygiene item 10) — CRM IS AN ORDINARY BOX. NEVER_BOXES and its two uses go: the
      operator, 2026-11-14, on the Claude session on CRM: "I launched it once to prove to you it's installed by default.
      It's not 'my session'". The dispatcher now treats CRM like any other box (claims still decide who is skipped).
v1.4  2026-11-15  dtp r562 / B5.9 (hygiene item 9, the 11-14 Saturday brief section 5) — ONE BOX PATH. The box's OTV5
      clone was typed five times (the hold flag twice, the venv three times: runner.sh, the brief, the cleanup);
      BOX_REPO is the one copy and BOX_VENV_BIN / BOX_HOLD_FLAG are built from it. runner.sh, the brief and the
      cleanup command are byte-identical to v1.3. check_const_parity P10-P12 pin BOX_REPO to fleet.REMOTE_HOME_REL,
      BOX_HOLD_FLAG to OTV5 midnight_halt.HOLD_FLAG's default, and friday_studies.sh's 1650 to RTH_END.
v1.3  2026-11-14  dtp r555 / AM.9 + brief R4 — THE SEAL IS THE DISPATCHER'S, AND THE ORDER IS PROVEN ON CONTROL.
      The operator, 2026-11-14: "Yes" (R4) and "fix the top 10 today" (the amnesty bucket). Up to v1.2 the agent
      wrote SEAL.txt, FROZEN.json and RESULT.json itself and the order was read from box mtimes: WS.3 was refused
      for writing FROZEN before SEAL, WS.6d's honest append to its seal moved the mtime, and mtimes are settable.
      · The dispatcher writes SEAL.txt (SEALED_AT in UTC, ITEM_SHA256, the item text as sealed) on CONTROL before the
        kit ships; the kit carries the same file, read-only on the box. The control copy and its sha are the seal of
        record. The agent never writes it.
      · The agent writes FROZEN.json first. The first poll that sees it pulls it to control (FROZEN.control.json),
        records its sha and the CONTROL time, and drops FROZEN.ack in the agent's work dir; the agent waits for that
        ack before it scores a sealed day.
      · A result is accepted only if: the SEAL that comes back is byte-identical to control's; FROZEN.json was seen on
        control at a poll BEFORE the one that first saw RESULT.json; the FROZEN.json that comes back is the one
        control recorded; seal < frozen < result on control's clock. Box mtimes are recorded, never trusted.
      · Code fixes after the freeze are appended to AMENDMENTS.txt (counted in state.json); SEAL and FROZEN never
        change.
      · The runner passes --permission-mode acceptEdits --add-dir <work> (WS.6d: "the FROZEN.json write was refused
        by the session's permission layer").
      · now_et() goes through dtp ettime (AM.12): no naive fallback.
      NOT DONE: the sealed-day market data is not embargoed (the agent reads the warehouse itself); the ack makes
      the honest order provable, it does not stop a dishonest agent from peeking.
v1.2v1.2  2026-11-13  dtp r553 / SAT.9 — THE LAUNCH RETURNS. The first Friday run (17:15 ET) timed out launching WS.1 on
      AMD and WS.2 on AMZN after 120 s each: the launch command ended an AND-list with `... && nohup setsid bash
      runner.sh > runner.log 2>&1 < /dev/null &`, and bash backgrounds the whole list in a subshell that holds ssh's
      stdout until the runner ends (seen on AMZN: the subshell alive beside runner.sh). The failed launch then cleaned
      the box and took the next item, so every item would have failed. launch_cmd() now starts the runner with
      `setsid -f` and no `&`; tests/check_study_dispatch.py K4 runs it for real under bash with a runner that sleeps.
v1.1  2026-11-13  dtp r552 / SAT.9 — THE QUEUE RUNS FRIDAY NIGHT, AND AN ITEM CAN WAIT FOR OTHERS. The operator,
      2026-11-13: "Yes, don't wait until Sunday to do that study. Add it to the rest" (the studies start Friday
      17:15 ET from the control timer dtp-study-dispatch, tools/friday_studies.sh, deadline Saturday 02:30 ET, so
      the 03:00 brief digests finished results). Four changes:
      · `- Depends: WS.1, WS.2` on an item: it launches only after every item it names has finished (in this run,
        or already closed in the queue), on the box the last one frees (or a freshly claimed box when none is
        active). Its brief carries each dependency's verdict, outcome, one line, recommendation and study folder,
        and the folders ship in its kit. When no dependency PASSED it is marked DONE "nothing passed, not run"
        and no box is used. A dependency still OPEN at the end (failed, invalid, not started) leaves it OPEN,
        NOT MEASURED, with the reason.
      · THE MIDNIGHT BACKSTOP. Every box halts itself at 00:00 ET (OTV5 warehouse/midnight_halt.py) unless
        ~/options-trader/data/NO_MIDNIGHT_HALT exists. A Friday-night study runs across midnight, so runner.sh
        writes that flag (content "study_dispatch", only when no flag exists) and the cleanup removes it only when
        its content is ours: an operator's own hold is never touched.
      · THE POWER AUDIT. dtp-power-audit (hourly 17:05-08:05 ET, --notify) pages on any box up outside the
        window. Every box this run claims is acknowledged in its ack file (logs/power_ack.txt, "SYM DAY
        study_dispatch <run>") for each ET day it is held, so a study box does not page; an ack covers one day.
      · `--max-run-min N` (default 180) is the per-item cap.
v1.0  2026-11-11  dtp r549 / SAT.8 — THE SATURDAY STUDY QUEUE RUNS ON THE BOXES, IN PARALLEL.
      The operator, 2026-11-11, on the queue not fitting the brief's time: "What about just waking more boxes at
      the 0300 to run these studies in parallel?" r548 ran ~/reviews/WEEKEND_STUDIES.md on control after
      sections 1-5, one heavy job at a time, which left about 30 minutes: one or two of nine items a week.
      This tool gives every OPEN item (a sub-item such as WS.6a counts as its own) its own stopped box and a
      bounded headless `claude -p` study agent there, then collects, validates, cleans and stops.

WHAT IT DOES (`run`, started Friday 17:15 ET by the control timer dtp-study-dispatch via tools/friday_studies.sh
since v1.1; the Saturday brief starts it itself only as a fallback):
  1. REFUSES during RTH (Mon-Fri 08:45-16:50 ET, the box-research-recruits window).
  2. Parses the queue. One OPEN item per box (v1.5: CRM is an ordinary box); a box with someone else's claim in
     ~/reviews/box_claims is skipped. It writes its own claim (O_EXCL) for every box it takes.
  3. Every power call (start / stop) goes through ec2ops (the one logged power chokepoint) under
     flock /tmp/claude-fleet.lock. Unassigned, unclaimed boxes that are running are stopped.
  4. Ships a kit to ~/study_<run>/<ID>/ on the box: brief.txt (the item, the queue's HOW block, the rules),
     runner.sh, ctx/ (~/reviews/*.csv, the queue file, v1.10 the SHARED_CTX tools read-only, the prior study
     folders the item names; text only, caches skipped).
     runner.sh stops optionsbot and candle-feed, reads the research token from SSM with the box's venv boto3
     (never printed, never copied from control), and runs `timeout N claude -p` with stdin closed.
  5. v1.3: SEAL.txt is written by the dispatcher on control (into ~/reviews/studies/<ID>_<YYYYMMDD>/) BEFORE the
     kit ships, and ships read-only. Polls: the first that sees FROZEN.json pulls it to control (FROZEN.control.json),
     records its sha and control's time, and writes FROZEN.ack for the agent; the first that sees RESULT.json is
     recorded too. A finished item is pulled and validated on control's records: the returned SEAL.txt and
     FROZEN.json byte-identical to control's, FROZEN seen at an earlier poll than RESULT, seal < frozen < result on
     control's clock (box mtimes are never trusted). RESULT.json must carry n, ev, ci, window_ev, window_ci,
     verdict, outcome. AMENDMENTS.txt (append-only) is allowed and noted.
  6. CLEANUP ON EVERY EXIT PATH (finish, timeout, failure, exception): kill the claude session, remove
     ~/study_<run> and ~/.claude/projects/-home-ubuntu-study-<run>*, delete s3://<bucket>/study_dispatch/<run>/,
     stop the box, release the claim. A freed box takes the next queued item while time allows.
  7. Writes WEEKEND_STUDIES.md statuses itself (DONE / FORWARD; INVALID or failed items stay OPEN) and a
     state.json + summary.md in --out, which `wait` prints for the brief's sections 6 and 7.

COMMANDS:
  run      [--deadline HH:MM] [--out DIR] [--queue F] [--only SYM,..] [--max N] [--max-run-min M]
           [--no-update-queue] [--no-stop-idle] [--nightly]
  wait     [--deadline HH:MM] [--out DIR]      block until `run` finishes (or the deadline), print the summary
  status   [--out DIR]
  cleanup  [--run RUN_ID]                      clean + stop + release every box claimed by study_dispatch
  plan     [--queue F]                         print the OPEN items in dispatch order (tier, setup), touch nothing

It lands nothing, sends nothing, and never writes a repo.
"""
import argparse
import fcntl
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
UTC = timezone.utc

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:  # pragma: no cover
    ET = None

HOME = os.path.expanduser("~")
DTP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUEUE = os.path.join(HOME, "reviews", "WEEKEND_STUDIES.md")
STUDIES = os.path.join(HOME, "reviews", "studies")
CLAIMS = os.path.join(HOME, "reviews", "box_claims")
FLEET_LOCK = "/tmp/claude-fleet.lock"
DEFAULT_OUT = os.path.join(HOME, "study_dispatch_runs")
OWNER = "study_dispatch"
RTH_START = (8, 45)                       # box-research-recruits: done by 08:45 ET ...
RTH_END = (16, 50)                        # ... and from 16:50 ET after self-close
MARGIN_S = 25 * 60                        # every box is killed this long before the deadline
MIN_RUN_S = 45 * 60                       # an item is not started with less than this left
MAX_RUN_S = 3 * 3600                      # per-item cap
POLL_S = 60
CTX_FILE_MAX = 2 * 1024 * 1024
CTX_TOTAL_MAX = 40 * 1024 * 1024
CTX_EXT = (".md", ".txt", ".json", ".csv", ".py")
# v1.10 (SD.5): shipped with EVERY item, read-only, at ../ctx/<path> on the box (path under ~/reviews). Adding a
# shared tool is one line here. Keep the whole list well inside CTX_TOTAL_MAX (1.9 MB on 2026-11-24).
SHARED_CTX = (
    ("studies/pricer_ws1415_v11_20261122", "the shared tick-level option pricer v1.1 (replay.py, wdata.py, control.py)"),
    ("studies/WS.19_20261121", "WS.19's fill-or-miss kit on the r133 live entry ladder (sim.py, common.py, extract.py)"),
    ("cash_candidates_20261121", "the C1-C4 cash books: PREREG.md, AMENDMENTS.txt, SEAL.txt (never re-define them)"),
    ("runaway_watch_20261122", "the sealed Runaway watch (WATCH.md, NOTES.txt, SEAL.txt)"),
)
CTX_SKIP_DIRS = ("__pycache__", "cache", "ws1415_cache", "tape")   # v1.10: data caches never ship
RESULT_KEYS = ("n", "ev", "ci", "window_ev", "window_ci", "verdict", "outcome")
NIGHTLY_MAX_PARALLEL = 3                  # v1.8: agents at once on a weeknight. A constant, never a knob (2026-11-15)
BLIND_EXTEND = 10                         # v1.11: sessions added to a SHORT forward seal at a time (cap: seal_span.MAX_SESSIONS)
RUNNER_RESUMES = 2                        # v1.12: an agent that ends its turn with no RESULT.json is resumed at most this often
SESSION_OPEN = (9, 30)                    # v1.12: a sealed session opens at 09:30 ET (the frozen ack must come before)
BLIND_VERDICTS = ("PASS", "FAIL", "SHORT")
BLIND_RESULT_KEYS = ("n", "ev", "ci", "verdict", "outcome", "sessions_scored")
AMENDMENT_RX = re.compile(r"^AMENDMENT_[A-Za-z0-9_.-]+\.md$")        # v1.14: a pre-registered amendment beside a frozen study
AMENDMENT_CODE_RX = re.compile(r"`([A-Za-z0-9_.-]+\.(?:py|sh))`\s*,?\s*sha256\s*`?([0-9a-f]{64})`?")
SPAN_CLOSE = (16, 0)                      # a sealed session is closed at 16:00 ET (half days are no sessions)
# v1.8: the names a `- Setup:` line may carry, exactly as written -> the strategy they mean. `fleet` = no one setup.
SETUP_NAMES = {"PARK": "PARK", "Runaway": "RunawayContinuation", "RunawayContinuation": "RunawayContinuation",
               "Hunt": "LiquidityHunt", "LiquidityHunt": "LiquidityHunt", "OGAP": "OGAP", "fleet": "fleet"}
PRIORITY_SETUPS = ("PARK", "RunawayContinuation")    # the operator's two setups (2026-11-21): their items run first


# ── time ────────────────────────────────────────────────────────────────────────────────────────────────────
def now_et():
    """AM.12: through the ET boundary helper (dtp ettime.now_et, always aware); no naive fallback."""
    if DTP not in sys.path:
        sys.path.insert(0, DTP)
    import ettime
    return ettime.now_et()


def in_rth(dt):
    """True inside the weekday window when boxes trade or wake for trading (08:45-16:50 ET, Mon-Fri)."""
    if dt.weekday() >= 5:
        return False
    hm = (dt.hour, dt.minute)
    return RTH_START <= hm < RTH_END


def deadline_dt(hhmm, base):
    h, m = (int(x) for x in hhmm.split(":"))
    d = base.replace(hour=h, minute=m, second=0, microsecond=0)
    if d <= base:
        d += timedelta(days=1)
    return d


# ── the queue file ──────────────────────────────────────────────────────────────────────────────────────────
_SEC = re.compile(r"^### (WS\.\d+)\b.*$", re.M)
_SUB = re.compile(r"^- \*\*(WS\.\d+[a-z])\b", re.M)
_STATUS = re.compile(r"^- Status: (.*)$", re.M)
_DEPENDS = re.compile(r"^- Depends: (.*)$", re.M)
_ID = re.compile(r"WS\.\d+[a-z]?")
_FOLDER = re.compile(r"\((/[^()]*?/studies/[^()\s]+)\)")
BOX_REPO = "/home/ubuntu/options-trader"     # v1.4: the box's OTV5 clone (/home/ubuntu + fleet.REMOTE_HOME_REL; P10)
BOX_VENV_BIN = BOX_REPO + "/venv/bin"
BOX_HOLD_FLAG = BOX_REPO + "/data/NO_MIDNIGHT_HALT"   # OTV5 warehouse/midnight_halt.py HOLD_FLAG's default (P11)
HOLD_MARK = "study_dispatch"
_SUBSTATUS_OPEN = "[Status: "


def _status_spans(line):
    """-> [(start, end)] of every "[Status: ...]" group on a bullet line, end past its closing "]". v1.6: a group
    ends at the "]" that balances its "[" (a status may carry "[-882, -177]"), wherever it sits on the line; an
    unbalanced group runs to the last "]" on the line, and one with no "]" after it is not a status."""
    spans, i = [], 0
    while True:
        s = line.find(_SUBSTATUS_OPEN, i)
        if s < 0:
            return spans
        depth, end = 0, None
        for j in range(s, len(line)):
            if line[j] == "[":
                depth += 1
            elif line[j] == "]":
                depth -= 1
                if depth == 0:
                    end = j + 1
                    break
        if end is None:
            k = line.rfind("]")
            if k <= s:
                return spans
            end = k + 1
        spans.append((s, end))
        i = end


def sub_status(line):
    """The status on a sub-item's bullet line (the last [Status: ...] group), or None when it has none."""
    sp = _status_spans(line)
    if not sp:
        return None
    s, e = sp[-1]
    return line[s + len(_SUBSTATUS_OPEN): e - 1].strip()


def how_block(text):
    m = re.search(r"^## HOW AN ITEM IS RUN.*?(?=^## |\Z)", text, re.M | re.S)
    return m.group(0).strip() if m else ""


def parse_queue(text):
    """-> [{id, title, status, text, parent}] for every item and sub-item under ## QUEUE (not ## DONE)."""
    q = text.split("## QUEUE", 1)[-1].split("\n## DONE", 1)[0]
    secs = list(_SEC.finditer(q))
    items = []
    for i, m in enumerate(secs):
        body = q[m.start(): secs[i + 1].start() if i + 1 < len(secs) else len(q)]
        body = body.split("\n---", 1)[0].rstrip()
        st = _STATUS.search(body)
        status = st.group(1).strip() if st else "OPEN"
        title = m.group(0)[4:].strip()
        dp = _DEPENDS.search(body)
        depends = _ID.findall(dp.group(1)) if dp else []
        subs = list(_SUB.finditer(body))
        if not subs:
            items.append({"id": m.group(1), "title": title, "status": status, "text": body, "parent": None,
                          "depends": depends})
            continue
        shared = body[: subs[0].start()].rstrip()
        for j, s in enumerate(subs):
            line_end = body.find("\n- ", s.start() + 1)
            sub_txt = body[s.start(): line_end if line_end > 0 else len(body)].rstrip()
            ss = sub_status(sub_txt.splitlines()[0])
            sub_st = ss if ss is not None else ("OPEN" if status.startswith("OPEN") else status)
            items.append({"id": s.group(1), "title": f"{title} / {s.group(1)}", "status": sub_st,
                          "text": shared + "\n" + sub_txt, "parent": m.group(1), "depends": depends})
    return items


def open_items(items):
    return [it for it in items if it["status"].upper().startswith("OPEN")]


_SETUP = re.compile(r"^- Setup: (.*)$", re.M)


def item_setups(item):
    """v1.8 -> (strategies, problem). strategies: the list a single `- Setup:` line names (SETUP_NAMES' values), or
    None with the reason when the item has no line, more than one, an empty one or a name outside SETUP_NAMES."""
    lines = _SETUP.findall(item.get("text") or "")
    if not lines:
        return None, "no `- Setup:` line"
    if len(lines) > 1:
        return None, "%d `- Setup:` lines (one only)" % len(lines)
    names = [x.strip() for x in lines[0].split(",")]
    bad = [x for x in names if x not in SETUP_NAMES]
    if not names or bad:
        return None, "`- Setup:` names %s outside %s" % (bad or ["(nothing)"], ", ".join(SETUP_NAMES))
    return [SETUP_NAMES[x] for x in names], ""


def priority_tier(item):
    """v1.8: 0 when the item's `- Setup:` line names PARK or Runaway, else 1 (the title is never read)."""
    got, _why = item_setups(item)
    return 0 if got and any(x in PRIORITY_SETUPS for x in got) else 1


def prioritize(items):
    """v1.8: tier 0 (PARK / Runaway) first, then tier 1; queue order kept inside each tier (a stable sort)."""
    return sorted(items, key=priority_tier)


def set_status(text, item_id, status):
    """Rewrite one item's status in the queue text. Sub-items carry a trailing [Status: ...] on their bullet."""
    if re.fullmatch(r"WS\.\d+", item_id):
        pat = re.compile(r"(^### " + re.escape(item_id) + r"\b.*?^- Status: )([^\n]*)", re.M | re.S)
        new, n = pat.subn(lambda m: m.group(1) + status, text, count=1)
        return new if n else text
    m = re.compile(r"^- \*\*" + re.escape(item_id) + r"\b[^\n]*", re.M).search(text)
    if not m:
        return text
    line = m.group(0)
    sp = _status_spans(line)
    if not sp:
        new = f"{line.rstrip()} [Status: {status}]"
    else:
        s, e = sp[-1]
        new = line[:s] + f"[Status: {status}]" + line[e:]
        for s, e in reversed(sp[:-1]):              # older groups an append left behind, with their leading space
            while s > 0 and line[s - 1] in " \t":
                s -= 1
            new = new[:s] + new[e:]
    return text[:m.start()] + new + text[m.end():]


def roll_parent(text, parent):
    """A parent with sub-items is DONE only when every sub-item is DONE or FORWARD."""
    subs = [it for it in parse_queue(text) if it["parent"] == parent]
    if subs and all(not it["status"].upper().startswith("OPEN") for it in subs):
        return set_status(text, parent, "DONE (all sub-items closed; see each)")
    return text


# ── claims and the fleet lock ───────────────────────────────────────────────────────────────────────────────
def claim(sym, run_id, claims_dir=None):
    claims_dir = claims_dir or CLAIMS
    os.makedirs(claims_dir, exist_ok=True)
    p = os.path.join(claims_dir, sym)
    try:
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError:
        return False
    with os.fdopen(fd, "w") as fh:
        fh.write(f"{OWNER} {run_id}: Saturday study queue item on this box; "
                 f"{now_et():%Y-%m-%d %H:%M:%S} ET\n")
    return True


def claim_owner(sym, claims_dir=None):
    try:
        return open(os.path.join(claims_dir or CLAIMS, sym)).read().split(":", 1)[0].strip()
    except OSError:
        return None


def release(sym, run_id, claims_dir=None):
    claims_dir = claims_dir or CLAIMS
    if claim_owner(sym, claims_dir) == f"{OWNER} {run_id}":
        os.remove(os.path.join(claims_dir, sym))
        return True
    return False


@contextmanager
def fleet_lock(path=FLEET_LOCK):
    fh = open(path, "a")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fh, fcntl.LOCK_UN)
        fh.close()


# ── the real fleet / ssh (tests pass a fake with the same methods) ──────────────────────────────────────────
class RealOps:
    def __init__(self):
        sys.path.insert(0, DTP)
        import fleet, ssh_util, ec2ops, instance_registry, config  # noqa: E401
        self.fleet_mod, self.ssh_util, self.ec2ops, self.reg, self.config = \
            fleet, ssh_util, ec2ops, instance_registry, config
        self.bucket = getattr(config, "WAREHOUSE_BUCKET", "")
        # the power audit's acknowledgement file (tools/fleet_power_audit.py ACK_PATH); fakes have none
        self.ack_path = os.environ.get("OT_POWER_ACK", os.path.join(DTP, "logs", "power_ack.txt"))

    def fleet(self):
        return self.fleet_mod.get_fleet()

    def _ids(self, syms):
        mapping, _ = self.reg.discover(list(syms))
        return [mapping[s]["instance_id"] for s in syms if mapping.get(s, {}).get("instance_id")]

    def start(self, syms):
        ids = self._ids(syms)
        with fleet_lock():
            self.ec2ops.start(ids)
            self.ec2ops.wait_state(ids, "running")

    def stop(self, syms):
        ids = self._ids(syms)
        with fleet_lock():
            self.ec2ops.stop(ids)
            r = self.ec2ops.wait_state(ids, "stopped")
        return sum(1 for v in r.values() if v), len(ids)

    def ssh(self, ip, cmd, timeout=120):
        return self.ssh_util.ssh_run(ip, cmd, timeout=timeout)

    def push(self, ip, local, remote):
        return self.ssh_util.scp_push(ip, local, remote, timeout=300)

    def pull(self, ip, remote, local):
        return self.ssh_util.scp_pull(ip, remote, local, timeout=600)

    def now(self):
        return now_et()

    def sleep(self, s):
        time.sleep(s)

    def in_warehouse(self, day):
        """v1.11: the session DAY is in the warehouse (an object under raw/candles/dt=DAY/; control's read-only role)."""
        try:
            import boto3
            r = boto3.client("s3").list_objects_v2(Bucket=self.bucket, Prefix=f"raw/candles/dt={day}/", MaxKeys=1)
            return int(r.get("KeyCount", 0)) > 0
        except Exception:                              # unreadable: wait for the next night, never score blind
            return False

    def alert(self, kind, text):
        """v1.11: a push through control's alert router (morning_check.deliver; direct Telegram when it is down)."""
        tools = os.path.join(DTP, "tools")
        if tools not in sys.path:
            sys.path.insert(0, tools)
        import morning_check
        return morning_check.deliver(kind, text)


# ── what runs on the box ────────────────────────────────────────────────────────────────────────────────────
# v1.12 (SD.7): what a resumed agent is told (no double quote, no dollar sign: it sits inside the runner's quotes)
RESUME_PROMPT = ("Your previous turn ended before RESULT.json was written in this directory, so nothing has been "
                 "recorded. Any job you left running in the background was stopped. Continue the same task from the "
                 "files you already wrote: run every command in the foreground (split a long job into steps that "
                 "each finish inside the Bash timeout), never end your turn while a job of yours is running, and "
                 "stop only after RESULT.json is written (INCOMPLETE if you cannot finish).")
FOREGROUND_RULE = ("- Foreground only: run every command in the foreground and wait for it (split a long job into steps "
                   "that each\n  finish inside the Bash timeout). Never start a background job and never end your "
                   "turn while a job of\n  yours is still running: when your turn ends the run ends, and a run with no "
                   "RESULT.json is INVALID.\n")

RUNNER = r'''#!/bin/bash
# study_dispatch runner (dtp tools/study_dispatch.py). Runs ON a recruited box: bash -l runner.sh RUN_S
export HISTFILE=/dev/null VERTIGO_UNATTENDED=1
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D" || exit 1
RUN_S="${1:-3600}"
echo "START $(date -u +%FT%TZ)" > status.txt
echo $$ > runner.pid
sudo -n systemctl stop optionsbot candle-feed >/dev/null 2>&1; echo "SERVICES_STOPPED rc=$?" >> status.txt
# v1.1: the box halts itself at 00:00 ET unless this flag exists (OTV5 midnight_halt.py). Ours only if none is there;
# the cleanup removes it only when it still says study_dispatch.
HOLD=@@BOX_HOLD_FLAG@@
if [ ! -e "$HOLD" ] && [ -d "$(dirname "$HOLD")" ]; then echo "study_dispatch $(date -u +%FT%TZ)" > "$HOLD" && echo "HOLD_SET" >> status.txt; fi
PY=$(ls @@BOX_VENV_BIN@@/python3 /home/ubuntu/*/venv/bin/python3 2>/dev/null | head -1)
TOK=$("$PY" -c 'import boto3;print(boto3.client("ssm",region_name="us-east-2").get_parameter(Name="/otv5/claude_research_token",WithDecryption=True)["Parameter"]["Value"])' 2>/dev/null)
if [ -z "$TOK" ]; then echo "NO_TOKEN" >> status.txt; echo "exit=97 $(date -u +%FT%TZ)" >> status.txt; exit 0; fi
CL=$(command -v claude || echo "$HOME/.local/bin/claude")
mkdir -p work && cd work || exit 1
chmod a-w SEAL.txt 2>/dev/null; [ -f SEAL.txt ] && echo "SEAL_PRESENT" >> ../status.txt
# v1.12 (SD.7): no background jobs, the agent's own session id, and a turn that ends before RESULT.json is resumed
T0=$(date +%s)
SID=$(cat /proc/sys/kernel/random/uuid 2>/dev/null || "$PY" -c 'import uuid;print(uuid.uuid4())')
env -u ANTHROPIC_API_KEY -u ANTHROPIC_AUTH_TOKEN CLAUDE_CODE_OAUTH_TOKEN="$TOK" CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1 \
  timeout "$RUN_S" "$CL" -p "$(cat ../brief.txt)" --session-id "$SID" \
  --max-turns 300 --allowedTools "Bash,Read,Write,Edit,Glob,Grep" --permission-mode acceptEdits --add-dir "$PWD" \
  </dev/null > ../claude_out.txt 2>&1
rc=$?
n=0
while [ "$rc" = 0 ] && [ ! -f RESULT.json ] && [ "$n" -lt @@RESUMES@@ ]; do
  left=$(( RUN_S - ( $(date +%s) - T0 ) ))
  [ "$left" -gt 120 ] || break
  k=0; for pp in /proc/[0-9]*; do                  # the agent's leftover jobs (cwd here), never this runner
    q=${pp#/proc/}; [ "$q" != "$$" ] && [ "$(readlink "$pp/cwd" 2>/dev/null)" = "$PWD" ] && kill "$q" 2>/dev/null && k=$((k+1))
  done
  n=$((n+1)); echo "RESUME $n $(date -u +%FT%TZ) (no RESULT.json; ${left}s left; ${k} leftover job(s) stopped)" >> ../status.txt
  env -u ANTHROPIC_API_KEY -u ANTHROPIC_AUTH_TOKEN CLAUDE_CODE_OAUTH_TOKEN="$TOK" CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1 \
    timeout "$left" "$CL" -p "@@RESUME_PROMPT@@" --resume "$SID" \
    --max-turns 300 --allowedTools "Bash,Read,Write,Edit,Glob,Grep" --permission-mode acceptEdits --add-dir "$PWD" \
    </dev/null >> ../claude_out.txt 2>&1
  rc=$?
done
unset TOK
echo "exit=$rc $(date -u +%FT%TZ)" >> ../status.txt
'''.replace("@@BOX_HOLD_FLAG@@", BOX_HOLD_FLAG).replace("@@BOX_VENV_BIN@@", BOX_VENV_BIN).replace(
    "@@RESUMES@@", str(RUNNER_RESUMES)).replace("@@RESUME_PROMPT@@", RESUME_PROMPT)

BRIEF_HEAD = """You are a study-only research agent recruited onto one of Vertigo Capital's trading boxes for the Saturday
study queue (run {run_id}). Nobody is watching and nobody can answer a question. Do the study, write the files,
then stop.

WHERE YOU WORK: only inside {work} (your current directory). Context is in ../ctx (the queue file
WEEKEND_STUDIES.md, ~/reviews CSVs, and the prior study folders this item names). Never write anywhere else.
{shared}
RULES (the operator's; not negotiable):
- READ ONLY outside your directory. No git, no systemctl, no sudo, no config or service changes, no edits to any
  file under ~/options-trader. Never write to S3. Never print or copy a token, credential or environment block.
- Data: the S3 warehouse (bucket {bucket}) read with this box's own role, via
  {box_venv_bin}/python and boto3. Market data is TastyTrade's (the warehouse). No
  yfinance, no other source. No TastyTrade calls from here: if data you need is missing, list it in RESULT.json
  "data_gaps" and carry on with what exists.
- Filter the OTV4TEST fleet's rows out of every warehouse measurement: sys.path.insert(0,
  "{box_repo}/tests"); from warehouse_source import mainline.
- Stream; do not materialise large data. This box has little memory. Use nice -n 10 for long python runs.
{foreground}- Fees go BESIDE EV, never inside it. Lead with the window EV and its interval. Say n every time.
- Blind discipline. THE SEAL IS ALREADY WRITTEN: SEAL.txt in your directory was written by the dispatcher on control
  ("SEALED_AT <UTC>", the item's hash and text) before you started. It is read-only. Never edit, move or rewrite it;
  where the HOW block below says "write SEAL.txt", that step is done for you.
  1. Tune only on the unsealed days, then write FROZEN.json FIRST, BEFORE you compute or look at any outcome on a
     sealed day: the frozen rule, the sealed days and the pass bar (copied from the item).
  2. WAIT for the file FROZEN.ack to appear beside it (the dispatcher writes it once control holds FROZEN.json's
     hash; check every 15 s, up to 10 minutes). If it never appears, write RESULT.json with "verdict": "INCOMPLETE".
  3. Then the single blind run on the sealed days, and RESULT.json last. Never re-tune after the blind run.
  4. FROZEN.json never changes after the ack. A code fix after it (a crash, never a rule change) is APPENDED as one
     line to AMENDMENTS.txt: "<UTC> <what changed and why>".
- You have about {minutes} minutes. If you cannot finish, still write RESULT.json with "verdict": "INCOMPLETE".

FILES YOU MUST WRITE in {work}:
  FROZEN.json (then wait for FROZEN.ack), README.md (short: method, data, caveats), AMENDMENTS.txt only if
  needed, and LAST of all RESULT.json:
  {{"id": "{item_id}", "n": <blind n>, "ev": <blind EV per trade>, "ci": [lo, hi], "window_ev": <EV per trade
   over the window>, "window_ci": [lo, hi], "fees_per_trade": <beside EV>, "verdict": "PASS"|"FAIL"|"FORWARD"|
   "INCOMPLETE", "outcome": "TUNE"|"TRIM"|"KEEP"|"NONE", "forward_to": "<YYYY-MM-DD or empty>",
   "one_line": "<one plain sentence>", "recommendation": "<the TUNE change or the TRIM, for the operator's yes>",
   "data_gaps": [..]}}
  FORWARD means too few fresh days to seal: write the pre-registration into README.md and set forward_to.

THE QUEUE'S RULES:
{how}

YOUR ITEM ({item_id}):
{item}
"""


def make_seal(item, run_id, sealed_at_utc):
    """v1.3 (AM.9): the seal of record, written by the dispatcher on control before the agent exists."""
    body = item["text"]
    return (f"SEALED_AT {sealed_at_utc}\n"
            f"SEALED_BY study_dispatch run {run_id}, on control, before the agent started\n"
            f"ITEM {item['id']}\n"
            f"ITEM_SHA256 {hashlib.sha256(body.encode()).hexdigest()}\n"
            f"--- the item as sealed (its sealed days and pass bar are the pre-registration) ---\n{body}\n")


def shared_note(shared):
    """v1.10: the brief's line on the shared tools that shipped (shared = [(path, what)])."""
    if not shared:
        return ""
    return ("SHARED TOOLS (shipped with every item, read-only; use these, never rebuild one; a ~/reviews/<path> in the item\n"
            "is ../ctx/<path> here): " + "; ".join(f"../ctx/{p} = {w}" for p, w in shared) + ".\n")


def build_brief(item, how, run_id, bucket, minutes, work, shared=()):
    return BRIEF_HEAD.format(run_id=run_id, work=work, bucket=bucket or "(config.WAREHOUSE_BUCKET)",
                             minutes=minutes, item_id=item["id"], how=how, item=item["text"],
                             box_venv_bin=BOX_VENV_BIN, box_repo=BOX_REPO, shared=shared_note(shared),
                             foreground=FOREGROUND_RULE)


def _prior_dirs(item_text, studies=None):
    studies = studies or STUDIES
    names = set(re.findall(r"studies/([A-Za-z0-9_.-]+)", item_text))
    names |= set(re.findall(r"`([a-z][a-z0-9_]*_\d{4})`", item_text))
    return sorted(n for n in names if os.path.isdir(os.path.join(studies, n)))


def build_kit(item, how, run_id, bucket, minutes, kit_dir, queue_path, studies=None, seal_text=None):
    """Write brief.txt, runner.sh, work/SEAL.txt (v1.3) and ctx/ into kit_dir and return a .tar.gz path."""
    studies = studies or STUDIES
    work = f"/home/ubuntu/study_{run_id}/{item['id']}/work"
    os.makedirs(os.path.join(kit_dir, "ctx", "studies"), exist_ok=True)
    if seal_text is not None:
        os.makedirs(os.path.join(kit_dir, "work"), exist_ok=True)
        open(os.path.join(kit_dir, "work", "SEAL.txt"), "w").write(seal_text)
    open(os.path.join(kit_dir, "runner.sh"), "w").write(RUNNER)
    reviews = os.path.dirname(studies)
    total = 0
    srcs = [queue_path] + sorted(os.path.join(reviews, f) for f in os.listdir(reviews) if f.endswith(".csv"))
    for s in srcs:
        if os.path.isfile(s):
            shutil.copy2(s, os.path.join(kit_dir, "ctx", os.path.basename(s)))
            total += os.path.getsize(s)

    def ship(src_dir, read_only=False):
        nonlocal total
        for root, dirs, files in os.walk(src_dir):
            dirs[:] = sorted(d for d in dirs if d not in CTX_SKIP_DIRS)
            for f in sorted(files):
                p = os.path.join(root, f)
                sz = os.path.getsize(p)
                if not f.endswith(CTX_EXT) or sz > CTX_FILE_MAX or total + sz > CTX_TOTAL_MAX:
                    continue
                dst = os.path.join(kit_dir, "ctx", os.path.relpath(p, reviews))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(p, dst)
                if read_only:
                    os.chmod(dst, 0o444)
                total += sz

    shared = [(p, w) for p, w in SHARED_CTX if os.path.isdir(os.path.join(reviews, p))]   # v1.10 (SD.5): first
    for p, _w in shared:
        ship(os.path.join(reviews, p), read_only=True)
    for name in _prior_dirs(item["text"], studies):
        if os.path.join("studies", name) not in {p for p, _w in shared}:
            ship(os.path.join(studies, name))
    open(os.path.join(kit_dir, "brief.txt"), "w").write(build_brief(item, how, run_id, bucket, minutes, work, shared))
    tgz = kit_dir.rstrip("/") + ".tar.gz"
    with tarfile.open(tgz, "w:gz") as t:
        t.add(kit_dir, arcname=item["id"])
    return tgz


def launch_cmd(root, iid, run_s):
    """v1.2: the runner is started by `setsid -f` (it forks; nothing is backgrounded with `&`). v1.0/v1.1 ended an
    AND-list with `... && nohup setsid bash runner.sh > runner.log ... &`: bash backgrounds the WHOLE list in a subshell
    that keeps ssh's stdout open until the runner ends, so ssh never returned and every launch timed out at 120 s
    (2026-11-13 17:15, the first Friday run)."""
    return (f"cd {root} && tar xzf {iid}.tar.gz && rm -f {iid}.tar.gz && cd {iid} || exit 1; "
            f"nohup setsid -f bash -l runner.sh {run_s} > runner.log 2>&1 < /dev/null; sleep 3; "
            f"cat {root}/{iid}/status.txt 2>/dev/null")


def box_root(run_id):
    return f"/home/ubuntu/study_{run_id}"


def cleanup_cmd(run_id, bucket):
    root = box_root(run_id)
    py = ("import boto3,sys;b=sys.argv[1];c=boto3.client('s3');"
          "ks=[o['Key'] for p in c.get_paginator('list_objects_v2').paginate(Bucket=b,Prefix='study_dispatch/"
          + run_id + "/') for o in p.get('Contents',[])];"
          "[c.delete_object(Bucket=b,Key=k) for k in ks];print('S3_SCRATCH_DELETED',len(ks))")
    s3 = (f"{BOX_VENV_BIN}/python -c {shlex.quote(py)} {shlex.quote(bucket)} 2>/dev/null "
          f"|| echo S3_SCRATCH_UNCHECKED") if bucket else "echo S3_SCRATCH_UNCHECKED"
    return (f"pkill -TERM -u ubuntu -f '[c]laude -p' ; sleep 2 ; pkill -KILL -u ubuntu -f '[c]laude -p' ; "
            f"for f in {root}/*/runner.pid; do [ -f \"$f\" ] && kill \"$(cat \"$f\")\" 2>/dev/null; done ; "
            f"rm -rf {root} ; rm -rf /home/ubuntu/.claude/projects/-home-ubuntu-study-{run_id}* ; {s3} ; "
            f"if [ -f {BOX_HOLD_FLAG} ] && head -c 14 {BOX_HOLD_FLAG} | grep -q '^{HOLD_MARK}'; then "
            f"rm -f {BOX_HOLD_FLAG} && echo HOLD_CLEARED; fi ; "
            f"echo CLEAN_DONE ; ls -d {root} /home/ubuntu/.claude/projects/-home-ubuntu-study-{run_id}* 2>/dev/null"
            f" | sed 's/^/LEFT /'")


def file_sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest() if os.path.exists(p) else None


def _t(x):
    try:
        return datetime.fromisoformat(x) if x else None
    except (TypeError, ValueError):
        return None


def validate(dest, seal_sha, proof=None):
    """-> (ok, reason, result). v1.3 (AM.9): the order is proven from CONTROL's records, never box mtimes.
    proof: {seal_at, frozen_sha, frozen_at, result_at, frozen_with_result} as the dispatcher recorded them."""
    proof = proof or {}
    rp = os.path.join(dest, "RESULT.json")
    if not os.path.exists(rp):
        return False, "no RESULT.json", None
    try:
        res = json.load(open(rp))
    except ValueError as e:
        return False, f"RESULT.json unreadable ({e})", None
    if str(res.get("verdict", "")).upper() == "INCOMPLETE":
        return False, "the agent reported INCOMPLETE", res
    missing = [k for k in RESULT_KEYS if k not in res]
    if missing:
        return False, f"RESULT.json lacks {missing}", res
    sp = os.path.join(dest, "SEAL.txt")
    if seal_sha is None or not os.path.exists(sp):
        return False, "no SEAL.txt came back from the box", res
    if file_sha(sp) != seal_sha:
        return False, "SEAL.txt changed after the dispatcher wrote it", res
    if "SEALED_AT" not in open(sp).read():
        return False, "SEAL.txt has no SEALED_AT timestamp line", res
    if not proof.get("frozen_sha"):
        return False, "no FROZEN.json was seen on control before the result", res
    if proof.get("frozen_with_result"):
        return False, "FROZEN.json and RESULT.json first appeared at the same poll: the order cannot be shown", res
    if file_sha(os.path.join(dest, "FROZEN.json")) != proof["frozen_sha"]:
        return False, "FROZEN.json changed after control recorded it", res
    s, f, r = _t(proof.get("seal_at")), _t(proof.get("frozen_at")), _t(proof.get("result_at"))
    if not (s and f and r and s < f < r):
        return False, (f"control's order is not SEAL < FROZEN < RESULT ({proof.get('seal_at')}, "
                       f"{proof.get('frozen_at')}, {proof.get('result_at')})"), res
    return True, "ok", res


# ── v1.11 (SD.6): the forward blind read ────────────────────────────────────────────────────────────────────
def _seal_span_mod():
    tools = os.path.dirname(os.path.abspath(__file__))
    for p in (DTP, tools):
        if p not in sys.path:
            sys.path.insert(0, p)
    import seal_span
    return seal_span


_SPAN_LINE = re.compile(r"^- Sealed span: FORWARD (\d{4}-\d\d-\d\d)\.\.(\d{4}-\d\d-\d\d)\b.*$", re.M)
_SEAL_SPAN = re.compile(r"^SPAN FORWARD (\d{4}-\d\d-\d\d)\.\.(\d{4}-\d\d-\d\d)\b", re.M)
_SEAL_FROZEN = re.compile(r"^FROZEN_SHA256 ([0-9a-f]{64})\b", re.M)


def forward_span(item_text):
    """-> (a, b) from the item's LAST "- Sealed span: FORWARD a..b" line, or None."""
    got = _SPAN_LINE.findall(item_text or "")
    return got[-1] if got else None


def seal_fields(seal_text):
    """-> {frozen_sha, span: (a, b) | None} from a forward SEAL's FROZEN_SHA256 and SPAN lines."""
    f = _SEAL_FROZEN.search(seal_text or "")
    sp = _SEAL_SPAN.search(seal_text or "")
    return {"frozen_sha": f.group(1) if f else None, "span": (sp.group(1), sp.group(2)) if sp else None}


def frozen_folder(item, studies=None):
    """The item's frozen study folder: a studies/<ID>_<date> its text names whose SEAL.txt carries FROZEN_SHA256
    (the latest by name when several do; v1.12: for a due item, the EARLIEST whose SEAL's SPAN is its span, first),
    else None."""
    studies = studies or STUDIES
    names = set(re.findall(r"/studies/(" + re.escape(item["id"]) + r"_\d{8})\b", item.get("text") or ""))
    good, match = [], []
    want = (item["blind"]["start"], item["blind"]["end"]) if item.get("blind") else None
    for n in sorted(names):
        sp = os.path.join(studies, n, "SEAL.txt")
        try:
            sf = seal_fields(open(sp, encoding="utf-8").read())
        except OSError:
            continue
        if sf["frozen_sha"]:
            good.append(os.path.join(studies, n))
            if want and sf["span"] == want:
                match.append(os.path.join(studies, n))
    # v1.12: a blind read's own folder (<ID>_<day>, named in the Status it wrote) holds a COPY of the seal it was
    # shipped; after a SHORT the frozen folder is re-sealed to the longer span and the copy is not. The folder whose
    # SEAL spans the queue's span is the frozen one (WS.44/48/50-53: copies 12-10..12-23, the seal 12-10..01-11).
    # The earliest such folder is the design run's own (the copies come after it); none matching -> the latest, as before.
    return match[0] if match else (good[-1] if good else None)


def span_close(b):
    """The ET moment the span's last session closes."""
    d = datetime.strptime(b, "%Y-%m-%d")
    return d.replace(hour=SPAN_CLOSE[0], minute=SPAN_CLOSE[1], tzinfo=ET)


_FWD_TO = re.compile(r"^FORWARD to (\d{4}-\d\d-\d\d)\b")
_DAYS_LINE = re.compile(r"^- Days: (.*)$", re.M)
_SEALED_CLAUSE = re.compile(r"\bSealed\b\s*[:=]?\s*(.*)")         # the Days line's "Sealed ..." clause (capital S)
_LEG_RANGE = re.compile(r"\b(\d{4}-\d\d-\d\d|\d\d-\d\d)\.\.(?:\d{4}-\d\d-\d\d|\d\d-\d\d)\b")
_LEG_FROM = re.compile(r"\bfrom (\d{4}-\d\d-\d\d|\d\d-\d\d)\b")
_STATUS_FROM = re.compile(r"\bsessions from (\d{4}-\d\d-\d\d)\b")
_CONTROL_ONLY = re.compile(r"^- Run \(control only", re.M)
_ACK_LINE = re.compile(r"^FROZEN_RECEIVED (\S+) ([0-9a-f]{64})\b", re.M)
_SEALED_AT = re.compile(r"^SEALED_AT (\S+)", re.M)
_ANY_SPAN_LINE = re.compile(r"^- Sealed span: .*$", re.M)


def legacy_forward_span(item_text, status):
    """v1.12: -> (a, b, how) for a FORWARD item with no "- Sealed span: FORWARD" line, from its own words, or None.
    b = the Status's "FORWARD to b"; a = the start of the "- Days:" line's "Sealed" clause (its first range's start or
    "from <date>", whichever comes first; a year-less MM-DD takes b's year, one year back if that falls after b), else
    the Status's "sessions from <date>". The sealed days are not changed, only read."""
    m = _FWD_TO.match(status or "")
    if not m:
        return None
    b, a, how = m.group(1), None, ""
    dm = _DAYS_LINE.search(item_text or "")
    cm = _SEALED_CLAUSE.search(dm.group(1)) if dm else None
    if cm:
        hits = [x for x in (_LEG_RANGE.search(cm.group(1)), _LEG_FROM.search(cm.group(1))) if x]
        if hits:
            first = min(hits, key=lambda x: x.start())
            a, how = first.group(1), "Days: Sealed .. " + first.group(0)
    if a is None:
        sm = _STATUS_FROM.search(status or "")
        if sm:
            a, how = sm.group(1), "Status: " + sm.group(0)
    if a is None:
        return None
    if len(a) == 5:
        a = f"{b[:4]}-{a}" if f"{b[:4]}-{a}" <= b else f"{int(b[:4]) - 1}-{a}"
    return (a, b, how) if a <= b else None


def due_blind_items(items, today, in_warehouse=None, overdue=None):
    """-> (due, waiting). due: FORWARD items whose last "- Sealed span: FORWARD a..b" ends on or before TODAY with b in
    the warehouse, each a copy with blind={a, b}; waiting: [(id, why)] for spans ended but not in the warehouse yet.
    v1.12: an item with no such line takes its span from its own words (legacy_forward_span; blind["legacy"] holds
    how); one past its "FORWARD to" date that cannot be read, or a control-only item, is appended to OVERDUE
    [(id, why)] when a list is given - named, never silent."""
    due, waiting = [], []
    for it in items:
        if not it["status"].upper().startswith("FORWARD"):
            continue
        sp, legacy = forward_span(it["text"]), None
        if not sp:
            fw = _FWD_TO.match(it["status"])
            if not fw or fw.group(1) > str(today):
                continue
            got = legacy_forward_span(it["text"], it["status"])
            if _CONTROL_ONLY.search(it["text"] or ""):
                if overdue is not None:
                    overdue.append((it["id"], f"FORWARD to {fw.group(1)} has passed; a control-only item (its Run "
                                              f"line), never dispatched to a box - run it by hand"))
                continue
            if not got:
                if overdue is not None:
                    overdue.append((it["id"], f"FORWARD to {fw.group(1)} has passed, but no sealed start can be read "
                                              f"(no \"- Sealed span: FORWARD\" line, no \"Sealed .. from/..\" words)"))
                continue
            sp, legacy = got[:2], got[2]
        if sp[1] > str(today):
            continue
        if in_warehouse is not None and not in_warehouse(sp[1]):
            waiting.append((it["id"], f"the span's last session {sp[1]} is not in the warehouse yet"))
            continue
        x = dict(it)
        x["blind"] = {"start": sp[0], "end": sp[1]}
        if legacy:
            x["blind"]["legacy"] = legacy
        x["depends"] = []                              # its dependencies closed before it was frozen
        due.append(x)
    return due, waiting


def blind_precheck(folder, span):
    """-> (ok, why, info{seal_sha, frozen_sha}). The frozen folder's seal and finalist are exactly what was sealed."""
    if not folder or not os.path.isdir(folder):
        return False, "no frozen study folder (no studies/<ID>_<date> with a FROZEN_SHA256 seal)", {}
    p = {k: os.path.join(folder, k) for k in ("SEAL.txt", "SEAL.control.txt", "FROZEN.json", "FROZEN.control.json",
                                               "FROZEN.ack")}
    for k in p:
        if not os.path.exists(p[k]):
            return False, f"{k} missing in {folder}", {}
    if open(p["SEAL.txt"], "rb").read() != open(p["SEAL.control.txt"], "rb").read():
        return False, "SEAL.txt differs from SEAL.control.txt", {}
    if open(p["FROZEN.json"], "rb").read() != open(p["FROZEN.control.json"], "rb").read():
        return False, "FROZEN.json differs from FROZEN.control.json", {}
    sf = seal_fields(open(p["SEAL.control.txt"], encoding="utf-8").read())
    fsha = file_sha(p["FROZEN.control.json"])
    if not sf["frozen_sha"]:
        return False, "the SEAL carries no FROZEN_SHA256 line", {}
    if fsha != sf["frozen_sha"]:
        return False, f"FROZEN sha {fsha[:12]} differs from the seal's FROZEN_SHA256 {sf['frozen_sha'][:12]}", {}
    if fsha not in open(p["FROZEN.ack"], encoding="utf-8").read():
        return False, "FROZEN.ack does not name the frozen sha", {}
    if sf["span"] != (span["start"], span["end"]):
        return False, (f"the SEAL's SPAN {sf['span']} differs from the queue's Sealed span "
                       f"{span['start']}..{span['end']}"), {}
    return True, "ok", {"seal_sha": file_sha(p["SEAL.control.txt"]), "frozen_sha": fsha}


def adopt_folder(item, studies=None):
    """v1.12: the newest studies/<ID>_<date> the item's text names that holds SEAL.txt, SEAL.control.txt,
    FROZEN.json, FROZEN.control.json and FROZEN.ack (the design run's frozen folder), else None."""
    studies = studies or STUDIES
    names = sorted(set(re.findall(r"/studies/(" + re.escape(item["id"]) + r"_\d{8})\b", item.get("text") or "")))
    need = ("SEAL.txt", "SEAL.control.txt", "FROZEN.json", "FROZEN.control.json", "FROZEN.ack")
    good = [os.path.join(studies, n) for n in names if all(os.path.exists(os.path.join(studies, n, k)) for k in need)]
    return good[-1] if good else None


def _iso(t):
    return datetime.fromisoformat(t.replace("Z", "+00:00"))


def adopt_check(folder, span):
    """v1.12: -> (ok, why, info{frozen_sha, acked}). A design run's frozen folder may take a forward seal only on proof
    the finalist was frozen blind: the seal and finalist pairs byte-equal, FROZEN.ack's FROZEN_RECEIVED naming
    sha256(FROZEN.control.json), acked after the seal and before the span's first session opened (a 09:30 ET)."""
    if not folder or not os.path.isdir(folder):
        return False, "no frozen study folder", {}
    p = {k: os.path.join(folder, k) for k in ("SEAL.txt", "SEAL.control.txt", "FROZEN.json", "FROZEN.control.json",
                                               "FROZEN.ack")}
    for k in p:
        if not os.path.exists(p[k]):
            return False, f"{k} missing in {folder}", {}
    if open(p["SEAL.txt"], "rb").read() != open(p["SEAL.control.txt"], "rb").read():
        return False, "SEAL.txt differs from SEAL.control.txt", {}
    if open(p["FROZEN.json"], "rb").read() != open(p["FROZEN.control.json"], "rb").read():
        return False, "FROZEN.json differs from FROZEN.control.json", {}
    seal = open(p["SEAL.control.txt"], encoding="utf-8").read()
    if seal_fields(seal)["frozen_sha"]:
        return False, "the SEAL already carries FROZEN_SHA256 (a forward seal) - not a design seal to adopt", {}
    fsha = file_sha(p["FROZEN.control.json"])
    am = _ACK_LINE.search(open(p["FROZEN.ack"], encoding="utf-8").read())
    if not am:
        return False, "FROZEN.ack has no FROZEN_RECEIVED line", {}
    if am.group(2) != fsha:
        return False, f"FROZEN.ack names {am.group(2)[:12]}, FROZEN.control.json is {fsha[:12]}", {}
    try:
        acked = _iso(am.group(1))
        sm = _SEALED_AT.search(seal)
        sealed = _iso(sm.group(1)) if sm else None
    except (ValueError, AttributeError):
        return False, "the ack or seal time cannot be read", {}
    a = datetime.strptime(span["start"], "%Y-%m-%d").replace(hour=SESSION_OPEN[0], minute=SESSION_OPEN[1], tzinfo=ET)
    if acked >= a:
        return False, (f"{ACK_LATE}: the finalist was acked {am.group(1)}, after the span's first session opened "
                       f"({span['start']} 09:30 ET)"), {}
    if sealed is None or sealed > acked:
        return False, "the design SEAL is missing its SEALED_AT or is later than the ack", {}
    return True, "ok", {"frozen_sha": fsha, "acked": am.group(1)}


ACK_LATE = "not provably blind"     # v1.12: an ack after the span opened is OVERDUE (named), not a tamper push


def classify_due(item, studies=None):
    """v1.12: what a run does with one due forward read -> (kind, folder, info): "ready" (blind_precheck passes; info =
    its info), "adopt" (adopt_check passes; info = its info), "refused" (info = why) or "overdue" (info = why)."""
    folder = frozen_folder(item, studies)
    if folder is None:
        cand = adopt_folder(item, studies)
        if cand is not None:
            ok, why, info = adopt_check(cand, item["blind"])
            if not ok and why.startswith(ACK_LATE):
                return "overdue", cand, f"{why}; a human decides how it is read"
            return ("adopt", cand, info) if ok else ("refused", cand, f"cannot adopt: {why}")
        if item["blind"].get("legacy"):
            return "overdue", None, ("past its date, but no study folder named in its text holds SEAL / FROZEN.json "
                                     "/ FROZEN.ack - nothing frozen to score")
    good, why, info = blind_precheck(folder, item["blind"])
    return ("ready", folder, info) if good else ("refused", folder, why)


def blind_amendments(folder):
    """v1.14: -> (ok, why, [{name, sha, sha_file, code: [(file, sha)]}]) for the frozen folder's top-level
    AMENDMENT_*.md. Each needs AMENDMENT_*.sha256 (the sha256sum line; a file name in it must be the .md) and must
    hash to it; an orphan .sha256 is refused; every code file the amendment names as `file`, sha256 `hex` must be in
    the folder and hash to it. Any failure -> (False, why, [])."""
    try:
        names = sorted(os.listdir(folder))
    except OSError as e:
        return False, f"cannot list {folder} ({e})", []
    out = []
    for n in names:
        if n.startswith("AMENDMENT_") and n.endswith(".sha256") and n[:-len(".sha256")] + ".md" not in names:
            return False, f"{n} has no {n[:-len('.sha256')]}.md beside it", []
    for n in names:
        if not AMENDMENT_RX.match(n) or not os.path.isfile(os.path.join(folder, n)):
            continue
        shf = n[:-len(".md")] + ".sha256"
        if shf not in names:
            return False, f"amendment {n} has no {shf} (it cannot be verified)", []
        parts = open(os.path.join(folder, shf), encoding="utf-8", errors="replace").read().split()
        want = parts[0].lower() if parts else ""
        if not re.fullmatch(r"[0-9a-f]{64}", want):
            return False, f"{shf} holds no sha256", []
        if len(parts) > 1 and parts[1].lstrip("*") != n:
            return False, f"{shf} names {parts[1]}, not {n}", []
        got = file_sha(os.path.join(folder, n))
        if got != want:
            return False, f"amendment {n} sha256 {got[:12]} does not match {shf} ({want[:12]})", []
        text = open(os.path.join(folder, n), encoding="utf-8", errors="replace").read()
        code = []
        for f, csha in AMENDMENT_CODE_RX.findall(text):
            cp = os.path.join(folder, f)
            if os.path.basename(f) != f or not os.path.isfile(cp):
                return False, f"amendment {n} names code {f}, which is not in the frozen folder", []
            if file_sha(cp) != csha:
                return False, f"amendment {n} names {f} sha256 {csha[:12]}, the file is {file_sha(cp)[:12]}", []
            if (f, csha) not in code:
                code.append((f, csha))
        out.append({"name": n, "sha": want, "sha_file": shf, "code": code})
    return True, "ok", out


def amendments_note(folder, amendments):
    """v1.14: the brief's amendment paragraph: the rule always, the shipped list (or none)."""
    fn = os.path.basename(folder.rstrip("/"))
    rule = ("PRE-REGISTERED AMENDMENTS: an amendment in ../ctx/studies/" + fn + "/AMENDMENT_*.md that was frozen before "
            "this read takes precedence over SEAL.txt\n  where it says so (and only there). Before you run the code an "
            "amendment names, check its sha256 (sha256sum) against the one the\n  amendment gives; if it differs, do not "
            "run it or anything in its place: write RESULT.json with \"verdict\": \"INCOMPLETE\". List every\n  amendment "
            "you applied in RESULT.json \"amendments_applied\" (file names; [] when none).")
    if not amendments:
        return rule + "\n  Shipped with this read: none."
    lines = []
    for a in amendments:
        code = "; ".join(f"code {f} sha256 {c}" for f, c in a["code"]) or "no code named"
        lines.append(f"  - ../ctx/studies/{fn}/{a['name']} (sha256 {a['sha']}, as {a['sha_file']}; {code})")
    return rule + "\n  Shipped with this read, verified on control:\n" + "\n".join(lines)


BLIND_BRIEF = """You are a study-only research agent recruited onto one of Vertigo Capital's trading boxes for ONE FORWARD
BLIND READ (run {run_id}). Nobody is watching and nobody can answer a question. Score, write the files, then stop.

THIS IS NOT A STUDY. The design is finished and frozen. In {work} you have, READ-ONLY: SEAL.txt (the item as sealed,
its pass bar, its sealed span), FROZEN.json (the frozen finalist, written before the seal) and FROZEN.ack (control's
receipt of FROZEN.json's hash). Never edit, move, rewrite or re-create any of the three. The frozen folder's own
code is read-only in ../ctx/studies/{folder} (use its blind / replay script where one exists; copy it into {work}
to run it).{shared}

{amendments}

DO EXACTLY THIS:
- Score the frozen finalist in FROZEN.json against arm A (the book as traded) on the sealed sessions
  {start}..{end} ONLY ({n_sessions} sessions: {sessions}). No other day: no design day, no past window, no re-score.
- Use the item's pass bar and positive control exactly as SEAL.txt writes them, except where a pre-registered
  amendment above says otherwise. No new arm, no tuning, no threshold
  change, no re-design, no FROZEN.json. A crash fix (never a rule change) is appended to AMENDMENTS.txt.
- If the pass bar names a minimum count (n, trades, exits, refusals, skips) and the sealed sessions hold fewer, the
  verdict is "SHORT" (say which count and how many in "short_of"); control extends the seal, never you. A SHORT on
  the count alone scores nothing: "sessions_scored": [], "ev": null, "ci": null, and the sessions you read to count
  listed in "sessions_read_for_count" (only days inside {start}..{end}); without them it is INVALID.

RULES (the operator's; not negotiable):
- READ ONLY outside your directory. No git, no systemctl, no sudo, no config or service changes, no edits to any
  file under {box_repo}. Never write to S3. Never print or copy a token, credential or environment block.
- Data: the S3 warehouse (bucket {bucket}) read with this box's own role, via {box_venv_bin}/python and boto3,
  TastyTrade data only; no yfinance, no TastyTrade calls. Missing data goes in "data_gaps".
- Filter the OTV4TEST fleet's rows out: sys.path.insert(0, "{box_repo}/tests"); from warehouse_source import mainline.
- Stream; this box has little memory; nice -n 10 for long runs. Fees BESIDE EV, never inside it. Say n every time.
{foreground}- You have about {minutes} minutes. If you cannot finish, write RESULT.json with "verdict": "INCOMPLETE".

WRITE in {work}: README.md (short: what was scored, data, caveats), AMENDMENTS.txt only if needed, and LAST
RESULT.json:
  {{"id": "{item_id}", "n": <sealed n>, "ev": <sealed EV of the bar's metric>, "ci": [lo, hi],
   "sessions_scored": ["YYYY-MM-DD", ...] (only days inside {start}..{end}), "fees_per_trade": <beside EV>,
   "sessions_read_for_count": ["YYYY-MM-DD", ...] (a count-only SHORT only: the days counted, inside the span),
   "amendments_applied": ["AMENDMENT_....md", ...] (the pre-registered amendments you applied; [] when none),
   "verdict": "PASS"|"FAIL"|"SHORT"|"INCOMPLETE", "outcome": "TUNE"|"TRIM"|"KEEP"|"NONE",
   "short_of": "<the minimum count and what the sealed sessions held, or empty>",
   "positive_control": <what it reproduced>, "one_line": "<one plain sentence>",
   "recommendation": "<the TUNE change or the KEEP, for the operator's yes>", "data_gaps": [..]}}

THE ITEM'S RECORD (the seal, as shipped):
{seal}
"""


def build_blind_brief(item, folder, run_id, bucket, minutes, work, seal_text, shared=(), amendments=()):
    ss = _seal_span_mod()
    b = item["blind"]
    sess = ss.sessions_between(b["start"], b["end"])
    return BLIND_BRIEF.format(run_id=run_id, work=work, folder=os.path.basename(folder.rstrip("/")),
                              shared=("\n" + shared_note(shared).rstrip()) if shared else "",
                              start=b["start"], end=b["end"], n_sessions=len(sess), sessions=", ".join(sess),
                              box_repo=BOX_REPO, box_venv_bin=BOX_VENV_BIN, minutes=minutes, item_id=item["id"],
                              bucket=bucket or "(config.WAREHOUSE_BUCKET)", seal=seal_text,
                              foreground=FOREGROUND_RULE, amendments=amendments_note(folder, amendments))


def build_blind_kit(item, folder, run_id, bucket, minutes, kit_dir, studies=None):
    """v1.11: work/ = the frozen folder's SEAL.control.txt (as SEAL.txt), FROZEN.control.json (as FROZEN.json) and
    FROZEN.ack, all read-only; ctx/ = the folder's code + README and the shared tools, read-only. No queue file, no
    HOW block, no new seal. v1.14: the folder's pre-registered amendments (blind_amendments, verified: a mismatch
    raises and nothing is built) ship with their .sha256 and named code into ctx/studies/<folder>/ read-only, outside
    the size caps; item["blind"]["amendments"] records the shipped names. -> the .tar.gz path."""
    good, why, amendments = blind_amendments(folder)
    if not good:
        raise RuntimeError(f"AMENDMENT REFUSED: {why}")
    studies = studies or STUDIES
    reviews = os.path.dirname(studies)
    work = f"/home/ubuntu/study_{run_id}/{item['id']}/work"
    os.makedirs(os.path.join(kit_dir, "work"), exist_ok=True)
    seal_text = open(os.path.join(folder, "SEAL.control.txt"), encoding="utf-8").read()
    for src, dst in (("SEAL.control.txt", "SEAL.txt"), ("FROZEN.control.json", "FROZEN.json"),
                     ("FROZEN.ack", "FROZEN.ack")):
        d = os.path.join(kit_dir, "work", dst)
        shutil.copyfile(os.path.join(folder, src), d)
        os.chmod(d, 0o444)
    open(os.path.join(kit_dir, "runner.sh"), "w").write(RUNNER)
    total = 0

    def ship(src_dir, exts):
        nonlocal total
        for root, dirs, files in os.walk(src_dir):
            dirs[:] = sorted(x for x in dirs if x not in CTX_SKIP_DIRS)
            for f in sorted(files):
                p = os.path.join(root, f)
                sz = os.path.getsize(p)
                if not f.endswith(exts) or sz > CTX_FILE_MAX or total + sz > CTX_TOTAL_MAX:
                    continue
                dst = os.path.join(kit_dir, "ctx", os.path.relpath(p, reviews))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(p, dst)
                os.chmod(dst, 0o444)
                total += sz

    shared = [(p, w) for p, w in SHARED_CTX if os.path.isdir(os.path.join(reviews, p))]
    for p, _w in shared:
        ship(os.path.join(reviews, p), CTX_EXT)
    ship(folder, (".py", "README.md"))
    for a in amendments:                               # v1.14: always shipped, never dropped by a size cap
        for f in [a["name"], a["sha_file"]] + [c for c, _x in a["code"]]:
            dst = os.path.join(kit_dir, "ctx", os.path.relpath(os.path.join(folder, f), reviews))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.exists(dst):
                os.chmod(dst, 0o644)
            shutil.copyfile(os.path.join(folder, f), dst)
            os.chmod(dst, 0o444)
    if isinstance(item.get("blind"), dict):
        item["blind"]["amendments"] = [a["name"] for a in amendments]
    open(os.path.join(kit_dir, "brief.txt"), "w").write(
        build_blind_brief(item, folder, run_id, bucket, minutes, work, seal_text, shared, amendments))
    tgz = kit_dir.rstrip("/") + ".tar.gz"
    with tarfile.open(tgz, "w:gz") as t:
        t.add(kit_dir, arcname=item["id"])
    return tgz


def count_only_short(res, allowed):
    """v1.13: -> None when RESULT is a count-only SHORT (verdict SHORT, nothing scored: "sessions_scored" empty, ev
    null, ci null or all null; "short_of" present; "sessions_read_for_count" a non-empty list of days all inside the
    sealed span `allowed`), else the reason it is not one."""
    if str(res.get("verdict", "")).upper() != "SHORT":
        return "sessions_scored is empty"
    rd = res.get("sessions_read_for_count")
    if not isinstance(rd, list) or not rd:
        return "sessions_scored is empty and a SHORT lists no sessions_read_for_count"
    outside = sorted(str(x) for x in rd if str(x) not in allowed)
    if outside:
        return f"sessions_read_for_count holds days outside the sealed span: {outside[:5]}"
    ci = res.get("ci")
    if res.get("ev") is not None or not (ci is None or (isinstance(ci, list) and all(x is None for x in ci))):
        return "sessions_scored is empty but an EV or CI was given (a count-only SHORT scores nothing)"
    if not res.get("short_of"):
        return "sessions_scored is empty and the SHORT names no short_of"
    return None


def validate_blind(dest, seal_sha, frozen_sha, span, proof=None, amendments=None):
    """-> (ok, reason, result). v1.11: the shipped SEAL and FROZEN came back unchanged, RESULT was first seen on control
    after the span's close and the launch, the verdict is PASS / FAIL / SHORT and only sealed sessions were scored.
    v1.13: an empty "sessions_scored" is accepted only for a count-only SHORT (count_only_short).
    v1.14: `amendments` = the names the kit shipped; "amendments_applied" must be a list of shipped names (required when
    any shipped; absent or [] when none), and the accepted RESULT records amendments_shipped and amendments_applied."""
    proof = proof or {}
    rp = os.path.join(dest, "RESULT.json")
    if not os.path.exists(rp):
        return False, "no RESULT.json", None
    try:
        res = json.load(open(rp))
    except ValueError as e:
        return False, f"RESULT.json unreadable ({e})", None
    verdict = str(res.get("verdict", "")).upper()
    if verdict == "INCOMPLETE":
        return False, "the agent reported INCOMPLETE", res
    if verdict not in BLIND_VERDICTS:
        return False, f"verdict {verdict or '(none)'} is not PASS / FAIL / SHORT (a blind read never re-designs)", res
    missing = [k for k in BLIND_RESULT_KEYS if k not in res]
    if missing:
        return False, f"RESULT.json lacks {missing}", res
    if file_sha(os.path.join(dest, "SEAL.txt")) != seal_sha:
        return False, "SEAL.txt did not come back as shipped", res
    if file_sha(os.path.join(dest, "FROZEN.json")) != frozen_sha:
        return False, "FROZEN.json did not come back as shipped (the frozen finalist changed)", res
    ss = _seal_span_mod()
    allowed = set(ss.sessions_between(span["start"], span["end"]))
    got = res.get("sessions_scored")
    if not isinstance(got, list):
        return False, "sessions_scored is empty", res
    if not got:
        why = count_only_short(res, allowed)
        if why:
            return False, why, res
    outside = sorted(str(x) for x in got if str(x) not in allowed)
    if outside:
        return False, f"scored days outside the sealed span {span['start']}..{span['end']}: {outside[:5]}", res
    shipped = list(amendments or [])
    applied = res.get("amendments_applied")
    if applied is None and not shipped:
        applied = []
    if not isinstance(applied, list):
        return False, (f"RESULT.json does not list the amendments it applied (\"amendments_applied\"; shipped: "
                       f"{shipped})"), res
    unknown = [str(x) for x in applied if str(x) not in shipped]
    if unknown:
        return False, f"amendments_applied names {unknown[:3]}, not shipped with this read (shipped: {shipped})", res
    res["amendments_shipped"], res["amendments_applied"] = shipped, [str(x) for x in applied]
    r, launched = _t(proof.get("result_at")), _t(proof.get("launched_at"))
    if not r or (launched and r <= launched) or r <= span_close(span["end"]):
        return False, (f"RESULT.json was not first seen on control after the launch and the span's close "
                       f"({proof.get('result_at')}, close {span['end']} 16:00 ET)"), res
    return True, "ok", res


def make_forward_seal(item, run_id, sealed_at_utc, frozen_sha, acked_at, span, note):
    """v1.11: a forward re-seal in the 2026-12-09 form: make_seal's record with FROZEN_SHA256 and SPAN pinned."""
    base = make_seal(item, run_id, sealed_at_utc)
    head = f"SEALED_BY study_dispatch run {run_id}, on control, before the agent started\n"
    return base.replace(head, (f"SEALED_BY control re-seal {run_id} (study_dispatch v1.11 forward blind read), on "
                               f"control; the finalist was frozen before this seal and is unchanged\n"
                               f"FROZEN_SHA256 {frozen_sha} (FROZEN.control.json, acked {acked_at})\n"
                               f"SPAN FORWARD {span[0]}..{span[1]} ({note})\n"), 1)


# ── the dispatcher ──────────────────────────────────────────────────────────────────────────────────────────
def poll_cmd(d):
    """v1.7 (SD.2): the poll's box command. RESULT.json and AMENDMENTS.txt do not exist until late, and `stat` exits 1
    when any named file is missing, which the poll read as an unreachable box (no FROZEN.ack was ever sent on
    2026-11-20). The trailing `; true` keeps a missing file out of the exit status, so only ssh's own failure (255)
    reads as unreachable; stat still prints the files that exist."""
    return (f"cat {d}/status.txt 2>/dev/null; echo ---; "
            f"cd {d}/work 2>/dev/null && stat -c '%n %Y' SEAL.txt FROZEN.json "
            f"RESULT.json AMENDMENTS.txt 2>/dev/null; true")


class Dispatcher:
    def __init__(self, ops, deadline, out, queue_path=None, claims_dir=None, studies=None,
                 update_queue=True, stop_idle=True, only=None, max_boxes=None, bucket=None, run_id=None,
                 max_run_s=None, nightly=False):
        self.ops, self.deadline, self.out = ops, deadline, out
        # v1.8: a weeknight run holds at most NIGHTLY_MAX_PARALLEL boxes, never claims or stops a running box
        self.nightly = bool(nightly)
        if self.nightly:
            max_boxes = min(max_boxes or NIGHTLY_MAX_PARALLEL, NIGHTLY_MAX_PARALLEL)
            stop_idle = False
        self.max_run_s = int(max_run_s or MAX_RUN_S)
        self.ack_path = getattr(ops, "ack_path", None)
        self._acked = set()                            # (sym, ET day) already written to the power-audit ack file
        # resolved at call time, never bound at import: a caller (or a test) that repoints the module paths wins
        self.queue_path = queue_path or QUEUE
        self.claims_dir = claims_dir or CLAIMS
        self.studies = studies or STUDIES
        self.update_queue, self.stop_idle, self.only, self.max_boxes = update_queue, stop_idle, only, max_boxes
        self.blind_dest = {}                           # v1.11: a blind read's folder when <ID>_<day> is the frozen one
        self.running_at_start = None                   # v1.9: the boxes running at the first pick, never claimed or stopped
        self.bucket = bucket if bucket is not None else getattr(ops, "bucket", "")
        self.run_id = run_id or "sd" + ops.now().strftime("%Y%m%dT%H%M")
        self.day = ops.now().strftime("%Y%m%d")
        self.state = {"run_id": self.run_id, "mode": "nightly" if self.nightly else "friday",
                      "max_parallel": self.max_boxes, "deadline": deadline.isoformat(), "started": ops.now().isoformat(),
                      "finished": None, "boxes": {}, "items": {}, "not_measured": [], "log": [], "alerts": []}
        os.makedirs(out, exist_ok=True)

    # bookkeeping
    def log(self, msg):
        line = f"{self.ops.now():%H:%M:%S} {msg}"
        self.state["log"].append(line)
        print(line, flush=True)
        self.save()

    def save(self):
        tmp = os.path.join(self.out, "state.json.tmp")
        json.dump(self.state, open(tmp, "w"), indent=1, default=str)
        os.replace(tmp, os.path.join(self.out, "state.json"))

    def left_s(self):
        return (self.deadline - self.ops.now()).total_seconds() - MARGIN_S

    # v1.1: dependencies ("- Depends: WS.1, WS.2")
    def dep_state(self, dep, pending, active):
        """-> (state, result, folder). state: 'waiting' | 'pass' | 'closed' (finished, not a PASS) | 'broken'."""
        if any(it["id"] == dep for it in pending) or any(a["item"]["id"] == dep for a in active.values()):
            return "waiting", None, None
        st = self.state["items"].get(dep)
        if st is not None:                            # it was in this run
            res = st.get("result") or {}
            if st["status"] == "DONE":
                ok = str(res.get("verdict", "")).upper() == "PASS"
                return ("pass" if ok else "closed"), res, st.get("folder")
            if st["status"] == "FORWARD":
                return "closed", res, st.get("folder")
            return "broken", res, st.get("status")
        q = getattr(self, "queue_items", {}).get(dep)
        if q is None:
            return "broken", None, "not in the queue"
        status = q["status"]
        m = re.match(r"DONE \S+ — (\w+)", status)
        fm = _FOLDER.search(status)
        folder = fm.group(1) if fm else None
        if m:
            return ("pass" if m.group(1).upper() == "PASS" else "closed"), {"verdict": m.group(1).upper(),
                                                                          "one_line": status}, folder
        if status.upper().startswith(("DONE", "FORWARD")):
            return "closed", {"one_line": status}, folder
        return "broken", None, f"still {status.split(' ', 1)[0]} and not in this run"

    def ready(self, it, pending, active):
        return all(self.dep_state(d, pending, active)[0] in ("pass", "closed") for d in it.get("depends") or [])

    def next_ready(self, pending, active):
        for it in pending:
            if self.ready(it, pending, active):
                return it
        return None

    def blocked_reason(self, it, pending, active):
        bad = []
        for d in it.get("depends") or []:
            s, _r, why = self.dep_state(d, pending, active)
            if s == "waiting":
                bad.append(f"{d} did not finish in this run")
            elif s == "broken":
                bad.append(f"{d}: {why}")
        return "; ".join(bad)

    def resolve_dependents(self, pending, active):
        """A dependent item whose dependencies are all closed: none passed -> DONE without a box; else its text
        gains the dependencies' results and folders. A broken dependency (failed, invalid) blocks it."""
        for it in list(pending):
            deps = it.get("depends") or []
            if not deps or it.get("_resolved"):
                continue
            states = {d: self.dep_state(d, pending, active) for d in deps}
            if any(s[0] == "waiting" for s in states.values()):
                continue
            if any(s[0] == "broken" for s in states.values()):
                pending.remove(it)
                why = self.blocked_reason(it, pending, active)
                self.state["items"][it["id"]]["status"] = f"NOT RUN ({why})"
                self.state["not_measured"].append(f"{it['id']}: not run — {why}")
                self.log(f"{it['id']}: not run — {why}")
                continue
            if not any(s[0] == "pass" for s in states.values()):
                pending.remove(it)
                line = f"nothing passed, not run (dependencies {', '.join(deps)}: none PASSED)"
                self.state["items"][it["id"]].update({"status": "DONE", "result": {
                    "id": it["id"], "verdict": "NONE", "outcome": "NONE", "one_line": line}})
                self.log(f"{it['id']}: {line}")
                if self.update_queue:
                    text = open(self.queue_path).read()
                    new = set_status(text, it["id"], f"DONE {self.ops.now():%Y-%m-%d} — {line}")
                    if new != text:
                        open(self.queue_path + ".tmp", "w").write(new)
                        os.replace(self.queue_path + ".tmp", self.queue_path)
                continue
            lines = ["", "DEPENDENCY RESULTS (from this queue; use the PASSED ones, as the item says):"]
            for d, (s, res, folder) in states.items():
                res = res or {}
                lines.append(f"- {d}: {'PASS' if s == 'pass' else 'not a pass'} — verdict {res.get('verdict', '?')}, "
                             f"outcome {res.get('outcome', '?')}: {res.get('one_line', '')}")
                if res.get("recommendation"):
                    lines.append(f"  recommendation: {res['recommendation']}")
                if folder:
                    lines.append(f"  folder: ~/reviews/studies/{os.path.basename(folder.rstrip('/'))} "
                                 f"(shipped in ../ctx/studies/{os.path.basename(folder.rstrip('/'))})")
            it["text"] = it["text"] + "\n" + "\n".join(lines)
            it["_resolved"] = True
            self.state["items"][it["id"]]["dependencies"] = {d: s[0] for d, s in states.items()}

    # v1.1: the power audit's acks, one per box per ET day held
    def ack_boxes(self):
        if not self.ack_path:
            return
        day = f"{self.ops.now():%Y-%m-%d}"
        held = [s for s, b in self.state["boxes"].items() if b.get("claimed") and not b.get("released")]
        new = [s for s in held if (s, day) not in self._acked]
        if not new:
            return
        try:
            os.makedirs(os.path.dirname(self.ack_path), exist_ok=True)
            with open(self.ack_path, "a", encoding="utf-8") as fh:
                for s in new:
                    fh.write(f"{s} {day} {OWNER} {self.run_id} (study box, released at the end of the run)\n")
                    self._acked.add((s, day))
        except OSError as e:
            self.log(f"power-audit ack not written ({e}); the hourly audit may page for these boxes")

    # v1.11 (SD.6): the forward blind read
    def alert(self, kind, text):
        self.state["alerts"].append(f"{kind}: {text}")
        fn = getattr(self.ops, "alert", None)
        if fn is None:
            return
        try:
            fn(kind, text)
        except Exception as e:                         # a failed push never stops the run
            self.log(f"push not sent ({type(e).__name__}: {e})")

    def blind_items(self, items):
        """-> the due forward items that pass blind_precheck, each with blind={start, end, folder, seal_sha,
        frozen_sha}. A refused item is not run, its queue line is not touched, and a critical push says why."""
        today = f"{self.ops.now():%Y-%m-%d}"
        overdue = []
        due, waiting = due_blind_items(items, today, getattr(self.ops, "in_warehouse", None), overdue=overdue)
        for iid, why in waiting:
            self.log(f"{iid}: forward blind read waits — {why}")
        for iid, why in overdue:                       # v1.12: named, never silent
            self.state["not_measured"].append(f"{iid}: OVERDUE — {why}")
            self.log(f"{iid}: forward read OVERDUE — {why}")
        ok = []
        for it in due:
            kind, folder, info = classify_due(it, self.studies)      # v1.12
            st = self.state["items"][it["id"]] = {"title": it["title"], "mode": "forward_blind_read",
                                                  "span": f"{it['blind']['start']}..{it['blind']['end']}",
                                                  "frozen_folder": folder}
            if kind == "overdue":
                st["status"] = f"OVERDUE ({info})"
                self.state["not_measured"].append(f"{it['id']}: OVERDUE — {info}")
                self.log(f"{it['id']}: forward read OVERDUE — {info}")
                continue
            if kind == "adopt":
                if not self.update_queue:
                    st["status"] = "NOT RUN (--no-update-queue: it would be re-sealed first)"
                    self.state["not_measured"].append(f"{it['id']}: not run — would re-seal {folder} (--no-update-queue)")
                    continue
                self.adopt_seal(it, folder, info, today)
                good, why, info = blind_precheck(folder, it["blind"])
                if not good:
                    kind, info = "refused", f"after the re-seal: {why}"
                else:
                    kind = "ready"
            if kind == "ready":                         # v1.14: a pre-registered amendment must verify too
                agood, awhy, _am = blind_amendments(folder)
                if not agood:
                    kind, info = "refused", f"amendment: {awhy}"
            if kind != "ready":
                why = info
                st["status"] = f"REFUSED ({why})"
                self.state["not_measured"].append(f"{it['id']}: forward blind read REFUSED — {why}")
                self.log(f"{it['id']}: forward blind read REFUSED — {why}")
                head = ("A FORWARD READ CANNOT BE PROVEN BLIND" if str(why).startswith("cannot adopt")
                        else "A SEALED FILE CHANGED")
                self.alert("critical", f"{head}: {it['id']}'s forward blind read was refused ({why}; "
                                       f"{folder or 'no folder'}). Nothing was scored; the queue is unchanged.")
                continue
            it["blind"].update(folder=folder, **info)
            st.update({"status": "QUEUED", "tier": -1})
            ok.append(it)
        return ok

    def _write_queue(self, new):
        tmp = self.queue_path + ".tmp"
        open(tmp, "w").write(new)
        os.replace(tmp, self.queue_path)

    def blind_close(self, iid, item, res, dest):
        """PASS / FAIL -> DONE; SHORT -> extend the forward seal by BLIND_EXTEND sessions (cap MAX_SESSIONS), or
        UNDERPOWERED / KEEP at the cap. RESULT.json is rewritten in the existing format."""
        ss = _seal_span_mod()
        b = item["blind"]
        st = self.state["items"][iid]
        try:
            orig = json.load(open(os.path.join(b["folder"], "RESULT.json")))
        except (OSError, ValueError):
            orig = {}
        for k in ("window_ev", "window_ci", "fees_per_trade"):
            if k not in res:
                res[k] = orig.get(k)
        for k in ("forward_to", "one_line", "recommendation"):
            res.setdefault(k, "")
        res.setdefault("data_gaps", [])
        res.update({"id": iid, "mode": "forward_blind_read", "span": f"{b['start']}..{b['end']}",
                    "frozen_sha256": b["frozen_sha"], "frozen_folder": b["folder"]})
        verdict = str(res["verdict"]).upper()
        day = f"{self.ops.now():%Y-%m-%d}"
        if res.get("amendments_shipped") or res.get("amendments_applied"):     # v1.14
            st["amendments"] = {"shipped": res.get("amendments_shipped", []), "applied": res.get("amendments_applied", [])}
            self.log(f"{iid}: amendments shipped {res.get('amendments_shipped', [])}, applied "
                     f"{res.get('amendments_applied', [])}")
        if verdict in ("PASS", "FAIL"):
            st.update({"status": "DONE", "result": res})
            json.dump(res, open(os.path.join(dest, "RESULT.json"), "w"), indent=1)
            self.log(f"{iid}: forward blind read {verdict} — {res.get('one_line', '')}")
            self.mark_queue(iid, res, dest)
            return
        ext = ss.extend_forward(b["start"], b["end"], BLIND_EXTEND, ss.MAX_SESSIONS, day=day)
        short = res.get("short_of") or "short of the pass bar's minimum count"
        if ext is None:
            res.update({"outcome": "KEEP", "underpowered": True})
            st.update({"status": "DONE", "result": res})
            json.dump(res, open(os.path.join(dest, "RESULT.json"), "w"), indent=1)
            self.log(f"{iid}: forward blind read SHORT at the cap — UNDERPOWERED, KEEP ({short})")
            if self.update_queue:
                text = open(self.queue_path).read()
                new = set_status(text, iid, f"DONE {day} — UNDERPOWERED, KEEP: SHORT at the cap of "
                                            f"{ss.MAX_SESSIONS} sealed sessions ({b['start']}..{b['end']}): {short} "
                                            f"({dest})")
                if new != text:
                    self._write_queue(new)
            return
        res.update({"forward_to": ext["end"], "extended_to": f"{ext['start']}..{ext['end']}",
                    "extended_sessions": len(ext["sessions"])})
        st.update({"status": "FORWARD", "result": res})
        json.dump(res, open(os.path.join(dest, "RESULT.json"), "w"), indent=1)
        if not self.update_queue:
            self.log(f"{iid}: forward blind read SHORT ({short}); NOT extended (--no-update-queue)")
            return
        self.reseal_forward(iid, b, ext, short, dest, day)

    def reseal_forward(self, iid, b, ext, short, dest, day):
        """The queue's Sealed span line, Status and a Note, then the frozen folder's SEAL pair re-written."""
        text = open(self.queue_path).read()
        hm = re.search(r"^### " + re.escape(iid) + r"\b.*$", text, re.M)
        if not hm:
            self.log(f"{iid}: SHORT, but no '### {iid}' block to extend (sub-item?); left FORWARD")
            return
        nx = re.search(r"^### |^## |^---", text[hm.end():], re.M)
        s0, e0 = hm.start(), hm.end() + (nx.start() if nx else len(text) - hm.end())
        blk = text[s0:e0]
        lines = list(_SPAN_LINE.finditer(blk))
        if not lines:
            self.log(f"{iid}: SHORT, but its block has no Sealed span line; left FORWARD")
            return
        m = lines[-1]
        blk = blk[:m.start()] + "- " + ext["line"] + blk[m.end():]
        n = len(ext["sessions"])
        what = (f"SHORT on the sealed {b['start']}..{b['end']} ({short}); extended FORWARD by {len(ext['added'])} "
                f"sessions to {ext['start']}..{ext['end']} ({n} of the {_seal_span_mod().MAX_SESSIONS}-session cap); "
                f"FROZEN unchanged")
        stm = re.search(r"^- Status: (.*)$", blk, re.M)
        if stm:
            blk = (blk[:stm.start()] + f"- Status: FORWARD to {ext['end']} — {day}: {what} ({dest}). Earlier status: "
                   + stm.group(1) + blk[stm.end():])
        body = blk.rstrip("\n")
        suf = f".superseded_{day.replace('-', '')}"
        blk = body + f"\n- Note {day}: {what}; old seal files kept as SEAL*.txt{suf} in {b['folder']}." + blk[len(body):]
        self._write_queue(text[:s0] + blk + text[e0:])
        self._write_forward_seal(iid, b["folder"], b["frozen_sha"], (ext["start"], ext["end"]),
                                 f"{n} sessions; extended from {b['start']}..{b['end']} after a SHORT blind read; "
                                 f"old files *{suf}", what, day)
        self.log(f"{iid}: forward blind read SHORT — extended to {ext['start']}..{ext['end']} ({n} sessions), re-sealed")

    def _write_forward_seal(self, iid, folder, frozen_sha, span, note, what, day):
        """The folder's SEAL pair re-written as a forward seal (make_forward_seal) from the queue's current item text;
        the old pair kept as *.superseded_<YYYYMMDD>, the new one read-only, one status.txt line. v1.12: shared by a
        SHORT's extension and an adoption."""
        suf = f".superseded_{day.replace('-', '')}"
        item = next(x for x in parse_queue(open(self.queue_path).read()) if x["id"] == iid)
        try:
            acked = open(os.path.join(folder, "FROZEN.ack")).read().split()[1]
        except (OSError, IndexError):
            acked = "?"
        now = self.ops.now()
        sealed_at = now.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ") if now.tzinfo else now.isoformat()
        seal = make_forward_seal(item, self.run_id, sealed_at, frozen_sha, acked, span, note)
        for f in ("SEAL.txt", "SEAL.control.txt"):
            p = os.path.join(folder, f)
            old, k = p + suf, 2
            while os.path.exists(old):
                old, k = f"{p}{suf}_{k}", k + 1
            if os.path.exists(p):
                os.rename(p, old)
            open(p, "w").write(seal)
            os.chmod(p, 0o444)
        with open(os.path.join(folder, "status.txt"), "a") as fh:
            fh.write(f"{day} {sealed_at}: {what}; new SEAL.txt sha {hashlib.sha256(seal.encode()).hexdigest()}; "
                     f"FROZEN unchanged ({frozen_sha[:16]}); run {self.run_id}\n")
        return seal

    def adopt_seal(self, it, folder, info, day):
        """v1.12: a due forward item's design folder takes its forward seal (adopt_check passed). A worded item first
        gains its "- Sealed span: FORWARD a..b" line (after its last Sealed span line, else its Days line) and a Note."""
        iid, b = it["id"], it["blind"]
        span = (b["start"], b["end"])
        n = len(_seal_span_mod().sessions_between(*span))
        what = (f"adopted for the forward blind read: SPAN FORWARD {span[0]}..{span[1]} ({n} sessions"
                + (f", read from the item's own words: {b['legacy']}" if b.get("legacy") else "")
                + f"); the finalist was acked {info['acked']}, before the span's first session; FROZEN unchanged")
        suf = f".superseded_{day.replace('-', '')}"
        if b.get("legacy"):
            text = open(self.queue_path).read()
            hm = re.search(r"^### " + re.escape(iid) + r"\b.*$", text, re.M)
            if hm:
                nx = re.search(r"^### |^## |^---", text[hm.end():], re.M)
                s0, e0 = hm.start(), hm.end() + (nx.start() if nx else len(text) - hm.end())
                blk = text[s0:e0]
                anchor = list(_ANY_SPAN_LINE.finditer(blk)) or list(_DAYS_LINE.finditer(blk))
                at = anchor[-1].end() if anchor else len(blk.rstrip("\n"))
                line = (f"\n- Sealed span: FORWARD {span[0]}..{span[1]} (the sealed days as the item words them, "
                        f"{b['legacy']}, to its Status's FORWARD date; adopted by study_dispatch v1.12 on {day}; "
                        f"scored once)")
                blk = blk[:at] + line + blk[at:]
                body = blk.rstrip("\n")
                blk = body + f"\n- Note {day}: {what}; old seal files kept as SEAL*.txt{suf} in {folder}." + blk[len(body):]
                self._write_queue(text[:s0] + blk + text[e0:])
            else:
                self.log(f"{iid}: no '### {iid}' block (a sub-item?): its span line is not written; sealed anyway")
        self._write_forward_seal(iid, folder, info["frozen_sha"], span, f"{n} sessions; adopted from the design seal "
                                 f"(old files *{suf})", what, day)
        self.log(f"{iid}: {what}")

    # the run
    def run(self):
        if in_rth(self.ops.now()):
            self.log("REFUSED: inside the trading window (Mon-Fri 08:45-16:50 ET). Nothing touched.")
            self.state["finished"] = self.ops.now().isoformat()
            self.state["refused"] = "RTH"
            self.save()
            return 2
        text = open(self.queue_path).read()
        how = how_block(text)
        self.queue_items = {it["id"]: it for it in parse_queue(text)}
        blind = self.blind_items(parse_queue(text))              # v1.11: due forward blind reads, first
        pending = prioritize(open_items(parse_queue(text)))       # v1.8: PARK / Runaway items first
        for it in pending:
            self.state["items"][it["id"]] = {"status": "QUEUED", "title": it["title"], "tier": priority_tier(it)}
            if it.get("depends"):
                self.state["items"][it["id"]]["depends"] = it["depends"]
        pending = blind + pending
        self.log(f"run {self.run_id} ({self.state['mode']}, at most {self.max_boxes or 'one per box'} at once): "
                 f"{len(pending) - len(blind)} OPEN item(s) and {len(blind)} forward blind read(s), blind reads "
                 f"then PARK/Runaway first: "
                 f"{', '.join(i['id'] + ('(blind)' if i.get('blind') else '*' if priority_tier(i) == 0 else '') for i in pending) or 'none'}")
        active = {}                                   # sym -> {item, ip, started, seal_sha}
        self.pending = pending                        # launch() takes its item off this list
        self.resolve_dependents(pending, active)
        boxes = self.pick_boxes(sum(1 for it in pending if self.ready(it, pending, active)))
        try:
            for sym, ip in boxes:
                nxt = self.next_ready(pending, active)
                if nxt is None or self.left_s() < MIN_RUN_S:
                    break
                self.launch(sym, ip, nxt, how, active)
            for sym, b in list(self.state["boxes"].items()):   # a claimed box that got no item goes back
                if b.get("claimed") and not b.get("released") and sym not in active:
                    self.clean_box(sym, b["ip"])
                    self.retire(sym)
            for it in pending:
                self.state["items"][it["id"]]["status"] = "QUEUED"
            self.save()
            while active or (self.next_ready(pending, active) is not None and self.left_s() >= MIN_RUN_S):
                if not active:                         # a dependent item is ready but every box was retired
                    nxt = self.next_ready(pending, active)
                    got = self.pick_boxes(1)
                    if not got:
                        break
                    self.launch(got[0][0], got[0][1], nxt, how, active)
                    continue
                self.ops.sleep(POLL_S)
                self.ack_boxes()
                for sym in list(active):
                    done = self.poll(sym, active[sym])
                    if done or self.left_s() <= 0:
                        a = active.pop(sym)
                        self.finish(sym, a, timed_out=not done)
                        self.resolve_dependents(pending, active)
                        nxt = self.next_ready(pending, active)
                        if nxt is not None and self.left_s() >= MIN_RUN_S:
                            self.launch(sym, a["ip"], nxt, how, active, fresh=False)
                        else:
                            self.retire(sym)
            for it in list(pending):                   # dependencies that never closed: say why, stay OPEN
                if it.get("depends"):
                    why = self.blocked_reason(it, pending, active)
                    if why:
                        pending.remove(it)
                        self.state["items"][it["id"]]["status"] = f"NOT RUN ({why})"
                        self.state["not_measured"].append(f"{it['id']}: not run — {why}")
        except Exception as e:                         # every exit path cleans up
            self.log(f"ERROR {type(e).__name__}: {e} — cleaning every box this run took")
            for sym in list(active):
                a = active.pop(sym)
                self.state["items"][a["item"]["id"]]["status"] = f"FAILED ({type(e).__name__})"
                self.clean_box(sym, a["ip"])
                self.retire(sym)
            raise
        finally:
            for sym, b in self.state["boxes"].items():
                if b.get("claimed") and not b.get("released"):
                    self.clean_box(sym, b["ip"])
                    self.retire(sym)
            for it in pending:
                self.state["not_measured"].append(f"{it['id']}: not started (no box or not enough time left)")
            self.state["finished"] = self.ops.now().isoformat()
            self.save()
            self.write_summary()
        return 0

    def pick_boxes(self, need):
        fleet = self.ops.fleet()
        if self.running_at_start is None:              # v1.9: one snapshot, both modes
            self.running_at_start = {sym for sym, _ip, st in fleet if st == "running"}
            self.state["running_at_start"] = sorted(self.running_at_start)
        chosen, idle = [], []
        for sym, ip, st in fleet:
            if self.only and sym not in self.only:
                continue
            owner = claim_owner(sym, self.claims_dir)
            if owner is not None:
                self.log(f"skip {sym}: claimed by '{owner}'")
                continue
            if sym in self.running_at_start and sym not in self.state["boxes"]:
                self.log(f"skip {sym}: running when the run started (held or in use), not claimed, not stopped")
                continue
            if self.nightly and st == "running" and sym not in self.state["boxes"]:
                self.log(f"skip {sym}: running at a weeknight start (held or in use), left as it is")
                continue
            if len(chosen) < need and (self.max_boxes is None or len(chosen) < self.max_boxes) and ip:
                if claim(sym, self.run_id, self.claims_dir):
                    chosen.append((sym, ip, st))
                    self.state["boxes"][sym] = {"ip": ip, "claimed": True, "released": False}
                continue
            if st == "running" and sym not in self.running_at_start:
                idle.append(sym)
        to_wake = [s for s, _ip, st in chosen if st != "running"]
        if to_wake:
            self.log(f"waking {len(to_wake)}: {', '.join(to_wake)}")
            self.ops.start(to_wake)
            for sym, ip, _st in chosen:                # 'running' is not 'answers ssh': wait for sshd
                for _ in range(24):
                    rc, out, _e = self.ops.ssh(ip, "echo SSH_OK", timeout=30)
                    if rc == 0 and "SSH_OK" in out:
                        break
                    self.ops.sleep(10)
        if idle and self.stop_idle:
            self.log(f"stopping {len(idle)} idle unclaimed box(es): {', '.join(idle)}")
            self.ops.stop(idle)
        self.ack_boxes()
        self.save()
        return [(s, ip) for s, ip, _st in chosen]

    def launch(self, sym, ip, item, how, active, fresh=True):
        iid = item["id"]
        if item in getattr(self, "pending", []):
            self.pending.remove(item)
        run_s = int(min(self.max_run_s, self.left_s()))
        st = self.state["items"][iid]
        st.update({"status": "RUNNING", "box": sym, "started": self.ops.now().isoformat(), "run_s": run_s})
        self.log(f"launch {iid} on {sym} ({run_s // 60} min)")
        kit = tempfile.mkdtemp(prefix=f"sd_{iid}_", dir=self.out)
        if item.get("blind"):
            return self.launch_blind(sym, ip, item, active, run_s, st, kit)
        try:
            # v1.3 (AM.9): the seal of record is written HERE, on control, before anything ships
            now = self.ops.now()
            sealed_at = now.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ") if now.tzinfo else now.isoformat()
            seal_text = make_seal(item, self.run_id, sealed_at)
            dest = self.dest(iid)
            os.makedirs(dest, exist_ok=True)
            open(os.path.join(dest, "SEAL.txt"), "w").write(seal_text)
            seal_sha = file_sha(os.path.join(dest, "SEAL.txt"))
            st.update({"seal_on_control": now.isoformat(), "seal_sha": seal_sha})
            self.log(f"{iid}: SEAL.txt written on control ({seal_sha[:12]})")
            tgz = build_kit(item, how, self.run_id, self.bucket, run_s // 60, kit, self.queue_path, self.studies,
                            seal_text=seal_text)
            root = box_root(self.run_id)
            rc, out, err = self.ops.ssh(ip, f"mkdir -p {root} && echo OK", timeout=120)
            if rc != 0:
                raise RuntimeError(f"ssh mkdir rc={rc} {err.strip()[:200]}")
            rc, out, err = self.ops.push(ip, tgz, f"study_{self.run_id}/{iid}.tar.gz")
            if rc != 0:
                raise RuntimeError(f"push rc={rc} {err.strip()[:200]}")
            rc, out, err = self.ops.ssh(ip, launch_cmd(root, iid, run_s), timeout=120)
            if rc != 0 or "START" not in out:
                raise RuntimeError(f"runner did not start rc={rc} {(out + err).strip()[:200]}")
            active[sym] = {"item": item, "ip": ip, "seal_sha": seal_sha, "started": self.ops.now(),
                           "proof": {"seal_at": st["seal_on_control"]}}
        except Exception as e:
            st["status"] = f"FAILED_TO_LAUNCH ({e})"
            self.state["not_measured"].append(f"{iid}: failed to launch on {sym}: {e}")
            self.log(f"launch of {iid} on {sym} FAILED: {e}")
            self.clean_box(sym, ip)
            self.retire(sym)
        finally:
            shutil.rmtree(kit, ignore_errors=True)
            if os.path.exists(kit + ".tar.gz"):
                os.remove(kit + ".tar.gz")

    def launch_blind(self, sym, ip, item, active, run_s, st, kit):
        """v1.11: no new seal. The frozen folder's SEAL / FROZEN / ack ship read-only in a blind kit."""
        iid, b = item["id"], item["blind"]
        try:
            dest = self.dest(iid)
            if os.path.abspath(dest) == os.path.abspath(b["folder"]):
                dest = self.blind_dest[iid] = dest + "_blind"
            os.makedirs(dest, exist_ok=True)
            shutil.copyfile(os.path.join(b["folder"], "SEAL.control.txt"), os.path.join(dest, "SEAL.txt"))
            shutil.copyfile(os.path.join(b["folder"], "FROZEN.control.json"), os.path.join(dest, "FROZEN.control.json"))
            now = self.ops.now().isoformat()
            st.update({"seal_on_control": now, "seal_sha": b["seal_sha"], "frozen_sha": b["frozen_sha"],
                       "blind_kit": "SEAL.txt FROZEN.json FROZEN.ack (read-only, as frozen)"})
            self.log(f"{iid}: forward blind read of {b['start']}..{b['end']} (SEAL {b['seal_sha'][:12]}, FROZEN "
                     f"{b['frozen_sha'][:12]}), no new seal")
            tgz = build_blind_kit(item, b["folder"], self.run_id, self.bucket, run_s // 60, kit, self.studies)
            st["amendments_shipped"] = list(b.get("amendments") or [])       # v1.14
            root = box_root(self.run_id)
            rc, out, err = self.ops.ssh(ip, f"mkdir -p {root} && echo OK", timeout=120)
            if rc != 0:
                raise RuntimeError(f"ssh mkdir rc={rc} {err.strip()[:200]}")
            rc, out, err = self.ops.push(ip, tgz, f"study_{self.run_id}/{iid}.tar.gz")
            if rc != 0:
                raise RuntimeError(f"push rc={rc} {err.strip()[:200]}")
            rc, out, err = self.ops.ssh(ip, launch_cmd(root, iid, run_s), timeout=120)
            if rc != 0 or "START" not in out:
                raise RuntimeError(f"runner did not start rc={rc} {(out + err).strip()[:200]}")
            active[sym] = {"item": item, "ip": ip, "seal_sha": b["seal_sha"], "started": self.ops.now(),
                           "proof": {"seal_at": now, "frozen_sha": b["frozen_sha"], "frozen_at": now,
                                     "launched_at": self.ops.now().isoformat()}}
        except Exception as e:
            st["status"] = f"FAILED_TO_LAUNCH ({e})"
            self.state["not_measured"].append(f"{iid}: failed to launch on {sym}: {e}")
            self.log(f"launch of {iid} on {sym} FAILED: {e}")
            self.clean_box(sym, ip)
            self.retire(sym)
        finally:
            shutil.rmtree(kit, ignore_errors=True)
            if os.path.exists(kit + ".tar.gz"):
                os.remove(kit + ".tar.gz")

    def _box_dir(self, iid):
        return f"{box_root(self.run_id)}/{iid}"

    def dest(self, iid):
        return getattr(self, "blind_dest", {}).get(iid) or os.path.join(self.studies, f"{iid}_{self.day}")

    def poll(self, sym, a):
        """v1.3 (AM.9): record, on control's clock, the first poll that sees FROZEN.json (pulled and hashed, then
        acked to the agent) and the first that sees RESULT.json. Box mtimes are kept for the record only."""
        iid, ip = a["item"]["id"], a["ip"]
        d = self._box_dir(iid)
        rc, out, _err = self.ops.ssh(ip, poll_cmd(d), timeout=60)
        if rc != 0:                                        # ssh itself failed (255), never a missing file (v1.7)
            return False
        status, _, stats = out.partition("---")
        mt = {ln.split()[0]: int(ln.split()[1]) for ln in stats.split("\n") if len(ln.split()) == 2}
        a["mtimes"] = mt
        pr = a.setdefault("proof", {})
        st = self.state["items"][iid]
        now = self.ops.now().isoformat()
        if "FROZEN.json" in mt and not pr.get("frozen_sha"):
            dest = self.dest(iid)
            os.makedirs(dest, exist_ok=True)
            fc = os.path.join(dest, "FROZEN.control.json")
            rc2, _o, _e = self.ops.pull(ip, f"{d.replace('/home/ubuntu/', '')}/work/FROZEN.json", fc)
            if rc2 == 0 and os.path.exists(fc):
                pr["frozen_sha"], pr["frozen_at"] = file_sha(fc), now
                if "RESULT.json" in mt:
                    pr["frozen_with_result"] = True
                self.ops.ssh(ip, f"echo 'FROZEN_RECEIVED {now} {pr['frozen_sha']}' > {d}/work/FROZEN.ack", timeout=60)
                st.update({"frozen_on_control": now, "frozen_sha": pr["frozen_sha"]})
                self.log(f"{iid}: FROZEN.json recorded on control ({pr['frozen_sha'][:12]}), ack sent")
        if "RESULT.json" in mt and not pr.get("result_at"):
            pr["result_at"] = now
            st["result_seen_on_control"] = now
        if "AMENDMENTS.txt" in mt:
            st["amendments"] = True
        return "exit=" in status

    def finish(self, sym, a, timed_out):
        iid, ip = a["item"]["id"], a["ip"]
        st = self.state["items"][iid]
        d = self._box_dir(iid)
        if timed_out:
            self.ops.ssh(ip, "pkill -TERM -u ubuntu -f '[c]laude -p'; sleep 5", timeout=60)
            self.poll(sym, a)                              # last look at the files after the kill
        dest = self.dest(iid)
        os.makedirs(dest, exist_ok=True)
        rel = d.replace("/home/ubuntu/", "")
        rc, _o, err = self.ops.ssh(ip, (f"cd {d} && cp -f status.txt claude_out.txt work/ 2>/dev/null; "
                                        f"tar czf {d}.pull.tgz --exclude='*.pkl' --exclude='*.parquet' "
                                        f"--exclude='*.gz' -C {d} work"), timeout=300)
        if rc == 0:
            tmp = os.path.join(self.out, f"{iid}.pull.tgz")
            rc, _o, err = self.ops.pull(ip, f"{rel}.pull.tgz", tmp)
            if rc == 0 and os.path.exists(tmp):
                seal_keep = os.path.join(self.out, f"{iid}.SEAL.control")
                if os.path.exists(os.path.join(dest, "SEAL.txt")):
                    shutil.move(os.path.join(dest, "SEAL.txt"), seal_keep)   # the box's copy must come back itself
                with tarfile.open(tmp) as t:
                    for m in t.getmembers():
                        if m.name.startswith("/") or ".." in m.name or not (m.isfile() or m.isdir()):
                            continue
                        m.name = m.name[len("work/"):] if m.name.startswith("work/") else m.name
                        if m.name in ("", "work"):
                            continue
                        t.extract(m, dest)
                os.remove(tmp)
                if os.path.exists(seal_keep):         # the control copy is the seal of record
                    shutil.copy2(seal_keep, os.path.join(dest, "SEAL.control.txt"))
                    os.remove(seal_keep)
        blind = a["item"].get("blind")
        if blind:                                          # v1.11: the forward blind read's own acceptance
            ok, why, res = validate_blind(dest, a.get("seal_sha"), blind["frozen_sha"], blind, a.get("proof", {}),
                                          blind.get("amendments"))
        else:
            ok, why, res = validate(dest, a.get("seal_sha"), a.get("proof", {}))
        st["box_mtimes"] = a.get("mtimes", {})
        st.update({"folder": dest, "finished": self.ops.now().isoformat(), "timed_out": timed_out})
        if ok and blind:
            self.blind_close(iid, a["item"], res, dest)
        elif ok:
            verdict = str(res.get("verdict")).upper()
            st.update({"status": "DONE" if verdict != "FORWARD" else "FORWARD", "result": res})
            self.log(f"{iid}: {verdict} — {res.get('one_line', '')}")
            self.mark_queue(iid, res, dest)
        else:
            st.update({"status": f"INVALID ({why})", "result": res})
            self.state["not_measured"].append(f"{iid}: {why}" + (" (timed out)" if timed_out else ""))
            self.log(f"{iid}: NOT ACCEPTED — {why}")
        self.clean_box(sym, ip)

    def mark_queue(self, iid, res, dest):
        if not self.update_queue:
            return
        text = open(self.queue_path).read()
        verdict = str(res.get("verdict")).upper()
        if verdict == "FORWARD":
            status = f"FORWARD to {res.get('forward_to') or '?'} — {res.get('one_line', '')} ({dest})"
        else:
            status = (f"DONE {self.ops.now():%Y-%m-%d} — {verdict}, {res.get('outcome')}: "
                      f"{res.get('one_line', '')} ({dest})")
        new = set_status(text, iid, status)
        parent = next((it["parent"] for it in parse_queue(text) if it["id"] == iid), None)
        if parent:
            new = roll_parent(new, parent)
        if new != text:
            tmp = self.queue_path + ".tmp"
            open(tmp, "w").write(new)
            os.replace(tmp, self.queue_path)

    def clean_box(self, sym, ip):
        rc, out, err = self.ops.ssh(ip, cleanup_cmd(self.run_id, self.bucket), timeout=180)
        left = [ln for ln in out.splitlines() if ln.startswith("LEFT ")]
        b = self.state["boxes"].setdefault(sym, {"ip": ip})
        b["cleaned"] = rc == 0 and "CLEAN_DONE" in out and not left
        b["clean_out"] = " | ".join(ln for ln in out.strip().splitlines() if ln)[:300]
        b["clean_note"] = (out.strip().splitlines() or [""])[-1][:200] if not b["cleaned"] else "clean"
        if not b["cleaned"]:
            self.state["not_measured"].append(f"{sym}: cleanup unconfirmed (rc={rc}) {err.strip()[:120]}")
        self.log(f"{sym}: cleanup {'OK' if b['cleaned'] else 'UNCONFIRMED'}")

    def retire(self, sym):
        b = self.state["boxes"].setdefault(sym, {})
        if b.get("released"):
            return
        try:
            down, total = self.ops.stop([sym])
            b["stopped"] = f"{down}/{total}"
        except Exception as e:                         # still release: a stuck claim blocks every later run
            b["stopped"] = f"FAILED ({e})"
            self.state["not_measured"].append(f"{sym}: stop failed ({e})")
        b["released"] = release(sym, self.run_id, self.claims_dir)
        self.log(f"{sym}: stopped {b['stopped']}, claim released={b['released']}")

    def write_summary(self):
        lines = [f"# study_dispatch {self.run_id}", "",
                 f"started {self.state['started']}, finished {self.state['finished']}, "
                 f"deadline {self.state['deadline']}", "",
                 "| item | box | status | blind n | blind EV [95%] | window EV [95%] | verdict | outcome |",
                 "|---|---|---|---|---|---|---|---|"]
        for iid, st in self.state["items"].items():
            r = st.get("result") or {}
            lines.append(f"| {iid} | {st.get('box', '-')} | {st['status']} | {r.get('n', '-')} | "
                         f"{r.get('ev', '-')} {r.get('ci', '')} | {r.get('window_ev', '-')} {r.get('window_ci', '')}"
                         f" | {r.get('verdict', '-')} | {r.get('outcome', '-')} |")
        lines += ["", "## Recommendations (each needs the operator's yes)"]
        for iid, st in self.state["items"].items():
            r = st.get("result") or {}
            if r.get("recommendation") and st["status"] in ("DONE", "FORWARD"):
                lines.append(f"- {iid}: {r['recommendation']}")
        lines += ["", "## NOT MEASURED"] + [f"- {x}" for x in self.state["not_measured"]] + \
                 ["", "## Boxes"] + [f"- {s}: stopped {b.get('stopped')}, cleaned {b.get('cleaned')}, "
                                     f"claim released {b.get('released')}" for s, b in self.state["boxes"].items()]
        open(os.path.join(self.out, "summary.md"), "w").write("\n".join(lines) + "\n")


def cleanup_all(ops, run_filter=None, claims_dir=None):
    """Clean, stop and release every box whose claim belongs to study_dispatch (optionally one run)."""
    claims_dir = claims_dir or CLAIMS
    if in_rth(ops.now()):
        print("REFUSED: inside the trading window (Mon-Fri 08:45-16:50 ET).")
        return 2
    ips = {s: ip for s, ip, _st in ops.fleet()}
    n = 0
    for sym in sorted(os.listdir(claims_dir)) if os.path.isdir(claims_dir) else []:
        owner = claim_owner(sym, claims_dir) or ""
        if not owner.startswith(OWNER + " "):
            continue
        run_id = owner.split()[1]
        if run_filter and run_id != run_filter or sym not in ips:
            continue
        d = Dispatcher(ops, ops.now() + timedelta(hours=1), tempfile.mkdtemp(prefix="sd_cleanup_"),
                       claims_dir=claims_dir, run_id=run_id, update_queue=False)
        d.state["boxes"][sym] = {"ip": ips[sym], "claimed": True, "released": False}
        d.clean_box(sym, ips[sym])
        d.retire(sym)
        n += 1
    print(f"cleanup: {n} box(es) cleaned, stopped and released")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("cmd", choices=("run", "wait", "status", "cleanup", "plan"))
    ap.add_argument("--deadline", default=os.environ.get("STUDY_DISPATCH_DEADLINE_ET", "07:30"))
    ap.add_argument("--out", default=os.environ.get("STUDY_DISPATCH_OUT", ""))
    ap.add_argument("--queue", default=QUEUE)
    ap.add_argument("--only", default="")
    ap.add_argument("--max", type=int, default=None)
    ap.add_argument("--max-run-min", type=int, default=MAX_RUN_S // 60, help="per-item cap in minutes")
    ap.add_argument("--run", default=None)
    ap.add_argument("--no-update-queue", action="store_true")
    ap.add_argument("--no-stop-idle", action="store_true")
    ap.add_argument("--nightly", action="store_true", help="a weeknight run: at most NIGHTLY_MAX_PARALLEL at once")
    ap.add_argument("--today", default="", help="plan only: read the queue as of this ET day (YYYY-MM-DD)")
    ap.add_argument("--studies", default="", help="plan only: the studies folder to read (default ~/reviews/studies)")
    a = ap.parse_args(argv)
    out = a.out or os.path.join(DEFAULT_OUT, now_et().strftime("%Y%m%d"))
    if a.cmd == "plan":
        items = prioritize(open_items(parse_queue(open(a.queue).read())))
        for it in items:
            dep = f"  (after {', '.join(it['depends'])})" if it.get("depends") else ""
            got, why = item_setups(it)
            tag = f"[tier {priority_tier(it)}: {', '.join(got) if got else why}]"
            print(f"{it['id']}: {it['title']}{dep}  {tag}")
        print(f"{len(items)} OPEN item(s)")
        overdue = []
        due, _w = due_blind_items(parse_queue(open(a.queue).read()), a.today or f"{now_et():%Y-%m-%d}",
                                  overdue=overdue)
        for it in due:                                 # v1.11: no warehouse read here; `run` checks it
            kind, folder, info = classify_due(it, a.studies or None)     # v1.12: read-only; nothing is written
            what = {"ready": "ready",
                    "adopt": f"would re-seal {folder} first (finalist acked {info.get('acked') if isinstance(info, dict) else ''})",
                    "refused": f"REFUSED ({info})", "overdue": f"OVERDUE ({info})"}[kind]
            words = f" [span from the item's words: {it['blind']['legacy']}]" if it["blind"].get("legacy") else ""
            print(f"{it['id']}: forward blind read of {it['blind']['start']}..{it['blind']['end']} - {what}{words} "
                  f"(runs once its last session is in the warehouse)")
        print(f"{len(due)} forward blind read(s) due")
        for iid, why in overdue:
            print(f"OVERDUE {iid} - {why}")
        print(f"{len(overdue)} overdue forward item(s) that no run can read")
        return 0
    if a.cmd in ("wait", "status"):
        dl = deadline_dt(a.deadline, now_et())
        p = os.path.join(out, "state.json")
        while a.cmd == "wait" and now_et() < dl - timedelta(minutes=10):
            if os.path.exists(p) and json.load(open(p)).get("finished"):
                break
            time.sleep(30)
        sm = os.path.join(out, "summary.md")
        if os.path.exists(sm):
            print(open(sm).read())
        elif os.path.exists(p):
            print(open(p).read())
        else:
            print(f"no study_dispatch state in {out}")
        fin = os.path.exists(p) and json.load(open(p)).get("finished")
        return 0 if fin else 1
    ops = RealOps()
    if a.cmd == "cleanup":
        return cleanup_all(ops, a.run)
    d = Dispatcher(ops, deadline_dt(a.deadline, ops.now()), out, queue_path=a.queue,
                   update_queue=not a.no_update_queue, stop_idle=not a.no_stop_idle,
                   only=set(x for x in a.only.split(",") if x) or None, max_boxes=a.max,
                   max_run_s=a.max_run_min * 60, nightly=a.nightly)
    return d.run()


if __name__ == "__main__":
    sys.exit(main())
