// ScanRig firmware: 2-axis photogrammetry rig (ESP32 + 2x TMC2209).
// See docs/firmware.md.
#include <Arduino.h>

#include "cli.h"
#include "commands.h"
#include "config.h"
#include "motion.h"
#include "net.h"
#include "profiles.h"
#include "scan.h"
#include "settings.h"
#include "shutter.h"
#include "web.h"

namespace {

void onSettingChanged(const String& key) { motion::settingsChanged(key); }

void onOtaStart() {
  commands::Guard g;
  String m;
  scan::abort("OTA update", m);
  motion::estop("OTA update");
}

// LED: fast blink = E-stop, solid = phone connected, slow blink = waiting.
void ledLoop() {
  uint32_t t = millis();
  bool on;
  if (motion::estopped()) on = (t / 100) % 2;
  else if (scan::active()) on = (t / 250) % 2;
  else if (shutter::connected()) on = true;
  else on = (t / 1000) % 2;
  digitalWrite(pins::LED, on);
}

}  // namespace

void setup() {
  // Drivers off before anything else (the EN pull-ups do this at reset too).
  pinMode(pins::YAW_EN, OUTPUT);
  pinMode(pins::PITCH_EN, OUTPUT);
  digitalWrite(pins::YAW_EN, HIGH);
  digitalWrite(pins::PITCH_EN, HIGH);
  pinMode(pins::LED, OUTPUT);

  Serial.begin(115200);
  delay(50);
  Serial.printf("\n%s %s starting\n", FW_NAME, FW_VERSION);

  commands::initLock();
  settings::load();
  settings::onChange(onSettingChanged);
  profiles::begin();
  motion::begin();
  shutter::begin(FW_NAME);
  net::begin(onOtaStart);
  web::begin();
  Serial.println("ready: type 'help'");
}

void loop() {
  {
    commands::Guard g;
    motion::loop();
    shutter::loop();
    scan::loop();
    cli::loop();
  }
  net::loop();
  web::loop();
  ledLoop();
  delay(1);  // yield to the idle task (keeps the watchdog happy)
}
