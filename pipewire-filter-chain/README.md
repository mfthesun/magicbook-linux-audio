# Нативный PipeWire `filter-chain` (без EasyEffects)

> Лицензия: **CC0 1.0 Universal** (`../LICENSE-CC0-1.0`).

Если вы хотите применять реконструированный DSP для встроенных динамиков **HONOR MagicBook Pro 16 2024** напрямую в PipeWire — без GUI, без Flatpak и без фонового процесса EasyEffects — используйте этот модуль `libpipewire-module-filter-chain`.

## Что внутри
Цепочка генерируется из `../easyeffects-presets/output/Honor MagicBook Pro 16 Reconstructed - Standard.json` скриптом `generate_pipewire_conf.py` и включает:
1. `para_equalizer_x16_lr` (HPF 50 Гц + Histen EQ + Awinic `DarwinMec` Static EQ)
2. `mb_compressor_stereo` (3-полосный MBC с защитой хода `< 200 Гц`)
3. `limiter_stereo` (`-1 dBFS`, 4x oversampling)

Благодаря `filter.smart = true` и привязке к `alsa_output.pci-0000_00_1f.3-platform-skl_hda_dsp_generic.HiFi__Speaker__sink` фильтр активен **только** на встроенных динамиках; при подключении Bluetooth- или проводных наушников он автоматически обходится.

## Требования и установка
Нужны установленные LV2-плагины **LSP** (`sudo apt install lsp-plugins-lv2` в Ubuntu/Debian).

> **Важно:** не используйте одновременно `pipewire-filter-chain` и EasyEffects с активным пресетом динамиков — это даст двойную эквализацию. Скрипт `install.sh` проверяет, что EasyEffects не запущен.

```bash
./install.sh     # установка в ~/.config/pipewire/pipewire.conf.d/
./uninstall.sh   # удаление
```
