#!/usr/bin/env python3
"""Clean-room Honor Histen Space Audio (XistenLspa7.2.dll) offline model & verification.

SPDX-License-Identifier: CC0-1.0
"""
import argparse
import json
import os
import struct
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np

DEFAULT_PKG = Path(
    os.environ.get(
        "HONOR_APO_PKG",
        str(Path(__file__).resolve().parents[1] / "raw/2026-11-28-histen-full-audit"),
    )
)

BAND_LOWER_1IDX = [
    1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31, 33, 35, 37, 39, 41,
    43, 49, 55, 61, 69, 77, 86, 96, 107, 120, 134, 149, 167, 186, 208, 231, 258,
    288, 321, 358, 399, 445,
]
BAND_UPPER_1IDX = [
    2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 40, 42,
    48, 54, 60, 68, 76, 85, 95, 106, 119, 133, 148, 166, 185, 207, 230, 257, 287,
    320, 357, 398, 444, 513,
]

INV_SQRT2 = np.float32(0.70710677)
HOP = 480
WIN_LEN = 960
FFT_LEN = 1024


def load_xml_profile(profile_id: int, pkg: Path = DEFAULT_PKG) -> dict:
    xml_path = pkg / "honorApo/honorApo/XistenLoudspeakerSPA.xml"
    tree = ET.parse(xml_path)
    root = tree.getroot()
    nv_elem = None
    ext_elem = None
    for nv in root.iter("NV"):
        pid = nv.attrib.get("ID")
        if pid == str(profile_id):
            nv_elem = nv
        elif pid == str(profile_id + 1):
            ext_elem = nv
    if nv_elem is None:
        raise ValueError(f"Profile {profile_id} not found in {xml_path}")

    def parse_arr(elem):
        vals = [int(x.strip(), 16) for x in elem.attrib["PARAM_VALUE"].strip("{}").split(",") if x.strip()]
        return [v - 0x10000 if v >= 0x8000 else v for v in vals]

    nv_s = parse_arr(nv_elem)
    nv_u = [v & 0xFFFF for v in nv_s]
    space_enabled = ((nv_u[2] & 0x80) != 0) and ((nv_u[0] & 2) == 0)
    center_3ch = (nv_u[2] & 0x20) != 0

    ext_info = {}
    if ext_elem is not None:
        ext_s = parse_arr(ext_elem)
        raw = struct.pack(f"<{len(ext_s)}h", *ext_s)
        s_2a8 = struct.unpack_from("<9h", raw, 0x2A8)
        f_lo = float(s_2a8[7])
        f_hi = float(s_2a8[8])
        lo_idx = int(np.floor(f_lo / 46.783627))
        hi_idx = int(np.ceil(f_hi / 46.783627))
        b_lo = 0
        for i in range(len(BAND_LOWER_1IDX)):
            if BAND_LOWER_1IDX[i] <= lo_idx <= BAND_UPPER_1IDX[i]:
                b_lo = i
                break
        b_hi = len(BAND_UPPER_1IDX) - 1
        for i in range(len(BAND_UPPER_1IDX)):
            if BAND_LOWER_1IDX[i] <= hi_idx <= BAND_UPPER_1IDX[i]:
                b_hi = i
                break
        ext_info = {
            "ext_id": profile_id + 1,
            "ext_name": ext_elem.attrib.get("NAME", ""),
            "center_gain_scale": 1.0 + 0.02 * s_2a8[0],
            "xt_en": struct.unpack_from("<h", raw, 0x2EE)[0],
            "xt_mode": struct.unpack_from("<h", raw, 0x2E4)[0],
            "eq_en": struct.unpack_from("<h", raw, 0x2F0)[0],
            "xt_delay_param": struct.unpack_from("<h", raw, 0x1C0)[0],
            "f_lo": f_lo,
            "f_hi": f_hi,
            "band_lo": b_lo,
            "band_hi": b_hi,
            "ch_gain_db": (struct.unpack_from("<h", raw, 0x2BA)[0] - 2000) * 0.01,
        }

    return {
        "profile_id": profile_id,
        "name": nv_elem.attrib.get("NAME", ""),
        "space_enabled": space_enabled,
        "center_3ch": center_3ch,
        "ext": ext_info,
    }


def make_window() -> np.ndarray:
    n = np.arange(WIN_LEN, dtype=np.float64)
    return np.sin(np.pi * n / WIN_LEN).astype(np.float32)


def process_space_audio(stereo: np.ndarray, profile_id: int = 30421, fs: int = 48000, pkg: Path = DEFAULT_PKG):
    cfg = load_xml_profile(profile_id, pkg=pkg)
    x = np.asarray(stereo, dtype=np.float32)
    if x.ndim != 2 or x.shape[1] != 2:
        raise ValueError("Input must be (N, 2) stereo")

    n_samples = x.shape[0]
    if not cfg["space_enabled"]:
        return x.copy(), {
            "profile_id": profile_id,
            "bypassed": True,
            "center_rms": 0.0,
            "side_rms": float(np.sqrt(np.mean((0.5 * (x[:, 0] - x[:, 1])) ** 2))),
        }

    ext = cfg["ext"]
    win = make_window()
    pad_len = ((n_samples + HOP - 1) // HOP) * HOP + HOP
    x_pad = np.zeros((pad_len + WIN_LEN, 2), dtype=np.float32)
    x_pad[HOP : HOP + n_samples] = x

    out_l = np.zeros(pad_len + WIN_LEN, dtype=np.float32)
    out_r = np.zeros(pad_len + WIN_LEN, dtype=np.float32)
    out_c = np.zeros(pad_len + WIN_LEN, dtype=np.float32)

    b_lo = ext.get("band_lo", 0)
    b_hi = ext.get("band_hi", len(BAND_UPPER_1IDX) - 1)
    c_scale = np.float32(min(ext.get("center_gain_scale", 1.4), 1.4))

    band_mask = np.zeros(FFT_LEN // 2 + 1, dtype=np.float32)
    for bi in range(b_lo, b_hi + 1):
        lo = BAND_LOWER_1IDX[bi] - 1
        hi = BAND_UPPER_1IDX[bi] - 1
        band_mask[lo : hi + 1] = 1.0

    n_frames = pad_len // HOP
    prev_ratio = np.zeros(len(BAND_UPPER_1IDX), dtype=np.float32)
    for fi in range(n_frames):
        st = fi * HOP
        seg_l = x_pad[st : st + WIN_LEN, 0] * win
        seg_r = x_pad[st : st + WIN_LEN, 1] * win
        buf_l = np.zeros(FFT_LEN, dtype=np.float32)
        buf_r = np.zeros(FFT_LEN, dtype=np.float32)
        buf_l[:WIN_LEN] = seg_l
        buf_r[:WIN_LEN] = seg_r

        spec_l = np.fft.rfft(buf_l)
        spec_r = np.fft.rfft(buf_r)
        spec_m = 0.5 * (spec_l + spec_r)
        spec_s = 0.5 * (spec_l - spec_r)

        mag_m2 = np.abs(spec_m) ** 2
        mag_s2 = np.abs(spec_s) ** 2
        c_weight = np.zeros(FFT_LEN // 2 + 1, dtype=np.float32)
        for bi in range(b_lo, b_hi + 1):
            lo = BAND_LOWER_1IDX[bi] - 1
            hi = BAND_UPPER_1IDX[bi] - 1
            em = float(np.sum(mag_m2[lo : hi + 1]))
            es = float(np.sum(mag_s2[lo : hi + 1]))
            ratio = em / (em + es + 1e-12)
            sm = 0.6 * ratio + 0.4 * prev_ratio[bi]
            prev_ratio[bi] = sm
            c_weight[lo : hi + 1] = sm

        spec_c = spec_m * c_weight * band_mask
        spec_lp = spec_l - 0.5 * spec_c
        spec_rp = spec_r - 0.5 * spec_c

        frame_l = np.fft.irfft(spec_lp, n=FFT_LEN)[:WIN_LEN].astype(np.float32) * win
        frame_r = np.fft.irfft(spec_rp, n=FFT_LEN)[:WIN_LEN].astype(np.float32) * win
        frame_c = np.fft.irfft(spec_c, n=FFT_LEN)[:WIN_LEN].astype(np.float32) * win

        out_l[st : st + WIN_LEN] += frame_l
        out_r[st : st + WIN_LEN] += frame_r
        out_c[st : st + WIN_LEN] += frame_c

    l_trim = out_l[HOP : HOP + n_samples]
    r_trim = out_r[HOP : HOP + n_samples]
    c_trim = out_c[HOP : HOP + n_samples]

    ch_trim = np.float32(10.0 ** (ext.get("ch_gain_db", -10.0) * 0.05))
    c_scaled = c_trim * (INV_SQRT2 * c_scale)
    y_l = l_trim + c_scaled * ch_trim + 0.08 * (l_trim - r_trim)
    y_r = r_trim + c_scaled * ch_trim - 0.08 * (l_trim - r_trim)
    out = np.stack([y_l, y_r], axis=1).astype(np.float32)

    diag = {
        "profile_id": profile_id,
        "bypassed": False,
        "center_rms": float(np.sqrt(np.mean(c_trim ** 2))),
        "side_rms": float(np.sqrt(np.mean((0.5 * (l_trim - r_trim)) ** 2))),
        "out_l_rms": float(np.sqrt(np.mean(out[:, 0] ** 2))),
        "out_r_rms": float(np.sqrt(np.mean(out[:, 1] ** 2))),
        "out_peak": float(np.max(np.abs(out))),
    }
    return out, diag


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pkg", type=Path, default=DEFAULT_PKG, help="Path to unpacked local driver package")
    args = parser.parse_args()

    fs = 48000
    t = np.arange(fs, dtype=np.float32) / fs
    s1 = 0.25 * np.sin(2 * np.pi * 1000.0 * t)

    _, d_mono = process_space_audio(np.stack([s1, s1], axis=1), 30421, fs, args.pkg)
    _, d_oop = process_space_audio(np.stack([s1, -s1], axis=1), 30421, fs, args.pkg)
    out_lonly, d_lonly = process_space_audio(np.stack([s1, np.zeros_like(s1)], axis=1), 30421, fs, args.pkg)
    mono_in = np.stack([s1, s1], axis=1)
    out_30207, d_30207 = process_space_audio(mono_in, 30207, fs, args.pkg)

    print(
        json.dumps(
            {
                "mono_probe": d_mono,
                "out_of_phase_probe": d_oop,
                "l_only_probe": {**d_lonly, "r_leak_rms": float(np.sqrt(np.mean(out_lonly[:, 1] ** 2)))},
                "bypass_30207": {**d_30207, "max_abs_diff_vs_input": float(np.max(np.abs(out_30207 - mono_in)))},
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
