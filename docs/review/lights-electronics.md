# Review: lights + electronics (10 Dec 2026)

Parts: light_foot, light_post, light_plate, polariser_sleeve, polariser_bezel (lights.py);
ebox_tray, ebox_lid (electronics.py). Print-frame coordinates (bed = z 0) unless stated.
Where I say "checked in the STL", I read `cad/out/stl/<part>.stl` with numpy (read-only).

### light_foot (lights.py: light_foot, printed flat, boss up)
Verdict: needs fix
Printability:
- [high] The M3 thumbscrew insert pocket is deeper than the boss wall, so it breaks into the post bore. Boss OD 30, bore 20.3 (r 10.15), so the wall is 4.85 mm; the insert pocket (`Part.makeCylinder(insert_d/2, 5.5, V(r+0.01...))`, hard-coded 5.5, not `insert_l`) ends at x = 9.5, i.e. 0.65 mm inside the bore. A heat-set insert pressed in flush from outside will stand 0.65 mm proud inside the bore, where the post has only 0.15 mm per side of clearance. It jams the post or scores it. Fix: thicken the boss locally or overall to OD 36 (wall 7.85, leaves 2.3 mm behind a 5.5 mm insert; the 64 mm foot has room), or shorten the pocket to 4 mm and use a 4 mm insert (leaves 0.85 mm, too thin, so prefer the thicker boss).
- [low] That insert hole is horizontal d4.0 (scan: 1 flat-topped hole at (12, 0, 16)). Sag is small and a heat-set insert hides it; use a teardrop (point +z) if you want a clean pocket.
- [low] Countersinks (45 deg cone r2.25 to r4.75, opening upward) print fine, no overhang. 4.5 vertical holes fine. Bore floor (3 mm) is closed, fine. A 0.8 mm lead-in chamfer on the bore mouth would help the post slide in (not a mating shoulder).
Strength:
- [med] Boss/plate inside corner (scan: sharp 94 mm at z=6, a full ring). Not mated. 6 mm 45 deg chamfer (or fillet) all round; the nearest countersink edge is 29 mm from the axis along the diagonal so 6 mm (reaching r21) is clear. This is the root that takes the post's side load.
- [low] Section check: boss ring Z ~2100 mm3, 1.4 MPa under a 20 N knock at 150 mm lever; fine. Post engagement is only 21 mm of a 20 mm post (slop 0.3), so expect some wobble of the light rather than breakage.
- Load direction is bending of the boss about its base with layers in-plane around the ring: good orientation.

### light_post (lights.py: light_post, printed on its side, ear down; rot (0,1,0,-90))
Verdict: needs fix
Printability:
- [high] The ear and web float 2 mm above the bed. Checked in the STL: the ear back face is at z = 2.0 (min z of the ear), while the tube touches the bed at z = 0. The ear back is at x = -8 (`ear_t`) but the tube OD reaches x = -10 after the print rotation, so the ear sits on nothing: a flat 32 mm round roof (about 800 mm2) plus the 16 mm web, 2 mm up in the air. This is the scan's "854 mm2, span 32 at z 2.0". It cannot bridge a 32 mm disc from nothing; it needs supports under the whole ear. Fix: extend the ear and web back face from x = -8 to x = -10 (add 2 mm to ear_t on the back, i.e. a 9.5 mm ear), so the ear lies on the bed. Serrations and the bolt axis stay where they are; only the M4 bolt grip length changes by 2 mm (check bolt length, M4x30 should still do). Alternative: add a 2 mm "foot" disc under the ear.
- [high] The M4 nut pocket is cut in the wrong place and does not exist. `nut.rotate(V(0,0,0), V(0,1,0), -90)` sends the prism's +z to -x, then it is translated to x = -ear_t - 0.01 and extrudes further to -x (x -8 to -11.4), i.e. entirely outside the part. Checked in the STL: within 6 mm of the ear centre the only z levels are 2.0 (back face), 9.5 and 10.5 (serrations): no hex. So the nut has no seat and will spin. Fix: rotate +90 (prism +z to +x) so the pocket goes into the ear from the back face (x = -10 after the fix above), vertex pointing up in service is irrelevant for printing because the pocket axis is vertical in the print and opens at the bed. Pocket 7.3 AF x 3.4 deep leaves 6 mm of ear. Since it opens onto the bed, its ceiling is an 8 mm hex bridge (OK, under 10 mm), and add a 0.5 mm lead-in chamfer on all six edges (the elephant-foot mouth).
- [med] Bore d15.2 (scan: flat-topped horizontal hole). The 15.2 mm round roof lying on its side will sag and print rough. The bore is not a fit surface (only saves material), so it works, but the wall thickness at the roof becomes uneven. Fix: either make it solid, or shrink the bore to d12 and teardrop it (point up, +z), or cut a diamond roof.
- [med] Underside of the lying tube: the lowest 90 deg arc of a 20 mm OD cylinder prints with layer stair-steps and slight bed-flattening on the surface that slides in the foot (clearance only 0.3). Expect to need light sanding. Not fixable by orientation without losing the strong ear orientation; accept, or print on a thin 0.4 mm flat strip (soften already chamfers the bed edges but not a round).
- [low] Serration teeth on a vertical-in-service face print up here, so they are fine as printed. The scan's red lines on the ear are the tooth flanks only. Keep sharp (mating tilt joint).
Strength:
- [med] The thumbscrew in the foot bears on a 2.4 mm tube wall (OD 20, bore 15.2). Over time it will dent the wall or crush the tube where it clamps; and the clamp position moves along the post (+/-15 mm). Fix: wall of 3.6 mm or more (bore d12.8, not 15.2); solid is best if weight is not an issue (about 35 g of PETG).
- [good] Orientation: ear lies flat, so the tilt torque (about the vertical print axis) and the lever from the light's weight (along the tube) are in the layer plane. This is the strong direction. The bolt clamp load is across layers but is compression, so fine.
- [low] Inside corners: ear back / web / tube junction (scan: 48 mm at (-20, 0, 2); 16 mm at (-31, 0, 10)). Not mated. Once the ear is brought to the bed (fix above) most of these vanish; add 3 mm 45 deg chamfers where the web meets the tube end face and the ear. Do not put chamfer material on the serrated face side (swing clearance of the plate's web).

### light_plate (lights.py: light_plate, printed plate down, ear up; rot (1,0,0,180))
Verdict: minor
Printability:
- [med] M4 ear hole d4.5 is horizontal as printed (scan: 1 flat-topped hole at (4, 0, 23)). Teardrop it (point +z), keep 4.5 across. It is the tilt axis, so the 0.2-0.3 mm sag matters a little for the bolt alignment.
- [low] The ear disc (d32, centre 23 mm up) hangs over the 20 mm web: arcs beyond |y| = 10 overhang by 1.3 mm laterally between z about 7 and 11.7 (orange/red in the render). About 4 layers of overhang at 40-50 deg from vertical, no support needed. Fix if you want it perfect: widen the web to 24 mm.
- [low] Serration flanks near the hub on the 3 and 9 o'clock teeth are steeper than 45 deg (r < ~8.5). 1 mm deep, prints fine; must stay sharp.
- 1/4-20 clearance hole d6.6 vertical, fine. Plate 5 mm flat on the bed, fine; no brim needed.
Strength:
- [med] Web/plate inside corners (scan: sharp 17 mm at (0,0,5) and 14 mm at (8,0,5) plus 5 mm ones). The plate is the part the weight bends about the web root. 6 mm 45 deg chamfer on the +x side and sides of the web; on the -x side limit to 4 mm (the 1/4" hole edge is at x = -4.7, web face at 0.5). Layers: web is printed on top of the plate (layers continuous through the joint) and the service stress is tiny (about 1 MPa for a 5 N light at 40 mm), so strength is fine, this is just about knocks.
- Ear/disc/web inside corners (4 x 7.5 mm): 3 mm chamfer is fine if kept inside the web footprint; low priority.

### polariser_sleeve (lights.py: polariser_sleeve, printed lip face down; rot (1,0,0,-90))
Verdict: minor
Printability:
- [low] Pin holes d3.1 are 2.2 deep into a 2.4 lip, leaving a 0.2 mm cap (one layer) bridging over a 3.1 mm hole under the empty sleeve cavity (scan: 4 roofs span 3.1 at z 2.2). It prints but is a single skin. Fix: hole depth 2.0 (cap 0.4) and shorten the bezel pins to 2.2 (they enter 2.0 after the 0.4 film gap, so hole 2.0 and pin 2.2 total keeps 0.2 mm of clearance).
- [ok] Walls: pin hole to window corner is 1.28 mm at the narrowest (hole at 4/4 mm from the corner, window corner at 6/6), outer wall 2.45: all at least 3 perimeters. Lip 2.4 thick, wall 2, 7 deep: no overhangs except the pin roofs. 84 x 70 footprint, flat on the bed: warping risk is small for a 2 mm wall frame in PETG; PLA is fine.
- [low] Lip face down: the film seat is the bed face, so it is as flat as the bed. Good for the film.
Strength:
- Inside corner wall/lip (80 mm and 66 mm, z = 2): the light's front face and edges seat in it. **Must stay sharp** (a chamfer here stops the VL49 seating); at most a 0.4 mm relief.
- [low] Retention only by 0.1 mm/side friction over 7 mm depth: it may slide off the light. Not a print problem, but consider a 0.5 mm interference rib or a tape tab; flagged as a design question.
- Layer direction: lip is bridged on the bed face, wall rises from it; loads (film clamp, pulling off) are shear on the lip: fine.

### polariser_bezel (lights.py: polariser_bezel, printed "flat, pins up"; rot (1,0,0,90))
Verdict: needs fix
Printability:
- [high] The print rotation is the wrong way round: the pins print pointing DOWN. With (1,0,0,90), z' = y, and the pins extend toward -y, so they are the lowest points. Checked in the STL: z levels 0 to 2.4 are the pins, the frame's lower face is at z = 2.4, total height 4.0. The whole 84 x 70 frame (the scan's "1680 mm2 span 70 at z 2.4") is a 2.4 mm-high floating frame resting on four 3 mm pins. It cannot print without supports (support under the whole ring). Fix: print rotation (1,0,0,-90) (the same as the sleeve), so the 1.6 mm frame lies on the bed and the pins point up.
- [low] A 6 mm wide x 1.6 mm thick frame, 84 x 70, is floppy but fine for a clamp; PLA or PETG both OK. 4 sharp inside edges of 9 mm at (-38, 30, 2), etc. are the pin bases: add a 0.4 mm fillet/chamfer to each pin foot (low value).
- Pin 3.0 into a hole of 3.1 nominal prints about a 2.9 hole: that is the press fit intended. Fine; tune on one.
Strength:
- Pins are 3 mm x 2.4, vertical (axial), loads small (film pressure only). Fine.

### ebox_tray (electronics.py: ebox_tray, printed floor down)
Verdict: minor
Printability:
- [med] Rocker hole 19.2 x 13.0 in the -Y wall prints as a 19.2 mm flat bridge (scan: roof at z 25.5, "span 1.8", but that is the wall thickness; the bridge is 19.2 mm across). Near the poor limit; a 0.3-0.5 mm sag would close the 13 mm height the rocker body (12.8) needs and the snap clips depend on the exact opening. Options: (a) chamfer the two top corners 1.5 mm (rocker corners are about R0.5, so there is a little room), leaving a 16 mm bridge; (b) accept and ream the top edge with a file; (c) print a test strip first. I recommend (b)+(c) since the opening is a snap fit (flagged as "must stay as dimensioned").
- [low] The recess pocket behind the rocker (24.2 x 18, 0.6 mm deep, from the inside face) is a 0.6 mm step: prints without issue.
- [low] USB window 14 x 10 (z 9.6-19.6 in tray frame; roof at print z 21.6): a 14 mm flat bridge. Chamfer the top two corners 3 mm at 45 deg (leaves an 8 mm flat) so it prints cleanly. Also check height against the plug (unsure, see below).
- [ok] Jack hole 11.2 with a flat on top (chord about 6.1 mm): bridge is short, the arcs either side overhang only about 1.2 mm beyond 45 deg. Fine.
- [ok] Cable entry: left slot 46 mm wide is open at the top (z 7.6 to top), so no overhang; the lid closes it. Top-edge slot 30 mm is also open at the top. No supports. Fine for printing; see strength note on strain relief.
- [ok] Debossed labels 0.4 deep on a vertical face print fine; 5 mm text with 0.6 stroke is legible.
- [low] Large part (147 x 104 x 37.6 with a 2 mm floor): PETG corners can lift; use a brim or mouse ears if it warps. Fits the 256 bed; keep the 18 x 28 mm front-left corner clear (the tab sits at x -73, so place it away from the corner).
Strength:
- [med] PCB bosses are d7 with a d4.0 insert hole: 1.5 mm wall for a heat-set insert (insert OD about 4.6 with knurls). Splitting risk when the insert goes in and when the M3 is tightened. Fix: boss d8 (wall 2.0; the board's copper-free radius is 4.1 at the fixing holes, so d8 = r4.0 still clears). Insert pockets are 6 deep, bottoming at the floor top, which is fine.
- [med] Floor/wall inside corners (scan: 100 mm at y = +/-50 and 81 mm at x = +/-59, z = 2 total about 360 mm). Nothing mates here (the board is 6 mm up on bosses). 3 mm 45 deg chamfer all round; 4 mm is also fine. The tray is a 2.4 mm wall box that gets knocked, so this is the sensible improvement.
- [low] Boss/floor corners: 2 mm chamfer ring at the foot of each d8 boss.
- [low] Tab/wall inside corners (24 mm each): the wood screw head starts about 2 mm from the wall, so at most a 1.5-2 mm chamfer. Tabs are 4 mm thick x 12 x 24 in the bed plane (layers parallel), root loaded in shear: fine.
- **Keep sharp:** the post/wall vertical inside corners (scan: 34 mm at (50,50,19) etc.). The lid's locating lip runs along the wall right next to the post and its cut-outs are only 0.3 mm from the post faces; chamfer material would foul the lip. Also keep the panel cut-out rims square (already protected by `_tray_keep`).
- [low] Cable entry has no strain relief: two motor cables leave through a 46 x 28 mm open notch. Add two 2 mm tie-wrap slots in the floor beside it (or a rib) so that a pull on the cable does not load the connectors. Not a print issue.
- Wall 2.4 around a 19.2 mm rocker hole thinned to 1.8: adequate for the 1.5-2 mm clip range; the bezel pushes in with a few N.

### ebox_lid (electronics.py: ebox_lid, printed top face down, lip up; rot (1,0,0,180))
Verdict: minor
Printability:
- [ok] The orientation is right: flat 2 mm plate on the bed, locating lip (2 x 2 ring) and the E-stop boss (d28 x 2) going up with no overhang. Vent slots (2 mm wide) and screw holes are vertical, so no bridging issue. The "roofs z 0.4" in the scan are the 0.4 mm deep STOP text recess in the bed face (spans 3.6-4.5 mm): bridges fine over letter strokes.
- [ok] E-stop hole d16.2 and the 4 lid screw holes are vertical. Rocker/jack are in the tray, not here, so the cut-outs the brief mentions all print cleanly in this orientation (the lid has no horizontal holes).
- [low] E-stop hole: 16.2 nominal for a 16 mm thread; vertical holes print 0.1-0.2 undersize in this project (tol_hole = 0.2 is not added here). Raise to 16.4 (or `ES_D = 16 + tol_hole + 0.2`) so the thread passes without reaming. Also add a 0.5 mm lead-in chamfer on the hole mouth.
- [low] STOP text on the bed face: 0.4 deep recess, so the first two layers have islands (O, P counters). Prints fine; the label is on the visible face, glossy bed finish.
Strength:
- [ok] Lid 2 mm, but it rests on the full wall rim, and the E-stop boss makes the button area 4 mm thick. A 30 N press is carried by the wall 17 mm away: fine. Plate is printed flat so the stress is along layers.
- [low] E-stop boss to plate corner (28 mm circumference, 2 mm high): 1.5 mm chamfer ring. The boss top (nut seat) must stay flat.
- **Keep sharp:** the lip's outer root corner (scan: 99 mm at z = 2): the lip fits 0.3 mm inside the tray wall, so chamfer material there would foul the wall's inner rim. A 1 mm chamfer on the lip's inner root is possible but gains little.
- [low] Lid posts: M3x8 through the 2 mm lid into a 6 mm insert is fine (8 mm total, no bottoming).

## Top fixes for this group
1. polariser_bezel: print rotation is wrong (pins down, 84 x 70 frame floating 2.4 mm in the air); change to (1,0,0,-90).
2. light_post: ear and web hang 2 mm above the bed (32 mm round roof, needs supports); extend ear back face from x = -8 to x = -10 (flush with the tube).
3. light_post: M4 nut pocket is cut outside the part (rotation sign); rotate +90 and put the hex into the ear back, with a 0.5 mm lead-in.
4. light_foot: the thumbscrew insert pocket (5.5 deep) breaks 0.65 mm into the post bore in a 4.85 mm wall; thicken the boss to OD 36.
5. light_post: tube wall only 2.4 mm under the thumbscrew; bore d12.8 or solid, and teardrop whatever bore remains (the d15.2 horizontal bore sags).
6. ebox_tray: rocker hole is a 19.2 mm bridge on a snap-fit opening; test-print the wall strip, round-chamfer 1.5 mm top corners or ream.
7. ebox_tray: PCB boss d7 leaves 1.5 mm walls round a d4.0 insert; go to d8.
8. ebox_tray: 3 mm 45 deg chamfer on all floor/wall inside corners (about 360 mm); keep the post/wall corners square (lid lip).
9. light_foot / light_plate: 6 mm chamfers at the boss/plate and web/plate roots; teardrop the M4 ear hole (plate) and the insert hole (foot).
10. ebox_lid: E-stop hole 16.2 to 16.4 for a vertical hole that prints undersize.

## Findings I'm unsure about
- light_post nut pocket and ear gap: derived from the code and checked against the STL (no hex levels, ear at z = 2.0), so I am confident; but I did not check how the M4 knob/bolt stack is meant to go, so the exact pocket depth/side should be confirmed against the assembly (which side the nut sits on). If the nut is meant to be on the plate side, the post should instead have a plain hole.
- ebox_tray USB window (14 x 10, z 9.6-19.6 in tray frame): the plug's centre height depends on how high the ESP32 devkit sits on its sockets (not in outline.json). If the board sits about 8 mm up, the plug centre is at about z 19 and the window top at 19.6 would clip the plug. Check against the real board.
- Rocker bridge: I think 19.2 mm bridges acceptably in PETG with fans, but I did not model the sag; hence the recommendation to test a wall strip first.
- Sleeve retention (friction only): I did not check how it is meant to stay on the light.


## Wave 2: form, function, collisions

Reviewed from `lights.py`, `electronics.py`, `rig.py`, `check_sweep.py` (the sweep includes the electronics box and the lights with the VL49, at pitch -45..+90, yaw 0), `outline.json`, `docs/assembly.md`, `docs/bom.md`, `docs/wiring.md`. Numbers are my own arithmetic from the code (not run in CAD). Light frame: post axis = z, tilt axis `zt = axis_z - 62`, light box x -48..+32 (centre x -8), y +-15, z from `zt+29` to `zt+95` (so the light centre is level with the pitch axis, good).

**Settled wave-1 open item (M4 nut side in light_post):** the nut goes in the BACK (outer) face of the post ear, the face away from the plate. The bolt path is: M4 from the plate side (knob_m4 on the plate ear's outer face at x = +8, its head in the knob), through plate ear, serrations, post ear, into the nut seated from behind. This is exactly how the camera head does it (assembly.md step 5: "M4 nut in the head block ear's outer pocket, M4x25 with a knob from" the other side). The code's intent is right and only the rotation sign is wrong (it cuts air at x -8 to -11.4). Wave 1's fix (ear back out to x = -10, rotate +90 so the pocket runs x -10 to -6.6) is correct. Bolt reach: knob seat x = +8 to nut face x = -10 is 18 mm, so M4x25 leaves 7 mm sticking out behind (harmless, nothing behind the ear; M4x20 would be only 2 mm proud, keep x25). **The same wrong sign is in `camera.py` head_block** (`nut.rotate(... -90)` then `translate(-ear_t - 0.01)`, the ear there also has nothing beyond x = -8, so that pocket is also in air). Not my group; the camera reviewer should check it.

### light_foot
Verdict: needs fix
- [med] Height range is not what the docstring says. The post sits on the bore floor at nominal (post bottom = bz+3 = bore floor), so it can only go UP, never down, and the thumbscrew (insert at bz+16, 13 mm above the post's bottom edge) falls off the end of the post once it is raised more than about 10 mm (the tube is open at the bottom). Real range is 0 to +10 mm, not +-15. Fix: boss height 24 to 36, insert at bz+28 (8 below the new top), and cut the post 15 mm shorter (`top` less 15) so nominal = 15 mm raised and the stand lowers 15 / raises 10 with the thumbscrew always on the tube. Combine with wave 1's OD 36 boss.
- [low] "Thumbscrews" in the BOM are plain M3x10 (assembly/bom). A socket cap cannot be nipped by hand and can't be reached by a key easily at the foot's side. Buy M3 knurled thumbscrews (or print a small knob) and note that M3x10 puts 5 mm of thread through the insert onto the post: OK.
- [med] The 4x20 wood screws are too long for 12 mm ply (see "Whole-stand / base" below).
- [ok] Position and clearance: foot centre 220 mm from the yaw axis at +-45 on the camera side; nearest light/sleeve corner is at about (116, 161) (radius ~198), the foot square is +-45 diag. My estimate of the closest approach to the pitch arms is above 25 mm (arm tip sweeps y <= ~130 at z far below the light band, and the light band z = axis +-33 is only crossed by arm points at radius < 50 whose y is small); the sweep check with the lights in place agrees (clear -45..+90).

### light_post
Verdict: needs fix (wave 1's items stand)
- [med] See the height note above (the post cannot go down).
- [ok] Light aim and height: with the foot placement in `rig.py` the light centre is at the pitch-axis height and faces the axis, but the light box is centred at x = -8 from the post, so the beam axis misses the yaw axis by about 8 mm sideways (computed). The user pans by rotating the post in the foot, so this is irrelevant in use; if the foot ever gets a hole moved (below), just re-pan.
- [ok] Tilt joint: 15 deg detents, plate corners are at least 18 mm from the axis so they stay clear of the 16 mm ear disc and 2 mm over the tube (the plate's lower corner only reaches the tube top at 90 deg tilt, which is not a useful setting).
- [low] The lights sit beside the camera, not in the line of sight: from the camera at y 250 the light is 81 deg off its beam axis (no direct flare); at the rail minimum (y 150) the camera is only about 49 deg off the beam, inside a wide panel's spill, so expect some veiling flare there. Hood the lens or keep the camera back of 200.

### light_plate
Verdict: needs fix (new, high)
- [high] **The 1/4"-20 screw head collides with the post's ear.** The screw goes up from below ("1/4"-20 x 3/8" from below") and its socket-cap head (about 9.5 diameter x 6.35 high) hangs under the plate at x = -8, y = 0, z from `zp-6.35` to `zp` = `zt+11.6` to `zt+18`. The post ear is a 32 mm disc at x -8..-0.5 centred on the tilt axis, so it reaches `zt+16` at y = 0: the head sits inside the ear disc (z 11.6..16, x -8..-3.25), and even if it were not, the plate tilts about that axis so the head would sweep into the ear. The gap above the ear is only 2 mm. The clash check misses it because the screw is not a vitamin ("no head recess" comment). Fix (pick one): (a) move the light and the hole to x = -14 (hole at x -14, head x -18.75..-9.25 clears the ear which starts at -8), i.e. change `_light_box` -8 to -14, plate x -28..+16, hole at x = -14, and rotate the foot placement 6 mm to keep the aim; head reach from below is then open (post tube is x -10..10 and lower); or (b) lift the plate 5 mm (`+2.0` to `+7.5` in `zp`) and re-run the tilt height. (a) is cheaper. Add the screw (d9.5 x 6.35) to `vitamins` so the check sees it.
- [med] Removing the light for charging: unscrew from below with a 3/16" hex key; with the collision fixed the head is reachable from below. The VL49's USB-C port position is unknown to me (not in the code or docs): check it is not on the face the plate/foot hides (the plate is only 44 x 36 so most faces are free) and that the sleeve (7 mm deep at the front) does not cover it. If the port is on the bottom edge near the front, the sleeve's 7 mm may block the plug: slide the sleeve off to charge.
- [low] The plate and web are fine for swapping lights; tilt is stiff enough (small moment, about 0.2 N m for 150 g at 14 mm).

### polariser_sleeve
Verdict: minor
- [med] Film size is under-specified and it will not fit as drawn. The film sits on the outside of the 2.4 lip and is clamped by the bezel, with four 3 mm pins at 4 mm in from the outer corner. The inner window is 72.2 x 58.2; the clear film area between the pins is only 73.2 x 59.2, i.e. 0.5 mm of overlap per side: not enough to retain and impossible to cut that accurately. Fix: cut each film to the full 84 x 70 and punch four 3.2 mm holes at 4 mm in from each corner (a 3 mm leather/hole punch works; the film edge strip is 2.4 mm), and add this to the assembly text (it says only "Film frame over the front").
- [ok] Cross-pol rotation: the light films do not need to turn 90 deg. The camera side has the rotatable film disc (polariser_uni, ring with 10 deg scale), which is what you turn to the extinction angle. Cut both light films with the same orientation (axis parallel to the long side of the frame); the sleeve is 84 x 70 not square, so a 90 deg film turn in the frame is not possible anyway.
- [low] Wave 1's friction-only retention note stands; a 0.5 mm rib on the inside of one side is cheap.

### polariser_bezel
Verdict: needs fix (wave 1's print-rotation fix stands)
- [low] Pin length: with wave 1's 2.2 mm pins and 2.0 mm holes, the pin enters the lip only 1.8 mm (2.2 - 0.4 film gap), leaving 0.2 mm of cap; fine, but state it as "pin 2.4 total, hole 2.2 deep, cap 0.2" is no better. Keep 2.4/2.0 as in the code (cap 0.4 after the hole depth change) rather than shortening the pin. Either choice is workable; do not do both.

### ebox_tray
Verdict: minor, with one fit fix
- [med] **USB window is probably too low.** It spans z 9.6..19.6 in the tray frame (board top is at 7.6, so zb+2..zb+12). A DevKitC on female headers sits about 8.5 mm above the PCB, so the micro-USB socket centre is at about zb+11.5 and a moulded plug body (about 8.5 high) spans zb+7.5..zb+16, which the window top at zb+12 cuts. Fix: window z zb+3..zb+19 (16 high) and 14 wide, with 4 mm 45 deg chamfers on the top two corners (keeps wave 1's bridge fix). Re-check against your actual board and plug before printing.
- [ok] PCB fit: board 98 x 69 sits inside a 118 x 99 cavity, 10 mm each end for the 9 mm lid posts (the posts clear the board by 1 mm at x = -1 and x = 99, and the boss d8 at (4,4) etc. clears the keep-clear zones). Boss height 6 and the 25 mm tallest part (heatsink) leave 3 mm to the lid underside (35.6). Good.
- [ok] Wiring entry: both motors through the 46 x 28 mm slot on the left (the board's left edge, MY/MP, and J1), home sensors through the 30 mm slot on the +Y edge (nearest the rig), power through the jack at the rear, USB on the right. The 12 V lead goes up the 10 mm side gap, which is also where both motor plugs' cables sit: tight but it works with a locking XH plug. Strain relief is wave 1's item.
- [low] Rocker terminals reach y = -7.4 (6 mm margin to the board edge). QC receptacles add 8-10 mm, so use soldered, heat-shrunk joints or right-angle tabs; the bay is empty but a straight QC plug would foul the board's bottom edge.
- [low] Cooling: lid slots over both drivers and the ESP32 with 3 mm to the heatsinks; passive, at 800 mA RMS and a ply-sitting box that is fine (firmware.md says "safe and cool"). The cable notches also leak air in. No change needed; if you raise the current to 1.2 A add 4 slots in the +Y wall near the drivers.
- [low] Base fixing: tabs have a plain d4.5 hole and no countersink, while the BOM calls for countersunk 4x20: use pan heads (d8 fits the 12 mm tab with 2 mm to the wall) or add a 90 deg countersink. 4x20 is also far too long (see below).
- [low] Place on the base: the box is at x 51.6..174.4 world, y -180..-77, so it overlaps the swing circle in y (|y| < 105 at the box-top height) but not in x (the yaw housing is |x| <= 28, the cradle arms' lowest points never reach z = box top at |y| > 32), and the sweep check in `check_sweep.py` includes the box and passes. The `rig.py` comment says "y -111..-189" but the placement gives -180..-77; update the comment so nobody "fixes" it back. Rocker and jack face the rear (-Y), so you must reach behind the rig to switch on; accepted by the design.

### ebox_lid
Verdict: minor
- [ok] E-stop: hole d16.2 (wave 1: 16.4), boss d28 x 2 at (64, -13) over the bay with the 18 x 18 x 16 contact block below, clearing the board's edge (boss reaches y = +1, 1 mm above the empty bottom strip, parts under it start at y 23). Reaching it: from the camera side you reach across about 250 mm and past the +X pitch arm region; from the side (x about +200 world) it is clear of the arm sweep (tip at pitch +90 is at z = axis, the button is 117 mm lower). Fine.
- [med, function] The E-stop only drives IO18 (a firmware stop). It does not remove 12 V or the drivers' EN, so a hung ESP32 will not stop the motors. If this is meant as a real safety stop, wire its second NC contact in series with the 12 V lead after the rocker, or into the driver EN line. The lid and boss already have room (two-contact blocks are the same size). At least label it "PAUSE" in the docs if left as is.
- [ok] Lid fixing: 4 x M3x8 at the corners, 9 mm posts, 0.3 mm lip; the lid spans 118 x 99 with a 4 mm boss over the button, which is stiff enough for the 30 N press. No extra fixing needed.

### Whole-stand / base
- [med] **Wood screws 4x20 are too long for the 12 mm ply** (BOM: "4x20 countersunk, 20: uprights 8, light feet 8, rail 4"). A foot is 6 mm thick, so a 20 mm screw goes 14 mm into the ply; the ply is 12 mm with a 2 mm locating pocket under the foot, i.e. 10 mm left under it, so the tip comes out 4 mm through the underside, where the cable channels and the table are. For the ebox tab (4 mm) it comes out about 6 mm. Fix: 4x12 for the ebox tabs and 4x14 for the light feet (tip 2 mm short of the underside; check the uprights the same way, not my group), and add the 2 ebox-tab screws to the BOM count.
- [med, untested] Stand vs camera at the near end of the rail: the sleeve's inside corner is at about (116, 161). At rail_min (150) the cradle/universal jaws and a large phone are right alongside it (gap to the phone edge 116 - 76 = 40 mm, less the cradle offset and the jaws' width). The sweep only places the camera at cam_dist 250. Run the clash with the camera at 150 and the widest phone before relying on 150; otherwise raise rail_min to 180.
- [low] Light foot pockets, foot at 220 mm: no clash with the 250 mm platter (it reaches radius 125, the sleeve is at 198+).

## Top fixes (wave 2)
1. light_plate: the 1/4"-20 screw head (9.5 x 6.35, under the plate at x = -8) collides with the post's ear disc; move the light and hole to x = -14 (or lift the plate 5 mm) and add the screw as a vitamin.
2. Base fixing: 4x20 wood screws are 4-6 mm too long for 12 mm ply with 2 mm pockets; use 4x14 (feet) and 4x12 (ebox tabs), add a countersink or pan heads on the tabs, add 2 to the BOM.
3. light_foot / light_post: the post can only go up (about +10 mm before the thumbscrew leaves the tube); boss 36, insert at bz+28, post 15 shorter so the range is -15 / +10.
4. ebox_tray: USB window is probably 4 mm too low for a DevKitC on sockets (z 9.6..19.6); make it 16 high from zb+3 with chamfered top corners; confirm against the real board.
5. Polariser: film must be cut 84 x 70 with four 3.2 mm punched holes (the gap between the pins gives 0.5 mm overlap); rotation is done on the camera disc, not on the lights. Add to assembly.md.
6. light_post nut pocket: nut goes in the BACK face of the post ear (knob on the plate side); wave 1's fix is right; camera.py head_block has the same wrong sign.
7. ebox_lid: E-stop is software-only (IO18); put a second NC contact in the 12 V or EN line, or label it as pause.
8. Check the camera cradle against the stand at rail_min 150 with the widest phone (not covered by the sweep).
9. Rocker QC terminals: 6 mm margin to the board edge, use soldered/right-angle tabs.
10. rig.py comment on the ebox y-range is wrong (-180..-77, not -111..-189).

## Conflicts with wave 1
- Wave 1's boss OD 36 for light_foot does not conflict, but combine it with the taller boss (36) in fix 3 so the insert is not placed twice.
- Wave 1 sleeve fix (pin holes 2.0, pins 2.2) is off by arithmetic: the pin only enters 1.8; keep the code's 2.4 pins and shorten only the holes to 2.0 (cap 0.4), or leave both.
- Wave 1's USB window chamfer (3 mm top corners, leaving 8 flat) must be combined with the taller window in fix 4 (use 4 mm on a 16 mm window).
- Wave 1's "6 mm chamfer at boss/plate" and "d8 bosses" and "3 mm tray chamfers" are all compatible with the above; keep the post/wall corners square (lid lip). No wave 1 fix breaks a fit.

## Wave 3 (fixes) (10 Dec 2026)

Files: `cad/scripts/parts/lights.py`, `cad/scripts/parts/electronics.py`. No params.csv rows changed (new constants are in the scripts).

**light_foot**: boss OD 30 -> 36 (BOSS_D), boss height 24 -> 36, insert/thumbscrew at bz+28 (8 below the new top), insert and M3 holes are teardrops via cut_checked (insert 5.5 deep ends 2.35 mm from the bore), 0.8 mm lead-in on the bore mouth, 6 mm inside chamfer (c_in) boss/plate.
**light_post**: tube 15 mm shorter at the bottom (POST_RAISE 15: post bottom sits 15 above the bore floor at nominal, so range is -15 / about +8 before the screw reaches the tube end, not +10: bottom at bz+18, screw at bz+28); bore d15.2 -> d12.8 (wall 3.6) as a teardrop; ear and web extended 2 mm back (ear_t+2 = 10) so the ear back face is flush with the tube's tangent plane and lies on the bed; M4 nut pocket redone with B.hex_pocket from the back face (x -10 into the ear, 3.4 deep, lead-in 0.6) + cut_checked (it now has material); M4 hole teardrop; 3 mm c_in (serrations protected). M4x25 still right (18 mm to the knob seat + 7 proud).
**light_plate**: light and 1/4"-20 hole moved to x -16 (not -14: with the ear back at x -10 a d9.5 head at -14 would still overlap the ear by 0.75 mm; at -16 the head spans -20.75..-11.25), plate x -30..+14; M4 hole teardrop; 6 mm c_in; the screw head (d9.5 x 6.35) added to vitamins as `screw_qtr20` (no clash).
**polariser_sleeve**: pin holes 2.2 -> 2.0 deep (cap 0.4); pins kept at 2.4. **polariser_bezel**: rotation (1,0,0,-90) checked: frame (1.6) on the bed, pins up, 4.0 total, no overhang faces in review.
**ebox_tray**: PCB bosses d7 -> d8; 3 mm c_in on floor/wall and boss/floor inside the box only (post/wall corners, panel cut-out zone and tabs protected); USB window now z zb+3..zb+19, 14 wide, 4 mm chamfered top corners; rocker hole top corners chamfered only 0.3 mm (a larger chamfer clashes with the rocker body corners: 1.5 gave 2.6 mm3, 0.6 gave 0.16 mm3), so the 19.2 mm bridge stays: test-print a wall strip / ream (as wave 1 advised). Not done: tie-wrap strain-relief slots (low), countersink on tabs (BOM: use pan heads).
**ebox_lid**: E-stop now for a 22 mm 2-pole button: hole 22.5 (22.3 + 0.2 print shrink) with a 3 x 1.4 anti-rotation notch toward +Y, 0.5 lead-in on the bed face, boss 28 -> 32 (panel 4 mm), button moved to ES_X 60, ES_Y -10 (the 40 mm head stays on the lid), STOP label moved to +28 mm, vitamin button updated (head d40, nut d30, 26 x 22 x 18 contact block, ES_BELOW 24 so the lead still clears the PCB). 1 mm c_in at the boss root only (lip root stays sharp).

Remaining sharp inside edges (must stay): serration roots (mating), sleeve wall/lip (film seat), tray post/wall corners + panel rims (lid lip), lid lip root, bore mouth/nut seats. Review's overhang faces left: bore teardrop roofs (45 deg), lid hole lead-in cone (0.5 mm at 45 deg), tray cable-entry notches.

Other modules / docs: rig.py light foot aim: the light centre is now 8 mm further -x in the post frame (was -8 -> -16), so re-aim/pan; ebox y-range comment in rig.py is wrong (-180..-77). assembly.md/bom.md: post raise (set at +15 nominal, range -15/+8), film 84 x 70 with four 3.2 holes, 4x14 light feet / 4x12 ebox tabs wood screws, 22 mm 2-pole E-stop with the nut on the lid boss, M3 knurled thumbscrew.

Final lines: lights build "all parts valid and fit the bed", no warnings; clash lights: "no clashes"; clash electronics: "no clashes"; review: lights 0 flat-topped holes, electronics 0 flat-topped holes.
