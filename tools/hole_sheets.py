"""Close-up contact sheets of every fastener hole in the rig assembly, for an
eyes-on check of seats (shape matches the hardware, head and driver room, not
cut into chamfers / ribs / fillets, walls round the hole, holes breaking out).
The numeric checks (valid, clash, sweep, print review) pass all of those.

Run inside the FreeCAD GUI (it needs a 3D view), with cad/rig_assembly.FCStd
built:   exec(open(r"<repo>/tools/hole_sheets.py").read())
Set HOLE_MODS = ["pitch", ...] before exec to do only some modules.
Writes cad/out/review/holes/<module>_NN.png: 4 x 3 tiles, each a hole mouth
seen from outside, 35 deg off its axis, with the part shown alone,
labelled part / hole / diameter.
"""
import math
import os

import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin

REPO = os.path.dirname(os.path.dirname(os.path.abspath(
    globals().get("__file__", os.path.join(os.getcwd(), "tools", "hole_sheets.py")))))
if not os.path.exists(os.path.join(REPO, "cad")):
    REPO = r"C:\Users\User\Documents\photogrammetry-rig"
OUT = os.path.join(REPO, "cad", "out", "review", "holes")
R_RANGE = (1.2, 6.5)        # M2.5 pilots .. 1/4-20 inserts and countersinks
TILE = 420
COLS, ROWS = 4, 3
V = App.Vector
ONLY = globals().get("HOLE_MODS")


def holes(shape):
    """[(mouth point, outward axis, d)] of round holes, one per axis line and mouth."""
    found = []
    for f in shape.Faces:
        srf = f.Surface
        if srf.TypeId != "Part::GeomCylinder" or not (R_RANGE[0] <= srf.Radius <= R_RANGE[1]):
            continue
        try:
            u0, u1, v0, v1 = f.ParameterRange
            if abs(u1 - u0) < math.pi * 0.9:         # a fillet strip or a sliver, not a hole
                continue
            p = f.valueAt((u0 + u1) / 2, (v0 + v1) / 2)
            ax = V(srf.Axis).normalize()
            radial = (p - srf.Center) - ax * (p - srf.Center).dot(ax)
            if shape.isInside(p - radial.normalize() * 0.3, 0.01, True):
                continue                             # material just inside the wall: a boss, not a hole
        except Exception:
            continue
        a = V(srf.Axis).normalize()
        c = V(srf.Center)
        ts = [(p.Point - c).dot(a) for p in f.Vertexes] or [0.0]
        for t, sgn in ((max(ts), 1), (min(ts), -1)):
            m = c + a * t
            probe = m + a * (sgn * 1.0)
            if shape.isInside(probe, 0.01, True):
                continue                             # this end is closed (blind bottom or continues as a bigger bore)
            out = a * sgn
            if any((m - q).Length < 3.0 and abs(o.dot(out)) > 0.99 for q, o, _ in found):
                continue
            found.append((m, out, 2 * srf.Radius))
    return found


def label(name, txt):
    return f"{name}  {txt}"


def main():
    doc = App.getDocument("rig_assembly") if "rig_assembly" in App.listDocuments() else \
        App.openDocument(os.path.join(REPO, "cad", "rig_assembly.FCStd"))
    App.setActiveDocument(doc.Name)
    gdoc = Gui.getDocument(doc.Name)
    for o in doc.Objects:
        if hasattr(o, "Shape") and o.ViewObject:
            o.ViewObject.Visibility = "_vit_" not in o.Name and "mesh_jig" not in o.Name
    v = gdoc.activeView()
    v.viewIsometric()
    v.fitAll()
    cam = v.getCameraNode()
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith(".png") and (not ONLY or f.split("_")[0] in ONLY):
            os.remove(os.path.join(OUT, f))
    tiles = {}
    for o in doc.Objects:
        if not hasattr(o, "Shape") or "_vit_" in o.Name or o.Name == "base_board" or "mesh_jig" in o.Name:
            continue
        mod = o.Name.split("_", 1)[0]
        if ONLY and mod not in ONLY:
            continue
        try:
            hs = holes(o.Shape)
        except Exception as ex:
            print("skip", o.Name, ex)
            continue
        for q in doc.Objects:                         # the part alone: neighbours hide mating faces
            if hasattr(q, "Shape") and q.ViewObject:
                q.ViewObject.Visibility = q is o
        for k, (m, out, d) in enumerate(hs):
            side = out.cross(V(0, 0, 1))
            if side.Length < 1e-3:
                side = V(1, 0, 0)
            side.normalize()
            view = (out * math.cos(math.radians(35)) + side * math.sin(math.radians(35)) + V(0, 0, 0.25)).normalize()
            pos = m + view * 300
            cam.position.setValue(pos.x, pos.y, pos.z)
            up = V(0, 0, 1) if abs(view.z) < 0.9 else V(0, 1, 0)
            cam.pointAt(coin.SbVec3f(m.x, m.y, m.z), coin.SbVec3f(up.x, up.y, up.z))
            cam.height.setValue(max(22.0, d * 4.5))
            cam.nearDistance.setValue(1.0)
            cam.farDistance.setValue(3000.0)
            fn = os.path.join(OUT, f"_t_{o.Name}_{k:02d}.png")
            v.saveImage(fn, TILE, TILE, "White")
            tiles.setdefault(mod, []).append((fn, f"{o.Name.split('_', 1)[1]} #{k} d{d:.1f}"))
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("PIL missing: tiles left as _t_*.png in", OUT)
        return
    n_sheets = 0
    for mod, ts in tiles.items():
        per = COLS * ROWS
        for s in range(0, len(ts), per):
            sheet = Image.new("RGB", (COLS * TILE, ROWS * (TILE + 22)), "white")
            dr = ImageDraw.Draw(sheet)
            for i, (fn, txt) in enumerate(ts[s:s + per]):
                x, y = (i % COLS) * TILE, (i // COLS) * (TILE + 22)
                sheet.paste(Image.open(fn), (x, y + 22))
                dr.text((x + 6, y + 5), txt, fill="black")
                dr.rectangle([x, y, x + TILE - 1, y + TILE + 21], outline="#999")
            sheet.save(os.path.join(OUT, f"{mod}_{s // per + 1:02d}.png"))
            n_sheets += 1
    for f in os.listdir(OUT):
        if f.startswith("_t_"):
            os.remove(os.path.join(OUT, f))
    print(f"{sum(len(t) for t in tiles.values())} holes on {n_sheets} sheets in {OUT}")


main()
