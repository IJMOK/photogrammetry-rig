# Pin map

ESP32-DevKitC-32U (38 pin) on the controller PCB ([electronics/pcb](../electronics/pcb/README.md)). It matches `firmware/src/config.h`; `tests/test_pcb.py` checks the board against this table.

## GPIO

| GPIO | DevKitC pin | Net | Goes to | Why this pin |
|---|---|---|---|---|
| 17 | J3.11 | TX | R1 1k → UART wire | UART2 TX default. The 1k lets RX hear the drivers on the same wire |
| 16 | J3.12 | UART | both drivers' PDN_UART | UART2 RX default, straight on the one-wire bus |
| 25 | J2.9 | Y_STEP | yaw STEP | Output-capable, no boot role |
| 26 | J2.10 | Y_DIR | yaw DIR | Output-capable, no boot role |
| 4 | J3.13 | Y_EN | yaw EN, R2 10k to 3V3 | Safe at boot; the pull-up keeps the driver off until the firmware enables it |
| 32 | J2.7 | P_STEP | pitch STEP | Output-capable, no boot role |
| 33 | J2.8 | P_DIR | pitch DIR | Output-capable, no boot role |
| 13 | J2.15 | P_EN | pitch EN, R3 10k to 3V3 | No boot role (not a strapping pin); pull-up keeps the driver off |
| 19 | J3.8 | HOME | J4 pin 2 (pitch home) | Input with internal pull-up |
| 21 | J3.6 | YHOME | W4 wire link → J7 pin 2 (yaw home, optional) | Input with internal pull-up. Its copper can't get past the UART / yaw-EN tracks, so W4, an insulated wire on the component side, carries it to J7 |
| 18 | J3.9 | ESTOP | J5 pin 1 | Input with internal pull-up |
| 23 | J3.2 | LED | R4 1k → J6 + | Plain output |

Power pins: **5V** (J2.19) from the Mini560; **3V3** (J2.1) feeds both drivers' VDD (VIO), the EN pull-ups and pitch MS1; **GND** on J3.1, J3.7 and J2.14.

## Home sensor inputs

J4 (pitch) and J7 (yaw) are the same: GND, IO, 5V. Either sensor works on either; the firmware's internal pull-up (to 3V3) is the only pull-up, so no resistor on the board.

| Sensor | Wiring | Reads when triggered | Setting (pitch / yaw) |
|---|---|---|---|
| KW11-3Z microswitch | COM and NC to IO and GND; 5V unused | HIGH (contact opens) | `home_high_trig` / `yaw_home_high` = 1 (default) |
| A3144 hall | VCC to 5V, GND to GND, OUT to IO (open collector) | LOW (magnet's south pole at the branded face) | `home_high_trig` / `yaw_home_high` = 0 |

The A3144 needs 4.5V or more, hence 5V on the header; its open-collector output only ever pulls the pin down, so the ESP32 never sees 5V. The yaw input is ignored until `yaw_home` is 1.

## Pins left alone

| Pins | Why |
|---|---|
| 0, 2, 5, 12, 15 | Strapping pins: read at reset. 12 sets the flash voltage; 0 and 2 pick the boot mode; 5 and 15 set SDIO timing and boot messages. A pull-up or a driver input on them can stop it booting |
| 6–11 (CLK, D0–D3, CMD) | Wired to the module's SPI flash. Using them crashes the chip |
| 34, 35, 36 (VP), 39 (VN) | Input only, no pull-ups: no use for STEP, DIR or EN, and no internal pull-up for switches |
| 1, 3 (TX, RX on J3.4/J3.5) | USB serial: flashing and the log |
| 22, 27, 14 | Free for later |

## TMC2209 straps and addresses

Both drivers share one UART wire. MS1 and MS2 set each driver's address.

| Driver | MS1 | MS2 | Address | VDD (VIO) | PDN_UART |
|---|---|---|---|---|---|
| Yaw (UY) | GND | GND | 0 | 3V3 | UART wire |
| Pitch (UP) | 3V3 | GND | 1 | 3V3 | UART wire |

- EN is active low. The 10k pull-ups hold both drivers off from power-up until the firmware drives EN low.
- PDN (pin 5) and CLK (pin 6) aren't connected on the board. CLK floating = the TMC2209's internal clock.
- Current comes from the UART registers (IRUN/IHOLD), not the Vref pot, once the firmware clears `GCONF.I_scale_analog`.
- Pin order assumed for the BTT TMC2209 V1.3 (Pololu footprint): logic row EN, MS1, MS2, PDN_UART, PDN, CLK, STEP, DIR; power row VM, GND, 2B, 2A, 1A, 1B, VDD, GND. Check the silkscreen of yours before plugging it in.
