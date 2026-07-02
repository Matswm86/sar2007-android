# 49Games DEADBEEF chunk containers (.fin / .scl / .dat)

All engine assets (sprites, fonts, materials, textures, level geometry) live in
one chunked container format. RE 2026-07-02; parser: `tools/finchunks.py`,
texture export: `tools/fin2png.py`.

## Layout

```
u32 magic 0xDEADBEEF | u32 version(=1) | u32 chunk_count | u32 zero
chunk_count x 4-byte type tags        # directory, in file order
chunks, sequential, each starting with its 4-byte tag repeated
```

## Chunk types observed

| tag | contents |
|---|---|
| SPRH | sprite header (atlas metadata) |
| EMAT | material |
| ETEX | texture reference (binds following BMAP) |
| BMAP | bitmap: header + raw pixel data incl. mip chain |
| UFNT | font metrics (glyph table) |
| LIST | node list / scene table (in level .dat) |
| USTP | unknown, level .dat |
| EGEO | geometry (mesh data — vertex/index buffers; level meshes, RE pending) |

## BMAP header (after tag)

```
u32 version(=3) | u32 ? | u32 width | u32 height | u32 pitch |
u32 format | u32 mip_count | u32 ? | u32 ? | u32 data_size | ... pixels @ tag+44
```

`data_size` covers the full mip chain. Format ids, verified by mip-chain byte
math across 1,685 BMAPs in 70 containers:

| fmt | encoding | evidence |
|---|---|---|
| 2 | 16 bpp (RGBA4444/1555 — pin down visually) | chain px x2 == data_size |
| 3 | 16 bpp variant | chain px x2 == data_size |
| 5 | ARGB8888 (BGRA byte order) | chain px x4; visually verified (portraits) |
| 7 | 8 bpp luminance/alpha (fonts) | w*h == data_size, mips=1 |
| 8 | 8 bpp | chain px x1 |
| 12 | DXT1 | chain px x0.5; pitch = block-row bytes |
| 13 | 8 bpp (palette?) rare | chain px x1 |
| 14 | DXT5 (or DXT3 — pin down visually) | chain px x1 |

Counts in sample: fmt5 858 · fmt14 477 · fmt12 254 · fmt2 55 · fmt3 27 · others <10.

## Per-course files (levels.pak)

```
level/<venue>_<disc>.mnt            # course metadata (magic 0xFEED0FAB), disc = dh/sg/gs/sl
level/<venue>_<disc>_mesh_pch.fin   # course mesh, high LOD (~55 MB uncompressed)
level/<venue>_<disc>_mesh_pcl.fin   # low LOD
level/<venue>_<disc>_land_pch/pcl.fin  # surrounding terrain
level/<venue>_<disc>_fx.scl, _fxlight.scl
level/extraobjects/<n>_<m>.dat      # extra scene objects (EGEO + textures)
level/extraobjects/<n>_<m>.obs      # raw float transforms (16-byte records, no header)
```

`_pch`/`_pcl` = packed high/low detail (naming guess). EGEO vertex/index layout
is the next RE target (Stage 2 vertical slice).
