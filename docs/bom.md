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
| NEMA17 steppers + cables | 2 | cables included (Rob, 7 Dec). *Model number gives the rated current* |
| 12 V PSU (≥2 A) + DC barrel jacks (several types) | 1 | on hand (Rob, 7 Dec) |
| Mini560 5 V buck | 1 | tree project (2 spare) |
| 608 bearings | **6** | *check the count; a 10-pack is ~£5 on AliExpress* |
| M3 heat-set inserts | ~41 | tree project: 800 twill-knurled M2 + M3 (fit for a 4.0 hole, checked on the coupon) |
| M3 / M4 screws, nuts, nylocs, washers | ~45 M3, 6 M4 | tree project stock: *check you have 8/10/12/16/20 mm M3 and 4× M3×40* |
| 10 kΩ and 1 kΩ resistors | 3 + 2 | tree project (10 k) + Rob's 1 k (7 Dec) |
| 0.1 µF ceramic | 2 | tree project (20): decoupling at each driver's VIO |
| 5.08 mm 2-way screw terminals (KF2EDG) | 4 | tree project: 12 V in + 2 per motor, or use JST-XH |
| 3 A ATO blade fuses | 1 | tree project (20), in an inline holder, or as Rob's PSU allows |
| 18 AWG silicone wire, 24 AWG jumpers | | tree project |
| Single-sided FR4 copper clad (1.2 mm) | 1 piece ~100×80 | *check you have some left from the tree boards* |
| 1.0 mm flat end mill | 1 | drilling, outline, pocket clearing |
| Microswitch (KW10 style) | 1 | "probably somewhere" |
| PETG, PLA, Blu-Tack, soldering iron | | |

## Order: all AliExpress (Rob, 7 Dec)

Listings found by web search on 7 Dec 2026. **AliExpress pages couldn't be read
live, so prices and stock are unverified:** check the variant, price and UK
delivery on the page before buying. For commodity parts, the search wording is
given instead of a link: pick a listing with 4.7+ stars and plenty of orders.

### A. Lighting and capture (these decide how well the glossy wing scans)

| Item | Qty | Listing / search | Notes |
|---|---|---|---|
| Ulanzi VL49 mini LED panel | 2 | [Ulanzi VL49 RGB, 2500–9000K, 2000 mAh](https://www.aliexpress.com/item/1005001657822748.html) (Ulanzi Official Store); alt [listing 2](https://www.aliexpress.com/item/1005001616242515.html) | search saw $13.52–32.51 depending on variant. Pick the 2000 mAh Type-C version with CRI 95+. The RGB has a white mode, which is the one to use |
| Linear polarising film, ~20×30 cm, **non-adhesive** | 1 pack (2 sheets) | search **"Selens 2Pcs 20*30cm Non-Adhesive Linear Polarizing Film"**; adhesive version [1005006112268069](https://www.aliexpress.com/i/1005006112268069.html) | non-adhesive slides into the printed frames. One sheet does both lights, the other is spare. Edmund Optics UK XP38 is the quality fallback |
| 37 mm clip-on CPL for phone | 1 | [ZOMEI 37mm clip CPL](https://www.aliexpress.com/item/32730220828.html), or search **"37mm CPL clip phone polarizer"** | ZOMEI is a real filter brand. The cradle holds the filter, so the clip is only a spare |
| Disappearing scanning spray (optional) | 1 | [GHOST vanishing 3D scanning spray, Ateco, 200/400 ml](https://www.aliexpress.us/item/3256803757815347.html) | sublimates like AESUB. Aerosols may not ship to the UK from AliExpress: if not, AESUB Blue from [3DJake UK](https://www.3djake.uk/aesub/blue-scanning-spray), £30.50 |

### B. Tools and electronics

| Item | Qty | Listing / search | ~£ |
|---|---|---|---|
| V-bit engraving cutters, 3.175 shank | 1 set | [**"10pcs 30D×0.2mm"** option](https://www.aliexpress.com/item/1005005618497101.html) (Rob read £9.89) | 9.89 |
| 100 µF **35 V** electrolytic | 5+ | search **"100uF 35V electrolytic capacitor 6.3x11"** | 1–2 |
| Female header strip 2.54 mm 1×40 | 2 | search **"2.54mm female header 1x40 single row"** | 1–2 |
| KW10 microswitch, roller lever | 2 | search **"KW10 micro limit switch roller lever"** (or KW11-3Z) | 1–2 |
| A3144 hall sensor + 6×3 mm magnets | 2 + 10 | search **"A3144 hall sensor"**, **"6x3mm neodymium magnet N52"** | 2 |
| 1/4"-20 × 3/8" camera screws | 4 | search **"1/4 camera screw 3/8 inch"** | 1–2 |
| Compression spring assortment | 1 box | search **"compression spring assortment box"** | 3–4 |
| 608ZZ bearings | 10 (only if you have fewer than 6) | search **"608ZZ bearing 10pcs"** | 3–5 |
| M8×60 + M8×45 bolts, nylocs, washers; 20× M8 nuts | 1 set | Screwfix/Toolstation is quicker | 5 |
| Stick-on rubber feet | 4 | search **"self adhesive rubber feet 12mm"** | 1 |

### Filament

PETG for structural parts and gears, PLA in two contrasting colours for the
textured platter. Grams per part come from Bambu Studio once the CAD exists.

## Rough spend

| Group | ~£ |
|---|---|
| Lighting + film + CPL (A) | 35–60 |
| Tools + electronics (B) | 30 |
| Spray (optional) | 15–30 |
| **Total** | **~65–120** |

## Deliberately left out

- **GT2 belt/pulleys**: printed gears instead.
- **1/4"-20 on the Arca clamp and phone plate** (Rob, 7 Dec): kept only for the two lights.
- **Perfboard**: a milled PCB instead.
- **Resistors, motor cables, DC jacks, PSU**: on hand.
- **Aluminium extrusion**: the camera rail is printed in two pieces.
- **Lazy-susan bearing**: the platter runs on 2× 608 on an M8 axle.
