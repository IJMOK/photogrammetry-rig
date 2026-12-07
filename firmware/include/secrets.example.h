// Copy this file to secrets.h (gitignored) and fill in your values.
#pragma once

#define WIFI_SSID     "your-ssid"
#define WIFI_PASSWORD "your-wifi-password"

// Password for ArduinoOTA uploads (pio run -t upload --upload-port scanrig.local)
#define OTA_PASSWORD  "change-me"

// Access-point fallback when the Wi-Fi above can't be joined
#define AP_SSID       "ScanRig-Setup"
#define AP_PASSWORD   "scanrig123"   // min 8 chars
