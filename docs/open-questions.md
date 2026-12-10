# Open questions for Rob

Collected while working; answer when convenient. Each says what I assumed meanwhile.

## 10 Dec 2026

### Platter
- Marker sizes: 13.5 mm (2.25 mm cells) on the 140 disc, 15 mm (2.5 mm cells) on the 250 disc, each in a 1-module white quiet zone. Is that big enough for the Pixel at your working distance, or do you want fewer, larger markers?
- Yaw arrow: assumed "yaw 0" is when the arrow on the platter points at +Y (camera) with the platter fitted in its only orientation; the disc has no key, so the arrow only matches yaw 0 if the disc is fitted with the arrow in line with the hub's fin/home position (three screws at 120 degrees allow three fits). Want a keyed screw pattern?
- A V notch cut through the rim at +Y plus a white inlay arrow just inside it; say if you prefer a bigger or different mark.
- Markers are placed by software away from the existing crosshairs, labels and the arrow, so the ring is not evenly spaced; ids ascend counter-clockwise from +X.


### Processing (scale/priors)

Assumed meanwhile (tools/process.py, 10 Dec):
- **Rig frame and signs.** Camera on +Y of the object frame at yaw 0 (as in cad/targets.json), origin where the yaw and
  pitch axes cross, Z up. Positive yaw = anticlockwise seen from above (scan.py's `yaw_positive`). Positive pitch = the
  object's top tips towards the camera (camera sees more of the top). *Checked against the CAD (pitch +90 = platter faces
  the camera): correct, pending the real motor direction (`pitch_invert`).* If not,
  the report's "Camera positions vs the rig" row goes WARN/FAIL and says to re-run with `--yaw-sign -1` (or
  `--pitch-sign -1`); the check tries the opposite convention itself.
- **Camera distance.** Priors are in mm only if `rig.camera_distance_mm` is in manifest.json (or `--camera-distance-mm`).
  Without it they are unit-scale and only help orientation; the scale then comes from the targets or the crosshairs.
  Is the number you measure from the lens to the crossing of the two axes? The platter-top origin in targets.json
  sits a little above that point; it doesn't matter for scale, only for absolute position.
- **Prior accuracy.** Covariance written to the database is 3 % of the camera distance per axis (the lens's optical
  centre and the rail reading are only approximate). Tighter is possible once the rig is calibrated.
- **Which distance is "50.0 ± 0.2 mm".** I take it as any pair of target points about 50 mm apart in cad/targets.json
  (`crosshair_mm`), measured with a scale from all the *other* point pairs (so it isn't circular). PASS up to 0.2 mm
  off, WARN to 0.5, FAIL above. If no pair is near 50 mm, the report uses the spread of the scale ratios instead.
- **--expect and the holder.** The oriented box is measured on the whole mesh, so the holder and platter make it
  too big until they are cut away. Should the check wait for a cleaned mesh (Blender export) instead?
- **Edge-length limit.** Workflow-plan step 10 lists it as to-do without a number, so process.py doesn't check it. Give
  me a limit (for example "no edge over 1 mm on the wing surface") and I'll add it.

### Cradle and camera post (Claude, 10 Dec)

- **Portrait mode.** In portrait the cradle hangs from `cradle_portrait` on the spine's end, about 60 mm from the
  main lens. So in portrait the lens is far off the yaw axis, the same fault landscape had until 9 Dec. Fixing it needs a
  tall bracket that puts the portrait dovetail level with the lens. *Assumed meanwhile:* scan in landscape (the wing
  doesn't need portrait), and I've left `cradle_portrait` as it is. Do you want portrait fixed, or drop that plate?
- **Column shortened 200 → 135 mm.** Worst cases at the sleeve's bottom stop: the bare 8a lens is +3.9 mm above the axis; the
  cased 8a (lens edge down) needs raising ~38 mm; any phone with its lens 8 mm from the lower edge needs ~43 mm.
  135 still leaves ~75 mm of travel. *Rule for other phones:* mount them **lens edge down** (the jaws work either way
  round) unless the lens is close to the middle; edge up can leave the lens above the axis with no way down.
- **Universal jaws.** Back lip = reference plane, sprung 2 mm PETG front leaf for phones 7-12 mm thick (about 1.7 % strain fully
  open, about 5 N). The spine is longer (it now covers phones 140-170 mm with the lens 8-35 mm from the end): reprint the spine
  if you'd already printed it.

### Polariser arm (Claude, 10 Dec)

- **Film distance.** The ring seat is 1 mm in front of the jaw base face so the retainer's flange clears the jaw even with the lens in the corner. The film then sits ~6.5 mm in front of a 3 mm camera bar (the clip's is ~6; ~8 on a flat-backed phone). If your main lens vignettes at the corners of the field, tell me the film distance you can live with.
- **Assumed:** lens 8-35 mm from the +X end, 8-75 mm above the phone's lower edge, camera bar at most 3 mm proud; plain M3 socket heads with washers (no M3 knob in the repo). Want a wing nut / knob modelled?
- **Not tested on a real phone.** Clash-free at the four extremes of the range with the bare 8a; the ultrawide lens is partly covered by the housing disc, as with the clip.

### Web UI (Claude, 10 Dec)
- Per-ring yaw step is one comma list field ("10, , 15"; blank = 0 = default). It is sent only if any entry is non-zero.
- Level here asks with a confirm dialog and a one-line explanation under the buttons; Release has an axis dropdown (both/yaw/pitch). Both are disabled during a scan or E-stop, like Home.
- drivers_ok is shown as "drivers ok / FAULT" in the system line of the Drivers card, not as a header pill. Say if you want a pill.
- **Polariser aperture opened 13 → 17 mm (film disc 20 → 22, ring 24 → 26, clip 30 wide).** At 1× the main camera's ~80°
  diagonal needed a radius of ~7.8 mm at the ring's front face: 13 mm would have darkened the photo corners (2× was fine).
  The universal arm holds the film further out (~10 mm), so **with the arm use 1.5× or more** (or check the corners in a
  test shot). *Cut the film discs at 22 mm.*

### Processing

Assumed meanwhile (install + synthetic run, 10 Dec):
- **COLMAP 4.2.1 no-CUDA and OpenMVS 2.4.0 (CPU) in `C:\Tools\colmap` and `C:\Tools\openmvs`, no PATH or setx.** I set `COLMAP_EXE`/`OPENMVS_DIR` per terminal only. Do you want them set permanently (`setx`), or is passing the two options fine?
- **Exposure WARN on brightness.** The check compares each photo's mean brightness with the median. On a dark background it fires whenever the object fills the frame differently between rings (it did on the synthetic scan with locked exposure). I left it as is. Should it only look at the object area, or only warn when the EXIF shutter/ISO also vary?
- **Photo count.** The synthetic scan is exactly 60 photos (the PASS threshold). Is 60 right as the minimum for a plain 76 mm wing, or should a good three-ring scan at 18 deg steps be allowed to pass with fewer?
- **Slow densify.** 13 min for 60 small photos on `low`. Real 4080 px photos will be slower. Do you want a `draft` quality that stops after the alignment, or is `low` fine for a first check? *Assumed yes: added `--quality draft` (alignment + report only; `--resume` with another quality carries on).*
