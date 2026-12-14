#!/usr/bin/env bash
# day_trader_pro/tools/land.sh — v1.22
# v1.22 (2026-12-13) — dtp r611 / CHK.9 (REC-20261127-8, the operator's yes 2026-12-08). EVERY PYTHON THE LANDER RUNS IS
#   THE CONTROL VENV, WHATEVER SHELL STARTED IT. Every CHECK, the FILE/WRITE map generators, check_shell_parses and
#   check_land_discipline ran as bare `python3`, which a login shell resolves to day_trader_pro/venv (~/.bashrc sources
#   its activate) and a non-login shell to /usr/bin/python3 (no numpy / pytz / tzdata): the same tree measured 4 red under
#   the venv and 77 red under /usr/bin/python3, so a land from a non-login shell went red on environment, not content,
#   and the land command carried a PATH=venv prefix as the mitigation. Now LAND_PY=/home/ubuntu/day_trader_pro/venv/bin/python
#   (a fixed path, never a knob) runs all four; when it is not executable the land is REFUSED before anything is
#   extracted ("THE LAND INTERPRETER IS MISSING") - never a silent fall back to python3. The re-run hint names it too.
#   Gate tests/check_land_sh.py v1.17 VP1-VP4 (a CHECK that fails unless it runs in the venv lands with /usr/bin first on
#   PATH; the maps and both tools run under it; a missing interpreter refuses; the v1.21 bare python3 restored is red).
# v1.21 (2026-11-28) — dtp r594 / LAND.14 (mirrors OTV5 land.sh v5.6, r169). STAGING IS REMOVED ONLY WHEN IT IS A STAGING DIRECTORY, THE LANDER REFUSES TO RUN FROM INSIDE A CHECKOUT, AND GIT'S
#   LOCAL ENVIRONMENT IS CLEARED (CTL-0004, the operator's yes 2026-11-28). Measured in a sandbox (CTL-0004 harness): run
#   from a checkout the re-exec set STAGE=/tmp and, with a /tmp/<half>/land.spec present, the success path ran
#   `rm -rf /tmp`; an archive extracted straight into /tmp or into $HOME removed /tmp or $HOME the same way; an inherited
#   GIT_INDEX_FILE (a git hook exports it) committed and PUSHED a tree holding only the payload and the ledger. Now
#   (1) the dead re-exec and its fixed shared path /tmp/.land_running.sh are gone, and a STAGE inside a git work tree is
#   REFUSED ("run the archive's root land.sh via dtp tools/deploy.sh"); (LAND_STAGE is already honoured since v1.17) (3) the final cleanup removes STAGE only
#   when _stage_removable says it is one: realpath non-empty and none of /, /tmp, $TMPDIR, $HOME, /home; strictly under
#   /tmp or $TMPDIR; not inside a git work tree; every top-level entry land.sh or a directory carrying land.spec - else
#   "staging left at X" and the land still exits 0 (it has pushed); (4) `unset $(git rev-parse --local-env-vars)` at the
#   top (GIT_DIR, GIT_WORK_TREE, GIT_INDEX_FILE, GIT_OBJECT_DIRECTORY, GIT_COMMON_DIR ...; auth variables such as
#   GIT_SSH_COMMAND / GIT_ASKPASS are not in git's list and are kept). The deploy.sh path (/tmp/land.XXXXXX, the archive's
#   root lander) behaves exactly as before. Gate tests/check_land_sh.py v1.16 RX1-RX10.
# v1.20 (2026-11-14) — dtp r560 / LAND.11. A CHECK CAN NO LONGER EAT THE CHECKS LISTED AFTER IT, AND A COUNT THAT
#   DOES NOT MATCH REFUSES THE LAND. At v1.19 the CHECK loop read the spec's CHECK lines on stdin and every CHECK
#   inherited that stdin, so a CHECK that reads stdin swallowed the remaining lines and the loop ended early with no
#   message: tests/check_ssh_budget.py does (measured: 3 lines piped in, 0 left after it), and r559 declared 7 CHECKs
#   and ran 4. Now (1) the loop reads the spec on fd 3, (2) each CHECK runs with stdin from /dev/null, and (3) after
#   the loop the number of CHECKs that ran must equal the number the spec declares, or the land is REFUSED as
#   CHECK COUNT MISMATCH (fail closed: any future way of losing a CHECK is caught by the count, not by its cause).
#   Gate: tests/check_land_sh.py SK1/SK1b/SK2 (a first CHECK that drains stdin; the second must still run; a
#   lander with the old loop is refused by the count). The operator's yes, 2026-11-14.
# v1.19 (2026-11-08) — dtp r532 / OTV4DEP.1. DEL RUNS BEFORE THE CHECKS. At v1.18 the DEL block ran after the
#   CHECK loop, so a delivery that removes a file ran its CHECKs with that file still on disk: r532's gate
#   check_no_otv4_deps refused its own land on tools/build_level_history.py, the file the same spec deletes, and
#   the general case is worse, a CHECK passing on an import of a module the delivery removes. The block is moved,
#   unchanged, to just before the CHECK loop, mirroring OTV5 land.sh v5.3 (r76 / RETIRE.1); a DEL of a file that is
#   not present still refuses the land. ONE CONSEQUENCE, HANDLED: a refusal after the move can leave a DEL'd file
#   removed and staged, so die()'s discard-the-payload recipe now lists the DEL targets too (they are in HEAD, so
#   its per-path loop restores them). Nothing else in the lander changes. Gate tests/check_land_del_order.py.
# v1.18 (2026-10-24) — dtp r502 / OPS.19. THE RESOLVER NAMES EVERY CHECKOUT THAT
#   MATCHES AND REFUSES AN AMBIGUOUS ONE. It took the FIRST `$HOME/*/` checkout
#   carrying all the REPO markers, in glob order, so a second clone of a tree
#   with the same files (OTV5 is seeded from such a tree; a scratch clone under
#   $HOME would do it) silently captured every land for the first (OPS.19; OPS.11
#   saw BASE alone stop one). Now every match is collected; two or more REFUSE
#   with both named - unless the spec says which repository it means: a new
#   `ORIGIN <owner/repo>` directive picks the candidate whose `git remote get-url
#   origin` ends in it, and a lone candidate whose origin DISAGREES with a declared
#   ORIGIN is refused too (a marker match on the wrong repository is the whole
#   hazard). ORIGIN is optional for a spec with exactly one match, so every
#   archive cut before today still lands. The operator, 2026-10-24: "this seems
#   like a quick fix".
# v1.17 (2026-09-20) — dtp r402 / LAND.6. `STAGE` honours `LAND_STAGE`, which
#   `deploy.sh` now exports. Before this the documented repo-copy fallback
#   resolved halves against `day_trader_pro/tools/` and could never land —
#   observed at otv4 r293_r2 (2026-09-07) and again at r401 (2026-09-20). The
#   default is unchanged, so a lander travelling in the tarball is unaffected.
# v1.16 (2026-09-20) — dtp r396 / SAT.3. THE UNATTENDED GUARD. `--allowedTools "Bash,..."` grants the
#   Bash TOOL and a tool-name grant DOES NOT SCOPE SHELL COMMANDS — measured
#   2026-09-20, a session holding only `Bash` was asked to `touch
#   /tmp/allowtest_marker` and the file appeared. So saturday_brief.sh's claim
#   that omitting the lander from --allowedTools made it unreachable WAS
#   FALSE: the lander is reached THROUGH Bash. Scoping (`Bash(git log:*)`)
#   does block — verified — but matches on a command-string prefix, so an
#   unattended brief would stall at 03:17 on the first shape nobody
#   anticipated. So the refusal lives in the thing being protected: an
#   exported VERTIGO_UNATTENDED=1 makes this script exit 9.
#   🔑 FOUND BY A BRIEF THIS TIMER ITSELF PRODUCED, which led with the defect.

# v1.15 (2026-09-20) — dtp r392 / LAND.10. THE PARSER STRIPPED EXACTLY ONE
#   SPACE WHILE THE FORMAT BLOCK IN THIS FILE DOCUMENTS COLUMN-ALIGNED
#   EXAMPLES — so a spec written from the documentation yielded a path of
#   "   path", and the two directives failed in OPPOSITE DIRECTIONS AGAIN:
#     POS greps with `!`, so an unresolvable path FLAGS. Fails CLOSED, loudly.
#     NEG greps WITHOUT `!` and swallows the error with 2>/dev/null, so
#         file-not-found read as "the string is absent" and THE ASSERTION
#         PASSED. Fails OPEN, silently, on every delivery.
#   🔴 A NEG IS THE ONLY THING PROVING SUPERSEDED CODE IS GONE. A vacuous one
#   certifies the removal WITHOUT LOOKING.
#   ⚠️ THIS IS THE THIRD TIME THIS FILE HAS HAD THIS EXACT ASYMMETRY. v1.3
#   fixed `grep -q` -> `grep -qF` after the gate failed open on one delivery
#   and closed on another; v1.14 fixed the missing `--` with the SAME two
#   outcomes; v1.15 is the same shape a third time, now in PATH RESOLUTION
#   rather than in the pattern. Their shared sentence stands: *a gate that can
#   fail in both directions is not a weak gate, it is unrelated to the thing
#   it claims to check.*
#   FIX — BOTH HALVES, because either alone leaves a hole: `_spec_rest` /
#   `_spec_path` normalise EVERY directive and the REV/DESC/REPO header fields
#   (`cut -d" " -f2-` had the same fault, and REV becomes the GENESIS row AND
#   the commit subject); AND an unresolvable POS *or* NEG path is now a
#   REFUSAL rather than a silent pass, because normalising alone would still
#   let a TYPO'd path pass a NEG in silence.
#   ⚠️ THE LITERAL IS NEVER TRIMMED, ONLY THE PATH. r390 deliberately asserted
#   on an EIGHT-SPACE-INDENTED code line so a comment quoting the old code
#   could not satisfy the NEG; a normaliser that trimmed the literal would
#   have silently re-broken that gate. Pinned by L5/L5b.
#   FOUND ON THE OTV4TEST FORK AND CONFIRMED HERE BY MEASUREMENT rather than
#   assumed from shared lineage. ⚠️ ONE DIVERGENCE WORTH RECORDING: that fork
#   carries land.sh in BOTH repos; this tree has a SINGLE copy, in dtp.
#   GATE — tests/check_land_spec_parse.py L0-L5b, BORN RED 4 of 9 at the v1.14
#   lander. It drives the REAL lander end to end with HOME REDIRECTED into a
#   scratch tree under a marker that exists in no real checkout, and L0 ABORTS
#   THE FILE if a run ever names a repo outside it — this is the script that
#   commits and pushes, and a gate that can reach the live checkout is worse
#   than no gate. ⚠️ L3 PASSES AGAINST THE OLD CODE, because a vacuous NEG
#   looks exactly like a correct one; L3b is its control and is what actually
#   discriminates.
# v1.14 (2026-09-12) — dtp r374 / LAND.10. `grep -qF --`, AND THE MISSING `--`
#   BROKE THE CONTENT GATE IN BOTH DIRECTIONS. Any POS or NEG whose text begins
#   with `-` was parsed as a grep OPTION rather than a pattern:
#     NEG -> grep exits 2, `if grep -q` is false, the gate concludes the string
#            is ABSENT, and the assertion CAN NEVER FIRE. Fails OPEN.
#     POS -> grep exits 2, `! grep -q` is true, the gate reports MISSING and
#            REFUSES a correct delivery. Fails CLOSED.
#   🔴 DEP.2'S SUCCESSOR, AND ITS SENTENCE STILL APPLIES: that row fixed
#   `grep -q` -> `grep -qF` after the gate failed open on one delivery and
#   closed on another, and recorded that *a gate that can do both is not a weak
#   gate, it is unrelated to what it claims to check*. Same defect, one token
#   further along.
#   ⚠️ `2>/dev/null` HID grep's OWN "invalid option" MESSAGE, so neither
#   direction said why — §0.5, silence turning a broken check into a plausible
#   one. The redirect stays (it also hides "no such file"), but `--` removes
#   the class rather than the symptom.
#   ⚠️ FOUND BECAUSE A REAL r374 ASSERTION BEGAN WITH `-c `, not by audit.
# v1.13 (2026-09-12) — dtp r373 / SH.2. THE LANDER SWEEPS THE TARGET REPO'S
#   SHELL, on every land, of either repo. SH.1's `bash -n` gate landed in otv4
#   and walks otv4's own root, so dtp's 15 scripts — including this file and
#   `deploy.sh`, the entire delivery mechanism — were outside every parse check.
#   Discovered like `check_land_discipline` and run with `--repo`, so one
#   implementation covers both trees; wired here rather than left to a `CHECK`
#   line because SH.1's finding was that NOTHING WAS LOOKING, and a gate an
#   author must remember to declare is a gate that gets forgotten.
#   ⚠️ FATAL: an unparseable `.sh` now refuses the land. New failure mode on
#   the path every delivery takes, and the deliberate trade against the
#   fourteen days those four scripts silently did nothing.
# v1.12 (2026-09-12) — dtp r372 / LAND.9. THE DISCARD RECIPE DID NOT WORK ON
#   ANY DELIVERY THAT ADDED A FILE, at both print sites. `git reset` unstages
#   the payload, which makes an ADDED file untracked; `git checkout -- $P` is
#   then handed a pathspec git no longer knows, exits non-zero — and the `&&`
#   chain STOPS THERE, so it restored nothing and even the modified files
#   stayed modified. REPRODUCED OUTSIDE THE HARNESS on one edit plus one new
#   file: `error: pathspec 'tests/ok.py' did not match any file(s) known to
#   git`, leaving `M thing.py` and `?? tests/` exactly as they were.
#   🔴 SO THE OPERATOR WAS HANDED A CLEANUP COMMAND THAT CLEANED NOTHING, at
#   the worst moment there is — immediately after a failed land.
#   FIX: per path. In HEAD -> `git checkout` it; not in HEAD -> the payload
#   added it, `rm -f` it. Still scoped to the payload's own file list, so
#   `handoffs/` and every other untracked file in the tree are untouched,
#   which is r360's whole point and why `git clean -fd` stays gone.
#   ⚠️ FOUND ONLY BECAUSE THE HARNESS WAS REPAIRED IN THE SAME REVISION.
#   `check_land_sh` R1d executes this recipe and asserts the tree ends clean —
#   it was guarded behind an R1c that had rotted at r360, inside a harness dead
#   since r316, so it had NEVER RUN. A dead gate does not merely stop
#   protecting: it hides the next check that rots inside it, and the live
#   defect that check would have caught.
# v1.11 (2026-09-11) — dtp r360. THE DISCARD RECIPE IS SCOPED TO THE PAYLOAD.
#   It said `git checkout -- .`, which discards EVERY dirty tracked file in the
#   repo rather than only the ones this command extracted. MEASURED COST:
#   `logs/eod_conductor.log` was git-TRACKED and every close appends to it, so
#   after any close it counted as "from the extract" and the recipe restored it
#   to its 09-03 committed version — two nights of conductor output gone, and
#   the file was later read as if it were the record. This command already
#   walks its own file list to stage by name, so it names those paths here.
#   `git clean -fd` is no longer printed: it deletes untracked files anywhere,
#   the operator inbox included, and the extract creates none that need it.
# v1.10 (2026-09-07) — dtp r321. `tools/preflight.sh` is REMOVED. r320 added it
#   without being asked; the operator had already ruled it out of scope. The
#   field-table fix below stays — that one WAS the ask.
# v1.9 (2026-09-07) — dtp r320. The spec field table was INCOMPLETE:
#   it listed REPO/BASE/REV/DESC/DEL/POS/NEG and omitted CHECK and ORDER, both
#   of which the lander enforces. A reference that documents seven of nine
#   fields is how the next author writes a spec that gets refused.
# v1.8 (2026-09-07) — dtp r316 / LAND.7. `BASE <sha>` — THE ARCHIVE DECLARES
#   WHAT IT THINKS HEAD IS, AND A MISMATCH IS REFUSED BEFORE ANYTHING IS
#   EXTRACTED. `tar` overwrites and git never merges a payload, so an archive
#   built against an old clone silently reverts every file it carries — a
#   near-miss three times now (r209, and twice on 2026-09-07). NOTHING refused
#   it: the content gate greps strings a stale file still has, the discipline
#   gate asserts a file agrees with ITSELF, and the maps regenerate after the
#   extract. Every gate was self-consistent and every gate passed.
#   🔑 It does NOT enumerate clobber types — it never looks at the files — so
#   it also catches the case a version-monotonic check cannot: a stale copy of
#   a file with no version header.
#   ⚠️ Compared AFTER the pull; a missing BASE is REFUSED, not skipped.
# v1.7 (2026-09-06) — dtp r309 / LAND.5. A PROGRESS BAR OVER THE SLOW STRETCH.
#   Operator: "this part always takes a long time — can we add a clever progress
#   bar?" 🔑 IT COUNTS REAL STAGES RATHER THAN ESTIMATING TIME: the CHECK count
#   is read from the spec before anything slow runs, plus a fixed tail. A
#   timer-based bar would be inventing a number, and this repo has spent a day
#   removing things that report confidence they do not have.
#   ⚠️ IT NAMES THE STAGE — a bar says it is alive, the label says WHICH check
#   is slow, which is the part worth knowing on a phone.
#   ⚠️ NOT A TTY -> SILENT, or the escape codes land in a log; and the line is
#   cleared before every durable line so nothing printed is overwritten.
# v1.6 (2026-09-05) — dtp r298 / LAND.4. 🔴 `DEL` RAN AFTER THE MAPS WERE
#   REGENERATED, SO EVERY DELETION SHIPPED A STALE FILE_MAP. v1.4 put the
#   removal in the staging block, which sits BELOW `gen_file_map.py`. Landing
#   otv4 r278 — which deletes `tests/check_no_regime.py` — the map was rebuilt
#   while the file still existed, the file was then removed, and the repo's own
#   PRE-COMMIT hook regenerated, found drift and refused the commit. **The land
#   command's own artifact disagreed with the tree it was committing.**
#   ⚠️ AND THE SANDBOX COULD NOT SEE IT. `check_land_sh`'s fixtures are fresh
#   `git init` repos with NO pre-commit hook, so nothing regenerates after the
#   staging block and the drift never surfaces. The r269 docs purge did not
#   expose it either, because `.md` files are not in the import graph. The DEL
#   now runs BEFORE the maps, so they are generated against the tree that is
#   actually committed.
#   ⚠️ AND `die()`'s RECOVERY LINE IS FIXED HERE TOO. r293 corrected the
#   ROLLBACK message and left this one, on the reasoning that a gate refusal
#   stages nothing. A COMMIT failure stages everything — which is what r278
#   hit — so this line needed the unstage as much as the other did.
# v1.5 (2026-09-05) — dtp r293 / LAND.3. 🔴 A ROLLED-BACK HALF SAID "the files
#   are still in the tree, uncommitted" — TRUE, AND MISLEADING. `reset --soft`
#   leaves the payload STAGED, and the habitual cleanup `git checkout -- .`
#   copies the INDEX into the working tree, restoring exactly what it was meant
#   to discard. Observed on a real retry 2026-09-05: the tree read clean, the
#   files were still there, and the next land appended a SECOND GENESIS row for
#   the same revision — caught only by `check_land_discipline`'s duplicate-row
#   check. The message now says STAGED and prints a command that unstages
#   FIRST. ⚠️ The rollback itself is unchanged and stays `--soft`, so an
#   unrelated file the operator had mid-edit survives (§35): the defect was in
#   the sentence and the missing command, not in the mechanism.
# v1.4 (2026-09-05) — dtp r291. `DEL <path>` — A DELIVERY CAN REMOVE A FILE.
#   A payload only ever ADDED or overwrote, so retiring a document meant the
#   operator deleting it by hand after the land: outside the gate, outside the
#   commit, and outside the GENESIS row that is supposed to describe what the
#   revision did. otv4 r269 needed to remove eight spent thread contracts and
#   had nowhere to say so. One path per directive, never a glob, and a target
#   that is already absent is a REFUSAL rather than a no-op — a spec describing
#   a repo that does not exist must not land quietly.
# v1.3 (2026-09-05) — dtp r289 / DEP.2. POS/NEG MATCH AS FIXED STRINGS. See the
#   block in the spec-format header: `grep -q` is a BRE, and it graded two
#   deliveries wrongly in one day — `**r247**` degenerated to `r24` and PASSED
#   against a file with no such row, and `[ "$GO" = "y" ]` read as a character
#   class and REFUSED a correct one. One failed open, one failed closed.
# v1.2 (2026-09-05) — dtp r279. ALL HALVES LAND, OR NONE REACH ORIGIN.
#   Operator, 2026-09-05: "make sure all will land or none."
#
#   🔴 THE FAILURE HE IS CLOSING, OBSERVED RATHER THAN IMAGINED. Landing
#   r277_r2 before r276_r2 in the sandbox: the dtp half passed its gate,
#   committed AND PUSHED, and only then did the otv4 half's gate correctly
#   refuse on a GENESIS row r276 had not yet written. Origin ended up holding
#   the code with no backlog entry — a half delivery, on the shared truth the
#   fleet pulls from — and re-running it then died at `git commit` with nothing
#   left to stage. v1.1 landed halves sequentially and stopped at the first
#   failure, which is one-at-a-time, not all-or-nothing.
#
#   🔑 WHY A PRE-FLIGHT OF EVERY GATE WOULD NOT HAVE WORKED, and this is the
#   whole design. The obvious fix is "verify every half before landing any" —
#   and it is WRONG here, because a half is ALLOWED to gate on an artifact an
#   EARLIER half produces. r277_r2's otv4 half asserts a GENESIS row that
#   r276_r2's otv4 land appends. Pre-flighting it before r276 landed would fail
#   a gate that is not actually failing. The dependency is real and the ordering
#   exists to serve it.
#
#   🔑 SO THE SPLIT IS COMMIT vs PUSH, WHICH IS WHERE THE IRREVERSIBILITY
#   ACTUALLY SITS. Phase 1 verifies and commits each half LOCALLY, in order, so
#   a later half still sees an earlier half's landed files. Nothing is pushed.
#   Phase 2 pushes every repo, and only runs if EVERY half reached a commit.
#   A failure anywhere in phase 1 rolls every repo this run committed to back
#   to the SHA it was on before the run started — so ORIGIN NEVER SEES A
#   PARTIAL DELIVERY, which is the property that matters when fifteen boxes
#   pull from it.
#
#   ⚠️ THE ROLLBACK IS `reset --soft`, NOT `--hard`, AND THAT IS DELIBERATE.
#   A hard reset would also revert an unrelated tracked file the operator had
#   edited — the exact reason §35 already refuses a blind `git checkout -- .`
#   on a failed gate. Soft moves HEAD back and leaves the tree, so a rolled-back
#   half looks EXACTLY like a half that failed its gate today: files present,
#   uncommitted, recovery printed. Nothing of his is destroyed to tidy up after
#   a delivery of mine.
#
#   ⚠️ AND THE HONEST LIMIT IS STATED RATHER THAN PAPERED OVER. Phase 2 pushes
#   to two independent remotes; that is not a transaction and cannot be made
#   one. What it CAN be is ordered last, back to back, with nothing between
#   them but network — and if one push fails the report names exactly which
#   repo is ahead of its remote and the one command that fixes it. A rolled-back
#   push is not attempted: reverting something already on origin is a decision
#   for a human, not a cleanup step.
# v1.1 (2026-09-05) — dtp r278. THREE GAPS BETWEEN WHAT THIS DID AND WHAT THE
#   OPERATOR ASKED A DEPLOY TO DO, plus the menu item LAND.1 refused and he has
#   now asked for. His list, 2026-09-05: unpack, stage, verify the write map,
#   the file map, the file versions, the changelog and the Genesis append,
#   "any smoke tests or canaries are verified", then commit and clean up.
#   v1.0 already did all of that EXCEPT the checks — so this adds the one
#   missing stage rather than rebuilding the nine that worked.
#
#   🔴 (1) IT RAN NO CHECKERS. The content gate greps for a distinctive line;
#   it never EXECUTES anything. That is precisely the r201 shape WA §0.6 names:
#   the gate asserted a function existed and that the file parsed, and both were
#   true of the broken version. `CHECK <path>` directives now RUN in the repo
#   and must exit 0.
#   ⚠️ AND A HALF THAT SHIPS CODE AND DECLARES NO CHECK IS REFUSED — detected,
#   not assumed: if the payload carries a `.py` outside `docs/` and the spec
#   names no check, nothing was executed and the delivery says so by failing.
#   A docs-only half legitimately has nothing to run and reports that out loud
#   rather than passing silently, because "not applicable" and "passed" must
#   never look alike (the CV.1 failure, and r183's own SKIP idiom).
#
#   🔴 (2) `git add -A` STAGED WHATEVER WAS IN THE TREE. The operator's own
#   standing rule is the opposite — "NEVER git add -A; stage shipped files by
#   name" — written after a stray `fit_report.py` was pushed off main. WA §33's
#   sketch of the land order says `git add -A`, so two documents disagreed and
#   the looser one was the one in the code. Now every path is named: the
#   payload's own file list, plus the two regenerated maps and the GENESIS row
#   when the repo has them. An unrelated local edit is no longer swept into a
#   delivery commit.
#
#   🔴 (3) THE ARCHIVE IT DELETED WAS A GUESS. `ls "$HOME"/*_r*.tar* | head -1`
#   takes the first glob match, and the operator routinely has two pending — on
#   2026-09-05 he had r276 and r277 in `/home/ubuntu` at once. The cleanup then
#   `rm -f`s that guess. `LAND_ARCHIVE` is now honoured and `tools/deploy.sh`
#   sets it to the file it actually extracted; without it, an AMBIGUOUS glob
#   deletes NOTHING and says so. Untidy is recoverable; deleting the wrong
#   tarball is not (r206: a derived figure must name the layer it came from).
#
#   ⚠️ NEW OPTIONAL DIRECTIVE `ORDER <n>` sorts the halves when `deploy.sh`
#   discovers them, so a two-repo delivery whose second half cites the first
#   cannot land backwards. Default 50; ties break on name.
# v1.0 (2026-09-01) — otv4 r207 / dtp r235. THE LANDER, GENERIC AND MULTI-REPO.
#   Operator, 2026-09-01: "why don't you package your land script as a generic
#   in the tarball & keep calling it every time we land a new update... we can
#   absolutely ship multi-repo file uploads in the same tarball with different
#   land commands."
#
#   🔴 WHY IT EXISTS. The same deploy was hand-built three times in one session
#   and hand-built wrong twice, both times on TRANSPORT rather than logic: one
#   carried `cd "$R" || exit 0` and CLOSED THE OPERATOR'S SHELL when the path
#   guess was wrong, the next was 4,400 characters and the mobile paste
#   truncated it mid-string at a `>` continuation prompt. WORKING_AGREEMENT §1
#   already said what to do — "if logic needs more than one line, write it as a
#   file, have the user download/stage it, and run it as a script" — and §13
#   says check whether the menu already does it before writing a one-off. A
#   deploy retyped every session is the definition of a one-off.
#
#   🔑 IT LIVES IN day_trader_pro, FOR THE REASON r183 ALREADY GAVE. Control is
#   always present, and one implementation beats two that drift. It also means
#   an otv4 archive can never overwrite the script that is extracting it —
#   bash reads a script incrementally by byte offset, so a delivery that
#   replaced its own running lander would execute garbage from wherever the
#   interpreter had reached. The staging copy in /tmp is what actually runs, so
#   even a dtp delivery that updates this file is safe.
#
# ⚠️ THE SPEC NEVER ENTERS A REPO. Each half of the archive carries its own
#   `land.spec` — the per-delivery content gate, which cannot be generic
#   because the only auto-derivable assertion is "the version moved", and that
#   is precisely the header-bump-with-no-edit the gate exists to catch. The
#   spec sits in the STAGING directory beside the payload and is never copied
#   in, so §27's "the archive carries no MANIFEST or scaffolding" holds by
#   construction rather than by a cleanup step someone has to remember.
#
# ⚠️ NO `exit` HAZARD FOR THE OPERATOR. This is run as `bash land.sh`, a child
#   process. Even so, nothing here assumes an interactive shell.
#
# Usage:
#   mkdir -p /tmp/land && tar xf "$HOME"/<archive>.tar* -C /tmp/land
#   bash /tmp/land/land.sh dtp otv4        # land both, in that order
#   bash /tmp/land/land.sh otv4            # or one at a time
#
# Spec format (one directive per line, `|` separates fields):
#   REPO   <marker-file> <marker-file>     files that identify the target repo
#   ORIGIN <owner/repo>                     (v1.18) the repository those files belong to - required when two
#                                           checkouts under $HOME carry the markers; checked whenever present
#   BASE   <sha>                            commit the payload was built against (v1.8)
#   REV    r207                             revision id, for GENESIS + the gate
#   DESC   <one line>                       GENESIS row AND commit subject
#   DEL    <path>                            REMOVED from the repo (v1.4)
#   POS    <path>|<literal string>          must be present after extraction
#   NEG    <path>|<literal string>          must be ABSENT after extraction
#   CHECK  <path>                           a SCRIPT PATH, run as `$LAND_PY <p>` (v1.22: the control venv)
#   ORDER  <n>                              half sequencing within one archive
#
# 🔴 v1.3 — POS/NEG ARE FIXED STRINGS (`grep -qF`), NOT PATTERNS. They were
# `grep -q`, which is a BASIC REGULAR EXPRESSION, and the gate therefore
# passed twice on patterns it never actually matched:
#   · `POS docs/GENESIS.md|**r247**` — BRE reads `*` as "zero or more of the
#     preceding character", so `**r247**` degenerates to `r24`, and the gate
#     said PASS against a GENESIS with no r247 row in it.
#   · `NEG menu_functions.sh|[ "$GO" = "y" ]` — the brackets are a CHARACTER
#     CLASS, so it matched almost any line and REFUSED a correct delivery.
# ⚠️ ONE FAILED OPEN AND ONE FAILED CLOSED, WHICH IS THE POINT. A gate that
# can do either is not weaker in one direction, it is unrelated to the thing
# it claims to check.
# 🔑 AND THE ASSERTIONS ARE CONTENT, NOT PATTERNS, BY DESIGN — the operator's
# own rule is that a supersession check keys on a distinctive LINE from the
# real change. `**bold**`, `[brackets]`, `$vars`, `(parens)` and `.` are all
# ordinary characters in the text being asserted, so a regex engine here only
# ever misreads them. Nothing was gained by it and two deliveries were graded
# wrongly.
# ── v1.15 — ONE NORMALISER FOR EVERY DIRECTIVE (r392 / LAND.10) ──────────
# 🔴 THE PARSER STRIPPED EXACTLY ONE SPACE WHILE THE FORMAT BLOCK IN THIS FILE
# DOCUMENTS COLUMN-ALIGNED EXAMPLES. A spec written from the documentation
# ("NEG    path|literal") yielded a path of "   path", which resolves to
# nothing — and the two directives then failed in OPPOSITE DIRECTIONS:
#   · POS greps with `!`, so an unresolvable path FLAGS. Fails closed, loudly.
#   · NEG greps WITHOUT `!` and swallows the error with 2>/dev/null, so
#     file-not-found read as "the string is absent" and THE ASSERTION PASSED.
# ⚠️ A NEG IS THE ONLY THING PROVING SUPERSEDED CODE IS GONE. A vacuous one
# certifies that without looking. This is v1.3's own finding — "one failed
# open and one failed closed ... a gate that can do either is unrelated to the
# thing it claims to check" — recurring in the PARSER rather than in the
# pattern it was written about.
# 📊 MEASURED on this file before the fix: a NEG naming a non-existent path
# passed, and so did the column-aligned form. Found on the OTV4TEST fork and
# confirmed here rather than assumed (§40: on a shared lineage "ours differs"
# is a claim requiring measurement).
_spec_rest() {
  # Strip the directive keyword and ANY following whitespace.
  local r="${1#$2}"
  printf '%s' "${r#"${r%%[![:space:]]*}"}"
}
_origin_matches() {
  # v1.18 — does remote url $2 name repository $1 (owner/repo, or any path suffix)? Scheme, user@, ':' and a
  # trailing .git are ignored; the match is on a whole path component boundary.
  local want="${1%/}" url="$2"
  want="${want%.git}"
  url="${url%/}"; url="${url%.git}"
  url="${url#*://}"; url="${url#*@}"; url="${url//:/\/}"
  case "/$url" in */"$want") return 0 ;; esac
  return 1
}
_spec_path() {
  # Trim whitespace around a PATH field only.
  local v="${1#"${1%%[![:space:]]*}"}"
  printf '%s' "${v%"${v##*[![:space:]]}"}"
}
# ⚠️ AND THE LITERAL IS NEVER TRIMMED. r390 deliberately asserted on an
# EIGHT-SPACE-INDENTED code line ("        rec_stop = 0.25") precisely so the
# assertion could not be satisfied by a comment quoting the old code. Trimming
# the literal would have silently re-broken that gate.

set -u

# ── 🔴 UNATTENDED SESSIONS MAY NOT LAND (r396 / SAT.3) ────────────────────
# MEASURED 2026-09-20: `claude -p --allowedTools "Bash,..."` grants the Bash
# TOOL, and a tool-name grant DOES NOT SCOPE SHELL COMMANDS. A probe asked a
# session holding only `Bash` to `touch /tmp/allowtest_marker` and the file
# appeared. So `tools/saturday_brief.sh`s claim that omitting the lander from
# --allowedTools made it "unreachable" WAS FALSE: the lander is reached
# THROUGH Bash, and its own gate asserted `"deploy.sh" not in TOOLS`, which
# verified a string was absent from a list that never scoped anything.
# 🔑 SCOPING IS NOT THE ANSWER EITHER. `Bash(git log:*)` does block the
# unlisted command — verified — but matching is prefix-based on the command
# string, so the brief would stall at 03:17 on the first shape nobody
# anticipated, with no one awake to approve it.
# 🔑 SO THE ENFORCEMENT LIVES IN THE THING BEING PROTECTED. The unattended
# wrapper exports VERTIGO_UNATTENDED=1 and the lander REFUSES it. That holds
# however clever the caller is, it is testable, and it does not depend on
# CLI tool-scoping semantics that were misread once already.
# ⚠️ IT IS A REFUSAL, NOT A PROMPT. An unattended session cannot approve.
if [ -n "${VERTIGO_UNATTENDED:-}" ]; then
  echo "  🔴 REFUSED: VERTIGO_UNATTENDED is set — an unattended session may"
  echo "     not land. The operator approves every land (WA §38.9)."
  exit 9
fi

# 🔴 LAND.6 — `LAND_STAGE` WINS, AND THE DEFAULT IS UNCHANGED.
# This line read only the second half. `deploy.sh` documents a fallback to the
# CHECKOUT's copy of this script for an archive that carries none — but under
# that fallback `dirname $BASH_SOURCE` is `day_trader_pro/tools`, so every half
# resolved against the wrong directory and the land died with "no such half in
# the archive". THE FALLBACK COULD NOT WORK, and it was not theoretical: otv4
# r293_r2 failed exactly this way on 2026-09-07 and r401 repeated it on 09-20,
# both times because the archive omitted the lander that WA §15 requires.
# ⚠️ THE DEFAULT IS STILL THIS SCRIPT'S OWN DIRECTORY, so a lander that DID
# travel in the tarball behaves exactly as before and §15's property — a
# delivery improving the lander is exercised by the improved copy — is intact.
# ── LAND.14 — git's local environment is cleared (a hook / rebase --exec / alias exports GIT_DIR, GIT_INDEX_FILE ...;
# an inherited GIT_INDEX_FILE committed a tree holding only the payload). git's own list; auth variables are kept.
unset $(git rev-parse --local-env-vars 2>/dev/null) 2>/dev/null || true
STAGE="${LAND_STAGE:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"
# v1.1 — NAMED, NOT GUESSED. deploy.sh exports the file it actually extracted.
# Falling back to a glob is kept for a hand-run, but an ambiguous glob resolves
# to NOTHING rather than to whichever name sorts first, because the only thing
# this variable is used for is `rm -f`.
ARCHIVE="${LAND_ARCHIVE:-}"
if [ -z "$ARCHIVE" ]; then
  _n="$(ls "$HOME"/*_r*.tar* 2>/dev/null | wc -l)"
  if [ "$_n" = "1" ]; then ARCHIVE="$(ls "$HOME"/*_r*.tar* 2>/dev/null)"; fi
  AMBIGUOUS="$_n"
fi
FAILED=0
LANDED=""
declare -A PRE_SHA=()      # v1.2 — repo -> sha before this run touched it
declare -a COMMITTED=()    # v1.2 — repos this run committed to, in order

# ── LAND.14 — NEVER FROM INSIDE A CHECKOUT (the re-exec that served it is deleted) ─────────────────────────────
# Every real land runs the archive's ROOT land.sh from deploy.sh's /tmp/land.XXXXXX. Run from a repo it updates, the old
# re-exec made STAGE=/tmp, and the success path then removed /tmp (CTL-0004, scenario C). Refused, before anything runs.
if git -C "$STAGE" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "  🔴 REFUSED: the staging directory $STAGE is inside a git checkout."
  echo "     Run the archive's root land.sh via dtp tools/deploy.sh:  bash /home/ubuntu/day_trader_pro/tools/deploy.sh"
  exit 1
fi

# ── CHK.9 (v1.22) — ONE INTERPRETER FOR EVERYTHING THE LANDER RUNS ──────────────────────────────────────────────
# A fixed path, not PATH's python3: a non-login shell resolves python3 to /usr/bin/python3 (no numpy / pytz / tzdata)
# and the same tree went 4 red -> 77 red. Missing = refused here, before any extract; never a fall back.
LAND_PY=/home/ubuntu/day_trader_pro/venv/bin/python
if [ ! -x "$LAND_PY" ]; then
  echo "  🔴 REFUSED: THE LAND INTERPRETER IS MISSING ($LAND_PY is not executable)."
  echo "     Every CHECK runs under the control venv (CHK.9); rebuild it before landing. Nothing was extracted."
  exit 1
fi

# ⚠️ A FAILED GATE DOES NOT LEAVE A CLEAN WORKING TREE, and §35 already
# records that: the payload is extracted BEFORE it is verified, so a refusal
# leaves the new files in place, uncommitted. That is the safe direction — the
# alternative is a blind `git checkout -- .`, which would also discard any
# unrelated local edit. So it is REPORTED with its recovery rather than
# tidied away, because a dirty tree nobody was told about is the next
# session's mystery.
die() {
  echo "  $1"
  echo "  NOTHING WAS COMMITTED OR PUSHED. Archive and staging kept in $HOME."
  if [ -n "${repo:-}" ] && [ -d "${repo:-}/.git" ]; then
    local n; n="$(cd "$repo" && git status --porcelain | wc -l)"
    if [ "$n" != "0" ]; then
      echo "  ⚠️ $repo has $n uncommitted file(s) — SOME MAY NOT BE FROM THE EXTRACT."
      # 🔴 v1.6 — `git reset HEAD --` FIRST, AND THE OMISSION WAS MEASURED.
      # I decided at r293 that this line was safe because a CONTENT-GATE
      # refusal stages nothing. **A COMMIT failure does** — the payload is
      # staged by then — and that is exactly what the r278 land hit. Without
      # the unstage, `git checkout -- .` copies the INDEX back into the tree
      # and restores what the operator meant to discard.
      # 🔴 r360 — THE RECIPE IS SCOPED TO THE PAYLOAD. It used to say
      # `git checkout -- .`, which discards EVERY dirty tracked file in the
      # repo, not only the ones this command extracted.
      # ⚠️ MEASURED COST: `logs/eod_conductor.log` was git-TRACKED and every
      # close appends to it, so after any close it counted as "from the
      # extract" and the recipe restored it to its 09-03 committed version —
      # two nights of conductor output gone, and the file was later read as if
      # it were the record.
      # 🔑 THIS COMMAND ALREADY KNOWS ITS OWN FILE LIST — it walks exactly
      # these paths to stage by name below. Naming them here costs nothing and
      # cannot reach anything else.
      # ⚠️ `git clean -fd` IS NO LONGER PRINTED: it deletes untracked files
      # anywhere in the tree, the operator inbox included, and the extract
      # creates none that need removing.
      local _pay
      _pay="$(cd "$d" 2>/dev/null && find . -type f ! -name land.spec -printf '%P ' 2>/dev/null)"
      # v1.19 — DEL now runs before the CHECKs, so a refusal can leave a DEL'd file removed and staged. Its
      # path is in HEAD, so the per-path recipe below restores it; it only has to be on the list.
      if [ -n "${spec:-}" ] && [ -f "${spec:-}" ]; then
        local _dl _dt
        while IFS= read -r _dl; do
          _dt="$(_spec_path "$(_spec_rest "$_dl" "DEL")")"
          [ -n "$_dt" ] && _pay="$_pay$_dt "
        done < <(grep '^DEL ' "$spec" 2>/dev/null || true)
      fi
      if [ -n "$_pay" ]; then
        # 🔴 r372 / LAND.9 — PER PATH, BECAUSE `git checkout` DIES ON A FILE
        # THE PAYLOAD ADDED. After the reset an ADDED file is untracked, git
        # does not know the pathspec, `checkout` exits non-zero — and the `&&`
        # chain stops there, so it restores NOTHING and even the modified
        # files stay modified. Reproduced outside the harness: a payload of one
        # edit plus one new file left `M thing.py` and `?? tests/` behind.
        # In HEAD -> restore it; not in HEAD -> the payload added it, remove
        # it. Scoped to the payload's own list, so `handoffs/` and every other
        # untracked file in the tree are untouched — LAND.2's whole point.
        echo "     To discard the PAYLOAD only:"
        echo "       cd $repo && git reset -q HEAD -- $_pay && for f in $_pay; do if git cat-file -e HEAD:\"\$f\" 2>/dev/null; then git checkout -- \"\$f\"; else rm -f \"\$f\"; fi; done"
        echo "     (anything else dirty here is NOT from the extract — check before discarding)"
      else
        echo "     Payload list unavailable; inspect with: cd $repo && git status"
      fi
    fi
  fi
  FAILED=1
}


# ── PROGRESS BAR (v1.7) ──────────────────────────────────────────────────────
# 🔑 IT COUNTS REAL STAGES, IT DOES NOT ESTIMATE TIME. Operator: "this part
# always takes a long time — can we add a clever progress bar?" The honest
# version is a COUNT, because the stage list is known before the run starts:
# every CHECK named in the spec, plus a fixed tail. A timer-based bar would be
# inventing a number, and this repo has spent a day removing things that report
# confidence they do not have.
# ⚠️ IT NAMES THE STAGE. A bar alone says it is alive; the label says WHICH
# check is slow, which is the part worth knowing on a phone.
# ⚠️ NOT A TTY -> SILENT. Under a pipe the escape codes would land in a log, and
# a bar that corrupts a transcript is worse than no bar. The line is cleared
# before every durable line, so nothing printed is ever overwritten.
_PB_TOTAL=0
_PB_DONE=0

pb_init() { _PB_TOTAL="${1:-0}"; _PB_DONE=0; }

pb_step() {
  _PB_DONE=$((_PB_DONE+1))
  [ -t 1 ] || return 0
  [ "$_PB_TOTAL" -gt 0 ] || return 0
  local pct=$(( _PB_DONE * 100 / _PB_TOTAL ))
  [ "$pct" -gt 100 ] && pct=100
  local fill=$(( pct * 24 / 100 )) bar="" i=0
  while [ "$i" -lt "$fill" ]; do bar="${bar}="; i=$((i+1)); done
  [ "$fill" -lt 24 ] && bar="${bar}>"
  while [ ${#bar} -lt 24 ]; do bar="${bar}."; done
  printf '\r  [%s] %3d%%  %-26.26s' "$bar" "$pct" "${1:-}"
}

pb_clear() { [ -t 1 ] && printf '\r%*s\r' 58 ''; return 0; }

land_one() {
  local half="$1" d="$STAGE/$half" spec="$STAGE/$half/land.spec"
  echo
  echo "=============================================================="
  echo " LANDING: $half"
  echo "=============================================================="
  [ -d "$d" ]     || { die "no such half in the archive: $half"; return 1; }
  [ -f "$spec" ]  || { die "$half carries NO land.spec — refusing. A delivery with no content gate is the one you most want stopped."; return 1; }

  local rev desc markers repo=""
  # ⚠️ `cut -d' ' -f2-` HAS THE SAME FAULT: on "REV    r392" it returns
  # "   r392", and that value becomes the GENESIS row AND the commit subject.
  rev="$(_spec_rest "$(grep '^REV' "$spec" | head -1)" "REV")"
  desc="$(_spec_rest "$(grep '^DESC' "$spec" | head -1)" "DESC")"
  markers="$(_spec_rest "$(grep '^REPO' "$spec" | head -1)" "REPO")"
  [ -n "$rev" ]     || { die "spec carries no REV"; return 1; }
  [ -n "$desc" ]    || { die "spec carries no DESC"; return 1; }
  [ -n "$markers" ] || { die "spec carries no REPO markers"; return 1; }

  # ── find the repo rather than guess the path (WORKING_AGREEMENT §3) ──────
  # v1.18 / OPS.19 — EVERY match is collected, never the first in glob order.
  local cand ok origin_declared matches=() url
  origin_declared="$(_spec_rest "$(grep '^ORIGIN' "$spec" | head -1)" "ORIGIN")"
  for cand in "$HOME"/*/; do
    [ -d "${cand}.git" ] || continue
    ok=1
    for m in $markers; do [ -f "${cand}${m}" ] || ok=0; done
    [ "$ok" = "1" ] && matches+=("${cand%/}")
  done
  if [ "${#matches[@]}" = "0" ]; then
    die "no checkout under $HOME carries all of: $markers"; return 1
  fi
  if [ -n "$origin_declared" ]; then
    # the spec names its repository: the candidate whose origin ends in it, and only that one
    local picked=() c
    for c in "${matches[@]}"; do
      url="$(git -C "$c" remote get-url origin 2>/dev/null)"
      _origin_matches "$origin_declared" "$url" && picked+=("$c")
    done
    if [ "${#picked[@]}" != "1" ]; then
      die "ORIGIN $origin_declared matches ${#picked[@]} of the ${#matches[@]} checkout(s) carrying the markers (${matches[*]}) — refusing to guess."
      return 1
    fi
    repo="${picked[0]}"
  elif [ "${#matches[@]}" != "1" ]; then
    die "AMBIGUOUS: ${#matches[@]} checkouts under $HOME carry all of [$markers]: ${matches[*]}. Add 'ORIGIN <owner/repo>' to the spec to say which (OPS.19)."
    return 1
  else
    repo="${matches[0]}"
  fi
  echo "  repo: $repo"
  echo "  rev:  $rev"

  cd "$repo" || { die "cannot cd $repo"; return 1; }

  # v1.2 — WHERE THIS REPO WAS BEFORE WE TOUCHED IT. Captured BEFORE the pull,
  # so a rollback returns it to the operator's own starting point rather than
  # to whatever origin happened to hold mid-run.
  PRE_SHA["$repo"]="$(git rev-parse HEAD 2>/dev/null)"

  # ── pull FIRST so the extract lands on true HEAD (§15) ──────────────────
  git pull --ff-only || { die "PULL FAILED — nothing extracted."; return 1; }

  # ── BASE (v1.8) — THE ARCHIVE DECLARES WHAT IT THINKS HEAD IS ───────────
  # 🔴 THE PROBLEM IT SOLVES, AND WHY THE ENUMERATED CHECKS DID NOT.
  # `tar` OVERWRITES; git never merges a payload. So an archive built against
  # an old clone silently reverts every file it carries. That has already been
  # a near-miss three times: GENESIS r209 records `docs/BACKLOG.md` about to
  # revert r207 and r208, and it was caught twice more on 2026-09-07 by a
  # human noticing a version number.
  # ⚠️ NOTHING IN THE PIPELINE REFUSED IT. The content gate greps for strings
  # the stale file still contains; `check_land_discipline` asserts a file's
  # title matches its own newest changelog entry, which a stale file does; and
  # the maps are regenerated AFTER extraction, so they document whatever
  # landed. Every gate was self-consistent and every gate passed.
  # 🔑 SO THIS DOES NOT ENUMERATE CLOBBER TYPES. The operator's framing, and it
  # is the better one: the package declares the commit it was BUILT AGAINST,
  # and the lander refuses if the repo has moved. It catches a stale clone, a
  # replayed archive, two archives cut in parallel, and — the case a
  # version-monotonic check cannot see — a stale copy of a file that carries
  # no version header at all. It never looks at the files.
  # ⚠️ COMPARED AFTER THE PULL, DELIBERATELY. Against a pre-pull HEAD a stale
  # archive would pass whenever the checkout happened to be behind too, which
  # is exactly the situation this exists for.
  # ⚠️ A MISSING `BASE` IS REFUSED, NOT SKIPPED. An absent line meaning "no
  # check" leaves every archive that forgets it silently unprotected — the
  # §36 docstring-check shape, where the gate only proved somebody wrote the
  # right words. Operator, 2026-09-07: *"I could care less if we have to
  # generate a new number to issue a correction."* Re-cut; do not warn.
  local base_declared head_now
  base_declared="$(grep -m1 '^BASE ' "$spec" | awk '{print $2}')"
  head_now="$(git rev-parse HEAD 2>/dev/null)"
  if [ -z "$base_declared" ]; then
    die "$half declares no BASE. Every half must state the commit it was built against — re-cut it. (Nothing was extracted.)"
    return 1
  fi
  # Short or full sha, either way: compare on the declared length.
  if [ "${head_now:0:${#base_declared}}" != "$base_declared" ]; then
    die "STALE ARCHIVE — $half was built against $base_declared but $repo is now at ${head_now:0:${#base_declared}}. This payload would OVERWRITE work landed since. Re-cut from a fresh clone. (Nothing was extracted.)"
    return 1
  fi
  echo "  base: $base_declared — matches HEAD"

  # ── copy the payload in, spec excluded by name ──────────────────────────
  ( cd "$d" && find . -type f ! -name land.spec -print0 \
      | tar cf - --null -T - ) | tar xf - -C "$repo" \
    || { die "EXTRACT FAILED"; return 1; }

  # ── THE CONTENT GATE: this delivery's own assertions (§15) ──────────────
  # Keyed on CONTENT, not version strings: a header bump with no real edit
  # must fail. On any flag: fail loudly, stage nothing, keep the archive.
  local g=0 f p r
  while IFS= read -r line; do
    r="$(_spec_rest "$line" "POS")"; p="${r#*|}"; f="$(_spec_path "${r%%|*}")"
    if [ ! -f "$repo/$f" ]; then
      echo "  UNRESOLVABLE POS path: '$f'"; g=1
    elif ! grep -qF -- "$p" "$repo/$f" 2>/dev/null; then
      echo "  MISSING in $f: $p"; g=1
    fi
  done < <(grep '^POS' "$spec")
  while IFS= read -r line; do
    r="$(_spec_rest "$line" "NEG")"; p="${r#*|}"; f="$(_spec_path "${r%%|*}")"
    # 🔴 THE REFUSAL IS THE FIX. Normalising alone would still let a TYPO'd
    # path pass a NEG in silence, because a path that does not exist and a
    # string that is absent produce the identical grep result. An
    # unresolvable path is now a REFUSAL for both directives, so a NEG can
    # never again certify a removal it did not look for.
    if [ ! -f "$repo/$f" ]; then
      echo "  UNRESOLVABLE NEG path: '$f' — a NEG that cannot find its file"
      echo "     proves NOTHING about whether the superseded code is gone."
      g=1
    elif grep -qF -- "$p" "$repo/$f" 2>/dev/null; then
      echo "  STILL PRESENT in $f: $p"; g=1
    fi
  done < <(grep '^NEG' "$spec")
  if [ "$g" != "0" ]; then
    die "CONTENT GATE FAILED"; return 1
  fi
  echo "  content gate: pass"

  # ⚠️ SIZED FROM THE SPEC, BEFORE ANYTHING SLOW RUNS. The CHECK count is known
  # here; the tail is fixed (maps, GENESIS, staging, commit).
  # ⚠️ `|| true`, NOT `|| echo 0`. `grep -c` PRINTS 0 AND EXITS 1 on no match,
  # so `|| echo 0` appended a SECOND zero and the arithmetic died — taking the
  # docs-only path with it. The same grep-counts-are-not-exit-codes trap the
  # fleet commands have, in a new costume.
  _nc=$(grep -c '^CHECK' "$spec" 2>/dev/null || true); _nc=${_nc:-0}
  pb_init $(( _nc + 4 ))

  # ── DEL (v1.4; v1.19 moved BEFORE the CHECKs) ───────────────────────────
  # v1.19 (r532) — a file the delivery deletes must not be on disk while the CHECKs run. At v1.18 DEL ran
  # after them, so r532's own gate (check_no_otv4_deps) refused the land on the very file it deletes, and a
  # live import of a removed module would pass every CHECK. Mirrors OTV5 land.sh v5.3 (r76 / RETIRE.1).
  # ── DEL (v1.4) — A DELIVERY CAN REMOVE A FILE ───────────────────────────
  # 🔴 UNTIL NOW IT COULD NOT. A payload only ADDS or overwrites, so retiring a
  # document meant the operator deleting it by hand afterwards — outside the
  # gate, outside the commit, and outside the record. r269 needed to remove
  # eight spent thread contracts and had nowhere to say so.
  # ⚠️ ONE PATH PER DIRECTIVE, NEVER A GLOB. A pattern here would delete
  # whatever happened to match at land time, which is the same class as the
  # `ls | head -1` archive guess v1.1 removed and the BRE gate v1.3 removed.
  # ⚠️ AND A MISSING TARGET IS A REFUSAL, NOT A NO-OP. If the file is already
  # gone the spec is describing a repo that does not exist, and landing it
  # would record a deletion that never happened.
  local deleted=0
  while IFS= read -r line; do
    local target="$(_spec_path "$(_spec_rest "$line" "DEL")")"
    [ -z "$target" ] && continue
    if [ ! -e "$repo/$target" ]; then
      die "DEL $target — not present in $repo. The spec describes a repo this is not."
      return 1
    fi
    git rm -q -- "$target" || { die "DEL $target failed"; return 1; }
    deleted=$((deleted+1))
  done < <(grep '^DEL ' "$spec" 2>/dev/null || true)
  [ "$deleted" -gt 0 ] && echo "  removed $deleted file(s) named by DEL"

  # ── THE CHECKS: EXECUTED, NOT GREPPED (v1.1) ────────────────────────────
  # WA §0.6 — "the land gate RUNS the thing and requires its output, not its
  # presence." §21 says the same one level up: a test that reads source text
  # proves nothing about runtime. Each CHECK runs with the repo as cwd, which
  # is how every checker in these trees expects to be invoked.
  local nchk=0 chk
  # v1.20 (LAND.11) — THE SPEC IS READ ON FD 3 AND EVERY CHECK GETS /dev/null ON STDIN. A CHECK that reads stdin
  # swallowed every CHECK line after it (r559: 7 declared, 4 ran, nothing said). The count guard after the loop
  # catches any other way of losing one.
  while IFS= read -r -u 3 line; do
    chk="$(_spec_rest "$line" "CHECK")"
    nchk=$((nchk+1))
    # 🔴 A CHECK MUST NOT INHERIT THIS DELIVERY'S OWN CONTROL VARIABLES, and
    # this was found by the CHECK stage biting its own delivery: r279's
    # `check_land_sh.py` itself invokes a land, that nested run inherited
    # `LAND_ARCHIVE` from the outer one, and on success its cleanup would have
    # `rm -f`d THE TARBALL CURRENTLY BEING LANDED. It surfaced as a check that
    # failed under the lander and passed by hand — the worst shape of red,
    # because it looks like a flaky test rather than a leak.
    # The general rule: a CHECK is arbitrary code and gets a clean slate of
    # everything that names this delivery.
    pb_step "$(basename "$chk")"
    if ( cd "$repo" && env -u LAND_ARCHIVE -u LAND_STAGE "$LAND_PY" "$chk" </dev/null ) >/dev/null 2>&1; then
      pb_clear
      echo "  check: $chk PASS"
    else
      pb_clear
      echo "  🔴 CHECK FAILED: $chk"
      echo "     re-run it yourself:  cd $repo && $LAND_PY $chk"
      die "A DECLARED CHECK DID NOT PASS"; return 1
    fi
  done 3< <(grep '^CHECK' "$spec")
  # 🔴 v1.20 (LAND.11) — FAIL CLOSED ON THE COUNT. Counted with the loop's own pattern, so the two cannot disagree
  # about what a CHECK line is.
  local ndecl
  ndecl=$(grep -c '^CHECK' "$spec" 2>/dev/null || true); ndecl=${ndecl:-0}
  if [ "$nchk" != "$ndecl" ]; then
    echo "  🔴 CHECK COUNT MISMATCH: the spec declares $ndecl CHECK(s) and $nchk ran — a declared CHECK was skipped"
    die "CHECK COUNT MISMATCH — $ndecl declared, $nchk ran; nothing is landed"; return 1
  fi
  [ "$nchk" != "0" ] && echo "  checks: $nchk of $ndecl declared CHECK(s) ran and passed"

  # ⚠️ A CODE HALF WITH NO CHECK IS REFUSED. Detected from the payload rather
  # than trusted to the author: if this half ships a .py outside docs/ and
  # declared nothing to run, then nothing ran, and a delivery that verified
  # nothing must not read the same as one that verified everything.
  local ncode
  ncode="$(cd "$d" && find . -name '*.py' -not -path './docs/*' | wc -l)"
  if [ "$nchk" = "0" ] && [ "$ncode" != "0" ]; then
    die "THIS HALF SHIPS $ncode .py FILE(S) AND DECLARES NO CHECK — nothing was executed. Add a CHECK line to land.spec."
    return 1
  fi
  [ "$nchk" = "0" ] && echo "  checks: NONE DECLARED (docs-only half — nothing was executed)"

  # ── generated maps regenerate INSIDE the land command (§33) ─────────────
  # Detected, not assumed: dtp carries neither, and "not applicable" must
  # never look like "passed" (the CV.1 failure).
  if [ -f "$repo/tests/gen_file_map.py" ]; then
    "$LAND_PY" tests/gen_file_map.py >/dev/null 2>&1 || { die "FILE MAP regeneration failed"; return 1; }
    pb_step "file map"; pb_clear
    echo "  file map: regenerated"
  fi
  if [ -f "$repo/tests/gen_write_map.py" ]; then
    "$LAND_PY" tests/gen_write_map.py >/dev/null 2>&1 || { die "WRITE MAP regeneration failed"; return 1; }
    pb_step "write map"; pb_clear
    echo "  write map: regenerated"
  fi

  # ── GENESIS is appended BEFORE git add, so the row ships inside the
  #    commit it describes (§35). One string becomes both.
  if [ -f "$repo/docs/GENESIS.md" ]; then
    printf '| **%s** | %s |\n' "$rev" "$desc" >> "$repo/docs/GENESIS.md"
    pb_step "GENESIS"; pb_clear
    echo "  GENESIS: appended"
  fi

  # ── and a script confirms the bookkeeping (r183) ────────────────────────
  # It verifies exactly one GENESIS row for this rev AND that it is LAST,
  # that both maps regenerate identical, that every changed source file bumped
  # its TITLE version, and that the newest dated changelog entry AGREES with
  # that title. ⚠️ It proves the BOOKKEEPING, never the edit — the content
  # gate above is what proves that. Citing this one for both would be the
  # laundered green §18 names.
  # ── SHELL SWEEP (v1.13, r373 / SH.2) ────────────────────────────────────
  # 🔴 A WHOLE LANGUAGE WAS OUTSIDE EVERY GATE, TWICE. SH.1 found it in otv4:
  # r65 wrote a changelog entry into four shell headers without the leading
  # `#`, the parenthesis in "(delivery)" was a syntax error, and because a
  # syntax error ABORTS THE PARSE those four scripts did nothing at all for
  # fourteen days on every box. The repair landed in otv4 and walked otv4's own
  # root — so day_trader_pro's 15 scripts, `land.sh` and `deploy.sh` among
  # them, stayed unswept. That is §23: fixed where it was found, neighbouring
  # tree never checked.
  # 🔑 WIRED HERE RATHER THAN DECLARED AS A `CHECK`, because a CHECK line has
  # to be remembered by the author of every future spec, and SH.1's finding was
  # not that a check failed — it was that NOTHING WAS LOOKING. Discovered the
  # same way as check_land_discipline and run against the repo being landed, so
  # both trees are covered on every land and no author can forget it.
  # ⚠️ IT IS FATAL. From r373 an unparseable `.sh` in the target repo REFUSES
  # the land. That is a new failure mode on the path every delivery takes, and
  # it is the intended trade against fourteen silent days.
  local sp=""
  for cand in "$HOME"/day_trader_pro "$HOME"/*/; do
    [ -f "${cand%/}/tools/check_shell_parses.py" ] && { sp="${cand%/}"; break; }
  done
  if [ -z "$sp" ]; then
    die "check_shell_parses.py NOT FOUND — cannot confirm the shell parses."; return 1
  fi
  "$LAND_PY" "$sp/tools/check_shell_parses.py" --repo "$repo" \
    || { die "SHELL PARSE FAILED — a .sh in $repo does not parse (see above)."; return 1; }

  local ld=""
  for cand in "$HOME"/day_trader_pro "$HOME"/*/; do
    [ -f "${cand%/}/tools/check_land_discipline.py" ] && { ld="${cand%/}"; break; }
  done
  if [ -z "$ld" ]; then
    die "check_land_discipline.py NOT FOUND — cannot confirm the bookkeeping."; return 1
  fi
  "$LAND_PY" "$ld/tools/check_land_discipline.py" --repo "$repo" --rev "$rev" \
    || { die "LAND DISCIPLINE FAILED"; return 1; }

  # ── STAGE BY NAME (v1.1) ────────────────────────────────────────────────
  # Operator's standing rule: "NEVER git add -A — stage shipped files by name",
  # written after a stray file was pushed off main. The set is the payload's
  # own file list plus the artifacts THIS command generated, and nothing else.
  local staged=0
  while IFS= read -r rel; do
    git add -- "$rel" && staged=$((staged+1))
  done < <(cd "$d" && find . -type f ! -name land.spec -printf '%P\n')

  for gen in docs/FILE_MAP.md docs/WRITE_MAP.md docs/GENESIS.md; do
    [ -f "$repo/$gen" ] && git add -- "$gen"
  done
  pb_step "staging"; pb_clear
  echo "  staged $staged payload file(s) by name"
  git commit -q -m "$rev: $desc" || { die "COMMIT FAILED"; return 1; }
  # v1.2 — COMMITTED, NOT PUSHED. Phase 2 pushes, and only if every half got
  # this far. Recording the repo and its PRE-RUN sha here is what makes the
  # rollback possible and what makes it precise: we can only undo what this
  # run did.
  COMMITTED+=("$repo")
  echo "  committed $rev locally — holding the push until every half is in"
  LANDED="$LANDED $half"
  return 0
}

if [ "$#" -eq 0 ]; then
  echo "usage: bash $0 <half> [half ...]   (halves present: $(cd "$STAGE" && ls -d */ 2>/dev/null | tr -d / | tr '\n' ' '))"
  exit 1
fi

# ── PHASE 1 — VERIFY AND COMMIT EVERY HALF, LOCALLY ────────────────────────
for half in "$@"; do
  land_one "$half" || break
done

# ── ROLLBACK — nothing reaches origin unless everything got here ───────────
# 🔑 THIS IS THE POINT OF v1.2. A half that failed leaves the others' commits
# undone, so the operator is never left reconciling a delivery that half
# happened on a remote fifteen boxes pull from.
if [ "$FAILED" != "0" ]; then
  if [ "${#COMMITTED[@]}" -gt 0 ]; then
    echo
    echo "ROLLING BACK ${#COMMITTED[@]} half/halves that had already committed —"
    echo "NOTHING WAS PUSHED, so origin is untouched."
    for r in "${COMMITTED[@]}"; do
      sha="${PRE_SHA[$r]:-}"
      if [ -n "$sha" ] && ( cd "$r" && git reset --soft "$sha" ); then
        # 🔴 v1.5 — "IN THE TREE, UNCOMMITTED" WAS TRUE AND MISLEADING. After
        # `reset --soft` the payload is still STAGED IN THE INDEX, and the
        # operator's habitual cleanup — `git checkout -- .` — copies the INDEX
        # back into the working tree, restoring exactly what he meant to
        # discard. Observed 2026-09-05: the tree read clean, the files were
        # still there, and the next attempt appended a SECOND GENESIS row for
        # the same revision. `check_land_discipline` caught the duplicate,
        # which is the only reason it was not silent.
        # ⚠️ THE ROLLBACK STAYS `--soft` — that is deliberate, so an unrelated
        # file the operator had mid-edit survives (§35). The defect was in what
        # the operator was TOLD, and in the absence of a command to act on.
        echo "  $r -> $sha (soft: the payload is STAGED, not discarded)"
        # 🔴 r360 — SCOPED HERE TOO, AND THE INDEX IS WHAT NAMES THE SCOPE.
        # The rollback is `--soft`, so the payload — and ONLY the payload — is
        # what remains STAGED. `git diff --cached --name-only` is therefore an
        # exact list of what this command put there, with nothing else in it.
        # ⚠️ The old line said `git checkout -- .`, which reaches every dirty
        # tracked file in the repo. `logs/eod_conductor.log` was tracked and
        # appended to by every close, so it was restored to a committed
        # version and two nights of conductor output were lost.
        # ⚠️ `git clean -fd` is gone: it deletes untracked files anywhere in
        # the tree, the operator inbox included.
        # 🔴 r372 / LAND.9 — SAME PER-PATH REPAIR AS THE die() RECIPE ABOVE.
        # `git checkout -- $P` fails on any path the payload ADDED, and takes
        # the whole chain down with it, so the operator ran a command that
        # cleaned nothing and said so only in git's pathspec error. This never
        # showed because the check that runs it was gated behind a sibling that
        # had rotted at r360, inside a harness dead since r316.
        echo "     re-land as-is, or discard the PAYLOAD only with:"
        echo "     cd $r && P=\$(git diff --cached --name-only) && git reset -q HEAD -- \$P && for f in \$P; do if git cat-file -e HEAD:\"\$f\" 2>/dev/null; then git checkout -- \"\$f\"; else rm -f \"\$f\"; fi; done"
      else
        # ⚠️ NAMED, NEVER SWALLOWED. A rollback that fails silently is worse
        # than no rollback, because the operator would believe origin and his
        # checkout agree when they do not.
        echo "  🔴 $r — COULD NOT ROLL BACK. It holds a commit that is NOT on"
        echo "     origin. Inspect it: cd $r && git log --oneline -3"
      fi
    done
  fi
  echo
  echo "INCOMPLETE. Archive and staging KEPT so nothing has to be re-downloaded."
  exit 1
fi

if [ -z "$LANDED" ]; then
  echo
  echo "INCOMPLETE — nothing landed."
  exit 1
fi

# ── PHASE 2 — PUSH, LAST, BACK TO BACK ─────────────────────────────────────
# ⚠️ TWO REMOTES ARE NOT A TRANSACTION and this does not pretend otherwise.
# What it can do is leave nothing but network between the pushes, and name the
# exact recovery if one of them fails.
PUSHED=""
for r in "${COMMITTED[@]}"; do
  if ( cd "$r" && git push -q ); then
    PUSHED="$PUSHED $r"
    echo "  pushed $r"
  else
    echo
    echo "🔴 PUSH FAILED for $r."
    [ -n "$PUSHED" ] && echo "   ALREADY ON ORIGIN:$PUSHED"
    echo "   This one is committed locally and ahead of its remote."
    echo "   Fix the remote, then:  cd $r && git push"
    echo "   ⚠️ NOT rolled back — reverting something already pushed is a"
    echo "      decision for you, not a cleanup step."
    echo
    echo "INCOMPLETE. Archive and staging KEPT."
    exit 1
  fi
done

echo
# ── delivery scaffolding cleans itself up (§27) ────────────────────────────
# ── LAND.14 — the staging directory is removed only when it IS one ─────────────────────────────────────────────
# realpath non-empty and none of / /tmp $TMPDIR $HOME /home; strictly under /tmp or $TMPDIR; not inside a git work
# tree; every top-level entry land.sh or a directory carrying land.spec (an extracted archive). Else it is left, named.
_stage_removable() {
  local rp h t root under=0 n=0 e
  rp="$(realpath -e -- "$1" 2>/dev/null)" || return 1
  [ -n "$rp" ] && [ -d "$rp" ] && [ ! -L "$1" ] || return 1
  h="$(realpath -m -- "${HOME:-/}" 2>/dev/null)"; t="$(realpath -m -- "${TMPDIR:-/tmp}" 2>/dev/null)"
  case "$rp" in / | /tmp | /home | "$h" | "$t") return 1 ;; esac
  for root in /tmp "$t"; do
    [ -n "$root" ] && [ "$root" != / ] || continue
    case "$rp" in "$root"/?*) under=1 ;; esac
  done
  [ "$under" = 1 ] || return 1
  git -C "$rp" rev-parse --is-inside-work-tree >/dev/null 2>&1 && return 1
  while IFS= read -r -d '' e; do
    n=$((n+1))
    if [ "${e##*/}" = land.sh ]; then [ -f "$e" ] && [ ! -L "$e" ] || return 1
    else [ -d "$e" ] && [ ! -L "$e" ] && [ -f "$e/land.spec" ] || return 1; fi
  done < <(find "$rp" -mindepth 1 -maxdepth 1 -print0 2>/dev/null)
  [ "$n" -gt 0 ]
}
_STAGE_SAID="staging removed"
if _stage_removable "$STAGE"; then
  rm -rf -- "$STAGE"
else
  _STAGE_SAID="staging LEFT at $STAGE"
  echo "  ⚠️ staging left at $STAGE — not a staging directory (strictly under /tmp or \$TMPDIR, outside any checkout,"
  echo "     holding only land.sh and <half>/land.spec dirs); the land is complete, remove it by hand if it is one"
fi
if [ -n "$ARCHIVE" ]; then
  rm -f "$ARCHIVE"
  if [ "$_STAGE_SAID" = "staging removed" ]; then echo "ALL LANDED:$LANDED — archive and staging removed."; else echo "ALL LANDED:$LANDED — archive removed; $_STAGE_SAID."; fi
else
  echo "ALL LANDED:$LANDED — $_STAGE_SAID."
  echo "⚠️ ${AMBIGUOUS:-0} tarball(s) matched in \$HOME and none was named, so"
  echo "   NOTHING was deleted. Remove the one you landed by hand."
fi
exit 0
