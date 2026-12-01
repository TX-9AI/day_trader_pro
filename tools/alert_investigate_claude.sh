#!/bin/bash
# day_trader_pro/tools/alert_investigate_claude.sh — v1.0
# v1.0 (2026-12-01) — dtp r592 / ROUTE.3 — new: the headless read alert_investigate.py asks for after its probe.
# alert_investigate_claude.sh PROMPT_FILE [TIMEOUT_S] — ONE headless, read-only `claude -p` for alert_investigate.py.
# The finding goes to stdout, nothing else does (claude's stderr and the auth line go to the log). The OAuth token comes
# through tools/claude_auth.sh to the claude child only (a failed fetch is the stored login). No write / shell / web
# tool: --allowedTools Read, run from the caller's empty scratch dir. A hard `timeout`; rc 124 on the budget.
# ALERT_INVESTIGATE_CLAUDE names an injected claude (a gate); its log is data/alert_router/investigate_claude.log.
set -u
PF="${1:?prompt file}"; MAX_S="${2:-60}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG="${ALERT_INVESTIGATE_LOG:-$HERE/../data/alert_router/investigate_claude.log}"
mkdir -p "$(dirname "$LOG")" 2>/dev/null
CLAUDE_BIN="${ALERT_INVESTIGATE_CLAUDE:-claude}"
# the router's unit PATH has no ~/.local/bin; the name stays `claude` so claude_auth.sh fetches the token
export PATH="$PATH:$HOME/.local/bin"
. "$HERE/claude_auth.sh" 2>/dev/null || {
  claude_auth_prepare() { echo "$(date -u +%FT%TZ) claude auth: helper missing, using stored login (auth=stored_login)" >> "${2:-/dev/null}"; }
  claude_auth_run() { "$@"; }; claude_auth_forget() { :; }; }
[ -f "$PF" ] || { echo "$(date -u +%FT%TZ) no prompt file" >> "$LOG"; exit 2; }
claude_auth_prepare "$CLAUDE_BIN" "$LOG"
rc=0
claude_auth_run timeout "$MAX_S" "$CLAUDE_BIN" -p "$(cat "$PF")" --allowedTools "Read" 2>>"$LOG" || rc=$?
claude_auth_forget
echo "$(date -u +%FT%TZ) investigate claude rc=$rc" >> "$LOG"
exit "$rc"
