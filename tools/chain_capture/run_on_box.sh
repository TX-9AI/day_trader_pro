#!/usr/bin/env bash
# run_on_box.sh v0.2 — run chain_capture.py ON A FLEET BOX with that box's own credentials and S3 role.
# v0.2 2026-12-15 dtp r614 / CHAIN.1: one run at a time (flock on logs/.run.lock; a second start exits 3 and says so),
#      so a repeated trigger never doubles the broker REST load. Shipped from dtp tools/chain_capture/.
# The two TastyTrade values go from the box's optionsbot unit straight into the python process's stdin: nothing is
# printed, nothing is written to disk, nothing passes through control. Usage (on the box, from ~/chain_capture):
#   bash run_on_box.sh --dry-run            # SPY + AAPL now, local files in ~/chain_capture/out, no S3
#   bash run_on_box.sh                      # the nightly run (phase A now, phase B at --at), uploads to S3
set -uo pipefail
cd "$(dirname "$0")" || exit 9
UNIT=/etc/systemd/system/optionsbot.service
PY=/home/ubuntu/options-trader/venv/bin/python
[ -x "$PY" ] || { echo "no box venv at $PY"; exit 9; }
mkdir -p logs
LOG="logs/$(TZ=America/New_York date +%F).log"
exec 9>logs/.run.lock
flock -n 9 || { echo "$(TZ=America/New_York date +%T) [REFUSE] chain_capture already running on this box" | tee -a "$LOG"; exit 3; }
# hard ceiling: 75 min from start (phase A ~3 min + wait + phase B); a stuck run never outlives the evening
sudo grep -E '^Environment="?(TT_CLIENT_SECRET|TT_REFRESH_TOKEN)=' "$UNIT" \
  | timeout 75m nice -n 10 "$PY" -I chain_capture.py --creds-stdin "$@" 2>&1 | tee -a "$LOG"
exit "${PIPESTATUS[1]}"
