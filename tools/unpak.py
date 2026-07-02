#!/usr/bin/env python3
"""Extractor for 49Games PACK v2 archives (RTL Ski Alpin Racing 2007).

Format (reverse-engineered 2026-07-02, confirmed against aluigi's 49games.bms):

    header:  'PACK' | u32 version(=2) | u32 file_count | u32 dir_end
    table:   file_count x 24-byte records at offset 16:
             u32 comp_size | u32 uncomp_size | u32 data_offset |
             u32 name_offset | u32 crc | u32 method
    names:   NUL-terminated paths at name_offset (absolute), directly
             after the table; data region starts at dir_end aligned to 0x20.
    method:  0x30 ('0') = stored, 0x6b ('k') = compressed with the game's
             custom LZMA-like range coder ("un49g").

Stored entries are extracted natively. Compressed entries are inflated via
QuickBMS (comtype un49g) under Wine, since the only known decompressor is
the x86 routine lifted from the game engine. One-time offline step.

Usage:
    unpak.py --list  <archive.pak>
    unpak.py --extract <archive.pak> <outdir> [--quickbms /path/quickbms.exe --bms 49games.bms]
"""

import argparse
import struct
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

RECORD = struct.Struct("<6I")
METHOD_STORED = 0x30
METHOD_UN49G = 0x6B


@dataclass
class Entry:
    name: str
    comp_size: int
    uncomp_size: int
    offset: int
    crc: int
    method: int


def read_table(pak: Path) -> list[Entry]:
    with pak.open("rb") as f:
        magic, version, count, dir_end = struct.unpack("<4sIII", f.read(16))
        if magic != b"PACK" or version != 2:
            raise ValueError(f"{pak}: not a PACK v2 archive (magic={magic!r} ver={version})")
        records = [RECORD.unpack(f.read(RECORD.size)) for _ in range(count)]
        f.seek(0)
        head = f.read(dir_end)
    entries = []
    for comp, uncomp, off, name_off, crc, method in records:
        name = head[name_off : head.index(b"\x00", name_off)].decode("ascii")
        entries.append(Entry(name, comp, uncomp, off, crc, method))
    return entries


def extract(pak: Path, outdir: Path, quickbms: Path | None, bms: Path | None) -> None:
    entries = read_table(pak)
    compressed = [e for e in entries if e.method == METHOD_UN49G]
    stored = [e for e in entries if e.method == METHOD_STORED]
    unknown = [e for e in entries if e.method not in (METHOD_STORED, METHOD_UN49G)]
    if unknown:
        raise ValueError(f"{pak}: unknown storage methods: {[hex(e.method) for e in unknown[:5]]}")

    outdir.mkdir(parents=True, exist_ok=True)
    with pak.open("rb") as f:
        for e in stored:
            dest = outdir / e.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            f.seek(e.offset)
            dest.write_bytes(f.read(e.comp_size))
    print(f"{pak.name}: {len(stored)} stored entries extracted natively")

    if compressed:
        if not (quickbms and bms):
            raise SystemExit(
                f"{pak.name}: {len(compressed)} compressed (un49g) entries need "
                "--quickbms and --bms (run under Wine)"
            )
        cmd = ["wine", str(quickbms), "-q", "-o", str(bms), str(pak), str(outdir)]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        tail = (res.stdout + res.stderr).strip().splitlines()[-2:]
        print(f"{pak.name}: quickbms rc={res.returncode} :: " + " | ".join(tail))
        if res.returncode not in (0,):
            raise SystemExit(1)

    missing = [e.name for e in entries if not (outdir / e.name).exists()]
    if missing:
        raise SystemExit(f"{pak.name}: {len(missing)} entries missing after extract: {missing[:5]}")
    print(f"{pak.name}: OK — all {len(entries)} entries on disk")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pak", type=Path)
    ap.add_argument("outdir", nargs="?", type=Path)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--quickbms", type=Path)
    ap.add_argument("--bms", type=Path)
    args = ap.parse_args()

    if args.list or not args.outdir:
        for e in read_table(args.pak):
            kind = "stored" if e.method == METHOD_STORED else "un49g"
            print(f"{e.uncomp_size:>12,}  {kind:6}  {e.name}")
        return
    extract(args.pak, args.outdir, args.quickbms, args.bms)


if __name__ == "__main__":
    sys.exit(main())
