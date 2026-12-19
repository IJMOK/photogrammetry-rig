# Print guide

**Back strip clear (16 Dec):** `tools/slice.py` keeps every part in front of Y216. The printer's camera
check after a print can only raise the bed for a close look when nothing was printed under the parked
head (Y > 220); otherwise the next start waits for the "Bed's clear, start" button. Long single parts
that can't fit (cradle_spine, 306 mm, diagonal) use `--full-bed`: queue them last.

All parts are PETG unless noted, 0.20 mm layers, 3 walls, 20% infill, no
supports, on the textured PEI plate. Every STL is already in its print
orientation. Every plate in the table at the bottom is sliced from the current
CAD (12 Dec): open the `.gcode.3mf` in Bambu Studio and print. The two platter
plates are `.3mf` two-colour projects: open, map the filaments, then Slice (see
"Platter discs" below). The core rig is about **35 h and 1.24 kg**; the
optional plates add about 6 h, the `tests` plate 2.5 h.

## Print order

**Supports (14 Dec, Rob):** the first uprights wanted a little support on the bearing bores and
faces, and up to ~10% extra material is fine for good parts. `tools/slice.py --support` adds tree
supports anywhere. Measured against the unsupported slices: camera_post +5%, cradle_spine +5%,
cradle +3%, pitch_small +2%, gearbox +1%, turntable_mech +1%, upright_drive +1% (all now sliced with
support); camera_rail, holders_extra, polariser_arm 0% (left unsupported). **holders stays
unsupported** on purpose: its support would sit in socket_boss's bayonet groove, where leftovers would
spoil the 0.55 detent. Over 10%: show Rob before printing.

`turntable_mech` (yaw housing, pinion, hub gear; 3 h 20, 103 g) is the turntable plate without the
two-colour platter, so it can start from the SD card; the platter disc + inlay stay a Studio job.

Status as of 13 Dec. "Blocked" plates are sliced (or still to be sliced) but
wait for a test result, because the result changes their geometry.

**Ready now**

| Plate | What | Time | PETG | Notes |
|---|---|---|---|---|
| `tests` | coupon, test gears + pins, bayonet strip + plug | 2 h 31 | 67 g | done 13 Dec: gears perfect at backlash 0.2 (bores reamed 6 mm for steel pins); bayonet 13 Dec: 0.6 best (weak click) -> `bay_detent` 0.6 |
| `turntable` | yaw housing, pinion, hub gear, 140 platter + inlay | 4 h 21 | 140 g | two-colour project, slice in Studio (see "Platter discs") |
| `gearbox` | planetary: sun, 3 planets, carrier + cap, ring halves, 3 stand-in pins | 3 h 22 | 81 g | ream the planet bores with a 6 mm drill; stand-in pins now print at about 6.0 (were 6.17) |
| `upright_drive` | drive upright | 3 h 33 | 154 g | |
| `upright_idle` | idle upright (tilt ticks, stop bracket) | 3 h 36 | 149 g | |
| `pitch_arms` | both cradle arms | 3 h 50 | 154 g | |
| `pitch_small` | counterweight, pitch stop, 4 knobs, home mounts, `yaw_mesh_jig`, 8 cable clips | 1 h 55 | 47 g | |
| `camera_rail` | camera rail | 1 h 19 | 50 g | |
| `camera_post` | carriage, column, head + Arca jaw, 3 knobs | 3 h 33 | 138 g | |
| `cradle_spine` | cradle spine | 1 h 28 | 56 g | |
| `cradle` | bare Pixel 8a jaws + polariser clip, ring, retainer | 1 h 37 | 36 g | built from the measured lens (12 Dec) |
| `cradle_uni` | universal jaws (other phones) | 1 h 04 | 29 g | optional |
| `polariser_arm` | polariser arm for the universal jaws | 32 min | 13 g | optional, with `cradle_uni` |
| `platter_250` | 250 mm platter + white inlay (ribbed) | 4 h 32 | 137 g | optional; two-colour project, slice in Studio |
| `holders` | `socket_boss` (detent 0.6), hex-key holder, centring gauge, level plug | 1 h 58 | 43 g | what the wing scan needs |
| `holders_extra` | cup, 3 collets + collar, spring clamp | 1 h 51 | 41 g | optional |
| `bay_v3` | v3 detent strip: ramped 6° bumps R0.4 / R0.55 / R0.7 | 40 min | 20 g | test with the plug from `tests`; if one clicks better, set `bay_bump_w` 6 + that height and reprint `socket_boss` only |

**Blocked**

| Plate | What | Waits for | Then |
|---|---|---|---|
| `lights` | VL49 feet, posts, plates, polariser sleeves + bezels | **VL49 size** (80 × 66 × 30 mm assumed): check with calipers | re-slice if it differs |
| `electronics` | box tray + lid | **milled controller board** (the box is shaped round it) | re-slice if the board changes |

**Platter discs (AMS, 8 Dec):** the disc prints **face down**. The pattern
(blobs, 50 mm crosshairs, labels) is a flush inlay one 0.2 mm layer thick, so
it's the white part of the first layer, laid straight onto the plate, which
gives the sharpest edges.

The `turntable` and `platter_250` plates are ready-made two-colour **projects**
(`cad/out/plates/turntable.3mf`, `platter_250.3mf`, not `.gcode.3mf`): the disc
and its inlay are already one object, disc on filament 1 (black), inlay on
filament 2 (white), registered to each other (12 Dec fix: the inlay used to be
exported ~0.5 mm off its pockets). Open the project, map filament 1 to the black
AMS slot and filament 2 to white, then **Slice** and print. Expect one filament
change on layer 1.

By hand instead: load `platter_disc.stl` and `platter_inlay.stl` together,
answer **Yes** to "load as a single object with multiple parts", set the disc to
black and the inlay to white.

The bayonet socket is now its own part,
`socket_boss` (PETG). Its spigot centres the disc on the hub, and its flange
clamps the disc with the same 3 screws (now M3×10). So the disc is a flat
plate, and both discs share one boss.

## 1. Tolerance coupon (done 7 Dec)

Results from Rob, now in `cad/params.csv`:

| Feature | Sizes on the plate | Winner | Parameter |
|---|---|---|---|
| M3 insert holes | 3.9 / 4.0 / 4.1 | **4.0** | `insert_d` |
| Motor D-bores | D5.1 / D5.2 / D5.3 | all tight: **5.4** | `dbore_d` |
| Hex sockets | H5.1 / H5.2 / H5.3 | **5.2** (key is 5.00 across flats) | `hex_af` + `tol_hole` |
| 608 seats | 22.1 / 22.25 / 22.4 | **22.25** | `b608_seat` |
| M8 holes | 8.3 / 8.6 | **8.3** | `m8_clear` |
| Bayonet | plug in socket | **jammed straight away** | redesigned: see below |

**Bayonet v2.** The old click ridge sat on the groove floor and nothing could
flex past it. Now only a 5° nub at the back of each lug reaches the groove
wall; it rides over a small radial bump in the last few degrees of the
twist (simulated: free to 35°, click at 38–42°, free again when locked at
45°, hard stop after). Print `bayonet_v2`: push the plug into each socket and
twist. Pick the one that clicks firmly but still turns by hand, and tell
Claude (sets `bay_detent`: 0.4 / 0.5 / 0.6).

## 2. Turntable (yaw)

Hardware: NEMA17 + 4× M3×8 button head + M3 washers through the deck slots
(set with `yaw_mesh_jig`), M8×45 socket-cap screw head-up + 2× 1.6 mm washers +
nyloc, 2× 608 pressed into the hub from below (retaining compound), 3× M3
inserts in the hub flange + 3× M3×12 socket caps through `socket_boss` and the
platter, M3×6 grub + M3 nut in the pinion collar, 1× M3 insert + M3 thumbscrew in the hex-key holder. The
housing's side bosses take no inserts now: the cradle arms carry them, and
4× M3×14 go in from inside the housing.

Yaw home, choose one: an A3144 face up in the deck pocket + a 6×3 mm magnet in
the pocket under the hub gear (r 30, 300°); or `yaw_switch_mount` (2 inserts,
2× M3×10 countersunk through the −X wall) with a KW11-3Z on 2× M3×16 + nuts,
pressed by the fin's ramped lobe on the gear (245°). The gear has both
features, so it prints the same either way.

## 3. Camera post

Rail: 4× 3.5×16 wood screws into the base board (or leave it loose on the table for
yaw-only). Carriage: M4×16 down into an M4 nut slid into the rail channel from
an end, knob on the head. Column: 2× M3 inserts in its foot, 2× M3×10
through the carriage boss. Head block: M4 nut in the back pocket + M4×20
with knob (height lock). The Arca clamp is built into the head block (there is
no tilt joint now). Arca jaw: M4 nut dropped into the slot from the top, M4×40
from the jaw side with a knob. Knobs: push the bolt head into the pocket (the
hex pin drives the socket); a drop of glue if loose.

## 4. Cradle

The jaws slide on the spine: one M4×14 + nut (in the spine channel) + knob
each. The phone goes in buttons edge **down**: it rests on small ledges in
the jaws and floats 1.5 mm above the spine, so nothing presses the buttons.
Cut a 22 mm disc of polariser film, drop it into the ring and press the
retainer in. The clip hooks over the phone's top edge and slides along to
line the ring up with the lens.

## 5. Lights

Feet: 4× 4×14 wood screws each, insert + M3 thumbscrew to lock the post (height and
pan). Tilt: M4×25 + nut + knob. The light screws onto the plate with a
1/4"-20 × 3/8" socket cap from below. Cut film to 84 × 70 mm, lay it in
the sleeve and press the bezel's pins in.

## 6. Pitch stage

See [assembly.md](assembly.md). The arms print lying on their flat side
(`(1, 0, 0, -90)` in `pitch.py`), C-channel open upwards, with 2 inserts each
in the root pad. Both legs have a 6×3 magnet pocket; only `cradle_arm_l`'s
(idle side) is used, and only for the pitch hall.

## Home sensor parts (choose one per axis)

| Part | For | Print | Hardware |
|---|---|---|---|
| `hall_home_pitch` | A3144 pitch home in place of the KW11-3Z | as modelled: the 0.4 mm sensor skin on the bed, shaft open upwards | A3144, 2× M3×16 into the idle upright's inserts |
| `yaw_switch_mount` | KW11-3Z yaw home | upside down: switch seat on the bed, plate standing up | 2 inserts, 2× M3×10 countersunk, 2× M3×16 + 2× M3 nut for the switch |

Both are small PETG parts: add them to the `upright_idle` and `turntable`
plates when those are re-sliced.

## Other new parts (not on a plate yet)

| Part | Print | Qty | Hardware |
|---|---|---|---|
| `cable_clip` | top face down (feet up), no supports; `(1, 0, 0, 180)` | 7 (plus a spare) | 2× 3.5×12 countersunk wood screws each |
| `yaw_mesh_jig` | flat, any face down; 14 × 71.5 × 3 mm | 1 | none. Workshop jig for setting the yaw motor, not part of the finished rig |

## Print orientations (wave 3)

Each is the part's `PARTS` entry in `cad/scripts/parts/*.py` (orientation text,
then the print rotation about an axis, in degrees). The STLs are already
rotated, so this is for checking the slicer.

| Part | Orientation | Rotation |
|---|---|---|
| `upright_drive` | on its inner face (608 seat down) | `(0, 1, 0, -90)` |
| `upright_idle` | on its inner face (608 seat down) | `(0, 1, 0, 90)` |
| `cradle_arm_r`, `cradle_arm_l` | lying on the flat side, C-channel open upwards | `(1, 0, 0, -90)` |
| `cradle_spine` | top face (jaw seat) down, dovetail up | `(1, 0, 0, 180)` |
| `cradle_jaw`, `cradle_jaw_spring` (and `_cased`, `_uni`) | on the side, front (+Y) face down: base, wall and front lip on the bed; the spring's flexure strips are upright walls, bending in their layers | `(1, 0, 0, -90)` |
| `pol_clip` (and `_cased`) | on its +X end (the end stop on the bed): the C profile in the layers | `(0, 1, 0, 90)` |
| `pol_ring` | flange down | `(1, 0, 0, 90)` |
| `pol_retainer` | flange down | `(1, 0, 0, -90)` |
| `pol_arm_post_uni` | flat: the upright's back face on the bed, foot on top; holes and slots vertical | `(1, 0, 0, 90)` |
| `pol_arm_bar_uni` | back face down, front (scale) up | `(1, 0, 0, -90)` |
| `yaw_switch_mount` | upside down: switch seat on the bed, plate standing up | `(1, 0, 0, 180)` |
| `polariser_bezel` | flat, pins up | `(1, 0, 0, -90)` |
| `head_block` | sleeve upright as modelled (Arca seat up, 45° wedge under the clamp body, no supports) | none |
| `arca_jaw` | upside down (tongue up) | `(1, 0, 0, 180)` |

<!-- sliced -->

## Sliced plates (P1S, PETG, 0.20 mm, 3 walls, 20% infill)

Made by `python tools/slice.py <plate> <stl...>`. Open the file in Bambu Studio and print. A `.3mf` (not `.gcode.3mf`) is a two-colour project: open it, check the inlay is on the white filament, then Slice and print.

| Plate | Parts | Time | PETG | File |
|---|---|---|---|---|
| bay_v3 | coupon_bay_test_v3 | 44m 41s | about 20 g | [bay_v3.gcode.3mf](../cad/out/plates/bay_v3.gcode.3mf) |
| camera_post | camera_carriage, camera_column, head_block, arca_jaw, knob_m4, knob_m4, knob_m4 | 4h 10m 56s | about 145 g | [camera_post.gcode.3mf](../cad/out/plates/camera_post.gcode.3mf) |
| camera_rail | camera_rail | 1h 23m 45s | about 50 g | [camera_rail.gcode.3mf](../cad/out/plates/camera_rail.gcode.3mf) |
| cradle | cradle_jaw, cradle_jaw_spring, pol_clip, pol_ring, pol_retainer | 1h 49m 43s | about 37 g | [cradle.gcode.3mf](../cad/out/plates/cradle.gcode.3mf) |
| cradle_a | cradle_jaw | 32m 28s | about 8 g | [cradle_a.gcode.3mf](../cad/out/plates/cradle_a.gcode.3mf) |
| cradle_b | pol_ring, pol_retainer | 17m 7s | about 3 g | [cradle_b.gcode.3mf](../cad/out/plates/cradle_b.gcode.3mf) |
| cradle_spine | cradle_spine | 1h 54m 45s | about 59 g | [cradle_spine.gcode.3mf](../cad/out/plates/cradle_spine.gcode.3mf) |
| cradle_uni | cradle_jaw_uni, cradle_jaw_spring_uni | 1h 16m 6s | about 30 g | [cradle_uni.gcode.3mf](../cad/out/plates/cradle_uni.gcode.3mf) |
| electronics | ebox_tray, ebox_lid | 2h 34m 0s | about 98 g | [electronics.gcode.3mf](../cad/out/plates/electronics.gcode.3mf) |
| gearbox | pl_sun, pl_planet, pl_planet, pl_planet, pl_carrier, pl_carrier_cap, pl_ring_a, pl_ring_b, pl_pin, pl_pin, pl_pin | 3h 26m 30s | about 82 g | [gearbox.gcode.3mf](../cad/out/plates/gearbox.gcode.3mf) |
| holders | socket_boss, holder_hex_key, centring_gauge, level_plug | 2h 2m 5s | about 43 g | [holders.gcode.3mf](../cad/out/plates/holders.gcode.3mf) |
| holders_a | socket_boss | 29m 52s | about 12 g | [holders_a.gcode.3mf](../cad/out/plates/holders_a.gcode.3mf) |
| holders_b | holder_hex_key | 42m 59s | about 7 g | [holders_b.gcode.3mf](../cad/out/plates/holders_b.gcode.3mf) |
| holders_extra | holder_cup, holder_collet_3, holder_collet_5, holder_collet_8, collet_collar, holder_clamp | 1h 55m 15s | about 41 g | [holders_extra.gcode.3mf](../cad/out/plates/holders_extra.gcode.3mf) |
| lights | light_foot, light_foot, light_post, light_post, light_plate, light_plate, polariser_sleeve, polariser_sleeve, polariser_bezel, polariser_bezel | 4h 10m 50s | about 137 g | [lights.gcode.3mf](../cad/out/plates/lights.gcode.3mf) |
| pitch_arms | cradle_arm_r, cradle_arm_l | 3h 53m 53s | about 154 g | [pitch_arms.gcode.3mf](../cad/out/plates/pitch_arms.gcode.3mf) |
| pitch_rings | pl_ring_a, pl_ring_b | 2h 14m 55s | about 58 g | [pitch_rings.gcode.3mf](../cad/out/plates/pitch_rings.gcode.3mf) |
| pitch_small | counterweight, pitch_stop, knob_m4, knob_m4, knob_m4, knob_m4, hall_home_pitch, yaw_switch_mount, yaw_mesh_jig, cable_clip, cable_clip, cable_clip, cable_clip, cable_clip, cable_clip, cable_clip, cable_clip | 2h 1m 3s | about 48 g | [pitch_small.gcode.3mf](../cad/out/plates/pitch_small.gcode.3mf) |
| platter_250 | platter_disc_250, platter_inlay_250 | 4h 33m 59s + colour swap | about 137 g | [platter_250.3mf](../cad/out/plates/platter_250.3mf) |
| polariser_arm | pol_arm_post_uni, pol_arm_bar_uni, pol_ring, pol_retainer | 37m 13s | about 13 g | [polariser_arm.gcode.3mf](../cad/out/plates/polariser_arm.gcode.3mf) |
| socket_boss | socket_boss | 29m 52s | about 12 g | [socket_boss.gcode.3mf](../cad/out/plates/socket_boss.gcode.3mf) |
| tests | coupon_plate, coupon_gear15, coupon_gear20, pl_pin, pl_pin, coupon_bay_test, coupon_bay_plug | 2h 33m 35s | about 67 g | [tests.gcode.3mf](../cad/out/plates/tests.gcode.3mf) |
| tray_rest | cradle_spine, centring_gauge, level_plug, cradle_jaw_spring, pol_clip | 4h 14m 19s | about 110 g | [tray_rest.gcode.3mf](../cad/out/plates/tray_rest.gcode.3mf) |
| turntable | yaw_housing, yaw_pinion, platter_hub_gear, platter_disc, platter_inlay | 4h 22m 37s + colour swap | about 140 g | [turntable.3mf](../cad/out/plates/turntable.3mf) |
| turntable_mech | yaw_housing, yaw_pinion, platter_hub_gear | 3h 19m 30s | about 103 g | [turntable_mech.gcode.3mf](../cad/out/plates/turntable_mech.gcode.3mf) |
| upright_drive | upright_drive | 3h 45m 10s | about 156 g | [upright_drive.gcode.3mf](../cad/out/plates/upright_drive.gcode.3mf) |
| upright_idle | upright_idle | 3h 39m 22s | about 149 g | [upright_idle.gcode.3mf](../cad/out/plates/upright_idle.gcode.3mf) |

<!-- /sliced -->
