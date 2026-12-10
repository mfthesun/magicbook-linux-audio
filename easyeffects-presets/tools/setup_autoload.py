#!/usr/bin/env python3
"""Auto-configure EasyEffects 8.x Autoload for HONOR MagicBook Pro 16 and connected BT headsets via pw-dump.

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


def build_route_map(dump: list[dict]) -> dict[tuple[int, int, str], str]:
    """Map (device_id, card_profile_device_id, direction) -> PipeWire Route.description."""
    routes: dict[tuple[int, int, str], str] = {}
    for obj in dump:
        if obj.get("type") != "PipeWire:Interface:Device":
            continue
        dev_id = obj.get("id")
        if dev_id is None:
            continue
        for route in obj.get("info", {}).get("params", {}).get("Route", []):
            direction = route.get("direction", "")
            desc = route.get("description", "")
            if not direction or not desc:
                continue
            indices = set(route.get("devices", []))
            if "device" in route:
                indices.add(route["device"])
            for idx in indices:
                routes[(dev_id, idx, direction)] = desc
    return routes


def resolve_route(props: dict, direction: str, routes: dict[tuple[int, int, str], str], fallback: str) -> str:
    dev_id = props.get("device.id")
    cpd = props.get("card.profile.device")
    if dev_id is not None and cpd is not None:
        hit = routes.get((dev_id, cpd, direction))
        if hit:
            return hit
    return props.get("device.profile.description") or fallback


def find_devices(sony_preset: str, realme_preset: str) -> tuple[dict | None, list[dict], list[tuple[dict, str]]]:
    dump = json.loads(subprocess.check_output(["pw-dump"], text=True))
    routes = build_route_map(dump)
    spk = None
    mics: list[dict] = []
    bt_sinks: list[tuple[dict, str]] = []

    for obj in dump:
        if obj.get("type") != "PipeWire:Interface:Node":
            continue
        props = obj.get("info", {}).get("props", {})
        name = props.get("node.name", "")
        media_class = props.get("media.class", "")
        desc = props.get("node.description", "")

        if "HiFi__Speaker__sink" in name:
            spk = {
                "device": name,
                "device-description": desc or "Speaker",
                "device-profile": resolve_route(props, "Output", routes, "Speaker"),
            }
        elif "HiFi__Mic1__source" in name:
            mics.append({
                "device": name,
                "device-description": desc or "Digital Microphone",
                "device-profile": resolve_route(props, "Input", routes, "Digital Microphone"),
            })
        elif "HiFi__Mic2__source" in name:
            mics.append({
                "device": name,
                "device-description": desc or "Stereo Microphone",
                "device-profile": resolve_route(props, "Input", routes, "Stereo Microphone"),
            })
        elif media_class == "Audio/Sink" and name.startswith("bluez_output."):
            low = desc.lower()
            preset = None
            if "wh-1000xm5" in low:
                preset = sony_preset
            elif "realme buds air7 pro" in low or "realme buds air 7 pro" in low:
                preset = realme_preset
            if preset:
                bt_sinks.append(
                    (
                        {
                            "device": name,
                            "device-description": desc,
                            "device-profile": resolve_route(props, "Output", routes, "Headset"),
                        },
                        preset,
                    )
                )

    return spk, mics, bt_sinks


def write_autoload(directory: Path, info: dict, preset_name: str, kind: str):
    directory.mkdir(parents=True, exist_ok=True)
    route = info["device-profile"].replace("/", "_")
    fname = f"{info['device'].replace('/', '_')}:{route}.json"
    payload = {**info, "preset-name": preset_name}
    (directory / fname).write_text(json.dumps(payload, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Autoload [{kind:6s}]: {directory / fname} -> {preset_name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--speaker-preset", default="Honor MagicBook Pro 16 Reconstructed - Standard")
    parser.add_argument("--mic-preset", default="Honor MagicBook Pro 16 Mic - Calls (DeepFilterNet)")
    parser.add_argument("--sony-preset", default="Sony WH-1000XM5 - Music")
    parser.add_argument("--realme-preset", default="Realme Buds Air 7 Pro - Music (ANC on)")
    args = parser.parse_args()

    spk, mics, bt_sinks = find_devices(args.sony_preset, args.realme_preset)
    if not spk:
        print("WARNING: Built-in Speaker sink (HiFi__Speaker__sink) not found in pw-dump.")
    if not mics:
        print("WARNING: Built-in DMIC/Headset Mic sources not found in pw-dump.")

    for base in detect_ee_data_dirs():
        if spk:
            write_autoload(base / "autoload/output", spk, args.speaker_preset, "output")
        for mic in mics:
            write_autoload(base / "autoload/input", mic, args.mic_preset, "input")
        for bt_info, preset_name in bt_sinks:
            write_autoload(base / "autoload/output", bt_info, preset_name, "output")

    if bt_sinks:
        print(
            "NOTE: Newly paired Bluetooth headsets must be selected once as default output "
            "(desktop Sound settings or `wpctl set-default <id>`) so WirePlumber records them in default-nodes."
        )


if __name__ == "__main__":
    main()
