# Bill of materials

Locked 7 Dec 2026 so ordering can start before the CAD is finished. Quantities
come from the parts register [`cad/parts.csv`](../cad/parts.csv), which lists
every printed part and the bought hardware it uses. "From the tree project"
means stock left over from StairTreeChoir (its `docs/bom.md`). Prices are
rough, from a search on 7 Dec 2026.

The drive is all printed gears (planetary pitch, herringbone yaw), so **no GT2
belt or pulleys are needed**. The controller is a **milled PCB**, as on the tree
project, cut with V-bits.

## Already have (check counts)

| Item | Need | Source / notes |
|---|---|---|
| ESP32-DevKitC-32U, 38-pin | 1 | spare from the tree project (Espressif DevKitC pinout) |
| TMC2209 StepStick drivers | 2 | |
| NEMA17 steppers | 2 | *check: cables included? Model number gives the rated current* |
| 12 V PSU (≥2 A) | 1 | |
| Mini560 5 V buck | 1 | tree project (2 spare) |
| 608 bearings | **6** | *check the count; a 10-pack is ~£5 on AliExpress* |
| M3 heat-set inserts | ~41 | tree project: 800 twill-knurled M2 + M3 (fit for a 4.0 hole, checked on the coupon) |
| M3 / M4 screws, nuts, nylocs, washers | ~45 M3, 6 M4 | tree project stock: *check you have 8/10/12/16/20 mm M3 and 4× M3×40* |
| 10 kΩ resistors | 3 | tree project (100) |
| 0.1 µF ceramic | 2 | tree project (20): decoupling at each driver's VIO |
| 5.08 mm 2-way screw terminals (KF2EDG) | 4 | tree project: 12 V in + 2 per motor, or use JST-XH |
| 3 A ATO blade fuses | 1 | tree project (20): needs an inline ATO holder |
| 18 AWG silicone wire, 24 AWG jumpers | | tree project |
| Single-sided FR4 copper clad (1.2 mm) | 1 piece ~100×80 | *check you have some left from the tree boards* |
| 1.0 mm flat end mill | 1 | drilling, outline, pocket clearing |
| Microswitch (KW10 style) | 1 | "probably somewhere" |
| PETG, PLA, Blu-Tack, soldering iron | | |

## Order

### A. AliExpress (about a week: order today)

| Item | Qty | ~£ | Notes |
|---|---|---|---|
| [V-bit engraving cutters, 3.175 shank, **"10pcs 30D×0.2mm"** option](https://www.aliexpress.com/item/1005005618497101.html) | 1 set | 9.89 | PCB isolation. 0.2 tip survives better than 0.1; ~0.25 mm cut at 0.1 depth |
| 100 µF **35 V** electrolytic (e.g. 6.3×11) | 5 (2 used) | 2 | **Don't use the tree project's 10 V ones**: they sit across 12 V |
| 1 kΩ resistors | pack | 1 | TMC2209 UART TX line |
| Female header strip 2.54, 1×40 (break to 4× 1×8 for the drivers) | 2 | 2 | drivers plug in, so a dead one swaps out |
| JST-XH 2.54 4-pin sockets + pigtails | 3 | 3 | motor plugs (skip if the motors come with Dupont/XH leads you like) |
| DC barrel jack 5.5×2.1 panel mount + inline ATO fuse holder | 1 + 1 | 3 | 12 V in, fused 3 A |
| KW10 microswitch with roller lever | 2 | 2 | if yours doesn't turn up |
| A3144 hall sensor + 6×3 mm neodymium magnets | 2 + 10 | 2 | alternative home sensor |
| 1/4"-20 × 3/8" camera screws | 4 | 2 | **lights only**: VL49 into the printed light heads |
| Compression spring assortment | 1 box | 4 | phone clamp, spring clamp |
| M2×10 screws + nuts | 4 | 1 | KW10 mounting (if not in stock) |
| M8×60 + M8×45 bolts, 2× nyloc, 4× washers (or Screwfix) | 1 set | 3 | pitch and platter axles |
| M8 nuts | 20 | 3 | counterweight mass (or 2p coins) |
| Stick-on rubber feet | 4 | 1 | |

### B. UK (lighting: these decide how well the glossy wing scans)

| Item | Qty | Where | ~£ |
|---|---|---|---|
| Ulanzi VL49 mini LED panel (1/4" thread + cold shoe, USB-C) | 2 | Park Cameras / Harrison Cameras / Amazon UK | 15–19 each |
| Linear polarising film, 150×150 mm XP38 | 1 | [Edmund Optics UK](https://edmundoptics.co.uk/p/150-x-150mm-38-transmission-linear-polarizing-film-xp38/47449), 3–4 days | ~17 + VAT |
| 37 mm clip-on CPL for the phone | 1 | eBay / Amazon UK (or AliExpress) | 8–18 |

### C. Optional

| Item | Where | ~£ |
|---|---|---|
| AESUB Blue scanning spray 400 ml (vanishes in ~4 h, safe on an irreplaceable part) | [3DJake UK](https://www.3djake.uk/aesub/blue-scanning-spray) | 30.50 |

Try cross-polarisation first. The spray is the fallback if the gloss still
breaks the scan.

### Filament

PETG for structural parts and gears, PLA in two contrasting colours for the
textured platter. Grams per part come from Bambu Studio once the CAD exists.

## Rough spend

| Group | ~£ |
|---|---|
| AliExpress (A) | 40 |
| Lighting (B) | 65–75 |
| Spray (C, optional) | 30 |
| **Total** | **~105–145** |

## Deliberately left out

- **GT2 belt/pulleys**: printed gears instead.
- **1/4"-20 on the Arca clamp and phone plate** (Rob, 7 Dec): kept only for the two lights.
- **Perfboard**: a milled PCB instead.
- **Aluminium extrusion**: the camera rail is printed in two pieces.
- **Lazy-susan bearing**: the platter runs on 2× 608 on an M8 axle.
