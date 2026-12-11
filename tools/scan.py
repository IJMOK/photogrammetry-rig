#!/usr/bin/env python3
"""PC-run scan: drives the rig over Wi-Fi and a phone over (wireless) ADB.

For every stop of a profile: move the rig, wait for it to stop and settle,
press the shutter over ADB, wait until the photo has actually been written,
then move on. Each photo's yaw and pitch go in poses.csv and manifest.json, and
at the end the photos are copied into scans/<name>/images/ with the pose in the
filename. An interrupted scan carries on with --resume. The rig's Bluetooth
shutter is not needed (it stays as the fallback for a phone without ADB).

  python tools/scan.py doctor    --phone 192.168.0.50:37123          # ready to scan?
  python tools/scan.py plan      --size 76x31x5 [--upload]           # rings, yaw step, distance, profile
  python tools/scan.py aim       --phone ... [--distance 180]        # pitch 0 / yaw 0 + centring preview
  python tools/scan.py calibrate --phone ... [home level yaw lock shot]
  python tools/scan.py setup     --phone 192.168.0.50:37123 [--app opencamera|pixel]
  python tools/scan.py run       --phone ... --name wing01 [--profile standard] [--check]
  python tools/scan.py run       --phone ... --name wing01 --resume
  python tools/scan.py pull      --phone ... --name wing01           # copy the photos again
  python tools/scan.py check     scans/wing01                        # per-photo checks -> check.json

  --rig http://scanrig.local    the rig (default), or http://localhost:8080 for tools/sim_ui.py
  --host 192.168.0.NN           same, as a bare host name or IP
  --fake-phone                  no phone: pretend photos (for testing with the simulator)
  --yes                         don't ask: confirm moves, skip the questions only a person can answer

Standard library only, plus adb (Android platform-tools) on the PATH or in the
Android SDK folder. Pillow (and numpy) are used when installed, for the image
checks and the aim overlay; without them those checks are reduced. The phone's
screen can be dead: run `scrcpy` on the PC to see and set up the camera app.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, namedtuple
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCANS = ROOT / "scans"
PHONES = ROOT / "cad" / "phones"
PARAMS = ROOT / "cad" / "params.csv"

APPS = {
    # folder the app saves to, how to start it in photo mode
    "pixel": {"dir": "/sdcard/DCIM/Camera", "package": "com.google.android.GoogleCamera",
              "start": ["am", "start", "-a", "android.media.action.STILL_IMAGE_CAMERA"],
              "note": "Pixel Camera: Settings > Gestures > Volume key action > Shutter",
              "lock": ["Photo mode, 1x, flash off, Night Sight / Top Shot / Ultra HDR off.",
                       "Tap the object to focus, then long-press it to lock focus and exposure (AE/AF lock).",
                       "Pull the exposure slider down a little so the brightest paint isn't clipped.",
                       "Fix white balance with the slider if your version shows it.",
                       "The lock can drop after a while or when the app restarts: re-lock before each pass."]},
    "opencamera": {"dir": "/sdcard/DCIM/OpenCamera", "package": "net.sourceforge.opencamera",
                   "start": ["am", "start", "-n", "net.sourceforge.opencamera/.MainActivity"],
                   "note": "Open Camera: Settings > More camera controls > Volume keys > Take photo; "
                           "lock exposure, ISO, focus and white balance before the scan",
                   "lock": ["Settings > Camera API: Camera2 (needed for manual controls).",
                            "Settings > Photo settings: JPEG quality 100 %, DRO and HDR off, stabilisation off.",
                            "Exposure icon: set ISO manual (lowest that gives a clean exposure) and a fixed shutter speed.",
                            "White balance: a fixed preset (daylight for 5600 K panels), not auto.",
                            "Focus: tap the object's middle, then long-press the focus icon or pick 'Locked' focus mode.",
                            "Zoom 1x (main lens); Settings > On screen GUI > Grid: crosshair, to centre the object."]},
}
PHOTO_EXT = (".jpg", ".jpeg", ".dng")

MIN_FW = "0.3.0"                 # yaw homing, all_homed, ring_steps, release, level_here
SHUTTER_PRESS_MS = 120           # rigcore kShutterPressMs: fixed time per shot for the key press
MAX_RINGS = 12                   # rigcore kMaxRings
PROFILE_DEFAULTS = {             # rigcore Profile defaults (the built-in "standard")
    "name": "standard", "rings": [-30.0, 0.0, 30.0, 60.0], "yaw_step": 10.0, "settle_ms": 500,
    "post_shot_ms": 1500, "shots": 1, "serpentine": True, "yaw_speed": 30.0, "yaw_accel": 60.0,
    "pitch_speed": 15.0, "pitch_accel": 30.0}
PITCH_LIMITS = (-45.0, 90.0)     # firmware settings pitch_min / pitch_max defaults
RAIL = (213.0, 349.0)            # cad/params.csv rail_min / rail_max: lens-to-object distance range
PHOTO_MB = 6.0                   # rough JPEG size, for the disk-space check

# Camera facts for phones whose profile doesn't carry measured values yet. Spec
# sheet numbers, not measured: `calibrate phone` (planned) should replace them.
CAMERA_SPECS = {
    "pixel 8a": {"dfov_deg": 80.0, "aspect": [4, 3], "f_number": 1.89, "sensor_diag_mm": 9.25,
                 "image_px": [4080, 3072],
                 "source": "spec sheet (main camera 80 deg, f/1.89, 1/1.73\"), not measured"},
}

PASS, WARN, FAIL, SKIP = "PASS", "WARN", "FAIL", "SKIP"
_RANK = {SKIP: 0, PASS: 0, WARN: 1, FAIL: 2}
Check = namedtuple("Check", "name level detail fix")


def worst(levels) -> str:
    levels = list(levels)
    return max(levels, key=lambda lv: _RANK[lv]) if levels else PASS


# ------------------------------------------------------------------ optional libraries
def _pil():
    try:
        from PIL import Image
        return Image
    except ImportError:
        return None


def _np():
    try:
        import numpy
        return numpy
    except ImportError:
        return None


# ------------------------------------------------------------------ prompts
def confirm(prompt: str, yes: bool, default: bool = False) -> bool:
    """Ask yes/no. --yes answers yes; with no terminal the answer is the default."""
    if yes:
        print(f"{prompt} [yes: --yes]")
        return True
    if not sys.stdin or not sys.stdin.isatty():
        print(f"{prompt} [{'yes' if default else 'no'}: not a terminal, use --yes]")
        return default
    ans = input(f"{prompt} [{'Y/n' if default else 'y/N'}] ").strip().lower()
    return default if not ans else ans.startswith("y")


def ask(prompt: str, yes: bool, default: str = "") -> str | None:
    """Free-text question. Returns None when nobody can answer (--yes or no terminal)."""
    if yes or not sys.stdin or not sys.stdin.isatty():
        return None
    return input(prompt).strip() or default


# ------------------------------------------------------------------ rig
class Rig:
    """The rig's REST API (firmware/src/web.cpp). `transport(method, path, body) -> dict`
    replaces the HTTP calls in tests."""

    def __init__(self, url: str, timeout: float = 5.0, transport=None):
        self.url = url.rstrip("/")
        self.timeout = timeout
        self.transport = transport

    def _req(self, path, body=None):
        if self.transport:
            return self.transport("POST" if body is not None else "GET", path, body)
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.url + path, data=data, method="POST" if data else "GET",
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return json.loads(r.read().decode() or "{}")
        except urllib.error.HTTPError as e:      # the firmware answers a refused command with 400 + JSON
            try:
                return json.loads(e.read().decode() or "{}")
            except ValueError:
                raise RuntimeError(f"rig: HTTP {e.code} on {path}") from None

    def status(self) -> dict:
        s = self._req("/api/status")
        return s.get("status", s)

    def cmd(self, **kw) -> dict:
        r = self._req("/api/cmd", kw)
        if r.get("ok") is False:
            raise RuntimeError(f"rig refused {kw}: {r.get('msg') or r}")
        return r

    def settings(self) -> dict:
        r = self._req("/api/settings")
        return r.get("settings", r)

    def profiles(self) -> tuple[list, str | None]:
        """(profiles, default name). The reply is {"profiles": {"default": .., "profiles": [..]}}."""
        r = self._req("/api/profiles")
        inner = r.get("profiles", r)
        if isinstance(inner, dict):
            return inner.get("profiles", []), inner.get("default")
        return (inner if isinstance(inner, list) else []), None

    def save_profile(self, p: dict, make_default: bool = False) -> str:
        r = self.cmd(cmd="profile_save", profile=p)
        if make_default:
            self.cmd(cmd="profile_default", name=p["name"])
        return r.get("msg", "saved")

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

    @staticmethod
    def is_homed(s: dict) -> bool:
        # all_homed (fw 0.2.0+) also needs yaw when a yaw sensor is fitted
        return bool(s.get("all_homed", s.get("homed")))

    def home(self, axis: str = "all", timeout: float = 180.0) -> dict:
        self.cmd(cmd="home", axis=axis)
        t0 = time.time()
        time.sleep(0.2)
        while True:
            s = self.status()
            if s.get("estop"):
                raise RuntimeError(f"rig E-stop while homing: {s.get('estop_reason')}")
            if not s.get("homing"):
                if axis == "all" and not self.is_homed(s) or axis == "pitch" and not s.get("homed") \
                        or axis == "yaw" and s.get("yaw_home") and not s.get("yaw_homed"):
                    raise RuntimeError(f"homing failed: {s.get('error') or 'not homed'}")
                return self.wait_idle()
            if time.time() - t0 > timeout:
                raise RuntimeError("homing didn't finish")
            time.sleep(0.3)

    def ensure_homed(self):
        s = self.status()
        if s.get("estop"):
            raise RuntimeError("rig is in E-stop: clear it (and check why) first")
        if not self.is_homed(s):
            print("homing ...")
            self.home("all")

    def goto(self, yaw=None, pitch=None):
        kw = {"cmd": "goto"}
        if yaw is not None:
            kw["yaw"] = round(yaw, 3)
        if pitch is not None:
            kw["pitch"] = round(pitch, 3)
        self.cmd(**kw)

    def jog(self, axis: str, deg: float):
        self.cmd(cmd="jog", axis=axis, deg=round(deg, 3))

    def stop(self):
        """Controlled stop (decelerate, cancel homing). The serial CLI calls it 'halt'."""
        self.cmd(cmd="stop")


def rig_url(a) -> str:
    if getattr(a, "host", None):
        return a.host if "://" in a.host else f"http://{a.host}"
    return a.rig


# ------------------------------------------------------------------ phone
def find_adb(required: bool = True) -> str | None:
    for c in (os.environ.get("ADB"), shutil.which("adb"),
              str(Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk" / "platform-tools" / "adb.exe")):
        if c and Path(c).exists():
            return c
    if required:
        raise SystemExit("adb not found: install Android platform-tools (or set ADB)")
    return None


class Phone:
    def __init__(self, serial: str, app: str, key: str = "KEYCODE_VOLUME_UP", timeout: float = 10.0,
                 adb: str | None = None, runner=None):
        self.adb = adb or find_adb()
        self.serial, self.app_name, self.app, self.key, self.timeout = serial, app, APPS[app], key, timeout
        self._run = runner or subprocess.run
        self.model = ""

    def run(self, *args, check=True) -> str:
        r = self._run([self.adb, "-s", self.serial, *args], capture_output=True, text=True, timeout=60)
        if check and r.returncode:
            raise RuntimeError(f"adb {' '.join(args)}: {r.stderr.strip() or r.stdout.strip()}")
        return r.stdout

    def run_bytes(self, *args) -> bytes:
        r = self._run([self.adb, "-s", self.serial, *args], capture_output=True, timeout=60)
        if r.returncode:
            raise RuntimeError(f"adb {' '.join(args)}: {r.stderr!r}")
        return r.stdout

    def connect(self):
        if ":" in self.serial:
            out = self._run([self.adb, "connect", self.serial], capture_output=True, text=True, timeout=20).stdout
            if "connected" not in out:
                raise RuntimeError(f"adb connect {self.serial}: {out.strip()}")
        self.model = self.run("shell", "getprop", "ro.product.model").strip()
        print(f"phone: {self.model} ({self.serial})")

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

    def screencap(self) -> bytes:
        return self.run_bytes("exec-out", "screencap", "-p")


class FakePhone:
    """Stands in for the phone when testing against the simulator."""
    serial, app_name, model = "fake", "opencamera", "fake"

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

    def screencap(self) -> bytes | None:
        return None


def make_phone(a, required=True):
    if getattr(a, "fake_phone", False):
        return FakePhone()
    if getattr(a, "phone", None):
        return Phone(a.phone, a.app, a.key)
    if required:
        raise SystemExit("--phone is needed (or --fake-phone)")
    return None


# ------------------------------------------------------------------ profiles and timing (same as rigcore)
def ring_step(p: dict, r: int) -> float:
    """Yaw step of ring r: ring_steps[r] if set and non-zero (fw 0.3.0+), else yaw_step."""
    rs = p.get("ring_steps") or []
    return float(rs[r]) if r < len(rs) and rs[r] else float(p["yaw_step"])


def stops_in_ring(p: dict, r: int) -> int:
    return max(1, round(360 / ring_step(p, r)))


def plan_stops(p: dict) -> list[tuple[float, float, int, int]]:
    out, yaw = [], 0.0
    serp = p.get("serpentine", True)
    for r, pitch in enumerate(p["rings"]):
        n = stops_in_ring(p, r)
        step = 360 / n
        back = serp and r % 2 == 1
        if r > 0 and not serp:
            yaw += step
        for i in range(n):
            if i > 0:
                yaw += -step if back else step
            out.append((float(pitch), yaw, r, i))
    return out


def total_shots(p: dict) -> int:
    return sum(stops_in_ring(p, r) for r in range(len(p["rings"]))) * int(p.get("shots", 1))


def move_time_s(dist: float, vmax: float, accel: float) -> float:
    """rigcore moveTimeS: trapezoidal (or triangular) move from rest to rest."""
    dist = abs(dist)
    if dist <= 0 or vmax <= 0 or accel <= 0:
        return 0.0
    if dist >= vmax * vmax / accel:
        return dist / vmax + vmax / accel
    return 2.0 * math.sqrt(dist / accel)


def estimate_seconds(p: dict, start=(0.0, 0.0)) -> float:
    """rigcore estimateSeconds from (pitch, yaw) = start. Pitch and yaw move together."""
    q = {**PROFILE_DEFAULTS, **p}
    per_stop = (q["settle_ms"] + q["shots"] * (SHUTTER_PRESS_MS + q["post_shot_ms"])) / 1000.0
    pitch, yaw = start
    t = 0.0
    for sp, sy, _, _ in plan_stops(q):
        t += max(move_time_s(sp - pitch, q["pitch_speed"], q["pitch_accel"]),
                 move_time_s(sy - yaw, q["yaw_speed"], q["yaw_accel"])) + per_stop
        pitch, yaw = sp, sy
    return t


_NAME_RE = re.compile(r"^[A-Za-z0-9 _-]{1,24}$")


def validate_profile(p: dict, limits=PITCH_LIMITS) -> list[str]:
    """rigcore validateProfile, so a profile is checked before it goes to the rig."""
    err = []
    if not isinstance(p.get("name"), str) or not _NAME_RE.match(p["name"]):
        err.append("name must be 1-24 characters: letters, digits, space, - and _")
    rings = p.get("rings") or []
    if not 1 <= len(rings) <= MAX_RINGS:
        err.append(f"need 1-{MAX_RINGS} rings")
    if any(not isinstance(r, (int, float)) or not limits[0] <= r <= limits[1] for r in rings):
        err.append(f"ring pitch outside the soft limits {limits[0]:g}..{limits[1]:g}")
    if not 1.0 <= float(p.get("yaw_step", 0)) <= 360.0:
        err.append("yaw step must be 1-360 deg")
    rs = p.get("ring_steps") or []
    if len(rs) > len(rings):
        err.append("ring_steps has more entries than rings")
    if any(not isinstance(x, (int, float)) or (x != 0 and not 1.0 <= x <= 360.0) for x in rs):
        err.append("ring_steps must be 0 (use yaw_step) or 1-360 deg")
    if not (0 <= p.get("settle_ms", 0) <= 60000 and 0 <= p.get("post_shot_ms", 0) <= 60000):
        err.append("settle and post-shot must be 0-60000 ms")
    if not 1 <= int(p.get("shots", 1)) <= 10:
        err.append("shots per stop must be 1-10")
    if any(not 0 < float(p.get(k, 1)) <= 720 for k in ("yaw_speed", "yaw_accel", "pitch_speed", "pitch_accel")):
        err.append("speeds and accels must be >0 and <=720")
    if not isinstance(p.get("serpentine", True), bool):
        err.append("serpentine must be true/false")
    return err


# ------------------------------------------------------------------ EXIF (standard library)
_EXIF_TAGS = {0x010F: "make", 0x0110: "model", 0x0112: "orientation", 0x0132: "datetime",
              0x829A: "exposure_time", 0x829D: "f_number", 0x8827: "iso", 0x9003: "datetime_original",
              0x9209: "flash", 0x920A: "focal_length", 0x9291: "subsec", 0xA002: "width", 0xA003: "height",
              0xA402: "exposure_mode", 0xA403: "white_balance", 0xA404: "digital_zoom",
              0xA405: "focal_length_35mm"}
_TYPE_SIZE = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8}


def _parse_tiff(t: bytes) -> dict:
    if t[:2] == b"II":
        bo = "<"
    elif t[:2] == b"MM":
        bo = ">"
    else:
        return {}
    out = {}

    def value(typ, count, raw_off):
        size = _TYPE_SIZE.get(typ, 1) * count
        off = raw_off if size <= 4 else struct.unpack(bo + "I", t[raw_off:raw_off + 4])[0]
        buf = t[off:off + size]
        if len(buf) < size:
            return None
        if typ == 2:
            return buf.split(b"\0", 1)[0].decode("ascii", "replace").strip()
        if typ in (3, 4, 9):
            fmt = {3: "H", 4: "I", 9: "i"}[typ]
            vals = struct.unpack(bo + fmt * count, buf)
        elif typ in (5, 10):
            fmt = "I" if typ == 5 else "i"
            nums = struct.unpack(bo + fmt * (2 * count), buf)
            vals = tuple(nums[i] / nums[i + 1] if nums[i + 1] else 0.0 for i in range(0, len(nums), 2))
        else:
            return buf
        return vals[0] if count == 1 else vals

    def ifd(off, depth=0):
        if depth > 2 or off + 2 > len(t):
            return
        n = struct.unpack(bo + "H", t[off:off + 2])[0]
        for k in range(n):
            e = off + 2 + 12 * k
            if e + 12 > len(t):
                return
            tag, typ, count = struct.unpack(bo + "HHI", t[e:e + 8])
            if tag in (0x8769,):                       # Exif sub-IFD
                ifd(struct.unpack(bo + "I", t[e + 8:e + 12])[0], depth + 1)
            elif tag in _EXIF_TAGS and typ in _TYPE_SIZE and count < 4096:
                try:
                    out[_EXIF_TAGS[tag]] = value(typ, count, e + 8)
                except struct.error:
                    pass

    try:
        ifd(struct.unpack(bo + "I", t[4:8])[0])
    except struct.error:
        pass
    return out


def read_exif(data: bytes) -> dict | None:
    """EXIF of a JPEG (the first ~256 kB is enough). None if there's no EXIF block."""
    if not data.startswith(b"\xff\xd8"):
        return None
    i = 2
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            return None
        m = data[i + 1]
        if m == 0xFF:
            i += 1
            continue
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
            i += 2
            continue
        if m in (0xDA, 0xD9):
            return None
        seg = int.from_bytes(data[i + 2:i + 4], "big")
        if m == 0xE1 and data[i + 4:i + 10] == b"Exif\0\0":
            return _parse_tiff(data[i + 10:i + 2 + seg])
        i += 2 + seg
    return None


# ------------------------------------------------------------------ image checks
MIN_BYTES = 50_000          # smaller than this is not a real photo
CLIP_WARN = 0.01            # > 1 % of pixels at 254-255 in any channel
DARK_P99 = 100              # brightest 1 % of the image below this: under-exposed
BLUR_WARN, BLUR_FAIL = 0.5, 0.3   # sharpness against the scan's median
JUMP_WARN = 0.20            # brightness differs from its neighbours by > 20 %
DUP_BITS = 2                # dHash distance at or below this: near-duplicate


def _otsu(hist: list[int]) -> int:
    total = sum(hist)
    if not total:
        return 128
    sum_all = sum(i * h for i, h in enumerate(hist))
    w_b = sum_b = 0
    best, thr = -1.0, 128
    for i, h in enumerate(hist):
        w_b += h
        if not w_b or w_b == total:
            continue
        sum_b += i * h
        m_b, m_f = sum_b / w_b, (sum_all - sum_b) / (total - w_b)
        var = w_b * (total - w_b) * (m_b - m_f) ** 2
        if var > best:
            best, thr = var, i
    return thr


def _percentile(hist: list[int], q: float) -> int:
    total, acc = sum(hist), 0
    for i, h in enumerate(hist):
        acc += h
        if acc >= q * total:
            return i
    return len(hist) - 1


def laplacian_var(gray) -> float:
    """Variance of the 4-neighbour Laplacian of a Pillow 'L' image (numpy if present)."""
    np = _np()
    if np is not None:
        a = np.asarray(gray, dtype=np.float32)
        if a.shape[0] < 3 or a.shape[1] < 3:
            return 0.0
        lap = a[1:-1, :-2] + a[1:-1, 2:] + a[:-2, 1:-1] + a[2:, 1:-1] - 4 * a[1:-1, 1:-1]
        return float(lap.var())
    from PIL import ImageFilter, ImageStat
    lap = gray.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], scale=1, offset=128))
    return float(ImageStat.Stat(lap).var[0])


def dhash(gray, crop: float = 0.5) -> str:
    """64-bit difference hash of the middle of the frame (where the object is)."""
    w, h = gray.size
    cw, ch = w * crop, h * crop
    box = (int((w - cw) / 2), int((h - ch) / 2), int((w + cw) / 2), int((h + ch) / 2))
    small = gray.crop(box).resize((9, 8))
    px = small.tobytes()             # 'L': one byte per pixel
    bits = 0
    for y in range(8):
        for x in range(8):
            bits = bits << 1 | (px[y * 9 + x] > px[y * 9 + x + 1])
    return f"{bits:016x}"


def hamming(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def image_stats(path: Path, max_side: int = 1200) -> dict:
    """Pixel statistics with Pillow: brightness, clipping, sharpness, dHash. {} without Pillow."""
    Image = _pil()
    if Image is None:
        return {}
    try:
        with Image.open(path) as im:
            im.draft("RGB", (max_side, max_side))      # JPEG: decode at a reduced scale, fast
            rgb = im.convert("RGB")
            size = im.size
    except Exception as e:                             # truncated or not an image
        return {"error": f"can't decode: {e}"}
    if max(rgb.size) > max_side:
        rgb.thumbnail((max_side, max_side))
    gray = rgb.convert("L")
    hist = gray.histogram()
    n = sum(hist) or 1
    rgbh = rgb.histogram()
    clip_hi = max(sum(rgbh[c * 256 + 254:c * 256 + 256]) for c in range(3)) / n
    w, h = gray.size
    centre = gray.crop((int(w * 0.2), int(h * 0.2), int(w * 0.8), int(h * 0.8)))
    return {"width": size[0], "height": size[1],
            "mean": round(sum(i * v for i, v in enumerate(hist)) / n, 2),
            "p99": _percentile(hist, 0.99),
            "clip_hi": round(clip_hi, 5),
            "clip_lo": round(sum(hist[:6]) / n, 5),
            "sharpness": round(laplacian_var(centre), 3),
            "dhash": dhash(gray)}


def check_image(path: Path, data: bytes | None = None) -> dict:
    """Checks one photo needs no other photos for: size, truncation, EXIF, exposure."""
    path = Path(path)
    data = data if data is not None else path.read_bytes()
    r = {"file": path.name, "bytes": len(data), "sha1": hashlib.sha1(data).hexdigest(), "flags": []}

    def flag(level, code, text):
        r["flags"].append({"level": level, "code": code, "text": text})

    if len(data) < MIN_BYTES:
        flag(FAIL, "tiny", f"only {len(data)} bytes: not a real photo")
    jpeg = path.suffix.lower() in (".jpg", ".jpeg")
    if jpeg and not data.rstrip(b"\0").endswith(b"\xff\xd9"):
        flag(FAIL, "truncated", "JPEG has no end marker: copy cut short")
    exif = read_exif(data[:262144]) if jpeg else None
    r["exif"] = exif or {}
    if jpeg and not exif:
        flag(WARN, "no_exif", "no EXIF: processing can't read the focal length")
    elif exif is not None:
        missing = [k for k in ("focal_length", "exposure_time", "iso") if k not in exif]
        if missing:
            flag(WARN, "exif_missing", "EXIF without " + ", ".join(missing))
    st = image_stats(path) if jpeg or path.suffix.lower() == ".png" else {}
    r.update(st)
    if "error" in st:
        flag(FAIL, "decode", st["error"])
    elif st:
        if st["clip_hi"] > CLIP_WARN:
            flag(WARN, "clipped", f"{st['clip_hi'] * 100:.1f} % of pixels blown out: lower the exposure "
                                  "or the panel brightness, check the cross-polariser")
        if st["p99"] < DARK_P99:
            flag(WARN, "dark", f"under-exposed: the brightest 1 % only reaches {st['p99']}/255")
    r["level"] = worst(f["level"] for f in r["flags"])
    return r


EXIF_SAME = {  # EXIF fields that must not change within a scan, and how bad a change is
    "focal_length": FAIL, "focal_length_35mm": FAIL, "digital_zoom": FAIL, "width": FAIL, "height": FAIL,
    "exposure_time": WARN, "iso": WARN, "f_number": WARN, "white_balance": WARN}


def check_set(results: list[dict], blur_warn=BLUR_WARN, blur_fail=BLUR_FAIL, jump=JUMP_WARN) -> dict:
    """Checks across a scan, added to each photo's flags: blur against the scan's
    median, duplicates, brightness jumps, EXIF settings that changed."""
    def flag(r, level, code, text):
        r["flags"].append({"level": level, "code": code, "text": text})

    sharp = sorted(r["sharpness"] for r in results if r.get("sharpness") is not None)
    median_sharp = sharp[len(sharp) // 2] if sharp else None
    if median_sharp:
        for r in results:
            s = r.get("sharpness")
            if s is None:
                continue
            ratio = s / median_sharp
            r["sharpness_ratio"] = round(ratio, 3)
            if ratio < blur_fail:
                flag(r, FAIL, "blur", f"blurred: sharpness {ratio:.0%} of the scan's median")
            elif ratio < blur_warn:
                flag(r, WARN, "blur", f"soft: sharpness {ratio:.0%} of the scan's median")
    seen = {}
    for i, r in enumerate(results):
        if r["sha1"] in seen:
            flag(r, FAIL, "duplicate", f"same file as {seen[r['sha1']]}")
        else:
            seen[r["sha1"]] = r["file"]
        if i and r.get("dhash") and results[i - 1].get("dhash") and r["sha1"] != results[i - 1]["sha1"]:
            if hamming(r["dhash"], results[i - 1]["dhash"]) <= DUP_BITS:
                flag(r, WARN, "near_duplicate", f"looks the same as {results[i - 1]['file']}: "
                                                "did the rig move, or did the phone return an old photo?")
    means = [r.get("mean") for r in results]
    for i, r in enumerate(results):
        nb = [m for m in means[max(0, i - 3):i] + means[i + 1:i + 4] if m]
        if r.get("mean") and len(nb) >= 2:
            ref = sorted(nb)[len(nb) // 2]
            if ref and abs(r["mean"] - ref) / ref > jump:
                flag(r, WARN, "exposure_jump", f"brightness {r['mean']:.0f} against {ref:.0f} around it")
    consistency = {}
    for key, level in EXIF_SAME.items():
        vals = [r["exif"].get(key) for r in results if r.get("exif") and key in r["exif"]]
        if not vals:
            continue
        common, _ = Counter(map(str, vals)).most_common(1)[0]
        odd = [r for r in results if r.get("exif") and key in r["exif"] and str(r["exif"][key]) != common]
        consistency[key] = {"value": common, "differs": [r["file"] for r in odd]}
        for r in odd:
            flag(r, level, f"{key}_changed", f"{key} {r['exif'][key]} but {common} in the rest: "
                 + ("zoom or lens changed" if level == FAIL else "exposure not locked"))
    for r in results:
        r["level"] = worst(f["level"] for f in r["flags"])
    return {"median_sharpness": median_sharp, "consistency": consistency}


def scan_images(d: Path) -> list[Path]:
    """Photos of a scan in shot order: manifest order if there is one, else by name."""
    man = d / "manifest.json"
    if man.exists():
        try:
            files = [d / s["file"] for s in json.loads(man.read_text(encoding="utf-8"))["shots"]]
            files = [f for f in files if f.exists()]
            if files:
                return files
        except (ValueError, KeyError):
            pass
    img = d / "images" if (d / "images").is_dir() else d
    return sorted(p for p in img.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))


def check_scan(d: Path, write: bool = True) -> dict:
    files = scan_images(d)
    results = []
    for k, f in enumerate(files):
        r = check_image(f)
        r["file"] = f.relative_to(d).as_posix() if f.is_relative_to(d) else f.name
        results.append(r)
        if (k + 1) % 25 == 0:
            print(f"  checked {k + 1}/{len(files)}")
    summary = check_set(results)
    out = {"scan": d.name, "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "pillow": _pil() is not None, "numpy": _np() is not None,
           "summary": {"images": len(results),
                       "fail": sum(r["level"] == FAIL for r in results),
                       "warn": sum(r["level"] == WARN for r in results),
                       "median_sharpness": summary["median_sharpness"]},
           "consistency": summary["consistency"], "images": results}
    if write:
        (d / "check.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def print_check_report(rep: dict, limit: int = 30):
    s = rep["summary"]
    print(f"{s['images']} photos: {s['fail']} FAIL, {s['warn']} WARN"
          + (f", median sharpness {s['median_sharpness']:.1f}" if s.get("median_sharpness") else ""))
    if not rep.get("pillow"):
        print("  (Pillow not installed: no blur, exposure or duplicate checks. pip install pillow numpy)")
    shown = 0
    for r in rep["images"]:
        if r["level"] in (WARN, FAIL) and shown < limit:
            print(f"  {r['level']}  {r['file']}: " + "; ".join(f["text"] for f in r["flags"]))
            shown += 1
    bad = sum(r["level"] in (WARN, FAIL) for r in rep["images"])
    if bad > shown:
        print(f"  ... and {bad - shown} more in check.json")


# ------------------------------------------------------------------ phone profile and camera
def load_phone_profile(name: str | None) -> tuple[dict, Path | None]:
    """A phone profile from cad/phones/<name>.json (or a path). ({}, None) if there's none."""
    if not name:
        return {}, None
    for p in (Path(name), PHONES / name, PHONES / f"{name}.json"):
        if p.is_file():
            return json.loads(p.read_text(encoding="utf-8")), p
    return {}, None


def _aspect(v) -> tuple[float, float]:
    if isinstance(v, str) and ":" in v:
        a, b = v.split(":")
        return float(a), float(b)
    if isinstance(v, (list, tuple)) and len(v) == 2:
        return float(v[0]), float(v[1])
    return 4.0, 3.0


def camera_params(profile: dict, hfov=None, dfov=None, zoom=1.0, orientation=None,
                  f_number=None, sensor_diag=None, close_focus=None) -> dict:
    """Field of view and lens data, from (in order) the command line, the phone
    profile's "camera" block (hfov_deg, vfov_deg, dfov_deg, aspect, f_number,
    focal_mm, sensor_diag_mm, image_px, close_focus_mm), then the spec table.
    hfov is across the sensor's long side. Returns half-angle tangents across the
    frame as mounted (landscape: long side horizontal)."""
    cam = dict(profile.get("camera") or {})
    spec = next((v for k, v in CAMERA_SPECS.items() if k in str(profile.get("name", "")).lower()), {})
    src = []

    def pick(key, cli=None):
        if cli is not None:
            return cli, "command line"
        if cam.get(key) is not None:
            return cam[key], "phone profile"
        if spec.get(key) is not None:
            return spec[key], spec["source"]
        return None, None

    a_long, a_short = _aspect(pick("aspect")[0])
    if a_long < a_short:
        a_long, a_short = a_short, a_long
    diag = math.hypot(a_long, a_short)
    h, hs = pick("hfov_deg", hfov)
    d, ds = pick("dfov_deg", dfov)
    if hfov is None and dfov is not None:
        h = None                                   # an explicit --dfov wins over a profile hfov
    if h is not None:
        t_long = math.tan(math.radians(h) / 2)
        v = cam.get("vfov_deg") if hs == "phone profile" else None
        t_short = math.tan(math.radians(v) / 2) if v else t_long * a_short / a_long
        src.append(f"FOV: {hs}")
    elif d is not None:
        t_d = math.tan(math.radians(d) / 2)
        t_long, t_short = t_d * a_long / diag, t_d * a_short / diag
        src.append(f"FOV: {ds}")
    else:
        raise ValueError("no field of view: give --hfov or --dfov (spec-sheet FOVs are diagonal), "
                         "or add camera.hfov_deg to the phone profile")
    t_diag = math.hypot(t_long, t_short)
    fnum, _ = pick("f_number", f_number)
    sdiag, _ = pick("sensor_diag_mm", sensor_diag)
    focal, _ = pick("focal_mm")
    if focal is None and sdiag:
        focal = sdiag / (2 * t_diag)
    px, _ = pick("image_px")
    px = px or [4000, 3000]
    cf, cfs = pick("close_focus_mm", close_focus)
    orient = orientation or profile.get("orientation") or "landscape"
    z = float(zoom or 1.0)
    t_long, t_short = t_long / z, t_short / z
    th, tv = (t_long, t_short) if orient == "landscape" else (t_short, t_long)
    pxh, pxv = (max(px), min(px)) if orient == "landscape" else (min(px), max(px))
    return {"tan_h": th, "tan_v": tv, "hfov": math.degrees(2 * math.atan(th)),
            "vfov": math.degrees(2 * math.atan(tv)), "zoom": z, "orientation": orient,
            "f_number": fnum, "focal_mm": focal, "sensor_diag_mm": sdiag / z if sdiag else None,
            "image_px": [pxh, pxv], "close_focus_mm": cf, "close_focus_measured": cfs is not None and cfs != spec.get("source"),
            "source": "; ".join(src)}


def read_rail() -> tuple[float, float]:
    """Camera distance range from cad/params.csv (rail_min, rail_max), else the defaults."""
    lo, hi = RAIL
    try:
        with open(PARAMS, newline="", encoding="utf-8") as f:
            for row in csv.reader(f):
                if row and row[0] == "rail_min":
                    lo = float(row[1])
                elif row and row[0] == "rail_max":
                    hi = float(row[1])
    except (OSError, ValueError, IndexError):
        pass
    return lo, hi


# ------------------------------------------------------------------ plan maths
def fill_distance(radius: float, tan_half: float, fill: float) -> float:
    """Distance at which a sphere of this radius spans `fill` of the frame (exact
    perspective: its edge rays are tangents, half-angle asin(r/D))."""
    return radius * math.sqrt(1 + 1 / (fill * tan_half) ** 2)


def fill_at(radius: float, distance: float, tan_half: float) -> float:
    if distance <= radius:
        return float("inf")
    return math.tan(math.asin(radius / distance)) / tan_half


def image_shift_step(radius: float, distance: float, tan_half: float, overlap: float) -> float:
    """Largest rotation (deg) of the object for which its near surface moves no
    more than (1 - overlap) of the frame across the image."""
    fov = 2 * math.atan(tan_half)

    def shift(deg):
        a = math.radians(deg)
        return math.atan2(radius * math.sin(a), distance - radius * math.cos(a)) / fov

    if shift(90) <= 1 - overlap:
        return 90.0
    lo, hi = 0.0, 90.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if shift(mid) <= 1 - overlap else (lo, mid)
    return lo


def depth_of_field(distance, focal, f_number, coc) -> tuple[float, float]:
    """Thin-lens near and far limits of acceptable sharpness (mm)."""
    hyper = focal * focal / (f_number * coc) + focal
    near = distance * (hyper - focal) / (hyper + distance - 2 * focal)
    far = distance * (hyper - focal) / (hyper - distance) if distance < hyper else float("inf")
    return near, far


def plan_scan(size, cam: dict, overlap=0.75, fill=0.7, distance=None, pitch_range=(-30.0, 60.0),
              limits=PITCH_LIMITS, rail=RAIL, window=48.0, coc_px=2.0, top=False, base=None,
              name=None, per_ring_steps=True) -> dict:
    """Everything `plan` prints, as a dict. size = (length, width, height) mm.

    Overlap model: each surface point should show in 1/(1-overlap) consecutive
    photos, all within `window` degrees of view change (about what feature
    matching copes with on a plain object), so a step is (1-overlap) * window;
    and the near surface may not move more than (1-overlap) of the frame
    between photos. The smaller step wins. The object is assumed centred on
    the tilt axis, so its worst-case outline is its bounding sphere."""
    L, W, H = (float(x) for x in size)
    envelope = math.sqrt(L * L + W * W + H * H)
    r = envelope / 2
    t_short = min(cam["tan_h"], cam["tan_v"])
    warn = []
    d_fill = fill_distance(r, t_short, fill)
    lo_lim = max(rail[0], cam.get("close_focus_mm") or 0)
    if distance:
        D = float(distance)
    else:
        D = min(max(d_fill, lo_lim), rail[1])
        if D > d_fill + 0.5:
            why = "the close focus" if (cam.get("close_focus_mm") or 0) > rail[0] else "the rail's near end"
            warn.append(f"the camera can't come closer than {D:.0f} mm ({why}): the object fills "
                        f"{fill_at(r, D, t_short):.0%} of the frame, not {fill:.0%}"
                        + (" (try --zoom 2)" if cam["zoom"] < 2 else ""))
        elif D < d_fill - 0.5:
            warn.append(f"the object needs {d_fill:.0f} mm to fill {fill:.0%}, beyond the rail ({rail[1]:.0f} mm)")
    if not cam.get("close_focus_mm"):
        warn.append("close focus not measured (camera.close_focus_mm): check the object goes sharp at this distance")
    elif D < cam["close_focus_mm"]:
        warn.append(f"{D:.0f} mm is closer than the close focus ({cam['close_focus_mm']:.0f} mm): it won't go sharp")
    f_now = fill_at(r, D, t_short)
    if f_now > 0.85:
        warn.append(f"the object fills {f_now:.0%} of the frame: it may leave it at some angles")
    frame = (2 * D * cam["tan_h"], 2 * D * cam["tan_v"])
    gsd = frame[0] / cam["image_px"][0]

    # steps
    s_match = (1 - overlap) * window
    yaw_target = min(s_match, image_shift_step(r, D, cam["tan_h"], overlap))
    ring_target = min(s_match, image_shift_step(r, D, cam["tan_v"], overlap))
    n_yaw = max(1, math.ceil(360 / yaw_target - 1e-9))
    yaw_step = round(360 / n_yaw, 3)

    lo, hi = max(pitch_range[0], limits[0]), min(pitch_range[1], limits[1])
    if (lo, hi) != tuple(pitch_range):
        warn.append(f"pitch range clipped to the rig's limits: {lo:g}..{hi:g}")
    if hi < lo:
        raise ValueError("pitch range is empty")
    n_r = 1 if hi == lo else math.ceil((hi - lo) / ring_target - 1e-9) + 1
    want_top = top and limits[1] >= 90 and hi < 90
    room = MAX_RINGS - (1 if want_top else 0)
    if n_r > room:
        warn.append(f"{n_r} rings wanted, the firmware takes {MAX_RINGS}: rings are further apart than the overlap asks")
        n_r = room
    rings = [round(lo + (hi - lo) * i / (n_r - 1), 1) if n_r > 1 else round(lo, 1) for i in range(n_r)]
    if want_top:
        rings.append(90.0)
    ring_gap = (hi - lo) / (n_r - 1) if n_r > 1 else 0.0

    q = {**PROFILE_DEFAULTS, **(base or {})}
    prof = {"name": name or f"plan {L:g}x{W:g}x{H:g}"[:24].replace(".", "_"),
            "rings": rings, "yaw_step": yaw_step, "settle_ms": int(q["settle_ms"]),
            "post_shot_ms": int(q["post_shot_ms"]), "shots": int(q["shots"]),
            "serpentine": bool(q["serpentine"]), "yaw_speed": float(q["yaw_speed"]),
            "yaw_accel": float(q["yaw_accel"]), "pitch_speed": float(q["pitch_speed"]),
            "pitch_accel": float(q["pitch_accel"])}
    errs = validate_profile(prof, limits)
    per_ring = []
    for p in rings:
        c = math.cos(math.radians(p))
        step = min(90.0, yaw_step / c) if c > 1e-6 else 90.0
        per_ring.append({"pitch": p, "yaw_step": round(360 / math.ceil(360 / step - 1e-9), 2),
                         "stops": math.ceil(360 / step - 1e-9)})
    ideal = sum(x["stops"] for x in per_ring) * prof["shots"]
    if per_ring_steps:              # fw 0.3.0+: each ring gets its own step (older firmware ignores it)
        prof["ring_steps"] = [x["yaw_step"] for x in per_ring]
    shots = total_shots(prof)
    if ideal < shots * 0.9:
        warn.append(f"one yaw step for every ring: {shots} photos where {ideal} would do "
                    "(drop --same-step to give each ring its own step; needs firmware 0.3.0)")

    dof = None
    if cam.get("focal_mm") and cam.get("f_number") and cam.get("sensor_diag_mm"):
        coc = coc_px * cam["sensor_diag_mm"] / math.hypot(*cam["image_px"])
        near, far = depth_of_field(D, cam["focal_mm"], cam["f_number"], coc)
        need = (D - r, D + r)
        dof = {"near": round(near, 1), "far": round(far, 1) if far != float("inf") else None,
               "need_near": round(need[0], 1), "need_far": round(need[1], 1), "coc_um": round(coc * 1000, 2),
               "ok": near <= need[0] and far >= need[1]}
        if not dof["ok"]:
            sharp = min(far, need[1]) - max(near, need[0])
            # distance that would keep the whole envelope sharp
            d_ok = None
            for dd in range(int(D), int(rail[1]) + 1, 5):
                n2, f2 = depth_of_field(dd, cam["focal_mm"], cam["f_number"], coc)
                if n2 <= dd - r and f2 >= dd + r:
                    d_ok = dd
                    break
            dof["sharp_mm"] = round(max(0.0, sharp), 1)
            warn.append(f"depth of field: sharp {near:.0f}-{far:.0f} mm but the object spans {need[0]:.0f}-{need[1]:.0f} mm "
                        f"at the worst angle ({coc_px:g} px blur): focus on its middle (the tilt axis)"
                        + (f"; all sharp from {d_ok} mm (then --zoom 2 to fill the frame)" if d_ok else
                           "; even the rail's far end isn't enough: accept soft ends (or a larger --coc-px "
                           "if more blur is acceptable)"))
    eta = estimate_seconds(prof)
    return {"size": [L, W, H], "envelope": round(envelope, 1), "distance": round(D, 1),
            "fill_distance": round(d_fill, 1), "fill": round(f_now, 3), "frame": [round(frame[0], 1), round(frame[1], 1)],
            "mm_per_px": round(gsd, 4), "overlap": overlap, "yaw_step": yaw_step, "stops_per_ring": n_yaw,
            "ring_gap": round(ring_gap, 2), "rings": rings, "per_ring": per_ring, "shots": shots, "ideal_shots": ideal,
            "eta_s": round(eta), "dof": dof, "camera": cam, "profile": prof, "profile_errors": errs, "warnings": warn}


def parse_size(a) -> tuple[float, float, float]:
    if getattr(a, "size", None):
        parts = [float(x) for x in re.split(r"[x,* ]+", a.size.lower().strip()) if x]
        if len(parts) == 1:
            return parts[0], 0.0, 0.0              # one number: the largest dimension
        while len(parts) < 3:
            parts.append(0.0)
        return tuple(parts[:3])
    if a.len is None:
        raise SystemExit("give the object size: --len L --w W --h H (mm) or --size LxWxH")
    return a.len, a.w or 0.0, a.h or 0.0


def print_plan(res: dict, phone_name: str):
    cam = res["camera"]
    L, W, H = res["size"]
    print(f"plan for {L:g} x {W:g} x {H:g} mm (worst-case outline {res['envelope']:g} mm), "
          f"{phone_name or 'phone'}, {cam['zoom']:g}x, {cam['orientation']}")
    print(f"  field of view   {cam['hfov']:.1f} x {cam['vfov']:.1f} deg ({cam['source']})")
    print(f"  camera distance {res['distance']:.0f} mm: set the rail scale to this (lens to object); "
          f"object fills {res['fill']:.0%} of the frame")
    print(f"  height          lens centre level with the tilt axis (the centring gauge point); tilt at the zero mark")
    print(f"  frame at object {res['frame'][0]:.0f} x {res['frame'][1]:.0f} mm, {res['mm_per_px']:.3f} mm per pixel")
    if res["dof"]:
        d = res["dof"]
        far = f"{d['far']:.0f}" if d["far"] else "infinity"
        print(f"  sharp           {d['near']:.0f} to {far} mm, needs {d['need_near']:.0f} to {d['need_far']:.0f} "
              f"({'OK' if d['ok'] else 'NOT ALL'}; blur circle {d['coc_um']:g} um)")
    print(f"  rings           {', '.join(f'{x:g}' for x in res['rings'])} deg"
          f" ({len(res['rings'])} rings, {res['ring_gap']:g} deg apart)")
    print(f"  yaw step        {res['yaw_step']:g} deg ({res['stops_per_ring']} stops per ring, "
          f"{res['overlap']:.0%} overlap)")
    print("  per ring ideal  " + ", ".join(f"{x['pitch']:g}: {x['yaw_step']:g} deg" for x in res["per_ring"]))
    print(f"  photos          {res['shots']} (ideal {res['ideal_shots']} with per-ring yaw steps)")
    p = res["profile"]
    print(f"  time            about {res['eta_s'] / 60:.0f} min (settle {p['settle_ms']} ms, "
          f"post-shot {p['post_shot_ms']} ms; the PC scan waits for each photo instead of post-shot)")
    for w in res["warnings"]:
        print(f"  WARN  {w}")
    for e in res["profile_errors"]:
        print(f"  FAIL  profile: {e}")


def rig_defaults(rig: Rig | None) -> tuple[tuple[float, float], dict | None, str]:
    """Pitch limits and the default profile from the rig, if it answers."""
    if rig is None:
        return PITCH_LIMITS, None, "offline: firmware defaults"
    try:
        s = rig.status()
        limits = (float(s.get("pitch_min", PITCH_LIMITS[0])), float(s.get("pitch_max", PITCH_LIMITS[1])))
        profs, default = rig.profiles()
        base = next((x for x in profs if x.get("name") == default), None)
        return limits, base, f"rig {rig.url}: limits {limits[0]:g}..{limits[1]:g}, timing from profile '{default}'"
    except Exception as e:
        return PITCH_LIMITS, None, f"rig not reachable ({e.__class__.__name__}): firmware defaults"


# ------------------------------------------------------------------ doctor
def adb_runner(adb: str):
    def run(args, timeout=20):
        try:
            r = subprocess.run([adb, *args], capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired) as e:
            return 1, str(e)
        return r.returncode, (r.stdout or "") + ("" if r.returncode == 0 else (r.stderr or ""))
    return run


def parse_devices(out: str) -> dict:
    devs = {}
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and not line.startswith("*"):
            model = next((p.split(":", 1)[1] for p in parts[2:] if p.startswith("model:")), "")
            devs[parts[0]] = {"state": parts[1], "model": model.replace("_", " ")}
    return devs


def parse_kv(out: str, sep=":") -> dict:
    d = {}
    for line in out.splitlines():
        if sep in line:
            k, v = line.split(sep, 1)
            d[k.strip()] = v.strip()
    return d


def parse_df_kb(out: str) -> int | None:
    lines = [ln for ln in out.splitlines() if ln.strip()]
    if len(lines) < 2:
        return None
    parts = lines[-1].split()
    try:
        return int(parts[3])
    except (IndexError, ValueError):
        return None


def probe_phone(run, serial: str | None, app: str) -> dict:
    """Ask the phone everything doctor grades. run(args) -> (returncode, output)."""
    info = {"serial": serial, "state": None}
    if serial and ":" in serial:
        info["connect"] = run(["connect", serial])[1].strip()
    rc, out = run(["devices", "-l"])
    devs = parse_devices(out) if rc == 0 else {}
    info["devices"] = devs
    if serial:
        info["state"] = devs.get(serial, {}).get("state")
    elif devs:
        ready = [s for s, d in devs.items() if d["state"] == "device"]
        info["serial"] = serial = (ready or list(devs))[0]
        info["state"] = devs[serial]["state"]
        info["multiple"] = len(devs) > 1
    if info["state"] != "device":
        return info

    def sh(*a):
        rc, o = run(["-s", serial, "shell", *a])
        return o if rc == 0 else ""

    info["model"] = sh("getprop", "ro.product.model").strip()
    bat = parse_kv(sh("dumpsys", "battery"))
    info["battery"] = {"level": int(bat["level"]) if bat.get("level", "").isdigit() else None,
                       "powered": any(bat.get(k) == "true" for k in ("AC powered", "USB powered", "Wireless powered")),
                       "temp_c": int(bat["temperature"]) / 10 if bat.get("temperature", "").lstrip("-").isdigit() else None}
    info["free_kb"] = parse_df_kb(sh("df", "-k", "/sdcard"))
    power = parse_kv(sh("dumpsys", "power"), "=")
    info["wakefulness"] = power.get("mWakefulness")
    so = power.get("mStayOnWhilePluggedInSetting", "")
    info["stay_on"] = int(so) if so.isdigit() else None
    info["zen_mode"] = sh("settings", "get", "global", "zen_mode").strip()
    info["low_power"] = sh("settings", "get", "global", "low_power").strip()
    pk = sh("pm", "list", "packages")
    info["installed"] = {k: f"package:{v['package']}" in pk.split() for k, v in APPS.items()}
    focus = [ln.strip() for ln in sh("dumpsys", "window").splitlines() if "mCurrentFocus" in ln or "mFocusedApp" in ln]
    info["focus"] = " | ".join(focus)
    info["dir_ok"] = run(["-s", serial, "shell", "ls", APPS[app]["dir"]])[0] == 0
    return info


def grade_phone(info: dict | None, app: str, adb: str | None) -> list[Check]:
    if adb is None:
        return [Check("adb", FAIL, "not found", "winget install Google.PlatformTools (or set ADB to adb.exe)")]
    c = [Check("adb", PASS, adb, "")]
    if info is None:
        return c + [Check("phone", SKIP, "no --phone given and --fake-phone", "")]
    st, serial = info.get("state"), info.get("serial")
    if st is None:
        fix = (f"adb connect {serial} (port from Wireless debugging; pair first on a new PC)" if serial
               else "adb connect IP:PORT, then pass --phone IP:PORT")
        return c + [Check("phone connected", FAIL, f"{serial or 'no device'} not listed by adb devices", fix)]
    if st == "unauthorized":
        return c + [Check("phone connected", FAIL, f"{serial} unauthorised",
                          "accept the 'Allow USB debugging' prompt (use scrcpy on the dead-screen 8a) or re-pair")]
    if st != "device":
        return c + [Check("phone connected", FAIL, f"{serial} is {st}",
                          f"adb disconnect {serial}; toggle Wireless debugging; adb connect again")]
    c.append(Check("phone connected", WARN if info.get("multiple") else PASS,
                   f"{info.get('model') or '?'} ({serial})" + (": several devices, using this one" if info.get("multiple") else ""),
                   "pass --phone SERIAL to pick one" if info.get("multiple") else ""))
    b = info.get("battery") or {}
    lv = b.get("level")
    if lv is None:
        c.append(Check("battery", WARN, "unknown", ""))
    elif b.get("powered"):
        c.append(Check("battery", PASS, f"{lv} %, charging", ""))
    else:
        c.append(Check("battery", FAIL if lv < 20 else WARN if lv < 60 else PASS, f"{lv} %, on battery",
                       "plug USB-C in through the spring jaw's slot for a long scan" if lv < 60 else ""))
    if b.get("temp_c") and b["temp_c"] > 40:
        c.append(Check("phone temperature", WARN, f"{b['temp_c']:.0f} C", "let it cool: hot phones throttle and drop frames"))
    fk = info.get("free_kb")
    if fk is None:
        c.append(Check("phone storage", WARN, "unknown", ""))
    else:
        gb = fk / 1024 / 1024
        c.append(Check("phone storage", FAIL if gb < 1 else WARN if gb < 5 else PASS, f"{gb:.1f} GB free",
                       "delete old scans from DCIM (after they're on the PC)" if gb < 5 else ""))
    wake = info.get("wakefulness")
    c.append(Check("screen on", PASS if wake == "Awake" else WARN, wake or "unknown",
                   "" if wake == "Awake" else "scan.py setup wakes it (or adb shell input keyevent KEYCODE_WAKEUP)"))
    if info.get("stay_on") == 0:
        c.append(Check("stay awake", WARN, "screen can time out", "scan.py setup turns on 'stay awake while charging'"))
    inst = info.get("installed") or {}
    if not inst.get(app):
        c.append(Check("camera app", FAIL, f"{APPS[app]['package']} not installed",
                       "install Open Camera (F-Droid or Play)" if app == "opencamera" else "use --app opencamera"))
    else:
        front = APPS[app]["package"] in (info.get("focus") or "")
        c.append(Check("camera app", PASS if front else WARN, f"{app} installed" + (", in front" if front else ", not in front"),
                       "" if front else "scan.py setup starts it"))
        if not info.get("dir_ok", True):
            c.append(Check("photo folder", WARN, f"{APPS[app]['dir']} missing", "take one photo in the app first"))
    if info.get("zen_mode") == "0":
        c.append(Check("do not disturb", WARN, "off", "turn it on, so pop-ups don't cover the camera"))
    if info.get("low_power") == "1":
        c.append(Check("battery saver", WARN, "on", "turn it off: it throttles the camera and Wi-Fi"))
    return c


def _ver(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:3]) or (0,)


def grade_rig(s: dict | None, err: str | None = None, adb_shutter: bool = True) -> list[Check]:
    if s is None:
        return [Check("rig reachable", FAIL, err or "no answer",
                      "12 V on? Wait 20 s for Wi-Fi; try --host <IP> (from the router) if scanrig.local doesn't resolve")]
    w = s.get("wifi") or {}
    rssi = w.get("rssi")
    c = [Check("rig reachable", PASS, f"{w.get('ip') or ''} {w.get('ssid') or ''}".strip() or "yes", "")]
    if isinstance(rssi, (int, float)) and rssi and rssi < -75:
        c.append(Check("rig Wi-Fi", WARN, f"{rssi} dBm", "weak signal: commands may time out; move the router or the rig"))
    if w.get("mode") == "ap":
        c.append(Check("rig Wi-Fi", WARN, "in its own access point mode", "it didn't join the home Wi-Fi: check secrets.h"))
    fw = s.get("fw")
    c.append(Check("firmware", PASS if fw and _ver(fw) >= _ver(MIN_FW) else WARN, fw or "unknown",
                   "" if fw and _ver(fw) >= _ver(MIN_FW) else f"flash firmware {MIN_FW}+ (yaw homing, per-ring steps, release, level_here)"))
    drv = s.get("drivers") or []
    bad, warn_ = [], []
    for d in drv:
        ax = d.get("axis", "?")
        if not d.get("comm"):
            bad.append(f"{ax} not answering (12 V on? TX 1 k resistor, RX wire)")
        elif d.get("ot") or d.get("s2g"):
            bad.append(f"{ax} {'over-temperature' if d.get('ot') else 'short to ground'}")
        elif not d.get("configured"):
            warn_.append(f"{ax} not configured yet")
        elif d.get("otpw"):
            warn_.append(f"{ax} running hot")
    if not drv:
        c.append(Check("drivers", WARN, "no driver data", ""))
    elif bad:
        c.append(Check("drivers", FAIL, "; ".join(bad + warn_), "check 12 V and the TMC2209 UART wiring, then reboot the rig"))
    else:
        c.append(Check("drivers", WARN if warn_ else PASS, "; ".join(warn_) or "yaw and pitch OK",
                       "lower the current or add cooling" if any("hot" in x for x in warn_) else ""))
    if s.get("estop"):
        c.append(Check("E-stop", FAIL, s.get("estop_reason") or "latched",
                       "find why, twist the E-stop button out, then Clear in the web UI (command clear_estop)"))
    elif s.get("estop_button"):
        c.append(Check("E-stop", FAIL, "button pressed", "twist the E-stop button out"))
    else:
        c.append(Check("E-stop", PASS, "clear", ""))
    pitch_h, yaw_fit, yaw_h = s.get("homed"), s.get("yaw_home"), s.get("yaw_homed")
    detail = f"pitch {'homed' if pitch_h else 'not homed'}, yaw " + \
             (("homed" if yaw_h else "not homed") if yaw_fit else "no sensor (yaw 0 = where it was zeroed)")
    c.append(Check("homed", PASS if Rig.is_homed(s) else WARN, detail,
                   "" if Rig.is_homed(s) else "run/aim home it first; or scan.py calibrate home"))
    if s.get("error"):
        c.append(Check("rig error", WARN, s["error"], "read it, fix, and home again if it says so"))
    sc = (s.get("scan") or {}).get("state")
    if sc in ("homing", "running", "paused"):
        c.append(Check("rig scan", WARN, f"a rig-side scan is {sc}", "abort it (web UI) before a PC scan"))
    ble = (s.get("ble") or {}).get("connected")
    if ble:
        c.append(Check("BLE shutter", PASS, f"connected ({(s.get('ble') or {}).get('peer') or 'phone'})", ""))
    elif adb_shutter:
        c.append(Check("BLE shutter", PASS, "not connected (not needed: the PC presses the shutter over ADB)", ""))
    else:
        c.append(Check("BLE shutter", WARN, "not connected", "pair the phone with 'ScanRig' in Bluetooth settings, "
                                                              "or connect it over ADB"))
    return c


def grade_pc(free_bytes: int, need_bytes: int, have: dict) -> list[Check]:
    gb, need = free_bytes / 1e9, need_bytes / 1e9
    c = [Check("PC disk", FAIL if gb < need else WARN if gb < 2 * need + 5 else PASS,
               f"{gb:.0f} GB free (scan about {need:.1f} GB, plus processing)",
               "" if gb >= 2 * need + 5 else "free space on the scans drive (processing needs several times the photos)")]
    c.append(Check("scrcpy", PASS if have.get("scrcpy") else WARN, have.get("scrcpy") or "not found",
                   "" if have.get("scrcpy") else "winget install Genymobile.scrcpy (for aim and the dead-screen phone)"))
    c.append(Check("Pillow", PASS if have.get("pillow") else WARN, "installed" if have.get("pillow") else "missing",
                   "" if have.get("pillow") else "pip install pillow numpy (blur/exposure checks, aim overlay)"))
    if have.get("pillow") and not have.get("numpy"):
        c.append(Check("numpy", WARN, "missing", "pip install numpy (exact sharpness score)"))
    return c


def print_checks(checks: list[Check]) -> str:
    for ch in checks:
        print(f"  {ch.level:<4}  {ch.name:<17} {ch.detail}")
    fixes = [ch for ch in checks if ch.level in (WARN, FAIL) and ch.fix]
    if fixes:
        print("\nfixes:")
        for ch in fixes:
            print(f"  {ch.level}  {ch.name}: {ch.fix}")
    overall = worst(ch.level for ch in checks)
    n = Counter(ch.level for ch in checks)
    print(f"\n{overall}: {n[PASS]} pass, {n[WARN]} warn, {n[FAIL]} fail"
          + ("" if overall != FAIL else ": fix the FAILs before scanning"))
    return overall


def run_doctor(rig: Rig, a, run=None, adb: str | None = "find", disk=None, which=shutil.which) -> list[Check]:
    """All doctor checks. run/adb/disk/which are injectable for tests."""
    adb = find_adb(required=False) if adb == "find" else adb
    pinfo = None
    if adb and not a.fake_phone:
        pinfo = probe_phone(run or adb_runner(adb), a.phone, a.app)
    phone_checks = grade_phone(pinfo, a.app, adb) if not a.fake_phone else \
        [Check("phone", SKIP, "--fake-phone", "")]
    adb_ok = not any(ch.level == FAIL for ch in phone_checks) and pinfo is not None
    try:
        s, err = rig.status(), None
    except Exception as e:
        s, err = None, f"{rig.url}: {e.__class__.__name__}: {e}"
    shots = 200
    if s is not None:
        try:
            profs, default = rig.profiles()
            p = next((x for x in profs if x.get("name") == default), None)
            shots = total_shots(p) if p else shots
        except Exception:
            pass
    du = disk if disk is not None else shutil.disk_usage(SCANS if SCANS.exists() else ROOT).free
    have = {"scrcpy": which("scrcpy"), "pillow": _pil() is not None, "numpy": _np() is not None}
    return grade_rig(s, err, adb_ok) + phone_checks + grade_pc(du, int(shots * PHOTO_MB * 1e6), have)


# ------------------------------------------------------------------ aim
def find_object_box(img, roi: float = 0.9):
    """Rough box round the object against the dark background (Otsu threshold
    inside the middle `roi` of the frame). None if nothing stands out."""
    g = img.convert("L")
    w, h = g.size
    x0, y0 = int(w * (1 - roi) / 2), int(h * (1 - roi) / 2)
    crop = g.crop((x0, y0, w - x0, h - y0))
    hist = crop.histogram()
    thr = _otsu(hist)
    lo_n, hi_n = sum(hist[:thr + 1]), sum(hist[thr + 1:])
    if not lo_n or not hi_n:
        return None
    m_lo = sum(i * v for i, v in enumerate(hist[:thr + 1])) / lo_n
    m_hi = sum(i * v for i, v in enumerate(hist[thr + 1:], thr + 1)) / hi_n
    if m_hi - m_lo < 30:               # nothing stands out from the background
        return None
    mask = crop.point(lambda v: 255 if v > thr else 0)
    bb = mask.getbbox()
    if not bb:
        return None
    frac = sum(mask.histogram()[255:]) / (crop.size[0] * crop.size[1])
    if frac < 0.001 or frac > 0.95:
        return None
    return (bb[0] + x0, bb[1] + y0, bb[2] + x0, bb[3] + y0)


def annotate(img, box=None, fills=(0.6, 0.8)):
    """Copy of the preview with a centre crosshair, the 60 % and 80 % fill boxes
    (squares on the frame's short side) and the detected object box."""
    from PIL import ImageDraw
    out = img.convert("RGB")
    d = ImageDraw.Draw(out)
    w, h = out.size
    cx, cy = w / 2, h / 2
    short = min(w, h)
    lw = max(1, short // 300)
    d.line([(cx, 0), (cx, h)], fill=(255, 0, 0), width=lw)
    d.line([(0, cy), (w, cy)], fill=(255, 0, 0), width=lw)
    r = short * 0.02
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 0, 0), width=lw)
    for f, col in zip(fills, ((0, 200, 255), (0, 255, 120))):
        s = short * f / 2
        d.rectangle([cx - s, cy - s, cx + s, cy + s], outline=col, width=lw)
        d.text((cx - s + 4, cy - s + 4), f"{f:.0%}", fill=col)
    if box:
        d.rectangle(box, outline=(255, 220, 0), width=lw * 2)
        bx, by = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        d.line([(cx, cy), (bx, by)], fill=(255, 220, 0), width=lw)
    return out


def aim_guidance(box, size, distance=None, cam=None, fill=(0.6, 0.8)) -> list[str]:
    """What to adjust, from the object box in the preview. Image directions
    assume the preview is upright."""
    w, h = size
    short = min(w, h)
    bx, by = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    dx, dy = (bx - w / 2) / w, (by - h / 2) / h
    span = max(box[2] - box[0], box[3] - box[1]) / short
    mm_w = mm_h = None
    if distance and cam:
        mm_w, mm_h = 2 * distance * cam["tan_h"], 2 * distance * cam["tan_v"]
    tips = [f"object box {span:.0%} of the frame's short side, centre {dx:+.0%} across, {dy:+.0%} down"]
    if abs(dy) > 0.03:
        amt = f" by about {abs(dy) * mm_h:.0f} mm" if mm_h else ""
        tips.append(("lower" if dy > 0 else "raise") + f" the camera head on the column{amt} "
                    f"(or {'raise' if dy > 0 else 'lower'} the object): it sits {'below' if dy > 0 else 'above'} the crosshair")
    else:
        tips.append("height OK: the object is on the horizontal line")
    if abs(dx) > 0.03:
        amt = f" (about {abs(dx) * mm_w:.0f} mm)" if mm_w else ""
        tips.append(f"object is {'right' if dx > 0 else 'left'} of centre{amt}: re-centre it on the holder (the yaw "
                    "axis); the camera doesn't slide sideways")
    else:
        tips.append("sideways OK")
    lo, hi = fill
    if span < lo or span > hi:
        target = (lo + hi) / 2
        if distance:
            nd = distance * span / target
            tips.append(f"{'closer' if span < lo else 'further'}: slide the camera to about {nd:.0f} mm on the rail "
                        f"scale (now {distance:.0f}) to fill {target:.0%}")
        else:
            tips.append(f"move the camera {'closer' if span < lo else 'further away'} along the rail "
                        f"until the object sits between the {lo:.0%} and {hi:.0%} boxes")
    else:
        tips.append("distance OK: the object is between the fill boxes")
    return tips


def cmd_aim(rig: Rig, phone, a) -> int:
    out_dir = Path(a.out) if a.out else SCANS / "_aim"
    out_dir.mkdir(parents=True, exist_ok=True)
    if not a.no_move:
        if confirm("move the rig to yaw 0, pitch 0 (homes first if needed)?", a.yes, default=True):
            rig.ensure_homed()
            rig.goto(0, 0)
            rig.wait_idle()
            print("rig at yaw 0, pitch 0")
    cam = None
    if a.distance:
        prof, _ = load_phone_profile(a.phone_profile)
        try:
            cam = camera_params(prof, a.hfov, a.dfov, a.zoom)
        except ValueError:
            cam = None
    print("guidance:\n"
          "  tilt     phone level: the tilt joint at its zero mark\n"
          "  height   lens centre level with the object's middle (the centring gauge point): column scale\n"
          "  distance rail scale = lens to object; `scan.py plan` gives the reading\n"
          "  app      turn on the crosshair grid (Open Camera: Settings > On screen GUI > Grid > Crosshair)")
    scrcpy = shutil.which("scrcpy")
    if not a.no_scrcpy and scrcpy and isinstance(phone, Phone):
        subprocess.Popen([scrcpy, "-s", phone.serial, "--stay-awake", "--window-title", "scan.py aim"])
        print("scrcpy started: watch the live view there")
    elif not a.no_scrcpy and not scrcpy:
        print("scrcpy not found: winget install Genymobile.scrcpy (using screenshots only)")
    Image = _pil()
    while True:
        png = phone.screencap() if phone else None
        if not png:
            print("no screenshot (fake phone or no phone)")
            return 0
        raw = out_dir / "aim_raw.png"
        raw.write_bytes(png)
        if Image is None:
            print(f"screenshot {raw} (pip install pillow for the overlay and the centring hints)")
        else:
            import io
            img = Image.open(io.BytesIO(png))
            box = find_object_box(img)
            annotate(img, box).save(out_dir / "aim.png")
            print(f"overlay {out_dir / 'aim.png'} (the phone's screen: the camera preview may be letterboxed)")
            if box:
                for t in aim_guidance(box, img.size, a.distance, cam):
                    print("  " + t)
            else:
                print("  object not found against the background: is it lit, and the background dark?")
        if not a.watch:
            return 0
        try:
            time.sleep(a.watch)
        except KeyboardInterrupt:
            return 0


# ------------------------------------------------------------------ calibrate
CAL_STEPS = ["sensors", "home", "level", "yaw", "lock", "shot"]


def _wait_quiet(rig: Rig):
    try:
        return rig.wait_idle()
    except RuntimeError as e:
        print(f"  {e}")
        return rig.status()


def cal_sensors(rig, phone, a):
    s = rig.status()
    print(f"  pitch home sensor: {'TRIGGERED' if s.get('home_switch') else 'clear'}"
          + (f"; yaw home sensor: {'TRIGGERED' if s.get('yaw_home_switch') else 'clear'}" if s.get("yaw_home")
             else "; no yaw sensor fitted (set yaw_home 1 when it is)"))
    if a.yes or not a.watch:
        print("  (live watch skipped: run without --yes to watch the sensors while you trigger them)")
        return
    print(f"  watching for {a.watch:g} s: press the switch or bring the magnet up to each sensor. "
          + ("To turn an axis by hand: `release` (drivers off), then home again after."
             if int(s.get("api", 0)) >= 3 else
             "To turn an axis by hand, press the E-stop first (drivers off), and clear it after."))
    last = (s.get("home_switch"), s.get("yaw_home_switch"))
    t0 = time.time()
    while time.time() - t0 < a.watch:
        s = rig.status()
        now = (s.get("home_switch"), s.get("yaw_home_switch"))
        if now != last:
            print(f"  {time.time() - t0:5.1f} s  pitch {'TRIGGERED' if now[0] else 'clear':9}  "
                  f"yaw {'TRIGGERED' if now[1] else 'clear'}  (pitch {s.get('pitch')}, yaw {s.get('yaw')})")
            last = now
        time.sleep(0.1)


def cal_home(rig, phone, a):
    s = rig.status()
    if s.get("estop"):
        print(f"  E-stop latched ({s.get('estop_reason')}): clear it first")
        return
    if not confirm(f"  home {a.axis} (keep a hand near the E-stop)?", a.yes, default=True):
        return
    s = rig.home(a.axis)
    print(f"  homed: pitch {s.get('homed')}, yaw {s.get('yaw_homed') if s.get('yaw_home') else 'no sensor'}; "
          f"now pitch {s.get('pitch')}, yaw {s.get('yaw')}")


def _jog_loop(rig, axis, step, prompt, yes):
    """+ / - jog by `step`, a number jogs that many degrees, Enter = done, q = skip."""
    while True:
        ans = ask(prompt, yes)
        if ans is None or ans.lower() in ("", "ok", "done"):
            return ans is not None
        if ans.lower() in ("q", "skip"):
            return False
        try:
            deg = step if ans == "+" else -step if ans == "-" else float(ans)
        except ValueError:
            print("  +, -, a number of degrees, Enter when done, q to skip")
            continue
        rig.jog(axis, deg)
        s = _wait_quiet(rig)
        print(f"  {axis} now {s.get(axis)}")


def cal_level(rig, phone, a):
    s = rig.status()
    if not Rig.is_homed(s) and not s.get("homed"):
        print("  pitch isn't homed: run the home step first")
        return
    if not confirm("  move to pitch 0?", a.yes, default=True):
        return
    rig.goto(pitch=0)
    _wait_quiet(rig)
    print("  check the level: the tilt zero mark lines up, or a spirit level on the level plug reads level")
    offset = a.pitch_offset
    if offset is None:
        done = _jog_loop(rig, "pitch", 0.2, "  jog until level (+/- = 0.2 deg, number = deg, Enter = level, q = skip): ", a.yes)
        if not done:
            print("  level not set (give --pitch-offset DEG to apply a measured offset without questions)")
            return
        st = rig.status()
        if int(st.get("api", 0)) >= 3:                 # fw 0.3.0: level here, no re-home
            try:
                r = rig.cmd(cmd="level_here")
                print(f"  {r.get('msg', r)}")
                print("  done: check the zero mark once more")
                return
            except RuntimeError as e:
                print(f"  {e}: falling back to pitch_home_deg + re-home")
        offset = float(st.get("pitch", 0))
    if abs(offset) < 0.05:
        print("  pitch 0 is level already")
        return
    cfg = rig.settings()
    old = float(cfg.get("pitch_home_deg", 90))
    new = round(old - offset, 3)
    if confirm(f"  level is at reported pitch {offset:+.2f}: set pitch_home_deg {old:g} -> {new:g} and re-home?", a.yes):
        rig.cmd(cmd="set", key="pitch_home_deg", value=new)
        rig.home("pitch")      # the new value only counts from the next homing
        rig.goto(pitch=0)
        _wait_quiet(rig)
        print("  done: check the zero mark once more")


def cal_yaw(rig, phone, a):
    if not confirm("  jog yaw +90 deg to check its direction?", a.yes, default=True):
        return
    rig.jog("yaw", 90)
    _wait_quiet(rig)
    ans = ask("  did the platter turn a quarter turn ANTICLOCKWISE seen from above? [Y/n] ", a.yes, "y")
    if ans is None:
        print("  check: +90 should be a quarter turn anticlockwise seen from above; if not, `set yaw_invert`")
    elif not ans.lower().startswith("y"):
        cfg = rig.settings()
        inv = not bool(cfg.get("yaw_invert"))
        if confirm(f"  set yaw_invert {int(inv)}?", a.yes):
            rig.jog("yaw", -90)
            _wait_quiet(rig)
            rig.cmd(cmd="set", key="yaw_invert", value=inv)
            print("  inverted: run this step again to check")
            return
        print("  (if it turned the wrong amount, check yaw_ratio and microsteps)")
    rig.goto(yaw=0)
    _wait_quiet(rig)
    print("  yaw 0: the arrow on the platter rim should point at the camera")
    if not _jog_loop(rig, "yaw", 1.0, "  jog until it does (+/- = 1 deg, number = deg, Enter = done, q = skip): ", a.yes):
        return
    s = rig.status()
    y = float(s.get("yaw", 0))
    if abs(y) < 0.05:
        return
    if s.get("yaw_home"):
        old = float(rig.settings().get("yaw_home_deg", 0))
        new = round(old - y, 3)
        if confirm(f"  set yaw_home_deg {old:g} -> {new:g} and re-home yaw?", a.yes):
            rig.cmd(cmd="set", key="yaw_home_deg", value=new)
            rig.home("yaw")
    elif confirm("  no yaw sensor: zero yaw here?", a.yes):
        rig.cmd(cmd="zero")


def cal_lock(rig, phone, a):
    print(f"  {a.app}: focus and exposure lock")
    for line in APPS[a.app]["lock"]:
        print(f"   - {line}")
    print("   - frame at the ring that shows the object largest; focus on its middle (the tilt axis)")


def shot_report(r: dict, profile: dict | None = None) -> list[Check]:
    """Grade one test photo for calibrate: EXIF, lens, exposure, sharpness, clipping."""
    c = []
    ex = r.get("exif") or {}
    c.append(Check("file", worst(f["level"] for f in r["flags"] if f["code"] in ("tiny", "truncated", "decode")),
                   f"{r['bytes'] / 1e6:.1f} MB" + (f", {r.get('width')} x {r.get('height')}" if r.get("width") else ""),
                   "the copy failed or the app saved something odd: try again" if any(
                       f["code"] in ("tiny", "truncated", "decode") for f in r["flags"]) else ""))
    if not ex:
        c.append(Check("EXIF", WARN, "none", "Open Camera: Settings > Photo settings: keep EXIF; Pixel Camera keeps it"))
        return c
    c.append(Check("EXIF", PASS, f"{ex.get('make', '')} {ex.get('model', '')}".strip() or "present", ""))
    f35, fl = ex.get("focal_length_35mm"), ex.get("focal_length")
    if fl is None:
        c.append(Check("focal length", WARN, "missing", ""))
    else:
        wide = f35 is not None and f35 < 20
        c.append(Check("focal length", FAIL if wide else PASS, f"{fl:.2f} mm" + (f" ({f35} mm equiv.)" if f35 else ""),
                       "that's the ultrawide (no autofocus): switch to the main lens, 1x" if wide else ""))
    dz = ex.get("digital_zoom")
    if dz and dz not in (0, 1, 1.0):
        c.append(Check("zoom", WARN, f"digital zoom {dz:g}x", "fine if planned (--zoom 2), but keep it for the whole scan"))
    et = ex.get("exposure_time")
    if et:
        c.append(Check("exposure time", WARN if et > 1 / 15 else PASS, f"1/{1 / et:.0f} s" if et < 1 else f"{et:g} s",
                       "long exposures pick up rig shake and OIS drift: brighter panels, or a longer settle" if et > 1 / 15 else ""))
    iso = ex.get("iso")
    if iso:
        c.append(Check("ISO", WARN if iso > 400 else PASS, f"{iso}", "noisy: raise the panel brightness and lower ISO" if iso > 400 else ""))
    if r.get("sharpness") is not None:
        s = r["sharpness"]
        c.append(Check("sharpness", WARN if s < 20 else PASS, f"variance of Laplacian {s:.1f} (middle of the frame)",
                       "looks soft: refocus on the object's middle, clean the lens, check the close focus" if s < 20 else ""))
        c.append(Check("highlights", WARN if r["clip_hi"] > CLIP_WARN else PASS, f"{r['clip_hi'] * 100:.2f} % clipped",
                       "lower exposure or panel brightness; re-null the polariser" if r["clip_hi"] > CLIP_WARN else ""))
        c.append(Check("exposure", WARN if r["p99"] < DARK_P99 else PASS, f"brightest 1 % at {r['p99']}/255, mean {r['mean']:.0f}",
                       "under-exposed: longer shutter or brighter panels" if r["p99"] < DARK_P99 else ""))
    else:
        c.append(Check("pixels", SKIP, "Pillow not installed", "pip install pillow numpy"))
    return c


def cal_shot(rig, phone, a):
    if phone is None:
        print("  no phone: give --phone (or --fake-phone)")
        return
    d = SCANS / "_calibrate"
    d.mkdir(parents=True, exist_ok=True)
    phone.connect()
    name = phone.shoot()
    dest = d / f"test_{time.strftime('%Y%m%d_%H%M%S')}{os.path.splitext(name)[1].lower() or '.jpg'}"
    phone.pull(name, dest)
    print(f"  test shot {name} -> {dest}")
    r = check_image(dest)
    print_checks(shot_report(r))


def cmd_calibrate(rig, phone, a) -> int:
    steps = a.steps or CAL_STEPS
    for st in steps:
        print(f"\n== {st}")
        try:
            {"sensors": cal_sensors, "home": cal_home, "level": cal_level, "yaw": cal_yaw,
             "lock": cal_lock, "shot": cal_shot}[st](rig, phone, a)
        except (RuntimeError, OSError, urllib.error.URLError) as e:
            print(f"  {st} stopped: {e}")
            if not confirm("  carry on with the next step?", a.yes):
                return 1
    return 0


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


def _row_time(st: dict, row: dict, prev: str | None) -> str:
    """ISO time of a shot. Older scans kept only HH:MM:SS: date from 'started'."""
    if row.get("t"):
        return row["t"]
    day = (st.get("started") or time.strftime("%Y-%m-%d"))[:10]
    t = f"{day}T{row.get('time', '00:00:00')}"
    if prev and t < prev:                      # went past midnight
        t = time.strftime("%Y-%m-%dT", time.localtime(time.mktime(time.strptime(day, "%Y-%m-%d")) + 86400)) \
            + row.get("time", "00:00:00")
    return t


def build_manifest(st: dict) -> dict:
    """manifest.json for tools/process.py: {"shots": [{"file", "yaw", "pitch", "t"}],
    "phone", "profile", "rig"}. file is relative to the scan folder; yaw in [0, 360)."""
    shots, prev = [], None
    for row in st["shots"]:
        t = _row_time(st, row, prev)
        prev = t
        shots.append({"file": row.get("file") or f"images/{local_name(row)}",
                      "yaw": round(float(row["yaw"]) % 360, 3), "pitch": round(float(row["pitch"]), 3), "t": t})
    return {"shots": shots, "phone": st.get("phone") or {}, "profile": st.get("profile") or {},
            "rig": st.get("rig") or {}}


def write_manifest(d: Path, st: dict) -> Path:
    tmp = d / "manifest.json.tmp"
    tmp.write_text(json.dumps(build_manifest(st), indent=1), encoding="utf-8")
    tmp.replace(d / "manifest.json")
    return d / "manifest.json"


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
    write_manifest(d, st)
    print(f"copied {n} photos to {d / 'images'}")


def live_check(path: Path, sharp_hist: list[float]) -> dict:
    """Quick check of a photo as it lands: size, truncation, EXIF, blur against
    the scan so far. Returns check_image's result with 'reshoot' set."""
    r = check_image(path)
    s = r.get("sharpness")
    if s is not None and len(sharp_hist) >= 5:
        med = sorted(sharp_hist)[len(sharp_hist) // 2]
        if med and s / med < BLUR_FAIL:
            r["flags"].append({"level": FAIL, "code": "blur", "text": f"sharpness {s / med:.0%} of the scan so far"})
            r["level"] = FAIL
    r["reshoot"] = any(f["level"] == FAIL and f["code"] in ("tiny", "truncated", "decode", "blur") for f in r["flags"])
    return r


def rig_info(rig: Rig, extra: dict | None = None) -> dict:
    info = {"url": rig.url, "yaw_positive": "anticlockwise seen from above",
            "pitch_zero": "camera level with the object", "angles": "degrees"}
    try:
        s = rig.status()
        info.update({"fw": s.get("fw"), "yaw_home": s.get("yaw_home"), "pitch_min": s.get("pitch_min"),
                     "pitch_max": s.get("pitch_max")})
    except Exception:
        pass
    info.update({k: v for k, v in (extra or {}).items() if v is not None})
    return info


def run_scan(rig: Rig, phone, name: str, profile: str | None, resume: bool, time_scale: float = 1.0,
             park: bool = True, check: bool = False, reshoots: int = 1, phone_info: dict | None = None,
             rig_extra: dict | None = None) -> Path:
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
    st["phone"] = {**(st.get("phone") or {}), **(phone_info or {}),
                   "model": getattr(phone, "model", "") or (st.get("phone") or {}).get("model", ""),
                   "serial": getattr(phone, "serial", ""), "app": getattr(phone, "app_name", "")}
    st["rig"] = {**(st.get("rig") or {}), **rig_info(rig, rig_extra)}
    left = total - len(st["shots"])
    print(f"{p.get('name')}: {total} photos ({left} to take), about {estimate_seconds(p) * left / max(1, total) / 60:.0f} min")
    rig.ensure_homed()
    t0 = time.time()
    sharp_hist = [s["check"]["sharpness"] for s in st["shots"] if (s.get("check") or {}).get("sharpness")]
    n_reshot = n_flagged = 0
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
                       "time": time.strftime("%H:%M:%S"), "t": time.strftime("%Y-%m-%dT%H:%M:%S")}
                if check:
                    for attempt in range(reshoots + 1):
                        dest = d / "images" / local_name(row)
                        phone.pull(row["phone_file"], dest)
                        r = live_check(dest, sharp_hist)
                        row["check"] = {"level": r["level"], "sharpness": r.get("sharpness"),
                                        "flags": [x["text"] for x in r["flags"]]}
                        if not r["reshoot"] or attempt == reshoots:
                            break
                        print(f"  {f}: {'; '.join(row['check']['flags'])}: shooting again")
                        dest.unlink(missing_ok=True)
                        row.setdefault("reshot", []).append(row["phone_file"])
                        time.sleep(p.get("settle_ms", 500) / 1000.0 / time_scale)
                        row["phone_file"] = f = phone.shoot()
                        n_reshot += 1
                    if row["check"].get("sharpness"):
                        sharp_hist.append(row["check"]["sharpness"])
                    if row["check"]["level"] != PASS:
                        n_flagged += 1
                    row["file"] = f"images/{local_name(row)}"
                st["shots"].append(row)
                save_state(d, st)
                n = len(st["shots"])
                el = time.time() - t0
                note = f"  [{row['check']['level']}]" if check and row["check"]["level"] != PASS else ""
                print(f"  {n}/{total}  ring {ring + 1} stop {stop + 1}  yaw {row['yaw']:7.2f}  pitch {row['pitch']:6.2f}  {f}"
                      f"  ({el / max(1, k + 1) * (len(stops) - k - 1) / 60:.0f} min left){note}")
    except KeyboardInterrupt:
        print("\nstopped: rig halted, carry on with --resume")
        try:
            rig.stop()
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
    el = time.time() - t0
    print(f"summary: {len(st['shots'])}/{total} photos in {el / 60:.1f} min"
          + (f", {n_reshot} reshot, {n_flagged} flagged" if check else "")
          + f"; check them with: python tools/scan.py check {d}")
    return d


# ------------------------------------------------------------------ command line
def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--rig", default="http://scanrig.local", help="rig URL (default http://scanrig.local)")
    common.add_argument("--host", help="rig host name or IP (instead of --rig)")
    common.add_argument("--phone", help="adb serial, e.g. 192.168.0.50:37123 (wireless) or the USB serial")
    common.add_argument("--app", choices=sorted(APPS), default="opencamera")
    common.add_argument("--key", default="KEYCODE_VOLUME_UP",
                        help="key that fires the shutter (KEYCODE_CAMERA also works in some apps)")
    common.add_argument("--fake-phone", action="store_true")
    common.add_argument("--yes", "-y", action="store_true", help="no questions: confirm moves, skip judgement prompts")
    common.add_argument("--phone-profile", default="pixel_8a_bare", help="cad/phones/<name>.json (or a path)")

    lens = argparse.ArgumentParser(add_help=False)
    lens.add_argument("--hfov", type=float, help="horizontal FOV across the sensor's long side, deg")
    lens.add_argument("--dfov", type=float, help="diagonal FOV, deg (what spec sheets quote)")
    lens.add_argument("--zoom", type=float, default=1.0, help="zoom (2 = 2x crop of the main camera)")

    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="action", required=True)

    sub.add_parser("setup", parents=[common], help="keep the screen awake and start the camera app")

    r = sub.add_parser("run", parents=[common], help="run a scan")
    r.add_argument("--name", required=True, help="scan name: folder scans/<name>")
    r.add_argument("--profile", help="rig profile (default: the rig's default)")
    r.add_argument("--resume", action="store_true")
    r.add_argument("--check", action="store_true", help="pull and check each photo as it lands, reshoot bad ones")
    r.add_argument("--reshoots", type=int, default=1, help="reshoots per stop with --check")
    r.add_argument("--distance", type=float, help="camera distance (rail scale, mm): recorded in manifest.json")
    r.add_argument("--time-scale", type=float, default=1.0, help=argparse.SUPPRESS)

    p = sub.add_parser("pull", parents=[common], help="copy the photos again")
    p.add_argument("--name", required=True)

    d = sub.add_parser("doctor", parents=[common], help="is everything ready to scan?")
    d.add_argument("--json", action="store_true", help="print the checks as JSON")

    pl = sub.add_parser("plan", parents=[common, lens], help="rings, yaw step, distance and a profile for an object")
    pl.add_argument("--len", type=float, help="object length, mm")
    pl.add_argument("--w", type=float, help="object width, mm")
    pl.add_argument("--h", type=float, help="object height, mm")
    pl.add_argument("--size", help="LxWxH in mm (or one number: the largest dimension)")
    pl.add_argument("--overlap", type=float, default=0.75, help="target overlap, 0.7-0.8 (default 0.75)")
    pl.add_argument("--fill", type=float, default=0.7, help="frame fill, 0.6-0.8 (default 0.7)")
    pl.add_argument("--distance", type=float, help="camera distance you'll use (default: recommend one)")
    pl.add_argument("--pitch-lo", type=float, default=-30.0)
    pl.add_argument("--pitch-hi", type=float, default=60.0)
    pl.add_argument("--top", action="store_true", help="add a ring at +90 (top down)")
    pl.add_argument("--orientation", choices=["landscape", "portrait"])
    pl.add_argument("--fnum", type=float, help="lens f-number (DoF)")
    pl.add_argument("--sensor-diag", type=float, help="sensor diagonal, mm (DoF)")
    pl.add_argument("--close-focus", type=float, help="closest sharp distance, mm")
    pl.add_argument("--coc-px", type=float, default=2.0, help="acceptable blur for the DoF, pixels (default 2)")
    pl.add_argument("--window", type=float, default=48.0, help=argparse.SUPPRESS)
    pl.add_argument("--same-step", action="store_true",
                    help="one yaw step for every ring (no ring_steps: firmware older than 0.3.0)")
    pl.add_argument("--name", help="profile name (letters, digits, space, - _; max 24)")
    pl.add_argument("--settle-ms", type=int)
    pl.add_argument("--post-shot-ms", type=int)
    pl.add_argument("--out", help="write the profile JSON here")
    pl.add_argument("--upload", action="store_true", help="save the profile on the rig")
    pl.add_argument("--make-default", action="store_true", help="and make it the rig's default")
    pl.add_argument("--offline", action="store_true", help="don't ask the rig for limits and timing")
    pl.add_argument("--json", action="store_true")

    am = sub.add_parser("aim", parents=[common, lens], help="pitch 0 / yaw 0 and a centring preview")
    am.add_argument("--distance", type=float, help="current rail reading, mm (for mm hints)")
    am.add_argument("--no-move", action="store_true", help="don't move the rig")
    am.add_argument("--no-scrcpy", action="store_true")
    am.add_argument("--watch", type=float, default=0, help="refresh the screenshot every N s (Ctrl-C ends)")
    am.add_argument("--out", help="folder for aim.png (default scans/_aim)")

    ca = sub.add_parser("calibrate", parents=[common], help="guided home / level / yaw / lock / test shot")
    ca.add_argument("steps", nargs="*", choices=CAL_STEPS + [[]], metavar="step",
                    help=f"any of {', '.join(CAL_STEPS)} (default: all, in that order)")
    ca.add_argument("--axis", choices=["all", "pitch", "yaw"], default="all", help="axes for the home step")
    ca.add_argument("--pitch-offset", type=float, help="measured reported pitch at true level: apply without jogging")
    ca.add_argument("--watch", type=float, default=15.0, help="seconds to watch the home sensors")

    ch = sub.add_parser("check", help="check every photo of a scan, write check.json")
    ch.add_argument("scan", help="scan folder, or a name under scans/")
    ch.add_argument("--json", action="store_true")

    mf = sub.add_parser("manifest", help="(re)write manifest.json from scan.json")
    mf.add_argument("scan", help="scan folder, or a name under scans/")
    return ap


def _scan_path(s: str) -> Path:
    p = Path(s)
    return p if p.is_dir() else SCANS / s


def main(argv=None, rig: Rig | None = None, phone=None):
    a = build_parser().parse_args(argv)
    if a.action == "check":
        d = _scan_path(a.scan)
        if not d.is_dir():
            raise SystemExit(f"no scan folder {d}")
        rep = check_scan(d)
        print(json.dumps(rep, indent=1) if a.json else "", end="" if not a.json else "\n")
        if not a.json:
            print_check_report(rep)
            print(f"wrote {d / 'check.json'}")
        return 1 if rep["summary"]["fail"] else 0
    if a.action == "manifest":
        d = _scan_path(a.scan)
        st = json.loads((d / "scan.json").read_text(encoding="utf-8"))
        print(f"wrote {write_manifest(d, st)}")
        return 0
    rig = rig or Rig(rig_url(a), timeout=3.0 if a.action in ("doctor", "plan") else 5.0)
    if a.action == "doctor":
        checks = run_doctor(rig, a)
        if a.json:
            print(json.dumps([c._asdict() for c in checks], indent=1))
            return 1 if worst(c.level for c in checks) == FAIL else 0
        print(f"doctor: rig {rig.url}, phone {a.phone or ('fake' if a.fake_phone else 'auto')}, app {a.app}")
        return 1 if print_checks(checks) == FAIL else 0
    if a.action == "plan":
        prof, ppath = load_phone_profile(a.phone_profile)
        try:
            cam = camera_params(prof, a.hfov, a.dfov, a.zoom, a.orientation, a.fnum, a.sensor_diag, a.close_focus)
        except ValueError as e:
            raise SystemExit(str(e))
        limits, base, src = rig_defaults(None if a.offline else rig)
        base = dict(base or {})
        if a.settle_ms is not None:
            base["settle_ms"] = a.settle_ms
        if a.post_shot_ms is not None:
            base["post_shot_ms"] = a.post_shot_ms
        try:
            res = plan_scan(parse_size(a), cam, a.overlap, a.fill, a.distance, (a.pitch_lo, a.pitch_hi), limits,
                            read_rail(), a.window, a.coc_px, a.top, base, a.name,
                            per_ring_steps=not a.same_step)
        except ValueError as e:
            raise SystemExit(str(e))
        if a.json:
            print(json.dumps(res, indent=1))
        else:
            print_plan(res, prof.get("name", "") if prof else "")
            print(f"  ({src})")
            print("profile:\n  " + json.dumps(res["profile"]))
        if res["profile_errors"]:
            return 1
        if a.out:
            Path(a.out).write_text(json.dumps(res["profile"], indent=1), encoding="utf-8")
            print(f"wrote {a.out}")
        if a.upload:
            print(rig.save_profile(res["profile"], a.make_default))
        return 0
    if a.action == "aim":
        return cmd_aim(rig, make_phone(a, required=False) if phone is None else phone, a)
    if a.action == "calibrate":
        ph = phone if phone is not None else make_phone(a, required=False) if ("shot" in (a.steps or CAL_STEPS)) else None
        return cmd_calibrate(rig, ph, a)
    phone = phone or make_phone(a)
    if a.action == "setup":
        phone.setup()
        return 0
    if a.action == "pull":
        d = scan_dir(a.name)
        pull_all(phone, d, json.loads((d / "scan.json").read_text(encoding="utf-8")))
        return 0
    pprof, ppath = load_phone_profile(a.phone_profile)
    pinfo = {"profile": ppath.stem if ppath else a.phone_profile, "name": pprof.get("name", "")}
    try:
        c = camera_params(pprof)
        pinfo["camera"] = {"hfov_deg": round(c["hfov"], 2), "vfov_deg": round(c["vfov"], 2),
                           "orientation": c["orientation"], "source": c["source"]}
    except ValueError:
        pass
    d = run_scan(rig, phone, a.name, a.profile, a.resume, a.time_scale, check=a.check, reshoots=a.reshoots,
                 phone_info=pinfo, rig_extra={"camera_distance_mm": a.distance})
    print(f"done: {d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
