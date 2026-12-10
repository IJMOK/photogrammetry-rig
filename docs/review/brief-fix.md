# Part review wave 3: the fixes (10 Dec 2026)

Rob approved the plan in `docs/review/summary.md` (read it first, including **Decisions**).
Your group's findings are in `docs/review/<group>.md` (wave 1 printability + wave 2 function).
Now **fix them in the CAD scripts** of your module(s), and only those files.

## The rig in one paragraph

A motorised 2-axis phone photogrammetry rig to scan a ~76 x 31 mm toucan-clock wing.
The object sits on a holder on a 140 mm (or 250 mm) platter. The platter turns (yaw,
printed herringbone 4:1, NEMA17 in `yaw_housing`), and the turntable tilts on two cradle
arms about a horizontal pitch axis (printed 5:1 planetary on a NEMA17 on `upright_drive`;
608s on M8 axles). The camera (Pixel 8a, or any phone in the universal jaws) is on a post
on +Y. Two LED panels with polariser film stand either side. An ESP32 + 2x TMC2209 box
drives it. Everything stands on a 12 mm ply base routed on a CNC.
Frame: yaw axis = Z, camera on +Y, pitch axis along X; pitch +90 = platter faces the camera.
Parts are modelled in the assembly pose; the 4th PARTS entry is the print rotation.

## Rules

- Edit only your own files (listed in your task). **Never** edit `cad/scripts/lib/*`, `cad/build.py`,
  `tools/*`, other modules, or docs other than appending a "## Wave 3 (fixes)" section to your group's
  review file. You may change rows of `cad/params.csv` that belong to your module (Edit tool, one row
  at a time, never rewrite the file); say which in your report.
- Don't commit, don't push, don't open the FreeCAD GUI. Headless only (commands below).
- Keep mating interfaces with other modules where they are, unless the fix needs to move them; if it
  does, say so loudly in your report (exact numbers) so I can move the other side.
- The print rotations in PARTS were just corrected by me (uprights, cradle_spine, yaw_switch_mount,
  polariser_bezel, pol_arm_bar_uni, pol_ring, pol_retainer). Build on them. If a part still stands
  badly, change its rotation and say why.

## Helpers you must use (cad/scripts/lib/body.py, `from lib import body as B`)

- `B.up_for(rot)`: print +Z in the part's modelling frame (pass the part's PARTS rotation).
- `B.teardrop(d, h, p, axis, up)`: a hole with a 45 deg roof toward `up`. Use it for **every hole whose axis
  is horizontal in print** (d >= 2.5): M3/M4/M8 clearances, insert holes, bores. Vertical holes: plain.
- `B.hex_pocket(af, depth, p, axis, up=None, lead=0.6)`: nut pocket from the mouth `p` going `axis` into the
  part, with a 45 deg lead-in on all six mouth edges. Give `up` when the pocket lies flat in print (vertex up).
  Use the params' fit values (hex clearances), not new numbers.
- `B.cut_checked(shape, tool, label)`: a cut that warns when the tool mostly misses the part (that's how two
  nut pockets ended up in thin air). Use it for every pocket, insert and nut cut.
- Inside-corner chamfers (Rob's "rife" issue, the main ask): either model them explicitly (a 45 deg wedge fused
  in, sized as the review says: e.g. arm leg/beam 15 mm) where the size matters, or opt the part in to
  `SOFTEN["part"] = {"c_in": <mm>, "protect": lambda P: [solids...], "in_zone": ...}` (lib/soften.py:
  chamfers concave flat/boss edges, never holes; protect anything that must stay sharp: nut seats,
  dovetails, mating faces, bearing shoulders, bayonet lugs). Rob wants **good-sized** chamfers: as big as
  the space allows (check the sweep and neighbours), not 0.5 mm token ones.

## What "done" means

For your module(s), all of:
1. `python tools/cad.py <module>`: every part valid, fits, **no cut warnings**.
2. `python tools/cad.py clash <module>`: zero clashes (inside chamfers add material: watch it).
3. `python tools/cad.py review <module>`: no part LOW/FLOATING on the bed (or justified: tiny parts),
   no flat-topped horizontal holes left, and the remaining sharp inside edges are only ones that must
   stay sharp (list them with the reason).
4. `python tools/render_part.py <part>` for each changed part, look at the PNG (cad/out/review/<part>.png)
   and check the red (> 45 deg overhang) areas are gone or justified.
5. Every [high] and [med] finding in your group file is fixed, or explained (why not / needs Rob / needs
   another module). Lows: fix the cheap ones.

Builds take a few minutes per module (`--` long ones: run them in the background and wait). If a fillet or
chamfer makes OpenCASCADE fail, try a smaller size or model the wedge explicitly.

## Report (your final message, also appended to your group file as "## Wave 3 (fixes)")

Per part: what changed (numbers), what's left and why. Then: params.csv rows changed; anything another
module must change (exact); doc changes needed (assembly.md steps, bom.md screw lengths/washers,
parts.csv); the final output lines of build / clash / review for your module(s).
