# Bill of materials

Locked 7 Dec 2026 so ordering can start before the CAD is finished. Quantities
come from the parts register [`cad/parts.csv`](../cad/parts.csv), which lists
every printed part and the bought hardware it uses, rounded up to sensible pack
sizes. Prices are rough UK prices from a search on 7 Dec 2026. Check them when
you order.

The drive is all printed gears (planetary pitch, herringbone yaw), so **no GT2
belt or pulleys are needed**.

## Already have

| Item | Qty | Notes |
|---|---|---|
| ESP32-U (WROOM-32U) | 1 | spare from the tree project |
| TMC2209 StepStick drivers | 2 | |
| NEMA17 steppers | 2 | *check: do they come with cables? Model number = rated current* |
| 12 V PSU (≥2 A) + 5 V buck | 1 | |
| 608 bearings (8×22×7) | **6 needed** | *check how many you have; a 10-pack is ~£6* |
| Microswitch (KW10 style) | 1 | "probably got something": the mount takes KW10 *or* a hall sensor |
| Blu-Tack, superglue, soldering iron | | heat-set inserts go in with the iron |

## Order now

### 1. Fasteners (Amazon UK, next day)

| Item | Qty needed | Buy | ~£ |
|---|---|---|---|
| M3 brass heat-set inserts, **5.7 mm long, 4.0 mm hole** (ruthex-type M3×5.7) | ~41 | 100 pack | 8–12 |
| M3 socket cap assortment incl. 8/10/12/16/20 + nuts + nylocs | ~45 | kit (stainless or black) | 10 |
| M3×40 socket cap (planetary → motor) | 4 | pack of 10 (if the kit stops at 30) | 3 |
| M3×4 grub screws (gears on D-shafts) | 2 | pack | 3 |
| M4 bolts 25/30/40 + M4 nuts + washers | 6 bolts, 10 nuts | M4 kit | 8 |
| M8×60 bolt + M8×45 bolt, 2× M8 nyloc, 4× M8 washers | 1+1 | Screwfix / Toolstation / Amazon | 4 |
| M8 nuts (counterweight mass) | ~20 | bag (or use 2p coins) | 4 |
| 1/4"-20 × 3/8" camera screws + 1/4"-20 hex nuts | 3 + 2 | "camera screw kit" | 6 |
| M2×10 + nuts (KW10 switch) | 2 | small pack | 2 |
| Compression spring assortment (phone clamp, spring clamp) | 3 | assortment box | 6 |
| Stick-on rubber feet | 4 | pack | 3 |

### 2. Electronics (Amazon UK / CPC)

| Item | Qty | ~£ |
|---|---|---|
| 100 µF 35 V electrolytic (one at each driver's VM) | 2 (+spares) | 2 |
| Resistors 1 kΩ (UART TX) and 10 kΩ (EN pull-ups, home) | 2 + 4 | 2 (or from a kit) |
| Perfboard 7×9 cm + female header strips | 1 | 5 |
| 5.08 mm 2-pin screw terminals | 4 | 2 |
| DC barrel jack 5.5×2.1 panel mount + inline 3 A blade fuse | 1 | 4 |
| KW10 microswitch with lever (if yours doesn't turn up) | 1 | 3 |
| A3144 hall sensor + 6×3 mm neodymium magnets (alternative home) | 1 + few | 4 |
| 22 AWG silicone wire, JST-XH 4-pin pigtails for the motors | | 8 |

### 3. Lighting and cross-polarisation (longest lead, order first)

| Item | Qty | Where | ~£ |
|---|---|---|---|
| Ulanzi VL49 mini LED panel (has a 1/4" thread + cold shoe, USB-C) | 2 | Park Cameras / Harrison / Amazon | 15–19 each |
| Linear polarising film, 150×150 mm XP38 (covers both panels + spare) | 1 | [Edmund Optics UK](https://edmundoptics.co.uk/p/150-x-150mm-38-transmission-linear-polarizing-film-xp38/47449), 3–4 day lead | ~17 + VAT |
| 37 mm clip-on CPL for phone (the cradle has a slot for it) | 1 | eBay / Amazon UK | 8–18 |

### 4. Capture consumable (optional but recommended for the glossy green wing)

| Item | Qty | Where | ~£ |
|---|---|---|---|
| AESUB Blue scanning spray 400 ml (sublimates in ~4 h, leaves nothing behind) | 1 | [3DJake UK](https://www.3djake.uk/aesub/blue-scanning-spray) | 30.50 |

Cross-polarisation alone may be enough. The spray is the fallback if the
gloss still breaks the scan. It goes off by itself, so it's safe on an
irreplaceable part.

### 5. Filament

PETG for structural parts and gears (about 0.6–0.8 kg for the whole rig, to be
firmed up by slicing). PLA in two contrasting colours (white + black) for the
textured platter. Quantities in grams will come from Bambu Studio once the CAD
exists.

## Rough total

| Group | ~£ |
|---|---|
| Fasteners | 55 |
| Electronics | 30 |
| Lighting + polariser | 65–75 |
| Scanning spray (optional) | 30 |
| **Total** | **~150–190** |

## Deliberately left out

- **GT2 belt/pulleys**: not needed with printed gears.
- **1/4"-20 heat-set inserts**: hard to get in small UK quantities, so a captive 1/4"-20 nut is used instead.
- **Aluminium extrusion**: the camera rail is printed in two pieces.
- **Lazy-susan bearing**: the platter runs on 2× 608 on an M8 axle.
