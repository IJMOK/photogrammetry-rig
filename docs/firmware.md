# Firmware

PlatformIO (Arduino) firmware for the ESP32-DevKitC-32U. It drives the two
steppers, homes the tilt axis, runs scans and presses the phone's shutter
over Bluetooth. You control it from a web page on your phone or PC, or over
USB serial.

Code: [`firmware/`](../firmware). Pure logic (angles, limits, the scan plan,
ETA, profile checks) is in `firmware/lib/rigcore` and has host unit tests.

## Features

**Motion.** Two NEMA17s on TMC2209 drivers, via FastAccelStepper.
Yaw (turntable) is 15T→60T herringbone, 4:1. Pitch (tilt) is a planetary,
sun 12 / ring 48, 5:1. Both use 200 steps × 16 microsteps. Ratios,
microsteps and directions are settings.

**Driver setup over UART.** At boot, and whenever a driver comes back after a
power blip, the firmware sets: UART microstep control, 16 microsteps with
interpolation, StealthChop, run and hold current, and `pdn_disable`. It reads
IOIN, GCONF, IFCNT and DRV_STATUS every second and shows them in the UI.
A driver that does not answer over UART is not allowed to move: the
microstep pins would give the wrong step size.

**Homing.** One switch on pitch, at `pitch_home_deg` (default 90°). Homing
moves towards it at `home_fast`, backs off `home_backoff`, then re-approaches
at `home_slow`. Then it parks at `pitch_park_deg` (default 0°). If the switch
is already open at the start, it moves away first. It gives up after
`home_travel` degrees or `home_timeout_s`.

Yaw has no switch. Yaw 0 is wherever it was at power-up, or wherever you
press "Zero yaw here". You can jog yaw before homing. Pitch will not move,
except to home, until it is homed.

**Soft limits.** Pitch targets are clamped to `pitch_min`…`pitch_max`
(−45…+90°). Profiles with rings outside the limits are rejected.

**Shutter.** The ESP32 pairs with the phone as a Bluetooth keyboard called
**ScanRig** and sends Volume Up (consumer usage 0xE9). The Pixel Camera app
takes a photo on a volume key. The UI shows whether a phone is connected,
and has a test button.

**Scans.** A profile is a list of pitch rings, a yaw step, settle time,
post-shot time, shots per stop and speeds. The scan goes ring by ring. At
each stop it moves, waits `settle_ms`, presses the shutter, waits
`post_shot_ms` (so the phone can save), and repeats for each shot. With
"reverse yaw each ring" on, odd rings run backwards, so the turntable never
spins a full turn between rings. States: idle, homing, running, paused,
aborted, done. The UI shows ring, stop, shots and an ETA. If pitch is not
homed, Start homes first. If the phone disconnects, the scan pauses and will
not resume until the phone is back. A **dry run** moves without taking
photos.

Built-in profiles:

| Name | Rings (pitch °) | Yaw step | Photos | Time (about) |
|---|---|---|---|---|
| quick | 0, 30 | 20° | 36 | 2 min |
| standard (default) | −30, 0, 30, 60 | 10° | 144 | 7 min |
| detailed | −30, −10, 10, 30, 50, 70 | 7.5° | 288 | 14 min |

You can add, edit and delete profiles in the UI (up to 12). "Restore
built-ins" puts the three back.

**Safety.**

- E-stop (UI button, Esc key in the UI, serial `stop`, or the optional
  button on GPIO18) turns both drivers off at once and aborts any scan. It
  latches: press "Clear E-stop", then home again (pitch may have dropped).
- A driver reporting over-temperature or a short triggers the E-stop.
- If the home switch opens more than 3° away from the home angle (a broken
  wire or lost steps), that is an E-stop too.
- An OTA upload E-stops first.
- Nothing blocks: the main loop runs about every millisecond.

**Web UI.** Open <http://scanrig.local/> (or the IP shown on serial). One
page, works on a phone. Big E-STOP bar always at the bottom. Status is
pushed over a WebSocket at 5 Hz and on every change.

**Network.** Joins your Wi-Fi from `secrets.h`. If that fails within 15 s
(or there is no `secrets.h`), it starts its own access point
**ScanRig-Setup**: join it and open <http://192.168.4.1/>. mDNS name
`scanrig.local`. OTA updates are password protected.

**Settings** are stored in flash (NVS) and survive reboots and OTA. Change
them in the UI, over serial (`set <key> <value>`), or by REST.

## Pin map

| Function | GPIO | Notes |
|---|---|---|
| TMC UART TX | 17 | through 1 kΩ to both PDN_UART pins |
| TMC UART RX | 16 | straight to the same wire |
| Yaw STEP / DIR / EN | 25 / 26 / 4 | EN active low, 10 kΩ pull-up |
| Pitch STEP / DIR / EN | 32 / 33 / 13 | EN active low, 10 kΩ pull-up |
| Home switch | 19 | INPUT_PULLUP, NC switch to GND. Open = triggered |
| E-stop button (optional) | 18 | INPUT_PULLUP, NC to GND. Open = stop. Set `estop_button` to 1 once fitted |
| Status LED | 23 | fast blink = E-stop, medium = scanning, solid = phone connected, slow = waiting |

Driver addresses: yaw = 0 (MS1 = MS2 = GND), pitch = 1 (MS1 = VIO,
MS2 = GND).

Because the switch is normally closed, a broken wire reads as "triggered".
The E-stop input is ignored unless `estop_button` is 1: with nothing fitted
the pull-up would read as "stop".

## Secrets

Copy the example and fill it in. `secrets.h` is gitignored.

```
cd firmware/include
copy secrets.example.h secrets.h
```

Set `WIFI_SSID`, `WIFI_PASSWORD`, `OTA_PASSWORD` and, if you like,
`AP_PASSWORD` (8+ characters). Without `secrets.h` the firmware still builds
and starts in access-point mode with the example passwords.

## Build and test

From `firmware/`:

```
python -m platformio run -e esp32dev        # build
python -m platformio test -e native         # unit tests on the PC
```

The first build downloads the ESP32 toolchain (a few minutes). The native
tests download a small MinGW compiler, so you don't need gcc installed.

The web page lives in `firmware/web/index.html`. Each build runs
`firmware/tools/gen_web.py`, which gzips it into
`firmware/include/web_index.h` (commit both).

Last build (7 Dec 2026): RAM 19.6 % (64 KB of 320 KB), flash 63.3 %
(1.24 MB of 1.9 MB OTA slot). 13 unit tests pass.

## Flashing

First time, over USB. Find the COM port in Device Manager, then:

```
cd firmware
python -m platformio run -e esp32dev -t upload --upload-port COM5
python -m platformio device monitor -b 115200 --port COM5
```

After that, over Wi-Fi (the rig must be on and idle):

```
python -m platformio run -e ota -t upload
```

The `ota` environment uploads to `scanrig.local` and takes the password from
`include/secrets.h` (or the `SCANRIG_OTA_PASSWORD` environment variable).
To use the plain environment instead:

```
set PLATFORMIO_UPLOAD_FLAGS=--auth=YOUR_OTA_PASSWORD
python -m platformio run -e esp32dev -t upload --upload-port scanrig.local
```

If `scanrig.local` does not resolve, use the IP address shown on serial.

## Try the UI without hardware

```
python tools/sim_ui.py              # open http://localhost:8080/
python tools/sim_ui.py --fast 20    # scans run 20x faster
```

It serves the same page and fakes the rig (homing, scans, profiles,
settings). From the browser console, `send({cmd:"sim_ble"})` toggles the fake
phone, to test the auto-pause.

## First-boot checklist

Do these with the motors free to turn and nothing on the platter.

1. **Serial.** Open the monitor at 115200. You should see
   `ScanRig 0.1.0 starting` and the Wi-Fi result. Type `help`.
2. **Drivers over UART.** With 12 V on, type `drivers`. Both should show
   `"comm": true`, `"configured": true`, version 33 (0x21). If not: check
   12 V, the 1 kΩ resistor, the MS1/MS2 address straps and the RX wire.
3. **Home switch polarity.** Type `status` and look at `home_switch`. It
   should be `false` with the switch released and `true` when pressed. If
   it's the wrong way round, the switch is wired normally-open: rewire to
   NC (safer), or `set home_high_trig 0`.
4. **Yaw jog.** `jog y 90`. The turntable should turn a quarter turn,
   anticlockwise seen from above (the convention the UI assumes). If it
   goes the other way, `set yaw_invert 1`. If it turns the wrong amount,
   check `yaw_ratio` and `microsteps`.
5. **Pitch homing.** Keep a hand near the E-stop. `home`. The tilt should
   move towards +90° (up) and stop at the switch. If it moves away from the
   switch, type `stop`, then `clear`, `set pitch_invert 1` and home again.
6. **Pitch jog.** `jog p -30`. Check the angle against a protractor or
   phone level. Fix `pitch_ratio` or `pitch_home_deg` if it's off.
7. **Web UI.** Open <http://scanrig.local/> on the phone. Check that the
   angles move when you jog, and that E-STOP turns the drivers off (the
   motors go limp).
8. **Bluetooth.** On the Pixel: Settings → Connected devices → Pair new
   device → **ScanRig**. Then in Pixel Camera: Settings → Gestures →
   Volume key action → **Shutter**. Press "Test shutter" in the UI: the
   camera should take a photo. The BLE pill turns green when connected.
9. **Dry run.** Start the "quick" profile with "Dry run" ticked. Watch one
   full ring. Then a real quick scan with the phone in place.

## Tuning currents

The motors have no label. 42 mm NEMA17s are usually rated 1.5–1.7 A peak.
The default is 800 mA RMS, which is about 1.1 A peak: safe and cool.

- **Too weak** (missed steps, the turntable stalls, pitch sags): raise
  `yaw_ma` / `pitch_ma` in steps of 100. Don't go above about 1100 mA RMS
  without checking the motor and driver temperature: both should stay
  touchable (under about 60 °C) after a full scan.
- **Too hot or noisy**: lower the current. The rig moves slowly, so
  500–700 mA is often enough for yaw.
- **Pitch** defaults to 1000 mA run and 80 % hold (`pitch_ma`,
  `pitch_hold_pct`). The cradle hangs about 100 mm below the pitch axis, so
  at pitch 90 gravity needs about 0.74 N m at the output, about 150 mN m at
  the motor through the 5:1 (`python tools/cad.py balance`). At 50 % hold the
  tilt would sag. If the tilt creeps or skips, raise `pitch_ma` (TMC2209 is
  fine to about 1.2 A RMS with a heatsink) or lower the pitch acceleration.
- **Yaw** turns off when idle (`yaw_idle_off`). During a scan it stays on at
  `yaw_hold_pct` so the platter doesn't drift between photos.
- The driver's `cs` (current scale, 0–31) in the drivers panel shows the
  current it is actually using.
- A sense resistor other than 0.11 Ω needs `r_sense` and a reboot.

If moves are jerky, lower the speeds and accelerations in the profile
before raising the current.

## Serial commands

`help`, `status`, `home`, `jog y|p <deg>`, `goto <yaw> <pitch>` (`-` to skip
an axis), `zero`, `scan start [profile] [dry]`, `pause`, `resume`, `abort`,
`stop` (E-stop), `clear` (clear the E-stop), `halt` (gentle stop), `shutter`,
`set` (list), `set <key> <value>`, `profiles`, `profile default|delete
<name>`, `profile restore`, `drivers`, `reboot`.

## REST API

All replies are JSON. `POST /api/cmd` takes the same commands as the
WebSocket, for example `{"cmd":"jog","axis":"y","deg":10}` or
`{"cmd":"scan_start","profile":"quick","dry":true}`.

| Method | Path | What |
|---|---|---|
| GET | `/api/status` | full status |
| GET / POST | `/api/settings` | read / change settings (`{"yaw_ma":700}`) |
| GET / POST | `/api/profiles` | list / save a profile (by name) |
| DELETE | `/api/profiles?name=x` | delete a profile |
| POST | `/api/profiles/default` | `{"name":"detailed"}` |
| GET | `/api/drivers` | TMC2209 health |
| POST | `/api/estop` | E-stop |
| POST | `/api/cmd` | any command |

## Libraries

Pinned in `platformio.ini`: espressif32 6.9.0 (Arduino-ESP32 2.0.17),
FastAccelStepper 0.33.14, TMCStepper 0.7.3, NimBLE-Arduino 1.4.3,
mathieucarbou AsyncTCP 3.3.2 + ESPAsyncWebServer 3.6.0, ArduinoJson 7.2.1.
The BLE keyboard is a small HID device written on NimBLE directly (no
BleKeyboard library).
