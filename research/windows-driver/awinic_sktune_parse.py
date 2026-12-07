#!/usr/bin/env python3
"""Parse EQ, TLV module table, and 3-band MBDRC curves from Awinic SKTune binary configs.

Backwards-compatible CLI:
  python3 awinic_sktune_parse.py Standard [path/to/awinic_SKTune_config.bin]
  python3 awinic_sktune_parse.py Standard [path] --drc --modules
"""
import argparse
import struct
import sys
from pathlib import Path

BASE = 0x410
SCENE_SIZE = 6496
NAMES = "Bypass Game Moive Music SpaceDefaut SpaceMoive SpaceVedio SpaceVoice Standard Voice".split()

MODULE_NAMES = {
    0: "EQ Section A (mode-dependent)",
    1: "MBDRC (3-band)",
    2: "Peak Limiter",
    3: "Gain / Volume (disabled)",
    6: "Spatial / MSE Bass-DRC (Space scenes)",
    7: "Reserved / Auxiliary (disabled)",
    8: "EQ Section B (speaker correction)",
    9: "Reserved / Auxiliary (disabled)",
    10: "SDRC (Single-band DRC)",
    12: "Virtual Bass / ABE",
    13: "Pre-Limiter / 2-band Dynamic EQ",
    14: "Reserved / Auxiliary (disabled)",
}


def I(blk: bytes, o: int) -> int:
    return struct.unpack_from("<i", blk, o)[0]


def F(blk: bytes, o: int) -> float:
    return struct.unpack_from("<f", blk, o)[0]


def recs(b: bytes, p: int):
    blk = b[BASE + p * SCENE_SIZE : BASE + (p + 1) * SCENE_SIZE]
    out = []
    for o in range(0, len(blk) - 24, 4):
        if (
            I(blk, o + 20) in (12, 24, 36, 48)
            and I(blk, o) in (0, 1)
            and 0 <= I(blk, o + 4) <= 10
            and 10 <= F(blk, o + 8) <= 24000
            and -40 <= F(blk, o + 12) <= 40
            and 0 < F(blk, o + 16) <= 50
        ):
            out.append((o, I(blk, o), I(blk, o + 4), F(blk, o + 8), round(F(blk, o + 12), 2), round(F(blk, o + 16), 3), I(blk, o + 20)))
    return out


def parse_tlv_modules(blk: bytes) -> list[tuple[int, int, int]]:
    """Return list of (payload_offset, module_id, size) starting at scene offset 620."""
    pos = 620
    mods = []
    while pos + 12 <= len(blk):
        mid, unk, msz = struct.unpack_from("<iii", blk, pos)
        if 0 <= mid <= 64 and unk == 0 and 4 <= msz <= len(blk) - pos - 12:
            mods.append((pos + 12, mid, msz))
            pos += 12 + msz
        else:
            break
    return mods


def parse_mbdrc(blk: bytes) -> dict | None:
    """Decode module id=1 (3-band MBDRC) from an Awinic SKTune scene block."""
    for payload_off, mid, msz in parse_tlv_modules(blk):
        if mid != 1 or msz < 600:
            continue
        m = blk[payload_off : payload_off + msz]
        en = I(m, 0)
        bands_num = I(m, 16)
        xover = [round(F(m, 20 + 4 * k), 1) for k in range(2)]
        bands = []
        for bi in range(min(bands_num, 4)):
            bo = 76 + bi * 88
            bands.append(
                {
                    "band": bi,
                    "en": I(m, bo),
                    "att_ms": round(F(m, bo + 4), 2),
                    "rel_ms": round(F(m, bo + 8), 2),
                    "rms_ms": round(F(m, bo + 12), 2),
                    "knee_db": round(F(m, bo + 16), 2),
                    "hold_ms": round(F(m, bo + 20), 2),
                    "in_db": [round(F(m, bo + 32 + 4 * k), 1) for k in range(7)],
                    "out_db": [round(F(m, bo + 60 + 4 * k), 1) for k in range(7)],
                }
            )
        return {"en": en, "bands_num": bands_num, "xover_hz": xover, "bands": bands}
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", choices=NAMES)
    parser.add_argument("path", nargs="?", default="raw/rtk2/awinic/awinic/awinic_SKTune_config.bin")
    parser.add_argument("--modules", action="store_true", help="Print TLV module table")
    parser.add_argument("--drc", action="store_true", help="Print decoded 3-band MBDRC (module id=1)")
    args = parser.parse_args()

    b = Path(args.path).read_bytes()
    p = NAMES.index(args.scene)
    blk = b[BASE + p * SCENE_SIZE : BASE + (p + 1) * SCENE_SIZE]

    if not args.modules and not args.drc:
        for r in recs(b, p):
            print(r)
        return

    if args.modules:
        print(f"=== TLV modules ({args.scene}) ===")
        for off, mid, msz in parse_tlv_modules(blk):
            en = I(blk, off)
            label = MODULE_NAMES.get(mid, "Unknown")
            print(f"  id={mid:2d} en={en} offset={off:4d} size={msz:4d}  {label}")
    if args.drc:
        drc = parse_mbdrc(blk)
        print(f"=== MBDRC ({args.scene}) ===")
        if drc:
            print(f"  en={drc['en']} bands={drc['bands_num']} xover={drc['xover_hz']} Hz")
            for bd in drc["bands"]:
                print(
                    f"  band{bd['band']}: en={bd['en']} att={bd['att_ms']} rel={bd['rel_ms']} "
                    f"rms={bd['rms_ms']} knee={bd['knee_db']} hold={bd['hold_ms']} "
                    f"in={bd['in_db']} -> out={bd['out_db']}"
                )


if __name__ == "__main__":
    main()
