// Wi-Fi (station, with an access-point fallback), mDNS and ArduinoOTA.
#pragma once

#include <Arduino.h>
#include <ArduinoJson.h>

namespace net {
// onOtaStart is called when an OTA upload begins (stop the motors).
void begin(void (*onOtaStart)());
void loop();
void toJson(JsonObject o);
void requestReboot();
}  // namespace net
