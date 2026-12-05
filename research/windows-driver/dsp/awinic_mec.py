#!/usr/bin/env python3
"""Clean-room Awinic SKTune MEC (lib_apo_awinic_mec.dll) offline protection model & verification.

SPDX-License-Identifier: CC0-1.0
"""
import argparse
import json
import os
import struct
from pathlib import Path
import numpy as np

DEFAULT_PKG = Path(
    os.environ.get(
        "HONOR_APO_PKG",
        str(Path(__file__).resolve().parents[1] / "raw/2026-11-28-histen-full-audit"),
    )
)


def load_mec_config(pkg: Path = DEFAULT_PKG) -> dict:
    bin_path = pkg / "awinic/awinic/awinic_SKTune_config_mec.bin"
    data = bin_path.read_bytes()
    blk = data[0xFC4 + 4 : 0xFC4 + 4 + 4004]
    base = 0x1FCBB5940
    scale_gain = struct.unpack_from("<f", blk, 0x1FCBB5D78 - base + 11 * 4)[0]
    fs = struct.unpack_from("<f", blk, 0x1FCBB5D78 - base + 12 * 4)[0]
    r_spk = struct.unpack_from("<f", blk, 0x1FCBB5D78 - base + 13 * 4)[0]
    vol_en = struct.unpack_from("<i", blk, 0x5C * 4)[0]
    vmax = struct.unpack_from("<f", blk, 0x5E * 4)[0]
    xmax_en = struct.unpack_from("<i", blk, 0)[0]
    xmax = struct.unpack_from("<f", blk, 3 * 4)[0]
    xm = struct.unpack_from("<14f", blk, 0x1FCBB5C98 - base)
    return {
        "scale_gain": float(scale_gain),
        "fs": float(fs),
        "r_spk": float(r_spk),
        "vol_en": int(vol_en),
        "vmax": float(vmax),
        "xmax_en": int(xmax_en),
        "xmax": float(xmax),
        "xmodel_downsample": int(xm[0]),
        "xmodel_b0": [xm[2], xm[3], xm[4]],
        "xmodel_a0": [1.0, -xm[5], -xm[6]],
        "xmodel_b1": [xm[7], xm[8], xm[9]],
        "xmodel_a1": [1.0, -xm[10], -xm[11]],
    }


def _biquad(x: np.ndarray, b: list[float], a: list[float]) -> np.ndarray:
    y = np.empty_like(x, dtype=np.float64)
    z1 = 0.0
    z2 = 0.0
    b0, b1, b2 = b
    a1, a2 = a[1], a[2]
    for i in range(len(x)):
        xi = float(x[i])
        yi = b0 * xi + z1
        z1 = b1 * xi - a1 * yi + z2
        z2 = b2 * xi - a2 * yi
        y[i] = yi
    return y.astype(np.float32)


def _peak_drc_gain(env_in: np.ndarray, thr: float, fs: float, att_ms: float = 1.0, rel_ms: float = 100.0) -> np.ndarray:
    att_c = np.exp(-1.0 / (fs * max(att_ms, 0.1) * 1e-3))
    rel_c = np.exp(-1.0 / (fs * max(rel_ms, 1.0) * 1e-3))
    gain = np.ones_like(env_in, dtype=np.float32)
    env = 0.0
    for i in range(len(env_in)):
        v = abs(float(env_in[i]))
        if v > env:
            env = att_c * env + (1.0 - att_c) * v
        else:
            env = rel_c * env + (1.0 - rel_c) * v
        if env > thr:
            gain[i] = np.float32(thr / env)
    return gain


def process_mec(stereo: np.ndarray, fs: int = 48000, pkg: Path = DEFAULT_PKG):
    cfg = load_mec_config(pkg=pkg)
    x = np.asarray(stereo, dtype=np.float32)
    if x.ndim != 2 or x.shape[1] != 2:
        raise ValueError("Input must be (N, 2) stereo")

    v_thr = cfg["vmax"] / (cfg["scale_gain"] * 10.0)
    x_thr = cfg["xmax"] * 0.70

    out = np.empty_like(x, dtype=np.float32)
    min_gv = 1.0
    min_gx = 1.0
    for ch in range(2):
        xc = x[:, ch]
        gv = _peak_drc_gain(xc, v_thr, fs, att_ms=0.5, rel_ms=100.0) if cfg["vol_en"] else np.ones_like(xc)
        if cfg["xmax_en"]:
            ds = cfg["xmodel_downsample"]
            x_ds = xc[::ds]
            xm = _biquad(x_ds, cfg["xmodel_b0"], cfg["xmodel_a0"])
            xm = _biquad(xm, cfg["xmodel_b1"], cfg["xmodel_a1"])
            gx_ds = _peak_drc_gain(xm, x_thr, fs / ds, att_ms=2.0, rel_ms=100.0)
            gx = np.interp(np.arange(len(xc)), np.arange(len(gx_ds)) * ds, gx_ds).astype(np.float32)
        else:
            gx = np.ones_like(xc)

        g_min = np.minimum(gv, gx)
        min_gv = min(min_gv, float(np.min(gv)))
        min_gx = min(min_gx, float(np.min(gx)))
        out[:, ch] = xc * g_min

    return out, {
        "in_peak": float(np.max(np.abs(x))),
        "out_peak": float(np.max(np.abs(out))),
        "in_rms": float(np.sqrt(np.mean(x ** 2))),
        "out_rms": float(np.sqrt(np.mean(out ** 2))),
        "min_vol_gain": min_gv,
        "min_xmax_gain": min_gx,
        "v_thr": v_thr,
        "x_thr": x_thr,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pkg", type=Path, default=DEFAULT_PKG, help="Path to unpacked local driver package")
    args = parser.parse_args()

    fs = 48000
    t = np.arange(fs, dtype=np.float32) / fs
    quiet = np.stack([0.0316 * np.sin(2 * np.pi * 1000 * t)] * 2, axis=1)
    high_exc = np.stack([0.707 * np.sin(2 * np.pi * 100 * t)] * 2, axis=1)
    high_vol = np.stack([1.414 * np.sin(2 * np.pi * 1000 * t)] * 2, axis=1)

    _, d_quiet = process_mec(quiet, fs, args.pkg)
    _, d_exc = process_mec(high_exc, fs, args.pkg)
    _, d_vol = process_mec(high_vol, fs, args.pkg)

    print(
        json.dumps(
            {
                "config": load_mec_config(args.pkg),
                "quiet_minus30dbfs": d_quiet,
                "high_excursion_100hz": d_exc,
                "high_voltage_1khz_overdrive": d_vol,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
