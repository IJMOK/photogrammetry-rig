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
| 12 V PSU (≥2 A) + DC barrel jacks (several types) | 1 | on hand: 12 V 2 A found 14 Dec (preferred: cooler drivers, more margin). A 24 V 2 A one works too: Rob's Mini560 is rated 6–30 V; 24 V gives more torque at speed, not more holding torque (that is the current setting) |
| Mini560 5 V buck | 1 | tree project (2 spare) |
| 608 bearings | **6** | *check the count* |
| M3 heat-set inserts | ~41 | tree project: 800 twill-knurled M2 + M3 (fit for a 4.0 hole, checked on the coupon) |
| M3 / M4 screws, nuts, nylocs, washers | ~45 M3, 7 M4 | tree project stock: *check you have 6/8/10/12/16/20 mm M3, 4× M3×40 and a few M3 washers* |
| 10 kΩ and 1 kΩ resistors | 3 + 2 | tree project (10 k) + Rob's 1 k (7 Dec) |
| 0.1 µF ceramic | 2 | tree project (20): decoupling at each driver's VIO |
| 5.08 mm 2-way screw terminals (KF2EDG) | 4 | tree project: 12 V in + 2 per motor, or use JST-XH |
| 3 A ATO blade fuses | 1 | tree project (20), in an inline holder, or as Rob's PSU allows |
| **E-stop: latching 2-pole mushroom button, 2× NC contacts (22 mm panel)** | 1 | **to buy** (10 Dec review): pole 1 cuts the +12 V lead, pole 2 to J5/IO18 ([wiring.md](wiring.md)). Rated ≥ 3 A DC |
| 18 AWG silicone wire, 24 AWG jumpers | | tree project |
| Single-sided FR4 copper clad (1.2 mm) | 1 blank, 150×200 assumed | the 2-up PCB panel needs at least 102×146 plus a margin; *check what size you have* (`BLANK_W/H` in tools/gen_pcb.py) |
| 2 mm flat 2-flute carbide end mill | 1 | PCB: fixture pocket, clearing, 3.2 holes, cut-out (*check you have one*) |
| 1.0 mm carbide PCB drill | 1 | PCB: the 1.0 holes (*check you have one*) |
| 1.0 mm flat end mill | 1 | PCB: opens the two 1.4 holes (the old one-tool job is in electronics/pcb/cam/legacy_1mm) |
| 3 mm dowel pins ×2 (or drill shanks) | 2 | PCB fixture registration, only for a flipped blank |
| Microswitch (KW10 style) | 1 | "probably somewhere" |
| PETG, PLA, Blu-Tack, soldering iron | | |

## Ordered 7 Dec 2026 (AliExpress basket, £62.69)

| Item | Listing (from Rob's basket) | £ |
|---|---|---|
| Ulanzi VL49 RGB 2000 mAh ×2 | Ulanzi Photography Select Store | 15.23 each |
| Linear polariser, 2× 30×20 cm non-adhesive | FF and you Store | 6.10 |
| V-bits 3.175 shank (**variant: 30D×0.2mm**): PCB isolation | JWXZ Official Store | 9.89 |
| KW11-3Z roller microswitch ×10 | CNLW Store | 1.23 |
| BTT TMC2209 V1.3 (spare) | BIGTREETECH Store | 6.29 |
| A3144 hall sensors ×10 | EGBO Store | 2.38 |
| 6×3 mm N35 magnets | Shop1102789187 | 3.28 |
| 1/4"-20 socket caps ×10 (**length 3/8"**) | hihigh Store (+£1.44 shipping) | 2.27 |

The home switch is a **KW11-3Z** (about 28×16×10 mm, 2× Ø3 holes ~22 mm
apart), not a KW10: the mount is drawn for it.

**Home sensors: choose one per axis (9 Dec 2026).** Each axis can home on a
KW11-3Z microswitch or on an A3144 hall sensor over a 6×3 mm magnet. The
packs above cover any mix (10 switches, 10 halls, a pack of magnets).
**19 Dec 2026: halls on both axes** (2× A3144 + 2 magnets); the KW11-3Z
parts are now spares/alternatives.

| Axis | Microswitch option | Hall option |
|---|---|---|
| Pitch (J4) | KW11-3Z on the idle upright, 2× M3×16 into its inserts | `hall_home_pitch` carrier in the same place (2× M3×16) + A3144 + magnet in `cradle_arm_l`'s leg |
| Yaw (J7) | `yaw_switch_mount` (2 inserts, 2× M3×10 countersunk) + KW11-3Z on 2× M3×16 + 2× M3 nut | A3144 in the housing deck + magnet in the hub gear's underside |

The gear's fin and both magnet pockets are always printed, so you can change
your mind later without a reprint (apart from the two small printed parts).

### Still to order

Nothing: everything required is ordered or in hand (7 Dec 2026). In hand:
100 µF **35 V** caps (checked), female headers, M3×4 grub screws, M8
bolts/nylocs/washers. Variants confirmed: V-bits 30D×0.2mm, 1/4"-20 × 3/8"
stainless.

Optional: RELIFE RL-UVH902 UV solder mask + UV light (£2.17, seen on
AliExpress) for the milled board.

## Original order list (for reference)

Listings found by web search on 7 Dec 2026. **AliExpress pages couldn't be read
live, so prices and stock are unverified:** check the variant, price and UK
delivery on the page before buying. For commodity parts, the search wording is
given instead of a link: pick a listing with 4.7+ stars and plenty of orders.

### A. Lighting and capture (these decide how well the glossy wing scans)

| Item | Qty | Listing / search | Notes |
|---|---|---|---|
| Ulanzi VL49 mini LED panel | 2 | [Ulanzi VL49 RGB, 2500–9000K, 2000 mAh](https://www.aliexpress.com/item/1005001657822748.html) (Ulanzi Official Store); alt [listing 2](https://www.aliexpress.com/item/1005001616242515.html) | search saw $13.52–32.51 depending on variant. Pick the 2000 mAh Type-C version with CRI 95+. The RGB has a white mode, which is the one to use |
| Linear polarising film, ~20×30 cm, **non-adhesive** | 1 pack (2 sheets) | search **"Selens 2Pcs 20*30cm Non-Adhesive Linear Polarizing Film"**; adhesive version [1005006112268069](https://www.aliexpress.com/i/1005006112268069.html) | non-adhesive slides into the printed frames. One sheet covers both lights **and** the camera disc (the phone cradle holds a rotatable film disc over the lens, so no CPL is needed). Take the cheapest non-adhesive 20×30 listing with good reviews |

### B. Tools and electronics

| Item | Qty | Listing / search | ~£ |
|---|---|---|---|
| V-bit engraving cutters, 3.175 shank | 1 set | [**"10pcs 30D×0.2mm"** option](https://www.aliexpress.com/item/1005005618497101.html) (Rob read £9.89) | 9.89 |
| 100 µF **35 V** electrolytic | 5+ | search **"100uF 35V electrolytic capacitor 6.3x11"** | 1–2 |
| Female header strip 2.54 mm 1×40 | 2 | search **"2.54mm female header 1x40 single row"** | 1–2 |
| KW10 microswitch, roller lever (skip if you find yours) | 1 | search **"KW10 micro limit switch roller lever"** | 1 |
| A3144 hall sensors + 6×3 mm neodymium magnets | 1 pack each | search **"A3144 hall sensor"**, **"6x3mm neodymium magnet"** | 2–3 |
| M3×4 grub screws (gears on the motor D-shafts) | 1 pack | search **"M3x4 grub screw set screw"** | 1 |
| 1/4"-20 × 3/8" camera screws | 4 | search **"1/4 camera screw 3/8 inch"** | 1–2 |
| M8×60 + M8×45 bolts, 2 nylocs, 4 washers | 1 set | Screwfix/Toolstation is quicker | 3 |

### Filament

PETG for structural parts and gears, PLA in two contrasting colours for the
textured platter. Grams per part come from Bambu Studio once the CAD exists.

### C. Cheap stock worth adding (optional)

| Item | ~£ | Why |
|---|---|---|
| Spare TMC2209 | 3–4 | most likely part to die on the bench |
| KW10 as a 5-pack | 1–2 | same price as one |
| 608ZZ 10-pack | 3–5 | only if fewer than 6 on hand |
| UV solder mask + UV torch | 3–5 | stops solder running along tracks on milled boards |
| M3×40, 10-pack | 1 | only if tree stock lacks 4 |
| Stick-on rubber feet | 1 | stops the rig walking |

## Rough spend

| Group | ~£ |
|---|---|
| Ulanzi VL49 ×2 + film (A) | 30–55 |
| Tools + electronics (B) | 20 |
| **Total** | **~50–75** |

## Deliberately left out

- **GT2 belt/pulleys**: printed gears instead.
- **1/4"-20 on the Arca clamp and phone plate** (Rob, 7 Dec): kept only for the two lights.
- **Perfboard**: a milled PCB instead.
- **Resistors, motor cables, DC jacks, PSU**: on hand.
- **Aluminium extrusion**: the camera rail is printed in two pieces.
- **Lazy-susan bearing**: the platter runs on 2× 608 on an M8 axle.
- **Stripped as not required** (Rob, 7 Dec):
  - scanning spray (try cross-polarisation first; AESUB Blue from 3DJake UK if gloss still wins);
  - spare 608s;
  - rubber feet;
  - counterweight nuts (use any scrap steel or coins).
- **Cut for cost** (Rob, 7 Dec):
  - 37 mm CPL: a linear film disc in a printed rotating holder over the Pixel lens does the same cross-polarisation;
  - spring assortment: printed PETG flexures in the spring clamp and the generic cradle.

## Hardware count from the CAD (11 Dec 2026)

Recounted from [`cad/parts.csv`](../cad/parts.csv) after the 9 Dec changes and
the wave 3 part fixes (10-11 Dec): the arm inserts moved from the housing into
the arms, the home sensor options were added, the camera tilt joint was dropped
(the Arca clamp is part of `head_block`), and screw lengths changed on
several parts. **Check these
against stock**, especially the M4 bolts and the M8 lengths. "Yaw switch" lines
apply only if yaw homes on the KW11-3Z.

| Item | Qty | Where |
|---|---|---|
| M3 heat-set inserts | 24 (+2 yaw switch, +8 electronics box) | cradle arms 4 (2 each), hub 3, hex holder 1, column 2, drive upright 4, `pl_ring_a` 4, idle upright 4 (switch 2, pitch stop 2), light feet 2; yaw switch mount 2 |
| M3×6 grub + M3 nut | 1 + 1 | yaw pinion (nut slot, corners up) |
| M3×4 grub | 1 | pitch sun gear (self-tapped into a pilot; no nut trap now) |
| M3×8 socket cap | 4 (+8 box) | pitch motor 4 |
| M3×8 button head + M3 washer | 4 + 4 | yaw motor, through the deck slots |
| M3×10 countersunk | 2 (yaw switch) | `yaw_switch_mount` through the housing's −X wall (about 2 mm longer than before: the wall pad is thicker, see `docs/review/turntable.md`) |
| M3×10 | 5 | hex thumbscrew 1, column 2, light thumbscrews 2 |
| 6×20 steel dowel pins (6×24 fits) | 3 (+2 coupon) | planet axles, pressed into the carrier, cap pressed on; printed `pl_pin` stand-ins until you have them |
| M3×20 socket cap (23 overall) | 8 | pitch ring halves: A into the drive upright 4, B into A's inserts 4 (19 Dec; replaces 4× M3×40) |
| M3×12 | 3 | platter disc, through `socket_boss` into the hub inserts (was M3×10) |
| M3×14 | 6 | housing to the cradle arms 4 (from inside the housing; ~5.6 mm into the insert, M3×16 would bottom out); `pitch_stop` 2 |
| M3×16 + M3 nut | 3 + 1 (+2 + 2 yaw switch) | collet collar 1 (+ nut), pitch home 2 (KW11-3Z or `hall_home_pitch`); yaw KW11-3Z 2 + 2 nuts |
| Home sensing, per axis | 1 KW11-3Z, or 1 A3144 + 1 magnet 6×3 | pitch and yaw; see "Home sensors" above |
| M3×40 | 4 | gearbox ring halves into the drive upright |
| **M4 socket cap + nut** | **7 + 7** | ×14: 2 cradle jaws; ×16: carriage lock; ×20: head height lock; ×25: 2 light tilts; ×40: Arca jaw |
| Cable ties ≤ 4.8 mm wide (3.6 mm ideal) | ~16 | uprights 9, cradle arm 4, housing 2, spare; see assembly.md "Cable routing" |
| Knobs (`knob_m4`) | 7 | carriage, height lock, Arca jaw, 2 cradle, 2 lights (the tilt joint is gone) |
| M8 socket-cap screw | 1× M8×45 | yaw hub axle, head up in the hub |
| M8 bolts | 1× M8×35, 1× M8×40, 1× M8×80 | drive pivot ×35; idle pivot ×40 (through the counterweight hub); counterweight weight bolt ×80 (40 washers + nyloc) + nyloc |
| M8×30×1.5 steel penny washers | ~40 (300 g) | counterweight stack; adjust to suit |
| Rubber bumper, self-adhesive, 8–10 mm × 2 mm | 1 | under `pitch_stop` |
| M8 nuts | 1 nyloc + 2 plain | nyloc under the yaw axle; the pivot nuts sit captive in the cradle arms (the arm nut drops in from above) |
| M8 washers, steel, 1.6 mm thick, OD 14 max | 3 (pitch) + 2 (yaw stack) | pitch: one between the inner races in each upright, one under the carrier; yaw: 2 in the stack under the hub (`yaw_gap` 3.2). Allow a few spare |
| Thread-locker, medium | 1 small tube | M8 bolt and nut threads in the pitch stage |
| Retaining compound (e.g. Loctite 641) | 1 small tube | 608 seats in the hub and uprights |
| Wood screws 4×20 countersunk | 8 | uprights 8 |
| Wood screws 3.5×16 pan or countersunk (head ≤ 7 mm) | 4 | camera rail (7.4 counterbores) |
| Wood screws 4×14 countersunk | 8 | light feet (4 each) |
| Wood screws 4×12 pan head | 2 | electronics box tabs |
| Wood screws 3.5×12 countersunk | 14 | cable clips on the base board (2 per clip, 7 clips; they must not go through the 12 mm board) |
| Polariser film, 84×70 mm | 2 | one piece per light (sleeve and bezel) |
| Polariser film disc, 22 mm | 1 | cradle CPL (`pol_ring`) |
| 608 bearings | 6 | hub 2, uprights 2 each |
| 1/4"-20 × 3/8" socket cap | 2 | light plates into the VL49 feet (ordered) |
| Base board | 1 | any ~450 × 550 ply/MDF offcut, 12 mm or thicker (the routed board is 660 × 500, see [base-board.md](base-board.md)) |
