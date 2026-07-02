#!/usr/bin/env python3
"""Exploratory probe of the 49Games PACK v2 container (SAR2007).

Hypothesis space: header = 'PACK' + u32 version + u32 count, then a table of
fixed-size records, then (somewhere) a filename block, then payloads.
This script prints structure evidence; it writes nothing.
"""

import struct
import sys
from pathlib import Path

GAME = Path("/home/mats/backup/Div/Ski Alpin Racing 2007")


def u32s(b: bytes) -> list[int]:
    return list(struct.unpack(f"<{len(b) // 4}I", b[: len(b) // 4 * 4]))


def probe(name: str) -> None:
    p = GAME / name
    size = p.stat().st_size
    with p.open("rb") as f:
        head = f.read(64)
        magic, ver, count = struct.unpack_from("<4sII", head, 0)
        print(f"\n== {name}  size={size:,}  magic={magic!r} ver={ver} count={count}")

        # find first filename-looking string and its offset
        f.seek(0)
        chunk = f.read(min(size, 4_000_000))
    idx = chunk.find(b"gamedata/")
    if idx < 0:
        idx = chunk.find(b"level/")
    if idx < 0:
        idx = chunk.find(b"speech/")
    if idx < 0:
        # any ascii run of len>=10 containing '/'
        import re

        m = re.search(rb"[ -~]{10,}", chunk[12:])
        idx = 12 + m.start() if m else -1
    print(f"first name-ish string at offset {idx:#x}")
    if idx >= 0:
        print("   context:", chunk[max(0, idx - 16) : idx + 48])

    # If names start at idx, bytes 12..idx are the table: infer record size
    table = chunk[12:idx] if idx > 12 else b""
    n = len(table)
    print(f"table bytes = {n} ; /count = {n / count if count else 0:.2f}")
    for rec_size in (16, 20, 24, 28, 32):
        if count and n == count * rec_size:
            print(f"   EXACT FIT: {rec_size}-byte records x {count}")
            for i in range(min(4, count)):
                rec = table[i * rec_size : (i + 1) * rec_size]
                print(f"   rec{i}: {[hex(v) for v in u32s(rec)]}")
    # also dump first 3 records assuming 24
    if not any(count and n == count * s for s in (16, 20, 24, 28, 32)):
        print("   no exact fit; first 96 table bytes as u32:")
        print("  ", [hex(v) for v in u32s(table[:96])])


for name in ("balance.pak", "speech.pak", "packfile.pak", "levels.pak"):
    probe(name)

sys.exit(0)
