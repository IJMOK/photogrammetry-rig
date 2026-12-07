#include "profiles.h"

#include <Preferences.h>

#include <memory>

#include "settings.h"

namespace profiles {
namespace {

std::vector<rig::Profile> g_list;

int indexOf(const String& name) {
  for (size_t i = 0; i < g_list.size(); ++i)
    if (name.equalsIgnoreCase(g_list[i].name.c_str())) return (int)i;
  return -1;
}

void save() {
  JsonDocument doc;
  JsonArray a = doc.to<JsonArray>();
  for (const rig::Profile& p : g_list) rig::profileToJson(p, a.add<JsonObject>());
  String text;
  serializeJson(doc, text);
  Preferences prefs;
  if (!prefs.begin("profiles", false)) return;
  prefs.putBytes("all", text.c_str(), text.length());
  prefs.end();
}

bool load() {
  Preferences prefs;
  if (!prefs.begin("profiles", true)) return false;
  size_t n = prefs.getBytesLength("all");
  if (n == 0) {
    prefs.end();
    return false;
  }
  std::unique_ptr<char[]> buf(new char[n + 1]);
  prefs.getBytes("all", buf.get(), n);
  buf[n] = 0;
  prefs.end();
  JsonDocument doc;
  if (deserializeJson(doc, buf.get())) return false;
  g_list.clear();
  for (JsonVariantConst v : doc.as<JsonArrayConst>()) {
    rig::Profile p;
    std::string err;
    // keep profiles that parse even if they now break the limits; scan start
    // re-validates and reports the problem
    if (rig::profileFromJson(v, p, err)) g_list.push_back(p);
  }
  return !g_list.empty();
}

}  // namespace

rig::Limits currentLimits() {
  rig::Limits l;
  l.pitchMin = cfg.pitchMin;
  l.pitchMax = cfg.pitchMax;
  return l;
}

void begin() {
  if (!load()) {
    restoreBuiltins();
  }
  if (indexOf(cfg.defaultProfile) < 0 && !g_list.empty()) {
    cfg.defaultProfile = g_list[0].name.c_str();
    settings::save();
  }
}

size_t count() { return g_list.size(); }

bool get(const String& name, rig::Profile& out) {
  int i = indexOf(name);
  if (i < 0) return false;
  out = g_list[i];
  return true;
}

bool put(const rig::Profile& p, String& msg) {
  std::string err;
  if (!rig::validateProfile(p, currentLimits(), err)) {
    msg = err.c_str();
    return false;
  }
  int i = indexOf(p.name.c_str());
  if (i >= 0) {
    g_list[i] = p;
  } else {
    if (g_list.size() >= kMax) {
      msg = "too many profiles (max 12)";
      return false;
    }
    g_list.push_back(p);
  }
  save();
  msg = String("profile '") + p.name.c_str() + "' saved";
  return true;
}

bool putJson(JsonVariantConst v, String& msg) {
  rig::Profile p;
  std::string err;
  if (!rig::profileFromJson(v, p, err)) {
    msg = err.c_str();
    return false;
  }
  return put(p, msg);
}

bool remove(const String& name, String& msg) {
  int i = indexOf(name);
  if (i < 0) {
    msg = "no profile '" + name + "'";
    return false;
  }
  if (g_list.size() == 1) {
    msg = "can't delete the last profile";
    return false;
  }
  g_list.erase(g_list.begin() + i);
  save();
  if (name.equalsIgnoreCase(cfg.defaultProfile)) {
    String m;
    settings::set("default_profile", g_list[0].name.c_str(), m);
  }
  msg = "deleted '" + name + "'";
  return true;
}

bool setDefault(const String& name, String& msg) {
  int i = indexOf(name);
  if (i < 0) {
    msg = "no profile '" + name + "'";
    return false;
  }
  return settings::set("default_profile", g_list[i].name.c_str(), msg);
}

String defaultName() { return cfg.defaultProfile; }

void restoreBuiltins() {
  for (const rig::Profile& b : rig::builtinProfiles()) {
    int i = indexOf(b.name.c_str());
    if (i >= 0) g_list[i] = b;
    else g_list.push_back(b);
  }
  save();
}

void toJson(JsonObject o) {
  o["default"] = cfg.defaultProfile;
  JsonArray a = o["profiles"].to<JsonArray>();
  for (const rig::Profile& p : g_list) rig::profileToJson(p, a.add<JsonObject>());
}

}  // namespace profiles
