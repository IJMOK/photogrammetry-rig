// Motion: two steppers (FastAccelStepper), TMC2209 setup and health over
// UART, homing (pitch, and yaw if fitted), soft limits and the E-stop latch. All calls are
// non-blocking; motion::loop() must run often (every few ms).
#pragma once

#include <Arduino.h>
#include <ArduinoJson.h>

namespace motion {

enum Axis : uint8_t { YAW = 0, PITCH = 1 };

struct DriverHealth {
  bool comm = false;        // IOIN reads back version 0x21
  bool configured = false;  // our GCONF bits are set
  uint8_t version = 0;
  uint8_t ifcnt = 0;
  uint32_t gconf = 0;
  uint32_t drvStatus = 0;
  bool ot = false, otpw = false, s2g = false, ol = false, stst = false;
  uint8_t csActual = 0;
  uint32_t resets = 0;      // times we found it unconfigured after setup
};

struct Speeds {
  float yawSpeed, yawAccel, pitchSpeed, pitchAccel;  // deg/s, deg/s^2
};

void begin();
void loop();

float yawDeg();
float pitchDeg();
float yawTargetDeg();
float pitchTargetDeg();
bool moving();
bool homed();      // pitch homed
bool yawHomed();   // yaw homed on its sensor
bool allHomed();   // pitch, and yaw too if a yaw home sensor is fitted
bool homing();
const char* homingPhase();
bool estopped();
const String& estopReason();
const String& lastError();  // last homing / safety message
bool homeSwitch();          // true = triggered (or wire broken)
bool yawHomeSwitch();
bool estopButtonOpen();

// Moves. Return false and fill msg if refused (E-stop, not homed, driver
// not configured, ...). Pitch targets are clamped to the soft limits.
bool jog(Axis axis, float deg, String& msg);
bool gotoAngles(bool hasYaw, float yaw, bool hasPitch, float pitch, String& msg);
bool moveTo(float yaw, float pitch, const Speeds& s, String& msg);
bool startHoming(String& msg, bool pitch = true, bool yaw = true);  // pitch first, then yaw (if fitted)
bool zeroYaw(String& msg);
bool release(String& msg, bool pitch, bool yaw);  // drivers off (not latched), homed cleared
bool levelPitchHere(String& msg);  // the platter is level now: pitch = 0, saves pitch_home_deg
bool driversOk();                   // both drivers configured, no fault flags
void stop();  // controlled stop with deceleration (also cancels homing)
void estop(const String& reason);
bool clearEstop(String& msg);

// Keep the yaw driver enabled while idle (a scan sets this).
void holdYaw(bool on);
// Wrap yaw into [0, 360) when idle, so the step count never grows.
void normaliseYaw();

const DriverHealth& driver(Axis a);
bool driverReady(Axis a);
void driversJson(JsonArray a);
// Re-read config after a settings change.
void settingsChanged(const String& key);

}  // namespace motion
