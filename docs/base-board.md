# Base board: routed 12 mm ply

The base is cut on the PrintNC from 12 mm ply with one **5 mm flat end mill**.
Everything comes from the CAD: `python tools/cad.py assembly` writes the
outline of every part standing on the board, and `python tools/gen_base.py`
turns those outlines into the layout, G-code, drawing and checks. Change the
CAD or a constant at the top of `tools/gen_base.py` and re-run; never edit the
`.nc` files.

| File | What |
|---|---|
| [cad/out/base/base-board.svg](../cad/out/base/base-board.svg) | 1:1 drawing of both sides, as they lie on the machine |
| [cad/out/base/checks.md](../cad/out/base/checks.md) | checks and cutting times |
| `cad/out/base/cam/*.nc` | the jobs, in order |
| `cad/out/base/base_features.json` | the same geometry, read back by the assembly |

## What's cut

- **Side A, the top:**
  - **Locating pockets** 2 mm deep, with 0.3 mm clearance, for both uprights, the camera rail, both light feet and the electronics box. The printed feet have R3 corners to match the 5 mm bit. Where a foot still has a sharp outside corner, the pocket gets a small round relief there instead.
  - **Cable drops**, one beside each upright and one by the electronics box.
  - **Hand holds** in both long sides.
  - **Two wall keyholes** near the camera end, 400 mm apart (UK stud centres): hang the rig on two pan-head screws (head 9-11 mm, shank 4-5 mm), heavy end down. The heads sit on the board's face.
  - **Two 6 mm flip dowel holes** on the board's centre line.
- **Side B, the underside:** **cable channels** 10 wide × 6 deep from each upright's drop to the box's drop. The motor and home-switch cables run in them, so nothing trails across the scan area.

The electronics box sits behind the platter (−Y). Its top is 142 mm below the
pitch axis. At that height the circle swept by the tilting parts only reaches
|y| < 102 mm, and the box starts at y −111.

## Stock and setup

- **12 mm ply** (`PLY_T`). If yours measures differently, change it and re-run.
- **3 mm MDF sacrificial sheet**, clamped to the bed, with the ply clamped on top
  outside the board's outline. Through cuts go 0.4 mm into the sacrificial
  sheet. The dowel holes go 2 mm into it (1 mm of MDF left under them).
- **Two 6 mm dowels:** print `flip_dowel` (cad/out/stl/flip_dowel.stl, 5.95 x 12 mm: 10 mm in the ply, 2 mm in the MDF).
  Sand one if it's tight.
- The board lies with its long side along machine X and the camera end towards +X.
  - **Side A zero:** X0 Y0 at the board's front-left corner, Z0 on top of the ply.

## Order

| # | File | What | Notes |
|---|---|---|---|
| 1 | `A1_dowels_cable_drops.nc` | 6 mm dowel holes (helical) and the cable drops | dowel holes go into the sacrificial sheet: **leave that sheet clamped until side B is done** |
| 2 | `A2_pockets.nc` | locating pockets, 2 mm, cleared from the middle out | |
| 3 | `A3_handholds_keyholes.nc` | hand holds (2.5 mm tabs) and the two wall keyholes | |
| 4 | `A4_outline.nc` | outside profile, 6 tabs | |
| 5 | **flip** | cut the tabs (a flush-cut saw or a knife), turn the board over left-to-right about its long centre line, drop it onto the two dowels, clamp at the edges | **don't re-zero X or Y**. Re-touch Z on top of the flipped board |
| 6 | `B1_underside_channels.nc` | cable channels | |

Cutting times are in [checks.md](../cad/out/base/checks.md), about 37 min in all.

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
3. Fit the stick-on feet under the corners, clear of the channels.
