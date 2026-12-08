# Rig controller PCB (PrintNC: V-bit isolation, 2mm clearing, 1mm drill)

The rig's controller on single-sided 1.6mm FR4 (150 × 200 blanks): an ESP32-DevKitC-32U, two TMC2209 StepSticks (yaw and pitch) and a Mini560 5V buck. Everything plugs into sockets. It's cut 2-up (one spare) from a copper-clad blank that sits in a pocket milled into the sacrificial board. There is **no solder mask**, so the copper is laid out to keep solder where it belongs.

The generator is `tools/gen_pcb.py`, copied from the Stair Tree Choir board and its v2 rules (after the first tree panel flaked):
- no copper narrower than 1.0mm (`MIN_CU`); every track is 1.2 wide, narrowing to 1.0 for the last 1mm into a pad (`NECK_W`, less copper for solder to run along);
- no slivers and no floating copper: anything the design doesn't keep is cleared, not left as a scrap;
- every pad sits in a **copper-free ring** to the pour: 2.7mm (`PAD_RING`) where the GND pour still stays in one piece, else 2.0, 1.5 or 1.0 (checks.md gives the count: 96 of 115 pads get the full 2.7). Solder can't bridge a pad to the pour;
- every GND pad's ring is crossed by 1.2mm spokes (thermal relief);
- tracks keep 0.4 from the pour (`TRACK_GAP`: two V-bit passes) and 1.0 from other nets;
- wire links where single-sided copper can't get through.

Everything in this folder comes from `python tools/gen_pcb.py` (about 4 min: the geometry is heavy). Change the generator, not the files.

**Board: 98 × 69mm.** Four M3 holes, 4.0mm in from each edge, with no copper within 2.5mm of a hole's edge, so the brass inserts and screw heads never touch copper. `outline.json` has the size, holes, tall parts and edge access for the CAD holder.

## The job: one file per tool

Zero for every file: **X0 Y0 = the panel's bottom-left corner** (set once, before job 1, and never moved). **Z0 = the top of the copper**, re-touched after every tool change (no G43 here: each tool's length is different). Job 1 alone has Z0 on the top of the sacrificial board.

| # | File | Tool | Does | Time |
|---|---|---|---|---|
| 0 | `cam/0_air_frame.nc` | none, spindle off | traces the pocket 5mm up: check it fits on the sacrificial board | 1 min |
| 1 | **`cam/1_fixture_pocket_2mm.nc`** | 2mm flat end mill | pocket 150.4 × 200.4 × 0.5 for the blank, faced flat, corners dog-boned; 2 dowel holes Ø3 on the flip axis. **Once per fixture**, Z0 on the board | ~22 min |
| 2 | **`cam/2_isolation_vbit.nc`** | 30° × 0.2mm V-bit | passes 0.15 apart round every copper edge, 0.10 deep | ~58 min |
| 3 | **`cam/3_clearing_2mm.nc`** | 2mm flat end mill | clears the pad rings, keep-outs and unused pour, 0.15 deep, never within 0.25 of copper; then the dowel holes through the blank | ~7 min |
| 4 | **`cam/4_drill_1mm.nc`** | 1.0mm drill | every 1.0 hole, plus a pilot in each 1.4 hole: plain pecks written out, no canned cycle | ~16 min |
| 5 | **`cam/5_holes_1mm_endmill.nc`** | 1.0mm flat end mill | opens the two 1.4 J1 terminal holes helically (the 2mm can't make a 1.4) | ~4 min |
| 6 | **`cam/6_cutout_2mm.nc`** | 2mm flat end mill | the four 3.2 fixing holes helically (2mm fits these better), then cuts both boards out, 2 passes of 0.75, no tabs | ~8 min |

Times are from the G-code (feeds, rapids at 5 m/min) plus 3 minutes per tool change and Z touch-off: about **92 min** for a panel once the fixture exists (113 with it). checks.md has the cutting lengths.

The old one-tool job (a 1.0mm end mill for everything, no tool change) is kept, frozen, in [`cam/legacy_1mm/`](cam/legacy_1mm/) with its checks; the generator no longer writes it (`git show 1a6d28f:tools/gen_pcb.py` regenerates it). Its copper is the previous layout (1.0 gaps everywhere, thin rings).

## Files

| File | What |
|---|---|
| `cam/*.nc` | the job above |
| `board-component-side.svg` | **Assembly drawing:** where every part goes, seen from the component side |
| `board-copper-side.svg` | The copper as milled, with the V-bit (blue) and 2mm (red) centre lines |
| `panel.svg` | The panel as it sits on the machine, with X0 Y0 marked |
| `gerber/` | Bottom copper, outline and Excellon drill (component view), for a Gerber viewer |
| `checks.md` | Design rules, plus the G-code re-read and checked against the netlist, the fixture and the blank |
| `bom.md` | The board's parts and the cutters |
| `outline.json` | Board size, fixing holes and keep-clear areas for the holder (mm, origin bottom-left, component side up) |

## What you need

- A **150 × 200 single-sided FR4 blank, 1.6mm** (Rob's stock) (`BLANK_W`, `BLANK_H`: change them to your real blank and re-run; anything that holds 102 × 146 plus ~10mm all round works. 100 × 160 is too narrow). The panel is 98 × 142 in its middle; the cut-out reaches 2mm past it.
- Double-sided tape under the blank (the boards are cut free with no tabs).
- Cutters, all 3.175 shank, sharp: **30° × 0.2mm V-bit**, **2mm flat 2-flute carbide end mill** (centre-cutting: it plunges), **1.0mm carbide PCB drill**, **1.0mm flat 2-flute carbide end mill**.
- Two **3mm dowel pins** (or 3mm drill shanks) for the registration holes, if you ever flip a blank.
- Dust extraction and a mask. FR4 dust is glass fibre.

## On the PrintNC

1. **Fixture, once:** a flat area of the sacrificial board (MDF). Set X0 Y0 where the panel's bottom-left corner will be: the pocket reaches 26.2 left of it and 29.2 below, 124.2 right and 171.2 up. Z0 on the top of the board. Run `0_air_frame.nc`, then `1_fixture_pocket_2mm.nc` with the 2mm. The pocket floor is now flat to the machine, which is what keeps the V-bit's width constant. **Don't move X0 Y0 again** while the fixture is in use (note the machine coordinates so you can get back to them).
2. Tape the blank into the pocket, copper up, pushed into the bottom-left corner, and roll it flat.
3. **V-bit:** fit it, touch Z0 on the copper (a probe clip on the copper works), run `2_isolation_vbit.nc`. It does board A (bottom) first. **Feed-hold after board A** and check the grooves go through to dull FR4 everywhere, and with a meter that neighbouring ESP32 pads aren't joined and 12V (J1's top pin) isn't joined to GND (J1's bottom pin).
4. **2mm:** fit it, re-touch Z0 on the copper, run `3_clearing_2mm.nc`.
5. **1mm drill:** re-touch Z0, run `4_drill_1mm.nc`.
6. **1mm end mill:** re-touch Z0, run `5_holes_1mm_endmill.nc`.
7. **2mm:** re-touch Z0, run `6_cutout_2mm.nc`.
8. Lift the boards off the tape and deburr them. Clean the copper with a Scotch-Brite pad and IPA, then flux or tin it straight away. Scrape the tape off the pocket floor before the next blank.

**V-bit depth and flatness.** A V-bit's cut width grows with depth: w = 0.2 + 2·d·tan 15° = **0.254 at 0.10 deep** (`ISO_DEPTH`, a constant). ±0.05 of width is ±0.19 of depth, so the blank must sit flat: the faced pocket floor and tape rolled flat give that, a bowed blank or a tape lump doesn't. The G-code is checked with the V-bit cutting 0.204 and 0.304 wide (and the 2mm at 1.95 and 2.05): same nets, no shorts, no floating copper. Copper is 35µm, so 0.10 deep cuts through with 0.06 to spare.

**Why the 2mm never cuts a copper edge:** it stays 0.25 off the copper (`M2_MARGIN`) and the V-bit cuts the edges, so the copper's shape depends on the V-bit alone. The V-bit's passes go out from the copper until they meet the 2mm's clearing (or fill the gap where the 2mm doesn't fit: between neighbouring tracks, and inside the narrower rings).

**Registration / a second side.** The two Ø3 dowel holes are on the flip axis (X = 49, the panel's centre line), 8mm in from the blank's short edges, in the fixture (6mm deep) and through the blank (job 3), at the same coordinates. A blank flipped about that axis drops back on the same pins. The board stays single-sided; see "Double-sided?" below.

**G-code:** the same plain subset as your NX jobs: `%` wrapper, G21 G90 G17, G0/G1, G2 with I/J for the helical holes, M3 S18000/M5, M30. No M6, G43, G28 or canned cycles: each file is one tool, so a tool change is between files. `G04 P3` waits for the spindle: 3 seconds on LinuxCNC and grbl (on Mach3 that P may mean milliseconds).

| Job | Tool | Spindle | Feed | Plunge | Depth |
|---|---|---|---|---|---|
| Fixture pocket | 2mm | 18,000 | 1200 (MDF), stepover 1.4 | 150 | 0.5, one pass |
| Dowel holes in the fixture | 2mm | 18,000 | 200 helical | | 6 below the pocket floor, 0.5 a turn |
| Isolation | V-bit | 18,000 | 400 | 40 | 0.10, one pass |
| Clearing | 2mm | 18,000 | 500, stepover 1.2 | 100 | 0.15 |
| Dowel holes through the blank | 2mm | 18,000 | 200 helical | | 1.9 |
| 1.0 holes + pilots | 1.0 drill | 18,000 | | 50 (pecks of 0.5, out to 0.3 above the copper between) | 2.1 (1.6 board + drill point) |
| 1.4 holes | 1.0 end mill | 18,000 | 150 helical | | 1.9 |
| 3.2 fixing holes | 2mm | 18,000 | 200 helical | | 1.9 |
| Cut-out | 2mm | 18,000 | 400 | 60 | 0.75 per pass, 3 passes (to 1.9) |

Every feed is a constant at the top of `tools/gen_pcb.py`. The 2mm's cut-out takes 0.75 a pass where the 1mm took 0.5: conservative for a 2mm in FR4. A slower spindle may suit the drill: change `RPM` only if you want them all slower.

## Double-sided?

Going double-sided with the flip fixture **would remove W1, W2 and W3 as wire links**: each is a single crossing (UART over yaw EN; GND across yaw STEP and DIR; 3V3 across the gap between the drivers) that a short top-side track would carry. But it wouldn't save work: with no plated holes, each top track needs a hand-made via (a wire soldered both sides) at both ends, so 3 links become 6 vias. Top-side copper can't be soldered under the sockets either, and flip registration (±0.1 or so with dowels) is tighter than this board needs. It stays single-sided; it would also need double-sided clad.

## The board

- Copper only on the underside. Parts go in from the plain side and are soldered on the copper.
- **Yaw driver top left, pitch driver bottom left**, both turned so their motor pins face the left edge. Motor headers MY and MP sit beside them. **J1** (12V in) is between them on the left edge.
- **ESP32 on the right, USB at the right edge.** IO19 (home) and 5V run out past the USB end to J4 at the top right.
- **12V** runs from J1 to yaw VM (C1 beside it), and down the left edge to pitch VM (C2 under it), then along the bottom to the Mini560's IN+ pad.
- **3V3** comes from the ESP32's 3V3 pin (J2.1) into pitch MS1, and up a trunk through both drivers' channels to their VDD pins, C3, C4 and the EN pull-ups R2 and R3.
- **UART**: IO17 through R1 (1k) and IO16 meet above J3, run along the top to the yaw driver and, through W1, on to the pitch driver.
- **Three wire links** (component side, lying flat, fit them before the sockets):
  - **W1** (UART, 8.8mm) crosses the yaw EN track. It sits under the yaw driver.
  - **W2** (GND, 8.1mm) joins the pour under the ESP32 to the rest, across yaw STEP and DIR.
  - **W3** (3V3, 7.4mm) carries the trunk across the gap between the drivers, so the GND pour there stays in one piece. It runs beside C1.
- **Annular rings are thin** (0.25mm on header pads, as on the tree board): don't overheat a pad. Round the pad, the copper-free ring to the pour is wide (2.7mm on most pads), so a blob of solder has nowhere to bridge to.
- **Unused pads** are islands, so every socket pin can be soldered for strength.

## Building one

Use **board-component-side.svg**.
1. Before fitting anything, meter 12V to GND (J1's two pins) and 5V to GND (the Mini560's OUT pads): both open.
2. Fit W1, W2, W3 first (W1 is under the yaw socket).
3. Resistors (standing), C3 and C4, then the headers J4, J5, J6, MY, MP and J1 (wire entries to the left edge).
4. C1 and C2: **+ is the pad marked +** (C1's + is on the left, C2's + is on the left).
5. Sockets: 2 × 19-way for the ESP32, 2 × 8-way for each driver. Fit each pair with a module plugged in so the rows stay parallel.
6. The Mini560 on a 6-way 90° header, OUT end down: OUT+ into the top two pads, OUT− into the bottom two (the middle two holes of the header aren't used; cut those pins off). Two short wires from its IN+ and IN− to the pads marked IN+ and IN−. **Check which end is IN before power: 12V on OUT kills it.**
7. Then follow the first power-up checklist in [docs/wiring.md](../../docs/wiring.md).

## Checks (checks.md)

`tools/gen_pcb.py` checks the drawn copper (1.0 between nets, 0.4 from tracks to the pour, the pad rings, no copper near the fixing holes, one GND pour with the links). Then it **re-reads the G-code**, each file with its own tool's width (the V-bit's from its depth), works out the copper and holes actually left on board A, and confirms every net is one piece, no piece joins two nets, there are no floating scraps or copper under 1mm, no cutter touches the copper the design keeps, the 2mm stays 0.25 off it, every hole is the right size and the board cuts out at 98 × 69. The same G-code re-read with the V-bit cutting 0.05 wider and narrower, and with the 2mm at 1.95 and 2.05, keeps every net, adds no shorts and leaves no floating copper. It also checks the fixture: the pocket is faced all over with its corners dog-boned, the dowel holes in the fixture and the blank are Ø3 at the same centres on the flip axis, and every cut is on the blank. `tests/test_pcb.py` runs all that, plus the pin map against the firmware, the driver straps, one tool per file in the right order and no canned cycles (`python -m pytest tests/test_pcb.py`, a few minutes).

## Assumed, check on the real parts

- **ESP32 header rows 25.4 apart** (Espressif DevKitC V4, and Rob's tree boards). Some 38-pin clones are 22.86 (0.9in). Measure yours: if it's narrow, change `ESP_ROW_GAP` and re-run (the routing under the ESP32 will need a look).
- **TMC2209 pin order** (BTT V1.3): EN, MS1, MS2, PDN_UART, PDN, CLK, STEP, DIR on the logic row; VM, GND, 2B, 2A, 1A, 1B, VDD, GND on the power row. Only PDN_UART (pin 4) is used for UART; PDN and CLK pads go nowhere. Check the module's silkscreen before plugging in: **EN goes at the bottom right of each socket, VM at the bottom left** (component view, motor pins towards the left edge).
- **Mini560 pad spacing** (2.54, OUT+ OUT+ - - OUT− OUT−) as on the tree board.
- **C1/C2** 8mm cans on 3.5mm pitch. A 5mm-pitch cap needs its leads bent in.
- **1.4 holes** for the terminal pins, **1.0** for everything else. Drill a scrap first if unsure.
- Mill a test board first: check the V-bit grooves are clean and through the copper at 0.10, and the 1.0 necks and the spokes stay put.
