"""Whole-rig assembly from the built parts.

    python tools/cad.py assembly            (after python tools/cad.py)
    CAD_PITCH=30 python tools/cad.py assembly   (platter tilted 30 deg)

Reads every cad/parts/<module>.FCStd (so it shows the parts exactly as
built, rounds included), places them with rig.py, adds the routed ply base
from cad/out/base/base_features.json (tools/gen_base.py), and writes
cad/rig_assembly.FCStd + cad/out/step/rig_assembly.step.

It also writes cad/out/base/footprints.json: the outline, at the base
board's top, of every part that stands on the board. tools/gen_base.py
turns those into locating pockets. So after moving anything on the base:
    python tools/cad.py assembly && python tools/gen_base.py && python tools/cad.py assembly
"""
import json
import math
import os
import sys

CAD = os.environ["CAD_ROOT"]
sys.path.insert(0, os.path.join(CAD, "scripts"))

import FreeCAD as App  # noqa: E402
import Part  # noqa: E402

import rig  # noqa: E402
from lib import params  # noqa: E402
from parts import pitch as pt  # noqa: E402

V = App.Vector
P = params.load()
PITCH = float(os.environ.get("CAD_PITCH", "0"))
BASE_DIR = os.path.join(CAD, "out", "base")
ORDER = ["pitch", "turntable", "camera", "cradle", "lights", "electronics"]


def outer_rings(shape, z, step=1.0):
    """Outer boundaries of `shape`'s section at height z, as point lists
    (holes inside a foot are ignored: the pocket is the foot's outline)."""
    out = []
    for sol in shape.Solids or [shape]:
        wires = sol.slice(V(0, 0, 1), z)
        if not wires:
            continue
        try:
            faces = Part.makeFace(wires, "Part::FaceMakerBullseye").Faces
        except Exception:
            faces = []
            for w in wires:
                try:
                    faces.append(Part.Face(w))
                except Exception:
                    pass
        for f in faces:
            if f.Area < 1.0:
                continue
            pts = f.OuterWire.discretize(Distance=step)
            out.append([(round(p.x, 3), round(p.y, 3)) for p in pts])
    return out

def base_board(feat, top):
    """3D ply board from tools/gen_base.py's features (same geometry the G-code cuts)."""
    def face(poly):
        pts = [V(x, y, 0) for x, y in poly]
        if pts[0] != pts[-1]:
            pts.append(pts[0])
        return Part.Face(Part.makePolygon(pts))

    t = feat["thickness"]
    s = face(feat["outline"]).extrude(V(0, 0, t))
    tools = []
    for h in feat["through"]:
        tools.append(face(h["poly"]).extrude(V(0, 0, t + 2)))
        tools[-1].translate(V(0, 0, -1))
    for pk in feat["pockets"]:
        tl = face(pk["poly"]).extrude(V(0, 0, pk["depth"] + 1))
        tl.translate(V(0, 0, t - pk["depth"]))
        tools.append(tl)
    for ch in feat["underside"]:
        tl = face(ch["poly"]).extrude(V(0, 0, ch["depth"] + 1))
        tl.translate(V(0, 0, -1))
        tools.append(tl)
    if tools:
        s = s.cut(Part.makeCompound(tools))
    s.translate(V(0, 0, top - t))
    return s.removeSplitter()


def main():
    import time
    t0 = time.time()
    doc = App.newDocument("rig_assembly")
    feet = {}
    for mod in ORDER:
        path = os.path.join(CAD, "parts", mod + ".FCStd")
        if not os.path.exists(path):
            print("missing", path)
            continue
        src = App.openDocument(path)          # shapes are stored in the file: no recompute (the inlays are slow)
        for o in src.Objects:
            if o.TypeId == "PartDesign::Body":
                name = o.Label
            elif o.Name.startswith("vit_"):
                name = o.Name
            else:
                continue
            places = rig.placements(P, mod, name[4:] if name.startswith("vit_") else name, PITCH)
            if not places:
                continue
            shape = o.Shape.copy()
            if not shape.isValid():
                shape.fix(0.01, 0.01, 0.01)
            bought = name.startswith("vit_")
            part = name[4:] if bought else name
            for inst, pl in places:
                s = shape.copy()
                s.Placement = pl.multiply(s.Placement)
                f = doc.addObject("Part::Feature", f"{mod}_{'vit_' if bought else ''}{inst}")
                f.Shape = s
                f.addProperty("App::PropertyString", "Module", "Rig").Module = mod
                f.addProperty("App::PropertyBool", "Bought", "Rig").Bought = bought
                if name in rig.ON_BASE.get(mod, []):
                    feet[inst] = outer_rings(s, pt.base_z(P) + 0.5)
        App.closeDocument(src.Name)
        print(f"  {mod}: {time.time() - t0:.0f} s")

    os.makedirs(BASE_DIR, exist_ok=True)
    ext = None
    for o in doc.Objects:
        if hasattr(o, "Shape") and not o.Shape.isNull():
            b = o.Shape.BoundBox
            ext = [b.XMin, b.YMin, b.XMax, b.YMax] if ext is None else \
                [min(ext[0], b.XMin), min(ext[1], b.YMin), max(ext[2], b.XMax), max(ext[3], b.YMax)]
    fp = {"extent": [round(v, 2) for v in ext],
          "_note": "Generated by cad/scripts/assembly.py: outline at base top + 0.5 mm of every part "
                   "standing on the base board, rig frame (yaw axis origin, camera +Y), mm.",
          "base_top_z": pt.base_z(P), "parts": feet}
    with open(os.path.join(BASE_DIR, "footprints.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(fp, fh, indent=1)
    print("footprints:", ", ".join(f"{k} ({len(v)})" for k, v in feet.items()))

    fpath = os.path.join(BASE_DIR, "base_features.json")
    if os.path.exists(fpath):
        feat = json.load(open(fpath, encoding="utf-8"))
        b = doc.addObject("Part::Feature", "base_board")
        b.Shape = base_board(feat, pt.base_z(P))
        b.addProperty("App::PropertyString", "Module", "Rig").Module = "base"
        b.addProperty("App::PropertyBool", "Bought", "Rig").Bought = False
        print(f"base board: valid {b.Shape.isValid()}, {b.Shape.BoundBox.XLength:.0f} x {b.Shape.BoundBox.YLength:.0f}")
        # cable clips over the channels (parts/base_clips.py: channel along local Y, z 0 = ply top)
        cpath = os.path.join(CAD, "parts", "base_clips.FCStd")
        if feat.get("clips") and os.path.exists(cpath):
            src = App.openDocument(cpath)
            clip = next(o.Shape.copy() for o in src.Objects if o.TypeId == "PartDesign::Body" and o.Label == "cable_clip")
            App.closeDocument(src.Name)
            for i, k in enumerate(feat["clips"]):
                s = clip.copy()
                ang = math.degrees(math.atan2(k["uy"], k["ux"])) - 90.0
                s.Placement = App.Placement(V(k["x"], k["y"], pt.base_z(P)), App.Rotation(V(0, 0, 1), ang)).multiply(s.Placement)
                f = doc.addObject("Part::Feature", f"base_clips_cable_clip_{i + 1}")
                f.Shape = s
                f.addProperty("App::PropertyString", "Module", "Rig").Module = "base_clips"
                f.addProperty("App::PropertyBool", "Bought", "Rig").Bought = False
            print(f"cable clips: {len(feat['clips'])}")
    else:
        print("no base_features.json yet: run python tools/gen_base.py")

    print(f"  base: {time.time() - t0:.0f} s")
    doc.recompute()
    doc.saveAs(os.path.join(CAD, "rig_assembly.FCStd"))
    import Import
    Import.export([o for o in doc.Objects if hasattr(o, "Shape")],
                  os.path.join(CAD, "out", "step", "rig_assembly.step"))
    print(f"rig_assembly: {len(doc.Objects)} objects, pitch {PITCH:g} deg ({time.time() - t0:.0f} s)")


main()
