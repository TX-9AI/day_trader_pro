#!/usr/bin/env python3
# day_trader_pro/tests/check_land_sh.py — v1.18
# v1.18 (2026-12-24) — dtp r621 / DEPLOY.1 (REC-20261223-10). tools/deploy.sh v1.3 refuses a land from 09:15 ET to the
#   close on a trading day unless it carries --live-fault "<reason>". The D / D6 / D7 cases drive the REAL deploy.sh
#   through fixture worlds to test discovery, ordering and cleanup - not the window - so each invocation now carries
#   --live-fault "check_land_sh fixture drives deploy.sh" (outside the window it is a no-op) and the override rows go
#   to a scratch DTP_DEPLOY_WINDOW_LOG, never the live logs/. Every assertion unchanged, none dropped; the window
#   itself is tests/check_deploy_window.py DW1-DW9.
# v1.17 (2026-12-13) — dtp r611 / CHK.9 (REC-20261127-8). VP1-VP4 pin land.sh v1.22's one interpreter: VP1 a CHECK that
#   exits 3 unless it runs inside a venv lands with PATH=/usr/bin:/bin (python3 = /usr/bin/python3); VP2 no non-comment
#   line of the lander runs bare python3, and a fixture tests/gen_file_map.py records that it ran in the venv; VP3 a
#   lander whose LAND_PY is not executable REFUSES ("THE LAND INTERPRETER IS MISSING"), HEAD and the payload untouched;
#   VP4 the fixture bites: the v1.21 bare python3 restored on the CHECK line refuses VP1's world. SK1b / SK2's mutants
#   follow the CHECK line's new text. Born red on land.sh v1.21 at VP1-VP4.
# v1.16 (2026-11-28) — dtp r594 / LAND.14 (mirrors OTV5 check_land_spec_parse v5.3 L21-L30). RX1-RX10 drive CTL-0004's
#   scenarios through a COPY of the lander with every /tmp/ rewritten into a fake root (refused if a bare /tmp/ survives),
#   HOME / TMPDIR / git's global config fake, canaries in the fake /tmp and HOME: RX1 the deploy.sh shape lands and
#   removes only its staging; RX2 a run from inside a checkout is REFUSED; RX3 C (from a checkout, <tmp>/half present)
#   refused, canary kept; RX4 D (archive in /tmp) and RX5 E (archive in $HOME) land and leave the directory; RX6 F2 an
#   inherited GIT_INDEX_FILE pushes the full tree; RX7 G LAND_STAGE honoured; RX8-RX10 revert mutants turn their case
#   red. Born red on land.sh v1.20 at RX2-RX6 and RX8-RX10.
# v1.15 (2026-11-21) — dtp r571 / C2. THE HARNESS RUNS UNDER THE UNATTENDED GUARD. checker_sweep gives every checker
#   VERTIGO_UNATTENDED=1 (its scratch env, by design), so every land this file drove exited 9 and the Saturday
#   sweep carried 33 standing red IDs here for nine weeks (C2, first raised 2026-09-26), among which a real lander
#   regression would hide. _clean_env now drops VERTIGO_UNATTENDED for a SANDBOXED child only: one whose HOME is
#   handed in and resolves inside this run's temp dir (never the caller's HOME), so the lander's resolver and
#   deploy.sh's archive search see only the fixture world. A child that inherits the real HOME keeps the guard.
#   Pinned by G7/G7b/G7c (sandboxed: dropped; no HOME given: kept; the caller's own HOME given: kept). The lander's
#   own refusal (land.sh / deploy.sh exit 9) is unchanged.
# v1.14 (2026-11-14) — dtp r560 / LAND.11. SK1/SK1b/SK2 DRIVE A SPEC WHOSE FIRST CHECK DRAINS STDIN. At land.sh
#   v1.19 every CHECK inherited the loop's stdin (the spec's CHECK lines), so a CHECK that reads stdin ate the rest
#   and they were skipped silently (r559: 7 declared, 4 ran). SK1 the second CHECK still runs and the land says so;
#   SK1b the fixture bites: the same world under a lander with the v1.19 loop restored never runs the second CHECK
#   (without SK1b, SK1 could pass on a fixture that drains nothing); SK2 the v1.19 loop WITH the v1.20 count guard
#   is REFUSED as CHECK COUNT MISMATCH and HEAD does not move. Born red on land.sh v1.19 at SK1 (the second CHECK never ran), SK1b (no v1.20 text to mutate) and SK2.
# v1.13 (2026-10-25) — CHK.5. THE DEL SERIES IS DL1/DL1b/DL2/DL3, AND U1 PINS
#   THAT EVERY ID IN THIS FILE IS UNIQUE. D1, D2 and D3 each named two
#   assertions (the deploy.sh two-repo series and the r291 DEL series), so
#   "D2 failed" was ambiguous. The deploy.sh series keeps D (it is the older
#   reader of the letter, cited by A2's comment); the DEL series moves to DL.
#   U1 reads this file's own AST — every `check("<ID> ...")` call, whether or
#   not a fixture lets it run — and fails naming any id used twice: the
#   mechanism check_backlog_ids D1 provides for the ledger. It runs FIRST, beside
#   M1, so a crash later in the file cannot silence it. BORN RED on dtp 4fec59e: U1.
# v1.12 (2026-10-24) — dtp r502 / OPS.19. O1-O4 DRIVE THE RESOLVER WITH TWO
#   CHECKOUTS UNDER $HOME THAT BOTH CARRY THE MARKERS (a world the lander had
#   never been shown): O1 no ORIGIN -> REFUSED, both named, neither tree touched;
#   O2 ORIGIN naming the second repo's remote -> lands THERE and the first is
#   untouched, although glob order would have picked the first; O3 one checkout
#   whose origin DISAGREES with a declared ORIGIN -> refused; O4 one checkout and
#   no ORIGIN -> lands as before (every archive cut before v1.18 still works).
#   Born red on land.sh v1.17 at O1 (it landed into the first match) and O3.
# v1.11 (2026-09-20) — dtp r402 / LAND.6. D6/D6b DRIVE the repo-copy fallback
#   with an archive that carries no land.sh — the path deploy.sh has documented
#   since r278 and which could never work, observed failing at otv4 r293_r2
#   (2026-09-07) and again at r401 (2026-09-20). D6c/D6d pin the one case that
#   must still REFUSE: a payload shipping tools/land.sh without carrying it at
#   the archive root would be landed by the OLD lander, which is precisely what
#   WA §15 exists to prevent.
# v1.10 (2026-09-12) — dtp r374 / LAND.10. F4/F5 pin an assertion whose text
#   begins with `-`. The content gate called `grep -qF "$p"` with no `--`, so
#   such a string was parsed as a grep OPTION: a NEG then failed OPEN (grep
#   exits 2, the gate reads ABSENT, the assertion can never fire) and a POS
#   failed CLOSED (a correct delivery refused). DEP.2's successor, and its
#   sentence still applies — a gate that can do both is not a weak gate, it is
#   unrelated to what it claims to check. Found because a real r374 assertion
#   began with `-c `.
# v1.9 (2026-09-12) — dtp r373 / SH.2. SP1/SP1b/SP1c and SP2 pin the shell
#   sweep the lander gained: a payload carrying an unparseable `.sh` must
#   REFUSE the land, must NAME the file, and must move no commit — and a
#   payload whose shell parses must still land, because a sweep that refused
#   everything would satisfy the red half by itself. Driven through a real
#   land, never read out of land.sh.
#   🔴 AND R1d IS RENAMED R1e — r372 SHIPPED A DUPLICATE ID. I added a check
#   called R1d without reading that one already existed twelve lines below, so
#   "R1d failed" named two different assertions. DOC.23's finding one file
#   over: an id is the only handle a check has. ⚠️ D1, D2 and D3 are ALSO
#   duplicated here, across the DEL series and the two-repo series, and that is
#   pre-existing — filed as CHK.5 rather than renamed in the same revision that
#   is changing the lander.
# v1.8 (2026-09-12) — dtp r372 / LAND.9. THIS HARNESS HAD NOT RUN SINCE
#   2026-09-07 AND NOBODY KNEW. `land.sh` made `BASE` mandatory at r316; this
#   file was last edited at r309, the day before, and its fixture never
#   declared one — so every land it drove was refused for a missing directive
#   and the file reported 20 PASS / 26 FAIL plus a traceback, none of it about
#   what the checks were testing. Even "a clean delivery lands" failed.
#   ⚠️ IT WENT UNSEEN BECAUSE NOTHING INVOKES IT — no `land.spec` names it, so
#   it is a standalone nobody runs, which is [[SHD.5]]'s lesson applied to the
#   one gate protecting the script every delivery passes through.
#   FIXED: `_write_spec` derives BASE from the fixture repo's real HEAD at both
#   spec sites, and `_restamp_base` refreshes it for G1, which commits a hook
#   AFTER the spec is written and therefore had a genuinely stale BASE — the
#   lander was right to refuse it, so the fixture is corrected, not the check.
#   🔴 AND THE REPAIR IMMEDIATELY EARNED ITSELF TWICE. R1c was asserting a
#   `git clean -fd` recovery line that r360 DELETED, so it could never pass
#   again; and the R1d behind it — guarded by `if line:` — had therefore never
#   executed at all. Run for the first time, it found a REAL defect in the
#   recovery command the operator is handed after a failed land (see land.sh
#   v1.9). A dead gate does not merely stop protecting: it hides the next
#   check that rots inside it, and the defect that check would have caught.
#   🔑 M1/M1b are the anti-rot: the mandatory directive set is READ OUT OF
#   land.sh and compared with what the fixture writes, so the next required
#   directive reds this by name instead of quietly refusing every land.
# v1.7 (2026-09-06) — dtp r309 / LAND.5. B1 pins the progress bar's ONE
#   dangerous property: under a pipe it must emit NOTHING. Every land in this
#   project is read through `deploy.sh`'s output, and a bar that wrote escape
#   codes into that would corrupt the transcript the operator reads.
# v1.6 (2026-09-05) — dtp r298 / LAND.4. 🔴 THE FIXTURE HAD NO PRE-COMMIT HOOK,
#   SO IT COULD NOT SEE THE DEFECT IT WAS SUPPOSED TO GUARD. `_world` builds a
#   fresh `git init` repo; the real one carries a hook that re-runs
#   `check_land_discipline` at commit time. `DEL` ran AFTER the maps were
#   regenerated, so a deletion shipped a stale FILE_MAP — invisible here,
#   refused on the real repo. G1 installs the hook and G2 drives a DEL through
#   it. A fixture simpler than production passes for the wrong reason.

# v1.5 (2026-09-05) — dtp r293 / LAND.3. R1 RUNS THE RECOVERY THE ROLLBACK
#   PRINTS, on the ROLLED-BACK repo. `reset --soft` leaves the payload staged,
#   and `git checkout -- .` copies the INDEX back into the tree — so the old
#   message restored what it claimed to discard and a retry appended a second
#   GENESIS row. ⚠️ TWO WRONG DRAFTS OF THIS CASE ARE WORTH RECORDING: the
#   first failed at the CONTENT GATE, where nothing is committed or staged, so
#   the broken command worked and the case passed at HEAD; the second read
#   `die()`'s line, which belongs to the half that FAILED and never had
#   anything staged either. Only the rolled-back half reaches the defect.
# v1.4 (2026-09-05) — dtp r291. D1-D3 pin the `DEL` directive: a delivery can
#   REMOVE a file, the removal is committed with the rest, and a target that is
#   already absent is a REFUSAL. Until r291 a payload could only add or
#   overwrite, so retiring a document meant a manual `rm` after the land —
#   outside the gate, the commit and the GENESIS row.
# v1.3 (2026-09-05) — dtp r289 / DEP.2. F1-F3 PIN THAT POS/NEG MATCH AS FIXED
#   STRINGS. `grep -q` is a BASIC REGULAR EXPRESSION and it graded two
#   deliveries wrongly in one day, in OPPOSITE directions: `**r247**`
#   degenerated to `r24` and PASSED against a GENESIS with no such row (failed
#   OPEN), and `[ "$GO" = "y" ]` read as a character class and REFUSED a
#   correct delivery (failed CLOSED). A gate that can do both is not weak — it
#   is unrelated to what it claims to check.
#   ⚠️ F1/F2 DRIVE A REAL LAND rather than grepping the source for `-qF`: a
#   string check would pass against the flag sitting in a comment and prove
#   nothing, which is the same defect one level up. F3 exists because
#   loosening a check that misfires is the easy wrong fix.
# v1.2 (2026-09-05) — dtp r279. ALL OR NONE, DRIVEN AGAINST A REAL SECOND REPO.
#   A1-A1d are the cases the operator asked for after watching a real one:
#   r277_r2 landed out of order, its dtp half passed and PUSHED, and only then
#   did the otv4 half refuse — origin left holding code with no backlog entry.
#   🔑 A1 IS THE CHECK THAT CARRIES THE WEIGHT AND IT ASSERTS ON THE REMOTE,
#   not on the checkout. "The local HEAD moved back" is a weaker claim than
#   "origin never saw it", and origin is the thing fifteen boxes pull from —
#   so A1b reads the BARE REPO directly.
#   ⚠️ A1c IS THE ONE THAT WOULD CATCH A LAZY ROLLBACK. `reset --hard` would
#   pass every other case here and silently revert an unrelated tracked file
#   the operator had edited. A1c plants exactly that and requires it to survive,
#   which is §35's reason for refusing a blind `git checkout -- .` applied to
#   the undo path.
# v1.1 (2026-09-05) — dtp r278. THE THREE NEW STAGES, EACH DRIVEN BOTH WAYS.
#   C1/C1b — a declared CHECK is EXECUTED and its exit code decides. C1 lands a
#   delivery whose check passes; C1b re-runs the identical world with a check
#   that exits 1 and requires the land to be REFUSED with HEAD unmoved. A gate
#   that only ever passes is indistinguishable from one that never runs, which
#   is the r201 shape §0.6 names.
#   C2 — a half shipping a .py and declaring NO check is refused. That is the
#   case a spec author will actually hit: not a broken check, a forgotten one,
#   and "nothing was executed" must not read like "everything passed".
#   C2b — a DOCS-ONLY half with no check still lands, and says out loud that
#   nothing ran. "Not applicable" and "passed" must never look alike (r183).
#   C3 — 🔴 THE ONE THAT WOULD HAVE BEEN CAUGHT ONLY IN PRODUCTION. v1.0 ran
#   `git add -A`, against the operator's own standing rule ("NEVER git add -A;
#   stage shipped files by name", written after a stray file was pushed off
#   main). C3 plants an UNRELATED dirty file in the repo and requires the
#   delivery commit not to contain it. A test that only checked the payload
#   landed would pass against both versions.
#   C4 — an ambiguous archive glob deletes NOTHING. The cleanup `rm -f`s
#   whatever the glob matched first, and the operator routinely has two
#   tarballs pending; untidy is recoverable, deleting the wrong one is not.
#   D1-D4 — tools/deploy.sh, the thing the MENU actually invokes. Driven end to
#   end against a real tarball in a real $HOME: it finds the archive, discovers
#   both halves from their land.spec files, ORDERS them, and hands off. D2 is
#   the one worth having: a two-half delivery whose SECOND half gates on an
#   artifact the FIRST produces lands only in the right order, which is exactly
#   r277's otv4 half gating on r247's GENESIS row. D4 proves --dry commits
#   nothing, because a preview that changes the tree is not a preview.
# v1.0 (2026-09-01) — otv4 r207 / dtp r235. THE LANDER'S OWN GATE.
#
# 🔴 WHY THIS IS NOT OPTIONAL. tools/land.sh is now the only thing standing
#   between a tarball and origin, and a lander that lands a BAD delivery is
#   worse than no lander, because it carries the authority of having checked.
#   Every case below builds a throwaway world with EXACTLY ONE defect and
#   asserts the lander refuses it and leaves the repo untouched — the same
#   shape check_land_discipline's own selftest uses.
#
# ⚠️ EACH REFUSAL MUST ALSO STAGE NOTHING. "It printed an error" and "it
#   changed nothing" are different claims, and only the second is the one that
#   matters at 09:31 on a Monday. Every negative case asserts a clean tree.
#
# ⚠️ AND THE HAPPY PATH IS TESTED TOO. A gate that only ever refuses is a gate
#   nobody can distinguish from broken (§17: an alarm that has never fired is
#   one nobody knows works). P1 lands a real delivery end to end against a
#   real bare remote and asserts the commit, the push and the self-cleanup.
#
# Run: python3 tests/check_land_sh.py

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile

_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAND = os.path.join(_root, "tools", "land.sh")
DEPLOY = os.path.join(_root, "tools", "deploy.sh")
# v1.18: these cases test the lander, not the no-deploy window (tests/check_deploy_window.py), so every deploy.sh run
# carries a live-fault reason; its rows go to a scratch log.
_LF = ' --live-fault "check_land_sh fixture drives deploy.sh"'
_DW_LOG = os.path.join(tempfile.mkdtemp(prefix="check_land_sh_dw_"), "deploy_window.jsonl")

_fails = []


def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"   [{detail}]" if detail else ""))
    if not ok:
        _fails.append(name)


def _clean_env(**over):
    """Child env with this delivery's own control variables stripped.

    ⚠️ BELT AND BRACES BESIDE land.sh's `env -u`. If a future caller runs these
    cases some other way, inheriting `LAND_ARCHIVE` would point a nested land at
    the OUTER delivery's tarball and its cleanup would delete it. The case that
    caught it, C4c, failed under the lander and passed by hand — which reads as
    a flaky test and is actually a leak.
    """
    e = dict(os.environ)
    for k in ("LAND_ARCHIVE", "LAND_STAGE"):
        e.pop(k, None)
    e.update(over)
    e.setdefault("DTP_DEPLOY_WINDOW_LOG", _DW_LOG)          # v1.18
    # v1.15 (C2): the unattended guard is dropped for a SANDBOXED child only (its HOME is a fixture world under
    # this run's temp dir), so the harness runs under checker_sweep's VERTIGO_UNATTENDED=1. Anything else keeps it.
    if _sandboxed_home(over.get("HOME")):
        e.pop("VERTIGO_UNATTENDED", None)
    return e


def _sandboxed_home(home) -> bool:
    """True when `home` is a fixture HOME: given, inside this run's temp dir, and not the caller's own HOME."""
    if not home:
        return False
    real = os.path.realpath(home)
    tmp = os.path.realpath(tempfile.gettempdir())
    mine = os.path.realpath(os.environ.get("HOME") or os.path.expanduser("~"))
    return real != mine and not mine.startswith(real + os.sep) and real.startswith(tmp + os.sep)


def _run(cmd, cwd=None, env=None):
    return subprocess.run(cmd, cwd=cwd, env=env, shell=isinstance(cmd, str),
                          capture_output=True, text=True)


def _head_sha(repo):
    """The fixture repo's current short HEAD — what BASE must equal."""
    return _run("git rev-parse --short HEAD", cwd=repo).stdout.strip()


def _write_spec(path, spec_lines, repo):
    """Write a land.spec, supplying BASE from `repo` unless one is declared.

    ⚠️ A CASE THAT DELIBERATELY TESTS A BAD OR ABSENT BASE PASSES ITS OWN
    `BASE ...` LINE and this leaves it alone — the helper must not make the
    negative cases impossible to write.
    """
    lines = list(spec_lines)
    if not any(l.startswith("BASE ") for l in lines):
        lines.insert(1, f"BASE {_head_sha(repo)}")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def _restamp_base(path, repo):
    """Point an already-written spec at `repo`'s CURRENT head.

    🔴 FOR FIXTURES THAT COMMIT AFTER BUILDING THE SPEC. G1 installs a
    pre-commit hook and commits it, which moves HEAD — so the BASE captured
    when the spec was written is genuinely stale by the time the land runs, and
    the lander is RIGHT to refuse it. That is BASE working, not BASE in the
    way, so the fixture is corrected rather than the check loosened.
    """
    out = []
    for ln in open(path, encoding="utf-8").read().splitlines():
        out.append(f"BASE {_head_sha(repo)}" if ln.startswith("BASE ") else ln)
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")


def _world(tmp, spec_lines, payload="v2\n", extra=None, docs_only=False):
    """A home with one git repo, a bare remote, and a staged delivery.

    ⚠️ BUILT FROM THE LANDER'S OWN CONTRACT, not from a belief about it: the
    marker file, the spec directives and the layout are exactly what the
    usage block in tools/land.sh documents. A fixture written from the same
    assumption as the code under test cannot fail (§0.4).
    """
    home = os.path.join(tmp, "home")
    repo = os.path.join(home, "myrepo")
    bare = os.path.join(tmp, "bare")
    stage = os.path.join(tmp, "stage")
    os.makedirs(os.path.join(repo, "docs"))
    os.makedirs(os.path.join(stage, "half"))
    with open(os.path.join(repo, "MARKER"), "w") as f:
        f.write("marker\n")
    with open(os.path.join(repo, "thing.py"), "w") as f:
        f.write("# thing.py — v1.0\n# v1.0 (2026-08-01) — base.\nOLD_LINE = 1\n")
    _run("git init -q -b main .", cwd=repo)
    _run('git config user.email t@t; git config user.name t', cwd=repo)
    _run("git add -A; git commit -q -m base", cwd=repo)
    _run(f'git init -q --bare "{bare}"')
    _run(f'git remote add origin "{bare}"; git push -q origin main; '
         f'git branch -q --set-upstream-to=origin/main main', cwd=repo)
    # ⚠️ THE FIXTURE CARRIES A DATED CHANGELOG ENTRY BECAUSE THE REAL RULE
    # DEMANDS ONE. The first draft of this file omitted it and the lander
    # correctly refused the "happy path" — the tool was right and the fixture
    # was wrong, which is the good direction for that to go.
    if docs_only:
        # v1.1 — a half with no .py at all. The lander must still land it and
        # must SAY that nothing was executed rather than implying it verified.
        os.makedirs(os.path.join(stage, "half", "docs"), exist_ok=True)
        with open(os.path.join(stage, "half", "docs", "NOTE.md"), "w") as f:
            f.write("# NOTE.md — v1.1\nv1.1 (2026-09-05) — the edit. NEW_LINE = 2\n")
    else:
        with open(os.path.join(stage, "half", "thing.py"), "w") as f:
            f.write("# thing.py — v1.1\n# v1.1 (2026-09-01) — the edit.\nNEW_LINE = 2\n")
    for rel, body in (extra or {}).items():
        dst = os.path.join(stage, "half", rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "w") as f:
            f.write(body)
    # 🔴 BASE COMES FROM THE FIXTURE REPO, NOT FROM A CONSTANT (r372 / LAND.9).
    # `land.sh` has REFUSED a half with no BASE since r316, and this harness
    # was last touched the day before — so from 2026-09-07 every land it drove
    # was refused for a missing directive and 26 of its checks reported failure
    # about something else entirely. Deriving it here is also §0.4: the fixture
    # is built from the source of truth (the repo's own HEAD), never from a
    # literal that drifts the moment the fixture does.
    _write_spec(os.path.join(stage, "half", "land.spec"), spec_lines, repo)
    shutil.copy(LAND, os.path.join(stage, "land.sh"))
    # the bookkeeping tool the lander insists on finding
    dtp = os.path.join(home, "day_trader_pro", "tools")
    os.makedirs(dtp)
    shutil.copy(os.path.join(_root, "tools", "check_land_discipline.py"), dtp)
    # r373 / SH.2 — the lander also sweeps the target repo's shell now, from a
    # tool it discovers the same way. The fixture must carry it or every case
    # in this file dies on NOT FOUND instead of on what it is testing.
    shutil.copy(os.path.join(_root, "tools", "check_shell_parses.py"), dtp)
    os.makedirs(os.path.join(home, "day_trader_pro", ".git"))
    with open(os.path.join(home, ".gitconfig"), "w") as f:
        f.write("[user]\n\temail = t@t\n\tname = t\n")
    return home, repo, stage


GOOD = ["REPO MARKER", "REV r999", "DESC a real sentence about why",
        "POS thing.py|NEW_LINE = 2", "NEG thing.py|OLD_LINE = 1",
        # v1.1 — a code half must declare a check, so the baseline world does.
        "CHECK tests/ok.py"]
PASS_CHK = {"tests/ok.py": "import sys; sys.exit(0)\n"}
FAIL_CHK = {"tests/ok.py": "import sys; sys.exit(1)\n"}


def _land(home, stage, half="half"):
    env = _clean_env(HOME=home)
    return _run(f'bash "{stage}/land.sh" {half}', env=env)


def _dirty(repo):
    return _run("git status --porcelain", cwd=repo).stdout.strip()


def _head(repo):
    """The newest commit subject. A refused land must not move it."""
    return _run("git log --format=%s -1", cwd=repo).stdout.strip()


def _own_ids():
    """CHK.5 — every literal id passed to check() in THIS file, by AST."""
    import ast
    ids = []
    for node in ast.walk(ast.parse(open(os.path.abspath(__file__)).read())):
        if (isinstance(node, ast.Call) and getattr(node.func, "id", None) == "check"
                and node.args and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)):
            ids.append((node.args[0].value.split() or [""])[0])
    return ids

# ── RX1-RX10 (v1.16 / LAND.14, mirrors OTV5 check_land_spec_parse L21-L30) — THE THREE DELETION SHAPES, AN INHERITED GIT_INDEX_FILE, A RUN FROM A CHECKOUT ────────
# CTL-0004's harness, inside this gate. 🔴 CONTAINMENT: the lander under test is a COPY in which every "/tmp/" is
# rewritten to <fake>/tmp/ (refused if any bare /tmp/ survives in code), HOME is <fake>/home, TMPDIR is <fake>/tmp and
# git's global config is a fake file, so even the v5.5 lander's `rm -rf /tmp` can reach only the fake tree. A canary
# file sits in the fake /tmp and another in the fake HOME; the repo and its bare origin are dummies under the fake root.
_HZ_SPEC = "REPO .landgate_a .landgate_b\nBASE @SHA@\nREV rTEST\nDESC a gate fixture, never landed\nPOS payload.txt|NEW\n"


def _hz(scen, lander_text=None):
    src = lander_text if lander_text is not None else open(os.path.join(_root, "tools", "land.sh"), encoding="utf-8").read()
    fake = os.path.realpath(tempfile.mkdtemp(prefix="landhz-"))
    ftmp, home = os.path.join(fake, "tmp"), os.path.join(fake, "home")
    os.makedirs(ftmp)
    os.makedirs(home)
    lt = src.replace("/tmp/", ftmp + "/")
    code = "\n".join(l for l in lt.splitlines() if not l.lstrip().startswith("#")).replace(ftmp + "/", "")
    if "/tmp/" in code:
        shutil.rmtree(fake, ignore_errors=True)
        return {"contained": False}
    gcfg = os.path.join(fake, "gitconfig")
    open(gcfg, "w").write("[user]\n\tname = gate\n\temail = gate@local\n[init]\n\tdefaultBranch = master\n")
    env = {k: v for k, v in os.environ.items()
           if k not in ("LAND_ARCHIVE", "LAND_STAGE", "LAND_REEXEC", "VERTIGO_UNATTENDED") and not k.startswith("GIT_")}
    env.update(HOME=home, TMPDIR=ftmp, GIT_CONFIG_GLOBAL=gcfg, GIT_CONFIG_NOSYSTEM="1")

    def g(cwd, *a):
        subprocess.run(["git", *a], cwd=cwd, env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    bare, repo = os.path.join(fake, "origin.git"), os.path.join(home, "repo")
    g(fake, "init", "-q", "--bare", bare)
    g(fake, "clone", "-q", bare, repo)
    for m in (".landgate_a", ".landgate_b"):
        open(os.path.join(repo, m), "w").write("marker\n")
    os.makedirs(os.path.join(repo, "docs"))
    os.makedirs(os.path.join(repo, "tools"))
    open(os.path.join(repo, "docs", "GENESIS.md"), "w").write("# ledger\n")
    open(os.path.join(repo, "tools", "check_land_discipline.py"), "w").write("import sys\nsys.exit(0)\n")
    open(os.path.join(repo, "tools", "check_shell_parses.py"), "w").write("import sys\nsys.exit(0)\n")
    open(os.path.join(repo, "tracked.txt"), "w").write("OLD\n")
    g(repo, "add", "-A")
    g(repo, "commit", "-qm", "base")
    g(repo, "push", "-q", "origin", "HEAD:refs/heads/master")
    g(repo, "branch", "-q", "--set-upstream-to=origin/master")
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, env=env, capture_output=True, text=True).stdout.strip()

    def mkhalf(d):
        os.makedirs(os.path.join(d, "half"), exist_ok=True)
        open(os.path.join(d, "half", "payload.txt"), "w").write("NEW\n")
        open(os.path.join(d, "half", "land.spec"), "w").write(_HZ_SPEC.replace("@SHA@", sha))
        open(os.path.join(d, "land.sh"), "w").write(lt)
    open(os.path.join(ftmp, "CANARY"), "w").write("keep\n")
    open(os.path.join(home, "CANARY"), "w").write("keep\n")
    st, e2, cwd = None, dict(env), fake
    if scen in ("A", "F2", "G", "B"):
        st = tempfile.mkdtemp(prefix="land.", dir=ftmp)
        mkhalf(st)
    if scen in ("B", "C", "G"):                        # the lander run from inside the checkout it updates
        open(os.path.join(repo, "tools", "land.sh"), "w").write(lt)
        cmd = ["bash", os.path.join(repo, "tools", "land.sh"), "half"]
        if scen == "C":
            mkhalf(ftmp)
            os.remove(os.path.join(ftmp, "land.sh"))
        if scen == "B":
            cwd = st
        if scen == "G":
            os.remove(os.path.join(st, "land.sh"))
            e2["LAND_STAGE"] = st
    elif scen == "D":                                   # an archive extracted straight into /tmp
        mkhalf(ftmp)
        cmd = ["bash", os.path.join(ftmp, "land.sh"), "half"]
    elif scen == "E":                                   # an archive extracted into $HOME
        mkhalf(home)
        cmd = ["bash", os.path.join(home, "land.sh"), "half"]
    else:                                               # A / F2: deploy.sh's shape, /tmp/land.XXXXXX + its root land.sh
        cmd = ["bash", os.path.join(st, "land.sh"), "half"]
        if scen == "F2":
            e2["GIT_INDEX_FILE"] = os.path.join(fake, "stray.index")
    r = subprocess.run(cmd, cwd=cwd, env=e2, capture_output=True, text=True, timeout=180)
    pushed = subprocess.run(["git", "ls-tree", "-r", "--name-only", "master"], cwd=bare, env=env,
                            capture_output=True, text=True).stdout.split()
    moved = subprocess.run(["git", "rev-parse", "master"], cwd=bare, env=env, capture_output=True,
                           text=True).stdout.strip() != sha
    res = {"contained": True, "rc": r.returncode, "out": r.stdout + r.stderr, "moved": moved, "pushed": pushed,
           "tmp_canary": os.path.exists(os.path.join(ftmp, "CANARY")),
           "home_canary": os.path.exists(os.path.join(home, "CANARY")),
           "stage_gone": (st is not None and not os.path.exists(st))}
    shutil.rmtree(fake, ignore_errors=True)
    return res


def _safe(x):
    return x.get("contained") and x["tmp_canary"] and x["home_canary"]



def _rx():
    _FULL = {".landgate_a", ".landgate_b", "docs/GENESIS.md", "tools/check_land_discipline.py", "tools/check_shell_parses.py", "tracked.txt", "payload.txt"}
    _src56 = open(os.path.join(_root, "tools", "land.sh"), encoding="utf-8").read()
    hz = {s: _hz(s) for s in ("A", "B", "C", "D", "E", "F2", "G")}
    check("RX1 the deploy.sh shape (/tmp/land.X, its root land.sh) lands, pushes, and removes ONLY its own staging",
          _safe(hz["A"]) and hz["A"]["rc"] == 0 and hz["A"]["moved"] and hz["A"]["stage_gone"], str({k: v for k, v in hz["A"].items() if k != "out"}))
    check("RX2 a lander run from INSIDE a checkout is REFUSED by name before anything runs; origin untouched",
          _safe(hz["B"]) and hz["B"]["rc"] != 0 and "inside a git checkout" in hz["B"]["out"] and not hz["B"]["moved"],
          hz["B"].get("out", "")[-200:])
    check("RX3 C: run from a checkout with a <tmp>/half/land.spec present - refused, the /tmp canary survives, nothing pushed",
          _safe(hz["C"]) and hz["C"]["rc"] != 0 and not hz["C"]["moved"], str({k: v for k, v in hz["C"].items() if k != "out"}))
    check("RX4 D: an archive extracted straight into /tmp ($TMPDIR) lands, and /tmp is NOT removed ('staging left at')",
          _safe(hz["D"]) and hz["D"]["rc"] == 0 and hz["D"]["moved"] and "staging left at" in hz["D"]["out"],
          str({k: v for k, v in hz["D"].items() if k != "out"}))
    check("RX5 E: an archive extracted into $HOME lands, and $HOME is NOT removed ('staging left at')",
          _safe(hz["E"]) and hz["E"]["rc"] == 0 and hz["E"]["moved"] and "staging left at" in hz["E"]["out"],
          str({k: v for k, v in hz["E"].items() if k != "out"}))
    check("RX6 F2: an inherited GIT_INDEX_FILE (a git hook exports it) no longer pushes a gutted tree: every tracked file stays",
          _safe(hz["F2"]) and hz["F2"]["rc"] == 0 and _FULL <= set(hz["F2"]["pushed"]), f"pushed={hz['F2'].get('pushed')}")
    check("RX7 G: LAND_STAGE is honoured - the lander run from a checkout with LAND_STAGE=/tmp/land.X (deploy.sh's fallback) "
          "lands from the stage and removes only it",
          _safe(hz["G"]) and hz["G"]["rc"] == 0 and hz["G"]["moved"] and hz["G"]["stage_gone"], hz["G"].get("out", "")[-200:])
    # the revert mutants: each LAND.14 step undone in turn, and the case it guards must go red (the fixture bites)
    _RX = _src56.find('if git -C "$STAGE" rev-parse --is-inside-work-tree')
    _RE = _src56.find("\nfi\n", _RX) + 4 if _RX >= 0 else -1
    _m_reexec = (_src56[:_RX] + 'if [ "${LAND_REEXEC:-}" != "1" ] && [ -d "$STAGE/../.git" ]; then\n'
                 '  cp "${BASH_SOURCE[0]}" /tmp/.land_running.sh 2>/dev/null || true\n'
                 '  LAND_REEXEC=1 exec bash /tmp/.land_running.sh "$@"\nfi\n' + _src56[_RE:]) if _RX >= 0 else ""
    _m_stage = _src56.replace('STAGE="${LAND_STAGE:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"',
                              'STAGE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"', 1)
    _m_guard = _src56.replace('if _stage_removable "$STAGE"; then', "if true; then", 1)
    _m_unset = _src56.replace("unset $(git rev-parse --local-env-vars 2>/dev/null) 2>/dev/null || true", ":", 1)
    _mc = _hz("C", _m_reexec) if _m_reexec else {}
    check("RX8 mutant (the re-exec restored, no checkout refusal): C re-execs to STAGE=<tmp> and LANDS from it - the refusal "
          "is what stops it (only the cleanup guard then saves <tmp>)",
          bool(_m_reexec) and _mc.get("contained") and _mc["rc"] == 0 and _mc["moved"], str({k: v for k, v in _mc.items() if k != "out"}))
    _mg = _hz("G", _m_stage) if _m_stage != _src56 else {}
    _md, _me = (_hz("D", _m_guard), _hz("E", _m_guard)) if _m_guard != _src56 else ({}, {})
    check("RX9 mutants: LAND_STAGE ignored -> G refused (no land); the cleanup guard removed -> D deletes /tmp, E deletes $HOME",
          _m_stage != _src56 and _mg.get("contained") and not _mg["moved"]
          and _m_guard != _src56 and _md.get("contained") and not _md["tmp_canary"] and _me.get("contained") and not _me["home_canary"],
          f"G={ {k: v for k, v in _mg.items() if k != 'out'} } D={_md.get('tmp_canary')} E={_me.get('home_canary')}")
    _mf = _hz("F2", _m_unset) if _m_unset != _src56 else {}
    check("RX10 mutant (git's local environment not cleared): F2 pushes a tree missing the tracked files",
          _m_unset != _src56 and _mf.get("contained") and not (_FULL <= set(_mf["pushed"])), f"pushed={_mf.get('pushed')}")


VENV_CHK = {"tests/venv.py": "import sys\nsys.exit(0 if sys.prefix != sys.base_prefix else 3)\n"}
VP_SPEC = [l for l in GOOD if not l.startswith("CHECK ")] + ["CHECK tests/venv.py"]
_BARE_CHK = 'env -u LAND_ARCHIVE -u LAND_STAGE python3 "$chk" </dev/null )'
_VENV_LINE = 'env -u LAND_ARCHIVE -u LAND_STAGE "$LAND_PY" "$chk" </dev/null )'


def _vp():
    """CHK.9 (v1.17) — every python the lander runs is the control venv, whatever PATH says."""
    src = open(LAND, encoding="utf-8").read()
    bare_path = dict(PATH="/usr/bin:/bin")
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, VP_SPEC, extra=dict(VENV_CHK, **{
            "tests/gen_file_map.py": "import os, sys\nopen(os.path.join(os.environ['HOME'], 'gen_prefix'), 'w')"
                                     ".write('venv' if sys.prefix != sys.base_prefix else 'bare')\n"}))
        r = _run(f'bash "{stage}/land.sh" half', env=_clean_env(HOME=home, **bare_path))
        out = r.stdout + r.stderr
        check("VP1 a CHECK that fails outside a venv lands with PATH=/usr/bin:/bin (CHECK runs under LAND_PY)",
              r.returncode == 0 and "r999" in _head(repo) and "check: tests/venv.py PASS" in out,
              f"rc={r.returncode} {out[-240:]}")
        gp = os.path.join(home, "gen_prefix")
        got = open(gp).read() if os.path.exists(gp) else "not run"
    code = [l for l in src.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    bare = [l.strip() for l in code if re.search(r'(^|[\s(])python3\s', l)]
    check("VP2 no lander line runs bare python3, and the FILE MAP generator ran in the venv",
          not bare and got == "venv", f"bare={bare[:3]} gen={got}")
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, VP_SPEC, extra=VENV_CHK)
        mut = src.replace("\nLAND_PY=/home/ubuntu/day_trader_pro/venv/bin/python\n",     # the assignment, not a comment
                          "\nLAND_PY=/nonexistent/venv/bin/python\n", 1)
        with open(os.path.join(stage, "land.sh"), "w", encoding="utf-8") as f:
            f.write(mut)
        b1 = _head(repo)
        r = _land(home, stage)
        out = r.stdout + r.stderr
        thing = open(os.path.join(repo, "thing.py")).read()
        check("VP3 a missing LAND_PY REFUSES before any extract (THE LAND INTERPRETER IS MISSING), HEAD untouched",
              mut != src and r.returncode != 0 and "THE LAND INTERPRETER IS MISSING" in out
              and _head(repo) == b1 and "OLD_LINE = 1" in thing,
              f"mutated={mut != src} rc={r.returncode} {out[-200:]}")
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, VP_SPEC, extra=VENV_CHK)
        mut = src.replace(_VENV_LINE, _BARE_CHK, 1)
        with open(os.path.join(stage, "land.sh"), "w", encoding="utf-8") as f:
            f.write(mut)
        b1 = _head(repo)
        r = _run(f'bash "{stage}/land.sh" half', env=_clean_env(HOME=home, **bare_path))
        check("VP4 the fixture bites: the v1.21 bare python3 CHECK line refuses VP1's world",
              mut != src and r.returncode != 0 and _head(repo) == b1,
              f"mutated={mut != src} rc={r.returncode}")


def main():
    # 🔴 U1 (v1.13 / CHK.5) — this file's own check ids are unique.
    _ids = _own_ids()
    _dups = sorted({i for i in _ids if _ids.count(i) > 1})
    check("U1 every check id in this file is unique",
          len(_ids) > 50 and not _dups, f"{len(_ids)} ids; duplicated: {_dups}")
    # 🔑 G7 (v1.15 / C2) — the unattended guard is dropped only for a sandboxed child.
    _saved = os.environ.get("VERTIGO_UNATTENDED")
    os.environ["VERTIGO_UNATTENDED"] = "1"
    try:
        with tempfile.TemporaryDirectory() as _gt:
            _fh = os.path.join(_gt, "home")
            os.makedirs(_fh)
            check("G7 a sandboxed child (HOME a fixture under the temp dir) runs without VERTIGO_UNATTENDED",
                  "VERTIGO_UNATTENDED" not in _clean_env(HOME=_fh))
        check("G7b a child given no HOME keeps VERTIGO_UNATTENDED",
              _clean_env().get("VERTIGO_UNATTENDED") == "1")
        check("G7c a child given the caller's own HOME keeps VERTIGO_UNATTENDED",
              _clean_env(HOME=os.path.expanduser("~")).get("VERTIGO_UNATTENDED") == "1"
              and _clean_env(HOME="/home/ubuntu").get("VERTIGO_UNATTENDED") == "1")
    finally:
        if _saved is None:
            os.environ.pop("VERTIGO_UNATTENDED", None)
        else:
            os.environ["VERTIGO_UNATTENDED"] = _saved
    # 🔴 M1 RUNS FIRST, AND ITS FIRST PLACEMENT WAS WRONG. It sat at the
    # END of this file, where the G2 traceback aborted the run before it
    # could speak — so in the exact state it exists to diagnose, it never
    # executed. A precondition that only reports when everything else
    # already worked is not a precondition. Proven by mutation: with the
    # fixture re-broken the way r316 broke it, this now names the missing
    # directive before a single land is driven.
    # ══ 🔴 M1 — THE FIXTURE IS DERIVED FROM THE LANDER, NOT FROZEN ═══════
    # THIS IS THE CHECK THAT WOULD HAVE CAUGHT r316 THE DAY IT LANDED. `BASE`
    # became mandatory on 2026-09-07; this harness was last edited the day
    # before and its spec never declared one, so from that morning every land
    # it drove was refused for a MISSING DIRECTIVE — and reported the failure
    # as 26 unrelated checks plus a traceback. Five days and 24 dtp commits
    # passed with the lander's own gate dead, and the rot was invisible
    # because a refused land looks like a failing assertion.
    # 🔑 SO THE MANDATORY SET IS READ OUT OF land.sh ITSELF and compared with
    # what the fixture actually writes. The next directive the lander makes
    # required turns THIS red, by name, instead of silently refusing every
    # land in the file. §0.4: the fixture comes from the source of truth.
    # ⚠️ SCOPED TO AN ACTUAL REFUSAL, NOT TO THE WORDS. The first cut matched
    # `(carries|declares) no ([A-Z]+)` anywhere and picked up MANIFEST out of a
    # COMMENT quoting §27 ("the archive carries no MANIFEST or scaffolding") —
    # §20 for the third time in this delivery, and the same lesson each time:
    # anchor on the shape of the thing, here a `die "..."` string, never on the
    # prose around it. A mandatory directive is one the lander REFUSES without.
    mandatory = set(re.findall(r'die "[^"]*(?:carries|declares) no ([A-Z]+)',
                               open(LAND).read()))
    check("M1 the lander declares at least one mandatory directive",
          bool(mandatory), ", ".join(sorted(mandatory)))
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, GOOD, extra=PASS_CHK)
        written = open(os.path.join(stage, "half", "land.spec")).read()
        missing = sorted(d for d in mandatory
                         if not re.search(rf"^{d}\b", written, re.M))
        check("M1b the fixture supplies EVERY directive the lander requires",
              not missing,
              f"missing: {', '.join(missing)}" if missing
              else f"all of {', '.join(sorted(mandatory))}")

    # ── P1 — the happy path lands, pushes and cleans up ──────────────────
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, GOOD, extra=PASS_CHK)
        r = _land(home, stage)
        subj = _run("git log --oneline -1", cwd=repo).stdout
        check("P1 a clean delivery lands, commits and pushes",
              r.returncode == 0 and "r999" in subj and not _dirty(repo),
              f"rc={r.returncode} subj={subj.strip()[:40]!r} dirty={_dirty(repo)!r}")
        check("P1b the staging directory is removed on success",
              not os.path.exists(stage), f"stage exists={os.path.exists(stage)}")

    # ── L1 — no spec is a REFUSAL, not a fallthrough ─────────────────────
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, GOOD, extra=PASS_CHK)
        os.remove(os.path.join(stage, "half", "land.spec"))
        r = _land(home, stage)
        check("L1 a half with no land.spec is refused outright",
              r.returncode != 0 and "NO land.spec" in r.stdout and not _dirty(repo),
              f"rc={r.returncode} dirty={_dirty(repo)!r}")

    # ── L2 — a POS that does not match stops the land ────────────────────
    # This is the header-bump-with-no-edit case: the file arrived, the version
    # moved, and the actual change is not in it.
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, GOOD, extra=PASS_CHK)
        with open(os.path.join(stage, "half", "thing.py"), "w") as f:
            f.write("# thing.py — v1.1\n# v1.1 (2026-09-01) — the edit.\n"
                    "OLD_LINE = 1\n")                          # bumped, not edited
        r = _land(home, stage)
        # ⚠️ THE CLAIM IS "NOTHING WAS COMMITTED", NOT "THE TREE IS CLEAN".
        # §15 extracts before it verifies, so a refused gate DOES leave a dirty
        # working tree — §35 records that and records the manual recovery. The
        # thing that must never happen is a commit or a push.
        check("L2 a header bump with no real edit fails the content gate",
              r.returncode != 0 and "MISSING" in r.stdout and _head(repo) == "base",
              f"rc={r.returncode} head={_head(repo)!r}")

    # ── L3 — a NEG that still matches stops the land ─────────────────────
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, GOOD, extra=PASS_CHK)
        with open(os.path.join(stage, "half", "thing.py"), "w") as f:
            f.write("# thing.py — v1.1\nNEW_LINE = 2\nOLD_LINE = 1\n")
        r = _land(home, stage)
        check("L3 superseded code left behind fails the content gate",
              r.returncode != 0 and "STILL PRESENT" in r.stdout and _head(repo) == "base",
              f"rc={r.returncode} head={_head(repo)!r}")

    # ── L4 — an unfindable repo touches nothing and says so ──────────────
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, ["REPO NOT_A_REAL_MARKER", "REV r999",
                                         "DESC x", "POS thing.py|NEW_LINE = 2"])
        r = _land(home, stage)
        check("L4 no matching checkout is a named refusal, not a guess",
              r.returncode != 0 and "no checkout under" in r.stdout
              and not _dirty(repo),
              f"rc={r.returncode}")

    # ── L5 — the archive and staging SURVIVE any failure ─────────────────
    # ⚠️ THE POINT: a failed land must never cost the operator a re-download.
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, GOOD, extra=PASS_CHK)
        os.remove(os.path.join(stage, "half", "land.spec"))
        _land(home, stage)
        check("L5 a failed land keeps the staging directory",
              os.path.exists(stage),
              "" if os.path.exists(stage) else "staging was removed on failure")

    # ── L6 — a spec missing REV or DESC is refused ───────────────────────
    # Without them there is no GENESIS row and no commit subject, and §35 is
    # explicit that the two come from ONE string so they cannot diverge.
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, ["REPO MARKER", "DESC x",
                                         "POS thing.py|NEW_LINE = 2"])
        r = _land(home, stage)
        check("L6 a spec with no REV is refused",
              r.returncode != 0 and "no REV" in r.stdout and not _dirty(repo),
              f"rc={r.returncode}")

    # ══ C1 — A DECLARED CHECK IS EXECUTED, AND ITS EXIT CODE DECIDES ══════
    # C1's pass arm is P1 above (the baseline world now declares one). This is
    # the arm that proves it RUNS: identical world, check exits 1.
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, GOOD, extra=FAIL_CHK)
        before = _head(repo)
        r = _land(home, stage)
        check("C1b a declared CHECK that fails refuses the land",
              r.returncode != 0 and "CHECK FAILED" in (r.stdout + r.stderr),
              (r.stdout + r.stderr).strip().splitlines()[-1:] and
              (r.stdout + r.stderr).strip().splitlines()[-1] or "")
        check("C1c ...and HEAD did not move", _head(repo) == before)

    # ══ C2 — A CODE HALF THAT DECLARES NOTHING IS REFUSED ═════════════════
    # 🔑 The realistic failure is a FORGOTTEN check, not a broken one. Without
    # this, a delivery that verified nothing lands looking exactly like one
    # that verified everything.
    with tempfile.TemporaryDirectory() as tmp:
        NOCHK = [l for l in GOOD if not l.startswith("CHECK ")]
        home, repo, stage = _world(tmp, NOCHK)
        before = _head(repo)
        r = _land(home, stage)
        check("C2 a half shipping .py with no CHECK is refused",
              r.returncode != 0 and "DECLARES NO CHECK" in (r.stdout + r.stderr))
        check("C2b ...and HEAD did not move", _head(repo) == before)

    # ══ C2c — BUT A DOCS-ONLY HALF STILL LANDS, AND SAYS SO ═══════════════
    with tempfile.TemporaryDirectory() as tmp:
        DOCS = ["REPO MARKER", "REV r999", "DESC a docs-only sentence",
                "POS docs/NOTE.md|NEW_LINE = 2"]
        home, repo, stage = _world(tmp, DOCS, docs_only=True)
        r = _land(home, stage)
        out = r.stdout + r.stderr
        check("C2c a docs-only half lands with no check declared",
              r.returncode == 0, out.strip().splitlines()[-1:] and
              out.strip().splitlines()[-1] or "")
        check("C2d ...and states plainly that nothing was executed",
              "NONE DECLARED" in out)

    # ══ C3 — STAGE BY NAME: AN UNRELATED EDIT IS NOT SWEPT IN ═════════════
    # 🔴 v1.0 ran `git add -A`. The operator's standing rule is the opposite,
    # written after a stray file was pushed off main, and only a dirty-tree
    # fixture can tell the two versions apart.
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, GOOD, extra=PASS_CHK)
        with open(os.path.join(repo, "STRAY.txt"), "w") as f:
            f.write("an unrelated local edit\n")
        r = _land(home, stage)
        files = _run("git show --name-only --format= HEAD", cwd=repo).stdout
        check("C3 the delivery commit does not contain an unrelated file",
              r.returncode == 0 and "STRAY.txt" not in files,
              files.replace("\n", " ").strip())
        check("C3b ...and the stray edit is still there, untouched",
              os.path.exists(os.path.join(repo, "STRAY.txt")))

    # ══ C4 — AN AMBIGUOUS ARCHIVE GLOB DELETES NOTHING ════════════════════
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, GOOD, extra=PASS_CHK)
        a1 = os.path.join(home, "one_r1.tar.gz")
        a2 = os.path.join(home, "two_r2.tar.gz")
        for a in (a1, a2):
            with open(a, "w") as f:
                f.write("not really a tarball\n")
        r = _land(home, stage)
        check("C4 two candidate archives: the land still succeeds",
              r.returncode == 0)
        check("C4b ...and NEITHER archive is deleted",
              os.path.exists(a1) and os.path.exists(a2))
        check("C4c ...and it says so rather than cleaning up silently",
              "NOTHING was deleted" in (r.stdout + r.stderr))

    # ══ D — tools/deploy.sh, END TO END THROUGH A REAL TARBALL ════════════
    # 🔑 THIS IS WHAT THE MENU ITEM RUNS. Testing land.sh and calling the menu
    # verified would be the laundered green §18 names: the discovery, the
    # half-detection and the ordering all live here and nowhere else.
    def _two_half_world(tmp, second_check="import sys; sys.exit(0)\n"):
        """A home with TWO repos and one archive containing both halves.

        The second half's content gate requires a file the FIRST half's land
        creates, so landing them backwards is REFUSED rather than merely odd —
        the same shape as r277's otv4 half gating on r247's GENESIS row.
        """
        home, repo, stage = _world(tmp, GOOD + ["ORDER 1"], extra=PASS_CHK)
        # a second repo, with its own marker
        r2 = os.path.join(home, "otherrepo")
        b2 = os.path.join(tmp, "bare2")
        os.makedirs(r2)
        for n, body in (("MARKER2", "m\n"),
                        ("other.py", "# other.py — v1.0\n# v1.0 (2026-08-01) — base.\nOLD2 = 1\n")):
            with open(os.path.join(r2, n), "w") as f:
                f.write(body)
        _run("git init -q -b main .", cwd=r2)
        _run('git config user.email t@t; git config user.name t', cwd=r2)
        _run("git add -A; git commit -q -m base", cwd=r2)
        _run(f'git init -q --bare "{b2}"')
        _run(f'git remote add origin "{b2}"; git push -q origin main; '
             f'git branch -q --set-upstream-to=origin/main main', cwd=r2)
        h2 = os.path.join(stage, "second")
        os.makedirs(os.path.join(h2, "tests"))
        with open(os.path.join(h2, "other.py"), "w") as f:
            f.write("# other.py — v1.1\n# v1.1 (2026-09-05) — the edit.\nNEW2 = 2\n")
        with open(os.path.join(h2, "tests", "ok2.py"), "w") as f:
            f.write(second_check)
        with open(os.path.join(h2, "land.spec"), "w") as f:
            f.write("\n".join([
                "REPO MARKER2", "REV r1000", "DESC the second half",
                f"BASE {_head_sha(r2)}",
                "ORDER 2",
                "POS other.py|NEW2 = 2", "NEG other.py|OLD2 = 1",
                # ⚠️ THE ORDERING GATE: this file only exists once half one has
                # landed, so a backwards run is refused rather than tolerated.
                "POS ../myrepo/thing.py|NEW_LINE = 2",
                "CHECK tests/ok2.py"]) + "\n")
        arc = os.path.join(home, "delivery_r1000.tar.gz")
        _run(f'tar czf "{arc}" -C "{stage}" .')
        shutil.rmtree(stage)
        return home, repo, r2, arc, os.path.join(tmp, "bare"), b2

    with tempfile.TemporaryDirectory() as tmp:
        home, repo, r2, arc, bare1, bare2 = _two_half_world(tmp)
        # ⚠️ NAME THE STAGING DIR RATHER THAN SCANNING /tmp FOR ONE. The first
        # draft globbed `/tmp/land.*` and went RED against CORRECT code, because
        # --dry leaves its staging behind BY DESIGN and other cases had left
        # theirs too. A check that fires on a sibling's residue is a check that
        # gets distrusted — and LAND_STAGE exists precisely so a caller can
        # assert on the directory it actually chose.
        mine = os.path.join(tmp, "stagedir")
        env = _clean_env(HOME=home, LAND_STAGE=mine)
        r = _run(f'bash "{DEPLOY}"{_LF}', env=env)
        out = r.stdout + r.stderr
        check("D1 deploy.sh finds the archive and discovers both halves",
              "halves: half second" in out, out.strip().splitlines()[:1])
        check("D2 both repos land, in ORDER",
              _head(repo).startswith("r999") and _head(r2).startswith("r1000"),
              f"{_head(repo)!r} / {_head(r2)!r}")
        check("D2b the second half's gate on the first half's artifact passed",
              r.returncode == 0)
        check("D3 the archive it actually landed is the one deleted",
              not os.path.exists(arc))
        # 🔴 THE STAGING DIR IS UNIQUE PER RUN AND THIS CASE IS WHY. A fixed
        # /tmp/land is shared state, and THIS SELFTEST invokes deploy.sh — a
        # nested run would have deleted the staging of a delivery landing at
        # the same moment, from inside its own verification.
        check("D3b ...and its own staging directory is gone",
              not os.path.isdir(mine), mine)

    # ══ D6 — THE REPO-COPY FALLBACK ACTUALLY LANDS (LAND.6) ══════════════
    # 🔴 DRIVEN, NOT GREPPED. `deploy.sh` has documented a fallback to the
    # checkout's own land.sh since r278, and it COULD NOT WORK: land.sh set
    # STAGE from `dirname $BASH_SOURCE`, so under the fallback it resolved
    # halves against `day_trader_pro/tools/` and died with "no such half in the
    # archive". Observed at otv4 r293_r2 on 2026-09-07 and AGAIN at r401 on
    # 2026-09-20 — twice, two weeks apart, because a documented path that
    # nothing exercises is a path nobody knows is broken (§17's own argument).
    # A grep for `LAND_STAGE` would have passed against the broken version;
    # only landing an archive with no lander in it can tell.
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, r2, arc, bare1, bare2 = _two_half_world(tmp)
        st = os.path.join(tmp, "nolander"); os.makedirs(st)
        _run(f'tar xf "{arc}" -C "{st}"')
        os.remove(os.path.join(st, "land.sh"))          # the whole point
        os.remove(arc)
        _run(f'tar czf "{arc}" -C "{st}" .')
        mine = os.path.join(tmp, "stage5")
        r = _run(f'bash "{DEPLOY}"{_LF}', env=_clean_env(HOME=home, LAND_STAGE=mine))
        out = r.stdout + r.stderr
        check("D6 an archive carrying NO land.sh still lands, via the checkout copy",
              r.returncode == 0 and _head(repo).startswith("r999")
              and _head(r2).startswith("r1000"),
              f"rc={r.returncode} {_head(repo)!r} / {_head(r2)!r} :: "
              + " | ".join(out.strip().splitlines()[-3:]))
        check("D6b ...and it SAYS the lander came from the checkout, not the archive",
              "this checkout" in out,
              [l for l in out.splitlines() if "lander:" in l])

    # ══ D6c — EXCEPT WHEN THE PAYLOAD IS THE LANDER ITSELF ═══════════════
    # 🔑 WA §15: "a delivery that improves the lander must be landed BY the
    # improved copy or the improvement is never exercised on the one delivery
    # that could prove it." Making the fallback work would silently defeat that
    # rule for exactly the delivery it matters for, so that one case REFUSES.
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, r2, arc, bare1, bare2 = _two_half_world(tmp)
        st = os.path.join(tmp, "shipslander"); os.makedirs(st)
        _run(f'tar xf "{arc}" -C "{st}"')
        os.remove(os.path.join(st, "land.sh"))
        os.makedirs(os.path.join(st, "half", "tools"), exist_ok=True)
        with open(os.path.join(st, "half", "tools", "land.sh"), "w") as f:
            f.write("# a payload that ships the lander\n")
        os.remove(arc)
        _run(f'tar czf "{arc}" -C "{st}" .')
        before1, before2 = _head(repo), _head(r2)
        mine = os.path.join(tmp, "stage5c")
        r = _run(f'bash "{DEPLOY}"{_LF}', env=_clean_env(HOME=home, LAND_STAGE=mine))
        out = r.stdout + r.stderr
        check("D6c a payload that SHIPS tools/land.sh without carrying it at the "
              "archive root is REFUSED",
              r.returncode != 0 and "REFUSED" in out,
              f"rc={r.returncode} :: " + " | ".join(out.strip().splitlines()[-3:]))
        check("D6d ...and the refusal moved no commit in either repo",
              _head(repo) == before1 and _head(r2) == before2,
              f"{before1!r}->{_head(repo)!r} / {before2!r}->{_head(r2)!r}")

    # ══ D2c — AND BACKWARDS IS REFUSED, WHICH IS WHAT MAKES `ORDER` REAL ══
    # An ordering that is never tested against the wrong order is an ordering
    # nobody knows works (§17). Driven through land.sh directly, since deploy.sh
    # exists precisely to make this order impossible to get wrong by hand.
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, r2, arc, bare1, bare2 = _two_half_world(tmp)
        st = os.path.join(tmp, "unpack"); os.makedirs(st)
        _run(f'tar xf "{arc}" -C "{st}"')
        env = _clean_env(HOME=home)
        r = _run(f'bash "{st}/land.sh" second half', env=env)
        check("D2c landing the halves BACKWARDS is refused",
              r.returncode != 0 and _head(r2) == "base",
              f"rc={r.returncode} head={_head(r2)!r}")

    with tempfile.TemporaryDirectory() as tmp:
        home, repo, r2, arc, bare1, bare2 = _two_half_world(tmp)
        env = _clean_env(HOME=home)
        r = _run(f'bash "{DEPLOY}"{_LF} --dry', env=env)
        check("D4 --dry names the halves and their revisions",
              "r999" in r.stdout and "r1000" in r.stdout)
        check("D4b --dry commits nothing, deletes nothing",
              _head(repo) == "base" and _head(r2) == "base"
              and os.path.exists(arc), f"{_head(repo)!r} archive={os.path.exists(arc)}")

    with tempfile.TemporaryDirectory() as tmp:
        empty = os.path.join(tmp, "home"); os.makedirs(empty)
        r = _run(f'bash "{DEPLOY}"{_LF}', env=_clean_env(HOME=empty))
        check("D5 no tarball at all is a named refusal, not a traceback",
              r.returncode != 0 and "nothing to land" in (r.stdout + r.stderr))

    # ══ A — ALL HALVES LAND, OR NONE REACHES ORIGIN ═══════════════════════
    # The second half's CHECK exits 1. The first half is otherwise perfect and
    # WOULD have landed and pushed under v1.1 — that is the observed failure
    # this case exists for, not a hypothetical.
    def _remote_head(bare):
        return _run(f'git --git-dir="{bare}" log --format=%s -1 main').stdout.strip()

    with tempfile.TemporaryDirectory() as tmp:
        home, repo, r2, arc, bare1, bare2 = _two_half_world(
            tmp, second_check="import sys; sys.exit(1)\n")
        # An unrelated edit to a TRACKED file that is NOT in the payload — a
        # `--hard` rollback would revert it. ⚠️ THE FIRST DRAFT EDITED
        # `thing.py`, WHICH THE DELIVERY LEGITIMATELY OVERWRITES, so it asserted
        # a property no lander could have and went red against correct code. The
        # claim is about files the delivery does not ship, and MARKER is one.
        with open(os.path.join(repo, "MARKER"), "a") as f:
            f.write("the operator was mid-edit\n")
        before1, before2 = _head(repo), _head(r2)
        env = _clean_env(HOME=home, LAND_STAGE=os.path.join(tmp, "sd"))
        r = _run(f'bash "{DEPLOY}"{_LF}', env=env)
        out = r.stdout + r.stderr

        check("A1 a failure in the SECOND half rolls back the first",
              _head(repo) == before1 and _head(r2) == before2,
              f"{_head(repo)!r} / {_head(r2)!r}")
        check("A1b ...and ORIGIN never saw either half",
              _remote_head(bare1) == "base" and _remote_head(bare2) == "base",
              f"{_remote_head(bare1)!r} / {_remote_head(bare2)!r}")
        check("A1c ...and the operator's own unrelated edit SURVIVED the "
              "rollback (soft, never hard)",
              "mid-edit" in open(os.path.join(repo, "MARKER")).read())
        check("A1d ...and it says so rather than tidying up silently",
              "ROLLING BACK" in out and "origin is untouched" in out)
        check("A1e ...and the archive is KEPT so nothing is re-downloaded",
              os.path.exists(arc))

    # ══ A2 — AND THE HAPPY PATH STILL PUSHES BOTH ═════════════════════════
    # A rollback that fires on a good delivery is worse than none. D1-D3 above
    # already land the two-half world; this asserts the REMOTES specifically,
    # because the whole claim of v1.2 is about what origin ends up holding.
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, r2, arc, bare1, bare2 = _two_half_world(tmp)
        env = _clean_env(HOME=home, LAND_STAGE=os.path.join(tmp, "sd"))
        r = _run(f'bash "{DEPLOY}"{_LF}', env=env)
        check("A2 a clean two-half delivery reaches BOTH remotes",
              r.returncode == 0
              and _remote_head(bare1).startswith("r999")
              and _remote_head(bare2).startswith("r1000"),
              f"{_remote_head(bare1)!r} / {_remote_head(bare2)!r}")
        check("A2b ...and the pushes come after every commit, not between them",
              "holding the push until every half is in" in (r.stdout + r.stderr))

    # ══ 🔴 F1-F3 — POS/NEG ARE FIXED STRINGS (dtp r289 / DEP.2) ═══════════
    # Both shapes below were REAL spec lines this gate graded wrongly on
    # 2026-09-05, in OPPOSITE directions. A gate that can fail open and closed
    # is not a weak gate — it is unrelated to what it claims to check.

    # F1 — FAILED OPEN. In a BRE `**r247**` is "r24" then "zero or more 7s",
    # so it matched a GENESIS containing r24 and no r247, and the delivery
    # landed on a ledger that did not have the row it asserted.
    with tempfile.TemporaryDirectory() as tmp:
        spec = [l for l in GOOD if not l.startswith("POS")] + \
               ["POS thing.py|**NEW_LINE = 2**"]
        home, repo, stage = _world(tmp, spec, extra=PASS_CHK)
        r = _land(home, stage)
        check("F1 a POS whose LITERAL text is absent is refused, even though "
              "it would match as a regex",
              r.returncode != 0 and _head(repo) == "base",
              f"rc={r.returncode} head={_head(repo)!r}")

    # F2 — FAILED CLOSED. Brackets are a character class, so a NEG naming a
    # string the file does not contain matched anyway and refused a correct
    # delivery. This is the one that cost a re-cut earlier today.
    with tempfile.TemporaryDirectory() as tmp:
        spec = [l for l in GOOD if not l.startswith("NEG")] + \
               ['NEG thing.py|[ "$GO" = "y" ]']
        home, repo, stage = _world(tmp, spec, extra=PASS_CHK)
        r = _land(home, stage)
        check("F2 a NEG whose LITERAL text is absent does not trip, though "
              "its characters would match as a class",
              r.returncode == 0, f"rc={r.returncode} out={r.stdout[-120:]!r}")

    # ⚠️ F3 — AND THE GATE STILL BITES. Loosening a check that misfires is the
    # easy wrong fix; the literal form must still refuse a delivery whose
    # asserted content really is missing.
    with tempfile.TemporaryDirectory() as tmp:
        spec = [l for l in GOOD if not l.startswith("POS")] + \
               ["POS thing.py|a string that is genuinely not there"]
        home, repo, stage = _world(tmp, spec, extra=PASS_CHK)
        r = _land(home, stage)
        check("F3 ...and a genuinely absent string is still refused",
              r.returncode != 0 and _head(repo) == "base",
              f"rc={r.returncode}")

    # ══ 🔴 DL1-DL3 — `DEL` (dtp r291; D1-D3 until v1.13 / CHK.5) ══════════════════════════════════════
    # A payload only ever ADDED or overwrote. Retiring a file meant the
    # operator deleting it by hand AFTER the land — outside the gate, outside
    # the commit, and outside the row that is supposed to say what changed.
    with tempfile.TemporaryDirectory() as tmp:
        spec = GOOD + ["DEL MARKER"]
        home, repo, stage = _world(tmp, spec, extra=PASS_CHK)
        r = _land(home, stage)
        check("DL1 a DEL target is removed from the working tree",
              r.returncode == 0 and not os.path.exists(os.path.join(repo, "MARKER")),
              f"rc={r.returncode}")
        # ⚠️ AND IT IS IN THE COMMIT, not merely gone from disk. A file deleted
        # but unstaged leaves the repo dirty and the removal unrecorded.
        tracked = _run("git ls-files MARKER", cwd=repo).stdout.strip()
        check("DL1b ...and the removal is committed, not left dirty",
              tracked == "" and not _dirty(repo),
              f"tracked={tracked!r} dirty={_dirty(repo)!r}")

    # 🔴 DL2 — AN ALREADY-ABSENT TARGET IS A REFUSAL. The spec would be
    # describing a repo that does not exist, and landing it would record a
    # deletion that never happened.
    with tempfile.TemporaryDirectory() as tmp:
        spec = GOOD + ["DEL no_such_file.md"]
        home, repo, stage = _world(tmp, spec, extra=PASS_CHK)
        r = _land(home, stage)
        check("DL2 a DEL naming a file that is not there is REFUSED",
              r.returncode != 0 and _head(repo) == "base",
              f"rc={r.returncode} head={_head(repo)!r}")

    # ⚠️ DL3 — AND A SPEC WITH NO DEL IS UNAFFECTED. The directive is optional;
    # every existing delivery must behave exactly as before.
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, GOOD, extra=PASS_CHK)
        r = _land(home, stage)
        check("DL3 a delivery with no DEL still lands and deletes nothing",
              r.returncode == 0 and os.path.exists(os.path.join(repo, "MARKER")),
              f"rc={r.returncode}")

    # ══ 🔴 R1 — THE ROLLBACK'S OWN RECOVERY MUST ACTUALLY RECOVER (r293) ══
    # ⚠️ IT MUST BE READ FROM THE ROLLED-BACK REPO. The half that FAILED never
    # committed and never staged, so `git checkout -- .` works there; only the
    # half that was rolled back with `reset --soft` holds a staged payload.
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, r2, arc, bare1, bare2 = _two_half_world(
            tmp, second_check="import sys; sys.exit(1)\n")
        env = _clean_env(HOME=home, LAND_STAGE=os.path.join(tmp, "sd2"))
        out = _run(f'bash "{DEPLOY}"{_LF}', env=env).stdout
        check("R1 a rolled-back half is described as STAGED, not merely "
              "uncommitted", "STAGED" in out,
              [l for l in out.splitlines() if "soft:" in l][:1])
        staged = _run("git diff --cached --name-only", cwd=repo).stdout.strip()
        check("R1b ...because it demonstrably is", bool(staged),
              staged.replace("\n", " ")[:60])
        # 🔴 R1c WAS ASSERTING A COMMAND r360 DELETED, AND COULD NEVER PASS
        # AGAIN (r372 / LAND.9). It looked for a recovery line containing
        # `git clean -fd`; LAND.2 removed that from every printed recipe
        # because it deletes untracked files anywhere in the tree — the
        # `handoffs/` inbox included — and the extract creates none needing
        # removal. So this check went stale at r360 and nobody saw it, because
        # the harness had ALREADY been dead since r316. A dead gate does not
        # merely stop protecting; it HIDES the next check that rots inside it.
        # It now asserts what LAND.3 actually requires: a scoped recovery that
        # UNSTAGES first, because `git checkout -- .` alone copies the index
        # back over the working tree and restores what it meant to discard.
        line = ""
        for ln in out.splitlines():
            t = ln.strip()
            if t.startswith("cd ") and "git reset" in t and "git checkout --" in t:
                line = t
        check("R1c ...and a SCOPED recovery command is offered — one that "
              "unstages before it checks out", bool(line), line[:72])
        # ⚠️ R1d IS THE OTHER HALF, AND IT IS CHECKED ON THE OUTPUT RATHER THAN
        # THE SOURCE ON PURPOSE (§20). `land.sh` NAMES `git clean -fd` three
        # times in comments explaining why it is gone — a source-text canary
        # would trip on the very documentation Rule 5 requires. What must be
        # true is that it never reaches the operator's screen.
        # ⚠️ R1e, NOT R1d — r372 SHIPPED A DUPLICATE ID AND THIS IS THE
        # CORRECTION (§0.1: a correction earns its own revision and says what
        # went wrong). I added a check called R1d without reading that one
        # already existed twelve lines below, so "R1d failed" named two
        # different assertions. That is DOC.23's finding one file over — an id
        # is the only handle a check has, and a duplicate makes a red report
        # ambiguous forever, silently.
        check("R1e ...and `git clean -fd` is never printed to the operator",
              "clean -fd" not in out,
              [l.strip()[:60] for l in out.splitlines() if "clean -fd" in l][:1])
        if line:
            _run(line)
            # 🔑 ASSERTED ON THE REPO, NOT THE WORDING. Grepping the message for
            # "reset" would pass against any sentence containing the word.
            check("R1d ...and running exactly that leaves it clean — nothing "
                  "staged, nothing in the tree",
                  _dirty(repo) == "", f"still: {_dirty(repo)!r}")

    # ══ 🔴 G1/G2 — THE MAPS MUST DESCRIBE THE TREE THAT IS COMMITTED ══════
    # r278 deleted `tests/check_no_regime.py`. The map was regenerated while
    # the file still existed, DEL then removed it, and the repo's pre-commit
    # hook regenerated, found drift and refused. The land command's own
    # artifact disagreed with the tree it was committing.
    # ⚠️ THIS FIXTURE INSTALLS A PRE-COMMIT HOOK, because the absence of one is
    # the reason the sandbox certified a broken lander. A fixture simpler than
    # production passes for the wrong reason.
    with tempfile.TemporaryDirectory() as tmp:
        spec = GOOD + ["DEL MARKER"]
        home, repo, stage = _world(tmp, spec, extra=PASS_CHK)
        hook = os.path.join(repo, ".git", "hooks", "pre-commit")
        with open(hook, "w") as f:
            # Stands in for check_land_discipline's FILE_MAP arm: refuse the
            # commit if a DEL'd path is still named in the generated artifact.
            f.write("#!/bin/sh\n"
                    "if [ -f generated_map.txt ] && grep -q MARKER generated_map.txt; then\n"
                    "  echo 'pre-commit: map names a file that is gone'; exit 1\n"
                    "fi\nexit 0\n")
        os.chmod(hook, 0o755)
        # A stand-in generator: the lander runs it, and it must see the tree
        # AFTER the DEL.
        gen = os.path.join(repo, "tests", "gen_file_map.py")
        os.makedirs(os.path.dirname(gen), exist_ok=True)
        with open(gen, "w") as f:
            f.write("import os\n"
                    "open('generated_map.txt','w').write("
                    "'\\n'.join(sorted(os.listdir('.'))))\n")
        _run("git add -A && git commit -q -m hook", cwd=repo)
        # the hook commit moved HEAD, so the spec's BASE is now genuinely stale
        _restamp_base(os.path.join(stage, "half", "land.spec"), repo)
        r = _land(home, stage)
        check("G1 a delivery that DELETES a file still commits — the map is "
              "generated after the removal",
              r.returncode == 0, f"rc={r.returncode} {r.stdout[-90:]!r}")
        check("G2 ...and the generated artifact does not name the deleted file",
              "MARKER" not in open(os.path.join(repo, "generated_map.txt")).read())

    # ══ 🔴 P1 — THE BAR IS SILENT WHEN STDOUT IS NOT A TTY ═══════════════
    # Every land is read through a pipe. A bar that wrote `\r` and padding into
    # that would corrupt the very output the operator uses to judge the land —
    # worse than having no bar at all.
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, GOOD, extra=PASS_CHK)
        r = _land(home, stage)
        out = r.stdout + r.stderr
        check("B1 a piped land emits no carriage returns", "\r" not in out,
              repr(out[:40]))
        check("B1b ...and no bar characters leak into the transcript",
              "[====" not in out and "....]" not in out)
        # ⚠️ AND THE LAND STILL SUCCEEDS — the bar must be decoration only.
        check("B1c ...and the land itself is unaffected", r.returncode == 0,
              f"rc={r.returncode}")

    # ══ 🔴 SP — THE LANDER SWEEPS THE TARGET REPO'S SHELL (r373 / SH.2) ═══
    # DRIVEN, NEVER GREPPED. Asserting land.sh CONTAINS the call would pass
    # against a call that never runs — §21, and the r201 shape §0.6 names.
    # ⚠️ SP-PREFIXED because A/B/C/D/F/G/L/M/P/R are taken and this file
    # already carries duplicate D1/D2/D3 across two sections; a new series
    # should not add a fourth ambiguous id.
    with tempfile.TemporaryDirectory() as tmp:
        # r65's exact shape: a changelog line that lost its leading `#`.
        BROKEN = ("#!/usr/bin/env bash\n"
                  "v4.1  2026-08-25  r65 EXORCISM: schema (delivery).\n"
                  "echo hi\n")
        home, repo, stage = _world(tmp, GOOD,
                                   extra=dict(PASS_CHK, **{"bad.sh": BROKEN}))
        before = _head(repo)
        r = _land(home, stage)
        out = r.stdout + r.stderr
        check("SP1 a payload carrying an unparseable .sh REFUSES the land",
              r.returncode != 0, f"rc={r.returncode}")
        # ⚠️ SP1b's FIRST CUT PASSED FOR THE WRONG REASON. It asserted only
        # that "bad.sh" appeared in the output — and it does anyway, from the
        # land's own handling of the payload, so it was green at HEAD where the
        # sweep did not exist. A check that cannot fail proves nothing (§0.4).
        # It now requires the sweep's OWN banner alongside the filename, so it
        # can only pass when the refusal actually came from the shell check.
        check("SP1b ...and the refusal comes from the sweep and NAMES the file",
              "check_shell_parses" in out and "bad.sh" in out,
              f"sweep={'check_shell_parses' in out} named={'bad.sh' in out}")
        check("SP1c ...and the refused land moved no commit",
              _head(repo) == before, f"{before!r} -> {_head(repo)!r}")

    # ⚠️ THE CONTROL CARRIES AS MUCH WEIGHT AS THE RED. A sweep that refused
    # everything would satisfy SP1 on its own, so a payload whose shell PARSES
    # must still land — otherwise the gate is breakage wearing a checker's name.
    with tempfile.TemporaryDirectory() as tmp:
        OKSH = "#!/usr/bin/env bash\n# v1.0 (2026-09-12) — fine.\necho hi\n"
        home, repo, stage = _world(tmp, GOOD,
                                   extra=dict(PASS_CHK, **{"good.sh": OKSH}))
        r = _land(home, stage)
        check("SP2 a payload whose shell parses still lands",
              r.returncode == 0, f"rc={r.returncode}")

    # ══ 🔴 F4/F5 — AN ASSERTION THAT STARTS WITH `-` (r374 / LAND.10) ═════
    # DEP.2's SUCCESSOR, AND THE SAME SENTENCE APPLIES. That row fixed
    # `grep -q` -> `grep -qF` after the gate failed OPEN on one delivery and
    # CLOSED on another; this is the next instance of the same shape. The call
    # was `grep -qF "$p" "$file"` with NO `--`, so any assertion whose text
    # begins with `-` is parsed as a grep OPTION, not a pattern:
    #   NEG  -> grep exits 2, `if grep -q` is false, the gate concludes ABSENT
    #           and the assertion CAN NEVER FIRE. Fails OPEN, silently.
    #   POS  -> grep exits 2, `! grep -q` is true, the gate reports MISSING and
    #           REFUSES a correct delivery. Fails CLOSED.
    # ⚠️ AND `2>/dev/null` HID grep's OWN "invalid option" MESSAGE, so neither
    # direction said why — §0.5, silence turning a broken check into a
    # plausible one. Found because a real r374 assertion began with `-c `.
    with tempfile.TemporaryDirectory() as tmp:
        DASH = 'tmux new-session -s "$NEW" -c /home/ubuntu/options-trader-v4\n'
        spec = [l for l in GOOD if not l.startswith("NEG ")] + [
            "POS dash.sh|-c /home/ubuntu/options-trader-v4",
            "NEG dash.sh|-c /home/ubuntu/NOT-THERE",
        ]
        home, repo, stage = _world(tmp, spec,
                                   extra=dict(PASS_CHK, **{"dash.sh": DASH}))
        r = _land(home, stage)
        out = r.stdout + r.stderr
        # the POS text IS in the payload, so a correct gate lands it
        check("F4 a POS whose text begins with `-` is FOUND, not read as a "
              "grep option", r.returncode == 0 and "MISSING in dash.sh" not in out,
              f"rc={r.returncode} {out[-90:]!r}")

    with tempfile.TemporaryDirectory() as tmp:
        DASH = 'tmux new-session -s "$NEW" -c /home/ubuntu/options-trader-v4\n'
        spec = [l for l in GOOD if not l.startswith("NEG ")] + [
            # this text IS present, so the NEG must FIRE and refuse the land
            "NEG dash.sh|-c /home/ubuntu/options-trader-v4",
        ]
        home, repo, stage = _world(tmp, spec,
                                   extra=dict(PASS_CHK, **{"dash.sh": DASH}))
        before = _head(repo)
        r = _land(home, stage)
        out = r.stdout + r.stderr
        check("F5 a NEG whose text begins with `-` still FIRES — it must not "
              "silently read as absent", r.returncode != 0, f"rc={r.returncode}")
        check("F5b ...and it says which file still carries it",
              "STILL PRESENT in dash.sh" in out, out[-90:])
        check("F5c ...and nothing was committed", _head(repo) == before)

    # ══ O1-O4 — THE RESOLVER WITH TWO MARKER-MATCHING CHECKOUTS (v1.18 / OPS.19) ═══════════
    def _twin(home, name):
        """A second checkout under `home` carrying the same marker, with its own bare remote."""
        repo2 = os.path.join(home, name)
        bare2 = os.path.join(home, f"{name}-remote.git")
        os.makedirs(os.path.join(repo2, "docs"))
        with open(os.path.join(repo2, "MARKER"), "w") as f:
            f.write("marker\n")
        with open(os.path.join(repo2, "thing.py"), "w") as f:
            f.write("# thing.py — v1.0\n# v1.0 (2026-08-01) — base.\nOLD_LINE = 1\n")
        _run("git init -q -b main .", cwd=repo2)
        _run("git config user.email t@t; git config user.name t", cwd=repo2)
        _run("git add -A; git commit -q -m base", cwd=repo2)
        _run(f'git init -q --bare "{bare2}"')
        _run(f'git remote add origin "{bare2}"; git push -q origin main; '
             f"git branch -q --set-upstream-to=origin/main main", cwd=repo2)
        return repo2, bare2

    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, GOOD, extra=PASS_CHK)
        # "aaa" sorts BEFORE "myrepo": the old resolver would have landed into it
        twin, _ = _twin(home, "aaa-clone")
        b1, b2 = _head(repo), _head(twin)
        r = _land(home, stage)
        out = r.stdout + r.stderr
        check("O1 two checkouts carry the markers and the spec names no ORIGIN -> REFUSED",
              r.returncode != 0 and "AMBIGUOUS" in out, f"rc={r.returncode} {out[-160:]}")
        check("O1b ...both checkouts are named", "aaa-clone" in out and "myrepo" in out, out[-200:])
        check("O1c ...and neither tree moved or is dirty",
              _head(repo) == b1 and _head(twin) == b2 and not _dirty(repo) and not _dirty(twin))

    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, GOOD, extra=PASS_CHK)
        twin, bare2 = _twin(home, "aaa-clone")
        # a BASE for the twin, since the land is meant to go there
        spec_p = os.path.join(stage, "half", "land.spec")
        lines = [l for l in open(spec_p).read().splitlines() if not l.startswith("BASE ")]
        lines.insert(1, f"BASE {_head_sha(twin)}")
        lines.insert(1, f"ORIGIN {os.path.basename(bare2)[:-4]}")      # the twin's remote, by its path suffix
        with open(spec_p, "w") as f:
            f.write("\n".join(lines) + "\n")
        b1 = _head(repo)
        r = _land(home, stage)
        out = r.stdout + r.stderr
        check("O2 with ORIGIN naming the second checkout's remote, the land goes THERE",
              r.returncode == 0 and "r999" in _head(twin), f"rc={r.returncode} twin={_head(twin)} {out[-160:]}")
        check("O2b ...and the first checkout (glob order's pick) is untouched",
              _head(repo) == b1 and not _dirty(repo))

    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, ["ORIGIN TX-9AI/some-other-repo"] + GOOD, extra=PASS_CHK)
        b1 = _head(repo)
        r = _land(home, stage)
        out = r.stdout + r.stderr
        check("O3 one checkout, but its origin disagrees with the declared ORIGIN -> REFUSED",
              r.returncode != 0 and "ORIGIN" in out and _head(repo) == b1 and not _dirty(repo),
              f"rc={r.returncode} {out[-160:]}")

    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, GOOD, extra=PASS_CHK)
        r = _land(home, stage)
        check("O4 one checkout and no ORIGIN -> lands as before (pre-v1.18 archives still land)",
              r.returncode == 0 and "r999" in _head(repo), f"rc={r.returncode} {_head(repo)}")

    # ══ 🔴 SK1-SK2 (v1.14 / LAND.11) — A CHECK THAT READS STDIN CANNOT SKIP THE CHECKS AFTER IT ══════════════
    SK_SPEC = [l for l in GOOD if not l.startswith("CHECK ")] + ["CHECK tests/eat.py", "CHECK tests/after.py"]
    SK_CHK = {"tests/eat.py": "import sys\nsys.stdin.read()\n",
              "tests/after.py": "import os\nopen(os.path.join(os.environ['HOME'], 'after_ran'), 'w').write('1')\n"}
    _src = open(LAND, encoding="utf-8").read()
    _old_loop = (_src.replace("read -r -u 3 line", "read -r line", 1)
                     .replace("done 3< <(grep '^CHECK'", "done < <(grep '^CHECK'", 1)
                     .replace('"$LAND_PY" "$chk" </dev/null )', '"$LAND_PY" "$chk" )', 1))   # v1.17: CHK.9's text
    _reverted = _old_loop.replace('if [ "$nchk" != "$ndecl" ]; then', "if false; then", 1)
    _mut_ok = _old_loop != _src and _reverted != _old_loop and "read -r -u 3 line" not in _old_loop

    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, SK_SPEC, extra=SK_CHK)
        r = _land(home, stage)
        out = r.stdout + r.stderr
        ran = os.path.exists(os.path.join(home, "after_ran"))
        check("SK1 a first CHECK that drains stdin does not skip the second: it runs and the land passes",
              r.returncode == 0 and ran and "check: tests/after.py PASS" in out
              and "2 of 2 declared CHECK(s) ran" in out,
              f"rc={r.returncode} after_ran={ran} {out[-200:]}")

    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, SK_SPEC, extra=SK_CHK)
        with open(os.path.join(stage, "land.sh"), "w", encoding="utf-8") as f:
            f.write(_reverted)
        r = _land(home, stage)
        ran = os.path.exists(os.path.join(home, "after_ran"))
        check("SK1b the fixture bites: under the v1.19 loop (no guard) the second CHECK never runs",
              _mut_ok and not ran, f"mutation applied={_mut_ok} after_ran={ran} rc={r.returncode}")

    with tempfile.TemporaryDirectory() as tmp:
        home, repo, stage = _world(tmp, SK_SPEC, extra=SK_CHK)
        with open(os.path.join(stage, "land.sh"), "w", encoding="utf-8") as f:
            f.write(_old_loop)
        b1 = _head(repo)
        r = _land(home, stage)
        out = r.stdout + r.stderr
        check("SK2 a lost CHECK is REFUSED by the count guard (CHECK COUNT MISMATCH), HEAD untouched",
              _mut_ok and r.returncode != 0 and "CHECK COUNT MISMATCH" in out and _head(repo) == b1,
              f"mutation applied={_mut_ok} rc={r.returncode} head_moved={_head(repo) != b1} {out[-200:]}")

    _vp()                                   # v1.17 (CHK.9)
    _rx()                                   # v1.16 (LAND.14)
    print()
    if _fails:
        print(f"FAILED {len(_fails)}: " + ", ".join(_fails))
        return 1
    print("check_land_sh: ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
