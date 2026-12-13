"""Camera calibration plate for the P1S: learn where bed X/Y lands in the chamber camera's picture at each bed height.

  python tools/camera_calib.py make       STL + sliced plate: cad/out/plates/camera_calib.gcode.3mf (green PLA, AMS A3)
  python tools/camera_calib.py capture    save a camera frame from Home Assistant every 5 s until the run ends
                                          (start it as the print starts): cad/out/calib/frames/<time>.jpg
  python tools/camera_calib.py fit        find the squares per bed height, fit homographies -> cad/out/calib/printer_camera_calib.json

The plate (HA repo docs/printer.md, "skip just the failed part"): nine 20 x 20 mm squares, 3 layers (0.6 mm), centred at
X 30 / 128 / 226 and Y 30 / 118 / 206, plus an L beside the front-left square for orientation. One object, sliced
without arranging, so every square is where it's drawn (checked against the slicer's bbox after slicing).

Its end G-code (after the stock "hotend off") leaves the squares on the bed and walks the bed through Z_STEPS.
At each height the toolhead parks rear-left, then rear-right (so it never hides the same squares twice), HOLD_S
seconds each. The step order is fixed, so `fit` cuts the frames into steps by time from the first bed move.
Frames come from HA's camera proxy (token from ..\\HA\\.ha_token, or HA_TOKEN), so nothing changes in HA.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import slice as SL  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STL = ROOT / "cad" / "out" / "stl" / "camera_calib.stl"
PLATE = ROOT / "cad" / "out" / "plates" / "camera_calib.gcode.3mf"
CALIB = ROOT / "cad" / "out" / "calib"
FILAMENT = "Bambu PLA Basic @BBL X1C"
SIZE = 20.0
THICK = 0.6
XS = (30.0, 128.0, 226.0)
YS = (30.0, 118.0, 206.0)
L_MARK = [(48.0, 20.0, 78.0, 26.0), (48.0, 20.0, 54.0, 50.0)]   # x0, y0, x1, y1: an L beside the front-left square
Z_STEPS = (5, 25, 50, 100, 150, 200)
PARK = (("rear-left", 20, 250), ("rear-right", 236, 250))
HOLD_S = 45
SETTLE_S = 5                       # each hold starts with a move: frames in the first SETTLE_S are dropped
HA = "http://192.168.0.100:8123"
CAMERA = "camera.p1s_camera"


def squares() -> list[dict]:
    out = []
    for j, y in enumerate(YS):            # numbered front-left first, left to right, then rows going back
        for i, x in enumerate(XS):
            out.append({"n": j * 3 + i + 1, "x": x, "y": y})
    return out


def boxes() -> list[tuple[float, float, float, float]]:
    h = SIZE / 2
    return [(s["x"] - h, s["y"] - h, s["x"] + h, s["y"] + h) for s in squares()] + L_MARK


def write_stl() -> None:
    tris = []
    for x0, y0, x1, y1 in boxes():
        v = [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0),
             (x0, y0, THICK), (x1, y0, THICK), (x1, y1, THICK), (x0, y1, THICK)]
        faces = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
                 (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
        tris += [(v[a], v[b], v[c]) for a, b, c in faces]
    lines = ["solid camera_calib"]
    for a, b, c in tris:
        lines += ["  facet normal 0 0 0", "    outer loop"] + [f"      vertex {p[0]} {p[1]} {p[2]}" for p in (a, b, c)] \
                 + ["    endloop", "  endfacet"]
    lines.append("endsolid camera_calib")
    STL.parent.mkdir(parents=True, exist_ok=True)
    STL.write_text("\n".join(lines) + "\n", encoding="ascii", newline="\n")


def end_gcode() -> str:
    lines = ["", "; ===== CAMERA CALIB START (tools/camera_calib.py) =====", "M400", "G90",
             "M106 P1 S0", "M106 P2 S0", "M106 P3 S0"]
    for z in Z_STEPS:
        for name, x, y in PARK:
            lines += [f"; step Z{z} {name}", f"G1 Z{z} F900", f"G1 X{x} Y{y} F12000", "M400", f"M400 S{HOLD_S}"]
    lines += ["; ===== CAMERA CALIB END =====", ""]
    return "\n".join(lines)


def make() -> None:
    exe = SL.studio()
    if not exe:
        raise SystemExit("Bambu Studio not found")
    write_stl()
    SL.FILAMENT = FILAMENT
    PLATE.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        files = SL._settings(tmp)
        cmd = [str(exe), "--arrange", "0", "--orient", "0", "--slice", "0",
               "--load-settings", f"{files['machine']};{files['process']}",
               "--load-filaments", str(files["filament"]), "--export-3mf", "out.3mf", "--outputdir", tmp, str(STL)]
        run = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=900)
        res = Path(tmp) / "result.json"
        result = json.loads(res.read_text(encoding="utf-8")) if res.exists() else {}
        if run.returncode or result.get("return_code"):
            raise SystemExit(f"slice failed: {result.get('error_string', run.stderr[-2000:])}")
        src = Path(tmp) / "out.3mf"
        with zipfile.ZipFile(src) as z:
            meta = json.loads(z.read("Metadata/plate_1.json"))
            gcode = z.read("Metadata/plate_1.gcode").decode("utf-8")
        bb = meta["bbox_objects"][0]["bbox"]
        want = (min(b[0] for b in boxes()), min(b[1] for b in boxes()), max(b[2] for b in boxes()), max(b[3] for b in boxes()))
        shift = (round(bb[0] - want[0], 2), round(bb[1] - want[1], 2))
        if max(abs(bb[i] - want[i]) for i in range(4)) > 0.5:
            raise SystemExit(f"slicer moved the plate: bbox {bb} vs drawn {want}")
        end = gcode.find("; MACHINE_END_GCODE_START")
        hook = gcode.find("M104 S0 ; turn off hotend", end)
        if end < 0 or hook < 0:
            raise SystemExit("stock end G-code not found")
        hook = gcode.index("\n", hook) + 1
        data = (gcode[:hook] + end_gcode() + gcode[hook:]).encode("utf-8")
        with zipfile.ZipFile(src) as zi, zipfile.ZipFile(PLATE, "w", zipfile.ZIP_DEFLATED) as zo:
            for item in zi.infolist():
                if item.filename == "Metadata/plate_1.gcode":
                    zo.writestr(item, data)
                elif item.filename == "Metadata/plate_1.gcode.md5":
                    zo.writestr(item, hashlib.md5(data).hexdigest().upper())
                else:
                    zo.writestr(item, zi.read(item.filename))
    when = re.search(r"total estimated time: ([^\n]+)", gcode)
    grams = re.search(r"total filament weight \[g\] : ([\d.]+)", gcode)
    hold = len(Z_STEPS) * len(PARK) * HOLD_S / 60
    print(f"{PLATE}: print {when[1].strip() if when else '?'}, {grams[1] if grams else '?'} g PLA, "
          f"then {hold:.0f} min of bed moves; bbox {bb} (shift {shift})")


def token() -> str:
    if os.environ.get("HA_TOKEN"):
        return os.environ["HA_TOKEN"]
    return (ROOT.parent / "HA" / ".ha_token").read_text(encoding="utf-8").strip()


def ha_get(path: str, tok: str) -> bytes:
    req = urllib.request.Request(HA + path, headers={"Authorization": f"Bearer {tok}"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()


def capture() -> None:
    tok = token()
    frames = CALIB / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    log = (CALIB / "capture.log").open("a", encoding="utf-8")
    idle = None
    print("waiting for the print to start...")
    while json.loads(ha_get("/api/states/sensor.p1s_print_status", tok))["state"] not in ("prepare", "running"):
        time.sleep(5)
    print("started: capturing every 5 s")
    while True:
        try:
            status = json.loads(ha_get("/api/states/sensor.p1s_print_status", tok))["state"]
            stage = json.loads(ha_get("/api/states/sensor.p1s_current_stage", tok))["state"]
            img = ha_get(f"/api/camera_proxy/{CAMERA}", tok)
            t = time.time()
            (frames / f"{t:.1f}.jpg").write_bytes(img)
            log.write(f"{t:.1f}\t{status}\t{stage}\n")
            log.flush()
        except Exception as e:  # noqa: BLE001  keep capturing through a blip
            print("capture:", e)
            status = "?"
        if status not in ("running", "prepare", "pause", "?"):
            idle = idle or time.time()
            if time.time() - idle > 120:
                break
        else:
            idle = None
        time.sleep(5)
    print("capture finished:", len(list(frames.glob("*.jpg"))), "frames")


def fit() -> None:
    raise SystemExit("fit: written once the frames are in (needs a look at real frames first)")


if __name__ == "__main__":
    cmds = {"make": make, "capture": capture, "fit": fit}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        raise SystemExit(__doc__)
    cmds[sys.argv[1]]()
