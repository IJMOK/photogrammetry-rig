# Review: holders, jigs, coupon (10 Dec 2026)

Modules: cad/scripts/parts/holders.py, jigs.py, coupon.py. Reviewed from source, docs/print-review.md and cad/out/review/*.png. Nothing edited.

Common to every holder (shared `bayonet.plug`, all print plug-down, bed = plug bottom):
- Lugs (z 2-5, 2.5 mm radial) have a flat underside bridging 2.7-5.5 mm (the scan's "3 roofs" on every holder): fine, under the 10 mm rule. Left alone.
- Bayonet lugs, the 5 deg trailing nub (about 1.3 mm wide at r 14.5, only ~3 perimeter lines: it may print soft, check on the first coupon-fitted plug), detent bump 0.5 and the entry/lock grooves are fits: flagged, not touched.
- Every holder with a stem/post/collet standing on the plug has a sharp 90 deg inside corner where the stem meets the plug-top ledge (scan: "50 at (-9,0,9)", i.e. the 2*pi*8 ring at z 9). That is the root of a vertical cantilever, and a sideways knock or the pitch tilt bends it with tension along Z, i.e. across the layer lines. The ledge is free (the plug top is flush with the socket mouth; nothing mates with the annulus above it), so a 45 deg chamfer/gusset is allowed there (sizes per part below).

---

### holder_cup (holders.py: holder_cup, printed plug down, cup up)
Verdict: minor
Printability:
- [low] The 45 deg flare cone (d18 to d40 over 11 mm) is exactly at the limit; the renderer shows it as orange with red slivers, which is just triangulation noise on a true 45.0 deg face. It will print, but the underside will be rough. Optional: make the cone steeper from horizontal, e.g. 14 mm tall for the 11 mm radial run (52 deg from horizontal).
- [low] Ribs (8 x 1.6 wide, 2.5 tall, r 4 to 20) are 4 lines wide, fine. Cup wall 2.0 mm, floor 2 mm: fine.
Strength:
- [med] Stem d18, 8 mm tall on the plug, is the weak neck: stem/plug-top ledge is a sharp inside corner (57 mm long ring at z 9) and the load (cup + object hung off-axis, plus pitch tilt) is bending with tension across layers. Proposed: 2.5 mm 45 deg chamfer on that ring (ledge is r 9 to 11.9, leaves 0.4 mm flat). Stay clear of the socket mouth (do not let the chamfer reach below z 9).
- [low] Stem/flare junction (z 17, 57 mm ring) is a 135 deg concave corner, mild; leave.

### holder_collet_3 / holder_collet_5 / holder_collet_8 (holders.py: _collet, printed plug down, fingers up)
Verdict: needs fix
Printability:
- [low] Slits (1.2 mm wide, open at top, 14 mm deep, 4 of them at 45 deg) print as vertical gaps: no overhangs, no bridging. A 1.2 mm gap is 3 lines wide, OK; just make sure the slicer does not "close gaps" (gap-closing off, or give 1.4).
- [low] Bore is vertical and blind (bottom at z 7, inside the plug): fine. Bore diameters 3.3 / 5.3 / 8.3 are fits: leave.
- [low] 1 mm lead-in cone at the mouth is already there (45 deg, flares outward): fine.
Strength:
- [med] The fingers are vertical cantilevers and the collar bends them radially, so the bending tension runs along Z = across the layer lines: the weakest direction in PETG (about 20-30 MPa). Estimate for the 5 mm collet (wall 5.35 mm, quarter-arc finger about 12 mm wide, E about 1.2 GPa across layers): closing the bore 0.4 mm radially on a 4.5 mm shank needs about 100 N per finger if the load were at the free end, and the collar sits only 1-8 mm below the top, so the lever is shorter and the force and root stress are higher (order 25-50 MPa). The 3 mm collet (wall 6.35) is stiffer still; the 8 mm (wall 3.85) is the gentlest. Likely outcome: fingers too stiff to clamp the thin end of the range, or cracking at the slit root after a few cycles. Proposed (keeps the bore and plug fits): (a) lengthen the slits to 18-20 mm (COL_H 22 is enough; stress scales roughly with 1/L^2), (b) thin the finger wall by turning the outside down to about bore + 7 mm (4 mm wall) for the slit length, keeping the collar ID fit by making the thin section a step above the collar seat, or at least (c) put a 3 mm hole (horizontal axis, teardrop) or a 1.5 mm radius round at each slit root so it is not a sharp notch. Do (a) first: it is the cheapest.
- [med] Slit roots are sharp flat-bottomed notches (stress raiser at the point of highest bending). See (c) above.
- [med] Stem/plug-top ledge inside corner (50 mm ring at z 9, ledge r 8 to 11.9): 3 mm 45 deg chamfer all round; it carries the whole side load of anything gripped. Does not touch the socket.
- [low] The 4 collet vertical walls beside the slits: nothing to change.
- Note for 3 mm collet: wall is 6.35, so it is the stiffest and most likely to crack before closing; consider longer slits specifically there.

### collet_collar (holders.py: collet_collar, printed flat, ring axis vertical)
Verdict: needs fix
Printability:
- [high] The M3 nut pocket is deeper than the lug allows: pocket hex AF 5.7 with a vertex up gives 6.6 mm across corners (z), lug height h = 7.0. That leaves 0.2 mm of roof and floor at the vertex, i.e. the pocket will break through or print as a stringy skin, and the nut will not be captured. Proposed: raise the collar height h from 7 to 9 mm (wall 1.2 above and below the 6.6 vertex; the collar still sits inside the 14 mm slit zone: collar then spans top-10 to top-1). Keep a vertex up (pointed roof): it already is (rot 30 then -90 about X puts vertices at +/-Z), do not change that.
- [low] Nut pocket has no lead-in chamfer: add 0.6 mm x 45 deg at the mouth on all six sides (y = +6 face).
- [low] M3 clearance hole (d3.4, horizontal as printed) has a round top that sags. At 3.4 mm this is marginal, so a teardrop (point up) or flat top is cheap: teardrop the 3.4 hole.
- [low] Scan shows the screw-head side (y = -6) as a plain face; M3 head (5.5 mm) sits on the lug face, which is only 10 mm wide in x: fine.
Strength:
- [med] Where the screw lug meets the ring there are two vertical sharp inside corners (7 mm tall at about x 10.4, y +/-6; scan "6 at (7,-6,3)"). Under clamp load the lug arms bend there; add a 3 mm fillet or 45 deg chamfer on both, full height. Nothing mates there.
- [ok] Ring hoop stress is along the layers (flat print): good. Lug halves 5.2 mm thick each side of the split: fine. Wall at the nut pocket in x (about 1.65 each side) is OK.
- The ring ID (16.3) and the split width (1.6) are fits: leave.

### holder_clamp (holders.py: holder_clamp, printed plug down, prongs up)
Verdict: needs fix
Printability:
- [high] Finger tabs (8 x 12 x 3, one each side at z about 18.5) have a flat underside that overhangs about 7 mm as a one-sided cantilever (scan: two faces, 84 mm2, span 7.0, red in the render). That is worse than a bridge: it will droop and curl. Proposed: add a 45 deg gusset under each tab running from the tab's outer end back to the prong (tab becomes a trapezoid / wedge about 7 mm deep), or make the tab underside a 45 deg chamfer.
- [med] The tip gap is only 0.4 mm (x_tip = +/-0.2) over a 12 mm width and 34 mm of prong. With a 0.4 nozzle and slight over-extrusion the tips will likely weld together. Proposed: 0.7-0.8 mm gap at the tip (x_tip +/-0.4), or print the first test with a knife slit cleaned. The preload is a fit: flagged.
- [low] Serration grooves (4 x 0.8 deep, 2 mm pitch) have a 0.8 mm horizontal ceiling: OK. Tip surfaces are 3 mm thick: OK.
- [low] Prongs lean only 9.7 deg from vertical: no overhang. Fine.
Strength:
- [high] Each prong is a 3 mm thick cantilever flexing about its root, so the bending tension at the root runs along Z across the layer lines. Opening the tip by about 2.3 mm (5 mm item) gives root strain about 0.9% (stress about 10-13 MPa on a smooth beam, E about 1.2 GPa), and the root is a sharp inside corner (prong face meets base: scan "12 at (6,0,13)"), which can double or triple that. That is at or above the interlayer strength of PETG: expect it to crack at the root within some tens of cycles. Proposed: 4 mm radius fillet (or a 4 x 4 mm 45 deg chamfer) on the outer face of each prong root, and a 3 mm fillet on the inner root corner; consider thickening the prong to 3.5 mm in the lower third (taper) so the strain is spread. If this is still marginal, the only real cure is printing the prongs lying on their side (needs the holder in two pieces).
- [med, functional, unsure] "Squeeze the tabs to open" does not look right from the geometry. The prongs lean in like an inverted V and the tabs are on the outer faces at z+6. Pushing both tabs inward rotates each prong about its root inward, which moves the tips inward too (they are already touching) and would clamp tighter. To open the tips the tabs would have to be pulled outward / apart, or the tabs be placed on the other side of a pivot. Ask Rob whether the tabs are meant to be pulled apart rather than squeezed; it affects where the gusset and fillets should go.
- [low] Base disc d20 x 4 mm with the prongs 0.5 mm into it: the prong-root/base junction is the same corner as above.

### centring_gauge (holders.py: centring_gauge, printed plug down, point up)
Verdict: minor
Printability:
- [ok] 45 deg taper to the post, 45 deg outer cone of the cup, fins standing on the cup inner cone, 35 deg point: no supports. Cup wall 1.7 mm, fins 1.2 mm (3 lines): fine.
- [low] Tip flat is 1 mm wide (2-3 lines) at the top of a 14 mm tall 35 deg cone: it is accurate in z (the point's height IS the measurement), so check the printed height with calipers; set the first layer/layer height so H = 72.0 is an integer number of layers (0.2 x 360).
- [low] V-groove at the rim (0.4 deep, 0.8 wide, at H): tiny, may fill in or wander by a layer. It is a reference mark: check on the first print.
- [low] Nothing nameable as a hex or screw hole here.
Strength:
- [med] Post is a slender (d10, about 55 mm long) vertical stick that snaps across the layers if knocked, and the base of the post is a sharp 135 deg inside corner at the top of the taper (scan: "31 at (-4,1,16)"). Proposed: 2 mm fillet/chamfer at the base of the post (also at z 66, junction with the cup cone, 31 mm). The base is an aid, not a load path, so only a moderate concern: keep as is if it is only used on the bench.
- The 135 deg corner at the top of the post: mild.

### level_plug (holders.py: level_plug, printed plug down, plate up)
Verdict: OK
Printability:
- [low] The pyramid X-faces are exactly 45 deg and the Y-faces about 72 deg from horizontal, so no overhang beyond the limit; plate sits flush with the top of the pyramid so there is no overhanging plate edge. Good.
- [low] Internal cavity ceilings are bridged over 8.4 mm cells (scan: six faces, span 8.4): under the 10 mm rule, and the plate above is 4 mm thick, so the reference top surface will be fine. The cavity is closed; slicers handle it, but the 0.6 mm debossed marks (arrows, ticks) are fine.
- [low] Tick marks are 0.8 mm wide (2 lines): they may print shallow; a 1.0 mm wide tick would be safer.
- Channel walls (1 mm deep, 20 mm wide) and marks are intentionally sharp (SOFTEN keep): must stay sharp.
Strength:
- OK. Skin 1.6 mm normal at 45 deg, X rib and 5 Y ribs; plate 4 mm solid. The scan's 167 "sharp inside edges" are inside the closed cavity and do not matter.
- [low, unsure] Absolute level accuracy is set by how the plug sits in the socket (lug groove clearance 0.3 over a 3 mm groove at 24 mm diameter gives about 0.7 deg of play) rather than by the print: not a printing fault, but note it if the reading needs better than 1 deg.

### flip_dowel (jigs.py: flip_dowel, printed standing up, 6 mm dowel, 12 mm long)
Verdict: OK
Printability:
- Plain 5.95 mm cylinder with 0.6 mm chamfers both ends: bed-end chamfer is the elephant-foot guard, top chamfer is the lead-in. Nothing to do.
Strength:
- Standing up means shear across the layer lines at the board interface; for a 12 mm jig dowel that is fine, and standing up gives the best roundness. May become obsolete when the ply base moves to one-side milling; no changes recommended.

---

## Coupon (one-off fit-test prints, light check only)

### coupon_plate (coupon.py: plate, printed flat)
Verdict: OK
- [low] A 124 x 106 x 1.2 mm plate is thin and may warp at the corners; use a brim or print it slowly. Bed 256: fits.
- Holes with vertical axes (inserts, D-bores, hex sockets, 608 seats, M8 holes): no sag issue. Gear pegs d6 x 13 are slender but only used for a fit test. Engraved labels 0.4 deep, 3.2 high on a 1.2 mm plate: legible but thin; fine.
- Fits (insert, D-bore, hex, 608, M8, bayonet socket) intentionally varied: not to be touched.

### coupon_gear15 / coupon_gear20 (coupon.py: gear15 / gear20, printed flat)
Verdict: OK
- Herringbone 25 deg helix, printed flat: flanks lean 25 deg from vertical, no overhang over 45 deg; the centre V is the standard herringbone arrangement. Bore (peg 6 + tol_fit + tol_hole) is a fit. Not scanned (1500-2000 edges): judged by the source only.

### coupon_bay_plug (coupon.py: bay_plug, printed grip down, lugs up)
Verdict: OK
- The lugs now hang as 2.7-5.5 mm bridges after the flip (scan: three small roofs), fine. Grip flutes (12 x d3) fine. 75 mm sharp ring at the grip/plug junction is a fit-test part; ignore. Bayonet lugs/nub: fits.

### coupon_bay_test (coupon.py: bay_test, printed flat, sockets up)
Verdict: OK
- Three bayonet sockets with different detent bumps (0.4/0.5/0.6) on a 1.2 mm plate: the 6 roofs of 4-8 mm span (groove ceilings) are small bridges, fine; the 110 mm "sharp" rings are the socket floor corners and must stay sharp (fit). The thin plate may curl; use a brim.

---

## Top fixes for this group (ranked)
1. collet_collar: raise h from 7 to 9 mm (the vertex-up M3 nut pocket is 6.6 mm tall, leaving only 0.2 mm roof/floor), add 0.6 mm lead-in on all six pocket edges, teardrop the d3.4 screw hole.
2. holder_clamp: add a 45 deg gusset under each finger tab (7 mm flat cantilever overhang), and confirm with Rob whether the tabs are meant to be squeezed or pulled apart.
3. holder_clamp: 4 mm fillet/chamfer on both root corners of each prong (bending tension is across layers there), and widen the 0.4 mm tip gap to 0.7-0.8 so the tips do not weld.
4. holder_collet_3/5/8: lengthen the slits to 18-20 mm and radius the slit roots (stress at the root is across the layers; fingers are too stiff for a 0.4 mm closure); 3 mm chamfer on the stem/plug-top ledge.
5. holder_cup, centring_gauge, level_plug and the collets: 2.5-3 mm 45 deg chamfer on the stem/plug-top ledge ring (the cantilever root, free of any mating surface).
6. collet_collar: 3 mm fillet on the two vertical lug/ring inside corners.
7. centring_gauge: 2 mm fillet at the post base; verify printed tip height H = 72.0.
8. holder_cup: steepen the flare cone a little (from exactly 45 deg) for a cleaner underside.

## Findings I am unsure about
- holder_clamp "squeeze to open": judged only from the geometry in holders.py (prongs lean inward, tabs on the outer faces, no separate pivot). If the physical part works differently, the tab gussets still apply but the root-fillet size should be rechecked.
- Collet finger stress numbers are hand estimates (E, closure, lever length assumed); the direction of the problem (tension across layers) is certain, the magnitude is not. A test with the 3 mm collet and a 2.5 mm shank would tell.
- level_plug lug/groove play contribution to reading accuracy: judged from params only.
- I did not render extra views or measure the STL mesh beyond the bounding boxes; the collar nut pocket dimensions come from the code (hex_prism AF 5.7, h 7).


---

# Wave 2: form, function, collisions (10 Dec 2026)

Reviewed from holders.py, jigs.py, coupon.py, bayonet.py, turntable.py (socket_boss, holder_hex_key), pitch.py, rig.py, params.csv, clash.txt. Nothing run, nothing edited except this section.

## Frame numbers used below (all z relative to the plug bottom = socket floor)
- Platter top is at z +2; socket mouth / plug top at z +9; pitch axis at z +72.0 (axis_z 101.6 - plug bottom 29.6; obj_centre_h 70 above platter top). `gauge_tip_h` gives 72.0 and agrees.
- Top of each holder: cup rim 35 (blob floor at 30); collet top 31; clamp tips 46.5 (grip band 38.5-46.5); hex-key column top 34 (key stands out of it); level plate top 36; gauge tip 72.
- So the wing (76 mm, centre 38 up from its base) lands its centre at: cup about 68-70 (floor 30 + 38, less blob embed; 2-4 mm below the axis: good); hex key holder: set by how far the glued key stands out (column top 34, so 38 mm of key + wing; check the wing centre lands at 72 before gluing); collets: set by shank length (nothing stops a shank at depth: bore floor is z 7, so a shank pushed home sits 7 above the bottom); clamp: see below, it is the one that misses.

## Bayonet vs socket_boss (applies to every holder)
Checked plug() against socket_tool() and socket_boss (SB_FLOOR 2, depth 9):
- Plug R 11.9 in bore R 12.15 (0.25 radial); lug R 14.4 in slot R 14.65; lug z 2-5 in groove z 1.85-5.15 (0.15 axial each side); plug length 9 = socket depth, so every holder top is flush with the mouth. Consistent: the plug bottom sits on the floor and the lugs are exactly at groove height (floor offset SB_FLOOR matches the tool translate). No fault.
- Travel is 45 deg, not a quarter turn (docs call it quarter-turn; harmless). Groove spans 30 + 2.3 + 45 = 77 deg per lug, under the 120 deg pitch, so no groove breaks into its neighbour. Hard stop leaves 1.2 deg of margin past the locked lug: fine.
- Detent: bump R 14.15 (r_lug - 0.5) sits at a+27.5 deg; the trailing nub (R 14.4, 5 deg wide) rests at a+30..35 after the turn, so it clicks past the bump with 0.25 interference; the relieved lug body (R 13.8) clears the bump. Geometry is right. Direction of spin: the yaw gear turning the platter anticlockwise would drag the socket away from a lagging holder back towards the entry slot (only the detent holds); clockwise accelerations push it onto the hard stop. Keep yaw accelerations modest anticlockwise, or note it in the scan settings.
- [med, unsure] Tilt/wobble: the plug is a 9 mm tall slip fit (0.25 radial play) and the only other constraint is the 0.3 vertical lug play. That allows roughly 0.6-1 deg of rocking, i.e. about +-1 mm at the object centre 63-72 mm up, and gravity picks a different resting lean at each pitch. For photogrammetry the object then moves up to a millimetre relative to the platter targets between pitch stations. Proposed (needs the coupon bay_test run to confirm it still turns by hand): a 3 deg wedge on the groove ceiling so the twist pulls the plug down onto the floor, or lug_h 3.0 against groove 3.15 (c is shared by all fits, so do it via a groove-ceiling ramp, not by changing tol_slide). The hex-key holder has the same play; compare nothing there, it shares the plug.
- Same play affects level_plug (below).

## Collisions (what the clash/sweep do not cover)
- The holders and the hex-key holder are not in the sweep: rig.placements returns [] for module "holders", and check_sweep.py's `moving` list omits holder_hex_key. clash.txt "holders: no clashes" only tests collet_collar vs holder_collet_5 (all other pairs are in CLASH_SKIP, correctly, being alternatives). So there is no machine check of any holder or object over the pitch sweep.
- By hand: legs are at |x| >= platter_max_d/2 + 8 = 133, uprights beyond that, light stands at radius 220, camera at 250. The worst holder reach from the pitch axis is: cup rim sqrt(37^2 + 20^2) = 42; collar lugs 19 off axis and about 50 below the axis: 53; level plate corner sqrt(30^2 + 15^2 + 36^2) = about 50; clamp 30 off the axis to the base. A 76 mm wing turning on yaw sweeps radius about 40 about the axis crossing. All are over 90 mm clear of the arms and nearer to nothing else. No collision for any holder or the wing over -45..+90 and any yaw. Only if the object were more than about 125 mm from the crossing (250 platter, big object) would it matter.
- Add the holders and the wing (a 76 x 31 x 5 box at the axis) to check_sweep so this stays true when something changes; cheap.

---

### holder_cup
Verdict: OK (minor)
- [ok] Function: Blu-Tack floor at z 30, rim 35; a wing blobbed on its end has its centre about 68-70, 2-4 mm under the axis. Best match to the axis of any holder here. Cup d36 inner, 8 ribs: fine. Bayonet as above.
- [low] Wave 1's idea of a steeper flare (14 mm tall instead of 11) raises the floor by 3 mm to 33: that moves the wing centre to about 71-73, nearer the axis. Do it; no conflict.
- [low] Turn-by-hand: d40 cup is an easy grip for the 45 deg turn.

### holder_collet_3 / _5 / _8
Verdict: needs fix (together with collet_collar)
- [high] The collar cannot close the bore enough, independent of finger stiffness (wave 1 worried about stiffness; this is a separate and larger problem). Fingers OD 16.0 sit in a collar ID 16.3. The collar closes only by its 1.6 mm split: ring perimeter shrinks 1.6 mm, so ID goes from 16.3 to about 15.9 (inner perimeter shortens by 1.6 x 8.15/10.1 = 1.3 mm), after using 0.3 of that just to touch the fingers. The fingers can therefore be pushed in by only about 0.1 mm diametrally, so the bore shrinks from 5.3 to about 5.2. The design intent is to grip shanks nominal -0.5 .. +0.2, which needs 0.3-0.8 mm diametral closure. As drawn it grips nothing below about nominal +0.1. The four 1.2 mm slits could take 4.8 mm of perimeter closure (OD to about 14.5), so the fingers are not the limit; the collar is. See collet_collar for the fix. If the collars are not changed, the slit/finger fixes of wave 1 achieve nothing.
- [med] Grip depth: the collar is at top-10..top-1 with slits 14 deep; fine. Wave 1's slit lengthening (18-20 mm) is compatible: slit bottom stays above plug-rel z 11, above the plug mouth at 9 and the bore floor at 7.
- [low] Object centre: the shank sets it. Give a guide: shank end proud of the collet top by 72 - 31 = 41 mm minus half the object's length; add to the holders doc.
- [low] No stop for shank depth other than the bore floor at z 7 (24 mm deep): fine.

### collet_collar
Verdict: needs fix
- [high] Closure too small (see collets): split 1.6 mm gives about 0.1-0.2 mm of squeeze. Proposed: split 5 mm (gives about 1.3 mm perimeter-equivalent diameter closure, ID to about 15.0; still enough room not to bottom out before the 0.8 mm needed for a nominal -0.5 shank plus the 0.3 initial clearance), collar ID 16.2 (finger OD + tol_fit; 16.3 is a loose 0.15 radial for no reason). Widen the lug in Y from 12 to 16 (screw lug y +-8) so each lug half is still 5.5 thick after the 5 mm split and the nut pocket keeps more than a 1.2 mm wall (with a 5 mm split the nut wall at y 2.5..3.5 would be 1.0 mm). Screw stays M3x16: with y +-8 it is 16 long overall, so use M3x20 (BOM line says M3x16; update the BOM) or leave the lug at +-7 and split 4 mm (closure about 1.0, fine for a 0.8 mm need).
- [med] Wave 1: raising h from 7 to 9 for the nut pocket: still right and compatible. Note that the collar can slide down the fingers onto the plug ledge when loose (nothing retains it); acceptable, it only matters while the screw is slack.
- [low] Reach: screw axis along Y at x 14.65, lug out to x 19: a screwdriver or hex key reaches either side from above the platter; the 24 mm collar sits 10-22 mm above the platter top: reachable. Fine.
- [low] Assembly order: slide the collar over the fingers from the top first, then the shank: works; the bayonet turn is done with the collet alone (do not load the collar or shank until locked).

### holder_clamp
Verdict: needs fix (the open question is settled below)
- [high] Squeezed or pulled? Settled from the geometry: the prongs are straight beams leaning inward (outer face x 9 at the root, 3.2 at the tip), flexing at the root. The finger tabs are boxes on the outer faces at z root+6..+9, above the flexure root. Pushing both tabs inward (squeeze) bends each prong inward about its root: the tips go towards each other (gap 0.4 mm closes) and the clamp tightens. To open the tips you must pull the tabs apart (outward). The docstring ("squeeze the tabs below the pivot to open") is wrong: there is no pivot and the tabs are above the root. So wave 1's reading was correct. With tabs on the outside you cannot pull them apart conveniently (no hook face), so as built the tabs are not usable for opening at all.
- Proposed: simplest is to drop the tabs altogether (also kills wave 1's 7 mm unsupported tab overhang) and add a 1.5 mm x 45 deg lead-in on the inner top edge of each tip, so an item is pushed down between the tips and the prongs spring open (the 5 mm item needs 2.3 mm tip travel each side, about 6 N push by my estimate: P = 3EI d/L^3 with I = 27 mm^4, E 1.2 GPa, d 2.3, L 34). Removal: pull up. If a deliberate opening aid is wanted, make a true squeeze-to-open scissor: a short extension of each prong BELOW the root that crosses a pivot is not possible in one flexure part; instead put a 6 mm lip on the OUTSIDE of each prong tip (a thumb hook) so the pair can be pulled apart with two fingertips. Either way do the wave-1 root fillets.
- [high] Line contact: the inner faces lean at 9.7 deg and stay leaning about 5.8 deg when opened 2.3 mm per side, so an item touches only the top edge of each tip (a knife line) at any thickness, not the 8 mm serrated band the grooves suggest. Proposed: make the top 8 mm of each prong a vertical (or slightly inward, 2 deg) pad so the faces mate flat when open to about 2-3 mm.
- [med] Only two of the four serration grooves actually cut: the groove cutter is a box x -1..+1, while the inner face at depth d below the tip sits at x = 0.2 + 0.17 d, so grooves 3 and 4 (depth 5-8) miss the prong entirely and groove 2 cuts only about 0.2 mm. Use a cutter from x -1 to the face x + 0.8, i.e. mirrored across each prong separately.
- [med] Height: the grip band is at z 38.5-46.5, 25-33 mm below the axis (72). An object held at its base (say a 40-50 mm leaf, card or lamina) has its centre at about 55-65, so 7-17 mm under the axis crossing: it moves out of frame/focus plane during pitch, and the camera sits on the yaw axis. Proposed: add a 12-20 mm neck under the base disc (d20 -> stem like the collets, with the wave 1 ledge chamfer) so grip band is at about 52-62 for a card; make this a parameter (stem_h) next to gauge_tip_h.
- [med] Grip force is small by design: P about 5.7 N at 2.3 mm opening, but a 1 mm card (0.3 mm per tip) gives about 0.7 N each side, enough for a leaf/card of 20-30 g, not more. Wave 1's tip gap 0.7-0.8 would drop that further (a 1 mm card would then get almost nothing). Conflict: use a 0.6 mm gap, not 0.8, and note the tips do not weld at 0.6 if the slicer's gap-closing is off. (Or keep 0.4 and print one test slit.)
- [low] Base disc d20 x 4 vs the prong root: outer root corner at (9, +-6) is at r 10.8, 0.8 mm outside the d20 disc: a tiny overhang at the foot of each prong. Make the base d24 (it equals the plug, no problem for the socket mouth).
- [ok] Prongs at x +-0.2..9, tabs out to x 15: clear of everything over the sweep.

### centring_gauge
Verdict: minor
- [ok] Tip at 72.0 above the plug bottom = pitch axis (matches axis_z); the V-groove at the same height; fins and cup as wave 1 said.
- [med] The gauge's accuracy as a "point exactly on the axis" is limited by the bayonet rock: about 1 mm of lateral tip error from the 0.25 radial plug play and 0.3 lug axial play, at a 72 mm lever, plus the print height tolerance. Fine for centring a camera to a mm, not for sub-mm. Proposal: seat it with a light twist-and-press against the lug ramp (the wedge proposal above), and take the reading with the gauge pushed toward the camera side (always the same lean).
- [low] The 120 deg step ambiguity: the gauge is locked-pose symmetrical enough; no issue. At pitch 0 camera sees the rim line through the axis: fine.
- [low] Wave 1 listed a wave-1 stem ledge chamfer for the gauge; the gauge has no ledge (45 deg taper from the plug up to the post) so that item does not apply (conflict note below).

### level_plug
Verdict: minor
- [med] Function vs workflow: docs/workflow-plan.md has `calibrate pitch` jogging in 0.2 deg steps until level, but the plate sits on a bayonet with about 0.6-1 deg rocking (and a different resting lean at each of the three lug positions). The plug cannot deliver 0.2 deg repeatability. Either (a) read it with the same lug position and a light press toward +Y each time, calibrate once and store the offset, (b) add the groove ceiling wedge (see Bayonet section), or (c) lay the phone flat on the platter (disc surface), which is the true reference and independent of the plug. State this in the docs.
- [low] The plate sits 34 mm above the platter and its 33 mm corner radius sweeps nothing near: fine in the pitch sweep.
- [ok] Reference edge along X: only one of the three 120 deg lug positions gives it parallel to the pitch axis at yaw home; docstring already says step yaw. Fine.
- [low] Wave 1 said a ledge chamfer on the level plug: it has no stem ledge (the pyramid base is 16 x 16 with corners at R 11.3 inside the plug R 11.9, so a collar ring of about 0.6 mm is there). Nothing to chamfer; skip (conflict note below).

### flip_dowel
Verdict: OK
- 5.95 mm into a 6.0 milled hole with 0.6 chamfers; 12 mm long = 2 mm into the sacrificial board + 12 ply - 2: consistent with PLY_T and SAC_DEPTH. Nothing to add.

### coupon.py (light check)
Verdict: OK
- Socket boss and bay_test use the same bayonet.socket_tool / plug as the rig, so the coupon fit transfers directly. It tests detent only (0.4/0.5/0.6), not the rocking: add one socket with the groove-ceiling wedge if that change is made.

## Top fixes (wave 2)
1. collet_collar / holder_collet_*: collar split 1.6 -> 4-5 mm, ID 16.3 -> 16.2 (lugs wider or M3x20): the collar can only squeeze the bore by about 0.1-0.2 mm, so the collet grips nothing below nominal +0.1.
2. holder_clamp: squeeze closes it, it does not open it. Drop the tabs, add a 1.5 mm x 45 deg lead-in on the tip inner edges (push-in clamp) or put thumb hooks for pulling apart; fix the docstring.
3. holder_clamp: top 8 mm of each prong made vertical pads (line contact at present) and serrations re-cut (only two of four cut).
4. holder_clamp: add a 12-20 mm neck so cards/leaves centre near z +72 (grip band is at 38.5-46.5, object centres land 7-17 mm under the axis).
5. bayonet (all holders, level_plug, centring_gauge): about 1 mm rocking at the object and 0.6-1 deg on the level plug; add a 3 deg wedge to the groove ceiling (test it on coupon_bay_test) and state that calibrate pitch cannot trust the plug to 0.2 deg.
6. check_sweep: add holder_hex_key + a wing box (and the other holders as alternates); currently no holder or object is in the sweep (by hand the clearance is over 90 mm, so this is for future-proofing).
7. holder_cup: steepen the flare (wave 1) also lifts the wing centre 3 mm toward the axis: do it.

## Conflicts with wave 1
- Wave 1 top fix 3 (clamp tip gap 0.7-0.8 mm): weakens grip on thin items (a 1 mm card then gets near zero force). Use 0.6 mm and test; do not go to 0.8.
- Wave 1 top fix 2 (gusset under each clamp tab): moot if the tabs are removed (wave 2 fix 2); do not spend time on the gusset until Rob decides squeeze vs push-in vs pull-apart. The root fillets (4 mm outside, 3 mm inside) stay valid either way, but the 4 mm fillet on the outer root must not make a thicker section where the thumb hooks go.
- Wave 1 top fix 4 (collet fix by slits/finger thinning): thinning the finger OD to bore + 7 would also require the collar ID to change with it (collar ID is tied to finger OD 16 + 0.2), and does not cure the collar-closure problem; do the collar split first. Slit lengthening to 18-20 mm is fine.
- Wave 1 top fix 5 (2.5-3 mm ledge chamfer on cup, centring_gauge, level_plug and the collets): the gauge and level plug have no stem/ledge to chamfer (taper and pyramid start directly on the plug), so only cup, collets and clamp (when its neck is added) apply. The collet chamfer of 3 mm on the ledge r 8..11.9 leaves 0.9 mm flat: fine.
- Wave 1 collar h 7 -> 9 and the 3 mm fillets on the collar lugs: compatible, but redo them after the wider split/lug in fix 1.


---

## Wave 3 (fixes), 10 Dec 2026

Files edited: cad/scripts/parts/holders.py only (jigs.py and coupon.py unchanged; no params.csv rows: the holder dimensions are module constants). Not a git repo, so nothing was committed.

- holder_cup: stem ledge gusset 2.5 mm (45 deg cone r 11.5 -> 9); flare cone 14 mm tall for the 11 mm run (52 deg; cup floor +3 mm, wing centre nearer the axis); 1.5 mm chamfer at the cup floor/wall corner.
- holder_collet_3/5/8: ledge gusset 3 mm (r 11 -> 8, leaves 0.9 flat); slits 14 -> 18 mm long, 1.2 -> 1.4 wide, half-round root (r 0.7) instead of a sharp notch. Bore, plug and lead-in unchanged.
- collet_collar: h 7 -> 9; ID 16.3 -> 16.2; split 1.6 -> 4.5 mm; lug half width 7 (M3x16 still reaches; BOM unchanged); M3 hole is a teardrop (point up); nut pocket via B.hex_pocket (AF 5.5 + 0.2, depth 2.8, vertex up, 0.6 lead-in) with cut_checked; two full-height 3.5 mm 45 deg chamfers where the lugs meet the ring.
- holder_clamp: redesigned push-in (Decision 3). No tabs. Prongs lean in from x +-6 to vertical 8 mm pads (pad tilted 3 deg in so it lies flat once sprung ~2.3 mm), tip gap 0.6 mm, 1.5 mm x 45 deg lead-in on each tip's inner top edge. Root chamfers: outside 4 mm x 4 mm, inside 2.5 mm (prong roots 4 mm inside the head chamfer). Serrations re-cut per prong (3 grooves 0.8 deep following the pad face; the old cutter missed two). Base is now an 8 mm neck (CLAMP_STEM_H) + 6 mm 50 deg flare + 4 mm d30 head, so the grip band is z 52.5-60.5 above the plug bottom (was 38.5-46.5); ledge gusset 1.5 mm. Docstring fixed. The tip pair has no spare-width thumb hook (not needed for push-in).
- centring_gauge: 2 mm-class gusset cones (r 5 -> 7 over 4 mm, 63 deg) at the post base and under the cup cone; tip still at 72.0 (bbox z 73 incl. rim). Check printed H with calipers.
- level_plug: tick marks 0.8 -> 1.0 mm wide. No stem ledge, so nothing to chamfer.
- flip_dowel (jigs.py): unchanged, may be obsolete once the base is not flipped. `review` still lists it LOW/FLOATING: its 0.6 mm bed-end chamfer (5.35 mm circle on the bed), tiny jig, justified.
- coupon.py: unchanged, still builds (6 parts OK); coupon_bay_test will pick up the lib/bayonet.py wedge automatically.

Not done / left sharp: bayonet lugs and detents (not in scope); nut pocket (must stay sharp); the cup's rib roots, collet bore/lead-in, level_plug channel walls and marks (reference edges); the 370 "sharp inside edges" counted by review are mostly inside the plug socket-fit geometry and level_plug's closed cavity. No chamfer was added at the collet-finger/collar contact (fit). Wave 2 asks not done: sweep/hex-key/wing box in check_sweep (tools), docs.

Other modules / docs:
- Nothing for other modules. Interfaces unchanged (plug identical).
- Docs: holders doc/assembly.md should describe the clamp as push-in (no tabs), grip band z 52.5-60.5 above plug bottom, card centre guide; collar nut pocket AF 5.5 M3 nut still M3x16 + nut (no BOM change); parts.csv notes for holder_clamp ("push-in, no tabs").
- Collet note: shank end proud of collet top by 41 mm minus half the object length (wave 2).

Final output: `holders: all parts valid and fit the bed` (8 parts OK, no cut warnings); `clash holders: no clashes`; `review holders: 370 sharp inside edges, 0 flat-topped holes, 42 overhang faces` (no LOW/FLOATING); jigs: flip_dowel LOW/FLOATING (justified above); coupon: all 6 OK, 0 flat-topped holes. Renders checked: collet_collar, holder_clamp (red only on groove ceilings 0.8 mm), holder_collet_5.
