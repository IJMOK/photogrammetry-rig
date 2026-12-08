"""Workshop jigs (not part of the rig).

  flip_dowel   6 mm printed dowel for flipping the routed base board onto the
               sacrificial sheet (tools/gen_base.py drills the 6 mm holes).
               Print 2 (plus spares). Tapered both ends so it starts easily;
               if it's tight, sand it; loose, print at 5.95 -> 6.05 in DOWEL_D.
"""
import FreeCAD as App
import Part

V = App.Vector

DOWEL_D = 5.95            # into a 6.0 milled hole
PLY_T, SAC_DEPTH = 12.0, 2.0      # holes go 2 mm into Rob's 3 mm MDF
DOWEL_L = SAC_DEPTH + PLY_T - 2.0   # 2 mm below the flipped board's top, clear of the clamps
CHAMFER = 0.6


def flip_dowel(P):
    s = Part.makeCylinder(DOWEL_D / 2.0, DOWEL_L)
    edges = [e for e in s.Edges if e.Curve.TypeId == "Part::GeomCircle"]
    return s.makeChamfer(CHAMFER, edges)


PARTS = {
    "flip_dowel": (flip_dowel, "PETG", "standing up, print 2 + spares (layer lines along the dowel would snap: it's short, so fine)", None),
}

SOFTEN = {"*": False}
