#include "web.h"

#include <AsyncJson.h>
#include <ESPAsyncWebServer.h>

#include "commands.h"
#include "config.h"
#include "motion.h"
#include "profiles.h"
#include "settings.h"
#include "web_index.h"  // generated from web/index.html by tools/gen_web.py

namespace web {
namespace {

AsyncWebServer server(80);
AsyncWebSocket ws("/ws");
uint32_t g_lastPush = 0, g_lastCleanup = 0, g_lastCheck = 0;
String g_lastSig;
volatile bool g_force = false;  // set from the web task: push status now

void sendJson(AsyncWebServerRequest* r, JsonDocument& doc, int code = 200) {
  String out;
  serializeJson(doc, out);
  r->send(code, "application/json", out);
}

// Run a command and answer over HTTP.
void runAndSend(AsyncWebServerRequest* r, JsonVariantConst req) {
  JsonDocument resp;
  bool ok = commands::run(req, resp.to<JsonObject>());
  sendJson(r, resp, ok ? 200 : 400);
}

void runSimple(AsyncWebServerRequest* r, const char* cmd) {
  JsonDocument req;
  req["cmd"] = cmd;
  runAndSend(r, req.as<JsonVariantConst>());
}

void onWsEvent(AsyncWebSocket*, AsyncWebSocketClient* client, AwsEventType type, void* arg,
               uint8_t* data, size_t len) {
  if (type == WS_EVT_CONNECT) {
    g_force = true;  // push status to the newcomer
    return;
  }
  if (type != WS_EVT_DATA) return;
  AwsFrameInfo* info = (AwsFrameInfo*)arg;
  // commands are small: accept single, complete text frames only
  if (!info->final || info->index != 0 || info->len != len || info->opcode != WS_TEXT) return;
  JsonDocument req;
  if (deserializeJson(req, (const char*)data, len)) {
    client->text("{\"type\":\"result\",\"ok\":false,\"msg\":\"bad JSON\"}");
    return;
  }
  JsonDocument resp;
  JsonObject o = resp.to<JsonObject>();
  o["type"] = "result";
  if (!req["id"].isNull()) o["id"] = req["id"];
  commands::run(req.as<JsonVariantConst>(), o);
  String out;
  serializeJson(resp, out);
  client->text(out);
  g_force = true;  // state probably changed: push status soon
}

}  // namespace

void begin() {
  ws.onEvent(onWsEvent);
  server.addHandler(&ws);

  server.on("/", HTTP_GET, [](AsyncWebServerRequest* r) {
    AsyncWebServerResponse* res = r->beginResponse(200, "text/html", WEB_INDEX_GZ, WEB_INDEX_GZ_LEN);
    res->addHeader("Content-Encoding", "gzip");
    res->addHeader("Cache-Control", "no-cache");
    r->send(res);
  });

  server.on("/api/status", HTTP_GET, [](AsyncWebServerRequest* r) {
    JsonDocument doc;
    commands::statusJson(doc.to<JsonObject>());
    sendJson(r, doc);
  });
  server.on("/api/settings", HTTP_GET, [](AsyncWebServerRequest* r) { runSimple(r, "get_settings"); });
  server.on("/api/profiles", HTTP_GET, [](AsyncWebServerRequest* r) { runSimple(r, "get_profiles"); });
  server.on("/api/drivers", HTTP_GET, [](AsyncWebServerRequest* r) { runSimple(r, "drivers"); });
  server.on("/api/estop", HTTP_POST, [](AsyncWebServerRequest* r) { runSimple(r, "estop"); });
  server.on("/api/profiles", HTTP_DELETE, [](AsyncWebServerRequest* r) {
    JsonDocument req;
    req["cmd"] = "profile_delete";
    req["name"] = r->hasParam("name") ? r->getParam("name")->value() : String();
    runAndSend(r, req.as<JsonVariantConst>());
  });

  // POST /api/cmd {"cmd": "...", ...}: any command (same as the WebSocket)
  auto* cmdH = new AsyncCallbackJsonWebHandler("/api/cmd", [](AsyncWebServerRequest* r, JsonVariant& j) {
    runAndSend(r, j);
  });
  cmdH->setMethod(HTTP_POST);
  server.addHandler(cmdH);

  // POST /api/settings {"yaw_ma": 700, ...}
  auto* setH = new AsyncCallbackJsonWebHandler("/api/settings", [](AsyncWebServerRequest* r, JsonVariant& j) {
    JsonDocument req;
    req["cmd"] = "set";
    req["values"] = j;
    runAndSend(r, req.as<JsonVariantConst>());
  });
  setH->setMethod(HTTP_POST);
  server.addHandler(setH);

  // POST /api/profiles/default {"name": "..."}  (registered before /api/profiles)
  auto* defH = new AsyncCallbackJsonWebHandler("/api/profiles/default", [](AsyncWebServerRequest* r, JsonVariant& j) {
    JsonDocument req;
    req["cmd"] = "profile_default";
    req["name"] = j["name"];
    runAndSend(r, req.as<JsonVariantConst>());
  });
  defH->setMethod(HTTP_POST);
  server.addHandler(defH);

  // POST /api/profiles {profile}: create or replace by name
  auto* profH = new AsyncCallbackJsonWebHandler("/api/profiles", [](AsyncWebServerRequest* r, JsonVariant& j) {
    JsonDocument req;
    req["cmd"] = "profile_save";
    req["profile"] = j;
    runAndSend(r, req.as<JsonVariantConst>());
  });
  profH->setMethod(HTTP_POST);
  server.addHandler(profH);

  server.onNotFound([](AsyncWebServerRequest* r) {
    if (r->method() == HTTP_OPTIONS) r->send(204);
    else r->send(404, "text/plain", "not found");
  });
  DefaultHeaders::Instance().addHeader("Access-Control-Allow-Origin", "*");
  DefaultHeaders::Instance().addHeader("Access-Control-Allow-Headers", "Content-Type");
  DefaultHeaders::Instance().addHeader("Access-Control-Allow-Methods", "GET, POST, DELETE");
  server.begin();
}

void loop() {
  uint32_t now = millis();
  if (now - g_lastCleanup > 1000) {
    g_lastCleanup = now;
    ws.cleanupClients(3);
  }
  if (ws.count() == 0) return;
  // Signature of the slow-changing fields: push at once when it changes,
  // otherwise every STATUS_PERIOD_MS.
  if (now - g_lastCheck < 50 && !g_force) return;
  g_lastCheck = now;
  bool due = now - g_lastPush >= STATUS_PERIOD_MS || g_force;
  g_force = false;
  JsonDocument doc;
  JsonObject o = doc.to<JsonObject>();
  o["type"] = "status";
  commands::statusJson(o);
  String sig = String((const char*)o["state"]) + (o["estop"] ? "E" : "") + (o["homed"] ? "H" : "") +
               (o["ble"]["connected"] ? "B" : "") + (o["moving"] ? "M" : "") +
               (const char*)o["error"] + (const char*)o["scan"]["reason"] +
               (int)o["scan"]["shots"];
  if (!due && sig == g_lastSig) return;
  if (!ws.availableForWriteAll()) return;  // slow client: skip this frame
  g_lastSig = sig;
  g_lastPush = now;
  String out;
  serializeJson(doc, out);
  ws.textAll(out);
}

}  // namespace web
