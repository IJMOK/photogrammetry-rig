"""Auto push-off plates for the P1S: print a batch of plates unattended, the printer clearing its own bed.

  python tools/pushoff.py slice [plate ...]     slice plates for push-off (all from slice_all.ps1 if none)
  python tools/pushoff.py batch NAME plate ...  chain push-off plates into one print job: push/batch_NAME.gcode.3mf
                                                (each plate runs whole: start, print, sweep, end; then the next)
  python tools/pushoff.py preset plate ...    a Studio printer preset carrying the plate's sweep (Studio re-slices)
  python tools/pushoff.py add FILE.gcode.3mf    add the sweep to a plate you sliced yourself in Bambu Studio
                                                (import cad/bambu/P1S-push-off.json as a printer preset first,
                                                so the arrange keeps the rear strip clear)

Writes cad/out/plates/push/<plate>.gcode.3mf and a report, docs/push-off.md.

How a plate clears itself (added after the stock end G-code turns the hotend off):
1. Cool: aux + chamber fans on, bed down clear of the parts, the toolhead crawls along the empty rear strip for
   COOL_MIN minutes (PETG lets go of textured PEI when cold; moves, not timed waits, which didn't hold 13 Dec).
2. Push every part off the front, rearmost part first. The nozzle comes down behind the part at about half
   its height and drives forward to Y -2; wide parts get a push every PUSH_PITCH mm. Rearmost first means the
   ground behind each part has already been cleared, so the toolhead never comes down on a part.
3. The stock end G-code carries on (bed down, motors off).

Slicing for push-off keeps the rear REAR_MM of the bed empty (as well as the cutter corner), so the toolhead
can always get behind the rearmost part. Parts land on the ramp (cad part `pushoff_ramp`, door open).

Toolhead footprint (TOOL_*) and the safe Y are estimates: check them on the printer with a test plate.
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import slice as SL  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STL = ROOT / "cad" / "out" / "stl"
OUT = ROOT / "cad" / "out" / "plates" / "push"
REPORT = ROOT / "docs" / "push-off.md"

REAR_MM = 50            # rear strip kept empty (3DQue's P1/X1 kit asks for ~50 mm)
MIN_H = 5.0             # parts lower than this aren't pushed (3DQue: 5-200 mm): they go on the thin plate
COOL_MIN = 15           # minutes of cooling before the push
TOOL_FRONT = 32         # est: toolhead body ahead of the nozzle (Y)
Y_MAX = 262             # furthest back the nozzle may go (the stock wipe uses Y265)
PUSH_PITCH = 45         # wide parts: a push every this many mm across
Z_MIN = 1.2             # lowest push height (textured PEI)
FLAT = 3.0              # parts lower than this get a warning
MACHINE_EXTRA = {"bed_exclude_area": ["0x0", "18x0", "18x28", "0x28",
                                      f"0x{256 - REAR_MM}", f"256x{256 - REAR_MM}", "256x256", "0x256"]}


def stl_height(name: str) -> float | None:
    stem = re.sub(r"\.stl$", "", name, flags=re.I)
    path = STL / f"{stem}.stl"
    if not path.exists():
        return None
    data = path.read_bytes()
    n = struct.unpack_from("<I", data, 80)[0]
    if 84 + n * 50 != len(data):
        zs = [float(l.split()[3]) for l in data.decode(errors="ignore").splitlines() if l.strip().startswith("vertex")]
    else:
        zs = []
        for i in range(n):
            v = struct.unpack_from("<9f", data, 84 + i * 50 + 12)
            zs += [v[2], v[5], v[8]]
    return max(zs) - min(zs)


def plan(objects: list[dict], max_z: float) -> tuple[list[dict], list[str]]:
    """objects: name, bbox [x0, y0, x1, y1], h. Returns pushes (x, y_from, z) in order, plus warnings."""
    warn, pushes = [], []
    for o in sorted(objects, key=lambda o: -o["bbox"][3]):
        x0, y0, x1, y1 = o["bbox"]
        h = o["h"] if o["h"] else max_z
        if not o["h"]:
            warn.append(f"{o['name']}: height unknown, using the plate's {max_z:.1f} mm")
        if h < FLAT:
            warn.append(f"{o['name']}: only {h:.1f} mm tall, pushed at {Z_MIN} mm: watch the first run")
        z = max(Z_MIN, min(h * 0.5, h - 1.0))
        y_from = y1 + TOOL_FRONT + 3
        if y_from > Y_MAX:
            warn.append(f"{o['name']}: rear edge at Y {y1:.0f}, the toolhead can't get behind it (re-slice with the rear strip clear)")
            continue
        n = max(1, int((x1 - x0 - 30) // PUSH_PITCH) + 1) if x1 - x0 > 60 else 1
        xs = [(x0 + x1) / 2] if n == 1 else [x0 + 15 + i * (x1 - x0 - 30) / (n - 1) for i in range(n)]
        for x in xs:
            pushes.append({"name": o["name"], "x": min(max(x, 5.0), 251.0), "y": y_from, "z": z, "h": h})
    return pushes, warn


def sweep_gcode(pushes: list[dict], heights: list[float]) -> str:
    lines = ["", "; ===== PUSH-OFF START (tools/pushoff.py) =====",
             "M400", "M106 P2 S255 ; aux fan: cool the bed", "M106 P3 S255 ; chamber fan"]
    remaining = sorted(heights, reverse=True)
    safe = min(250.0, (remaining[0] if remaining else 0) + 8)
    # Cool by crawling the toolhead along the empty rear strip, a minute per pass: 13 Dec the camera-calib run's
    # timed `M400 S45` waits didn't hold, and a move can't be skipped.
    lines += ["G90", f"G1 Z{safe:.1f} F900 ; bed down clear of every part", f"G1 X20 Y{Y_MAX - 6} F12000"]
    for i in range(COOL_MIN):
        lines.append(f"G1 X{236 if i % 2 == 0 else 20} F216 ; cooling, minute {i + 1}")
    lines += ["M400", "M106 P2 S0", "M106 P3 S0"]
    for p in pushes:
        lines += [f"; push {p['name']} (h {p['h']:.1f})",
                  f"G1 X{p['x']:.1f} Y{p['y']:.1f} F12000",
                  f"G1 Z{p['z']:.1f} F600",
                  "G1 Y-2 F1500",
                  f"G1 Z{safe:.1f} F900"]
    lines += ["M400", "; ===== PUSH-OFF END =====", ""]
    return "\n".join(lines)


def add_sweep(src: Path, dst: Path) -> dict:
    with zipfile.ZipFile(src) as z:
        meta = json.loads(z.read("Metadata/plate_1.json"))
        gcode = z.read("Metadata/plate_1.gcode").decode("utf-8")
    if "PUSH-OFF START" in gcode:
        raise SystemExit(f"{src.name} already has a push-off sweep")
    m = re.search(r"; max_z_height: ([\d.]+)", gcode) or re.search(r"G1 Z([\d.]+) F900 ; lower z a little", gcode)
    max_z = float(m[1]) if m else 50.0
    objects = [{"name": o["name"], "bbox": o["bbox"], "h": stl_height(o["name"])} for o in meta["bbox_objects"]]
    pushes, warn = plan(objects, max_z)
    end = gcode.find("; MACHINE_END_GCODE_START")
    hook = gcode.find("M104 S0 ; turn off hotend", end)
    if end < 0 or hook < 0:
        raise SystemExit(f"{src.name}: stock end G-code not found")
    hook = gcode.index("\n", hook) + 1
    new = gcode[:hook] + sweep_gcode(pushes, [o["h"] or max_z for o in objects]) + gcode[hook:]
    data = new.encode("utf-8")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for item in zi.infolist():
            if item.filename == "Metadata/plate_1.gcode":
                zo.writestr(item, data)
            elif item.filename == "Metadata/plate_1.gcode.md5":
                zo.writestr(item, hashlib.md5(data).hexdigest().upper())
            else:
                zo.writestr(item, zi.read(item.filename))
    return {"plate": dst.name.replace(".gcode.3mf", ""), "parts": len(objects), "pushes": len(pushes), "warn": warn,
            "minutes": COOL_MIN + round(len(pushes) * 0.4, 1)}


def plates_from_ps1() -> dict[str, list[str]]:
    txt = (ROOT / "tools" / "slice_all.ps1").read_text(encoding="utf-8")
    return {m[1]: re.findall(r'"([^"]+)"', m[2]) for m in re.finditer(r'"(\w+)"\s*=\s*@\(([^)]*)\)', txt)}


def report(rows: list[dict]) -> None:
    old = {}
    if REPORT.exists():                     # keep rows for plates not redone this run
        for l in REPORT.read_text(encoding="utf-8").splitlines():
            if l.startswith("| ") and not l.startswith("| Plate"):
                old[l.split("|")[1].strip()] = l
    lines = ["# Push-off plates (P1S prints a batch, clearing its own bed)", "",
             "Generated by `python tools/pushoff.py slice`. Files: `cad/out/plates/push/`. "
             "Each plate cools for "
             f"{COOL_MIN} min after printing, then the toolhead pushes every part off the front, rearmost first. "
             f"The rear {REAR_MM} mm of the bed is kept empty so the toolhead can always get behind the parts.", "",
             "**Before the first batch:** door open, ramp fitted, and run one plate while you watch.", "",
             "| Plate | Parts | Pushes | Clear time (min) | Watch |", "|---|---|---|---|---|"]
    for r in rows:
        old[r["plate"]] = (f"| {r['plate']} | {r['parts']} | {r['pushes']} | {r['minutes']} | "
                           + ("<br>".join(r["warn"]) or "") + " |")
    order = list(plates_from_ps1())
    lines += [old[k] for k in sorted(old, key=lambda k: order.index(k) if k in order else 99)]
    lines += ["", "## Batches (`python tools/pushoff.py batch`)", "",
              "One print job each, plates one after another (each homes, levels and purges again after the "
              "last one's sweep). If a sweep leaves a part behind the next plate prints onto it: print "
              "pitch_small alone first while watching, then the batches.", ""]
    lines += [f"- `batch_{k}.gcode.3mf`: {', '.join(v)}" for k, v in BATCHES.items()]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


BATCHES = {   # about 13 h, 13 h and 4.5 h
    "structure": ["upright_drive", "upright_idle", "pitch_arms", "camera_rail"],
    "drive": ["gearbox", "pitch_small", "camera_post", "cradle", "holders"],
    "extras": ["holders_extra", "cradle_uni", "polariser_arm", "bay_v3"],
}
BLOCKS = ("HEADER_BLOCK", "CONFIG_BLOCK")


def batch(name: str, plates: list[str]) -> Path:
    """One job that prints the plates one after another. Each plate's G-code goes in whole, so every plate
    homes, levels and purges again after the previous one's sweep. The header and settings blocks of the
    plates after the first are dropped (the printer reads the first file's header for time and filament).
    If a sweep leaves a part behind, the next plate prints onto it: watch the first batch."""
    parts, first, n = [], None, 0
    for p in plates:
        f = OUT / f"{p}.gcode.3mf"
        with zipfile.ZipFile(f) as z:
            g = z.read("Metadata/plate_1.gcode").decode("utf-8")
        if "PUSH-OFF START" not in g:
            raise SystemExit(f"{f.name} has no sweep")
        if first is None:
            first = f
        else:
            for b in BLOCKS:
                g = re.sub(rf"; {b}_START.*?; {b}_END\n", "", g, flags=re.S)
        n += g.count("; push ")
        parts.append(f"; ===== BATCH {name}: plate {len(parts) + 1}/{len(plates)} {p} =====\n" + g)
    data = "\n".join(parts).encode("utf-8")
    dst = OUT / f"batch_{name}.gcode.3mf"
    with zipfile.ZipFile(first) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for item in zi.infolist():
            if item.filename == "Metadata/plate_1.gcode":
                zo.writestr(item, data)
            elif item.filename == "Metadata/plate_1.gcode.md5":
                zo.writestr(item, hashlib.md5(data).hexdigest().upper())
            else:
                zo.writestr(item, zi.read(item.filename))
    print(f"{dst}: {len(plates)} plates, {n} pushes")
    return dst


def preset(plate: str) -> Path:
    """A Studio printer preset carrying this plate's sweep in its end G-code (13 Dec: Studio re-slices before
    sending, which drops a sweep added to the sliced file). Open push/<plate>.gcode.3mf in Studio (don't
    re-arrange: the sweep is for these positions), pick this printer preset, slice, send."""
    g = zipfile.ZipFile(OUT / f"{plate}.gcode.3mf").read("Metadata/plate_1.gcode").decode("utf-8")
    a, b = g.index("; ===== PUSH-OFF START"), g.index("; ===== PUSH-OFF END =====")
    sweep = "\n" + g[a:b] + "; ===== PUSH-OFF END =====\n"
    end = SL.complete("machine", SL.MACHINE)["machine_end_gcode"]
    hook = end.index("\n", end.index("M104 S0 ; turn off hotend")) + 1
    name = f"P1S push-off {plate}"
    out = ROOT / "cad" / "bambu" / f"P1S-push-{plate}.json"
    out.write_text(json.dumps({"from": "User", "inherits": SL.MACHINE, "name": name, "printer_settings_id": name,
                               "printer_model": "Bambu Lab P1S", "printer_variant": "0.4", "version": "2.8.0.6",
                               "bed_exclude_area": MACHINE_EXTRA["bed_exclude_area"],
                               "machine_end_gcode": end[:hook] + sweep + end[hook:]}, indent=4) + "\n",
                   encoding="utf-8")
    print(out)
    return out


def main(argv: list[str]) -> None:
    if not argv:
        raise SystemExit(__doc__)
    if argv[0] == "add":
        for f in argv[1:]:
            src = Path(f).resolve()
            r = add_sweep(src, OUT / src.name)
            print(r)
        return
    if argv[0] == "preset":
        for p in argv[1:]:
            preset(p)
        return
    if argv[0] == "batch":
        if len(argv) == 1:
            for k, v in BATCHES.items():
                batch(k, v)
        else:
            batch(argv[1], argv[2:] or BATCHES[argv[1]])
        return
    if argv[0] != "slice":
        raise SystemExit(__doc__)
    exe = SL.studio()
    if not exe:
        raise SystemExit("Bambu Studio not found")
    all_plates = plates_from_ps1()
    names = argv[1:] or [p for p in all_plates if p not in ("tests", "platter_250", "turntable")]   # two-colour: Studio
    rows = []
    tmp = OUT / "_sliced"
    thin = []
    for p in names:
        stls = [(STL / f"{s}.stl").resolve() for s in all_plates[p]]
        low = [s for s in stls if (stl_height(s.name) or 99) < MIN_H]
        if low:
            thin += low
            stls = [s for s in stls if s not in low]
            print(f"  {p}: {len(low)} part(s) under {MIN_H} mm moved to the thin plate")
        if not stls:
            continue
        try:
            info = SL.slice_plate(exe, p, stls, MACHINE_EXTRA, tmp)
        except SystemExit as e:
            rows.append({"plate": p, "parts": len(stls), "pushes": "-", "minutes": "-",
                         "warn": [f"MANUAL: doesn't fit with the rear {REAR_MM} mm kept clear ({str(e)[:80]})"]})
            print(f"  {p}: manual ({e})")
            continue
        src = tmp / info["file"]
        if src.suffix == ".3mf" and not src.name.endswith(".gcode.3mf"):
            (OUT / src.name).write_bytes(src.read_bytes())
            rows.append({"plate": p, "parts": len(stls), "pushes": "-", "minutes": "-",
                         "warn": ["two-colour project: slice in Studio, export the sliced plate, then "
                                  f"`python tools/pushoff.py add <file>`"]})
            continue
        r = add_sweep(src, OUT / f"{p}.gcode.3mf")
        r["plate"] = p
        rows.append(r)
        print(f"  {p}: {r['pushes']} pushes" + "".join(f"\n    ! {w}" for w in r["warn"]))
    if thin:   # a normal plate (no sweep): take these off by hand
        info = SL.slice_plate(exe, "push_thin_parts", thin, None, OUT)
        rows.append({"plate": "push_thin_parts", "parts": len(thin), "pushes": "-", "minutes": "-",
                     "warn": [f"normal plate, no sweep: parts under {MIN_H} mm ({info['time']}); take off by hand"]})
    report(rows)


if __name__ == "__main__":
    main(sys.argv[1:])
