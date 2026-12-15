#!/usr/bin/env bash
# day_trader_pro/tools/install_chain_capture.sh — v1.0
# v1.0 (2026-12-15) — dtp r614 / CHAIN.1 (REC-20261206-4). Installs the nightly option-chain snapshot's two control
#   timers: dtp-chain-capture.timer (Mon-Fri 15:30 ET, starts the job on SOFI) and dtp-chain-capture-check.timer
#   (Mon-Fri 16:40 ET, reads the day's manifest). NOT RUN BY THE LAND: the operator installs control units.
#   Before the first 15:30 fire the payload must be on SOFI (outside the trading window, SOFI up):
#     /home/ubuntu/day_trader_pro/venv/bin/python /home/ubuntu/day_trader_pro/tools/chain_capture_ctl.py install
#   This script refuses to enable the trigger until that copy matches (it checks over ssh as ubuntu, read only).
#   Run once on control:  sudo bash /home/ubuntu/day_trader_pro/tools/install_chain_capture.sh
#   Undo:  sudo bash /home/ubuntu/day_trader_pro/tools/install_chain_capture.sh --rollback
set -euo pipefail
SRC="$(dirname "$(readlink -f "$0")")"
UNITS="dtp-chain-capture.service dtp-chain-capture.timer dtp-chain-capture-check.service dtp-chain-capture-check.timer"
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
if [ "${1:-}" = "--rollback" ]; then
  systemctl disable --now dtp-chain-capture.timer dtp-chain-capture-check.timer 2>/dev/null || true
  for u in $UNITS; do rm -f "/etc/systemd/system/$u"; done
  systemctl daemon-reload
  echo "rolled back (SOFI:~/chain_capture is left in place; it runs only when started)"; exit 0
fi
sudo -u ubuntu mkdir -p /home/ubuntu/reviews/chain_capture
for u in $UNITS; do
  install -m 0644 "$SRC/$u" "/etc/systemd/system/$u"
done
for u in dtp-chain-capture.service dtp-chain-capture-check.service; do
  systemd-analyze verify "/etc/systemd/system/$u"
done
systemctl daemon-reload
systemctl enable --now dtp-chain-capture-check.timer
if sudo -u ubuntu /home/ubuntu/day_trader_pro/venv/bin/python -I -c '
import sys; sys.path[:0] = ["/home/ubuntu/day_trader_pro", "/home/ubuntu/day_trader_pro/tools"]
import chain_capture_ctl as C
ip, st = C.Fleet().box()
if st != "running" or not ip:
    print("SOFI is %s: cannot verify the payload now" % st); sys.exit(1)
rc, out, err = C.Fleet().ssh(ip, C.DIGEST_CMD)
bad = C.drift(C.local_digests(), C.parse_sha256sum(out))
print("payload on SOFI matches" if not bad else "payload on SOFI differs or is missing: %s" % bad)
sys.exit(1 if bad else 0)'; then
  systemctl enable --now dtp-chain-capture.timer
else
  echo "dtp-chain-capture.timer installed but NOT enabled: run chain_capture_ctl.py install (outside the trading"
  echo "window, SOFI up), then: sudo systemctl enable --now dtp-chain-capture.timer"
fi
systemctl list-timers 'dtp-chain-capture*' --no-pager
