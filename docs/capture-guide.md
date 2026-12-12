# Capture guide

How to shoot a clean photo set on the rig with the Pixel 8a.
With the spare bare 8a, the PC can run the whole scan over ADB: see [pc-scan.md](pc-scan.md). The camera settings below still apply.
First job: the surviving toucan wing (~76 × 31 mm, glossy painted plastic) on a 5 mm hex key.

Facts checked December 2026. Phone menus move between Pixel Camera versions. If a menu named here is missing, look in **Settings → More settings** first.

---

## 1. How the rig sees the object

- The camera stays still. The object turns (yaw) and tilts (pitch, −45° to +90°).
- Anything that moves with the object helps alignment: the object, the hex key, the textured platter.
- Anything that stays still confuses it: the background, the stand, the lights, reflections of the room.
- So: make the fixed background **dark and plain**, and plan to **mask** (see the processing guide).

---

## 2. Set-up

### Background
- Matte black card, felt or velvet behind the object, out of focus.
- Nothing with texture or print in the frame that does not move with the object.
- Keep the post, cables and rig frame out of shot where you can.

### Ambient light
- Room lights off. Curtains closed.
- No windows or screens in view of the object. Dim or turn your monitor away.
- The two VL49 panels are the only light.

### Lights
- Both VL49s at the same brightness and **white** (no RGB colour). Pick one colour temperature, e.g. 5600 K, and keep it.
- One each side, roughly 45° to the camera axis, slightly above.
- Set brightness once and leave it. Do not touch the panels during a scan.
- Check battery level on both panels. A panel dimming mid-scan changes exposure.

### Cross-polarisation
The panel films polarise the light. The disc on the lens blocks the light that bounces straight off the gloss.

1. Fit both panel films the **same way round**: lay each film's polarising axis along the double arrow on the front of its `polariser_bezel`.
2. Put a shiny test object (or the wing) on the hex key.
3. Open Pixel Camera. Watch the screen.
4. Rotate the lens disc slowly. Highlights fade, then return.
5. Stop where highlights are **weakest**. That is about 90° to the panel films.
6. Read the ring scale against the clip's index finger: ticks every 15°, longer every 45°, longest at 0° and 180°. Note the reading (e.g. "2 ticks past the 90° long tick") so you can set it again.
7. If one panel still makes a highlight, check that panel's film lies along its arrow; don't move the disc.
8. Expect about 1–2 stops less light. Raise panel brightness rather than relying on the phone to boost gain.

Cross-pol rarely kills every highlight on curved gloss. A few small leftovers are fine. Large white patches are not; see section 9.

### Scale
- The platter has crosshairs **exactly 50 mm apart**. Make sure both crosshairs are visible in at least some photos from each ring.
- If the wing hides them, add a second scale reference (e.g. a printed 50 mm bar) on the platter.
- Note this: the platter only helps if it **moves with the object**. If the wing is flipped on the hex key for pass 2, the platter no longer lines up with the wing between passes.

### Platter targets
- Each platter has **ArUco markers** (DICT_4X4_50, ids 0 to 5, 18 mm, on the 140 mm disc; 0 to 11, 21 mm, on the 250 mm disc) in a ring near the rim, printed as white inlay on the dark disc. They give automatic scale and a fixed alignment frame. Positions are in `cad/targets.json` (mm, origin on the yaw axis, +Y towards the camera at yaw 0).
- A white **arrow plus a V notch** on the rim marks yaw 0: it points at the camera when the platter is at home. Mount the disc so the arrow faces the same way as the hub's home position.
- Keep the rim clear of tape and clamps so a few markers stay visible in every ring.

### Mounting the wing
- Hold it on the 5 mm hex key as firmly as you can. Any wobble ruins alignment.
- Use a small blob of Blu Tack or putty inside the joint if it is loose. Keep it out of sight.
- Matte black tape or marker on the hex key cuts reflections and is easy to mask.

---

## 3. Pixel 8a camera settings

### Lens
- Use the **main camera** only. The 8a's main camera is the 64 MP wide with phase-detect autofocus and OIS. The ultrawide has no autofocus, so it is useless for close work ([GSMArena review](https://www.gsmarena.com/google_pixel_8a-review-2705p5.php); [Amateur Photographer](https://amateurphotographer.com/review/google-pixel-8a-review)).
- Do not pinch-zoom during a scan. Pick one zoom (1× or 2×) and keep it for every photo.
- The 8a has no telephoto, so 2× is a crop of the main sensor, not a lens switch. Test whether 2× gives a better wing than 1× at your distance. If in doubt, use 1×.

### Shutter by Bluetooth
- Pair the rig as a Bluetooth keyboard / HID device.
- Volume key action must be **Shutter**. It is the default. Check in Pixel Camera settings under the volume key action option ([Android Authority](https://www.androidauthority.com/hidden-google-pixel-camera-settings-3620687)).
- Test: send one Volume Up from the rig. One photo should appear.

### Settings to turn off or fix
Work through these in Photo mode settings and **Settings → More settings**:

| Setting | Set to | Why |
|---|---|---|
| Night Sight (auto) | Off | Long multi-frame shots blur and vary. |
| Motion / Top Shot | Off | Saves space, avoids odd frame picks. |
| Portrait mode | Not used | Fake blur ruins geometry. |
| Flash | Off | Breaks cross-pol and lighting. |
| Ultra HDR | Off if your version shows the toggle | Keeps plain JPEGs. Not present in every version. |
| Save location | Off | Not needed. |
| Camera sounds | Off (optional) | Quieter. ([Google help](https://support.google.com/pixelcamera/answer/2838995?hl=en)) |
| Grid | On (optional) | Helps framing. |
| Photo ratio | Full image (4:3) | Uses the whole sensor. |

HDR+ cannot be fully switched off on recent Pixels. That is acceptable if lighting and exposure stay fixed.

### RAW or JPEG
- To enable RAW: **Settings → More settings → Advanced → RAW/JPEG control**, then turn on **RAW + JPEG** in Photo mode settings ([Google help](https://support.google.com/pixelcamera/answer/2838995?hl=en)).
- JPEG alone is fine for this job and much simpler.
- Use RAW + JPEG only if you want to fix white balance or highlights later. It doubles storage and transfer time.
- Process JPEGs. Keep the DNGs as backup.

### Lock focus and exposure
- Frame the wing at the ring that shows it largest.
- Tap the wing to focus. Tap and hold to lock focus and exposure, if your version offers a lock.
- Pull the exposure slider down slightly so the brightest paint is not clipped.
- Set white balance to a fixed preset if your version has the slider. Do not leave it on auto if you can avoid it.
- If the lock releases after a while, refocus before each pass.

### Phone housekeeping
- **Screen timeout**: Settings → Display → Screen timeout → 30 minutes (longest).
- **Battery**: start at 80 % or more, or run a USB-C cable that does not touch the object.
- **Do Not Disturb** on, so pop-ups don't cover the shutter.
- **Storage**: a detailed two-pass scan can be 600+ photos. Free at least 5 GB (more for RAW).
- **Battery saver** off. It can drop Bluetooth.
- Clean the lens and the polariser disc. Fingerprints soften every photo.

---

## 4. Positioning the phone

There are three settings: distance, height and sideways position. Only the distance needs working out. The other two are lining up.

### Distance (rail)

The rail scale reads the **lens-to-axis distance** at the carriage's front face.

1. **R** = the distance from the rotation centre to the object's furthest point. The rotation centre is where the tilt axis crosses the turntable axis. However the object turns, it stays inside a ball of radius R.
2. **Frame size.** The Pixel 8a main camera is about a 26 mm equivalent lens. At 1×:
   - the short side of the frame is about the same as the distance;
   - the long side is about 1.33 × the distance;
   - at 2×, halve both.
3. **Aim.** The object should fill ½ to ⅔ of the short side:

   ```
   d ≈ 3R to 4R   (× 2 at 2× zoom)
   ```

4. **Check it against the limits below.**

**Calibrate once.** Put a ruler across the axis, set a known distance d, and read the frame width w. From then on, frame width = (w / d) × distance for your phone, case and zoom.

**Limits on the distance:**
- **Light stands.** With the lights in their drawn place (220 mm out, 45° each side), the phone and cradle hit the **left** light stand anywhere from lens 109 to 204 mm. **The usable rail range is lens 210 to 349 mm.** Do not slide the carriage nearer than 210 with the lights up. Re-check after moving the lights: `python tools/cad.py rail`.
- **Tilt sweep.** With the 250 mm platter, the sweep is clear at 200 mm and above. Inside 210 the lights stop you first anyway.
- **Close focus.** Google does not publish the 8a's minimum focus distance. Move the camera in until the object won't go sharp, then back off about 20 %.

**The wing (76 × 31 mm).** If it's centred, R ≈ 41 mm.
- **1×** would need the camera 125 to 165 mm away. That's inside the light stands, so it can't be used.
- **Use 2× at 250 to 330 mm.** The wing fills ½ to ⅔ of the frame. 250 is also the distance the sweep was checked at. Perspective is flatter and depth of field deeper than at 1× up close.
- The 8a's 2× is a crop of the main sensor, not a second lens. Do a test ring and check fine detail before the full scan.

### Height (column)

- Put the lens **level with the tilt axis**, so the phone looks straight at the rotation centre with the head level.
- At column height 86, the bare 8a lens is on the axis. In the Defender case it shifts by about half the case's extra thickness, so check by eye from the side.
- The column goes 20 mm lower for other phones.
- The **object's middle** must also sit on the tilt axis, 70 mm above the platter top. For the wing, set this with how far the hex key goes into the socket. If the object is off-centre, R grows and the camera has to move back.

### Sideways (Arca plate)

- Put the **lens** on the rail centreline, not the middle of the phone. The 8a lens is about 18 mm from the edge (estimate: measure it, see measure-phone.md).
- Check: spin the turntable. Its axis should stay in the middle of the frame.

### Framing

- Aim for the object to fill **half to two-thirds** of the frame at its widest view. At 250 mm and 1×, the frame is about 330 × 250 mm, so the wing fills only a quarter of the width and wastes most of the sensor.
- Keep a margin so the object never leaves the frame at any pitch or yaw.
- Test-run one ring at the worst angle: +90°, with the wing pointing at the camera. Check focus and framing there.
- **Close focus**: Google does not publish the 8a's minimum focus distance. Test it: move the camera in until the wing will no longer go sharp, then back off about 20 %. Note the distance for next time.
- **Depth of field** shrinks as you get closer. The wing is thin, but at steep pitch it points at the camera. Check focus at the worst pitch angle, not only at 0°.
- Focus on the **middle** of the wing's depth, not the nearest edge.
- Same distance, zoom and focus for the whole scan.

---

## 5. Scan profiles

Ring = one pitch angle. Step = yaw angle between photos on that ring.

| Profile | Rings (pitch) | Yaw step | Photos per ring | Photos per pass | Use for |
|---|---|---|---|---|---|
| Quick | −30°, 0°, +30° | 15° | 24 | 72 | Testing set-up, checking focus |
| Standard | −30°, −10°, +10°, +30°, +60° | 10° | 36 | 180 (+4 at +90°) | Most objects, first wing attempt |
| Detailed | −45°, −30°, −15°, 0°, +15°, +30°, +60° | 7.5° | 48 | 336 (+8 at +90°) | Final wing scan, fine edges |

- Add a few shots at **+90°** (top down) at four yaw positions.
- A two-pass scan doubles the counts.
- Always run **Quick** first and process it. Fix problems before a long scan.

### Overlap rules
- Each photo should share **60–80 %** of its view with its neighbours.
- Yaw step no more than **15°**; 10° or less for glossy or thin objects.
- Ring spacing no more than **20–25°** of pitch.
- Thin edges need more photos, not fewer. The wing's edge is where it fails first.
- Wait for the rig to settle after each move before firing (the default is 1 s: the camera post rings for about 0.5 s).

---

## 6. Two-pass scan (flip the wing)

The hex key hides part of the wing. One side is always on the underside at low pitch. Two passes solve both.

1. **Pass 1**: wing on the hex key as normal. Run the profile.
2. Save these photos in a folder `pass1`.
3. **Pass 2**: refit the wing turned over or held from another point, so the hidden area is exposed.
4. Do not touch the lights, polariser disc, camera, zoom or focus distance.
5. Re-lock focus and exposure on the wing.
6. Run the same profile. Save to `pass2`.

Notes:
- After the flip, the wing has moved relative to the platter and hex key. The software will need **masks** that keep only the wing (see processing guide).
- Small, distinct marks on the wing help the passes join. Painted details and edges usually do this. A featureless area may need a dusting (section 8).

---

## 7. Checklist before pressing start

- [ ] Room dark, monitor away, curtains closed
- [ ] Both panels on, white, same brightness, charged
- [ ] Lens disc set at the marked cross-pol position
- [ ] Lens and disc clean
- [ ] Wing firm on the hex key; wiggle test passed
- [ ] Both 50 mm crosshairs visible in some frames
- [ ] Pixel Camera open in Photo mode, main camera, chosen zoom
- [ ] Night Sight, Motion/Top Shot, flash off
- [ ] Focus and exposure locked on the wing
- [ ] Do Not Disturb on, battery saver off, screen timeout 30 min
- [ ] Battery 80 %+ and storage free
- [ ] Test shot fired from the rig over Bluetooth and appears in the gallery
- [ ] Check pitch extremes: wing stays in frame and sharp at −45° and +90°
- [ ] Profile chosen; photo count noted so you can check nothing was missed

---

## 8. If gloss still beats cross-pol

The BOM has no scanning spray on purpose. Try cross-pol first, then the options below.

### Cheap matting options

| Option | How | Notes |
|---|---|---|
| Dry shampoo (aerosol) | Light mist from 30 cm | Easy. Contains propellant, fragrance and sometimes oils. Can leave a sticky film. |
| Foot powder spray | Light mist from 30 cm | Similar to dry shampoo. Often talc or starch based. |
| Talc or cornflour + IPA | Mix thin, brush or airbrush on, let IPA flash off | Very even. **IPA can soften or lift some paints and varnishes.** |
| Talc dusted with a soft brush | Puff on, tap off excess | No solvent. Patchy, but safe. |

### Cautions for a painted collectible
- **Test first** on the back or a hidden area. Wait 10 minutes. Wipe off. Check for dulling, haze or colour on the cloth.
- Old paint may be fragile. If the test area changes at all, stop.
- Never use IPA directly on the original paint unless the test proves it is safe.
- Keep the coat **thin**. A thick coat changes the shape you are measuring.
- Do not coat the whole wing if only one patch is the problem.
- Work outdoors or with good ventilation. Keep aerosol mist off the rig's motors and the phone lens.

### Cleaning off
1. Blow off loose powder with a blower bulb or low-pressure air.
2. Brush gently with a soft make-up or paint brush.
3. Wipe with a microfibre cloth dampened with lukewarm water and a drop of washing-up liquid.
4. Rinse with a cloth dampened with clean water. Pat dry.
5. Check crevices and the hex hole for residue.

---

## 9. Troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| Blurry photos | Rig still moving when fired | Add a settle delay after each move. |
| | Focus lost or hunted | Re-lock focus. Move the camera back if too close. |
| | Low light, long exposure | Raise panel brightness. Night Sight off. |
| | Dirty lens or disc | Clean both. |
| Blur on part of the wing only | Depth of field too thin | Move back slightly, or accept 2× crop from further away. |
| Missed shots (fewer photos than expected) | Bluetooth dropped | Battery saver off. Keep phone and rig close. Re-pair. |
| | Phone still saving previous shot | Increase delay between shots. RAW is slower. |
| | Screen timed out or a pop-up appeared | Screen timeout 30 min. Do Not Disturb on. |
| Volume Up changes volume instead | Camera app not in front, or setting changed | Open Pixel Camera; check volume key action is Shutter. |
| White reflections remain | Disc not at the null | Re-do the cross-pol rotation. |
| | Panel films not aligned with each other | Rotate one panel film to match the other. |
| | Room light or screen reflecting | Kill all other light. |
| | Curved gloss beyond what cross-pol can fix | Light matting (section 8). |
| Colours shift between photos | Auto white balance | Fix white balance. Keep panel colour temperature fixed. |
| Featureless areas don't reconstruct | Plain paint, no texture | More photos, closer framing. Last resort: light dusting. |
| Alignment splits into pieces | Fixed background visible and textured | Darker, plainer background. Mask in processing. |
| | Yaw step too large | Use a smaller step. |
| Wing edge missing or thick | Edge-on views too few | Add rings near the edge-on pitch; smaller yaw step. |
| Hex key merges into the wing | Key reflective or same tone | Matte black tape on the key; mask it out. |
