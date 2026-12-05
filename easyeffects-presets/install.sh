#!/usr/bin/env bash
# Копирует пресеты (output + input) и импульсы (irs) в папки EasyEffects 8.x (нативный пакет и/или Flatpak).
# Опции:
#   --autoload   автоматически настроить Autoload для динамиков и микрофона через pw-dump
#   --doctor     запустить диагностику тракта (audio_doctor.py)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DO_AUTOLOAD=0
DO_DOCTOR=0

for arg in "$@"; do
  case "$arg" in
    --autoload) DO_AUTOLOAD=1 ;;
    --doctor) DO_DOCTOR=1 ;;
    *) echo "Неизвестный флаг: $arg" >&2; exit 2 ;;
  esac
done

targets=()
command -v easyeffects >/dev/null 2>&1 && targets+=("${XDG_DATA_HOME:-$HOME/.local/share}/easyeffects")
flatpak info com.github.wwmm.easyeffects >/dev/null 2>&1 && targets+=("$HOME/.var/app/com.github.wwmm.easyeffects/data/easyeffects")
[ ${#targets[@]} -eq 0 ] && { echo "EasyEffects не найден. Установите его и запустите один раз."; exit 1; }

for t in "${targets[@]}"; do
  for kind in output input; do
    mkdir -p "$t/$kind"
    cp -v "$HERE/$kind"/*.json "$t/$kind"/
  done
  if compgen -G "$HERE/irs/*.irs" >/dev/null; then
    mkdir -p "$t/irs"
    cp -v "$HERE/irs"/*.irs "$t/irs"/
  fi
done

if [ "$DO_AUTOLOAD" -eq 1 ]; then
  python3 "$HERE/tools/setup_autoload.py"
fi

if [ "$DO_DOCTOR" -eq 1 ]; then
  python3 "$HERE/tools/audio_doctor.py"
fi

echo "Готово. Перезапустите EasyEffects или выберите пресет в меню."
