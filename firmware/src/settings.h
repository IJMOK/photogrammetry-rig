// Persistent settings (NVS namespace "settings"). Table driven: each entry has
// a key (used by the CLI "set", REST and the web UI), limits and a default.
#pragma once

#include <Arduino.h>
#include <ArduinoJson.h>

struct Settings {
  // driver currents
  float yawCurrentMa = 800;
  float pitchCurrentMa = 1000;  // cradle needs ~150 mN m at the motor at pitch 90 (cad check_balance)
  float yawHoldPct = 30;     // hold current as % of run (when yaw stays enabled)
  float pitchHoldPct = 80;    // 50 % slipped in the balance check: hold must exceed ~150 mN m
  bool yawIdleOff = true;    // disable yaw driver when idle
  float rSense = 0.11f;      // ohm, StepStick / BTT V1.3
  int microsteps = 16;
  // gearing (motor turns per output turn)
  float yawRatio = 4.0f;
  float pitchRatio = 5.0f;
  bool yawInvert = false;
  bool pitchInvert = false;
  // limits and homing
  float pitchMin = -45;
  float pitchMax = 90;
  float pitchHomeDeg = 90;   // angle of the switch
  float pitchParkDeg = 0;    // where to go after homing
  float homeFast = 8;        // deg/s
  float homeSlow = 1.5f;     // deg/s
  float homeBackoff = 4;     // deg
  float homeTravel = 160;    // deg: give up if not found within this
  float homeTimeoutS = 90;
  bool homeHighTriggered = false; // A3144 hall (default, 19 Dec): LOW = triggered; KW11-3Z NC: set true
  bool yawHome = true;            // yaw home sensor fitted (GPIO21): A3144 in the deck by default
  float yawHomeDeg = 0;           // yaw angle where the sensor triggers
  int yawHomeDir = 1;             // yaw homing direction (+1 / -1)
  bool yawHomeHighTriggered = false; // A3144 hall (default): LOW = triggered; KW11-3Z NC: set true
  bool estopButton = false;       // physical E-stop on GPIO18 fitted
  // jog / goto motion
  float yawSpeed = 30;       // deg/s
  float yawAccel = 60;       // deg/s^2
  float pitchSpeed = 15;
  float pitchAccel = 30;
  // shutter
  int shutterPressMs = 80;
  String defaultProfile = "standard";
};

extern Settings cfg;

namespace settings {
void load();
void save();
void resetDefaults();
// Set one value from text. Returns false with a message if the key is
// unknown or the value is out of range. Saves to NVS on success.
bool set(const String& key, const String& value, String& msg);
// Same, from a JSON value (bool / number / string).
bool setJson(const String& key, JsonVariantConst v, String& msg);
void toJson(JsonObject o);
// Describe every key: type, min, max (for the UI and "help set").
void schemaJson(JsonArray a);
// Hook called after any successful set (motion re-applies config).
void onChange(void (*fn)(const String& key));
}  // namespace settings
