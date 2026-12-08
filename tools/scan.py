#!/usr/bin/env python3
"""PC-run scan: drives the rig over Wi-Fi and a Pixel over (wireless) ADB.

For every stop of a profile: move the rig, wait for it to stop and settle,
press the shutter over ADB, wait until the photo has actually been written,
then move on. Each photo's yaw and pitch go in poses.csv, and at the end the
photos are copied into scans/<name>/images/ with the pose in the filename.
An interrupted scan carries on with --resume. The rig's Bluetooth shutter is
not needed (it stays as the fallback for a phone without ADB).

  python tools/scan.py setup  --phone 192.168.0.50:37123 [--app opencamera|pixel]
  python tools/scan.py run    --phone 192.168.0.50:37123 --name wing01 [--profile standard]
  python tools/scan.py run    --phone ... --name wing01 --resume
  python tools/scan.py pull   --phone ... --name wing01      # copy the photos again

  --rig http://scanrig.local    the rig (default), or http://localhost:8080 for tools/sim_ui.py
  --fake-phone                  no phone: pretend photos (for testing with the simulator)

Standard library only, plus adb (Android platform-tools) on the PATH or in the
Android SDK folder. The phone's screen can be dead: run `scrcpy` on the PC to see
and set up the camera app.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCANS = ROOT / "scans"

APPS = {
    # folder the app saves to, how to start it in photo mode
    "pixel": {"dir": "/sdcard/DCIM/Camera",
              "start": ["am", "start", "-a", "android.media.action.STILL_IMAGE_CAMERA"],
              "note": "Pixel Camera: Settings > Gestures > Volume key action > Shutter"},
    "opencamera": {"dir": "/sdcard/DCIM/OpenCamera",
                   "start": ["am", "start", "-n", "net.sourceforge.opencamera/.MainActivity"],
                   "note": "Open Camera: Settings > More camera controls > Volume keys > Take photo; "
                           "lock exposure, ISO, focus and white balance before the scan"},
}
PHOTO_EXT = (".jpg", ".jpeg", ".dng")


# ------------------------------------------------------------------ rig
class Rig:
    def __init__(self, url: str, timeout: float = 5.0):
        self.url = url.rstrip("/")
        self.timeout = timeout

    def _req(self, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.url + path, data=data, method="POST" if data else "GET",
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read().decode() or "{}")

    def status(self) -> dict:
        s = self._req("/api/status")
        return s.get("status", s)

    def cmd(self, **kw) -> dict:
        r = self._req("/api/cmd", kw)
        if r.get("ok") is False:
            raise RuntimeError(f"rig refused {kw}: {r.get('msg') or r}")
        return r

    def profiles(self) -> tuple[list, str | None]:
        """(profiles, default name). The reply is {"profiles": {"default": .., "profiles": [..]}}."""
        r = self._req("/api/profiles")
        inner = r.get("profiles", r)
        if isinstance(inner, dict):
            return inner.get("profiles", []), inner.get("default")
        return (inner if isinstance(inner, list) else []), None

    def wait_idle(self, timeout=120.0, tol=0.05) -> dict:
        t0 = time.time()
        while True:
            s = self.status()
            if s.get("estop"):
                raise RuntimeError(f"rig E-stop: {s.get('estop_reason')}")
            done = not s.get("moving") and not s.get("homing")
            if done and abs(float(s["yaw"]) - float(s["yaw_target"])) <= tol \
                    and abs(float(s["pitch"]) - float(s["pitch_target"])) <= tol:
                return s
            if time.time() - t0 > timeout:
                raise RuntimeError("rig didn't reach its target in time")
            time.sleep(0.1)

    def ensure_homed(self):
        s = self.status()
        if s.get("estop"):
            raise RuntimeError("rig is in E-stop: clear it (and check why) first")
        if not s.get("homed"):
            print("homing the tilt axis ...")
            self.cmd(cmd="home")
            t0 = time.time()
            while not self.status().get("homed"):
                if time.time() - t0 > 180:
                    raise RuntimeError("homing didn't finish")
                time.sleep(0.3)
            self.wait_idle()

    def goto(self, yaw, pitch):
        self.cmd(cmd="goto", yaw=round(yaw, 3), pitch=round(pitch, 3))


# ------------------------------------------------------------------ phone
def find_adb() -> str:
    for c in (os.environ.get("ADB"), shutil.which("adb"),
              str(Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk" / "platform-tools" / "adb.exe")):
        if c and Path(c).exists():
            return c
    raise SystemExit("adb not found: install Android platform-tools (or set ADB)")


class Phone:
    def __init__(self, serial: str, app: str, key: str = "KEYCODE_VOLUME_UP", timeout: float = 10.0):
        self.adb = find_adb()
        self.serial, self.app, self.key, self.timeout = serial, APPS[app], key, timeout

    def run(self, *args, check=True) -> str:
        r = subprocess.run([self.adb, "-s", self.serial, *args], capture_output=True, text=True, timeout=60)
        if check and r.returncode:
            raise RuntimeError(f"adb {' '.join(args)}: {r.stderr.strip() or r.stdout.strip()}")
        return r.stdout

    def connect(self):
        if ":" in self.serial:
            out = subprocess.run([self.adb, "connect", self.serial], capture_output=True, text=True, timeout=20).stdout
            if "connected" not in out:
                raise RuntimeError(f"adb connect {self.serial}: {out.strip()}")
        model = self.run("shell", "getprop", "ro.product.model").strip()
        print(f"phone: {model} ({self.serial})")

    def setup(self):
        self.connect()
        self.run("shell", "svc", "power", "stayon", "true")              # awake while powered
        self.run("shell", "settings", "put", "system", "screen_off_timeout", "1800000")
        self.run("shell", *self.app["start"])
        print("camera started. " + self.app["note"])

    def listing(self) -> dict:
        out = self.run("shell", "ls", "-l", self.app["dir"], check=False)
        files = {}
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 7 and parts[-1].lower().endswith(PHOTO_EXT) and not parts[-1].startswith("."):
                try:
                    files[parts[-1]] = int(parts[4])
                except ValueError:
                    pass
        return files

    def shoot(self) -> str:
        """Press the shutter and return the new photo's name once its size has
        stopped changing (the Pixel writes a .pending file first)."""
        before = self.listing()
        self.run("shell", "input", "keyevent", self.key)
        t0, last = time.time(), None
        while time.time() - t0 < self.timeout:
            time.sleep(0.25)
            now = self.listing()
            new = {k: v for k, v in now.items() if k not in before}
            if new:
                name = max(new)                      # newest name sorts last (PXL_date_time / IMG_date_time)
                if last == (name, new[name]) and new[name] > 0:
                    return name
                last = (name, new[name])
        raise TimeoutError("no new photo appeared")

    def pull(self, name: str, dest: Path):
        self.run("pull", f"{self.app['dir']}/{name}", str(dest))


class FakePhone:
    """Stands in for the phone when testing against the simulator."""
    def __init__(self, *a, **k):
        self.n = 0

    def connect(self):
        print("phone: fake")

    def setup(self):
        self.connect()

    def shoot(self) -> str:
        self.n += 1
        time.sleep(0.01)
        return f"FAKE_{self.n:04d}.jpg"

    def pull(self, name: str, dest: Path):
        dest.write_bytes(b"\xff\xd8fake\xff\xd9")


# ------------------------------------------------------------------ plan (same as the firmware's)
def plan_stops(p: dict) -> list[tuple[float, float, int, int]]:
    n = max(1, round(360 / p["yaw_step"]))
    step = 360 / n
    out, yaw = [], 0.0
    serp = p.get("serpentine", True)
    for r, pitch in enumerate(p["rings"]):
        back = serp and r % 2 == 1
        if r > 0 and not serp:
            yaw += step
        for i in range(n):
            if i > 0:
                yaw += -step if back else step
            out.append((float(pitch), yaw, r, i))
    return out


# ------------------------------------------------------------------ scan
def scan_dir(name: str) -> Path:
    d = SCANS / name
    (d / "images").mkdir(parents=True, exist_ok=True)
    return d


def save_state(d: Path, st: dict):
    tmp = d / "scan.json.tmp"
    tmp.write_text(json.dumps(st, indent=1), encoding="utf-8")
    tmp.replace(d / "scan.json")


def write_csv(d: Path, st: dict):
    with open(d / "poses.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["index", "file", "phone_file", "ring", "stop", "shot", "yaw_deg", "pitch_deg", "time"])
        for row in st["shots"]:
            w.writerow([row["index"], row.get("file", ""), row["phone_file"], row["ring"], row["stop"], row["shot"],
                        row["yaw"], row["pitch"], row["time"]])


def local_name(row) -> str:
    ext = os.path.splitext(row["phone_file"])[1].lower() or ".jpg"
    return f"{row['index']:04d}_r{row['ring']}_y{row['yaw'] % 360:06.2f}_p{row['pitch']:+06.2f}{ext}"


def pull_all(phone, d: Path, st: dict):
    n = 0
    for row in st["shots"]:
        dest = d / "images" / local_name(row)
        if not dest.exists():
            phone.pull(row["phone_file"], dest)
            n += 1
        row["file"] = f"images/{dest.name}"
    save_state(d, st)
    write_csv(d, st)
    print(f"copied {n} photos to {d / 'images'}")


def run_scan(rig: Rig, phone, name: str, profile: str | None, resume: bool, time_scale: float = 1.0,
             park: bool = True) -> Path:
    d = scan_dir(name)
    state_file = d / "scan.json"
    if resume and state_file.exists():
        st = json.loads(state_file.read_text(encoding="utf-8"))
        print(f"resuming {name}: {len(st['shots'])} photos already taken")
    else:
        if state_file.exists() and not resume:
            raise SystemExit(f"{d} already has a scan: use --resume or another --name")
        profs, default = rig.profiles()
        want = profile or default or "standard"
        p = next((x for x in profs if x.get("name") == want), None)
        if not p:
            raise SystemExit(f"no profile '{want}' on the rig: {[x.get('name') for x in profs]}")
        st = {"name": name, "profile": p, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "shots": []}
        save_state(d, st)
    p = st["profile"]
    stops = plan_stops(p)
    shots_per = int(p.get("shots", 1))
    done = {(s["ring"], s["stop"], s["shot"]) for s in st["shots"]}
    total = len(stops) * shots_per
    phone.connect()
    rig.ensure_homed()
    t0 = time.time()
    try:
        for k, (pitch, yaw, ring, stop) in enumerate(stops):
            if all((ring, stop, j) in done for j in range(shots_per)):
                continue
            rig.goto(yaw, pitch)
            s = rig.wait_idle()
            time.sleep(p.get("settle_ms", 500) / 1000.0 / time_scale)
            for j in range(shots_per):
                if (ring, stop, j) in done:
                    continue
                try:
                    f = phone.shoot()
                except TimeoutError:
                    print("  no photo: trying once more")
                    f = phone.shoot()
                row = {"index": len(st["shots"]) + 1, "phone_file": f, "ring": ring, "stop": stop, "shot": j,
                       "yaw": round(float(s["yaw"]), 3), "pitch": round(float(s["pitch"]), 3),
                       "time": time.strftime("%H:%M:%S")}
                st["shots"].append(row)
                save_state(d, st)
                n = len(st["shots"])
                el = time.time() - t0
                print(f"  {n}/{total}  ring {ring + 1} stop {stop + 1}  yaw {row['yaw']:7.2f}  pitch {row['pitch']:6.2f}  {f}"
                      f"  ({el / max(1, k + 1) * (len(stops) - k - 1) / 60:.0f} min left)")
    except KeyboardInterrupt:
        print("\nstopped: rig halted, carry on with --resume")
        try:
            rig.cmd(cmd="halt")
        except Exception:
            pass
        raise SystemExit(1)
    st["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save_state(d, st)
    if park:
        try:
            rig.goto(0, 0)
        except Exception:
            pass
    pull_all(phone, d, st)
    return d


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("action", choices=["setup", "run", "pull"])
    ap.add_argument("--rig", default="http://scanrig.local")
    ap.add_argument("--phone", help="adb serial, e.g. 192.168.0.50:37123 (wireless) or the USB serial")
    ap.add_argument("--app", choices=sorted(APPS), default="opencamera")
    ap.add_argument("--key", default="KEYCODE_VOLUME_UP", help="key that fires the shutter (KEYCODE_CAMERA also works in some apps)")
    ap.add_argument("--name", help="scan name: folder scans/<name>")
    ap.add_argument("--profile", help="rig profile (default: the rig's default)")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--fake-phone", action="store_true")
    ap.add_argument("--time-scale", type=float, default=1.0, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    phone = FakePhone() if a.fake_phone else Phone(a.phone, a.app, a.key) if a.phone else None
    if phone is None:
        ap.error("--phone is needed (or --fake-phone)")
    if a.action == "setup":
        phone.setup()
        return 0
    if not a.name:
        ap.error("--name is needed")
    if a.action == "pull":
        d = scan_dir(a.name)
        pull_all(phone, d, json.loads((d / "scan.json").read_text(encoding="utf-8")))
        return 0
    d = run_scan(Rig(a.rig), phone, a.name, a.profile, a.resume, a.time_scale)
    print(f"done: {d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
