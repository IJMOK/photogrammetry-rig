"""Print + strength review of the built parts (headless):
    python tools/cad.py review [module ...]      (default: every module)

Reads each part's STEP from cad/out/step (already softened and laid in its
PRINT orientation, bed = z 0) and lists, per part:

  sharp   concave edges between two faces meeting at a real angle (inside
          corners: stress raisers, the place a printed part cracks). Ones that
          must stay sharp (a nut seat, a mating dovetail, a bearing shoulder)
          are expected; the rest want a chamfer.
  holes   round holes whose axis lies flat on the bed with a round top: they
          print with a sagging roof. A teardrop (45 deg roof) fixes that.
  roofs   downward faces steeper than 45 deg that are not on the bed
          (overhangs and bridges), with their area and widest span.
  bed     flat area touching the bed (mm2) and the lowest point: a part
          that floats (lowest point above 0) or stands on less than
          BED_MIN mm2 is flagged ("LOW"/"FLOATS").

Writes docs/print-review.md (one section per module, rows kept for modules
not in this run) and prints a summary. Nothing is changed.
"""
import importlib
import math
import os
import re
import sys

import FreeCAD as App
import Part

ROOT = os.environ["CAD_ROOT"]
sys.path.insert(0, os.path.join(ROOT, "scripts"))
V = App.Vector
STEP = os.path.join(ROOT, "out", "step")
DOC = os.path.join(os.path.dirname(ROOT), "docs", "print-review.md")

MIN_EDGE = 3.0           # mm: shorter concave edges are ignored
MIN_ANGLE = 20.0         # deg between the face normals: below this it's nearly tangent
HOLE_D = (2.5, 30.0)     # round holes in this diameter range are checked
ROOF_COS = math.cos(math.radians(45.0))
ROOF_MIN_AREA = 4.0      # mm2
BED = 0.3                # mm: faces this close to z 0 are on the bed
MAX_EDGES = 1500         # more than this (gear teeth, textured platters): the edge scan is skipped
SIMPLE = ("Part::GeomPlane", "Part::GeomCylinder", "Part::GeomCone")
BED_MIN = 100.0          # mm2 of flat bed contact below which a part is flagged


def bed_contact(s):
    """(flat area on the bed in mm2, exact lowest z)."""
    pl = Part.makePlane(s.BoundBox.XLength + 20, s.BoundBox.YLength + 20,
                        V(s.BoundBox.XMin - 10, s.BoundBox.YMin - 10, -5))
    zmin = -5 + s.distToShape(pl)[0]
    area = 0.0
    for f in s.Faces:
        if f.Surface.TypeId != "Part::GeomPlane":
            continue
        bb = f.BoundBox
        if bb.ZMax > zmin + 0.01:
            continue
        area += f.Area
    return area, zmin


def _mid(e):
    return e.valueAt((e.FirstParameter + e.LastParameter) / 2.0)


def _normal(f, p):
    u, v = f.Surface.parameter(p)
    return f.normalAt(u, v)


def concave_edges(s):
    out = []
    for e in s.Edges:
        if e.Length < MIN_EDGE:
            continue
        fs = s.ancestorsOfType(e, Part.Face)
        if len(fs) != 2 or any(f.Surface.TypeId not in SIMPLE for f in fs):
            continue
        try:
            m = _mid(e)
            n0, n1 = _normal(fs[0], m), _normal(fs[1], m)
        except Exception:
            continue
        ang = math.degrees(math.acos(max(-1.0, min(1.0, n0.dot(n1)))))
        if ang < MIN_ANGLE:
            continue
        d = 0.05
        # same test as lib/soften._convex: at a convex edge both of these points are outside; at an
        # inside corner one of them lands in the material
        p = m + n1 * d - n0 * d
        q = m + n0 * d - n1 * d
        if s.isInside(p, 1e-4, False) or s.isInside(q, 1e-4, False):
            out.append({"len": e.Length, "at": m, "angle": 180.0 - ang})
    return out


def flat_holes(s):
    """Inner cylinders with a horizontal axis whose top line is still round."""
    out = []
    for f in s.Faces:
        srf = f.Surface
        if srf.TypeId != "Part::GeomCylinder":
            continue
        r = srf.Radius
        if not (HOLE_D[0] / 2 <= r <= HOLE_D[1] / 2):
            continue
        ax = srf.Axis
        if abs(ax.z) > 0.2:
            continue
        c = f.CenterOfMass
        # project the face centre on the axis, then look at the top of the circle
        base = srf.Center
        t = (c - base).dot(ax)
        on_ax = base + ax * t
        up = V(0, 0, 1) - ax * ax.z
        if up.Length < 1e-6:
            continue
        up.normalize()
        top = on_ax + up * r
        try:
            if f.distToShape(Part.Vertex(top))[0] > 0.05:
                continue                                     # top already cut away (teardrop, slot)
            n = _normal(f, top)
        except Exception:
            continue
        if n.dot(up) > 0:                                    # outer surface (a boss), not a hole
            continue
        if top.z < BED + r * 0.2:
            continue
        out.append({"d": 2 * r, "at": on_ax, "len": f.BoundBox.DiagonalLength})
    return out


def roofs(s):
    out = []
    for f in s.Faces:
        if f.Area < ROOF_MIN_AREA or f.BoundBox.ZMin < BED:
            continue
        try:
            n = _normal(f, f.CenterOfMass) if f.Surface.TypeId == "Part::GeomPlane" else None
        except Exception:
            n = None
        if n is None:
            continue                                         # curved faces are judged by the holes check
        if n.z < -ROOF_COS:
            bb = f.BoundBox
            out.append({"area": f.Area, "span": min(bb.XLength, bb.YLength), "z": bb.ZMin, "at": f.CenterOfMass,
                        "flat": n.z < -0.999})
    return out


def fmt(p):
    return f"({p.x:.0f}, {p.y:.0f}, {p.z:.0f})"


def review_module(name):
    mod = importlib.import_module("parts." + name)
    rows = []
    for part in mod.PARTS:
        path = os.path.join(STEP, part + ".step")
        if not os.path.exists(path):
            rows.append((part, None))
            continue
        s = Part.read(path)
        big = len(s.Edges) > MAX_EDGES
        area, zmin = bed_contact(s)
        rows.append((part, {"sharp": [] if big else concave_edges(s), "holes": flat_holes(s), "roofs": roofs(s),
                            "skipped": big, "edges": len(s.Edges), "bed": area, "zmin": zmin}))
        print(f"  {part}: {len(s.Edges)} edges" + (" (edge scan skipped)" if big else ""), flush=True)
    return rows


def section(name, rows):
    L = [f"## {name}", "",
         "| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |",
         "|---|---|---|---|---|"]
    detail = []
    for part, r in rows:
        if r is None:
            L.append(f"| {part} | no STEP | | | |")
            continue
        sh, ho, ro = r["sharp"], r["holes"], r["roofs"]
        bed = f"{r['bed']:.0f}" + (f" FLOATS {r['zmin']:.2f}" if abs(r["zmin"]) > 0.02 else "") \
            + (" **LOW**" if r["bed"] < BED_MIN else "")
        sl = sorted(sh, key=lambda e: -e["len"])
        if r.get("skipped"):
            L.append(f"| {part} | {bed} | not scanned ({r['edges']} edges: gear/texture, check by eye) | {len(ho)} | {len(ro)} |")
            continue
        L.append(f"| {part} | {bed} | {len(sh)}, {sum(e['len'] for e in sh):.0f}"
                 + (f", {sl[0]['len']:.0f} at {fmt(sl[0]['at'])}" if sl else "")
                 + f" | {len(ho)}" + (" (" + ", ".join(f"d{h['d']:.1f}" for h in ho[:6]) + ")" if ho else "")
                 + f" | {len(ro)}" + (f", {sum(x['area'] for x in ro):.0f}, {max(x['span'] for x in ro):.1f}" if ro else "")
                 + " |")
        if sl or ho or ro:
            detail.append(f"- **{part}** (print frame, mm):"
                          + (" sharp " + "; ".join(f"{e['len']:.0f} at {fmt(e['at'])}" for e in sl[:8]) + "." if sl else "")
                          + (" holes " + "; ".join(f"d{h['d']:.1f} at {fmt(h['at'])}" for h in ho[:8]) + "." if ho else "")
                          + (" roofs " + "; ".join(f"{x['area']:.0f} mm2 span {x['span']:.1f} at z {x['z']:.1f}"
                                                   for x in sorted(ro, key=lambda x: -x['area'])[:6]) + "." if ro else ""))
    return "\n".join(L + [""] + detail + [""])


def main():
    mods = [m for m in os.environ.get("CAD_MODULES", "").split(",") if m]
    if not mods:
        mods = sorted(f[:-3] for f in os.listdir(os.path.join(ROOT, "scripts", "parts"))
                      if f.endswith(".py") and not f.startswith("_"))
    old = open(DOC, encoding="utf-8").read() if os.path.exists(DOC) else ""
    secs = dict(re.findall(r"(?ms)^## (\S+)\n(.*?)(?=^## |\Z)", old))
    for m in mods:
        try:
            rows = review_module(m)
        except Exception as e:
            print(f"{m}: skipped ({e})")
            continue
        text = section(m, rows)
        secs[m] = text.split("\n", 1)[1]
        n = [r for _, r in rows if r]
        low = [p for p, r in rows if r and (r["bed"] < BED_MIN or abs(r["zmin"]) > 0.02)]
        if low:
            print(f"{m}: LOW/FLOATING on the bed: {', '.join(low)}")
        print(f"{m}: {sum(len(r['sharp']) for r in n)} sharp inside edges, "
              f"{sum(len(r['holes']) for r in n)} flat-topped holes, {sum(len(r['roofs']) for r in n)} overhang faces")
    head = ("# Print + strength review\n\nMade by `python tools/cad.py review [module]` from the STEP files "
            "(print orientation, bed = z 0). See cad/scripts/check_print.py for what each column means.\n\n")
    with open(DOC, "w", encoding="utf-8") as f:
        f.write(head + "".join(f"## {k}\n{v.rstrip()}\n\n" for k, v in sorted(secs.items())))


main()
