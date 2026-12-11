# Base board: routed 12 mm ply

The base is cut on the PrintNC from 12 mm ply with one **5 mm flat end mill**.
Everything comes from the CAD: `python tools/cad.py assembly` writes the
outline of every part standing on the board, and `python tools/gen_base.py`
turns those outlines into the layout, G-code, drawing and checks. Change the
CAD or a constant at the top of `tools/gen_base.py` and re-run; never edit the
`.nc` files.

| File | What |
|---|---|
| [cad/out/base/base-board.svg](../cad/out/base/base-board.svg) | 1:1 drawing of the top as it lies on the machine, with clip seats and pilot marks |
| [cad/out/base/checks.md](../cad/out/base/checks.md) | checks and cutting times |
| `cad/out/base/cam/*.nc` | the jobs, in order |
| `cad/out/base/base_features.json` | the same geometry, read back by the assembly |

## What's cut

Everything is milled from the top in **one setup**: no flip, no dowels.

- **Locating pockets** 2 mm deep, with 0.3 mm clearance, for both uprights, the camera rail, both light feet and the electronics box. The printed feet have R3 corners to match the 5 mm bit. Where a foot still has a sharp outside corner, the pocket gets a small round relief there instead.
- **Cable channels** 14 wide × 6 deep (`base_ch_w`, `base_ch_d` in params.csv) on the top face, from each upright to the electronics box. The motor and home-switch cables lie in them, so nothing trails across the scan area.
- **Clip seats**, round D12 × 2 deep, in pairs either side of a channel. Each printed `cable_clip` (cad/scripts/parts/base_clips.py) bridges the channel with its feet flush in two seats. Two 3.5 × 12 countersunk wood screws hold it; the tips stop 2.5 mm short of the underside. Clips sit at most 125 mm apart and next to each bend.
- **Hand holds** in both long sides.
- **Two wall keyholes** near the camera end, 400 mm apart (UK stud centres): hang the rig on two pan-head screws (head 9-11 mm, shank 4-5 mm), heavy end down. The heads sit on the board's face.

The electronics box sits behind the platter (−Y, `EBOX_XY` in cad/scripts/rig.py).
The cables come up out of the channel into the slot in its side wall.

## Stock and setup

- **12 mm ply** (`PLY_T`). If yours measures differently, change it and re-run.
- **3 mm MDF sacrificial sheet**, clamped to the bed, with the ply clamped on top
  outside the board's outline. Through cuts go 0.4 mm into the sacrificial sheet.
- The board lies with its long side along machine X and the camera end towards +X.
  - **Zero:** X0 Y0 at the board's front-left corner, Z0 on top of the ply.

## Order

| # | File | What |
|---|---|---|
| 1 | `A1_channels_clip_seats.nc` | cable channels and clip seats |
| 2 | `A2_pockets.nc` | locating pockets, 2 mm, cleared from the middle out |
| 3 | `A3_handholds_keyholes.nc` | hand holds (2.5 mm tabs) and the two wall keyholes |
| 4 | `A4_outline.nc` | outside profile, 6 tabs |

Cutting times are in [checks.md](../cad/out/base/checks.md), about 40 min in all.

## Feeds (constants at the top of `tools/gen_base.py`)

| | Value |
|---|---|
| Spindle | 18,000 rpm |
| Feed | 1500 mm/min (about 0.04 mm/tooth for a 2-flute 5 mm bit) |
| Entry | ramped in along the path over 25 mm (plunge feed 300 only for holes) |
| Depth per pass | 3 mm; through cuts in 5 passes to 12.4 |
| Pocket stepover | 2 mm (40 %) |

The G-code dialect matches the PCB and Rob's NX jobs: G21 G90 G17 G40 G94 G54,
no tool changes, no G43 or G28, no canned cycles.

## After cutting

1. Clean up the tabs and break the edges with sandpaper.
2. Stand each part in its pocket and drill 3 mm pilots through its screw holes.
   Fit the 4×20 csk wood screws.
3. Lay the cables in the channels, then screw the clips on (14 × 3.5×12 csk wood
   screws, 3 mm pilots 9 mm deep through the clip holes).
4. Fit the stick-on feet under the corners.
