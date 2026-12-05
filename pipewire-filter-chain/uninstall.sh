#!/usr/bin/env bash
# Удаляет нативный PipeWire filter-chain для динамиков HONOR MagicBook Pro 16.
set -euo pipefail

DEST="${XDG_CONFIG_HOME:-$HOME/.config}/pipewire/pipewire.conf.d/90-honor-magicbook-pro-16-speakers.conf"
if [ -f "$DEST" ]; then
  rm -v "$DEST"
  systemctl --user restart pipewire pipewire-pulse wireplumber || true
  echo "Готово: фильтр PipeWire удалён."
else
  echo "Файл $DEST не найден, удалять нечего."
fi
