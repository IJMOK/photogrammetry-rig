# Open questions for Rob

Collected while working; answer when convenient. Each says what I assumed meanwhile.

## Answered (10 Dec evening)

Rob: "drop portrait", "fewer bigger markers? possibly need more help", and "help answer 2-8, if in doubt do what you deem best".

- **Portrait:** dropped. `cradle_portrait` and its 2 inserts + 2 M3x10 are gone; scan in landscape.
- **Markers (2):** tested, not guessed. A blur simulation at the Pixel's ~21 px/mm (150 mm away) showed the detector
  gives up at ~20 px of defocus blur *whatever the marker size*, and the Pixel's +-5 mm depth of field gives ~22 px on
  the near markers at 45 deg pitch. Two fixes: process.py now also looks on 1/2 and 1/4 size copies (doubles the blur
  it survives), and the markers are bigger: **6 x 18 mm on the 140 disc** (7 don't fit), **12 x 21 mm on the 250**.
  18 mm survives ~32 px of blur at 60 deg tilt vs ~24 px for 13.5 mm. Platters rebuilt and re-sliced.
- **Size check (3):** the run's mesh still has the holder and platter, so there it only FAILs if the mesh is *smaller*
  than the wing (that means a wrong scale). The real check is new: `python tools/process.py measure wing.stl --expect 76x31`
  on the cleaned Blender export (within 3 % = PASS).
- **Edge length (4):** median edge under **0.5 mm** = PASS (a 0.4 nozzle can't print finer), up to 1.0 mm WARN, over that
  FAIL in `measure` (the run's report only warns, since the platter is in it).
- **Camera distance (5):** yes: lens front to where the tilt and turn axes cross. The rail scale already reads exactly that,
  and the centring gauge marks the point.
- **Exposure (6):** judged on the EXIF shutter and ISO. Brightness changes from framing (dark background, rings) no longer
  warn; brightness only counts when a photo has no EXIF.
- **Photo count (7):** PASS from **40** (WARN 20-39). Coverage is judged by registration and the angle checks, which
  is what really matters; the wing plan is ~230 photos anyway.
- **Tool paths (8):** nothing to set: process.py already finds `C:\Tools\COLMAP` and `C:\Tools\OpenMVS` on its own
  (doctor is green in a fresh terminal). No setx.
- **Draft quality:** `--quality draft` stops after the alignment check.
- **Yaw arrow:** disc screws keyed (90/198/330), so the disc fits one way and the arrow always matches home.

## Still open (fine as assumed unless you say otherwise)

### Platter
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
- **Prior accuracy.** Covariance written to the database is 3 % of the camera distance per axis (the lens's optical
  centre and the rail reading are only approximate). Tighter is possible once the rig is calibrated.
- **Which distance is "50.0 ± 0.2 mm".** I take it as any pair of target points about 50 mm apart in cad/targets.json
  (`crosshair_mm`), measured with a scale from all the *other* point pairs (so it isn't circular). PASS up to 0.2 mm
  off, WARN to 0.5, FAIL above. If no pair is near 50 mm, the report uses the spread of the scale ratios instead.

### Cradle and camera post (Claude, 10 Dec)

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
