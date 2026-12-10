#!/usr/bin/env python3
"""Photos to a checked mesh: COLMAP (alignment) + OpenMVS (dense, mesh, texture), all on the CPU.

Runs on a folder that tools/scan.py made (scans/<name>/images/ + poses.csv + scan.json),
or on any folder of JPEGs. Every step leaves its output in <scan_dir>/process/, logs to
process/log.txt with timings, and is skipped on --resume if its output is already there.
The end result is process/report.md (+ report.json) with PASS / WARN / FAIL and advice.

  python tools/process.py doctor   [--colmap PATH] [--openmvs-dir DIR]
  python tools/process.py run      <scan_dir> [--quality low|medium|high] [--mask] [--scale-mm 50] [--resume]
                                   [--expect 76x31] [--priors auto|mapper|align|off] [--targets cad/targets.json]
  python tools/process.py report   <scan_dir>
  python tools/process.py scale    <scan_dir> --mm 50 --model-dist 0.4213

  <scan_dir> is a path, or a scan name (looked up in scans/<name>).
  COLMAP:  --colmap PATH, or COLMAP_EXE, or colmap on the PATH (bin\\colmap.exe of the Windows zip)
  OpenMVS: --openmvs-dir DIR, or OPENMVS_DIR, or the binaries on the PATH

Standard library only. Optional: numpy + Pillow (blur/exposure checks, masks, faster mesh
checks), opencv-contrib-python (ArUco target detection), trimesh (watertight check).
See docs/processing.md.
"""
from __future__ import annotations

import argparse
import csv
import functools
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
from collections import Counter, deque
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCANS = ROOT / "scans"

IMAGE_EXT = (".jpg", ".jpeg")
OPENMVS_BINS = ("InterfaceCOLMAP", "DensifyPointCloud", "ReconstructMesh", "RefineMesh", "TextureMesh")

# what each --quality means: SIFT image size, undistorted image size (0 = full size),
# OpenMVS resolution levels (each level halves the image), and whether RefineMesh runs
QUALITY = {
    # draft: alignment only (a few minutes on the CPU) to check the photos on the bench before a full run
    "draft":  dict(sift_max=1600, undistort_max=2000, dense_level=2, texture_level=2, refine=False, refine_level=2,
                   sparse_only=True),
    "low":    dict(sift_max=1600, undistort_max=2000, dense_level=2, texture_level=2, refine=False, refine_level=2),
    "medium": dict(sift_max=2400, undistort_max=3200, dense_level=2, texture_level=1, refine=False, refine_level=2),
    "high":   dict(sift_max=3200, undistort_max=0,    dense_level=1, texture_level=0, refine=True,  refine_level=1),
}
EXHAUSTIVE_MAX = 300          # above this many photos, match by pose pairs (or sequentially)

# validity criteria (docs/processing.md, "Reading the report")
THRESH = {
    "registered_pct": (95.0, 80.0),     # >= pass, >= warn, else fail
    "reproj_px": (1.0, 2.0),            # < pass, < warn, else fail
    "points": (5000, 1000),             # >= pass, >= warn
    "track_len": (3.0, 2.5),            # >= pass, >= warn
    "pose_deg": (1.5, 4.0),             # median |model - rig| relative angle: < pass, < warn
    "edge_mm": (0.5, 1.0),              # median mesh edge (mm): < pass, < warn (0.4 nozzle can't print finer)
    "photos": (40, 20),                 # >= pass, >= warn (coverage is judged by registration + pose checks)
    "blurry_frac": (0.05, 0.25),        # <= pass, <= warn
    "faces": 50000,                     # fewer: warn
    "sphere_rms_pct": 2.0,              # camera-distance scale: fit worse than this: warn
}
GRADES = ("PASS", "WARN", "FAIL")

INSTALL_HINTS = {
    "colmap": "COLMAP: download the Windows *no-CUDA* zip from https://github.com/colmap/colmap/releases, "
              "unzip to C:\\Tools\\COLMAP, then  setx COLMAP_EXE C:\\Tools\\COLMAP\\bin\\colmap.exe  (new terminal after)",
    "openmvs": "OpenMVS: download the Windows x64 release from https://github.com/cdcseacave/openMVS/releases, "
               "unzip to C:\\Tools\\OpenMVS, then  setx OPENMVS_DIR C:\\Tools\\OpenMVS  (new terminal after)",
    "numpy": "pip install numpy pillow   (blur/exposure checks, masks)",
    "cv2": "pip install opencv-contrib-python   (ArUco/AprilTag target detection; optional)",
    "trimesh": "pip install trimesh   (watertight check; optional, a built-in check is used otherwise)",
}


# ====================================================================== optional imports
def _np():
    try:
        import numpy
        return numpy
    except Exception:
        return None


def _pil():
    try:
        from PIL import Image, ImageFilter, ImageStat
        return Image, ImageFilter, ImageStat
    except Exception:
        return None


def _module_version(name: str) -> str | None:
    try:
        m = __import__(name)
        return getattr(m, "__version__", "yes")
    except Exception:
        return None


def fmt_dur(s: float) -> str:
    s = int(round(s))
    if s < 60:
        return f"{s}s"
    if s < 3600:
        return f"{s // 60}m{s % 60:02d}s"
    return f"{s // 3600}h{(s % 3600) // 60:02d}m"


def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def write_json(path: Path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, default=str), encoding="utf-8")
    tmp.replace(path)


def read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


# ====================================================================== finding the tools
def _exe_in_dir(d: Path, name: str) -> Path | None:
    for sub in ("", "bin", "Release", "bin/x64/Release", "vc17/x64/Release"):
        for n in (name + ".exe", name):
            p = d / sub / n if sub else d / n
            if p.is_file():
                return p
    return None


def find_colmap(arg: str | None = None, env=os.environ) -> tuple[str | None, str]:
    """(path, how it was found). Prefers bin/colmap.exe over COLMAP.bat (see colmap_env)."""
    cands = []
    if arg:
        cands.append((arg, "--colmap"))
    if env.get("COLMAP_EXE"):
        cands.append((env["COLMAP_EXE"], "COLMAP_EXE"))
    for n in ("colmap", "COLMAP.bat"):
        w = shutil.which(n)
        if w:
            cands.append((w, "PATH"))
    for d in (r"C:\Tools\COLMAP", r"C:\COLMAP", r"C:\Program Files\COLMAP",
              str(Path(env.get("LOCALAPPDATA", "")) / "COLMAP"), str(Path.home() / "COLMAP")):
        cands.append((d, "default folder"))
    for c, how in cands:
        p = Path(c)
        if p.is_dir():
            e = _exe_in_dir(p, "colmap")
            if e:
                return str(e), how
            continue
        if p.is_file():
            if p.suffix.lower() == ".bat":
                e = _exe_in_dir(p.parent, "colmap")
                return str(e or p), how
            return str(p), how
    return None, ""


def find_openmvs(arg: str | None = None, env=os.environ) -> dict[str, str | None]:
    dirs = []
    if arg:
        dirs.append(Path(arg))
    if env.get("OPENMVS_DIR"):
        dirs.append(Path(env["OPENMVS_DIR"]))
    out = {}
    for b in OPENMVS_BINS:
        found = None
        for d in dirs:
            found = _exe_in_dir(d, b)
            if found:
                break
        if not found and shutil.which(b):
            found = Path(shutil.which(b))
        if not found:
            for d in (r"C:\Tools\OpenMVS", r"C:\OpenMVS", r"C:\Program Files\OpenMVS", str(Path.home() / "OpenMVS")):
                found = _exe_in_dir(Path(d), b)
                if found:
                    break
        out[b] = str(found) if found else None
    return out


def colmap_env(colmap: str | None, base=None) -> dict:
    """The Windows zip's COLMAP.bat puts <root>/lib on the PATH before running bin/colmap.exe:
    do the same so the DLLs are found when we call colmap.exe directly."""
    env = dict(base if base is not None else os.environ)
    if colmap:
        exe = Path(colmap)
        root = exe.parent.parent if exe.parent.name.lower() == "bin" else exe.parent
        extra = [str(d) for d in (root / "lib", exe.parent) if d.is_dir()]
        if extra:
            env["PATH"] = os.pathsep.join(extra + [env.get("PATH", "")])
    return env


def probe(cmd: list[str], env=None, timeout=30) -> str | None:
    """Run a tool just to read its help/version text. None if it won't run."""
    # The Windows OpenMVS 2.4 binaries print nothing to stdout: their output goes to a
    # <Tool>-<id>.log file in the working folder. Run in a throw-away folder and read that.
    import tempfile
    try:
        with tempfile.TemporaryDirectory(prefix="process_probe_") as tmp:
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=timeout, env=env, cwd=tmp)
            text = (r.stdout or "") + (r.stderr or "")
            if not text.strip():
                for lg in sorted(Path(tmp).glob("*.log")):
                    text += lg.read_text(encoding="utf-8", errors="replace")
            return text
    except (OSError, subprocess.SubprocessError):
        return None


def colmap_version(text: str | None) -> str | None:
    m = re.search(r"COLMAP\s+(\d+\.\d+(?:\.\d+)?)", text or "")
    return m.group(1) if m else None


def openmvs_version(text: str | None) -> str | None:
    m = re.search(r"OpenMVS[^\n]*?v?(\d+\.\d+(?:\.\d+)?)", text or "")
    return m.group(1) if m else None


@dataclass
class Tools:
    colmap: str | None = None
    openmvs: dict = field(default_factory=dict)
    env: dict | None = None
    helps: dict = field(default_factory=dict)       # cache: key -> help text (None = unknown)
    prober: object = probe

    @classmethod
    def find(cls, colmap_arg=None, openmvs_arg=None):
        c, _ = find_colmap(colmap_arg)
        return cls(colmap=c, openmvs=find_openmvs(openmvs_arg), env=colmap_env(c))

    def help(self, key: str) -> str | None:
        """Help text of a COLMAP command ('colmap:feature_extractor') or an OpenMVS binary."""
        if key not in self.helps:
            text = None
            if key.startswith("colmap:") and self.colmap:
                text = self.prober([self.colmap, key.split(":", 1)[1], "-h"], env=self.env)
            elif self.openmvs.get(key):
                text = self.prober([self.openmvs[key], "--help"], env=self.env)
            self.helps[key] = text
        return self.helps[key]

    def versions(self) -> dict:
        v = {"colmap": None, "openmvs": None}
        if self.colmap:
            v["colmap"] = colmap_version(self.prober([self.colmap, "help"], env=self.env))
        for b in OPENMVS_BINS:
            if self.openmvs.get(b):
                v["openmvs"] = openmvs_version(self.help(b))
                break
        return v


# ====================================================================== machine checks
def ram_gb() -> tuple[float | None, float | None]:
    """(total, free) in GB, or None if unknown."""
    try:
        if os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.ullTotalPhys / 1e9, m.ullAvailPhys / 1e9
        info = {}
        for line in Path("/proc/meminfo").read_text().splitlines():
            k, v = line.split(":", 1)
            info[k] = int(v.split()[0]) * 1024
        return info["MemTotal"] / 1e9, info.get("MemAvailable", info.get("MemFree", 0)) / 1e9
    except Exception:
        return None, None


def doctor(colmap_arg=None, openmvs_arg=None, where: Path | None = None, out=print) -> int:
    t = Tools.find(colmap_arg, openmvs_arg)
    c_path, how = find_colmap(colmap_arg)
    problems, hints = [], []
    out("Processing tools (COLMAP + OpenMVS, CPU)")
    if t.colmap:
        ver = colmap_version(t.prober([t.colmap, "help"], env=t.env))
        out(f"  COLMAP             {t.colmap}  ({'COLMAP ' + ver if ver else 'version unknown: does it run?'})  [{how}]")
        h = t.help("colmap:feature_extractor") or ""
        if "use_gpu" in h:
            out("                     CPU flags: " + ("FeatureExtraction.*" if "--FeatureExtraction.use_gpu" in h
                                                    else "SiftExtraction.*"))
    else:
        out("  COLMAP             MISSING")
        problems.append("COLMAP")
        hints.append(INSTALL_HINTS["colmap"])
    mvs_missing = [b for b in OPENMVS_BINS if not t.openmvs.get(b)]
    for b in OPENMVS_BINS:
        p = t.openmvs.get(b)
        if p:
            ver = openmvs_version(t.help(b))
            cpu = "  (--cuda-device -2 for CPU)" if "cuda-device" in (t.help(b) or "") else ""
            out(f"  {b:<18} {p}  ({'v' + ver if ver else 'version unknown'}){cpu}")
        else:
            out(f"  {b:<18} MISSING")
    if mvs_missing:
        problems.append("OpenMVS (" + ", ".join(mvs_missing) + ")")
        hints.append(INSTALL_HINTS["openmvs"])
    out("Python")
    out(f"  python             {sys.version.split()[0]}")
    for mod, label, hint in (("numpy", "numpy", "numpy"), ("PIL", "Pillow", "numpy"), ("cv2", "opencv", "cv2"),
                             ("trimesh", "trimesh", "trimesh")):
        v = _module_version(mod)
        extra = ""
        if mod == "cv2" and v:
            try:
                import cv2
                extra = "  (ArUco available)" if hasattr(cv2, "aruco") else "  (no ArUco: install opencv-contrib-python)"
            except Exception:
                pass
        out(f"  {label:<18} {v if v else 'not installed (optional)'}{extra}")
        if not v:
            hints.append(INSTALL_HINTS[hint])
    out("Machine")
    out(f"  CPU threads        {os.cpu_count()}")
    tot, free = ram_gb()
    if tot:
        out(f"  RAM                {tot:.1f} GB total, {free:.1f} GB free")
        if tot < 8:
            out("                     WARNING: under 8 GB: use --quality low and fewer photos")
    else:
        out("  RAM                unknown")
    where = where or (SCANS if SCANS.exists() else ROOT)
    try:
        du = shutil.disk_usage(where)
        gb = du.free / 1e9
        flag = "" if gb >= 30 else ("  WARNING: under 30 GB: OpenMVS depth maps need 20-60 MB per photo"
                                    if gb >= 10 else "  TOO LOW: free some space before a dense run")
        out(f"  Disk free          {gb:.0f} GB on {Path(where).anchor or where}{flag}")
        if gb < 10:
            problems.append("disk space")
    except OSError:
        pass
    out("  GPU                not used: everything runs on the CPU (the Quadro K4000 is CUDA 3.0, too old)")
    if problems:
        out("\nMissing: " + "; ".join(problems))
    seen = set()
    for h in hints:
        if h not in seen:
            out("  - " + h)
            seen.add(h)
    if not problems:
        out("\nReady: python tools/process.py run <scan_dir>")
    return 1 if problems else 0


# ====================================================================== scan metadata
POSE_RE = re.compile(r"_r(\d+)_y(\d+(?:\.\d+)?)_p([+-]?\d+(?:\.\d+)?)")


def list_images(scan_dir: Path) -> tuple[Path, list[Path]]:
    """(image folder, sorted JPEGs). scan.py puts them in images/; a plain folder of JPEGs works too."""
    for d in (scan_dir / "images", scan_dir):
        if d.is_dir():
            imgs = sorted(p for p in d.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXT)
            if imgs:
                return d, imgs
    return scan_dir / "images", []


def load_scan_meta(scan_dir: Path, names: list[str] | None = None) -> dict:
    """Pose per photo (yaw, pitch, ring) plus the profile and camera distance. Sources, later ones
    winning: scan.json, poses.csv, manifest.json (written by scan.py for this tool), then the
    angles in the file names for anything still missing."""
    meta = {"profile": None, "poses": {}, "shots_recorded": None, "planned": None,
            "camera_distance_mm": None, "source": None}
    st = read_json(scan_dir / "scan.json")
    if isinstance(st, dict):
        meta["profile"] = st.get("profile")
        shots = st.get("shots") or []
        meta["shots_recorded"] = len(shots)
        for s in shots:
            f = Path(s.get("file") or "").name
            if f:
                meta["poses"][f] = {"yaw": float(s["yaw"]), "pitch": float(s["pitch"]), "ring": s.get("ring")}
        for src in (st, st.get("profile") or {}, st.get("rig") or {}):
            if src.get("camera_distance_mm"):
                meta["camera_distance_mm"] = float(src["camera_distance_mm"])
        if meta["poses"]:
            meta["source"] = "scan.json"
    pc = scan_dir / "poses.csv"
    if pc.exists():
        try:
            with open(pc, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    name = Path(row.get("file") or "").name
                    if name:
                        meta["poses"][name] = {"yaw": float(row["yaw_deg"]), "pitch": float(row["pitch_deg"]),
                                               "ring": int(row["ring"]) if row.get("ring") else None}
            meta["source"] = "poses.csv"
        except (KeyError, ValueError) as e:
            meta["poses_error"] = f"poses.csv unreadable: {e}"
    man = read_json(scan_dir / "manifest.json")
    if isinstance(man, dict) and man.get("shots"):
        try:
            for s in man["shots"]:
                name = Path(s["file"]).name
                old = meta["poses"].get(name) or {}
                meta["poses"][name] = {"yaw": float(s["yaw"]), "pitch": float(s["pitch"]), "ring": old.get("ring")}
            meta["shots_recorded"] = len(man["shots"])
            meta["profile"] = man.get("profile") or meta["profile"]
            if (man.get("rig") or {}).get("camera_distance_mm"):
                meta["camera_distance_mm"] = float(man["rig"]["camera_distance_mm"])
            meta["source"] = "manifest.json"
        except (KeyError, TypeError, ValueError) as e:
            meta["poses_error"] = f"manifest.json unreadable: {e}"
    for n in set(names or []) | set(meta["poses"]):
        m = POSE_RE.search(n)
        if not m:
            continue
        if n not in meta["poses"]:
            meta["poses"][n] = {"yaw": float(m.group(2)), "pitch": float(m.group(3)), "ring": int(m.group(1))}
            meta["source"] = meta["source"] or "file names"
        elif meta["poses"][n].get("ring") is None:
            meta["poses"][n]["ring"] = int(m.group(1))
    # still no ring: one ring per distinct pitch (to the nearest 0.5 deg)
    levels = sorted({round(v["pitch"] * 2) for v in meta["poses"].values() if v.get("ring") is None})
    for v in meta["poses"].values():
        if v.get("ring") is None:
            v["ring"] = levels.index(round(v["pitch"] * 2))
    p = meta["profile"]
    if isinstance(p, dict) and p.get("rings") and p.get("yaw_step"):
        meta["planned"] = max(1, round(360 / float(p["yaw_step"]))) * len(p["rings"]) * int(p.get("shots", 1))
    return meta


# ====================================================================== JPEG / EXIF (pure Python)
EXIF_TAGS = {0x010F: "make", 0x0110: "model", 0x0112: "orientation", 0x829A: "exposure_time",
             0x829D: "f_number", 0x8827: "iso", 0x9003: "datetime", 0x920A: "focal_length",
             0xA404: "digital_zoom", 0xA405: "focal_length_35mm"}
_TIFF_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8}


def parse_tiff_exif(b: bytes) -> dict:
    if b[:2] == b"II":
        e = "<"
    elif b[:2] == b"MM":
        e = ">"
    else:
        return {}
    if len(b) < 8 or struct.unpack(e + "H", b[2:4])[0] != 42:
        return {}
    out = {}

    def ifd(off, depth):
        if depth > 3 or off < 8 or off + 2 > len(b):
            return
        n = struct.unpack(e + "H", b[off:off + 2])[0]
        for i in range(n):
            ent = off + 2 + 12 * i
            if ent + 12 > len(b):
                return
            tag, typ, cnt = struct.unpack(e + "HHI", b[ent:ent + 8])
            size = _TIFF_SIZES.get(typ)
            if not size or cnt == 0:
                continue
            total = size * cnt
            voff = ent + 8 if total <= 4 else struct.unpack(e + "I", b[ent + 8:ent + 12])[0]
            if voff + total > len(b):
                continue
            raw = b[voff:voff + total]
            if tag == 0x8769:                                   # Exif sub-IFD
                ifd(struct.unpack(e + "I", raw[:4])[0], depth + 1)
                continue
            key = EXIF_TAGS.get(tag)
            if not key:
                continue
            if typ == 2:
                val = raw.split(b"\0")[0].decode("ascii", "replace").strip()
            elif typ == 3:
                val = struct.unpack(e + "H", raw[:2])[0]
            elif typ == 4:
                val = struct.unpack(e + "I", raw[:4])[0]
            elif typ == 9:
                val = struct.unpack(e + "i", raw[:4])[0]
            elif typ in (5, 10):
                num, den = struct.unpack(e + ("II" if typ == 5 else "ii"), raw[:8])
                val = num / den if den else None
            else:
                val = raw[0]
            out[key] = val

    ifd(struct.unpack(e + "I", b[4:8])[0], 0)
    return out


def read_jpeg_info(path: Path) -> dict:
    """Width/height from the SOF marker and the EXIF fields we care about. {'jpeg': False} if not a JPEG."""
    info = {"jpeg": False}
    try:
        with open(path, "rb") as f:
            if f.read(2) != b"\xff\xd8":
                return info
            while True:
                b = f.read(1)
                if not b:
                    break
                if b != b"\xff":
                    continue
                m = f.read(1)
                while m == b"\xff":
                    m = f.read(1)
                if not m:
                    break
                mk = m[0]
                if mk in (0xD8, 0x01) or 0xD0 <= mk <= 0xD7:
                    continue
                if mk in (0xD9, 0xDA):                          # end, or start of scan: header done
                    break
                ln = f.read(2)
                if len(ln) < 2:
                    break
                n = struct.unpack(">H", ln)[0] - 2
                if mk == 0xE1:
                    payload = f.read(n)
                    if payload.startswith(b"Exif\0\0") and "exif" not in info:
                        info["exif"] = parse_tiff_exif(payload[6:])
                elif 0xC0 <= mk <= 0xCF and mk not in (0xC4, 0xC8, 0xCC):
                    payload = f.read(n)
                    if len(payload) >= 5:
                        info["height"], info["width"] = struct.unpack(">HH", payload[1:5])
                        info["jpeg"] = True
                else:
                    f.seek(n, 1)
    except OSError:
        pass
    info.setdefault("exif", {})
    return info


def focal_px_from_exif(exif: dict, width: int, height: int) -> float | None:
    """Focal length in pixels from FocalLengthIn35mmFilm (35 mm diagonal = 43.27 mm)."""
    f35 = exif.get("focal_length_35mm")
    if not f35 or not width or not height:
        return None
    return float(f35) * math.hypot(width, height) / math.hypot(36, 24)


# ====================================================================== image checks
def pixel_stats(path: Path) -> dict | None:
    """Blur (variance of Laplacian, 90th percentile over 8x8 tiles so the object, not the empty
    background, decides), mean brightness and a 256-bit difference hash. None without Pillow."""
    pil = _pil()
    if not pil:
        return None
    Image, ImageFilter, ImageStat = pil
    try:
        im = Image.open(path)
        im.draft("L", (1024, 1024))                     # fast DCT-scaled decode for big JPEGs
        im = im.convert("L")
        im.thumbnail((1024, 1024))
    except Exception as e:
        return {"error": str(e)}
    mean = ImageStat.Stat(im).mean[0]
    small = im.resize((17, 16)).tobytes()
    dh = 0
    for y in range(16):
        for x in range(16):
            dh = (dh << 1) | (small[y * 17 + x + 1] > small[y * 17 + x])
    np = _np()
    if np is not None:
        a = np.asarray(im, dtype=np.float32)
        lap = 4 * a[1:-1, 1:-1] - a[:-2, 1:-1] - a[2:, 1:-1] - a[1:-1, :-2] - a[1:-1, 2:]
        th, tw = lap.shape[0] // 8, lap.shape[1] // 8
        tiles = lap[:th * 8, :tw * 8].reshape(8, th, 8, tw).var(axis=(1, 3))
        blur = float(np.percentile(tiles, 90))
    else:
        lap = im.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], scale=1, offset=128))
        w, h = lap.size
        vs = sorted(ImageStat.Stat(lap.crop((i * w // 8, j * h // 8, (i + 1) * w // 8, (j + 1) * h // 8))).var[0]
                    for i in range(8) for j in range(8))
        blur = vs[int(0.9 * (len(vs) - 1))]
    return {"blur": blur, "mean": mean, "dhash": f"{dh:064x}"}


def _sha1(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _median(xs):
    s = sorted(xs)
    n = len(s)
    if not n:
        return None
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def check_images(paths: list[Path], meta: dict | None = None, progress=None) -> dict:
    """Per-photo facts and a summary: count, sizes, EXIF focal/exposure, duplicates, blur, brightness."""
    meta = meta or {}
    per = []
    for i, p in enumerate(paths):
        info = read_jpeg_info(p)
        row = {"name": p.name, "jpeg": info["jpeg"], "width": info.get("width"), "height": info.get("height"),
               **{k: info["exif"].get(k) for k in EXIF_TAGS.values()}}
        row["sha1"] = _sha1(p)
        if info["jpeg"]:
            ps = pixel_stats(p)
            if ps and "error" in ps:
                row["jpeg"] = False
                row["error"] = ps["error"]
            elif ps:
                row.update(ps)
        per.append(row)
        if progress and (i + 1) % 25 == 0:
            progress(f"  checked {i + 1}/{len(paths)} photos")
    ok = [r for r in per if r["jpeg"]]
    s = {"count": len(per), "readable": len(ok), "unreadable": [r["name"] for r in per if not r["jpeg"]]}
    s["sizes"] = dict(Counter(f"{r['width']}x{r['height']}" for r in ok))

    def values(key, fmt=lambda v: v):
        c = Counter(fmt(r[key]) for r in ok if r.get(key) is not None)
        return {str(k): v for k, v in c.items()}, sum(1 for r in ok if r.get(key) is None)

    s["focal"], s["focal_missing"] = values("focal_length", lambda v: round(v, 2))
    s["focal35"], _ = values("focal_length_35mm")
    s["zoom"], _ = values("digital_zoom", lambda v: round(v, 2))
    s["exposure_time"], _ = values("exposure_time", lambda v: f"1/{round(1 / v)}" if v and v < 1 else v)
    s["iso"], _ = values("iso")
    s["orientation"], _ = values("orientation")
    s["camera"] = sorted({f"{r.get('make') or ''} {r.get('model') or ''}".strip() for r in ok} - {""})
    # duplicates: identical files; near-identical neighbours (did the rig move?)
    by_hash = {}
    for r in per:
        by_hash.setdefault(r["sha1"], []).append(r["name"])
    s["duplicates"] = [v for v in by_hash.values() if len(v) > 1]
    near = []
    for a, b in zip(ok, ok[1:]):
        if a.get("dhash") and b.get("dhash") and a["sha1"] != b["sha1"]:
            if bin(int(a["dhash"], 16) ^ int(b["dhash"], 16)).count("1") <= 2:
                near.append([a["name"], b["name"]])
    s["near_duplicates"] = near
    blurs = [r["blur"] for r in ok if r.get("blur") is not None]
    if blurs:
        med = _median(blurs)
        thr = 0.5 * med
        s["blur"] = {"available": True, "median": round(med, 1), "threshold": round(thr, 1),
                     "blurry": [r["name"] for r in ok if r.get("blur") is not None and r["blur"] < thr]}
    else:
        s["blur"] = {"available": False, "blurry": []}
    means = [r["mean"] for r in ok if r.get("mean") is not None]
    if means:
        med = _median(means)
        s["brightness"] = {"median": round(med, 1), "min": round(min(means), 1), "max": round(max(means), 1),
                           "outliers": [r["name"] for r in ok if r.get("mean") is not None and med > 0
                                        and abs(r["mean"] - med) / med > 0.25]}
    else:
        s["brightness"] = None
    s["expected"] = meta.get("shots_recorded")
    s["planned"] = meta.get("planned")
    poses = meta.get("poses") or {}
    s["with_pose"] = sum(1 for r in per if r["name"] in poses)
    return {"summary": s, "images": per}


def usable_images(result: dict, skip_blurry=False) -> list[str]:
    s = result["summary"]
    drop = set(s["unreadable"])
    for group in s["duplicates"]:
        drop.update(group[1:])                              # keep the first of identical files
    if skip_blurry:
        drop.update(s["blur"]["blurry"])
    return [r["name"] for r in result["images"] if r["name"] not in drop]


# ====================================================================== masks (experimental)
def _dilate(np, m, r: int):
    if r <= 0:
        return m
    k = 2 * r + 1
    for axis in (0, 1):
        a = m.astype(np.int32)
        pad = [(0, 0), (0, 0)]
        pad[axis] = (r + 1, r)
        c = np.cumsum(np.pad(a, pad), axis=axis)
        n = a.shape[axis]
        hi = np.take(c, np.arange(k, k + n), axis=axis)
        lo = np.take(c, np.arange(0, n), axis=axis)
        m = (hi - lo) > 0
    return m


def _erode(np, m, r):
    return ~_dilate(np, ~m, r)


def mask_from_stack(np, img, ring_median, diff=12, dark=80, close_r=2, margin_r=6):
    """Keep-mask (True = use) for one thumbnail: drop only pixels that are dark AND match the
    ring's median image (i.e. the still background seen in every photo of that ring)."""
    static_dark = (np.abs(img.astype(np.int16) - ring_median.astype(np.int16)) < diff) & (ring_median < dark)
    keep = ~static_dark
    keep = _erode(np, _dilate(np, keep, close_r), close_r)      # close small holes
    keep = _dilate(np, keep, margin_r)                          # generous margin round the object
    frac = float(keep.mean())
    if frac < 0.03:                                             # nothing left: don't trust it
        keep[:] = True
        return keep, "fallback"
    return keep, "ok"


def make_masks(img_dir: Path, names: list[str], out_dir: Path, rings: dict, dark=80, log=print) -> dict:
    """COLMAP masks (<name>.png, black = ignore) for a turntable: the still dark background is
    whatever stays the same across a ring of photos. Needs numpy + Pillow."""
    np, pil = _np(), _pil()
    if np is None or not pil:
        raise RuntimeError("masks need numpy and Pillow: " + INSTALL_HINTS["numpy"])
    Image = pil[0]
    out_dir.mkdir(parents=True, exist_ok=True)
    with Image.open(img_dir / names[0]) as im0:
        W, H = im0.size
    sc = 320 / max(W, H)
    tw, th = max(8, round(W * sc)), max(8, round(H * sc))
    stack = np.zeros((len(names), th, tw), dtype=np.uint8)
    for i, n in enumerate(names):
        with Image.open(img_dir / n) as im:
            im.draft("L", (tw * 2, th * 2))
            stack[i] = np.asarray(im.convert("L").resize((tw, th)))
    groups = {}
    for i, n in enumerate(names):
        groups.setdefault(rings.get(n, 0), []).append(i)
    if any(len(g) < 8 for g in groups.values()):               # too few per ring: one global median
        groups = {0: list(range(len(names)))}
    margin = max(2, round(0.04 * tw))
    counts = Counter()
    kept = []
    for idx in groups.values():
        med = np.median(stack[idx], axis=0).astype(np.uint8)
        for i in idx:
            keep, how = mask_from_stack(np, stack[i], med, dark=dark, margin_r=margin)
            counts[how] += 1
            kept.append(float(keep.mean()))
            m = Image.fromarray(keep.astype(np.uint8) * 255).resize((W, H), Image.NEAREST)
            m.save(out_dir / (names[i] + ".png"))
    s = {"masks": len(names), "fallback": counts["fallback"], "kept_mean_pct": round(100 * sum(kept) / len(kept), 1),
         "dark_threshold": dark}
    log(f"  masks: {len(names)} written, {s['kept_mean_pct']}% of each photo kept on average, "
        f"{s['fallback']} fell back to no mask")
    return s


# ====================================================================== rig geometry
def view_angle(y1, p1, y2, p2) -> float:
    """Angle (deg) between two viewing directions in the object's frame: great-circle distance
    between (yaw, pitch) points, as the camera sits still and the object turns and tilts."""
    y1, p1, y2, p2 = map(math.radians, (y1, p1, y2, p2))
    c = math.cos(p1) * math.cos(p2) * math.cos(y1 - y2) + math.sin(p1) * math.sin(p2)
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def rig_relative_angle(y1, p1, y2, p2) -> float:
    """Rotation angle (deg) between two shots: object-to-world is Rx(pitch)·Rz(yaw), so the relative
    rotation is Rx(p1)Rz(y1-y2)Rx(-p2), whose trace is cos d + cos(dp)cos d + cos(dp)."""
    d, dp = math.radians(y1 - y2), math.radians(p1 - p2)
    tr = math.cos(d) + math.cos(dp) * math.cos(d) + math.cos(dp)
    return math.degrees(math.acos(max(-1.0, min(1.0, (tr - 1) / 2))))


def pose_pairs(names: list[str], poses: dict, max_angle: float) -> list[tuple[str, str]]:
    have = [n for n in names if n in poses]
    out = []
    for i, a in enumerate(have):
        pa = poses[a]
        for b in have[i + 1:]:
            pb = poses[b]
            if view_angle(pa["yaw"], pa["pitch"], pb["yaw"], pb["pitch"]) <= max_angle:
                out.append((a, b))
    return out


# ====================================================================== COLMAP text model
def qvec_to_rot(qw, qx, qy, qz):
    n = math.sqrt(qw * qw + qx * qx + qy * qy + qz * qz) or 1.0
    w, x, y, z = qw / n, qx / n, qy / n, qz / n
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
            [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
            [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]]


def _matT(a):
    return [[a[j][i] for j in range(3)] for i in range(3)]


def _matmul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def rot_angle(r) -> float:
    tr = r[0][0] + r[1][1] + r[2][2]
    return math.degrees(math.acos(max(-1.0, min(1.0, (tr - 1) / 2))))


def _data_lines(path: Path):
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.startswith("#"):
            yield line


def parse_cameras_txt(path: Path) -> dict:
    cams = {}
    for line in _data_lines(path):
        t = line.split()
        if len(t) >= 4:
            cams[int(t[0])] = {"model": t[1], "width": int(t[2]), "height": int(t[3]),
                               "params": [float(x) for x in t[4:]]}
    return cams


def parse_images_txt(path: Path) -> dict:
    """{image_id: {...}}. Two lines per image; the second (2D points) may be empty."""
    imgs = {}
    lines = list(_data_lines(path))
    i = 0
    while i < len(lines):
        t = lines[i].split()
        if len(t) < 10:
            i += 1
            continue
        pts = lines[i + 1].split() if i + 1 < len(lines) else []
        n_obs = sum(1 for k in range(2, len(pts), 3) if pts[k] != "-1")
        q = [float(x) for x in t[1:5]]
        tv = [float(x) for x in t[5:8]]
        r = qvec_to_rot(*q)
        rt = _matT(r)
        centre = [-sum(rt[a][b] * tv[b] for b in range(3)) for a in range(3)]
        imgs[int(t[0])] = {"name": " ".join(t[9:]), "camera_id": int(t[8]), "qvec": q, "tvec": tv,
                           "R": r, "centre": centre, "points2d": len(pts) // 3, "observations": n_obs}
        i += 2
    return imgs


def parse_points3d_txt(path: Path) -> dict:
    pts = {}
    for line in _data_lines(path):
        t = line.split()
        if len(t) >= 8:
            pts[int(t[0])] = {"xyz": [float(x) for x in t[1:4]], "error": float(t[7]),
                              "track": (len(t) - 8) // 2}
    return pts


def load_text_model(d: Path) -> dict:
    return {"cameras": parse_cameras_txt(d / "cameras.txt"), "images": parse_images_txt(d / "images.txt"),
            "points": parse_points3d_txt(d / "points3D.txt")}


def model_stats(model: dict, total_images: int) -> dict:
    imgs, pts = model["images"], model["points"]
    n = len(imgs)
    errs = [p["error"] for p in pts.values()]
    tracks = [p["track"] for p in pts.values()]
    obs = sum(tracks)
    return {"registered": n, "total_images": total_images,
            "registered_pct": round(100.0 * n / total_images, 1) if total_images else 0.0,
            "points": len(pts), "observations": obs,
            "mean_reproj_px": round(sum(errs) / len(errs), 3) if errs else None,
            "mean_track_length": round(obs / len(pts), 2) if pts else None,
            "mean_obs_per_image": round(obs / n, 1) if n else None,
            "cameras": {cid: {"model": c["model"], "size": f"{c['width']}x{c['height']}",
                              "params": [round(x, 4) for x in c["params"]]} for cid, c in model["cameras"].items()}}


def parse_model_analyzer(text: str) -> dict:
    """'Registered images: 178', 'Mean reprojection error: 0.53px' ... from colmap model_analyzer."""
    out = {}
    for line in (text or "").splitlines():
        line = line.split("] ", 1)[-1]
        m = re.match(r"\s*([A-Za-z][A-Za-z ]+?):\s*([-+0-9.eE]+)\s*(px)?\s*$", line)
        if m:
            key = m.group(1).strip().lower().replace(" ", "_")
            v = float(m.group(2))
            out[key] = int(v) if v.is_integer() and "mean" not in key else v
    return out


def count_model_images(model_dir: Path) -> int:
    """Registered images in a binary (images.bin starts with a uint64 count) or text model."""
    b = model_dir / "images.bin"
    if b.exists():
        with open(b, "rb") as f:
            head = f.read(8)
        return struct.unpack("<Q", head)[0] if len(head) == 8 else 0
    t = model_dir / "images.txt"
    if t.exists():
        return len(parse_images_txt(t))
    return 0


def list_models(sparse: Path) -> list[tuple[str, int]]:
    """[(sub-folder, registered images)] for every model the mapper wrote, largest first."""
    if not sparse.is_dir():
        return []
    out = [(d.name, count_model_images(d)) for d in sparse.iterdir()
           if d.is_dir() and ((d / "images.bin").exists() or (d / "images.txt").exists())]
    return sorted(out, key=lambda x: (-x[1], x[0]))


def pose_check(model_images: dict, poses: dict, max_pairs=20000) -> dict | None:
    """Compare every pair's relative rotation in the model with what the rig did. A still background
    that won the alignment, or an object that slipped, shows up as big differences."""
    items = sorted((m["name"], m["R"]) for m in model_images.values() if m["name"] in poses)
    if len(items) < 3:
        return None
    pairs = [(i, j) for i in range(len(items)) for j in range(i + 1, len(items))]
    if len(pairs) > max_pairs:
        step = len(pairs) / max_pairs
        pairs = [pairs[int(k * step)] for k in range(max_pairs)]
    errs, per = [], {}
    for i, j in pairs:
        (na, ra), (nb, rb) = items[i], items[j]
        a, b = poses[na], poses[nb]
        e = abs(rot_angle(_matmul(ra, _matT(rb))) - rig_relative_angle(a["yaw"], a["pitch"], b["yaw"], b["pitch"]))
        errs.append(e)
        per.setdefault(na, []).append(e)
        per.setdefault(nb, []).append(e)
    errs.sort()
    bad = sorted((n for n, v in per.items() if _median(v) > 5.0))
    return {"images": len(items), "pairs": len(errs), "median_deg": round(_median(errs), 3),
            "p90_deg": round(errs[int(0.9 * (len(errs) - 1))], 3), "bad_images": bad}


# ====================================================================== sphere fit / scale
def _solve(a, b):
    """Gaussian elimination with partial pivoting; None if (nearly) singular."""
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    scale = max(abs(x) for row in a for x in row) or 1.0
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        if abs(m[p][c]) < 1e-12 * scale:
            return None
        m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c:
                f = m[r][c] / m[c][c]
                for k in range(c, n + 1):
                    m[r][k] -= f * m[c][k]
    return [m[i][n] / m[i][i] for i in range(n)]


def fit_sphere(pts) -> dict | None:
    """Least-squares sphere through 3D points: |p|^2 = 2 c.p + k. Needs points off one plane
    (two or more rings of photos)."""
    if len(pts) < 5:
        return None
    ata = [[0.0] * 4 for _ in range(4)]
    atb = [0.0] * 4
    for x, y, z in pts:
        row = (2 * x, 2 * y, 2 * z, 1.0)
        rhs = x * x + y * y + z * z
        for i in range(4):
            atb[i] += row[i] * rhs
            for j in range(4):
                ata[i][j] += row[i] * row[j]
    sol = _solve(ata, atb)
    if not sol:
        return None
    cx, cy, cz, k = sol
    r2 = k + cx * cx + cy * cy + cz * cz
    if r2 <= 0:
        return None
    r = math.sqrt(r2)
    res = [math.dist(p, (cx, cy, cz)) - r for p in pts]
    rms = math.sqrt(sum(e * e for e in res) / len(res))
    if rms / r > 0.25:                                          # coplanar points give a nonsense fit
        return None
    return {"centre": [cx, cy, cz], "radius": r, "rms": rms, "rms_pct": 100 * rms / r}


def parse_point(s: str) -> tuple[float, float, float]:
    v = [float(x) for x in re.split(r"[,\s]+", s.strip()) if x]
    if len(v) != 3:
        raise ValueError(f"need x,y,z: {s!r}")
    return v[0], v[1], v[2]


def parse_point_pair(s: str):
    parts = s.split(";")
    if len(parts) != 2:
        raise ValueError("--scale-points needs two points: \"x1,y1,z1;x2,y2,z2\"")
    return parse_point(parts[0]), parse_point(parts[1])


# ====================================================================== PLY / OBJ / STL
_PLY_T = {"char": "b", "int8": "b", "uchar": "B", "uint8": "B", "short": "h", "int16": "h", "ushort": "H",
          "uint16": "H", "int": "i", "int32": "i", "uint": "I", "uint32": "I", "float": "f", "float32": "f",
          "double": "d", "float64": "d"}


def read_ply_header(f):
    if f.readline().strip() != b"ply":
        raise ValueError("not a PLY file")
    fmt, elements = None, []
    while True:
        line = f.readline()
        if not line:
            raise ValueError("PLY header has no end_header")
        t = line.decode("ascii", "replace").split()
        if not t or t[0] in ("comment", "obj_info"):
            continue
        if t[0] == "format":
            fmt = t[1]
        elif t[0] == "element":
            elements.append({"name": t[1], "count": int(t[2]), "props": []})
        elif t[0] == "property":
            if t[1] == "list":
                elements[-1]["props"].append((t[4], "list", t[2], t[3]))
            else:
                elements[-1]["props"].append((t[2], t[1]))
        elif t[0] == "end_header":
            return fmt, elements, f.tell()


def _read_element_binary(buf, off, el, e):
    """Generic (slow) binary reader: returns (rows, new offset); rows are lists of values."""
    rows = []
    for _ in range(el["count"]):
        row = []
        for p in el["props"]:
            if p[1] == "list":
                ct = e + _PLY_T[p[2]]
                n = struct.unpack_from(ct, buf, off)[0]
                off += struct.calcsize(ct)
                it = e + str(n) + _PLY_T[p[3]]
                row.append(list(struct.unpack_from(it, buf, off)))
                off += struct.calcsize(it)
            else:
                ft = e + _PLY_T[p[1]]
                row.append(struct.unpack_from(ft, buf, off)[0])
                off += struct.calcsize(ft)
        rows.append(row)
    return rows, off


def read_ply_mesh(path: Path):
    """(vertices [(x,y,z)], faces [[i,j,k,...]]) from an ASCII or binary PLY."""
    with open(path, "rb") as f:
        fmt, elements, start = read_ply_header(f)
        f.seek(start)
        data = f.read()
    verts, faces = [], []
    if fmt == "ascii":
        tokens = data.split()
        pos = 0
        for el in elements:
            for _ in range(el["count"]):
                row = []
                for p in el["props"]:
                    if p[1] == "list":
                        n = int(tokens[pos])
                        row.append([int(float(x)) for x in tokens[pos + 1:pos + 1 + n]])
                        pos += 1 + n
                    else:
                        row.append(float(tokens[pos]))
                        pos += 1
                if el["name"] == "vertex":
                    names = [p[0] for p in el["props"]]
                    verts.append(tuple(row[names.index(k)] for k in ("x", "y", "z")))
                elif el["name"] == "face":
                    faces.append(row[0])
        return verts, faces
    e = "<" if fmt == "binary_little_endian" else ">"
    off = 0
    for el in elements:
        props = el["props"]
        if all(p[1] != "list" for p in props):
            rec = e + "".join(_PLY_T[p[1]] for p in props)
            size = struct.calcsize(rec)
            if el["name"] == "vertex":
                names = [p[0] for p in props]
                ix, iy, iz = (names.index(k) for k in ("x", "y", "z"))
                verts = [(r[ix], r[iy], r[iz]) for r in struct.iter_unpack(rec, data[off:off + size * el["count"]])]
            off += size * el["count"]
            continue
        if el["name"] == "face" and len(props) == 1:            # fast path: all triangles
            rec = e + _PLY_T[props[0][2]] + 3 * _PLY_T[props[0][3]]
            size = struct.calcsize(rec)
            chunk = data[off:off + size * el["count"]]
            if len(chunk) == size * el["count"]:
                rows = list(struct.iter_unpack(rec, chunk))
                if all(r[0] == 3 for r in rows):
                    faces = [r[1:] for r in rows]
                    off += size * el["count"]
                    continue
        rows, off = _read_element_binary(data, off, el, e)
        if el["name"] == "face":
            faces = [r[0] for r in rows]
    return verts, faces


def scale_ply(src: Path, dst: Path, factor: float):
    """Copy a PLY with x, y, z (and nothing else) multiplied by factor. The vertex element must
    come first, as OpenMVS writes it."""
    with open(src, "rb") as f:
        fmt, elements, start = read_ply_header(f)
        f.seek(0)
        header = f.read(start)
        data = f.read()
    if not elements or elements[0]["name"] != "vertex":
        raise ValueError(f"{src.name}: vertex element must come first")
    el = elements[0]
    names = [p[0] for p in el["props"]]
    ix = [names.index(k) for k in ("x", "y", "z")]
    if fmt == "ascii":
        lines = data.split(b"\n")
        for i in range(el["count"]):
            t = lines[i].split()
            for k in ix:
                t[k] = repr(float(t[k]) * factor).encode()
            lines[i] = b" ".join(t)
        dst.write_bytes(header + b"\n".join(lines))
        return
    e = "<" if fmt == "binary_little_endian" else ">"
    rec = e + "".join(_PLY_T[p[1]] for p in el["props"])
    size = struct.calcsize(rec)
    n = size * el["count"]
    out = bytearray()
    for r in struct.iter_unpack(rec, data[:n]):
        r = list(r)
        for k in ix:
            r[k] *= factor
        out += struct.pack(rec, *r)
    dst.write_bytes(header + bytes(out) + data[n:])


def scale_obj(src: Path, dst: Path, factor: float):
    with open(src, encoding="utf-8", errors="replace") as fi, open(dst, "w", encoding="utf-8") as fo:
        for line in fi:
            if line.startswith("v "):
                t = line.split()
                fo.write("v " + " ".join(f"{float(x) * factor:.6f}" for x in t[1:4])
                         + ("".join(" " + x for x in t[4:])) + "\n")
            else:
                fo.write(line)


def write_stl(path: Path, verts, faces):
    tris = []
    for fc in faces:
        for k in range(1, len(fc) - 1):                         # fan-triangulate polygons
            tris.append((fc[0], fc[k], fc[k + 1]))
    with open(path, "wb") as f:
        f.write(b"photogrammetry-rig process.py, units mm".ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            pa, pb, pc = verts[a], verts[b], verts[c]
            u = [pb[i] - pa[i] for i in range(3)]
            v = [pc[i] - pa[i] for i in range(3)]
            n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
            ln = math.sqrt(sum(x * x for x in n)) or 1.0
            f.write(struct.pack("<12fH", *(x / ln for x in n), *pa, *pb, *pc, 0))


def read_stl_mesh(path: Path):
    """(vertices, faces) from a binary or ASCII STL; shared corners are merged (to 1 um)."""
    data = path.read_bytes()
    tris = []
    n = struct.unpack("<I", data[80:84])[0] if len(data) >= 84 else -1
    if len(data) == 84 + 50 * n:
        for i in range(n):
            v = struct.unpack("<9f", data[84 + 50 * i + 12:84 + 50 * i + 48])
            tris.append((v[0:3], v[3:6], v[6:9]))
    else:
        pts = [tuple(float(x) for x in ln.split()[1:4]) for ln in data.decode("ascii", "replace").splitlines()
               if ln.strip().startswith("vertex")]
        tris = [tuple(pts[i:i + 3]) for i in range(0, len(pts) - 2, 3)]
    idx, verts, faces = {}, [], []
    for t in tris:
        f = []
        for p in t:
            k = tuple(round(c, 3) for c in p)
            if k not in idx:
                idx[k] = len(verts)
                verts.append(tuple(p))
            f.append(idx[k])
        faces.append(f)
    return verts, faces


def read_obj_mesh(path: Path):
    verts, faces = [], []
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.startswith("v "):
            verts.append(tuple(float(x) for x in ln.split()[1:4]))
        elif ln.startswith("f "):
            faces.append([int(t.split("/")[0]) - 1 for t in ln.split()[1:]])
    return verts, faces


def read_mesh(path: Path):
    """(vertices, faces) from .ply, .stl or .obj."""
    ext = path.suffix.lower()
    if ext == ".stl":
        return read_stl_mesh(path)
    if ext == ".obj":
        return read_obj_mesh(path)
    return read_ply_mesh(path)


def edge_stats(verts, faces, k=1.0, max_faces=300000) -> dict:
    """Median, 95th percentile and longest edge, in the mesh's units times k (mm after scaling)."""
    step = max(1, len(faces) // max_faces)
    ls = []
    for fc in faces[::step]:
        for j in range(len(fc)):
            a, b = verts[fc[j]], verts[fc[(j + 1) % len(fc)]]
            ls.append(k * math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2))
    if not ls:
        return {"median_mm": None}
    ls.sort()
    return {"median_mm": round(ls[len(ls) // 2], 4), "p95_mm": round(ls[int(0.95 * (len(ls) - 1))], 4),
            "max_mm": round(ls[-1], 4), "edges": len(ls)}


def mesh_stats(path: Path) -> dict:
    """Vertex/face counts, open (boundary) and non-manifold edges, bounding box."""
    try:
        import trimesh
        m = trimesh.load(str(path), force="mesh", process=False)
        ext = (m.bounds[1] - m.bounds[0]).tolist() if len(m.vertices) else [0, 0, 0]
        return {"file": path.name, "vertices": int(len(m.vertices)), "faces": int(len(m.faces)),
                "watertight": bool(m.is_watertight), "bbox": [round(x, 6) for x in ext], "method": "trimesh"}
    except ImportError:
        pass
    except Exception as e:
        return {"file": path.name, "error": f"trimesh: {e}"}
    try:
        verts, faces = read_ply_mesh(path)
    except Exception as e:
        return {"file": path.name, "error": str(e)}
    nv = len(verts)
    edges = Counter()
    for fc in faces:
        for k in range(len(fc)):
            a, b = fc[k], fc[(k + 1) % len(fc)]
            edges[a * nv + b if a < b else b * nv + a] += 1
    boundary = sum(1 for c in edges.values() if c == 1)
    nonman = sum(1 for c in edges.values() if c > 2)
    if verts:
        ext = [max(v[i] for v in verts) - min(v[i] for v in verts) for i in range(3)]
    else:
        ext = [0, 0, 0]
    return {"file": path.name, "vertices": nv, "faces": len(faces), "boundary_edges": boundary,
            "non_manifold_edges": nonman, "watertight": bool(faces) and boundary == 0 and nonman == 0,
            "bbox": [round(x, 6) for x in ext], "method": "built-in"}


# ====================================================================== coded targets (hook)
def detect_aruco(img_dir: Path, names: list[str], dict_name="DICT_4X4_50") -> dict:
    """Find ArUco markers (the planned platter targets) in every photo. Needs opencv-contrib-python;
    reports what it sees; scale_from_markers() turns the corners into scale."""
    try:
        import cv2
        aruco = cv2.aruco
    except Exception:
        return {"available": False, "note": "not checked: " + INSTALL_HINTS["cv2"]}
    dictionary = aruco.getPredefinedDictionary(getattr(aruco, dict_name))
    if hasattr(aruco, "ArucoDetector"):                          # OpenCV >= 4.7
        det = aruco.ArucoDetector(dictionary, aruco.DetectorParameters())
        detect = det.detectMarkers
    else:
        params = aruco.DetectorParameters_create()
        detect = lambda im: aruco.detectMarkers(im, dictionary, parameters=params)  # noqa: E731
    ids_count, per = Counter(), {}
    for n in names:
        im = cv2.imread(str(img_dir / n), cv2.IMREAD_GRAYSCALE)
        if im is None:
            continue
        found = {}
        # full size first, then 1/2 and 1/4 for markers still missing: the detector's threshold window is
        # fixed in pixels, so out-of-focus markers (the Pixel's depth of field is about +-5 mm) only show up
        # on a smaller copy. Corners from a copy are mapped back to full-size pixels.
        for f in (1, 2, 4):
            sm = im if f == 1 else cv2.resize(im, None, fx=1.0 / f, fy=1.0 / f, interpolation=cv2.INTER_AREA)
            corners, ids, _ = detect(sm)
            if ids is not None:
                for i, c in zip(ids.flatten(), corners):
                    if int(i) not in found:
                        found[int(i)] = ((c.reshape(-1, 2) + 0.5) * f - 0.5).round(2).tolist()
        if found:
            per[n] = found
            ids_count.update(found)
    return {"available": True, "dictionary": dict_name, "images_with_markers": len(per),
            "ids": {str(k): v for k, v in sorted(ids_count.items())}, "corners": per,
            "note": "marker corners saved for scale_from_markers()"}


def scale_from_markers(detections: dict, model: dict, layout: dict, min_angle_deg=2.0, max_px=4.0) -> dict:
    """Metric scale from the platter's coded targets.

    detections: {image name: {marker id: [[x, y] x4]}} in OpenCV pixel coordinates (detect_aruco)
    model:      load_text_model() result (cameras + registered images; any camera model we can unproject)
    layout:     load_targets() result (marker corners in mm on the platter)

    Triangulates every marker corner seen in two or more registered photos (mid-point of the rays),
    adds each marker's centre, then compares all pairwise 3D distances with the layout's.
    factor = median(known mm / measured model units) = mm per model unit; spread_pct is the robust
    scatter of those ratios. check_mm: distances near the crosshair spacing (default 50 mm), measured
    with a scale from the *other* pairs, so it is a hold-out check, not circular."""
    by_name = {m["name"]: m for m in model["images"].values()}
    known = {}                                                  # (id, k) -> (x, y, 0) mm; k = 0..3 or 'c'
    for mid, mk in layout["markers"].items():
        for k, c in enumerate(mk["corners"]):
            known[(mid, k)] = (c[0], c[1], 0.0)
        known[(mid, "c")] = (mk["center"][0], mk["center"][1], 0.0)
    rays = {}
    for name, found in detections.items():
        im = by_name.get(name)
        if not im:
            continue
        cam = model["cameras"].get(im["camera_id"])
        if not cam:
            continue
        rt = _matT(im["R"])
        for mid, corners in found.items():
            mid = int(mid)
            if mid not in layout["markers"] or len(corners) != 4:
                continue
            for k, (x, y) in enumerate(corners):
                uv = camera_unproject(cam, x + 0.5, y + 0.5)    # COLMAP pixel centres are at +0.5
                if uv is None:
                    continue
                d = [sum(rt[a][b] * v for b, v in enumerate((uv[0], uv[1], 1.0))) for a in range(3)]
                n = math.sqrt(sum(v * v for v in d))
                f = cam["params"][0]
                rays.setdefault((mid, k), []).append((im["centre"], [v / n for v in d], f))
    pts = {}
    for key, rs in rays.items():
        p = triangulate_rays(rs, min_angle_deg, max_px)
        if p:
            pts[key] = p
    for mid in {k[0] for k in pts}:
        if all((mid, k) in pts for k in range(4)):
            pts[(mid, "c")] = [sum(pts[(mid, k)][a] for k in range(4)) / 4 for a in range(3)]
    keys = sorted(pts, key=lambda k: (k[0], str(k[1])))
    ids_used = sorted({k[0] for k in keys})
    out = {"available": False, "markers_seen": len({k[0] for k in rays}), "markers_used": ids_used,
           "points": len(keys), "crosshair_mm": float(layout.get("crosshair_mm") or 50.0)}
    if len(keys) < 3:
        out["note"] = "fewer than 3 marker corners could be triangulated (need each seen from two or more registered photos)"
        return out
    ratios = []                                                 # (known, measured, ratio)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            kd = math.dist(known[a], known[b])
            md = math.dist(pts[a], pts[b])
            if kd >= 3.0 and md > 0:
                ratios.append((kd, md, kd / md))
    if not ratios:
        out["note"] = "no usable marker point pairs"
        return out
    rs = sorted(r[2] for r in ratios)
    s = _median(rs)
    mad = _median([abs(r - s) for r in rs])
    out.update(available=True, factor=s, spread_pct=round(100 * 1.4826 * mad / s, 3), pairs=len(ratios))
    ch = out["crosshair_mm"]
    chk = [r for r in ratios if abs(r[0] - ch) <= 1.0]
    other = [r[2] for r in ratios if abs(r[0] - ch) > 1.0]
    if chk:
        s_other = _median(other) if other else s
        out["check_mm"] = round(_median([r[1] * s_other * ch / r[0] for r in chk]), 3)
        out["check_pairs"] = len(chk)
    if len(ids_used) < 2:
        out["weak"] = "only one marker was usable: the scale comes from distances inside it (less accurate)"
    return out


# ====================================================================== camera models (COLMAP)
_CAM_PARAMS = {"SIMPLE_PINHOLE": 3, "PINHOLE": 4, "SIMPLE_RADIAL": 4, "RADIAL": 5, "OPENCV": 8}


def _cam_terms(cam):
    """(fx, fy, cx, cy, k1, k2, p1, p2) for the camera models we can invert, else None."""
    m, p = cam["model"], cam["params"]
    if m not in _CAM_PARAMS or len(p) < _CAM_PARAMS[m]:
        return None
    if m == "SIMPLE_PINHOLE":
        return p[0], p[0], p[1], p[2], 0, 0, 0, 0
    if m == "PINHOLE":
        return p[0], p[1], p[2], p[3], 0, 0, 0, 0
    if m == "SIMPLE_RADIAL":
        return p[0], p[0], p[1], p[2], p[3], 0, 0, 0
    if m == "RADIAL":
        return p[0], p[0], p[1], p[2], p[3], p[4], 0, 0
    return tuple(p[:8])


def camera_unproject(cam, x, y):
    """Pixel (COLMAP convention) to normalised undistorted image coordinates (u, v), or None."""
    t = _cam_terms(cam)
    if not t:
        return None
    fx, fy, cx, cy, k1, k2, p1, p2 = t
    ud, vd = (x - cx) / fx, (y - cy) / fy
    u, v = ud, vd
    for _ in range(30):
        r2 = u * u + v * v
        rad = 1 + k1 * r2 + k2 * r2 * r2
        dx = 2 * p1 * u * v + p2 * (r2 + 2 * u * u)
        dy = p1 * (r2 + 2 * v * v) + 2 * p2 * u * v
        u, v = (ud - dx) / rad, (vd - dy) / rad
    return u, v


def camera_project(cam, xc):
    """Point in camera coordinates to a pixel (COLMAP convention), or None if behind the camera."""
    t = _cam_terms(cam)
    if not t or xc[2] <= 1e-9:
        return None
    fx, fy, cx, cy, k1, k2, p1, p2 = t
    u, v = xc[0] / xc[2], xc[1] / xc[2]
    r2 = u * u + v * v
    rad = 1 + k1 * r2 + k2 * r2 * r2
    du = u * rad + 2 * p1 * u * v + p2 * (r2 + 2 * u * u)
    dv = v * rad + p1 * (r2 + 2 * v * v) + 2 * p2 * u * v
    return fx * du + cx, fy * dv + cy


def triangulate_rays(rays, min_angle_deg=2.0, max_px=4.0):
    """Least-squares point nearest to rays [(origin, unit direction, focal px)]. None if the rays
    are nearly parallel or disagree by more than max_px (at the focal length given)."""
    if len(rays) < 2:
        return None
    a = [[0.0] * 3 for _ in range(3)]
    b = [0.0] * 3
    for o, d, _ in rays:
        for i in range(3):
            for j in range(3):
                m = (1.0 if i == j else 0.0) - d[i] * d[j]
                a[i][j] += m
                b[i] += m * o[j]
    x = _solve(a, b)
    if not x:
        return None
    widest = 0.0
    for i, r1 in enumerate(rays):
        for r2 in rays[i + 1:]:
            c = sum(p * q for p, q in zip(r1[1], r2[1]))
            widest = max(widest, math.degrees(math.acos(max(-1.0, min(1.0, c)))))
    if widest < min_angle_deg:
        return None
    for o, d, f in rays:
        v = [x[k] - o[k] for k in range(3)]
        along = sum(v[k] * d[k] for k in range(3))
        if along <= 0:
            return None
        perp = math.sqrt(max(0.0, sum(c * c for c in v) - along * along))
        if perp / along * f > max_px:
            return None
    return x


def load_targets(path: Path) -> tuple[dict | None, str]:
    """cad/targets.json -> ({'dictionary', 'crosshair_mm', 'markers': {id: {corners, center, size, disc}}}, '')
    or (None, why not). Corners are mm on the platter top, TL, TR, BR, BL seen from above."""
    data = read_json(Path(path))
    if not isinstance(data, dict) or not isinstance(data.get("discs"), dict):
        return None, f"no coded-target layout at {path}"
    markers = {}
    for disc, d in data["discs"].items():
        for mk in (d or {}).get("markers", []):
            try:
                cs = [[float(c[0]), float(c[1])] for c in mk["corners"]]
                if len(cs) != 4:
                    continue
                ctr = mk.get("center") or [sum(c[0] for c in cs) / 4, sum(c[1] for c in cs) / 4]
                markers[int(mk["id"])] = {"corners": cs, "center": [float(ctr[0]), float(ctr[1])],
                                          "size": float(mk.get("size") or 0), "disc": disc}
            except (KeyError, TypeError, ValueError, IndexError):
                continue
    if not markers:
        return None, f"{path} lists no markers"
    return {"dictionary": data.get("dictionary") or "DICT_4X4_50", "crosshair_mm": data.get("crosshair_mm") or 50.0,
            "markers": markers}, ""


# ====================================================================== rig pose priors
def _rx(deg):
    a = math.radians(deg)
    return [[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]


def _rz(deg):
    a = math.radians(deg)
    return [[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]


def rig_object_rotation(yaw, pitch, yaw_sign=1, pitch_sign=1):
    """Object-to-rig rotation for one shot. Rig frame: origin where the yaw and pitch axes cross, X along the
    pitch axis, Z up (the yaw axis at pitch 0), the camera on +Y looking at the origin. The object first
    turns by yaw about Z (positive = anticlockwise seen from above, as scan.py reports) and is then tilted
    about X; positive pitch tips the object's top towards the camera. yaw_sign / pitch_sign = -1 flips
    either convention (the pose check and match pairs don't care about the signs; the priors do)."""
    return _matmul(_rx(-pitch_sign * pitch), _rz(yaw_sign * yaw))


def rig_camera_centre(yaw, pitch, dist=1.0, yaw_sign=1, pitch_sign=1):
    """Camera centre in the OBJECT frame (origin on the yaw axis at the axes' crossing, X/Y/Z fixed to the
    object): the inverse of the object's rotation applied to the fixed camera at (0, dist, 0).
    Closed form: dist * (cos p sin y, cos p cos y, sin p) for the default signs."""
    rt = _matT(rig_object_rotation(yaw, pitch, yaw_sign, pitch_sign))
    return tuple(dist * rt[i][1] for i in range(3))


def centre_to_yaw_pitch(c, yaw_sign=1, pitch_sign=1):
    """Inverse of rig_camera_centre: (yaw in [0, 360), pitch) from a camera centre in the object frame."""
    n = math.sqrt(sum(v * v for v in c)) or 1.0
    pitch = math.degrees(math.asin(max(-1.0, min(1.0, c[2] / n)))) * pitch_sign
    yaw = (math.degrees(math.atan2(c[0], c[1])) * yaw_sign) % 360
    return yaw, pitch


def prior_positions(poses: dict, names, dist=None, yaw_sign=1, pitch_sign=1) -> dict:
    """{name: (x, y, z)} camera centres in the object frame, in mm if dist (the lens-to-axes distance) is
    known, else on the unit sphere."""
    d = dist or 1.0
    return {n: rig_camera_centre(poses[n]["yaw"], poses[n]["pitch"], d, yaw_sign, pitch_sign)
            for n in names if n in poses}


def insert_pose_priors(db_path, positions: dict, std=1.0, coordinate_system=2) -> dict:
    """Write position priors into a COLMAP database that has a pose-prior table (COLMAP 3.11+:
    pose_priors(image_id, position BLOB 3 x float64, coordinate_system, position_covariance BLOB
    9 x float64)). coordinate_system 2 = CARTESIAN. Returns {'table': name or None, 'inserted': n,
    'missing': [names not in the images table]}; never raises for a database without the table."""
    import sqlite3
    con = sqlite3.connect(str(db_path))
    try:
        tables = [r[0] for r in con.execute("select name from sqlite_master where type='table'")]
        table = next((t for t in tables if re.fullmatch(r"pose_?priors?", t, re.I)), None)
        if not table:
            return {"table": None, "inserted": 0, "missing": sorted(positions)}
        cols = [r[1] for r in con.execute(f'pragma table_info("{table}")')]
        ids = {name: i for i, name in con.execute("select image_id, name from images")}
        use = [c for c in ("image_id", "position", "coordinate_system", "position_covariance") if c in cols]
        n, missing = 0, []
        cov = struct.pack("<9d", std * std, 0, 0, 0, std * std, 0, 0, 0, std * std)
        for name, p in sorted(positions.items()):
            if name not in ids:
                missing.append(name)
                continue
            vals = {"image_id": ids[name], "position": struct.pack("<3d", *p),
                    "coordinate_system": coordinate_system, "position_covariance": cov}
            con.execute(f'insert or replace into "{table}" ({", ".join(use)}) values ({", ".join("?" * len(use))})',
                        [vals[c] for c in use])
            n += 1
        con.commit()
        return {"table": table, "inserted": n, "missing": missing}
    finally:
        con.close()


def read_pose_priors(db_path) -> dict:
    """{image name: (x, y, z)} back out of the database (tests, debugging)."""
    import sqlite3
    con = sqlite3.connect(str(db_path))
    try:
        tables = [r[0] for r in con.execute("select name from sqlite_master where type='table'")]
        table = next((t for t in tables if re.fullmatch(r"pose_?priors?", t, re.I)), None)
        if not table:
            return {}
        q = f'select i.name, p.position from "{table}" p join images i on i.image_id = p.image_id'
        return {n: struct.unpack("<3d", b) for n, b in con.execute(q) if b and len(b) == 24}
    finally:
        con.close()


def has_command(help_text: str | None, name: str) -> bool:
    return bool(help_text) and re.search(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", help_text) is not None


def colmap_prior_mapper_cmd(colmap, db, images, sparse, image_list=None, help_text=None) -> list[str]:
    cmd = [colmap, "pose_prior_mapper", "--database_path", str(db), "--image_path", str(images),
           "--output_path", str(sparse)]
    if image_list and help_text and "image_list_path" in help_text:
        cmd += ["--image_list_path", str(image_list)]
    return cmd


def colmap_aligner_cmd(colmap, in_dir, out_dir, ref_file, help_text=None) -> list[str]:
    """model_aligner onto reference camera positions (a text file: `image_name x y z` per line)."""
    cmd = [colmap, "model_aligner", "--input_path", str(in_dir), "--output_path", str(out_dir),
           "--ref_images_path", str(ref_file)]
    if help_text and "ref_is_gps" in help_text:
        cmd += ["--ref_is_gps", "0"]
    if help_text and "alignment_type" in help_text:
        cmd += ["--alignment_type", "custom"]
    return cmd


def similarity_fit(src, dst) -> dict | None:
    """Umeyama: scale s, rotation R (proper), translation t with dst ~ s R src + t. Needs numpy."""
    np = _np()
    if np is None or len(src) < 4:
        return None
    a, b = np.array(src, dtype=float), np.array(dst, dtype=float)
    ma, mb = a.mean(0), b.mean(0)
    ac, bc = a - ma, b - mb
    var = (ac ** 2).sum() / len(a)
    if var <= 0:
        return None
    u, sv, vt = np.linalg.svd(bc.T @ ac / len(a))
    d = np.ones(3)
    if np.linalg.det(u) * np.linalg.det(vt) < 0:
        d[2] = -1
    r = u @ np.diag(d) @ vt
    s = float((sv * d).sum() / var)
    t = mb - s * (r @ ma)
    res = b - (s * (a @ r.T) + t)
    return {"scale": s, "R": r.tolist(), "t": t.tolist(),
            "rms": float(math.sqrt((res ** 2).sum() / len(a)))}


def prior_fit(model_images: dict, poses: dict, dist=None, yaw_sign=1, pitch_sign=1) -> dict | None:
    """How well the model's camera centres match the rig's, up to a similarity. Also tries the opposite
    yaw convention (equivalent to flipping the pitch one) and reports if it fits much better, which
    means the sign convention is the other way round. mm_per_unit = scale to mm (needs dist)."""
    items = [(m["name"], m["centre"]) for m in model_images.values() if m["name"] in poses]
    if len(items) < 6:
        return None
    out = None
    for ys in (yaw_sign, -yaw_sign):
        want = [rig_camera_centre(poses[n]["yaw"], poses[n]["pitch"], 1.0, ys, pitch_sign) for n, _ in items]
        f = similarity_fit([c for _, c in items], want)
        if not f:
            return None
        rec = {"yaw_sign": ys, "pitch_sign": pitch_sign, "scale_unit": f["scale"], "rms_pct": round(100 * f["rms"], 3),
               "mm_per_unit": f["scale"] * dist if dist else None, "images": len(items), "fit": f}
        if out is None:
            out = rec
            out["alt_rms_pct"] = None
        else:
            out["alt_rms_pct"] = rec["rms_pct"]
            if rec["rms_pct"] < 0.5 * out["rms_pct"] and out["rms_pct"] > 3.0:
                out["flip_better"] = {"yaw_sign": ys, "pitch_sign": pitch_sign}
    return out


# ====================================================================== expected size (--expect)
def parse_expect(s: str) -> tuple[float, ...]:
    """'76x31' or '76x31x5' (mm, longest first not required) -> (76.0, 31.0[, 5.0])."""
    v = [float(x) for x in re.split(r"[xX*,\s]+", s.strip()) if x]
    if not 1 <= len(v) <= 3 or any(x <= 0 for x in v):
        raise ValueError(f"--expect needs LxW or LxWxH in mm, e.g. 76x31x5: {s!r}")
    return tuple(v)


def _jacobi_eigvecs(a):
    """Eigenvectors (columns) of a symmetric 3x3 matrix by cyclic Jacobi rotations."""
    a = [row[:] for row in a]
    v = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    for _ in range(60):
        off = abs(a[0][1]) + abs(a[0][2]) + abs(a[1][2])
        if off < 1e-14 * (abs(a[0][0]) + abs(a[1][1]) + abs(a[2][2]) + 1e-300):
            break
        for p, q in ((0, 1), (0, 2), (1, 2)):
            if abs(a[p][q]) < 1e-300:
                continue
            th = (a[q][q] - a[p][p]) / (2 * a[p][q])
            t = (1 if th >= 0 else -1) / (abs(th) + math.sqrt(th * th + 1))
            c = 1 / math.sqrt(t * t + 1)
            s = t * c
            for k in range(3):
                akp, akq = a[k][p], a[k][q]
                a[k][p], a[k][q] = c * akp - s * akq, s * akp + c * akq
            for k in range(3):
                apk, aqk = a[p][k], a[q][k]
                a[p][k], a[q][k] = c * apk - s * aqk, s * apk + c * aqk
            for k in range(3):
                vkp, vkq = v[k][p], v[k][q]
                v[k][p], v[k][q] = c * vkp - s * vkq, s * vkp + c * vkq
    return v


def pca_extents(points, trim=0.002, max_points=200000) -> list[float]:
    """Sizes (longest first) of the oriented bounding box along the points' principal axes. The extreme
    `trim` fraction at each end is ignored so a stray vertex doesn't stretch it."""
    pts = list(points)
    if len(pts) > max_points:
        step = len(pts) / max_points
        pts = [pts[int(i * step)] for i in range(max_points)]
    n = len(pts)
    if n < 4:
        return [0.0, 0.0, 0.0]
    mean = [sum(p[i] for p in pts) / n for i in range(3)]
    cov = [[0.0] * 3 for _ in range(3)]
    for p in pts:
        d = [p[i] - mean[i] for i in range(3)]
        for i in range(3):
            for j in range(i, 3):
                cov[i][j] += d[i] * d[j]
    for i in range(3):
        for j in range(i):
            cov[i][j] = cov[j][i]
    v = _jacobi_eigvecs(cov)
    ext = []
    lo, hi = int(trim * (n - 1)), int((1 - trim) * (n - 1))
    for k in range(3):
        proj = sorted(sum((p[i] - mean[i]) * v[i][k] for i in range(3)) for p in pts)
        ext.append(proj[hi] - proj[lo])
    return sorted(ext, reverse=True)


def expect_check(points_mm, expected: tuple) -> dict:
    """Oriented (PCA) size of the scaled points against the calipered size. The expected values are matched
    to the measured ones largest to largest, so give them in any order. max_dev_pct is the worst |dev|."""
    ext = pca_extents(points_mm)
    exp = sorted(expected, reverse=True)
    devs = [100.0 * (ext[i] - exp[i]) / exp[i] for i in range(len(exp))]
    worst = max(abs(d) for d in devs)
    return {"expected_mm": list(exp), "measured_mm": [round(x, 2) for x in ext], "dev_pct": [round(d, 2) for d in devs],
            "max_dev_pct": round(worst, 2), "grade": "PASS" if worst <= 3.0 else "WARN" if worst <= 10.0 else "FAIL"}


# ====================================================================== grading
def _crit(key, label, value, target, grade, advice=""):
    return {"key": key, "label": label, "value": value, "target": target, "grade": grade,
            "advice": advice if grade in ("WARN", "FAIL") else ""}


def grade_hi(v, pass_at, warn_at):
    return "PASS" if v >= pass_at else "WARN" if v >= warn_at else "FAIL"


def grade_lo(v, pass_below, warn_below):
    return "PASS" if v < pass_below else "WARN" if v < warn_below else "FAIL"


def grade_images(s: dict) -> list[dict]:
    out = []
    n = s.get("readable", 0)
    exp = s.get("expected")
    val = f"{n}" + (f" of {exp} shot" if exp else "")
    g = grade_hi(n, *THRESH["photos"])
    adv = "too few photos: use the standard or detailed profile (more rings, smaller yaw step)"
    if exp and n < exp and g == "PASS":
        g, adv = "WARN", f"{exp - n} photos missing or unreadable: run scan.py pull again, or re-shoot those stops"
    out.append(_crit("photos", "Photo count", val, f">= {THRESH['photos'][0]}", g, adv))
    if s.get("unreadable"):
        out.append(_crit("unreadable", "Unreadable files", str(len(s["unreadable"])), "0", "WARN",
                         "some files are not real JPEGs (left out): " + ", ".join(s["unreadable"][:5])))
    sizes = s.get("sizes", {})
    out.append(_crit("sizes", "Image size", ", ".join(sizes) or "-", "one size",
                     "PASS" if len(sizes) == 1 else "FAIL",
                     "photos have different sizes (zoom, ratio or orientation changed): re-shoot with one setting"))
    foc = s.get("focal", {})
    if not foc:
        out.append(_crit("focal", "EXIF focal length", "missing", "present, constant", "WARN",
                         "no focal length in EXIF: COLMAP will guess it; keep the original camera JPEGs"))
    else:
        zoom = s.get("zoom", {})
        bad = len(foc) > 1 or len(zoom) > 1 or s.get("focal_missing", 0) > 0
        out.append(_crit("focal", "EXIF focal length", ", ".join(f"{k} mm" for k in foc)
                         + (f" (zoom {', '.join(zoom)})" if zoom else ""), "constant", "FAIL" if bad else "PASS",
                         "focal length or zoom changed during the scan: lock the zoom (1x, main lens) and re-shoot"))
    b = s.get("blur", {})
    if b.get("available"):
        frac = len(b["blurry"]) / max(1, n)
        g = "PASS" if frac <= THRESH["blurry_frac"][0] else "WARN" if frac <= THRESH["blurry_frac"][1] else "FAIL"
        out.append(_crit("blur", "Sharpness", f"{len(b['blurry'])} soft (under half the median)",
                         f"<= {THRESH['blurry_frac'][0]:.0%} soft", g,
                         "soft photos: lock focus, add settle time after each move, more light; "
                         "or leave them out with --skip-blurry"))
    else:
        out.append(_crit("blur", "Sharpness", "not checked", "", "SKIP"))
    # exposure: judged on EXIF shutter/ISO. Mean brightness alone moves whenever the object fills the frame
    # differently (dark background, different rings), so it only counts when there is no EXIF to go on.
    has_exif = bool(s.get("exposure_time") or s.get("iso"))
    ev = len(s.get("exposure_time", {})) > 1 or len(s.get("iso", {})) > 1
    bo = (s.get("brightness") or {}).get("outliers", [])
    if ev:
        out.append(_crit("exposure", "Exposure",
                         f"shutter {', '.join(s.get('exposure_time', {}))}, ISO {', '.join(map(str, s.get('iso', {})))}",
                         "locked", "WARN",
                         "exposure varied: lock ISO and shutter in Open Camera; check the light panels' batteries"))
    elif bo and not has_exif:
        out.append(_crit("exposure", "Exposure", f"no EXIF; {len(bo)} photos >25% off the median brightness",
                         "locked", "WARN", "brightness varied and there is no EXIF to tell why: lock ISO and shutter"))
    elif has_exif:
        out.append(_crit("exposure", "Exposure", "locked" + (f" ({len(bo)} photos differ in brightness: framing, "
                                                             "not exposure)" if bo else ""), "locked", "PASS"))
    else:
        out.append(_crit("exposure", "Exposure", "constant" if s.get("brightness") else "not checked", "locked",
                         "PASS" if s.get("brightness") else "SKIP"))
    if s.get("duplicates"):
        out.append(_crit("duplicates", "Duplicate files", str(sum(len(g) - 1 for g in s["duplicates"])), "0", "WARN",
                         "identical files under different poses: the phone returned an old photo; "
                         "re-shoot those stops (copies are left out)"))
    return out


def grade_sparse(sp: dict) -> list[dict]:
    out = []
    models = sp.get("models", 0)
    adv_split = ("the alignment split into pieces: the still background is fighting the turning object; "
                 "use a darker, plainer background or --mask, and check there is no gap between rings (add a ring)")
    out.append(_crit("models", "Models", str(models), "1", "PASS" if models == 1 else "FAIL",
                     adv_split if models > 1 else "nothing aligned: check the photos are sharp and overlap, "
                     "and read process/log.txt (matching)"))
    st = sp.get("stats")
    if not st:
        return out
    out.append(_crit("registered", "Photos registered", f"{st['registered']}/{st['total_images']} "
                     f"({st['registered_pct']}%)", ">= 95%", grade_hi(st["registered_pct"], *THRESH["registered_pct"]),
                     "low registration: add a ring or a smaller yaw step, more texture (light dusting or spray), "
                     "check focus; try --mask if the background shows"))
    if st.get("mean_reproj_px") is not None:
        out.append(_crit("reproj", "Mean reprojection error", f"{st['mean_reproj_px']:.2f} px", "< 1.0 px",
                         grade_lo(st["mean_reproj_px"], *THRESH["reproj_px"]),
                         "high reprojection error: blur, focus breathing or a wobbling object; lock focus, firm the "
                         "mount, add settle time; try --camera-model OPENCV or --skip-blurry"))
    out.append(_crit("points", "3D points", f"{st['points']:,}", f">= {THRESH['points'][0]:,}",
                     grade_hi(st["points"], *THRESH["points"]),
                     "few 3D points: the object is small in frame or plain; move closer, add texture (dusting)"))
    if st.get("mean_track_length") is not None:
        out.append(_crit("track", "Mean track length", f"{st['mean_track_length']:.2f}",
                         f">= {THRESH['track_len'][0]}", grade_hi(st["mean_track_length"], *THRESH["track_len"]),
                         "short tracks (little overlap): smaller yaw step, more rings"))
    pc = sp.get("pose_check")
    if pc:
        out.append(_crit("pose", "Angles vs the rig", f"median {pc['median_deg']:.2f}° (90%: {pc['p90_deg']:.1f}°)"
                         + (f", {len(pc['bad_images'])} odd photos" if pc["bad_images"] else ""),
                         f"< {THRESH['pose_deg'][0]}°", grade_lo(pc["median_deg"], *THRESH["pose_deg"]),
                         "camera angles don't match the turntable: the still background or the stand is being "
                         "tracked (use --mask, plainer background) or the object slipped on its holder"))
    return out


def grade_mesh(m: dict | None, quality: str | None = None) -> list[dict]:
    if not m:
        return [_crit("mesh", "Mesh", "not built", "", "SKIP")]
    if m.get("error"):
        return [_crit("mesh", "Mesh", m["error"], "readable", "FAIL", "the mesh file could not be read: see log.txt")]
    out = []
    faces = m.get("faces", 0)
    g = "FAIL" if faces == 0 else "WARN" if faces < THRESH["faces"] else "PASS"
    out.append(_crit("faces", "Mesh faces", f"{faces:,}", f">= {THRESH['faces']:,}", g,
                     "empty mesh: see log.txt (DensifyPointCloud / ReconstructMesh)" if faces == 0
                     else "coarse mesh: run with a higher --quality"))
    holes = m.get("boundary_edges")
    val = "yes" if m.get("watertight") else ("no" + (f" ({holes:,} open edges)" if holes else ""))
    out.append(_crit("watertight", "Watertight", val, "yes (holes OK where the holder was)",
                     "PASS" if m.get("watertight") else "WARN",
                     "holes in the mesh: expected where the holder and platter were; close them in Blender "
                     "(3D Print Toolbox > Make Manifold) after cutting the platter away"))
    return out


def grade_scale(sc: dict | None) -> list[dict]:
    sc = sc or {}
    if sc.get("applied"):
        val = f"{sc['method']}: x{sc['factor']:.6g}" + (" (rough: confirm with the crosshairs)"
                                                          if sc["method"] == "camera-distance" else "")
        g, adv = "PASS", ""
        chk = sc.get("cross_check_pct")
        if chk is not None:
            val += f" (camera distance agrees to {chk:.1f}%)"
            if abs(chk) > 3:
                g, adv = "WARN", "the two scale methods disagree by more than 3%: re-measure the crosshairs"
        if sc.get("method") == "camera-distance" and sc.get("sphere_rms_pct", 0) > THRESH["sphere_rms_pct"]:
            g, adv = "WARN", "camera positions don't sit on a sphere: treat this scale as rough; use the crosshairs"
        return [_crit("scale", "Scale applied", val, "yes", g, adv)]
    pend = sc.get("pending_mm")
    return [_crit("scale", "Scale applied", "no", "yes", "WARN",
                  "not to scale yet: measure the distance between the two crosshair centres "
                  f"({pend or 50} mm apart) in MeshLab or Blender on process/export/dense.ply, then run "
                  f"`python tools/process.py scale <scan> --mm {pend or 50} --model-dist <distance>` "
                  "(docs/processing.md, Scale)")]


def grade_targets(sc: dict | None) -> list[dict]:
    """Scale check from the coded targets (workflow plan: crosshairs or targets measure 50.0 +- 0.2 mm)."""
    t = (sc or {}).get("targets")
    if not t:
        return []
    if not t.get("available"):
        return [_crit("targets", "Scale check (targets)", "not checked: " + (t.get("note") or "no targets"), "50.0 ± 0.2 mm",
                      "SKIP")]
    ref = float(t.get("crosshair_mm") or 50.0)
    if t.get("check_mm") is not None:
        x = t["check_mm"]
        dev = abs(x - ref)
        val = f"targets measure {x:.2f} mm vs {ref:.1f} ± 0.2"
    else:
        dev = ref * t["spread_pct"] / 100
        val = f"targets agree to {t['spread_pct']:.2f}% (about {dev:.2f} mm over {ref:.0f} mm; vs {ref:.1f} ± 0.2)"
    val += f" ({len(t['markers_used'])} markers)"
    g = "PASS" if dev <= 0.2 else "WARN" if dev <= 0.5 else "FAIL"
    if t.get("vs_applied_pct") is not None:
        val += f"; differs {t['vs_applied_pct']:+.2f}% from the scale applied"
        if abs(t["vs_applied_pct"]) > 3 and g == "PASS":
            g = "WARN"
    return [_crit("targets", "Scale check (targets)", val, f"{ref:.1f} ± 0.2 mm", g,
                  "the targets don't agree with 50 mm: check the platter print is flat and 1:1, that the marker "
                  "photos are sharp, and re-measure the crosshairs"
                  + ("; " + t["weak"] if t.get("weak") else ""))]


def grade_expect(sc: dict | None) -> list[dict]:
    e = (sc or {}).get("expect")
    if not e:
        return []
    if e.get("error"):
        return [_crit("expect", "Size vs expected", e["error"], "within 3%", "SKIP")]
    m = " x ".join(f"{v:.1f}" for v in e["measured_mm"])
    x = " x ".join(f"{v:g}" for v in e["expected_mm"])
    val = f"{m} mm vs {x} mm (worst {e['max_dev_pct']:+.1f}%)"
    if e.get("cleaned"):
        return [_crit("expect", "Size vs expected", val, "within 3%", e["grade"],
                      "the cleaned model's size is off: check the scale (targets / crosshairs) and the calipered size")]
    # the run's mesh still has the holder and platter in it, so it can only be checked one way:
    # smaller than the object means the scale is wrong; bigger is expected until it is cleaned
    small = min(e["dev_pct"]) < -3.0
    return [_crit("expect", "Size vs expected (whole mesh)", val + ("" if small else "; includes holder/platter"),
                  "not smaller than the object", "FAIL" if small else "PASS",
                  "the whole mesh is smaller than the object alone: the scale is wrong; check the targets / crosshairs"
                  if small else "")]


def grade_edges(sc: dict | None, final=False) -> list[dict]:
    """Median edge length. The run's mesh still has the platter in it, so there it only warns;
    `measure` on the cleaned wing (final=True) can fail."""
    e = (sc or {}).get("edges") or {}
    if not e.get("median_mm"):
        return []
    lo, hi = THRESH["edge_mm"]
    g = grade_lo(e["median_mm"], lo, hi)
    if not final and g == "FAIL":
        g = "WARN"
    return [_crit("edges", "Mesh detail (edge length)", f"median {e['median_mm']:.2f} mm, 95% under {e['p95_mm']:.2f} mm",
                  f"median < {lo} mm", g, "the mesh is coarser than the printer can show: run again with "
                  "--quality high (or --resume --quality high), move the camera closer, or use more photos")]


def grade_priors(sp: dict | None) -> list[dict]:
    """Camera centres in the model against the rig's yaw/pitch (the pose priors)."""
    p = (sp or {}).get("priors")
    if not p or p.get("rms_pct") is None:
        return []
    g = "PASS" if p["rms_pct"] < 3 else "WARN" if p["rms_pct"] < 10 else "FAIL"
    val = f"fit rms {p['rms_pct']:.1f}% of the camera distance ({p['images']} cameras)"
    adv = ("camera positions disagree with the rig's yaw/pitch: the still background or the stand is being "
           "tracked, the object slipped, or the sign convention is flipped")
    if p.get("flip_better"):
        g = max(g, "WARN", key=GRADES.index)
        fb = p["flip_better"]
        adv = (f"the rig positions fit much better with --yaw-sign {fb['yaw_sign']}: the pitch/yaw sign convention is "
               f"the other way round for this rig; re-run with --yaw-sign {fb['yaw_sign']} --pitch-sign {fb['pitch_sign']}")
        val += f"; the opposite sign convention fits at {p['alt_rms_pct']:.1f}%"
    return [_crit("priors", "Camera positions vs the rig", val, "< 3%", g, adv)]


def overall(criteria: list[dict], failed_step: str | None = None) -> str:
    if failed_step:
        return "FAIL"
    worst = 0
    for c in criteria:
        if c["grade"] in GRADES:
            worst = max(worst, GRADES.index(c["grade"]))
    return GRADES[worst]


# ====================================================================== command construction
def opt(help_text: str | None, *names: str) -> str:
    """First option name the tool's help mentions; the first name if we can't tell. Lets one
    script drive COLMAP 3.x (SiftExtraction.*) and newer builds (FeatureExtraction.*)."""
    if help_text:
        for n in names:
            if re.search(r"--" + re.escape(n) + r"\b", help_text):
                return n
    return names[0]


def colmap_feature_cmd(colmap, db, images, image_list, camera_model="SIMPLE_RADIAL", max_size=2400,
                       camera_params=None, mask_dir=None, help_text=None) -> list[str]:
    cmd = [colmap, "feature_extractor", "--database_path", str(db), "--image_path", str(images),
           "--image_list_path", str(image_list),
           "--ImageReader.single_camera", "1", "--ImageReader.camera_model", camera_model,
           "--" + opt(help_text, "SiftExtraction.use_gpu", "FeatureExtraction.use_gpu"), "0",
           "--" + opt(help_text, "SiftExtraction.max_image_size", "FeatureExtraction.max_image_size"), str(max_size)]
    if camera_params:
        cmd += ["--ImageReader.camera_params", camera_params]
    if mask_dir:
        cmd += ["--ImageReader.mask_path", str(mask_dir)]
    return cmd


def camera_params_for(model: str, f: float, w: int, h: int) -> str | None:
    cx, cy = w / 2, h / 2
    p = {"SIMPLE_PINHOLE": [f, cx, cy], "PINHOLE": [f, f, cx, cy], "SIMPLE_RADIAL": [f, cx, cy, 0],
         "RADIAL": [f, cx, cy, 0, 0], "OPENCV": [f, f, cx, cy, 0, 0, 0, 0]}.get(model)
    return ",".join(f"{x:.6g}" for x in p) if p else None


def colmap_match_cmd(colmap, db, matcher, pairs_file=None, overlap=30, vocab_tree=None, help_text=None) -> list[str]:
    gpu = ["--" + opt(help_text, "SiftMatching.use_gpu", "FeatureMatching.use_gpu"), "0"]
    if matcher == "exhaustive":
        return [colmap, "exhaustive_matcher", "--database_path", str(db), *gpu]
    if matcher == "pairs":
        return [colmap, "matches_importer", "--database_path", str(db), "--match_list_path", str(pairs_file),
                "--match_type", "pairs", *gpu]
    if matcher == "sequential":
        return [colmap, "sequential_matcher", "--database_path", str(db), "--SequentialMatching.overlap",
                str(overlap), "--SequentialMatching.quadratic_overlap", "1", *gpu]
    if matcher == "vocab":
        return [colmap, "vocab_tree_matcher", "--database_path", str(db), "--VocabTreeMatching.vocab_tree_path",
                str(vocab_tree), *gpu]
    raise ValueError(f"unknown matcher {matcher}")


def colmap_mapper_cmd(colmap, db, images, sparse, image_list, help_text=None) -> list[str]:
    cmd = [colmap, "mapper", "--database_path", str(db), "--image_path", str(images),
           "--output_path", str(sparse)]
    # COLMAP 4.x dropped --image_list_path from the mapper (the database only holds the listed
    # images anyway, from feature extraction): pass it only where the build still knows it
    if not help_text or "--image_list_path" in help_text:
        cmd += ["--image_list_path", str(image_list)]
    return cmd


def colmap_undistort_cmd(colmap, images, model_dir, dense, max_size=0) -> list[str]:
    cmd = [colmap, "image_undistorter", "--image_path", str(images), "--input_path", str(model_dir),
           "--output_path", str(dense), "--output_type", "COLMAP"]
    if max_size:
        cmd += ["--max_image_size", str(max_size)]
    return cmd


def _cpu_flag(help_text):
    # OpenMVS 2.x builds with CUDA take --cuda-device (-2 = CPU); older builds don't know the option
    return ["--cuda-device", "-2"] if help_text and "cuda-device" in help_text else []


def mvs_interface_cmd(exe, dense, mvs_dir) -> list[str]:
    return [exe, "-i", str(dense), "-o", "scene.mvs", "--image-folder", str(Path(dense) / "images"),
            "-w", str(mvs_dir)]


def mvs_densify_cmd(exe, mvs_dir, level, help_text=None) -> list[str]:
    return [exe, "-i", "scene.mvs", "-o", "scene_dense.mvs", "--resolution-level", str(level),
            "-w", str(mvs_dir), *_cpu_flag(help_text)]


def mvs_mesh_cmd(exe, mvs_dir, help_text=None) -> list[str]:
    cmd = [exe, "-i", "scene_dense.mvs", "-o", "scene_mesh.mvs", "-w", str(mvs_dir)]
    if help_text and "pointcloud-file" in help_text:
        cmd += ["--pointcloud-file", "scene_dense.ply"]
    return cmd + _cpu_flag(help_text)


def mvs_refine_cmd(exe, mvs_dir, level, help_text=None) -> list[str]:
    if help_text and "mesh-file" in help_text:
        cmd = [exe, "-i", "scene_dense.mvs", "--mesh-file", "scene_mesh.ply"]
    else:
        cmd = [exe, "-i", "scene_mesh.mvs"]
    return cmd + ["-o", "scene_refined.mvs", "--resolution-level", str(level), "-w", str(mvs_dir),
                  *_cpu_flag(help_text)]


def mvs_texture_cmd(exe, mvs_dir, level, refined: bool, help_text=None) -> list[str]:
    base = "scene_refined" if refined else "scene_mesh"
    if help_text and "mesh-file" in help_text:
        cmd = [exe, "-i", "scene_dense.mvs", "--mesh-file", base + ".ply"]
    else:
        cmd = [exe, "-i", base + ".mvs"]
    return cmd + ["-o", "scene_textured.mvs", "--export-type", "obj", "--resolution-level", str(level),
                  "-w", str(mvs_dir), *_cpu_flag(help_text)]


# ====================================================================== running
def make_runner(env=None, echo=False, tail=3000):
    """runner(cmd, cwd, log_path) -> (returncode, last lines of output). Output goes to the log."""
    def run(cmd, cwd, log_path):
        lines = deque(maxlen=tail)
        with open(log_path, "a", encoding="utf-8", errors="replace") as log:
            try:
                p = subprocess.Popen([str(c) for c in cmd], cwd=str(cwd), env=env, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
            except OSError as e:
                log.write(f"could not start: {e}\n")
                return 127, str(e)
            try:
                for line in p.stdout:
                    log.write(line)
                    lines.append(line)
                    if echo:
                        print("    " + line.rstrip())
                rc = p.wait()
            except KeyboardInterrupt:
                p.terminate()
                raise
        return rc, "".join(lines)
    return run


class StepFailed(Exception):
    pass


@dataclass
class Step:
    name: str
    title: str
    outputs: list = field(default_factory=list)       # all must exist for the step to count as done
    func: object = None                               # python work (may call self.cmd)
    clean: list = field(default_factory=list)         # removed before the step runs
    gate: object = None                               # called after the step (run or skipped)


@dataclass
class Options:
    quality: str = "medium"
    mask: bool = False
    mask_dark: int = 80
    scale_mm: float | None = None
    scale_points: str | None = None
    scale_model_dist: float | None = None
    camera_distance_mm: float | None = None
    resume: bool = False
    fresh: bool = False
    force: bool = False
    matcher: str = "auto"
    pair_angle: float = 45.0
    vocab_tree: str | None = None
    camera_model: str = "SIMPLE_RADIAL"
    refine: bool | None = None
    skip_blurry: bool = False
    aruco: bool = True
    verbose: bool = False
    priors: str = "auto"                  # rig pose priors: auto | mapper | align | off
    yaw_sign: int = 1                     # sign conventions of the rig (see rig_object_rotation)
    pitch_sign: int = 1
    targets: str | None = None            # coded-target layout (default cad/targets.json)
    expect: tuple | None = None           # expected size in mm, e.g. (76, 31)


class Pipeline:
    def __init__(self, scan_dir: Path, opts: Options, tools: Tools, runner=None, out=print):
        self.scan = Path(scan_dir)
        self.o = opts
        self.t = tools
        self.out = out
        self.runner = runner or make_runner(tools.env, opts.verbose)
        self.q = dict(QUALITY[opts.quality])
        if opts.refine is not None:
            self.q["refine"] = opts.refine
        p = self.p = self.scan / "process"
        self.db, self.sparse, self.txt = p / "database.db", p / "sparse", p / "sparse_txt"
        self.dense, self.mvs, self.export = p / "dense", p / "mvs", p / "export"
        self.masks, self.done_dir, self.log_path = p / "masks", p / "done", p / "log.txt"
        self.img_dir, self.img_paths = list_images(self.scan)
        self.meta = load_scan_meta(self.scan, [x.name for x in self.img_paths])
        self.halt = None
        self.state = {}

    # ---------------------------------------------------------------- logging + state
    def log(self, msg: str, echo=True):
        line = f"[{time.strftime('%H:%M:%S')}] {msg}"
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        if echo:
            self.out(msg)

    def save_state(self):
        write_json(self.p / "state.json", self.state)

    def cmd(self, cmd: list, cwd: Path | None = None) -> str:
        cmd = [str(c) for c in cmd]
        self.log("$ " + subprocess.list2cmdline(cmd), echo=False)
        rc, text = self.runner(cmd, cwd or self.p, self.log_path)
        if rc != 0:
            raise StepFailed(f"{Path(cmd[0]).stem} {cmd[1] if len(cmd) > 1 and not cmd[1].startswith('-') else ''}"
                             f" exited with code {rc} (see process/log.txt)")
        return text

    def need(self, *bins):
        missing = [b for b in bins if not (self.t.colmap if b == "colmap" else self.t.openmvs.get(b))]
        if missing:
            raise StepFailed("missing " + ", ".join(missing) + ": run `python tools/process.py doctor`")

    # ---------------------------------------------------------------- steps
    def steps(self) -> list[Step]:
        s = [Step("validate", "check the photos", [self.p / "images.json", self.p / "image_list.txt"],
                  self.do_validate, gate=self.gate_images)]
        if self.o.mask:
            s.append(Step("masks", "background masks (experimental)", [self.p / "masks.json"], self.do_masks,
                          clean=[self.masks, self.p / "masks.json"]))
        s += [
            Step("features", "COLMAP feature extraction (CPU)", [self.db], self.do_features,
                 clean=[self.db, self.p / "database.db-wal", self.p / "database.db-shm"]),
            Step("matching", "COLMAP matching (CPU)", [self.db], self.do_matching),
            Step("mapper", "COLMAP sparse reconstruction", [self.sparse], self.do_mapper, clean=[self.sparse]),
            Step("analyse", "check the alignment", [self.p / "sparse_stats.json"], self.do_analyse,
                 clean=[self.txt, self.p / "sparse_stats.json"], gate=self.gate_sparse),
            Step("undistort", "COLMAP undistort", [self.dense / "sparse", self.dense / "images"], self.do_undistort,
                 clean=[self.dense]),
            Step("interface", "OpenMVS import", [self.mvs / "scene.mvs"], self.do_interface,
                 clean=[self.mvs / "scene.mvs"]),
            Step("densify", "OpenMVS dense point cloud (CPU)", [self.mvs / "scene_dense.ply"], self.do_densify,
                 clean=[self.mvs / "scene_dense.mvs", self.mvs / "scene_dense.ply"]),
            Step("mesh", "OpenMVS mesh", [self.mvs / "scene_mesh.ply"], self.do_mesh,
                 clean=[self.mvs / "scene_mesh.mvs", self.mvs / "scene_mesh.ply"]),
        ]
        if self.q["refine"]:
            s.append(Step("refine", "OpenMVS refine mesh (slow on CPU)", [self.mvs / "scene_refined.ply"],
                          self.do_refine, clean=[self.mvs / "scene_refined.mvs", self.mvs / "scene_refined.ply"]))
        s += [
            Step("texture", "OpenMVS texture", [self.mvs / "scene_textured.obj"], self.do_texture,
                 clean=[self.mvs / "scene_textured.mvs", self.mvs / "scene_textured.obj"]),
            Step("export", "export OBJ/PLY", [self.export / "mesh.ply"], self.do_export, clean=[self.export]),
        ]
        return s

    def is_done(self, st: Step) -> bool:
        return (self.done_dir / f"{st.name}.ok").exists() and all(Path(x).exists() for x in st.outputs)

    def _clean(self, paths):
        for x in paths:
            x = Path(x)
            if self.p not in x.parents:                       # only ever delete inside process/
                continue
            if x.is_dir():
                shutil.rmtree(x)
            elif x.exists():
                x.unlink()

    def run(self) -> int:
        if not self.img_paths:
            raise SystemExit(f"no JPEGs in {self.scan / 'images'} (or {self.scan})")
        if not self.t.colmap:
            raise SystemExit("COLMAP not found. " + INSTALL_HINTS["colmap"] + "\n(python tools/process.py doctor)")
        if self.p.exists() and any(self.p.iterdir()) and not self.o.resume:
            if not self.o.fresh:
                raise SystemExit(f"{self.p} already exists: --resume to carry on, or --fresh to start again "
                                 "(the old folder is kept as process.old-<time>)")
            old = self.scan / time.strftime("process.old-%Y%m%d-%H%M%S")
            self.p.rename(old)
            self.out(f"moved the old results to {old.name}")
        self.p.mkdir(parents=True, exist_ok=True)
        self.done_dir.mkdir(exist_ok=True)
        self.state = read_json(self.p / "state.json", {}) or {}
        self.state.setdefault("steps", {})
        self.state["options"] = {k: v for k, v in vars(self.o).items()}
        self.state["started"] = now()
        self.state["halt"] = None
        self.state["failed"] = None
        self.state["tools"] = self.t.versions()
        mvs_missing = [b for b in OPENMVS_BINS if not self.t.openmvs.get(b)]
        self.log(f"=== process {self.scan.name}: {len(self.img_paths)} photos, quality {self.o.quality}"
                 + (", resume" if self.o.resume else ""))
        self.log(f"COLMAP {self.t.colmap}; OpenMVS: " + ("missing " + ", ".join(mvs_missing) if mvs_missing
                                                         else Path(self.t.openmvs[OPENMVS_BINS[0]]).parent.as_posix()),
                 echo=False)
        if self.q.get("sparse_only"):
            self.out("draft: alignment and report only (run again with --resume --quality medium for the mesh)")
        elif mvs_missing:
            self.out("OpenMVS not found: running the COLMAP part only (alignment + report). " + INSTALL_HINTS["openmvs"])
        steps = self.steps()
        rerun = False
        t_all = time.time()
        for k, st in enumerate(steps, 1):
            label = f"[{k}/{len(steps)}] {st.name}: {st.title}"
            if st.name in ("undistort", "interface", "densify", "mesh", "refine", "texture", "export"):
                if self.q.get("sparse_only"):
                    self.state["steps"][st.name] = {"status": "skipped", "message": "draft: alignment only"}
                    continue
                if mvs_missing:
                    self.state["steps"][st.name] = {"status": "skipped", "message": "OpenMVS missing"}
                    continue
            if self.o.resume and not rerun and self.is_done(st):
                self.out(f"{label} ... already done")
                self.state["steps"].setdefault(st.name, {})["status"] = "done"
            else:
                rerun = True                                    # everything after a re-run step is stale
                self.out(f"{label} ...")
                self.log(f"--- step {st.name} started", echo=False)
                self._clean(st.clean)
                (self.done_dir / f"{st.name}.ok").unlink(missing_ok=True)
                t0 = time.time()
                try:
                    st.func()
                    missing = [Path(x).name for x in st.outputs if not Path(x).exists()]
                    if missing:
                        raise StepFailed("expected output missing: " + ", ".join(missing))
                except StepFailed as e:
                    dt = time.time() - t0
                    self.log(f"--- step {st.name} FAILED after {fmt_dur(dt)}: {e}")
                    self.state["steps"][st.name] = {"status": "failed", "seconds": round(dt, 1), "message": str(e),
                                                    "finished": now()}
                    self.state["failed"] = st.name
                    break
                dt = time.time() - t0
                (self.done_dir / f"{st.name}.ok").write_text(now(), encoding="utf-8")
                self.state["steps"][st.name] = {"status": "done", "seconds": round(dt, 1), "finished": now()}
                self.log(f"--- step {st.name} done in {fmt_dur(dt)}", echo=False)
                self.out(f"    done in {fmt_dur(dt)}")
            self.save_state()
            if st.gate:
                st.gate()
            if self.halt:
                self.state["halt"] = {"after": st.name, "reason": self.halt}
                self.log(f"stopped after {st.name}: {self.halt}")
                break
        self.state["finished"] = now()
        self.state["seconds"] = round(time.time() - t_all, 1)
        self.save_state()
        try:
            self.apply_scale()
        except Exception as e:                                  # scaling never sinks the report
            self.log(f"scale: {e}")
        rep = self.report()
        self.log(f"=== finished: {rep['overall']} in {fmt_dur(time.time() - t_all)}")
        self.out(f"\nreport: {self.p / 'report.md'}")
        if self.state.get("failed"):
            return 1
        return 2 if rep["overall"] == "FAIL" else 0

    # ---------------------------------------------------------------- step bodies
    def do_validate(self):
        res = check_images(self.img_paths, self.meta, progress=lambda m: self.log(m, echo=False))
        if self.o.aruco:
            mk = detect_aruco(self.img_dir, usable_images(res))
            if mk.get("corners"):                               # 2D corners kept for scale_from_markers()
                write_json(self.p / "markers.json", mk)
            mk.pop("corners", None)
            res["markers"] = mk
        names = usable_images(res, self.o.skip_blurry)
        if not names:
            raise StepFailed("no usable photos (are they real JPEGs?)")
        res["used"] = names
        write_json(self.p / "images.json", res)
        (self.p / "image_list.txt").write_text("\n".join(names) + "\n", encoding="utf-8")
        s = res["summary"]
        self.log(f"  {s['readable']}/{s['count']} readable, sizes {s['sizes']}, focal {s['focal'] or 'missing'}, "
                 f"{len(s['blur']['blurry'])} soft, {len(s['duplicates'])} duplicate groups; using {len(names)}")

    def gate_images(self):
        res = read_json(self.p / "images.json", {})
        crit = grade_images(res.get("summary", {}))
        fails = [c for c in crit if c["grade"] == "FAIL"]
        if fails and not self.o.force:
            self.halt = "photo checks failed: " + "; ".join(c["label"] for c in fails) + " (--force to carry on)"

    def used_names(self) -> list[str]:
        return [x for x in (self.p / "image_list.txt").read_text(encoding="utf-8").split("\n") if x]

    def do_masks(self):
        names = self.used_names()
        rings = {n: v.get("ring", 0) for n, v in self.meta["poses"].items()}
        try:
            s = make_masks(self.img_dir, names, self.masks, rings, dark=self.o.mask_dark,
                           log=lambda m: self.log(m))
        except RuntimeError as e:
            self.log(f"  masks skipped: {e}")
            s = {"masks": 0, "error": str(e)}
        write_json(self.p / "masks.json", s)

    def do_features(self):
        self.need("colmap")
        images = read_json(self.p / "images.json", {})
        rows = {r["name"]: r for r in images.get("images", [])}
        names = self.used_names()
        params = None
        r0 = rows.get(names[0], {})
        fpx = focal_px_from_exif({"focal_length_35mm": r0.get("focal_length_35mm")}, r0.get("width"), r0.get("height"))
        if fpx:
            params = camera_params_for(self.o.camera_model, fpx, r0["width"], r0["height"])
            self.log(f"  focal prior {fpx:.0f} px from the 35 mm-equivalent focal length", echo=False)
        mask_dir = self.masks if (self.o.mask and self.masks.is_dir() and any(self.masks.iterdir())) else None
        self.cmd(colmap_feature_cmd(self.t.colmap, self.db, self.img_dir, self.p / "image_list.txt",
                                    self.o.camera_model, self.q["sift_max"], params, mask_dir,
                                    self.t.help("colmap:feature_extractor")))

    def choose_matcher(self, names) -> str:
        m = self.o.matcher
        posed = all(n in self.meta["poses"] for n in names)
        if m == "auto":
            if len(names) <= EXHAUSTIVE_MAX:
                return "exhaustive"
            return "pairs" if posed else "sequential"
        if m == "pairs" and not posed:
            self.log("  pairs matching needs a pose for every photo: using exhaustive")
            return "exhaustive"
        return m

    def do_matching(self):
        self.need("colmap")
        names = self.used_names()
        m = self.choose_matcher(names)
        pairs_file, overlap = None, 30
        if m == "pairs":
            pairs = pose_pairs(names, self.meta["poses"], self.o.pair_angle)
            pairs_file = self.p / "pairs.txt"
            pairs_file.write_text("".join(f"{a} {b}\n" for a, b in pairs), encoding="utf-8")
            self.log(f"  {len(pairs)} pose pairs within {self.o.pair_angle}° "
                     f"(exhaustive would be {len(names) * (len(names) - 1) // 2})")
        if m == "sequential":
            p = self.meta.get("profile") or {}
            if p.get("yaw_step"):
                overlap = round(360 / float(p["yaw_step"])) + 5
        if m == "vocab" and not self.o.vocab_tree:
            raise StepFailed("--matcher vocab needs --vocab-tree <file> (from the COLMAP website)")
        self.log(f"  matcher: {m}")
        helptext = self.t.help("colmap:" + {"exhaustive": "exhaustive_matcher", "pairs": "matches_importer",
                                            "sequential": "sequential_matcher", "vocab": "vocab_tree_matcher"}[m])
        self.cmd(colmap_match_cmd(self.t.colmap, self.db, m, pairs_file, overlap, self.o.vocab_tree, helptext))

    def do_mapper(self):
        self.need("colmap")
        self.sparse.mkdir(parents=True, exist_ok=True)
        plan = self.prepare_priors()
        done = False
        if plan.get("mode") == "mapper":
            try:
                self.cmd(colmap_prior_mapper_cmd(self.t.colmap, self.db, self.img_dir, self.sparse,
                                                 self.p / "image_list.txt", self.t.help("colmap:pose_prior_mapper")))
                done = True
            except StepFailed as e:
                self.log(f"  pose_prior_mapper: {e}: falling back to the plain mapper + model_aligner")
                plan["mode"] = "align"
                write_json(self.p / "priors.json", plan)
                self._clean([self.sparse])
                self.sparse.mkdir(parents=True, exist_ok=True)
        if not done:
            self.cmd(colmap_mapper_cmd(self.t.colmap, self.db, self.img_dir, self.sparse, self.p / "image_list.txt",
                                  self.t.help("colmap:mapper")))
        models = list_models(self.sparse)
        self.log(f"  {len(models)} model(s): " + ", ".join(f"{k}: {n} photos" for k, n in models))

    # ---------------------------------------------------------------- rig pose priors
    def colmap_has(self, command: str) -> bool:
        """Does this COLMAP build have the command? Read from `colmap -h` (cached); False if unknown."""
        if "colmap:commands" not in self.t.helps:
            self.t.helps["colmap:commands"] = (self.t.prober([self.t.colmap, "-h"], env=self.t.env)
                                               if self.t.colmap else None)
        return has_command(self.t.helps["colmap:commands"], command)

    def prepare_priors(self) -> dict:
        """Camera-centre priors from the rig's yaw/pitch (and the camera distance, for mm). Written into the
        database's pose-prior table if this COLMAP has one; mode says how they get used:
        mapper = colmap pose_prior_mapper; align = plain mapper, then model_aligner in the analyse step."""
        o = self.o
        plan = {"mode": "off", "yaw_sign": o.yaw_sign, "pitch_sign": o.pitch_sign}
        if o.priors != "off":
            names = self.used_names()
            dist = o.camera_distance_mm or self.meta.get("camera_distance_mm")
            pos = prior_positions(self.meta["poses"], names, dist, o.yaw_sign, o.pitch_sign)
            if len(pos) < 6:
                plan["note"] = "fewer than 6 photos with a pose: no priors"
            else:
                plan.update(images=len(pos), metric=bool(dist), distance_mm=dist)
                if o.priors in ("auto", "mapper"):
                    try:
                        r = insert_pose_priors(self.db, pos, std=0.03 * (dist or 1.0))
                        plan.update(table=r["table"], inserted=r["inserted"], missing=len(r["missing"]))
                    except Exception as e:                       # not a SQLite file, locked...
                        plan["note"] = f"priors not written to the database: {e}"
                use_mapper = plan.get("inserted") and self.colmap_has("pose_prior_mapper") and o.priors != "align"
                plan["mode"] = "mapper" if use_mapper else "align"
                if not dist:
                    plan["note"] = plan.get("note") or "camera distance unknown: priors are unit-scale (not metric)"
        write_json(self.p / "priors.json", plan)
        self.log(f"  rig priors: mode {plan['mode']}" + (f" ({plan['inserted']} in the database)" if plan.get("inserted") else "")
                 + (f"; {plan['note']}" if plan.get("note") else ""), echo=False)
        return plan

    def analyse_priors(self, model: dict, best: str) -> tuple[dict, dict | None]:
        """Compare the model's camera centres with the rig's; in align mode (and mm known) align the model to them
        with model_aligner. Returns (model, summary for sparse_stats.json)."""
        plan = read_json(self.p / "priors.json", {}) or {}
        if plan.get("mode") not in ("mapper", "align"):
            return model, None
        dist = plan.get("distance_mm")
        poses = self.meta["poses"]
        fit = prior_fit(model["images"], poses, dist, plan["yaw_sign"], plan["pitch_sign"])
        if fit is None:
            return model, None
        ys = (fit.get("flip_better") or {}).get("yaw_sign", fit["yaw_sign"])
        aligned = False
        if (plan["mode"] == "align" and dist and fit["rms_pct"] < 10 and abs(fit["mm_per_unit"] - 1) > 0.01
                and self.colmap_has("model_aligner")):
            names = [m["name"] for m in model["images"].values()]
            pos = prior_positions(poses, names, dist, ys, plan["pitch_sign"])
            ref = self.p / "priors_ref.txt"
            ref.write_text("".join(f"{n} {x:.6f} {y:.6f} {z:.6f}\n" for n, (x, y, z) in sorted(pos.items())),
                           encoding="utf-8")
            out = self.p / "sparse_aligned"
            self._clean([out])
            out.mkdir(parents=True)
            try:
                self.cmd(colmap_aligner_cmd(self.t.colmap, self.sparse / best, out, ref, self.t.help("colmap:model_aligner")))
                if (out / "images.bin").exists() or (out / "images.txt").exists():
                    keep = self.p / "sparse_unaligned"
                    self._clean([keep])
                    shutil.move(str(self.sparse / best), str(keep))
                    shutil.copytree(out, self.sparse / best)
                    self.cmd([self.t.colmap, "model_converter", "--input_path", self.sparse / best,
                              "--output_path", self.txt, "--output_type", "TXT"])
                    model = load_text_model(self.txt)
                    fit = prior_fit(model["images"], poses, dist, ys, plan["pitch_sign"]) or fit
                    aligned = True
                    self.log("  model aligned to the rig's camera positions (now in mm)")
            except StepFailed as e:
                self.log(f"  model_aligner: {e} (carrying on with the unaligned model)")
        info = {k: v for k, v in fit.items() if k != "fit"}
        info.update(mode=plan["mode"], aligned=aligned, metric=bool(dist), distance_mm=dist)
        return model, info

    def do_analyse(self):
        models = list_models(self.sparse)
        total = len(self.used_names())
        sp = {"models": len(models), "model_sizes": {k: n for k, n in models}, "total_images": total}
        if models:
            best = models[0][0]
            sp["best_model"] = best
            self.txt.mkdir(parents=True, exist_ok=True)
            self.need("colmap")
            self.cmd([self.t.colmap, "model_converter", "--input_path", self.sparse / best,
                      "--output_path", self.txt, "--output_type", "TXT"])
            try:
                sp["analyzer"] = parse_model_analyzer(self.cmd([self.t.colmap, "model_analyzer", "--path",
                                                                self.sparse / best]))
            except StepFailed as e:
                self.log(f"  model_analyzer: {e} (carrying on with the text model)")
            model = load_text_model(self.txt)
            model, sp["priors"] = self.analyse_priors(model, best)
            sp["stats"] = model_stats(model, total)
            sp["pose_check"] = pose_check(model["images"], self.meta["poses"])
            sph = fit_sphere([m["centre"] for m in model["images"].values()])
            sp["camera_sphere"] = sph
            st = sp["stats"]
            self.log(f"  registered {st['registered']}/{total} ({st['registered_pct']}%), {st['points']} points, "
                     f"reprojection {st['mean_reproj_px']} px, track {st['mean_track_length']}")
            if sp["pose_check"]:
                self.log(f"  angles vs rig: median {sp['pose_check']['median_deg']}°")
        write_json(self.p / "sparse_stats.json", sp)

    def gate_sparse(self):
        sp = read_json(self.p / "sparse_stats.json", {})
        fails = [c for c in grade_sparse(sp) if c["grade"] == "FAIL"]
        if fails and not self.o.force:
            self.halt = ("alignment failed: " + "; ".join(c["label"] for c in fails)
                         + " (dense steps skipped: fix the capture, or --resume --force to carry on)")

    def best_model(self) -> Path:
        sp = read_json(self.p / "sparse_stats.json", {})
        if not sp.get("best_model"):
            raise StepFailed("no sparse model to densify")
        return self.sparse / sp["best_model"]

    def do_undistort(self):
        self.need("colmap")
        self.cmd(colmap_undistort_cmd(self.t.colmap, self.img_dir, self.best_model(), self.dense,
                                      self.q["undistort_max"]))
        # text copy of the undistorted model: every OpenMVS version's InterfaceCOLMAP reads .txt
        self.cmd([self.t.colmap, "model_converter", "--input_path", self.dense / "sparse",
                  "--output_path", self.dense / "sparse", "--output_type", "TXT"])

    def _mvs(self, name, cmd):
        self.need(name)
        self.mvs.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        self.cmd(cmd, cwd=self.mvs)
        return t0

    def _adopt(self, expected: Path, t0: float, pattern: str):
        """OpenMVS output names vary a little between versions: take the newest match if needed."""
        if expected.exists():
            return
        new = sorted((p for p in self.mvs.glob(pattern) if p.stat().st_mtime >= t0 - 1),
                     key=lambda p: p.stat().st_mtime)
        if new:
            new[-1].replace(expected)
            self.log(f"  renamed {new[-1].name} -> {expected.name}", echo=False)

    def do_interface(self):
        b = "InterfaceCOLMAP"
        self._mvs(b, mvs_interface_cmd(self.t.openmvs.get(b), self.dense, self.mvs))

    def do_densify(self):
        b = "DensifyPointCloud"
        t0 = self._mvs(b, mvs_densify_cmd(self.t.openmvs.get(b), self.mvs, self.q["dense_level"], self.t.help(b)))
        self._adopt(self.mvs / "scene_dense.ply", t0, "scene_dense*.ply")

    def do_mesh(self):
        b = "ReconstructMesh"
        t0 = self._mvs(b, mvs_mesh_cmd(self.t.openmvs.get(b), self.mvs, self.t.help(b)))
        self._adopt(self.mvs / "scene_mesh.ply", t0, "scene*mesh*.ply")

    def do_refine(self):
        b = "RefineMesh"
        t0 = self._mvs(b, mvs_refine_cmd(self.t.openmvs.get(b), self.mvs, self.q["refine_level"], self.t.help(b)))
        self._adopt(self.mvs / "scene_refined.ply", t0, "scene*refine*.ply")

    def do_texture(self):
        b = "TextureMesh"
        t0 = self._mvs(b, mvs_texture_cmd(self.t.openmvs.get(b), self.mvs, self.q["texture_level"],
                                          self.q["refine"], self.t.help(b)))
        self._adopt(self.mvs / "scene_textured.obj", t0, "scene*textur*.obj")

    def final_mesh(self) -> Path | None:
        for n in ("scene_refined.ply", "scene_mesh.ply"):
            if (self.mvs / n).exists():
                return self.mvs / n
        return None

    def do_export(self):
        self.export.mkdir(parents=True, exist_ok=True)
        for p in self.mvs.glob("scene_textured*"):
            if p.suffix.lower() != ".mvs":
                shutil.copy2(p, self.export / p.name)
        m = self.final_mesh()
        if m:
            shutil.copy2(m, self.export / "mesh.ply")
        if (self.mvs / "scene_dense.ply").exists():
            shutil.copy2(self.mvs / "scene_dense.ply", self.export / "dense.ply")
        self.log(f"  exported to {self.export}")

    # ---------------------------------------------------------------- scale
    def marker_scale(self) -> dict:
        """Scale from the coded targets: detect ArUco markers in the undistorted images (else the original
        photos), triangulate with the COLMAP model, compare with cad/targets.json. {'available': False,
        'note': why} if cv2, the layout, the model or the markers are missing. Detections are cached."""
        layout, why = load_targets(Path(self.o.targets) if self.o.targets else ROOT / "cad" / "targets.json")
        if not layout:
            return {"available": False, "note": why}
        und = self.dense / "sparse"
        if (self.dense / "images").is_dir() and (und / "images.txt").exists() and (und / "cameras.txt").exists():
            img_dir, mdir, cache, src = self.dense / "images", und, self.p / "markers_undistorted.json", "undistorted photos"
        elif (self.txt / "images.txt").exists() and (self.txt / "cameras.txt").exists():
            img_dir, mdir, cache, src = self.img_dir, self.txt, self.p / "markers.json", "original photos"
        else:
            return {"available": False, "note": "no text model to triangulate with"}
        model = {"cameras": parse_cameras_txt(mdir / "cameras.txt"), "images": parse_images_txt(mdir / "images.txt")}
        det = read_json(cache)
        if not (isinstance(det, dict) and det.get("available") and det.get("dictionary") == layout["dictionary"]):
            if not self.o.aruco:
                return {"available": False, "note": "markers not detected (run without --no-aruco)"}
            det = detect_aruco(img_dir, [m["name"] for m in model["images"].values()], layout["dictionary"])
            if not det.get("available"):
                return {"available": False, "note": det.get("note", "ArUco detection unavailable")}
            write_json(cache, det)
        if not det.get("corners"):
            return {"available": False, "note": "no coded targets seen in the photos"}
        res = scale_from_markers(det["corners"], model, layout)
        res["source"] = src
        return res

    def resolve_scale(self) -> dict:
        """Work out mm per model unit from (best first) two picked points or a measured distance,
        or the camera distance on the rail (cameras sit on a sphere round the axes' crossing)."""
        o = self.o
        old = read_json(self.p / "scale.json", {}) or {}
        sc = {"applied": False, "pending_mm": o.scale_mm or old.get("pending_mm") or old.get("mm")}
        sp = read_json(self.p / "sparse_stats.json", {}) or {}
        sph = sp.get("camera_sphere")
        cam_mm = o.camera_distance_mm or self.meta.get("camera_distance_mm") or old.get("camera_distance_mm")
        cam_factor = None
        if cam_mm and sph:
            cam_factor = cam_mm / sph["radius"]
            sc.update(camera_distance_mm=cam_mm, sphere_radius=sph["radius"], sphere_rms_pct=round(sph["rms_pct"], 2))
        model_dist = None
        if o.scale_points:
            a, b = parse_point_pair(o.scale_points)
            model_dist = math.dist(a, b)
            sc["points"] = [a, b]
        elif o.scale_model_dist:
            model_dist = o.scale_model_dist
        mk = self.marker_scale()
        sc["targets"] = mk
        if model_dist and o.scale_mm:
            sc.update(applied=True, method="known distance", mm=o.scale_mm, model_dist=model_dist,
                      factor=o.scale_mm / model_dist)
        elif model_dist:
            raise SystemExit("give the real distance too: --scale-mm 50 (run) or --mm 50 (scale)")
        elif old.get("applied") and old.get("method") == "known distance":
            sc.update({k: old[k] for k in ("applied", "method", "mm", "model_dist", "factor", "points") if k in old})
        elif mk.get("available") and mk["spread_pct"] < 3.0:
            sc.update(applied=True, method="coded targets", factor=mk["factor"])
        elif cam_factor:
            sc.update(applied=True, method="camera-distance", factor=cam_factor)
        if mk.get("available") and sc.get("applied") and sc["method"] != "coded targets":
            mk["vs_applied_pct"] = round(100 * (mk["factor"] - sc["factor"]) / sc["factor"], 2)
        if sc.get("applied") and sc["method"] in ("known distance", "coded targets") and cam_factor:
            sc["cross_check_pct"] = round(100 * (cam_factor - sc["factor"]) / sc["factor"], 2)
        if cam_mm and not sph:
            sc["note"] = "camera distance given but the camera positions don't fit a sphere (one ring only?)"
        return sc

    def apply_scale(self):
        if not (self.p / "sparse_stats.json").exists():
            return
        old_expect = (read_json(self.p / "scale.json", {}) or {}).get("expect_mm")
        sc = self.resolve_scale()
        sc["time"] = now()
        if sc.get("applied") and (self.export / "mesh.ply").exists():
            out = self.export / "scaled"
            if out.exists():
                shutil.rmtree(out)
            out.mkdir()
            f = sc["factor"]
            scale_ply(self.export / "mesh.ply", out / "mesh_mm.ply", f)
            verts, faces = read_ply_mesh(out / "mesh_mm.ply")
            write_stl(out / "mesh_mm.stl", verts, faces)
            sc["edges"] = edge_stats(verts, faces)
            for p in self.export.glob("scene_textured*"):
                if p.suffix.lower() == ".obj":
                    scale_obj(p, out / p.name, f)
                elif p.is_file():
                    shutil.copy2(p, out / p.name)             # .mtl and textures, names unchanged
            sc["files"] = sorted(x.name for x in out.iterdir())
            self.log(f"scale x{f:.6g} ({sc['method']}) applied: {out}")
        exp = self.o.expect or old_expect
        if exp:
            sc["expect_mm"] = list(exp)
            sc["expect"] = self.expect_result(sc, exp)
        write_json(self.p / "scale.json", sc)

    def expect_result(self, sc: dict, expected) -> dict:
        """--expect: the scaled mesh (else the dense cloud) against the size entered, along its principal axes."""
        if not sc.get("applied"):
            return {"error": "needs a scale first"}
        for src in (self.export / "scaled" / "mesh_mm.ply", self.export / "mesh.ply", self.export / "dense.ply"):
            if src.exists():
                try:
                    verts = read_ply_mesh(src)[0]
                except Exception as e:
                    return {"error": f"{src.name}: {e}"}
                k = 1.0 if src.parent.name == "scaled" else sc["factor"]
                r = expect_check([(v[0] * k, v[1] * k, v[2] * k) for v in verts], tuple(expected))
                r["file"] = src.name
                return r
        return {"error": "no mesh or point cloud exported yet"}

    # ---------------------------------------------------------------- report
    def mesh_info(self) -> dict | None:
        m = self.export / "mesh.ply"
        if not m.exists():
            return None
        cache = read_json(self.p / "mesh_stats.json", {}) or {}
        st = m.stat()
        if cache.get("size") == st.st_size and cache.get("mtime") == st.st_mtime:
            return cache
        info = mesh_stats(m)
        info.update(size=st.st_size, mtime=st.st_mtime)
        write_json(self.p / "mesh_stats.json", info)
        return info

    def report(self, out_md=True) -> dict:
        images = read_json(self.p / "images.json", {}) or {}
        sp = read_json(self.p / "sparse_stats.json")
        sc = read_json(self.p / "scale.json")
        state = read_json(self.p / "state.json", {}) or {}
        mesh = self.mesh_info()
        crit = grade_images(images.get("summary", {})) if images else []
        if sp is not None:
            crit += grade_sparse(sp) + grade_priors(sp)
        crit += grade_mesh(mesh)
        crit += grade_scale(sc) + grade_targets(sc) + grade_expect(sc) + grade_edges(sc)
        failed = state.get("failed")
        rep = {"scan": self.scan.name, "generated": now(), "overall": overall(crit, failed),
               "quality": (state.get("options") or {}).get("quality"), "tools": state.get("tools"), "criteria": crit,
               "advice": [c["advice"] for c in crit if c["advice"]], "halt": state.get("halt"), "failed_step": failed,
               "steps": state.get("steps", {}), "total_seconds": state.get("seconds"),
               "images": images.get("summary"), "markers": images.get("markers"),
               "masks": read_json(self.p / "masks.json"), "sparse": sp, "mesh": mesh, "scale": sc,
               "files": sorted(str(p.relative_to(self.p).as_posix()) for p in self.export.rglob("*") if p.is_file())
               if self.export.exists() else []}
        if failed:
            rep["advice"].insert(0, f"step '{failed}' failed: {state['steps'].get(failed, {}).get('message')}; "
                                    "fix it, then run again with --resume")
        write_json(self.p / "report.json", rep)
        (self.p / "report.md").write_text(render_md(rep), encoding="utf-8")
        return rep


def render_md(r: dict) -> str:
    L = [f"# Processing report: {r['scan']}", "",
         f"Generated {r['generated']}" + (f", quality {r['quality']}" if r.get("quality") else "")
         + (f", total {fmt_dur(r['total_seconds'])}" if r.get("total_seconds") else "")
         + "".join(f", {k} {v}" for k, v in (r.get("tools") or {}).items() if v), "",
         f"**Overall: {r['overall']}**", ""]
    if r.get("halt"):
        L += [f"Stopped after **{r['halt']['after']}**: {r['halt']['reason']}", ""]
    L += ["| Check | Value | Target | Result |", "|---|---|---|---|"]
    for c in r["criteria"]:
        L.append(f"| {c['label']} | {c['value']} | {c['target']} | {c['grade']} |")
    L += ["", "## What to do next", ""]
    if r["advice"]:
        L += [f"- {a}" for a in r["advice"]]
    elif r["overall"] == "PASS":
        L.append("- Nothing to fix. Clean up and mirror the wing in Blender (docs/processing.md, Blender).")
    L.append("")
    s = r.get("images") or {}
    if s:
        L += ["## Photos", "",
              f"- {s.get('readable')} readable of {s.get('count')}" + (f"; scan.json recorded {s['expected']}"
                                                                        if s.get("expected") else "")
              + (f", the profile plans {s['planned']}" if s.get("planned") else ""),
              f"- camera: {', '.join(s.get('camera') or []) or 'unknown'}; sizes: {s.get('sizes')}",
              f"- focal: {s.get('focal') or 'missing'}; 35 mm equivalent: {s.get('focal35') or '-'}; "
              f"shutter: {s.get('exposure_time') or '-'}; ISO: {s.get('iso') or '-'}",
              f"- poses known for {s.get('with_pose', 0)} photos"]
        b = s.get("blur") or {}
        if b.get("available"):
            L.append(f"- sharpness median {b['median']}; soft (under {b['threshold']}): "
                     + (", ".join(b["blurry"][:12]) + (" ..." if len(b["blurry"]) > 12 else "") if b["blurry"] else "none"))
        if s.get("near_duplicates"):
            L.append(f"- {len(s['near_duplicates'])} neighbour pairs look almost identical (did the rig move?): "
                     + ", ".join("/".join(p) for p in s["near_duplicates"][:5]))
        mk = r.get("markers") or {}
        if mk:
            L.append("- coded targets: " + (f"{mk.get('images_with_markers')} photos show markers {mk.get('ids')}"
                                            if mk.get("available") else mk.get("note", "")))
        if r.get("masks"):
            L.append(f"- masks: {r['masks']}")
        L.append("")
    sp = r.get("sparse")
    if sp:
        L += ["## Alignment (COLMAP)", "", f"- models: {sp.get('models')} {sp.get('model_sizes') or ''}"]
        st = sp.get("stats")
        if st:
            L += [f"- registered {st['registered']}/{st['total_images']}, {st['points']:,} points, "
                  f"{st['observations']:,} observations, {st['mean_obs_per_image']} per photo",
                  f"- camera: {st['cameras']}"]
        if sp.get("pose_check"):
            pc = sp["pose_check"]
            L.append(f"- relative angles vs the rig: {pc['pairs']} pairs, median {pc['median_deg']}°, "
                     f"90% under {pc['p90_deg']}°" + (f"; odd photos: {', '.join(pc['bad_images'][:8])}"
                                                    if pc["bad_images"] else ""))
        pr_ = sp.get("priors")
        if pr_:
            L.append(f"- rig pose priors ({pr_['mode']}{', model aligned to them' if pr_.get('aligned') else ''}): camera "
                     f"centres fit the rig's yaw/pitch to {pr_['rms_pct']:.2f}% of the camera distance"
                     + (f"; implied scale {pr_['mm_per_unit']:.6g} mm per model unit" if pr_.get("mm_per_unit") else "")
                     + f"; yaw sign {pr_['yaw_sign']:+d}, pitch sign {pr_['pitch_sign']:+d}")
        if sp.get("camera_sphere"):
            cs = sp["camera_sphere"]
            L.append(f"- camera positions fit a sphere of radius {cs['radius']:.4g} model units "
                     f"(rms {cs['rms_pct']:.2f}%)")
        L.append("")
    m = r.get("mesh")
    if m and not m.get("error"):
        L += ["## Mesh (OpenMVS)", "", f"- {m['file']}: {m['vertices']:,} vertices, {m['faces']:,} faces, "
              f"watertight: {'yes' if m['watertight'] else 'no'} ({m['method']} check)",
              f"- bounding box (model units, includes platter and holder): "
              + " x ".join(f"{x:.4g}" for x in m["bbox"]), ""]
    sc = r.get("scale") or {}
    L += ["## Scale", ""]
    if sc.get("applied"):
        L.append(f"- {sc['method']}: x{sc['factor']:.6g} mm per model unit"
                 + (f" ({sc['mm']} mm / {sc['model_dist']:.6g})" if sc.get("model_dist") else "")
                 + (f"; scaled files in export/scaled/: {', '.join(sc.get('files', []))}" if sc.get("files") else ""))
        if m and not m.get("error"):
            L.append("- bounding box in mm: " + " x ".join(f"{x * sc['factor']:.1f}" for x in m["bbox"]))
    else:
        L.append("- not applied (see What to do next)")
    t = sc.get("targets") or {}
    if t.get("available"):
        L.append(f"- coded targets ({t.get('source')}): {len(t['markers_used'])} markers {t['markers_used']}, {t['points']} points, "
                 f"{t['pairs']} distances, x{t['factor']:.6g} mm per model unit, spread {t['spread_pct']:.2f}%"
                 + (f"; {t['check_mm']:.2f} mm measured where {t['crosshair_mm']:.1f} is known" if t.get("check_mm") is not None else ""))
    elif t:
        L.append(f"- coded targets: not used ({t.get('note')})")
    e = sc.get("expect")
    if e and not e.get("error"):
        L.append(f"- size along the principal axes (from {e.get('file')}): " + " x ".join(f"{v:.1f}" for v in e["measured_mm"])
                 + " mm; expected " + " x ".join(f"{v:g}" for v in e["expected_mm"]))
    if sc.get("camera_distance_mm"):
        L.append(f"- camera distance {sc['camera_distance_mm']} mm, sphere radius {sc.get('sphere_radius', 0):.4g}, "
                 f"fit rms {sc.get('sphere_rms_pct')}%")
    L += ["", "## Steps", "", "| Step | Status | Time |", "|---|---|---|"]
    for k, v in (r.get("steps") or {}).items():
        L.append(f"| {k} | {v.get('status', '')} | {fmt_dur(v['seconds']) if v.get('seconds') is not None else ''} |")
    if r.get("files"):
        L += ["", "## Files", ""] + [f"- process/{f}" for f in r["files"]]
    L.append("")
    return "\n".join(L)


# ====================================================================== CLI
def resolve_scan(arg: str) -> Path:
    p = Path(arg)
    if p.is_dir():
        return p.resolve()
    if (SCANS / arg).is_dir():
        return (SCANS / arg).resolve()
    raise SystemExit(f"no scan folder {arg} (nor {SCANS / arg})")


def measure(path: Path, expect=None, out=print) -> int:
    """process.py measure: the final check on the cleaned wing (holder and platter cut away in Blender)."""
    if not path.exists():
        raise SystemExit(f"no such file: {path}")
    verts, faces = read_mesh(path)
    crit = []
    if expect:
        e = expect_check(verts, tuple(expect))
        e["cleaned"] = True
        crit += grade_expect({"expect": e})
    crit += grade_edges({"edges": edge_stats(verts, faces)}, final=True)
    out(f"{path.name}: {len(verts):,} vertices, {len(faces):,} faces; oriented size "
        + " x ".join(f"{x:.1f}" for x in pca_extents(verts)) + " mm")
    for c in crit:
        out(f"  {c['grade']:4}  {c['label']}: {c['value']}" + (f"\n        {c['advice']}" if c["advice"] else ""))
    return 2 if any(c["grade"] == "FAIL" for c in crit) else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="See docs/processing.md")
    sub = ap.add_subparsers(dest="action", required=True)

    def tool_args(p):
        p.add_argument("--colmap", help="colmap.exe, COLMAP.bat or the COLMAP folder (else COLMAP_EXE or PATH)")
        p.add_argument("--openmvs-dir", help="folder with the OpenMVS binaries (else OPENMVS_DIR or PATH)")

    d = sub.add_parser("doctor", help="find COLMAP/OpenMVS, check RAM and disk")
    tool_args(d)
    r = sub.add_parser("run", help="process a scan folder")
    r.add_argument("scan_dir")
    tool_args(r)
    r.add_argument("--quality", choices=sorted(QUALITY), default="medium")
    r.add_argument("--mask", action="store_true", help="experimental: mask the still, dark background")
    r.add_argument("--mask-dark", type=int, default=80, help="masks: only pixels darker than this (0-255) can go")
    r.add_argument("--scale-mm", type=float, help="real distance between the scale points, e.g. 50 (crosshairs)")
    r.add_argument("--scale-points", help="two points in model units: \"x1,y1,z1;x2,y2,z2\" (use = if it starts with -)")
    r.add_argument("--scale-model-dist", type=float, help="distance between the scale points measured in the model")
    r.add_argument("--camera-distance-mm", type=float, help="lens to the tilt/turn axes' crossing (rail scale)")
    r.add_argument("--resume", action="store_true", help="skip steps whose output is already there")
    r.add_argument("--fresh", action="store_true", help="start again (keeps the old process/ as process.old-*)")
    r.add_argument("--force", action="store_true", help="carry on past failed photo/alignment checks")
    r.add_argument("--matcher", choices=["auto", "exhaustive", "pairs", "sequential", "vocab"], default="auto")
    r.add_argument("--pair-angle", type=float, default=45.0, help="pairs matcher: max angle between views (deg)")
    r.add_argument("--vocab-tree", help="vocabulary tree file for --matcher vocab")
    r.add_argument("--camera-model", default="SIMPLE_RADIAL",
                   choices=["SIMPLE_PINHOLE", "PINHOLE", "SIMPLE_RADIAL", "RADIAL", "OPENCV"])
    g = r.add_mutually_exclusive_group()
    g.add_argument("--refine", dest="refine", action="store_true", default=None, help="run RefineMesh (default: high only)")
    g.add_argument("--no-refine", dest="refine", action="store_false")
    r.add_argument("--skip-blurry", action="store_true", help="leave soft photos out")
    r.add_argument("--no-aruco", action="store_true", help="don't look for coded targets")
    r.add_argument("--priors", choices=["auto", "mapper", "align", "off"], default="auto",
                   help="rig pose priors: auto = pose_prior_mapper if COLMAP has it, else align afterwards")
    r.add_argument("--yaw-sign", type=int, choices=[1, -1], default=1, help="flip the yaw convention of the priors")
    r.add_argument("--pitch-sign", type=int, choices=[1, -1], default=1, help="flip the pitch convention of the priors")
    r.add_argument("--targets", help="coded-target layout (default cad/targets.json)")
    r.add_argument("--expect", help="expected size in mm, LxW or LxWxH (e.g. 76x31): the report compares it")
    r.add_argument("--verbose", "-v", action="store_true", help="show the tools' output too")
    rp = sub.add_parser("report", help="rebuild and print the report")
    rp.add_argument("scan_dir")
    s = sub.add_parser("scale", help="apply scale after measuring the model")
    s.add_argument("scan_dir")
    s.add_argument("--mm", type=float, help="real distance (mm), e.g. 50 for the crosshairs")
    s.add_argument("--points", help="two points in model units: \"x1,y1,z1;x2,y2,z2\"")
    s.add_argument("--model-dist", type=float, help="the same distance measured in the model")
    s.add_argument("--camera-distance-mm", type=float, help="scale from the camera distance instead")
    s.add_argument("--expect", help="expected size in mm, LxW or LxWxH")
    s.add_argument("--targets", help="coded-target layout (default cad/targets.json)")
    ms = sub.add_parser("measure", help="check a cleaned mesh (Blender export, mm): size vs --expect, edge lengths")
    ms.add_argument("mesh", help=".stl, .ply or .obj in mm (holder and platter cut away)")
    ms.add_argument("--expect", help="calipered size in mm, LxW or LxWxH (e.g. 76x31)")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(errors="replace")               # old Windows consoles and the degree sign
    except (AttributeError, ValueError):
        pass

    if a.action == "doctor":
        return doctor(a.colmap, a.openmvs_dir)
    if a.action == "measure":
        try:
            expect = parse_expect(a.expect) if a.expect else None
        except ValueError as e:
            ap.error(str(e))
        return measure(Path(a.mesh), expect)
    scan = resolve_scan(a.scan_dir)
    if a.action == "run":
        if a.scale_points or a.scale_model_dist:
            if not a.scale_mm:
                ap.error("--scale-points/--scale-model-dist need --scale-mm")
        if a.scale_points:
            try:
                parse_point_pair(a.scale_points)
            except ValueError as e:
                ap.error(str(e))
        try:
            expect = parse_expect(a.expect) if a.expect else None
        except ValueError as e:
            ap.error(str(e))
        o = Options(quality=a.quality, mask=a.mask, mask_dark=a.mask_dark, scale_mm=a.scale_mm,
                    scale_points=a.scale_points, scale_model_dist=a.scale_model_dist,
                    camera_distance_mm=a.camera_distance_mm, resume=a.resume, fresh=a.fresh, force=a.force,
                    matcher=a.matcher, pair_angle=a.pair_angle, vocab_tree=a.vocab_tree, camera_model=a.camera_model,
                    refine=a.refine, skip_blurry=a.skip_blurry, aruco=not a.no_aruco, verbose=a.verbose,
                    priors=a.priors, yaw_sign=a.yaw_sign, pitch_sign=a.pitch_sign, targets=a.targets, expect=expect)
        pl = Pipeline(scan, o, Tools.find(a.colmap, a.openmvs_dir))
        try:
            rc = pl.run()
        except KeyboardInterrupt:
            print("\nstopped: carry on with --resume")
            return 1
        print()
        print((pl.p / "report.md").read_text(encoding="utf-8"))
        return rc
    try:
        expect = parse_expect(a.expect) if getattr(a, "expect", None) else None
    except ValueError as e:
        ap.error(str(e))
    pl = Pipeline(scan, Options(aruco=False, expect=expect, targets=getattr(a, "targets", None)), Tools())
    if not pl.p.exists():
        raise SystemExit(f"nothing processed yet in {scan}: python tools/process.py run {a.scan_dir}")
    if a.action == "scale":
        if not (a.camera_distance_mm or ((a.points or a.model_dist) and a.mm)):
            ap.error("give --mm with --points or --model-dist, or --camera-distance-mm")
        pl.o.scale_mm, pl.o.scale_points, pl.o.scale_model_dist = a.mm, a.points, a.model_dist
        pl.o.camera_distance_mm = a.camera_distance_mm
        if a.camera_distance_mm and not (a.points or a.model_dist):
            old = read_json(pl.p / "scale.json", {}) or {}
            if old.get("method") == "known distance":
                old["applied"] = False                        # switch method explicitly
                write_json(pl.p / "scale.json", old)
        pl.apply_scale()
        sc = read_json(pl.p / "scale.json", {})
        if not sc.get("applied"):
            print("scale not applied: " + (sc.get("note") or "no camera sphere in the alignment results"))
    rep = pl.report()
    print((pl.p / "report.md").read_text(encoding="utf-8"))
    return 2 if rep["overall"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
