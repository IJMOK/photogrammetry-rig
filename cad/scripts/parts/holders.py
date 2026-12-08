"""Object holders on the bayonet, shown seated in the platter socket (same
frame as the turntable). The hex-key holder lives in turntable.py.

  holder_cup        Blu-Tack cup: ribbed dish for a blob of tack
  holder_collet_3/5/8  slotted collet for round shanks (grips nominal
                    -0.5..+0.2 mm), squeezed by collet_collar
  collet_collar     split ring + M3 screw and nut (fits all three collets)
  holder_clamp      flexure tweezer clamp for thin things (cards, leaves,
                    up to ~5 mm): squeeze the tabs to open
"""
import math

import FreeCAD as App
import Part

from lib import bayonet
from lib.body import cyl, hex_prism
from parts import turntable as tt

V = App.Vector

COL_D = 16.0             # collet outer diameter
COL_H = 22.0
SLOT_W = 1.2
SLOT_L = 14.0


def _z0(P):
    return tt._disc_z(P) + 2.0          # plug bottom on the socket floor


def holder_cup(P):
    s = bayonet.plug(P)
    stem_h, cup_d, cup_h = 8.0, 40.0, 7.0
    s = s.fuse(cyl(18.0, stem_h + 0.01, 0, 0, P.bay_depth - 0.01))
    zc = P.bay_depth + stem_h
    # cone flare from the stem to the cup so it prints without supports
    s = s.fuse(Part.makeCone(9.0, cup_d / 2.0, (cup_d / 2.0 - 9.0), V(0, 0, zc - 0.01)))
    zt = zc + cup_d / 2.0 - 9.0
    s = s.fuse(cyl(cup_d, cup_h, 0, 0, zt - 0.01))
    s = s.cut(cyl(cup_d - 4.0, cup_h, 0, 0, zt + cup_h - 5.0))
    for i in range(8):                                  # ribs key the tack
        rib = Part.makeBox(cup_d / 2.0 - 4.0, 1.6, 2.5, V(4.0, -0.8, zt + cup_h - 5.0))
        rib.rotate(V(0, 0, 0), V(0, 0, 1), 45 * i)
        s = s.fuse(rib)
    s.translate(V(0, 0, _z0(P)))
    return s.removeSplitter()


def _collet(P, nominal):
    s = bayonet.plug(P)
    s = s.fuse(cyl(COL_D, COL_H + 0.01, 0, 0, P.bay_depth - 0.01))
    top = P.bay_depth + COL_H
    bore = nominal + P.tol_hole + 0.1
    s = s.cut(cyl(bore, COL_H + 3.0, 0, 0, top - COL_H - 2.0))
    s = s.cut(Part.makeCone(bore / 2.0, bore / 2.0 + 1.0, 1.0, V(0, 0, top - 1.0 + 0.01)))   # lead-in
    for i in range(4):
        sl = Part.makeBox(COL_D, SLOT_W, SLOT_L + 1, V(0, -SLOT_W / 2.0, top - SLOT_L))
        sl.rotate(V(0, 0, 0), V(0, 0, 1), 45 + 90 * i)
        s = s.cut(sl)
    s.translate(V(0, 0, _z0(P)))
    return s.removeSplitter()


def holder_collet_3(P):
    return _collet(P, 3.0)


def holder_collet_5(P):
    return _collet(P, 5.0)


def holder_collet_8(P):
    return _collet(P, 8.0)


def collet_collar(P):
    """Split ring round the collet fingers. Shown on the 5 mm collet."""
    h = 7.0
    ri = COL_D / 2.0 + 0.15
    s = cyl(COL_D + 8.0, h)
    s = s.fuse(Part.makeBox(10.0, 12.0, h, V(ri + 1.0, -6.0, 0)))          # screw lugs
    s = s.cut(cyl(2 * ri, h + 2, 0, 0, -1))
    s = s.cut(Part.makeBox(20.0, 1.6, h + 2, V(ri - 2.0, -0.8, -1)))        # the split
    xs = ri + 6.5
    s = s.cut(Part.makeCylinder(P.m3_clear / 2.0, 14.0, V(xs, -7.0, h / 2.0), V(0, 1, 0)))
    nut = hex_prism(5.7, 2.6, 0, 0, 0, 30)
    nut.rotate(V(0, 0, 0), V(1, 0, 0), -90)
    nut.translate(V(xs, 6.0 - 2.5, h / 2.0))
    s = s.cut(nut)
    s.translate(V(0, 0, _z0(P) + P.bay_depth + COL_H - h - 1.0))
    return s.removeSplitter()


def holder_clamp(P):
    """Two flexing prongs closed at the tip (0.4 mm preload gap), open at the
    root; squeeze the tabs below the pivot to open the tips."""
    s = bayonet.plug(P)
    s = s.fuse(cyl(20.0, 4.0, 0, 0, P.bay_depth - 0.01))
    zb = P.bay_depth + 4.0 - 0.5          # prongs start inside the base
    t, L, w = 3.0, 34.0, 12.0           # prong thickness, length, width (Y)
    for sx in (-1, 1):
        # prong leaning in from x = +/-6 at the root to +/-0.2 at the tip
        x_root, x_tip = sx * 6.0, sx * 0.2
        pts = [V(x_root, -w / 2, zb), V(x_root + sx * t, -w / 2, zb), V(x_tip + sx * t, -w / 2, zb + L),
               V(x_tip, -w / 2, zb + L), V(x_root, -w / 2, zb)]
        pr = Part.Face(Part.makePolygon(pts)).extrude(V(0, w, 0))
        s = s.fuse(pr)
        # finger tab sticking out halfway up
        s = s.fuse(Part.makeBox(8.0, w, 3.0, V(7.0 if sx > 0 else -15.0, -w / 2, zb + 6.0)))
        # serrated grip: grooves across the tip faces
        for k in range(4):
            s = s.cut(Part.makeBox(2.0, w + 2, 0.8, V(-1.0, -w / 2 - 1, zb + L - 2.0 - 2.0 * k)))
    s.translate(V(0, 0, _z0(P)))
    return s.removeSplitter()


PARTS = {
    "holder_cup": (holder_cup, "PETG or PLA", "plug down, cup up (flare prints without supports)", None),
    "holder_collet_3": (holder_collet_3, "PETG", "plug down", None),
    "holder_collet_5": (holder_collet_5, "PETG", "plug down", None),
    "holder_collet_8": (holder_collet_8, "PETG", "plug down", None),
    "collet_collar": (collet_collar, "PETG", "flat; M3x16 + nut", None),
    "holder_clamp": (holder_clamp, "PETG (must flex: not PLA)", "plug down, prongs up", None),
}


def preview_placements(P):
    """Spread the alternatives out in a row beside the platter."""
    out = {}
    for i, n in enumerate(["holder_cup", "holder_collet_3", "holder_collet_5", "holder_collet_8", "holder_clamp"]):
        out[n] = App.Placement(V(-100.0 + 50.0 * i, 0, 0), App.Rotation())
    out["collet_collar"] = out["holder_collet_5"]
    return out


# the clash check ignores preview_placements: the alternatives all sit in the same socket
CLASH_SKIP = [("collet_collar", n) for n in ["holder_cup", "holder_collet_3", "holder_collet_8", "holder_clamp"]] + [(a, b) for a in ["holder_cup", "holder_collet_3", "holder_collet_5", "holder_collet_8", "holder_clamp"]
              for b in ["holder_cup", "holder_collet_3", "holder_collet_5", "holder_collet_8", "holder_clamp"] if a < b]


def _bay_keep(P):
    r = P.bay_d / 2.0 + P.bay_lug_r + 1.0
    return [Part.makeCylinder(r, P.bay_depth + 1.0, V(0, 0, _z0(P) - 0.5))]


# edge finishing (lib/soften.py): bayonet lugs and nubs stay sharp
SOFTEN = {"*": {"protect": _bay_keep}}
