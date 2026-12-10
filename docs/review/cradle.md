# Review: cradle + polariser group (10 Dec 2026)

Modules: `cad/scripts/parts/cradle.py`, `cad/scripts/parts/polariser.py`. 13 parts.
Evidence used: the renders, `docs/print-review.md`, the module source, the STL meshes (slices and ray
casts, read-only), `cad/out/plates/*.gcode.3mf` project settings (supports OFF, no brim on all three
cradle plates), `cad/phones/pixel_8a.json`, `camera.py` (clamp and knob dimensions).

Conventions: "orig" = the part's CAD frame (z up in service). "Print" = print frame (bed z 0).

## Findings that matter most (read these first)

1. **cradle_spine does not sit on the bed as printed.** Printed on its side, only the 38 mm dovetail end
   face (x 54..89 of 289.6 mm) touches the bed. The other ~250 mm of the spine floats 9 mm up with nothing
   under it (checked: bed vertices only at x 54..89), and the plate has supports OFF. It needs a new
   print orientation (spine top face down), and that orientation needs exactly the 45 degree
   chamfer Rob asked for under the Arca plate.
2. **The printed flexure has 0.2 mm slits, not 2.2 mm.** `_flexure()` puts the strip centre lines
   `SP_PITCH/2` = 2.0 mm apart but the strips are `SP_T` = 1.8 mm thick. A ray cast through the STL gives
   strips at [-4.56,-2.76], [-2.56,-0.76], [-0.56,1.24] ... so every gap is 0.2 mm. Slicer perimeters will
   weld those shut and the "spring" is a near-solid 16 x 20 x 5.6 mm block. (The comment says "strip to
   strip" 4.0; the code gives 2.0.)
3. **Even with open slits, the flexure strips bend across the layers.** "On its side (back lip down)"
   makes each strip a vertical wall 20 mm tall, so its bending stress runs along Z (layer peel). Computed
   (same formulas as `flexure_rate`): 3.0 N and about 10 MPa with the phone in, 6.9 N and about 23 MPa at
   full thumb pull. 23 MPa across layers is at or above what PETG layer bonds survive, and it is cyclic.
4. **pol_arm_bar_uni floats 1.8 mm above the bed.** Printed front face down, the index finger
   (protrudes 1.8 mm in front of the face) is the only bed contact (bed vertices: x -26..-25, y -18..-15.6).
   The whole ring housing and tongue (765 mm2) starts in mid air.
5. **Spring jaw thumb pull goes through two 2 x 7 mm columns** (USB slot removes the rest of the end wall).

---

### cradle_spine (cradle.py: cradle_spine, printed on its side, slot sideways, as the PARTS note says)
Verdict: needs fix
Printability:
- [high] Spine floats in air. Print frame: dovetail occupies y 2..12 and only x 54..89 touches the bed; the
  spine (y -12..2, z 9..31, x -145..145) is a 14 mm wide flat ceiling at z 9.0 over 250 mm
  ("4041 mm2, span 15.0 at z 9.0" in print-review). The PARTS note says "no supports"; the gcode plate has
  supports off. Proposed fix: change the print rotation to `(1, 0, 0, 180)` (spine top face, the jaw seat,
  on the bed; Arca plate pointing up). Footprint 289.6 x 22 on the bed (diagonal placement needed
  as today: (289.6+40)/sqrt2 = 233 mm fits the 256 bed, use the back-left to front-right diagonal to keep the
  18 x 28 mm corner clear), height 24 mm. Then:
  - The T-slot: 3 mm skin with the 4.6 slot at the bed, then the 7.6 x 3.6 channel with a 7.6 mm flat roof
    (a bridge under the 10 mm limit). Fine, no supports.
  - The 1/4"-20 clearance hole d6.6 becomes vertical (today it is a flat-topped horizontal hole). Good.
  - The lens-centre V notches (1.0 x 0.6 mm) become vertical slits on the side faces. Fine.
  - The Arca plate (40 along Y) overhangs the 22 mm spine by 9 mm on each side. That 9 mm flat cantilever
    is the print risk of this orientation, and the chamfer below removes it.
- [high] Add the inside-corner chamfer between the Arca plate and the spine underside (Rob's item).
  Sizes, per side, 45 degrees:
  - Along the two long sides (plate end faces at y = +/-20 against the spine faces at y = +/-11): the full
    overhang is 9 mm. Use **8 x 8 mm** (leaves a 1 mm land at the plate's end face so the chamfer does not
    run out to a knife edge; 9 x 9 is the geometric maximum). Run it along the plate's full width
    (x = xm +/- 16.75, i.e. the straight part of the plate) and mitre it into the end chamfers.
    The chamfer sits above the plate top (orig z zc+10 to zc+18), so nothing mates there: the clamp body
    stops at zc, the jaws' lips are at |y| <= 7.1 and start at zs+15.5.
  - Across the two short sides (plate X-end faces at x = +/-16.75 against the spine underside): only
    **2.5 mm** is available. The clamp's fixed/moving jaws rise to zc+6.5 (bevel 4.5 + JAW_EXTRA 2.0)
    with their inner face at x = 16.9, and the spine underside is at zc+10; a 3 mm chamfer would leave
    0.65 mm over the jaw top, 2.5 mm leaves about 1.1 mm.
  - Do not chamfer or touch the dovetail flanks (4.5 mm bevels and the 33.5 mm straight part): the Arca clamp
    grips them. Must stay as they are.
- [low] In the new orientation the 45 degree bevels of the Arca plate (orig z 0..4.5) become a 45 degree
  overhang (the limit) on the clamp-gripping surface; expect a slightly rougher flank than the vertical one
  you get today. 0.15 mm clearance per side is in the clamp (`c = 0.15`), so check the first print with the
  `arca_plate_test`. If the finish is a problem, keep today's orientation and print with tree supports
  (about 270 x 14 mm at 9 mm high, interface only) instead.
- [low] `SOFTEN["cradle_spine"] = {"r_v": 1.0, "r_top": 2.0}`: after the flip, `r_top` becomes a 2.0 mm round
  on the bed-face edges (first layers). Use 0.4 mm chamfer there instead. (I could not see which edges
  `r_top` selects on the plate; see "unsure".)
- [low] Channel and slot corners along the full length (290 mm sharp edges listed): leave sharp. They run
  parallel to the bending stress and the M4 nut slides in the channel.
Strength:
- Beam: loads are small (phone about 0.2 kg on up to 130 mm overhang, bending about 0.3 MPa in the 22 x 14
  section). Stress is along X, in the layer plane in both orientations. Fine.
- The 3 mm skin under the jaw base is clamped in compression between the nut (1.5 mm ledges each side of the
  slot) and the jaw base: fine, about 5 MPa at 100 N.
- The chamfers above matter for crack resistance at the plate/spine joint when someone drops or levers the
  cradle, and they remove the cantilever overhang in the new print.

### cradle_jaw (cradle.py: cradle_jaw, printed end wall down, `(0, 1, 0, -90)`)
Verdict: minor
Printability:
- [med] Bed contact is only the 2 mm front lip rib (45 mm long) and the 1.5 mm ledge fin (the back lip
  starts 0.5 mm higher, since `LIP_BACK` 2.5 < `LIP_FRONT` 3.0), roughly 100 mm2. It carries a 7.5 x 22 x 34 mm
  tower plus the 45 x 14 mm wall. The plate has no brim. Proposed: 6-8 mm brim in the slicer, or set
  `LIP_BACK = LIP_FRONT` so both ribs touch the bed.
- [med] The M4 hole (d4.5, axis horizontal as printed, at print (19, 0, 24)) is round-topped. Teardrop it,
  point up (+z as printed). The M4 bolt must pass freely, so the sag matters.
- [low] The wall underside bridges 9.5 mm between the lip ribs (bare phone): OK. The 4 mm side wings of the
  spine-wide base (22 vs 14 mm wall) overhang 4 mm: OK.
- [low] The tongue (2.5 x 4.3) is a vertical rib on the tower face: prints fine.
Strength:
- [med] Inside corner where the wall's outer face meets the base top (knob seat): sharp, and it is the root
  of the cantilever. A 30 N shove on the wall tip (37.5 mm above the base) is about 30 MPa at that root (4 mm
  thick, 14 mm wide, in-plane). Proposed: **3 mm 45 degree chamfer** on that corner (the 26 mm knob sits at
  x = xw1 + 17, its edge is 4 mm from the wall face, so 3 mm is the most that clears it).
- [low] Inside corner of the wall's inner face and the ledge (phone's bottom end corner sits there; modelled
  corner radius 9): a 3 mm chamfer fits under that radius. Lip-to-wall corners (phone edge radius 2.5): 1.0 mm.
  Do not enlarge the phone-side corners beyond that; the phone seats there.
- Layer direction: wall bends in the layer plane (the wall prints flat). Good. The base block clamps along its
  7.5 mm thickness (in plane). Good.

### cradle_jaw_spring (cradle.py: cradle_jaw_spring, printed on its side, back lip down, `(1, 0, 0, -90)`)
Verdict: redesign
Printability:
- [high] Flexure slits are 0.2 mm (see top). Strips at 2.0 mm centres with `SP_T` 1.8 fuse in the slicer.
  Proposed: put the strip centres `SP_PITCH` apart (use `x = xj - k*SP_PITCH`, and make the anchor offset
  `xa` use the same pitch) with `SP_PITCH` 3.6 to 4.0 for a 1.8-2.2 mm slit. With 8 strips that makes the
  flexure 29-32 mm long instead of 16; check it against `SPINE_SPARE` and the spine length. If the length
  is a problem, drop to 6 strips and thin the stiffness math (rate goes from 0.99 to 1.32 N/mm).
- [high] Layer direction (strength section below): the strips need to bend in the layer plane. Printing on
  the side puts the strip length along Z. Two ways out:
  - (a) Print upright (orig z up, as in service). The strips become 5.6 mm tall in-plane walls and bend in
    the layer plane. Cost: the 2.5 mm tongues hang below the base underside, so the 22 mm wide base and the
    flexure (which starts at zst + 0.4, i.e. 2.9 mm above the tongue bottom) need small supports (3 mm high,
    under the base blocks and the zigzag), and the 13 x 22 thumb tab becomes a 12 mm flat cantilever at the
    top (use a 45 degree underside brace on the tab). Doable, not pretty.
  - (b) Keep the side print but re-draw the flexure as a zigzag in the X-Z plane (strips along Z, bending in
    X, extruded in Y). Stress is then along the layers. Needs the flexure to rise above the base height.
  Rob/the model owner picks one; (a) is the smaller change.
- [med] Thumb tab (13 x 22 x 6 at the wall top) is fine in the side print (in-plane). In the upright option
  it needs the brace noted above.
- [med] USB-C slot bottom corners (2 sharp inside corners, 4 mm wall): add 2 mm radius or a 2 mm chamfer.
  The slot leaves two 2 mm columns (lip thickness) plus the 3 mm lips beside the wall, 7 mm deep in X in total.
- [low] M4 hole in the anchor (d4.5, horizontal as printed, at print (-16, -19, 11)): teardrop, point up.
- [low] No bed brim; the strips stand 20 mm tall in the side print (4 perimeters, 1.8 mm): add a brim or a
  1-layer connecting skirt tab if they wobble.
Strength:
- [high] Flexure strips peel the layers (printed on the side the strip length is vertical). From the module's own
  `flexure_rate`: k = 0.99 N/mm, 6.9 N and 23 MPa at the 7 mm full pull, about 3 N and 10 MPa with the phone in
  (sustained, so creep). Across layers PETG is about 20 MPa at best. Expect cracks at the strip roots.
- [med] Inside corners where each strip meets its U-turn connector: the polyline offset gives sharp inside
  corners at the slit ends, exactly where the strip bending moment is max (F*l/2). Round the slit ends
  (full radius = half the slit, about 1.0 mm) once the slit is opened up; it barely changes the rate.
- [med] Thumb pull load goes through the two lip columns: 20 N pull at about 30 mm gives about 18 MPa in the
  7 x 2 mm columns (in-plane in the side print). Acceptable; do not shrink them. Chamfer 4 mm where the tab
  underside meets the wall's outer face (finger room is fine, the flexure is 30 mm below).
- Wall/base inside corner on the outer face: same 3 mm chamfer as cradle_jaw, but here it carries the flexure
  force rather than the phone force; the knob/anchor are 4 mm further away, so 3 mm is also the limit.

### pol_clip (cradle.py: pol_clip, printed on its side, C profile on the bed, `(0, 1, 0, -90)`)
Verdict: minor
Printability:
- [med] The ring housing bore d26.3 is horizontal as printed with a round top ("1 flat-topped hole d26.3").
  The ring (OD 26.0) has only 0.15 mm radial clearance, so a sagging apex (0.3-0.5 mm) can bind it. Proposed:
  truncated teardrop. Pointed 45 degree roof, cut flat 1.5 mm above the circle: the flat top is then 7.9 mm wide
  (a bridge under 10 mm) and the notch is only 1.5 mm above the ring. Same for the d30 retainer-relief
  bore behind the arm (in the cased clip that bore is also listed).
- [low] Index finger (2 x 2.5 mm triangle prism) protrudes about 2.3 mm from the arm front face at mid-height;
  tiny, prints without support (the render draws it detached because of depth sorting).
- [low] The 14.5 mm "roof" at z 1.2 is the round end of the arm resting on the bed edge: no issue.
Strength:
- [med] Inside corners where the bridge underside meets the arm (via the 6 mm pad) and where the bridge meets the
  front drop: sharp. These are the spring hinges of the C (stress in plane, good). Proposed 1.5-2 mm 45 degree
  chamfer on both (the modelled phone edge radius is 2.5 mm; a real case edge may be tighter, so test fit).
- C spring: 0.6 mm interference over a 3 mm bridge: low stress, fine.
- Ring wall around the bore: (30 - 26.3)/2 = 1.85 mm, above the 1.2 mm rule. OK.

### pol_ring (cradle.py: pol_ring, printed flange up at present, `(1, 0, 0, -90)`; the note says "flange down")
Verdict: minor
Printability:
- [med] The note says flange down but the rotation puts the knurled flange on top (confirmed on the STL: bed
  contact radius 11.5..12.7 = the 26 mm body; top radius 8.4..16.0 = flange). The flange underside is a 3 mm
  flat overhang ring (31.8 mm "span"; fine up to 10) and the angle scale prints on the top surface, not "on the
  bed" as the module comment intends. Proposed: use `(1, 0, 0, 90)` so the flange is on the bed. Then no
  overhang at all, the 22.4 film pocket opens upward, the 17 aperture step is a floor not a ceiling, and the
  0.41 mm tick grooves are bed-face features.
- [low] 0.41 mm deep, 0.8 mm wide ticks are about 2 layers deep: legible; do not go shallower.
- [low] Add a 0.5 mm lead-in chamfer on the mouth of the 22.4 film pocket (film and retainer enter there).
Strength:
- Ring body wall (26.0 - 22.4)/2 = 1.8 mm with a press-fit retainer (0.1 mm interference): hoop stress is low, OK.
- Inside corner flange/body: sharp (82 mm). Not worth a chamfer; it mates the clip bore edge. Must stay sharp.

### pol_retainer (cradle.py: pol_retainer, printed flange up at present, `(1, 0, 0, 90)`; note says "flange down")
Verdict: minor
Printability:
- [med] Same orientation mismatch: flange is on top (bed contact radius 9.9..10.9, top out to 14.3). Proposed
  `(1, 0, 0, -90)` for flange down. The 3.25 mm flange overhang disappears.
- [med] Flange is only 0.8 mm thick (y_in+0.2 .. y_in+1.0), below the 1.2 mm wall rule. It is what holds the
  ring in; two thin perimeters will bend or tear on removal. Proposed 1.2 mm. In `pol_clip` the relief behind
  the arm is 2.8 mm deep so there is room; in the universal arm `Y_IN_OFF` (1.0 mm to the jaw face) needs to go
  to 1.4 mm.
- [low] Press-fit end: add a 0.5 mm lead-in chamfer on the body end that enters the ring.
Strength:
- Hoop stress of the 0.1 mm press fit in the ring: low. OK.

### cradle_jaw_cased (cradle.py: cradle_jaw via `_alt(P)`, printed end wall down, `(0, 1, 0, -90)`)
Verdict: needs fix
Printability:
- [med] The lip ribs are 15.5 + 0.6 = 16.1 mm apart (case 15.5 mm thick), so the wall underside bridges 16 mm
  (print-review: "814 mm2, span 22.0 at z 3.3" is the wall + wings area). Over 10 mm and sag-prone. Proposed:
  add a centre rib 2 mm wide x 3 mm tall under the wall (halves the bridge to 7 mm), or print the wall with a
  0.2 mm "bridge" first layer setting; the rib is the more reliable.
- [med] Same thin bed contact (front lip + ledge fin) for a 41 mm tower: brim, and `LIP_BACK = LIP_FRONT`.
- [med] M4 hole d4.5 teardrop (same as cradle_jaw).
Strength:
- Same corner chamfers as cradle_jaw: 3 mm wall/base outer corner; 3 mm ledge corner; 1.0 mm lips.
- Taller wall (82.8 x 0.6 + 1.5 = 51 mm): the root moment is 35% larger than the bare jaw, so the 3 mm
  chamfer is more important here. Still in-plane.

### cradle_jaw_spring_cased (cradle.py: cradle_jaw_spring via `_alt(P)`, printed on its side, `(1, 0, 0, -90)`)
Verdict: redesign
Same as cradle_jaw_spring: 0.2 mm slits, strips peel the layers. The numbers are identical (same flexure).
- [med] Wall is 51 mm tall, the thumb tab at the top is further from the base: bending of the columns under
  thumb pull is about 1.3 times the bare jaw (about 24 MPa at 20 N): keep the 2 mm columns, add the slot-corner
  radii and consider 2.5 mm lip thickness here.
- [med] The USB slot cut is 15.5 + 0.6 wide (16.1 mm), so only the lip columns remain beside it; the same
  column warning applies.
Everything else as cradle_jaw_spring.

### pol_clip_cased (cradle.py: pol_clip via `_alt(P)`, printed on its side, `(0, 1, 0, -90)`)
Verdict: minor
Printability:
- [med] Two horizontal round-topped bores: d26.3 (ring housing, 0.15 mm radial clearance) and d30.0 (retainer
  flange relief). Same truncated-teardrop fix as pol_clip: roof 45 degrees, flat 1.5 mm above the circle.
- [low] Arm is long (82.8 mm print length, 27.8 deep, 30 high): fits the bed with margin. It is a 4 mm thick
  plate standing 30 mm tall in the print; use a brim, since the C profile has only a thin bed footprint.
Strength:
- [med] Inside corners bridge/arm and bridge/front drop: 1.5-2 mm 45 degree chamfers, same as pol_clip.
- The long arm (about 55 mm free length) flexes in service only by the C spring action; in plane. OK.

### cradle_jaw_uni (cradle.py: cradle_jaw_uni, printed end wall down, `(0, 1, 0, -90)`)
Verdict: minor
Printability:
- [med] The wall plate (z 8..12 in print) sits on 8 mm tall fins (the leaf, the 1.5 mm ledge and the back lip)
  and bridges a 17 mm span (listed: "368 mm2, span 17.0 at z 8.3" and 156 mm2 span 9.0). Under the 20 mm "poor"
  line but over 10 mm. Proposed: one 2 mm rib under the wall at the middle of the gap (the leaf is already
  slanting under it; extend the back lip's rib or add a short stub from the ledge fin).
- [low] Bed contact is only the leaf band (2 mm wide, slanted), the ledge fin and a thin wall edge: add brim.
- [low] M4 hole d4.5 (horizontal, at print (16, 0, 29)): teardrop, point up. The two M3 insert holes d4.0
  (axis horizontal, at z 20 and 38) are round-topped but small: diamond/teardrop them for a cleaner heat-set.
- [low] Insert ligament: the inserts sit at the base mid-height (3.75 of 7.5 mm), leaving only 1.75 mm of
  material above and below an insert hole of d4.0. Marginal for heat-set (plastic displaced). Raise the base
  to 9 mm (`6.0 + LEDGE` becomes 7.5 + 1.5) if the insert pull-out test fails.
Strength:
- [med] The leaf is in-plane (it prints flat in its layers: confirmed on slices), good. Peak strain from
  `leaf_strain` is 1.48 % at a 12 mm thick phone, i.e. about 30 MPa sustained (E 2000 MPa): high for PETG
  creep. Proposed: lengthen the leaf free height or thin it to 1.6 mm; stress scales with `LEAF_T / h^2`.
- [med] Leaf root (inside corner at the ledge): sharp on both faces, and it is the peak-stress point.
  "Stays sharp so the spring is unchanged" is not required here: a 1.5 mm fillet on the outer face only
  (not the phone side; the phone's lower edge sits there) reduces the peak with almost no change in rate.
- [med] Wall/base outer corner and the knob side: 3 mm chamfer as cradle_jaw.
- Insert holes carry the polariser arm (2 x M3x10); the loads are a few grams. OK.

### cradle_jaw_spring_uni (cradle.py: cradle_jaw_spring_uni, printed on its side, `(1, 0, 0, -90)`)
Verdict: redesign
Same flexure and same flaws as cradle_jaw_spring (0.2 mm slits, layer peel, rounded slit ends needed). In
addition:
- [high] The universal leaf is an unsupported overhang in this orientation. With Y up, the 2 mm leaf (35 mm long,
  8 wide) is a ramp only about 10 degrees off horizontal (it rises 6.3 mm in Y over 35 mm in Z), rooted at the
  ledge at one end and free at the other. Its underside is the red wedge in the render (print-review: 252 mm2
  span 8.0, 200 mm2 span 8.5). It will sag or need supports under the leaf and its flare. Its bending stress
  does run along the layers (good), unlike the strips. Proposed: print this jaw end wall down like
  `cradle_jaw_uni` (leaf flat in its layers) once the flexure is redrawn so it also works in that orientation,
  or accept support under the leaf only (about 35 x 8 mm, 0 to 6 mm tall).
- [med] Leaf strain and root: same 1.48 % (about 30 MPa at 12 mm), and the same 1.5 mm root fillet on the outer
  face.
- [med] USB slot is tall (zp+14 up through the top): the end wall above is two 2 mm columns carrying the
  thumb tab; add 2 mm radii at the slot bottom corners.
- [low] The tall leaf walls need a brim.

### pol_arm_post_uni (polariser.py: pol_arm_post, printed on its side, X up, `(0, 1, 0, 90)`)
Verdict: OK
Printability:
- Prints as a 2D profile (Z-section) with the layers in the profile plane, 24 mm tall, no supports needed.
  The two Z slots (3.6 wide) bridge only 3.6 mm. The 6 "flat-topped" holes d3.6/d3.4 are the slot ends and the
  two M3 foot holes: they are under 3.5 mm, so only a hint of sag; use a diamond/teardrop on the 3.4 foot
  holes for a cleaner M3 (low).
- [low] Add a brim: 93 x 4 mm wall on edge, 24 mm tall.
Strength:
- [low] Inside corners where the foot top meets the upright front face: the bar tongue passes 1.5 mm above the
  foot at its lowest travel (tongue bottom zp+13 vs foot top zp+11.5), so use only a 1.0 mm chamfer there.
  The load is a few grams of ring; this is cosmetic.
- Foot holes: 2 x M3x10 through the 5 mm foot into 6 mm deep inserts leaves 5 mm engagement: fine.

### pol_arm_bar_uni (polariser.py: pol_arm_bar, printed front face down, nut groove up, `(1, 0, 0, 90)`)
Verdict: needs fix
Printability:
- [high] The index finger projects 1.8 mm in front of the bar's front face, which is the face that goes on the
  bed. Bed contact is only the finger tip (1.2 x 2.4 mm); the 765 mm2 housing and tongue start 1.8 mm in mid
  air ("765 mm2 span 36.8 at z 1.8"). Proposed: flip the print to groove face down, `(1, 0, 0, -90)`. The
  finger then points up from the top face (a 2.5 mm stub with a pointed tip: fine). The nut groove (5.9 wide,
  2.4 deep) opens to the bed with a flat 5.9 mm ceiling: fine. Everything else is flat, no supports.
- [low] If the front-down orientation is kept for the scale legibility, a 1.8 mm raft is needed under the
  whole bar instead.
Strength:
- [low] Inside corners where the tongue meets the housing disc (46 + 44 mm listed): 3 mm 45 degree chamfer
  both sides (tongue is 10 mm tall, disc 34 mm, plenty of room). The bar carries the ring weight only.
- Nut groove floor is 1.6 mm thick with a 3.6 mm slot, so the nut bears on 1 mm bands each side of the slot
  (about 11 mm2). Fine for finger-tight M3, in compression through layers. If anyone uses a wrench, widen the
  nut groove floor contact (narrow the slot to 3.4).
- Tongue walls beside the slot are 3.2 mm: above the 1.2 mm rule.

---

## Top fixes for this group

1. cradle_spine: change the print rotation to `(1, 0, 0, 180)` (top face down); today 250 of 290 mm floats 9 mm
   up with supports off.
2. cradle_spine: add 45 degree chamfers under the Arca plate: 8 mm on the two long sides (9 mm is the maximum),
   2.5 mm on the two short ends (clamp jaw top is 3.5 mm below the spine underside). Flanks untouched.
3. Spring jaws (x3: bare, cased, uni): open the flexure slits (strip pitch 3.6-4.0 mm, not 2.0 with 1.8 mm strips).
4. Spring jaws (x3): get the strip length into the layer plane (print upright, or redraw the zigzag in the X-Z
   plane); today the strips peel layers at about 23 MPa at full pull. Also fix the uni leaf orientation.
5. pol_arm_bar_uni: flip to `(1, 0, 0, -90)` so the index finger is not the only bed contact.
6. All jaws: 3 mm 45 degree chamfer where the end wall's outer face meets the base top (knob edge is 4 mm away);
   add brim and `LIP_BACK = LIP_FRONT` for bed contact.
7. pol_clip / pol_clip_cased: truncated teardrop for the d26.3 ring bore and the d30 relief; 1.5-2 mm chamfers
   on the bridge/arm and bridge/drop inside corners.
8. pol_ring + pol_retainer: flip both so the flange is on the bed (rotations are the opposite of the notes);
   retainer flange 0.8 to 1.2 mm.
9. cradle_jaw_cased and cradle_jaw_uni: bridge (16 and 17 mm) halved with a 2 mm rib under the wall.
10. Teardrop the M4 holes (d4.5, horizontal as printed) in all jaws, and the insert holes in the uni jaw.

## Unsure, and why

- **Spine soften rounds.** I could not see which edges `r_top: 2.0` selects (`lib/soften.py` not read). After the
  flip it could round the Arca flank/plate-end edges. The dovetail bevel edges must stay as they are. Please
  check the STL near the plate ends before changing the orientation.
- **Spring uni leaf ramp.** Reasoned from the source and the render (leaf profile in Y-Z, extruded in X, printed
  with Y up): I did not slice that STL to measure the unsupported length. Worth one look in the slicer preview.
- **Pitch intent.** The comment says strip to strip 4.0 mm; if a 2.0 mm pitch was deliberate, the strip
  thickness is wrong instead (it would have to be about 0.8-1.0 mm). I verified the slit width on the STL
  (0.2 mm); the fix direction is a judgement.
- **Phone edge radii for the clip chamfers** (1.5-2 mm) rely on the modelled 2.5 mm edge radius; the real
  Ott-box case may be tighter. Fit-test with a print first.
- **Film size.** `cad/parts.csv` says 20 mm film disc; code and `docs/assembly.md` use 22 mm (FILM_D 22.0).
  The 22.4 mm seat will rattle a 20 mm disc. Documentation mismatch, not a print fault.
- **Thumb pull and clamp forces** (20 N, 30 N, 100 N) are my assumptions, not measured.
- I did not check how the three cradle gcode plates orient the parts (only their settings: supports off, no brim).


---

## Wave 2: form, function, collisions

Method: read `cradle.py`, `polariser.py`, `camera.py` (arca_clamp, arca_jaw, knob_m4), `params.csv`,
`phones/pixel_8a_bare.json`; hand calculations (numbers below); connected-component check of the STLs
(numpy, read-only). Frame: cradle frame, `zp` = phone's lower long edge, `zs` = spine bottom, `zst` = spine top
= `zp - 1.5`. Default build = bare Pixel 8a, buttons edge UP, lens (estimated) 10.4 mm from the +X end and
13 mm from the top edge (z = zp + 59.7), so `mount_x` = +65.65 mm from the phone centre. All phone numbers
are the json `*_est` values (not measured). The model has `tilt_deg = 0` and `rig.py` places the cradle with
no tilt, so nothing below was checked at the intended 15 deg camera tilt (the clamp would tilt in
`camera.py`, the cradle would not).

### Findings that matter most (wave 2)

1. **pol_clip (the default part) contains a floating second body: the index finger.** STL connected components:
   2 (6212 + 144 triangles). With the bare 8a buttons-up the lens is only 13 mm below the phone's top edge, so
   the arm top is at lens z + 16, but `r0 = 16.5` puts the finger's pointed tip at lens z + 16.5 and its body at
   +17.3..+19.8 (0.5 mm clear of the arm in z, and it only overlaps the arm 0.5 mm in y anyway). Wave 1 saw the
   detached finger in the render and put it down to depth sorting: it is real. It will print as a loose speck in
   mid air. (The universal bar has an index tab that carries the finger; the cased clip is tall enough that the
   finger lands on the arm.)
2. **The spring jaw's thumb tab blocks the USB-C plug.** The tab (x xw1-12..xw1+1, z zt-6..zt = zp+37.6..43.6,
   full 22 mm wide) is only 1.3 mm above the port centre (zp + 36.35). The slot cut only goes through the wall
   (x xw1-1..xw1+5); beyond it the tab is intact. A USB-C plug is about 12 mm in the Z direction (the port's long
   axis is along the phone's width) and about 20 mm long: its body spans z zp+30..42 and x -76..-98, so it
   hits the tab underside by 4-5 mm and can't drop through the slot from above either. Same for the uni jaw
   (tab at zp+32.4..38.4, port at zp+32..40). Wave 1 only looked at the columns.
3. **BOM M4x16 is too long for the jaw bolts; it jacks instead of clamping.** Stack from the bolt-head seat: jaw
   base 7.5 + spine skin 3.0 + nut 3.2 = 13.7 mm. With 16 mm the tip ends at zst-8.5, 1.9 mm below the channel
   floor (zst-6.6), and the nut has only 0.4 mm to move (channel 3.6, nut 3.2). The tip hits the floor first
   and jacks the jaw up. M4x14 is the right length (tip flush with the nut), or deepen the channel to 6.0 and
   keep x16.
4. **The polariser clip has no X locator and only 0.7 mm of aperture margin.** The clip hooks over the top
   edge and can slide along it; the ring must be centred on a lens estimated to +-1 mm. Required film radius at
   1x about 7.8 mm (the repo's own figure) vs aperture radius 8.5: margin 0.7 mm. Fix below.
5. **The spring is still wrong after wave 1's pitch fix, for stress reasons** (below): an 8-strip, 1.8 mm zigzag
   gives 10 MPa sustained, 23 MPa at full pull. Numbers and a better layout below.

---

### cradle_spine
Verdict: needs fix (small things; the wave 1 flip stands)
- [high] BOM / channel depth: M4x16 does not fit (see finding 3). Change the BOM line to M4x14 for the two jaw
  bolts (carriage lock stays x16), or `ch_h` 3.6 -> 6.0 (bottom web goes from 7.4 to 5.0 mm, still plenty; the
  channel stays sharp). Prefer M4x14: no CAD change.
- [med] The lens-mark notch is a 1.0 x 1.2 mm *rectangular* slot on the +/-Y faces, not a V, 5 mm of parallax
  from the lens's plane (face y = yt-11, lens bar surface y = yt-6) and about 60 mm below the lens (notch z top
  = zs+13.5, lens = zs+75). Usable with a plumb/straight edge, but weak. Add a scale instead: engrave 5 mm ticks
  and a "0" at `mount_x` on the spine's -Y face for +/-60 mm (0.4 deep, same as the ring ticks). The fixed jaw
  base is spine-wide, so its wall's outer face reads directly against the ticks: set wall inner face at
  mark + (lens-from-end + 0.3) = +10.7 mm for the 8a, then the lens is on the yaw axis without looking at the
  phone at all. This is the real "sit repeatably" fix: the phone's +X end is pushed onto the fixed wall by the
  spring, so lens x = wall - 0.3 - lens_from_top is fixed for any phone length.
- [med] Arca knob clearance (camera.py knob, 26 mm, on the moving jaw's M4 at z = zc-4): its top is zc+9, the
  spine underside is zc+10 above it (spine runs 79 mm past the clamp on +X). 1.0 mm. Reachable from the sides but
  tight; also the knob is unmodelled in the clash check. Use a 22 mm knob there (top zc+7) or keep and accept.
- [low] The 1/4"-20 clearance hole is cut 0.5 mm into the spine underside (`cyl(6.6, arca_t+1, ..., zc-0.5)`
  ends at zc+10.5) and is closed above by the spine: it is a blind dimple, no tripod screw can be used from
  above. Harmless; stop the cut at zc+10.0 if you care.
- [low] Moment on the dovetail: the dovetail is 65.65 mm off the phone centre and 210 mm from the -X end.
  About 0.35 kg (spine 0.1, three jaws 0.07, phone 0.19) x 9.81 x 0.065 = 0.22 N m, a 7.5 N couple across the 38
  mm flanks: nothing for a clamped dovetail. Spine end sag under its own weight about 0.15 mm. OK.
- Wave 1's flip and chamfers: **does not foul** (checked). Long-side 8 mm chamfers live at z >= zc+10 (up to
  zc+18) and |y| 11..19: the clamp body ends at zc, the jaws at zc+6.5 and |y| <= 25, the sleeve front face at
  yt+27 and its top at zt+20 (the chamfer top is zt+49). Clear by 3.5 mm over the jaws, 29 mm over the sleeve.
  Short-end chamfers: the plate neck is **+/-14.5 mm** (`hw - bev`), not 16.75 as wave 1 wrote; the clamp's jaw
  inner vertical face is at 14.65 (not 16.9) and its top at zc+6.5. A 2.5 mm chamfer on the neck face puts the
  chamfer surface at zc+7.65 over the jaw edge: 1.15 mm clear (wave 1's conclusion holds, 3 mm would leave
  0.65, so stay at 2.5). Spine-flip print: the 4.5 mm bevels become a 45 deg overhang on the gripped flank;
  function-neutral (0.15 clearance per side in the clamp).

### cradle_jaw (fixed, +X)
Verdict: minor
- [med] No lead-in on the lips: the phone is 8.9 mm thick in a 9.5 mm slot (+-0.3) and the lips have only the
  1.0 mm `r_v` rounding. Dropping the +X end in blind needs 0.3 mm alignment. Add a 2 mm x 45 deg lead-in on the
  top inner edge of both lips and the wall (zt), outer faces untouched.
- [med] Ledge vs corner radius: the ledge is 3.0 mm wide, the phone's bottom corner radius is 8 (est 9 cased).
  At 3 mm in, the arc is already 1.8 mm (R8) / 2.3 mm (R9) above the phone's bottom edge, more than the 1.5 mm
  ledge height. So the phone does not rest on the ledges; it sits down on the spine top (1.5 mm lower than
  modelled, the ledge is inert). Harmless (the spine top is flat, the 4.6 slot is only a gap), but the model
  (vitamin phone at zp) is not what happens: lens z is 1.5 mm lower than drawn. The clip hooks the top edge, so
  the ring is not affected. Either widen the ledge to >= R + 1 (9-10 mm) so it is a real seat, or delete it.
  Do not make it wider on the spring jaw than the USB slot allows (slot starts at zp+29, ledge is below zp, no
  conflict).
- [med] Bare 8a camera bar: est. ends 3.4 mm from the +X end; `LIP_BACK` 2.5 + C 0.3 leaves 1.2 mm. It is an
  estimate. **Do not apply wave 1's `LIP_BACK = LIP_FRONT` (3.0)**: it cuts the margin to 0.7 mm. Use a brim for
  bed contact instead.
- [low] Knob (26) on a 22 mm base overhangs 2 mm each side; fine for the bare jaw, collides with the polariser arm
  foot on `cradle_jaw_uni` (see there).
- Wave 1's 3 mm outer chamfer: no conflict (knob underside is zst+8, chamfer is at the wall root).

### cradle_jaw_spring (spring, -X)
Verdict: redesign (agree with wave 1, plus the tab and the numbers)
- [high] **Slits.** Confirmed from the code: strips at `SP_PITCH/2 = 2.0` centres, 1.8 thick: 0.2 mm gaps, which a
  0.4 nozzle fuses. The jaw is then a rigid block (EA/L of the fused strip stack is about 15,000 N/mm), the
  phone has 0.6 mm of slop and no preload, and cannot be dropped in unless the anchor is re-set every time.
- [high] **Tab blocks the plug** (finding 2). Fix: cut a 16 mm wide notch through the tab along its whole 12 mm
  length (leaves two 3 x 12 x 6 mm wings at |y| 8..11) or replace the tab by two side wings; the plug and cable
  then drop in and out through the open top. Wings carry the 7 N pull as a pinch (finger on the under side).
  Or move the whole grip to the spine side faces.
- [high] **How it actually works as a mechanism (travel, force).** Rate per wave 1's formulas (guided beam,
  strips in series): k = E h t^3 /(N l^3) = 0.99 N/mm for N 8, t 1.8, h 5.6, l 20.2. With the slits opened:
  preload 3 mm = 3.0 N and about 10 MPa; full pull 7 mm = 6.9 N and 23 MPa. The preload force is plenty for the
  job: the camera is fixed and only the object moves, so the phone sees nothing but handling and cable tension.
  A 0.19 kg phone weighs 1.9 N; 3 N end force is 1.6 x its weight laterally, and 0.5 N is what the 15 deg tilt
  adds along Y (held by the lips). The weak point is not the force, it is the stress: 10 MPa sustained in PETG
  creeps, and 23 MPa at the pull is cyclic. The ratio F/sigma = h t^2 /(3 l) is fixed by the geometry, so the
  only way to a lower stress at the same 3 N is more strips (stress goes as 1/N).
  **Proposed numbers** (all derived from F = E h t^3 D/(N l^3), sigma = 3 E t D/(N l^2), E 2000): N 10, t 1.8,
  h 6.0, strip pitch **2.8 mm** (gap 1.0, two perimeter lines, printable and it makes a built-in stop: the gaps
  close after 10 x 0.9 = 9 mm total, so the strips can never be over-pulled past 9 mm), l 20.2. Rate 0.85 N/mm;
  preload 3.5 mm: 3.0 N, 9.3 MPa; full pull 7 mm: 5.9 N, 18.5 MPa; hard stop at 9 mm: 24 MPa. Code:
  `x = xj - k*SP_PITCH` and `xa = xj - (SP_NV+1)*SP_PITCH` (the current code uses PITCH/2 in both). Flexure
  length goes from 18 to 31 mm (+13 mm), so the spine grows 13 mm per spring jaw: spine 289.6 -> about 303,
  bed diagonal (303+40)/sqrt2 = 243 mm < 256, still fits but check the 18 x 28 corner. Wave 1's 3.6-4.0 pitch
  adds 30+ mm; 2.8 is enough.
- [med] **One-handed use.** In: not one-handed as drawn. The phone's end face meets a vertical wall with the jaw
  2.4 mm too close (3 mm preload less 0.6 mm slack), so a straight drop needs the tab pulled. Add a 45 deg ramp,
  3.5 mm, on the wall's top inner edge (and lips): drop the fixed end first, press the other end down, the
  ramp retracts the jaw (down force about equals the spring force, 3 N + friction). Out: needs the tab pinched
  (pull surface faces -X, so a finger can only pull by friction/pinch) and the phone lifted: two hands, or
  one hand pinching and then tilting the phone out. Acceptable.
- [med] Phone repeatability: x is set at the fixed +X wall (spring pushes the phone onto it), so lens x does not
  depend on phone length. Y: 0.6 mm of play, gravity (tilt) takes it up against one lip, tilt of the phone at
  most 0.8 deg about X. Z: sits on spine top (see ledge). Good enough; the polariser clip, not the phone, is the
  fragile alignment.
- [low] The jaw base is only guided by a 4.3 mm tongue in a 4.6 slot (10 mm long) and is not retained
  vertically; fine, the anchor holds it down and the pull is horizontal.
- [low] Spring jaw upright reprint (wave 1 (a)) is the smaller change. With the tongues (2.5 mm) hanging below
  the base, the 22 wide base and the flexure hang 2.5 mm off the bed on a 4.3 mm tongue: small 2.5 mm tall
  supports under the base blocks, or print the flexure + anchor as a separate flat part (strips in plane,
  bolts to the jaw base with 2 x M3) if you want no supports. I'd take the separate part: the jaw then prints
  exactly like `cradle_jaw`, and the unit is also easier to tune.
- Wave 1 fixes that stay fine: round the slit ends 0.5 mm (with a 1.0 gap, full radius), 3 mm wall/base chamfer
  (no conflict with the knob).

### pol_clip
Verdict: needs fix
- [high] Floating index finger (finding 1). Fix: carry it on a tab like `pol_arm_bar`: extend the arm up over
  x = xl +- 3 to lens z + 19.8 (r0 + 3.3), fuse the finger into it. 3.8 mm of tab above the bridge, in free air
  above the phone, no clash. Without it the finger is loose after printing.
- [high] No X locator, 0.7 mm margin. Add an end stop: a 4 mm wide drop at the clip's +X end (x 76.4..80.65 for
  the 8a), from the bridge down to lens z + 1 (12 mm drop; the phone's end face is flat from zp+8 to zp+64.7, the
  stop touches it over z 60.7..64.7). Then the ring is positioned by the phone's end (lens-from-end), the same
  datum as the jaws. The jaw wall top is at zp+43.6, 17 mm below the stop: no clash. And measure the lens (the
  numbers are estimates): if the real lens is within +-0.7 mm of the estimate, 17 is fine; otherwise 18.
- [med] Buttons: the bridge x range is lens x +- 15 = 50.65..80.65; the est. button range (from_top 25..85) is
  x -8.95..51.05. 0.4 mm overlap on the estimate, and the buttons stand 0.8 mm proud of the edge exactly where
  the bridge underside sits (the clip/phone clash pair is skipped by design). Measure the real power button; if
  within 2 mm of x = 50.65, cut a 3 mm relief in the bridge's -X end (x 50.65..53.65), the ring bore is not
  affected.
- [low] Camera bar: pad presses the bar at z zp+66.7..70.7 (bar to zp+70.7), only where the bar is. OK.
- [low] The rig clash: arm (y_out..y_in = yt-11.55..-7.55) is 0.8 mm outside the jaw back lip (outer face at
  yt-6.75); ring housing bottom at zp+44.7 vs jaw top zp+43.6 at x = xl (but the lip is at x >= 73.85, where the
  circle is at zp+47: 3.5 mm clear). Fine.
- Vignetting (clip): film at y_out-0.5, 6.0 mm in front of the bar surface (+3 mm entrance pupil recess = 9 mm);
  r needed at 1x = 9 x tan 41 deg = 7.8 mm, aperture r 8.5, ring bore only 0.8 mm long (flange 2.0 minus 1.2
  seat): no tunnel effect. OK at 1x, 0.7 mm lens-alignment margin (see above).
- Wave 1: truncated teardrop for the 26.3 bore is fine optically (the ring blocks the light). OK.

### pol_ring
Verdict: OK
- Index reading: ticks sit r 9.5..14, the finger tip at r 16.5, flange rim r 16: the finger points at the
  rim, 2.5 mm from the end of the ticks. Readable. 10 deg ticks, longer at 30, 0/180 longest; rotation by one
  index finger on the 18 scallops of the 32 mm flange works (flange is 1 mm proud of the 30 wide clip each side).
  No detent: it will turn if brushed; acceptable (set once per session).
- Wave 1's flip (flange on the bed, scale on the bed face): fine, ticks are then a first-layer feature at
  0.41 mm (2 layers). Keep 0.41, do not go shallower.

### pol_retainer
Verdict: minor
- [med] **Conflict with wave 1:** flange 0.8 -> 1.2 mm. In `pol_clip` the retainer flange (y_in+0.2..+1.0)
  sits 1.5 mm in front of the camera bar surface (`CLIP_STAND`). A 1.2 mm flange (to y_in+1.4) leaves 0.1 mm to
  the bar/lens: it would rub or touch the phone. Use 1.0 mm at most (gap 0.3), or keep 0.8 and add three
  radial ribs. On the universal arm `Y_IN_OFF` 1.0 -> 1.4 costs nothing optically (arm film is 7.5-9 mm from the
  bar; the required zoom stays 1.5x).
- Film seat and press fit (0.1 interference, film 0.2-0.3 on the 1.2 mm seat): fine.

### cradle_jaw_cased
Verdict: minor (not in the default build)
- Same function notes as `cradle_jaw` (lead-ins, ledge vs corner radius 9: the ledge at 3 mm is 2.3 mm below
  the arc, so the cased phone also rests on the spine). Not re-reviewed beyond that.

### cradle_jaw_spring_cased
Verdict: redesign (same flexure and tab issues)
- The tab is higher on the 51 mm wall (zt = zp+43..), the cased port is lower relative to it? Not checked
  against `pixel_8a.json` (est. numbers), but the tab/plug conflict applies whenever the port is within 6 mm of
  the tab underside: re-check after the notch change.

### pol_clip_cased
Verdict: minor
- Finger is attached (the arm is tall for the lens-edge-down case): STL has 1 body. The X-locator and button
  checks apply the same way; the lens-edge-down case puts the clip's ring over the lower end, check again once
  the phone is measured.

### cradle_jaw_uni
Verdict: needs fix
- [high] **M4 knob (26) collides with the polariser arm foot.** The knob is at x = xw1+17, radius 13, sits from
  zst+8; the foot is x xw1+5..xw1+29, y yt-16..yt-11, z up to zst+13.0. Knob overhangs the base's -Y face
  (y = -11) by 2 mm: overlap y -13..-11, z 8..13, x within +-6.9 of the knob axis. Not caught: knobs are not
  vitamins. Fix: 21 mm knob for the jaws (new `knob_d_jaw`, the 26 stays for the carriage lock), or or lower the
  foot top from zst+13 to zst+7.5 (needs a rework of the post joint). The M4 hole cannot move (inserts at +8 and
  +26). Smallest change: the smaller knob.
- [med] Back lip (2.5 deep, up to zp+38.4) vs camera islands: any phone whose island/bar reaches within 2.8 mm
  of the +X end (lens only 8 mm from the end, e.g. most corner-island phones) cannot seat on the back lip;
  `bar_worst` in the vitamins is 24 mm wide centred on the lens and so extends 4 mm past the phone's end at
  lens-from-end 8, it overlaps the lip in x and y and only avoids it in z because the check is run with the
  8a's lens at zp+59.7. Add a relief in the back lip: cut the lip's top 20 mm (z zp+18..zp+38.4) to 1 mm deep, or
  accept that phones with a low island must be mounted lens edge up.
- [med] Lip lead-in on the leaf side already exists (flare 5 mm); add the wall's lead-in for the sprung end as in
  `cradle_jaw`. Ledge is 8 mm wide here (>= R9), so the phone does sit on it: OK.
- Leaf: root stress about 30 MPa at 12 mm thick (wave 1); function fine.
- Polariser mount: inserts at +8 and +26, M4 hole at +17: 4.75 mm between M4 hole edge and insert hole edge;
  inserts 6 deep from the -Y face, ends 2.75 mm from the M4 hole. OK.

### cradle_jaw_spring_uni
Verdict: redesign
- Same flexure, tab and USB issues. The tall USB slot goes from zp+14 to the top; the tab (zp+32.4..38.4) is
  exactly at the port height of a 64-80 mm phone (port 32-40): same notch fix as the bare spring jaw. The
  wall columns beside the 16 mm wide slot stay.
- The uni spine range: with the longer flexure (+13 mm per jaw) re-run `_spine_x`; the spare 12 mm still
  covers a 140-170 mm phone because the anchor slides.

### pol_arm_post_uni
Verdict: OK
- Foot collides with the jaw's knob (above). Upright slots, foot bolt access from -Y (the upright starts 4.25
  above the foot bolt, head/washer radius 2.75): fine; the bar's bolts are M3x10 through 8 mm of plates and 2.4
  mm of nut: the tip ends 1.0 mm into the jaw's -Y plane at z far above the 7.5 mm base: no clash.
- Wave 1: 1.0 mm chamfer at the foot/upright: fine.

### pol_arm_bar_uni
Verdict: needs fix (wave 1 flip stands)
- Wave 1's flip (finger up) is also better for the function: the finger is carried by the 6 mm tab (z from lens
  +12 to +19.8) and attached. Nothing else.
- Vignetting with the arm: film 16.5 mm behind the jaw plane, bar surface 7.6..9 mm behind the back plane
  (1.6..3.0 proud): film-to-bar 7.5-8.9 mm, plus 3 mm to the pupil = 10.5-11.9 mm. Needed r at 1x = 9.1..10.3 mm
  vs 8.5: vignettes at 1x (the corners), at 1.5x the half angle is 30 deg: r = 6.1..6.9 mm, 1.6+ mm margin. The
  repo's "use 1.5x or more" is right; 1.25x is the real limit at the worst bar.
- Adjustment range and nut access are OK; M3 nut groove is open at the end, nuts can slide out when loosened.

---

## Top fixes (wave 2)

1. pol_clip: fuse the index finger to the arm with a tab (it is a separate floating body in the STL today).
2. Spring jaws x3: notch the thumb tab 16 mm wide so a USB-C plug fits through the slot (the tab is at the
   port height); add a 3.5 mm 45 deg ramp on the wall top for drop-in.
3. Spring jaws x3: pitch 2.8 mm, N 10, t 1.8 (1.0 mm gaps, 9 mm hard stop): 0.85 N/mm, 3.0 N at 3.5 mm preload,
   9 MPa sustained, 18.5 MPa at the pull; spine grows 13 mm per spring jaw.
4. BOM / spine: jaw bolts M4x14 (x16 jacks on the channel floor: tip 1.9 mm too low), or deepen the channel.
5. pol_clip: add an end stop on the phone's +X end so the ring is located in X; check the button overlap
   (0.4 mm on estimates) and measure the lens before cutting the 22 mm film.
6. cradle_jaw_uni (and its knob): 21 mm knob for the jaw bolts, otherwise it hits the arm foot.
7. Engrave a mm scale on the spine's -Y face around `mount_x`; the jaw wall's face gives the lens x directly.
8. All jaws: 2 mm lip/wall lead-ins; widen the ledge to >= corner radius + 1 or delete it (phone sits on the
   spine anyway).
9. pol_retainer: flange 1.0 mm, not 1.2 (the flange is 1.5 mm from the camera bar).
10. Uni jaw: relief in the back lip for corner camera islands; Arca knob only 1 mm below the spine.

## Conflicts with wave 1

- **`LIP_BACK = LIP_FRONT`** (wave 1 jaw fix): leaves 0.7 mm to the estimated camera bar instead of 1.2. Use a
  brim only.
- **pol_retainer flange 1.2 mm**: touches/rubs the phone camera bar (gap 0.1 mm). 1.0 mm max.
- **Wave 1's short-end chamfer geometry** (x = +-16.75, jaw face 16.9) is off by 2.2 mm: the plate neck is
  +-14.5, the jaw face at 14.65. The conclusion (2.5 mm, not 3) is right.
- **Spring jaw printed upright with supports**: works only if the tab notch is in; the notch halves the tab's
  cantilever, so the 12 mm flat tab overhang is gone in any case.
- **Wave 1 "finger is a render artefact"** (pol_clip): it is not; the STL has two bodies.
- **Flexure pitch 3.6-4.0** (wave 1): works but lengthens the spine by 30 mm per jaw; 2.8 with N 10 gives the
  same slit-open result in 13 mm.

## Unsure

- All phone dimensions are `*_est`: ring alignment, the button overlap, the camera bar clearance to the back lip
  and the USB port height need the real phone. Measure first.
- USB plug sizes (12 mm tall, 20 mm long) are typical, not measured; the conclusion holds for anything over
  about 9 mm in Z.
- The spring numbers use the guided-beam formula (ends parallel), the real U-turn connectors are slightly softer
  (rate maybe 20-30 % lower, stress unchanged per unit deflection): preload 3.5 mm would then be about 2.2 N, still
  above the phone's weight.
- The "knob underside at zst+8" assumes the M4 head sits on the base top as in `knob_m4` (0.5 mm lift).


---

## Wave 3 (fixes)

Files: `cad/scripts/parts/cradle.py`, `cad/scripts/parts/polariser.py`. No `params.csv` rows changed
(the module constants live in the scripts). Interfaces kept: `mount_x`, the Arca plate, `uni_arm_mount`,
`_frame`/`_lens`. Spring and flexure numbers come from `cradle.flexure_rate()` / `cradle.leaf_strain()`.

### Print orientations (changed, with the reason)
- All six jaws now print **on their side, front (+Y) face down** (`ROT_SIDE = (1,0,0,-90)`): base, wall,
  front lip (and the uni leaf) on the bed. This fixes the LOW bed contact (100 mm2 -> 506-1407 mm2) and the
  16-17 mm wall bridges of the end-wall-down prints, and it is the orientation where the new flexure bends in
  its layers. The wall and front lip now reach the spine's +Y face so they sit on the bed.
- `pol_clip(_cased)`: `(0,1,0,90)`, +X end down: the new end stop is the bed face, the C profile in the layers.
- `pol_arm_post_uni`: `(1,0,0,90)`, flat (upright's back face on the bed): every hole and slot is vertical
  (the old on-edge print had the two 67 mm slots as horizontal slits).
- Coordinator's rotations confirmed: cradle_spine `(1,0,0,180)` (top down), pol_ring `(1,0,0,90)` and
  pol_retainer `(1,0,0,-90)` (both flange on the bed, checked with `B.up_for`), pol_arm_bar_uni `(1,0,0,-90)`
  (groove face down, the finger points up: bed contact 502 mm2, no finger on the bed).

### Spring jaws (cradle_jaw_spring, _cased, _uni): flexure redrawn
- Zigzag is now in the X-Z plane: `SP_NV` 10 upright strips, `SP_T` 1.6 (4 lines of 0.4), `SP_GAP` 1.0
  (pitch 2.6), free length `SP_L` 20, U-turn blocks 2.5, the full 22 mm spine width deep, slit ends round
  (r 0.5). Both ends root on bottom blocks (jaw base, anchor). Printed on the side the strips are upright
  walls and their bending stress runs in the layers.
- `flexure_rate()`: k = E h t^3 / (N l^3) = 2.25 N/mm; preload `SP_PRELOAD` 2.0 mm -> 4.5 N, 4.8 MPa sustained;
  **hard stop** when the slits' open ends close: travel N*g/2 = **5.0 mm** -> 11.3 N, **12.0 MPa** (the most a
  strip can ever see; PETG fatigue ~20). Old: 0.2 mm slits (a solid block); if open, 23 MPa across layers.
  Note: wave 2's "10 x 0.9 = 9 mm stop" is not right for a zigzag: a slit's open end closes by 2*D/N, so the
  stop is N*g/2. The stress at the stop is 3*E*t*(g/2)/l^2 whatever N is, so I kept gap 1.0 and thinned the
  strips to 1.6 rather than taking the brief's pitch 2.8 (t 1.8 gives 13.5 MPa and k 3.2 N/mm).
- Drop-in: 2 mm preload leaves 3 mm to the stop; a 3 mm x 45 deg ramp on the wall's inner edge below the USB
  slot pushes the jaw back when the phone is pressed down.
- Flexure top is 23.9 mm above the phone's lower edge: clear of the USB-C plug (bare port zp+36.4, cased
  +41.4, uni 32-40: checked with a 20 x 12 x 6.5 plug box, no overlap).
- `ANCHOR_L` 20 -> 28 (M4 in the middle) so the 26 mm knob clears the strips (1 mm); checked, no overlap.
- Thumb tab: now a wing only on the +Y side (y 8..11 from the axis: a 16 mm notch, the plug passes), 12 x 6,
  on the bed in print, with a 3 mm chamfer under it at the wall.
- USB slot: 2 mm chamfers in its bottom corners; its -Y edge through the wall is 45 deg (no flat ceiling in
  the side print; leaves >= 2 mm of column). Wall made spine-wide both sides at the spring end (stronger
  columns, nothing there to hit).
- M4 holes: teardrops (`B.teardrop`, up from `B.up_for(ROT_SIDE)`). 3 mm chamfer wall outer face / base top.
- **Spine length 289.6 -> 306.6 mm** (longer spring stack: +7 flexure, +8 anchor). Fits the bed in the
  top-down print (build says fits; (306.6+40)/sqrt2 = 245 < 256 on the diagonal).

### Universal leaf (cradle_jaw_uni, cradle_jaw_spring_uni): redrawn
- The old leaf was fused to the end wall along its whole side (a plate fixed on two edges, not a spring) and
  was a 10 deg ramp in the spring jaw's side print. Now: a flat 2.0 x 10 mm plate on the jaw's +Y face (on
  the bed in print), 1.0 mm clear of the wall, free from the ledge top to a contact bump 12 mm below the
  narrowest phone's top edge, with a 45 deg flare above it as the lead-in. LEAF_PRE 1.0 -> 1.5.
- `leaf_strain()`: free length 52 (was 35): 0.72 % / **14.4 MPa** at a 12 mm phone (was 1.48 % / 30 MPa);
  force 0.43 N (7 mm phone) to 1.85 N (12 mm). It stands to zp+59 (above the 38 mm wall, on the screen side,
  over the first 11 mm of the screen). Ledge widened to 11 mm under it.
- cradle_jaw_uni: back lip relieved to 1 mm deep above zp+18 (corner camera islands); M3 inserts via
  `B.cut_checked`; wall/base 3 mm and wall-back/base 2.5 mm chamfers; leaf root fillet no longer needed (root
  is the ledge block).

### Fixed jaws (cradle_jaw, _cased, _uni)
- M4 teardrop; 3 mm chamfer wall outer face / base top (knob edge 1 mm clear); 2.5 mm chamfer wall back
  face / base top; 1 mm fillers in the lip/wall pocket corners (phone edge radius 2.5); 2 mm x 45 deg lead-ins
  on the lips' and wall's top inner edges. `LIP_BACK` stays 2.5 (wave 2: the camera bar margin), no brim
  needed now (bed 506-909 mm2). The 16 mm cased wall bridge is gone with the side print.
- Not done: ledge vs corner radius (wave 2: the phone sits on the spine top, the ledge is inert). Harmless;
  widening it changes the lens height by 1.5 mm, needs the real phone first.

### cradle_spine
- 45 deg plate/spine chamfers: **8 mm** on both long sides (x = mount_x +-14.5, 1 mm land left at the plate
  end), **2.5 mm** across both neck ends (y +-11). Dovetail flanks untouched. Checked against the current
  head_block + arca_jaw: no overlap, the end chamfer zone is 1.0 mm over the jaw tops.
- SOFTEN `r_top` 2.0 -> 0: in the top-down print the "top" is the dovetail's bottom face and the round would
  eat the gripped bevel flank. Bed 0.4 chamfer stays (also a lead-in on the slot mouth).
- 1/4"-20 cut stops at the spine (no blind dimple). Lens scale: ticks every 5 mm (+-60, longer every 10,
  0 at the dovetail centre, 0.4 deep) on both side faces, replacing the 1 mm notch. Read the fixed jaw's
  wall inner face at 0 + lens_from_top + 0.3.
- Remaining: Arca knob only 1 mm under the spine (camera's knob, not mine); 45 deg dovetail bevels print as
  45 deg overhang-free faces in this orientation.

### pol_clip / pol_clip_cased
- Index finger joined: carried on a tab with 45 deg flanks when the arm top is below it (bare 8a); STL is one
  body. **X end stop** at the phone's +X end face (4 mm, 12 mm down from the top edge, 2 mm onto the back),
  so the clip is located along X by the same datum as the jaws. The clip is 2 mm wider (32) for a 1.85 mm wall
  over the bore roof.
- Ring bore d26.3 and retainer relief d30: truncated teardrops (45 deg roof, flat 1.0 above the circle,
  flat < 10 mm). 1.5 mm chamfers in the C's two inside corners (pad/bridge, front drop/bridge).
- Not done (needs the real phone): power-button relief in the bridge (0.4 mm overlap on estimates); measure
  the lens before cutting film.

### pol_ring / pol_retainer
- Retainer flange 0.8 -> **1.0** (`RET_FL`): 0.3 mm left to the camera bar behind the clip (1.2 would rub).
  0.5 mm lead-in on the retainer's press-in end and on the ring's film pocket mouth. Flange-to-body corner of
  the ring stays sharp (it seats against the clip bore edge).

### Polariser arm (polariser.py)
- `Y_IN_OFF` 1.0 -> 1.4 (room for the 1.0 retainer flange), `FOOT_T` 5.0 -> 5.4 (the bar slides on the
  upright's face). The bar and upright move 0.4 mm -Y; mount points unchanged.
- pol_arm_post_uni: upright now runs down to the foot bottom (one solid L), the foot bolt heads sit in 6.1 mm
  counterbores through the upright, **notch in the foot for the jaw bolt's 26 mm knob** (wave 2 [high]: it
  overlapped the foot by 2 mm; checked clear with a 26 x 10 disc). 1 mm chamfer at the foot top / upright.
- pol_arm_bar_uni: 3 mm fillers where the tongue leaves the housing disc (top and bottom).

### Remaining sharp inside edges (must stay, or harmless)
- Spine: T-channel and slot corners along the full length (the nut slides, the slot guides the tongues),
  dovetail bevel/neck edges (gripped by the clamp), the 1 mm land at the long chamfers' toe.
- Jaws: tongue roots (they ride in the 4.6 slot), the flexure strips/slits (the spring, protected from soften
  too), the ledge/wall and leaf-root corners under the phone, M4/insert hole edges.
- pol_clip: the bore-to-face edges and the pad face (phone/bar contact). pol_ring: flange/body (seat) and
  knurl scallops. pol_retainer: flange/body (it holds the ring). Bar: nut-groove corners (nut seat).
  Post: slot and counterbore edges.

### Other modules / docs
- **Nothing for camera.py** (the uni knob clash is solved in the post). Spine plate and mount_x unchanged.
- bom.md: jaw bolts **M4x14** (base 7.5 + skin 3.0 + nut 3.2 = 13.7; x16 jacks on the channel floor), x3
  (fixed jaw, spring anchor; plus the uni pair). Carriage lock stays x16. Polariser foot bolts M3x10 now give
  4.6 mm in the insert (fine). Film disc 22 mm (parts.csv still says 20).
- assembly.md: spring jaw: slide the anchor until the jaw just touches the phone, then 2 mm more, tighten
  (5 mm of travel to the stop). Jaws now print front face down; pol_clip +X end down; arm post flat.
- print plates (`cad/out/plates`): re-slice the cradle plates for the new orientations; spine is 306.6 long.

### Final output
- `python tools/cad.py cradle`: all 11 parts OK, `all parts valid and fit the bed`, no warnings.
- `python tools/cad.py polariser`: both OK, `all parts valid and fit the bed`, no warnings.
- `python tools/cad.py clash cradle`: `no clashes`; `clash polariser`: `no clashes`.
- `python tools/cad.py review cradle polariser`: no LOW/FLOATING parts;
  `cradle: 261 sharp inside edges, 0 flat-topped holes, 36 overhang faces`;
  `polariser: 13 sharp inside edges, 0 flat-topped holes, 3 overhang faces`. Widest overhang spans:
  jaws 3.5-5.5 (tongue sides 2.5, back lip 2.5), spine 9.6 (the channel roof bridge), clip 4.0, bar 7.4 (nut
  groove roof bridge), post 6.0 (counterbore roofs).
- Renders checked: `cad/out/review/<part>.png` for all 13 parts. What's still red: the 2.5 mm back-lip
  overhang and the tongues' 2.5 mm side ledge (jaws), small bridges, the ring's 0.41 mm tick grooves.
