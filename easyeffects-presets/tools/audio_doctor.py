#!/usr/bin/env python3
"""Diagnostic tool (--doctor) for HONOR MagicBook Pro 16 Linux audio stack.

SPDX-License-Identifier: CC0-1.0
"""
import json
import os
import platform
import subprocess
import sys
from pathlib import Path


def check(label: str, ok: bool, detail: str = ""):
    status = "OK" if ok else "WARN"
    print(f"[{status:4s}] {label}" + (f": {detail}" if detail else ""))
    return ok


def main():
    print(f"Kernel: {platform.release()}")

    # 1. PipeWire nodes
    try:
        dump = json.loads(subprocess.check_output(["pw-dump"], text=True))
    except Exception as exc:
        check("PipeWire (pw-dump)", False, str(exc))
        sys.exit(1)

    names = [o.get("info", {}).get("props", {}).get("node.name", "") for o in dump]
    has_spk = any("HiFi__Speaker__sink" in n for n in names)
    has_mic = any("HiFi__Mic1__source" in n for n in names)
    has_ee = any(n == "easyeffects_sink" for n in names)
    has_pw_fc = any(n == "honor_magicbook_pro_16_dsp_sink" for n in names)

    check("Built-in Speaker sink", has_spk, "HiFi__Speaker__sink")
    check("Built-in Digital Mic", has_mic, "HiFi__Mic1__source")
    check("EasyEffects sink", has_ee, "active" if has_ee else "not running")
    check("Native PipeWire filter-chain", not (has_ee and has_pw_fc),
          "CONFLICT: both EasyEffects and native filter-chain are active!" if (has_ee and has_pw_fc)
          else ("active (standalone)" if has_pw_fc else "not loaded (no conflict)"))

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
            al_dir = base / "autoload" / kind
            if not al_dir.exists():
                continue
            for p in sorted(al_dir.glob("*.json")):
                try:
                    d = json.loads(p.read_text(encoding="utf-8"))
                    target = base / kind / f"{d['preset-name']}.json"
                    check(f"{label} autoload [{kind}] {p.stem}", target.is_file(), d["preset-name"])
                except Exception as exc:
                    check(f"{label} autoload [{kind}] {p.name}", False, str(exc))


if __name__ == "__main__":
    main()
