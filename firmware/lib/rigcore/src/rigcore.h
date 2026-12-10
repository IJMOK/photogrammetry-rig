// rigcore: pure logic for the ScanRig firmware. No Arduino dependency, so it
// builds and unit-tests on the host (env:native) as well as on the ESP32.
#pragma once

#include <stdint.h>
#include <string>
#include <vector>

#include <ArduinoJson.h>

namespace rig {

// ---------------------------------------------------------------- axes ----

struct AxisCfg {
  float ratio = 1.0f;     // motor turns per output turn (4 = 4:1)
  int fullSteps = 200;    // motor full steps per revolution
  int microsteps = 16;
};

// Microsteps per output degree.
double stepsPerDeg(const AxisCfg& a);
// Output degrees to motor microsteps (rounded to nearest).
long degToSteps(double deg, const AxisCfg& a);
// Motor microsteps to output degrees.
double stepsToDeg(long steps, const AxisCfg& a);

float clampf(float v, float lo, float hi);

struct Limits {
  float pitchMin = -45.0f;
  float pitchMax = 90.0f;
};

// Clamp a pitch target to the soft limits.
float clampPitch(float deg, const Limits& l);

// Wrap any angle to [0, 360).
double wrap360(double deg);

// ------------------------------------------------------------- profiles ---

constexpr size_t kMaxRings = 12;
constexpr size_t kMaxNameLen = 24;
constexpr size_t kMaxShotsPerStop = 10;

struct Profile {
  std::string name = "standard";
  std::vector<float> rings{-30.0f, 0.0f, 30.0f, 60.0f};  // pitch, deg
  float yawStepDeg = 10.0f;
  // optional per-ring yaw step (deg), parallel to rings; missing or 0 = yawStepDeg.
  // Rings far from 0 deg see the object foreshortened and need fewer stops.
  std::vector<float> ringSteps;
  uint32_t settleMs = 1000;  // camera post rings ~0.5 s after a move (10 Dec review)
  uint32_t postShotMs = 1500;
  uint8_t shotsPerStop = 1;
  bool serpentine = true;   // reverse yaw direction on alternate rings
  float yawSpeed = 30.0f;   // deg/s at the output
  float yawAccel = 60.0f;   // deg/s^2
  float pitchSpeed = 15.0f;
  float pitchAccel = 30.0f;
};

// The three built-in profiles: quick, standard, detailed.
std::vector<Profile> builtinProfiles();

// Check a profile is sane and every ring is inside the limits.
// Returns true when valid; otherwise fills err.
bool validateProfile(const Profile& p, const Limits& l, std::string& err);

// JSON <-> Profile. fromJson starts from the defaults, so missing fields keep
// their default values; unknown fields are ignored. Wrong types are errors.
bool profileFromJson(JsonVariantConst v, Profile& out, std::string& err);
void profileToJson(const Profile& p, JsonObject o);

// --------------------------------------------------------------- planner --

struct Stop {
  float pitch;  // deg
  float yaw;    // deg, unwrapped (may exceed 360 on non-serpentine scans)
  int ring;     // 0-based
  int index;    // 0-based stop number within the ring
};

// Number of yaw stops per ring: round(360 / step), at least 1.
int stopsPerRing(float yawStepDeg);
// Yaw step and stop count for ring r (ringSteps[r] if set, else yawStepDeg).
float ringStepDeg(const Profile& p, size_t r);
int stopsInRing(const Profile& p, size_t r);

// Ordered stop list. Ring by ring, yaw stepping evenly round 360 deg.
// Serpentine: odd rings run backwards, starting where the last ring ended,
// so the platter never jumps a full turn. Non-serpentine: yaw keeps going
// forwards (unwrapped), one step on from the last stop of the previous ring.
// startYaw is the yaw angle (deg) at the first stop.
std::vector<Stop> planStops(const Profile& p, float startYaw = 0.0f);

int totalShots(const Profile& p);

// Time (s) for a trapezoidal/triangular move of dist deg from rest to rest.
double moveTimeS(double dist, double vmax, double accel);

// Fixed extra time per shot for the key press/release.
constexpr uint32_t kShutterPressMs = 120;

// Estimated seconds to run stops[fromIndex..] starting at (curPitch, curYaw).
// Pitch and yaw move together; the slower axis sets the move time.
double estimateSeconds(const Profile& p, const std::vector<Stop>& stops, size_t fromIndex,
                       float curPitch, float curYaw);

}  // namespace rig
