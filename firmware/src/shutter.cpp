#include "shutter.h"

#include <NimBLEDevice.h>
#include <NimBLEHIDDevice.h>

#include "settings.h"

namespace shutter {
namespace {

// Report map: a boot-style keyboard (ID 1) plus a consumer-control report
// (ID 2) with Volume Up / Volume Down. Android treats the device as a
// keyboard, which it accepts readily; only the consumer report is used.
const uint8_t kReportMap[] = {
    0x05, 0x01,  // Usage Page (Generic Desktop)
    0x09, 0x06,  // Usage (Keyboard)
    0xA1, 0x01,  // Collection (Application)
    0x85, 0x01,  //   Report ID (1)
    0x05, 0x07,  //   Usage Page (Key Codes)
    0x19, 0xE0, 0x29, 0xE7, 0x15, 0x00, 0x25, 0x01,
    0x75, 0x01, 0x95, 0x08, 0x81, 0x02,  //   modifiers: 8 bits
    0x95, 0x01, 0x75, 0x08, 0x81, 0x01,  //   reserved byte
    0x95, 0x06, 0x75, 0x08, 0x15, 0x00, 0x25, 0x65,
    0x05, 0x07, 0x19, 0x00, 0x29, 0x65, 0x81, 0x00,  //   6 key codes
    0xC0,        // End Collection
    0x05, 0x0C,  // Usage Page (Consumer)
    0x09, 0x01,  // Usage (Consumer Control)
    0xA1, 0x01,  // Collection (Application)
    0x85, 0x02,  //   Report ID (2)
    0x15, 0x00, 0x25, 0x01, 0x75, 0x01, 0x95, 0x02,
    0x09, 0xE9,  //   Usage (Volume Increment)  bit 0
    0x09, 0xEA,  //   Usage (Volume Decrement)  bit 1
    0x81, 0x02,  //   Input (Data, Var, Abs)
    0x95, 0x06, 0x81, 0x03,  //   padding to a byte
    0xC0,        // End Collection
};

NimBLEServer* server = nullptr;
NimBLEHIDDevice* hid = nullptr;
NimBLECharacteristic* consumerIn = nullptr;
volatile bool g_linked = false;
String g_peer;
uint32_t g_shots = 0;

enum class Ph : uint8_t { Idle, Pressed, Gap };
Ph g_ph = Ph::Idle;
uint32_t g_t = 0;

class ServerCb : public NimBLEServerCallbacks {
  void onConnect(NimBLEServer* s, ble_gap_conn_desc* desc) override {
    g_linked = true;
    g_peer = NimBLEAddress(desc->peer_ota_addr).toString().c_str();
    // ask for a short connection interval so key presses arrive promptly
    s->updateConnParams(desc->conn_handle, 6, 12, 0, 400);
  }
  void onDisconnect(NimBLEServer*) override {
    g_linked = false;
    g_peer = "";
    NimBLEDevice::startAdvertising();
  }
};

void send(uint8_t bits) {
  uint8_t v = bits;
  consumerIn->setValue(&v, 1);
  consumerIn->notify();
}

}  // namespace

void begin(const char* name) {
  NimBLEDevice::init(name);
  NimBLEDevice::setPower(ESP_PWR_LVL_P9);
  // Just-works bonding with secure connections: the phone pairs without a PIN
  // and remembers the rig.
  NimBLEDevice::setSecurityAuth(true, false, true);
  NimBLEDevice::setSecurityIOCap(BLE_HS_IO_NO_INPUT_OUTPUT);

  server = NimBLEDevice::createServer();
  server->setCallbacks(new ServerCb());
  hid = new NimBLEHIDDevice(server);
  hid->inputReport(1);  // keyboard report: never sent, but declared
  consumerIn = hid->inputReport(2);
  hid->manufacturer()->setValue("ScanRig");
  hid->pnp(0x02, 0x05AC, 0x820A, 0x0210);
  hid->hidInfo(0x00, 0x01);
  hid->reportMap((uint8_t*)kReportMap, sizeof(kReportMap));
  hid->startServices();
  hid->setBatteryLevel(100);

  NimBLEAdvertising* adv = NimBLEDevice::getAdvertising();
  adv->setAppearance(0x03C1);  // HID keyboard
  adv->addServiceUUID(hid->hidService()->getUUID());
  adv->setScanResponse(true);
  adv->start();
}

void loop() {
  switch (g_ph) {
    case Ph::Pressed:
      if (millis() - g_t >= (uint32_t)cfg.shutterPressMs) {
        if (g_linked) send(0x00);
        g_ph = Ph::Gap;
        g_t = millis();
      }
      break;
    case Ph::Gap:  // short lock-out so presses never merge
      if (millis() - g_t >= 40) g_ph = Ph::Idle;
      break;
    default:
      break;
  }
}

bool linked() { return g_linked; }
bool connected() { return g_linked && consumerIn && consumerIn->getSubscribedCount() > 0; }
bool busy() { return g_ph != Ph::Idle; }
uint32_t shots() { return g_shots; }
const String& peer() { return g_peer; }

bool fire(String& msg) {
  if (!connected()) {
    msg = g_linked ? "phone connected but not subscribed yet (pairing?)" : "no phone connected";
    return false;
  }
  if (busy()) {
    msg = "shutter busy";
    return false;
  }
  send(0x01);  // Volume Up down
  g_ph = Ph::Pressed;
  g_t = millis();
  g_shots++;
  msg = "click";
  return true;
}

}  // namespace shutter
