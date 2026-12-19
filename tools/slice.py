"""Slice a plate for Rob's Bambu Lab P1S with Bambu Studio's command line.

  python tools/slice.py coupon cad/out/stl/coupon_*.stl
  python tools/slice.py --support upright_drive cad/out/stl/upright_drive.stl   (normal supports, 19 Dec; were tree)
  python tools/slice.py --support --brim knob_m4 camera_post ...   (outer brim on the named parts only)
  python tools/slice.py --support-on cradle_jaw_spring,pol_clip tray ...   (supports on those parts only)
  Parts are kept in front of Y216 (the camera's closer look needs the back strip clear); --full-bed lifts that.

slices the STLs together (auto-arranged) into cad/out/plates/coupon.gcode.3mf and
records time and grams in docs/print-guide.md (one row per plate, other rows kept).
Open the .gcode.3mf in Bambu Studio and Print plate.

A plate with a two-colour part (a platter disc + its white inlay, see MERGE) is
written as an UNSLICED project, cad/out/plates/<plate>.3mf: the disc and inlay are
one object with two parts (black filament 1, white filament 2). Bambu Studio's
command line slices such a part all in filament 1, so open it in Studio and Slice
there; the time and grams recorded come from a single-colour slice (the inlay is
under 1 g, the colour swap adds a few minutes).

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
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROCESS = ROOT / "cad" / "bambu" / "rig-petg.json"
PLATES = ROOT / "cad" / "out" / "plates"
GUIDE = ROOT / "docs" / "print-guide.md"
MACHINE = "Bambu Lab P1S 0.4 nozzle"
FILAMENT = "Bambu PETG Basic @BBL X1C"
START, END = "<!-- sliced -->", "<!-- /sliced -->"
MERGE = {"platter_inlay": "platter_disc", "platter_inlay_250": "platter_disc_250"}   # second part -> its object
COLOURS = ("#000000", "#FFFFFF")                                                      # filament 1, filament 2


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


def templates(kind: str, name: str) -> dict:
    """Bambu Studio 02.x keeps a preset's long G-code in "<name> template <key>.json" files (since Oct 2026).
    Without them the CLI falls back to fdm_machine_common's generic start (no AMS load, wrong purge)."""
    out = {}
    for t in sorted((presets() / kind).glob(f"{name} template *.json")):
        d = json.loads(t.read_text(encoding="utf-8"))
        out.update({k: v for k, v in d.items() if k not in ("name", "instantiation", "inherits", "from", "type")})
    return out


def complete(kind: str, name: str, overrides: dict | None = None) -> dict:
    p = flattened(kind, name)
    p.update(templates(kind, name))
    p.update({k: v for k, v in (overrides or {}).items() if k not in ("inherits", "from", "type")})
    p.update({"from": "system", "instantiation": "true"})
    p.setdefault("name", name)
    return p


# --support (14 Dec, Rob: bearing bores/faces wanted a little support; up to ~10% of the parts'
# material is fine): Bambu tree supports anywhere (bores need support inside the part, not only from
# the plate), the usual 30 deg threshold. 19 Dec (Rob): NORMAL supports, tree supports were a pain
# to remove from the gearbox plate.
SUPPORT = {"enable_support": "1", "support_type": "normal(auto)", "support_threshold_angle": "30",
           "support_on_build_plate_only": "0"}
PROCESS_EXTRA: dict = {}
# --brim NAME[,NAME] (15 Dec): an outer brim on just those parts (a knob_m4 came off the plate at 4.8 mm on
# camera_post): the plate is exported unsliced, the named objects get Studio's per-object brim, then it's sliced.
BRIM: set[str] = set()
# Back strip kept clear (16 Dec, Rob: yes): the HA closer look (bed_scan.py) can only raise the bed for a
# look when nothing sat beyond Y220 under the parked head, else every start needs Rob's button.
# Parts stay below BACK_CLEAR_Y (4 mm margin); --full-bed turns it off (big single parts, the platter).
BACK_CLEAR_Y = 216
BACK_CLEAR = {"bed_exclude_area": ["0x0", "18x0", "18x28", "0x28",
                                   f"0x{BACK_CLEAR_Y}", f"256x{BACK_CLEAR_Y}", "256x256", "0x256"]}
FULL_BED = False
BRIM_WIDTH = "5"
# --support-on NAME[,NAME] (16 Dec): supports (normal since 19 Dec) on just those parts (a tray mixing holders, printed
# without to keep the bayonet grooves clean, with cradle parts that need a little).
SUPPORT_ON: set[str] = set()


def with_brim(src: Path, dst: Path) -> int:
    """Copy a project 3MF, giving the BRIM objects an outer brim and the SUPPORT_ON objects supports.
    Returns how many objects were patched."""
    def extra(name):
        keys = {}
        if name in BRIM:
            keys.update(brim_type="outer_only", brim_width=BRIM_WIDTH)
        if name in SUPPORT_ON:
            keys.update(SUPPORT)
        return keys
    n = 0
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for item in zi.infolist():
            data = zi.read(item.filename)
            if item.filename == "Metadata/model_settings.config":
                def sub(m):
                    nonlocal n
                    keys = extra(re.sub(r"\.stl$", "", m[2]))
                    if not keys:
                        return m[0]
                    n += 1
                    return m[0] + "".join(f'\n    <metadata key="{k}" value="{v}"/>' for k, v in keys.items())
                text = re.sub(r'<object id="\d+">\s*<metadata key="name" value="([^"]*?)"/>',
                              lambda m: sub([m[0], None, m[1]]), data.decode("utf-8"))
                data = text.encode("utf-8")
            zo.writestr(item, data)
    return n


def _settings(tmp: str, machine_extra: dict | None = None) -> dict:
    ours = {**json.loads(PROCESS.read_text(encoding="utf-8")), **PROCESS_EXTRA}
    files = {}
    for key, data in (("machine", complete("machine", MACHINE, {"name": MACHINE, **(machine_extra or {})})),
                      ("process", complete("process", ours["inherits"], ours)),
                      ("filament", complete("filament", FILAMENT, {"name": FILAMENT}))):
        files[key] = Path(tmp) / f"{key}.json"
        files[key].write_text(json.dumps(data, indent=1), encoding="utf-8")
    fils = []
    for i, col in enumerate(COLOURS):
        f = Path(tmp) / f"filament{i + 1}.json"
        f.write_text(json.dumps(complete("filament", FILAMENT, {"name": FILAMENT, "filament_colour": [col]}), indent=1),
                     encoding="utf-8")
        fils.append(str(f))
    files["filaments2"] = ";".join(fils)
    return files


def merged_project(exe: Path, plate: str, stls: list[Path], machine_extra: dict | None = None,
                   out_dir: Path = PLATES) -> Path:
    """Unsliced project: each MERGE pair is one object (filament 1 + filament 2 part)."""
    stems = [s.stem for s in stls]
    index, objs = {}, []
    for s in stls:
        host = MERGE.get(s.stem)
        key = host if host in stems else (s.stem if s.stem in MERGE.values() else s.stem + f"#{len(objs)}")
        idx = index.setdefault(key, len(index) + 1)               # 0 means "don't merge" to the CLI
        objs.append({"path": str(s), "count": 1, "filaments": [2 if host in stems else 1], "assemble_index": [idx]})
    merged = {o["assemble_index"][0] for o in objs if o["filaments"] == [2]}
    for o in objs:                    # parts of a merged object keep their shared STL frame (else arrange fails)
        if o["assemble_index"][0] in merged:
            o.update(pos_x=[0.0], pos_y=[0.0], pos_z=[0.0])
    alone = len({o["assemble_index"][0] for o in objs}) == 1     # the 250 platter: too big for arrange's margins
    if alone:
        for o in objs:
            o.update(pos_x=[128.0], pos_y=[128.0])                # bed centre (clears the cutter corner): goes into the parts' matrices
    out = out_dir / f"{plate}.3mf"
    with tempfile.TemporaryDirectory() as tmp:
        files = _settings(tmp, machine_extra)
        lst = Path(tmp) / "assemble.json"
        lst.write_text(json.dumps({"plates": [{"plate_name": plate, "need_arrange": not alone, "objects": objs}]}),
                       encoding="utf-8")
        cmd = [str(exe), "--arrange", "0" if alone else "1", "--orient", "0", "--allow-multicolor-oneplate",
               "--load-settings", f"{files['machine']};{files['process']}", "--load-filaments", files["filaments2"],
               "--load-assemble-list", str(lst), "--export-3mf", "proj.3mf", "--outputdir", tmp]
        run = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=1800)
        res_path = Path(tmp) / "result.json"
        result = json.loads(res_path.read_text(encoding="utf-8")) if res_path.exists() else {}
        if run.returncode or result.get("return_code") or not (Path(tmp) / "proj.3mf").exists():
            raise SystemExit(f"{plate} (project): {result.get('error_string', run.stderr[-2000:])}")
        # name each merged object after its first part, and give it filament 1 like a Studio-made file
        names = {}
        for o in objs:
            names.setdefault(o["assemble_index"][0], Path(o["path"]).stem)
        with zipfile.ZipFile(Path(tmp) / "proj.3mf") as zi, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
            for item in zi.infolist():
                data = zi.read(item.filename)
                if item.filename == "Metadata/model_settings.config":
                    text = data.decode("utf-8")
                    for idx, name in names.items():
                        text = text.replace(f'<metadata key="name" value="assemble_{idx}"/>',
                                            f'<metadata key="name" value="{name}"/>\n    <metadata key="extruder" value="1"/>')
                    data = text.encode("utf-8")
                zo.writestr(item, data)
    return out


def slice_plate(exe: Path, plate: str, stls: list[Path], machine_extra: dict | None = None,
                out_dir: Path = PLATES) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    if machine_extra is None and not FULL_BED:
        machine_extra = BACK_CLEAR
    project = None
    if any(MERGE.get(s.stem) in {t.stem for t in stls} for s in stls):
        project = merged_project(exe, plate, stls, machine_extra, out_dir)
        stale = out_dir / f"{plate}.gcode.3mf"
        if stale.exists():
            stale.unlink()                                       # the old single-colour slice: don't print it
    out = out_dir / f"{plate}.gcode.3mf"
    with tempfile.TemporaryDirectory() as tmp:
        files = _settings(tmp, machine_extra)
        common = ["--load-settings", f"{files['machine']};{files['process']}",
                  "--load-filaments", str(files["filament"]), "--outputdir", tmp]
        inputs = [str(s) for s in stls]
        if (BRIM or SUPPORT_ON) and not project:
            first = subprocess.run([str(exe), "--arrange", "1", "--orient", "0", "--export-3mf", "proj.3mf"]
                                   + common + inputs, capture_output=True, text=True, errors="replace", timeout=1800)
            if first.returncode or not (Path(tmp) / "proj.3mf").exists():
                raise SystemExit(f"{plate} (brim project): {first.stderr[-2000:]}")
            if not with_brim(Path(tmp) / "proj.3mf", Path(tmp) / "brim.3mf"):
                raise SystemExit(f"{plate}: no part named {sorted(BRIM | SUPPORT_ON)} to patch")
            inputs = [str(Path(tmp) / "brim.3mf")]
        cmd = [str(exe), "--arrange", "1", "--orient", "0", "--slice", "0", "--export-3mf", "out.3mf"] + common + inputs
        run = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=1800)
        res_path = Path(tmp) / "result.json"
        result = json.loads(res_path.read_text(encoding="utf-8")) if res_path.exists() else {}
        if run.returncode or result.get("return_code"):
            hint = (f" (parts must stay in front of Y{BACK_CLEAR_Y} for the camera's closer look: "
                    "split the plate, or --full-bed and the start after it needs Rob's button)"
                    if machine_extra is BACK_CLEAR else "")
            raise SystemExit(f"{plate}: {result.get('error_string', run.stderr[-2000:])}{hint}")
        gcode = (Path(tmp) / "plate_1.gcode").read_text(encoding="utf-8", errors="replace")
        if project:
            out = project                                        # numbers only: keep the two-colour project
        else:
            shutil.move(str(Path(tmp) / "out.3mf"), out)
    when = re.search(r"total estimated time: ([^\n]+)", gcode)
    grams = re.search(r"total filament weight \[g\] : ([\d.]+)", gcode)
    info = {"plate": plate, "file": out.name, "parts": ", ".join(s.stem for s in stls),
            "time": when[1].strip() if when else "?",
            "grams": round(float(grams[1])) if grams else None}
    if project:
        info["time"] += " + colour swap"
        info["file"] = out.name
    print(f"{out}: {info['time']}, about {info['grams']} g PETG" + (" (unsliced 2-colour project: slice in Studio)" if project else ""))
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
                       "Made by `python tools/slice.py <plate> <stl...>`. Open the file in Bambu Studio and print. "
                       "A `.3mf` (not `.gcode.3mf`) is a two-colour project: open it, check the inlay is on the "
                       "white filament, then Slice and print.", ""]
                      + head + [rows[k] for k in sorted(rows)] + ["", END])
    if START in text and END in text:
        text = text[:text.index(START)] + block + text[text.index(END) + len(END):]
    else:
        text = text.rstrip("\n") + "\n\n" + block + "\n"
    GUIDE.write_text(text, encoding="utf-8", newline="\n")


def main(argv: list[str]) -> None:
    if "--support" in argv:
        argv = [a for a in argv if a != "--support"]
        PROCESS_EXTRA.update(SUPPORT)
    if "--full-bed" in argv:
        argv = [a for a in argv if a != "--full-bed"]
        globals()["FULL_BED"] = True
    for flag, names in (("--brim", BRIM), ("--support-on", SUPPORT_ON)):
        if flag in argv:
            i = argv.index(flag)
            names.update(argv[i + 1].split(","))
            argv = argv[:i] + argv[i + 2:]
    if len(argv) < 2:
        raise SystemExit(__doc__)
    exe = studio()
    if not exe:
        raise SystemExit("Bambu Studio not found: install it or set BAMBU_STUDIO")
    record(slice_plate(exe, argv[0], [Path(a).resolve() for a in argv[1:]]))


if __name__ == "__main__":
    main(sys.argv[1:])
