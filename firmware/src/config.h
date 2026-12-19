// Pin map and fixed constants. Everything tunable lives in settings.h.
#pragma once

#include <stdint.h>

#define FW_NAME "ScanRig"
#define FW_VERSION "0.3.2"
// JSON API level: 1 = 0.1.x, 2 = yaw homing (0.2.0), 3 = ring_steps, release, level_here, drivers_ok
#define API_VERSION 3
#define HOSTNAME "scanrig"

namespace pins {
// TMC2209 single-wire UART (TX through 1k to both PDN_UART pins, RX on the wire)
constexpr int TMC_TX = 17;
constexpr int TMC_RX = 16;

constexpr int YAW_STEP = 25;
constexpr int YAW_DIR = 26;
constexpr int YAW_EN = 4;  // active low, 10k pull-up

constexpr int PITCH_STEP = 32;
constexpr int PITCH_DIR = 33;
constexpr int PITCH_EN = 13;  // active low, 10k pull-up

constexpr int HOME = 19;   // pitch home, INPUT_PULLUP: A3144 hall (LOW = triggered, default) or KW11-3Z NC (HIGH)
constexpr int YAW_HOME = 21;  // yaw home (optional), same choice of sensor
constexpr int ESTOP = 18;  // INPUT_PULLUP, NC button to GND: open (HIGH) = stop
constexpr int LED = 23;
}  // namespace pins

constexpr uint8_t TMC_ADDR_YAW = 0;    // MS1=GND MS2=GND
constexpr uint8_t TMC_ADDR_PITCH = 1;  // MS1=VIO MS2=GND
constexpr uint32_t TMC_BAUD = 115200;
constexpr int MOTOR_FULL_STEPS = 200;

constexpr uint32_t WIFI_STA_TIMEOUT_MS = 15000;
constexpr uint32_t STATUS_PERIOD_MS = 200;  // ~5 Hz WebSocket push
constexpr uint32_t DRIVER_POLL_MS = 1000;
