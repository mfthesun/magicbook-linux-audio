#!/usr/bin/env python3
"""Standalone EasyEffects 8.x/8.3.3 preset JSON validator (stdlib only).

SPDX-License-Identifier: CC0-1.0
"""
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PRESETS_ROOT = REPO_ROOT / "easyeffects-presets"
SCHEMA_PATH = Path(__file__).resolve().parent / "easyeffects-schema.json"

EQ_TYPES = {"Bell", "Hi-pass", "Lo-pass", "Hi-shelf", "Lo-shelf", "Notch", "Bandpass", "Allpass"}


def load_schema() -> dict:
    if SCHEMA_PATH.is_file():
        return json.loads(SCHEMA_PATH.read_text(encoding="utf-8")).get("plugins", {})
    return {}


def validate_equalizer(eq: dict, ctx: str):
    assert isinstance(eq.get("num-bands"), int) and 1 <= eq["num-bands"] <= 32, f"{ctx}: bad num-bands"
    for side in ("left", "right"):
        ch = eq.get(side)
        assert isinstance(ch, dict) and len(ch) == eq["num-bands"], f"{ctx}.{side}: band count mismatch"
        for i in range(eq["num-bands"]):
            b = ch.get(f"band{i}")
            assert isinstance(b, dict), f"{ctx}.{side}.band{i}: missing"
            assert b.get("type") in EQ_TYPES, f"{ctx}.{side}.band{i}: unknown type {b.get('type')}"
            assert 0 < float(b["frequency"]) < 24000.0, f"{ctx}.{side}.band{i}: bad frequency"
            assert float(b["q"]) > 0.0, f"{ctx}.{side}.band{i}: bad q"


def validate_compressor(comp: dict, ctx: str):
    assert float(comp["ratio"]) >= 1.0, f"{ctx}: ratio < 1"
    assert isinstance(comp.get("sidechain"), dict), f"{ctx}: missing sidechain"
    assert "hold" in comp, f"{ctx}: missing EasyEffects 8.3.3 key 'hold'"
    assert "dry-wet-balance" in comp, f"{ctx}: missing EasyEffects 8.3.3 key 'dry-wet-balance'"


def validate_multiband_compressor(mbc: dict, ctx: str):
    assert "dry-wet-balance" in mbc, f"{ctx}: missing EasyEffects 8.3.3 key 'dry-wet-balance'"
    for i in range(8):
        b = mbc.get(f"band{i}")
        assert isinstance(b, dict), f"{ctx}: missing band{i}"
        assert "hold-time" in b, f"{ctx}.band{i}: missing EasyEffects 8.3.3 key 'hold-time'"
        rt = float(b["release-threshold"])
        assert -80.01 <= rt <= 0.0, f"{ctx}.band{i}: release-threshold {rt} outside [-80.01, 0.0]"


def validate_limiter(lim: dict, ctx: str):
    assert float(lim["threshold"]) <= 0.0, f"{ctx}: threshold > 0 dBFS"
    rel = float(lim["release"])
    assert 0.01 <= rel <= 20.0, f"{ctx}: release {rel} outside [0.01, 20.0]"


def validate_deepfilternet(dfn: dict, ctx: str):
    for key in (
        "bypass",
        "input-gain",
        "output-gain",
        "mono-processing",
        "attenuation-limit",
        "min-processing-threshold",
        "max-erb-processing-threshold",
        "max-df-processing-threshold",
        "min-processing-buffer",
        "post-filter-beta",
    ):
        assert key in dfn, f"{ctx}: missing deepfilternet key '{key}'"


def validate_loudness(ld: dict, ctx: str):
    for key in ("bypass", "clipping", "clipping-range", "fft", "iir-approximation", "mode", "std", "volume"):
        assert key in ld, f"{ctx}: missing loudness key '{key}'"


def validate_convolver(cv: dict, ctx: str):
    kname = cv.get("kernel-name", "")
    assert kname, f"{ctx}: empty kernel-name"
    irs = PRESETS_ROOT / "irs" / f"{kname}.irs"
    assert irs.is_file(), f"{ctx}: missing IRS file {irs}"


def validate_preset(path: Path, kind: str, schema: dict):
    data = json.loads(path.read_text(encoding="utf-8"))
    assert list(data.keys()) == [kind], f"{path.name}: top-level keys must be [{kind}]"
    sec = data[kind]
    if "blocklist" in sec:
        assert isinstance(sec["blocklist"], list), f"{path.name}: blocklist must be list"
    order = sec.get("plugins_order")
    assert isinstance(order, list) and len(order) > 0, f"{path.name}: empty plugins_order"

    assert "blocklist" in sec, f"{path.name}: missing 8.3.3 key 'blocklist'"

    for entry in order:
        assert entry in sec and isinstance(sec[entry], dict), f"{path.name}: missing plugin {entry}"
        ptype = entry.split("#")[0]
        p = sec[entry]
        ctx = f"{path.name}:{entry}"
        if ptype == "equalizer":
            validate_equalizer(p, ctx)
        elif ptype == "compressor":
            validate_compressor(p, ctx)
        elif ptype == "multiband_compressor":
            validate_multiband_compressor(p, ctx)
        elif ptype == "limiter":
            validate_limiter(p, ctx)
        elif ptype == "deepfilternet":
            validate_deepfilternet(p, ctx)
        elif ptype == "loudness":
            validate_loudness(p, ctx)
        elif ptype == "convolver":
            validate_convolver(p, ctx)
        elif ptype in (
            "autogain",
            "filter",
            "rnnoise",
            "bass_enhancer",
            "stereo_tools",
            "crosstalk_canceller",
            "crossfeed",
        ):
            assert "bypass" in p, f"{ctx}: missing 'bypass'"
        else:
            raise AssertionError(f"{ctx}: unsupported plugin type {ptype}")

        if ptype in schema:
            allowed = set(schema[ptype]["json_keys"])
            if ptype == "equalizer":
                allowed |= {"num-bands", "left", "right"}
            elif ptype == "multiband_compressor":
                allowed |= {f"band{i}" for i in range(8)}
            unknown = set(p.keys()) - allowed
            assert not unknown, f"{ctx}: unknown keys vs easyeffects-schema.json: {sorted(unknown)}"


def main():
    schema = load_schema()
    count = 0
    for kind in ("output", "input"):
        for p in sorted((PRESETS_ROOT / kind).glob("*.json")):
            validate_preset(p, kind, schema)
            count += 1
            print(f"OK [{kind}] {p.name}")
    assert count > 0, "No presets found"
    print(f"Validated {count} presets successfully.")


if __name__ == "__main__":
    main()
