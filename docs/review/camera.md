# Review: camera group (camera.py), 10 Dec 2026

Reviewed from the renders, the print-review scan, the module source and (read-only) the STLs.
Coordinates are print-frame mm unless stated. "Model frame" means the frame in camera.py.

Two things about the scan itself:
- `arca_plate_test` and `knob_m4` STLs are not dropped to z = 0 (plate bottom at z 1.44, knob bottom at z 0.31).
  The scan's "roof 1341 mm2 at z 1.4" (plate) and "375 mm2 at z 0.3" (knob) are just their bed faces. Not real overhangs.
  Check the slicer drops them to the bed (it normally will).
- The red on the carriage/column/clamp renders is mostly real (listed below); the red "skins" on the plate bevel
  corners are triangulation, ignore.

### camera_rail (camera.py: camera_rail, printed flat, slot up, turned 45 deg on the bed)
Verdict: minor
Printability:
- [low] Fits the bed diagonal (237.9 mm of 256) and leaves the front-left cutter corner clear. Fine.
- [low] The T-channel (7.6 wide x 3.6 high, 310 long, under a 3 mm skin) is a flat-roof tunnel, 7.6 mm span.
  Inside the 10 mm bridge limit, so OK as is. No change. The channel and slot must stay sharp (nut slides in them).
- [low] Screw counterbores are 8.0 mm for 4x20 wood screws; many pan/csk heads are 7.5-8.2 mm, so it may be
  a tight or no fit. Walls are 1.5 mm outer, 1.7 mm to the channel. Proposed: 8.4 mm pocket (walls 1.3 / 1.5),
  or check the actual screw head first. Pocket floor is flat (z 6): a countersunk head will sit on the edge of the 4.5 hole,
  fine for a few screws.
- No overhangs besides the channel roof. Debossed scale is deliberate; judged by eye, looks clean.
Strength:
- The only real load is the nut pulling up on the 3 mm skin beside the 4.6 slot (about 1.2 mm bearing strip each side).
  That skin is bridged between the side walls, so bending is in the layer plane, which is the good direction. OK.
- No inside corner worth chamfering: channel, slot and counterbore floors all mate with something. Must stay sharp.

### camera_carriage (camera.py: camera_carriage, printed skirts down as modelled)
Verdict: needs fix
Printability:
- [med] The underside between the two skirts is a flat ceiling 30.3 mm wide and 70 long at z 7 (scan: span 37.8
  incl. edge rounds). Over the 20 mm bridge limit, so it will sag or print stringy, and it is the face that sits on the rail top.
  Flipping is no good (the 34 x 34 x 20 boss would then carry a 46 x 70 plate). Proposed: corbel the ceiling
  centre: raise the middle 22 mm of the ceiling 4 mm with 45 deg sides (bridge span becomes 22 at the top, flat
  contact strips of about 4 mm stay on the rail top at each edge). Leaves 4 mm plate above. If not changed, print with
  slow bridging and expect to sand the ceiling.
- [low] The two M3 side holes through the boss wall (d3.4, horizontal, z 25) have flat round tops. 3.4 mm bridges fine. Teardrop
  them (point up) if you are touching the file anyway.
- [low] Column pocket (24.2 square, vertical) is fine. Pocket walls must stay sharp (column mates).
- Red slivers on the iso views at z 7 are the same ceiling.
Strength:
- [med] The camera moment goes column -> boss -> plate. The boss walls are vertical, so the bending tension at the boss
  root runs up the z axis, across the layer lines, and the root is a sharp inside corner around all four sides
  (4 x 34 mm). Proposed: 45 deg chamfer around the boss base, 5 mm on the two x sides and the +Y (back) side (plate margin
  is only 6 mm), 3 mm on the -Y side (the knob sits 4 mm in front of the boss). Outside of the column pocket, so nothing mates.
- [low] Skirt-to-ceiling inside corner mates the rail (rail top edge is rounded r2). Keep it essentially sharp; a 1 mm chamfer
  is the most that clears the rail round. Optional.
- Skirts are 7.85 wide x 7 tall: strong enough for a locked carriage.

### camera_column (camera.py: camera_column, printed on its side, scale face up)
Verdict: needs fix
Printability:
- [med] The hollow interior (19.2 mm square, from the foot up) has a flat ceiling 19.2 wide and about 100 long (scan: span 19.2
  at z 21.6). That is at the bridge limit, and the scale ticks and numbers are cut into the 2.4 mm skin directly above it, so
  any sag shows in the scale. Proposed: put a 5 mm 45 deg chamfer in all four inner corners of the cavity (the top two give
  the 45 deg roof, bridge span drops to 9.2 mm; the bottom two keep it symmetric). Corner wall then becomes about 7 mm of solid.
  Cavity is sealed, nothing mates inside.
- [low] The M3 insert holes become vertical when printed on its side (one opens on the bed face, one on the scale face). Good for
  printing. The bed-side one will squish a little in the first layer: coupon-test the 4.0 insert hole at the bed.
- Scale face up is the right choice. Ticks are in a 2.4 mm wall, 1.9 mm left under the deepest cut: OK.
Strength:
- [med] Above the 30 mm foot the wall is 2.4 mm and the head block's height-lock bolt presses straight onto it with a flat M4 end
  (the lens usually sits above the foot). A 2.4 mm wall over a 19.2 mm span will dent. The same 5 mm corner chamfers fix this
  (they halve the unsupported wall span to 9.2 mm). Or raise the foot to the whole lens range.
- [low] The two M3 inserts clamp across layers (their axis is print z), so a hard pull peels layers around the insert. Light load; OK.
- Bending along the column axis is in the layer plane (good, printed on its side).
- Outer corners are sharp (no r_v in SOFTEN) but they mate the sleeve and the carriage pocket: leave alone.

### head_block (camera.py: head_block, printed sleeve upright as modelled)
Verdict: needs fix
Printability:
- [high] The tilt ear (32 mm disc, x -8..-0.5) and its 28 mm web are cantilevered off the sleeve front face with nothing
  under them: web underside is a flat face at z 6 and the disc's lowest point is z 4, hanging 25 mm out from the sleeve
  (STL: the whole front part is at z >= 4). It cannot print without supports. Proposed (no mating faces touched, keeps x < -0.5
  clear of the clamp ear): add a solid keel under the web and ear, x -8..-0.5, z 0 up into the web/disc, from y = sleeve front
  to the ear centre, and a 45 deg chamfered nose below the disc's front quadrant. Fallback: supports of about 30 x 8 x 6 mm
  under the web, plus the round-bottomed disc arc. The head block sits on the carriage boss at its lowest
  height, ear is well forward of the boss, so there is no clash.
- [med] Height-lock boss on the sleeve back (14 x 7 x 14) has a flat underside at z 13, a 7 mm cantilever (scan: span 7.0).
  Marginal. It is also an inside corner. Proposed: 45 deg gusset 7 mm under the boss, the full 14 mm width.
- [med] Tilt-nut pocket (x axis, horizontal when printed) has its flats up (hex built with rot 30 then turned onto -x): flat ceiling
  7.3 mm. Spec wants a vertex up. Proposed: rotate that hex 30 deg so a vertex points up (+z as printed), and add a 0.6 mm
  lead-in chamfer on all six edges at the mouth. The back height-lock pocket (Y axis) already has a vertex up, it just needs the 0.6 mm chamfer.
- [low] Tilt pivot hole d4.5 (horizontal, round top at (-4,-24,20)) and the height-lock bolt hole d4.5 at (0,33,20): both sag a
  little. 4.5 mm bridges are OK, so leave or teardrop. Neither is a close fit (bolt clearance only).
- Serrations (15 deg steps, 1 mm deep) and the sleeve bore (24.3, vertical, free slide): must stay sharp.
Strength:
- [high, function] The height-lock nut pocket opens on the outer face of the boss (pocket y by+3.6 .. by+7, bolt from outside).
  A lock bolt pushes the column, so the reaction pushes the nut out through the open mouth: the thread has nothing to hold the nut
  against once you tighten. Needs the nut retained on the outside, not the inside. Proposed: make the nut a slot dropped
  from the top of the boss (like the clamp's) with a 2.5 mm wall outside it (boss 7 -> 9 mm thick), or fit a printed cover plate.
  See unsure list: I have not tested it, this is from the geometry.
- [med] Boss/sleeve root and web/sleeve root are sharp inside corners. Proposed: 4 mm 45 deg chamfer along the web-to-sleeve
  corners on the x = -8 side and top/bottom, and the 7 mm gusset above on the boss. Do not chamfer the x = -0.5 side of the web, the
  clamp ear sweeps there.
- Ear load is in the ear plane, root peeling across layers is small at phone loads (about 0.2 MPa estimate). Fine.

### arca_clamp (camera.py: arca_clamp, printed upside down: jaw on the bed, ear up)
Verdict: needs fix
Printability:
- [high] The Arca seat face is the underside here: the whole body bottom from x -19 to +32 (about 47 x 50 mm, scan: span 50,
  2261 mm2) is a flat roof at z 6.5, held by the fixed jaw on one side only. It needs supports (about 47 x 50 x 6.5 mm,
  ~15 cm3 envelope), and that face is where the plate seats, so it comes out rough. The reverse orientation fails worse (ear
  and web would need to stand on a round fin). Proposed: either (a) accept supports with a tight interface
  and sand the seat, or (b) redesign: print the body as modelled, seat face up, flat on the bed with no supports, and make the
  serrated ear a separate flat part (printed serrations up) fixed with 2 x M3 + inserts into the body underside. (b) is the
  clean fix. The M4 pivot already passes through both.
- [med] Jaw lip and fixed-jaw undercut is exactly 45 deg (orange): OK, but it is the dovetail, must stay sharp, and
  the first 2 mm are vertical. OK.
- [low] Pivot hole d4.5 (4,0,38) and the jaw bolt bore pieces (6,0,10), (-2,0,10) are horizontal. 4.5 mm round tops, small sag.
  Leave or teardrop. The groove roof at z 14.5 (10.3 wide) and the nut slot roof (3.6) are fine bridges.
- Teeth on the ear face: tooth flanks near the 3 and 9 o'clock positions overhang about 65 deg, but they are 1 mm
  high. Cosmetic. Must stay sharp.
Strength:
- [high] The nut pocket is x 2.0..5.6 and the moving-jaw groove starts at x 6.0, leaving a 0.4 mm wall between them (one
  extrusion line). The clamp bolt pulls the nut toward +x onto that wall, so the whole clamping force goes through 0.4 mm
  of PETG. It will crush or shear. Proposed: move the groove start from 6.0 to 7.6 (2.0 mm wall; the jaw tongue end sits at 9 when
  clamped, so about 1.4 mm of inward travel is left), or move the nut pocket to x 0.4..4.0 (check it still clears the ear web, which starts
  at x 0.5 but lies below the pocket, z < zc-14).
- [med] Web root (x 0.5..8, 28 wide) onto the body underside is a sharp inside corner and is a fin printed standing on the body
  (load across layers). Loads are small (0.2 MPa est.), but chamfer: 5 mm 45 deg on the x = 8 side and the two +-y ends of the web.
  Do NOT chamfer the x = 0.5 side (serrated face, mating head-block ear sweeps there).
- Groove floor is 6 mm thick, bolt bore wall to the seat is 1.75 mm, OK.

### arca_jaw (camera.py: arca_jaw, printed upside down: tongue up)
Verdict: minor
Printability:
- [med] The tongue (9.9 wide) overhangs the jaw block by about 10 mm (x 9 .. 19.15) as a flat-bottomed cantilever at z 6.5 (scan:
  span 9.9, 100 mm2; red on the render). Proposed: 3 mm 45 deg chamfer on the tongue's free-end underside. That leaves a
  7 mm flat. (The bore is 1.75 mm above the underside, so the chamfer breaks into the bore for the last 1.2 mm of the end only.)
- [low] Bolt bore d4.5 (horizontal, in the tongue, z 10.5) has a round top, 3.6 mm of material above it. Teardrop would leave 0.4 mm,
  so leave it round (4.5 mm span prints fine). Do not teardrop.
- Dovetail face is exactly 45 deg (orange at the bed edge) and is the clamping face: must stay sharp.
Strength:
- [low] Tongue-to-jaw junction: bolt pull acts at z 10.5 but the plate pushes at the lip (z 0..6.5), a couple of about 2 N.m x 1000 across
  the tongue/block interface (estimated 9 MPa across layers at 300 N, which is within PETG with a safety margin of about 2). It is
  mostly shear along the layers, fine. The inside corners (tongue sides to block top, 11 mm each side) are the 4 scan items.
  They sit in the clamp's 10.3 groove mouth, so chamfer only with a matching 1 mm chamfer on the groove mouth. Optional.

### arca_plate_test (camera.py: arca_plate_test, printed wide face down)
Verdict: OK
Printability:
- Wide face down, 45 deg bevel rising inward (no overhang), 6.6 hole vertical. No printability issue. The scan's roof is the
  un-dropped STL (see top). 0.4 bed chamfer from soften: fine.
Strength:
- Plain plate. Dovetail bevel faces must stay sharp (the clamp grips them). Check the 38.0 width on the print with calipers,
  elephant foot can add 0.1-0.2.

### knob_m4 (camera.py: knob_m4, printed upside down: pocket up)
Verdict: minor
Printability:
- Pocket (7.4 round, 4.2 deep) is up, scallops are vertical, no overhang. Bed face is flat (the scan roof at z 0.3 is the
  un-dropped bed face). OK.
- [low] 3 mm hex socket pin is drawn at 2.9 af: may be tight in the printed state. Check on the first knob.
Strength:
- [med] The only drive is a 2.9 af x 2.2 mm tall hex pin (about 7 mm2). Rough in-layer torsion estimate: about 0.15 N.m before
  it twists off. A 26 mm knob can easily exceed that if the user tightens hard (the pin is also the only thing that hurts: the head is
  just in a round pocket). Proposed: switch to hex-head M4 bolts with a 7.1 af hex pocket (same 7 mm size), which gives a full-width
  drive, or glue/insert a short 3 mm hex key piece. Minimum change: leave and don't over-tighten.
- Pin base inside corner stays sharp so the socket is a snug fit.

## Top fixes for this group
1. arca_clamp: groove/nut-pocket wall is 0.4 mm and carries the full jaw clamp force. Move the groove start to x 7.6 (2 mm wall).
2. head_block: ear + web hang in the air from z 4 (about 25 mm cantilever, needs supports). Add a solid 45 deg keel under them (x -8..-0.5).
3. head_block: height-lock nut pocket opens outward, and the lock load pushes the nut out. Make it a top-drop slot with an outer wall.
4. arca_clamp: 47 x 50 flat roof at z 6.5 is also the Arca seat face. Print body seat-up and make the ear a separate plate (or accept supports and sand).
5. camera_column: 5 mm 45 deg chamfers in the four inner corners (bridge 19.2 -> 9.2 mm, stiffens the wall under the height-lock bolt).
6. camera_carriage: 30 mm flat ceiling over the rail. Corbel the centre 4 mm at 45 deg (or slow-bridge and sand).
7. camera_carriage: 5 mm 45 deg chamfer around the boss base (3 mm on the front), loaded across layers.
8. arca_jaw: 3 mm 45 deg chamfer under the tongue's free end (10 mm flat cantilever).
9. head_block: vertex-up tilt-nut hex + 0.6 mm lead-in chamfers on both hexes; 7 mm 45 deg gusset under the height-lock boss.
10. knob_m4: hex pin is the only drive (about 0.15 N.m); consider hex-head bolts with a hex pocket.

## Unsure
- head_block height-lock nut: concluded from the code that the pocket opens on the outer boss face (nut2 translated to
  by+7.01, extruded toward -y). If the bolt head actually seats against something that stops the nut, my "high" is too strong;
  worth confirming on the built part.
- arca_clamp 0.4 mm wall: taken from code (nut pocket x 2.0..5.6 vs groove from x 6.0). I did not slice the STL for that wall. Whether the
  jaw travel allows moving the groove start to 7.6 depends on the narrowest plate you want to hold.
- Carriage ceiling corbel: needs checking against how hard the carriage relies on the rail top for location (it also bears on the 4 mm edge strips).
- Whether supports on the clamp seat are acceptable (option a) is Rob's call; option b changes the design.
- Torque and stress numbers are hand estimates (about 300 N clamp, about 0.2 N.m finger torque), not tested.
- camera_rail: not scanned, judged by eye. I could not see the channel ends in the renders.


## Wave 2: form, function, collisions

Reviewed 10 Dec 2026 from camera.py, cradle.py, lights.py, rig.py, check_sweep.py, params.csv, docs and clash.txt. No FreeCAD run: all numbers
below are hand geometry from the source (camera-module frame: table z -50, rail top -32, boss top -4, sleeve centre = tilt axis `zt`
= 16 at the lowest stop, pitch axis z 129.3, tilt axis y = cam_dist - 30.15, lens y = cam_dist - 36.2 for the bare 8a). Things I could not
check without the CAD are listed under "Unsure".

What the checks cover: clash.txt is static, per module, with the camera post at cam_dist 250 and the knob only at the carriage lock.
`check_sweep.py` sweeps the cradle/platter/disc_250 against the fixed parts at **cam_dist 250 only** (and only looks for a larger cam_dist
if that one hits), the rail's two ends are never tested, nor the arca jaw knob, nor the phone's -X end (to x -142 bare, -146 cased,
anchor block to about -190) against the light stands, nor the tilt joint at any angle other than 0.

### Lens reach (the main function question)
Lens z = tilt axis + 117.2 (bare 8a, buttons up: 32 clamp + 25.5 plate/spine/ledge + 59.7 lens from the lower edge). Sleeve travel is
zt 16..91 (column top 111 minus 20), so the lens covers 133..208 against the axis at 129.3.
- Bare 8a (default, buttons up): **3.9 mm ABOVE the crossing at the bottom stop, cannot go lower** (matches open-questions). Reach fails by 3.9 mm.
- Cased 8a, lens edge down (lens 18 from the lower edge): lens at zt + 75.5, needs zt = 53.8, i.e. raise 37.8 of 75 available. OK.
- Universal jaws, edge down: lens up to 75 mm above the lower edge: needs zt = 71.8 - h for h = lens height above the lower edge, so
  any phone with h <= 55.8 mm reaches (raise up to 47.8 for h = 8, inside the 75 mm). h 56..75 (lens near the top edge) is out of reach by up to 19 mm.
  The rule in open-questions ("mount lens edge down") covers it, but the bare 8a profile itself is the edge-up case.
- Cheapest way to make the bare 8a reach: cut 6 mm off the stack. BOSS_H 20 -> 14 (insert height 10 -> 7, M3 stays inside 14) and the lens lands 2.1 below
  the axis, with the column scale then reading from -2. Another 5 mm is available from rail_h 18 -> 13 (T-channel needs only 6.6; keep
  the screw counterbore floor 6 above the rail bottom, so make that floor 5 mm). Both are cheap; the sleeve still sits on the boss as the lower stop.
  Or just document that 3.9 mm (0.9 deg at 250 mm, below the 3 % camera-distance prior) is accepted.

### Cantilever stiffness / wobble at the shutter
Phone + cradle about 0.35-0.45 kg, centre of mass 42 mm in front of the column axis, about 95 mm above the tilt axis, and (bare 8a, lens over the dovetail)
**60-65 mm to the -X side of the clamp** (the phone body runs from x +10 to -142 and the spring jaw/anchor to about -190). Hand estimates:
- Static: nod moment about the column about 0.19 N.m, column bending 0.03 deg (EI about 2.4e7 N.mm2): negligible. Roll moment about the line of
  sight about 0.29 N.m goes through the head-block web as TORSION (7.5 x 28, J about 3300 mm4): 0.66 MPa, 0.23 deg twist, lens moves about 0.5 mm sideways
  because the lens is 117 mm above the web. Constant, so it does not matter, and the serrated joint needs only about 7 N of preload for it.
- Dynamic: the weak link is that torsion path plus the single M4 pivot and the 0.3 mm sleeve slide fit. Roll mode about 20-30 Hz, nod mode about 35-45 Hz
  (column cantilever). PETG damping makes that about 0.5 s to settle after a kick. **`scan.py` default settle_ms is 500: raise it to 1000-1500 ms
  for the first scans and judge from sharpness at the tail of a ring.** Wave 1's keel under the web (about 46 mm tall instead of 28) raises the roll
  stiffness about 1.5x, so that fix helps wobble too, not just printing.
- Play, not elasticity, is what could show: the column sits in the boss with 0.1 mm each side over 20 mm (0.3 deg nod) and the two M3 side screws only pull in X,
  so nothing locks the Y rock; the sleeve has 0.15 each side over 40 mm. Gravity holds both on their forward faces (the load is always forward), so it is
  repeatable, not a wobble. Cheap improvement: 2 mm-wide crush ribs (0.15 high) on the sleeve's back inner wall opposite the lock bolt, or a rubber/PTFE tape
  strip, if you see drift between shots.
- The carriage locks with ONE bolt 22 mm in front of centre onto a 3 mm skin; friction-only lateral hold is ample (about 30 N vs 2 N of motor shake).

### camera_rail
Verdict: minor
- [med] Rail scale covers lens distance **125..349 mm**, not 150..400 as params (rail_min/max) say: the carriage front face stops at y 350 (rail 110..420 minus the
  70 mm carriage), lens y = cam_dist - 36.2. If 400 is wanted the rail must be 360 mm (does not fit the 256 bed diagonal: print two 190 pieces) or accept 350.
  The low end is not usable either (see Collisions: real minimum about 195 mm with the bare/cased phone, about 165 with the 250 disc).
- [med] Wood screws: 4x20 csk into the 12 mm ply, with the rail sitting 2 mm into its locating pocket and the counterbore floor 6 above the rail bottom, puts the screw
  tip about 16 mm below the floor-to-ply-underside: a 20 mm screw leaves the underside of the ply by about 2 mm (and the underside carries 6 mm cable channels). Use 4x16
  (docs/base-board.md and bom say 4x20 for every foot; the rail is the one with the 6 mm floor: uprights should be checked by their reviewer).
- [low] Scale readable only from the side or front at a low angle: the clamp body overhangs the carriage's front face by 20 mm and is 66 mm above it, so from above
  the ticks at the front face are hidden. Reading from +X works (band is 2-5 mm in from the +X edge).
- Nut path: M4 nut 3.2 thick in a 3.6 high, 7.6 wide channel under a 3 mm skin; nut slides in from an end. **Bolt length: M4x16 (assembly.md, bom) is too long.**
  Head bears on the carriage plate; under-head to nut top = 8 (plate) + 3 (skin) = 11, nut 3.2, so the tip is at 16 - 11 = 5 below the skin underside, but the channel floor is
  3.6 below it. The tip bottoms on the channel floor 1.4 mm before the head seats, so the carriage is never clamped (the nut just jacks the skin). **Use M4x14** (tip 0.2 below nut,
  needs 3 full threads: acceptable) or deepen the channel to 5 mm and keep M4x16.

### camera_carriage
Verdict: minor
- Index: front face at cam_dist - 35 against the scale (offset +1.2 mm for the bare 8a, 'cased: subtract 3.7' in workflow-plan.md is right: case adds 3.7 mm of phone depth).
  The front-face groove and the rail ticks are in the same plane: no parallax; resolution about +-1 mm. OK.
- Knob fit: knob at y cd-22 r 13, boss front at cd-5: 4 mm finger gap; knob top at z -13.5, ear web bottom at +2 at the lowest head (15 mm gap, 9.5 even with wave 1's keel). Reachable
  with the cradle and phone fitted. OK.
- Column joint: two M3 (X direction) only. See stiffness. [low] add two more M3 from the front/back at the same height if drift shows (the front side is 5 mm of boss wall).
- Wave 1's corbel and boss chamfers do not touch anything that mates: fine.

### camera_column
Verdict: minor
- Travel: sleeve top can reach the column top (zt max 91) and nothing stops it sliding off the top if the lock is loose with a phone on it. [low] Not needed with a
  tight bolt; if wanted, a printed M3 stop pin through the column's top 10 mm.
- Wave 1's 5 mm cavity chamfers are right for the lock bolt (see head_block). The scale offset is for the bare 8a at tilt 0 only (cased = minus 41.7, documented).
- Column scale and rail scale are only valid at tilt 0; see head_block (tilt).

### head_block
Verdict: needs fix
- [high, agrees with wave 1] Height lock: the nut sits in a pocket open to the OUTER face of the boss and the bolt goes in from outside to push the column. Confirmed by tracing the
  force: the column blocks the tip, further turning drives the NUT outwards along the shank (head is the only stop), the nut leaves its pocket and the lock never bites. Fix as wave 1:
  top-drop slot with a 2.5 mm outer wall (boss 7 -> 9.5 mm), M4x20 then has tip 4.6 into the bore, fine (M4x16 also works).
- [med] Tilt joint geometry: the lens is 117 mm above the pivot, so each 15 deg step moves the lens about **30 mm toward the object (dy = -117 sin t) and 4-6 mm down** (15 deg: -30 mm / -5.6 mm,
  30 deg: -58 mm / -22 mm). Neither scale (rail, column) knows about this, and the rail reading is then wrong by up to 12 % at 250 mm. Tilt is not needed for elevation (pitch -45..+90 gives it),
  so either state in docs "scales read at tilt 0 only; after tilting move the carriage back 117 sin t" or drop the tilt joint (saves head_block ear, arca ear, 2 knobs, serrations, the 5 mm gap
  and the wobble path) and fix the clamp to the sleeve. I suggest asking Rob whether he ever uses tilt for the wing.
- Tilt joint hardware checks out: M4x25 from the clamp side, nut pocket outward on the head ear (nut pulled INTO the pocket: correct), tip 9 mm proud outside the head ear (nothing there). Knob (r 13) is 5 mm under the clamp body bottom at every angle
  (body bottom is 18 from the axis). Tilts down only: the clamp body back edge is 2 mm from the sleeve top-front, and rises/moves forward as it tilts down. OK.
- Tilt knob reach: front/back finger grip only; side access blocked by the phone's 60 mm lever arm at high raise. OK.

### arca_clamp
Verdict: needs fix
- [high, agrees with wave 1] 0.4 mm wall carries the nut's pull. Wave 1's fix (groove start 6.0 -> 7.6) cuts the jaw's closing travel from 3 mm to 1.4 mm. **Better: move the nut pocket 2 mm toward -X
  (x 0.0..3.6, wall 3.6..6.0 = 2.4 mm)** and keep the groove at 6.0. Nothing is at x 0..3.6, z zc-8.3 .. zc (ear web is below z zc-14, pivot bolt far below). Needs the bolt hole to start further: -10 (now -6).
- [high, NEW] **M4x40 cannot reach the clamped position of a 38 mm plate.** The blind bolt bore ends at x -6. The head bears on the tongue end face at x 31 (the bolt axis is at zc-4, BELOW the jaw
  block that sits at z >= zc, so the 32 mm block face is not what the head touches), so the tip is at 31 - 40 = -9, 3 mm past the end of the hole. The bolt stops with the head 3 mm out, the jaw
  stays 3 mm open and the 38 mm plate is not gripped. Fix with the nut move above and start the bolt bore at x -10 (tip then -9 fits). Alternatively M4x35.
- [med, NEW] Knob vs body end: knob_m4 (26 x 10, pocket on the head) seats against whatever is at x 31; the clamp body ends at x 32 and spans z zc-14..zc, so the knob's rim (r 13 about the bolt at zc-4) overlaps the body end by 1 mm
  in the nominal position and the head can't bear on the tongue. Extend the tongue end from x 31 to 36 (arca_jaw: `CLAMP_W/2 - 1 - 9` -> `+4 - 9`), then the knob clears the body by 4 mm.
  It is a free-cantilever: see arca_jaw and the print note. Opening travel is then about 6 mm which is plenty (only about 1 mm is needed to slide a 38.0 plate in along Y: the lip rides the bevel with 0.15 mm each side).
- Plate insertion: the dovetail is 40 long in Y, the clamp 50: slide the cradle in from the front (-Y) or back, not from above (the jaw lips are over the bevels). Clear above: jaw top zc+6.5, spine bottom zc+10.
- Knob reach with phone fitted: jaw knob is at x 36..46, under the cradle's +X jaw base (spine bottom at zc+10, knob top zc+9): 1 mm clearance, so the TOP is blocked, but the lower half and the ends (|y| 11..13) are free: grip from below/sides. OK.
- Wave 1's printed-separate ear: M3 inserts would be best at y +-10, x 2..6 (clear of nut pocket y +-3.8, groove +-5.15, bolt bore); that doesn't conflict.
- Dovetail vs cradle plate: both 38.0 / 4.5 deg 45; clamp slot 38.3 at the base, 29.3 lip gap: fits. Jaw closing range after the nut move: lip 19.15 -> 16.15 (plates >= 32.3 wide).

### arca_jaw
Verdict: needs fix
- [med] Tongue must end at x 36 (see above) so the head and knob clear the body; moving the head bearing face with it.
- Conflict with wave 1: its "3 mm 45 deg chamfer under the tongue's free end" removes the head's bearing face: tongue is 7.6 tall, head 7 dia; after the chamfer only about 4.6 mm of the end face is flat
  and the chamfer breaks into the 4.5 bore. Do not chamfer the end. Alternatives: print with ironing/slow bridging on that 15 mm unsupported underside (the groove clearance is only 0.4 mm, so smooth the face),
  or a single thin sacrificial support under the tongue.

### arca_plate_test
Verdict: OK. 38.0 / 4.5 / 10 thick matches the cradle's dovetail and the clamp. (Floating STL is the export bug.)

### knob_m4
Verdict: minor
- [low] Count: print note says 4 (+2 for the lights) but the camera post needs 4 (carriage, height, tilt, arca) plus 2 on the cradle (fixed jaw + spring anchor) plus 2 on the light tilts = **8** (bom says 8 M4).
- Knob bearing: the head must sit on a surface at the knob's own plane: pocket is 4.2 for a 4.0 head, so the knob rim lands on the same surface as the head (the 0.5 mm offset in the drawing is only the display). Works on the carriage (flat plate),
  needs a flat 26 mm area around each bolt: height lock (boss face 14 x 14 only, knob overhangs the sides: fine), tilt (ear, round: fine).
- Wave 1's hex-head suggestion works (M4 hex head 7 AF x 2.8, 7.2 AF pocket, 4.2 deep leaves 1.4 slack): no conflict.

### Collisions with the lights, 250 disc and lens-to-axis range (all hand geometry, confirm with sweep)
- **Left (-X) light stand vs the phone**: lights stand 220 mm out at 45 deg (stand centre (-155.6, +155.6), 80 x 30 panel centred at the pitch-axis height). The bare 8a occupies x -142..+10 and the spring-jaw/anchor to about -190, the cased 8a to -146,
  and all of it at the panel's height. The panel's front face runs from (-173, 117) to (-117, 173), its back from about (-184, 127) to (-127, 184): **the phone's -X end hits the panel unless the phone back face is behind y about 192 at x -142, i.e. lens-to-axis distance >= about 195 mm (bare) / 200 (cased)**.
  Shorter distances (rail scale 125..195, and rail_min 150) collide with the left stand (not the right one, the phone is only 10 mm to +X). Sweep is at cam_dist 250, so clash.txt shows nothing.
  Fix: state the minimum, or print "keep out below 195" on the rail, or let the stand be moved (the board has fixed pockets) when working close.
- **250 disc**: the disc edge reaches y = 125 cos t - 70 sin t at z = -70 cos t - 125 sin t from the axis, max y 143 at pitch -29 deg (z about the axis height, x 0). Lens, clip and film (about 10-12 mm in front of the lens) sit there:
  lens distance must be >= about 165 mm. Also at the lowest head the clamp body (y cam_dist-55..-5, z 81-95 below the axis) meets the disc rim at pitch +5..+15 deg for lens distance < about 140 mm. 140 mm platter: no issue from 115 mm.
  `check_sweep.py` finds none because it only sweeps cam_dist 250. Please add a sweep of cam_dist at the rail's near end (145) and at 190-200, with `rig.placements` as is, and report the minimum clear distance.
- Rail near end (y 110) and carriage: swing only reaches y 143 at axis height and about y 124 at -45 pitch below; the column (y >= cam_dist) and carriage clear. OK.
- Right stand: clear at all distances. The camera's view of the object is not blocked by either stand (half FOV 40 deg at 95 mm gives +-80 mm at the stands' y; the panels begin at |x| 117).
- Yaw x pitch combined: nothing on the camera side moves, so only the platter/disc/holder matter, and a 76 mm wing on a hex key stays within y 108 at pitch +90: the closest lens at D=125 would have the film about 5 mm from the wing tip, out of focus anyway.

### Stale docs
- workflow-plan.md says the lens sits 65.7 mm to the side of the object and the distance is sqrt(reading^2 + 65.7^2). In the rig the cradle is shifted by -mount_x so the lens is ON the yaw axis (rig.py, `lens_point` returns x = 0),
  so the reading is already the distance. Delete that sentence (it is the cradle-frame number).

## Top fixes (wave 2)
1. arca_clamp/arca_jaw: M4x40 cannot close the jaw onto a 38 mm plate (bore ends at x -6, tip needs -9; the knob also hits the body end 1 mm). Move the nut pocket to x 0..3.6 (fixes the 0.4 mm wall too), start the bore at x -10, tongue end from x 31 to 36.
2. Carriage lock: M4x16 bottoms on the T-channel floor before the head seats (needs 14, not 16) so the carriage is never clamped. Change assembly.md/bom to M4x14.
3. head_block height-lock nut falls out on tightening (wave 1 agrees): top-drop slot with a 2.5 mm outer wall.
4. Collisions at short range: left light panel hits the phone for lens distance < about 195 mm, the 250 disc and clamp for < about 165/140 mm, but check_sweep only runs at 250. Sweep at 145-200, and either print a minimum on the rail or relax rail_min/scale start (125).
5. Lens reach: bare 8a lens is 3.9 mm above the axis at the bottom stop. BOSS_H 20 -> 14 (and rail_h 18 -> 13 if more is wanted) puts it 2 mm below so it can be set; or accept and document.
6. Settle: raise scan.py settle_ms from 500 to 1000-1500 ms until measured (roll mode about 20-30 Hz, 0.5 s to decay).
7. Tilt joint moves the lens 30 mm closer / 5 mm lower per 15 deg and no scale knows it: document or drop tilt (ask Rob).
8. Rail wood screws: 4x20 exits a 12 mm ply with the 2 mm pocket and 6 mm floor: use 4x16. Rail scale tops out at 349, not 400.
9. Knob count: 8 needed, print note says 4 (+2).
10. Delete the stale "65.7 mm to the side" sentence from workflow-plan.md.

## Conflicts with wave 1
- arca_clamp "move the groove start from 6.0 to 7.6": leaves only 1.4 mm of closing travel (plates >= 35.2 wide). Move the nut pocket to x 0..3.6 instead (wall 2.4, travel kept at 3 mm).
- arca_jaw "3 mm chamfer under the tongue's free end": the tongue end is the M4 head's bearing face (7 mm head on a 7.6 mm tall end), so a 3 mm chamfer leaves 4.6 mm flat and breaks into the bore. Leave the end face square; slow-bridge/iron or support the 15 mm cantilever.
- head_block keel under the ear/web (x -8..-0.5, from sleeve bottom up): no conflict. The carriage-lock knob top is at z -13.5, keel bottom at the sleeve bottom (-4): 9.5 mm gap. It also stiffens the roll path.
- camera_column inner chamfers and carriage boss chamfers: no conflict.
- knob_m4 hex-head suggestion: no conflict. The "arca_plate_test / knob / carriage floats above the bed" flags are the export bug in cross-cutting.md, agreed.

## Unsure (wave 2)
- Everything above is hand geometry, not a FreeCAD run: the light-panel and disc distances use the 80 x 30 x 66 panel at the pitch-axis height and the phone profile estimates (lens_from_top 10.4 est, W 72.7); the measured phone could move them by a few mm.
- Whether the Arca jaw head bears on the tongue end (x 31) or on something else depends on the knob being modelled the way the carriage one is; the knob is not placed on the jaw in the rig. Please confirm with the real part.
- Nut thickness 3.2 assumed for the M4x14/16 argument; a thicker nylon-insert nut (4.0-4.5) would not fit the 3.6 channel at all.
- Roll/nod frequencies and 0.5 s decay are estimates (E 1.5 GPa, G 0.6 GPa, 3 % damping), to be checked with a phone video of the shutter tail.
- Cradle's +X jaw base underside height (zc+10 assumed from `zs`) not checked against the STL for the 1 mm knob clearance.


## Wave 3 (fixes)

Decision 2 applied: tilt joint dropped. Only `cad/scripts/parts/camera.py` changed (no params.csv rows changed).

**Structure:** the Arca clamp body is now part of `head_block` (one printed piece, `arca_clamp` removed from PARTS). Seat (`clamp_top_z`, `tilt_axis`) uses the same formulas as before, so the seat, lens_point and the scales are unchanged by construction (cradle code untouched). Ear, serrations, tilt knob, tilt nut, tilt scale/index and the 2 mm gap are gone. `serrations()` and `_serr_keep(P, y, z)` stay for lights.py (the unused `tilted` argument was dropped).

- **head_block:** clamp body 64 x 52 x 14 runs back to the sleeve front; full-width 45 deg wedge under it down to the sleeve bottom (support-free; the review shows the wedge and the dovetail lip red only because both are exactly 45 deg). Clamp nut slot now x 0..3.6 (2.4 mm wall to the groove at x 6), bolt bore from x -10 (teardrop). Height lock: nut is a top-drop slot with a 2.5 mm outer wall, boss 7 -> 9.5 mm, 45 deg gusset under it, teardrop bolt hole. Inside chamfers: c_in 4 on the sleeve/wedge corners and the boss root; the 45 deg wedge is the main stiffener. The old tilt-nut hex pocket no longer exists (the thin-air pocket bug is gone); the lock nut slot goes through `cut_checked`.
- **arca_jaw:** tongue end x 31 -> 36 (knob clears the body end by 4 mm), bore teardrop. Tongue underside overhang left as is (end face is the bolt head's bearing face; slow-bridge or iron it).
- **camera_carriage:** ceiling corbel (14 wide at the top, 22 at the rail, 4 mm high, 45 deg sides, ~4 mm flat strips remain); boss-root chamfer 5 mm sides/back, 3 mm front; side M3 holes teardrop.
- **camera_column:** cavity is an octagon with 5 mm inner chamfers (roof bridge 19.2 -> 9.2); insert holes teardrop + cut_checked.
- **camera_rail:** screw counterbore 8.0 -> 8.4.
- **arca_plate_test:** unchanged (seat unchanged). **knob_m4:** unchanged drive; note updated.
- **Not done:** knob hex-head drive (would change the bolt type in cradle/lights too: needs Rob); BOSS_H 20 -> 14 lens reach (moves lens_point z by 6 mm, conflicts with "lens maths must not move"); rail_min/rail_max left (tools/scan.py reads them); camera_rail scale/legibility items.

**Docs / other modules:** M4x16 -> M4x14 for the carriage lock and the Arca jaw bolt; rail wood screws 4x20 -> 4x16; height lock bolt stays M4x20 (or x16). Knob count 8 -> 7 (3 camera post: carriage, height, Arca jaw; 2 cradle; 2 lights). `cad/parts.csv` P23/P24, `docs/print-guide.md` camera_post plate (4 knobs -> 3, arca_clamp gone), assembly.md (no tilt step) need updating. Remaining sharp inside edges: rail channel/slot/counterbores, nut slots, dovetail seat and jaw faces, sleeve bore and column pocket (all mating).

**Final output lines:** `python tools/cad.py camera`: all 7 parts OK, no warnings. clash camera: "no clashes". review camera: "149 sharp inside edges, 0 flat-topped holes, 15 overhang faces", no LOW/FLOATING. sweep: "sweep clear" (up to pitch 90).
