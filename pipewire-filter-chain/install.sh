#!/usr/bin/env bash
# Устанавливает нативный PipeWire filter-chain для динамиков HONOR MagicBook Pro 16 (без EasyEffects).
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$HERE/honor-magicbook-pro-16-speakers.conf"
DEST_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/pipewire/pipewire.conf.d"
DEST="$DEST_DIR/90-honor-magicbook-pro-16-speakers.conf"
FORCE=0

for arg in "$@"; do
  case "$arg" in
    --force) FORCE=1 ;;
    *) echo "Неизвестный флаг: $arg" >&2; exit 2 ;;
  esac
done

if pgrep -x easyeffects >/dev/null 2>&1 && [ "$FORCE" -ne 1 ]; then
  echo "ОШИБКА: сейчас запущен EasyEffects. Чтобы избежать двойной обработки звука," >&2
  echo "сначала закройте EasyEffects (или передайте --force, если точно знаете, что делаете)." >&2
  exit 1
fi

mkdir -p "$DEST_DIR"
cp -v "$SRC" "$DEST"
systemctl --user restart pipewire pipewire-pulse wireplumber || true
echo "Готово: фильтр PipeWire установлен в $DEST"
