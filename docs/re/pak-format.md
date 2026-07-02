# 49Games PACK v2 container (SAR2007)

Reverse-engineered 2026-07-02 from `balance.pak` / `speech.pak` / `packfile.pak` /
`levels.pak` table math; independently confirmed by Luigi Auriemma's `49games.bms`
QuickBMS script (https://aluigi.altervista.org/bms/49games.bms — "RTL Skispringen,
Ski Alpin series").

## Layout

| offset | size | field |
|---|---|---|
| 0x00 | 4 | magic `PACK` |
| 0x04 | u32 | version = 2 |
| 0x08 | u32 | file_count |
| 0x0C | u32 | dir_end — end of header+table+names; data region starts here, entries aligned to 0x20 |
| 0x10 | 24 × file_count | file table |
| after table | — | NUL-terminated path strings (referenced by absolute offset) |

### File record (24 bytes, little-endian)

| field | meaning |
|---|---|
| u32 comp_size | bytes stored in the pak |
| u32 uncomp_size | bytes after decompression (== comp_size when stored) |
| u32 data_offset | absolute, 0x20-aligned |
| u32 name_offset | absolute into the name block |
| u32 crc | checksum (unverified which polynomial / over what) |
| u32 method | `0x30` ('0') = stored · `0x6b` ('k') = un49g-compressed |

## Compression ("un49g")

Custom LZMA-like binary range coder ripped from the engine. Only known
implementation is the 32-bit x86 routine embedded in QuickBMS
(`src/included/un49g.c`, executable dump). We extract via QuickBMS under Wine
(one-time offline step); `tools/unpak.py` parses tables natively and handles
stored entries in pure Python.

Entropy of compressed payloads ≈ 7.7 bits/byte, ratios ~5:1 on text.

## Archive contents (this game)

| pak | files | what |
|---|---|---|
| balance.pak | 34 | `gamedata/*.txt` — full database: skier roster (`standardfahrer_u.txt`), shop (13 categories), sponsors, trainers, wax, events, cups, prize money, timetable, quickstart presets, EN/DE localization. `_u` files are UTF-16LE TSV with CRLF. |
| packfile.pak | 60 | `gfx/` — menu/shop/HUD sprite containers (`*_pch.fin`), fonts (`gfx/font/*.scl`), FX sprites, cockpit/game HUD |
| levels.pak | 329 | `level/` — per-course mesh containers `<venue>_<discipline>_mesh_pch.fin` (~55 MB each uncompressed), `extraobjects/*.dat`, `.mnt`/`.obs` course data |
| speech.pak | 2474 | `sound/voice/{de,en}/*.ogg` — commentary, stored uncompressed |

## Extraction

```bash
# list (pure python)
tools/unpak.py --list balance.pak
# full extract (wine + quickbms for compressed entries)
tools/unpak.py balance.pak extracted/balance \
    --quickbms <path>/quickbms.exe --bms <path>/49games.bms
```

Coverage reported by QuickBMS: 99% of each pak accounted for (rest = alignment
padding).
