# Разбор Windows-драйвера Honor (RealtekAudio 6.0.9721.1)

Источник: honor.com/cn → «Загрузка драйверов», модель DRA-54, раздел «Звуковая карта», `RTKAudioUpdateAPO 6.0.9721.1_Firmware.zip` (608 МБ, 13.02.2026).
Распаковка: zip → NSIS `RealtekAudio_6.0.9721.1.exe` → NSIS внутри → `7z x` (549 файлов).

> Исходные файлы драйвера закрытые — храните их в `raw/` (исключено из git), не публикуйте.

## Что где

| Путь внутри пакета | Что это |
|---|---|
| `Realtek/Codec_9721.1/HDXHONOR.inf` | базовый драйвер Realtek, ID `SUBSYS_1EE7204E` |
| `Realtek/ExtRtk_9721.1/HDX_HonorExt_XPERI4_Awinic_Honor_FORTE.inf` | какие APO висят на каких выходах |
| `Realtek/Codec_9721.1/RTAIODAT.DAT` | 60 МБ, зашифрованные настройки Realtek (не разбирались) |
| `awinic/awinic/awinic_SKTune_config*.bin` | **настройки звука динамиков** — частично расшифрованы |
| `honorApo/honorApo/*.xml, *.bin` | Honor Histen/Xisten: пространственный звук, HRTF, реверберация (массивы параметров без описания) |
| `DTS/DTS_Honor_EXT/Honor1EE7204E/` | DTS APO4 — только для наушников |
| `FM/` | Fortemedia: шумодав и формирование луча для микрофонов (модели GNA/OpenVINO) |

## Цепочки обработки (из Ext-INF)

- Динамики (`SysCustomizedFx_6`): Mode Effect = Honor Pre APO, Endpoint Effect = **Awinic SKTune MEC APO**.
- Наушники (`SysCustomizedHpFx_6`): DTS (Xperi) SFX/MFX/EFX + Honor Post APO.
- Микрофоны: Realtek SFX + Fortemedia MFX/EFX.

## Awinic SKTune (`awinic_SKTune_config.bin`)

- Заголовок: проект «Darwin» (= DRA-XX), 10 профилей по 6496 байт с 0x410: Bypass, Game, Moive, Music, SpaceDefaut, SpaceMoive, SpaceVedio, SpaceVoice, Standard, Voice.
- Запись фильтра — 24 байта: `int32 enable, int32 type, float Fc, float gain_dB, float Q, int32 slope(12/24)`.
  Типы: 0 = HPF, 1 = LPF, 2 = Peak, 3 = High-shelf (предположительно), 4 = Low-shelf (?), 5 = без усиления (all-pass/фаза?), 7 = ? (350 Гц).
- Разбор: `python3 awinic_sktune_parse.py Standard [путь к .bin]`.
- Секция B (смещение ~6008, работает даже в Bypass) — коррекция динамиков: Peak 500 −5 Q6, 880 −3 Q6, 1000 −3 Q6, 2200 −4 Q6, 9000 +4 Q2, shelf 13 кГц −6.
- Секция A (~3404, зависит от режима): Standard — HPF 90 Гц 24 дБ/окт, Peak 200 −3 Q6, 450 −2 Q1, 500 −2.5 Q6, 600 −4 Q15, 4800 −6 Q6; Movie и Voice — см. `easyeffects-presets/tools/gen.py`.
- Расшифрованы также таблицы 3-полосного MBDRC (`~4264–5300`, модуль `id=1` в `awinic_SKTune_config.bin`, кроссоверы `200/8000 Гц` и `400/8000 Гц`) и Dynamic EQ (`id=11` в `awinic_SKTune_config_mec.bin`: `200 Гц`, `110 Гц`, динамический вырез `150 Гц`) — см. [awinic-sktune-mec.md](awinic-sktune-mec.md) и `python3 awinic_sktune_parse.py Standard <path> --drc`. Не расшифрованы: виртуальный бас (`~1776`, модуль `id=12`), `type 7`, секция `id=6` (`2036–3020`).

## Расшифровка DSP-тракта динамиков (clean-room)

- [histen-space-audio.md](histen-space-audio.md) — Honor Histen Space Audio (`XistenLspa7.2.dll`): STFT 1024/960/480, 43 полосы, флаги `NV`/`EXT` и сведение центра.
- [awinic-sktune-mec.md](awinic-sktune-mec.md) — Awinic SKTune MEC (`AwinicSKTuneAPOMEC.dll` + `lib_apo_awinic_mec.dll`): non-IV защита напряжения и хода диффузора (`xmodel`), статический EQ `DarwinMec`.
- [apo-mapping-and-buffers.md](apo-mapping-and-buffers.md) — маппинг `honorAlgoMode → iawareScene → XML`, чанки по `480` фреймов, граница `float32 ↔ PCM24` и сцена `Bypass`.
- [`dsp/`](dsp/README.md) — автономные Python-модели для верификации (`histen_stereo.py`, `awinic_mec.py`, `verify_ee_eq_fit.py`).
