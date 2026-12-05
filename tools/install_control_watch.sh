#!/usr/bin/env bash
# day_trader_pro/tools/install_control_watch.sh — v1.0
# v1.0 (2026-12-03) — dtp r596 / WATCH.1. Installs control's must-not-miss routines as system timers (REC-20261201-3,
#   REC-20261201-4 item 2), replacing the interactive session's session-only crons:
#     dtp-live-check     09:27 ET weekdays            tools/control_watch.py live-check
#     dtp-router-watch   every 2 min 09:00-16:58 ET   tools/control_watch.py router-watch (acts 09:25 to close+5)
#     dtp-stall-check    hourly at :43                tools/control_watch.py stall
#     dtp-heartbeat      every 5 min 09:00-16:00 ET   tools/control_watch.py heartbeat (acts 09:30 to the close)
#     dtp-fwd-score-1    18:41 ET weekdays            tools/forward_scoring.py --part 1
#     dtp-fwd-score-2    18:49 ET weekdays            tools/forward_scoring.py --part 2
#   Holidays, half days and the exact windows are the scripts' (market_calendar). NOT RUN BY THE LAND.
#   Run once on control:  sudo bash /home/ubuntu/day_trader_pro/tools/install_control_watch.sh
#   Undo:  sudo systemctl disable --now dtp-live-check.timer dtp-router-watch.timer dtp-stall-check.timer \
#            dtp-heartbeat.timer dtp-fwd-score-1.timer dtp-fwd-score-2.timer
set -euo pipefail
SRC="$(dirname "$(readlink -f "$0")")"
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
UNITS="dtp-live-check dtp-router-watch dtp-stall-check dtp-heartbeat dtp-fwd-score-1 dtp-fwd-score-2"
for u in $UNITS; do
  install -m 0644 "$SRC/$u.service" "/etc/systemd/system/$u.service"
  install -m 0644 "$SRC/$u.timer" "/etc/systemd/system/$u.timer"
done
sudo -u ubuntu mkdir -p /home/ubuntu/day_trader_pro/var/control_watch
for u in $UNITS; do systemd-analyze verify "/etc/systemd/system/$u.service"; done
systemctl daemon-reload
for u in $UNITS; do systemctl enable --now "$u.timer"; done
systemctl list-timers $(for u in $UNITS; do printf '%s.timer ' "$u"; done) --no-pager
