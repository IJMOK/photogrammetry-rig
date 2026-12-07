#include "net.h"

#include <ArduinoOTA.h>
#include <ESPmDNS.h>
#include <WiFi.h>

#include "config.h"

// secrets.h is gitignored; a fresh clone builds with the example values
// (which go straight to the access point).
#if __has_include("secrets.h")
#include "secrets.h"
#else
#include "secrets.example.h"
#define SCANRIG_EXAMPLE_SECRETS 1
#endif

namespace net {
namespace {

enum class Mode : uint8_t { Connecting, Sta, Ap };
Mode g_mode = Mode::Connecting;
uint32_t g_start = 0;
bool g_otaUp = false;
bool g_reboot = false;
uint32_t g_rebootAt = 0;
void (*g_onOta)() = nullptr;

bool exampleCreds() {
#ifdef SCANRIG_EXAMPLE_SECRETS
  return true;
#else
  return String(WIFI_SSID) == "your-ssid" || String(WIFI_SSID).isEmpty();
#endif
}

void startServices() {
  ArduinoOTA.setHostname(HOSTNAME);
  ArduinoOTA.setPassword(OTA_PASSWORD);
  ArduinoOTA.onStart([]() {
    if (g_onOta) g_onOta();
    Serial.println("OTA: start");
  });
  ArduinoOTA.onEnd([]() { Serial.println("OTA: done, rebooting"); });
  ArduinoOTA.onError([](ota_error_t e) { Serial.printf("OTA: error %u\n", e); });
  ArduinoOTA.begin();  // also starts mDNS as scanrig.local
  MDNS.addService("http", "tcp", 80);
  g_otaUp = true;
}

void startAp() {
  WiFi.disconnect(true);
  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID, AP_PASSWORD);
  g_mode = Mode::Ap;
  Serial.printf("Wi-Fi: AP '%s' at %s\n", AP_SSID, WiFi.softAPIP().toString().c_str());
  startServices();
}

}  // namespace

void begin(void (*onOtaStart)()) {
  g_onOta = onOtaStart;
  WiFi.persistent(false);
  WiFi.setHostname(HOSTNAME);
  if (exampleCreds()) {
    Serial.println("Wi-Fi: no secrets.h credentials, starting the access point");
    startAp();
    return;
  }
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(true);  // modem sleep is required with BLE running
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  g_start = millis();
  g_mode = Mode::Connecting;
  Serial.printf("Wi-Fi: joining '%s'\n", WIFI_SSID);
}

void loop() {
  if (g_mode == Mode::Connecting) {
    if (WiFi.status() == WL_CONNECTED) {
      g_mode = Mode::Sta;
      Serial.printf("Wi-Fi: connected, http://%s.local/ or http://%s/\n", HOSTNAME,
                    WiFi.localIP().toString().c_str());
      startServices();
    } else if (millis() - g_start > WIFI_STA_TIMEOUT_MS) {
      Serial.println("Wi-Fi: could not join, falling back to the access point");
      startAp();
    }
  }
  if (g_otaUp) ArduinoOTA.handle();
  if (g_reboot && millis() > g_rebootAt) ESP.restart();
}

void toJson(JsonObject o) {
  static const char* names[] = {"connecting", "sta", "ap"};
  o["mode"] = names[(int)g_mode];
  if (g_mode == Mode::Ap) {
    o["ssid"] = AP_SSID;
    o["ip"] = WiFi.softAPIP().toString();
    o["clients"] = WiFi.softAPgetStationNum();
  } else {
    o["ssid"] = WIFI_SSID;
    o["ip"] = WiFi.localIP().toString();
    o["rssi"] = WiFi.status() == WL_CONNECTED ? WiFi.RSSI() : 0;
    o["connected"] = WiFi.status() == WL_CONNECTED;
  }
  o["host"] = HOSTNAME ".local";
}

void requestReboot() {
  g_reboot = true;
  g_rebootAt = millis() + 500;
}

}  // namespace net
