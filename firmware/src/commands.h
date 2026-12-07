// One command dispatcher shared by the WebSocket, REST (/api/cmd) and the
// serial CLI. Requests are JSON objects: {"cmd": "jog", "axis": "y", "deg": 10}.
#pragma once

#include <Arduino.h>
#include <ArduinoJson.h>

namespace commands {
// Run one command. Fills resp with {"ok": bool, "msg": "..."} plus any data.
bool run(JsonVariantConst req, JsonObject resp);
// Full status snapshot (pushed over /ws and served at /api/status).
void statusJson(JsonObject o);

// The web server runs in another FreeRTOS task: everything that touches rig
// state takes this (recursive) lock.
void initLock();
void lock();
void unlock();
struct Guard {
  Guard() { lock(); }
  ~Guard() { unlock(); }
};
}  // namespace commands
