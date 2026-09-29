# SAR2007

An Android remake of **RTL Ski Alpin Racing 2007** (49Games / RTL Sports),
rebuilt from the original game's own data files — the same approach as
[pm98-android](https://github.com/Matswm86/pm98-android): a non-commercial fan
remake for personal use, built from a legally owned copy of the PC game.

> **Status: Stage 0 — extraction toolkit.** The game's archive container,
> chunk format and texture encodings are reverse-engineered; all four
> archives extract cleanly (2.8 GB of assets: full database, menu art,
> fonts, ~20 real World Cup courses, commentary audio).

Original game © 49Games GmbH / RTL interactive. No game assets are
distributed in this repository — the tools here extract them from your own
copy of the game.

## Roadmap

1. **Stage 0 — extraction toolkit** ✅ PACK v2 unpacker, chunk walker,
   texture export (`tools/`), format docs (`docs/re/`)
2. **Stage 1 — ground truth** — original under Wine, reference captures
3. **Stage 2 — 3D vertical slice** — one real course rendered and skiable
   in Godot 4 on Android (EGEO mesh RE is the gate)
4. **Stage 3 — full race game** — all venues + disciplines (DH/SG/GS/SL),
   original HUD, AI times, commentary
5. **Stage 4 — career mode** — full original database: equipment shop,
   sponsors, trainers, wax, World Cup calendar, prize money
6. **Stage 5 — polish + releases** — CI-built APKs

## Tools

| tool | purpose |
|---|---|
| `tools/unpak.py` | list/extract 49Games `PACK` v2 archives (`balance/packfile/levels/speech.pak`) |
| `tools/finchunks.py` | walk `0xDEADBEEF` chunk containers (`.fin/.scl/.dat`) |
| `tools/fin2png.py` | export BMAP texture chunks as PNG (ARGB8888, 8-bit, DXT1; other formats are skipped) |
| `tools/explore_pak.py` | forensic probe used to crack the container (kept for reference) |

Format documentation lives in [`docs/re/`](docs/re/).

## Requirements

Python 3.11+, Pillow. Compressed pak entries additionally need QuickBMS
(`49games.bms`, comtype `un49g`) under Wine — a one-time offline extraction
step; see `docs/re/pak-format.md`.
