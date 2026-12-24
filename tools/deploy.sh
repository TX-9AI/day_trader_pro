#!/usr/bin/env bash
# day_trader_pro/tools/deploy.sh — v1.3
# v1.3 (2026-12-24) — dtp r621 / DEPLOY.1 (REC-20261223-10). NO LAND FROM THE 09:15 WAKE TO THE CLOSE ON A TRADING DAY
#   UNLESS IT REPAIRS A LIVE FAULT. 12-23 OTV5 r216 was landed and put on the fleet at 09:28-09:30 ET, across the
#   open. After the unattended refusal and before anything is found or unpacked, a run that is not --dry asks
#   deploy_window.py (the dtp root, beside this tools/ dir; the control venv when present): inside the window
#   (09:15 ET to 16:00, 13:00 on a half day, trading days only) it is REFUSED with exit 3 and nothing touched, unless
#   the invocation carries --live-fault "<reason>" (8+ characters), which is logged to logs/deploy_window.jsonl and
#   printed. A guard that cannot run refuses too (exit 3). --dry is never refused (it touches nothing). Arguments are
#   now parsed: --dry, --live-fault "<reason>" / --live-fault=<reason>, in any order; anything else exits 2 rather
#   than being ignored (a misspelt --live-fault must not look like an override).
# v1.2 (2026-09-20) — dtp r402 / LAND.6. EXPORTS `LAND_STAGE` so the repo-copy
#   fallback can actually land — it never could, and that was observed twice
#   (otv4 r293_r2 2026-09-07, r401 2026-09-20). ⚠️ AND THE FALLBACK IS NOW
#   REFUSED when the payload itself ships `tools/land.sh`, because §15's whole
#   reason for the lander travelling in the tarball is that a delivery
#   improving it must be exercised BY the improved copy. Survivable everywhere
#   else; never in the one case that would defeat the rule silently.
# v1.1 (2026-09-20) — dtp r396 / SAT.3. THE UNATTENDED GUARD. `--allowedTools "Bash,..."` grants the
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

# v1.0 (2026-09-05) — dtp r278. THE ONE THING THE OPERATOR STILL HAD TO TYPE.
#
#   Operator, 2026-09-05: a universal deploy invoked from a devtools option —
#   "it looks for a *tar* in /home/ubuntu; unpacks it, stages it, verifies that
#   the write map is bumped, the file map is bumped, the files' versioning is
#   bumped, changelog is bumped, and Genesis is appended, any smoke tests or
#   canaries are verified, and then the deployed files are git committed, and
#   upon successful ingestion, the deployment directory is cleaned up."
#
#   🔑 NINE OF THOSE TEN STAGES ALREADY EXIST IN `tools/land.sh` (dtp r235) and
#   are not rebuilt here. r278 adds the missing one (CHECK, executed) to that
#   file. THIS file is only the three things that stood between the lander and
#   a menu item, and each is a real gap rather than packaging:
#     1. FINDING the archive — the operator routinely has two pending, and
#        `land.sh`'s glob took whichever sorted first.
#     2. DISCOVERING the halves — `land.sh` takes them as arguments, so the
#        operator had to know that a given tarball was "dtp otv4" and in which
#        order. A menu item cannot ask him that.
#     3. ORDERING them — a two-repo delivery whose second half CITES the first
#        (r277's otv4 half gates on r247's GENESIS row) must not land backwards.
#
#   ⚠️ IT EXECS THE LANDER FROM THE TARBALL, NOT FROM THE REPO, when the
#   archive carries one. That is deliberate and it is r235's design: a delivery
#   that improves the lander must be landed BY the improved lander, or the
#   improvement can never be exercised on its own delivery. The repo copy is
#   the FALLBACK, which is also what makes every archive built before r278 —
#   including ones already sitting in /home/ubuntu — still land through this.
#
#   ⚠️ IT PROMPTS RATHER THAN GUESSING when more than one tarball is present.
#   The alternative is `head -1`, which is the defect r278 fixes one file over:
#   a deploy that silently picks one of two is a deploy that eventually lands
#   the wrong one and then deletes the other.
#
#   ⚠️ NOTHING HERE VERIFIES ANYTHING. Every gate lives in `land.sh` and
#   `check_land_discipline.py`. A wrapper that re-implemented one of them would
#   be a second answer to a question that already has one (WA §35), and the
#   copy people trust is the one they invoke.
#
# Usage:
#   bash tools/deploy.sh              # find, prompt if needed, land everything
#   bash tools/deploy.sh --dry        # show what it WOULD land, touch nothing
#   bash tools/deploy.sh --live-fault "<reason>"   # v1.3: inside 09:15-close, only to repair a live fault (logged)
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

HOME_DIR="${HOME:-/home/ubuntu}"
# 🔴 A UNIQUE STAGING DIR PER RUN, AND THE REASON IS NOT TIDINESS. A fixed
# /tmp/land is shared state: the lander's own selftest invokes this script, and
# a nested run would `rm -rf` the staging of the delivery currently landing —
# destroying an in-flight deploy from inside its own verification. Same class as
# a self-replacing script, which r235 already had to solve once.
# LAND_STAGE overrides it so a caller can point somewhere it controls.
STAGE="${LAND_STAGE:-$(mktemp -d /tmp/land.XXXXXX)}"
# 🔴 LAND.6 — EXPORTED, so the lander resolves halves against the directory we
# actually extracted into rather than against its own location. Without this
# the repo-copy fallback below is unreachable by construction.
export LAND_STAGE="$STAGE"
DRY=0
LIVE_FAULT=""
say() { printf '  %s\n' "$*"; }

# ── v1.3 ARGUMENTS ─────────────────────────────────────────────────────────
while [ $# -gt 0 ]; do
  case "$1" in
    --dry) DRY=1 ;;
    --live-fault)
      [ $# -ge 2 ] || { say "--live-fault needs a reason: --live-fault \"<what is broken>\""; exit 2; }
      shift; LIVE_FAULT="$1" ;;
    --live-fault=*) LIVE_FAULT="${1#--live-fault=}" ;;
    *) say "unknown argument: $1 (deploy.sh takes --dry and --live-fault \"<reason>\")"; exit 2 ;;
  esac
  shift
done

# ── v1.3 THE NO-DEPLOY WINDOW (REC-20261223-10) ────────────────────────────
# Before anything is found or unpacked. The rule lives in deploy_window.py so this, wake_and_bake and fleet.py
# answer it the same way; this only carries the reason through and refuses on anything but "allowed".
if [ "$DRY" != "1" ]; then
  DTP_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
  GPY="$DTP_ROOT/venv/bin/python"
  [ -x "$GPY" ] || GPY="$(command -v python3)"
  GARGS=(--tool deploy.sh)
  [ -n "$LIVE_FAULT" ] && GARGS+=(--live-fault "$LIVE_FAULT")
  "$GPY" "$DTP_ROOT/deploy_window.py" "${GARGS[@]}"
  grc=$?
  if [ "$grc" = "3" ]; then
    exit 3
  elif [ "$grc" != "0" ]; then
    say "🔴 REFUSED: the no-deploy window check could not run (rc $grc) - nothing touched."
    say "   Fix $DTP_ROOT/deploy_window.py, or land after the close."
    exit 3
  fi
fi

echo "======================================================"
echo " DEPLOY — land a tarball from $HOME_DIR"
echo "======================================================"

# ── 1. FIND ────────────────────────────────────────────────────────────────
# ⚠️ `.tar` AND `.tar.gz` BOTH, because the `.gz` is stripped in transit
# sometimes and not others (WA §15, amended 2026-08-24: the strip is not an
# invariant). Newest first, so the prompt's default is the obvious one.
mapfile -t ARCS < <(ls -1t "$HOME_DIR"/*.tar "$HOME_DIR"/*.tar.gz 2>/dev/null)
if [ "${#ARCS[@]}" -eq 0 ]; then
  say "no .tar or .tar.gz in $HOME_DIR — nothing to land."
  exit 1
fi

ARCHIVE="${ARCS[0]}"
if [ "${#ARCS[@]}" -gt 1 ]; then
  echo
  say "${#ARCS[@]} archives present. Which one?"
  i=0
  for a in "${ARCS[@]}"; do
    i=$((i+1)); printf '    %d) %s  (%s)\n' "$i" "$(basename "$a")" \
      "$(date -r "$a" '+%b %d %H:%M' 2>/dev/null)"
  done
  printf '    0) cancel\n'
  read -r -p "  choice [1]: " pick
  pick="${pick:-1}"
  [ "$pick" = "0" ] && { say "cancelled — nothing touched."; exit 1; }
  case "$pick" in
    ''|*[!0-9]*) say "not a number — cancelled."; exit 1 ;;
  esac
  [ "$pick" -ge 1 ] && [ "$pick" -le "${#ARCS[@]}" ] || { say "out of range — cancelled."; exit 1; }
  ARCHIVE="${ARCS[$((pick-1))]}"
fi
say "archive: $ARCHIVE"

# ── 2. UNPACK ──────────────────────────────────────────────────────────────
# `tar xf`, never `xzf` — it sniffs the compression, and the arriving NAME may
# lie about it. The 2026-07-25 breakage was the extract flag, not the payload.
# A stale staging dir is removed first: `tar xf` over one silently leaves the
# previous delivery's files beside the new ones, which is the shape of "the fix
# appears not to have shipped".
# The dir may already exist (mktemp made it, or LAND_STAGE named it); empty it
# so a previous delivery's files cannot sit beside this one's — that is the
# shape of "the fix appears not to have shipped".
rm -rf "${STAGE:?}"/* "${STAGE:?}"/.[!.]* 2>/dev/null
mkdir -p "$STAGE"
tar xf "$ARCHIVE" -C "$STAGE" || { say "EXTRACT FAILED — nothing staged."; exit 1; }

# ── 3. DISCOVER AND ORDER THE HALVES ───────────────────────────────────────
# A half is a directory carrying a land.spec. Anything else in the archive is
# not a half — the lander itself, most obviously — and saying so beats assuming
# every directory is one.
declare -a HALVES=()
for dir in "$STAGE"/*/; do
  [ -f "${dir}land.spec" ] || continue
  h="$(basename "$dir")"
  ord="$(grep -m1 '^ORDER ' "${dir}land.spec" 2>/dev/null | cut -d' ' -f2)"
  case "$ord" in ''|*[!0-9]*) ord=50 ;; esac
  HALVES+=("$ord|$h")
done
if [ "${#HALVES[@]}" -eq 0 ]; then
  say "this archive carries no half with a land.spec."
  say "A delivery with no content gate is the one you most want stopped."
  say "staging KEPT at $STAGE so nothing has to be re-downloaded."
  exit 1
fi
mapfile -t ORDERED < <(printf '%s\n' "${HALVES[@]}" | sort -t'|' -k1,1n -k2,2 | cut -d'|' -f2)
say "halves: ${ORDERED[*]}"
for h in "${ORDERED[@]}"; do
  rev="$(grep -m1 '^REV ' "$STAGE/$h/land.spec" | cut -d' ' -f2-)"
  say "  $h -> ${rev:-<no REV — this half will be refused>}"
done

# ── 4. HAND OFF ────────────────────────────────────────────────────────────
# 🔑 THE LANDER FROM THE ARCHIVE WINS. A delivery that improves land.sh has to
# be landed by the improved copy or the improvement is never exercised on the
# one delivery that could prove it. The repo copy is the fallback, which is
# what keeps archives cut before r278 landing through this item unchanged.
LANDER="$STAGE/land.sh"
SRC="the archive"
if [ ! -f "$LANDER" ]; then
  # 🔴 REFUSED WHEN THE PAYLOAD ITSELF CHANGES THE LANDER (WA §15, LAND.6).
  # §15's reason for the lander travelling in the tarball is that "a delivery
  # that improves the lander must be landed BY the improved copy or the
  # improvement is never exercised on the one delivery that could prove it."
  # A missing lander is now survivable, so it must NOT be survivable in the one
  # case where it would silently defeat that property.
  for _h in "${ORDERED[@]}"; do
    if [ -f "$STAGE/$_h/tools/land.sh" ]; then
      echo
      say "REFUSED: this archive SHIPS tools/land.sh but does not carry land.sh"
      say "         at its root, so it would be landed by the OLD lander and the"
      say "         change would never be exercised (WA §15)."
      say "         Re-cut with the new land.sh at the archive root."
      exit 1
    fi
  done
  LANDER="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/land.sh"
  SRC="this checkout (the archive carries none — WA §15 wants it in the tarball)"
fi
say "lander: $SRC"

if [ "$DRY" = "1" ]; then
  echo
  say "--dry: nothing extracted into a repo, nothing committed, nothing deleted."
  say "staging left at $STAGE for inspection."
  exit 0
fi

# LAND_ARCHIVE names the file so the lander's cleanup deletes the one that was
# actually landed rather than whichever its own glob happens to match first.
echo
LAND_ARCHIVE="$ARCHIVE" bash "$LANDER" "${ORDERED[@]}"
exit $?
