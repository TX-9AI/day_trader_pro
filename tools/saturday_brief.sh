#!/usr/bin/env bash
# day_trader_pro/tools/saturday_brief.sh — v2.6
# v2.6 (2026-12-27) — dtp r636 / SCORE.3 (operator-approved build 2026-12-27; the scoreboard is top priority, 12-04).
#   THE LIVE SCOREBOARD SITS AT THE TOP OF THE BRIEF, AND NO MODEL COMPUTES IT. Before the session the wrapper runs
#   tools/scoreboard_weekly.py (read only, local files, timeout SB_TIMEOUT_S = 300 s) into $WORK/scoreboard_weekly.md
#   and .json; a failure writes a NOT MEASURED block there instead (the rc named) and the run goes on. The run
#   parameters name the file (SCOREBOARD). After the session, on a full brief only, the file is spliced in VERBATIM
#   under the brief's title (the first "# " line in its first 5 lines, else line 1) between the SB_BEGIN / SB_END
#   comment markers (an earlier block between them is replaced, so a re-run never doubles it), then one
#   "SCOREBOARD inserted lines=N" ledger line, and the PRODUCED line as before. A short brief is set aside untouched.
#   Gate runs with SATURDAY_BRIEF_CLAUDE set skip the scorer (as they skip study_dispatch cleanup) unless
#   SATURDAY_BRIEF_SCOREBOARD names a stand-in scorer (for the gate only). Gate NEW tests/check_scoreboard_weekly.py.
# v2.5 (2026-12-27) — dtp r635 / SAT.11 (REC-20261128-19, operator-approved fix-here-first). THE BRIEF COUNTS ONLY
#   WHEN IT IS WHOLE, AND A USAGE LIMIT IS A RETRY, NOT A SILENT FAILURE. 11-28 the 03:00 session hit the CLI's usage
#   limit ("You've hit your 5-hour limit · resets 10:50am (UTC)"), the watchdog said ok, and the brief came from a
#   14:42 ET rerun by hand (830 lines). Now: (a) full_brief PATH = the file exists with >= FULL_MIN_LINES (300) lines
#   and all four v3 part headers at line start ("## 1. TRADING", "## 2. OUR EDGE", "## 3. BOT PERFORMANCE", "## 4.
#   RECOMMENDATIONS"). The brief-exists stand-down needs a full brief (a short one is set aside as
#   saturday_<date>.partial.md, one SET_ASIDE ledger line, and the run proceeds); after the session a full brief is
#   PRODUCED as before, a short one is renamed .partial.md with one "PRODUCED_INCOMPLETE lines=N <path>" line and rc 1;
#   the watchdog says ok only on a full brief and otherwise (setting a short one aside) retries once, "recovered" only
#   when the retry leaves a full brief. (b) No brief and this run's log carries the CLI's "hit your ... limit ·
#   resets H[:MM]am|pm (TZ)" -> "FAILED usage_limit resets=<UTC HH:MM>" instead of "FAILED fallback"; before its
#   retry the watchdog waits until 2 min past a reset still ahead that today's (UTC) ledger names, capped at
#   USAGE_WAIT_MAX_S (6 h), constants, never knobs (SATURDAY_BRIEF_SLEEP stands in for sleep and
#   SATURDAY_BRIEF_NOW_EPOCH for the watchdog's clock, for the gate only).
#   (d) PRIOR matches only saturday_YYYY-MM-DD.md (never *.partial.md or *.failed.md) and never today's.
#   Gate tests/check_sat_guards.py G1-G7 (new); check_saturday_brief v3.0 S51's stub writes a full brief.
# v2.4 (2026-11-30) — dtp r590 / AUTH.1. Every claude start (the brief, --smoke and so the --canary) goes through
#   tools/claude_auth.sh: the long-lived OAuth token is fetched from SSM at run time into CLAUDE_CODE_OAUTH_TOKEN for the
#   claude child only (the claude.ai sign-in expires 12-03..12-06); a failed fetch logs "token fetch failed, using
#   stored login" and runs as before. --smoke prints auth=oauth_token|stored_login and the canary's ledger line carries
#   it, so Wednesday's canary proves which login the chain used. The value is never written anywhere. The smoke file
#   and the failure marker take SATURDAY_BRIEF_SMOKE_OUT / SATURDAY_BRIEF_FAILED_FLAG (defaults unchanged) so a gate
#   never writes the real ones.
# v2.3 (2026-11-22) — dtp r572 / SD.3. The run parameters also name the week's WEEKNIGHT study runs (NIGHTLY: every
#   <WORK>/study_dispatch_nightly_<date> folder present, or "none"), which 2B collects beside Friday's. Labels only.
# v2.2 (2026-11-21) — dtp r570 / SAT.10 (the operator's new layout, 2026-11-21: "1) Trading- ... 2) Our edge- ...
#   3) Bot performance- ... 4) Recommendations"; spec v3.0). LABELS ONLY: the run parameters name the new parts (the
#   STUDIES line says 2B and its FALLBACK 1, the TREES line says 3A and 3B). The timer, the run order, the deadline export,
#   the Friday collection and the post-session cleanup are unchanged.
# v2.1 (2026-11-13) — dtp r552 / SAT.9 (the operator, 2026-11-13: "Yes, don't wait until Sunday to do that study. Add
#   it to the rest"). The study queue now runs Friday night (control timer dtp-study-dispatch, tools/friday_studies.sh,
#   17:15 ET, deadline Sat 02:30 ET) into this brief's WORK/study_dispatch. The run parameters name that folder
#   (STUDIES) and say whether Friday's state.json exists; the session collects it, and starts the dispatch itself only
#   as the prompt's FALLBACK 1. The deadline export and the post-session cleanup are unchanged.
# v2.0 (2026-11-11) — dtp r549 / SAT.8 (the operator, 2026-11-11: "What about just waking more boxes at the 0300 to
#   run these studies in parallel?"). The session now starts tools/study_dispatch.py, which runs the study queue on
#   the boxes. This wrapper EXPORTS STUDY_DISPATCH_DEADLINE_ET (the session's own deadline) so the dispatcher's
#   boxes are killed, cleaned and stopped before the session is, and after the session ends it runs
#   `study_dispatch.py cleanup` (only boxes claimed by study_dispatch; it refuses inside the trading window) so a
#   session killed at its deadline cannot leave a recruited box running or claimed.
# v1.9 (2026-11-08) — dtp r539 / TIMER.1 (the operator, 2026-11-08: "consolidate, clean up and optimize"). Comment
#   only: the layer table below named 07:17 / 08:47 / 11:17 UTC; the installed crontab fires the brief Sat 08:00 UTC,
#   the watchdog Sat 12:45 UTC and the canary Wed 07:17 UTC, and the in-session layer was removed (the crontab's
#   own header says why). The table now states what runs. No behaviour change.
# v1.8 (2026-11-08) — dtp r527 / SAT.6 (the 11-07 brief R9; hygiene queue item 2). Operator, 2026-11-07:
#   "These should all be addressed one at a time by their own agent".
#   · A MISSING PROMPT REFUSES FIRST. check_saturday_brief S5 was red in the 11-07 sweep (rc=0): the sweep
#     ran at 03:06-03:24 ET while the real brief held ~/.saturday_brief_inflight, so the wrapper STOOD
#     DOWN on the live marker before it ever reached the prompt check. A missing prompt is a broken chain
#     whatever else is true, so the refusal now comes before the brief-exists and in-flight stand-downs,
#     and it writes one REFUSED line to the ledger. The gate drives its own marker (S5c: a fresh marker
#     AND no prompt must still refuse).
#   · THE BRIEF'S TREES ARE OTV5 AND dtp, NOT THE FROZEN otv4. --smoke asked for otv4's HEAD and the
#     brief reported it as its tree; the run parameters now carry OTV5's and dtp's HEADs (TREES line, also
#     printed by --dry). The session still starts in ~/options-trader-v4: that is the working directory
#     Claude's project memory is keyed by (the operator's standing session uses the same one), and only
#     that; it is never read as a tree.
#   · THE PRIOR BRIEF COMES ONLY FROM ~/reviews/weekly/. The otv4/handoffs/ fallback is gone (no brief has
#     lived there since r520). A prior whose _work folder does not exist (10-31's were in /tmp) is passed
#     as NONE with the reason, so the session does not pass a dead --prior to botlog_scan/checker_sweep.
# v1.7 (2026-10-31) — dtp r520 / SAT.4. THE BRIEF IS REWRITTEN FOR THE FLEET THAT EXISTS, AND IT
#   LEAVES THE GITIGNORED FOLDER. The operator, 2026-10-31: "Re-do the entire brief".
#   · OUT defaults to ~/reviews/weekly/saturday_<date>.md (beside the daily reviews), not
#     options-trader-v4/handoffs/, which is gitignored and which check_scratch_purge P12
#     flags for every authored file. Its working files (sweep.json, botlog.json, disk.json)
#     go to ~/reviews/weekly/saturday_<date>_work/, so next week can diff against them.
#   · The spec it follows is the tracked docs/SATURDAY_BRIEF.md in this repo.
#   · A DEADLINE: the session is killed at 07:30 ET (SATURDAY_BRIEF_DEADLINE_ET), at most
#     SATURDAY_BRIEF_MAX_S (5 h) after it starts; the prompt is told the same time.
#   · THE REAL RUN WRITES ITS OWN IN-FLIGHT MARKER and removes it on exit. Until now only the
#     standing session wrote one, so a long fallback run had nothing stopping the watchdog's
#     retry from starting a second brief beside it. The marker expires after 5 h (was 3 h),
#     longer than the deadline allows a run to live.
# v1.6 (2026-10-02) — r456 / OPS.63. THE SELF-CALLS GO THROUGH bash, NOT THE
#   EXECUTE BIT. The 09-30 canary logged `saturday_brief.sh: Permission denied`
#   and marked the chain broken: git tracks this file 100644, and r454's land
#   rewrote it on disk without the +x it had been hand-given, so `"$0" --smoke`
#   (canary) and `"$0"` (the watchdog's retry) could not run. The brief itself
#   is unaffected — cron calls it via /bin/bash — and --smoke passed when run
#   directly 10-02. Now `bash "$0"`, so no land can break it this way again.
# v1.5 (2026-09-29) — r454 / OPS.61. TWO STANDING SECTIONS IN THE PROMPT, the
#   operator's weekly apples-to-apples read of the two populations. §6 MAIN vs
#   TEST: R per (lineage, strategy) from trade_report.modified_r, MATCHED DAYS
#   ONLY, GROSS OF FEES by his ruling (minuscule test sizes make fees measure the
#   sizing, not the strategy), n<10 flagged, and mean R with the best trade
#   removed. §7 THE TAPE: SOFI/AAL vs QQQ 5-minute return correlation from the
#   warehouse's own candles — "a meaningful proxy for QQQ on the mainline side,
#   not a replacement for QQQ-TEST" — with no conclusion drawn until weeks have
#   accumulated, his caution about one day. Recommendations moved to §8. Also:
#   the prompt's bare "(§40.1)" now names OTV4TEST's WA and quotes it, the same
#   dangling citation r447 fixed in WORKING_AGREEMENT.
# v1.4 (2026-09-26) — r445 / S1. THE MINIMUM-STOP VETO IS REPORTED WEEKLY AND
#   NEVER ENFORCED. Operator approved a REPORT in place of the live recorder I
#   had originally proposed. 🔑 THE RECORDER WAS REDUNDANT AND MEASURING IT IS
#   WHAT SHOWED THAT: `underlying_entry` and `underlying_stop` are present on
#   294 of 294 ORB trades, so what a `stop < 0.05% of spot` veto WOULD have
#   refused is computable RETROACTIVELY over the entire corpus — no box-side
#   code, no deploy, no risk to the trading path, and it works on history from
#   the first run rather than accumulating from today.
#   ⚠️ THE COMPUTATION IS SPELLED OUT IN THE PROMPT so every week's number is
#   the same number; a section that re-derives its own method each Saturday
#   produces a trend out of its own drift.
#   ⚠️ AND IT REPORTS THE KEPT SIDE TOO. A veto is only worth taking if what it
#   refuses is worse than what it keeps, and a refused-only figure cannot show
#   that. It is item 5, BEFORE recommendations — my first cut put it after, so
#   the brief would have reported a finding its own recommendations could not
#   reference.
# v1.3 (2026-09-26) — r440. THE PROMPT MAY NOW WAKE THE FLEET, AND MUST CLOSE
#   IT. Operator: *"The automated session should invoke the wake command
#   through the instance map if it needs to check anything."*
#   🔴 r394 TOLD THIS SESSION "DO NOT START THEM" AND THE OPERATOR HAD NEVER
#   ASKED FOR THAT. His own spec (handoffs/SATURDAY_BRIEF.md) says the
#   opposite in as many words: *"If you start at midnight, I have no problem
#   with that & you can bring up the fleet to check things."* The constraint
#   was mine, invented at r394, and on 2026-09-26 it cost an entire item —
#   the brief reported DISK 0/17 with AAL and SOFI never measured at all,
#   while the session had `Bash` in its tool list the whole time and could
#   have woken them. A session that obeys a wrong instruction correctly looks
#   exactly like one that hit a real limit.
#   ⚠️ THE CLOSE IS MANDATORY AND MUST SURVIVE A FAILURE. Seventeen boxes left
#   up bill all weekend; the prompt now requires the CLOSE even when a
#   measurement raises, and requires the `17/17 reached stopped` line to be
#   quoted rather than assumed.
#   ⚠️ AND THE COMMANDS ARE EXPLICIT, NOT `$PY`. The prompt is text handed to a
#   session, not a shell script — a `$PY` would not expand, and it appeared
#   nowhere else in the file. `./venv/bin/python` is named because dtp's venv
#   carries numpy and the system interpreter does not; the peer session had a
#   land refused by exactly that on the same day.
# v1.2 (2026-09-26) — r432. LOG and LEDGER are OVERRIDABLE, because the gate
#   was writing into them. check_saturday_brief runs THIS script for real with
#   SATURDAY_BRIEF_CLAUDE=/bin/false and a `touch -d "5 hours ago"` in-flight
#   marker — both correct tests — and every such run appended to the
#   PRODUCTION ledger. 97 `FAILED fallback rc=1` lines accumulated, which is
#   /bin/false exiting 1 exactly as instructed, plus 37 `REFUSED: no prompt
#   file` lines from S5 renaming the prompt away.
#   🔴 ON 2026-09-26 THAT LEDGER WAS READ AS A DEAD TIMER AND REPORTED TO THE
#   OPERATOR AS SUCH — on the morning of its FIRST EVER SATURDAY. The only
#   line cron ever wrote is `2026-09-23T07:17:10Z CANARY pass`. The mechanism
#   had never failed; its own test had made its evidence unreadable.
#   ⚠️ A CHECKER MAY NOT MANUFACTURE ENTRIES IN THE AUDIT TRAIL THE OPERATOR
#   READS. Same defect found in dtp's power ledger hours earlier (r431) and in
#   otv4 OPS.6, where checkers resolving ~-expanded defaults built a month of
#   stray bot.log on control. The peer session states it as §40.1: a check may
#   assert only what its OWN child could have done.
# v1.1 (2026-09-20) — dtp r396 / SAT.3. THE SAFETY CLAIM IN v1.0 WAS FALSE
#   and is corrected in the body; this file now EXPORTS VERTIGO_UNATTENDED=1
#   on every path and the lander refuses it. SATURDAY_BRIEF_OUT is
#   overridable so the gate need not run against the live brief path.

# v1.0 (2026-09-20) — dtp r394 / SAT.2. THE SATURDAY BRIEF, ON A TIMER.
#
#   Operator, 2026-09-20: "Everything that you've done for me today has not
#   required any elevated permissions. So I see no reason why waking you with
#   a timer would be any different." He was right, and FOUR of my claims about
#   this mechanism were wrong before one of them was measured:
#     · "it needs sudo"            — no: a USER crontab installs as ubuntu
#                                     through the setgid /usr/bin/crontab.
#     · "cron can only run a script, not the analysis" — no: it runs claude.
#     · "CRON_TZ handles DST"      — NOT SUPPORTED by cron 3.0pl1. A live
#                                     probe never fired and the string is
#                                     absent from /usr/sbin/cron. That entry
#                                     was SILENTLY DEAD.
#     · "--continue wakes his agent" — it APPENDS TO THE LIVE SESSION'S
#                                     TRANSCRIPT. Measured against the
#                                     operator's own running session:
#                                     5137 -> 5161 lines, md5 changed, ZERO
#                                     new session files, and the reply written
#                                     as an assistant entry under THAT
#                                     SESSION'S OWN ID.
#   Every one came from reasoning about a mechanism instead of running it.
#
# 🔑 HE REATTACHES TO A LONG-LIVED AGENT AND THAT IS THE ONE TO WAKE. So the
#   PREFERRED path is an in-session scheduler firing inside that process —
#   not this file. This file is the durable layer underneath it.
#
# 🔴 FOUR LAYERS, BECAUSE THE FAILURE THIS MUST SURVIVE IS SILENCE. A timer
#   that stops firing is indistinguishable from a quiet week.
#     1 REMOVED    the in-session layer (it died with the session that made
#                  it, silently; see the crontab header).
#     2 BRIEF      Sat 08:00 UTC (this file, no flag) = 03:00 EST / 04:00 EDT.
#                  ISOLATED --session-id, stands down if the brief exists or
#                  another run is in flight.
#     3 WATCHDOG   Sat 12:45 UTC (--watchdog). Retries once, then leaves a
#                  file the operator trips over. Nothing here pages them (§17).
#     4 CANARY     WED 07:17 UTC (--canary). Proves the chain midweek, so a
#                  break is found then rather than on Saturday morning.
#
# 🔴 v1.1 — THE ORIGINAL SAFETY CLAIM HERE WAS FALSE AND IS CORRECTED.
#   v1.0 said: "IT LANDS NOTHING, AND THAT IS ENFORCED RATHER THAN REQUESTED.
#   `--allowedTools` omits the lander and every fleet mutator."
#   ⚠️ OMITTING THE LANDER FROM A TOOL LIST DOES NOTHING. `--allowedTools`
#   grants the Bash TOOL, and a tool-name grant DOES NOT SCOPE SHELL COMMANDS
#   — the lander is reached THROUGH Bash. MEASURED 2026-09-20: a session
#   granted only `Bash` was asked to `touch /tmp/allowtest_marker` and the
#   file appeared. Worse, this file's own gate asserted `"deploy.sh" not in
#   TOOLS`, which verified a string was absent from a list that never scoped
#   anything — a check that provided no protection while reading as if it did.
#   🔑 FOUND BY A BRIEF THIS WRAPPER ITSELF PRODUCED. An unattended session
#   spawned during testing wrote 874 lines and led with this defect.
#   🔑 SCOPING IS NOT THE FIX EITHER. `Bash(git log:*)` genuinely blocks an
#   unlisted command — verified — but matching is prefix-based on the command
#   string, so the brief would stall at 03:17 on the first shape nobody
#   anticipated, with nobody awake to approve it.
#   ✅ SO THE ENFORCEMENT MOVED INTO THE THING BEING PROTECTED: this wrapper
#   exports VERTIGO_UNATTENDED=1 and tools/land.sh and tools/deploy.sh BOTH
#   REFUSE it, exit 9. That holds however the session behaves, it is
#   mutation-testable, and it does not rest on CLI semantics misread once.
#   The operator approves every land (§38.9, and his own standing rule).
#
# ⚠️ IT SENDS NOTHING. No Telegram (§17 — the alert path is for emergencies
#   and a weekly report is not one), no push, no commit. One file, then stop.
#
# Usage:  bash tools/saturday_brief.sh [--dry|--smoke|--canary|--watchdog]
set -uo pipefail

export PATH="/home/ubuntu/.local/bin:/usr/local/bin:/usr/bin:/bin"
# 🔴 THE ENFORCEMENT. Exported for EVERY path through this file — brief,
# smoke, canary and watchdog alike — because a session that can land is a
# session that can land whichever flag started it.
export VERTIGO_UNATTENDED=1
# The session's WORKING DIRECTORY only: Claude's project memory is keyed by it, and the operator's
# standing session uses the same one. It is frozen (otv4) and is never reported as the brief's tree.
ANCHOR="${SATURDAY_BRIEF_ANCHOR:-/home/ubuntu/options-trader-v4}"
# The trees the brief is ABOUT (v1.8): their HEADs go into the run parameters and --dry.
OTV5="${SATURDAY_BRIEF_OTV5:-/home/ubuntu/OTV5}"
DTP="${SATURDAY_BRIEF_DTP:-$(dirname "$(dirname "$(readlink -f "$0")")")}"
_head() { git -C "$1" rev-parse --short HEAD 2>/dev/null || echo "UNREADABLE"; }
TREES="OTV5 $(_head "$OTV5") ($OTV5) · dtp $(_head "$DTP") ($DTP)"
STAMP="$(date +%Y-%m-%d)"
# ⚠️ OVERRIDABLE SO THE GATE NEED NOT DEPEND ON TODAY'S REAL BRIEF. Its
# first cut ran against the live path, so once a genuine brief existed the
# wrapper correctly stood down and three checks failed for a reason that had
# nothing to do with what they assert.
WEEKLY="${SATURDAY_BRIEF_WEEKLY:-/home/ubuntu/reviews/weekly}"
OUT="${SATURDAY_BRIEF_OUT:-$WEEKLY/saturday_${STAMP}.md}"
WORK="${OUT%.md}_work"
MARKER="${SATURDAY_BRIEF_MARKER:-/home/ubuntu/.saturday_brief_inflight}"
# 🔑 THE PRIOR BRIEF, FOR THE WEEK-ON-WEEK DIFF: the newest saturday_*.md before today in the
# weekly folder ONLY (v1.8: no handoffs/ fallback). Its _work folder is the --prior for botlog_scan
# and checker_sweep; when it does not exist the session is told NONE and why.
# v2.5 (SAT.11): only saturday_YYYY-MM-DD.md is a brief; a .partial.md / .failed.md never is, nor today's.
PRIOR="$(ls -1 "$WEEKLY"/saturday_20*.md 2>/dev/null | grep -E '/saturday_20[0-9]{2}-[0-9]{2}-[0-9]{2}\.md$' \
         | grep -v "saturday_${STAMP}.md" | sort | tail -1)"
if [ -n "$PRIOR" ] && [ -d "${PRIOR%.md}_work" ]; then
  PRIOR_WORK="${PRIOR%.md}_work"
elif [ -n "$PRIOR" ]; then
  PRIOR_WORK="NONE - ${PRIOR%.md}_work does not exist; run botlog_scan and checker_sweep without --prior and say so"
else
  PRIOR_WORK="NONE - no prior brief; run botlog_scan and checker_sweep without --prior and say so"
fi
# ⏱ THE DEADLINE. The operator reads it after 07:30 ET; a session still running then is
# killed by timeout(1) and the wrapper records FAILED, rather than racing the reader.
DEADLINE_ET="${SATURDAY_BRIEF_DEADLINE_ET:-07:30}"
MAX_S="${SATURDAY_BRIEF_MAX_S:-18000}"
_dl=$(TZ=America/New_York date -d "today $DEADLINE_ET" +%s 2>/dev/null || echo 0)
BUDGET_S=$(( _dl - $(date +%s) ))
# Run by hand after the deadline: the ceiling alone applies.
if [ "$BUDGET_S" -le 0 ] || [ "$BUDGET_S" -gt "$MAX_S" ]; then BUDGET_S="$MAX_S"; fi
# 🔴 OVERRIDABLE SO THE GATE STOPS WRITING INTO THE OPERATOR'S EVIDENCE.
# check_saturday_brief runs THIS script for real with SATURDAY_BRIEF_CLAUDE
# set to /bin/false and a 5-hour-old in-flight marker. Both are correct tests.
# Both appended to the PRODUCTION log and ledger, so a `tail` of the ledger
# showed 97 `FAILED fallback rc=1` lines that were /bin/false doing its job —
# and on 2026-09-26 that read as a dead timer and cost a false alarm to the
# operator before its first Saturday had even arrived. A checker may not
# manufacture entries in the audit trail the operator reads (otv4 OPS.6; the
# peer session's §40.1: a check may assert only what its OWN child could do).
LOG="${SATURDAY_BRIEF_LOG:-/home/ubuntu/saturday_brief.log}"
# 🔑 A ONE-LINE-PER-RUN LEDGER, SEPARATE FROM THE CHATTY LOG. The failure this
# arrangement most needs to survive is SILENCE — a timer that stops firing is
# indistinguishable from a quiet week — so every invocation appends exactly
# one line saying what it did. `tail` on this answers "is the brief still
# happening?" without reading a megabyte of session output.
LEDGER="${SATURDAY_BRIEF_LEDGER:-/home/ubuntu/saturday_brief.ledger}"
# The prompt beside this script (v1.7), so a gate run from a build clone tests the clone's
# prompt, not the live one; the landed path is the same file it always was.
PROMPT_FILE="${SATURDAY_BRIEF_PROMPT:-$(dirname "$(readlink -f "$0")")/saturday_brief.prompt}"

# 🔑 READ AND MEASURE ONLY. Bash is needed because every measurement in this
# brief is a shell or python invocation, but the lander is reached only
# through tools/deploy.sh and that is NOT in this list, so a scheduled run
# cannot commit, push or deploy even if it decided to.
TOOLS="Bash,Read,Glob,Grep,Write,Edit,TodoWrite"

# 🔑 THE BINARY IS INJECTABLE SO THE GATE NEED NOT BUY A REAL RUN. The first
# cut of check_saturday_brief S4 proved the --smoke branch by EXECUTING it,
# which made a live API call on every land — wasteful, and flaky the moment
# the network hiccups, which is a gate that fails for a reason unrelated to
# the thing it checks. The default is unchanged for every real invocation.
CLAUDE_BIN="${SATURDAY_BRIEF_CLAUDE:-claude}"
# v2.4 (AUTH.1): the OAuth token helper. A missing helper is the stored login, never a failed job.
. "$(dirname "$(readlink -f "$0")")/claude_auth.sh" 2>/dev/null || {
  claude_auth_prepare() { CLAUDE_AUTH_SOURCE=stored_login; echo "$(date -u +%FT%TZ) claude auth: helper missing, token fetch failed, using stored login (auth=stored_login)" >> "${2:-/dev/null}"; }
  claude_auth_run() { "$@"; }; claude_auth_forget() { :; }; }
FAILED_FLAG="${SATURDAY_BRIEF_FAILED_FLAG:-/home/ubuntu/SATURDAY_BRIEF_FAILED.txt}"
# ── v2.6 (SCORE.3): THE LIVE SCOREBOARD, COMPUTED HERE, SPLICED IN VERBATIM ──────────────────────────────────
SB_PY="${SATURDAY_BRIEF_SCOREBOARD:-$(dirname "$(readlink -f "$0")")/scoreboard_weekly.py}"   # override: gate only
SB_MD="$WORK/scoreboard_weekly.md"
SB_TIMEOUT_S=300
SB_BEGIN="<!-- LIVE SCOREBOARD BEGIN (tools/scoreboard_weekly.py, inserted verbatim by saturday_brief.sh) -->"
SB_END="<!-- LIVE SCOREBOARD END -->"
sb_wanted() { [ -z "${SATURDAY_BRIEF_CLAUDE:-}" ] || [ -n "${SATURDAY_BRIEF_SCOREBOARD:-}" ]; }
run_scoreboard() {   # -> $SB_MD always exists after it (the page, or a NOT MEASURED block naming the rc)
  local py=/home/ubuntu/day_trader_pro/venv/bin/python rc
  [ -x "$py" ] || py=python3
  rm -f "$SB_MD"
  timeout "$SB_TIMEOUT_S" "$py" -I "$SB_PY" --md "$SB_MD" --json "$WORK/scoreboard_weekly.json" >> "$LOG" 2>&1
  rc=$?
  if [ "$rc" != 0 ] || [ ! -s "$SB_MD" ]; then
    printf '## LIVE SCOREBOARD — NOT MEASURED\n\nscoreboard_weekly.py rc=%s (see %s); no figure is given here.\n' \
      "$rc" "$LOG" > "$SB_MD"
    echo "$(date -u +%FT%TZ) SCOREBOARD not_measured rc=$rc" >> "$LEDGER"
  fi
}
splice_scoreboard() {   # $1 the brief, $2 the scoreboard page: the page between the markers under the title
  local tmp="$1.sb.$$"
  awk -v sb="$2" -v B="$SB_BEGIN" -v E="$SB_END" '
    function emit(  l) { print B; print ""; while ((getline l < sb) > 0) print l; close(sb); print ""; print E }
    $0 == B { skip = 1; next }
    skip { if ($0 == E) skip = 0; next }
    { buf[++n] = $0 }
    END {
      t = 0
      for (i = 1; i <= n && i <= 5; i++) if (buf[i] ~ /^# /) { t = i; break }
      if (t == 0) emit()
      for (i = 1; i <= n; i++) { print buf[i]; if (i == t) emit() }
    }' "$1" > "$tmp" && mv -f "$tmp" "$1"
}
# ── v2.5 (SAT.11): A BRIEF IS WHOLE OR IT IS NOT A BRIEF ──────────────────
# 11-28 a session stopped by the usage limit and the watchdog's bare `-f` test read "ok". A file is the brief only
# with FULL_MIN_LINES lines and the four v3 part headers; anything less is set aside as .partial.md and retried.
FULL_MIN_LINES=300
USAGE_WAIT_MAX_S=21600                            # the watchdog waits at most 6 h for a usage-limit reset
PARTIAL="${OUT%.md}.partial.md"
SLEEP_BIN="${SATURDAY_BRIEF_SLEEP:-sleep}"        # for the gate only: a stub that records the wait
WD_NOW="${SATURDAY_BRIEF_NOW_EPOCH:-}"            # for the gate only: the watchdog's clock (epoch s); empty = now
full_brief() {
  [ -f "$1" ] || return 1
  [ "$(wc -l < "$1")" -ge "$FULL_MIN_LINES" ] || return 1
  local h
  for h in "## 1. TRADING" "## 2. OUR EDGE" "## 3. BOT PERFORMANCE" "## 4. RECOMMENDATIONS"; do
    awk -v h="$h" 'index($0, h) == 1 { f = 1 } END { exit !f }' "$1" || return 1
  done
  return 0
}
set_aside() {   # a short brief at OUT -> PARTIAL; prints its line count
  local n; n=$(wc -l < "$OUT"); mv -f "$OUT" "$PARTIAL"; echo "$n"
}
# the CLI's usage-limit line in a log text on stdin -> the reset as UTC HH:MM ("unknown" when unreadable), else nothing
usage_reset() {
  local m hm ap tz
  m="$(grep -i "hit your .*limit" | grep -oE "resets [0-9]{1,2}(:[0-9]{2})? ?(am|pm) \([A-Za-z_/+-]+\)" | tail -1)"
  [ -n "$m" ] || return 0
  hm="$(printf '%s' "$m" | sed -E 's/^resets ([0-9]{1,2})(:[0-9]{2})? ?(am|pm).*/\1\2/')"
  ap="$(printf '%s' "$m" | sed -E 's/^resets [0-9:]+ ?(am|pm).*/\1/')"
  tz="$(printf '%s' "$m" | sed -E 's/.*\(([^)]*)\)$/\1/')"
  case "$hm" in *:*) ;; *) hm="$hm:00" ;; esac
  date -u -d "TZ=\"$tz\" $hm $ap" +%H:%M 2>/dev/null || echo unknown     # a bare clock time is today in $tz
}

# ── 🔴 --continue IS FORBIDDEN HERE, AND THIS IS MEASURED ──────────────────
# `claude -p --continue` does NOT fork a new conversation. It APPENDS TO THE
# LIVE SESSION'S TRANSCRIPT. Measured 2026-09-20 against the operator's own
# running session: line count 5137 -> 5161, the file's md5 changed, ZERO new
# session files were created, and the probe's reply was written as an
# assistant entry carrying that session's OWN id.
# ⚠️ THE OPERATOR REATTACHES TO A LONG-LIVED SESSION — he never uses
# --continue. So a timer using it would have had cron writing into the
# transcript of an attached, running agent at 03:17 on a Saturday: two
# writers on one file, and the corruption would surface as a confused agent
# rather than as an error.
# So this wrapper starts an ISOLATED session with its own id. It is the
# fallback for the case where his session is GONE; waking the session he is
# actually attached to is the in-session scheduler's job, not cron's.
SESSION_ID="$(cat /proc/sys/kernel/random/uuid 2>/dev/null || python3 -c 'import uuid;print(uuid.uuid4())')"
ISOLATE="--session-id $SESSION_ID"

{
  echo "=============================================================="
  echo " SATURDAY BRIEF — $(date '+%Y-%m-%d %H:%M:%S %Z')"
  echo "=============================================================="
} >> "$LOG"

# 🔑 --smoke PROVES THE PLUMBING WITHOUT BUYING THE WHOLE BRIEF. It runs the
# REAL binary, the REAL --allowedTools list, the REAL cwd and the REAL output
# path, but with a two-line prompt. What it verifies is exactly what a cron
# run can get wrong and a --dry run cannot see: that `claude` is on cron's
# stripped PATH, that the tool list is accepted, that a tool actually
# EXECUTES, and that the file lands where the wrapper says it will.
# ⚠️ IT IS NOT A REHEARSAL OF THE BRIEF and does not pretend to be — it proves
# the pipe, not the content.
# ── --watchdog: TURN SILENCE INTO A VISIBLE FAILURE ────────────────────────
# Runs AFTER both the in-session job and the fallback have had their turn. If
# no brief exists by then, nothing else in this arrangement is going to notice
# — so it records a DEGRADED line the operator can see and makes ONE retry.
if [ "${1:-}" = "--watchdog" ]; then
  if full_brief "$OUT"; then
    echo "$(date -u +%FT%TZ) WATCHDOG ok $OUT" >> "$LEDGER"
    echo "  watchdog: brief present for $STAMP."
    exit 0
  fi
  if [ -f "$OUT" ]; then    # v2.5: a short brief is not a brief
    _n=$(set_aside)
    echo "$(date -u +%FT%TZ) WATCHDOG DEGRADED short brief lines=$_n set aside as $PARTIAL — retrying once" >> "$LEDGER"
  else
    echo "$(date -u +%FT%TZ) WATCHDOG DEGRADED no brief for $STAMP — retrying once" >> "$LEDGER"
  fi
  echo "  🔴 watchdog: NO FULL BRIEF for $STAMP. Retrying once."
  # v2.5: a usage limit named in today's ledger with its reset still ahead -> wait until 2 min past it (cap 6 h)
  _now_s="${WD_NOW:-$(date +%s)}"; _today="$(date -u -d "@$_now_s" +%F)"
  _rs="$(grep "^${_today}T.* FAILED usage_limit resets=[0-9]" "$LEDGER" 2>/dev/null | tail -1 \
         | sed -n 's/.* resets=\([0-9][0-9]:[0-9][0-9]\).*/\1/p')"
  if [ -n "$_rs" ]; then
    _w=$(( $(date -u -d "$_today $_rs" +%s) + 120 - _now_s ))
    if [ "$_w" -gt 0 ]; then
      [ "$_w" -gt "$USAGE_WAIT_MAX_S" ] && _w=$USAGE_WAIT_MAX_S
      echo "$(date -u +%FT%TZ) WATCHDOG WAIT usage_limit resets=$_rs wait=${_w}s" >> "$LEDGER"
      "$SLEEP_BIN" "$_w"
    fi
  fi
  bash "$0" >> "$LOG" 2>&1
  if full_brief "$OUT"; then
    echo "$(date -u +%FT%TZ) WATCHDOG recovered $OUT" >> "$LEDGER"; exit 0
  fi
  echo "$(date -u +%FT%TZ) WATCHDOG FAILED no full brief after retry" >> "$LEDGER"
  # A marker the operator trips over, since nothing here may page him (§17).
  printf 'SATURDAY BRIEF DID NOT RUN on %s — see %s\n' "$STAMP" "$LEDGER" \
    > "$FAILED_FLAG"
  exit 1
fi

# ── --print-cmd: THE INVOCATION ITSELF, FOR THE GATE TO ASSERT ON ─────────
# 🔴 THIS EXISTS BECAUSE A MUTATION SURVIVED. Restoring `-c` in place of the
# isolated --session-id was NOT caught: the only checks available were source
# greps, and §21 is explicit that source text proves nothing about runtime —
# a comment mentioning --session-id would satisfy one. Neutering the binary
# hides the difference too, since /bin/false touches no transcript either way.
# So the wrapper PRINTS the flags it will actually pass. That is behaviour,
# it is free, and it cannot be satisfied by prose.
# ⚠️ WHAT IT GUARDS IS NOT COSMETIC: `claude -p --continue` APPENDS TO THE
# LIVE SESSION'S TRANSCRIPT — measured, 5137->5161 lines with zero new session
# files and entries under the attached session's own id. At 03:17 on a
# Saturday that is cron writing into an agent the operator is attached to.
if [ "${1:-}" = "--print-cmd" ]; then
  printf '%s\n' "$ISOLATE"
  printf 'timeout=%s\n' "$BUDGET_S"
  exit 0
fi

# ── --canary: FIND THE BREAK MIDWEEK, NOT ON SATURDAY ──────────────────────
# The whole chain can rot quietly — claude moved, prompt deleted, tool list
# rejected. Discovering that at 08:00 Saturday is discovering it too late, so
# this runs a --smoke midweek and records the verdict in the ledger.
if [ "${1:-}" = "--canary" ]; then
  # v2.4: the smoke's own auth=... line names the login it used; the ledger line carries it (never the value)
  _smk="$(bash "$0" --smoke 2>&1)"; _smrc=$?
  printf '%s\n' "$_smk" >> "$LOG"
  _auth="$(printf '%s\n' "$_smk" | grep -o 'auth=[a-z_]*' | tail -1)"; _auth="${_auth:-auth=unknown}"
  if [ "$_smrc" = 0 ]; then
    echo "$(date -u +%FT%TZ) CANARY pass $_auth" >> "$LEDGER"; echo "  canary: pass ($_auth)"; exit 0
  fi
  echo "$(date -u +%FT%TZ) CANARY FAIL the brief chain is broken $_auth" >> "$LEDGER"
  printf 'SATURDAY BRIEF CANARY FAILED %s — the chain is broken; see %s\n' \
    "$(date -u +%FT%TZ)" "$LEDGER" > "$FAILED_FLAG"
  echo "  🔴 canary: FAIL ($_auth)"; exit 1
fi

if [ "${1:-}" = "--smoke" ]; then
  SMOKE_OUT="${SATURDAY_BRIEF_SMOKE_OUT:-/home/ubuntu/saturday_brief_smoke.md}"
  rm -f "$SMOKE_OUT"
  echo "  smoke: invoking the real claude with tools [$TOOLS]"
  cd "$ANCHOR" || { echo "  cannot cd $ANCHOR"; exit 1; }
  claude_auth_prepare "$CLAUDE_BIN" "$LOG"
  echo "  smoke: auth=$CLAUDE_AUTH_SOURCE"
  claude_auth_run "$CLAUDE_BIN" -p $ISOLATE "Run exactly one shell command: git -C $OTV5 rev-parse --short HEAD
Then write a file to exactly this path: $SMOKE_OUT
containing one line: SMOKE OK <that sha> <today's date>
Do nothing else. Do not commit, push, or deploy."     --allowedTools "$TOOLS" >> "$LOG" 2>&1
  rc=$?; claude_auth_forget
  if [ -f "$SMOKE_OUT" ]; then
    echo "  ✅ SMOKE PASS — $(cat "$SMOKE_OUT")"
    echo "     claude reachable on a stripped PATH, tool list accepted,"
    echo "     a Bash tool executed, and the file landed at the wrapper's path (auth=$CLAUDE_AUTH_SOURCE)."
    exit 0
  fi
  echo "  🔴 SMOKE FAIL (claude rc=$rc, auth=$CLAUDE_AUTH_SOURCE) — no file at $SMOKE_OUT; see $LOG"
  exit 1
fi

if [ "${1:-}" = "--dry" ]; then
  echo "  --dry: would run claude -p with tools [$TOOLS]"
  echo "  prompt: $PROMPT_FILE"
  echo "  output: $OUT"
  echo "  work:   $WORK"
  echo "  prior:  ${PRIOR:-(none)}"
  echo "  prior_work: $PRIOR_WORK"
  echo "  trees:  $TREES"
  echo "  budget: ${BUDGET_S}s (deadline $DEADLINE_ET ET)"
  echo "  scoreboard: $SB_PY -> $SB_MD (spliced under the brief's title after the session)"
  echo "  auth:   the OAuth token from SSM at run time, else the stored login (not fetched by --dry)"
  [ -f "$PROMPT_FILE" ] && echo "  prompt file present ($(wc -l < "$PROMPT_FILE") lines)" \
                        || echo "  ⚠️ PROMPT FILE MISSING"
  exit 0
fi

# ── 🔑 THE FALLBACK DEFERS TO THE OPERATOR'S STANDING SESSION ──────────────
# The operator keeps 1-REPORTER up 24/7 and his intent is that the timer wakes
# THAT agent — the one already carrying the repo's context — rather than
# spawning a blank one that re-reads every document from scratch. So the
# in-session scheduler is PRIMARY and this wrapper is the FALLBACK for the
# case he cannot cover: the session being down or restarted.
# ⚠️ TWO TIMERS FOR ONE JOB IS A DOUBLE-BRIEF WAITING TO HAPPEN, so this runs
# 90 MINUTES LATER and refuses if the work is already done or in flight.
# 🔴 v1.8: A MISSING PROMPT REFUSES BEFORE EITHER STAND-DOWN. On 11-07 the sweep's S5 ran while the
# real brief held the in-flight marker, the wrapper stood down (rc 0) and never reached this check;
# a missing prompt is a broken chain whatever the marker says.
if [ ! -f "$PROMPT_FILE" ]; then
  echo "  ⚠️ REFUSED: no prompt file at $PROMPT_FILE" | tee -a "$LOG"
  echo "$(date -u +%FT%TZ) REFUSED no_prompt $PROMPT_FILE" >> "$LEDGER"
  exit 1
fi
if full_brief "$OUT"; then
  echo "  brief already written for $STAMP — the standing session got there first; exiting."
  echo "$(date -u +%FT%TZ) STOOD_DOWN brief_exists $OUT" >> "$LEDGER"
  exit 0
elif [ -f "$OUT" ]; then    # v2.5: a short brief is set aside and the run goes on
  _n=$(set_aside)
  echo "  ⚠️ a SHORT brief ($_n lines) was at $OUT — set aside as $PARTIAL; running."
  echo "$(date -u +%FT%TZ) SET_ASIDE short brief lines=$_n $PARTIAL" >> "$LEDGER"
fi
if [ -f "$MARKER" ]; then
  # ⚠️ AN IN-FLIGHT MARKER THAT NEVER CLEARS WOULD SILENCE THIS FALLBACK
  # FOREVER. A session that crashed mid-brief leaves one behind, and the
  # fallback would then stand down every week while nothing was produced —
  # the exact silent failure this whole arrangement exists to prevent. So the
  # marker EXPIRES: older than 3 hours and it is treated as abandoned.
  _age=$(( $(date +%s) - $(stat -c %Y "$MARKER" 2>/dev/null || echo 0) ))
  if [ "$_age" -lt 18000 ]; then
    echo "  standing session IN FLIGHT (${_age}s) on $STAMP — not starting a second one."
    echo "$(date -u +%FT%TZ) STOOD_DOWN inflight age=${_age}s" >> "$LEDGER"
    exit 0
  fi
  echo "  ⚠️ stale in-flight marker (${_age}s old) — treating as ABANDONED and proceeding."
  echo "$(date -u +%FT%TZ) STALE_MARKER age=${_age}s proceeding" >> "$LEDGER"
  rm -f "$MARKER"
fi

cd "$ANCHOR" || { echo "  ⚠️ cannot cd $ANCHOR" | tee -a "$LOG"; exit 1; }

# ⚠️ THE OUTPUT PATH IS PASSED IN, NOT GUESSED BY THE SESSION. A brief that
# writes to a name nobody predicted is a brief nobody finds.
mkdir -p "$WEEKLY" "$WORK" || { echo "  ⚠️ cannot create $WORK" | tee -a "$LOG"; exit 1; }
touch "$MARKER"
trap 'rm -f "$MARKER"' EXIT
_deadline_hm="$(TZ=America/New_York date -d "@$(( $(date +%s) + BUDGET_S ))" +%H:%M)"
export STUDY_DISPATCH_DEADLINE_ET="$_deadline_hm"   # SAT.8: the box studies end before the session does
# SAT.9: Friday night's dispatch writes into this brief's WORK; say whether it ran, so the session knows to collect
if [ -f "$WORK/study_dispatch/state.json" ]; then _fri="state.json present (collect it)"
else _fri="NO state.json: Friday's run did not happen (2B FALLBACK 1)"; fi
# v2.3 (SD.3): the week's weeknight runs, Monday to Thursday night, each in its own folder of this WORK
_nightly="$(ls -d "$WORK"/study_dispatch_nightly_20??-??-?? 2>/dev/null | tr '\n' ' ')"
[ -n "$_nightly" ] || _nightly="none this week"
# v2.6 (SCORE.3): the scoreboard before the session; the session reads it, the wrapper inserts it after
if sb_wanted; then run_scoreboard; _sbline="$SB_MD (inserted verbatim at the top of the brief after you finish)"
else _sbline="not run (gate)"; fi
claude_auth_prepare "$CLAUDE_BIN" "$LOG"
_log0=$(stat -c %s "$LOG" 2>/dev/null || echo 0)   # v2.5: this run's part of the log starts here
claude_auth_run timeout "$BUDGET_S" "$CLAUDE_BIN" -p $ISOLATE "$(cat "$PROMPT_FILE")

RUN PARAMETERS (from the wrapper; use them exactly):
  BRIEF   write the finished brief to exactly this path: $OUT
  WORK    your working files (sweep.json, botlog.json, disk.json, tool outputs): $WORK
  PRIOR   last week's brief: ${PRIOR:-NONE - say so; nothing can be called new}
  PRIOR_WORK  last week's working files (the --prior for botlog_scan and checker_sweep): $PRIOR_WORK
  TREES   the trees this brief reports on (3A, 3B and the header): $TREES
  STUDIES Friday night's study dispatch (2B): $WORK/study_dispatch — $_fri
  NIGHTLY the week's weeknight study runs (2B, collect each with study_dispatch.py status --out): $_nightly
  SCOREBOARD  the live scoreboard (read it; never copy it into the brief): $_sbline
  DEADLINE    you are stopped at $_deadline_hm ET; have the file written well before it" \
  --allowedTools "$TOOLS" >> "$LOG" 2>&1
rc=$?
claude_auth_forget

rm -f "$MARKER"
# SAT.8: the safety net. Only boxes claimed by study_dispatch; a no-op when the session cleaned up itself.
_SD="$(dirname "$(readlink -f "$0")")/study_dispatch.py"
if [ -z "${SATURDAY_BRIEF_CLAUDE:-}" ] && [ -f "$_SD" ]; then
  timeout 900 /home/ubuntu/day_trader_pro/venv/bin/python "$_SD" cleanup >> "$LOG" 2>&1 \
    || echo "  ⚠️ study_dispatch cleanup rc=$? — see $LOG" | tee -a "$LOG"
fi
if full_brief "$OUT"; then
  if sb_wanted && [ -s "$SB_MD" ]; then    # v2.6: the scoreboard, verbatim, under the title
    splice_scoreboard "$OUT" "$SB_MD" \
      && echo "$(date -u +%FT%TZ) SCOREBOARD inserted lines=$(wc -l < "$SB_MD") $OUT" >> "$LEDGER" \
      || echo "$(date -u +%FT%TZ) SCOREBOARD splice_failed $OUT" >> "$LEDGER"
  fi
  echo "  ✅ brief written: $OUT ($(wc -l < "$OUT") lines)" | tee -a "$LOG"
  echo "$(date -u +%FT%TZ) PRODUCED fallback lines=$(wc -l < "$OUT") $OUT" >> "$LEDGER"
  exit 0
fi
if [ -f "$OUT" ]; then      # v2.5: written but not whole - the watchdog retries
  _n=$(set_aside)
  echo "  🔴 the brief is INCOMPLETE ($_n lines, or a v3 part header missing) — set aside as $PARTIAL" | tee -a "$LOG"
  echo "$(date -u +%FT%TZ) PRODUCED_INCOMPLETE lines=$_n $PARTIAL" >> "$LEDGER"
  exit 1
fi
[ "$rc" = "124" ] && echo "  🔴 the session hit the $DEADLINE_ET ET deadline (timeout rc=124)" | tee -a "$LOG"
echo "  🔴 NO BRIEF WRITTEN (claude rc=$rc) — see $LOG" | tee -a "$LOG"
_rs="$(tail -c +$(( _log0 + 1 )) "$LOG" 2>/dev/null | usage_reset)"
if [ -n "$_rs" ]; then      # v2.5: the usage limit - the watchdog waits for the reset, then retries
  echo "$(date -u +%FT%TZ) FAILED usage_limit resets=$_rs rc=$rc" >> "$LEDGER"
else
  echo "$(date -u +%FT%TZ) FAILED fallback rc=$rc" >> "$LEDGER"
fi
exit 1
