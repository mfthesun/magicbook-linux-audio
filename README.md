# MagicBook Linux Audio

**EN:** Linux audio for the HONOR MagicBook Pro 16 2024 (DRA-XX, Intel Meteor Lake, Realtek ALC256 `1ee7:204e`): a driver fix for the top speakers (tweeters) that stay silent under Linux and for the wired headset microphone (DKMS, any distro, Secure Boot aware; both fixes are accepted upstream, see below), EasyEffects 8.3.3 presets (clean-room reconstructed Histen + Awinic `DarwinMec` speaker DSP presets with `< 0.02 dB` linear EQ fit across 30 Hz–18 kHz, DeepFilterNet built-in mic, Sony WH-1000XM5 and Realme Buds Air 7 Pro via AutoEq) and static clean-room documentation on the Windows audio APO stack.

Звук в Linux на HONOR MagicBook Pro 16 2024 (DRA-XX) и пресеты EasyEffects.

| Папка | Что внутри |
|---|---|
| `speakers-fix/` | исправление драйвера: верхние динамики (твитеры) и микрофон проводной гарнитуры; установка через DKMS или вручную на любом дистрибутиве, поддержка Secure Boot, патчи для ядра |
| `headset-mic/` | микрофон гарнитуры: причина, проверка, скрипты замеров |
| `easyeffects-presets/` | пресеты EasyEffects 8.x (проверено на 8.3.3): динамики ноутбука (`Reconstructed` Standard/Cinema/Music/Night), встроенный микрофон (`DeepFilterNet`), Sony WH-1000XM5, Realme Buds Air 7 Pro (AutoEQ + WDR BRIR), умный `install.sh --autoload --doctor` |
| `pipewire-filter-chain/` | нативный `filter-chain` для PipeWire без GUI/EasyEffects (динамики ноутбука) |
| `research/` | clean-room разбор Windows-драйвера Honor (Histen Space Audio, Awinic SKTune MEC, буферы APO), скрипты верификации и аппаратные данные (сырые файлы — в `raw/`, не в git) |

Порядок: сначала `speakers-fix/install.sh`, затем `easyeffects-presets/install.sh`.

## Статус в ядре Linux

| Патч | Статус |
|---|---|
| верхние динамики (пин `0x14`) | принят: коммит `1e3e378d63be` в `for-next` дерева sound, 28.09.2026 ([тред](https://lore.kernel.org/all/20260927210455.13938-1-mfthesun@vivaldi.net/)) |
| микрофон гарнитуры (пин `0x19` + headset mode) | принят: коммит `af53cdc10` в `for-next`, 04.10.2026 ([тред](https://lore.kernel.org/linux-sound/20261003133325.97507-1-mfthesun@vivaldi.net/)) |
| исправление первого патча: лишняя привязка к DAC, перепутанные роли динамиков | принят: коммит `5cc1749b5` в `for-next`, 06.10.2026 ([тред](https://lore.kernel.org/linux-sound/20261005203836.11074-1-mfthesun@vivaldi.net/)) |

Когда исправления попадут в ядро вашего дистрибутива, DKMS-модуль не нужен: `speakers-fix/uninstall.sh`.

## Лицензии и общественное достояние

- **Общественное достояние (`CC0 1.0 Universal`, см. [LICENSE-CC0-1.0](LICENSE-CC0-1.0))**: все собственные исследовательские заметки и спецификации (`research/`), clean-room скрипты верификации DSP (`research/windows-driver/dsp/`), нативный PipeWire `filter-chain` (`pipewire-filter-chain/`), утилиты `easyeffects-presets/tools/` (кроме `deps/`), реконструированные пресеты **`easyeffects-presets/output/Honor MagicBook Pro 16 Reconstructed - *.json`**, а также входной пресет **`easyeffects-presets/input/Honor MagicBook Pro 16 Mic - Calls (DeepFilterNet).json`** переданы в общественное достояние для свободного использования любым человеком без ограничений. Автоматическая проверка пресетов и точности АЧХ настроена через GitHub Actions (`.github/workflows/ci.yml`).
  - *Clean-room примечание*: вся реконструкция выполнена исключительно методом статического анализа для обеспечения совместимости с Linux (PipeWire / EasyEffects). Проприетарные бинарные файлы, прошивки и таблицы производителей (HONOR, Realtek, Awinic, DTS) не публикуются; товарные знаки принадлежат их правообладателям.
- `speakers-fix/` — GPL-2.0 (код для ядра Linux).
- `easyeffects-presets/` (остальные пресеты и сторонние ресурсы) — см. [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md): многополосный компрессор из [GentleDynamics](https://github.com/droidwayin/GentleDynamics) (GPL-3.0), коррекции наушников из [AutoEq](https://github.com/jaakkopasanen/AutoEq) (MIT), импульс `WDR Control Room 1 BRIR (KU100)` из набора TH Köln (CC BY-SA 3.0).

## Связанные репозитории (HONOR MagicBook Pro 16 Linux)

- **Сводный хаб (WMI, подсветка, upstream-патчи)**: [`mfthesun/honor-magicbook-pro-16-linux`](https://github.com/mfthesun/honor-magicbook-pro-16-linux)
- **Сканер отпечатков `10a5:a921`**: [`mfthesun/fpc-a921`](https://github.com/mfthesun/fpc-a921) · [`libfprint` MR !717](https://gitlab.freedesktop.org/libfprint/libfprint/-/merge_requests/717)
- **Раскладки клавиатуры**: [`mfthesun/magicbook-keyboard-layouts`](https://github.com/mfthesun/magicbook-keyboard-layouts)
