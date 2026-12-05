# Скрипты верификации DSP (`CC0-1.0`)

Автономные clean-room скрипты для проверки реконструированных моделей и пресетов EasyEffects 8.3.3:

- `verify_ee_eq_fit.py` — проверяет совпадение линейной АЧХ (30 Гц–18 кГц) пресетов `easyeffects-presets/output/Honor MagicBook Pro 16 Reconstructed - *.json` с восстановленной моделью Histen + Awinic `DarwinMec` (`< 0.2 дБ`, не требует локальных бинарных файлов).
- `histen_stereo.py` — модель Histen Space Audio (`XistenLoudspeakerSPA.xml`), принимает `--pkg` или `HONOR_APO_PKG` (по умолчанию `../raw/2026-11-28-histen-full-audit`).
- `awinic_mec.py` — модель защиты Awinic SKTune MEC (`awinic_SKTune_config_mec.bin`), принимает `--pkg` или `HONOR_APO_PKG`.

Лицензия на эти скрипты: **CC0 1.0 Universal** (`../../../LICENSE-CC0-1.0`).
