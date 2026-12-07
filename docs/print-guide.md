# Print guide

All parts are PETG unless noted, 0.20 mm layers, 3 walls, 20% infill, no
supports, on the textured PEI plate. Every STL is already in its print
orientation.

## 1. Tolerance coupon (print this first)

Plate `coupon` below: the test plate, two herringbone test gears and a
bayonet plug. When it's printed, try each feature and note which size works:

| Feature | Sizes on the plate | What to try | Put the winner in `cad/params.csv` |
|---|---|---|---|
| M3 insert holes | 3.9 / 4.0 / 4.1 | press in one of your tree-project inserts with the iron: it should go in straight and not push out at the bottom | `insert_d` |
| Motor D-bores | D5.1 / D5.2 / D5.3 | push onto a NEMA17 shaft: snug, no wobble, slides on by hand | `dbore_d` |
| Hex sockets | H5.1 / H5.2 / H5.3 | the wing's IKEA hex key: slides in without play | `tol_hole` (H = 5.0 + tol_hole ± 0.1) |
| 608 seats | 22.1 / 22.25 / 22.4 | press a 608 in with a vice or thumb pressure: tight, no rattle, and it pushes out through the small hole | `b608_seat` |
| M8 holes | 8.3 / 8.6 | an M8 bolt passes freely | `m8_clear` |
| Test gears | 15T + 20T on the pegs | spin them: they should turn smoothly with a tiny bit of play, no binding at any point | `gear_backlash` (bigger = looser), `gear_ca_extra` |
| Bayonet | plug in the socket | push in, twist 45°, it should click past the detent and not fall out upside down | `tol_slide` (looser), `bay_detent` (click strength) |

Then tell Claude which sizes won and it rebuilds the real parts to suit.

*Note on the first coupon print (7 Dec):* its bayonet socket had the detent
ridge reaching 0.25 mm into the bore, so the plug may feel tight in one spot
near the end of the twist. Fixed in the generator; the real parts don't have it.

## 2. Turntable (yaw)

Plate `turntable` below. Hardware: NEMA17 + 4× M3×8 (through the deck slots),
M8×45 bolt head-up + 2 washers + nyloc, 2× 608 pressed into the hub from
below, 3× M3 inserts in the hub flange + 3× M3×8 socket caps through the
platter, M3×4 grub + M3 nut in the pinion collar, 4× M3 inserts in the housing
side bosses (for the yoke arms later), 1× M3 insert + M3 thumbscrew in the
hex-key holder. Wait for the coupon results before printing it: the 608
seat, insert holes, D-bore and gear backlash all come from the coupon.

<!-- sliced -->

## Sliced plates (P1S, PETG, 0.20 mm, 3 walls, 20% infill)

Made by `python tools/slice.py <plate> <stl...>`. Open the file in Bambu Studio and print.

| Plate | Parts | Time | PETG | File |
|---|---|---|---|---|
| coupon | coupon_bay_plug, coupon_gear15, coupon_gear20, coupon_plate | 1h 42m 5s | about 45 g | [coupon.gcode.3mf](../cad/out/plates/coupon.gcode.3mf) |
| turntable | yaw_housing, yaw_pinion, platter_hub_gear, platter_disc, holder_hex_key | 4h 5m 15s | about 147 g | [turntable.gcode.3mf](../cad/out/plates/turntable.gcode.3mf) |

<!-- /sliced -->
