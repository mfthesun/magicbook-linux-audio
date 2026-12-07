#!/usr/bin/env python3
"""Diagnostic tool (--doctor) for HONOR MagicBook Pro 16 Linux audio stack.

SPDX-License-Identifier: CC0-1.0
"""
import json
import math
import os
import platform
import subprocess
import sys
from pathlib import Path


def check(label: str, ok: bool, detail: str = ""):
    status = "OK" if ok else "WARN"
    print(f"[{status:4s}] {label}" + (f": {detail}" if detail else ""))
    return ok


def build_route_map(dump: list[dict]) -> dict[tuple[int, int, str], str]:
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


def get_default_sink(dump: list[dict]) -> str:
    for obj in dump:
        if obj.get("type") != "PipeWire:Interface:Metadata":
            continue
        if obj.get("props", {}).get("metadata.name") != "default":
            continue
        for item in obj.get("metadata", []):
            if item.get("key") == "default.audio.sink":
                val = item.get("value")
                if isinstance(val, dict):
                    return val.get("name", "")
    return ""


def normalize_bt_mac(node_name: str) -> str:
    if not node_name.startswith("bluez_output."):
        return ""
    body = node_name[len("bluez_output."):]
    body = body.split(".", 1)[0]
    return body.replace("_", ":").upper()


def main():
    print(f"Kernel: {platform.release()}")

    # 1. PipeWire nodes
    try:
        dump = json.loads(subprocess.check_output(["pw-dump"], text=True))
    except Exception as exc:
        check("PipeWire (pw-dump)", False, str(exc))
        sys.exit(1)

    routes = build_route_map(dump)
    default_sink = get_default_sink(dump)

    nodes_by_name: dict[str, dict] = {}
    bt_sinks: dict[str, tuple[int, str, str]] = {}  # mac -> (id, node.name, route_desc)
    ee_sink_obj: dict | None = None
    names: list[str] = []

    for obj in dump:
        if obj.get("type") != "PipeWire:Interface:Node":
            continue
        props = obj.get("info", {}).get("props", {})
        name = props.get("node.name", "")
        media_class = props.get("media.class", "")
        if not name:
            continue
        names.append(name)
        nodes_by_name[name] = props
        if name == "easyeffects_sink":
            ee_sink_obj = obj
        if media_class == "Audio/Sink" and name.startswith("bluez_output."):
            mac = normalize_bt_mac(name)
            rdesc = routes.get((props.get("device.id"), props.get("card.profile.device"), "Output"), "")
            bt_sinks[mac] = (obj.get("id", -1), name, rdesc)

    has_spk = any("HiFi__Speaker__sink" in n for n in names)
    has_mic = any("HiFi__Mic1__source" in n for n in names)
    has_ee = any(n == "easyeffects_sink" for n in names)
    has_pw_fc = any(n == "honor_magicbook_pro_16_dsp_sink" for n in names)

    check("Built-in Speaker sink", has_spk, "HiFi__Speaker__sink")
    check("Built-in Digital Mic", has_mic, "HiFi__Mic1__source")
    check("EasyEffects sink", has_ee, "active" if has_ee else "not running")
    if ee_sink_obj is not None:
        ee_id = ee_sink_obj.get("id", -1)
        ee_props_list = ee_sink_obj.get("info", {}).get("params", {}).get("Props", [])
        ee_vols: list[float] = []
        ee_muted = False
        for item in ee_props_list:
            if "channelVolumes" in item and isinstance(item["channelVolumes"], list):
                ee_vols = [float(v) for v in item["channelVolumes"]]
            if "mute" in item:
                ee_muted = bool(item["mute"])
        if ee_muted:
            check("EasyEffects sink volume", False, f"MUTED; unmute or run `wpctl set-mute {ee_id} 0`")
        elif ee_vols and min(ee_vols) < 0.99:
            min_v = min(ee_vols)
            db_loss = 20.0 * math.log10(max(min_v, 1e-6))
            check(
                "EasyEffects sink volume",
                False,
                f"{min_v * 100:.0f}% ({db_loss:+.2f} dB attenuation); fix with `wpctl set-volume {ee_id} 1.0`",
            )
        else:
            check("EasyEffects sink volume", True, "100% (0.0 dB)")
    check("Native PipeWire filter-chain", not (has_ee and has_pw_fc),
          "CONFLICT: both EasyEffects and native filter-chain are active!" if (has_ee and has_pw_fc)
          else ("active (standalone)" if has_pw_fc else "not loaded (no conflict)"))

    if bt_sinks and "HiFi__Speaker__sink" in default_sink:
        first_id, first_name, _ = next(iter(bt_sinks.values()))
        check(
            "Default sink vs connected BT",
            False,
            f"default.audio.sink is Speaker while {first_name} is connected; "
            f"select it once in Sound settings or run `wpctl set-default {first_id}`",
        )

    # 2. Check ~/.config/pipewire/pipewire.conf.d/ conflict file
    pw_conf = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "pipewire/pipewire.conf.d/90-honor-magicbook-pro-16-speakers.conf"
    if pw_conf.exists() and has_ee:
        check("Stacked DSP check", False, f"{pw_conf} exists while EasyEffects is active")

    # 3. Check EasyEffects Flatpak / Native presets, IRS & autoload integrity
    for label, base in [
        ("Flatpak EasyEffects", Path.home() / ".var/app/com.github.wwmm.easyeffects/data/easyeffects"),
        ("Native EasyEffects", Path.home() / ".local/share/easyeffects"),
    ]:
        if not base.exists():
            continue
        irs = base / "irs/WDR Control Room 1 BRIR (KU100, True Stereo, 48kHz).irs"
        check(f"{label} WDR BRIR IRS", irs.is_file(), str(irs.name))
        for kind in ("output", "input"):
            direction = "Output" if kind == "output" else "Input"
            al_dir = base / "autoload" / kind
            if not al_dir.exists():
                continue
            for p in sorted(al_dir.glob("*.json")):
                try:
                    d = json.loads(p.read_text(encoding="utf-8"))
                    target = base / kind / f"{d['preset-name']}.json"
                    ok = target.is_file()
                    detail = d["preset-name"]
                    dev = d.get("device", "")
                    prof = d.get("device-profile", "")
                    if ok and dev.startswith("bluez_output."):
                        mac = normalize_bt_mac(dev)
                        if mac in bt_sinks:
                            _, live_name, live_route = bt_sinks[mac]
                            if dev != live_name or (live_route and prof != live_route):
                                ok = False
                                detail = f"stale BT autoload; expected {live_name}:{live_route}"
                    elif ok and dev in nodes_by_name:
                        props = nodes_by_name[dev]
                        live_route = routes.get((props.get("device.id"), props.get("card.profile.device"), direction), "")
                        if live_route and prof != live_route:
                            ok = False
                            detail = f"route mismatch ({prof!r} != {live_route!r}); expected {dev}:{live_route}"
                    check(f"{label} autoload [{kind}] {p.stem}", ok, detail)
                except Exception as exc:
                    check(f"{label} autoload [{kind}] {p.name}", False, str(exc))


if __name__ == "__main__":
    main()
