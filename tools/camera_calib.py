"""Camera calibration plate for the P1S: learn where bed X/Y lands in the chamber camera's picture at each bed height.

  python tools/camera_calib.py make       STL + sliced plate: cad/out/plates/camera_calib.gcode.3mf (green PLA, AMS A3)
  python tools/camera_calib.py walk       the bed walk alone (squares already on the bed): camera_calib_walk.gcode.3mf
  python tools/camera_calib.py capture    save a camera frame from Home Assistant every 5 s until the run ends
                                          (start it as the print starts): cad/out/calib/frames/<time>.jpg
  python tools/camera_calib.py fit        letter the squares per bed height (labels.json, filled in by eye once), then
                                          calibrate the camera (lens + pose) -> cad/out/calib/printer_camera_calib.json

The plate (HA repo docs/printer.md, "skip just the failed part"): nine 20 x 20 mm squares, 3 layers (0.6 mm), centred at
X 30 / 128 / 226 and Y 30 / 118 / 206, plus an L beside the front-left square for orientation. One object, sliced
without arranging, so every square is where it's drawn (checked against the slicer's bbox after slicing).

Its end G-code (after the stock "hotend off") leaves the squares on the bed and walks the bed through Z_STEPS.
At each height the toolhead crawls along the rear, rear-left to rear-right and back, HOLD_S seconds each way
(so it never hides the same squares for long; and moves can't be skipped like a timed wait). The step order is fixed, so `fit` cuts the frames into steps by time from the first bed move.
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


def write_stl(bxs=None, thick=THICK, path=None) -> None:
    tris = []
    for x0, y0, x1, y1 in (bxs or boxes()):
        v = [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0),
             (x0, y0, thick), (x1, y0, thick), (x1, y1, thick), (x0, y1, thick)]
        faces = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
                 (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
        tris += [(v[a], v[b], v[c]) for a, b, c in faces]
    lines = ["solid camera_calib"]
    for a, b, c in tris:
        lines += ["  facet normal 0 0 0", "    outer loop"] + [f"      vertex {p[0]} {p[1]} {p[2]}" for p in (a, b, c)] \
                 + ["    endloop", "  endfacet"]
    lines.append("endsolid camera_calib")
    path = path or STL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="ascii", newline="\n")


def end_gcode() -> str:
    """Hold each bed height by crawling the toolhead along the rear (13 Dec: the first run's `M400 S45` waits
    didn't hold, so time comes from moves the firmware has to finish)."""
    (_, x0, y), (_, x1, _) = PARK
    feed = round(abs(x1 - x0) / HOLD_S * 60)            # mm/min: one crawl takes HOLD_S seconds
    lines = ["", "; ===== CAMERA CALIB START (tools/camera_calib.py) =====", "M400", "G90",
             "M106 P1 S0", "M106 P2 S0", "M106 P3 S0"]
    for z in Z_STEPS:
        lines += [f"; step Z{z}", f"G1 Z{z} F900", f"G1 X{x0} Y{y} F12000",
                  f"G1 X{x1} F{feed} ; crawl {HOLD_S} s", f"G1 X{x0} F{feed} ; crawl back"]
    lines += ["M400", "; ===== CAMERA CALIB END =====", ""]
    return "\n".join(lines)


PRESET = ROOT / "cad" / "bambu" / "P1S-camera-calib.json"


def write_preset() -> None:
    """A Studio printer preset whose end G-code carries the bed walk, so a re-slice in Studio keeps it
    (13 Dec: Studio re-sliced the .gcode.3mf before sending and dropped the walk)."""
    end = SL.complete("machine", SL.MACHINE)["machine_end_gcode"]
    hook = end.find("M104 S0 ; turn off hotend")
    if hook < 0:
        raise SystemExit("stock end G-code: hotend-off line not found")
    hook = end.index("\n", hook) + 1
    PRESET.write_text(json.dumps({
        "from": "User", "inherits": SL.MACHINE, "name": "P1S camera calib (bed walk)",   # Studio's user-preset form
        "printer_settings_id": "P1S camera calib (bed walk)", "printer_model": "Bambu Lab P1S",
        "printer_variant": "0.4", "version": "2.8.0.6",
        "machine_end_gcode": end[:hook] + end_gcode() + end[hook:]}, indent=4) + "\n", encoding="utf-8")
    print(PRESET)


WALK_MARK = [(231.0, 236.0, 241.0, 246.0)]          # 10 x 10 mm, one layer, back right: clear of the squares
WALK_STL = ROOT / "cad" / "out" / "stl" / "camera_calib_walk.stl"
WALK_PLATE = ROOT / "cad" / "out" / "plates" / "camera_calib_walk.gcode.3mf"


def walk() -> None:
    """Bed walk only, for squares already on the bed: a one-layer marker in the back-right corner, then the walk."""
    write_stl(WALK_MARK, 0.2, WALK_STL)
    make(WALK_STL, WALK_PLATE, [(WALK_MARK[0][0], WALK_MARK[0][1], WALK_MARK[0][2], WALK_MARK[0][3])])


def make(stl: Path | None = None, plate: Path | None = None, drawn=None) -> None:
    write_preset()
    exe = SL.studio()
    if not exe:
        raise SystemExit("Bambu Studio not found")
    if stl is None:
        write_stl()
    stl, plate, drawn = stl or STL, plate or PLATE, drawn or boxes()
    SL.FILAMENT = FILAMENT
    PLATE.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        files = SL._settings(tmp)
        cmd = [str(exe), "--arrange", "0", "--orient", "0", "--slice", "0",
               "--load-settings", f"{files['machine']};{files['process']}",
               "--load-filaments", str(files["filament"]), "--export-3mf", "out.3mf", "--outputdir", tmp, str(stl)]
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
        want = (min(b[0] for b in drawn), min(b[1] for b in drawn), max(b[2] for b in drawn), max(b[3] for b in drawn))
        shift = (round(bb[0] - want[0], 2), round(bb[1] - want[1], 2))
        if max(abs(bb[i] - want[i]) for i in range(4)) > 0.5:
            raise SystemExit(f"slicer moved the plate: bbox {bb} vs drawn {want}")
        end = gcode.find("; MACHINE_END_GCODE_START")
        hook = gcode.find("M104 S0 ; turn off hotend", end)
        if end < 0 or hook < 0:
            raise SystemExit("stock end G-code not found")
        hook = gcode.index("\n", hook) + 1
        data = (gcode[:hook] + end_gcode() + gcode[hook:]).encode("utf-8")
        with zipfile.ZipFile(src) as zi, zipfile.ZipFile(plate, "w", zipfile.ZIP_DEFLATED) as zo:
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
    print(f"{plate}: print {when[1].strip() if when else '?'}, {grams[1] if grams else '?'} g PLA, "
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


GREEN = ((80, 100, 40), (108, 255, 255))   # OpenCV HSV: the "green" PLA reads teal on this camera (13 Dec)
MIN_AREA = 120                             # px after closing: smaller teal bits are reflections and noise
L_CENTRE = (57.7, 29.7)                    # area centroid of L_MARK


def blobs(path: Path) -> list[dict]:
    import cv2
    import numpy as np
    img = cv2.imread(str(path))
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array(GREEN[0]), np.array(GREEN[1]))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, _, stats, cent = cv2.connectedComponentsWithStats(mask)
    out = []
    for i in range(1, n):
        x, y, w, h, a = stats[i]
        if a >= MIN_AREA:
            out.append({"u": float(cent[i][0]), "v": float(cent[i][1]), "area": int(a), "fill": a / float(w * h)})
    return out


def groups(frames: list[Path]) -> list[list[tuple[Path, list[dict]]]]:
    """Runs of consecutive frames whose blobs don't move: the bed is holding still (the toolhead may)."""
    runs, cur = [], []
    for f in frames:
        b = blobs(f)
        if not b:
            if cur:
                runs.append(cur)
            cur = []
            continue
        if cur:
            prev = cur[-1][1]
            d = sorted(min(abs(p["u"] - q["u"]) + abs(p["v"] - q["v"]) for q in prev) for p in b)
            if d[len(d) // 2] > 8:
                runs.append(cur)
                cur = []
        cur.append((f, b))
    if cur:
        runs.append(cur)
    return runs


def merged(run: list[tuple[Path, list[dict]]]) -> list[dict]:
    """Blobs seen in at least 3 frames of a run (the toolhead hides different ones at each park)."""
    cl = []
    for _, bs in run:
        for p in bs:
            for c in cl:
                if abs(p["u"] - c["u"]) + abs(p["v"] - c["v"]) < 15:
                    c["n"] += 1
                    c["su"] += p["u"]
                    c["sv"] += p["v"]
                    c["u"], c["v"] = c["su"] / c["n"], c["sv"] / c["n"]
                    c["area"] = max(c["area"], p["area"])
                    break
            else:
                cl.append({**p, "n": 1, "su": p["u"], "sv": p["v"]})
    return [c for c in cl if c["n"] >= 3]


LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def holds() -> list[tuple[int, list, list[dict]]]:
    """(Z, run, merged blobs) for each bed height, from the capture."""
    frames = sorted((CALIB / "frames").glob("*.jpg"), key=lambda f: float(f.stem))
    runs = groups(frames)
    per = len(PARK) * (HOLD_S + 2) / 5                   # frames per bed height
    steady = [r for r in runs if 0.6 * per <= len(r) <= 1.4 * per]
    for r in runs:
        if len(r) >= 4:
            print(f"  run {r[0][0].stem}: {len(r)} frames, {len(merged(r))} blobs" + ("  <- hold" if r in steady else ""))
    if len(steady) < len(Z_STEPS):
        raise SystemExit(f"found {len(steady)} holds, need {len(Z_STEPS)}: look at the runs above")
    steady = steady[-len(Z_STEPS):]
    out = []
    for z, run in zip(Z_STEPS, steady):
        found = sorted(merged(run), key=lambda p: (p["v"], p["u"]))
        out.append((z, run, found))
    return out


def world() -> dict[int, tuple[float, float]]:
    w = {s["n"]: (s["x"], s["y"]) for s in squares()}
    w[10] = L_CENTRE
    return w


def fit() -> None:
    """Pass 1 (no labels.json yet): write hold_Z*.jpg with every blob lettered, and labels.json to fill in
    ({"5": {"A": 1, "B": 10, ...}}: square number, 10 = the L; leave out blobs that aren't squares).
    Pass 2: calibrate the camera on every labelled square at every height (one rig of known 3D points:
    bed X, Y and height -Z), write printer_camera_calib.json and check_Z*.jpg."""
    import cv2
    import numpy as np
    hs = holds()
    labels_path = CALIB / "labels.json"
    if not labels_path.exists():
        tmpl = {}
        for z, run, found in hs:
            img = cv2.imread(str(run[len(run) // 2][0]))
            for i, p in enumerate(found):
                cv2.circle(img, (int(p["u"]), int(p["v"])), 5, (0, 0, 255), -1)
                cv2.putText(img, LETTERS[i], (int(p["u"]) + 6, int(p["v"]) - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.9,
                            (0, 0, 255), 2)
            cv2.imwrite(str(CALIB / f"hold_Z{z:03d}.jpg"), img)
            tmpl[str(z)] = {LETTERS[i]: None for i in range(len(found))}
        labels_path.write_text(json.dumps(tmpl, indent=1), encoding="utf-8")
        print(f"lettered pictures: {CALIB}/hold_Z*.jpg; fill in {labels_path} and run fit again")
        return
    labels = json.loads(labels_path.read_text(encoding="utf-8"))
    w = world()
    obj, imgp, tags = [], [], []
    size = None
    for z, run, found in hs:
        f = run[len(run) // 2][0]
        size = cv2.imread(str(f)).shape[1::-1]
        for letter, n in labels.get(str(z), {}).items():
            if n:
                p = found[LETTERS.index(letter)]
                obj.append((w[n][0], w[n][1], THICK - z))
                imgp.append((p["u"], p["v"]))
                tags.append((z, n))
    obj = np.array(obj, np.float32)
    imgp = np.array(imgp, np.float32)
    K = np.array([[size[0] * 0.5, 0, size[0] / 2], [0, size[0] * 0.5, size[1] / 2], [0, 0, 1]], np.float64)
    flags = cv2.CALIB_USE_INTRINSIC_GUESS | cv2.CALIB_FIX_ASPECT_RATIO | cv2.CALIB_ZERO_TANGENT_DIST
    rms, K, dist, rv, tv = cv2.calibrateCamera([obj], [imgp], size, K, None, flags=flags)
    proj = cv2.projectPoints(obj, rv[0], tv[0], K, dist)[0].reshape(-1, 2)
    err = np.linalg.norm(proj - imgp, axis=1)
    print(f"{len(obj)} points over {len(hs)} heights: rms {rms:.2f} px, worst {err.max():.1f} px "
          f"(Z{tags[int(err.argmax())][0]} square {tags[int(err.argmax())][1]})")
    for z, run, found in hs:
        img = cv2.imread(str(run[len(run) // 2][0]))
        edge = [(t, 0) for t in range(0, 257, 4)] + [(256, t) for t in range(0, 257, 4)] + \
               [(256 - t, 256) for t in range(0, 257, 4)] + [(0, 256 - t) for t in range(0, 257, 4)]
        ring = np.array([(x, y, -z) for x, y in edge], np.float32)
        pts = cv2.projectPoints(ring, rv[0], tv[0], K, dist)[0].reshape(-1, 2).astype(np.int32)
        cv2.polylines(img, [pts], True, (255, 0, 255), 2)
        for n, (x, y) in w.items():
            u, v = cv2.projectPoints(np.array([(x, y, THICK - z)], np.float32), rv[0], tv[0], K, dist)[0][0][0]
            cv2.circle(img, (int(u), int(v)), 7, (255, 0, 255), 2)
            cv2.putText(img, "L" if n == 10 else str(n), (int(u) + 8, int(v) - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                        (255, 0, 255), 2)
        for p in found:
            cv2.circle(img, (int(p["u"]), int(p["v"])), 3, (0, 255, 255), -1)
        cv2.putText(img, f"Z{z}  model rms {rms:.1f} px", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
        cv2.imwrite(str(CALIB / f"check_Z{z:03d}.jpg"), img)
    out = CALIB / "printer_camera_calib.json"
    out.write_text(json.dumps({
        "camera": CAMERA, "frame": list(size),
        "model": "OpenCV pinhole + radial distortion; world = bed X, Y (mm, slicer frame), height mm; "
                 "a point h mm above the bed when the nozzle is Z mm above the bed is at (x, y, h - Z)",
        "K": K.tolist(), "dist": dist.ravel().tolist(), "rvec": rv[0].ravel().tolist(), "tvec": tv[0].ravel().tolist(),
        "rms_px": round(float(rms), 2), "points": len(obj), "heights": [z for z, _, _ in hs]}, indent=1),
        encoding="utf-8")
    print(out)


MANUAL = CALIB / "manual"          # frames from a jog walk in Handy: Z<height>_<pass><k>.jpg (13 Dec)
SEED = 28.6                         # the height labelled by eye (labels_manual.json); the rest are tracked from it
TRACK_PX = 70                       # a square moves less than this between 10 mm steps


def manual_heights() -> dict[float, list[dict]]:
    by = {}
    for f in sorted(MANUAL.glob("Z*_*.jpg")):
        by.setdefault(float(f.stem[1:].split("_")[0]), []).append(f)
    out = {}
    for z, fs in sorted(by.items()):
        out[z] = [c for c in merged([(f, blobs(f)) for f in fs]) if c["n"] >= 2] if len(fs) >= 2 else []
        out[z].sort(key=lambda p: (p["v"], p["u"]))
    return out


def fit_manual() -> None:
    """Jog-walk frames: letter the seed height (pass 1), then track and calibrate (pass 2, labels_manual.json)."""
    import cv2
    import numpy as np
    hs = manual_heights()
    lab_path = CALIB / "labels_manual.json"
    if not lab_path.exists():
        f = sorted(MANUAL.glob(f"Z{SEED:05.1f}_*.jpg"))[0]
        img = cv2.imread(str(f))
        for i, p in enumerate(hs[SEED]):
            cv2.circle(img, (int(p["u"]), int(p["v"])), 5, (0, 0, 255), -1)
            cv2.putText(img, LETTERS[i], (int(p["u"]) + 6, int(p["v"]) - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
        cv2.imwrite(str(CALIB / "seed.jpg"), img)
        lab_path.write_text(json.dumps({LETTERS[i]: None for i in range(len(hs[SEED]))}, indent=1), encoding="utf-8")
        print(f"letter the squares in {CALIB / 'seed.jpg'} into {lab_path}")
        return
    seed = {n: (hs[SEED][LETTERS.index(l)]["u"], hs[SEED][LETTERS.index(l)]["v"])
            for l, n in json.loads(lab_path.read_text(encoding="utf-8")).items() if n}
    tracked = {SEED: seed}
    zs = sorted(hs)
    i0 = zs.index(SEED)
    for order in (zs[i0 + 1:], list(reversed(zs[:i0]))):           # out from the seed both ways
        prev = seed
        for z in order:
            cur, used = {}, set()
            for n, (u, v) in prev.items():
                d = [(abs(p["u"] - u) + abs(p["v"] - v), j) for j, p in enumerate(hs[z]) if j not in used]
                if d and min(d)[0] < TRACK_PX:
                    j = min(d)[1]
                    used.add(j)
                    cur[n] = (hs[z][j]["u"], hs[z][j]["v"])
            for n in prev:                                       # keep a lost square's last place to track from
                cur.setdefault(n, None)
            tracked[z] = {n: q for n, q in cur.items() if q}
            prev = {n: (q or prev[n]) for n, q in cur.items()}
    w = world()
    f0 = sorted(MANUAL.glob("Z*_*.jpg"))[0]
    size = cv2.imread(str(f0)).shape[1::-1]
    D4 = [lambda r, c: (r, c), lambda r, c: (c, r), lambda r, c: (2 - r, c), lambda r, c: (r, 2 - c),
          lambda r, c: (2 - r, 2 - c), lambda r, c: (2 - c, r), lambda r, c: (c, 2 - r), lambda r, c: (2 - c, 2 - r)]

    def solve(remap, mirror):
        obj, imgp, tags = [], [], []
        for z in zs:
            for n, (u, v) in tracked[z].items():
                m = n if n == 10 else (lambda rc: rc[0] * 3 + rc[1] + 1)(remap(*divmod(n - 1, 3)))
                obj.append(((-1 if mirror else 1) * w[m][0], w[m][1], THICK - z))
                imgp.append((u, v))
                tags.append((z, m))
        obj = np.array(obj, np.float32)
        imgp = np.array(imgp, np.float32)
        K = np.array([[size[0] * 0.5, 0, size[0] / 2], [0, size[0] * 0.5, size[1] / 2], [0, 0, 1]], np.float64)
        flags = (cv2.CALIB_USE_INTRINSIC_GUESS | cv2.CALIB_FIX_ASPECT_RATIO | cv2.CALIB_ZERO_TANGENT_DIST
                 | cv2.CALIB_FIX_K3)
        try:
            rms, K, dist, rv, tv = cv2.calibrateCamera([obj], [imgp], size, K, None, flags=flags)
        except cv2.error:
            return None
        return rms, K, dist, rv, tv, obj, imgp, tags

    tries = []
    for i, remap in enumerate(D4):
        for mirror in (False, True):
            r = solve(remap, mirror)
            if r:
                tries.append((r[0], i, mirror, r))
    tries.sort(key=lambda t: t[0])
    print("  grid turns tried (rms px): " + ", ".join(f"{t[1]}{'m' if t[2] else ''} {t[0]:.1f}" for t in tries[:6]))
    MIRROR = tries[0][2]
    remap = D4[tries[0][1]]
    # the L only picks the orientation (the frame edge crops it low down); refit on the squares, then drop
    # points more than 3x the median error (a lost track, the toolhead in the way) and fit once more
    for z in zs:
        tracked[z].pop(10, None)
    rms, K, dist, rv, tv, obj, imgp, tags = solve(remap, MIRROR)
    proj = cv2.projectPoints(obj, rv[0], tv[0], K, dist)[0].reshape(-1, 2)
    err = np.linalg.norm(proj - imgp, axis=1)
    bad = {tags[k] for k in range(len(tags)) if err[k] > max(6.0, 3 * float(np.median(err)))}
    if bad:
        print("  dropped: " + ", ".join(f"Z{z} sq{n}" for z, n in sorted(bad)))
        for z, n in bad:
            inv = next(m for m in range(1, 10) if (lambda rc: rc[0] * 3 + rc[1] + 1)(remap(*divmod(m - 1, 3))) == n)
            tracked[z].pop(inv, None)
        rms, K, dist, rv, tv, obj, imgp, tags = solve(remap, MIRROR)
    tracked = {z: {(n if n == 10 else (lambda rc: rc[0] * 3 + rc[1] + 1)(remap(*divmod(n - 1, 3)))): q
                   for n, q in t.items()}
               for z, t in tracked.items()}
    sx = -1 if MIRROR else 1
    proj = cv2.projectPoints(obj, rv[0], tv[0], K, dist)[0].reshape(-1, 2)
    err = np.linalg.norm(proj - imgp, axis=1)
    worst = np.argsort(-err)[:5]
    print(f"{len(obj)} points over {len(zs)} heights: rms {rms:.2f} px; worst " +
          ", ".join(f"Z{tags[k][0]} sq{tags[k][1]} {err[k]:.1f}px" for k in worst))
    for z in zs[::3] + [zs[-1]]:
        f = sorted(MANUAL.glob(f"Z{z:05.1f}_*.jpg"))[0]
        img = cv2.imread(str(f))
        edge = [(t, 0) for t in range(0, 257, 4)] + [(256, t) for t in range(0, 257, 4)] + \
               [(256 - t, 256) for t in range(0, 257, 4)] + [(0, 256 - t) for t in range(0, 257, 4)]
        ring = np.array([(sx * x, y, -z) for x, y in edge], np.float32)
        pts = cv2.projectPoints(ring, rv[0], tv[0], K, dist)[0].reshape(-1, 2)
        pts = np.nan_to_num(pts, nan=-9999).clip(-9999, 9999).astype(np.int32)
        cv2.polylines(img, [pts], False, (255, 0, 255), 2)
        for n, (x, y) in w.items():
            u, v = cv2.projectPoints(np.array([(sx * x, y, THICK - z)], np.float32), rv[0], tv[0], K, dist)[0][0][0]
            if not (np.isfinite(u) and np.isfinite(v) and -100 < u < size[0] + 100 and -100 < v < size[1] + 100):
                continue
            cv2.circle(img, (int(u), int(v)), 8, (255, 0, 255), 2)
            cv2.putText(img, "L" if n == 10 else str(n), (int(u) + 9, int(v) - 9), cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                        (255, 0, 255), 2)
        for n, (u, v) in tracked[z].items():
            cv2.circle(img, (int(u), int(v)), 3, (0, 255, 255), -1)
        cv2.putText(img, f"Z{z}  rms {rms:.1f} px", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
        cv2.imwrite(str(CALIB / f"check_Z{z:05.1f}.jpg"), img)
    out = CALIB / "printer_camera_calib.json"
    out.write_text(json.dumps({
        "camera": CAMERA, "frame": list(size), "source": "Handy jog walk 13 Dec, Z from the stock end (98.6) +- 10 mm steps",
        "model": "OpenCV pinhole + radial distortion. A bed point (x, y) (mm, slicer frame) h mm above the "
                 "plate, with the nozzle Z mm above the plate, projects as world point (mirror_x * x, y, h - Z)",
        "mirror_x": sx,
        "K": K.tolist(), "dist": dist.ravel().tolist(), "rvec": rv[0].ravel().tolist(), "tvec": tv[0].ravel().tolist(),
        "rms_px": round(float(rms), 2), "points": len(obj), "heights": zs}, indent=1), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    cmds = {"make": make, "walk": walk, "capture": capture, "fit": fit, "fit-manual": fit_manual}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        raise SystemExit(__doc__)
    cmds[sys.argv[1]]()
