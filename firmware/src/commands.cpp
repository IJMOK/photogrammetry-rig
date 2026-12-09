#include "commands.h"

#include <freertos/FreeRTOS.h>
#include <freertos/semphr.h>

#include "config.h"
#include "motion.h"
#include "net.h"
#include "profiles.h"
#include "scan.h"
#include "settings.h"
#include "shutter.h"

namespace commands {
namespace {

SemaphoreHandle_t g_mutex = nullptr;

bool reply(JsonObject resp, bool ok, const String& msg) {
  resp["ok"] = ok;
  resp["msg"] = msg;
  return ok;
}

bool busy(String& msg) {
  if (scan::active()) {
    msg = "not while a scan is running";
    return true;
  }
  if (motion::moving() || motion::homing()) {
    msg = "not while moving";
    return true;
  }
  return false;
}

motion::Axis parseAxis(const char* a, bool& ok) {
  ok = true;
  if (a && (a[0] == 'y' || a[0] == 'Y')) return motion::YAW;
  if (a && (a[0] == 'p' || a[0] == 'P')) return motion::PITCH;
  ok = false;
  return motion::YAW;
}

}  // namespace

void initLock() { g_mutex = xSemaphoreCreateRecursiveMutex(); }
void lock() {
  if (g_mutex) xSemaphoreTakeRecursive(g_mutex, portMAX_DELAY);
}
void unlock() {
  if (g_mutex) xSemaphoreGiveRecursive(g_mutex);
}

bool run(JsonVariantConst req, JsonObject resp) {
  Guard g;
  String cmd = req["cmd"] | "";
  String msg;
  bool ok = false;
  resp["cmd"] = cmd;

  // --- safety first ---
  if (cmd == "estop" || cmd == "stop!") {
    motion::estop(req["reason"] | "E-stop (command)");
    String m;
    scan::abort("E-stop", m);
    return reply(resp, true, "E-stop: drivers off");
  }
  if (cmd == "clear_estop") {
    ok = motion::clearEstop(msg);
    return reply(resp, ok, msg);
  }
  if (cmd == "stop") {  // controlled stop: decelerate, cancel homing
    if (scan::active()) scan::abort("stopped", msg);
    motion::stop();
    return reply(resp, true, "stopping");
  }

  // --- motion ---
  if (cmd == "home") {
    if (scan::active()) return reply(resp, false, "not while a scan is running");
    String ax = req["axis"] | "all";
    bool p = ax != "yaw" && ax != "y", y = ax != "pitch" && ax != "p";
    ok = motion::startHoming(msg, p, y);
    return reply(resp, ok, msg);
  }
  if (cmd == "jog") {
    if (scan::active()) return reply(resp, false, "not while a scan is running");
    bool axOk;
    motion::Axis ax = parseAxis(req["axis"] | "", axOk);
    if (!axOk || !req["deg"].is<float>()) return reply(resp, false, "usage: jog y|p <deg>");
    ok = motion::jog(ax, req["deg"].as<float>(), msg);
    return reply(resp, ok, ok && msg.isEmpty() ? String("jogging") : msg);
  }
  if (cmd == "goto") {
    if (scan::active()) return reply(resp, false, "not while a scan is running");
    bool hy = req["yaw"].is<float>(), hp = req["pitch"].is<float>();
    if (!hy && !hp) return reply(resp, false, "usage: goto <yaw> <pitch> (either may be '-')");
    ok = motion::gotoAngles(hy, req["yaw"] | 0.0f, hp, req["pitch"] | 0.0f, msg);
    return reply(resp, ok, ok && msg.isEmpty() ? String("moving") : msg);
  }
  if (cmd == "release") {
    if (scan::active()) return reply(resp, false, "not while a scan is running");
    String ax = req["axis"] | "all";
    bool p = ax != "yaw" && ax != "y", y = ax != "pitch" && ax != "p";
    ok = motion::release(msg, p, y);
    return reply(resp, ok, msg);
  }
  if (cmd == "level_here") {
    if (scan::active()) return reply(resp, false, "not while a scan is running");
    ok = motion::levelPitchHere(msg);
    return reply(resp, ok, msg);
  }
  if (cmd == "zero") {
    if (scan::active()) return reply(resp, false, "not while a scan is running");
    ok = motion::zeroYaw(msg);
    return reply(resp, ok, msg);
  }

  // --- scan ---
  if (cmd == "scan_start") {
    ok = scan::start(req["profile"] | "", req["dry"] | false, msg);
    return reply(resp, ok, msg);
  }
  if (cmd == "pause") {
    ok = scan::pause("paused by user", msg);
    return reply(resp, ok, msg);
  }
  if (cmd == "resume") {
    ok = scan::resume(msg);
    return reply(resp, ok, msg);
  }
  if (cmd == "abort") {
    ok = scan::abort("aborted by user", msg);
    return reply(resp, ok, msg);
  }
  if (cmd == "scan_reset") {
    scan::reset();
    return reply(resp, true, "ok");
  }

  // --- shutter ---
  if (cmd == "shutter") {
    if (scan::state() == scan::State::Running) return reply(resp, false, "scan is running");
    ok = shutter::fire(msg);
    return reply(resp, ok, msg);
  }

  // --- settings ---
  if (cmd == "get_settings") {
    settings::toJson(resp["settings"].to<JsonObject>());
    settings::schemaJson(resp["schema"].to<JsonArray>());
    return reply(resp, true, "ok");
  }
  if (cmd == "set") {
    if (busy(msg)) return reply(resp, false, msg);
    // either {"key": k, "value": v} or {"values": {k: v, ...}}
    if (req["values"].is<JsonObjectConst>()) {
      ok = true;
      String all;
      for (JsonPairConst kv : req["values"].as<JsonObjectConst>()) {
        String m;
        if (!settings::setJson(kv.key().c_str(), kv.value(), m)) {
          ok = false;
          all += m + "; ";
        }
      }
      settings::toJson(resp["settings"].to<JsonObject>());
      return reply(resp, ok, ok ? String("settings saved") : all);
    }
    String key = req["key"] | "";
    if (key.isEmpty()) return reply(resp, false, "usage: set <key> <value>");
    ok = settings::setJson(key, req["value"], msg);
    return reply(resp, ok, msg);
  }
  if (cmd == "settings_reset") {
    if (busy(msg)) return reply(resp, false, msg);
    settings::resetDefaults();
    return reply(resp, true, "settings reset to defaults");
  }

  // --- profiles ---
  if (cmd == "get_profiles") {
    profiles::toJson(resp["profiles"].to<JsonObject>());
    return reply(resp, true, "ok");
  }
  if (cmd == "profile_save") {
    ok = profiles::putJson(req["profile"], msg);
    profiles::toJson(resp["profiles"].to<JsonObject>());
    return reply(resp, ok, msg);
  }
  if (cmd == "profile_delete") {
    ok = profiles::remove(req["name"] | "", msg);
    profiles::toJson(resp["profiles"].to<JsonObject>());
    return reply(resp, ok, msg);
  }
  if (cmd == "profile_default") {
    ok = profiles::setDefault(req["name"] | "", msg);
    profiles::toJson(resp["profiles"].to<JsonObject>());
    return reply(resp, ok, msg);
  }
  if (cmd == "profiles_restore") {
    profiles::restoreBuiltins();
    profiles::toJson(resp["profiles"].to<JsonObject>());
    return reply(resp, true, "built-in profiles restored");
  }

  // --- info / system ---
  if (cmd == "status") {
    statusJson(resp["status"].to<JsonObject>());
    return reply(resp, true, "ok");
  }
  if (cmd == "drivers") {
    motion::driversJson(resp["drivers"].to<JsonArray>());
    return reply(resp, true, "ok");
  }
  if (cmd == "reboot") {
    if (busy(msg)) return reply(resp, false, msg);
    net::requestReboot();
    return reply(resp, true, "rebooting");
  }
  return reply(resp, false, "unknown command '" + cmd + "'");
}

void statusJson(JsonObject o) {
  Guard g;
  const char* state = scan::stateName();
  if (!scan::active() && motion::homing()) state = "homing";
  o["state"] = state;
  o["estop"] = motion::estopped();
  o["estop_reason"] = motion::estopReason();
  o["error"] = motion::lastError();
  o["homed"] = motion::homed();
  o["yaw_homed"] = motion::yawHomed();
  o["all_homed"] = motion::allHomed();
  o["yaw_home"] = cfg.yawHome;
  o["homing"] = motion::homingPhase();
  o["moving"] = motion::moving();
  o["yaw"] = serialized(String(motion::yawDeg(), 2));
  o["pitch"] = serialized(String(motion::pitchDeg(), 2));
  o["yaw_target"] = serialized(String(motion::yawTargetDeg(), 2));
  o["pitch_target"] = serialized(String(motion::pitchTargetDeg(), 2));
  o["home_switch"] = motion::homeSwitch();
  o["yaw_home_switch"] = motion::yawHomeSwitch();
  o["estop_button"] = cfg.estopButton ? motion::estopButtonOpen() : false;
  o["pitch_min"] = cfg.pitchMin;
  o["pitch_max"] = cfg.pitchMax;

  JsonObject b = o["ble"].to<JsonObject>();
  b["connected"] = shutter::connected();
  b["linked"] = shutter::linked();
  b["peer"] = shutter::peer();
  b["shots"] = shutter::shots();

  net::toJson(o["wifi"].to<JsonObject>());
  motion::driversJson(o["drivers"].to<JsonArray>());
  scan::toJson(o["scan"].to<JsonObject>());
  o["uptime_s"] = millis() / 1000;
  o["heap"] = ESP.getFreeHeap();
  o["fw"] = FW_VERSION;
  o["api"] = API_VERSION;
  o["drivers_ok"] = motion::driversOk();
}

}  // namespace commands
