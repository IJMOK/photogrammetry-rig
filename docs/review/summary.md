# Part review: summary and fix plan (10 Dec 2026)

Every printed part (63) was reviewed twice by agents (Sonnet): wave 1 for printability and
strength, wave 2 for form, function and collisions. Details per part, with numbers, are in
`turntable.md`, `pitch.md`, `camera.md`, `cradle.md`, `holders.md`, `lights-electronics.md`;
cross-cutting items in `cross-cutting.md`. Evidence: `docs/print-review.md`
(`python tools/cad.py review`), renders in `cad/out/review/` (`tools/render_part.py`), clash and
sweep in `cad/out/review/clash.txt` (zero clashes, sweep clear: but see "what the checks miss").

**Approved by Rob 10 Dec, with my recommendations for section F** (decided below). Fixes in progress.

## Decisions (10 Dec)

1. E-stop: hardware stop. A second NC pole in the drivers' EN lines would need a new PCB, so the second
   pole cuts the +12V lead instead (everything stops, re-home after); IO18 stays as the signal (wiring.md).
2. Camera tilt joint: **dropped**. Pitch gives elevation; the clamp fixes straight to the sleeve
   (stiffer, the scales stay true, fewer parts).
3. Holder clamp: push-in (no tabs, lead-in tips).
4. Bayonet rock: 3 deg wedge on the groove ceiling, tried on coupon_bay_test first.
5. Yaw switch clearance: raise the hub 3 mm (HUB_H 29).
6. Pitch motor margin: accepted for the wing on the 140 disc; documented as the limit for the 250 disc.
7. Settle time default 500 -> 1000 ms; pitch_max capped at 92.

## Verdicts

| Group | OK | minor | needs fix | redesign |
|---|---|---|---|---|
| turntable (10) | 2 | 5 | 3 | 0 |
| pitch (11) | 2 | 1 | 8 | 0 |
| camera (8) | 1 | 3 | 4 | 0 |
| cradle + polariser (13) | 1 | 6 | 3 | 3 |
| holders, jigs, coupons (14) | 7 | 2 | 5 | 0 |
| lights + electronics (7) | 0 | 4 | 3 | 0 |

## A. Bugs (the geometry doesn't do what the code says)

1. **Spring-jaw flexure slits are 0.2 mm, not 2.2** (all three spring jaws): strips step
   `SP_PITCH/2` (2.0) with 1.8 mm strips, so they weld into a block. Confirmed in the code.
2. **Hex pockets cut in thin air:** light_post's M4 nut pocket and head_block's (rotation sign):
   the printed parts have no nut pocket.
3. **Export drops parts onto the bed with a loose bounding box:** some STLs float up to 1.4 mm
   (arca_plate_test, pol_clip(_cased), knob_m4, cradle_jaw_spring_cased, camera_carriage).
4. **Wrong print orientations:** uprights (whole plate floats on the foot: flip 90 <-> -90),
   cradle_spine (only the dovetail touches: print top-down), yaw_switch_mount (stands on a corner:
   print upside down), polariser_bezel (stands on 4 pins), pol_arm_bar_uni (stands on its finger),
   pol_ring + pol_retainer (flange up, the note says down), socket_boss flange and light_post ear
   2-2.5 mm off the bed, pl_carrier on a 1 mm spigot.
5. **pol_clip's index finger is a separate floating body** (0.5 mm clear of the arm).
6. **Holder clamp works backwards:** squeezing its tabs closes it; it grips on a knife line.

## B. Won't assemble / won't work

1. **Arca clamp can't close on the plate:** bolt bore too short, knob hits the body, 0.4 mm wall
   between nut pocket and jaw groove. Move the nut pocket to x 0..3.6, bore from x -10.
2. **Yaw motor screws unreachable** under the 60T rim (1.6 mm gap) once the hub is on, and the
   documented order fails (pinion can't pass the deck slot). yaw_gap 3.2 + button heads + a mesh jig.
3. **Yaw KW11 screw heads hit the disc underside:** raise HUB_H 26 -> 29 (or lower the switch 2.5).
4. **Sun grub screw unreachable** after ring_b: tighten on the bench at step 5 + a d6 access hole.
5. **Screws too long:** carriage lock and jaw bolts M4x16 -> M4x14; wood screws 4x20 -> 4x14/4x12/4x16;
   yaw pinion grub M3x4 -> M3x6; M8 axle needs a socket cap (a 13 mm socket won't fit).
6. **Collet collar's split is too narrow to grip:** widen 1.6 -> 4-5 mm, collar ID 16.2.
7. **Spring jaw's thumb tab blocks the USB-C plug** (8a and uni): notch it 16 mm.
8. **1/4"-20 screw under each light plate sits in the post's ear:** move the hole to x -14.
9. **Light height range is 0..+10, not +-15:** taller foot boss, shorter post.

## C. Strength (Rob's inside corners + load paths)

1. **Inside-corner chamfers** (the "rife" issue), sized by the agents and checked against the sweep:
   arm leg/beam 15 mm (up to 20-25 clear), spine/dovetail 8 mm long sides + 2.5 mm ends,
   hub flange 45 deg skirt, housing deck/wall 3 mm, column inner 5 mm, collet/cup stem ledge 2.5-3 mm,
   carriage boss 5 mm, ebox floor/wall 3 mm, holder clamp prong roots 4 mm, many more in the files.
   Plan: a `c_in` option in soften.py for inside edges (45 deg, per-part size, protect zones for fits)
   plus explicit chamfers where the size matters; then re-run the review until the list is only
   "must stay sharp" corners.
2. **Pitch clamp stack:** the axle thread carries torque (unscrews at negative pitch): thread-locker +
   re-torque; steel washers between the 608 inner races and under the carrier (printed lip/washer creep).
3. **Nothing centres the planetary:** d60 x 1 spigot on the upright + 1 mm rabbet at the ring split.
4. **Ring bolts 0.74 mm from the tooth roots:** RING_BOLT_R 34 -> 35.
5. **Spring jaws bend across the layers** (23 MPa at full pull): redraw the zigzag (N 10, pitch 2.8,
   1.0 mm gaps closing on a 9 mm hard stop), printed so the strips bend in the layer plane.
6. **Thin walls:** light_foot insert breaks into the bore (boss OD 36); pl_sun nut slot 0.2 mm wall;
   housing countersinks 0.75 mm; collet_collar nut pocket 0.2 mm roof (h 7 -> 9).

## D. Printability, everywhere

- Teardrop every horizontal hole (60 found): M8 pivots, inserts, M3/M4 clearances, bores.
- Hex pockets: vertex up when horizontal, 0.5-0.8 mm lead-in on all six edges (one helper in lib/body.py).
- Arm pivot end: 45 deg flat on the bed-side quadrant (Rob's circled area).
- Overhangs: head_block ear keel, holder_clamp tab gussets, carriage 30 mm ceiling, arca_clamp seat roof
  (print seat-up or split the ear), cased/uni jaw wall bridges (rib).
- Elephant foot on fits that touch the bed: 0.3 mm chamfer on bores/seats there.

## E. What the checks miss (add to the checks)

- The sweep only tests the camera at 250 mm: at < ~195 the -X light hits the phone, < ~165 the 250 disc
  meets the lens/film, < ~140 the clamp. Add a sweep at 145-200 and mark a minimum on the rail scale.
- Home overtravel past +90 is only ~3.5 deg (KW11) / ~1.2 deg (hall); firmware pitch_max may be set to 120.
  Cap pitch_max at 92, HALL_GAP 4, a bump stop, sweep steps past 90.
- Holders, the object (a wing-sized box) and holder_hex_key aren't in the sweep; fasteners (1/4"-20,
  wood screws, M3/M4 heads) aren't vitamins, which is how B3 and B8 slipped through.
- The camera tilt (15 deg) is never checked (tilt_deg 0, rig.py untilted).
- Add bed-contact area to `tools/cad.py review` (it would have caught A4).

## F. Decisions for Rob

1. **E-stop:** it only tells the ESP32 (IO18): a hung ESP32 won't stop the motors. Add a second NC
   contact in the drivers' EN line (or the 12 V feed), or call it "pause"? *(Recommend: hardware EN.)*
2. **Camera tilt joint:** it moves the lens ~30 mm closer and ~5 mm lower per 15 deg step, and the
   scales assume 0. Keep it (document + check it) or drop it for a simpler, stiffer head?
3. **Holder clamp:** push-in clamp (no tabs, lead-in tips) or thumb hooks to pull it open?
4. **Bayonet rocks ~0.6-1 deg (+-1 mm at the object):** add a 3 deg wedge to the groove ceiling (test on
   coupon_bay_test) or calibrate pitch with the phone lying on the platter instead?
5. **Yaw switch clearance:** raise the hub 3 mm (HUB_H 29; platter and object 3 mm higher) or lower the
   switch and fin 2.5 mm?
6. **Pitch motor margin** is ~1.2-1.3x (0.85 Nm with the 250 disc). OK for the wing on the 140 disc;
   want more counterweight or a bigger ratio for the 250?
7. **Settle time:** the post rings at ~20-30 Hz for ~0.5 s: default settle 500 -> 1000 ms?

## Proposed order of work (after approval)

1. Tooling: export bed-drop fix, bed-contact + hex-in-air checks in `review`, sweep at short distance
   and past 90, holder/object box and fastener vitamins. (Me.)
2. Bugs A1-A6 and orientations (me: they touch shared helpers and orientations).
3. Shared helpers: teardrop holes, hex pockets with lead-in, inside-edge chamfers in soften.py. (Me.)
4. Per-module fixes B-D in parallel agents, one module each (disjoint files), each must end with
   build + clash + review clean, screenshots for me to check.
5. Full sweep, assembly, re-slice, BOM/assembly-doc updates (screw lengths, washers, order of work).
