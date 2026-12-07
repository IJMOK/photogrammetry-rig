# Photogrammetry rig

A motorised 2-axis (tilt + turn) photogrammetry rig for small objects, built
around an ESP32, two TMC2209 drivers and two NEMA17 steppers. The object turns
and tilts in front of a fixed phone. The ESP32 pairs with the phone as a
Bluetooth keyboard and presses Volume Up to take each photo.

First job: scanning the surviving wing of a Timemaster toucan alarm clock so
the lost one can be mirrored and printed.

> Status: Milestone 1 (scaffold). Photos to follow once there is hardware.

## Layout

| Folder      | What                                                                 |
|-------------|----------------------------------------------------------------------|
| `cad/`      | FreeCAD 1.1 parametric CAD. `params.csv` is the master; `scripts/` generate every part; `out/` holds STEP + STL |
| `firmware/` | PlatformIO (Arduino) firmware: motion, BLE shutter, web UI, OTA      |
| `docs/`     | BOM, wiring, assembly, print guide, capture guide                    |
| `tools/`    | Helper scripts (ADB trigger, slicing)                                |

## Licence

Hardware: CERN-OHL-S-2.0. Firmware and tools: MIT. See `LICENSE`.
