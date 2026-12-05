# Маппинг профилей и согласование буферов между APO (`XistenAPO.dll` → `AwinicSKTuneAPOMEC.dll`)

> Clean-room анализ выполнен исключительно статически для совместимости с Linux (EasyEffects / PipeWire).

## 1. Маппинг режимов (`honorAlgoMode` → `iawareScene` → `XistenLoudspeakerSPA.xml`)
В `XistenAPO.dll` (`FilterEngine::SetIawareParamAccordtoAPOMode` / `SetNsForSpeaker`, `RVA 0x59de0`, `0x59230`, `0x010a0`):
- `honorAlgoMode == 0x14 (20)`: перезагрузка параметров из XML.
- `honorAlgoMode == 0x1e (30)`: плавный переход (`0.62 * table + 0.38 * input`).
- Основные режимы (`0x6d7c28 == 0` — альбомная ориентация, `!= 0` — портретная):

| `honorAlgoMode` | `iawareScene` | Индекс (альб.) | Индекс (портр.) | Профиль `XistenLoudspeakerSPA.xml` | Пресет EasyEffects |
|---|---|---|---|---|---|
| `1` | `5` | `0x35` (`53`) | `0x3a` (`58`) | `30161` / `30162` (`SWS_SPK_LANDSCAPE_ONE`) | `Honor MagicBook Pro 16 Reconstructed - Standard` |
| `2` | `1` | `0x10` (`16`) | `0x13` (`19`) | `MUSIC` | `Honor MagicBook Pro 16 Reconstructed - Music` |
| `3` | `2` | `10` (`0x0a`) | `0x0d` (`13`) | `30207` / `30208` (`MOVIE`, Space выкл.) | — |
| `4` / `10` | `3` | `0x16` (`22`) | `0x19` (`25`) | `GAME` | — |
| `5` | `4` | `0x2b` (`43`) | `0x30` (`48`) | `EDUCATION` / `VIDEO` | — |
| `8` | `9` | `0x61` (`97`) | `0x66` (`102`) | `30401` / `30402` (`ON_SPACE_AUDIO`) | — |
| `9` | `10` | `0x6b` (`107`) | `0x70` (`112`) | `30421` / `30422` (`MOVIE_ON_SPACE_AUDIO`) | `Honor MagicBook Pro 16 Reconstructed - Cinema` |
| `11` | `8` | `0x57` (`87`) | `0x5c` (`92`) | `30441` / `30442` (`VIDEO_ON_SPACE_AUDIO`) | — |

## 2. Согласование форматов и буферов (`480` фреймов / `PCM24`)
1. **MFX (`XistenAPO.dll` → `XistenLspa7.2.dll`)**:
   - Работает в **32-bit IEEE float** стерео (`sample_rate >= 44100.0`).
   - `FilterEngine::ReadInputToBuffer` (`RVA 0x59de0`) накапливает входные фреймы в буфере (`MAX_IN_BUF = 0x8ca00` float = 576 000 отсчётов) и обрабатывает их блоками по `0x3c0` float = **`480` стерео-фреймов** (`3840` байт). Остаток `< 480` фреймов сохраняется до следующего вызова `APOProcess`.
2. **Граница MFX → EFX (`AwinicSKTuneAPOMEC.dll`, `RVA 0x2c77f0`, `0x2c9700`)**:
   - `FilterCtrl::process` (`0x2c9700`) активирует DSP только при `48000 Гц` и `2` каналах (иначе — копирование без обработки).
   - На границе `0x2c77f0` выполняет квантование **float32 → int32 PCM24** умножением на `2^23` (`8388608.0`), вызывает `AwinicHandle(ctx, buf, nch * nframes * 4)` и возвращает `float32` делением на `8388608.0`.
3. **Поведение сцены `Bypass`**:
   - В `awinic_SKTune_config_mec.bin` все 10 сцен `DarwinMec` содержат идентичный блок защиты ID 4, поэтому HPF + статический EQ + лимитеры напряжения и хода диффузора остаются активными даже при выборе `Bypass`.
