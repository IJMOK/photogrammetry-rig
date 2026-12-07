# PlatformIO extra script for env:ota: pass the OTA password to espota.
# Order: SCANRIG_OTA_PASSWORD environment variable, else OTA_PASSWORD from
# include/secrets.h. Nothing secret is written to platformio.ini.
import os
import re

Import("env")  # noqa: F821  (provided by PlatformIO/SCons)

flags = env.get("UPLOAD_FLAGS", [])
if not any(str(f).startswith("--auth") for f in flags):
    pw = os.environ.get("SCANRIG_OTA_PASSWORD")
    if not pw:
        path = os.path.join(env.subst("$PROJECT_DIR"), "include", "secrets.h")
        if os.path.exists(path):
            with open(path, encoding="utf-8", errors="replace") as f:
                m = re.search(r'#define\s+OTA_PASSWORD\s+"([^"]*)"', f.read())
            if m:
                pw = m.group(1)
    if pw:
        env.Append(UPLOAD_FLAGS=["--auth=" + pw])
    else:
        print("ota_auth: no OTA password (create include/secrets.h)")
