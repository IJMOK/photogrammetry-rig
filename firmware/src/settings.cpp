#include "settings.h"

#include <Preferences.h>

Settings cfg;

namespace {

enum class T : uint8_t { F, I, B, S };

struct Desc {
  const char* key;  // <= 15 chars (NVS limit)
  T type;
  void* ptr;
  float lo, hi;
  const char* help;
};

const Desc kTable[] = {
    {"yaw_ma", T::F, &cfg.yawCurrentMa, 100, 1500, "yaw run current, mA RMS"},
    {"pitch_ma", T::F, &cfg.pitchCurrentMa, 100, 1500, "pitch run current, mA RMS"},
    {"yaw_hold_pct", T::F, &cfg.yawHoldPct, 0, 100, "yaw hold current, % of run"},
    {"pitch_hold_pct", T::F, &cfg.pitchHoldPct, 0, 100, "pitch hold current, % of run"},
    {"yaw_idle_off", T::B, &cfg.yawIdleOff, 0, 1, "disable yaw driver when idle"},
    {"r_sense", T::F, &cfg.rSense, 0.05f, 0.5f, "driver sense resistor, ohm"},
    {"microsteps", T::I, &cfg.microsteps, 1, 256, "microsteps (1,2,4..256)"},
    {"yaw_ratio", T::F, &cfg.yawRatio, 0.1f, 100, "yaw gear ratio (motor turns per turn)"},
    {"pitch_ratio", T::F, &cfg.pitchRatio, 0.1f, 100, "pitch gear ratio"},
    {"yaw_invert", T::B, &cfg.yawInvert, 0, 1, "reverse yaw direction"},
    {"pitch_invert", T::B, &cfg.pitchInvert, 0, 1, "reverse pitch direction"},
    {"pitch_min", T::F, &cfg.pitchMin, -90, 0, "pitch soft limit low, deg"},
    {"pitch_max", T::F, &cfg.pitchMax, 0, 91, "pitch soft limit high, deg (max 91: rubber stop at 91.6, KW11 body at 93.1)"},
    {"pitch_home_deg", T::F, &cfg.pitchHomeDeg, -90, 120, "pitch angle at the home switch"},
    {"pitch_park_deg", T::F, &cfg.pitchParkDeg, -90, 120, "pitch after homing"},
    {"home_fast", T::F, &cfg.homeFast, 0.5f, 60, "homing speed, deg/s"},
    {"home_slow", T::F, &cfg.homeSlow, 0.1f, 10, "homing re-approach speed, deg/s"},
    {"home_backoff", T::F, &cfg.homeBackoff, 0.5f, 20, "back-off after first touch, deg"},
    {"home_travel", T::F, &cfg.homeTravel, 10, 400, "max homing travel, deg"},
    {"home_timeout_s", T::F, &cfg.homeTimeoutS, 5, 600, "homing timeout, s"},
    {"home_high_trig", T::B, &cfg.homeHighTriggered, 0, 1, "home pin HIGH = triggered (1 = KW11-3Z NC, 0 = A3144 hall)"},
    {"yaw_home", T::B, &cfg.yawHome, 0, 1, "yaw home sensor fitted (GPIO21)"},
    {"yaw_home_deg", T::F, &cfg.yawHomeDeg, -360, 360, "yaw angle at the yaw home sensor"},
    {"yaw_home_dir", T::I, &cfg.yawHomeDir, -1, 1, "yaw homing direction (1 or -1)"},
    {"yaw_home_high", T::B, &cfg.yawHomeHighTriggered, 0, 1, "yaw home pin HIGH = triggered (1 = KW11-3Z NC, 0 = A3144 hall)"},
    {"estop_button", T::B, &cfg.estopButton, 0, 1, "physical E-stop on GPIO18 fitted"},
    {"yaw_speed", T::F, &cfg.yawSpeed, 1, 360, "jog/goto yaw speed, deg/s"},
    {"yaw_accel", T::F, &cfg.yawAccel, 1, 720, "jog/goto yaw accel, deg/s^2"},
    {"pitch_speed", T::F, &cfg.pitchSpeed, 1, 180, "jog/goto pitch speed, deg/s"},
    {"pitch_accel", T::F, &cfg.pitchAccel, 1, 720, "jog/goto pitch accel, deg/s^2"},
    {"shutter_ms", T::I, &cfg.shutterPressMs, 20, 1000, "shutter key press length, ms"},
    {"default_profile", T::S, &cfg.defaultProfile, 0, 0, "profile used by 'scan start'"},
};

void (*g_onChange)(const String&) = nullptr;

const Desc* find(const String& key) {
  for (const Desc& d : kTable)
    if (key.equalsIgnoreCase(d.key)) return &d;
  return nullptr;
}

bool applyNum(const Desc& d, double v, String& msg) {
  if (isnan(v) || v < d.lo || v > d.hi) {
    msg = String(d.key) + " must be " + String(d.lo, 2) + ".." + String(d.hi, 2);
    return false;
  }
  if (d.type == T::F) *(float*)d.ptr = (float)v;
  if (d.type == T::I) {
    int iv = (int)lround(v);
    if (d.ptr == &cfg.microsteps && (iv & (iv - 1)) != 0) {
      msg = "microsteps must be a power of two";
      return false;
    }
    *(int*)d.ptr = iv;
  }
  if (d.type == T::B) *(bool*)d.ptr = v != 0;
  return true;
}

void storeOne(Preferences& p, const Desc& d) {
  switch (d.type) {
    case T::F: p.putFloat(d.key, *(float*)d.ptr); break;
    case T::I: p.putInt(d.key, *(int*)d.ptr); break;
    case T::B: p.putBool(d.key, *(bool*)d.ptr); break;
    case T::S: p.putString(d.key, *(String*)d.ptr); break;
  }
}

void saveOne(const Desc& d) {
  Preferences p;
  if (!p.begin("settings", false)) return;
  storeOne(p, d);
  p.end();
}

bool finish(const Desc& d, String& msg) {
  saveOne(d);
  msg = String(d.key) + " saved";
  if (g_onChange) g_onChange(d.key);
  return true;
}

}  // namespace

namespace settings {

void load() {
  Preferences p;
  if (!p.begin("settings", true)) return;  // nothing stored yet: defaults
  for (const Desc& d : kTable) {
    if (!p.isKey(d.key)) continue;
    switch (d.type) {
      case T::F: *(float*)d.ptr = p.getFloat(d.key, *(float*)d.ptr); break;
      case T::I: *(int*)d.ptr = p.getInt(d.key, *(int*)d.ptr); break;
      case T::B: *(bool*)d.ptr = p.getBool(d.key, *(bool*)d.ptr); break;
      case T::S: *(String*)d.ptr = p.getString(d.key, *(String*)d.ptr); break;
    }
  }
  p.end();
}

void save() {
  Preferences p;
  if (!p.begin("settings", false)) return;
  for (const Desc& d : kTable) storeOne(p, d);
  p.end();
}

void resetDefaults() {
  Preferences p;
  if (p.begin("settings", false)) {
    p.clear();
    p.end();
  }
  cfg = Settings();
  if (g_onChange) g_onChange("*");
}

bool set(const String& key, const String& value, String& msg) {
  const Desc* d = find(key);
  if (!d) {
    msg = "unknown setting '" + key + "' (try: set help)";
    return false;
  }
  if (d->type == T::S) {
    *(String*)d->ptr = value;
    return finish(*d, msg);
  }
  double v;
  String lv = value;
  lv.toLowerCase();
  if (d->type == T::B && (lv == "true" || lv == "on" || lv == "yes")) v = 1;
  else if (d->type == T::B && (lv == "false" || lv == "off" || lv == "no")) v = 0;
  else {
    char* end = nullptr;
    v = strtod(value.c_str(), &end);
    if (value.length() == 0 || (end && *end)) {
      msg = "'" + value + "' is not a number";
      return false;
    }
  }
  if (!applyNum(*d, v, msg)) return false;
  return finish(*d, msg);
}

bool setJson(const String& key, JsonVariantConst v, String& msg) {
  if (v.is<bool>()) return set(key, v.as<bool>() ? "1" : "0", msg);
  if (v.is<double>()) return set(key, String(v.as<double>(), 6), msg);
  if (v.is<const char*>()) return set(key, v.as<const char*>(), msg);
  msg = "bad value for " + key;
  return false;
}

void toJson(JsonObject o) {
  for (const Desc& d : kTable) {
    switch (d.type) {
      case T::F: o[d.key] = serialized(String(*(float*)d.ptr, 3)); break;
      case T::I: o[d.key] = *(int*)d.ptr; break;
      case T::B: o[d.key] = *(bool*)d.ptr; break;
      case T::S: o[d.key] = *(String*)d.ptr; break;
    }
  }
}

void schemaJson(JsonArray a) {
  static const char* names[] = {"float", "int", "bool", "string"};
  for (const Desc& d : kTable) {
    JsonObject o = a.add<JsonObject>();
    o["key"] = d.key;
    o["type"] = names[(int)d.type];
    if (d.type == T::F || d.type == T::I) {
      o["min"] = d.lo;
      o["max"] = d.hi;
    }
    o["help"] = d.help;
  }
}

void onChange(void (*fn)(const String& key)) { g_onChange = fn; }

}  // namespace settings
