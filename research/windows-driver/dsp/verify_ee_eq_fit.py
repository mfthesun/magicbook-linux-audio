#!/usr/bin/env python3
"""Verify EasyEffects 8.3.3 Reconstructed presets (< 0.2 dB across 30 Hz-18 kHz) standalone.

SPDX-License-Identifier: CC0-1.0
"""
import json
import math
from pathlib import Path
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]
PRESET_DIR = REPO_ROOT / "easyeffects-presets/output"
FS = 48000.0

# Exact recovered Awinic DarwinMec static EQ bands (from Q29 biquads)
AWINIC_DARWIN_MEC_BANDS = [
    ("Hi-pass", 50.0, 0.0, 0.7071),
    ("Bell", 12500.0, -9.00, 2.896),
    ("Hi-shelf", 12350.0, -3.00, 0.70),
    ("Bell", 700.0, -9.00, 1.189),
    ("Bell", 1500.0, -8.00, 1.880),
    ("Bell", 3000.0, -10.00, 1.642),
    ("Bell", 510.0, -2.00, 5.343),
    ("Bell", 1300.0, 2.00, 1.773),
]

# Exact Histen lattice EQ bands for profiles 30161 (Standard) and 30401/30421 (Music/Cinema)
HISTEN_LATTICE_BANDS = {
    30161: [(560.0, -3.0, 2.0)],
    30401: [
        (580.0, -8.0, 3.0),
        (5217.0, -6.0, 3.0),
        (7500.0, -6.0, 1.5),
        (1950.0, -2.0, 1.0),
        (3450.0, -3.0, 4.0),
        (300.0, 2.0, 2.0),
        (1700.0, 1.0, 4.0),
        (200.0, 2.0, 1.5),
    ],
    30421: [
        (580.0, -8.0, 3.0),
        (5217.0, -6.0, 3.0),
        (7500.0, -6.0, 1.5),
        (1950.0, -2.0, 1.0),
        (3450.0, -3.0, 4.0),
        (300.0, 2.0, 2.0),
        (1700.0, 1.0, 4.0),
        (200.0, 2.0, 1.5),
    ],
}


def histen_lattice_biquad(fc: float, gain_db: float, q: float):
    theta = (fc / FS) * math.pi
    g = 10.0 ** (gain_db / 20.0)
    width = theta / (math.sqrt(g) * q)
    k1 = -math.cos(2.0 * theta)
    k2 = (1.0 - width) / (1.0 + width)
    mix = 0.5 * (g - 1.0)
    a1 = k1 * (1.0 + k2)
    b = [1.0 + mix - mix * k2, a1, (1.0 + mix) * k2 - mix]
    a = [1.0, a1, k2]
    return b, a


def rbj_biquad(btype: str, fc: float, gain_db: float, q: float):
    w0 = 2.0 * math.pi * fc / FS
    cw = math.cos(w0)
    sw = math.sin(w0)
    alpha = sw / (2.0 * q)
    if btype == "Hi-pass":
        b0, b1, b2 = (1.0 + cw) / 2.0, -(1.0 + cw), (1.0 + cw) / 2.0
        a0, a1, a2 = 1.0 + alpha, -2.0 * cw, 1.0 - alpha
    elif btype == "Bell":
        A = 10.0 ** (gain_db / 40.0)
        b0, b1, b2 = 1.0 + alpha * A, -2.0 * cw, 1.0 - alpha * A
        a0, a1, a2 = 1.0 + alpha / A, -2.0 * cw, 1.0 - alpha / A
    elif btype == "Hi-shelf":
        A = 10.0 ** (gain_db / 40.0)
        sq = 2.0 * math.sqrt(A) * alpha
        b0 = A * ((A + 1.0) + (A - 1.0) * cw + sq)
        b1 = -2.0 * A * ((A - 1.0) + (A + 1.0) * cw)
        b2 = A * ((A + 1.0) + (A - 1.0) * cw - sq)
        a0 = (A + 1.0) - (A - 1.0) * cw + sq
        a1 = 2.0 * ((A - 1.0) - (A + 1.0) * cw)
        a2 = (A + 1.0) - (A - 1.0) * cw - sq
    else:
        raise ValueError(btype)
    return [b0 / a0, b1 / a0, b2 / a0], [1.0, a1 / a0, a2 / a0]


def eval_biquads_db(ba_list, freqs):
    w = 2.0 * np.pi * freqs / FS
    z1 = np.exp(-1j * w)
    z2 = z1 * z1
    H = np.ones_like(w, dtype=np.complex128)
    for b, a in ba_list:
        H *= (b[0] + b[1] * z1 + b[2] * z2) / (a[0] + a[1] * z1 + a[2] * z2)
    return 20.0 * np.log10(np.maximum(np.abs(H), 1e-12))


def main():
    freqs = np.logspace(np.log10(30.0), np.log10(18000.0), 2000)
    aw_ba = [rbj_biquad(t, f, g, q) for t, f, g, q in AWINIC_DARWIN_MEC_BANDS]

    mapping = {
        "Honor MagicBook Pro 16 Reconstructed - Standard.json": 30161,
        "Honor MagicBook Pro 16 Reconstructed - Cinema.json": 30421,
        "Honor MagicBook Pro 16 Reconstructed - Music.json": 30401,
        "Honor MagicBook Pro 16 Reconstructed - Night.json": 30161,
    }
    for fname, pid in mapping.items():
        h_ba = [histen_lattice_biquad(f, g, q) for f, g, q in HISTEN_LATTICE_BANDS[pid]]
        ref_db = eval_biquads_db(h_ba + aw_ba, freqs)

        preset = json.loads((PRESET_DIR / fname).read_text())
        eq = preset["output"]["equalizer#0"]
        ee_ba = [
            rbj_biquad(eq["left"][f"band{i}"]["type"], eq["left"][f"band{i}"]["frequency"], eq["left"][f"band{i}"]["gain"], eq["left"][f"band{i}"]["q"])
            for i in range(eq["num-bands"])
        ]
        ee_db = eval_biquads_db(ee_ba, freqs)
        diff = np.abs(ee_db - ref_db)
        max_err = float(np.max(diff))
        rms_err = float(np.sqrt(np.mean(diff ** 2)))
        print(f"{fname}: max_err={max_err:.5f} dB, rms_err={rms_err:.5f} dB, pass={max_err < 0.2}")
        assert max_err < 0.2, f"EQ fit exceeded 0.2 dB: {max_err}"


if __name__ == "__main__":
    main()
