#!/usr/bin/env python3
"""Auto-configure EasyEffects 8.x Autoload for HONOR MagicBook Pro 16 built-in Speaker & DMIC via pw-dump.

SPDX-License-Identifier: CC0-1.0
"""
import argparse
import json
import subprocess
from pathlib import Path


def detect_ee_data_dirs() -> list[Path]:
    dirs = []
    flatpak = Path.home() / ".var/app/com.github.wwmm.easyeffects/data/easyeffects"
    native = Path.home() / ".local/share/easyeffects"
    if flatpak.exists():
        dirs.append(flatpak)
    if native.exists():
        dirs.append(native)
    if not dirs:
        dirs.append(flatpak)
    return dirs


def find_builtin_devices() -> tuple[dict | None, dict | None]:
    dump = json.loads(subprocess.check_output(["pw-dump"], text=True))
    spk = None
    mic = None
    for obj in dump:
        props = obj.get("info", {}).get("props", {})
        name = props.get("node.name", "")
        if "HiFi__Speaker__sink" in name:
            spk = {
                "device": name,
                "device-description": props.get("node.description", "Speaker"),
                "device-profile": props.get("device.profile.description", "Speaker"),
            }
        elif "HiFi__Mic1__source" in name:
            mic = {
                "device": name,
                "device-description": props.get("node.description", "Digital Microphone"),
                "device-profile": props.get("device.profile.description", "Digital Microphone"),
            }
    return spk, mic


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--speaker-preset", default="Honor MagicBook Pro 16 Reconstructed - Standard")
    parser.add_argument("--mic-preset", default="Honor MagicBook Pro 16 Mic - Calls (DeepFilterNet)")
    args = parser.parse_args()

    spk, mic = find_builtin_devices()
    if not spk:
        print("WARNING: Built-in Speaker sink (HiFi__Speaker__sink) not found in pw-dump.")
    if not mic:
        print("WARNING: Built-in DMIC source (HiFi__Mic1__source) not found in pw-dump.")

    for base in detect_ee_data_dirs():
        if spk:
            out_dir = base / "autoload/output"
            out_dir.mkdir(parents=True, exist_ok=True)
            route = spk["device-profile"].replace("/", "_")
            fname = f"{spk['device'].replace('/', '_')}:{route}.json"
            payload = {**spk, "preset-name": args.speaker_preset}
            (out_dir / fname).write_text(json.dumps(payload, indent=4) + "\n", encoding="utf-8")
            print(f"Autoload [output]: {out_dir / fname} -> {args.speaker_preset}")
        if mic:
            in_dir = base / "autoload/input"
            in_dir.mkdir(parents=True, exist_ok=True)
            route = mic["device-profile"].replace("/", "_")
            fname = f"{mic['device'].replace('/', '_')}:{route}.json"
            payload = {**mic, "preset-name": args.mic_preset}
            (in_dir / fname).write_text(json.dumps(payload, indent=4) + "\n", encoding="utf-8")
            print(f"Autoload [input]:  {in_dir / fname} -> {args.mic_preset}")


if __name__ == "__main__":
    main()
