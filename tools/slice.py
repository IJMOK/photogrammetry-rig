"""Slice a plate for Rob's Bambu Lab P1S with Bambu Studio's command line.

  python tools/slice.py coupon cad/out/stl/coupon_*.stl

slices the STLs together (auto-arranged) into cad/out/plates/coupon.gcode.3mf and
records time and grams in docs/print-guide.md (one row per plate, other rows kept).
Open the .gcode.3mf in Bambu Studio and Print plate.

Printer "Bambu Lab P1S 0.4 nozzle", filament "Bambu PETG Basic @BBL X1C", process
cad/bambu/rig-petg.json (0.20 mm Standard, 3 walls, 20% infill). The command line
doesn't follow a preset's "inherits" chain, so each preset is flattened first
(ported from StairTreeChoir tools/slice.py).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROCESS = ROOT / "cad" / "bambu" / "rig-petg.json"
PLATES = ROOT / "cad" / "out" / "plates"
GUIDE = ROOT / "docs" / "print-guide.md"
MACHINE = "Bambu Lab P1S 0.4 nozzle"
FILAMENT = "Bambu PETG Basic @BBL X1C"
START, END = "<!-- sliced -->", "<!-- /sliced -->"


def studio() -> Path | None:
    for c in (os.environ.get("BAMBU_STUDIO"), r"C:\Program Files\Bambu Studio\bambu-studio.exe"):
        if c and Path(c).exists():
            return Path(c)
    return None


def presets() -> Path:
    return Path(os.environ.get("APPDATA", "")) / "BambuStudio" / "system" / "BBL"


def flattened(kind: str, name: str) -> dict:
    path = presets() / kind / f"{name}.json"
    if not path.exists():
        raise SystemExit(f"missing Bambu preset: {path}")
    child = json.loads(path.read_text(encoding="utf-8"))
    parent = flattened(kind, child["inherits"]) if child.get("inherits") else {}
    merged = {**parent, **child}
    merged.pop("inherits", None)
    return merged


def complete(kind: str, name: str, overrides: dict | None = None) -> dict:
    p = flattened(kind, name)
    p.update({k: v for k, v in (overrides or {}).items() if k not in ("inherits", "from", "type")})
    p.update({"from": "system", "instantiation": "true"})
    p.setdefault("name", name)
    return p


def slice_plate(exe: Path, plate: str, stls: list[Path]) -> dict:
    ours = json.loads(PROCESS.read_text(encoding="utf-8"))
    PLATES.mkdir(parents=True, exist_ok=True)
    out = PLATES / f"{plate}.gcode.3mf"
    with tempfile.TemporaryDirectory() as tmp:
        files = {}
        for key, data in (("machine", complete("machine", MACHINE, {"name": MACHINE})),
                          ("process", complete("process", ours["inherits"], ours)),
                          ("filament", complete("filament", FILAMENT, {"name": FILAMENT}))):
            files[key] = Path(tmp) / f"{key}.json"
            files[key].write_text(json.dumps(data, indent=1), encoding="utf-8")
        cmd = [str(exe), "--arrange", "1", "--orient", "0", "--slice", "0",
               "--load-settings", f"{files['machine']};{files['process']}",
               "--load-filaments", str(files["filament"]), "--export-3mf", "out.3mf",
               "--outputdir", tmp] + [str(s) for s in stls]
        run = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=1800)
        res_path = Path(tmp) / "result.json"
        result = json.loads(res_path.read_text(encoding="utf-8")) if res_path.exists() else {}
        if run.returncode or result.get("return_code"):
            raise SystemExit(f"{plate}: {result.get('error_string', run.stderr[-2000:])}")
        gcode = (Path(tmp) / "plate_1.gcode").read_text(encoding="utf-8", errors="replace")
        shutil.move(str(Path(tmp) / "out.3mf"), out)
    when = re.search(r"total estimated time: ([^\n]+)", gcode)
    grams = re.search(r"total filament weight \[g\] : ([\d.]+)", gcode)
    info = {"plate": plate, "file": out.name, "parts": ", ".join(s.stem for s in stls),
            "time": when[1].strip() if when else "?",
            "grams": round(float(grams[1])) if grams else None}
    print(f"{out}: {info['time']}, about {info['grams']} g PETG")
    return info


def record(info: dict) -> None:
    head = ["| Plate | Parts | Time | PETG | File |", "|---|---|---|---|---|"]
    row = (f"| {info['plate']} | {info['parts']} | {info['time']} | about {info['grams']} g | "
           f"[{info['file']}](../cad/out/plates/{info['file']}) |")
    text = GUIDE.read_text(encoding="utf-8") if GUIDE.exists() else "# Print guide\n"
    rows = {}
    if START in text and END in text:
        for l in text[text.index(START):text.index(END)].splitlines():
            if l.startswith("| ") and not l.startswith("| Plate"):
                rows[l.split("|")[1].strip()] = l
    rows[info["plate"]] = row
    block = "\n".join([START, "", "## Sliced plates (P1S, PETG, 0.20 mm, 3 walls, 20% infill)", "",
                       "Made by `python tools/slice.py <plate> <stl...>`. Open the file in Bambu Studio and print.", ""]
                      + head + [rows[k] for k in sorted(rows)] + ["", END])
    if START in text and END in text:
        text = text[:text.index(START)] + block + text[text.index(END) + len(END):]
    else:
        text = text.rstrip("\n") + "\n\n" + block + "\n"
    GUIDE.write_text(text, encoding="utf-8", newline="\n")


def main(argv: list[str]) -> None:
    if len(argv) < 2:
        raise SystemExit(__doc__)
    exe = studio()
    if not exe:
        raise SystemExit("Bambu Studio not found: install it or set BAMBU_STUDIO")
    record(slice_plate(exe, argv[0], [Path(a).resolve() for a in argv[1:]]))


if __name__ == "__main__":
    main(sys.argv[1:])
