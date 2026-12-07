"""3-lug quarter-turn bayonet: the interface between the platter and every
object holder. The socket is a cutting tool (subtract it from a boss); the
plug is a solid (add it to a holder).

Socket axis is Z, floor at z=0, mouth at z=bay_depth. Push the plug in with
its lugs in the entry slots, then twist bay_turn degrees (anticlockwise
seen from above) until the lugs click over the detent ridges.
"""
import math

import FreeCAD as App
import Part

V = App.Vector


def _sector(r_in, r_out, a0, a1, z0, z1):
    """Annular sector solid between angles a0..a1 (deg)."""
    h = z1 - z0
    ring = Part.makeCylinder(r_out, h, V(0, 0, z0), V(0, 0, 1), a1 - a0)
    ring.rotate(V(0, 0, 0), V(0, 0, 1), a0)
    if r_in > 0:
        inner = Part.makeCylinder(r_in, h + 2, V(0, 0, z0 - 1), V(0, 0, 1), 360)
        ring = ring.cut(inner)
    return ring


def socket_tool(P, depth_extra=0.0):
    """Solid to subtract: bore + entry slots + locking grooves, minus detents."""
    c = P.tol_slide
    r = P.bay_d / 2.0 + c / 2.0
    r_lug = P.bay_d / 2.0 + P.bay_lug_r + c / 2.0
    depth = P.bay_depth
    tool = Part.makeCylinder(r, depth + 1 + depth_extra, V(0, 0, 0))
    gz0 = P.bay_lug_z - c / 2.0
    gz1 = P.bay_lug_z + P.bay_lug_h + c / 2.0
    pad = math.degrees(c / r_lug)                 # angular clearance
    w = P.bay_lug_w + 2 * pad
    ridges = []
    for i in range(P.bay_lug_n):
        a = i * 360.0 / P.bay_lug_n
        # entry slot, from the mouth down to the groove floor
        tool = tool.fuse(_sector(r - 0.5, r_lug, a - w / 2, a + w / 2, gz0, depth + 1 + depth_extra))
        # locking groove, sweeping the turn
        tool = tool.fuse(_sector(r - 0.5, r_lug, a - w / 2, a + P.bay_turn + w / 2, gz0, gz1))
        if P.bay_detent > 0:
            # ridge on the groove floor just behind the lug's locked position
            ar = a + P.bay_turn - P.bay_lug_w / 2.0 - pad - 2.0
            ridges.append(_sector(r, r_lug + 0.1, ar - 1.5, ar + 1.5, gz0 - 0.1, gz0 + P.bay_detent))  # groove only, not the bore
    for rg in ridges:
        tool = tool.cut(rg)
    return tool.removeSplitter()


def socket_boss_d(P, wall=3.0):
    return P.bay_d + 2 * (P.bay_lug_r + wall)


def plug(P, length=None):
    """Plug solid: cylinder bay_d - tol_fit with lugs, bottom at z=0.
    length defaults to bay_depth (flush with the socket mouth)."""
    length = length or P.bay_depth
    r = P.bay_d / 2.0 - P.tol_fit / 2.0
    s = Part.makeCylinder(r, length)
    for i in range(P.bay_lug_n):
        a = i * 360.0 / P.bay_lug_n
        s = s.fuse(_sector(r - 1.0, P.bay_d / 2.0 + P.bay_lug_r - P.tol_fit / 2.0,
                           a - P.bay_lug_w / 2.0, a + P.bay_lug_w / 2.0,
                           P.bay_lug_z, P.bay_lug_z + P.bay_lug_h))
    return s.removeSplitter()
