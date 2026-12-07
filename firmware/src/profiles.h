// Named scan profiles, stored as one JSON blob in NVS (namespace "profiles").
// The three built-ins (quick, standard, detailed) are seeded on first boot
// and can be edited, deleted or restored.
#pragma once

#include <Arduino.h>
#include <ArduinoJson.h>

#include "rigcore.h"

namespace profiles {
constexpr size_t kMax = 12;

void begin();
size_t count();
bool get(const String& name, rig::Profile& out);
// Validate and add or replace (by name). Saves to NVS.
bool put(const rig::Profile& p, String& msg);
bool putJson(JsonVariantConst v, String& msg);
bool remove(const String& name, String& msg);
bool setDefault(const String& name, String& msg);
String defaultName();
void restoreBuiltins();
// {"default": "...", "profiles": [ {...}, ... ]}
void toJson(JsonObject o);
rig::Limits currentLimits();
}  // namespace profiles
