# day_trader_pro/tools/claude_auth.sh — v1.0 (SOURCED, never run)
# v1.0 (2026-11-30) — dtp r590 / AUTH.1. CONTROL'S UNATTENDED `claude -p` JOBS USE THE LONG-LIVED OAUTH TOKEN.
#   The claude.ai sign-in that ~/.claude holds expires 2026-12-03..12-06; the operator stored a one-year
#   `claude setup-token` token in SSM SecureString /otv/control/claude_oauth_token (us-east-2) and granted control's
#   role read on 2026-11-30. tools/saturday_brief.sh, tools/daily_recap.sh and tools/nightly_review.sh source this file
#   and start claude through claude_auth_run, so CLAUDE_CODE_OAUTH_TOKEN (which claude prefers over the stored /login)
#   is in the claude child's environment and nowhere else.
#
#   claude_auth_prepare BIN LOG   fetch the token at run time; sets CLAUDE_AUTH_SOURCE to oauth_token or stored_login
#                                 and appends ONE line to LOG naming the source (never the value). Always returns 0:
#                                 a failed fetch falls back to the stored login, it never fails the job.
#   claude_auth_run CMD [ARG..]   run CMD with CLAUDE_CODE_OAUTH_TOKEN in ITS environment only (when a token is held)
#   claude_auth_forget            drop the held token
#
#   🔑 THE SECRET'S RULES. Held in a shell variable that is NOT exported (no other child inherits it), passed to the
#   claude child as an environment assignment on its own command line (env, not argv: `ps` never shows it), never
#   written to a file, a log, a ledger, stdout or stderr. The fetch's stderr is discarded whole (an error text is never
#   repeated); xtrace is switched off inside these functions. A token already in the caller's environment is unset, so
#   the reported source is the truth. No `--bare`: it ignores CLAUDE_CODE_OAUTH_TOKEN.
#   🔑 A GATE NEVER FETCHES THE REAL TOKEN. When the job's claude binary is injected (anything but the default
#   `claude`) and CLAUDE_AUTH_AWS is not set, no fetch is made (source stored_login): the checkers that drive these
#   wrappers with a fake claude on control's own role never pull the secret. CLAUDE_AUTH_AWS names the aws binary
#   (default `aws`); a gate sets it to a stub.

CLAUDE_AUTH_PARAM="/otv/control/claude_oauth_token"
CLAUDE_AUTH_REGION="us-east-2"
CLAUDE_AUTH_SOURCE="stored_login"
_CLAUDE_AUTH_TOK=""

claude_auth_prepare() {
  { case $- in *x*) set +x; local _cax=1 ;; *) local _cax= ;; esac; } 2>/dev/null
  local _bin="${1:-claude}" _log="${2:-/dev/null}" _tok="" _rc=0 _ws=""
  unset CLAUDE_CODE_OAUTH_TOKEN
  _CLAUDE_AUTH_TOK=""; CLAUDE_AUTH_SOURCE="stored_login"
  if [ -z "${CLAUDE_AUTH_AWS:-}" ] && [ "$_bin" != "claude" ]; then
    echo "$(date -u +%FT%TZ) claude auth: auth=stored_login (an injected claude binary; no token fetch)" >> "$_log"
    [ -n "$_cax" ] && set -x; return 0
  fi
  _tok="$(timeout 30 "${CLAUDE_AUTH_AWS:-aws}" ssm get-parameter --region "$CLAUDE_AUTH_REGION" \
          --name "$CLAUDE_AUTH_PARAM" --with-decryption --query Parameter.Value --output text 2>/dev/null </dev/null)" \
    || _rc=$?
  # A token never holds whitespace; the stored value as put on 2026-11-30 is the 108-character token wrapped over two
  # lines (a newline and an indent from the terminal it was copied from), so every whitespace character is removed.
  case "$_tok" in *[[:space:]]*) _tok="${_tok//[[:space:]]/}"; _ws="; whitespace in the stored value removed" ;; esac
  if [ "$_rc" = 0 ] && [ "$_tok" != "None" ] && [[ "$_tok" =~ ^[A-Za-z0-9._~+/=-]{20,}$ ]]; then
    _CLAUDE_AUTH_TOK="$_tok"; CLAUDE_AUTH_SOURCE="oauth_token"
    echo "$(date -u +%FT%TZ) claude auth: auth=oauth_token (SSM $CLAUDE_AUTH_PARAM$_ws)" >> "$_log"
  else
    echo "$(date -u +%FT%TZ) claude auth: token fetch failed, using stored login (auth=stored_login)" >> "$_log"
  fi
  _tok=""
  [ -n "$_cax" ] && set -x; return 0
}

claude_auth_run() {
  { case $- in *x*) set +x; local _cax=1 ;; *) local _cax= ;; esac; } 2>/dev/null
  local _rc=0
  if [ -n "${_CLAUDE_AUTH_TOK:-}" ]; then
    CLAUDE_CODE_OAUTH_TOKEN="$_CLAUDE_AUTH_TOK" "$@" || _rc=$?
  else
    "$@" || _rc=$?
  fi
  [ -n "$_cax" ] && set -x; return "$_rc"
}

claude_auth_forget() { _CLAUDE_AUTH_TOK=""; }
