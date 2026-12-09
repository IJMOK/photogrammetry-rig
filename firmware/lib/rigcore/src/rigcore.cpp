#include "rigcore.h"

#include <math.h>

namespace rig {

double stepsPerDeg(const AxisCfg& a) {
  return (double)a.ratio * a.fullSteps * a.microsteps / 360.0;
}

long degToSteps(double deg, const AxisCfg& a) { return lround(deg * stepsPerDeg(a)); }

double stepsToDeg(long steps, const AxisCfg& a) {
  double spd = stepsPerDeg(a);
  return spd > 0 ? steps / spd : 0.0;
}

float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

float clampPitch(float deg, const Limits& l) { return clampf(deg, l.pitchMin, l.pitchMax); }

double wrap360(double deg) {
  double r = fmod(deg, 360.0);
  if (r < 0) r += 360.0;
  if (r >= 360.0) r -= 360.0;
  return r;
}

// ------------------------------------------------------------- profiles ---

std::vector<Profile> builtinProfiles() {
  std::vector<Profile> v;
  Profile quick;
  quick.name = "quick";
  quick.rings = {0.0f, 30.0f};
  quick.yawStepDeg = 20.0f;
  v.push_back(quick);

  Profile standard;  // the struct defaults
  standard.name = "standard";
  v.push_back(standard);

  Profile detailed;
  detailed.name = "detailed";
  detailed.rings = {-30.0f, -10.0f, 10.0f, 30.0f, 50.0f, 70.0f};
  detailed.yawStepDeg = 7.5f;
  v.push_back(detailed);
  return v;
}

static bool finite_(float f) { return !isnan(f) && !isinf(f); }

bool validateProfile(const Profile& p, const Limits& l, std::string& err) {
  if (p.name.empty() || p.name.size() > kMaxNameLen) {
    err = "name must be 1-24 characters";
    return false;
  }
  for (char c : p.name) {
    bool ok = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') ||
              c == '-' || c == '_' || c == ' ';
    if (!ok) {
      err = "name may use letters, digits, space, - and _ only";
      return false;
    }
  }
  if (p.rings.empty() || p.rings.size() > kMaxRings) {
    err = "need 1-12 rings";
    return false;
  }
  for (float r : p.rings) {
    if (!finite_(r) || r < l.pitchMin || r > l.pitchMax) {
      err = "ring pitch outside the soft limits";
      return false;
    }
  }
  if (!finite_(p.yawStepDeg) || p.yawStepDeg < 1.0f || p.yawStepDeg > 360.0f) {
    err = "yaw step must be 1-360 deg";
    return false;
  }
  if (p.ringSteps.size() > p.rings.size()) {
    err = "ring_steps has more entries than rings";
    return false;
  }
  for (float st : p.ringSteps) {
    if (!finite_(st) || (st != 0.0f && (st < 1.0f || st > 360.0f))) {
      err = "ring_steps must be 0 (use yaw_step) or 1-360 deg";
      return false;
    }
  }
  if (p.settleMs > 60000 || p.postShotMs > 60000) {
    err = "settle and post-shot must be 0-60000 ms";
    return false;
  }
  if (p.shotsPerStop < 1 || p.shotsPerStop > kMaxShotsPerStop) {
    err = "shots per stop must be 1-10";
    return false;
  }
  const float sp[] = {p.yawSpeed, p.yawAccel, p.pitchSpeed, p.pitchAccel};
  for (float s : sp) {
    if (!finite_(s) || s <= 0.0f || s > 720.0f) {
      err = "speeds and accels must be >0 and <=720";
      return false;
    }
  }
  return true;
}

template <typename T>
static bool getNum(JsonVariantConst o, const char* key, T& out, std::string& err) {
  JsonVariantConst v = o[key];
  if (v.isNull()) return true;
  if (!v.is<double>()) {
    err = std::string(key) + " must be a number";
    return false;
  }
  double d = v.as<double>();
  if (d < 0 && (T)(-1) > (T)0) {  // unsigned target
    err = std::string(key) + " must not be negative";
    return false;
  }
  out = (T)d;
  return true;
}

bool profileFromJson(JsonVariantConst v, Profile& out, std::string& err) {
  if (!v.is<JsonObjectConst>()) {
    err = "profile must be a JSON object";
    return false;
  }
  Profile p;
  JsonVariantConst name = v["name"];
  if (!name.is<const char*>()) {
    err = "name must be a string";
    return false;
  }
  p.name = name.as<const char*>();

  JsonVariantConst rings = v["rings"];
  if (!rings.isNull()) {
    if (!rings.is<JsonArrayConst>()) {
      err = "rings must be an array";
      return false;
    }
    p.rings.clear();
    for (JsonVariantConst r : rings.as<JsonArrayConst>()) {
      if (!r.is<double>()) {
        err = "rings must hold numbers";
        return false;
      }
      p.rings.push_back(r.as<float>());
      if (p.rings.size() > kMaxRings) break;
    }
  }
  JsonVariantConst rs = v["ring_steps"];
  if (!rs.isNull()) {
    if (!rs.is<JsonArrayConst>()) {
      err = "ring_steps must be an array";
      return false;
    }
    for (JsonVariantConst r : rs.as<JsonArrayConst>()) {
      if (!r.is<double>()) {
        err = "ring_steps must hold numbers";
        return false;
      }
      p.ringSteps.push_back(r.as<float>());
      if (p.ringSteps.size() > kMaxRings) break;
    }
  }
  double shots = p.shotsPerStop;
  if (!getNum(v, "yaw_step", p.yawStepDeg, err) || !getNum(v, "settle_ms", p.settleMs, err) ||
      !getNum(v, "post_shot_ms", p.postShotMs, err) || !getNum(v, "shots", shots, err) ||
      !getNum(v, "yaw_speed", p.yawSpeed, err) || !getNum(v, "yaw_accel", p.yawAccel, err) ||
      !getNum(v, "pitch_speed", p.pitchSpeed, err) ||
      !getNum(v, "pitch_accel", p.pitchAccel, err))
    return false;
  if (shots < 0 || shots > 255) shots = 0;  // caught by validate
  p.shotsPerStop = (uint8_t)shots;
  JsonVariantConst serp = v["serpentine"];
  if (!serp.isNull()) {
    if (!serp.is<bool>()) {
      err = "serpentine must be true/false";
      return false;
    }
    p.serpentine = serp.as<bool>();
  }
  out = p;
  return true;
}

void profileToJson(const Profile& p, JsonObject o) {
  o["name"] = p.name;
  JsonArray r = o["rings"].to<JsonArray>();
  for (float f : p.rings) r.add(f);
  o["yaw_step"] = p.yawStepDeg;
  if (!p.ringSteps.empty()) {
    JsonArray rs = o["ring_steps"].to<JsonArray>();
    for (float f : p.ringSteps) rs.add(f);
  }
  o["settle_ms"] = p.settleMs;
  o["post_shot_ms"] = p.postShotMs;
  o["shots"] = p.shotsPerStop;
  o["serpentine"] = p.serpentine;
  o["yaw_speed"] = p.yawSpeed;
  o["yaw_accel"] = p.yawAccel;
  o["pitch_speed"] = p.pitchSpeed;
  o["pitch_accel"] = p.pitchAccel;
}

// --------------------------------------------------------------- planner --

int stopsPerRing(float yawStepDeg) {
  if (!(yawStepDeg > 0)) return 1;
  long n = lround(360.0 / yawStepDeg);
  return n < 1 ? 1 : (int)n;
}

float ringStepDeg(const Profile& p, size_t r) {
  if (r < p.ringSteps.size() && p.ringSteps[r] > 0) return p.ringSteps[r];
  return p.yawStepDeg;
}

int stopsInRing(const Profile& p, size_t r) { return stopsPerRing(ringStepDeg(p, r)); }

std::vector<Stop> planStops(const Profile& p, float startYaw) {
  std::vector<Stop> out;
  out.reserve(totalShots(p) / (p.shotsPerStop ? p.shotsPerStop : 1));
  double yaw = startYaw;
  for (size_t r = 0; r < p.rings.size(); ++r) {
    const int n = stopsInRing(p, r);
    const double step = 360.0 / n;  // spread evenly even if 360/step isn't whole
    const bool backwards = p.serpentine && (r % 2 == 1);
    if (r > 0 && !p.serpentine) yaw += step;  // carry on forwards
    for (int i = 0; i < n; ++i) {
      if (i > 0) yaw += backwards ? -step : step;
      out.push_back(Stop{p.rings[r], (float)yaw, (int)r, i});
    }
  }
  return out;
}

int totalShots(const Profile& p) {
  int stops = 0;
  for (size_t r = 0; r < p.rings.size(); ++r) stops += stopsInRing(p, r);
  return stops * p.shotsPerStop;
}

double moveTimeS(double dist, double vmax, double accel) {
  dist = fabs(dist);
  if (dist <= 0 || vmax <= 0 || accel <= 0) return 0;
  const double dAccel = vmax * vmax / accel;  // distance to reach vmax and stop again
  if (dist >= dAccel) return dist / vmax + vmax / accel;
  return 2.0 * sqrt(dist / accel);  // triangular profile
}

double estimateSeconds(const Profile& p, const std::vector<Stop>& stops, size_t fromIndex,
                       float curPitch, float curYaw) {
  double t = 0;
  double pitch = curPitch, yaw = curYaw;
  const double perStop =
      (p.settleMs + (double)p.shotsPerStop * (kShutterPressMs + p.postShotMs)) / 1000.0;
  for (size_t i = fromIndex; i < stops.size(); ++i) {
    double tp = moveTimeS(stops[i].pitch - pitch, p.pitchSpeed, p.pitchAccel);
    double ty = moveTimeS(stops[i].yaw - yaw, p.yawSpeed, p.yawAccel);
    t += (tp > ty ? tp : ty) + perStop;
    pitch = stops[i].pitch;
    yaw = stops[i].yaw;
  }
  return t;
}

}  // namespace rig
