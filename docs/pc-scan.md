# Automated scan from the PC (spare Pixel 8a over ADB)

`tools/scan.py` runs the whole scan from the PC. It moves the rig over Wi-Fi
and presses the phone's shutter over ADB. Before each move it waits until the
photo has actually been written. Each photo's pose goes in `poses.csv`, and at
the end the photos come back to the PC already named by pose. The rig's
Bluetooth shutter isn't used. It stays as the fallback for a phone without ADB.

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

## Testing without the rig or phone

```
python tools/sim_ui.py --port 8080 --fast
python tools/scan.py run --rig http://localhost:8080 --fake-phone --name test
```
