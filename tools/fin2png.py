#!/usr/bin/env python3
"""Export BMAP bitmap chunks from 49Games DEADBEEF containers as PNG.

Pixel formats observed (verified by mip-chain byte math, docs/re/fin-chunks.md):
    5  = ARGB8888 (4 B/px)
    7  = 8-bit single channel (font alpha / luminance)
    12 = DXT1 (block-compressed; pitch = bytes per block row)
Other ids are reported and skipped until mapped.

DXT decoding trick: wrap the raw top-mip data in a minimal DDS header and let
Pillow's DDS plugin decode it — no external deps.

Usage: fin2png.py <container> <outdir> [--limit N]
"""

import argparse
import io
import struct
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from finchunks import parse  # noqa: E402


def dds_header(w: int, h: int, fourcc: bytes) -> bytes:
    # minimal DDS_HEADER for a compressed texture, single mip
    flags = 0x1 | 0x2 | 0x4 | 0x1000 | 0x80000  # caps|height|width|pixelformat|linearsize
    pf = struct.pack("<II4s5I", 32, 0x4, fourcc, 0, 0, 0, 0, 0)
    return (
        b"DDS "
        + struct.pack("<7I", 124, flags, h, w, max(1, (w // 4) * (h // 4) * 8), 0, 0)
        + b"\x00" * 44
        + pf
        + struct.pack("<5I", 0x1000, 0, 0, 0, 0)
    )


def decode_bmap(data: bytes, off: int):
    ver, _u1, w, h, pitch, fmt, mips, _u2, _u3, dsize = struct.unpack_from("<10I", data, off + 4)
    pixels_off = off + 4 + 40  # header observed: 10 u32 fields + 2 reserved? verify per file
    # locate top-mip size
    if fmt == 5:
        top = w * h * 4
        raw = data[pixels_off : pixels_off + top]
        if len(raw) < top:
            return None, f"short read fmt5 {w}x{h}"
        img = Image.frombytes("RGBA", (w, h), raw, "raw", "BGRA")
        return img, f"{w}x{h} ARGB8888"
    if fmt == 7:
        top = w * h
        raw = data[pixels_off : pixels_off + top]
        img = Image.frombytes("L", (w, h), raw)
        return img, f"{w}x{h} L8"
    if fmt == 12:
        top = max(8, (w // 4) * (h // 4) * 8)
        raw = data[pixels_off : pixels_off + top]
        img = Image.open(io.BytesIO(dds_header(w, h, b"DXT1") + raw))
        return img.convert("RGBA"), f"{w}x{h} DXT1"
    return None, f"unmapped fmt={fmt} {w}x{h} pitch={pitch} mips={mips} data={dsize:#x} v{ver}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("container", type=Path)
    ap.add_argument("outdir", type=Path)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    data, tags, offsets = parse(args.container)
    args.outdir.mkdir(parents=True, exist_ok=True)
    n = ok = 0
    for i, (tag, off) in enumerate(zip(tags, offsets)):
        if tag != b"BMAP" or off is None:
            continue
        n += 1
        if args.limit and n > args.limit:
            break
        img, note = decode_bmap(data, off)
        if img is None:
            print(f"  [{i}] SKIP {note}")
            continue
        dest = args.outdir / f"{args.container.stem}_{i:03}.png"
        img.save(dest)
        ok += 1
        print(f"  [{i}] {note} -> {dest.name}")
    print(f"{args.container.name}: {ok}/{n} BMAPs exported")


if __name__ == "__main__":
    main()
