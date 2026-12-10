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
