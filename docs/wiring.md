# Wiring

Everything meets on the controller PCB ([electronics/pcb](../electronics/pcb/README.md), assembly drawing `board-component-side.svg`). Pin map: [pinmap.md](pinmap.md).

```mermaid
flowchart LR
    PSU["12V PSU, 2A or more"] -->|"+12V"| FUSE["3A blade fuse<br/>inline holder"]
    FUSE -->|"+12V"| J1["J1 screw terminal<br/>top pin +12V"]
    PSU -->|"0V"| J1G["J1 bottom pin GND"]
    subgraph PCB["Controller PCB"]
        J1 --> C1["C1 100µF"] --> UY["Yaw TMC2209<br/>addr 0"]
        J1 --> C2["C2 100µF"] --> UP["Pitch TMC2209<br/>addr 1"]
        J1 --> BUCK["Mini560<br/>12V to 5V"]
        BUCK -->|"5V"| ESP["ESP32-DevKitC-32U"]
        BUCK -->|"5V"| J4["J4 pitch home"]
        BUCK -->|"5V"| J7["J7 yaw home"]
        ESP -->|"3V3"| UY
        ESP -->|"3V3"| UP
        ESP -->|"STEP 25, DIR 26, EN 4"| UY
        ESP -->|"STEP 32, DIR 33, EN 13"| UP
        ESP <-->|"UART: TX 17 via 1k, RX 16"| UY
        ESP <-->|"UART"| UP
        ESP -->|"IO19"| J4
        ESP -->|"IO21 via W4 wire link"| J7
        ESP -->|"IO18"| J5["J5 E-stop"]
        ESP -->|"IO23 via 1k"| J6["J6 LED"]
    end
    UY -->|"MY 4-way"| MYAW["Yaw motor<br/>NEMA17"]
    UP -->|"MP 4-way"| MPIT["Pitch motor<br/>NEMA17"]
    J4 --> HOME["Pitch home: KW11-3Z switch COM+NC<br/>or A3144 hall"]
    J7 -.->|"optional"| YHOME["Yaw home: KW11-3Z switch COM+NC<br/>or A3144 hall"]
    J5 --> ESTOP["E-stop pole 2, NC<br/>(tells the firmware)"]
    J6 --> LED["Panel LED"]
```

## Connectors

All on the PCB. Pin 1 is the first one named.

| Ref | Where | Pins | Cable |
|---|---|---|---|
| J1 | Left edge, between the drivers | **+12V** (top), **GND** (bottom) | 2-core from the PSU, 0.5mm² or more. 3A blade fuse in the + lead, near the PSU (off the board) |
| MY | Left edge, by the yaw driver | 1B, 1A, 2A, 2B (top to bottom) | Yaw motor |
| MP | Left edge, by the pitch driver | 1B, 1A, 2A, 2B (top to bottom) | Pitch motor |
| J4 | Top right | GND, IO19, 5V (left to right) | Pitch home: switch or hall sensor |
| J7 | Top right, above J4 | GND, IO21, 5V (left to right, same as J4) | Yaw home (optional): switch or hall sensor |
| J5 | Top, middle | IO18, GND | E-stop button (NC) |
| J6 | Top, left of middle | LED +, LED − | Panel LED (R4 1k is on the board) |
| USB | ESP32, right edge | micro-USB | Flashing and log |

**Motors.** The motors' cables are likely a 6-pin PH2.0 at the motor and a 4-pin XH (or Dupont) at the far end. MY and MP take a plain 4-way 2.54 header, or a JST-XH 4-way header (2.50 pitch fits the 2.54 holes) for a locking plug. Find the coil pairs with a meter: two pins with about 2–3Ω between them are one coil. One coil goes on 1A/1B, the other on 2A/2B. If a motor turns the wrong way, swap the two wires of one coil (or flip it in the firmware).

**Home.** J4 (pitch, IO19) and J7 (yaw, IO21) are wired the same way. They have 5V, not 3V3, because the A3144 needs 4.5V or more. It's still safe for the ESP32: the A3144's output is open collector, so it only ever pulls the pin down, and the pin is pulled up to 3V3 inside the ESP32. Wire it 5V → VCC, GND → GND, IO → OUT. The hall reads LOW with the magnet there (south pole facing its branded side), so set `home_high_trig` (pitch) or `yaw_home_high` (yaw) to 0 for a hall. The KW11-3Z microswitch goes COM and NC to IO and GND (the 5V pin unused): open (HIGH) = triggered, which is the firmware default.

**Yaw home (optional).** Leave J7 empty if there's no yaw sensor (`yaw_home` 0, the default). IO21 reaches J7 through **W4**, an insulated wire link (about 30mm) on the component side, from the pad beside the ESP32's IO21 pin to the pad above J7; route it clear of the J5 plug. Then `set yaw_home 1` in the firmware ([firmware.md](firmware.md)).

**E-stop (hardware).** Use a latching 2-pole mushroom button with two NC contact blocks:

- **Pole 1 in the +12V lead** between the fuse and J1. Pressed, it cuts the power to everything: both
  drivers stop whatever the ESP32 is doing, even if its firmware has hung. After releasing it the rig
  boots again and must be homed before it moves (the firmware refuses motion until homed).
- **Pole 2 between IO18 and GND (J5)**, as before. The firmware reads it and logs "E-stop button", which
  is what the web UI shows if the 12V is cut while the board runs from USB on the bench. Leave J5
  empty and `set estop_button 0` if you fit a single-pole button.

The web UI's stop button only disables the drivers through the firmware: treat it as "pause", not as
an emergency stop. (10 Dec review: the old wiring had IO18 only, so a hung ESP32 wouldn't stop.)

## Power

- The Mini560 feeds the ESP32's 5V pin. **Don't power from USB and 12V at the same time** unless your DevKitC has a diode between the USB socket and its 5V pin. Espressif says to use one supply only. Many clones fit a diode (SS14, B5819 or similar next to the USB socket): if yours has one, USB and 12V together is fine. If not, unplug the 12V before plugging in USB, or use a USB cable with its 5V wire cut.
- 12V reaches only the drivers' VM pins, C1, C2 and the Mini560's IN. Nothing else on the board sees it.

## First power-up

Do these in order, with nothing plugged into the sockets.

1. **Meter, unpowered:** 12V to GND (J1's two pins) open; 5V to GND (Mini560 OUT pads) open; 3V3 to GND (C3's two pads) open.
2. **Mini560 only:** fit it (IN wires to IN+ and IN−). Power 12V from a bench supply with a 300mA limit. Measure **5.0–5.2V** between J4's 5V and GND pins. **Check 5V before the ESP32 goes in.** Power off.
3. **ESP32:** plug it in, antenna end left, USB at the right edge. Power 12V. It boots (its red LED on). Measure 3.3V at C3. Power off.
4. **Drivers:** check each module's pin labels against the socket (EN bottom right, VM bottom left). Plug both in, heatsinks on. Plug the motors in. **Never plug or unplug a motor while 12V is on**: it kills the driver.
5. Power 12V. The drivers stay off (EN pulled high) until the firmware talks to them. The firmware's driver health check should see both drivers on the UART, at addresses 0 and 1.
6. **Current.** Vref doesn't need setting: the firmware sets the current over UART. To check it took:
   - the firmware reads back each driver's IRUN and CS_ACTUAL (health page or log);
   - the motor holds firmly when enabled, and after a few minutes of running it's warm, not too hot to touch;
   - after power-up, until the firmware writes its settings, the driver uses the Vref pot. Leave the pot near the middle so that start-up current stays modest.
7. Watch the first moves with a hand on the power switch.
