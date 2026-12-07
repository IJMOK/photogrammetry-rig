# Rig controller PCB (PrintNC, one 1mm end mill)

The rig's controller on single-sided 1.2mm FR4: an ESP32-DevKitC-32U, two TMC2209 StepSticks (yaw and pitch) and a Mini560 5V buck. Everything plugs into sockets. It's cut 2-up (one spare) from copper clad on double-sided tape, with one 1.0mm flat end mill: isolation, holes and the cut-out. No tool change.

The generator is `tools/gen_pcb.py`, copied from the Stair Tree Choir board and its v2 rules (after the first tree panel flaked):
- no copper narrower than 1.0mm (`MIN_CU`); every track is 1.2 wide;
- pour narrower than 1mm is pocketed out, not left as a finger;
- every GND pad has a thermal relief (a trench with 1.2mm spokes), so with no solder mask the pad has a clear edge;
- wire links where single-sided copper can't get through.

Everything in this folder comes from `python tools/gen_pcb.py` (about 90 s). Change the generator, not the files.

**Board: 98 × 69mm.** Four M3 holes, 4.0mm in from each edge, with no copper within 2.5mm of a hole's edge (the pour is pocketed away there), so the brass inserts and screw heads never touch copper. `outline.json` has the size, holes, tall parts and edge access for the CAD holder.

## Files

| File | What |
|---|---|
| `cam/0_air_frame.nc` | Spindle off. Traces the job's footprint (100 × 144) 5mm above the sheet |
| **`cam/1_isolation_1mm.nc`** | Isolation, thermal reliefs and pockets, both boards (~25 min) |
| **`cam/2_holes_1mm.nc`** | Every hole. 1.0 holes are pecked straight down; the 1.4 terminal holes and the 3.2 fixing holes are bored helically (~18 min) |
| **`cam/3_outline_1mm.nc`** | Cuts both boards out, 3 passes of 0.5, no tabs (~7 min) |
| `board-component-side.svg` | **Assembly drawing:** where every part goes, seen from the component side |
| `board-copper-side.svg` | The copper as milled, with the cutter's centre lines |
| `panel.svg` | The panel as it sits on the machine, with X0 Y0 marked |
| `gerber/` | Bottom copper, outline and Excellon drill (component view), for a Gerber viewer |
| `checks.md` | Design rules, plus the G-code re-read and checked against the netlist |
| `bom.md` | The board's parts |
| `outline.json` | Board size, fixing holes and keep-clear areas for the holder (mm, origin bottom-left, component side up) |

## What you need

- Single-sided FR4, 1.2mm, at least **102 × 146**. The panel is 98 × 142 (two boards, one above the other, 4mm apart). The cut-out reaches 1mm past it.
- Double-sided tape under the whole sheet, or at least under both boards. They're cut free with no tabs.
- A **1.0mm flat 2-flute carbide end mill**, sharp and centre-cutting (it plunges the holes). A worn cutter tears the copper.
- Dust extraction and a mask. FR4 dust is glass fibre.

## On the PrintNC

1. Tape the sheet down square to X and Y, copper up, and roll it flat.
2. **X0 Y0** = the bottom-left corner of the panel, about 2mm in from the sheet's corner. **Z0** = the top of the copper (a probe clip on the copper works).
3. Run `0_air_frame.nc` and watch that the frame stays on the sheet.
4. Run `1_isolation_1mm.nc`. It does board A (bottom) first. **Feed-hold after board A** and check:
   - every groove is through to dull FR4 all the way round;
   - with a meter, neighbouring ESP32 pads aren't joined, and 12V (J1's top pin) isn't joined to GND (J1's bottom pin).
5. Run `2_holes_1mm.nc`. Same tool: don't touch X, Y or Z.
6. Run `3_outline_1mm.nc`. Same tool.
7. Lift the boards off the tape and deburr them. Clean the copper with a Scotch-Brite pad and IPA, then flux or tin it straight away.

**Depth.** Isolation cuts 0.2 deep. A flat cutter cuts the same width at any depth, so a sheet up to about 0.15 lower than Z0 still gets cut through. The design also holds with a 0.95 or 1.05 cutter (checked).

**G-code:** the same plain subset as your NX jobs: `%` wrapper, G21 G90 G17, G0/G1, G2 with I/J for the helical holes, M3 S18000/M5, M30. No M6, G43, G28 or canned cycles. `G04 P3` waits for the spindle: 3 seconds on LinuxCNC and grbl (on Mach3 that P may mean milliseconds).

| Step | Spindle | Feed | Plunge | Depth |
|---|---|---|---|---|
| Isolation, reliefs, pockets | 18,000 | 350 | 60 | 0.2, one pass |
| 1.0 holes (pecked) | 18,000 | | 40 (pecks of 0.4, out to 0.3 above the copper between) | 1.5 (1.2 board + 0.3 into the tape) |
| 1.4 and 3.2 holes (helical) | 18,000 | 150 | 120 | 1.5 |
| Cut-out | 18,000 | 300 | 60 | 0.5 per pass, 3 passes |

Every feed is a constant at the top of `tools/gen_pcb.py`.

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
- **Rings are thin** (0.25mm on header pads, as on the tree board). Don't overheat a pad.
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

`tools/gen_pcb.py` checks the drawn copper (1.0 between nets, the rings, no copper near the fixing holes, one GND pour with the links). Then it **re-reads the job's G-code**, works out the copper and holes actually left on board A, and confirms every net is one piece, no piece joins two nets, there are no floating scraps or copper under 1mm, the cutter never touches a pad or track, every hole is the right size and the board cuts out at 98 × 69. The same G-code checked as if cut by a 0.95 or a 1.05 cutter keeps every net and adds no shorts. `tests/test_pcb.py` also checks the pin map against the firmware and the driver straps.

## Assumed, check on the real parts

- **ESP32 header rows 25.4 apart** (Espressif DevKitC V4, and Rob's tree boards). Some 38-pin clones are 22.86 (0.9in). Measure yours: if it's narrow, change `ESP_ROW_GAP` and re-run (the routing under the ESP32 will need a look).
- **TMC2209 pin order** (BTT V1.3): EN, MS1, MS2, PDN_UART, PDN, CLK, STEP, DIR on the logic row; VM, GND, 2B, 2A, 1A, 1B, VDD, GND on the power row. Only PDN_UART (pin 4) is used for UART; PDN and CLK pads go nowhere. Check the module's silkscreen before plugging in: **EN goes at the bottom right of each socket, VM at the bottom left** (component view, motor pins towards the left edge).
- **Mini560 pad spacing** (2.54, OUT+ OUT+ - - OUT− OUT−) as on the tree board.
- **C1/C2** 8mm cans on 3.5mm pitch. A 5mm-pitch cap needs its leads bent in.
- **1.4 holes** for the terminal pins, **1.0** for everything else. Drill a scrap first if unsure.
- Mill a test board first and check the 1.2 tracks and thermal spokes stay put.
