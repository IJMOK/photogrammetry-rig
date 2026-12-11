# Cross-cutting findings (Claude, while consolidating)

## Export bug: parts not dropped onto the bed
`cad/build.py print_oriented()` lays each part on z 0 with `shape.BoundBox.ZMin`. OpenCASCADE's quick
bounding box is loose on curved/rounded shapes, so some STLs float above the bed (lowest point):
arca_plate_test 1.44, pol_clip 1.24, pol_clip_cased 1.24, knob_m4 0.31, cradle_jaw_spring_cased 0.28,
camera_carriage 0.21 mm. Fix: use `shape.optimalBoundingBox()` (or the min vertex z of a fine
tessellation). Some wave-1 "floats above the bed" findings may be this bug, not the design: re-check
each after the fix (socket_boss 2.5 and light_post 2.0 are NOT explained by it: those STLs reach z 0).

## Parts standing on almost nothing (bed contact area from the STL)
yaw_switch_mount 0 mm2, pol_arm_bar_uni 3, cradle_jaw 9, polariser_bezel 15, flip_dowel 18,
cradle_jaw_uni 25, pol_clip 61, light_post 96. Each needs its print rotation checked (or a flat
added on the bed side). flip_dowel is round by design (may go: one-side milling).

## Review tooling notes
- check_print.py skips parts > 1500 edges (gears, textured discs, camera_rail, coupons).
- Bed contact area check above should become part of check_print.py.

## From lights/electronics wave 2
- **E-stop is software only** (IO18): a hung ESP32 wouldn't stop the motors. Safety: put a second NC
  contact in the drivers' EN line (or the 12 V feed), or rename it "pause". Needs Rob's call (PCB/wiring).
- **Hex pockets cut in air:** light_post's M4 nut pocket AND camera.py head_block's (same wrong rotation
  sign): the printed parts have no nut pocket. Check every `_hex_x`/rotated hex in the repo.
- **Unmodelled fasteners** (1/4"-20 under light_plate, wood screws) hide clashes: add them as vitamins.
- **Wood screws too long** for 12 mm ply with 2 mm pockets: 4x14 feet, 4x12 ebox tabs (BOM).
- **Sweep gaps:** the sweep tests the camera only at cam_dist 250 (not rail_min 150), and leaves out
  the holders/object (add a wing-sized box) and holder_hex_key.

## Base board (wave 3)
Cable channels moved from the underside to the TOP face: one setup, no flip, no dowels, no side B.
- `tools/gen_base.py`: channel 14 wide x 6 deep (6 mm ply left), same routes (each upright to the ebox), 6 clips with
  12 seats (D12 x 2 deep, flush feet, 3 mm wood between seat and channel), pilot marks (red crosses in the drawing,
  drill 2.5 mm x 10 by hand; no spot cut). Dowels, B1 job, side B in drawing/checks/docstring removed.
  G-code: A1 channels + seats, A2 pockets, A3 hand holds + keyholes, A4 outline (dialect and safety unchanged).
- Through cable-drop slots REMOVED: the cables run over the surface and into the ebox's side-wall slot, nothing has to
  go under a part. The channel now ends 29 mm left of the ebox (room for a last clip); the cable crosses that on the surface.
- Shared numbers: params.csv rows `base_*` (group base), read by gen_base.py (csv) and parts/base_clips.py (P.*).
- New part `cable_clip` (PETG, printed top face down, no supports, 43.6 x 11.6 x 4.5, countersunk holes). Print ~8 + spares.
  Screws for BOM: 14 x 3.5 x 12 mm (7 clips after the 11 Dec route fix) countersunk wood screws (2 per clip), tip 9.5 deep of 12, never through.
- `cad.py review base_clips`: 3 sharp inside edges (foot-to-bridge junction rings and one more, deliberate: tiny, no
  overhang), 0 flat-topped holes, 0 overhang faces. Small orange on the 45 deg countersink cone only.
- **Resolved (11 Dec):** the drive route had no clip for ~137 mm in the gap between its foot pocket and the ebox
  pocket. ebox_tray moved -150 -> -164 (rig.py), and gen_base now runs that channel hugging the foot (pocket +
  4 mm web + 1) instead of mid-gap, so past the foot's end the clips only clear the box. Now 7 clips, worst point
  47 mm from a clip, all checks pass, board 674 x 502. Screws: 14 x 3.5x12.
- `jigs.py` deleted (flip_dowel obsolete); base-board.md, assembly.md, bom.md updated.
