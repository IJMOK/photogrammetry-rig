// Scan engine: runs a profile ring by ring, stop by stop: move, settle,
// press the shutter, wait, repeat. States: idle, homing, running, paused,
// aborted, done.
#pragma once

#include <Arduino.h>
#include <ArduinoJson.h>

namespace scan {

enum class State : uint8_t { Idle, Homing, Running, Paused, Aborted, Done };

void loop();
// Start a scan with the named profile ("" = default). dry = move only, no
// shutter (for testing). Homes first if pitch isn't homed.
bool start(const String& profile, bool dry, String& msg);
bool pause(const String& reason, String& msg);
bool resume(String& msg);
bool abort(const String& reason, String& msg);
// Back to idle from done/aborted (clears the progress display).
void reset();

State state();
const char* stateName();
bool active();  // homing, running or paused
const String& reason();
void toJson(JsonObject o);

}  // namespace scan
