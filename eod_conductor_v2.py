#!/usr/bin/env python3
"""
day_trader_pro/eod_conductor_v2.py — v2.23
v2.23 2026-12-13 — dtp r612 / RPT.35 (REC-20261203-8, the operator's yes 2026-12-08) — THE REPORTS WAIT FOR A FLAGGED
      KNOWN-BAD ROW'S CORRECTION. 2026-10-27 the 16:05 PNL and R_LEDGER reports carried CVX 006f6eca at EOD.3's 1.25
      (-$2,606 for the day) because the correction to 4.28 came after the drain. After the takedown, _run_close asks
      known_bad.open_flags(today) (NEW known_bad.py v1.0, ~/reviews/known_bad/<day>.jsonl): any open flag HOLDS the P&L
      headline and the eod_analysis run (logged REPORTS HELD, one notify naming the rows, a "held" event recorded); the
      close - drain, verify, takedown, the DONE verdict and the rc - is never held, and nothing sleeps under the fleet
      lock. `known_bad.py release DAY` runs the same reports (NEW run_reports(date), the code that was inline here,
      unchanged) once every flag for the day is resolved. No flag (every night so far) = exactly the old path.
      Gate tests/check_known_bad.py KB1-KB8.
v2.22 2026-12-01 — dtp r591 / JOURNAL.1 — THE BOX'S FULL-DAY optionsbot JOURNAL COMES TO CONTROL, AND THE FEED'S JOURNAL
      AROUND EVERY BLIND (REC-20261130-6 and the cash-readiness row of 2026-11-30; the operator, 2026-11-30: "Yes to all").
      The full INFO bot log lived only in each box's journald, capped at 200M (CVX 196M used, oldest line 11-09: about
      three weeks), so it was lost for good on rotation; control had only the ERROR/restart extract. After that extract
      the same daemon thread (copy_botlogs: it never holds the stop, the takedown still joins it at most BOTLOG_JOIN_S)
      now (1) reads each box's `journalctl -u optionsbot` for the ET day (epoch bounds, so the box's UTC clock cannot
      shift the day), redacted with the extract's own sed, gzipped and capped at JOURNAL_MAX_GZ_BYTES on the box,
      base64 over the ssh's stdout (nothing is written on the box), to ~/reviews/daily_brief/botlogs/<day>/<SYM>.journal.gz;
      (2) for every BLIND / BLIND_OPEN / REFUSED alert and every RESTART_FEED action of that box in control's triage
      inbox (data/alert_router/inbox/<day>.jsonl), and every "BOT IS BLIND" line in the journal just copied, reads the
      feed unit's journal (`journalctl -u candle-feed`, the unit OTV5 deploy/candle-feed.service installs and
      alert_triage restarts) for FEED_PAD_S (300 s) either side, merged, to <SYM>.feed.log; (3) backfills, oldest
      first, up to JOURNAL_BACKFILL_MAX trading days of the last JOURNAL_BACKFILL_DAYS a box has no .journal.gz for (a
      box held, halted mid-copy or down at a close is copied the next night, before journald rotates); (4) prunes
      .journal.gz / .feed.log older than JOURNAL_KEEP_DAYS (90) days, the extracts and the manifest stay; and skips the
      copy, saying so, when control has under JOURNAL_MIN_FREE_BYTES free. Each day's journal_manifest.tsv names every
      box's status, lines, bytes, sha256 and windows. File names avoid *.txt (the readers glob <day>/*.txt). A retired box
      (config.RETIRED_BOXES, else NVDA AMD META CRM AVGO) is never asked. Read only on the box: journalctl only, no env
      file, credential or unit file. Gate tests/check_conductor_journal.py J1-J10.
v2.21 2026-11-23 — dtp r580 / LOCK.1 — THE CLOSE HOLDS THE FLEET LOCK. On 2026-11-23 a wake_and_bake run at 16:12 ET
      (`flock /tmp/claude-fleet.lock ... wake_and_bake.py`) restarted 13 boxes under this close (16:05-16:19). A real
      run (not --dry-run) now takes the same lock, FLEET_LOCK, exclusively before it touches a box and keeps it until
      the process exits (reports included), so a bake or wake simply waits, and so does a close that starts while a
      bake holds it. Taken inside main(), so the unit is unchanged. Nothing this close runs takes that lock (only
      tools/study_dispatch.py's fleet_lock() does, around its own power calls, and the close never runs it); NEVER wrap
      this script in flock on that path, it would wait on itself. Gate tests/check_conductor_lock.py.
v2.20 2026-11-22 — dtp r578 / CAP.11 (control's half of OTV5 r151) — THE BOX'S "Service mode: LIVE|PAPER" START LINE COMES TO
      CONTROL TOO. The copy's awk also keeps the day's lines holding ": Service mode: " (main logs one at every service
      start: "Service mode: PAPER | QQQ | risk=..."), beside the "OptionsBot [MODE] STARTED" markers it already kept, so
      review_kit.box_modes can tell a cash box's day from a paper box's even when the cash box traded nothing: its OGAP
      paper row is then OGAP's own line, never the box's cash figure. Same bounds, same redaction, same files.
v2.19 2026-11-22 — dtp r576 / BOXF.1 (control's half of OTV5 r148) — THE BOX'S [flags] START LINE COMES TO CONTROL WITH ITS
      ERRORS. OTV5 r148 logs one "[flags] <SYM> source=... sha256=... commit=... · <values> · differs: ..." line at every
      bot start (utils/box_flags: the box's saved settings file, read once). The copy's awk keeps the day's lines
      holding ": [flags] " beside the ERROR / CRITICAL / Traceback / restart lines, so the daily recap reads the box's
      EFFECTIVE flags with every box stopped. Same bounds (BOTLOG_MAX_LINES, BOTLOG_MAX_BYTES), same redaction; the line
      names values, a file hash and a commit, never an env value or a credential. Gate check_conductor_botlogs v1.1 L7.
v2.18 2026-11-22 — dtp r572 / RECAP.2 — THE DAY'S BOT-LOG ERRORS COME TO CONTROL BEFORE THE BOXES GO DOWN. The daily recap
      (17:00 ET, dtp-daily-recap) reads no box (they are stopped by then), so its code section said NOT READ for every
      crash, Traceback and restart. The close now starts copy_botlogs() before the takedown, in a daemon thread, over every box the
      close saw running (verified and HELD alike): one bounded ssh per box (ssh_map, BOTLOG_BOX_S; the remote work is
      itself cut at BOTLOG_REMOTE_S) reads the day's lines of ~/options-trader/bot.log (and its rotations touched today)
      that are ERROR or CRITICAL, every Traceback with up to 60 lines after it, and the restart markers (the bot's
      "OptionsBot [..] STARTED" / "OptionsBot STOPPED" alert lines, and the unit's systemd lifecycle lines from the
      journal: Started, Stopped, Main process exited, Scheduled restart, Failed), at most BOTLOG_MAX_LINES lines and
      BOTLOG_MAX_BYTES bytes, with token / secret / password / key / Bearer values redacted on the box. Each box's file
      is ~/reviews/daily_brief/botlogs/<date>/<SYM>.txt; an unanswered box gets a one-line "NOT READ" file. 🔑 IT NEVER
      HOLDS THE STOP: the copy runs beside the purge and the capture wait (minutes), and the stop waits for it at most
      BOTLOG_JOIN_S seconds; whatever has not answered by then is abandoned (its ssh dies on its own timeout). No env
      file, credential or unit file is ever read; the journal lines kept are systemd's own, never an Environment block.
      Gate tests/check_conductor_botlogs.py L1-L6; check_conductor_capture v1.3 K7 the order.
v2.17 2026-11-09 — dtp r546 / CAP.7 — THE CAPTURE WAIT RUNS TO A DEADLINE, NOT A FIXED 900 s. Measured the night r545 landed
      (OTV5 r105, one stream per box because the account's session limit is shared by 14 boxes): SPX's front chain is
      about 570 contracts a day, 4-5 minutes a series, seven series - longer than 900 s after the purge. The wait now runs
      up to CAPTURE_WAIT_S (1800 s) but never past CAPTURE_DEADLINE_ET (16:40 ET): self_close fires at 16:45 on any box
      still up and would start a second capture and halt the box under it ("16:45 IS CHOSEN SO THE TWO CAN NEVER RACE").
      A box still capturing at the deadline is stopped and resumes at the next close. Gate check_conductor_capture v1.2 K8.
v2.16 2026-11-09 — dtp r545 / CAP.7 — 🔴 THE CAPTURE HAD NEVER STARTED, AND NOW IT IS ASKED WHETHER IT DID. v2.15 appended
      to logs/capture_all.log as ubuntu, but OTV5's capture timers write that file through systemd's
      StandardOutput=append:, which systemd opens as root, so it is root:root 0644: the redirect failed, the subshell's
      error went to /dev/null, and on 11-09 the log said "CAPTURE started" for 14 boxes while no box wrote a single
      pulled=2026-11-09_recent object (reproduced on UNH 11-09 evening; with a writable log the same command runs). Now:
      (1) its OWN log, logs/capture_nightly.log, which no unit writes; (2) candles-recent, then OTV5 r104's option-candles
      (the day's option candles, which TastyTrade keeps only weeks); (3) the command checks the capture is RUNNING two
      seconds later and says "CAPTURE running" or "CAPTURE NOT RUNNING" - "started" proved nothing; (4) the takedown
      waits for a running capture, up to CAPTURE_WAIT_S (900 s), polling every 30 s, before it stops the machines: the
      SPX and QQQ chains need longer than the purge (measured 11-09: about 9 s a 60-contract stream). Bounded: when the
      budget is spent the boxes are stopped anyway and named; an unanswered box counts as done. The unit allows 7200 s.
      Gates tests/check_conductor_capture.py v1.1 K1-K7.
v2.15 2026-11-08 — dtp r543 / CAP.6 — STOP_SERVICES ALSO STARTS OTV5's capture_all candles-recent ON EACH VERIFIED BOX.
      raw/candles_full (every Candle field: vwap, bid/ask volume, imp_volatility, OI) had no forward capture, and
      TastyTrade publishes the equity RTH daily two sessions late, so OTV5 r98/r99 re-pull a lookback once a day. It opens a
      DXLink stream, and MEASURED 11-08 with candle-feed still up 10 of 13 boxes were refused at the user-session limit;
      with both units stopped 13 of 13 pulled. This is the one moment both are stopped on a box that is still up, so the
      same ssh command that stops them starts it - DETACHED (setsid nohup, stdin from /dev/null, output to the box's
      logs/capture_all.log) and BOUNDED (timeout 300 s), so the purge and the halt never wait for it. A takedown that
      stops the machine first cuts it short; the next night's lookback covers the day. Verified boxes only, like the stop.
      Gate tests/check_conductor_capture.py.
v2.14 2026-10-31 — dtp r517 / SER.1 — A SERIES BACKLOG IS READ, SHOWN AND NEVER WAVED THROUGH AS DRIFT. OTV5 s3_push v5.4 drains each series table to the MAX(ts_epoch) it found at the start of --verify and prints `  SERIES_LAG <ns|table> series_lag_s=N` per table before the DRAIN line, grading SHORT while any lag is above 0. On 2026-10-30 SPX and QQQ quote_series stopped in S3 at 13:53 and 14:38 ET while their VERIFY lines read OK short=0. SERIES_LAG_RE / series_lag() parse those lines (none = an older pusher = "?"); the VERIFY line carries series_lag_s and names each table behind; takedown() HOLDS a lagging box before the COUNTER DRIFT pass, which would otherwise have taken it down. A held box's s3-push timer is re-armed by rearm() and keeps shipping. Gate tests/check_series_tail.py T1-T4. Operator: "yes to all of the prepared solutions" (2026-10-31).
v2.13 2026-10-26 — dtp r513 / STRM.1 — THE DRAIN WRITES THE DAY'S OHLC FILE BEFORE IT VERIFIES. The box's candle-logger.timer
      fires at 16:05 ±30 s and QUIESCE stops it at about the same moment, so on 2026-10-26 nine of fourteen boxes never wrote
      data/OHLC/<date>/<SYM>.csv before the drain and STREAMS reported "ohlc MISS: 9/14". The conductor owns the close, so its
      drain now starts candle-logger.service itself first - the unit the timer would have started, with its own environment,
      and systemctl waits for the oneshot - idempotent, and a failure does not stop the drain.
v2.12 2026-10-25 — S3.19 — THE REMOTE PURGE DIES WITH ITS BUDGET, NOT WITH NOBODY WATCHING. An ssh timeout kills the CLIENT; the box's `python3 warehouse/retention_purge.py` kept running with nobody reading it and held `feed_store` open into the next run (S3.17's collision). The remote command is now `timeout --kill-after=10 VERIFY_TIMEOUT_S python3 ...`: the SAME budget the ssh client is given (ssh_util adds only the connect allowance), so the purge is TERMed at the budget and KILLed 10s later even if the client is already gone. The exit code is still captured first (rc=124 TERM, 137 KILL) and a timed-out box is named in the log; retention_purge is resumable (a partial pass returns 4, r256), so a box cut short is purged at the next close. Gated by tests/check_purge_remote_timeout.py.
v2.11 2026-09-19 — FU.2 SECOND HALF, OPERATOR'S CALL — THE DRAIN FANS OUT TOO. v2.10 deliberately left this serial, one change at a time on the file that takes the fleet down; the operator ruled to fold it in rather than wait a week. 🔴 THE DRAIN IS THE LARGER PRIZE: each box runs a full --verify, a walk of 600+ prefixes against S3 at up to VERIFY_TIMEOUT_S, and fifteen of those in SERIES is the longest wait in the close — CND.3's own words, and on 2026-09-10 the run was genuinely hung and looked identical to a slow one. Concurrent, the phase costs MAX(per-box) rather than SUM. 🔑 CND.3's PROPERTY IS PRESERVED AND SHARPENED, AND THAT IS THE ONLY REASON THIS IS SAFE TO DO. A BLOCKING gather would have reintroduced the exact defect CND.3 was written against, in a WORSE form: nothing printed at all until the slowest box returns, so a single hung box shows silence for its whole timeout, where the serial version at least showed fourteen answering and then stalling on the fifteenth. So ssh_map gained an on_result callback and reports each box AS IT LANDS; the header names every box up front; and each line says how many have answered AND WHICH ARE STILL OUTSTANDING. That is strictly more than the serial version could say. ⚠️ C8/D4 UNTOUCHED - every box still gets its FULL timeout, never a shrinking slice. ⚠️ AND RESULTS ARE RETURNED IN THE CALLER'S ORDER, not completion order, so a human diffing two nightly logs does not read scheduler noise as change. Gated by check_drain_progress D1-D5 updated WITH the ruling and check_fanout_parallel.
v2.10 2026-09-19 — FU.2 — THE PURGE PHASE FANS OUT CONCURRENTLY: THE SAME BUDGET, SPENT ALL AT ONCE. 🔴 `PURGE_BUDGET_S` (600s, v2.6/CND.2) caps the whole phase and was spent SERIALLY on work that executes entirely ON the box — control only held an ssh session and waited. 📊 MEASURED over the seven closes to 2026-09-18 from this file's own log: the phase reached 7 → 7 → 3 → 2 → 2 → 3 → 4 boxes of FIFTEEN, and the trend is DOWNWARD because each box's store grows while the budget does not. A full rotation therefore takes 4–5 nights, which makes the 5-day `1m` retention policy ARITHMETICALLY UNREACHABLE: on 2026-09-19 PLTR and QQQ were both +14 days beyond policy on every interval, and PLTR sat at 93% disk with 661M free — past the DEV.7 guard, which fired for real 24s after a wake. 🔑 v2.9's DEBT ROTATION WAS NOT THE PROBLEM AND IS UNTOUCHED: it works, and the log shows the deferred set going first. THE BUDGET WAS THE PROBLEM. The work is per-box, independent and remote, so `ssh_util.ssh_map` (v0.5.0) dispatches all of them at once and THE PHASE NOW COSTS MAX(per-box) INSTEAD OF SUM(per-box). ⚠️ CND.2's PROTECTION IS TIGHTER, NOT LOOSER — that budget exists because the purge starved the halt and left the fleet up all night, and MAX is a smaller bound than SUM. ⚠️ AND C8 IS UNTOUCHED: every box still gets its FULL `VERIFY_TIMEOUT_S`, never a shrinking slice, which is the exact cut `check_conductor_purge` C8 refused once already — a 1.7M-row purge handed 30s fails at the ssh layer while its work continues on the far side. ⚠️ NOT MORE HEADROOM AND NOT A TRADE, which was the operator's explicit constraint: *"a smart way to solve this once and for all that does not involve adding more headroom and is not a painful trade-off of some sort."* ⚠️ THE DRAIN AND THE STATUS FAN-OUT ARE DELIBERATELY LEFT SERIAL in this revision — same defect, same fix, but one change at a time on the file that takes the fleet down. The drain is the larger prize (CND.3 calls it the longest unnarrated wait in the close) and it is filed, not folded in. Gated by tests/check_fanout_parallel.py P1-P6b, born red at 6e3c84a.
v2.9  2026-09-11 — dtp r361 / CND.6 — THE BOXES THE BUDGET SKIPS GO FIRST AT THE NEXT CLOSE. `fleet.get_fleet` returns `sorted(mapping)`, so the purge walked AMD..UNH in the same order every night and r346's budget always cut the same tail: on 2026-09-11 it purged AMD..META and skipped MU, NFLX, NVDA, PLTR, QQQ, SPX, TSLA and UNH — MU carrying the fleet's largest store. v2.6's "a skipped box is purged tomorrow" was true of `retention_purge` (resumable, r256) and false of the ORDER: tomorrow the same seven boxes fit first and the same eight are skipped again. Now the skipped boxes are written to `data/purge_debt.json` — gitignored, because a tracked runtime file is one a discard recipe can rewrite (dtp r360) — and purged FIRST at the next close. A debt box that is HELD keeps its debt and is never purged: verified-only still outranks the debt. An unreadable debt file falls back to the sorted order and SAYS SO. Gated by tests/check_purge_budget.py B6-B11.
v2.8  2026-09-10 — dtp r348 / CND.3 — THE DRAIN NARRATES ITSELF. Operator: *"'Draining + verifying 15 boxes' is virtually useless information to the operator. I want to know which box you're on & how much progress per box."* Each box runs a full `--verify` — a walk of 600+ prefixes against S3 — and the panel printed ONE line then went silent for minutes; fifteen of those is the longest unnarrated wait in the close, and it is INDISTINGUISHABLE FROM A HANG. On 2026-09-10 the run genuinely was hung and looked exactly like a slow one. Now: a `[i/n] SYM verifying...` header BEFORE the call and `answered in Ns` after, because a line printed only on completion says where it FINISHED and never where it is STUCK. Gated by tests/check_drain_progress.py.
v2.7  2026-09-10 — dtp r347 / S3.26 — THE VERIFY LINE CARRIES `failed`, `pushed` AND `drained`. `DRAIN_RE` has captured all nine fields since v2.0 and the panel printed four, discarding the one number that decides WHY a box is short. r180's auto-heal runs ONLY when `total_failed == 0`, and any single stage raising counts as one failure that blocks healing for the entire box — so SHORT means either drift the heal could not reach (a prefix S3 holds no objects for) or a drain that FAILED and stopped the heal before it began, two different faults with two different fixes, and nothing on any report told them apart. COST, MEASURED: on 2026-09-10 seven boxes came back SHORT the day after a fleet reconcile and "did the heal even run?" could not be answered from any output the fleet produced — three nights of guessing at a question the parser already had the answer to. `drained` is the third case: a box that took no lock did no work at all. Gated by tests/check_verify_line_fields.py.
v2.6  2026-09-10 — dtp r346 / CND.2 — 🔴 THE PURGE STARVED THE HALT AND EVERY ALERT DOWNSTREAM OF IT. The conductor verified all 15 boxes and stopped the services on the 8 that passed, then sat inside the retention purge (prints 918,192 · greeks_series 484,442 · surface_series 691,626) until systemd's TimeoutStartSec=1800 killed it at 30 minutes — 1.762s of CPU over 30min of wall clock, blocked on deletes and not spinning. `ec2ops.stop` runs AFTER the purge, so THE FLEET STAYED UP ALL NIGHT; the P&L headline and the HELD-boxes alert are further downstream still, so the operator got fifteen STOPPED alerts and then silence. ⚠️ THIS FILE ALREADY CLAIMED IT COULD NOT HAPPEN — *"it never blocks the halt; a purge failure is logged and stepped over"* — which is true of a FAILURE and false of a SLOW RUN. The claim was about exceptions; nothing bounded TIME. 🔑 `PURGE_BUDGET_S` (default 600s, `DTP_PURGE_BUDGET`) caps the phase: boxes past the budget are SKIPPED, NAMED in the log and ALERTED, and the halt proceeds. The operator's 2026-08-27 ordering is untouched — the purge still runs after the drain is confirmed and BEFORE the box goes down; only its right to consume the entire budget is removed. ⚠️ RESUMABLE BY DESIGN: retention_purge returns 4 on a partial pass (r256), so a skipped box is purged tomorrow — a box left RUNNING is recovered by nothing, which is the trade this file already states. Gated by tests/check_purge_budget.py.
v2.5  2026-09-08 — dtp r322 / CND.1 — 🔴 THIS SERVICE HAS FAILED EVERY SESSION SINCE r287, AND THE FLEET STAYED UP. r287 added `import ettime` BUT PASTED IT INTO THE MIDDLE OF A SENTENCE IN THIS DOCSTRING (inside the v2.1 block below), so Python read it as prose, the name was never bound, and `main()` raised NameError at first use — in the SAME SECOND the service started, 436 lines after the "import". A NameError, not an ImportError, so nothing about it looked like a missing module. Discovered 2026-09-08 at 16:35 when the operator noticed 15/15 boxes still reachable half an hour after the 16:05 conductor. ⚠️ EVERY GATE WAS SELF-CONSISTENT AND EVERY GATE PASSED: the file parses, imports, its header is bumped and its changelog agrees. ⚠️ AND THE LOG LOOKED HEALTHY — `logs/eod_conductor.log` is append-only, so its tail showed a full VERIFY/PURGE block from the last night it worked. WHAT WAS LOST on each failed night: the control-side drain, the verify, and the ordered reports. The box-side self-close at 16:45 still ran, so the boxes came down and `warehouse/self_close.py` still purged — the backstop held, which is why nothing else screamed. Gated by tests/check_no_undefined_names.py.
v2.4  2026-09-05 — dtp r287 / TZ.1 — the naive `today` here asked a UTC box and rolled at 20:00 ET (19:00 in winter), so a report run after that silently asked for TOMORROW and came back empty. It now goes through `ettime`, the one ET/UTC boundary.
STOP TRADING → FILL THE BUCKET → VERIFY IT LANDED → TAKE THEM DOWN.

v2.3    2026-09-05  🔴 `head -3` ATE THE CAUSE OF EVERY PURGE FAILURE. The phase
        piped the remote purge through `head -3`, which was sized for the old
        one-line summary. On 2026-09-05 four boxes raised inside the purge and
        all the operator saw was `Traceback (most recent call last): | File
        ".../retention_purge.py", line 598, in <mo` — the OUTERMOST frame, with
        the exception type and the raising line cut off. It cost three round
        trips to learn it was `database is locked` on `DELETE FROM candles`.
        ⚠️ A TRACEBACK PUTS ITS CAUSE LAST, so `tail` is the only correct end
        of the pipe. And the reclaim line prints AFTER the deletion counts, so
        `head` guaranteed the checkpoint verdict was invisible on every box,
        every night — the one line that says whether a 1.6 GB WAL came back.
        ⚠️ THE PARTIAL-PURGE EXIT CODE IS READ (r256 returns 4). "removed 1,452
        rows" and "removed 1,452 rows and failed on four tables" are different
        facts, and only one needs an operator; the phase now says PARTIAL per
        box rather than letting it read as done.

v2.2    2026-09-05  RELEASE THE STORES BEFORE RECLAIMING THEM. The purge has
        run since v2.1 with `optionsbot` and `candle-feed` STILL RUNNING, and
        that is fine for deleting rows and fatal for getting the space back.
        🔴 MEASURED, NOT REASONED (otv4 tests/check_purge_reclaim.py R2/R2b):
        `wal_checkpoint(TRUNCATE)` returns **busy** while any other connection
        holds a read mark, and the WAL is only partly reclaimed — 7.1MB fell to
        4.4MB with a reader open and to 0 with none. That is almost certainly
        why MU carried a **1.6 GB `feed_store.db-wal`** beside a 2.3 GB store on
        2026-09-05, with META at 1.1 GB and AMD at 963 MB.
        `stop_services()` stops both units on the VERIFIED list only, between
        the verdict and the purge.
        ⚠️ ON `ok` ONLY, NEVER ON `held`. A held box is up for the operator to
        troubleshoot (his 2026-08-25 ruling), and it keeps everything until its
        next wake proves the push — taking its writers down would change what he
        is looking at.
        ⚠️ AFTER THE DRAIN, NOT BEFORE. Stopping first would make the drain
        cleaner still, but it would stop services on boxes that then get HELD,
        and a held box left with its services down is a different state from the
        one the ruling describes. The drain is unchanged; only the reclaim
        needed the release.
        ⚠️ AND IT NEVER BLOCKS THE HALT — a failed stop is logged and stepped
        over, the same rule the purge already follows: a box left running all
        night costs money and a large file does not.

v2.1    2026-08-27  THE RETENTION PURGE IS A CONDUCTOR PHASE. It was called
from warehouse/self_close.py, which fires at 16:45 — but this conductor stops
the boxes by ~16:08, so on any NORMAL night that timer fired into a stopped
machine and THE PURGE NEVER RAN. It executed only on nights the conductor had
already failed. Two months of "dry runs" were therefore also two months of no
runs at all: feed_store.db reached 1.5-1.8 GB per box, the 6.7 GiB roots hit
100%, and the fleet went blind MID-SESSION on 2026-08-27. `purge_verified()`
now runs inside takedown(), AFTER the verified list is built and BEFORE
ec2ops.stop() — the operator's words: "immediately after the s3 drain is
confirmed & BEFORE the go down command." It runs on `ok` ONLY, so a HELD box is
never purged and no day is deleted while it exists only locally. It reports the
row count PER BOX and shouts if a run comes back dry, because the original
failure was a log line that never changed. It never blocks the halt, and it does
NOT vacuum — that stalls the shutdown for minutes and is a manual operation.
Pinned by tests/check_conductor_purge.py (C2/C3 mutation-proven).

v2.0.1  2026-08-23  AUDIT F7: the COUNTER-DRIFT exception in takedown() was
DEAD CODE. drain_and_verify filtered the box's output with
`grep -E '^DRAIN|^  SHORT'`; the drift line s3_push prints begins
`  ⚠️ SMALL, CONSISTENT SHORTFALL…`, which matches neither, so "COUNTER DRIFT"
never reached `raw` and every drifted box was HELD — the exact overnight-fleet
outcome the v2.0.0 docstring says an earlier draft was rewritten to avoid.
Meanwhile otv4's self_close reads the FULL output and halts on the same
signal, so the two close paths disagreed despite sharing one verifier. The
filter now keeps the drift/variance lines too. Fail direction unchanged: a
box with no parseable DRAIN line is still NO_ANSWER and still held.

v2.0.0  2026-08-25  Operator's statement of intent, verbatim in effect:
"the boxes stop trading, fill the bucket. Conductor verifies data landed &
takes them down orderly."

🔴 WHAT THIS REPLACES AND WHY. v1.16 ran ELEVEN phases and the shutdown sat in
the MIDDLE of them, bound to a P&L report:

    gate → harvest → archive-recovery → REPORT(stops boxes) → backfill →
    daily-bars → archive-report → consolidate → label → excursion → coverage

⚠️ THE BOXES WERE STOPPED BY A PHASE WHOSE JOB WAS PRINTING P&L. Nothing
between "harvest ran" and "kill the boxes" checked that anything had ARRIVED.
`phase_report`'s only failure branch warns that a box may not have STOPPED —
it never asks whether the data got out first. That is the assumption this
rewrite removes.

⚠️ AND THE COMPLETENESS CHECK RAN LAST, AFTER THE BOXES WERE DEAD. Correct for
in-flight S3 objects, fatally late for anything else: chain snapshots CANNOT be
reconstructed after 16:00, so a gap found at 16:20 is a gap forever.

⚠️ ANALYSIS DOES NOT BELONG IN A SHUTDOWN SEQUENCE. backfill, daily-bars,
archive-report, consolidate, label and excursion are all REPORTS. They are out
of this file entirely and run on their own timer against the bucket, where they
cannot race a box that is being stopped and cannot delay a stop that should
already have happened.

🔑 THE VERIFIER WAS ALREADY BUILT AND WAS NEVER WIRED. otv4's
`warehouse/s3_push.py --verify` drains, then reconciles the box's own
per-prefix counters against what S3 actually holds, on COUNT and BYTES, and
prints one machine-readable line. Its own docstring says: *"This is what the
EOD conductor gates a box's shutdown on, so the box answers for itself instead
of control modelling the box's local state."* It said that for twelve days
while the conductor stopped boxes blind.

🔴 THE BOX ANSWERS FOR ITSELF. Control cannot know how many rows a box wrote;
only the box knows. Any verification control invents is control's MODEL of the
box, and a model that disagrees with reality fails silently in whichever
direction the model was wrong.

⚠️ A BOX THAT FAILS VERIFICATION STAYS UP, and that is a deliberate behaviour
change — v1.16 stopped everything regardless. A box left running overnight
costs money, so the failure is ALERTED, not merely logged.

Run:  python3 eod_conductor_v2.py                 # live
      python3 eod_conductor_v2.py --dry-run       # plan only, stops nothing
      python3 eod_conductor_v2.py --no-takedown   # verify only, leave all up
"""

from __future__ import annotations

import argparse
import base64
import fcntl
import hashlib
import json
import os
import re
import shutil
import sys
import threading
import time
import zlib
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config                                                   # noqa: E402
import ec2ops                                                   # noqa: E402
import fleet                                                    # noqa: E402
import instance_registry                                        # noqa: E402
import known_bad                                                # noqa: E402  v2.23 RPT.35
import ssh_util                                                 # noqa: E402
import ettime                                            # noqa: E402
import market_calendar                                         # noqa: E402
try:
    import notify                                               # noqa: E402
except Exception:                                               # noqa: BLE001
    notify = None

INSTALL_DIR = getattr(config, "INSTALL_DIR", "~/options-trader")

# v2.21 (LOCK.1): the one fleet lock; wake_and_bake runs under `flock` on it and study_dispatch.fleet_lock() takes it.
FLEET_LOCK = "/tmp/claude-fleet.lock"


def take_fleet_lock(path=None):
    """Hold the fleet lock until this process exits. Waits (blocking) for a bake or wake that holds it."""
    fh = open(path or FLEET_LOCK, "a")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        _log("LOCK", f"{path or FLEET_LOCK} is held (a bake or wake is running) - waiting for it")
        fcntl.flock(fh, fcntl.LOCK_EX)
    _log("LOCK", f"holding {path or FLEET_LOCK} for the close")
    return fh

# ⚠️ A DRAIN+VERIFY IS MINUTES OF WORK, NOT SECONDS. Generous on purpose: the
# cost of waiting is a slower close, the cost of timing out is a box held up
# for a transport failure that looks exactly like a data failure.
PURGE_BUDGET_S = int(os.environ.get("DTP_PURGE_BUDGET", "600"))
VERIFY_TIMEOUT_S = int(os.environ.get("DTP_VERIFY_TIMEOUT", "900"))
PURGE_KILL_AFTER_S = 10      # v2.12 / S3.19: SIGKILL this long after the remote purge's SIGTERM
# 🔴 r361 / CND.6 — WHO THE BUDGET SKIPPED LAST CLOSE. Local runtime state,
# gitignored: a tracked file here is one a discard recipe can rewrite.
PURGE_DEBT_PATH = os.path.join(config.DATA_DIR, "purge_debt.json")

# ⚠️ ONE LINE PER BOX, PARSED. Not scraped prose — s3_push prints a stable
# key=value line precisely so this can be machine-read.
DRAIN_RE = re.compile(
    r"DRAIN host=(?P<host>\S+) sym=(?P<sym>\S+) drained=(?P<drained>\S+) "
    r"pushed=(?P<pushed>\d+) failed=(?P<failed>\d+) prefixes=(?P<prefixes>\d+) "
    r"local=(?P<local>\d+) s3=(?P<s3>\d+) short=(?P<short>\d+) (?P<verdict>\S+)")
# v2.14 (SER.1) — s3_push v5.4 prints one `  SERIES_LAG <ns|table> series_lag_s=N` per series table BEFORE the
# DRAIN line (whose shape is unchanged). An older pusher prints none, and that reads "?" — never 0.
SERIES_LAG_RE = re.compile(r"^\s+SERIES_LAG (?P<table>\S+) series_lag_s=(?P<lag>\d+)", re.M)


def series_lag(text):
    """-> (max lag in seconds or None when the pusher printed no SERIES_LAG line, [(table, lag) behind])."""
    rows = [(m.group("table"), int(m.group("lag"))) for m in SERIES_LAG_RE.finditer(text or "")]
    if not rows:
        return None, []
    return max(l for _t, l in rows), [(t, l) for t, l in rows if l > 0]


def _log(tag: str, msg: str) -> None:
    print(f"[{tag:<10}] {msg}", flush=True)


def _notify(msg: str) -> None:
    if notify is None:
        return
    try:
        notify.send(msg[:900])
    except Exception:                                           # noqa: BLE001
        pass


# ── STEP 0 — TAKE OWNERSHIP OF THE CLOSE. ──────────────────────────────────
def quiesce(symbols, dry: bool) -> None:
    """Stop every OTHER writer before the conductor touches anything.

    🔴 THE CLOSE HAS NO OWNER TODAY, AND THAT IS THE ROOT OF A WHOLE CLASS OF
    PROBLEM. At 16:05 the candle-logger fires on the boxes, the conductor
    starts on control, the s3-push timer keeps firing every five minutes, and
    eod_bot ran at 16:01 — four things acting on the same boxes and the same
    S3 prefixes with nothing arbitrating between them.

    ⚠️ THE DUPLICATE-OBJECT PROBLEM IN THE BUCKET HAS THIS SHAPE. Two objects
    for one record, same epoch-ms, same byte size, different hash, written on
    different runs. A day already pushed gets pushed again by a second writer
    and lands under a new key. Whatever makes the hash unstable is a separate
    bug — but a single writer removes the CONDITIONS it needs.

    ⚠️ STOPPING THE TIMER IS NOT STOPPING THE PUSHER. `systemctl stop
    s3-push.timer` prevents FUTURE firings; a push already in flight keeps
    running, which is why the drain below takes the same flock the timer does
    rather than assuming the field is clear.

    ⚠️ AND THE TIMER MUST COME BACK. A conductor that disarms a timer and dies
    leaves the box with no pusher until someone notices — so re-arming happens
    in a finally, not at the end of the happy path.
    """
    if dry:
        _log("QUIESCE", f"[dry] would stop s3-push.timer + candle-logger.timer "
                        f"on {len(symbols)} box(es)")
        return
    _log("QUIESCE", "stopping other writers — the conductor owns the close")
    for sym, ip, _st in fleet.get_fleet(list(symbols)):
        fleet._exec(sym, ip,
                    "sudo systemctl stop s3-push.timer candle-logger.timer "
                    "2>/dev/null; echo quiesced")


def rearm(symbols, dry: bool) -> None:
    """Put the other writers back. ALWAYS RUNS, even on failure."""
    if dry:
        _log("REARM", f"[dry] would restart s3-push.timer + candle-logger.timer")
        return
    _log("REARM", "re-arming s3-push.timer + candle-logger.timer")
    for sym, ip, _st in fleet.get_fleet(list(symbols)):
        fleet._exec(sym, ip,
                    "sudo systemctl start s3-push.timer candle-logger.timer "
                    "2>/dev/null; echo rearmed")


# ── STEP 1 — STOP TRADING. THE BOXES STAY UP. ───────────────────────────────
def stop_trading(symbols, dry: bool) -> list:
    """Stop the bot on each box. The FEED and the machine stay up.

    ⚠️ STOPPING THE BOT IS NOT STOPPING THE BOX. The distinction is the whole
    design: a stopped bot places no orders, while a live machine can still
    flush its stores and answer for what it pushed. v1.16 conflated the two
    and lost the ability to ask.

    ⚠️ THE FEED IS LEFT RUNNING ON PURPOSE. A candle that closes at 16:00 is
    still arriving at 16:05, and killing the feed here would truncate the very
    session this chain exists to preserve.
    """
    if dry:
        _log("STOP", f"[dry] would stop optionsbot on {len(symbols)} box(es)")
        return list(symbols)
    _log("STOP", f"stopping optionsbot on {len(symbols)} box(es) — "
                 f"feed and machine STAY UP")
    for sym, ip, _st in fleet.get_fleet(list(symbols)):
        rc, out, err = fleet._exec(sym, ip, "sudo systemctl stop optionsbot; echo stopped")
        if rc != 0:
            _log("STOP", f"  {sym}: rc={rc} {err.strip()[:60]}")
    return list(symbols)


# ── STEP 2 + 3 — FILL THE BUCKET, AND SAY WHAT LANDED. ──────────────────────
def drain_and_verify(symbols, dry: bool) -> dict:
    """Each box drains to S3 then reconciles its own counters against S3.

    Returns {symbol: {...parsed DRAIN line...}}.

    ⚠️ THIS IS ONE SSH ROUND TRIP, NOT TWO. `--verify` drains first and
    verifies after, so there is no window between "pushed" and "checked" for
    the 5-minute timer to slip into.

    ⚠️ IT ALWAYS EXITS 0 BY DESIGN, so a SHORT box cannot make the fleet
    runner discard the output — the very failure that made three `grep -c`
    calls report "0/29 succeeded" and throw away the counts. The VERDICT IS IN
    THE LINE, never in the exit code.
    """
    if dry:
        _log("DRAIN", f"[dry] would run s3_push --verify on {len(symbols)} box(es)")
        return {s: {"verdict": "OK", "short": "0", "dry": True} for s in symbols}

    _log("DRAIN", f"draining + verifying {len(symbols)} box(es) against S3")
    # v2.0.1 — F7: the drift/variance verdict lines MUST survive the filter,
    # or takedown()'s drift exception can never fire. Keep the whole verdict
    # block: the DRAIN line, the SHORT samples and the two-space diagnosis.
    # v2.13 (STRM.1): the owner of the close writes the day's ohlc file first - the timer QUIESCE stopped may not have.
    cmd = (f"cd {INSTALL_DIR} && {{ sudo systemctl start candle-logger.service >/dev/null 2>&1 || true; }} && "
           f"python3 warehouse/s3_push.py --verify 2>&1 | "
           f"grep -E '^DRAIN|^  ' || true")
    results = {}
    # 🔴 THE DEFAULT SSH TIMEOUT KILLS THIS. `ssh_util.ssh_run` uses
    # SSH_CONNECT_TIMEOUT (12s) + 10 = 22 SECONDS, and `--verify` walks 200+
    # prefixes against S3 — MINUTES of work. Measured 2026-08-23: NVDA came
    # back NO_ANSWER because the transport gave up, not because the box failed.
    # ⚠️ THE VERDICT LOGIC WAS RIGHT AND THE TRANSPORT WAS WRONG, which is the
    # worse shape: a timeout is INDISTINGUISHABLE from a silent box, so it
    # correctly refused to take a box down for a reason that did not exist.
    # ⚠️ AND THE OPERATOR'S STANDING RULE ALREADY SAID SO — "`--verify` must NOT
    # go through option 14" names this exact ceiling. I built on fleet._exec
    # without carrying the constraint across.
    # 🔴 r348 — SAY WHICH BOX, AND SAY IT BEFORE THE WAIT. Operator, 2026-09-10:
    # *"'Draining + verifying 15 boxes' is virtually useless information... I
    # want to know which box you're on & how much progress per box."* Each box
    # takes a full `--verify` — a walk of 600+ prefixes against S3 — and the
    # panel printed ONE line and then went silent for minutes. Fifteen boxes
    # of that is the longest unnarrated wait in the close, and it is
    # indistinguishable from a hang: on 2026-09-10 the run WAS hung and looked
    # exactly the same as a slow one.
    # 🔑 THE HEADER GOES OUT BEFORE THE CALL, the elapsed time after. A line
    # printed only on completion tells you where it FINISHED, never where it
    # is STUCK — which is the one thing the operator needs while it runs.
    # ⚠️ `_log` flushes on every call — that is what makes a header useful
    # under devtools' pipe, where a buffered line would arrive together with
    # the result it was meant to precede.
    # 🔴 CONCURRENT SINCE v2.11. Fifteen boxes each walking 600+ prefixes was
    # the longest wait in the close by a wide margin — and it was SERIAL on
    # work that runs entirely on the box. Same change as the purge phase one
    # step down, on the phase that costs the most.
    # 🔑 CND.3's PROPERTY IS PRESERVED AND SHARPENED, WHICH IS THE ONLY REASON
    # THIS IS SAFE. That rule exists because the panel printed one line and
    # went silent, indistinguishable from a hang. A blocking gather would have
    # REINTRODUCED it in a worse form: one hung box would show nothing at all
    # for its entire timeout. So `ssh_map` reports each box AS IT LANDS, and
    # the header below names every box up front — so at any moment the log
    # says how many have answered and, on a stall, WHICH ARE OUTSTANDING.
    # That is strictly more than the serial version could say.
    # ⚠️ EVERY BOX STILL GETS ITS FULL VERIFY_TIMEOUT_S (C8 / D4).
    _fleet = list(fleet.get_fleet(list(symbols)))
    _n = len(_fleet)
    _order = [sym for sym, _ip, _st in _fleet]
    _log("DRAIN", f"  verifying {_n} box(es) concurrently, up to "
                  f"{VERIFY_TIMEOUT_S}s each: {' '.join(_order)}")
    _t0 = time.monotonic()
    _seen = []

    def _landed(sym, _res, done, total):
        _seen.append(sym)
        _out = [s for s in _order if s not in _seen]
        _log("DRAIN", f"  [{done}/{total}] {sym:<6} answered in "
                      f"{time.monotonic() - _t0:.0f}s"
                      + (f" · outstanding: {' '.join(_out)}" if _out else ""))

    _res = ssh_util.ssh_map([(s, ip) for s, ip, _st in _fleet], cmd,
                            timeout=VERIFY_TIMEOUT_S, on_result=_landed)
    _w = getattr(ssh_util.ssh_map, "last_waves", 1)
    _log("DRAIN", f"  all {len(_res)}/{_n} answered in "
                  f"{time.monotonic() - _t0:.0f}s · {_w} wave(s)"
                  + ("  ⚠️ POOL NARROWER THAN THE FLEET" if _w > 1 else ""))
    for sym, ip, _st in _fleet:
        rc, text, err = _res.get(sym, (255, "", "no result"))
        m = DRAIN_RE.search(text or "")
        if not m:
            # ⚠️ NO LINE IS NOT "OK". A box that did not answer has not been
            # verified, and an unverified box is not taken down.
            results[sym] = {"verdict": "NO_ANSWER", "short": "?",
                            "raw": (text or err or "")[:200]}
            continue
        d = m.groupdict()
        d["raw"] = text
        _lag, _behind = series_lag(text)
        d["series_lag_s"] = "?" if _lag is None else _lag
        d["series_behind"] = _behind
        results[sym] = d
    return results


# ── STEP 4 — TAKE DOWN, PER BOX, ONLY ON ITS OWN VERIFICATION. ──────────────
# v2.15 (CAP.6): started by stop_services once optionsbot AND candle-feed are stopped - detached and bounded.
# capture_all refuses by itself while either unit is active. v2.16 (CAP.7): its own log, option-candles after
# candles-recent, a running check, and the takedown waits for it (bounded, wait_for_capture).
# ⚠️ THE WHOLE BACKGROUND LIST IS REDIRECTED, not just its last command: a backgrounded `cd && ... &` subshell keeps the
# ssh channel's stdout open until its child exits, so the conductor's ssh would wait out the capture (gate K4).
CAPTURE_LOG = "logs/capture_nightly.log"   # v2.16: never capture_all.log, which systemd creates root-owned
CAPTURE_CMD = ("( cd ~/options-trader && mkdir -p logs && exec setsid nohup sh -c '"
               "timeout --kill-after=10 300 venv/bin/python tools/capture_all.py candles-recent; "
               "timeout --kill-after=10 2100 venv/bin/python tools/capture_all.py option-candles' "
               ">> " + CAPTURE_LOG + " 2>&1 ) < /dev/null > /dev/null 2>&1 & "
               "CP=$!; sleep 2; kill -0 $CP 2>/dev/null && echo CAPTURE running || echo CAPTURE NOT RUNNING")
# ⚠️ THE RUNNING CHECK ASKS ABOUT THE PID, NOT pgrep: the remote `bash -c` carrying this very command has
# "tools/capture_all.py" in its own command line, so any pgrep that matches the capture matches the asker too (found by
# K5). The background subshell execs into setsid -> nohup -> sh with the SAME pid (no job control: not a group leader),
# so $! lives exactly as long as the night's capture; a failed redirect ends it at once.
CAPTURE_WAIT_S = 1800                # seconds the takedown waits for a running capture (no knob: defaults live in code)
CAPTURE_DEADLINE_ET = (16, 40)       # ... and never past 16:40 ET: self_close fires at 16:45 on a box still up (v2.17)
CAPTURE_POLL_S = 30
CAPTURE_PROBE = ("pgrep -f '[c]apture_all.py (candles-recent|option-candles)' > /dev/null "
                 "&& echo CAPTURING || echo IDLE")


def _capture_budget(now_et=None) -> int:
    """Seconds the capture wait may spend: CAPTURE_WAIT_S, cut to the 16:40 ET deadline (0 when past it)."""
    now = now_et or ettime.now_et()
    dl = now.replace(hour=CAPTURE_DEADLINE_ET[0], minute=CAPTURE_DEADLINE_ET[1], second=0, microsecond=0)
    return max(0, min(CAPTURE_WAIT_S, int((dl - now).total_seconds())))


def wait_for_capture(ok: list, dry: bool, budget=None, poll=None, sleep=time.sleep, clock=time.monotonic) -> list:
    """v2.16 (CAP.7) — hold the takedown while a verified box is still capturing, up to `budget` seconds.

    Returns the boxes still capturing when the budget ran out ([] when all finished). ⚠️ BOUNDED, AND IT NEVER
    HOLDS A BOX UP: when the budget is spent the caller stops them anyway (the capture resumes at the next close).
    ⚠️ AN UNANSWERED BOX COUNTS AS DONE - a box whose ssh is wedged must not keep the fleet up.
    """
    budget = _capture_budget() if budget is None else budget
    poll = CAPTURE_POLL_S if poll is None else poll
    if not ok or dry or budget <= 0:
        return []
    t0 = clock()
    boxes = [(s, ip) for s, ip, _st in fleet.get_fleet(list(ok)) if ip]
    while boxes:
        res = ssh_util.ssh_map(boxes, CAPTURE_PROBE, timeout=30)
        busy = [s for s, _ip in boxes if "CAPTURING" in ((res.get(s) or (1, "", ""))[1] or "")]
        waited = int(clock() - t0)
        if not busy:
            _log("CAPTURE", f"every verified box has finished its capture ({waited}s waited)")
            return []
        if clock() - t0 >= budget:
            _log("CAPTURE", f"budget {budget}s spent - stopping anyway; still capturing: {', '.join(busy)} "
                            f"(it resumes at the next close)")
            return busy
        _log("CAPTURE", f"waiting on {len(busy)} box(es) still capturing: {', '.join(busy)} ({waited}s of {budget}s)")
        sleep(poll)
        boxes = [(s, ip) for s, ip in boxes if s in busy]
    return []


# ── v2.18 (RECAP.2) — THE DAY'S BOT-LOG ERRORS, COPIED TO CONTROL BEFORE THE STOP ─────────────────────────
BOTLOG_DIR = os.path.join(os.path.expanduser("~"), "reviews", "daily_brief", "botlogs")
BOTLOG_MAX_BYTES = 256 * 1024        # per box, cut on the box (head -c)
BOTLOG_MAX_LINES = 4000              # per box, the awk filter stops here
BOTLOG_REMOTE_S = 30                 # the box-side filter's own timeout
BOTLOG_BOX_S = 45                    # the ssh budget per box (ssh_util adds the connect allowance)
BOTLOG_JOIN_S = 5                    # the most the stop ever waits for the copy
_BOTLOG_AWK = (
    '/^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9] [0-9][0-9]:/ { day = substr($0, 1, 10); tb = 0;'
    ' if (day != D) next;'
    ' if (index($0, " [ERROR") || index($0, " [CRITICAL") || (index($0, "OptionsBot [") && index($0, "] STARTED"))'
    ' || index($0, "OptionsBot STOPPED") || index($0, ": [flags] ") || index($0, ": Service mode: ")) { print; n++ }'
    ' if (n >= M) exit; next }'
    ' { if (day != D) next; if (index($0, "Traceback (most recent call last)") > 0) { tb = 1; tl = 0 }'
    ' if (tb && tl < 60) { print; tl++; n++ } if (n >= M) exit }')
_BOTLOG_REDACT = ("sed -E -e 's/((token|secret|passw(or)?d|api[_-]?key|authorization|credential)[A-Za-z_]*"
                  "[[:space:]]*[=:][[:space:]]*)[^[:space:],;]+/\\1[REDACTED]/Ig'"
                  " -e 's/(bearer)[[:space:]]+[^[:space:]]+/\\1 [REDACTED]/Ig'")


def botlog_cmd(day: str) -> str:
    """The ONE box command: the day's error lines, Tracebacks and restart markers, bounded and redacted on the box.
    The awk program is single-quoted (it holds no single quote); the date is digits and dashes only."""
    d = re.sub(r"[^0-9-]", "", str(day))[:10]
    return ("{ cd \"$HOME/options-trader\" 2>/dev/null || { echo '== NOT READ: no ~/options-trader'; exit 0; }; "
            "F=''; for f in bot.log.5 bot.log.4 bot.log.3 bot.log.2 bot.log.1 bot.log; do "
            "[ -f \"$f\" ] && [ -n \"$(find \"$f\" -maxdepth 0 -newermt '" + d + " 00:00' 2>/dev/null)\" ] "
            "&& F=\"$F $f\"; done; "
            "echo \"== bot.log ($(echo $F))\"; "
            "[ -n \"$F\" ] && timeout " + str(BOTLOG_REMOTE_S) + " nice -n 10 awk -v D=" + d + " -v M="
            + str(BOTLOG_MAX_LINES) + " '" + _BOTLOG_AWK + "' $F | " + _BOTLOG_REDACT + "; "
            "echo '== optionsbot unit lifecycle (journal)'; "
            "timeout 10 journalctl -u optionsbot --since '" + d + " 00:00' --no-pager -o short-iso 2>/dev/null "
            "| grep -E 'systemd\\[[0-9]+\\]: .*(Started|Stopped|Stopping|Main process exited|Scheduled restart|"
            "Failed with result)' | tail -n 200 | " + _BOTLOG_REDACT + "; } 2>/dev/null | head -c "
            + str(BOTLOG_MAX_BYTES))


def _botlog_write(out_dir: str, sym: str, day: str, res) -> str:
    rc, out, err = res if res else (255, "", "no answer")
    os.makedirs(out_dir, exist_ok=True)
    p = os.path.join(out_dir, f"{sym}.txt")
    stamp = ettime.now_et().strftime("%Y-%m-%d %H:%M ET")
    if rc != 0:
        body = f"# {sym} {day} NOT READ: ssh rc={rc} {(err or '').strip()[:120]} (eod_conductor_v2, {stamp})\n"
    else:
        body = (f"# {sym} {day} bot.log extract: ERROR/CRITICAL lines, Tracebacks, restart markers (eod_conductor_v2, "
                f"{stamp}; at most {BOTLOG_MAX_LINES} lines / {BOTLOG_MAX_BYTES} bytes, secrets redacted)\n" + (out or ""))
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(body)
    os.replace(tmp, p)
    return p


def copy_botlogs(symbols, day, dry: bool, out_dir=None, journals=True):
    """v2.18 — start the copy in a daemon thread and return it (None when dry or nothing to copy). Never raises.
    v2.22: after the extract the same thread copies the full-day journals (copy_journals) unless journals=False."""
    if dry or not symbols:
        return None
    out_dir = out_dir or os.path.join(BOTLOG_DIR, str(day))

    def work():
        boxes = []
        try:
            boxes = [(s, ip) for s, ip, _st in fleet.get_fleet(list(symbols)) if ip]
            res = ssh_util.ssh_map(boxes, botlog_cmd(str(day)), timeout=BOTLOG_BOX_S)
            for s in symbols:
                _botlog_write(out_dir, s, str(day), res.get(s))
            _log("BOTLOG", f"copied {len(symbols)} box(es) to {out_dir}")
        except Exception as exc:                               # noqa: BLE001
            _log("BOTLOG", f"copy failed: {exc} (the stop goes ahead)")
        # v2.22 (JOURNAL.1): the full-day journal, the feed around a blind, the backfill and the prune - after the extract
        if journals and boxes:
            try:
                copy_journals(boxes, str(day), os.path.dirname(out_dir))
            except Exception as exc:                           # noqa: BLE001
                _log("JOURNAL", f"copy failed: {exc} (the stop goes ahead)")

    t = threading.Thread(target=work, name="botlog-copy", daemon=True)
    t.start()
    return t


def finish_botlogs(handle, wait_s=None) -> bool:
    """v2.18 — wait at most BOTLOG_JOIN_S for the copy; True when it finished. The stop goes ahead either way."""
    if handle is None:
        return True
    handle.join(BOTLOG_JOIN_S if wait_s is None else wait_s)
    if handle.is_alive():
        _log("BOTLOG", f"copy still running after {BOTLOG_JOIN_S if wait_s is None else wait_s}s - stopping anyway")
        return False
    return True


# ── v2.22 (JOURNAL.1) — THE FULL-DAY optionsbot JOURNAL, AND THE FEED'S JOURNAL AROUND A BLIND ──────────────────────
JOURNAL_REMOTE_S = 180               # the box-side journalctl's own timeout
JOURNAL_BOX_S = 240                  # the ssh budget per box for the journal
JOURNAL_MAX_GZ_BYTES = 8 * 1024 * 1024    # per box and day, cut on the box after gzip (a day is ~1 MB gzipped); bounds
                                          # control's memory too (9 boxes at once, zero swap)
JOURNAL_KEEP_DAYS = 90               # .journal.gz / .feed.log older than this many days are pruned (the operator: >= 90)
JOURNAL_BACKFILL_DAYS = 21           # a missing day this recent is copied at a later close (box journald holds ~3 weeks)
JOURNAL_BACKFILL_MAX = 5             # ... at most this many days per box a night, oldest first
JOURNAL_MIN_FREE_BYTES = 1024 ** 3   # control keeps at least 1 GiB free: below it the copy is skipped and said
FEED_UNIT = "candle-feed"            # OTV5 deploy/candle-feed.service; alert_triage.ACTION_CMD["RESTART_FEED"] restarts it
FEED_PAD_S = 300                     # the feed journal +- 5 min around each BLIND alert / RESTART_FEED action
FEED_MAX_WINDOWS = 12                # merged windows per box and day
FEED_REMOTE_S = 30                   # each window's journalctl timeout
FEED_BOX_S = 120                     # the ssh budget per box for the feed windows
FEED_MAX_BYTES = 512 * 1024          # per box and day, cut on the box
JOURNAL_RETIRED = ("NVDA", "AMD", "META", "CRM", "AVGO")   # retired 2026-11-27; config.RETIRED_BOXES when it exists
INBOX_DIR = os.path.join(config.DATA_DIR, "alert_router", "inbox")   # alert_triage writes <ET day>.jsonl here
BLIND_TYPES = ("BLIND", "BLIND_OPEN", "REFUSED")           # alert_triage.classify's blind episode types
JOURNAL_MANIFEST = "journal_manifest.tsv"
MANIFEST_COLS = ("sym", "status", "lines", "gz_bytes", "sha256", "feed", "copied", "note")
_JOURNAL_RX = re.compile(r"== JOURNAL BEGIN\n([A-Za-z0-9+/=]*)\n== JOURNAL END")
_ISO_RX = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d{4}) ")


def _retired() -> set:
    return {str(s).upper() for s in (getattr(config, "RETIRED_BOXES", None) or ())} | set(JOURNAL_RETIRED)


def _day_epochs(day: str) -> tuple:
    a, b = ettime.et_bounds(day, day)
    return int(a), int(b) - 1


def journal_cmd(day: str) -> str:
    """The ONE box command for a day's full optionsbot journal: read only (journalctl), redacted, gzipped, capped, and
    base64 between two marker lines on stdout. journalctl's own exit code goes to stderr as JOURNAL_RC=<n>."""
    t0, t1 = _day_epochs(re.sub(r"[^0-9-]", "", str(day))[:10])
    return ("{ { TZ=America/New_York timeout " + str(JOURNAL_REMOTE_S) + " nice -n 10 journalctl -u optionsbot "
            "--since @%d --until @%d --no-pager -o short-iso 2>/dev/null; echo \"JOURNAL_RC=$?\" >&2; } | "
            % (t0, t1) + _BOTLOG_REDACT + " | gzip -6 -c | head -c " + str(JOURNAL_MAX_GZ_BYTES)
            + " | { echo '== JOURNAL BEGIN'; base64 -w 0; echo; echo '== JOURNAL END'; }; }")


def feed_cmd(windows) -> str:
    """The ONE box command for the feed unit's journal in each [a, b] epoch window, redacted and capped."""
    parts = []
    for a, b in windows:
        parts.append("echo '== %s journal %s .. %s'; TZ=America/New_York timeout %d nice -n 10 journalctl -u %s "
                     "--since @%d --until @%d --no-pager -o short-iso 2>/dev/null | %s"
                     % (FEED_UNIT, ettime.stamp_et(a)[11:], ettime.stamp_et(b)[11:], FEED_REMOTE_S, FEED_UNIT,
                        int(a), int(b), _BOTLOG_REDACT))
    return "{ " + "; ".join(parts) + "; } 2>/dev/null | head -c " + str(FEED_MAX_BYTES)


def scan_journal(gz: bytes) -> tuple:
    """-> (lines, [(epoch, label)] its "BOT IS BLIND" lines), streamed in 1 MiB pieces (never the whole day in memory);
    a cut tail (a capped stream ends mid-member) is read as far as it goes."""
    n, blinds, tail = 0, [], b""
    d = zlib.decompressobj(16 + zlib.MAX_WBITS)
    buf = gz
    try:
        while True:
            chunk = d.decompress(buf, 1 << 20)
            buf = d.unconsumed_tail
            if not chunk:
                break
            data = tail + chunk
            cut = data.rfind(b"\n") + 1
            done, tail = data[:cut], data[cut:]
            n += done.count(b"\n")
            if b"BOT IS BLIND" in done:
                blinds += journal_blinds(done.decode("utf-8", errors="replace"))
    except zlib.error:
        pass
    return n, blinds


def inbox_events(day: str, sym: str, inbox_dir=None) -> list:
    """[(epoch, label)] the box's BLIND-type alerts and RESTART_FEED actions in control's triage inbox for `day`."""
    out = []
    try:
        fh = open(os.path.join(inbox_dir or INBOX_DIR, f"{day}.jsonl"), encoding="utf-8", errors="replace")
    except OSError:
        return out
    with fh:
        for ln in fh:
            try:
                r = json.loads(ln)
                if str(r.get("box") or "").upper() != sym.upper():
                    continue
                if r.get("kind") == "event" and r.get("type") in BLIND_TYPES:
                    out.append((float(r["ts"]), f"{r.get('type')} alert"))
                elif r.get("kind") == "action" and r.get("action") == "RESTART_FEED":
                    out.append((float(r["ts"]), "RESTART_FEED " + str(r.get("result") or "")[:24].strip()))
            except (ValueError, TypeError, KeyError, AttributeError):
                continue
    return out


def journal_blinds(text: str) -> list:
    """[(epoch, label)] every "BOT IS BLIND" line of a short-iso journal."""
    out = []
    for ln in text.splitlines():
        if "BOT IS BLIND" not in ln:
            continue
        m = _ISO_RX.match(ln)
        if m:
            try:
                out.append((datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S%z").timestamp(), "BOT IS BLIND (journal)"))
            except ValueError:
                continue
    return out


def feed_windows(events) -> list:
    """Merged [a, b] windows FEED_PAD_S either side of each event, oldest first, at most FEED_MAX_WINDOWS."""
    w = []
    for t, _lab in sorted(events):
        a, b = int(t) - FEED_PAD_S, int(t) + FEED_PAD_S
        if w and a <= w[-1][1]:
            w[-1][1] = max(w[-1][1], b)
        else:
            w.append([a, b])
    return [tuple(x) for x in w[:FEED_MAX_WINDOWS]]


def _manifest_update(day_dir: str, rows: dict) -> None:
    """Merge {sym: {col: value}} into <day_dir>/journal_manifest.tsv (one row per box; rewritten atomically)."""
    p = os.path.join(day_dir, JOURNAL_MANIFEST)
    have = {}
    try:
        for ln in open(p, encoding="utf-8").read().splitlines()[1:]:
            f = ln.split("\t")
            if f and f[0]:
                have[f[0]] = dict(zip(MANIFEST_COLS, f))
    except OSError:
        pass
    for sym, r in rows.items():
        have[sym] = dict(have.get(sym, {}), sym=sym, **r)
    os.makedirs(day_dir, exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write("\t".join(MANIFEST_COLS) + "\n")
        for sym in sorted(have):
            fh.write("\t".join(str(have[sym].get(c, "")).replace("\t", " ").replace("\n", " ")
                               for c in MANIFEST_COLS) + "\n")
    os.replace(tmp, p)


def _write_atomic(p: str, data: bytes) -> None:
    tmp = p + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.replace(tmp, p)


def copy_journal_day(boxes, day: str, root: str, inbox_dir=None) -> dict:
    """One day: each box's full optionsbot journal to <root>/<day>/<SYM>.journal.gz, then the feed unit's journal around
    that box's blinds to <SYM>.feed.log; the manifest names every box. -> {sym: status}."""
    day_dir = os.path.join(root, day)
    os.makedirs(day_dir, exist_ok=True)
    stamp = ettime.now_et().strftime("%Y-%m-%d %H:%M ET")
    res = ssh_util.ssh_map(boxes, journal_cmd(day), timeout=JOURNAL_BOX_S)
    rows, blinds = {}, {}
    for s, _ip in boxes:
        rc, out, err = res.get(s) or (255, "", "no answer")
        m = _JOURNAL_RX.search(out or "") if rc == 0 else None
        if not m:
            rows[s] = dict(status="NOT READ", lines="", gz_bytes="", sha256="", feed="", copied=stamp,
                           note=(f"ssh rc={rc} " + (err or "").strip()[:100]) if rc else "no journal payload")
            continue
        try:
            gz = base64.b64decode(m.group(1), validate=True)
        except ValueError:
            rows[s] = dict(status="NOT READ", lines="", gz_bytes="", sha256="", feed="", copied=stamp,
                           note="bad base64")
            continue
        jrc = re.search(r"JOURNAL_RC=(\d+)", err or "")
        jrc = int(jrc.group(1)) if jrc else None
        nlines, blinds[s] = scan_journal(gz)
        status = ("truncated" if len(gz) >= JOURNAL_MAX_GZ_BYTES
                  else "partial" if jrc not in (0, 1, None) else "ok")
        _write_atomic(os.path.join(day_dir, f"{s}.journal.gz"), gz)
        rows[s] = dict(status=status, lines=nlines, gz_bytes=len(gz),
                       sha256=hashlib.sha256(gz).hexdigest()[:16], feed="none", copied=stamp,
                       note=(f"journalctl rc={jrc}" if jrc not in (0, None) else ""))
    # the feed unit's journal around each blind: control's inbox and the journal's own BOT IS BLIND lines
    want = {}
    for s, ip in boxes:
        ev = inbox_events(day, s, inbox_dir) + blinds.get(s, [])
        if ev:
            want[s] = (ip, ev, feed_windows(ev))
    for s, (ip, ev, win) in want.items():
        fr = ssh_util.ssh_map([(s, ip)], feed_cmd(win), timeout=FEED_BOX_S).get(s) or (255, "", "no answer")
        names = ", ".join(f"{lab} {ettime.stamp_et(t)[11:16]}" for t, lab in sorted(ev))
        if fr[0] != 0:
            body = f"# {s} {day} {FEED_UNIT} journal NOT READ: ssh rc={fr[0]} {(fr[2] or '').strip()[:120]} ({names})\n"
            rows.setdefault(s, {})["feed"] = "NOT READ"
        else:
            body = (f"# {s} {day} {FEED_UNIT} journal, {FEED_PAD_S} s either side of: {names} "
                    f"({len(win)} window(s); eod_conductor_v2, {stamp}; at most {FEED_MAX_BYTES} bytes, secrets redacted)\n"
                    + (fr[1] or ""))
            rows.setdefault(s, {})["feed"] = f"{len(win)} window(s)"
        _write_atomic(os.path.join(day_dir, f"{s}.feed.log"), body.encode("utf-8"))
    _manifest_update(day_dir, rows)
    return {s: r.get("status", "") for s, r in rows.items()}


def backfill_days(root: str, sym: str, today: str) -> list:
    """Trading days of the last JOURNAL_BACKFILL_DAYS before `today` with no <SYM>.journal.gz, oldest first, capped."""
    t = date.fromisoformat(today)
    out = []
    for i in range(JOURNAL_BACKFILL_DAYS, 0, -1):
        d = t - timedelta(days=i)
        if market_calendar.is_trading_day(d) and not os.path.exists(os.path.join(root, d.isoformat(),
                                                                                f"{sym}.journal.gz")):
            out.append(d.isoformat())
    return out[:JOURNAL_BACKFILL_MAX]


def prune_journals(root: str, today: str, keep_days=None) -> list:
    """Remove .journal.gz / .feed.log in day folders more than keep_days (JOURNAL_KEEP_DAYS) before `today`.
    The extracts (<SYM>.txt) and the manifests stay. -> the paths removed."""
    cut = date.fromisoformat(today) - timedelta(days=JOURNAL_KEEP_DAYS if keep_days is None else keep_days)
    gone = []
    try:
        names = os.listdir(root)
    except OSError:
        return gone
    for n in names:
        if not re.match(r"^\d{4}-\d\d-\d\d$", n) or date.fromisoformat(n) >= cut:
            continue
        d = os.path.join(root, n)
        for fn in os.listdir(d):
            if fn.endswith(".journal.gz") or fn.endswith(".feed.log"):
                os.remove(os.path.join(d, fn))
                gone.append(os.path.join(d, fn))
    return gone


def copy_journals(boxes, day: str, root: str, inbox_dir=None) -> dict:
    """v2.22 — prune, check control's free disk, copy `day` for every box, then the backfill. -> {day: {sym: status}}."""
    boxes = [(s, ip) for s, ip in boxes if ip and str(s).upper() not in _retired()]
    if not boxes:
        return {}
    gone = prune_journals(root, day)
    if gone:
        _log("JOURNAL", f"pruned {len(gone)} file(s) older than {JOURNAL_KEEP_DAYS} days")
    os.makedirs(os.path.join(root, day), exist_ok=True)
    free = shutil.disk_usage(root).free
    if free < JOURNAL_MIN_FREE_BYTES:
        _log("JOURNAL", f"SKIPPED: control has {free // 2**20} MiB free (< {JOURNAL_MIN_FREE_BYTES // 2**20} MiB)")
        _manifest_update(os.path.join(root, day), {s: dict(status="SKIPPED", note=f"control disk free {free // 2**20} MiB",
                                                           copied=ettime.now_et().strftime("%Y-%m-%d %H:%M ET"))
                                                   for s, _ip in boxes})
        return {day: {s: "SKIPPED" for s, _ip in boxes}}
    done = {day: copy_journal_day(boxes, day, root, inbox_dir)}
    _log("JOURNAL", f"{day}: " + ", ".join(f"{s} {st}" for s, st in sorted(done[day].items())))
    due = {}
    for s, ip in boxes:
        for d in backfill_days(root, s, day):
            due.setdefault(d, []).append((s, ip))
    for d in sorted(due):
        done[d] = copy_journal_day(due[d], d, root, inbox_dir)
        _log("JOURNAL", f"backfill {d}: " + ", ".join(f"{s} {st}" for s, st in sorted(done[d].items())))
    return done


def stop_services(ok: list, dry: bool) -> dict:
    """Stop the writers on the verified boxes, so the reclaim can do its job.

    🔴 WHY IT EXISTS (v2.2). `retention_purge` checkpoints and vacuums, and
    BOTH are blocked by a live connection: `wal_checkpoint(TRUNCATE)` returns
    busy while another connection holds a read mark and the WAL is only partly
    reclaimed. Measured in otv4 `tests/check_purge_reclaim.py` R2/R2b — 7.1MB
    to 4.4MB with a reader, 7.1MB to 0 without. The fleet's evidence is MU's
    1.6 GB `feed_store.db-wal` beside a 2.3 GB database.

    ⚠️ `ok` ONLY. A HELD box keeps its services, because it is up for the
    operator to look at and its data is still the only copy.
    ⚠️ NEVER BLOCKS THE HALT. A stop that fails is logged and stepped over.
    ⚠️ NOT `disable` — the units must come back on the next wake. This stops
    the RUNNING service and touches nothing about whether it starts again.
    """
    out = {}
    if not ok:
        return out
    if dry:
        _log("STOP", f"[dry] would stop optionsbot + candle-feed on "
                     f"{len(ok)} verified box(es) before the purge, and start capture_all candles-recent "
                     f"+ option-candles")
        return out
    _log("STOP", f"releasing the stores on {len(ok)} verified box(es)")
    cmd = ("sudo systemctl stop optionsbot candle-feed 2>&1; "
           "echo STOPPED $(systemctl is-active optionsbot) "
           "$(systemctl is-active candle-feed); " + CAPTURE_CMD)
    for sym, ip, _st in fleet.get_fleet(list(ok)):
        rc, text, err = ssh_util.ssh_run(ip, cmd, timeout=VERIFY_TIMEOUT_S)
        line = (text or err or "").strip().replace("\n", " | ")
        out[sym] = line
        _log("STOP", f"  {sym}: {line or 'no output'}")
    return out


def _purge_order(ok: list) -> tuple:
    """(order, held_debt) — last close's skipped boxes FIRST, the rest sorted.

    🔴 r361 / CND.6. `fleet.get_fleet` sorts, so without this the budget cuts
    the SAME alphabetical tail every night and those boxes are never purged.
    ⚠️ ONLY VERIFIED BOXES ARE ORDERED. A debt box that is held tonight is not
    in `ok` and is not purged — it is returned as `held_debt` so it stays owed.
    ⚠️ UNREADABLE IS NOT EMPTY. A missing file is the first close (no debt);
    a file that exists and cannot be read is a fault, and it is said out loud
    rather than silently reverting to the order that caused this.
    """
    debt = []
    try:
        with open(PURGE_DEBT_PATH, encoding="utf-8") as f:
            debt = [str(s) for s in (json.load(f).get("skipped") or [])]
    except FileNotFoundError:
        debt = []
    except Exception as exc:                                    # noqa: BLE001
        _log("PURGE", f"⚠️ purge debt unreadable at {PURGE_DEBT_PATH} ({exc}) — "
                      f"falling back to alphabetical order; last close's "
                      f"skipped boxes are NOT known")
        debt = []
    first = [s for s in debt if s in ok]
    order = first + [s for s in sorted(ok) if s not in first]
    held_debt = [s for s in debt if s not in ok]
    return order, held_debt


def _save_purge_debt(owed: list) -> None:
    """Write who is still owed a purge. Atomic; a failure is logged, not raised.

    ⚠️ NEVER BLOCKS THE HALT — this runs between the purge and `ec2ops.stop`,
    so it may only log. A lost write costs one night of alphabetical order.
    """
    tmp = PURGE_DEBT_PATH + ".tmp"
    try:
        os.makedirs(os.path.dirname(PURGE_DEBT_PATH), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"skipped": owed, "date": ettime.today_et()}, f)
        os.replace(tmp, PURGE_DEBT_PATH)
    except Exception as exc:                                    # noqa: BLE001
        _log("PURGE", f"⚠️ purge debt NOT saved ({exc}) — the next close "
                      f"falls back to alphabetical order; owed: "
                      f"{', '.join(owed) or 'none'}")


def purge_verified(ok: list, dry: bool) -> dict:
    """Retention purge on the boxes that VERIFIED, before they are stopped.

    🔴 OPERATOR, 2026-08-27: *"It needs to be immediately after the s3 drain is
    confirmed & BEFORE the go down command."*

    ⚠️ WHY IT HAS TO LIVE HERE AND NOT IN `self_close`. The purge WAS called
    from `warehouse/self_close.py`, which fires at **16:45** — but the conductor
    stops the boxes by ~**16:08**, so on any normal night the 16:45 timer fires
    into a stopped machine and the purge NEVER RUNS. It ran only on nights the
    conductor failed. That is why two months of dry runs also happened to be two
    months of no runs at all, and why the fleet reached 100% disk and went blind
    mid-session on 2026-08-27.
    ⚠️ THIS IS THE OPERATOR'S STANDING RULE, RESTATED: anything that must happen
    before the boxes go down is a CONDUCTOR PHASE, never a separate timer and
    never a manual step.

    ⚠️ ORDERING IS THE SAFETY PROPERTY. It runs on `ok` — the list `takedown()`
    just built from boxes whose data is CONFIRMED IN S3 — so nothing is ever
    deleted from a box whose day is still only local. A HELD box is not purged;
    it keeps everything until its next wake proves the push.

    ⚠️ AND IT NEVER BLOCKS THE HALT. A purge failure is logged and stepped over;
    the box still comes down, because a box left running all night costs money
    and a large file does not.

    🔴 v2.2 — THE RECLAIM NOTE THAT STOOD HERE WAS WRONG AND IS REPLACED. It
    read "SQLite reuses freed pages and the store reaches steady state", which
    is true and not the same as the space coming back: steady state is a plateau
    at the HIGH-WATER MARK. Measured fleet-wide 2026-09-05, every `feed_store`
    carried 18-34% free pages while four boxes ran out of disk. The reclaim now
    lives in `retention_purge` — one implementation, both close paths — and it
    is GATED on free disk exceeding the live size, with `SQLITE_TMPDIR` on the
    data directory because `/tmp` is a 476M tmpfs and a 1.8G rewrite cannot fit
    in it (learned on MU, NVDA and QQQ, 2026-08-27).
    ⚠️ THIS PHASE STILL RUNS NOTHING OF ITS OWN. A second reclaim here would be
    two answers to one question and would bypass that gate.
    """
    out = {}
    if not ok:
        return out
    if dry:
        _log("PURGE", f"[dry] would purge {len(ok)} verified box(es) "
                      f"before takedown")
        return out
    _log("PURGE", f"retention purge on {len(ok)} verified box(es)")
    # 🔴 v2.3 — `tail`, NOT `head`. A traceback puts its cause LAST, and the
    # reclaim verdict prints after the deletion counts, so `head -3` truncated
    # both — the checkpoint result was invisible every night and a failure
    # showed only its outermost frame. 12 lines covers a summary plus a real
    # exception; the purge's own output is bounded.
    # ⚠️ REDIRECTED, NOT PIPED — `echo rc=$?` after a pipeline reports TAIL's
    # exit code, not the purge's, which is the swallowed-exit-code trap this
    # project already names for pytest. The full output also stays on the box
    # for a follow-up read, which is what `head -3` made impossible.
    # 🔴 v2.12 / S3.19 — `timeout` ON THE BOX, SAME BUDGET AS THE ssh CLIENT.
    # An ssh timeout kills the client only; without this the purge runs on,
    # unread, holding feed_store open into the next run (S3.17).
    cmd = (f"cd {INSTALL_DIR} && timeout --kill-after={PURGE_KILL_AFTER_S} {VERIFY_TIMEOUT_S} "
           f"python3 warehouse/retention_purge.py "
           f"--apply > /tmp/retention_purge.out 2>&1; rc=$?; "
           f"tail -12 /tmp/retention_purge.out; echo rc=$rc")
    # 🔴 r346 — A BUDGET, BECAUSE THE PURGE CAN STARVE THE HALT. This function
    # already promises it "never blocks the halt — a purge failure is logged
    # and stepped over", and that is true of a FAILURE and false of a SLOW RUN.
    # On 2026-09-10 the purge was still deleting (prints 918,192 ·
    # greeks_series 484,442 · surface_series 691,626) when systemd's
    # TimeoutStartSec=1800 killed the process at 30 minutes — so `ec2ops.stop`
    # NEVER RAN, fifteen boxes stayed up all night, and the P&L and HELD
    # alerts, which sit downstream of this, were never sent. 1.762s of CPU
    # over 30 minutes of wall clock: blocked on deletes, not spinning.
    # 🔑 THE OPERATOR'S 08-27 ORDERING IS UNCHANGED — the purge still runs
    # after the drain is confirmed and BEFORE the box goes down. Only its
    # right to consume the ENTIRE budget is removed.
    # ⚠️ RESUMABLE BY DESIGN: `retention_purge` returns 4 on a partial pass
    # (r256). A box left RUNNING is recovered by nothing.
    # 🔴 r361 — AND "PURGED TOMORROW" NEEDED AN ORDER TO BE TRUE. `get_fleet`
    # sorts, so the budget cut the same tail every night; the boxes skipped
    # last close now go FIRST (`_purge_order`), and who is still owed is
    # written back after the loop (`_save_purge_debt`).
    _order, _held_debt = _purge_order(list(ok))
    _ips = {s: ip for s, ip, _st in fleet.get_fleet(list(ok))}
    _t_phase = time.monotonic()
    _skipped = []
    # 🔴 FU.2 — CONCURRENT. THE SAME BUDGET, SPENT ALL AT ONCE.
    # The budget gated whether a box STARTED and was spent SERIALLY on work
    # that runs entirely ON the box — control only held an ssh session and
    # waited. Measured over the seven closes to 2026-09-18 it reached
    # 7 → 7 → 3 → 2 → 2 → 3 → 4 boxes of fifteen: a full rotation every 4–5
    # nights, which makes the 5-day `1m` retention policy arithmetically
    # unreachable. PLTR and QQQ were both +14 days beyond policy and PLTR sat
    # at 93% disk with 661M free, past the DEV.7 guard, which fired for real.
    # 🔑 THE PHASE NOW COSTS MAX(per-box) INSTEAD OF SUM(per-box).
    # ⚠️ CND.2's PROTECTION IS TIGHTER, NOT LOOSER. It exists because the purge
    # starved the halt and left the fleet up all night; MAX is a smaller bound
    # than SUM. And C8 is untouched — every box still gets its FULL
    # VERIFY_TIMEOUT_S and never a shrinking slice, which is the exact mistake
    # check_conductor_purge C8 refused once already.
    # ⚠️ THE DEADLINE AND THE DEBT ROTATION (CND.6) BOTH SURVIVE: a box the pool
    # could not dispatch inside the budget is still named and still carried.
    _pending = [(sym, _ips.get(sym, "")) for sym in _order]
    _log("PURGE", f"  dispatching {len(_pending)} box(es) concurrently "
                  f"(budget {PURGE_BUDGET_S}s, per-box {VERIFY_TIMEOUT_S}s)")
    _results = ssh_util.ssh_map(_pending, cmd, timeout=VERIFY_TIMEOUT_S)
    # ⚠️ QUOTE THE REAL BOUND, NEVER "ONE BOX'S TIMEOUT". A pool narrower than
    # the fleet runs in WAVES and the worst case is ceil(N/workers) x the
    # per-box timeout. At fifteen boxes and a default of sixteen workers this
    # is one wave — but it stops being one the moment the fleet grows past the
    # pool or DTP_FANOUT_WORKERS is lowered, and a stale "900s" in a report is
    # how that goes unnoticed.
    _w = getattr(ssh_util.ssh_map, "last_waves", 1)
    _el = time.monotonic() - _t_phase
    _log("PURGE", f"  {len(_results)} answered in {_el:.0f}s · {_w} wave(s) · "
                  f"worst case {_w * VERIFY_TIMEOUT_S}s"
                  + ("  ⚠️ POOL NARROWER THAN THE FLEET" if _w > 1 else ""))
    # 🔑 `PURGE_BUDGET_S` IS NOW A TRIPWIRE, NOT A GATE — AND IT IS GIVEN THAT
    # JOB RATHER THAN LEFT LIVE-LOOKING AND DEAD.
    # It used to gate whether a box STARTED. Concurrent dispatch removed that
    # role, and the `_deadline` it computed became a variable assigned and
    # never read. A constant that no longer binds anything, left in place, is
    # the thing the next reader tunes and then reports no effect from — so it
    # keeps a real job: the duration this phase is EXPECTED not to exceed.
    # ⚠️ IT NO LONGER SKIPS ANY BOX. Every box runs to completion; exceeding
    # the budget now means "this took longer than we think it should" and is
    # worth knowing, not worth truncating — truncating is what would orphan a
    # running purge into the next run's lock (S3.19 / S3.17).
    if _el > PURGE_BUDGET_S:
        _log("PURGE", f"  ⚠️ phase took {_el:.0f}s against a {PURGE_BUDGET_S}s "
                      f"budget — nothing was skipped, but this is slower than "
                      f"expected and the halt sits behind it")
        _notify(f"⚠️ EOD purge took {_el:.0f}s against a {PURGE_BUDGET_S}s "
                f"budget. All {len(_results)} box(es) completed; nothing was "
                f"skipped. The halt runs after this phase.")
    for sym in _order:
        ip = _ips.get(sym, "")
        if sym not in _results:
            _skipped.append(sym)
            continue
        # ⚠️ THE BUDGET GATES WHETHER A BOX STARTS, NEVER HOW LONG IT GETS.
        # A first cut shortened the per-box timeout to whatever budget
        # remained; `check_conductor_purge` C8 refused it, correctly — a
        # 1.7M-row purge takes minutes, so a box handed 30s fails at the
        # ssh layer while its work continues on the far side, which is
        # the exact failure C8 exists to prevent. Overshoot is therefore
        # bounded by ONE box's VERIFY_TIMEOUT_S past the budget, and that
        # is the right trade: a box that starts, finishes.
        rc, text, err = _results[sym]
        line = (text or err or "").strip().replace("\n", " | ")
        out[sym] = line
        # ⚠️ SAY WHAT WAS REMOVED, PER BOX. The two-month failure was a log line
        # that never changed; a per-box row count is the thing that would have
        # made "WOULD remove" visible on night one.
        _log("PURGE", f"  {sym}: {line[:120] or 'no output'}")
        if re.search(r"\brc=(124|137)\b", line):
            _log("PURGE", f"  ⏱️ {sym}: PURGE TIMED OUT ON THE BOX after {VERIFY_TIMEOUT_S}s and was "
                          f"killed there (S3.19) — partial pass, resumed at the next close.")
        if "WOULD remove" in line:
            _log("PURGE", f"  ⚠️ {sym}: PURGE RAN DRY — nothing was deleted. "
                          f"The store will keep growing.")
    if _skipped:
        # ⚠️ NAMED AND ALERTED, NEVER SILENT. Skipping a purge is a deliberate
        # trade — disk against a box left running — and the operator has to
        # know which boxes carry that debt into tomorrow.
        _log("PURGE", f"⏱️ BUDGET SPENT ({PURGE_BUDGET_S}s) — NOT purged: "
                      f"{', '.join(_skipped)}. They come down anyway and go "
                      f"FIRST at the next close.")
        _notify(f"⏱️ EOD purge budget spent — not purged: "
                f"{', '.join(_skipped)}. Boxes still taken down; they go "
                f"first at the next close.")
    _save_purge_debt(_skipped + _held_debt)
    return out


def _lag_s(r) -> int:
    """v2.14 (SER.1) — the box's parsed series lag; "?" (an older pusher) counts as 0, as it did before."""
    try:
        return int(r.get("series_lag_s") or 0)
    except (TypeError, ValueError):
        return 0


def takedown(results: dict, dry: bool, enabled: bool, botlogs=None) -> tuple:
    """Stop the instances that verified. Leave the rest UP, and say why.

    🔴 PER BOX, NOT FLEET-WIDE. One short box must not keep fourteen good ones
    running, and fourteen good ones must not carry one short box down with
    them.
    """
    # 🔴 DRIFT IS NOT LOSS, AND HOLDING A BOX FOR DRIFT IS WORSE THAN THE BUG.
    # `--verify` already classifies its own shortfall and prints the verdict:
    # a SMALL, CONSISTENT shortfall across several prefixes is the counter-drift
    # signature (duplicate PUTs inflate the ledger permanently and the objects
    # are all present); a VARYING one is possible real loss.
    # ⚠️ AN EARLIER DRAFT HELD ON ANY short>0. Ledger drift is a known and
    # EXPECTED condition on this fleet — measured 2026-08-25, every one of 15
    # boxes carried it — so that rule would have left the whole fleet running
    # overnight, every night, for a bookkeeping artifact. A gate that fires on
    # the normal case is not a gate.
    ok, held = [], []
    for s, r in results.items():
        raw = r.get("raw") or ""
        if r.get("verdict") == "OK" and str(r.get("short")) == "0":
            ok.append(s)
        elif _lag_s(r) > 0:
            # v2.14 (SER.1) — a series table behind its drain target is rows still on the box, not an inflated
            # counter. The drift pass below must never take such a box down.
            held.append(s)
        elif "COUNTER DRIFT" in raw:
            # Verified-present objects, inflated counter. Safe to take down,
            # and SAID OUT LOUD so it cannot pass unnoticed.
            _log("VERIFY", f"  {s}: shortfall is COUNTER DRIFT — objects are "
                           f"present; taking down and flagging for --reconcile")
            ok.append(s)
        else:
            held.append(s)

    if not enabled:
        _log("TAKEDOWN", f"skipped (--no-takedown) — {len(ok)} verified, "
                         f"{len(held)} short")
        return ok, held
    if dry:
        _log("TAKEDOWN", f"[dry] would stop {len(ok)} verified box(es); "
                         f"would HOLD {len(held)}")
        return ok, held

    # ── 🔴 v2.2 — RELEASE THE STORES, THEN PURGE, THEN HALT ─────────────
    # The order is the whole point: a checkpoint cannot truncate a WAL that a
    # live connection is holding, so the reclaim inside the purge is worth
    # whatever the bot and the feed have let go of.
    stop_services(ok, dry)

    # ── 🔴 PURGE BEFORE THE HALT, ON THE VERIFIED LIST ONLY ─────────────
    # Operator, 2026-08-27: *"immediately after the s3 drain is confirmed &
    # BEFORE the go down command."* `ok` is exactly that list.
    purge_verified(ok, dry)

    # ── v2.16 (CAP.7) — LET THE NIGHT'S CAPTURE FINISH, BOUNDED ────────
    # The capture started at stop_services runs beside the purge; the SPX and QQQ option chains outlast it. Bounded by
    # CAPTURE_WAIT_S; a box still capturing at the bound is stopped anyway and resumes at the next close.
    wait_for_capture(ok, dry)
    # v2.18 (RECAP.2): the bot-log copy _run_close started before this call; at most BOTLOG_JOIN_S, then the stop
    finish_botlogs(botlogs)

    if ok:
        # ⚠️ STOP BY INSTANCE ID, NOT BY SSH. A box whose sshd is wedged still
        # needs to come down, and the registry already holds the ids.
        _log("TAKEDOWN", f"stopping {len(ok)} verified box(es)")
        mapping, _ = instance_registry.discover(ok)
        ids = [r["instance_id"] for s, r in mapping.items()
               if s in ok and r.get("instance_id")]
        if ids:
            ec2ops.stop(ids)
            ec2ops.wait_state(ids, "stopped")
    if held:
        # ⚠️ ALERTED, NOT JUST LOGGED. A held box runs all night and costs
        # money; the operator has to learn about it this evening, not at 09:15.
        for s in held:
            r = results.get(s, {})
            _log("HELD", f"{s} — verdict={r.get('verdict')} "
                         f"short={r.get('short')} — LEFT RUNNING")
    return ok, held


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-takedown", action="store_true",
                    help="verify only; leave every box up")
    ap.add_argument("--only", default=None, help="comma-separated symbols")
    ap.add_argument("--settle", type=int, default=45,
                    help="seconds between stopping the bot and draining")
    a = ap.parse_args(argv[1:] if argv else None)

    date = ettime.today_et()
    dry = a.dry_run
    _log("START", f"EOD conductor v2 — {date}" + ("  [DRY-RUN]" if dry else ""))
    # v2.21 (LOCK.1): no bake or wake runs under the close. Taken BEFORE the fleet is read, so a bake it waited on is
    # seen as it left the boxes. Kept open (never closed) so the lock lives exactly as long as this process.
    lock_fh = take_fleet_lock() if not dry else None                    # noqa: F841

    only = ([s.strip().upper() for s in a.only.split(",")] if a.only else None)
    running = [s for s, _ip, st in fleet.get_fleet(only) if st == "running"]
    if not running:
        _log("START", "no boxes running — nothing to do")
        return 0
    _log("START", f"{len(running)} box(es): {', '.join(sorted(running))}")

    # 0 ─ take ownership: no other writer touches these boxes until we are done
    # ⚠️ EVERYTHING FROM HERE IS INSIDE try/finally. The timers MUST come back
    # even if the drain raises, the SSH dies, or the operator interrupts —
    # a box left with no pusher is a box quietly not warehousing.
    quiesce(running, dry)
    try:
        return _run_close(running, date, dry, a)
    finally:
        rearm(running, dry)


def _run_close(running, date, dry, a) -> int:
    # 1 ─ stop trading
    stop_trading(running, dry)

    # ⚠️ A SETTLE PAUSE, NOT A GUESS AT COMPLETION. The bot flushes its stores
    # on shutdown; draining the instant the stop command returns can race that
    # flush. This waits, then VERIFIES — it never assumes the wait was enough.
    if not dry and a.settle:
        _log("SETTLE", f"{a.settle}s for the bots to flush their stores")
        time.sleep(a.settle)

    # 2+3 ─ fill the bucket, and answer for it
    results = drain_and_verify(running, dry)
    for sym in sorted(results):
        r = results[sym]
        # 🔴 r347 — `failed`, `pushed` AND `drained` ARE PARSED AND WERE
        # THROWN AWAY. `DRAIN_RE` has captured nine fields since v2.0 and this
        # line printed four, discarding the one number that decides WHY a box
        # is short: r180's auto-heal runs ONLY when `total_failed == 0`, and
        # ANY single stage raising counts as one failure that blocks healing
        # for the WHOLE box.
        # 🔑 SO "SHORT" IS TWO DIFFERENT FAULTS — drift the heal could not
        # reach (a prefix S3 holds no objects for) or a drain that FAILED and
        # stopped the heal before it began — and no report distinguished them.
        # ⚠️ COST, MEASURED: on 2026-09-10 seven boxes came back SHORT the day
        # after a fleet reconcile, and "did the heal even run?" could not be
        # answered from any output the fleet produced.
        # ⚠️ `drained` is the third case: a box that took no lock did no work
        # at all, which is neither of the above.
        _log("VERIFY", f"{sym:<6} {r.get('verdict','?'):<10} "
                       f"short={r.get('short','?')} "
                       f"local={r.get('local','?')} s3={r.get('s3','?')} "
                       f"drained={r.get('drained','?')} "
                       f"pushed={r.get('pushed','?')} "
                       f"failed={r.get('failed','?')} "
                       f"series_lag_s={r.get('series_lag_s','?')}")
        for _t, _l in (r.get("series_behind") or [])[:4]:
            _log("VERIFY", f"  {sym}: {_t} {_l}s behind — rows still on the box; HELD so its timer ships them")

    # 4 ─ take down what verified
    # v2.18 (RECAP.2): first start the copy of each box's day of errors to control (every box this close saw, the
    # HELD ones too). It runs beside the purge and the capture wait; takedown() waits for it at most BOTLOG_JOIN_S.
    botlogs = copy_botlogs(list(results), date, dry) if not a.no_takedown else None
    ok, held = takedown(results, dry, not a.no_takedown, botlogs=botlogs)

    # ── P&L headline, before the full report run ────────────────────────
    # 🔴 THE OLD CHAIN COMPUTED P&L TWICE: eod_summary on each box at 15:50 and
    # eod_report on control at 16:15. Two answers to one question, and if they
    # disagreed nothing noticed. One source now, and it reads S3 — so it works
    # with every box already stopped, which is the whole point.
    # v2.23 (RPT.35): a flagged known-bad row for today HOLDS both report steps (never the close above).
    hold = [] if dry else known_bad.open_flags(date)
    if hold:
        _log("REPORTS", f"HELD: {len(hold)} known-bad row(s) not corrected: "
                        + ", ".join(f"{f.get('symbol')} {f.get('trade_id')}" for f in hold))
        try:
            known_bad.mark_held(date, [f.get("trade_id") for f in hold])
        except Exception as exc:                               # noqa: BLE001
            _log("REPORTS", f"could not record the hold: {exc}")
        _notify(known_bad.hold_line(date, hold))
    elif not dry:
        run_reports(date)

    _log("DONE", f"{len(ok)} verified and stopped · {len(held)} HELD UP")
    if held and not dry:
        _notify(f"⚠️ EOD {date}: {len(held)} box(es) HELD UP — data not "
                f"verified in S3: {', '.join(sorted(held))}. They are still "
                f"running.")
    elif not dry:
        _log("DONE", f"all {len(ok)} box(es) verified against S3 and stopped")
    # ⚠️ NON-ZERO ONLY WHEN A BOX IS HELD. A held box is the one condition that
    # needs a human tonight.
    return 1 if held else 0


def run_reports(date) -> None:
    """The close's two report steps, in order: the P&L headline, then the eod_analysis run (v2.23: moved here
    unchanged from _run_close so known_bad.release runs exactly what a hold skipped). Never raises."""
    try:
        import pnl_s3
        dates = [date]
        per_day, per_sym, tot = pnl_s3.collect(dates)
        text = pnl_s3.render(dates, per_day, per_sym, tot)
        print(text.replace("*", "").replace("`", ""))
        _notify(text)
    except Exception as exc:                               # noqa: BLE001
        # ⚠️ A P&L FAILURE MUST NOT MASK THE CLOSE. The takedown already
        # happened and its verdict is the important one; this says the
        # report failed rather than pretending the day was flat.
        _log("PNL", f"warehouse P&L unavailable: {exc}")
        _notify(f"⚠️ EOD {date}: boxes closed, but the warehouse P&L "
                f"could not be read: {exc}")

    # ── 5 ─ THE REPORTS, ORDERED, NOT TIMED ─────────────────────────────
    # 🔑 THE CONDUCTOR KNOWS WHEN THE CLOSE IS DONE, so it starts the reports
    # itself. An earlier version left them on a 16:30 timer with a 25-minute
    # gap "so a slow report cannot delay the close" — but ORDERING already
    # guarantees that: the reports begin AFTER takedown, when the close is
    # finished by definition. The gap was a clock standing in for a dependency.
    # ⚠️ IF CONTROL IS DISABLED, NO REPORTS RUN — and that is correct. Reports
    # are a control function; the BOXES still close themselves at 16:45 on
    # their own timer, which is the part that must not depend on control.
    # ⚠️ A REPORT FAILURE MUST NOT CHANGE THE CLOSE'S VERDICT. The takedown
    # already happened and its result is the one that matters, so this is
    # wrapped and its rc is not propagated.
    try:
        import eod_analysis
        _log("REPORTS", "starting the analysis run (reads S3; boxes are off)")
        eod_analysis.run(date, dry=False)
    except Exception as exc:                               # noqa: BLE001
        _log("REPORTS", f"analysis failed: {exc}")
        _notify(f"⚠️ EOD {date}: the close completed, but the report run "
                f"failed: {exc}. Re-run devtools item 56 — it reads S3 and "
                f"is safe to run any time.")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
