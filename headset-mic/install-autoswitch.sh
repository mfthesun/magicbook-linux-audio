#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"

mkdir -p "$HOME/.local/bin" "$HOME/.config/systemd/user"
install -m 755 "$HERE/honor-headset-mic-switch.py" "$HOME/.local/bin/honor-headset-mic-switch.py"
install -m 644 "$HERE/honor-headset-mic-switch.service" "$HOME/.config/systemd/user/honor-headset-mic-switch.service"

systemctl --user daemon-reload
systemctl --user enable honor-headset-mic-switch.service
systemctl --user restart honor-headset-mic-switch.service
systemctl --user --no-pager status honor-headset-mic-switch.service | tail -n 8
