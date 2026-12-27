# day_trader_pro/menu_functions.sh — v1.84
# v1.84 (2026-12-26) - dtp r624 / MENU.2. mi_bake_only_sync_no_restart_rth_safe is mi_bake_only_sync_no_restart and its
#   comment reads "refused 09:15-close": since dtp r621 (DEPLOY.1) wake_and_bake --bake-only is refused from the 09:15
#   wake to the close on a trading day unless --live-fault, so "RTH-safe" was false. The command is unchanged.
# v1.83 (2026-11-27) - dtp r593 / FLEETCUT.1. The conductor's VERIFY ONE BOX defaults to QQQ, not NVDA: NVDA was retired
#   2026-11-27 (its instance terminated), so the default named a box that no longer exists. Input examples name QQQ.
# v1.82 (2026-11-15) - dtp r564 / OTV5 r125 (HYG.28). mi_orb_budget_fleet's label and comment name OT_BREAKOUT_BUDGET_USD,
#   the ramp top's new key. No code changes.
# v1.81 (2026-11-09) - dtp r544 / RETIRE.5. Stop forensics defaults to RunawayContinuation, a live plan with a premium
#   stop: the GEX pin butterfly it defaulted to is removed (OTV5 r103) and had no stop since r73. --strat is still asked.
# v1.80 (2026-11-08) - dtp r536 / CHK.12. Three confirms (the fresh-thread, resume-thread and pick-thread tmux
#   kills) compared their answer against lowercase `y` only, the r283 defect test_confirm_and_cap C3 exists to
#   catch; they now call `_yes`, so Y and yes confirm too. Nothing else changes.
# v1.79 (2026-11-08) - dtp r529 / MENU.1. `mi_orb_budget_fleet` is the menu's "Ramp TOP (OT_ORB_BUDGET_USD) & spot":
#   the ORB trade is retired (OTV5 r76) and OT_ORB_BUDGET_USD is the live Breakout ramp top. The function and
#   tests/orb_budget_fleet.py keep their names (only historical comments cite them; renaming buys nothing).
# v1.78 (2026-11-08) - dtp r528 / RSUITE.1. THE R SUITE RUNS OTV5'S TOOLS. `_r_tool` resolved
#   ${DTP_OTV4_DIR:-~/options-trader-v4}/tests/<tool>, so all four R SUITE items (EXCURSIONS, Stop/TP sweep, R LEDGER,
#   Exit replay) ran the FROZEN otv4 copies: the menu never got r75's streaming exit_replay (the otv4 copy is the one
#   the 11-07 brief measured killed for memory on control) or stop_sweep's None-bound fix. It now resolves
#   ${DTP_OTV5_DIR:-~/OTV5}/tests/<tool> - the live tree on control - and OTV5 r79 ports excursions.py (it had no OTV5
#   copy). DTP_OTV4_DIR is no longer read here. A missing tool still says "path fault, not an empty day".
#   Gate tests/check_r_tool_paths.py.
# v1.77 (2026-10-25) - DEV.3. SERVICE STATUS READS THE UNITS AN OTV5 BOX RUNS: `optionsbot`, `candle-feed` and
#   `s3-push.timer` (OTV5 deploy/: setup_ec2.sh installs optionsbot + candle-feed, install_s3_push_timer.sh the push
#   timer). `shadow-observer` is not an OTV5 unit, so every box read `shadow=inactive` - a fault that does not exist.
#   s3-push.timer reads inactive until data capture is turned on (CD.1: S3 writing ships off), and that is the truth.
# v1.76 (2026-10-25) - dtp r507 / OPS.72. REPOINT the fleet (43) ASKS FOR A PIN. With a pin it is the managed repoint
#   (fleet.py repoint --sha: open trades refused, deps, import check, nothing started) and, when the pinned tree supports
#   it, the FULL INSTALL on every box (asked, default yes; n = --no-install). ENTER at the pin keeps the old unpinned
#   git-only repoint and its restart question. The operator: "If 43 can't do it, we should fix it. This is the use-case
#   for it."
# v1.75 (2026-10-25) - dtp r506 / OPS.71. REINSTALL one box and FLASH a new instance (menu_registry v1.23): each asks
#   its inputs (the URL is typed, never defaulted, as REPOINT's is) and hands them to fleet.py, which shows the plan
#   and asks for its own typed confirmation. ENTER at any required prompt aborts with nothing done.
# v1.74 (2026-10-04) - dtp r469 / OPS.66. EVERY CLAUDE LAUNCH IS NAMED ✨1-REPORTER.
#   Operator: "I want to make your OT_RC_NAME sticky. It should be ✨1-REPORTER."
#   HAND OFF, RESUME and RESUME [other] (six launch lines) started claude with
#   no name, so Remote Control titled the session from its first prompt
#   ("Handoff file Fwvgnz") and the peer could not find it by name. Each line
#   now passes `--remote-control '$RC_NAME'`, the form OTV4TEST's boxes launch
#   with (their claude_boot.py, OT_RC_NAME). RC_NAME defaults to ✨1-REPORTER,
#   OT_RC_NAME overrides it, and tools/claude_boot.py carries the SAME default
#   for the boot service. Pinned by tests/check_rc_name.py.
# v1.73 (2026-09-20) - dtp r401 / OPS.27. HAND OFF now runs
#   `tools/scratch_purge.py --wait 20` as the FIRST step of the new pane's
#   command, before `claude`. Claude Code writes every Bash result under
#   /tmp/claude-<uid>/, /tmp is tmpfs with `usrquota`, and 1.5GB of stale
#   scratch exhausted the user's block quota on 2026-09-20 — every Bash call
#   returned exit 1 with NO output, including `true`, and two threads were
#   lost to it while `df` reported 384MB free.
#   🔑 IT RUNS IN THE PANE, NOT BEFORE THE LAUNCH, AND THAT IS MEASURED: this
#   function starts the new session BEFORE it kills the old ones, so a purge
#   run ahead of the launch still sees the outgoing agent as live and skips
#   its directory — which on 2026-09-20 was 1.3GB of a 1.9GB quota. `--wait`
#   settles for the kill instead.
#   ⚠️ `;` AND NEVER `&&` (§19): a purge failure must not stop the agent from
#   starting. scratch_purge exits 0 on every path by construction.
#   ⚠️ RESUME AND RESUME [other] ARE DELIBERATELY UNTOUCHED — the operator's
#   spec: a resume exists to preserve continuity, so it is the worst moment to
#   remove working artifacts. Only the deliberate clean break purges.
# v1.72 (2026-09-13) - dtp r381 / OPS.17. NEW ITEM `REATTACH -> the running
#   Claude session`: exit the menu and put the terminal back on the tmux session
#   whose pane is running claude. Operator: *"not quite the same as resume
#   conversation"* — and it is not: RESUME starts a second process on a
#   transcript and kills every session, REATTACH starts nothing, kills nothing,
#   and lands on the live process as it is.
#   🔴 THE OBVIOUS FINDER DOES NOT WORK, MEASURED BEFORE WRITING IT. tmux's
#   `pane_current_command` for this conversation's pane on 2026-09-13 read
#   `bash`, because every session item launches `bash -c "env ... claude ..."`
#   and claude is that shell's CHILD. So `_claude_tmux_sessions` walks each
#   `claude` process up its parent chain to a pane pid instead, and
#   check_resume_item RA3 drives it against a private tmux server.
#   ⚠️ NOTHING FOUND IS SAID OUT LOUD and the menu stays up (§0.5); a session
#   that ends between the list and the attach is re-checked and named.
# v1.71 (2026-09-12) - dtp r375 / OPS.15. TWO FIXES TO ITEM 37, BOTH FOUND BY
#   THE NEW REGISTRY-DRIVEN CHECK RATHER THAN BY LOOKING.
#   🔴 (1) ITS LAUNCH NEVER LEARNED ITS OWN LESSON. r368 dropped the operator
#   at a bare prompt with no error because `exec bash -l` caught a dead launch
#   silently; r369 fixed the CAUSE (the prompt is a path now) and never added
#   the REPORT. So any other startup failure still produced the same
#   unexplained bare shell. The r368-note states the rule outright — a fallback
#   that catches a failure without reporting it converts a crash into a
#   mystery — and items 38 and 39 were written with it while 37, the item the
#   incident happened to, was not. It now names the failure, says the handoff
#   survives at its path, and points at `claude --resume`, the recovery the
#   r368-note records as having existed and gone unmentioned.
#   🔴 (2) IT HELD A FOURTH COPY OF THE PATH. r374 hoisted the LAUNCH onto
#   CLAUDE_SESSION_DIR and left `mkdir`/`mktemp` hardcoding the otv4 path for
#   the handoffs directory. The document must be written inside the directory
#   the thread starts in: split them and the handoff lands in one place while
#   the session opens in another, and the new thread reads a path that is not
#   where it is looking. C.30 — when a rule changes, sweep its readers.
# v1.70 (2026-09-12) - dtp r375 / OPS.15. NEW ITEM `RESUME [other] -> pick a
#   Claude thread`, the third and last SESSION item. 38 takes the MOST RECENT
#   conversation in the directory and can never reach back past a newer one;
#   this opens `claude --resume`'s PICKER so any thread in that directory can
#   be chosen. Recorded as a limit in OPS.14 the same day and asked for
#   immediately after.
#   🔑 SAME `CLAUDE_SESSION_DIR` AS 37 AND 38, and now the pairing check reads
#   the SESSION section of the registry instead of naming functions, so a
#   fourth item is covered the moment it is registered rather than the day
#   somebody remembers to extend the test.
#   ⚠️ IT IS INTERACTIVE, which none of its siblings are: the thread is chosen
#   from a list INSIDE the new session, so cancelling the picker leaves a shell
#   and this menu is already gone. The item says so before asking.
#   ⚠️ AND ITS FALLBACK SAYS "EXITED WITHOUT RESUMING", NOT "FAILED" —
#   cancelling is a legitimate choice and is indistinguishable from an error by
#   exit code, so the wording must explain the bare prompt without accusing.
# v1.69 (2026-09-12) - dtp r374 / OPS.14. THE TWO SESSION ITEMS READ ONE
#   DIRECTORY. Operator: "the new session and the resume session need to point
#   to the same place, because if I start a conversation with 37 that's the one
#   I want to resume with 38." They already DID resolve to the same path - and
#   only by coincidence of three separate literals agreeing: item 37 hardcoded
#   `/home/ubuntu/options-trader-v4` twice inline, item 38 held its own
#   `local DIR=`, and NOTHING compared them.
#   🔴 WHY THAT IS A DEFECT AND NOT A TIDINESS COMPLAINT. `claude --continue`
#   resumes the most recent conversation FOR A DIRECTORY. Change 37's path and
#   38 keeps resuming the old one - or finds nothing and silently opens a FRESH
#   thread, which reads exactly like a successful resume until the model turns
#   out to know nothing. The pairing IS the feature, and it was held together
#   by three copies of one fact: C.11, where a fact in three places rots in the
#   one nobody sweeps.
#   FIX: `CLAUDE_SESSION_DIR`, defined once here and read by both items, so
#   they cannot disagree. Pinned by check_resume_item R10, which compares the
#   `-c` argument of BOTH functions rather than asserting either one's value.
# v1.68 (2026-09-12) - dtp r371 / OPS.13. NEW ITEM `RESUME -> continue the last
#   Claude thread`, beside the handoff item and ending the menu the same way.
#   Operator: an exit-the-menu item that runs `claude --continue` in a tmux
#   "in case we want to resume a session rather than start up a new one" - the
#   recovery the r368-note records as having existed and gone unmentioned when
#   the handoff item dropped him into a bare shell.
#   🔑 IT INHERITS ALL THREE OF r368's TRAPS - `env -u ANTHROPIC_API_KEY` so the
#   thread bills the subscription, the ABSOLUTE claude path so a venv's PATH
#   cannot hide it, and create-detached -> switch -> kill so the client moves
#   before anything is killed - and adds two of its own. THE CWD IS
#   LOAD-BEARING: `--continue` resumes the most recent conversation FOR A
#   DIRECTORY, so launched elsewhere it silently opens a FRESH thread with no
#   context, which reads as a successful resume. AND THE FALLBACK REPORTS
#   BEFORE IT CATCHES: `exec bash -l` is exactly what turned r368's dead launch
#   into an unexplained bare prompt, and a resume legitimately fails when there
#   is no prior conversation, so that case prints why instead of going quiet.
#   ⚠️ Nothing is interpolated into the command string - no prompt, no
#   document, no $(...) - so OPS.9's defect cannot recur here by construction.
# v1.67 (2026-09-12) - dtp r369 / OPS.9. THE HANDOFF PROMPT IS A PATH, NOT THE
#   DOCUMENT. r368 embedded the whole handoff into the command string tmux
#   hands to `sh` via "$(cat "$HO")" - expanded by the OUTER shell, so a
#   multi-line document full of quotes, backticks, $ and parentheses was pasted
#   into a command line and the inner shell died on the first unbalanced quote.
#   `exec bash -l` caught the fall, so the operator landed in a BARE BASH
#   PROMPT in a session named claude-170: handoff lost, previous session
#   already killed, no error anywhere saying why. A PATH HAS NO
#   METACHARACTERS - the document goes to handoffs/ (r358's convention, where
#   it also survives to be re-read) and the new thread is told to read it.
#   The file is removed on CANCEL only; deleting it on success would hand the
#   fresh session a dangling reference.
# v1.66 (2026-09-12) - r368. HAND OFF TO A FRESH CLAUDE THREAD, from the menu.
#   Operator: a menu option that "exits (kills) the menu & drops us into the
#   shell & starts a new tmux with Claude (fresh thread) and provides a
#   pre-scoped handoff text". `mi_handoff_fresh_claude` does exactly that, and
#   the handoff is a POINTER document (tools/gen_handoff.py), never a narrative.
#   THREE THINGS THAT WOULD OTHERWISE BITE, each measured rather than guessed:
#   (1) `env -u ANTHROPIC_API_KEY` is MANDATORY - ~/.bashrc sources dtp's .env
#       for selector.py, so the key is in every interactive shell, and a thread
#       launched with it bills the API instead of the Max subscription. Silent.
#   (2) the ABSOLUTE path to claude, never bare: under a venv, `deactivate`
#       restores a PATH predating ~/.local/bin, which is why claude vanished
#       once already.
#   (3) ORDER IS create-detached -> switch -> kill. Killing the old session
#       before switching kills the client you are sitting in.
#   ⚠️ The generator REFUSES if it cannot read the fleet rather than emitting
#   "unknown" (OPS.6). A handoff stating a fleet fact it did not verify is
#   worse than one that stops.
# v1.65 (2026-09-10) - dtp r348 / CND.3. LIVE CLOSE RUNS IN tmux. A close is
#   fifteen boxes of drain+verify, then the purge, then takedown - minutes,
#   run from Termius on a phone, and a dropped session used to kill it
#   MID-FLIGHT with some boxes stopped, some still up and the reports unrun.
#   The operator's standing rule already required tmux for any multi-minute
#   operation; this is the longest one in the menu and never had it.
#   ⚠️ No tmux means run in-session and SAY SO, never silently.
# v1.64 (2026-09-09) - dtp r327 / RPT.19. `mi_r_excursions` - MFE/MAE in
#   position dollars, the values the R ledger's capture and giveback are
#   derived FROM. Goes through the shared `_r_tool`, so it inherits the two
#   date prompts and the epoch default with no new plumbing.
#   ⚠️ UNMEASURED ROWS ARE NAMED, NEVER FOLDED IN - a row with no excursion
#   columns is not a trade that never worked, and the prompt says so before
#   the operator reads a never-favourable count.
# v1.63 (2026-09-09) - dtp r325 / S3.24. `mi_fleet_reconcile` - the fan-out for
#   `warehouse/s3_push.py --reconcile`, which has existed per box since WH.6
#   with no way to call it across the fleet.
#   🔴 IT DRY-RUNS FIRST, ALWAYS, and then demands the word RECONCILE typed
#   out - the mi_s3_sweep idiom, for the same reason: this rewrites what every
#   box believes about the bucket, and it resets EVERY prefix, so a genuine gap
#   elsewhere is silently agreed with and its alarm never fires again. Ordinary
#   drift needs nothing from it - r180's heal fixes that nightly.
#   ⚠️ WRAPPED IN tmux, the operator's standing rule for any multi-minute
#   operation: fifteen boxes at a full prefix walk each, run from Termius on a
#   phone. A missing tmux runs in-session and SAYS SO rather than failing.
# v1.62 (2026-09-07) - dtp r315 / S3.22. THE PROMPTS NO LONGER NAME THE EPOCH
#   DATE. Three menu strings hardcoded 2026-08-25 and would have gone stale the
#   moment the epoch moved to 09-01 - a prompt that names a constant is a second
#   place the constant lives (C.30). They now say "the engine epoch"; the tools
#   themselves print the actual date, which is the only copy that can be right.
# v1.61 (2026-09-07) - dtp r313 / RPT.16. `_r_tool` asks START then END, the
#   way `P&L from WAREHOUSE` does, and ENTER means DAY ONE ONWARD, not today.
#   The single `A..B` field diverged from every other dated report and the
#   operator typed a SPACE-separated pair into it: that reached `--date`
#   verbatim and the SOURCE banner called the empty result real.
#   SHARED BY THREE ITEMS - stop_sweep, r_ledger, exit_replay. Neither of the
#   other two declared `--all-history`, so otv4 r297 adds it to both; without
#   that, this prompt would have broken two working items.
# v1.60 (2026-09-06) — dtp r310 / DEV.10. The blind-alert drill function goes
#   with its menu item: the script it shelled does not exist in otv4, and the
#   alert it rehearsed has already fired for real.
# v1.59 (2026-09-06) — dtp r308 / DEV.9. 🔴 THE DISK DRILL IS A SENTINEL FILE.
#   Two earlier versions ran it over SSH and BOTH reported success while
#   delivering nothing — a plain `venv/bin/python` has no credentials, because
#   `setup_ec2.sh` writes `Environment=TELEGRAM_TOKEN=` into the systemd UNIT.
#   v1.58's fix sourced `.env`, a mechanism `optionsbot` does not use, and the
#   box answered `CONFIGURED=False`.
#   🔑 A REHEARSAL THAT TAKES A DIFFERENT PATH FROM THE LIVE ALERT IS NOT A
#   REHEARSAL. Touching `data/DRILL_DISK` makes the RUNNING feed send it, in its
#   own environment, by the real code — the FEED_MAINTENANCE idiom, which
#   main.py describes as "no restart, and it survives a bake".
#   ⚠️ NOT INSTANT (up to OT_DISK_CHECK_S), and the item says so instead of
#   claiming a delivery it cannot see.
# v1.58 (2026-09-06) — dtp r307 / DEV.8. 🔴 THE DISK-ALERT TEST SENT NOTHING AND
#   SAID IT SUCCEEDED. Telegram credentials reach the bot through systemd's
#   `EnvironmentFile=.../options-trader/.env`; `config` reads them from
#   `os.environ` and loads no dotenv, so a bare `venv/bin/python -c` over SSH
#   has NO token — and `TelegramSender.send()` returns False SILENTLY. The test
#   printed the message, exited 0, reported "1/1 succeeded", and delivered
#   nothing.
#   🔑 THE LIVE GUARD WAS NEVER AFFECTED: it runs inside `candle-feed`, a
#   systemd unit with the same EnvironmentFile, so the token is present. Only
#   the harness lacked the environment — which is worse than it sounds, because
#   a drill that cannot fail proves nothing.
#   ⚠️ The item now sources `.env` (sourcing is not printing, so §18a holds) and
#   PRINTS `CONFIGURED=` and `DELIVERED=` so a false return is visible.
# v1.57 (2026-09-06) — dtp r306 / DEV.6+DEV.7. TWO NEW ITEMS, BOTH BELOW LAND (still 42).
#   · `Largest files on / (WAL ranks in place)` — `Disk usage` above reports
#     `du -xsh /*`, TOP-LEVEL DIRECTORIES, so a 400MB file inside /home is one
#     number for /home and never appears as itself. WAL files rank naturally and
#     are marked; a grown WAL means CHECKPOINTS ARE NOT LANDING, since one
#     cannot complete while a connection holds a read.
#   · `Disk alert — how it fires, and send a TEST` — ONE item that PROMPTS, not
#     two items. The live guard is not on this menu at all: it runs inside the
#     candle feed's loop on each box (otv4 r285) and pages on the CROSSING.
#     Operator: *"it should be a statement, not the answer to a question that
#     we're constantly asking."*
#   ⚠️ `|| true` / `; true` on both fleet lines: a non-zero exit DISCARDS a
#   fleet command's stdout, so a FULL DISK would have reported as a dead box.
# v1.56 (2026-09-06) — dtp r306 / DEV.6. NEW: `Largest files (WAL ranks in
#   place)`, directly after `Disk usage`. That item reports `du -xsh /*` — TOP
#   LEVEL DIRECTORIES — so a 400 MB file inside /home is folded into one number
#   and never appears as itself. This names the five largest FILES.
#   🔑 WAL files rank naturally and are marked: a `-wal` is just a file.
#   ⚠️ A grown WAL means CHECKPOINTS ARE NOT LANDING — SQLite folds the WAL back
#   into the db only at a checkpoint, and a checkpoint cannot complete while a
#   connection holds a read. That is why the nightly reclaim stops services
#   first, and why 13 of 15 WALs went to zero once it did.
#   ⚠️ `|| true`: a non-zero exit DISCARDS a fleet command's stdout, so a full
#   disk would have reported as a dead box.
# v1.55 (2026-09-06) — dtp r304 / DEV.4 — THE MENU REORGANISED: 86 ITEMS -> 71.
#   A full pass with the operator, item by item. TEN CUT: the four mock/offline
#   items (spool-up, EOD aggregate, reset mock state, repoint mock preview, test
#   selection) which prove the code runs and say nothing about the fleet; the
#   dry-run EOD aggregate, which dry-ran a report DISABLED in the live chain;
#   the two box->control PULLS, on the operator's *"it would be a strange thing
#   to pull candles onto control after we spent so much time severing those
#   connections"* — the S3-native rebuild already exists; RETIRE, which ran the
#   BYTE-IDENTICAL command to EMERGENCY STOP; and the LAND dry run.
#   THREE MERGES, each a flag matrix rendered as menu lines: four repoint items
#   (FULL / +wake / no-restart / scoped) -> one that prompts; two S3 compares
#   (one date / every date) -> one where ENTER means every; and the warehouse
#   trade breakdown, which passed `--bundles-dir` explicitly — r187 had ALREADY
#   MADE THE WAREHOUSE THE DEFAULT, so it was the same report with a redundant
#   argument, not a second source.
#   🔑 MAINTENANCE IS NOW IN PREREQUISITE ORDER, not by force: Wake -> Bake ->
#   Leave-on -> Hotfix -> FULL -> EMERGENCY STOP. Operator: *"they have to be
#   awake to synch, hence wake is before them."* Reading top to bottom now tells
#   you what each item ASSUMES.
#   ⚠️ NINE MENU-NUMBER CITATIONS FIXED, AND EVERY ONE WAS ALREADY WRONG —
#   labels and comments citing "option 33", "option 38", "option 14", "run 40 &
#   41". Numbers are assigned by `menu_render` from a loop and are guaranteed to
#   move; items now cite each other BY LABEL. REPORT PARITY's label no longer
#   names two numbers that had rotted twice over.
#   ⚠️ UTILITIES WAS A DUMPING GROUND — eleven items across four subjects. It is
#   now CREDENTIALS (read first, write last), ALERT PATHS, SESSION TOGGLES and
#   DIAGNOSTICS, with disk usage moved to S3 WAREHOUSE where the disk ceiling
#   work lives.
#   🔴 THE LAND ITEM MOVES: 54 -> 41. Everything cut sat above it.
# — v1.54 (2026-09-06) — dtp r303. SERVICE STATUS REPORTS ALL THREE UNITS.
#   Every box runs `optionsbot`, `candle-feed` and `shadow-observer`; this item
#   reported the first two, so a wedged shadow observer was invisible here and
#   the first sign would have been the 09:40 guard paging.
#   ⚠️ Each `is-active` is `|| true`d: it exits non-zero for an inactive unit,
#   and a non-zero fleet command has its STDOUT DISCARDED, so a dead SERVICE
#   would have reported as a dead BOX.
#   ⚠️ LABEL-ONLY CHANGE IN THE REGISTRY — no item added or removed, so NOTHING
#   RENUMBERS and the LAND item stays where it is.
# — v1.53 (2026-09-05) — dtp r288 / TZ.1. 🔴 THREE PROMPTS FELL BACK TO SHELL
#   `date +%F`, WHICH IS UTC ON THIS BOX. r287 put every Python default behind
#   `ettime`, and these three hand the script a date BEFORE it can apply one —
#   so pressing ENTER at "ENTER=today" after 20:00 ET (19:00 in winter) asked
#   for tomorrow and got an empty report, exactly the symptom r287 was meant to
#   end. Three sibling prompts in this same file already used
#   `TZ=America/New_York date +%F`; these did not.
#   ⚠️ THE MISS WAS THE SWEEP'S SCOPE, NOT THE FIX: r287's guard walked `*.py`
#   and I called it the repo. The gap was hiding in the language the checker
#   did not read, which is why r288 extends the sweep to `.sh` rather than
#   just editing three lines.
# — v1.52 (2026-09-05) — dtp r283. 🔴 SIX CONFIRMS ACCEPTED LOWERCASE `y` AND
#   NOTHING ELSE. The operator answered the LIVE backfill prompt with `Y` on
#   2026-09-05 and the run silently did not happen — no error, no message, just
#   the next prompt. A confirm that discards a plausible yes is worse than one
#   that refuses, because "declined" and "ran and did nothing" look identical.
#   All six route through `_yes` (devtools.sh) and the DESTRUCTIVE ones now say
#   what they declined; a flag toggle stays quiet, which is why the helper is a
#   pure predicate rather than one that prints.
# — v1.51 (2026-09-05) — dtp r278. NEW `mi_land_tarball`: the deploy the
#   operator has been doing by hand every session, as one item. It CALLS
#   tools/deploy.sh rather than inlining it — r206's rule, and the menu is
#   the copy people trust, so a second implementation here would drift from
#   the one that was proven.
#   ⚠️ THIS REVERSES LAND.1, and the reversal is the operator's own: that
#   ruling said land.sh gets no menu item because "installer scripts should
#   call it, not me manually running it." No installer ever called it — every
#   land since r235 has been a pasted command — so the premise was false in
#   practice and he asked for the item directly on 2026-09-05. Recorded
#   rather than quietly overridden: a rule outliving its reason is a rule the
#   next reader loosens for a worse reason (C.31).
# — v1.50 (2026-09-04) — dtp r274. STOP FORENSICS. Every butterfly loss over
#   08-31..09-04 is a PREMIUM STOP - stop_24/25/26%, n=13, -2,393.50, matching
#   the 13 losers to the dollar - at a 16-26 minute hold, while its winners run
#   to hard_close at 289 minutes for +2,751. The screen prints MFE per trade so
#   "the stop cut a winner" and "the stop limited a loser" stop being the same
#   number.
# — v1.49 (2026-09-04) — dtp r270. PLAN GATES: every rung, PASS and FAIL,
#   from S3. `gate_disposition` records ONLY the rung that refused, so the fit
#   report's "where the refusals land" is a ranking AMONG refusals and not a
#   failure RATE — on 2026-09-03 `geometry` was 41% of the sweep's refusals AND
#   passed 761/761 on QQQ. `plan_check` carries both arms and r126b already
#   pushes it, so the item runs with the FLEET DOWN.
#   ⚠️ A MENU ITEM AND NOT A PASTED COMMAND, per the operator: Termius
#   truncates a long paste at ~230 chars, and this one needs four prompts.
# — v1.48 (2026-09-01) — r242. The three study/reference items added at r238
# and r241 are removed; the tools stay in tools/ and are run from the CLI.
# The menu is the operating loop, not a tool drawer. See menu_registry v1.7.
# — v1.47 (2026-09-01) — r241. New item: Butterfly PIN STUDY.
# — v1.46 (2026-09-01) — r238. Two S3 items: WAREHOUSE MAP (regenerates
# docs/WAREHOUSE_MAP.md from the bucket via warehouse_cost.scan_current — the
# walker that already exists) and BUTTERFLY REACH, a one-day probe that proves
# the fetch-to-local-cache path and leaves only its report behind.
# — v1.45 (2026-09-01) — r236. THE LIVE P&L ITEM NO LONGER ASKS ABOUT
# TELEGRAM. Operator: "get rid of the telegram prompt. I'm already in the
# terminal & that's where I want to see it." A prompt whose answer is always
# the same is a keystroke tax, not a choice. `standings.py --send` survives
# on the CLI for any non-interactive caller; the menu never passes it.
# — v1.44 (2026-09-01) — r206. NEW `mi_orb_budget_fleet`: spot and the ORB
# budget on every running box, with (DEFAULT) called out for any box nobody
# configured. Calls tests/orb_budget_fleet.py rather than inlining a second
# copy of the box program. ALSO: the two warehouse inventory items merge into
# one that prompts for the version pass — same script, one flag apart, and the
# split's justification ended at warehouse_cost v1.2.
# — v1.43 (2026-08-31) — r202. NEW `mi_trades_taken`: one line per trade,
# 43 chars for a phone. Every other report in this suite aggregates and none
# listed a trade, so "what did the fleet actually do today" had no answer
# short of reading the bundle JSON by hand. Exit reason is deliberately
# absent — BY EXIT REASON in the breakdown covers it, and symbol and
# contracts earn the space instead (operator ruling).
# ── v1.42 (2026-08-29) — R LEDGER ITEM; EXCURSION HANDLERS RETIRED ──────
# r189 / dtp r230. NEW `mi_r_ledger`, one `_r_tool` call — the R baseline could
# only be seen inside the nightly conductor's Telegram headline until now.
# The two excursion handlers are DELETED here as well as unlisted in the
# registry: an orphaned handler is a function nobody calls and everybody keeps,
# and `menu_extract --check` reports functions with no item so the drift would
# have shown up as noise on every run.
# day_trader_pro/menu_functions.sh — v1.41
# ── v1.41 (2026-08-29) — ITEM 56 IS WAREHOUSE-SOURCED AND EPOCH-FLOORED ──
# (r187 / dtp r228, backlog S3.5). The old prompt offered "Since date (ENTER =
# all)", and "all" pooled July's v3 records with v4's in one table. trade_report
# v1.9 floors at the engine epoch by default and prints what it
# excluded; the prompt now offers DAY ONE, a custom date, or ALL HISTORY as an
# explicit choice, and says which is which. Source is reports/warehouse.
# day_trader_pro/menu_functions.sh — v1.40
# ⚠️ THE TITLE LINE IS NEW, AND IT IS NOT COSMETIC. This file carried its
# version ONLY in the changelog banner below, so the standing two-places rule
# (title line AND newest dated entry, agreeing) had nothing to check against
# here — and tools/check_land_discipline.py, which anchors on the filename to
# avoid matching a quoted example, could not see this file at all. One line
# brings it under the gate.
# ── v1.40 (2026-08-29) — ITEM 57 READS THE WAREHOUSE (r184 / dtp r226) ───
# FIT READINESS asked for a "Derived store path" defaulting to
# ~/options-trader/data/derived_store.db — a BOX path that does not exist on
# control (WORKING_AGREEMENT 3), so the item printed "No derived store at ..."
# every time it was run here. The prompt is GONE: fit_readiness v1.1 defaults
# to S3, which is the only source that works on this machine. --db survives on
# the command line for running the report ON A BOX.
# ── v1.39 (2026-08-28) — NEW SENSORS ITEM "DECISIONS NOW" (r170) ────────────
# The per-tick plan record had readers only for AGGREGATES (PLAN BOARD counts
# verdicts; the ledger counts outcomes); nothing answered "what is every bot
# about to do RIGHT NOW". mi_sensor_decisions_now runs the box's own
# `query.py --decisions` across the chosen scope — one formatter, on the box,
# shared with anyone standing in a shell there. Registry gains the item under
# SENSORS after PLAN BOARD; numbers assign at render as ever.
# ── v1.38 (2026-08-27) — DEBUG LOGGING ASKS WHICH SYMBOLS (one/some/all) ────
# The OHLC backfill handler only ever asked for a BATCH SIZE, so a two-symbol
# gap woke five boxes. Operator: *"It wants to do them in groups of 5. We're not
# doing that. I just want those 2 only."* `eod_backfill.py --only` has existed
# all along (line 495); the menu never passed it. ENTER still means ALL; a list
# means exactly those, and the batch now DEFAULTS TO THE COUNT NAMED rather
# than padding to five. Accepts "CVX,UNH", "CVX, UNH" or "cvx unh".
#
# ── v1.37 (2026-08-22) — THE OBSOLETE VALIDATION SECTION IS DELETED ──────────
# Six handlers went with it: the Layer-1 confluence replay (today / pick-a-date
# / view report / view diary / backfill gaps) and the A2 co-occurrence tool.
# All six shelled into ~/options-trader-v3, a checkout that is not present, so
# every one printed "missing ... is ~/options-trader-v3 checked out?" — a menu
# section whose every entry was a dead end.
#
# ⚠️ DELETED, NOT REPOINTED. The confluence premise is what otv4 retired; there
# is nothing in v4 for these to validate. Operator, 2026-08-22: "Delete the
# entire validation section — I'm tired of seeing that term." If any of
# this analysis is wanted again it is REBUILT on v4's own data under a
# different name, so it cannot be mistaken for the artifact.
#
# The numbering is safe: devtools.sh assigns numbers at render from list
# position, so removing a section cannot desynchronise anything.
#!/usr/bin/env bash
# day_trader_pro/menu_functions.sh — GENERATED from devtools.sh — v1.2
# v1.2  2026-08-23  R SUITE section: two on-demand decision tools. Both run ON
#   CONTROL against the otv4 checkout's tests/ (S3 source; the tools print
#   their own SOURCE line, so an empty day and a broken read cannot look
#   alike). Neither touches a box, neither is scheduled — the operator's
#   ruling: decision tools run when a question is being asked, and the
#   scheduled pair (r_ledger nightly, edge_scan Fridays) belongs to
#   eod_analysis, not to a timer.
# One function per menu item, body copied verbatim from the case block.
# Sourced by devtools.sh; named by menu_registry.sh. No numbers here.
#
# v1.1  2026-08-18  The six REPOINT items now ABORT when ask_url() returns
#       non-zero (empty answer). Without this the aborted prompt would pass an
#       empty string straight to `fleet.py repoint ""`, which prints a usage
#       error — recoverable, but it reads like a bug rather than like the
#       cancellation the operator asked for. Pairs with devtools v1.36.
# v1.0  2026-08-16  Extracted from devtools.sh v1.32 (the menu is data).

# Full spool-up (mock)

# EOD aggregate (mock)

# Reset mock state

# Dry-run spool-up (real reads)
# 🔑 THE ONE DIRECTORY BOTH SESSION ITEMS LAUNCH IN (r374 / OPS.14).
# Item 37 starts a thread here; item 38 resumes the most recent thread here.
# `claude --continue` is scoped to a DIRECTORY, so if these two ever disagree
# the resume silently opens a fresh thread instead of continuing the one the
# handoff started — a wrong answer that looks like a right one.
# ⚠️ Overridable, and never unset: `set -u` in devtools.sh would make a bare
# reference fatal at call time, and a launch with an empty `-c` would land the
# thread in whatever directory the menu happened to be in.
CLAUDE_SESSION_DIR="${CLAUDE_SESSION_DIR:-$HOME/options-trader-v4}"

# r469 / OPS.66 — THE ONE NAME EVERY LAUNCH ON THIS BOX CARRIES. Operator:
# "It should be ✨1-REPORTER." tools/claude_boot.py RC_NAME holds the same
# default for the boot service; check_rc_name R4 fails if the two drift.
RC_NAME="${OT_RC_NAME:-✨1-REPORTER}"

mi_dry_run_spool_up_real_reads() {
    echo; $PY orchestrator.py --dry-run --no-gate; pause
}

# Dry-run EOD aggregate (real reads)

# Instance map
mi_instance_map() {
    echo; $PY instance_registry.py show; pause
}

# Reconcile map
mi_reconcile_map() {
    echo; $PY instance_registry.py reconcile; pause
}

# Swap / pin instance ID
mi_swap_pin_instance_id() {
    echo; $PY instance_registry.py swap; pause
}

# Control status
mi_control_status() {
    echo; $PY control_state.py status; pause
}

# ENABLE control
mi_enable_control() {
    echo; $PY control_state.py enable; pause
}

# DISABLE control
mi_disable_control() {
    echo; $PY control_state.py disable; pause
}

# Fleet list
mi_fleet_list() {
    echo; $PY fleet.py list; pause
}

# Fleet ping
mi_fleet_ping() {
    echo; $PY fleet.py ping; pause
}

# Run command (all running)
mi_run_command_all_running() {
    echo; read -rp "Command to run on all running boxes: " fc; $PY fleet.py run "$fc"; pause
}

# status.py + query.py      (one/all/some)
mi_status_py_query_py_one_all_some() {
    echo; SC=$(ask_scope); $PY fleet.py run "cd $INSTALL_DIR; python status.py; echo; python query.py" $SC; pause
}

# Pull trades.db            (one/all/some)

# Pull OHLC for a day       (one/all/some)

# Ramp TOP (OT_BREAKOUT_BUDGET_USD) & spot
mi_orb_budget_fleet() {
    # r206, relabelled r529 and r564 — EACH BOX'S RAMP TOP (OT_BREAKOUT_BUDGET_USD, was OT_ORB_BUDGET_USD; the Breakout
    # ramp's ceiling; configure.sh item 7) BESIDE ITS SPOT. The ORB trade is retired.
    # 🔑 THIS CALLS THE SCRIPT, IT DOES NOT REIMPLEMENT IT. tests/
    # orb_budget_fleet.py is the one implementation, staged and proven against
    # the live fleet before this item existed. A menu item that inlined its own
    # copy of the box program would drift from it, and the menu is the copy
    # people trust.
    # ⚠️ THE FIGURES COME FROM THE SYSTEMD UNIT, not from a bare import.
    # v1.0 of that script imported `config` over ssh and got its DEFAULTS —
    # INSTRUMENT read QQQ on all fifteen boxes and the budget read 200 instead
    # of 1050. The spots were right, which made the table look plausible while
    # every env-derived column was fiction. The script now reads the
    # `Environment=` lines the way configure.sh and rotate_env_remote.sh do.
    # ⚠️ `(DEFAULT - not set)` is the point of the report: an unconfigured box
    # sizes off one trade's risk and will trade a 1-lot on an index name.
    echo; SC=$(ask_scope)
    $PY tests/orb_budget_fleet.py $SC
    pause
}

# Service status (bot + candle-feed)
mi_service_status_bot_candle_feed() {
    # 🔴 r303 — SHADOW ADDED. Every box runs THREE units and this reported two.
    # `shadow-observer` writes the fitting corpus and is what the 09:40 guard
    # (`tools/shadow_watch.py`, dtp r299) watches — so if it wedged, nothing on
    # this menu would show it and the first sign would be a page.
    # ⚠️ EACH `is-active` IS `|| true`d. It exits non-zero for an inactive unit,
    # and a fleet command that exits non-zero has its STDOUT DISCARDED — so one
    # dead service would have reported as a dead BOX, which is the wrong fault
    # entirely. 📊 Verified: `is-active` PRINTS `inactive` and exits 3, so the
    # word survives; only the exit code needed fixing.
    # 🔴 DEV.3 (v1.77) — OTV5 BOXES HAVE NO `shadow-observer`; the third unit is
    # `s3-push.timer` (the warehouse push), which ships off until capture is on.
    echo; SC=$(ask_scope); $PY fleet.py run 'echo "optionsbot=$(systemctl is-active optionsbot || true) candle-feed=$(systemctl is-active candle-feed || true) s3-push=$(systemctl is-active s3-push.timer || true)"' $SC; pause
}

# Journal tail (last N)
mi_journal_tail_last_n() {
    echo; SC=$(ask_scope); read -rp "How many journal lines [20]: " N; N="${N:-20}"; $PY fleet.py run "journalctl -u optionsbot -n ${N} --no-pager" $SC; pause
}

# Feed health (store freshness)
mi_feed_health_store_freshness() {
    echo; SC=$(ask_scope); $PY fleet.py run "echo \"candle-feed=\$(systemctl is-active candle-feed) store_write_age_s=\$(( \$(date +%s) - \$(stat -c %Y ${FEED_DB}-wal 2>/dev/null || stat -c %Y ${FEED_DB} 2>/dev/null || echo 0) ))\"" $SC; pause
}

# Bot log tail (last 20)
mi_bot_log_tail_last_20() {
    echo; SC=$(ask_scope); $PY fleet.py run "tail -20 ${INSTALL_DIR}/bot.log" $SC; pause
}

# Dry-run
# Retire (stop the fleet)   (one/all/some)

# FULL (wake->bake->restart->STOP)
mi_full_wake_bake_restart_stop() {
    echo; $PY wake_and_bake.py; pause
}

# Wake (one/all/some)
mi_wake_one_all_some() {
    echo; SC=$(ask_scope); $PY wake_and_bake.py --wake-only $SC; pause
}

# Bake only (sync, no restart - refused 09:15-close unless --live-fault; dtp r621 DEPLOY.1)
mi_bake_only_sync_no_restart() {
    echo; $PY wake_and_bake.py --bake-only; pause
}

# Hand off to a FRESH Claude thread (kills this menu and every other tmux)
# 🔴 r369 — THE PROMPT IS A PATH, NOT THE DOCUMENT. The first cut embedded the
# whole handoff into the command string tmux hands to `sh`:
#     "env -u ANTHROPIC_API_KEY $CLAUDE \"$(cat "$HO")\"; exec bash -l"
# `$(cat ...)` expands in the OUTER shell, so a multi-line document full of
# quotes, backticks, `$` and parentheses was pasted into a command line and the
# inner shell died on the first unbalanced quote. `exec bash -l` then caught
# the fall, so the operator landed in a BARE BASH PROMPT in a session named
# `claude-170` — the handoff lost, the old session already killed, and no error
# anywhere saying why.
# 🔑 A PATH HAS NO METACHARACTERS. The document is written to `handoffs/`, the
# new thread is told to read it, and nothing has to survive shell quoting.
mi_handoff_fresh_claude() {
    local HO NEW OLD CLAUDE=/home/ubuntu/.local/bin/claude
    # 🔑 r369 — THE HANDOFF LIVES IN `handoffs/`, NOT /tmp. It is the operator's
    # inbox by convention (r358), it survives the session that wrote it, and a
    # handoff nobody can re-read after the fact is not a handoff.
    # 🔴 r375 — DERIVED, NOT A FOURTH COPY OF THE PATH (OPS.14/OPS.15). This
    # hardcoded the otv4 path twice more, beside the launch that r374 had
    # already hoisted. The handoff MUST be written inside the directory the
    # thread is started in: split them and the document lands in one place
    # while the session opens in another, and the new thread is told to read a
    # file that is not where it is looking.
    mkdir -p "$CLAUDE_SESSION_DIR/handoffs" 2>/dev/null
    HO="$(mktemp "$CLAUDE_SESSION_DIR/handoffs/handoff.XXXXXX")"
    echo
    if [ ! -x "$CLAUDE" ]; then
        echo "  claude not found at $CLAUDE — nothing started."; pause; return 1
    fi
    echo "  generating the handoff…"
    if ! python3 /home/ubuntu/day_trader_pro/tools/gen_handoff.py > "$HO"; then
        echo "  gen_handoff REFUSED (see the reason above). Nothing started."
        rm -f "$HO"; pause; return 1
    fi
    echo "  ── handoff ──────────────────────────────────────────"
    sed -n '1,14p' "$HO" | sed 's/^/  /'
    echo "  … $(wc -l < "$HO") lines total"
    echo "  ─────────────────────────────────────────────────────"
    read -r -p "  Start a fresh Claude thread and KILL every other tmux session? [y/N] " a
    # ⚠️ THE FILE IS ONLY REMOVED ON CANCEL. The new thread reads it by PATH,
    # so deleting it on success would hand the fresh session a dangling
    # reference — which is how the first cut failed in a different way.
    _yes "$a" || { echo "  cancelled."; rm -f "$HO"; pause; return 0; }

    NEW="claude-$(date +%H%M%S)"
    if [ -z "${TMUX:-}" ]; then
        # Not inside tmux: kill any strays first, then attach directly.
        tmux kill-server 2>/dev/null
        exec tmux new-session -s "$NEW" -c "$CLAUDE_SESSION_DIR" \
            "python3 /home/ubuntu/day_trader_pro/tools/scratch_purge.py --wait 20; env -u ANTHROPIC_API_KEY $CLAUDE --remote-control '$RC_NAME' 'Read $HO and follow it.' || echo '  CLAUDE DID NOT START — the handoff is still at the path above; recover with: claude --resume'; exec bash -l"
    fi
    OLD="$(tmux display-message -p '#S')"
    tmux new-session -d -s "$NEW" -c "$CLAUDE_SESSION_DIR" \
        "python3 /home/ubuntu/day_trader_pro/tools/scratch_purge.py --wait 20; env -u ANTHROPIC_API_KEY $CLAUDE --remote-control '$RC_NAME' 'Read $HO and follow it.' || echo '  CLAUDE DID NOT START — the handoff is still at the path above; recover with: claude --resume'; exec bash -l"
    tmux switch-client -t "$NEW" || {
        echo "  switch-client failed — the new session '$NEW' EXISTS and is detached."
        echo "  Attach with: tmux attach -t $NEW"; pause; return 1; }
    # Every other session, not just the one the menu was in. Last, and it takes
    # this script with it — which is the point.
    tmux list-sessions -F '#S' 2>/dev/null | grep -vx "$NEW" | while read -r s; do
        tmux kill-session -t "$s" 2>/dev/null
    done
}

# The tmux session(s) whose panes are running claude, one name per line.
# ⚠️ NOT `pane_current_command` — that reads `bash` for every session item,
# because the launch is `bash -c "env ... $CLAUDE ..."` and claude is a CHILD
# of the pane's shell. So: every claude process owned by this user, walked up
# its parents until one is a pane pid. Session names may contain spaces, hence
# the `|` separator. Prints nothing (rc 0) when there is no server or no match.
_claude_tmux_sessions() {
    local cp p s panes me
    me="$(id -un)"
    panes="$(tmux list-panes -a -F '#{pane_pid}|#S' 2>/dev/null)" || return 0
    [ -n "$panes" ] || return 0
    for cp in $(pgrep -u "$me" -x claude 2>/dev/null); do
        p="$cp"
        while [ -n "$p" ] && [ "$p" -gt 1 ] 2>/dev/null; do
            s="$(printf '%s\n' "$panes" | awk -F'|' -v p="$p" '$1==p {sub(/^[^|]*\|/, ""); print; exit}')"
            if [ -n "$s" ]; then echo "$s"; break; fi
            p="$(ps -o ppid= -p "$p" 2>/dev/null | tr -d ' ')"
        done
    done | sort -u
    return 0
}

# REATTACH -> the running Claude session (exits menu, kills nothing)
# 🔑 ATTACHING IS NOT RESUMING. `claude --continue` (RESUME) starts a SECOND
# process on the most recent transcript; this starts no process at all and puts
# the terminal back on the one already running — the conversation as it is,
# mid-turn if it is mid-turn. It kills nothing, so it is safe to press while a
# thread is working.
mi_reattach_claude_tmux() {
    local S here pick n=0
    local -a found=()
    echo
    if ! command -v tmux >/dev/null 2>&1; then
        echo "  tmux is not installed — there is no session to reattach to."; pause; return 1
    fi
    mapfile -t found < <(_claude_tmux_sessions)
    here=""
    [ -n "${TMUX:-}" ] && here="$(tmux display-message -p '#S' 2>/dev/null)"
    if [ "${#found[@]}" -eq 0 ]; then
        # ⚠️ SAID, NOT SILENT (§0.5): an empty list must not look like a hang or
        # a menu that ignored the keypress.
        echo "  No tmux session is running claude right now — nothing to reattach to."
        echo "  To bring a conversation back, use RESUME (it starts a new process on the transcript)."
        pause; return 0
    fi
    echo "  REATTACH: tmux session(s) running claude —"
    for S in "${found[@]}"; do
        n=$((n+1))
        if [ "$S" = "$here" ]; then echo "    $n) $S   (this menu is inside it)"; else echo "    $n) $S"; fi
    done
    echo "  Nothing is started and nothing is killed. The menu exits."
    if [ "$n" -eq 1 ]; then
        read -r -p "  Reattach to '${found[0]}' and exit the menu? [y/N] " pick
        _yes "$pick" || { echo "  cancelled."; pause; return 0; }
        S="${found[0]}"
    else
        read -r -p "  Which one [1-$n, Enter cancels]: " pick
        case "$pick" in ''|*[!0-9]*) echo "  cancelled."; pause; return 0 ;; esac
        if [ "$pick" -lt 1 ] || [ "$pick" -gt "$n" ]; then
            echo "  no such session: $pick — nothing attached."; pause; return 1
        fi
        S="${found[$((pick-1))]}"
    fi
    # Re-checked at the last moment: the thread may have ended while the
    # operator was reading the list, and `exec` would then drop them to a shell
    # with only tmux's one-line error to explain it.
    if ! tmux has-session -t "=$S" 2>/dev/null; then
        echo "  '$S' has ended since the list was read — nothing attached."; pause; return 1
    fi
    if [ -z "${TMUX:-}" ]; then
        exec tmux attach-session -t "=$S"
    fi
    if [ "$S" = "$here" ]; then
        echo "  This menu is already inside '$S' — exiting the menu leaves you there."
        exit 0
    fi
    tmux switch-client -t "=$S" || {
        echo "  switch-client failed — '$S' still exists; attach with: tmux attach -t '$S'"
        pause; return 1; }
    exit 0
}

# RESUME -> the last Claude thread
mi_resume_claude_tmux() {
    local NEW OLD CLAUDE=/home/ubuntu/.local/bin/claude
    echo
    if [ ! -x "$CLAUDE" ]; then
        echo "  claude not found at $CLAUDE — nothing started."; pause; return 1
    fi
    # 🔑 THE CWD IS LOAD-BEARING, NOT COSMETIC. `--continue` resumes the most
    # recent conversation FOR A DIRECTORY. Launched anywhere else it finds no
    # prior conversation and opens a FRESH thread with no context and no
    # handoff — which looks like a successful resume and is not. Same directory
    # the handoff item uses, for the same reason.
    echo "  RESUME: claude --continue in $CLAUDE_SESSION_DIR"
    echo "  ── tmux sessions right now ───────────────────────────"
    tmux list-sessions -F '    #S  (#{session_windows} window(s), attached=#{session_attached})' \
        2>/dev/null | sed 's/^/  /' || echo "      (none)"
    echo "  ─────────────────────────────────────────────────────"
    # ⚠️ RESUMING IS NOT ATTACHING, AND THE TWO ARE EASY TO CONFUSE HERE.
    # `--continue` starts a NEW process against the most recent transcript. If
    # a session listed above is still RUNNING claude, the thing wanted is
    # `tmux attach -t <name>`, not a second process on the same conversation.
    echo "  ⚠️  --continue starts a NEW process on the most recent transcript."
    echo "      If a session above is still RUNNING claude, attach to it"
    echo "      instead: tmux attach -t <name>"
    read -r -p "  Resume the last Claude thread and KILL every other tmux session? [y/N] " a
    _yes "$a" || { echo "  cancelled."; pause; return 0; }

    # 🔑 NOTHING IS INTERPOLATED INTO THE COMMAND STRING — no prompt, no
    # document, no $(...). OPS.9's failure cannot recur here by construction.
    # ⚠️ AND THE FALLBACK REPORTS BEFORE IT CATCHES, which is r369's own lesson
    # written into its sibling: `exec bash -l` is what turned a dead launch
    # into a bare prompt nobody could explain. A resume legitimately fails when
    # there is no prior conversation for $CLAUDE_SESSION_DIR, so that case must SAY SO rather
    # than drop silently to a shell.
    NEW="claude-$(date +%H%M%S)"
    if [ -z "${TMUX:-}" ]; then
        tmux kill-server 2>/dev/null
        exec tmux new-session -s "$NEW" -c "$CLAUDE_SESSION_DIR" \
            "env -u ANTHROPIC_API_KEY $CLAUDE --remote-control '$RC_NAME' --continue || echo '  RESUME FAILED — no prior conversation for $CLAUDE_SESSION_DIR, or claude exited non-zero. Nothing was resumed.'; exec bash -l"
    fi
    OLD="$(tmux display-message -p '#S')"
    tmux new-session -d -s "$NEW" -c "$CLAUDE_SESSION_DIR" \
        "env -u ANTHROPIC_API_KEY $CLAUDE --remote-control '$RC_NAME' --continue || echo '  RESUME FAILED — no prior conversation for $CLAUDE_SESSION_DIR, or claude exited non-zero. Nothing was resumed.'; exec bash -l"
    tmux switch-client -t "$NEW" || {
        echo "  switch-client failed — the new session '$NEW' EXISTS and is detached."
        echo "  Attach with: tmux attach -t $NEW"; pause; return 1; }
    # Switch FIRST, kill LAST — killing the old session first takes out the
    # client this script is running in.
    tmux list-sessions -F '#S' 2>/dev/null | grep -vx "$NEW" | while read -r s; do
        tmux kill-session -t "$s" 2>/dev/null
    done
}

# RESUME [other] -> pick a Claude thread
mi_resume_pick_claude_tmux() {
    local NEW OLD CLAUDE=/home/ubuntu/.local/bin/claude
    echo
    if [ ! -x "$CLAUDE" ]; then
        echo "  claude not found at $CLAUDE — nothing started."; pause; return 1
    fi
    # 🔑 SAME DIRECTORY AS ITEMS 37 AND 38, AND FOR THE SAME REASON (OPS.14).
    # The picker lists the conversations belonging to a DIRECTORY, so pointing
    # this one somewhere else would offer a different set of threads than the
    # one the handoff item creates into — the pairing is the feature.
    echo "  RESUME [other]: claude --resume in $CLAUDE_SESSION_DIR"
    echo "  ── tmux sessions right now ───────────────────────────"
    tmux list-sessions -F '    #S  (#{session_windows} window(s), attached=#{session_attached})' \
        2>/dev/null | sed 's/^/  /' || echo "      (none)"
    echo "  ─────────────────────────────────────────────────────"
    # ⚠️ THIS ONE IS INTERACTIVE. `--resume` with no id opens a PICKER, so the
    # thread is chosen inside the new tmux session, not here. It needs a TTY,
    # which is why it is launched into tmux like its siblings rather than run
    # from the menu process.
    echo "  ⚠️  You pick the thread from a list INSIDE the new session."
    echo "      Cancelling the picker leaves you at a shell, not back here —"
    echo "      this menu is gone by then."
    echo "      A session still RUNNING claude wants: tmux attach -t <name>"
    read -r -p "  Pick a Claude thread to resume and KILL every other tmux session? [y/N] " a
    _yes "$a" || { echo "  cancelled."; pause; return 0; }

    # ⚠️ THE MESSAGE SAYS "EXITED WITHOUT RESUMING", NOT "FAILED" — cancelling
    # the picker is a legitimate choice and is indistinguishable from an error
    # by exit code alone, so the wording must not accuse. What matters is that
    # the bare prompt is EXPLAINED rather than mysterious, which is the whole
    # of the r368-note's lesson: a fallback that catches without reporting
    # turns a crash into a mystery.
    NEW="claude-$(date +%H%M%S)"
    if [ -z "${TMUX:-}" ]; then
        tmux kill-server 2>/dev/null
        exec tmux new-session -s "$NEW" -c "$CLAUDE_SESSION_DIR" \
            "env -u ANTHROPIC_API_KEY $CLAUDE --remote-control '$RC_NAME' --resume || echo '  EXITED WITHOUT RESUMING — picker cancelled, or no conversation for $CLAUDE_SESSION_DIR.'; exec bash -l"
    fi
    OLD="$(tmux display-message -p '#S')"
    tmux new-session -d -s "$NEW" -c "$CLAUDE_SESSION_DIR" \
        "env -u ANTHROPIC_API_KEY $CLAUDE --remote-control '$RC_NAME' --resume || echo '  EXITED WITHOUT RESUMING — picker cancelled, or no conversation for $CLAUDE_SESSION_DIR.'; exec bash -l"
    tmux switch-client -t "$NEW" || {
        echo "  switch-client failed — the new session '$NEW' EXISTS and is detached."
        echo "  Attach with: tmux attach -t $NEW"; pause; return 1; }
    tmux list-sessions -F '#S' 2>/dev/null | grep -vx "$NEW" | while read -r s; do
        tmux kill-session -t "$s" 2>/dev/null
    done
}

# Leave on (skip shutdown)
mi_leave_on_skip_shutdown() {
    echo; $PY wake_and_bake.py --leave-running; pause
}

# EMERGENCY STOP (no EOD, no pycache, RTH-exempt, HALT-gated)
mi_emergency_stop_no_eod_no_pycache_rth_exempt() {
    # r202 — SCOPE ADDED. This ran unscoped, so the only way to kill ONE
    # misbehaving box mid-session was to stop all fifteen.
    #
    # ⚠️ 33 AND 38 CALL THE SAME MECHANISM (--shutdown-only) AND THAT IS FINE —
    # the difference is INTENT AND TIMING, not plumbing. 33 is the off-hours
    # tidy-up; 38 is mid-session and abandons live positions. The banner below
    # is the difference that matters, because the mechanism will not warn you.
    #
    # ⚠️ VERIFIED IN SOURCE, NOT ASSUMED: the RTH guard at wake_and_bake.py:424
    # applies to `mode == "full"` ONLY, so --shutdown-only genuinely IS
    # RTH-exempt and needs no --force mid-session. (The module docstring at
    # line 82 claims the guard blocks shutdown-only — that line is WRONG and
    # would have someone believe an emergency stop is unavailable during a
    # session.)
    echo
    echo "  🔴 EMERGENCY STOP — RUNS DURING RTH, NO --force NEEDED."
    echo "  Stops by INSTANCE ID, not SSH: a box that cannot answer still dies."
    echo "  ⚠️ NO EOD. NO P&L HARVEST. ANY OPEN POSITION IS ABANDONED AT THE"
    echo "     BROKER — it does not get flattened, it is simply no longer"
    echo "     watched. You own it manually from that moment."
    # r304 — CITED BY LABEL, NOT BY NUMBER. This read "option 33 (Retire)";
    # numbers are assigned by menu_render from a loop and had ALREADY rotted
    # twice, and Retire is CUT this revision (it ran the identical command).
    echo "  For an orderly off-hours stop, wake/sync items leave the fleet up;"
    echo "  this one takes it down from anywhere, including mid-session."
    SC=$(ask_scope)
    $PY wake_and_bake.py --shutdown-only $SC
    pause
}

# Check only
mi_check_only() {
    echo; U=$(ask_url) || { pause; return 0; }; $PY fleet.py repoint "$U" --check-only; pause
}

# FULL
mi_repoint() {
    # 🔴 r304 — MERGE of the four repoint items (FULL / Full+wake / No restart /
    # Scoped). All four were `fleet.py repoint "$U"` differing by ONE FLAG — a
    # flag matrix rendered as four menu lines, on a menu the operator scrolls on
    # a phone. The flags are now three prompts, each defaulting to the common
    # answer.
    # ⚠️ SURVEY IS STILL ITS OWN ITEM (`Check only`). `cmd_repoint`'s guard is
    # titled "survey before mutating", and folding a read-only preview into the
    # same prompt chain as a mutation would put them one keystroke apart.
    echo
    U=$(ask_url) || { pause; return 0; }
    local SY WK NR ARGS=""
    read -rp "  Symbols (ENTER = ALL, or comma-sep e.g. SPX,QQQ): " SY
    [ -n "$SY" ] && ARGS="$ARGS --only $SY"
    read -rp "  Wake stopped boxes first? [y/N]: " WK
    _yes "$WK" && ARGS="$ARGS --wake"
    # r507 — a PIN makes this the managed repoint and, where the pinned tree supports it, the full install
    local PIN IN
    read -rp "  Pin (commit SHA; ENTER = unpinned git-only repoint): " PIN
    PIN="$(echo "$PIN" | tr -d '[:space:]')"
    if [ -n "$PIN" ]; then
        ARGS="$ARGS --sha $PIN"
        read -rp "  Full install on every box after its repoint (services stay stopped)? [Y/n]: " IN
        case "$IN" in [nN]*) ARGS="$ARGS --no-install" ;; esac
        $PY fleet.py repoint "$U" $ARGS
        pause
        return 0
    fi
    read -rp "  Restart services after repointing? [Y/n]: " NR
    # ⚠️ DEFAULT YES. The old menu had a dedicated "No restart" item, so the
    # SAFE-LOOKING choice was the explicit one; here the default matches what a
    # repoint is FOR — boxes running the new repo's code.
    case "$NR" in [nN]*) ARGS="$ARGS --no-restart" ;; esac
    $PY fleet.py repoint "$U" $ARGS
    pause
}

# REINSTALL one box (r506)
mi_reinstall_one() {
    echo
    U=$(ask_url) || { pause; return 0; }
    local SY SHA
    read -rp "  Box (its symbol, e.g. QQQ; empty aborts): " SY
    SY="$(echo "$SY" | tr -d '[:space:]' | tr '[:lower:]' '[:upper:]')"
    [ -n "$SY" ] || { echo "  aborted - no box given."; pause; return 0; }
    read -rp "  Pin (commit SHA to install; empty aborts): " SHA
    SHA="$(echo "$SHA" | tr -d '[:space:]')"
    [ -n "$SHA" ] || { echo "  aborted - no pin given."; pause; return 0; }
    $PY fleet.py reinstall "$U" --sha "$SHA" --only "$SY" --wake
    pause
}

# FLASH a new instance (r506)
mi_flash_new() {
    echo
    U=$(ask_url) || { pause; return 0; }
    local NM SEED SYM SHA ARGS=""
    read -rp "  New instance (its Name tag; empty aborts): " NM
    NM="$(echo "$NM" | tr -d '[:space:]' | tr '[:lower:]' '[:upper:]')"
    [ -n "$NM" ] || { echo "  aborted - no instance given."; pause; return 0; }
    read -rp "  Seed box for the shared credentials (e.g. SOFI; empty aborts): " SEED
    SEED="$(echo "$SEED" | tr -d '[:space:]' | tr '[:lower:]' '[:upper:]')"
    [ -n "$SEED" ] || { echo "  aborted - no seed given."; pause; return 0; }
    read -rp "  Symbol to install (ENTER = ${NM}): " SYM
    SYM="$(echo "$SYM" | tr -d '[:space:]' | tr '[:lower:]' '[:upper:]')"
    [ -n "$SYM" ] && ARGS="$ARGS --symbol $SYM"
    read -rp "  Pin (commit SHA to install; empty aborts): " SHA
    SHA="$(echo "$SHA" | tr -d '[:space:]')"
    [ -n "$SHA" ] || { echo "  aborted - no pin given."; pause; return 0; }
    $PY fleet.py flash "$U" --sha "$SHA" --only "$NM" --seed "$SEED" --wake $ARGS
    pause
}

# Full + wake

# No restart

# Scoped

# Mock preview

# Snapshot dir -> repo-ready tarball
mi_snapshot_dir_repo_ready_tarball() {
    echo; snapshot_dir; pause
}

# Test selection (mock)

# Test Telegram (real)
mi_test_telegram_real() {
    echo; $PY notify.py --test; pause
}

# PUSH -> GitHub  (FORCE; this server is source of truth)
mi_push_github_force_this_server_is_source_of_t() {
    echo; repo_push_force; pause
}

# PULL <- GitHub  (FORCE; GitHub is source of truth)
mi_pull_github_force_github_is_source_of_truth() {
    echo; repo_pull_force; pause
}

# Re-run consolidation -> fleet_trades_<date>.json (+ .csv)
mi_re_run_consolidation_fleet_trades_date_json() {
    echo; read -rp "Day to consolidate (YYYY-MM-DD, ENTER=today): " D; D="${D:-$(TZ=America/New_York date +%F)}"; $PY consolidate_trades.py --date "$D"; pause
}

# Excursion report (MFE/MAE) -> reports/excursions_<date>.txt

# Trade breakdown (cross-day: strategy/grade/setup)
# ⚠️ LABEL AND HANDLER RENAMED r203 (2026-08-25). The old name promised a
# breakdown by a column that otv4 PHYSICALLY DROPPED in r65 — a query against
# it now RAISES rather than returning empty, so the promise was not merely
# stale, it was a crash waiting for the first person who selected it against a
# post-r65 trades.db.
# ⚠️ THE UNDERLYING trade_report.py STILL GROUPS BY THAT COLUMN — 8 live lines
# — and this rename does NOT fix that. It stops the MENU lying; the report
# itself is part of the day_trader_pro sweep still owed (125 live lines across
# 12 files, incl. fit_report.py and warehouse_reader.py).
mi_trades_taken() {
    # r202 — the trades themselves. Every other report in this suite
    # aggregates; this is the only one that lists a row per trade.
    # ⚠️ 43 characters wide, for Termius on a phone. Exit reason is
    # deliberately absent — the BY EXIT REASON report covers it.
    local SD
    read -rp "  Since [ENTER = day one / YYYY-MM-DD / all]: " SD
    case "$SD" in
        "")      $PY trade_report.py --rows-only --no-json ;;
        all|ALL) $PY trade_report.py --rows-only --no-json --all-history ;;
        *)       $PY trade_report.py --rows-only --no-json --since "$SD" ;;
    esac
    pause
}

mi_trade_breakdown_cross_day() {
    echo
    echo "  Cross-day breakdown from the S3-sourced bundles in reports/warehouse."
    echo "  Default window is the ENGINE EPOCH — anything earlier is an OLD"
    echo "  engines and pooling it mixes two systems in one table."
    echo "    ENTER  = day one onward (the honest default)"
    echo "    a date = from that date (flagged if it predates day one)"
    echo "    all    = every session ever, v3 records included"
    read -rp "  Since [ENTER / YYYY-MM-DD / all]: " SD
    case "$SD" in
        "")    $PY trade_report.py ;;
        all|ALL) $PY trade_report.py --all-history ;;
        *)     $PY trade_report.py --since "$SD" ;;
    esac
    pause
}

# FIT REPORT — everything for fitting in ONE text file (1 day or a range)
# FIT READINESS — per setup type: taken vs skipped, and is it fittable yet
mi_fit_readiness() {
    # r209 — REPLACES the old FIT REPORT, which is obsolete.
    # ⚠️ THAT REPORT SOURCED EVERYTHING FROM `trades` — the population that
    # FIRED. The question "is this setup ready to fit?" is mostly answered by
    # the population that did NOT, and strategy_note / gate_disposition /
    # plan_ledger did not exist when it was written. One of its four sections
    # had also never produced a number: it shelled into an otv3 checkout that
    # is not present, printing "SKIPPED, rc 127" in every report ever made.
    # 🔑 THE TEST IS COVERAGE, NOT VOLUME. A setup with 245 evaluations is NOT
    # fittable if 96% of its declines land on one rung — every observation sits
    # on one side of the boundary, so the data says where the line IS and
    # nothing about where it should be.
    echo
    echo "  Fit readiness — per setup type, TAKEN vs SKIPPED, with the"
    echo "  derived vector on both sides. Reads the S3 warehouse; boxes stay off."
    echo "  A SOURCE line prints per stream — an unreachable bucket and a"
    echo "  session with no evaluations never render the same."
    read -rp "  Date (YYYY-MM-DD, ENTER=today), or START of a range: " D1
    read -rp "  END of range (ENTER = single day): " D2
    read -rp "  One setup only (ENTER = all): " SU
    ARGS=""
    if [ -n "$D1" ] && [ -n "$D2" ]; then ARGS="--from $D1 --to $D2"
    elif [ -n "$D1" ];               then ARGS="--date $D1"; fi
    [ -n "$SU" ] && ARGS="$ARGS --setup $SU"
    # NO --db PROMPT. On control the answer is always the warehouse; the old
    # prompt offered a box path that is not on this machine and the item could
    # not produce a number. --db stays on the command line for use ON A BOX.
    $PY fit_readiness.py $ARGS
    pause
}

# Run replay - today
# Run replay - pick a date
# View a day's report
# View the diary (all days)
# Backfill missing days      (fills diary gaps that have tape)
# A2 co-occurrence + HTF drift  (read-only; auto-finds replay logs)
# Live P&L standings (read-only)

mi_live_p_l_standings_read_only() {
    # r236 — NO TELEGRAM PROMPT. Operator, 2026-09-01: "get rid of the telegram
    # prompt. I'm already in the terminal & that's where I want to see it."
    # `--send` survives on the CLI for any non-interactive caller; the menu
    # never asks, because a prompt whose answer is always the same is a
    # keystroke tax, not a choice.
    echo; $PY standings.py; pause
}

# S3 SWEEP — warehouse hygiene (lists first; --apply required)
mi_fleet_reconcile() {
    # r325 - AFTER A DELIBERATE DELETION FROM raw/, NOT AS HYGIENE.
    # The boxes count PUTs; S3 counts keys. An authorised strip or purge makes
    # the bucket smaller and tells nobody, so --verify reads got=0 and r180's
    # heal correctly REFUSES (a prefix S3 knows nothing about is the loss
    # signature). The fleet is then held every night for bookkeeping.
    echo
    echo "  Resets every box's S3 prefix counters to what the bucket HOLDS NOW."
    echo
    echo "  USE IT AFTER a deliberate deletion from raw/ - an epoch strip, a purge."
    echo "  DO NOT use it for ordinary drift: --verify already heals that nightly."
    echo "  ⚠️  It resets EVERY prefix on the box, so a genuine gap anywhere else"
    echo "      is agreed with and its alarm never fires again."
    echo
    SC=$(ask_scope)
    $PY tools/fleet_reconcile.py --dry-run $SC
    echo
    read -rp "  Reconcile these boxes? Type RECONCILE to confirm: " OK
    [ "$OK" = "RECONCILE" ] || { echo "  cancelled - nothing was touched."; pause; return 0; }
    if command -v tmux >/dev/null 2>&1; then
      echo "  Running in tmux session 'recon' - detach Ctrl-b d, reattach: tmux a -t recon"
      tmux new -As recon "cd '$PWD' && $PY tools/fleet_reconcile.py $SC; echo; echo DONE rc=\$?; read"
    else
      echo "  ⚠️  tmux not present - running in THIS session. Do not disconnect."
      $PY tools/fleet_reconcile.py $SC
    fi
    pause
}

mi_s3_sweep() {
    # r212 — DELETE LIVES ON CONTROL ONLY. The traders write and never delete,
    # so a compromised or buggy box cannot destroy the warehouse.
    # ⚠️ IT LISTS BEFORE IT DELETES, ALWAYS. Deletion is the one irreversible
    # act in this system.
    echo
    echo "  1) Legacy-hash duplicates  (self-verifying: keeps the object whose"
    echo "     key == sha of its own record; a one-time migration artifact)"
    echo "  2) Culled symbols          (the 14 terminated 2026-08-20 — trades"
    echo "     AND tape; panel symbols are refused by a hard guard)"
    read -rp "  Choose 1 or 2 (ENTER = cancel): " C
    [ -z "$C" ] && { pause; return 0; }
    case "$C" in
      1) $PY s3_sweep.py --dups ;;
      2) $PY s3_sweep.py --culled ;;
      *) echo "  no."; pause; return 0 ;;
    esac
    echo
    read -rp "  Delete the objects listed above? Type DELETE to confirm: " OK
    if [ "$OK" = "DELETE" ]; then
        case "$C" in
          1) $PY s3_sweep.py --dups --apply ;;
          2) $PY s3_sweep.py --culled --apply ;;
        esac
    else
        echo "  cancelled — nothing deleted."
    fi
    pause
}

# EOD ANALYSIS — the reports, from S3, boxes stay off
mi_eod_analysis() {
    # r208 — the REPORTS half of the EOD split. eod_conductor_v2 owns the
    # CLOSE; this owns the reports and the two never overlap.
    # ⚠️ SAFE TO RE-RUN AND SAFE TO RUN LATE. Nothing here touches a box, so a
    # failed night can simply be run again tomorrow against the same bucket.
    echo
    echo "  EOD analysis — P&L, bundle, daily bars, label, excursion, coverage."
    echo "  Reads S3 and control-side state only. No boxes are woken."
    read -rp "  Date (YYYY-MM-DD, ENTER=today): " D
    read -rp "  Dry-run first? [Y/n]: " DR
    ARGS=""; [ -n "$D" ] && ARGS="--date $D"
    if [ "$DR" != "n" ]; then
        $PY eod_analysis.py $ARGS --dry-run
        echo
        read -rp "  Proceed for real? [y/N]: " GO
        _yes "$GO" || { echo "  declined — nothing was run."; pause; return 0; }
    fi
    $PY eod_analysis.py $ARGS
    pause
}

# P&L from the WAREHOUSE (day or range; boxes not involved)
mi_pnl_from_warehouse() {
    # r207 — reads S3, never the boxes.
    # ⚠️ ITEM 54 (standings.py) SSHes INTO EVERY BOX, so seeing YESTERDAY's P&L
    # meant WAKING FIFTEEN MACHINES to answer a question about data already
    # sitting in the bucket. Its SQL is also hardcoded to today, so a past
    # session was unaskable at any price. 54 stays for the LIVE intraday read;
    # this is for everything else.
    echo
    echo "  P&L from the S3 warehouse. Boxes stay off."
    read -rp "  Date (YYYY-MM-DD, ENTER=today), or START of a range: " D1
    read -rp "  END of range (ENTER = single day): " D2
    read -rp "  Push to Telegram too? [y/N]: " S
    ARGS=""
    if [ -n "$D1" ] && [ -n "$D2" ]; then ARGS="--from $D1 --to $D2"
    elif [ -n "$D1" ];               then ARGS="--date $D1"; fi
    _yes "$S" && ARGS="$ARGS --send"
    $PY pnl_s3.py $ARGS
    pause
}

# Backfill missing OHLC (auto-batched)
# 🔴 v1.38 — ASKS WHICH SYMBOLS. Operator, 2026-08-27: *"It wants to do them in
# groups of 5. We're not doing that. I just want those 2 only."* The handler
# only ever offered a BATCH SIZE, so a two-symbol gap woke five boxes. He had to
# be handed the raw `eod_backfill.py --only CVX,UNH --batch 2` line instead.
# ⚠️ `--only` HAS ALWAYS EXISTED (eod_backfill.py:495, "comma-separated symbols
# to limit to") — the menu simply never passed it.
# ⚠️ THE BATCH DEFAULTS TO THE NUMBER OF SYMBOLS NAMED, so picking two runs them
# as one batch of two rather than padding to five.
mi_backfill_missing_ohlc_auto_batched() {
    echo
    read -rp "Backfill date (YYYY-MM-DD, ENTER=today): " D; D="${D:-$(TZ=America/New_York date +%F)}"
    echo
    echo "  Which boxes?"
    echo "    ENTER  = ALL symbols missing candles for that date"
    echo "    a list = only these, e.g.  CVX,UNH   or   CVX, UNH   or   cvx unh"
    read -rp "Symbols: " SY
    # normalise: strip spaces, split on commas or whitespace, upper-case
    SY="$(echo "$SY" | tr 'a-z' 'A-Z' | tr -s ', \t' ',' | sed 's/^,//; s/,$//')"
    if [ -n "$SY" ]; then
        ONLY="--only $SY"
        # one batch, sized to what was asked for — never pad to five
        DEF_B="$(echo "$SY" | tr ',' '\n' | grep -c .)"
        echo "  -> $DEF_B symbol(s): $SY"
    else
        ONLY=""
        DEF_B=5
        echo "  -> ALL missing symbols"
    fi
    read -rp "Batch size (ENTER=$DEF_B): " B; B="${B:-$DEF_B}"
    echo
    $PY eod_backfill.py --date "$D" $ONLY --batch "$B" --dry-run
    echo
    # ⚠️ THE LIVE RUN WAKES AND STOPS BOXES — that is why the dry run always
    # prints first and the confirm is explicit.
    read -rp "Proceed with LIVE backfill (wakes/stops boxes)? [y/N]: " GO
    if _yes "$GO"; then $PY eod_backfill.py --date "$D" $ONLY --batch "$B"; else echo "  declined — nothing was woken, nothing was fetched."; fi
    pause
}

# EOD conductor - full gated EOD (dry-run preview -> confirm -> run)
mi_eod_conductor_full_gated_eod_dry_run_preview() {
    # r217 — REPOINTED to eod_conductor_v2. Same preview-then-confirm shape the
    # operator already had; only the conductor underneath changed.
    #
    # ⚠️ THE DRY RUN HERE PROVES PLUMBING, NOT VERIFICATION. --dry-run never
    # SSHes and never drains, so it FABRICATES an OK verdict for every box —
    # a column of green that means nothing. Verified 2026-08-22: the dry run
    # showed 15/15 verified; a real --no-takedown run on NVDA immediately
    # returned SHORT. Use option (2) below to actually verify.
    #
    # ⚠️ AND (2) IS THE SAFE ONE TO EXPLORE WITH. --no-takedown drains and
    # verifies for real and stops NOTHING, so it can be run mid-session
    # without consequence — except that it stops the BOT on each box it
    # touches, which is why it is scoped to one symbol here.
    # ⚠️ VERIFY-ONLY IS THE FIRST CHOICE BECAUSE IT IS THE REAL PREVIEW. --dry-run
    # never SSHes, so it stamps "OK short=0" on every box whatever the truth
    # is — measured 2026-08-22: it reported 15/15 verified minutes before a
    # real run on NVDA came back SHORT. Leaving the fabricated one in the
    # first slot points the default reach at the check that cannot fail.
    echo
    echo "  1) VERIFY ONE BOX  — REAL drain + verify. Stops nothing. THE preview."
    echo "  2) LIVE CLOSE      — stop trading, drain, verify, take down per box"
    echo "  3) plumbing check  — enumerates the fleet; VERIFICATION IS FAKED"
    read -rp "  Choose 1/2/3 (ENTER = cancel): " C
    case "$C" in
      1) read -rp "  Symbol [QQQ]: " S; S="${S:-QQQ}"
         $PY eod_conductor_v2.py --no-takedown --only "$S" ;;
      # ⚠️ NO FAKE PREVIEW BEFORE THE LIVE RUN. Printing a fabricated OK and
      # then disclaiming it is theatre — it trains the operator to click past
      # a green screen. Verify-only is the preview; this asks for the word.
      2) echo
         echo "  This STOPS TRADING on every running box, drains to S3,"
         echo "  verifies, and takes down the ones that verified."
         read -rp "  Type CLOSE to confirm: " GO
         if [ "$GO" = "CLOSE" ]; then
           # 🔴 r348 — IN tmux, BECAUSE A CLOSE IS MINUTES LONG AND RUN FROM A
           # PHONE. Fifteen boxes of drain+verify, then purge, then takedown;
           # a dropped Termius session used to kill the close MID-FLIGHT,
           # leaving some boxes stopped, some up and the reports unrun. The
           # operator's standing rule already says any multi-minute operation
           # ships tmux-wrapped — this is the longest one in the menu.
           # ⚠️ NO tmux MEANS RUN IN-SESSION AND SAY SO, never silently.
           if command -v tmux >/dev/null 2>&1; then
             echo "  Running in tmux session 'eodclose' — detach Ctrl-b d,"
             echo "  reattach with: tmux a -t eodclose"
             tmux new -As eodclose "cd '$PWD' && $PY eod_conductor_v2.py; echo; echo DONE rc=\$?; read"
           else
             echo "  ⚠️  tmux not present — running in THIS session. Do not disconnect."
             $PY eod_conductor_v2.py
           fi
         else
           echo "  cancelled."
         fi ;;
      3) echo "  (plumbing only — every OK below is fabricated)"
         $PY eod_conductor_v2.py --dry-run ;;
      *) echo "  cancelled." ;;
    esac
    pause
}

# OHLC 21-day fetch from yfinance (prompts symbol, default ^VIX)
mi_ohlc_21_day_fetch_from_yfinance_prompts_symb() {
    echo; read -rp "Symbol [^VIX]: " SY; SY="${SY:-^VIX}"; $PY tests/ohlc_fetch.py --symbol "$SY"; pause
}

# Rotate fleet tokens/secrets (pushes to running boxes)
mi_rotate_fleet_tokens_secrets_pushes_to_runnin() {
    echo; read -rp "Rotate against a SUBSET of symbols? (ENTER=all running): " SUBSET; \
        if [ -n "$SUBSET" ]; then $PY rotate_tokens.py --only $SUBSET; else $PY rotate_tokens.py; fi; pause
}

# Audit fleet credentials (read-only; shows which vars are set, no values)
mi_audit_fleet_credentials_read_only_shows_whic() {
    echo; read -rp "Audit a SUBSET of symbols? (ENTER=all running): " SUBSET; \
        if [ -n "$SUBSET" ]; then $PY rotate_tokens.py --audit --only $SUBSET; else $PY rotate_tokens.py --audit; fi; pause
}

# Verify fleet credentials WORK (TT SDK, Telegram, GitHub)
mi_verify_fleet_credentials_work_tt_sdk_telegra() {
    echo; read -rp "Verify a SUBSET of symbols? (ENTER=all running): " SUBSET; \
        if [ -n "$SUBSET" ]; then $PY rotate_tokens.py --verify --only $SUBSET; else $PY rotate_tokens.py --verify; fi; pause
}

# Verify control IAM role sees the fleet (read-only; no start/stop)
mi_verify_control_iam_role_sees_the_fleet_read() {
    echo; $PY check_iam.py; pause
}

# Blind-alert DRILL on the fleet (sends REAL Telegram, marked DRILL)

# Feed maintenance window (fleet up, nothing on the wire) - currently OFF
mi_feed_maintenance_window_fleet_up_nothing_on() {
    echo; \
        if _maint_on; then \
          echo "Feed maintenance is currently ACTIVE."; \
          echo "Turning it OFF lets every box feed again on its next gate check."; \
          read -rp "Turn maintenance OFF? [y/N]: " GO; \
          if _yes "$GO"; then \
            $PY fleet.py run "rm -f ~/options-trader/data/FEED_MAINTENANCE; echo MAINT=\$([ -f ~/options-trader/data/FEED_MAINTENANCE ] && echo ON || echo OFF)" --all; \
            rm -f "$_MAINT_MARK"; \
            echo; echo "Read the per-box MAINT= lines above - every one must say OFF."; \
            echo "A box still reading ON is still feed-silent and will trade blind."; \
          fi; \
        else \
          echo "Brings the fleet into a MAINTENANCE window: boxes can be up and"; \
          echo "worked on (fan-out, bakes, pushes) with NOTHING on the wire."; \
          echo; \
          echo "The flag is checked live by candle_feed - no restart needed, and"; \
          echo "it SURVIVES a bake. Nothing removes it but you."; \
          echo "!! A box left flagged at 09:15 trades blind. The menu line stays RED."; \
          read -rp "Turn maintenance ON? [y/N]: " GO; \
          if _yes "$GO"; then \
            $PY fleet.py run "mkdir -p ~/options-trader/data && touch ~/options-trader/data/FEED_MAINTENANCE; echo MAINT=\$([ -f ~/options-trader/data/FEED_MAINTENANCE ] && echo ON || echo OFF)" --all; \
            mkdir -p "$SCRIPT_DIR/data" && touch "$_MAINT_MARK"; \
            echo; echo "Read the per-box MAINT= lines above - every one must say ON."; \
            echo "A box that missed it is STILL FEEDING during your maintenance."; \
          fi; \
        fi; \
        read -rp "Enter to continue..." _
}

# Pre-open rehearsal — ask the fleet, then turn it on/off
# The flag itself still lives on each BOX at data/REHEARSAL_OFF, read LIVE by
# main.py every pass (no restart, survives a bake). Its PRESENCE disables, so a
# fresh or rebuilt box rehearses — the default catches things.
mi_rehearsal_toggle() {
    # r110 — ASK THE FLEET, THEN OFFER. No marker, no colour, no state on
    # control at all.
    #
    # 🔴 THREE REVISIONS WERE SPENT KEEPING A COPY HONEST. r108 mirrored item
    # 67: a marker file on CONTROL standing in for a flag that lives on the
    # BOXES, so the menu could be drawn instantly. 67's own comment admits the
    # weakness — "the marker is a HINT, not the truth" — and 67 at least has a
    # separate option that verifies against the boxes. 68 had none, and the
    # first time the two disagreed the row cheerfully reported the opposite of
    # reality: fifteen boxes OFF, the line saying ON, because control had never
    # been told. r109 then corrected the COLOUR of a label that was reading the
    # wrong machine, which fixed nothing.
    #
    # ⚠️ THE FAULT WAS A SECOND SOURCE OF TRUTH FOR A FACT THAT ALREADY EXISTS.
    # The boxes know. Nothing else needs to, and anything else that thinks it
    # does will eventually be wrong. So this option holds no state: it asks,
    # prints what came back, and only then offers to change it.
    #
    # ⚠️ THE COST, STATED: there is no at-a-glance row any more. You must select
    # 68 to learn the state. A menu line cannot poll fifteen machines on every
    # draw — that is real, and it is why 67 is built the way it is — so the
    # choice was between a line that is sometimes wrong and no line at all.
    # A line that is wrong is worse than a line that is absent.
    echo
    echo "Asking the fleet for the CURRENT rehearsal state..."
    echo
    _RS=$($PY fleet.py run "cd $INSTALL_DIR; echo REHEARSAL=\$([ -f data/REHEARSAL_OFF ] && echo OFF || echo ON)" --all)
    printf '%s\n' "$_RS"
    _ON=$(printf '%s' "$_RS" | grep -c "REHEARSAL=ON" || true)
    _OFF=$(printf '%s' "$_RS" | grep -c "REHEARSAL=OFF" || true)
    echo
    echo "  ON: $_ON     OFF: $_OFF"
    if [ "$_ON" -gt 0 ] && [ "$_OFF" -gt 0 ]; then
      echo "  ${_RED}🚩 THE FLEET DISAGREES WITH ITSELF - some boxes rehearse, some do not.${_RST}"
      echo "  Whichever way you answer below applies to ALL of them and settles it."
    fi
    echo
    echo "  ON  = the trading path runs outside RTH against live inputs and"
    echo "        PLACES NOTHING (entries_open() refuses; is_rth() AND"
    echo "        is_orb_complete() are both required, in paper AND live)."
    echo "  OFF = the trading path is dormant until 09:30, so a build that"
    echo "        cannot reach a decision is discovered AT THE BELL."
    echo
    read -rp "Set the rehearsal [on/off/enter=leave as is]: " _WANT
    case "$_WANT" in
      on|ON|y|Y)
        $PY fleet.py run "rm -f $INSTALL_DIR/data/REHEARSAL_OFF; echo REHEARSAL=\$([ -f $INSTALL_DIR/data/REHEARSAL_OFF ] && echo OFF || echo ON)" --all
        echo; echo "Every line above must read ON. Read them - this option asserts nothing."
        ;;
      off|OFF|n|N)
        $PY fleet.py run "mkdir -p $INSTALL_DIR/data && touch $INSTALL_DIR/data/REHEARSAL_OFF; echo REHEARSAL=\$([ -f $INSTALL_DIR/data/REHEARSAL_OFF ] && echo OFF || echo ON)" --all
        echo; echo "Every line above must read OFF. Read them - this option asserts nothing."
        ;;
      *) echo; echo "Left unchanged." ;;
    esac
    read -rp "Enter to continue..." _
}

# Debug logging — ask the fleet, then turn it on/off
# Same shape as the rehearsal above: ASK, then offer. No state on control.
# The flag lives on each BOX at data/DEBUG_LOG and main.py applies it at import
# AND on every tick, so it overrides however a box came to be in DEBUG — an
# edited config, a systemd Environment=, a library that called basicConfig —
# and removing it genuinely restores config.LOG_LEVEL.
mi_debug_log_toggle() {
    echo
    echo "Asking the fleet for the CURRENT log level..."
    echo
    _DS=$($PY fleet.py run "cd $INSTALL_DIR; echo LOG=\$([ -f data/DEBUG_LOG ] && echo DEBUG || grep -m1 '^LOG_LEVEL' config.py | sed 's/.*\"\\(.*\\)\".*/\\1/')" --all)
    printf '%s\n' "$_DS"
    _DBG=$(printf '%s' "$_DS" | grep -c "LOG=DEBUG" || true)
    _NRM=$(printf '%s' "$_DS" | grep -cE "LOG=(INFO|WARNING|ERROR)" || true)
    echo
    echo "  DEBUG: $_DBG     normal: $_NRM"
    if [ "$_DBG" -gt 0 ] && [ "$_NRM" -gt 0 ]; then
      echo "  ${_RED}🐞 THE FLEET DISAGREES WITH ITSELF - some boxes are verbose, some are not.${_RST}"
    fi
    echo
    echo "  DEBUG is not free: 2026-08-24 ran ~300k lines a box, most of it raw"
    echo "  DXFeed payloads, and it BURIES the decision lines a postmortem needs."
    echo "  Turn it on to chase something; turn it off when you are done."
    echo
    read -rp "Set debug logging [on/off/enter=leave as is]: " _WANT
    case "$_WANT" in
      on|ON|y|Y)
        $PY fleet.py run "mkdir -p $INSTALL_DIR/data && touch $INSTALL_DIR/data/DEBUG_LOG; echo LOG=\$([ -f $INSTALL_DIR/data/DEBUG_LOG ] && echo DEBUG || echo normal)" --all
        echo; echo "Every line above must read DEBUG. Applies on the next tick - no restart."
        ;;
      off|OFF|n|N)
        $PY fleet.py run "rm -f $INSTALL_DIR/data/DEBUG_LOG; echo LOG=\$([ -f $INSTALL_DIR/data/DEBUG_LOG ] && echo DEBUG || echo normal)" --all
        echo; echo "Every line above must read normal. The bot forces config.LOG_LEVEL on"
        echo "the next tick, whatever had put the box in DEBUG."
        ;;
      *) echo; echo "Left unchanged." ;;
    esac
    read -rp "Enter to continue..." _
}

# Disk usage — top consumers per box (one/all/some)
# Added 2026-08-25 after SPX filled its 6.7G root mid-bake and the failure read
# as "fatal: unable to write loose object file" — a git error for a disk
# problem. Three guesses were spent on the repo, /var and the journal before
# anyone measured the ROOT FILESYSTEM, which is where the answer was: /usr
# 2.4G, /swapfile 2.1G, /home 1.2G. This is that measurement, one keystroke.
# ⚠️ `du -x` STAYS ON ONE FILESYSTEM. Without it the walk descends into /proc,
# /sys and every snap loopback mount and the numbers become nonsense.
# ⚠️ EXITS 0 REGARDLESS. `2>/dev/null` swallows the permission noise from
# directories even root skips, and the pipeline's status comes from head — so a
# box with an unreadable path still reports what it CAN see rather than having
# its output discarded by the runner (the 2026-07-29 grep -c lesson).
mi_disk_alert_test() {
    # 🔴 r308 — THE DRILL IS A SENTINEL FILE. Two earlier versions ran the test
    # over SSH and BOTH reported success while delivering nothing: a plain
    # `venv/bin/python` has no credentials, because `setup_ec2.sh` writes
    # `Environment=TELEGRAM_TOKEN=` into the systemd UNIT. Sourcing `.env` was
    # fixing a mechanism `optionsbot` does not use — it returned
    # `CONFIGURED=False`.
    # 🔑 A REHEARSAL THAT TAKES A DIFFERENT PATH FROM THE LIVE ALERT IS NOT A
    # REHEARSAL. This touches `data/DRILL_DISK`; the RUNNING feed picks it up on
    # its next cycle and sends through the real sender, in the real process, by
    # the real code path — the same idiom as FEED_MAINTENANCE, which main.py
    # describes as "no restart, and it survives a bake".
    # ⚠️ IT IS NOT INSTANT, and this says so rather than implying otherwise.
    echo
    echo "  Disk alerts fire FROM THE BOX when / crosses 92%, once per episode,"
    echo "  re-arming when it drops back. Nothing polls; the box states it."
    echo "  The alert carries the five largest files, WAL marked."
    echo
    echo "  The drill drops a sentinel the RUNNING feed consumes on its next"
    echo "  cycle, so the message travels the SAME path as a real alert."
    echo "  It is NOT instant — allow up to OT_DISK_CHECK_S (default 300s)."
    echo
    read -rp "  Arm a REAL test alert (marked TEST)? [y/N]: " GO
    if ! _yes "$GO"; then echo "  Not armed."; pause; return 0; fi
    read -rp "  Which box (ENTER = QQQ): " B; B="${B:-QQQ}"
    # ⚠️ `; true` — a non-zero exit DISCARDS a fleet command's stdout, and the
    # whole point here is to SEE whether the flag landed.
    $PY fleet.py run "touch $INSTALL_DIR/data/DRILL_DISK && echo armed=yes; true" --only "$B"
    echo
    echo "  Armed. The feed sends on its next cycle. Confirm it was CONSUMED:"
    echo "    the flag should be GONE, and the journal should show DRILL"
    echo "    delivered=True."
    pause
}

mi_largest_files() {
    # r306 — WHICH FILE, NOT WHICH DIRECTORY. `Disk usage` above reports
    # `du -xsh /*`, so a 400 MB file inside /home is folded into one number for
    # /home and never appears as itself. This names the five.
    #
    # 🔑 WAL FILES RANK IN PLACE, MARKED. Operator: *"I want the WAL part
    # included in the largest files search and ordered where it stands,
    # size-wise."* A `-wal` is just a file, so it sorts naturally; the marker
    # only saves reading the suffix.
    # ⚠️ A GROWN WAL MEANS CHECKPOINTS ARE NOT LANDING. SQLite appends every
    # write to `<db>-wal` and folds it back only at a checkpoint, and a
    # checkpoint CANNOT COMPLETE WHILE A CONNECTION HOLDS A READ — which is why
    # the nightly reclaim stops services first, and why 13 of 15 WALs went to
    # zero once it did. A `-wal` persistently large against a `.db` that is not
    # growing means something is holding a read open.
    # ⚠️ `|| true` — a non-zero exit DISCARDS the output, so a full disk would
    # report as a dead box. `sudo` to reach every path, stderr dropped for the
    # permission noise.
    echo
    SC=$(ask_scope)
    echo "Five largest files on /, largest first. WAL files rank in place."
    echo
    $PY fleet.py run 'sudo find / -xdev -type f -printf "%s\t%p\n" 2>/dev/null | sort -rn | head -5 | numfmt --field=1 --to=iec --suffix=B --padding=9 | sed "s/-wal$/-wal   <-- WAL/" || true' $SC
    pause
}

mi_disk_usage() {
    echo
    SC=$(ask_scope)
    echo "Root filesystem usage, then the top consumers:"
    echo
    $PY fleet.py run 'df -h / | tail -1 | awk "{print \"DISK \"\$5\" used, \"\$4\" free of \"\$2}"; sudo du -xsh /* 2>/dev/null | sort -rh | head -6' $SC
    pause
}

# ── S3 WAREHOUSE (added 2026-08-16, WH.11 — ADDITIVE, nothing replaced) ─────
# These sit ALONGSIDE the local reports, they do not replace them. The whole
# point of this stage is to run both sources and diff the OUTPUTS; a menu item
# that quietly switched a report's source would destroy the comparison.

# Warehouse inventory & cost
mi_warehouse_inventory_cost() {
    # r206 — ONE ITEM, NOT TWO. These were the same script one flag apart, and
    # the reason for the split stopped existing at warehouse_cost v1.2: the
    # main report is now computed and PRINTED FIRST and the version pass is
    # strictly additive, degrading to a warning that names the missing
    # `s3:ListBucketVersions` permission. Before that, an AccessDenied in the
    # second pass threw away a completed whole-bucket scan.
    # ⚠️ THE COST IS REAL AND STAYS IN THE PROMPT. ~130k objects is 130+
    # paginated calls, and --versions is a SECOND full pass.
    # 🔑 THE PROMPT ALSO CARRIES THE FACT. Versioning is ON with no lifecycle
    # rule, so noncurrent versions accumulate with nobody deciding. That used
    # to be visible in the second row's label; a bare [y/N] would delete it
    # from the menu entirely.
    echo
    echo "  Noncurrent versions accumulate: versioning is ON and there is no"
    echo "  lifecycle rule, so old versions pile up unbilled to any decision."
    echo "  Counting them is a SECOND full pass over ~130k objects."
    read -rp "  Include noncurrent versions? [y/N]: " _WV
    case "$_WV" in
        y|Y|yes|YES) $PY warehouse_cost.py --versions ;;
        *)           $PY warehouse_cost.py ;;
    esac
    pause
}

# r206 — `mi_warehouse_inventory_versions` RETIRED. It was
# `warehouse_cost.py --versions`; the base item now prompts for it. Recorded
# rather than silently deleted: an absent handler with no explanation reads as
# an oversight and gets re-added.

# Rebuild a day's bundle FROM S3 -> reports/warehouse/
mi_warehouse_rebuild_bundle() {
    echo; read -rp "Date (YYYY-MM-DD, blank = today): " WD
    if [ -z "$WD" ]; then $PY warehouse_reader.py; else $PY warehouse_reader.py --date "$WD"; fi
    pause
}

# Compare S3 vs local for ONE date
mi_warehouse_compare() {
    # 🔴 r304 — MERGE of "Compare S3 vs local - one date" and "- EVERY
    # in-coverage date". Same tool, same comparison, differing only in SCOPE:
    # `--date X --compare` vs `--all`. The date prompt already existed; an empty
    # answer now means every in-coverage date, the convention this menu already
    # uses elsewhere.
    echo
    read -rp "  Date (YYYY-MM-DD, ENTER = every in-coverage date): " WD
    if [ -n "$WD" ]; then
        $PY warehouse_reader.py --date "$WD" --compare
    else
        $PY warehouse_reader.py --all
    fi
    pause
}

# Compare EVERY in-coverage date

# Explain a date's divergence (lists the differing trade_ids)
mi_warehouse_explain_date() {
    echo; read -rp "Date (YYYY-MM-DD): " WD
    if [ -n "$WD" ]; then $PY warehouse_reader.py --date "$WD" --explain; fi
    pause
}

# Excursion report FROM THE WAREHOUSE (forces the bundle source)

# Trade breakdown FROM THE WAREHOUSE (cross-day)

# Report PARITY - run 40 & 41 from BOTH sources and diff the OUTPUTS
mi_warehouse_report_parity() {
    echo; read -rp "Date (YYYY-MM-DD, blank = --since range): " WD
    if [ -n "$WD" ]; then
      $PY tools/report_parity.py --date "$WD"
    else
      read -rp "Since (YYYY-MM-DD): " WS
      if [ -n "$WS" ]; then $PY tools/report_parity.py --since "$WS"; fi
    fi
    pause
}

mi_hotfix_launcher_repo_synch_flush() {
    # v1.37 (2026-08-22) — promoted from a notepad paste the operator ran
    # through the fan-out item nearly every session. A command typed by hand daily is
    # a command that will eventually be typed WRONG on the day it matters, and
    # this one stops trading services on 15 live boxes.
    #
    # ⚠️ `git checkout -- config.py` IS NOT OPTIONAL. Boxes carry a sed-dirty
    # config.py whenever LOG_LEVEL has been flipped to DEBUG, and `git pull`
    # REFUSES to overwrite a dirty file — the pull fails, the services restart
    # on the OLD code, and every surface reports success. That is exactly how
    # r59 sat on control all Friday while the boxes ran the bug it fixed.
    # Restoring config.py first also returns LOG_LEVEL to INFO.
    #
    # ⚠️ FEED FIRST, THEN A 5s GAP, THEN THE BOT. The bot's first tick reads
    # the store; starting it against a feed that has not connected gives it an
    # empty frame at the worst possible moment.
    echo
    echo "  Hotfix launcher — stop services, restore config.py, pull, purge"
    echo "  __pycache__, restart feed-then-bot, and report both states."
    echo "  Runs on RUNNING boxes only."
    read -rp "  Symbols (ENTER = ALL, or comma-sep e.g. QQQ,SPX): " hf_scope
    local hf_cmd='sudo systemctl stop optionsbot candle-feed; cd ~/options-trader && git checkout -- config.py && git pull --ff-only; find ~/options-trader -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null; sudo systemctl start candle-feed && sleep 5 && sudo systemctl start optionsbot && systemctl is-active candle-feed optionsbot'
    if [ -n "$hf_scope" ]; then
        $PY fleet.py run "$hf_cmd" --only "$hf_scope"
    else
        $PY fleet.py run "$hf_cmd"
    fi
    pause
}

# ── SENSORS (r201, 2026-08-25) ───────────────────────────────────────────────
# The r61-r70 work laid down ten new tables and two tools and gave the operator
# NO WAY TO READ ANY OF THEM. A sensor nobody can query is a sensor that does
# not exist — which is the same failure as the silent gates it was built to
# replace.
#
# ⚠️ EVERY ITEM IS READ-ONLY AND SCOPE-SELECTABLE. These run on the boxes where
# the data lives; nothing is pulled to control (the warehouse holds the
# archive, and the conductor redesign is what will read it).
#
# ⚠️ EACH ONE STATES ITS SOURCE TABLE. When a report is empty the next question
# is always "is the sensor broken or is the answer genuinely nothing", and
# naming the table is what lets the operator go look.

# Manifold health board          (one/all/some)
mi_manifold_health_board() {
    echo; echo "  Per-stream bulbs from tools/manifold_health.py."
    echo "  GREEN fresh · AMBER stale · RED missing · WHITE idle (outside RTH)"
    SC=$(ask_scope)
    # 🔴 `|| true` IS LOad-BEARING. manifold_health exits 1 whenever the board
    # is not GREEN — which is its JOB — and the fleet runner treats non-zero as
    # a failed box and DISCARDS STDOUT. Measured 2026-08-24 07:35: all 15 boxes
    # printed `rc=1` with NO OUTPUT, and the board they had computed was thrown
    # away. The tool was working perfectly; the menu was eating the answer.
    # ⚠️ THIS IS THE 2026-07-29 RULE IN A NEW PLACE: a fleet command must exit 0
    # REGARDLESS OF FINDINGS, or a legitimate red result is indistinguishable
    # from a crash. A health board is the worst possible place for that, because
    # "not green" is the exact case it exists to report.
    # ⚠️ AND `2>&1` — without it a traceback vanishes and rc=1 says nothing about
    # why. venv python for the same reason as everywhere else: bare python3
    # resolves outside the repo venv.
    $PY fleet.py run "cd $INSTALL_DIR && venv/bin/python tools/manifold_health.py 2>&1 || true" $SC
    pause
}

# Strategy notes: what each engine SAW   (one/all/some)
_r_tool() {  # $1 = tool filename under OTV5 tests/ (v1.78: the live tree, never the frozen otv4 copy)
    local OTV5="${DTP_OTV5_DIR:-$HOME/OTV5}"
    local TOOL="$OTV5/tests/$1"
    if [ ! -f "$TOOL" ]; then
        echo "  🔴 $TOOL missing — set DTP_OTV5_DIR (path fault, not an empty day)"
        pause; return
    fi
    # r313 — TWO PROMPTS, MATCHING `P&L from WAREHOUSE`. The single `A..B`
    # field diverged from every other dated report here, and the operator
    # typed a SPACE-separated pair into it: that went to `--date` verbatim,
    # produced an S3 prefix that cannot exist, and the SOURCE banner called it
    # "a real, empty result". One field that must hold two values is a field
    # that will eventually hold two values.
    # ⚠️ ENTER = THE ENGINE EPOCH ONWARD, not today and
    # not literally all time. `all` is the explicit override and reaches back
    # through the v3 engines, exactly as the trade breakdown does.
    echo "    ENTER  = the engine epoch onward"
    echo "    a date = single session, or START of a range"
    echo "    all    = every session ever, v3 records included"
    read -rp "  Date (YYYY-MM-DD, ENTER = day one onward, or 'all'): " d
    local d2=""
    if [ -n "$d" ] && [ "$d" != "all" ] && [ "$d" != "ALL" ]; then
        read -rp "  END of range (ENTER = single day): " d2
    fi
    local ARGS=()
    if [ "$d" = "all" ] || [ "$d" = "ALL" ]; then ARGS=(--all-history)
    elif [ -n "$d" ] && [ -n "$d2" ];             then ARGS=(--from "$d" --to "$d2")
    elif [ -n "$d" ];                             then ARGS=(--date "$d"); fi
    "$PY" "$TOOL" "${ARGS[@]}"
    pause
}

# Excursions — the MFE/MAE values themselves (S3)
mi_r_excursions() {
    echo; echo "  How much was AVAILABLE, per trade and per bucket - the values"
    echo "  the R ledger's capture and giveback are computed from."
    echo "  Rows with no excursion columns are counted SEPARATELY as UNMEASURED,"
    echo "  never as never-favourable."
    _r_tool excursions.py
}

# Stop / TP sweep — R surface over recorded excursions (S3)
mi_r_stop_sweep() {
    echo; echo "  Bounds, not points: a cell matters only when its PESSIMISTIC"
    echo "  net beats the recorded book. Reads the S3 warehouse from control."
    _r_tool stop_sweep.py
}

# Exit replay — trail fit on real premium paths (S3, the expensive one)
mi_r_ledger() {
    echo; echo "  R, expectancy, capture and giveback — per strategy, per side,"
    echo "  per exit reason — plus the SELECTION vs EXTENSION split: what never"
    echo "  went favourable at all, versus what went favourable and gave it back."
    echo "  Those have opposite fixes and one net number hides both."
    echo "  Rows with no excursion telemetry are counted SEPARATELY — unmeasured"
    echo "  is not the same fact as never-favourable."
    _r_tool r_ledger.py
}

mi_r_exit_replay() {
    echo; echo "  Rebuilds each trade's premium path from the quote_series"
    echo "  batches and replays trail/stop/TP ladders. Expensive by design —"
    echo "  run it when a specific exit question is being asked."
    _r_tool exit_replay.py
}

# 🔴 r124 (2026-08-25) — THE COLUMN IS `signalled`, NOT `fired`.
# Operator, reading this report: "Those have not fired at all." He was right,
# and the header was telling him otherwise. Traced to ONE LINE in main.py:
#     w.writer.write(name, ctx, fired=signal is not None)
# `fired` means THE STRATEGY RETURNED A SIGNAL OBJECT. Nothing about dispatch,
# the pairing gate, the position check, or an order. So NFLX's TrendCS2nd|499
# is 499 ticks on which TC.6 produced a signal and was refused downstream every
# single time — and CRM's CondorLeg2nd|406|0|406 is a live second-leg plan
# re-signalling on 406 consecutive ticks with a position already open.
# ⚠️ THE OLD HEADER READ "fired AND declined", WHICH SCANS AS TRADED-VS-NOT.
# The gap between "signalled" and "traded" is exactly where every dispatch gate
# lives — the space the operator is trying to see into — and the report was
# collapsing it silently. Same failure class as the repo's own named enemy:
# output that renders cleanly while meaning something other than it appears.
# ⚠️ AND THE COUNTS ARE TICK-INFLATED. A persisted setup is re-read every tick,
# so ONE event counts hundreds of times (recorded 2026-08-11 about the
# predecessor: "liq_map.recent_sweep PERSISTS once set"). `signalled` is a
# count of TICKS, never of trades. The header now says so.

# ── ET DAY BOUNDS, COMPUTED ON CONTROL ────────────────────────────────────────
# 🔴 r125 (2026-08-25) — THE REPORTS WERE BUCKETING BY THE BOX'S DAY, AND THE
# BOXES RUN UTC. `date(ts,'unixepoch','localtime')` reads localtime as UTC on
# the fleet, so everything after 20:00 ET filed under TOMORROW. Operator, who
# had been living with it: "Any time I run a report for 'today' after the
# session ends it fails." That is this, exactly — and it means last night's
# whole evening of work was filed under 08-25 while we read it as 08-24.
# ⚠️ NOT AN OFFSET. The first fix written here was `'-4 hours'`, which is EDT
# and silently becomes wrong in November — the same DST trap that argues
# against setting the boxes to Eastern at all. `date` on control consults the
# tz database, so these bounds are correct on both sides of a DST change and
# on the two days a year when an ET day is 23 or 25 hours long.
# ⚠️ AND IT FILTERS RAW EPOCH. No conversion happens on the box, so the query
# is immune to whatever timezone any individual box is set to.
_et_bounds() {
    # ⚠️ THE NEXT DAY IS COMPUTED AS A DATE, THEN CONVERTED. Writing
    # `date -d "$1 00:00:00 +1 day"` looks right and is not: GNU date parses
    # the `+1` as a TIMEZONE OFFSET, not an increment, and returns a 19-hour
    # "day". Caught by asserting the span, which is why the span is asserted.
    _nxt=$(date -d "$1 +1 day" +%F 2>/dev/null)
    ET_FROM=$(TZ=America/New_York date -d "$1 00:00:00" +%s 2>/dev/null)
    ET_TO=$(TZ=America/New_York date -d "$_nxt 00:00:00" +%s 2>/dev/null)
    if [ -z "$ET_FROM" ] || [ -z "$ET_TO" ]; then
        echo "  bad date: $1 (expected YYYY-MM-DD)"; return 1
    fi
    return 0
}

mi_sensor_strategy_notes() {
    echo; echo "  Source: derived_store.db -> strategy_note"
    echo "  One row per strategy EVALUATION."
    echo "  ⚠️ signalled = the strategy RETURNED A SIGNAL on that tick."
    echo "     It is NOT a trade: dispatch, the pairing gate, the position"
    echo "     check and the entry gate all sit downstream. And a persisted"
    echo "     setup re-signals every tick, so one event counts many times."
    echo "     For trades taken, read trades.db - not this table."
    read -rp "  Date (YYYY-MM-DD, blank = today): " d
    [ -z "$d" ] && d=$(TZ=America/New_York date +%F)
    _et_bounds "$d" || { pause; return 0; }
    SC=$(ask_scope)
    $PY fleet.py run "cd $INSTALL_DIR; sqlite3 data/derived_store.db \"SELECT strategy, SUM(fired) AS signalled, COUNT(*)-SUM(fired) AS quiet, COUNT(*) AS looks FROM strategy_note WHERE ts_epoch >= $ET_FROM AND ts_epoch < $ET_TO GROUP BY strategy ORDER BY looks DESC;\" 2>&1; echo ok" $SC
    pause
}

# 🔴 r126b — THE PLAN BOARD. Ticks across, variables down — the operator's own
# picture of it: "a table with a column of ticks and rows of variables it is
# checking". Reads plan_tick (the spine: what fires it, what kills it, what it
# pays) joined to plan_check (long format: one row per VARIABLE per plan).
# ⚠️ DECLINES ARE THE POINT. A plan that never fired is the counterfactual arm
# the fit needs most, and it is exactly what strategy_note cannot express —
# that table records only that a strategy was ASKED.
mi_sensor_plan_board() {
    echo; echo "  Source: derived_store.db -> plan_tick + plan_check"
    echo "  Every plan, every cycle: verdict, R, and each variable it checked."
    echo "  ⚠️ A plan is not a trade. TAKE means the plan qualified, not that"
    echo "     anything was bought — the engine is OBSERVE-ONLY."
    read -rp "  Date (YYYY-MM-DD, blank = today): " d
    [ -z "$d" ] && d=$(TZ=America/New_York date +%F)
    _et_bounds "$d" || { pause; return 0; }
    SC=$(ask_scope)
    $PY fleet.py run "cd $INSTALL_DIR; sqlite3 -header -column data/derived_store.db \"SELECT strategy, verdict, COUNT(*) n, ROUND(MIN(r_now),2) r_lo, ROUND(MAX(r_now),2) r_hi, ROUND(AVG(underlying),2) px FROM plan_tick WHERE ts_epoch >= $ET_FROM AND ts_epoch < $ET_TO GROUP BY strategy, verdict ORDER BY strategy, verdict;\" 2>&1; echo; echo 'WHICH CHECK FAILED, AND HOW OFTEN:'; sqlite3 -header -column data/derived_store.db \"SELECT strategy, check_name, verdict, COUNT(*) n, ROUND(MIN(value),2) lo, ROUND(MAX(value),2) hi FROM plan_check WHERE ts_epoch >= $ET_FROM AND ts_epoch < $ET_TO GROUP BY strategy, check_name, verdict ORDER BY strategy, check_name, verdict;\" 2>&1; echo ok" $SC
    pause
}

# DECISIONS NOW: enter on / exit on, the live snapshot   (one/all/some)
# r170 (2026-08-28). Operator: "I need a reader outfitted in devtools and have
# query.py snapshot active trade decisions 'enter on' and 'exit on' for active
# plans." The FORMATTER LIVES ON THE BOX (otv4 query.py v4.2 --decisions) so
# this reader and a shell on the box always show the same thing; this item is
# fleet transport only. ENTER ON = the newest plan_tick row per strategy (the
# PREPARED trade and what it waits on, or the fault); EXIT ON = the newest
# <Strategy>/manage row per open position ("if this or this, out"); rows older
# than 5 minutes are flagged STALE by the box itself.
mi_sensor_decisions_now() {
    echo; echo "  Source: on-box query.py --decisions (plan_tick incl. /manage rows)"
    echo "  What every plan would do on the NEXT tick, as of the last one."
    echo "  ⚠️ A plan is not a trade: HOLD 'PREPARED' means armed, not filled."
    SC=$(ask_scope)
    $PY fleet.py run "cd $INSTALL_DIR; python query.py --decisions 2>&1; echo ok" $SC
    pause
}

# Plan ledger: intent and its outcome    (one/all/some)
mi_sensor_stop_forensics() {
    # 🔴 dtp-r274 — EVERY butterfly loss over 08-31..09-04 is a PREMIUM STOP:
    # stop_24/25/26%, n=13, -$2,393.50, matching the 13 losers to the dollar.
    # It has never lost to the market, only to its own stop, at a 16-26 minute
    # hold — while its winners run to hard_close at 289 minutes for +$2,751.
    # ⚠️ THAT IS NOT AUTOMATICALLY A DEFECT. A pin butterfly is worth little
    # mid-session by construction, so a -25% mark at minute 17 measures elapsed
    # time rather than the thesis — but a stopped fly might equally have
    # expired worthless. MFE decides which.
    echo
    echo "  Stop forensics — for every stopped-out trade, the BEST mark it"
    echo "  ever reached. MFE above entry means it was working when it was cut."
    echo "  Survivors are printed alongside, because a stopped trade's MFE"
    echo "  means nothing without knowing what a winner's looked like."
    echo "  Reads the S3 warehouse; boxes stay off."
    read -rp "  START (YYYY-MM-DD): " D1
    read -rp "  END   (ENTER = same day): " D2
    read -rp "  Strategy (ENTER = RunawayContinuation): " ST
    [ -z "$ST" ] && ST="RunawayContinuation"          # v1.81 (r544): the GEX fly is removed
    [ -z "$D2" ] && D2="$D1"
    ARGS=""
    [ -n "$D1" ] && ARGS="--from $D1 --to $D2"
    [ -n "$ST" ] && ARGS="$ARGS --strat $ST"
    $PY tests/screen_bfly_stop.py $ARGS
    pause
}

mi_sensor_plan_gates() {
    # 🔴 dtp-r270 — THE HALF `gate_disposition` CANNOT SHOW. That table records
    # only the rung that REFUSED, so the fit report's "where the refusals land"
    # is a ranking AMONG refusals and not a failure RATE. On 2026-09-03
    # `geometry` was 41% of the sweep's refusals AND passed 761/761 on QQQ.
    # `plan_check` carries both arms and r126b already pushes it to S3, so this
    # runs with the FLEET DOWN.
    echo
    echo "  Plan gates — every rung, PASS and FAIL, per strategy."
    echo "  Reads the S3 warehouse; boxes stay off."
    echo "  ⚠️ A rung at 100% FAIL is a BLOCKER. A rung that never fails is"
    echo "     not evidence of anything — it is a gate the tape never tested."
    echo "  ⚠️ Sessions before 2026-09-05 predate r230-r234: this says what"
    echo "     blocked a strategy THEN, not whether it fires now."
    read -rp "  START (YYYY-MM-DD): " D1
    read -rp "  END   (ENTER = same day): " D2
    read -rp "  One strategy only (ENTER = all): " ST
    read -rp "  One symbol only   (ENTER = all): " SY
    [ -z "$D2" ] && D2="$D1"
    ARGS=""
    [ -n "$D1" ] && ARGS="--from $D1 --to $D2"
    [ -n "$ST" ] && ARGS="$ARGS --strat $ST"
    [ -n "$SY" ] && ARGS="$ARGS --sym $SY"
    $PY tests/screen_plan_gates.py $ARGS
    pause
}

mi_sensor_plan_ledger() {
    echo; echo "  Source: derived_store.db -> plan_ledger"
    echo "  Plans are INTENT. A plan can produce no trade at all, or two."
    echo "  WIPED_BY_RESTART is its own category - the cost of deploying"
    echo "  mid-session, which cost four boxes their setups on 2026-08-21."
    read -rp "  Date (YYYY-MM-DD, blank = today): " d
    [ -z "$d" ] && d=$(TZ=America/New_York date +%F)
    _et_bounds "$d" || { pause; return 0; }
    SC=$(ask_scope)
    $PY fleet.py run "cd $INSTALL_DIR; sqlite3 -header -column data/derived_store.db \"SELECT strategy, state, COALESCE(terminal_reason,'(live)') AS reason, COUNT(*) AS n FROM plan_ledger WHERE created_ts >= $ET_FROM AND created_ts < $ET_TO GROUP BY strategy, state, reason ORDER BY n DESC;\" 2>&1; echo ok" $SC
    pause
}

# Exit counterfactual: would a flow exit have beaten the stop?
mi_sensor_exit_counterfactual() {
    echo; echo "  Source: derived_store.db -> exit_counterfactual"
    echo "  RECORDS ONLY - the mechanical stop is untouched. bos_exit measured"
    echo "  34% / -\$7,085 against the trail's 96% / +\$30,696, so this idea"
    echo "  gets MEASURED before it is trusted."
    SC=$(ask_scope)
    $PY fleet.py run "cd $INSTALL_DIR; sqlite3 -header -column data/derived_store.db \"SELECT trade_id, strategy, reason, COUNT(*) AS evals, MAX(threat) AS peak_threat, MAX(would_fire) AS would_have FROM exit_counterfactual GROUP BY trade_id, strategy, reason ORDER BY peak_threat DESC LIMIT 25;\" 2>&1; echo ok" $SC
    pause
}

# Fire snapshot: the derived vector at entry
mi_sensor_fire_snapshot() {
    echo; echo "  Source: derived_store.db -> fire_snapshot (joins trades on trade_id)"
    echo "  Everything derived at the INSTANT a trade fired. Pre-r61 trades"
    echo "  have no row - that is honest, they genuinely had none."
    SC=$(ask_scope)
    $PY fleet.py run "cd $INSTALL_DIR; sqlite3 data/derived_store.db \"SELECT trade_id, datetime(fired_ts,'unixepoch') AS fired_utc, substr(payload,1,160) FROM fire_snapshot ORDER BY fired_ts DESC LIMIT 10;\" 2>&1; echo ok" $SC
    pause
}

# Surface: charm / vanna / GEX through the session
mi_sensor_surface() {
    echo; echo "  Source: derived_store.db -> surface_series"
    echo "  CHARM = dDelta/dt, VANNA = dDelta/dVol. Neither was computable"
    echo "  before the greeks series existed - chain_marks overwrote one row"
    echo "  per symbol, so there was no series to difference."
    SC=$(ask_scope)
    $PY fleet.py run "cd $INSTALL_DIR; sqlite3 -header -column data/derived_store.db \"SELECT strike, ROUND(AVG(charm),4) AS charm, ROUND(AVG(vanna),4) AS vanna, ROUND(MAX(gex)/1e6,2) AS gex_m, COUNT(*) AS n FROM surface_series WHERE ts_epoch > strftime('%s','now','-1 day') GROUP BY strike ORDER BY n DESC LIMIT 20;\" 2>&1; echo ok" $SC
    pause
}

# Indicators: ADX / ATR / VWAP series
mi_sensor_indicators() {
    echo; echo "  Source: derived_store.db -> indicator_series"
    echo "  ⚠️ THE ADX WOBBLE QUESTION. Friday's logs showed ADX swinging"
    echo "  16 -> 48 on the same symbols. Some real, some possibly window"
    echo "  artifact - and adx_at_entry is a column on every trade while"
    echo "  CONT_BREAKOUT_MIN_ADX is a live gate. This is how you tell."
    SC=$(ask_scope)
    $PY fleet.py run "cd $INSTALL_DIR; sqlite3 -header -column data/derived_store.db \"SELECT interval, COUNT(*) AS n, ROUND(MIN(adx),1) AS adx_lo, ROUND(MAX(adx),1) AS adx_hi, ROUND(AVG(adx),1) AS adx_avg, ROUND(AVG(vwap),2) AS vwap FROM indicator_series WHERE ts_epoch > strftime('%s','now','-1 day') GROUP BY interval;\" 2>&1; echo ok" $SC
    pause
}

# Forks: built vs rejected, WITH the reason
mi_sensor_forks() {
    echo; echo "  Source: derived_store.db -> fork_series"
    echo "  Six named reject reasons exist and none of them used to reach a"
    echo "  log - 'rails=absent' was ONE message covering six problems, which"
    echo "  is why the r59 diagnosis took two wrong turns."
    SC=$(ask_scope)
    $PY fleet.py run "cd $INSTALL_DIR; sqlite3 -header -column data/derived_store.db \"SELECT interval, CASE built WHEN 1 THEN 'BUILT' ELSE COALESCE(reject_reason,'?') END AS outcome, COUNT(*) AS n, ROUND(AVG(containment),3) AS contain FROM fork_series WHERE ts_epoch > strftime('%s','now','-1 day') GROUP BY interval, outcome ORDER BY n DESC;\" 2>&1; echo ok" $SC
    pause
}

# Levels: touch counts and retirements
mi_sensor_levels() {
    echo; echo "  Source: derived_store.db -> level_ledger"
    echo "  A touch is a HOLD; a close through RETIRES the level. Bodies"
    echo "  decide, wicks test."
    SC=$(ask_scope)
    $PY fleet.py run "cd $INSTALL_DIR; sqlite3 -header -column data/derived_store.db \"SELECT provenance, kind, COUNT(*) AS levels, SUM(touch_count) AS touches, SUM(CASE WHEN retired_ts IS NULL THEN 0 ELSE 1 END) AS retired FROM level_ledger GROUP BY provenance, kind ORDER BY touches DESC;\" 2>&1; echo ok" $SC
    pause
}

# Order flow: aggression and depth from the tape
mi_sensor_order_flow() {
    echo; echo "  Source: feed_store.db -> prints / quote_series"
    echo "  aggressor_side is buy vs sell INITIATED. bid_size/ask_size is depth"
    echo "  at the touch - the signal FRC.1 needed and never had."
    SC=$(ask_scope)
    $PY fleet.py run "cd $INSTALL_DIR; sqlite3 -header -column data/feed_store.db \"SELECT COALESCE(aggressor_side,'(untagged)') AS side, COUNT(*) AS prints, ROUND(SUM(size)) AS volume FROM prints WHERE ts_epoch > strftime('%s','now','-1 day') GROUP BY side;\" 2>&1; sqlite3 -header -column data/feed_store.db \"SELECT COUNT(*) AS quote_rows, ROUND(AVG(bid_size)) AS avg_bid_sz, ROUND(AVG(ask_size)) AS avg_ask_sz FROM quote_series WHERE ts_epoch > strftime('%s','now','-1 day');\" 2>&1; echo ok" $SC
    pause
}

# Land a tarball from /home/ubuntu
mi_land_tarball() {
    # r278 — THE UNIVERSAL DEPLOY. Nine of its ten stages live in
    # tools/land.sh (r235) and the tenth — executing the declared checks —
    # was added there, not here. This item is a call, deliberately.
    # ⚠️ IT PROMPTS WHEN MORE THAN ONE ARCHIVE IS PRESENT rather than taking
    # the newest, because picking silently is how the wrong one gets landed
    # and the other gets deleted.
    echo; bash tools/deploy.sh; pause
}

# Land a tarball — DRY RUN
