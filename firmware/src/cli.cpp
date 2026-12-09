#include "cli.h"

#include <Arduino.h>
#include <ArduinoJson.h>

#include "commands.h"

namespace cli {
namespace {

String g_line;

const char kHelp[] =
    "ScanRig commands:\n"
    "  help                      this list\n"
    "  status                    full status (JSON)\n"
    "  home [yaw|pitch]          home pitch then yaw (if fitted)\n"
    "  jog y|p <deg>             jog yaw or pitch by <deg>\n"
    "  goto <yaw> <pitch>        move to angles ('-' leaves an axis alone)\n"
    "  zero                      call the current yaw 0\n"
    "  release [yaw|pitch]       drivers off (not latched) to turn by hand\n"
    "  level                     the platter is level now: pitch 0 here\n"
    "  scan start [profile] [dry] start a scan (dry = no shutter)\n"
    "  pause | resume | abort    scan control\n"
    "  stop                      E-STOP: drivers off now\n"
    "  clear                     clear the E-stop latch\n"
    "  halt                      controlled stop (decelerate)\n"
    "  shutter                   test the BLE shutter\n"
    "  set <key> <value>         change a setting (saved)\n"
    "  set                       list settings\n"
    "  profiles                  list profiles\n"
    "  profile default <name>    choose the default profile\n"
    "  profile delete <name>     delete a profile\n"
    "  profile restore           restore the built-in profiles\n"
    "  drivers                   TMC2209 health\n"
    "  reboot\n";

int split(const String& line, String* out, int maxTok) {
  int n = 0, i = 0, len = line.length();
  while (i < len && n < maxTok) {
    while (i < len && line[i] == ' ') i++;
    if (i >= len) break;
    int j = i;
    while (j < len && line[j] != ' ') j++;
    out[n++] = line.substring(i, j);
    i = j;
  }
  return n;
}

bool isNum(const String& s) {
  if (s.isEmpty()) return false;
  char* end;
  strtod(s.c_str(), &end);
  return *end == 0;
}

void execute(const String& line) {
  String t[6];
  int n = split(line, t, 6);
  if (n == 0) return;
  String c = t[0];
  c.toLowerCase();
  JsonDocument req;
  if (c == "help" || c == "?") {
    Serial.print(kHelp);
    return;
  } else if (c == "status") {
    req["cmd"] = "status";
  } else if (c == "home") {
    req["cmd"] = "home";
    if (n >= 2) req["axis"] = t[1];
  } else if (c == "jog" && n == 3 && isNum(t[2])) {
    req["cmd"] = "jog";
    req["axis"] = t[1];
    req["deg"] = t[2].toFloat();
  } else if (c == "goto" && n == 3) {
    req["cmd"] = "goto";
    if (isNum(t[1])) req["yaw"] = t[1].toFloat();
    if (isNum(t[2])) req["pitch"] = t[2].toFloat();
  } else if (c == "zero") {
    req["cmd"] = "zero";
  } else if (c == "release") {
    req["cmd"] = "release";
    if (n >= 2) req["axis"] = t[1];
  } else if (c == "level") {
    req["cmd"] = "level_here";
  } else if (c == "scan" && n >= 2 && t[1] == "start") {
    req["cmd"] = "scan_start";
    for (int i = 2; i < n; ++i) {
      if (t[i] == "dry") req["dry"] = true;
      else req["profile"] = t[i];
    }
  } else if (c == "pause" || c == "resume" || c == "abort" || c == "shutter" || c == "drivers" ||
             c == "reboot") {
    req["cmd"] = c;
  } else if (c == "stop" || c == "estop") {
    req["cmd"] = "estop";
    req["reason"] = "E-stop (serial)";
  } else if (c == "clear") {
    req["cmd"] = "clear_estop";
  } else if (c == "halt") {
    req["cmd"] = "stop";
  } else if (c == "set" && n == 1) {
    req["cmd"] = "get_settings";
  } else if (c == "set" && n >= 3) {
    req["cmd"] = "set";
    req["key"] = t[1];
    // join the rest (string values may contain spaces)
    int at = line.indexOf(t[1]) + t[1].length();
    String v = line.substring(at);
    v.trim();
    req["value"] = v;
  } else if (c == "profiles") {
    req["cmd"] = "get_profiles";
  } else if (c == "profile" && n >= 2) {
    if (t[1] == "default" && n == 3) {
      req["cmd"] = "profile_default";
      req["name"] = t[2];
    } else if (t[1] == "delete" && n == 3) {
      req["cmd"] = "profile_delete";
      req["name"] = t[2];
    } else if (t[1] == "restore") {
      req["cmd"] = "profiles_restore";
    }
  }
  if (req["cmd"].isNull()) {
    Serial.println("? unknown or malformed command (try: help)");
    return;
  }
  JsonDocument resp;
  JsonObject o = resp.to<JsonObject>();
  bool ok = commands::run(req.as<JsonVariantConst>(), o);
  // print data (if any) as JSON, then the message
  String msg = o["msg"] | "";
  o.remove("cmd");
  o.remove("ok");
  o.remove("msg");
  if (o.size()) {
    serializeJsonPretty(resp, Serial);
    Serial.println();
  }
  Serial.printf("%s %s\n", ok ? "ok:" : "error:", msg.c_str());
}

}  // namespace

void loop() {
  while (Serial.available()) {
    char ch = (char)Serial.read();
    if (ch == '\r' || ch == '\n') {
      if (g_line.length()) {
        String line = g_line;
        g_line = "";
        line.trim();
        execute(line);
      }
    } else if (ch == 8 || ch == 127) {
      if (g_line.length()) g_line.remove(g_line.length() - 1);
    } else if (g_line.length() < 160) {
      g_line += ch;
    }
  }
}

}  // namespace cli
