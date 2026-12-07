// BLE HID shutter: the rig pairs with the phone as a keyboard called
// "ScanRig" and presses Volume Up (consumer usage 0xE9). The Pixel Camera app
// takes a photo on a volume key press.
#pragma once

#include <Arduino.h>

namespace shutter {
void begin(const char* name);
void loop();
bool connected();      // a phone is connected and subscribed to key reports
bool linked();         // a BLE link exists (may not be subscribed yet)
bool busy();           // a press/release is in progress
uint32_t shots();      // presses sent since boot
const String& peer();  // address of the connected phone
// Start one press. Returns false if not connected or busy.
bool fire(String& msg);
}  // namespace shutter
