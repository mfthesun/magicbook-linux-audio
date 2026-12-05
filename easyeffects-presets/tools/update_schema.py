#!/usr/bin/env python3
"""Sync EasyEffects upstream JSON schema from wwmm/easyeffects (kcfg + *_preset.cpp).

SPDX-License-Identifier: CC0-1.0
"""
import argparse
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parent / "easyeffects-schema.json"

PLUGINS = [
    ("autogain", "easyeffects_db_autogain.kcfg", "autogain_preset.cpp"),
    ("bass_enhancer", "easyeffects_db_bass_enhancer.kcfg", "bass_enhancer_preset.cpp"),
    ("compressor", "easyeffects_db_compressor.kcfg", "compressor_preset.cpp"),
    ("convolver", "easyeffects_db_convolver.kcfg", "convolver_preset.cpp"),
    ("crossfeed", "easyeffects_db_crossfeed.kcfg", "crossfeed_preset.cpp"),
    ("crosstalk_canceller", "easyeffects_db_crosstalk_canceller.kcfg", "crosstalk_canceller_preset.cpp"),
    ("deepfilternet", "easyeffects_db_deepfilternet.kcfg", "deepfilternet_preset.cpp"),
    ("equalizer", "easyeffects_db_equalizer.kcfg", "equalizer_preset.cpp"),
    ("filter", "easyeffects_db_filter.kcfg", "filter_preset.cpp"),
    ("limiter", "easyeffects_db_limiter.kcfg", "limiter_preset.cpp"),
    ("loudness", "easyeffects_db_loudness.kcfg", "loudness_preset.cpp"),
    ("multiband_compressor", "easyeffects_db_multiband_compressor.kcfg", "multiband_compressor_preset.cpp"),
    ("rnnoise", "easyeffects_db_rnnoise.kcfg", "rnnoise_preset.cpp"),
    ("stereo_tools", "easyeffects_db_stereo_tools.kcfg", "stereo_tools_preset.cpp"),
]


def fetch(ref: str, rel: str) -> str:
    url = f"https://raw.githubusercontent.com/wwmm/easyeffects/{ref}/{rel}"
    req = urllib.request.Request(url, headers={"User-Agent": "magicbook-linux-audio-schema-sync"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    return urllib.request.urlopen(req, timeout=15).read().decode("utf-8")


def parse_preset_keys(cpp: str) -> list[str]:
    # Match json[section][instance_name]["key"] = ...
    keys = set(re.findall(r'\[instance_name\]\["([a-z0-9_-]+)"\]', cpp))
    # Also match nested sidechain keys if any
    sc_keys = set(re.findall(r'\["sidechain"\]\["([a-z0-9_-]+)"\]', cpp))
    if sc_keys:
        keys.add("sidechain")
    return sorted(keys)


def parse_kcfg_entries(kcfg: str) -> list[str]:
    return sorted(set(re.findall(r'<entry\s+name="([^"]+)"', kcfg)))


def build_schema(ref: str) -> dict:
    schema = {"source_ref": ref, "plugins": {}}
    for ptype, kcfg_name, cpp_name in PLUGINS:
        cpp = fetch(ref, f"src/{cpp_name}")
        kcfg = fetch(ref, f"src/contents/kcfg/{kcfg_name}")
        schema["plugins"][ptype] = {
            "json_keys": parse_preset_keys(cpp),
            "kcfg_entries": parse_kcfg_entries(kcfg),
        }
    return schema


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="v8.3.3", help="wwmm/easyeffects git ref (default: v8.3.3)")
    parser.add_argument("--check", action="store_true", help="Exit 1 if vendored schema differs")
    args = parser.parse_args()

    schema = build_schema(args.ref)
    rendered = json.dumps(schema, indent=2) + "\n"
    if args.check:
        if not SCHEMA_PATH.is_file() or SCHEMA_PATH.read_text(encoding="utf-8") != rendered:
            print("ERROR: easyeffects-schema.json differs from upstream", file=sys.stderr)
            sys.exit(1)
        print("OK: easyeffects-schema.json matches", args.ref)
        return

    SCHEMA_PATH.write_text(rendered, encoding="utf-8")
    print(f"Wrote {SCHEMA_PATH} ({len(schema['plugins'])} plugins from {args.ref})")


if __name__ == "__main__":
    main()
