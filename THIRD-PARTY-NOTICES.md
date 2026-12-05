# Third-Party Notices

This repository bundles or references the following third-party works under their respective licenses:

## TH Köln KU100 & WDR Control Room 1 BRIR
- **File**: `easyeffects-presets/irs/WDR Control Room 1 BRIR (KU100, True Stereo, 48kHz).irs`
- **License**: Creative Commons Attribution-ShareAlike 3.0 Unported (`CC BY-SA 3.0`)
- **Attribution**:
  - Technische Hochschule Köln (Benjamin Bernschütz), source SOFA datasets `BRIR_CR1_KU_ROTM_L.sofa` / `BRIR_CR1_KU_ROTM_R.sofa` (`https://sofacoustics.org/data/database/thk/`).
  - Reference: P. Stade, B. Bernschütz, M. Rühl (2012), *"A Spatial Audio Impulse Response Compilation Captured at the WDR Broadcast Studios"*.
- **Modifications**: Extracted 0° head-orientation left/right speaker BRIRs packed as 4-channel true-stereo (`LL, LR, RL, RR`) at 48 kHz, silence-trimmed and normalized to 0 dB mono gain (adapted via `M0Rf30/easyeffects-presets`).

## GentleDynamics
- **Used in**: `easyeffects-presets/output/*Music+ GentleDynamics*.json`
- **Source**: https://github.com/droidwayin/GentleDynamics
- **License**: GNU General Public License v3.0 (`GPL-3.0`, see `easyeffects-presets/LICENSE`)

## AutoEq
- **Used in**: `Sony WH-1000XM5` and `Realme Buds Air 7 Pro` headphone EQ curves (`oratory1990`, `Rtings`, `Super Review`, `Regan Cipher`)
- **Source**: https://github.com/jaakkopasanen/AutoEq
- **License**: MIT License
