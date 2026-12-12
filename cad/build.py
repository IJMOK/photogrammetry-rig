"""Build every part (or some) from the scripts: PartDesign Bodies in
cad/parts/<module>.FCStd, STEP + STL in cad/out/, checks in docs/cad-checks.md.

Run headless (normal use):   python tools/cad.py [module ...]
Run in the FreeCAD GUI / MCP: exec(open(r"<repo>/cad/build.py").read())
with CAD_MODULES set in os.environ, or call build_module("coupon").

Options come from environment variables, because freecadcmd passes no argv:
  CAD_MODULES   comma list of modules in cad/scripts/parts (default: all)
  CAD_NO_EXPORT set to skip STEP/STL
  CAD_PARTS     comma list of part names: rebuild only these, swapping their
                Bodies into the module's existing .FCStd (the rest is kept)
"""
import importlib
import os
import sys
import time

CAD = os.environ.get("CAD_ROOT") or os.path.dirname(os.path.abspath(
    globals().get("__file__", os.path.join(os.getcwd(), "cad", "build.py"))))
SCRIPTS = os.path.join(CAD, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import FreeCAD as App  # noqa: E402

from lib import body as B  # noqa: E402
from lib import params  # noqa: E402
from lib import soften as SF  # noqa: E402

PARTS_DIR = os.path.join(CAD, "parts")
OUT_DIR = os.path.join(CAD, "out")
CHECKS_MD = os.path.join(os.path.dirname(CAD), "docs", "cad-checks.md")


def all_modules():
    d = os.path.join(SCRIPTS, "parts")
    return sorted(f[:-3] for f in os.listdir(d) if f.endswith(".py") and not f.startswith("_"))


def check(name, shape, P):
    bb = shape.BoundBox
    try:
        obb = shape.optimalBoundingBox()
        dims = sorted([obb.XLength, obb.YLength])
    except Exception:
        dims = sorted([bb.XLength, bb.YLength])
    usable = min(P.bed_x, P.bed_y) - 4
    # straight, or along the bed diagonal (long thin parts such as the rail)
    fits = (dims[1] <= usable or (dims[0] + dims[1]) / 2 ** 0.5 <= usable) and bb.ZLength <= P.bed_z
    return {
        "name": name,
        "valid": shape.isValid(),
        "solids": len(shape.Solids),
        "volume_cm3": shape.Volume / 1000.0,
        "bbox": (bb.XLength, bb.YLength, bb.ZLength),
        "fits_bed": fits,
    }


def _rotated(shape, rot):
    s = shape.copy()
    rots = rot if (rot and isinstance(rot[0], (tuple, list))) else ([rot] if rot else [])
    for r in rots:
        s.rotate(App.Vector(0, 0, 0), App.Vector(*r[:3]), r[3])
    return s


def print_offset(shape, rot):
    """The move print_oriented applies after rotating: lay on z=0, centre in XY."""
    s = _rotated(shape, rot)
    bb = s.BoundBox
    return App.Vector(-(bb.XMin + bb.XMax) / 2.0, -(bb.YMin + bb.YMax) / 2.0, -B.tight_zmin(s))


def print_oriented(shape, rot, offset=None):
    """Copy of an assembly-pose shape turned to its print orientation:
    rot = (axis_x, axis_y, axis_z, degrees) or None, then laid on z=0 and
    centred on the origin in XY, or moved by `offset` (a host part's move, so
    a second-colour part such as an inlay stays registered to its host)."""
    s = _rotated(shape, rot)
    s.translate(offset if offset is not None else print_offset(shape, rot))
    return s


def build_module(mod_name, export=True, P=None, save=True):
    P = P or params.load()
    for m in [k for k in sys.modules if k == "parts." + mod_name or k.startswith("lib.")]:
        importlib.reload(sys.modules[m])
    mod = importlib.import_module("parts." + mod_name)
    importlib.reload(mod)

    only = [n for n in os.environ.get("CAD_PARTS", "").split(",") if n]
    path = os.path.join(PARTS_DIR, mod_name + ".FCStd")
    partial = bool(only) and os.path.exists(path)
    doc_name = mod_name
    if doc_name in App.listDocuments():
        App.closeDocument(doc_name)
    if partial:                     # keep the other parts: drop and rebuild only the named Bodies
        doc = App.openDocument(path)
        for n in only:
            for o in [o for o in doc.Objects if o.Name in (n, n + "_src")]:
                if o.TypeId == "PartDesign::Body":
                    o.removeObjectsFromDocument()
                doc.removeObject(o.Name)
        doc.recompute()
    else:
        doc = App.newDocument(doc_name)
        params.to_sheet(doc)
    place = mod.preview_placements(P) if hasattr(mod, "preview_placements") else {}
    results = []
    hosts = getattr(mod, "PRINT_WITH", {})          # part -> host part: exported in the host's print frame
    offsets = {}
    for name, entry in mod.PARTS.items():
        if only and name not in only:
            continue
        fn, material, note = entry[:3]
        rot = entry[3] if len(entry) > 3 else None      # modules in assembly pose give a print rotation
        t0 = time.time()
        nwarn = len(B.WARN)
        shape = fn(P)
        opt = SF.options(mod, name, P)
        soft = []
        if opt:
            shape = SF.soften(shape, rot, opt, soft)
        body = B.make_body(doc, name, shape)
        if name in place:
            body.Placement = place[name].multiply(body.Placement)
        if len(entry) > 3:
            host = hosts.get(name)
            if host and host not in offsets:           # partial build: work the host's move out from scratch
                h = mod.PARTS[host]
                hs = h[0](P)
                hopt = SF.options(mod, host, P)
                if hopt:
                    hs = SF.soften(hs, h[3], hopt, [])
                offsets[host] = print_offset(hs, h[3])
            offsets[name] = offsets[host] if host else print_offset(shape, rot)
            printed = print_oriented(shape, rot, offsets[name])
        else:
            printed = shape
        r = check(name, printed, P)
        r.update(material=material, note=note, seconds=time.time() - t0, module=mod_name,
                 soften=soft[0] if soft else "", warn=B.WARN[nwarn:])
        if export:
            r["facets"] = B.export(printed, name, OUT_DIR)
        results.append(r)
        print(f"  {name}: {'OK' if r['valid'] else 'INVALID'} {r['volume_cm3']:.1f} cm3 "
              f"bbox {r['bbox'][0]:.1f} x {r['bbox'][1]:.1f} x {r['bbox'][2]:.1f} "
              f"{'fits' if r['fits_bed'] else 'TOO BIG'} ({r['seconds']:.1f} s) {r['soften']}")
        for w in r["warn"]:
            print(f"    WARNING {w}")
    if hasattr(mod, "vitamins") and not partial:        # bought parts, preview only
        for vname, vshape in mod.vitamins(P).items():
            o = doc.addObject("Part::Feature", "vit_" + vname)
            o.Shape = vshape
            o.Visibility = True
    doc.recompute()
    if save:
        os.makedirs(PARTS_DIR, exist_ok=True)
        doc.save() if partial else doc.saveAs(path)
    return doc, results


def write_checks(results):
    lines = ["# CAD checks", "",
             "Generated by `cad/build.py`. Bed fit uses the optimal bounding box with a 4 mm margin.", "",
             "| Part | Valid | Solids | Volume cm³ | Bounding box mm | Fits P1S | Material | Print |",
             "|---|---|---|---|---|---|---|---|"]
    for r in results:
        bx = " × ".join(f"{v:.1f}" for v in r["bbox"])
        lines.append(f"| {r['name']} | {'yes' if r['valid'] else '**NO**'} | {r['solids']} | "
                     f"{r['volume_cm3']:.1f} | {bx} | {'yes' if r['fits_bed'] else '**NO**'} | "
                     f"{r['material']} | {r['note']} |")
    os.makedirs(os.path.dirname(CHECKS_MD), exist_ok=True)
    # merge with rows for modules not rebuilt this time
    old = {}
    if os.path.exists(CHECKS_MD):
        for l in open(CHECKS_MD, encoding="utf-8"):
            if l.startswith("| ") and not l.startswith("| Part") and not l.startswith("|---"):
                old[l.split("|")[1].strip()] = l.rstrip("\n")
    new_names = {r["name"] for r in results}
    keep = [v for k, v in sorted(old.items()) if k not in new_names]
    out = lines[:6] + sorted(keep + lines[6:], key=lambda l: l.split("|")[1].strip())
    warns = [f"- {r['name']}: {w}" for r in results for w in r.get("warn", [])]
    if warns:
        out += ["", "## Cut warnings (this run)", ""] + warns
    open(CHECKS_MD, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")


def main():
    mods = [m for m in os.environ.get("CAD_MODULES", "").split(",") if m] or all_modules()
    export = not os.environ.get("CAD_NO_EXPORT")
    all_results = []
    for m in mods:
        print(f"[{m}]")
        doc, res = build_module(m, export=export)
        all_results += res
        if not App.GuiUp:
            App.closeDocument(doc.Name)
    write_checks(all_results)
    bad = [r["name"] for r in all_results if not (r["valid"] and r["fits_bed"]) or r.get("warn")]
    print("FAILED: " + ", ".join(bad) if bad else "all parts valid and fit the bed")
    return 1 if bad else 0


if __name__ == "__main__" or os.environ.get("CAD_RUN_MAIN"):
    main()
