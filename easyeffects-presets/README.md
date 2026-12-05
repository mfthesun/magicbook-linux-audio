# Пресеты EasyEffects 8.x — Honor MagicBook Pro 16 (2024), Sony WH-1000XM5, Realme Buds Air 7 Pro

Формат пресетов проверен по исходникам EasyEffects **8.2.9** и обновлён под схему **8.3.3** (включая `blocklist`, `compressor#0.hold` и `compressor#0.dry-wet-balance`): ключи, названия режимов и диапазоны значений сверены с бинарником и `.ttl` из Flatpak `com.github.wwmm.easyeffects`. **EasyEffects 7.x эти файлы не загрузит** — форматы 7 и 8 несовместимы.

## Что внутри

| Пресет | Цепочка | Для чего |
|---|---|---|
| **Honor MagicBook Pro 16 Reconstructed - Standard / Cinema / Music** | `bass_enhancer` → `compressor` → `equalizer` (Histen + Awinic `DarwinMec`) → `crosstalk_canceller` → `stereo_tools` → `limiter` | **рекомендуемый реконструированный тракт** (CC0-1.0, см. ниже) |
| **Honor MagicBook Pro 16 Factory - Standard / Movie / Voice** | HPF 90 Гц 24 дБ/окт → заводской EQ из драйвера Honor (`Darwin`) → компрессор → Limiter | базовый заводской EQ для всех 6 динамиков |
| **Honor MagicBook Pro 16 Mic - Calls (DeepFilterNet)** (вход) | HPF 90 Гц → DeepFilterNet → EQ (разборчивость) → компрессор → Limiter | встроенный микрофон: более естественный голос (EasyEffects 8.3.3, CC0-1.0) |
| **Honor MagicBook Pro 16 Mic - Calls** (вход) | HPF 90 Гц → RNNoise → EQ (разборчивость) → компрессор → Limiter | встроенный микрофон: классический вариант с RNNoise (обновлён под 8.3.3) |
| **Sony WH-1000XM5 - Music** | AutoEQ (oratory1990, цель Harman) → Limiter | эталонное звучание |
| **Sony WH-1000XM5 - Music (alt Rtings)** | AutoEQ (Rtings, B&K 5128) → Limiter | альтернативная коррекция по другому стенду — сравните с основной |
| **Sony WH-1000XM5 - Music+ GentleDynamics** | 18 Гц HPF → 8-полосный MBC GentleDynamics → AutoEQ → Limiter | «живее» и детальнее на тихой громкости |
| **Sony WH-1000XM5 - Movie** | компрессор диалогов → AutoEQ → Crossfeed → Limiter | фильмы: ровная громкость речи, меньше «звука внутри головы» |
| **Realme Buds Air 7 Pro - Music / Music+ / Movie (ANC on)** | то же, AutoEQ по замеру с ANC | с включённым шумодавом |
| **Realme Buds Air 7 Pro - Music / Music+ / Movie (ANC off)** | то же, AutoEQ по замеру без ANC | с выключенным шумодавом / прозрачностью |

Источники коррекции: AutoEq — `oratory1990/Sony WH-1000XM5`, `Rtings/Sony WH-1000XM5`, `Regan Cipher/realme Buds Air 7 Pro (ANC on|off)`. Предусилитель (Preamp) из AutoEq стоит в Input gain эквалайзера, фильтры — в режиме `APO (DR)`, как делает встроенный импорт EasyEffects.
MBC в «Music+» взят из [GentleDynamics](https://github.com/droidwayin/GentleDynamics) (GPL-3.0) и поставлен **перед** AutoEQ, как рекомендует автор.

**Про ANC у XM5.** В AutoEq есть только замеры XM5 в стандартном режиме (с шумоподавлением). У накладных XM5 разница ANC on/off в АЧХ заметно меньше, чем у внутриканальных, поэтому отдельного пресета «ANC off» нет — если без ANC покажется меньше баса, просто используйте «Music+».

## Установка (Ubuntu 26.04)

1. Проверьте версию: `easyeffects --version` (или `apt policy easyeffects`). Нужна **8.x**. Если в репозитории 7.x — поставьте Flatpak: `flatpak install flathub com.github.wwmm.easyeffects`.
2. Для полного набора плагинов: `sudo apt install lsp-plugins-lv2 calf-plugins zam-plugins mda-lv2` (в EE 8 большая часть эффектов уже встроена, но лишним не будет).
3. Распакуйте архив и запустите `./install.sh` — он скопирует пресеты (`output` и `input`) в папки EasyEffects (нативную и/или Flatpak). Можно и вручную: *Presets → Import*.
4. В настройках EasyEffects включите **Launch at startup / Background service**, иначе после закрытия окна обработка остановится.

## Автозагрузка по устройству

*Presets → Autoload*: привяжите «Honor … Factory - Standard» к встроенным динамикам, «Sony WH-1000XM5 - Music» — к XM5, «Realme … (ANC on)» — к Realme, а на вкладке Input — «Honor … Mic - Calls» к встроенному микрофону. Сценарии (Movie/Voice) переключайте вручную или через GNOME-расширение *EasyEffects Preset Selector*.

## Настройки самих устройств

- **Sony XM5**: в Sony Sound Connect выключите эквалайзер (Off/Flat), выключите DSEE Extreme и «Adaptive Sound Control» (он сам переключает ANC и сбивает сценарий). Кодек в Linux: в GNOME → Звук или `pactl` выберите профиль **LDAC** (A2DP); для созвонов — HFP/mSBC, AutoEQ в этом режиме смысла почти не имеет.
- **Realme Buds Air 7 Pro**: в Realme Link поставьте звуковой профиль по умолчанию (без баса/«Dynamic»), иначе коррекция наложится на заводской EQ. Кодек — LDAC, если PipeWire его предложит.
- Громкость: коррекция снижает общий уровень на 2–6 дБ (запас от клиппинга) — это нормально, прибавьте громкость в системе.

## Встроенный микрофон

- **Honor MagicBook Pro 16 Mic - Calls (DeepFilterNet)** — рекомендуемый вариант для встроенных цифровых микрофонов (DMIC) в EasyEffects **8.3.3**: использует встроенный в Flatpak плагин `DeepFilterNet` (`libdeep_filter_ladspa.so`, модель в комплекте) и заметно естественнее подавляет фоновый шум по сравнению с RNNoise. (Второй нейросетевой бэкенд `DPDFNet` в стандартной сборке Flatpak 8.3.3 не поставляется и требует отдельного `libdpdfnet_ladspa.so`.)
- **Honor MagicBook Pro 16 Mic - Calls** — классический вариант с `RNNoise` (обновлён под схему компрессора `8.3.3`: добавлены `hold` и `dry-wet-balance`).
- В SOF есть встроенное формирование луча: `alsamixer` → F6 → sof-hda-dsp → F4 → включите `Dmic0 Capture TDFB beam switch` — меньше шума сбоку.
- Уровень — регулятор `Dmic0` там же. В Windows за шумоподавление отвечает закрытый модуль Fortemedia; DeepFilterNet / RNNoise в EasyEffects — его замена.
- Автономная проверка схемы всех JSON-пресетов: `python3 tools/validate_presets.py`.

## Пресеты Honor Reconstructed (`CC0 1.0`, EasyEffects 8.3.3)

Пресеты `Honor MagicBook Pro 16 Reconstructed - Standard / Cinema / Music` воспроизводят полный тракт Windows APO (`XistenLspa7.2.dll` + `AwinicSKTuneAPOMEC.dll` / `DarwinMec`, подробности — в `../research/windows-driver/`):
- **Линейная АЧХ (`equalizer#0`)**: объединяет профильный EQ Histen (`30161` для Standard, `30421` для Cinema, `30401` для Music) и статический EQ + HPF 50 Гц из `DarwinMec`. Отклонение от точной модели Windows в полосе 30 Гц–18 кГц — **0,016–0,018 дБ** (проверяется скриптом `../research/windows-driver/dsp/verify_ee_eq_fit.py`).
- **Аппроксимация нелинейных стадий**: адаптивное извлечение центра Space Audio заменено на `crosstalk_canceller#0` (`200`/`300 мкс`) + `stereo_tools#0`, полиномиальный синтез баса — на `bass_enhancer#0`, динамический EQ Awinic MSE — на `compressor#0` (с `hold` и `dry-wet-balance`), а защита динамиков MEC (`vmax`/`xmax`) — на HPF 50 Гц и `limiter#0` (`-1,0 дБ`, 4x oversampling).
- **Лицензия**: эти 3 пресета переданы в общественное достояние по **CC0 1.0 Universal** (`../LICENSE-CC0-1.0`).

## Пресеты Honor Factory

Эквалайзер в пресетах «Honor MagicBook Pro 16 Factory» извлечён из Windows-драйвера Honor (конфиг Awinic SKTune), подробности — `../research/windows-driver/README.md`. Рассчитаны на работу всех 6 динамиков, то есть с установленным фиксом из `../speakers-fix/`. Если басы хрипят на громкости — поднимите частоту первой полосы (Hi-pass 90 Гц) до 110–120 Гц.

## Пересборка пресетов

`tools/gen.py` генерирует все JSON, `tools/validate.py` проверяет их по исходникам EasyEffects. Зависимости: склонируйте AutoEq, GentleDynamics и easyeffects в `tools/deps/` (или укажите `DEPS=`/`EE_SRC=`).
