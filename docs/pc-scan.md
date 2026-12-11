# Automated scan from the PC (spare Pixel 8a over ADB)

`tools/scan.py` runs the whole scan from the PC. It moves the rig over Wi-Fi
and presses the phone's shutter over ADB. Before each move it waits until the
photo has actually been written. Each photo's pose goes in `poses.csv`, and at
the end the photos come back to the PC already named by pose. The rig's
Bluetooth shutter isn't used. It stays as the fallback for a phone without ADB.

Subcommands, in the order you use them (each step of
[workflow-plan.md](workflow-plan.md)):

| Command | Step | What it does |
|---|---|---|
| `doctor` | 1 | PASS / WARN / FAIL checklist of rig, phone and PC, with a fix for each problem |
| `plan` | 3 | Rings, yaw step, photo count, time, camera distance and depth of field for an object; writes or uploads a rig profile |
| `aim` | 2-3 | Moves to yaw 0, pitch 0, starts scrcpy, saves a screenshot with a centring overlay and says what to adjust |
| `calibrate` | 0, 5 | Guided: home sensors, homing, pitch level, yaw direction and zero, focus/exposure lock, test shot check |
| `setup` | 5 | Keeps the screen awake, starts the camera app |
| `run` | 7 | The scan; `--check` checks each photo as it lands and reshoots bad ones |
| `pull` | 8 | Copies the photos again |
| `check` | 8 | Checks every photo of a scan, writes `check.json` |
| `manifest` | 8 | Rewrites `manifest.json` from `scan.json` (older scans) |

Options common to the rig and phone commands: `--rig URL` or `--host NAME/IP`
(default `http://scanrig.local`), `--phone SERIAL`, `--app opencamera|pixel`,
`--phone-profile NAME` (`cad/phones/NAME.json`, default `pixel_8a_bare`),
`--fake-phone`, and **`--yes`**. Anything that moves the rig asks first; `--yes`
answers yes to those and skips the questions only a person can answer (is it
level? did it turn the right way?), printing what to check instead. With no
terminal (a script), the questions get their default answer.

scan.py itself is standard library only. **Pillow** (and numpy, for the exact
sharpness score) are used when installed: `pip install pillow numpy`. Without
them, `check` and `calibrate` only check file size, truncation and EXIF, and
`aim` saves the screenshot without the overlay.

Made for the spare **bare Pixel 8a** (no case, dead screen, wireless debugging
on). It sits in the cradle with its **buttons edge up** (`cad/phones/pixel_8a_bare.json`).
The `*_cased` jaws and clip are for the everyday 8a in its case.

## One-off PC setup

1. Install **Android platform-tools** and put `adb` on the PATH. Alternatively, set `ADB`
   to the full path of `adb.exe`. scan.py also looks in
   `%LOCALAPPDATA%\Android\Sdk\platform-tools`.
2. Install **scrcpy** (`winget install Genymobile.scrcpy`). It mirrors the
   phone's screen to the PC and takes mouse clicks, which you need because the
   phone's own screen is dead.

## Connect the phone

Wireless debugging must be on (Settings > System > Developer options > Wireless debugging).

- **First time on this PC:** pair it. In scrcpy, or on the phone, open Wireless debugging >
  *Pair device with pairing code*, then:
  ```
  adb pair 192.168.0.NN:PAIRPORT      # enter the 6-digit code
  ```
- **Every session:** connect. The connect port is shown on the Wireless debugging screen and is
  *not* the pairing port:
  ```
  adb connect 192.168.0.NN:PORT
  adb devices                         # should list it as "device"
  ```
- **Watch out:** wireless debugging switches itself off after a reboot, and often
  after the phone changes Wi-Fi network. The port also changes each time. As a
  fallback, authorise the PC once over USB while you can still see the prompt
  (`adb devices` on USB, then accept the RSA key in scrcpy). After that:
  ```
  adb tcpip 5555
  adb connect 192.168.0.NN:5555
  ```
  The port stays fixed until the next reboot.
- Give the phone a **DHCP reservation** on the Zyxel so its IP doesn't change.

## Camera app

Pick one with `--app` (the default is `opencamera`).

| | Open Camera (`--app opencamera`) | Pixel Camera (`--app pixel`) |
|---|---|---|
| Photos land in | `/sdcard/DCIM/OpenCamera` | `/sdcard/DCIM/Camera` |
| Shutter key | Settings > More camera controls > Volume keys > *Take photo* | Settings > Gestures > Volume key action > *Shutter* |
| Lock exposure + focus | Exposure lock and focus lock buttons, manual ISO and shutter (Camera2 API on) | Long-press to lock AE/AF; it can drop after a while |
| Format | JPEG 100 %; DRO and HDR **off** | JPEG; Top Shot and motion photos **off** |
| Stabilisation / processing | Turn off | Can't fully turn off |

Open Camera is the better choice for photogrammetry: manual exposure that
stays locked and no computational processing. Try both on the wing and
compare the meshes.

Each scan, in scrcpy: frame the wing, lock focus and exposure, set the zoom to
1x (main lens), and turn off the flash.

## Running a scan

```
python tools/scan.py setup --phone 192.168.0.NN:PORT --app opencamera
python tools/scan.py run   --phone 192.168.0.NN:PORT --app opencamera --name wing01
```

- **`setup`:** connects, keeps the screen awake while powered (`svc power stayon`),
  and starts the camera app.
- **`run`:**
  1. homes the rig if needed;
  2. at each stop of the profile (the rig's default, or `--profile NAME`), moves,
     waits for the rig to stop, presses the shutter, and waits for the new file
     to finish writing;
  3. parks at 0,0;
  4. copies the photos to `scans/wing01/images/NNNN_rR_yYYY_pPP.jpg`.

  The state is saved after every photo. **Ctrl-C halts the rig.** Carry on
  later with `--resume`.
- **`pull`:** copies the photos again, for example if the copy failed.
- **`--rig`:** the default is `http://scanrig.local`. Use the IP address if mDNS doesn't resolve.
- **Shutter key:** if the app ignores volume up, try `--key KEYCODE_CAMERA`.

For a long scan, run power to the phone through the spring jaw's USB-C slot.
The slot is open at the top, so the cable drops in.

### Checking photos as they land

`run --check` pulls each photo straight after it's taken and checks it: file
size, a complete JPEG, EXIF, and a blur score against the scan so far. A bad
one is shot again (`--reshoots 1` by default). Each row in `scan.json` keeps
the check result, and the end-of-scan summary counts reshoots and flagged
photos. It costs a copy per photo over Wi-Fi, so it's off by default.

`run --distance 180` records the rail reading in `manifest.json`, so
`tools/process.py` can scale the model from the camera positions.

### What a scan leaves behind

In `scans/<name>/`:

- `images/NNNN_rR_yYYY.YY_p+PP.PP.jpg`: the photos, named by pose.
- `scan.json`: the run state (profile, every shot, what `--resume` reads).
- `poses.csv`: index, file, phone file, ring, stop, shot, yaw, pitch, time.
- `manifest.json`: for `tools/process.py`:
  ```json
  {"shots": [{"file": "images/0001_r0_y000.00_p-30.00.jpg", "yaw": 0.0, "pitch": -30.0,
              "t": "2026-12-09T20:15:03"}],
   "phone": {"profile": "pixel_8a_bare", "name": "...", "model": "Pixel 8a", "serial": "...",
             "app": "opencamera", "camera": {"hfov_deg": 67.7, "vfov_deg": 53.4, ...}},
   "profile": {the rig profile used},
   "rig": {"url": "...", "fw": "0.3.0", "yaw_home": false, "pitch_min": -45, "pitch_max": 90,
           "camera_distance_mm": 180, "yaw_positive": "anticlockwise seen from above",
           "pitch_zero": "camera level with the object", "angles": "degrees"}}
  ```
  `file` is relative to the scan folder; `yaw` is the rig's yaw wrapped to
  0-360, `pitch` the ring's pitch as the rig reported it, both in degrees.
- `check.json`: from `check` (below).

## doctor: ready to scan?

```
python tools/scan.py doctor --phone 192.168.0.NN:PORT [--json]
```

Checks, each with a one-line fix when it isn't a PASS:

- **Rig:** answers on `/api/status`; Wi-Fi signal; firmware version (0.2.0 or
  later, for yaw homing); both TMC2209 drivers answering, configured, not hot
  or shorted; E-stop clear (latch and button); homed (`homed`, and with a yaw
  sensor fitted `yaw_home` / `yaw_homed`, together `all_homed`); any `error`
  text; no rig-side scan running; BLE shutter (only a WARN when the phone isn't
  on ADB either, since the PC presses the shutter over ADB).
- **Phone:** adb found; the device connected and authorised (it runs
  `adb connect` for an `IP:PORT` serial); battery level and charging; temperature;
  free storage; screen awake and *stay awake while charging*; the camera app
  installed and in front; its photo folder; Do Not Disturb on; battery saver off.
- **PC:** free disk against the rig's default profile's photo count; scrcpy;
  Pillow and numpy.

The exit code is 1 if anything FAILs.

## plan: rings, yaw step and distance for an object

```
python tools/scan.py plan --size 76x31x5            # or --len 76 --w 31 --h 5
python tools/scan.py plan --size 76x31x5 --zoom 2 --overlap 0.8 --name "wing 2x" --upload
```

It prints the camera distance to set on the rail scale (lens to object), how
much of the frame the object fills, the frame size and mm per pixel at the
object, the depth of field against the object's depth, the rings, the yaw
step, the photo count and the time, then the profile JSON.

- **Field of view** comes from `--hfov` (across the sensor's long side) or
  `--dfov` (diagonal, as spec sheets quote), else the phone profile's `camera`
  block, else a spec-sheet table (the Pixel 8a: 80 deg diagonal, f/1.89,
  1/1.73"; flagged as not measured). Profile keys it reads, all optional:
  `camera.hfov_deg`, `vfov_deg`, `dfov_deg`, `aspect` (`"4:3"`), `f_number`,
  `focal_mm`, `sensor_diag_mm`, `image_px` (`[4080, 3072]`), `close_focus_mm`,
  and top-level `orientation` (`landscape` default). `--zoom 2` is a 2x crop.
- **Distance:** the object is treated as its bounding sphere (it turns and
  tilts about its middle, so that's the most it can show), and the distance
  makes that sphere fill `--fill` (default 70 %) of the frame's short side.
  It is kept within the rail (`rail_min`/`rail_max` from `cad/params.csv`,
  213-349 mm since 11 Dec) and the close focus; a WARN says when that costs fill, and
  suggests `--zoom 2`. `--distance` plans for a distance you've already set.
- **Overlap** (`--overlap`, default 0.75): each surface point should appear in
  1/(1 - overlap) neighbouring photos, all within about 48 deg of view change
  (what feature matching copes with on a plain object). So the step is
  (1 - overlap) x 48 deg (12 deg at 75 %, about 10 deg at 80 %). A second rule
  keeps the object's near surface from moving more than (1 - overlap) of the
  frame between photos; the smaller step wins. Rings are spread evenly from
  `--pitch-lo` to `--pitch-hi` (default -30 to +60, clipped to the rig's
  limits) no further apart than the step; `--top` adds a ring at +90. The
  firmware takes at most 12 rings.
- **Per-ring yaw step:** rings away from 0 deg could use bigger yaw steps
  (step / cos(pitch)); the plan lists them and the "ideal" photo count, but the
  firmware has one yaw step for all rings, so the profile uses the smallest.
- **Time** is the firmware's own estimate (rigcore `estimateSeconds`), with
  the settle and post-shot times of the rig's default profile when the rig
  answers (`--offline` to skip it), or `--settle-ms` / `--post-shot-ms`.
- **Depth of field:** thin-lens near and far limits with a blur circle of
  `--coc-px` pixels (default 2), against the object's nearest and furthest
  points at the worst angle. If it doesn't all fit, it says so, and how far
  back the camera would have to go. Focus on the object's middle (the tilt axis).
- **Profile:** the same fields as the firmware's (`name`, `rings`, `yaw_step`,
  `settle_ms`, `post_shot_ms`, `shots`, `serpentine`, speeds and accels),
  checked against the firmware's rules first. `--out FILE` writes it,
  `--upload` saves it on the rig, `--make-default` makes it the default.

## aim: centre the object

```
python tools/scan.py aim --phone 192.168.0.NN:PORT [--distance 180] [--watch 2]
```

1. Asks, then homes if needed and moves to yaw 0, pitch 0 (`--no-move` skips it).
2. Starts scrcpy (`--no-scrcpy` skips it) for the live view.
3. Takes a screenshot over ADB (`scans/_aim/aim_raw.png`) and, with Pillow,
   saves `aim.png`: a red crosshair, the 60 % and 80 % fill boxes, and a yellow
   box round the object (found against the dark background).
4. Says what to change: raise or lower the camera head on the column (mm when
   `--distance` gives the rail reading), re-centre the object on the holder if
   it's off to one side (the camera doesn't slide sideways), and the rail
   reading that gives 70 % fill.

`--watch N` refreshes every N seconds until Ctrl-C. The screenshot is the
phone's screen, so the camera preview may be letterboxed, and the hints assume
it's upright. Turn on the app's crosshair grid as well (Open Camera: Settings >
On screen GUI > Grid > Crosshair).

## calibrate: guided checks

```
python tools/scan.py calibrate --phone 192.168.0.NN:PORT              # all steps
python tools/scan.py calibrate level --pitch-offset 0.4 --yes          # one step, no questions
```

Steps (default all, in this order):

- **`sensors`**: shows the pitch and yaw home sensors, then for `--watch`
  seconds (15) prints every change while you press a switch or bring a magnet
  up. To turn an axis by hand, press the E-stop first (drivers off) and clear
  it after.
- **`home`**: homes `--axis all|pitch|yaw` and reports `homed` / `yaw_homed`.
- **`level`**: goes to pitch 0; check the tilt zero mark or a spirit level on
  the level plug. Jog with `+`/`-` (0.2 deg) or a number until it's level,
  Enter when done. It then sets `pitch_home_deg` so that's pitch 0, and
  re-homes pitch (the new value only counts from the next homing).
  `--pitch-offset DEG` applies a measured offset without the jogging.
- **`yaw`**: jogs +90 deg and asks if that was a quarter turn anticlockwise
  seen from above (offers `yaw_invert` if not); then at yaw 0 you jog until the
  platter arrow points at the camera, and it sets `yaw_home_deg` (yaw sensor
  fitted) or zeroes yaw there.
- **`lock`**: focus, exposure and white balance lock steps for the chosen app.
- **`shot`**: takes a test photo, copies it to `scans/_calibrate/`, and grades
  it: EXIF present, focal length (FAIL on the ultrawide), digital zoom,
  exposure time, ISO, sharpness (variance of the Laplacian in the middle of
  the frame), clipped highlights and under-exposure.

## check: every photo of a scan

```
python tools/scan.py check scans/wing01      # or just: check wing01
```

Per photo: file size, complete JPEG, EXIF (focal length, exposure, ISO),
clipped highlights (over 1 %), under-exposure. Across the scan: blur (under
50 % of the scan's median sharpness is a WARN, under 30 % a FAIL), exact
duplicates (FAIL) and near-duplicates of the previous photo (did the rig move?),
brightness jumps against the neighbouring photos (over 20 %), and EXIF settings
that changed: focal length, zoom or image size (FAIL: the lens changed),
exposure time, ISO, f-number or white balance (WARN: the lock dropped). It
prints the flagged photos and writes `check.json` (summary, the consistent
EXIF values, and every photo's measurements and flags). The exit code is 1 if
anything FAILs.

## Testing without the rig or phone

```
python tools/sim_ui.py --port 8080 --fast 20
python tools/scan.py doctor --rig http://localhost:8080 --fake-phone
python tools/scan.py run    --rig http://localhost:8080 --fake-phone --name test
```

The unit tests need no rig, phone or network (the rig is a fake firmware, adb
a fake runner):

```
python -m pytest tests/test_scan.py -q
```
