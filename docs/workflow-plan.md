# Scan workflow plan (draft, 9 Dec, for review)

Everything from getting the rig out to a checked, to-scale model, step by
step. For each step: what you do, what the rig gives you (hardware aids) and
what the software does. **Bold = not built yet.** Open questions are listed at
the end.

Ground rules:
- **Any phone, not just the 8a.** A phone profile (`cad/phones/<phone>.json`)
  holds its size, lens position, field of view, camera app and settings. The CAD
  builds the cradle parts from it, and the software uses it for distances,
  head height and file locations.
- **The PC drives everything** (garage workbench, over Wi-Fi). One tool,
  `tools/scan.py`, with subcommands per step, and every step leaves a record in
  `scans/<name>/`.

---

## 0. One-off calibration (per rig, then per phone)

| What | Hardware aid | Software |
|---|---|---|
| Home sensors work (pitch and yaw, KW11-3Z **or** A3144) | **Swappable switch/hall carriers, magnets in the arm and gear** | **`scan.py calibrate home`**: reads the sensor live while you move each axis by hand (drivers off) |
| Pitch 0 really is level | **Level plug**: a flat plate on the bayonet for a small spirit level, or the spare phone itself | **`calibrate pitch`**: jogs in 0.2° steps until level, stores `pitch_home_deg` in the rig |
| Yaw 0 points at the camera | **Arrow on the platter rim** | **`calibrate yaw`**: same idea, stores `yaw_home_deg` |
| Phone profile: lens position and field of view | **Centring gauge**: bayonet plug with a point at the tilt-axis height | **`calibrate phone`**: one photo of the gauge works out where the lens sits and the real field of view at each zoom, and saves them into the profile |
| Close focus | Rail scale | **`calibrate focus`**: you slide the camera in steps; it takes a shot at each, scores sharpness, and stores the closest sharp distance |
| Scale reference | Platter: 50 mm crosshairs now; **coded targets** in the white inlay (option) | Targets give scale and help alignment automatically (see step 9) |

## 1. Set up on the bench

- Off the wall (keyholes), carry by the hand holds (**moved to the centre of
  mass**), onto the bench.
- **12 V into a panel jack on the electronics box, rocker switch, E-stop
  button on the lid.** Phone on a USB-C cable for long scans (slot in the
  spring jaw).
- The rig joins the home Wi-Fi (`scanrig.local`); the phone's wireless debugging is on.
- **`scan.py doctor`** checks it's ready to scan:
  - the rig answers, its firmware version and whether it's homed;
  - the phone is connected, its battery and free storage;
  - the camera app is installed and the screen stays on.

  Anything missing comes with a one-line fix.

## 2. Mount the object

- Pick a holder:
  - the hex key (wing);
  - the collet (pins and rods);
  - the Blu-Tack cup;
  - the clamp.
- Matte it if shiny (scanning spray). Note its orientation.
- **Centre it:** put the centring gauge in first, note where its point is, then
  get the object's middle to that height. The point marks the tilt axis, so a
  centred object stays in frame at every pitch.
- Software: **`scan.py aim`** moves the rig to pitch 0, yaw 0, starts scrcpy, and
  reminds you to turn on Open Camera's crosshair.

## 3. Set the camera: distance, height, tilt

- **Distance:**
  - **a printed scale on the rail reads the lens-to-object distance directly**;
  - **`scan.py plan --size 76`** uses the phone profile's field of view to give the
    rail reading and zoom that make the object fill about 60 % of the frame,
    never closer than the measured close focus.
- **Height:**
  - **a mm scale on the column**;
  - the plan step gives the reading for this phone and orientation;
  - the bare 8a in landscape is simply at the bottom stop.
- **Tilt:** **zero mark on the tilt joint**: phone level.
- **Polariser on the phone:** see step 4.

## 4. Lights and cross-polarisation

- Lights at ±45° on their feet; polariser film sleeves on both panels.
- Turn the phone's polariser ring until the shine on a glossy spot disappears
  (watch it in scrcpy). **Angle marks on the clip** let you go straight back to
  that position next time.
- Any phone: the clip is built from the phone profile. **A universal option is a
  polariser on a small arm off the cradle spine, adjustable in X and Z (see the
  questions).**

## 5. Phone and camera app

- Open Camera, set once and saved:
  - manual ISO and shutter speed;
  - focus locked;
  - white balance locked;
  - JPEG 100 %;
  - no HDR or DRO;
  - zoom fixed.
- Pixel Camera as the alternative.
- **`scan.py setup`** (exists): keeps the screen awake and starts the app.
  **It can also restore a saved Open Camera settings file pushed to the phone.**
- **Exposure check:** one test photo, pulled and shown with its histogram and any
  clipped highlights.

## 6. Home and preview

- **`scan.py preview`**:
  - homes both axes;
  - shoots the extremes: pitch min and max, at yaw 0, 90, 180 and 270;
  - pulls them and opens a contact sheet, so you can see the object never leaves
    the frame, focus holds and there's no glare.

  It takes a minute, rather than finding out 30 minutes into a scan.

## 7. Scan

- `scan.py run` (exists):
  - profiles (rings, yaw step, settle time);
  - resume after an interruption;
  - Ctrl-C halts the rig.
- **To add:**
  - photo count and estimated time before it starts;
  - a quick check of each photo as it lands (file size, a blur score), with an
    automatic reshoot of a bad frame;
  - a summary at the end.

## 8. Get the files back

- Exists: photos copied into `scans/<name>/images/` with the pose in the name,
  plus `poses.csv`.
- **To add:**
  - a check that every photo has the same exposure, focus and zoom (from EXIF);
  - deleting the photos from the phone once they're safely on the PC (it asks
    first);
  - a pose file for the processing software (below).

## 9. Build the model

The rig knows exactly where every photo was taken from (yaw and pitch), so it
can give the processing software **camera position priors**. That makes
alignment of a small, plain object far more reliable.

**This PC:**
- Its graphics card, a Quadro K4000 from 2013, is CUDA compute 3.0.
- RealityScan reportedly needs 3.5 or higher for its GPU steps, and current
  Meshroom builds are CUDA 11/12 (3.5 and up).
- So the free route that works here is **COLMAP for alignment (CPU) and
  OpenMVS for the dense mesh (CPU)**. It's slower, but fine for 150–200 photos
  on 4 cores and 24 GB.
- RealityScan is worth one test anyway: alignment may run and only meshing
  needs the GPU.
- A newer GPU would make all of them work.

- **`tools/process.py`** (new) runs the whole thing from the scan folder:
  1. **masks** (optional): background removal per photo;
  2. **align**: COLMAP with the pose priors from `poses.csv`, so the turntable
     background can't confuse it;
  3. **scale**: from the coded targets or the 50 mm crosshairs, or from the
     rig's known geometry: the camera distance is known, so the model can be
     scaled from the camera positions alone;
  4. **dense, mesh, texture**: OpenMVS;
  5. **export**: OBJ and STL in mm, plus a report.

## 10. Is the model valid?

`process.py` writes `scans/<name>/report.md` with pass or fail on:
- cameras aligned: at least 95 %;
- reprojection error: under about 1 px;
- scale check: the crosshairs or targets measure 50.0 ± 0.2 mm;
- mesh: watertight (or holes only where the holder was), with a small enough
  edge length;
- size: the bounding box against the calipered size you entered
  (`--expect 76x31`).

A fail says which step to redo (more photos, more light, better masks).
Then continue in Blender, as in the processing guide (mirror for the lost wing).

## 11. Pack away

Park at 0,0 (the scan does this), power off, lift by the hand holds, and hang it on the keyholes.

---

## Hardware changes this implies

1. Homing, both options on both axes:
   - KW11-3Z and A3144 carriers;
   - magnet pockets;
   - a second home connector on the PCB, plus yaw homing in the firmware.
2. Cradle arms redrawn to print lying down. Inserts move into the arms, and the
   housing gets clearance holes.
3. Electronics box: panel DC jack, rocker switch, E-stop on the lid.
4. Yaw motor cable route and clips across the tilt axis.
5. Hand holds at the centre of mass.
6. Aids:
   - rail scale;
   - column mm scale;
   - tilt zero mark;
   - platter yaw arrow;
   - centring gauge;
   - level plug;
   - polariser angle marks.
7. Any phone:
   - jaws with a sprung front lip, so one jaw pair takes phones about 7–12 mm
     thick (cased or bare);
   - the profile JSON and a "measure your phone" page;
   - the polariser (clip per phone, or a universal arm).
8. Optional coded targets in the platter inlay.

## Decisions (Rob, 9 Dec)

1. Processing: **COLMAP + OpenMVS on the CPU** (this PC), scripted by `tools/process.py` with the rig's pose priors.
2. **Coded targets** in the platter's white inlay: ArUco/AprilTag type, to suit the COLMAP route.
3. Polariser: **both**, the per-phone clip (from the profile) and a universal arm off the spine.
4. Cradle for **a range of phones**: about 140-170 long, 64-80 wide, 7-12 thick (cased or bare).
5. Homing: **both options on both axes** (KW11-3Z or A3144).
6. Cradle arms **redrawn to print lying down**.
7. The rig runs on the **garage workbench**; the PC drives it over Wi-Fi.
8. Tools beyond `scan.py` use Pillow/numpy/OpenCV/trimesh in a venv (`scan.py` stays standard library).

Build order: homing, arms, electronics box (jack/switch/E-stop), yaw cable route, setting aids, any-phone cradle + universal polariser, coded targets, then the software (doctor/plan/preview/calibrate, process.py, report).
