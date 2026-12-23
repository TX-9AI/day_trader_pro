#!/usr/bin/env bash
# day_trader_pro/tools/install_power_audit.sh — v1.0
# v1.0 (2026-12-21) — dtp r618 / BOX.10 (the operator 2026-12-21: "page me when a box fails to shut down"). Reinstalls
#   the fleet power audit's two control units from this tree: dtp-power-audit.timer now fires at 00:20 ET (after the
#   box's 00:00 ET midnight_halt) instead of 00:05, and hourly 17:05-23:05 + 01:05-08:05 ET as before; the .service is
#   unchanged (--quiet --notify). NOT RUN BY THE LAND: the operator installs control units. Without it the code still
#   works on the old timer: the 00:05 run leaves a box to the next run (the halt may still be stopping it), so a
#   failed halt pages at 01:05 instead of 00:20.
#   Run once on control:  sudo bash /home/ubuntu/day_trader_pro/tools/install_power_audit.sh
#   Undo (00:05 again):  git -C /home/ubuntu/day_trader_pro show bbf15ba:tools/dtp-power-audit.timer \
#     | sudo tee /etc/systemd/system/dtp-power-audit.timer >/dev/null && sudo systemctl daemon-reload \
#     && sudo systemctl restart dtp-power-audit.timer
set -euo pipefail
SRC="$(dirname "$(readlink -f "$0")")"
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
for u in dtp-power-audit.service dtp-power-audit.timer; do
  install -m 0644 "$SRC/$u" "/etc/systemd/system/$u"
done
systemd-analyze verify /etc/systemd/system/dtp-power-audit.service
systemctl daemon-reload
systemctl enable dtp-power-audit.timer
systemctl restart dtp-power-audit.timer
systemctl list-timers dtp-power-audit.timer --no-pager
