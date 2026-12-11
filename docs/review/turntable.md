# Turntable review (turntable.py), 10 Dec 2026

Reviewed from the renders, docs/print-review.md, the module source, params.csv and (for yaw_switch_mount, socket_boss) the STL.
Print-frame mm, bed = z 0. Gears: herringbone teeth are not judged as a printability fault.

### yaw_housing (turntable.py: yaw_housing, printed deck down on the bed, walls up, rotated 180 deg about X)
Verdict: minor
Printability:
- [low] Six horizontal M3 clear holes (d3.4) have flat/round tops: four are the yoke-arm screw holes through the 9 mm side bosses (print z 22, y -35/-5, both walls), two are the switch-bracket countersunk holes in the -X wall (z 8, y 22/34). Teardrop all six, point up (+z as printed). Effect is tiny at d3.4, but the yoke holes locate the pitch stage.
- [low] The switch-bracket countersink (makeCone r1.7 to r3.3 over 1.65 deep, opening inward) is a 45 deg roof, right at the limit. Fine as is; if it prints rough, give the cone a 40 deg half-angle.
- [low] The four side insert bosses (d9, 6 long, horizontal, floating 22 mm above the bed, attached only to the wall) have an unsupported lower half-cylinder. 9 mm round bosses print without supports (slight droop only); no change needed. Scan shows only 12 mm2 of overhang, which agrees.
- [low] Big 56 x 104 x 50 box with 2.4 mm walls: corner lift and warp are likely in PETG. Use a 5 mm brim and the enclosure, no geometry change.
- [info] The cable notch (16 x 12) is open at the printed top rim, so no bridge. The 24 mm axle boss above the deck is fine (vertical hole, 8.3 bore). The motor slots and A3144 pocket are open to the bed or the cavity, so they print cleanly.
- Inside corners (sharp, 16 edges, 494 mm):
  - Deck-to-wall corner, 92 mm on each long wall at z 4 and 44 mm on each end wall: add a 3 mm 45 deg chamfer on both long walls (motor half width 21.15 vs wall inside 25.6 leaves 4.45 mm). At the end wall nearest the motor (clearance only 2 mm) use 1.5 mm. At the y +22 end wall and the other end use 3 mm.
  - Side boss to wall (28 mm edges at (26,-35,18)/(26,-5,18)/(-26,-35,26)): 1.5 mm chamfer round the base of each d9 boss.
  - The motor face seats on the deck at |x| < 21.15: keep the deck face flat there. This is the mating face, so no chamfer on its footprint.
Strength:
- [med] The yoke arms bolt to 2.4 mm walls through 4 M3 inserts. Pitch-stage moments bend the wall about horizontal axes, so the tension runs along z, across the layer lines (weakest direction). Local reinforcement is advised: thicken the wall to ~4 mm in a 20 x 40 mm patch around the bosses (inside), or add a vertical 3 mm rib either side of each boss pair, and grow the boss to d12. (Load magnitude not known, see unsure list.)
- [med] The switch-bracket countersink leaves 2.4 - 1.65 = 0.75 mm of wall under the head (below the 1.2 mm minimum). Add a local d9 x 2 mm pad on the inside round each of the 2 countersinks, or use a shallower cone.
- [low] The deck is 4 mm with 4 slotted M3 holes; fine.

### yaw_pinion (turntable.py: yaw_pinion, printed gear down, collar up)
Verdict: minor
Printability:
- [low] The horizontal M3 grub hole (d3.4, z 11.5 as printed, axis X through the collar) has a round top. Teardrop it, point up.
- [med] The nut slot (2.7 x 5.9, from x 4.6 to 7.3, open at the top) corners reach radius sqrt(7.3^2 + 2.95^2) = 7.9 against the collar radius 9, leaving 1.1 mm of wall at the two outer corners (below 1.2 mm). Round-cornered slot or widen the collar to 20 mm (d18 to d20); the nut is only 2.4 thick so also trim the slot to 5.7 wide if the nut fits.
- [low] The slot is open at the top and the D bore runs through: both print cleanly. No supports.
- The helical teeth lean 25 deg from vertical each half, within the 45 deg limit.
Strength:
- [low] The collar/gear-top inside corner is small and mates with nothing: a 1 mm chamfer is fine. The D bore must stay sharp (fit).
- The torque is light (yaw only). Grub load is on the D flat, as designed. OK.

### platter_hub_gear (turntable.py: platter_hub_gear, printed teeth down, bearing seat opens at the bed)
Verdict: needs fix
Printability:
- [high] The hub flange (d56, 3 thick, at z 23-26) overhangs the d40 hub body by 8 mm radially with a flat underside at z 23, with nothing below it out to the rim (rim top is only z 8). The three d9 screw bosses (z 19-26, at r 24, they stick out to r 28.5 past the flange edge) hang off its underside in mid-air too. This is the red ring in the render (the visible red annulus r ~ 12-28). Fix: add a 45 deg conical skirt under the flange, from r 20 at z 15 to r 28.5 at z 23 (8 x 8 mm), which also carries the bosses. The skirt doesn't touch the bearing seat or the web windows (they stay r < 20). Without it, supports are needed under about 2500 mm2.
- [med] The fin: the 4 mm wide wall step at r 40-44 starts at z 9.5, with a flat underside 1.5 mm above the rim top (a short flat cantilever), then the lobe has designed 45 deg undersides. Cut the wall step with a 45 deg underside (z 9.5 at r 40 down to... start at z 14 at r 44) or lower the wall to z 8 to sit on the rim. The red wedge at the fin tip in the render is the 45 deg lobe underside, borderline: its slope should be a hair under 45 (e.g. 42 deg) if it droops.
- [med] The lip ring (r 8.5 to 11.1 at z 14, above the two 608 seats) is a flat ring ceiling 2.6 mm wide, inward-facing: prints as a short flat overhang (about 6 lines). It is the bearing stop, so it must stay flat and sharp. Acceptable; check the first layers of it, add a bridge-friendly (slow) setting.
- [low] The bearing seat mouth (d22.25) sits on the bed with no lead-in, and elephant foot will tighten the mouth by 0.1-0.2 mm. Add a 0.5 x 45 deg lead-in chamfer at the seat mouth (not on the seat wall) so the bearings start. Don't alter the seat diameter.
- [low] The magnet pocket (d6.3, closed above by a 1.6 mm ceiling) is a 6.3 mm bridge: OK.
- Inside corners (not scanned, by eye): web to hub (r 20, ~125 mm) and web to rim inside wall (r 40, rim 5 mm above the web): add 3 mm 45 deg chamfers on both (rim wall height permits 3). Nothing mates there: the pinion meshes at the teeth, outside r 43. Flange top to hub recess: leave (bolt head seat). The insert bosses to flange: 1.5 mm chamfer.
Strength:
- [med] The platter loads come through the 3 screws at r 24 as moments. They try to peel the 3 mm flange off the hub across the layer lines (flange/hub joint is a layer-plane neck). The 45 deg skirt above fixes this too.
- [low] The web is 3 mm with 6 windows, it only carries 4:1 gear torque, which is fine.
- [low] The yaw switch fin is 5 mm thick (2 x 2.5) and carries the roller push only: OK.

### socket_boss (turntable.py: socket_boss, printed rotated 180 deg about X: mouth on the bed, floor up)
Verdict: needs fix
Printability:
- [high] The flange is NOT on the bed as the PARTS note says. The flange sits at z 2.5-7 in the print frame with only the 2.5 mm tall mouth ring below it, so the 59 mm flange underside (1672 mm2, 13.5 mm radial ledge) floats 2.5 mm above the bed, and needs supports. Fix options: (a) make the flange flush with the socket mouth: extend the flange from 4.5 to 7 mm thick (flange top flush with the mouth, disc keeps the same 4 mm), so it sits on the bed; raises the flange step on the platter by 2.5 mm (the texture keep-out ring already uses SB_FL_D); counterbore floor gets 1.3 -> 3.8 mm, which also fixes the strength item below. (b) Keep the geometry and accept ~13 mm wide, 2.5 mm tall sacrificial supports (a ring), poor underside finish. (a) preferred.
- [med] The socket floor (24 mm bridge at z 9 to 11, 464 mm2) is well beyond the 10 mm guideline for flat ceilings. The note says it bridges 2 mm. In PETG a 24 mm bridge usually sags. Consider printing floor-down instead (floor on the bed, as assembled) with the flange ring held by option (b) supports, or accept and slow-bridge it. The floor sags matter: the plug rests on it, but a 0.3 mm droop is harmless for the plug.
- [low] Mouth on the bed: elephant foot narrows the bore at the entry (the bayonet protect zone excludes the soften chamfer). The bayonet coupon presumably validated this, flagged only in case the entry binds.
Inside corners (110 mm edges at the spigot/flange joint, z 2 and 7):
- Underside corner (spigot to flange underside, sits on the disc top): must stay sharp, because the disc's spigot bore edge sits against it (a fillet would collide with the disc hole's sharp edge). A 0.3 mm chamfer on the disc hole top edge would let it take a 1 mm fillet, optional.
- Top corner (spigot/ring above flange, 2.5 mm tall): 1.5 mm chamfer is possible, but option (a) removes the corner.
Strength:
- [med] The M3 cap counterbore (d6.5, 3.2 deep) leaves 1.3 mm under the screw head, and this carries the whole clamp load of the platter with 3 screws. Compression is across layers (fine) but 1.3 mm is thin. Option (a) gives 3.8 mm. Otherwise use a washer.
- [low] The flange is 13.5 mm wide beyond the spigot, loaded in compression only. OK.

### platter_disc (turntable.py: platter_disc, 140 mm, printed face down with platter_inlay)
Verdict: minor
Printability:
- [med] No elephant-foot chamfer (SOFTEN is False). The bed face is the platter top, with the 35.3 mm spigot bore (only 0.15 mm radial clearance to the boss) and the three d3.4 screw holes. Elephant foot of 0.1-0.2 mm on the first layers can bind the spigot. Add a 0.3 x 45 deg chamfer on the bore and screw-hole edges at the bed face (it sits under the boss flange, so it does not matter cosmetically), and use slicer elephant foot compensation.
- [low] The notch at +Y (V, 3.5 deep) has a sharp inside apex: 1 mm radius would stop it cracking. The notch is a marker so keep its width.
- [info] 0.2 mm pocket depth for the inlay, 4 mm disc, 140 mm span: no overhangs, no bridges. Layer: pattern pockets only, the screws hold it. Judge disc + inlay together, fine.
Strength:
- 4 mm PLA/PETG disc clamped on a 59 mm flange, loaded in the plane: OK. The three holes at r 24 leave 4.6 mm of web to the bore: fine.

### platter_inlay (turntable.py: platter_inlay, part of the disc print)
Verdict: OK
Printability:
- [low] Label text (4 mm high) strokes are about 0.5 mm, below the 0.8 mm feature limit, so the "50 mm" labels may print ragged. Make the text 5-6 mm bold, or accept (crosses are 1.0 mm lines, ArUco cells are 3 mm, blobs r >= 0.8 mm: all fine).
Strength: not applicable (0.2 mm colour layer inside the disc).

### platter_disc_250 (turntable.py: platter_disc dia 250, printed face down, fills the bed)
Verdict: minor
Printability:
- [med] Same elephant-foot point as the 140 disc (bore and screw holes).
- [med] 250 mm on a 256 bed leaves 3 mm margin per side, and the AMS colour change needs a prime/wipe tower (about 35 x 35 mm plus purge). The corners outside the circle can hold it (a corner square at 93..128 mm from centre is outside the r 125 circle). Put it in the rear or right corners and keep the 18 x 28 front-left cutter corner clear. Check the slicer plate. Brim is not possible all round: use a mouse-ear brim or a textured bed with adhesive.
- [low] PETG will warp at this size and 4 mm thickness. PLA recommended (the note allows PLA).
Strength:
- [med] 4 mm thick over 250 mm will flex under a heavy object near the rim (97 mm cantilever beyond the 56 mm hub flange). Layers are in the load plane so no peel, only stiffness. If objects are heavy, make disc_t 6 or add underside ribs (the underside prints upward, so ribs print free).

### platter_inlay_250 (turntable.py: platter_inlay dia 250, part of the 250 disc print)
Verdict: OK
- Same text-stroke remark as platter_inlay ([low]). Nothing else.

### holder_hex_key (turntable.py: holder_hex_key, printed plug down, hex socket up)
Verdict: minor
Printability:
- [med] Two horizontal holes with round roofs: the thumbscrew insert pocket (d4.0, x 4-10, z 27) and its M3 clear continuation (d3.4, to the hex). Teardrop both, point up. The 4.0 mm insert pocket matters most: a drooped roof leaves the insert crooked (coupon result 4.0 was for vertical holes).
- [low] The hex pocket (5.2 AF, 15 deep, vertical) is open at the top with no lead-in. Add a 0.8 mm x 45 deg lead-in chamfer on all six edges at the mouth (z 34), so the L-key goes in easily.
- [low] The bayonet lugs start 2 mm above the bed with 2.5 mm radial flat undersides (scan: 14 mm2 each): these are a validated short cantilever, left as is. The plug bed edge has no soften chamfer (protect zone): a 0.3 mm lead-in chamfer at the plug base would help insertion past elephant foot, but check against the bayonet coupon first.
- Inside corner: column (d20) to plug top at z 9, 63 mm sharp. Add a 1.5 mm 45 deg chamfer there: it fits inside r 11.5 which is less than the socket mouth radius 12.15 and the plug/socket mouth are flush with the boss top, so nothing mates at that corner.
Strength:
- [low] The key sits in a 15 mm deep hex socket and is gripped by a thumbscrew; bending at the plug/column step is the weak point, the chamfer above helps (also reduces stress). Thumbscrew wall: 1.4 mm between the insert pocket and the hex flat: acceptable, not better.

### yaw_switch_mount (turntable.py: yaw_switch_mount, printed per the PARTS note: wall face down, platform standing up)
Verdict: needs fix (orientation to verify first)
Printability:
- [high] As exported, the STL does not match the "wall face down" note. Measured on cad/out/stl/yaw_switch_mount.stl: only 2.3 mm2 touches z 0 (a sliver), there is a 703 mm2 flat downward face at z 20 (the 24 mm span platform underside, flagged in the scan) and a tall 4 mm slab that leans 25 deg (the platform is rotated YS_DEG + 90 = 335 deg about Z relative to the plate). The render shows the same: the part would stand on its edge with big overhangs. Check the rotation (0, 1, 0, -90): by the maths it turns the wall face (+X) up and the outer face down, which should leave the 7 mm plate flat on the bed, so this may just be a stale STL or a bad rotation applied after the 335 deg skew. Re-export and re-check that the bed contact is the plate face (about 24 x 36 mm).
- [med] If printed plate-flat: the platform becomes a 4 mm thick wall standing 30 mm tall at 25 deg to the plate edge, which is fine, but the two M3 slots (3.4 wide) and the nut slots (5.9 x 11.9 x 2.6, open on the underside) then have horizontal axes: the 5.9 wide flat nut slot ceiling is under the 10 mm bridge limit, OK. The two insert holes (d4.0, 6.5 deep) open onto the bed if wall-face-down: the elephant foot narrows the mouth, so add a 0.5 mm lead-in chamfer at the mouth (the inserts go in from that face).
- [low] The 3.4 mm slot and 5.9 mm nut slot would be easiest with a flat or diamond top; a nut slot ceiling of 5.9 is within the bridge limit anyway.
- Inside corners (13 edges, 118 mm; longest 17 mm at the platform/plate junction at (-12,-2,20)): 4 mm 45 deg gusset/chamfer where the 4 mm platform meets the 7 mm plate (nothing mates there: the switch sits on the platform top, 24 mm from the junction), and 1.5 mm on the web/plate corners. The slot edges and the switch seat must stay sharp.
Strength:
- [med] If printed plate-flat, the platform stands as a cantilevered wall: the roller push bends it so the tension runs along z (across layers). The switch force is a few N: 6FL/(bt^2) about 2 MPa, well under the across-layer strength, so only a 4 mm gusset at the root is needed.
- [low] Two M3 inserts in a 7 mm plate: OK. The wall side is the countersunk 0.75 mm seat (see yaw_housing).

## Top fixes for this group
1. platter_hub_gear: add a 45 deg skirt under the hub flange and screw bosses (r 20 at z 15 to r 28.5 at z 23); it needs supports otherwise and the flange peels across layers.
2. socket_boss: make the flange flush with the socket mouth (flange 4.5 -> 7 thick) so it prints on the bed; the current 13.5 mm ledge floats 2.5 mm above the bed (and the counterbore floor goes 1.3 -> 3.8 mm).
3. yaw_switch_mount: re-export and verify the print orientation (the STL touches the bed with 2.3 mm2); then add a 4 mm gusset at the platform root.
4. yaw_housing: locally thicken the yoke-arm walls (~4 mm over the boss patches, d12 bosses) and add the 3 mm deck-to-wall chamfers on the long walls.
5. yaw_housing: add inside pads (d9 x 2) at the two switch-bracket countersinks (only 0.75 mm of wall remains).
6. holder_hex_key: teardrop the d4.0 insert hole and the d3.4 screw hole; 1.5 mm chamfer at the column/plug step; 0.8 mm hex lead-in.
7. platter discs (both): 0.3 mm chamfer on the bore and screw holes at the bed face (elephant foot against 0.15 mm radial clearance); check the prime tower placement for the 250 mm disc.
8. yaw_pinion: round or widen the nut slot (1.1 mm wall at the corners) and teardrop the grub hole.
9. platter_hub_gear: 3 mm chamfers at web/hub and web/rim, 0.5 mm lead-in at the bearing seat mouth, 45 deg underside on the fin's flat wall step.
10. platter_disc_250: consider disc_t 6 or underside ribs if heavy objects go near the rim.

## Unsure
- The yaw_switch_mount STL orientation: the bed contact (2.3 mm2) contradicts the PARTS note and the maths of the rotation, so I could not tell whether the rotation or the STL is wrong. Verify in the slicer.
- platter_hub_gear overhang sizes: the scanner skips this part (5536 edges) so the flange skirt and fin items are judged from the source and the render; the dimensions (flange d56 vs hub d40, rim height 8) are exact from params but the red regions in the render are depth-sorted by matplotlib.
- socket_boss: the PARTS note says "flange down" yet the STL shows the flange at z 2.5-7 above the mouth ring; I trust the STL and source (flange at disc_t above the floor), but check the real export.
- yaw_housing wall strength: I don't know the yoke-arm moment from the camera, so [med] is a judgement.
- The bayonet-zone items (entry elephant foot on socket_boss and holder plug) may already be covered by the bayonet coupon results.


## Wave 2: form, function, collisions (10 Dec 2026)

Reviewed from turntable.py, pitch.py (`_arm`, `axis_z`), rig.py, check_sweep.py, clash.txt, params.csv, assembly.md, bom.md, and the yaw_switch_mount STL (numpy). Numbers below are abs z (deck top = 0, hub gear bottom = yaw_gap 1.6) unless stated. Key derived numbers: centre distance 56.35 (1.5 x 75/2 + 0.1), pinion tip r 12.75, hub gear tip r 46.5 / root r 43.1 / rim inside r 40.1, hub top (disc underside) z 27.6, pitch axis z 101.6.

What the existing checks do NOT cover (and I looked at): clash.txt is static at yaw 0 with no screws, nuts, washers or cables; the sweep rotates a stand-in 250 x 11 cylinder (no holder, no object) and is blind to yaw, which only matters for the fin/pinion/switch (all checked by hand below). The 250 disc swings clear: its edge (r 125) stays inside the arm legs (x >= 133) at any yaw and pitch, and the legs/beam are rigidly tied to the disc via the housing, so only the fixed parts matter, and the sweep covers those.

### yaw_housing
Verdict: needs fix (assembly, not geometry)
- [high] Motor screw heads collide with the hub gear and cannot be reached once the hub is on. The 4 motor screws go in from the TOP of the deck (heads on the deck, motor tapped holes underneath). The two inner screws sit at (+-15.5, -40.85), r = 43.7 from the yaw axis, i.e. directly under the 60T rim (rim r 40.1 to 46.5, z 1.6 to 9.6). Gap deck to gear = yaw_gap = 1.6 mm; an M3 socket cap head is 3.0 high (button head 1.65), so it fouls by 1.4 mm (0.05 for a button head). The rim is solid above the head for all hub angles, so a driver cannot reach it: assembly.md step 8 ("slide the motor along its slots until the gears mesh, tighten the 4 screws") cannot be done. A diamond-oriented motor would fix access but the 59.8 mm diagonal does not fit the 51.2 mm inside width. Fix: (a) yaw_gap 1.6 -> 3.2 (two M8 washers under the lower 608, one param) and button-head (ISO 7380) motor screws with M3 washers; (b) change the procedure: print a small mesh jig (a bar with an 8.3 hole on the axle and a 22.3 hole on the motor boss, 56.35 apart), set the motor with the hub OFF, tighten all four, remove the jig, then fit the hub. The 2 mm slots then only serve to place the motor, not to adjust it after the fact. State this in assembly.md.
- [med] assembly.md order is impossible as written: step 5 puts the pinion on the shaft and step 6 then fixes the motor under the deck, but the deck opening (23 wide x 25 long) is smaller than the pinion's 25.5 tip diameter. Motor first (screws loose), pinion onto the shaft from above. The line "leave about 1 mm between the pinion and the motor face" is wrong too: the pinion must sit with its bottom level with the hub gear's bottom (z = yaw_gap above the deck, so use the spare M8 washer as the feeler) or the herringbone halves do not line up.
- [med] BOM/assembly say M3x10 for the motor but params.csv notes M3x8 "gives 4 mm thread". Deck 4 + 6 mm leaves ~1.5 mm more than a NEMA17's usual 4-4.5 mm thread depth, so the screws bottom before they clamp. Use M3x8 (or M3x10 with 2 mm of washers). Add M3 washers anyway: the head (d5.5) over a 3.4 wide x 5.4 long slot only bears on 1 mm strips.
- [med] Cable exit: the only provision is the 16 x 12 notch in the -Y wall, 150 mm below the pitch axis. At the notch the cable travels along a swing arc of about 400 mm (r ~172, 135 deg, -45..+90), and at pitch +90 the exit is ~260 mm above the base board while the e-box is at y -150. Nothing retains the cable (no tie slot, no strain relief) and the motor cable, and the hall/KW11 wires, will be pulled at the connector. Add two 3 x 1.5 tie-wrap slots either side of the notch and a drag loop of >= 450 mm, or better route the bundle up the cradle arm and let it twist/flex near the pitch axis. Note the KW11 on the -X wall has no wire path into the housing at all: add a 2.5 mm tie-wrap hole in the wall next to the plate.
- [low] Arm joint is located only by two clearance holes (3.4 for M3) per side, so the housing can roll about X by about +-0.4 deg relative to the arms (2 x 0.2 mm over 30 mm). It only shifts the platter plane against the pitch scale, and calibrating pitch absorbs it; a 1 mm pin/pocket pair on the pad would remove it if repeatability between rebuilds matters.
- [info] Arm screws: M3x14 through boss (6) + wall (2.4) leaves 5.6 into the 6 deep insert: good. Heads at the boss tips are reachable from the open bottom (motor is 10 mm away at y -25). Motor side clearance is 4.45 in X but only 2.0 in Y at the back wall, 1.0 at the slot's extreme: OK.
- [info] Housing standing alone for yaw-only: 56 mm wide base against a 140 platter is fine while the object is on the axis.

### yaw_pinion
Verdict: minor
- [med] The grub is too short. D flat plane is at x = 2.2; nut slot x 4.6..7.3. A headless M3x4 flush with the nut's outer face (x ~7) has its tip at x ~3, never reaching the flat; pushed on until the tip touches the flat (x 2.2) its end is at x 6.2 with only about 1.6 mm of thread in the nut. BOM line "M3x4 grub" -> M3x6 (tip reaches the flat with 3+ mm of thread in the nut).
- [low] M3 nut across corners 6.35 vs slot 5.9 wide: it only goes in corners up/down, and the 6.45 deep slot leaves the nut 0.2 mm off the grub axis. Harmless, but say "corners up" in assembly.md.
- [info] 15T/60T, module 1.5, face 8, 20 deg, 25 deg herringbone: tooth count fine (virtual teeth ~20 at 25 deg helix), overlap OK. Mesh adjustment is 2 mm of slot (+-1 mm); backlash 0.2 + 0.1 extra centre distance. Pinion tips at r 43.6 pass 1.5 mm under the fin wall (z 11.1): OK. Pinion collar (r 9 at y -56.35) comes to r 47.35 from the hub axis; its underside (z 9.6) is flush with the rim top (z 9.6), so there is only 0.85 mm radial clearance.

### platter_hub_gear
Verdict: minor
- [med] Axial retention: the 608s are held up only by the 22.25 seat friction (0.25 mm diametral clearance). Gravity keeps the hub on the lip at every pitch from -45 to +90 (the axis never points below horizontal), so it works, but lifting the platter by hand pulls the hub off and leaves the bearings on the axle. Add a drop of retaining compound or a 0.1 mm tighter seat if the coupon allows; do not rely on the lip for lift.
- [med] Bearing span: the two 608s are stacked (7 mm centres) under a platter whose object sits ~70-110 mm above them. 608 radial play (10-20 um) becomes a rock of ~0.1 deg at the object (0.2-0.3 mm at the wing tip) when the pinion's tooth force or a +90 pitch load toggles it. Put a 9-10 mm spacer on the axle (or printed sleeve) between the bearings: seat the lower bearing at z 0..7 and the upper at z 19..26, lip at the top as now. It also gives a preload place. Optional, but it is the cheapest stiffness available.
- [med] The M8 head sits in a 17 mm recess, 12 mm deep. A 13 mm socket (typical OD 17-19) will not fit and a spanner cannot enter. Use an M8 socket-cap screw (head d13, 6 mm key) and hold the nyloc from underneath with a spanner; change `vitamins()` and the BOM accordingly. The axle length is right: M8x45 leaves 5 mm spare through washer, deck, 10 mm boss and nyloc.
- [info] Fin and lobe geometry is clear of the pinion collar (3 mm above the collar top) and the platform (platform z <= 16.2 under lobe z 19.6-23.1, platform inner edge r 52 vs lobe tip r 53). Magnet pocket sits between two windows with 13.9 mm between window edges: OK. Hub is 22-28 g of PETG; a 6-rib hollow hub would save ~15 g but does not matter.
- [info] Magnet face to the A3144 is 1.6 mm (gear bottom to deck): fine for a 6x3 N35.

### socket_boss
Verdict: minor
- [med] Zero clamp tolerance: spigot bottom rests on the hub top and flange underside is at exactly disc_t (4.0) above it. Disc 3.9 mm leaves the disc loose and rattling; 4.1 mm stops the flange clamping. Move the flange underside to disc_t - 0.2 (3.8); the spigot still seats on the hub, the screws clamp the disc.
- [med] Screw length: wave 1's fix (flange 4.5 -> 7, counterbore floor 1.3 -> 3.8) leaves M3x10 only about 2.2 mm in the hub insert (floor 7.8 above hub top, disc 4 + flange 3.8). Today: floor 5.3, tip 4.7 into the insert. If wave 1's fix is taken, specify M3x12 (4.2 mm engagement, still inside the 6 mm insert) and update the BOM/assembly (disc 3x M3x12).
- [info] Bayonet floor at hub top + 2 matches holder_hex_key's z0. Screws at r 24 sit 3.25 mm outside the spigot (r 17.5): OK.

### platter_disc
Verdict: OK
- Keyed holes 90/198/330 give gaps 108/132/120: all different, so no rotation and no flip puts the three holes on the three inserts; the 12 deg offset (5 mm at r 24) cannot be forced. Notch at +Y matches the hub's 90 deg boss and the arrow, as designed. The disc clears the hub's flange (r 28) and the screws.
- [med] The switch bracket and fin lie under the disc (see yaw_switch_mount): the disc underside (z 27.6) is only 1.1 mm over the KW11 body top (26.5). Nothing in the disc itself needs to change; fix the switch side.
- [low] 140 disc over the housing: the 4 mm disc is only supported by the 56 mm flange; a heavy object off-centre will tilt it before it breaks. Fine for a toucan wing.

### platter_inlay
Verdict: OK

### platter_disc_250
Verdict: minor
- [low] Collision check: disc edge r 125 vs arm legs at x = 133 leaves 8 mm at any yaw and pitch (and the sweep, which uses an 11 thick cylinder, is clear). It also covers the KW11 and its screws: same 1.1 mm head-room problem as the 140 disc. The 97 mm cantilever beyond the 56 mm flange flexes under a heavy object (wave 1: disc_t 6 or ribs); a 2 mm drop at the rim is visible in a photogrammetry target at 250 mm, so consider it for the big platter only.

### platter_inlay_250
Verdict: OK

### holder_hex_key
Verdict: OK
- Plug floor (hub top + 2) matches the socket floor; column top at z 63.6; the key is retained by one thumbscrew 7 mm below the mouth and the hex floor; a 76 mm wing weighs a few grams, bending on the 15 mm socket is not an issue. At pitch +90 the holder points at the camera; nothing of it enters the cradle sweep (the sweep and the platter both rotate about the object centre at z 101.6, the holder is inside r 70 of it).
- No wave-1 fix breaks a fit here: the teardrops, the 0.8 mm hex lead-in and the 1.5 mm column chamfer are all inside r 11.5, clear of the 12.15 socket mouth.

### yaw_switch_mount
Verdict: needs fix
- [high] Print orientation settled (wave 1's open question). The STL is not stale and the rotation is not a typo: the intent "wall face down" is impossible for this geometry. I measured cad/out/stl/yaw_switch_mount.stl: x -16.1..16.1, y -17.1..17.1, z 0..36.8, zero area on z 0 (80 mm2 within 0.3 mm, all a skewed corner). The PARTS rotation (0,1,0,-90) maps assembly x to print z (x' = -z, z' = x), the assembly x range being -54.7 (platform outer corner) to -17.5 (platform inner corner), with the plate's wall face at x = -28 and its outer face at x = -35. The platform pokes 19.7 mm out past the plate's outside face and 10.5 mm in past its wall face, so neither plate face can lie on the bed: the lowest point is the platform's skewed (25 deg) outer corner, and the plate floats 20 mm above the bed. Correct orientation: rotate 180 deg about X, (1, 0, 0, 180), platform UPSIDE DOWN on the bed. Then the bed face is the switch seat (a 31.8 x 19.9 skewed pad, flat, about 630 mm2), the nut slots (cut up from the platform underside) open upward with no bridge, the 3.4 radial slots go straight through, and the 24 x 7 plate stands 28 mm up from the pad (wall load across layers is only a few N). The 2 insert holes (d4.0, 6.5 deep) become horizontal: teardrop them (point up, the original -z). Wave 1's "4 mm gusset at the platform root" is then a fillet at the plate base on the bed, worth doing (6 mm, both sides).
- [high] Screw heads collide with the platter. KW11 body top is z 26.5 (YS_ZB 16.2 + 10.3); disc underside is z 27.6 (hub top). The M3x16 go down through the switch from above (nuts below), so their heads stand 3.0 (cap) or 1.65 (low button) above 26.5, 1.9 / 0.55 into the disc, and the switch covers r 54-70 so the 140 disc is over it too (the 250 disc covers all of it). Even the nut-side swap does not help (nuts 2.4). Fix: lower the whole switch and the fin tip by 2.5 mm (YS_ZB 16.2 -> 13.7, FIN_Z0/FIN_Z1 -2.5; lobe z 17.1-20.6) AND shorten the pinion collar from 7 to 5 mm (top 16.6 -> 14.6, so the lowered lobe underside at 17.1 still clears it by 2.5); or, simpler, raise HUB_H 26 -> 29 (disc +3 mm; axis_z follows automatically) which gives 4.1 mm of head room with no other change. The latter also gives the motor-screw fix more room. Re-run the sweep after it (axis_z moves by 3 mm, base board by 3 mm).
- [med] The KW11 roller sits at r 50.5 at rest and the lobe pushes it to r 55.4 (4.9 mm of lever travel) while the body top is 1 mm clear of the lobe tip. KW11-3Z levers have about 3-4 mm of useful travel; the radial slots (+-3) can set it but the stated "just presses the roller" setting wants the lobe tip at r 52, not 53. Pull FIN_R2 to 52 (or move YS_RIN to 53). Low risk.
- [low] The platform reaches x = -17.5, over the housing deck by 10.5 mm, and the mount leaves no path for the switch's three wires: see the cable item under yaw_housing.

### Top fixes (wave 2)
1. yaw_housing: the two inner motor screws sit under the 60T rim (r 43.7, gap 1.6 vs 3.0 mm head) and cannot be tightened with the hub on; raise yaw_gap to 3.2, use button heads + M3x8, and set the motor with a mesh jig with the hub off; fix assembly.md steps 5-8 (motor before pinion; pinion bottom level with the hub gear).
2. yaw_switch_mount/platter: KW11 body top is 1.1 mm under the disc, so M3x16 heads cannot fit; raise HUB_H to 29 (or lower switch + fin by 2.5 and shorten the pinion collar).
3. yaw_switch_mount: print it upside down, (1,0,0,180); the current (0,1,0,-90) puts a skewed platform corner on the bed and "wall face down" is geometrically impossible.
4. yaw_housing: cable exit has no retention and is at the worst place on the swing (~400 mm of travel): tie slots, drag loop >= 450 mm or route up the arm; wire path for the KW11.
5. yaw_pinion: grub M3x4 cannot reach the D flat with thread to spare: use M3x6; hub: M8 socket-cap screw instead of a hex bolt in the 17 mm recess.
6. socket_boss: flange underside at 3.8 (disc_t - 0.2) so the screws clamp the disc; if wave 1's thick flange is used, disc screws become M3x12.
7. platter_hub_gear: spread the bearings (9-10 mm spacer, lip stays) and add retaining compound; it is the cheapest cure for platter rock at the object.
8. Fin tip FIN_R2 53 -> 52 so the KW11 lever is not driven past ~4 mm.

### Conflicts with wave 1
- yaw_pinion "widen collar d18 -> d20" would put the collar edge at r 46.35 from the hub axis, inside the rim tip radius 46.5, with the collar underside (z 9.6) flush with the rim top: the two touch. Use a rounded-corner/narrower nut slot (5.7 wide) instead, or keep d18 and accept 1.1 mm; do not widen.
- platter_hub_gear fin "or lower the wall to z 8": the pinion's tooth tips reach r 43.6 at z <= 9.6 abs (local 8) under the wall's r 39-44 section, so a wall at z 8 would sit on them (and on them with any mesh slot movement). Keep the 1.5 mm gap (z 9.5) and use the 45 deg underside option.
- socket_boss "flange 4.5 -> 7, floor 1.3 -> 3.8": fine for printing but shortens M3x10 engagement to ~2.2 mm in the insert; needs M3x12 (and the BOM line "M3x10: disc 3").
- yaw_housing "d12 bosses + 4 mm wall patch": check it stays 5 mm from the motor (boss y -25 +-6 vs motor face y -35.2 leaves 4.2 mm; fine) and that the cable tie slots above do not sit in the thickened area.
- yaw_switch_mount wave 1 "re-export": not enough, the rotation itself must change (see above). Its "2-insert mouth chamfer 0.5" still applies, but on a vertical plate face now (insert side), not the bed.
- yaw_pinion nut slot / yaw_housing wall pads / platter_hub_gear skirt (r 20 z 15 to r 28.5 z 23): checked, no conflict (skirt clears the fin wall, which fuses into it, and everything else on the hub).


## Wave 3 (fixes), 11 Dec 2026 (turntable.py only; no params.csv rows changed)

Status: all of turntable.py is rewritten and builds valid; `clash turntable`: **no clashes**. The two big
parts that the build needs `B.tight_zmin()` for (platter_disc/_inlay/_250, hub gear) take 15-40+ minutes each
to export with the new `tight_zmin` (distToShape on 1000+ faces), so a full `python tools/cad.py turntable` run
was not finished: housing, pinion, hub gear, socket_boss, hex key, switch mount, jig, platter_disc built and exported
valid; platter_inlay and the two 250 parts were not re-exported (see "needs the coordinator").

### Per part
- **yaw_housing** (print rot kept): deck/wall inside chamfer modelled as a lofted pocket, 3 mm on both long walls and the far
  end, 1.5 mm at the motor-side end wall (motor face is 2.0 away); the motor footprint (|x| < 21.15) is untouched. Yoke bosses d9 -> d12
  on a 4.0 mm wall patch (2.4 + 1.6, y -33..13, z -33..-11, both sides). All 4 yoke holes and the 2 switch-bracket holes are teardrops
  (up = print +Z). Switch-bracket countersinks: d10 x 2 inside pad, head seat moved 2 mm inwards (2.75 mm of material under the head, was 0.75).
  New: 2.5 mm KW11 wire hole (teardrop) in the -X wall at y -42, z -14; two 3 x 1.5 tie-wrap slots either side of the cable notch (x +-12.5, z -30).
  Left: 1.5 mm chamfer at boss bases (low, the d12 boss on the patch is stiff enough); 5 mm brim advice stays. Sharp edges left in `review` are the
  135 deg chamfer-to-deck edges (counted as concave by the scanner) and the bosses.
- **yaw_pinion**: grub hole teardrop; nut slot moved in to x 4.2..6.9 (corner wall 1.5 mm, was 1.1); 0.6 mm lead where the collar meets the gear top
  (1 mm would touch the hub rim tip at r 46.5). Gear z follows yaw_gap automatically (z 3.2): pinion bottom level with the hub gear bottom.
  Grub is M3x6 (BOM). Collar top 18.2 abs; the lobe underside still clears it by 1.35 mm.
- **platter_hub_gear** (HUB_H 29, gap 3.2): 45 deg skirt under the flange and bosses (r 20 at z 17.5 -> r 28.5 at z 26, hub-local); 3 mm 45 deg chamfers at
  web/hub and web/rim wall (kept off the 6 windows); 0.5 mm lead-in at the bearing seat mouth; fin wall beyond the rim now has a 45 deg underside
  (r 40 -> 44, z 9.5 -> 13.5) instead of a flat; FIN_R2 53 -> 52 (KW11 lever travel). Lip ring (bearing stop) stays flat and sharp on purpose.
  NOT done: the 9-10 mm bearing spacer. With a 14 mm bearing stack + spacer 9 + washer + 8 mm socket-cap head the hub would need ~36 mm (HUB_H 29 gives 4.2 mm
  head room above the top washer today); recommend retaining compound on the 608 seats instead. Fin lobe slope left at 45.
- **yaw_switch_mount** (print rot (1,0,0,180) kept): both insert holes are teardrops with a 0.5 mm lead-in cone at the mouth; 6 mm 45 deg root fillets
  (wedges) on both plate faces under the platform, trimmed so the nut slots and screw slots stay open; `YS_ZB` 16.2 -> 17.8 (the switch and fin must follow the
  1.6 mm that yaw_gap grew, otherwise the roller is 1.6 below the fin); KW11 top now 28.1, disc underside 32.2: **4.1 mm head room**.
  Bed contact 549 mm2 (was 0/LOW). Remaining small roofs (<= 7.5 mm span, 50 mm2) are the nut slots' 45 deg lead edges.
- **socket_boss** (print rot kept): flange now 4.0..11.0 (SB_FL_T 7.0, flush with the socket mouth, so it sits flat on the bed: bed contact 2014 mm2);
  spigot lifted 0.2 (SB_LIFT) so the flange, not the spigot, clamps the disc; socket floor/bayonet z unchanged (abs +2.0). Counterbore floor 7.8 -> 3.8 mm under the
  head. Left: the 24 mm socket-floor bridge (2 mm, existing wave 1 [med], print with slow bridges); underside spigot/flange corner stays sharp (mates the disc hole).
- **platter_disc / _250**: 0.3 mm lead-ins (faceted frusta) on the bore and the 3 screw holes at the bed face; label text 4 -> 5 mm. Not done: disc_t 6 / ribs for the 250
  (shared param, Rob's call), the notch apex radius (low), slicer notes (prime tower placement) are advice only.
- **platter_inlay / _250**: unchanged except the label size.
- **holder_hex_key**: both thumbscrew holes teardrops; hex socket through `B.hex_pocket` with 0.8 mm 45 deg lead-in (6 edges); 1.5 mm chamfer at the column/plug step.
- **yaw_mesh_jig** (NEW, in PARTS, 14 x 71.5 x 3, flat, no rotation): 8.3 hole on the axle bolt, 5.2 hole on the motor SHAFT at 56.35 mm. **Deviation from the review text:**
  the review says a 22.3 hole on the motor boss, but the 22 mm boss is 2 mm *below* the deck top inside the 23 slot, so a flat jig cannot reach it; the shaft locates equally well.
- vitamins: lower washer stack now `yaw_gap` thick (3.2); CLASH_SKIP has the jig's pairs.

### Other modules / docs
- holders.py / pitch.py: nothing moved (plug z0 = disc_z + 2.0, axis_z follows HUB_H). The socket flange top is now at disc_z + 11 (was + 8.5): check any holder
  that sits on the platter within r 29.5 (clash run says none).
- assembly.md: motor first (screws loose), jig on deck (M8 bolt fitted without washers), tighten 4 motor screws, remove jig, add washers (2 x 1.6 = the feeler), hub, then pinion from above with
  its bottom level with the hub gear (use a washer as the feeler); grub nut corners up. BOM: motor screws M3x8 button head + M3 washers, M3x6 grub, disc screws M3x12 (3) in the socket boss,
  KW11 bracket screws +2 mm (wall pad), M8 socket-cap screw. parts.csv: add yaw_mesh_jig.
- lib/body.py `tight_zmin` is the reason the disc/hub exports take 15-40 min per part: needs a cheaper version (e.g. only the lowest planar faces).
