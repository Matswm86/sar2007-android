#!/usr/bin/env python3
"""Walk the chunk structure of 49Games DEADBEEF containers (.fin/.scl/.dat).

Layout (RE 2026-07-02):
    u32 magic 0xDEADBEEF | u32 version(=1) | u32 chunk_count | u32 zero
    chunk_count x 4-byte chunk type tags (directory, in file order)
    chunks follow sequentially, each starting with its 4-byte tag repeated.

Chunk payload layouts are per-type; BMAP (bitmap) starts:
    u32 version | u32 ? | u32 width | u32 height | u32 pitch | u32 format
    u32 mips | u32 ? | u32 ? | u32 data_size | ... | pixel data

Usage: finchunks.py <file> [--bmaps]
"""

import argparse
import struct
from pathlib import Path


def parse(path: Path):
    data = path.read_bytes()
    magic, version, count, zero = struct.unpack_from("<IIII", data, 0)
    if magic != 0xDEADBEEF:
        raise ValueError(f"{path}: bad magic {magic:#x}")
    tags = [data[16 + i * 4 : 20 + i * 4] for i in range(count)]
    # chunks appear sequentially after the directory, each led by its tag
    pos = 16 + count * 4
    offsets = []
    for tag in tags:
        idx = data.find(tag, pos)
        if idx < 0:
            offsets.append(None)
            continue
        offsets.append(idx)
        pos = idx + 4
    return data, tags, offsets


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("file", type=Path)
    ap.add_argument("--bmaps", action="store_true", help="dump BMAP headers")
    args = ap.parse_args()

    data, tags, offsets = parse(args.file)
    print(f"{args.file.name}: {len(tags)} chunks, {len(data):,} bytes")
    for i, (tag, off) in enumerate(zip(tags, offsets)):
        end = offsets[i + 1] if i + 1 < len(offsets) and offsets[i + 1] else len(data)
        size = (end - off) if off is not None else -1
        line = (
            f"  [{i:3}] {tag.decode(errors='replace')} @ {off:#x} ~{size:,}B"
            if off
            else f"  [{i:3}] {tag} MISSING"
        )
        if args.bmaps and tag == b"BMAP" and off:
            ver, u1, w, h, pitch, fmt, mips, u2, u3, dsize = struct.unpack_from(
                "<10I", data, off + 4
            )
            line += f"  | v{ver} {w}x{h} pitch={pitch} fmt={fmt} mips={mips} data={dsize:#x}"
        print(line)


if __name__ == "__main__":
    main()
