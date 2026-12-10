# Photogrammetry rig

A motorised 2-axis (tilt + turn) photogrammetry rig for small objects, built
around an ESP32, two TMC2209 drivers and two NEMA17 steppers. The object turns
and tilts in front of a fixed phone. The ESP32 pairs with the phone as a
Bluetooth keyboard and presses Volume Up to take each photo.

First job: scanning the surviving wing of a Timemaster toucan alarm clock so
the lost one can be mirrored and printed.

> Status (10 Dec 2026): every part is drawn, checked and sliced, the
> firmware builds and passes its tests, and the processing pipeline has been run
> end to end on a synthetic scan. Nothing is assembled or flashed yet.
> Photos will follow once there is hardware.

| Part of the rig | State |
|---|---|
| Turntable (yaw, 4:1 herringbone, hall/KW11 home), 140 + 250 mm textured platters with ArUco scale targets + yaw-0 arrow, keyed disc screws | CAD done, sliced |
| Pitch stage (5:1 printed planetary, cradle clears the 250 disc) | CAD done, sweep −45…90 clear, balance checked |
| Camera post (rail, column, sliding head, 15° tilt, Arca clamp) | CAD done, sliced |
| Pixel 8a cradle (lens on the yaw axis) + any-phone sprung jaws, rotating 22 mm polariser disc / polariser arm | CAD done; Pixel lens position still estimated, portrait offset open |
| Holders (hex key, cup, collets, clamp, centring gauge, level plug) on a 3-lug bayonet | CAD done; bayonet v2 test strip to print |
| Light stands + polariser frames for 2× Ulanzi VL49 | CAD done |
| Firmware (ESP32, TMC2209 UART, BLE shutter, web UI, pitch + yaw homing) | 0.3.1 builds (settle 1 s, pitch_max ≤ 92), 14 native tests pass, PC simulator; not flashed |
| Processing (`tools/process.py`: COLMAP + OpenMVS on the CPU, pose priors, ArUco scale, report) | synthetic scan: 100 % aligned, 0.30 px, textured mesh in 19 min |
| Controller PCB (milled on the PrintNC) + box | G-code ready (V-bit, 2mm, 1mm drill + fixture pocket), 52 checks pass; box drawn |

Start here:
- [print guide](docs/print-guide.md): print order;
- [assembly](docs/assembly.md);
- [BOM](docs/bom.md);
- [firmware](docs/firmware.md): build, flash and the first-boot checklist;
- [capture guide](docs/capture-guide.md) and [processing guide](docs/processing-guide.md);
- [processing on this PC](docs/processing.md): COLMAP + OpenMVS on the CPU, `tools/process.py`, the report;
- [automated scan from the PC](docs/pc-scan.md) (spare Pixel 8a over wireless ADB, `tools/scan.py`).

Try the web UI without hardware: `python tools/sim_ui.py`, then open the
address it prints.

CAD: `python tools/cad.py [module]` builds the parts. Then:
- `python tools/cad.py clash <module>`: clash check;
- `python tools/cad.py sweep`: pitch motion check;
- `python tools/cad.py balance`: pitch torque check;
- `python tools/slice.py <plate> <stl…>`: Bambu P1S plates.

## Layout

| Folder      | What                                                                 |
|-------------|----------------------------------------------------------------------|
| `cad/`      | FreeCAD 1.1 parametric CAD. `params.csv` is the master; `scripts/` generate every part; `out/` holds STEP + STL |
| `firmware/` | PlatformIO (Arduino) firmware: motion, BLE shutter, web UI, OTA      |
| `docs/`     | BOM, wiring, assembly, print guide, capture guide                    |
| `tools/`    | CAD build/check launcher, Bambu slicing, web UI simulator, PC scan (`scan.py`), processing (`process.py`) |

## Licence

Hardware: CERN-OHL-S-2.0. Firmware and tools: MIT. See `LICENSE`.
