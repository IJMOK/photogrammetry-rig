# Pitch group review (10 Dec 2026)

Module `cad/scripts/parts/pitch.py`. Evidence: `docs/print-review.md` (pitch), `cad/out/review/<part>.png`, plus read-only analysis of `cad/out/stl/*.stl` (triangle normals, radii). Print-frame mm unless stated.

Summary: 8 needs fix, 1 minor, 2 OK, 0 redesign.

### cradle_arm_r (pitch.py: _arm, printed lying on its flat y=+18 side, C-channel open upwards)
Verdict: needs fix
Printability:
- [med] Round pivot end sags. Boss d36 (axis along x, centre at about y 64, z 18 in the print frame) is a full circle, so its lower quadrant (z 0 to 5.3) leans more than 45 deg from vertical; STL confirms downward normals from -0.56 to about 0 across z 8 to 16 at the end face. Fix: replace the lower-outer quadrant with a 45 deg tangent flat. Add a wedge tangent to the circle at (centre +12.7 along the leg axis, z 5.3) running down-inward to the bed at about 7.5 mm from the centre. It adds at most 1.6 mm of material, so swing clearance is unaffected, and the bed contact becomes a flat the full leg width.
- [med] M8 clearance hole 8.3 (horizontal, axis x, centre z 18) has a round roof at z 22.15. Fix: teardrop, point up (+z as printed), apex at z about 23.9 (radius 4.15 x 1.414 = 5.9 above centre). Leaves 12 mm of boss above, plenty. The hex pocket's own apex is at z 25.7 so there is no interference.
- [med] M8 nut hex pocket (AF 13.3, depth 6.5, mouth on the leg inner face x 46.2). STL confirms the hex is already vertex up (flats at y 57.35 / 70.65 and +-60 deg, vertices at z 10.3 / 25.7), so the orientation is right. The lead-in is lopsided: only slivers of 0.3 to 0.4 mm2 exist on the two slanted lower/upper flats near the mouth, and the y-flats have a different rounded sliver. Fix: build a deliberate 0.8 mm x 45 deg lead-in on all six mouth edges (mouth AF 14.9). The two upper flats are 30 deg from horizontal (7.7 mm long, so a short bridge, fine); the chamfer itself is a 45 deg overhang, fine.
- [low] The two M3 insert holes (4.0, horizontal along x, in the pad at z 13 and z 43) have round roofs. A 4 mm sag is small but cheap to fix: teardrop, point up, or diamond. Keep d4.0 across the flats (insert fit, coupon 7 Dec).
- [low] Magnet pocket 6.3 x 3.2 opens upward from the open side at the leg top: vertical, fine. The 1 mm bearing boss d14 on the leg outer face is a 1 mm bump: fine.
- Fits the bed (118 x 164 x 50), no supports needed once the above is done.
Strength:
- [high] Leg/beam inside corner is sharp: scan "35 mm at (46, -46, 18)", full 36 mm height. This is the main load path (cradle weight on the pivot reacts through this corner into the beam), and it lies in the layer plane, which is the strong direction, so the part orientation is correct; the corner still needs relief. Fix: 45 deg chamfer 15 mm on the leg inner face / beam top face, full 36 mm height (about 4 cm3 of material). Check: in model coordinates the chamfer reaches x 118 to 133 and z -8 to +7 (beam top at z -8); the platter disc underside is at yaw_gap + 26 mm or more above the deck top, and its edge at x 125 is clear at that height, so up to 20 mm is possible if the hub skirt allows. Keep 15.
- [med] C-channel pocket (web 3, flanges 4, end walls 3): floor perimeter edges (87 mm x 2 at z 3, plus 28 mm) and the four 33 mm vertical pocket corners are all sharp inside corners. Nothing mates there. Fix: 3 mm 45 deg chamfer on all pocket floor-wall edges and 3 mm on the four vertical corners. It trims the pocket slightly but stiffens the 3 mm walls (33 mm tall unsupported otherwise).
- [med] Pad (12 mm thick, 14 mm proud of the beam top) meets the beam/flange top at a sharp inside corner (30 mm long). Both M3 inserts load this wall. Fix: 8 mm 45 deg chamfer at the pad/flange corner (flange is 4 thick, so a gusset-type chamfer, up to the pocket end wall).
- Insert holes at z 43 leave 5 mm to the pad top: ok. Insert pull-out is along x in the layer plane: ok.
- Hex nut seat floor (5.5 mm) and walls must stay sharp except the lead-in: the nut seats on the floor.

### cradle_arm_l (pitch.py: mirror of _arm, printed lying on its flat side)
Verdict: needs fix
Printability:
- Mirror of cradle_arm_r: all findings apply with x signs reversed (M8 hole at (-56, 64, 18), pad at x +55). Same fixes: teardrop 8.3 and 4.0 holes point up; tangent 45 deg flat on the pivot end; 0.8 mm lead-in on all six hex edges.
Strength:
- Same: 15 mm chamfer at the leg/beam inside corner; 3 mm in the pocket; 8 mm at the pad/flange corner.
- Make the _l edit by mirroring the corrected _r, not by editing twice.

### upright_drive (pitch.py: _upright(P, True), printed per PARTS as "on its inner face" but is NOT)
Verdict: needs fix
Printability:
- [high] The ~15000 mm2 downward face at z 40 is the whole outer face of the upright plate (x1 face, 89.5 mm span). Cause: print rotation (0, 1, 0, 90) maps model x to -z, so the INNER face (x0, the 608 seat that the note says is "down") ends up at the TOP (z 56) and the foot flange end at the bed. The part therefore prints plate-up: a 16 mm slab hovering at z 40 on the foot wall and three ribs, with 15000 mm2 of bridge (89.5 mm span between ribs) and the 608 seat pocket and 19 bore also unsupported. This is a wrong rotation, not a design fault. Fix: change the rotation to (0, 1, 0, -90) so x0 (inner face) is on the bed (the render's 218 x 90 x 56 envelope is unchanged). Then: plate lies flat on x0; ribs and foot flange rise vertically from it (no overhang: rib hypotenuse is a sloping top, up-facing); the lower 608 seat (22.25, 7 deep) opens on the bed; the 19 bore and upper seat open upward; the 2 mm lip underside is only a 1.6 mm annular ledge (r 9.5 to 11.1), fine; the 4 ring-bolt inserts (4.0, 6 deep) open upward and are vertical. Same fix applies to upright_idle (change its -90 to +90).
- [med] After the flip the 4 wood-screw holes (d4.5 with a 45 deg countersink cone 4.75 radius, axis = the plate's long axis) become horizontal. Fix: teardrop the 4.5 holes (apex up) and make the countersink a pointed/diamond top.
- [low] After the flip the lower 608 seat opens on the bed; the elephant foot (soften only chamfers outside edges) can pinch the seat mouth by 0.1 to 0.2 mm. Fix: 0.4 mm lead-in chamfer at the seat mouth on the bed side, or slicer elephant-foot compensation 0.15. The seat is a bearing fit (22.25, coupon 7 Dec): do not change its diameter.
- [low] Plate is 90 x 218 x 16, a large flat PETG slab; use a brim or a 10 mm ironing-free first layer, 4 walls, to limit warp.
Strength:
- Printing flat is the right orientation: in-plane loads on the plate (cradle weight, motor reaction at the ring bolts) lie in the layer plane. The weak direction is the foot flange loaded about its root (tension across layers). Estimated stress is low (about 1 MPa for 1 Nm over the 90 x 8 root), but it is the one place layers can peel.
- [med] Inside corners that nothing mates: foot/plate (90 mm, y +-45), centre rib / plate junction (82 mm x 2 at y +-5), side ribs (62 mm x 4 at y +-22 +- 3), rib/foot junctions. Fix: 8 mm 45 deg chamfer on the foot/plate corner (90 mm long, between the ribs and the wood screws), 4 mm on rib roots both sides. The screws sit at y +-35 clear of the 6 mm ribs, so there is room.
- Must stay sharp: both 608 seat shoulders (70 mm circumference edges at z 47 and 49 in the current frame), the 19 bore, the ring-bolt inserts.

### upright_idle (pitch.py: _upright(P, False) mirrored, printed per PARTS "inner face" but wrong way up)
Verdict: needs fix
Printability:
- [high] Same wrong rotation as upright_drive: the 13996 mm2 downward face at z 40 (122 mm span) is the outer plate face. Fix: rotation (0, 1, 0, 90) instead of -90 (inner face down). The two KW11-3Z inserts at the inner face then open on the bed side (vertical, 4.0 holes, mouth chamfered by elephant foot; give them the same 0.4 mm lead-in), and hall_home_pitch / KW11 mounts to that face.
- [med] Wood-screw holes d4.5 x 4: teardrop as for upright_drive.
- [low] 221 x 123 x 56 footprint fits the bed; the 60 x 22 switch bracket is in the plate plane, so after the flip it is a flat tab: no issue.
Strength:
- [med] Bracket root and foot/plate and rib roots: same chamfers as upright_drive (8 / 4 mm). The bracket/plate inside corners (the 62 mm edges at x about 67, y -9..41) are free of any mating: 5 mm chamfer.
- Do not touch the 608 seat shoulders and the KW11 insert faces.

### pl_sun (pitch.py: pl_sun, collar up, herringbone 12T mod 1.25, bore D 5.4)
Verdict: needs fix
Printability:
- [med] Grub-screw nut trap leaves almost no outside wall. Slot is x 3.6 to 6.3, y +-2.95 (open at the top for the nut), collar radius 6.5, so at the slot centre the wall is 0.2 mm and at the slot corners (y +-2.95) the slot breaks through the collar surface (surface x = 5.79 there). On tightening, the grub screw pushes the nut outward onto that skin. Fix: since the D-flat already carries the torque, drop the nut trap and use a self-tapping M3 grub screw straight into PETG (pilot 2.5, radial, 4 mm of wall from the flat at x 2.45 to the surface), or heat-set an M3 insert (4.0 hole, would need a collar of d about 15; ring_b/cap holes are 16.5 / 16 so 15 is the maximum).
- [low] Radial 3.4 hole is horizontal as printed: 3.4 mm roof bridges fine; use a diamond if you keep it.
- [low] Collar d13 sits on the gear face; teeth root d about 12.2, so the collar overhangs the tooth roots by about 0.4 mm: negligible.
Strength:
- Wall between D-flat and nut slot is 1.15 mm (below the 1.2 mm rule) on the same part; resolved by removing the slot.
- 8 sharp edges (14 mm at z 7) are the D-bore / gear face edges: leave (bore fit, coupon 7 Dec 5.4).

### pl_planet (pitch.py: pl_planet, flat, print 3, herringbone 18T)
Verdict: OK
Printability:
- Flat on a 10 mm face, helix 25 deg (flank lean under 45 deg), no overhangs. Bore 7.5 on a 7 mm pin, wall to tooth root about 5.9 mm.
- [low] Gears are not softened, so no elephant-foot chamfer: expect 0.1 to 0.2 mm squash on the first layers tightening the mesh (backlash is 0.2 total). Use slicer elephant-foot compensation 0.15 rather than geometry.
Strength:
- Teeth are not a fault; the pin bore edge should stay sharp (fit).

### pl_carrier (pitch.py: pl_carrier, plate down, pins up)
Verdict: needs fix
Printability:
- [high] Plate hangs on a 1 mm spigot. The scan roof "1849 mm2, span 50.5 at z 1.0" is the whole underside of the d50.5 plate: the model has a d14 x 1.0 mm spigot (bearing inner race contact, plate offset from the upright by 1.0 mm) under the plate. With "plate down" the plate prints in mid-air 1 mm above the bed, supported only by a 14 mm disc: 18 mm cantilever all round, not printable. Fix: remove the spigot from the carrier and print the plate flat on the bed; get the 1.0 mm offset from a separate printed 1.0 mm washer (OD 14, ID 8.5, flat) or an M8 shim, stacked between the carrier and the inner race. Ring_a's spacer already allows the 1 mm gap. (Alternative: raise to a 14 mm x 3 mm cone, not possible because the gap is 1 mm.)
- [low] M8 head hex pocket (AF 13.3, 5.5 deep, mouth on the pin side, vertical axis): vertical so no overhang issue; add the 0.8 mm lead-in at the mouth on all six edges for the bolt head. Floor under the head is 1.5 mm (7 - 5.5), supported by the 14 mm spigot on the race and loaded in compression: acceptable, but this is the thin point.
- Pins d7 with d10 spacer, M3 pilot 2.6 x 8 deep: vertical, fine.
Strength:
- [med] Pin roots take planet reaction in bending, with the stress along z (across layers). Estimated 6 to 7 MPa at the d7 pin root for 2.5 Nm out: ok but not generous. Fix: 1.5 mm 45 deg chamfer where the d10 spacers meet the plate (31 mm edges at z 8, three of them); the d7/d10 shoulder where the planet seats (22 mm edges) must stay sharp unless the planet bore gets a matching chamfer. Cap plate ties the tips, which helps.
- Hex pocket flats and the d14 spigot edge (44 mm sharp edge at z 1) are the bearing/bolt-head interfaces: if the spigot is removed, that edge goes away.

### pl_carrier_cap (pitch.py: pl_carrier_cap, flat)
Verdict: OK
- 3 mm disc d50.5 with 16 hole and 3 x 3.4 holes, 0 sharp inside edges, no overhangs. Flat on the bed. Strength is fine for tip tying; it carries no torque.

### pl_ring_a (pitch.py: pl_ring_a, upright-face side down)
Verdict: needs fix
Printability:
- No overhangs: the 8.5 mm spacer ring (r 26.25 to 39) carries the teeth fully, helix lean 25 deg. Teeth not scanned; judged by eye and normals.
- [med] M3 bolt holes at R 34 (d3.4) pass within 0.74 mm of the tooth root circle (root r 31.56, hole edge at 32.3; STL confirmed) over the 5 mm tooth height. Below the 1.2 mm minimum wall: the wall will print as a thin skin or merge. Fix: move RING_BOLT_R to 35 (inner wall 1.74 mm, outer wall 39 - 36.7 = 2.3 mm). RING_BOLT_R is shared by ring_a, ring_b and the drive upright inserts, so change it once.
Strength:
- The ring is held by 4 x M3x40 bolts; torque reaction is only about 70 N total at R 34, so strength is not the issue; the thin wall is a print/crack-start issue.
- Gear form: leave as drawn.

### pl_ring_b (pitch.py: pl_ring_b, motor face down)
Verdict: needs fix
Printability:
- [med] Same 0.74 mm wall between the R34 bolt holes and the tooth root over the tooth region: move bolts to R 35 as for ring_a.
- [low] Motor boss recess (d22.4, 2.2 deep, opens on the bed) has a ceiling ledge 3 mm wide around the 16.5 hole at z 2.2: the red ticks in the render. A 3 mm bridge is fine. Elephant foot can narrow the recess mouth by 0.1 to 0.2 mm; use 0.15 mm slicer compensation or 0.4 mm lead-in (it is a NEMA boss fit, 22 with 0.4 clearance).
- Cup (d52.5, from z 5 up) is open at the top, with the teeth ring on a fully supported annulus: no bridge.
Strength:
- 5 mm motor wall with 4 x M3 clear holes: ok. 2.5 Nm reaction is small.
- Inside corner at the cup floor / wall (about 165 mm): the cup floor is the motor face wall; nothing mates at the corner. Fix: 2 mm 45 deg chamfer at the cup floor/wall corner, but only if the cap plate (r 25.25) and the NEMA bolt heads (at r 21.9, head r 2.75) still clear: bolt heads reach r 24.65, so a 2 mm chamfer at r 26.25 does not touch them. Optional.

### hall_home_pitch (pitch.py: hall_home_pitch, as modelled, sensor skin on the bed)
Verdict: minor
Printability:
- Prints standing (10.3 x 27.8 x 18.4); the sensor shaft (4.3 x 3.3) is open at the top and the solder pocket (6 x 9 x 4) is open at the top: no bridges. The 0.4 mm sensor skin on the bed is two layers: fine, and the 0.4 elephant-foot chamfer is the same size, so expect it to look thin but hold (the sensor is glued).
- [low] Two M3 clearance holes (3.4, horizontal along x at z 10) have round roofs: 3.4 mm bridges, fine; diamond top if you want it perfect.
Strength:
- Light part, clamped by two M3 into the bracket inserts. 16 sharp inside edges (4 x 14 mm = sensor shaft corners) are the fit pocket: leave.

## Top fixes for this group
1. upright_drive and upright_idle: fix the print rotation (drive 90 to -90, idle -90 to +90) so the inner face (608 seat) is on the bed. This removes the 15000 mm2 / 14000 mm2 bridges and prints with no supports.
2. pl_carrier: remove the 1 mm d14 spigot; print the plate flat on the bed and add a separate 1.0 mm washer (OD 14, ID 8.5) between carrier and inner race.
3. cradle_arm_r / _l: 15 mm 45 deg chamfer on the leg/beam inside corner (full 36 mm); 3 mm in the C-channel pocket; 8 mm at the pad/flange corner.
4. cradle_arm_r / _l: teardrop the 8.3 M8 hole and 4.0 insert holes (point up), tangent-45 flat on the lower-outer quadrant of the pivot end, deliberate 0.8 mm lead-in on all six hex edges (hex is already vertex up).
5. pl_sun: replace the nut trap with a self-tapping M3 grub screw into the collar (pilot 2.5), or enlarge the collar to d15: the current 0.2 mm outside wall will not hold the nut.
6. RING_BOLT_R 34 to 35 (rings and drive upright inserts together): fixes the 0.74 mm wall to the tooth roots in both ring halves.
7. Both uprights: 8 mm chamfer at the foot/plate corner, 4 mm at the three rib roots; teardrop the four d4.5 wood-screw holes.
8. pl_carrier: 1.5 mm chamfer where the three d10 spacers meet the plate.
9. pl_ring_b / upright seats: 0.4 mm or slicer 0.15 mm elephant-foot allowance at the bed-side seat and the motor boss recess.
10. hall_home_pitch: no change needed (optional diamond tops on the M3 holes).

## Unsure
- The "roofs 56 mm2, span 6.5 at z 19.0" on the arms: I could not match them to a single feature (the hex pocket's upper flats lean 30 deg from horizontal and the lopsided mouth slivers are at similar heights); my fixes cover both possibilities.
- Chamfer size at the arm leg/beam corner: 15 mm assumes nothing sits under the platter disc between x 118 and 133 below z +7 (disc bottom is at least 26 mm above the deck top by params); I did not check the platter hub skirt or the yaw housing in the cradle's swing.
- The sun's D-flat orientation (which side the flat is on) is inferred from the grub-screw direction (+x); wall figures for the sun depend on it.
- Ring bolt wall 0.74 mm is the minimum at a tooth gap; where a bolt sits on a tooth centre the wall is larger. Not checked per bolt.
- I did not mesh-check the carrier spigot washer idea against ring_a's spacer clearances beyond the 1.0 mm gap already in `_xs`.

## Wave 2: form, function, collisions (10 Dec 2026)

Method: read `pitch.py` (placements via `_xs`, `up_x0`, `leg_x0`), `turntable.py`, `check_balance.py`, `check_sweep.py`, `clash.txt`, `docs/assembly.md`, `docs/firmware.md`, `settings.cpp`. Hand calculation only: FreeCAD was not run, `check_balance.py` was not re-run. Numbers below that come from my arithmetic (not from a tool) are marked "est.". Frame: model mm, yaw axis Z, pitch axis along X at z 101.6, leg_x0 133, leg 133-145, upright inner face x 146, upright outer face u1 = 162.

Key stations (drive side, x from the pitch axis origin): u1 = up_x0 + 16; carrier plate c0 = u1 + 1 to u1 + 8; gear faces g0 = u1 + 8.5 to g1 = u1 + 18.5; cap u1 + 19 to u1 + 22; ring_b wall0 = u1 + 28; motor face = u1 + 33.

### Torque path and clamp stack (applies to the arms, carrier, uprights)
Path: motor shaft (D-flat + grub) -> sun -> 3 planets -> carrier -> M8 head in a hex pocket (AF 13.3 on AF 13) -> bolt shank -> thread -> M8 nut in the arm's hex pocket (AF 13.3 on AF 13) -> arm. Loads: 0.74 N m holding at pitch 90 (firmware.md), est. 0.85 N m with the 250 disc (see balance), plus acceleration (est. 0.2 N m at 720 deg/s2 with I about 0.015 kg m2). The hex faces themselves are not the limit (est. 2-7 MPa on a printed flat at 0.74 to 2.5 N m). The limits are below.
- [med] The two inner races of each 608 pair are 2 mm apart (printed lip), so nothing metal carries the bolt preload between carrier and arm. The clamp load goes carrier -> inner race A -> balls -> outer race A -> 2 mm printed lip (annulus r 9.5-11.1, about 100 mm2) -> outer race B -> balls -> inner race B -> arm. At 1.5 kN that is about 15 MPa on PETG in a lip that is also a bridged ledge: it will creep, preload falls, and the 608s see a thrust they were not sized for. Fix: put a steel spacer between the inner races (M8 flat washer 1.6 mm fits the 19 bore) and cut the lip to 1.4 mm (UP_T 16 -> 15.4) so the washer, not the lip, is the stop. Inner-race stack then carries the clamp; outer races float 0.1-0.2 mm in their seats, which is harmless.
- [high] The thread sits in the torque path. Bolt is locked to the carrier by the head hex, nut is locked to the arm by its hex, so the carrier-to-arm torque passes through the thread. Loosening direction needs preload F >= T / (r_thread x (mu' - tan lambda)) which is est. 0.74 / (3.6e-3 x 0.118) = 1.7 kN for 0.74 N m (M8x1.25, mu 0.15). A printed clamp (1.5 mm floor under the head, 5.5 mm floor under the nut, PETG creep) will not hold 1.7 kN for long. Handedness: pitch +a is rotation -a about +X, i.e. clockwise seen from the +X drive side, which is the tightening sense for a right-hand bolt looked at from its head. So holding at positive pitch tightens the nut, but at negative pitch (gravity restoring toward 0, est. 0.5 N m at -45) and when braking toward 0, the thread is driven to unscrew. A scan ring at -30/-45 pitch is the risky case. Check the sign on the real rig (pitch_invert). Fix: blue thread-locker on the steel bolt/nut thread only (keep it off the PETG), and re-tighten after the first 24 h of use; or deepen the nut pocket 6.5 -> 8.3 for a nyloc (leaves a 3.7 mm floor, so thicken LEG_T 12 -> 14 if you do). The idle side sees only bearing drag (a few mN m), no risk.
- [med] Slop in the path: both hexes are 0.3 AF clearance, about 1.2 deg each at the output, plus planet/sun/ring flank backlash (est. 0.6 deg at the carrier), plus the planets float 0.25 mm on their pins. Total est. 2.5-3 deg of output lash. Gravity takes it up away from pitch 0, but at pitch 0 +-3 deg the platter can tick when yaw accelerates. Fix: drawn pocket AF 13.15 (the nut and bolt head are AF 13.0 +-0.1; test one with a coupon), or a drop of CA on the nut at final assembly. Do not reduce the 8.3 hole.
- [info] 5:1 ratio vs speed and resolution: 200 x 16 x 5 = 16000 microsteps/rev = 0.0225 deg/step (finer than anything the scan needs); pitch_speed 180 deg/s is 8000 steps/s, fine for the ESP32. Planetary a = 1.25 x 30/2 = 18.75 exact, ring pitch radius 30 = 18.75 + 11.25 (consistent), assembly rule (12+48)/3 = 20 integer, 48 = 12 + 2x18. The 12T sun is undercut at 20 deg PA (min 17); acceptable at these loads (Lewis est. 6 MPa at 0.4 N m motor stall). Ratio is not the problem; motor torque margin is (see balance).

### cradle_arm_r
Verdict: minor
- [OK] Wave 1's open item is verified: a 15 mm 45 deg chamfer on the leg/beam inside corner occupies x 118-133, z -8 to +7, y +-18. The nearest cradle parts: platter disc underside z 27.6 (hub_z 1.6 + hub 26), so 20.6 mm clear; disc edge x 125 vs the chamfer's top at x 133; hub gear rim r 46.5 and yaw housing x +-28 are 70+ mm away in x. Because arm, disc and housing are one rigid body, the pitch angle changes nothing between them; only the fixed world matters. Fixed parts at x 118-133: none (uprights start x 146, KW11 x 135.7-146 and z >= +22 above the axis, board 179 mm below the axis; the chamfer's farthest point from the axis is about 111 mm). So the chamfer is clear at every pitch angle, and could go to 20 mm (apex z +12, still 15.6 mm under the disc). Do not go past 25.
- [low] Beam is an open C (flanges 4, web 3). In torsion about the arm's long axis it is weak: J about 1900 mm4. Yaw-motor reaction and the gravity couple go in as 2-3 N at the pad pulling on a 99 mm lever. Est. tip movement 0.25 mm per 3 N (mostly leg torsion about Z), i.e. a yaw-torsion mode of est. 12 Hz on the two arms. That is fine for the object (it moves with the platter) but allow 0.3-0.5 s settle at each yaw step. Cheap improvement: leave the 15-20 mm chamfer plus the 8 mm pad chamfer from wave 1; both stiffen the leg root.
- [low] Nut pocket: BOM pivot nuts are plain M8 (the nyloc is for the yaw axle). A plain nut is 6.5-6.8 mm; the pocket is 6.5 deep, so the nut stands up 0.3 mm: fine. M8x35 gives: head floor to nut seat = 25.0 mm, so the bolt end sits 3.5 mm proud of the leg's inner face; M8x40 gives 8.5 mm. Both are clear: bolt end at x 124.5-129.5 on the pitch axis, the disc edge is at x 125 but 70 mm from the axis, so nothing moves through it.
- [low] Assembly: the nut will fall out of the pocket if the arm is turned while loaded. Assemble with the upright lying inner face up, lower the arm over the bolt, then drop the nut in from above (the pocket faces up), or hold it with a dab of grease.
- [low] The 1 mm d14 boss on the leg outer face leaves only 1 mm between leg and upright face, over a sweep radius of 145 mm. After wave 1's reorientation the upright's arm-side face is the bed face (best flatness), so 1 mm is fine; keep wave 1's 0.4 mm elephant-foot lead-in at the 608 seat only, not a bigger first-layer squash on that face.
- Arm x position: pad face x 28 touches the housing wall; leg boss touches race B at x 146. Both are fixed by the parts, so the upright spacing sets the pad/wall fit. The assembly leaves the uprights loose until after the arms are bolted on: good. If the board pockets give the uprights any x slop of 0.3 mm each side, the M3 screws pull it in; no action.

### cradle_arm_l
Verdict: minor
- Mirror of _r; same findings. The home magnet pocket (6.3 x 3.2 in the -Y face, 60 mm from the axis) is on the idle (l) arm only, correct. After the pitch +90 rotation (y,z) -> (z,-y) the -Y face is the one facing up under the sensor, so the pocket is on the right face. Edit the chamfers once on _r and mirror.

### upright_drive
Verdict: minor
- [OK] Wave 1's reorientation (inner face x0 on the bed): the seat axis is vertical in both orientations, so roundness of the 22.25 seat is unchanged. The lower seat has a mouth at the bed: elephant foot only, fixed by the 0.4 mm lead-in or 0.15 slicer compensation. One of the two lip faces is always a 1.6 mm bridged ledge whichever way up; bearing B (arm side, now on the bed) sits on the ledge, which is a mild squareness risk (est. 0.1 mm over 1.6 mm width) that disappears when the inner-race spacer above takes the thrust. The foot flange becomes a vertical 8 x 90 x 40 fin on the plate; its loads (board compression via the wood screws) are not across the layers, and the pivot loads are in the plate plane. No strength loss. Reorientation approved, and a bonus: the face the arm sweeps past (1 mm gap) is the flat bed face.
- [med] The ring halves have no radial register to the upright. Ring_a sits flat on the upright's face; its four M3 holes are 3.4 on a 3.0 bolt, so it can sit +-0.2 mm off the 608 axis. Carrier is centred by the bolt in the bearings (8.3 vs 8.0, +-0.15), the sun by the motor boss in ring_b (22.4 vs 22). Combined est. +-0.3 mm of eccentricity in the centre distances of a mesh whose total backlash is 0.2 and whose planets float 0.25. That gives tight/loose spots and noise. Fix: a 1.0 mm high, 70 mm diameter register on the upright's outer face (a raised disc, ring_a gets a matching 70.4 recess of 1.2 mm in its spacer face). The spacer is 8.5 mm tall so there is room. Do this together with wave 1's RING_BOLT_R 35 (the register at r 35 would clash with the bolt circle: use d 60, r 30, inside the bolt circle, still outside the carrier d50.5).
- [low] With RING_BOLT_R 35 the insert holes are 2.0 mm from the rim of the d78 disc (39 - 37): at the lower limit for heat-set pull-out. Acceptable; do not go beyond R 35.
- [low] Heat-set inserts in the drive upright's outer face open upward after the flip: easy to press.

### upright_idle
Verdict: needs fix
- [med] Home overtravel. Leg face is at z = az + 18 at pitch 90, the KW11 body bottom is at az + 22 and the leg face moves about 1.05 mm per degree at the roller (60 mm radius). It reaches the body plane at about 93.5 deg. So from nominal home to metal contact there is 3.5 deg, and the KW11's own roller travel eats some of it. Firmware allows `pitch_max` up to 120 (settings.cpp) and homes at home_fast. The sweep stops at 90, so it never tests this. Fix: (1) clamp the firmware range of `pitch_max` to 92; (2) keep homing speed for pitch at 15 deg/s or less (stopping distance at 20 deg/s with 100 deg/s2 is 2 deg); (3) add a 2-3 mm rubber or printed bump stop on the bracket so the leg meets that before the switch body.
- [low] The home trigger angle is not 90: lever contact starts a degree or two before it. Homing takes the switch edge as `pitch_home_deg`, so use Level-here once and save.
- [low] KW11 modelled as a plain box (no roller lever). The sweep and clash tests cannot see the lever. Check on the first fit that the lever does not bind on the leg's chamfered corner (the leg's top edge is plain, so it should not).
- [low] Bolt head and washer on this side turn with the arm; they sit outboard of the bracket (y -78..-18 does not reach y 0): no clash.

### pl_sun
Verdict: needs fix
- [high] The grub screw cannot be tightened after assembly. It sits radially at x u1 + 23, between the cap (ends u1 + 22) and ring_b's wall (starts u1 + 28), and ring_b is a closed cylinder from r 26.25 to 39 there: no window. assembly.md step 8 ("tighten the grub through the gap between the cap and ring B") cannot be done. Fix, either: (a) tighten the grub at step 5 on the bench with the sun on the shaft, set by a 3.5 mm spacer against the boss (the sun top is at u1 + 27.5, boss face at u1 + 31, so the text's "0.5 mm off the boss" is also wrong, it should be about 3.5 mm), or (b) cut a d6 access hole through ring_b's wall at x u1 + 23 (between the 90 deg bolt lines, and rotate the sun until the grub faces it). Do (a) and also (b), so it can be serviced. Wave 1's self-tapping grub still needs the same access.
- [low] Shaft: 24 mm shaft tip lands at u1 + 9, 0.5 mm from the sun's end and 1.2 mm under the bolt head top (u1 + 7.8). A 25-26 mm shaft would hit the bolt head. Check the real motor's shaft length (22-24 is typical) before ordering.

### pl_planet
Verdict: OK
- Bore 7.5 on pin 7 gives 0.25 radial float: it absorbs the eccentricity above. Run-in with a little grease on the pins.

### pl_carrier
Verdict: needs fix
- [med] Wave 1's fix "remove the spigot, add a separate 1.0 mm printed washer" puts a printed washer in the clamp stack: it will creep and loosen the whole stack. Use a steel M8 washer instead, and set the gap to 1.6 (c0 = u1 + 1.6; `_xs` shifts everything else, ring_a's spacer grows automatically). Check the washer OD does not touch the 608 shield (use OD <= 14 or a flat washer ground to 13).
- [med] Conflict with wave 1 item 8: the d10 spacer under each planet is only 0.5 mm tall (GAP), so a 1.5 mm chamfer at its root would put a cone into the planet's seat face. Do not. Instead: 1 mm fillet at the d7 pin root and a matching 1 mm chamfer on both ends of the planet bore, and raise the spacer to 1.0 (GAP 0.5 -> 1.0, which moves g0, g1, k0 and wall0 by 0.5, ring teeth follow `_xs`).
- [low] Assembly: "hold the carrier's pins with pliers" while tightening the arm to about 4-5 N m scars the planet running surfaces and can crack a pin. The head is recessed 0.2 mm in its pocket so no spanner reaches it. Fix: add two 14 mm wide flats on the plate rim (clear of the ring spacer's 1 mm radial gap) so the carrier can be held in a vice with soft jaws, or print a 3-slot holding tool that fits over the pins.
- Head pocket floor is 1.5 mm; compressive only; fine once the spigot washer is metal.

### pl_carrier_cap
Verdict: OK
- 3 mm tie plate, clear of the sun collar (16 hole on d13) and the ring bores (r 26.25 on r 25.25).

### pl_ring_a
Verdict: needs fix
- [med] No register to the upright or to ring_b (see upright_drive). Add: ring_a gets a 1.2 mm recess for the upright register; ring_a/ring_b mating faces at the herringbone apex get a 1.0 mm rabbet (ring_b spigot 0.5 mm tall, 0.2 clearance) so the apex of the two halves cannot slip by the 0.4 mm that the M3 clearance holes allow. At the apex, 0.2 mm mismatch is 0.2 mm axial jump in each tooth and will jam the herringbones.
- Wave 1's R 35 move: OK (planet tip 31.25, root 31.56 plus bolt hole edge 36.7, outer wall 2.3).

### pl_ring_b
Verdict: minor
- [low] NEMA bolts: 5 mm wall plus M3x8 leaves 3 mm engagement in the motor's tapped holes (typical 4-4.5 mm thread). Use M3x10 if the motor's holes are deeper than 5 mm, else leave. Check the motor.
- [low] Cup closed all round: add the d6 sun-grub access hole (see pl_sun). Keep it 15+ deg from the bolt lines and off the NEMA boss ring.
- Ring bolt length: 33 mm of ring + 5 mm into the insert, M3x40 is correct (3 mm head on top).

### hall_home_pitch
Verdict: minor
- [med] HALL_GAP 1.5 mm is the same overtravel problem as the KW11: the leg face reaches the carrier underside (z + 19.5) at about 91.2 deg, 1.2 deg after nominal home. Raise HALL_GAP to 4.0 (carrier underside z +22, same as the switch; shaft depth grows accordingly, the carrier shifts up 2.5 mm). A3144 with the 6x3 magnet at 4 + 0.4 + 0.8 = 5.2 mm gives est. 600-800 G, still far above the 70-160 G operate threshold.
- [med] The hall trips early. Est. operate field is reached at about 10-12 mm from the magnet face, i.e. 6-8 deg before 90 on the arc. `pitch_home_deg` default 90 will then be wrong by that; use Level-here, or set `pitch_home_deg` to the measured trigger angle. This is repeatable (est. +-0.5 deg) but not 90.
- Magnet pocket is on the leg's -Y face which is the up face at pitch 90 (the frame rotation maps -Y to +Z): correct. Carrier x 135.7-146 covers the magnet centre x 139. M3x16 through 10.3 mm into a 6 mm insert: 5.7 mm engaged, OK; heads sit inboard at z az+30, above the leg's path.

### Balance, accelerations, motor margin
- `check_balance.py` includes housing, pinion, hub, key, both arms, 140 platter, yaw NEMA (280 g), 2x608+bolt and a 30 g object. It leaves out: the 250 mm disc (est. 195 g at z 27.6-31.6, 72 mm below the axis, adds about 0.14 N m, net about +0.10 after dropping the 140 platter), the home magnet/inserts/screws/wires (under 3 %), and any big object or phone-sized holder. So the 0.74 N m (firmware.md) is about 0.85 N m with the 250 platter. The yaw NEMA alone is about 0.34 N m of it (0.28 kg x 125 mm below the axis).
- Motor at the pitch drive: est. 0.74 / 5 / 0.9 efficiency = 165 mN m (0.85 -> 190 mN m). A 40 mm NEMA at 1.0 A RMS and 80 % hold (0.8 A) gives about 0.22 N m, so 1.2-1.3x margin, worse at speed. That is thin. The clamp is not the bottleneck; the motor current is. Raise `pitch_ma` to 1100-1200 with a heatsink for the 250 platter, keep `pitch_accel` below about 200 deg/s2, or go 6:1 (sun 12, planet 24, ring 60; ring OD 78 -> 90, so a bigger upright disc, only worth it if the margin fails on the real motor).
- Counterweight: impractical inside the sweep. A stub above the pivot is limited to about r 40 (nearest KW11 corner at r 51); 0.5 kg there at r 35 would still cut only about a quarter. Do not pursue. Cheaper win: shorten the yaw motor's lever by sliding it nearer the deck (can't, boss).
- Power-off: with drivers released the cradle swings toward pitch 0 (CoG 100 mm below the axis) unbraked, 5:1 printed gears back-drive easily. At release (E-stop) from +90 it falls through 90 deg with a 0.75 kg cradle: a held object may fly. Release only at pitch below 45, or give the E-stop a gentle ramp. (firmware, not CAD).

### Sweep: what is and is not covered
- `check_sweep.py` rotates the moving parts in 5 deg steps and uses `common()` volume > 0.01. A 5 deg step at r 175 is 15 mm of travel, so a thin obstacle (KW11 lever, a cable, a 1.5 mm screw end) can be skipped. The KW11 is a box with no lever, hall carrier is not in the sweep (alternative part), fasteners, nuts and the M8 bolt ends are unmodelled, and the range stops at pitch_max (90): home overtravel to 93-95 is untested. Add steps at 92, 95 and 100 (expected: clash with the KW11 body at about 93.5) as a regression check on the stop, and 1 deg steps from 85 to 95 near the switch.
- Cables: the yaw motor, yaw home and any lamp cable leave the housing at the bottom of the back wall and must cross the pitch axis to the box. Nothing models them. The cradle swings 135 deg; the housing bottom moves from 50 mm below deck to 70 mm toward the camera at -45. Route them as a 150 mm service loop clipped to the board 100 mm behind the upright, and check that the loop clears the leg (sweep r 145) and both ring halves.
- Yaw rotation during pitch is a non-issue for the arms: the disc, hub and flange are bodies of revolution about Z; the only non-axisymmetric things are the textured inlay (0.2 mm) and the holder, which sit above the disc.

## Top fixes (wave 2)
1. Sun grub unreachable in assembly (pl_sun / pl_ring_b / assembly.md step 8): tighten at step 5 with a 3.5 mm gauge spacer, and cut a d6 access hole in ring_b at x u1 + 23.
2. Pivot thread is in the torque path and unscrews at negative pitch / braking: blue thread-locker on the steel thread, re-torque after 24 h; optional nyloc with pocket 8.3 deep and LEG_T 14.
3. Clamp load passes through the 2 mm printed lip and a printed washer: add a steel spacer between inner races (lip 1.4), use a steel 1.6 mm washer under the carrier (not wave 1's printed 1.0), gap c0 = u1 + 1.6.
4. Home overtravel: leg meets the KW11 body at about 93.5 deg, hall carrier at 91.2 deg: cap `pitch_max` at 92 in firmware, raise HALL_GAP 1.5 -> 4.0, add a rubber/printed bump stop, home_fast <= 15 deg/s, add sweep steps beyond 90.
5. No radial register for ring_a to upright and ring_a to ring_b (planet mesh sees +-0.3 mm eccentricity, apex mismatch up to 0.4 mm): add a 1.0 mm / d60 spigot on the upright face and a 1.0 mm rabbet at the ring split.
6. Motor margin is only 1.2-1.3x with the 250 platter (est. 0.85 N m output): raise pitch_ma with a heatsink, cap pitch_accel, ask for the real motor's holding torque.
7. Outputs lash (hex AF 13.3 on 13.0 twice, flank backlash, planet float): drop pocket AF to 13.15 after a coupon, or CA the nut.
8. Carrier: add two holding flats on the rim or a printed holding tool instead of pliers on the pins; 1 mm pin-root fillet and a matching planet-bore chamfer in place of wave 1's 1.5 mm spacer chamfer.
9. Add sweep steps 1 deg near the home switch and model the KW11 lever, nuts and bolt ends; plan a cable service loop for the yaw motor wires across the pitch axis.
10. Arm chamfer at the leg/beam corner can grow from 15 to 20 mm (clear by 15.6 mm of the disc); no sweep clash at any pitch.

## Conflicts with wave 1
- Wave 1 pl_carrier / Top fix 2: the 1.0 mm printed washer between carrier and race is in the clamp stack and will creep. Use a steel washer, gap 1.6.
- Wave 1 pl_carrier / Top fix 8: a 1.5 mm chamfer where the d10 spacers meet the plate cannot exist, the spacers are 0.5 mm tall and the cone would run into the planet seat. Use a 1 mm fillet at the d7 pin root plus a planet-bore chamfer, with the spacer raised to 1.0.
- Wave 1 RING_BOLT_R 34 -> 35: fine, but leaves 2.0 mm of wall to the d78 rim in the drive upright (insert holes), and the new register must stay inside r 31 (use d60). Not a blocker.
- Wave 1 pl_sun: dropping the nut trap (self-tapping grub) is fine for the wall thickness, but still needs the access hole in ring_b, which wave 1 did not consider.
- Wave 1 arm chamfer 15 mm: confirmed clear at every pitch angle (the open item), up to 20-25 mm possible.
- Wave 1 upright reorientation: confirmed good (no loss of seat accuracy or foot strength; arm-swept face now bed-flat). The bed-side 608 seat and the idle KW11 inserts want the 0.4 mm lead-in.

## Wave 3 (fixes) (10 Dec 2026)

All edits in `cad/scripts/parts/pitch.py` only. No params.csv rows changed (RING_BOLT_R, HALL_GAP, UP_T, GAP etc. are module constants).
Build: every part valid, fits, no cut warnings. Clash pitch: no clashes. Review pitch: 0 flat-topped holes, 29 overhang faces (hex flats, teardrop flats, seat-lip ledge), 326 sharp inside edges (fits, 135 deg chamfer seams, gears).
Sweep (run through a flushing copy of check_sweep.py: `python tools/cad.py sweep` itself printed nothing here, its output is lost at sys.exit): pitch axis z 106.2; at cam_dist 250 and 200 the only hit is the expected overtravel check at 95 deg (cradle_arm_l x kw11_home, 93 deg clear); at 170 other camera/post hits (not pitch parts).

### cradle_arm_r / _l
- Leg/beam inside corner: 45 deg chamfer 20 mm (was a sharp corner), full 36 mm width (reviewers: clear of the disc by 15.6 mm at 20).
- Pad/flange corner: 8 mm chamfer along the bottom flange, 3 mm (the end-wall width) above it, so the channel mouth stays open.
- C-channel pocket: 3 mm chamfer on all floor edges and the four vertical corners (the pocket tool is chamfered before the cut).
- Pivot end: tangent 45 deg flat on the bed-side (+Y) upper quadrant of the d36 boss (adds 1.5 mm max, reaches r 19.5 on the +Y side only).
- M8 hole and both M3 insert holes are teardrops (apex up in print, `B.up_for`). Nut pocket: vertex up, AF 13.0 + 0.3, 0.8 mm lead-in on all six mouth edges. The lead-in is a ruled/planar frustum built in `_hex_pocket` on top of `B.hex_pocket(lead=0)`, because the helper's smooth loft gave the *mirrored* arm a junk bounding box (833 mm) after soften. `_l` is mirrored without the nut pocket and the pocket is cut in place afterwards.
- Face boss on the leg is 0.9 proud (was 1.0) because each 608 now stands 0.1 proud of its seat (see uprights).
- Left: sharp 135 deg edges at the chamfer/floor and chamfer/wall (inherent), the hex upper flats (30 deg from horizontal, short bridge).

### upright_drive / upright_idle
- Rotations as set by you (drive -90, idle +90); inner face on the bed, bed contact 17759 / 14312 mm2.
- UP_T 16 -> 15.4: lip between the 608s 1.4 mm; a 1.6 mm M8 steel washer between the inner races is the stop, so each 608 stands 0.1 proud of its seat (BRG_PROUD). Bearing / washer vitamins moved accordingly.
- 0.4 mm lead-in at the bed-side (x0) 608 seat mouth, and at the idle's two KW11 insert holes.
- Wood-screw holes: teardrops (apex toward the outer face), countersink a 45 deg diamond loft.
- Foot/plate inside corner: 8 mm chamfer wedge, trimmed to the tapered plate outline. R3 on the foot's two outer corners now modelled explicitly.
- Drive: d60 x 1 centring spigot on the outer face (REG_D, REG_H), protected from soften. RING_BOLT_R 34 -> 35.
- SOFTEN: `c_in` 4 mm (rib roots, bracket, remaining inside corners) with the seats, bore, ring-bolt inserts and spigot root protected. `r_foot`/`r_v` removed from the uprights: with the new rotation soften's r_v/r_foot left edges with undefined curve type and crashed the build ("undefined curve type" in lib/soften.py `_line_along`). Replaced by explicit R8 on the plate's two top corners and R3 on the foot corners.
- Left sharp on purpose: 608 seat shoulders, 19 bore, insert holes, d60 spigot root (fits). The roof of the bed-side seat (105 mm2, span 22) is the annular lip ledge over the seat: inherent to a bearing seat, bridge is only the 1.5 mm ring.
- NOT done: bump stop for the KW11 home overtravel. The only place a stop can reach the leg (x 133..145) is inboard of the upright's inner face, which is the print bed face (it would hang under the bed). Firmware cap 92 plus the bracket underside (az+20, 2 mm above the leg face at 90 deg) is the stop for now; a stick-on 2 mm rubber bumper on the leg face is the cheap alternative. Needs Rob.

### pl_sun
- Nut trap removed; radial grub is a self-tapping M3 pilot d2.5 (teardrop, 4 mm of wall to the D flat), grub faces -Z in the assembly pose.

### pl_planet
- 1 mm 45 deg lead-in at both ends of the bore (matches the 1 mm pin-root fillet on the carrier).

### pl_carrier
- Spigot removed: plate lies flat on the bed. c0 = u1 + BRG_PROUD + 1.6 (steel washer, OD 14, ID 8.4 between plate and inner race, modelled as `vit_washer_carrier`).
- GAP (spacer under each planet) 0.5 -> 1.0; 1 mm fillet cone at each d7 pin root. (Wave-1's 1.5 mm chamfer cannot exist; see wave 2.)
- Head pocket (AF 13.0 + 0.3, 5.5 deep): 0.8 mm lead-in on all six edges. Two 14 mm holding flats on the plate rim (soft-jaw vice).

### pl_ring_a / pl_ring_b
- Bolt circle R 35 (1.7 mm wall to the tooth roots).
- ring_a: 1.2 mm deep, d60.4 rabbet over the upright's spigot; 1.0 mm lip (r 38..39) at the split, ring_b has the matching 1.2 deep recess (r > 37.8).
- ring_b: d6 teardrop access hole through the cup wall at 45 deg between the bolt lines, at the sun collar x (x = g1 + collar_h/2); 2 mm chamfer at the cup floor; 0.4 mm lead-in at the bed-side motor boss recess.
- Assembly note: tighten the sun grub screw on the bench at step 5 against a ~3.5 mm spacer; to service it later, turn the sun until the grub faces the 45 deg d6 hole.

### hall_home_pitch
- HALL_GAP 1.5 -> 4.0 (overtravel about 4 deg). M3 clearance holes are teardrops.

### Vitamins added
`vit_washer_mid_r`, `vit_washer_mid_l` (1.6 x OD 14 between the 608 inner races), `vit_washer_carrier`.

### Other modules / docs
- Firmware: cap `pitch_max` at 92 (done by you), home_fast <= 15 deg/s.
- bom.md: 3 x M8 steel flat washers, 1.6 thick, OD <= 14 (one between the inner races in each upright, one under the carrier); thread-locker on the M8 bolt/nut thread.
- assembly.md: step 8 (grub screw through the gap) is wrong: tighten at step 5 on the bench, d6 access hole in ring_b for service; arm nut drops in from above with the upright lying inner face up.
- The bearings now stand 0.1 proud of the upright faces; if the arm-to-upright gap is checked elsewhere it is 1.0 - 0.9 boss = unchanged.
- Hall carrier: the shaft depth and carrier height follow HALL_GAP automatically.
