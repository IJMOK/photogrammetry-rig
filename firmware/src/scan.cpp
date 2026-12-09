#include "scan.h"

#include <math.h>

#include "motion.h"
#include "profiles.h"
#include "rigcore.h"
#include "settings.h"
#include "shutter.h"

namespace scan {
namespace {

enum class Sub : uint8_t { Move, WaitMove, Settle, Shoot, PostShot };

State g_state = State::Idle;
Sub g_sub = Sub::Move;
String g_reason;
rig::Profile g_prof;
std::vector<rig::Stop> g_stops;
size_t g_idx = 0;
uint8_t g_shotsHere = 0;
uint32_t g_shots = 0, g_totalShots = 0;
uint32_t g_t = 0;          // sub-step timer
uint32_t g_startMs = 0, g_endMs = 0;
double g_eta = 0;          // seconds remaining at g_etaStamp
uint32_t g_etaStamp = 0;
bool g_dry = false;
const char* kNames[] = {"idle", "homing", "running", "paused", "aborted", "done"};

void updateEta() {
  float p = motion::pitchDeg(), y = motion::yawDeg();
  g_eta = rig::estimateSeconds(g_prof, g_stops, g_idx, p, y);
  g_etaStamp = millis();
}

void finish() {
  g_state = State::Done;
  g_endMs = millis();
  g_reason = String(g_shots) + " shots";
  Serial.printf("scan done: %lu shots in %lu s\n", (unsigned long)g_shots,
                (unsigned long)((g_endMs - g_startMs) / 1000));
  // park: pitch to the park angle, yaw back to the nearest whole turn
  String m;
  float y = motion::yawDeg();
  motion::gotoAngles(true, roundf(y / 360.0f) * 360.0f, true, cfg.pitchParkDeg, m);
  motion::holdYaw(false);
}

void doAbort(const String& why) {
  if (!active()) return;
  motion::stop();
  motion::holdYaw(false);
  g_state = State::Aborted;
  g_endMs = millis();
  g_reason = why;
  Serial.println("scan aborted: " + why);
}

void doPause(const String& why) {
  motion::stop();
  g_state = State::Paused;
  g_reason = why;
  Serial.println("scan paused: " + why);
}

void beginRunning() {
  // Start at the whole turn nearest the current yaw, so yaw never unwinds.
  float y = motion::yawDeg();
  g_stops = rig::planStops(g_prof, roundf(y / 360.0f) * 360.0f);
  g_idx = 0;
  g_shotsHere = 0;
  g_state = State::Running;
  g_sub = Sub::Move;
  g_reason = "";
  motion::holdYaw(true);
  updateEta();
}

void runStep() {
  if (!g_dry && !shutter::connected()) {
    doPause("phone disconnected: reconnect, then resume");
    return;
  }
  const rig::Stop& s = g_stops[g_idx];
  String msg;
  switch (g_sub) {
    case Sub::Move: {
      motion::Speeds sp{g_prof.yawSpeed, g_prof.yawAccel, g_prof.pitchSpeed, g_prof.pitchAccel};
      if (!motion::moveTo(s.yaw, s.pitch, sp, msg) && !msg.startsWith("pitch clamped")) {
        doAbort("move refused: " + msg);
        return;
      }
      g_sub = Sub::WaitMove;
      break;
    }
    case Sub::WaitMove:
      if (!motion::moving()) {
        g_sub = Sub::Settle;
        g_t = millis();
      }
      break;
    case Sub::Settle:
      if (millis() - g_t >= g_prof.settleMs) g_sub = Sub::Shoot;
      break;
    case Sub::Shoot:
      if (g_dry || shutter::fire(msg)) {
        g_shots++;
        g_shotsHere++;
        g_sub = Sub::PostShot;
        g_t = millis();
      }
      // otherwise shutter busy: try again next loop
      break;
    case Sub::PostShot:
      if (millis() - g_t >= g_prof.postShotMs + (uint32_t)cfg.shutterPressMs) {
        if (g_shotsHere < g_prof.shotsPerStop) {
          g_sub = Sub::Shoot;
        } else if (++g_idx >= g_stops.size()) {
          finish();
        } else {
          g_shotsHere = 0;
          g_sub = Sub::Move;
          updateEta();
        }
      }
      break;
  }
}

}  // namespace

bool start(const String& name, bool dry, String& msg) {
  if (active()) {
    msg = "a scan is already running";
    return false;
  }
  if (motion::estopped()) {
    msg = "E-stop active";
    return false;
  }
  if (motion::homing()) {
    msg = "busy homing";
    return false;
  }
  String pname = name.length() ? name : profiles::defaultName();
  rig::Profile p;
  if (!profiles::get(pname, p)) {
    msg = "no profile '" + pname + "'";
    return false;
  }
  std::string err;
  if (!rig::validateProfile(p, profiles::currentLimits(), err)) {
    msg = String("profile invalid: ") + err.c_str();
    return false;
  }
  if (!dry && !shutter::connected()) {
    msg = "phone not connected over Bluetooth (or use a dry run)";
    return false;
  }
  if (!motion::driverReady(motion::YAW) || !motion::driverReady(motion::PITCH)) {
    msg = "drivers not configured over UART";
    return false;
  }
  g_prof = p;
  g_dry = dry;
  g_shots = 0;
  g_totalShots = rig::totalShots(p);
  g_startMs = millis();
  g_endMs = 0;
  g_stops.clear();
  if (!motion::allHomed()) {
    if (!motion::startHoming(msg)) return false;
    g_state = State::Homing;
    g_reason = "homing first";
    msg = "homing, then scanning '" + pname + "'";
  } else {
    beginRunning();
    msg = "scanning '" + pname + "'" + (dry ? " (dry run)" : "");
  }
  // rough ETA until the real stop list exists
  if (g_stops.empty()) {
    auto tmp = rig::planStops(p);
    g_eta = rig::estimateSeconds(p, tmp, 0, motion::pitchDeg(), 0);
    g_etaStamp = millis();
  }
  return true;
}

bool pause(const String& why, String& msg) {
  if (g_state != State::Running) {
    msg = "not running";
    return false;
  }
  doPause(why);
  msg = "paused";
  return true;
}

bool resume(String& msg) {
  if (g_state != State::Paused) {
    msg = "not paused";
    return false;
  }
  if (motion::estopped() || !motion::allHomed()) {
    msg = "can't resume: E-stop or not homed";
    return false;
  }
  if (!g_dry && !shutter::connected()) {
    msg = "phone still not connected";
    return false;
  }
  g_state = State::Running;
  g_sub = Sub::Move;  // re-issue the move to the current stop
  g_reason = "";
  motion::holdYaw(true);
  updateEta();
  msg = "resumed";
  return true;
}

bool abort(const String& why, String& msg) {
  if (!active()) {
    msg = "no scan running";
    return false;
  }
  doAbort(why);
  msg = "aborted";
  return true;
}

void reset() {
  if (active()) return;
  g_state = State::Idle;
  g_reason = "";
}

void loop() {
  if (active() && motion::estopped()) {
    doAbort("E-stop: " + motion::estopReason());
    return;
  }
  switch (g_state) {
    case State::Homing:
      if (!motion::homing()) {
        if (motion::allHomed()) beginRunning();
        else doAbort(motion::lastError().length() ? motion::lastError() : String("homing failed"));
      }
      break;
    case State::Running:
      runStep();
      break;
    default:
      if (!motion::moving() && g_state != State::Paused) motion::normaliseYaw();
      break;
  }
}

State state() { return g_state; }
const char* stateName() { return kNames[(int)g_state]; }
bool active() {
  return g_state == State::Homing || g_state == State::Running || g_state == State::Paused;
}
const String& reason() { return g_reason; }

void toJson(JsonObject o) {
  o["state"] = stateName();
  o["reason"] = g_reason;
  o["profile"] = g_prof.name;
  o["dry"] = g_dry;
  size_t idx = g_idx < g_stops.size() ? g_idx : (g_stops.empty() ? 0 : g_stops.size() - 1);
  bool haveStops = !g_stops.empty() && g_state != State::Idle;
  int perRing = rig::stopsInRing(g_prof, haveStops ? (size_t)g_stops[idx].ring : 0);
  o["ring"] = haveStops ? g_stops[idx].ring + 1 : 0;
  o["rings"] = g_prof.rings.size();
  o["stop"] = haveStops ? g_stops[idx].index + 1 : 0;
  o["stops"] = perRing;
  o["shots"] = g_shots;
  o["total_shots"] = g_totalShots;
  uint32_t now = active() ? millis() : g_endMs;
  o["elapsed_s"] = g_startMs && g_state != State::Idle ? (now - g_startMs) / 1000 : 0;
  double eta = 0;
  if (g_state == State::Running || g_state == State::Homing) {
    eta = g_eta - (millis() - g_etaStamp) / 1000.0;
    if (eta < 0) eta = 0;
  } else if (g_state == State::Paused) {
    eta = g_eta;
  }
  o["eta_s"] = (uint32_t)lround(eta);
}

}  // namespace scan
