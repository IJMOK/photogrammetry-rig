"""3-lug quarter-turn bayonet: the interface between the platter and every
object holder. The socket is a cutting tool (subtract it from a boss); the
plug is a solid (add it to a holder).

Socket axis is Z, floor at z=0, mouth at z=bay_depth. Push the plug in with
its lugs in the entry slots, then twist bay_turn degrees (anticlockwise
seen from above) until the nub on each lug clicks past a radial bump.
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


def _ramp_bump(r_lug, detent, a_end, w, z0, z1):
    """Triangular bump in plan view: rises from the groove wall over w/2 deg to
    `detent` deep, falls back over w/2 deg, and ends at a_end. Wide enough to
    print as a real ramp rather than a blob, so the nub rides up and drops."""
    def pt(rr, ang):
        return V(rr * math.cos(math.radians(ang)), rr * math.sin(math.radians(ang)), z0)
    a0, am = a_end - w, a_end - w / 2.0
    pts = [pt(r_lug + 0.1, a0), pt(r_lug - 0.01, a0), pt(r_lug - detent, am), pt(r_lug - 0.01, a_end),
           pt(r_lug + 0.1, a_end), pt(r_lug + 0.1, a0)]
    return Part.Face(Part.makePolygon(pts)).extrude(V(0, 0, z1 - z0))


def socket_tool(P, depth_extra=0.0, detent=None, bump_w=None):
    """Solid to subtract: bore + entry slots + locking grooves, minus a small
    radial bump on the outer wall of each groove.

    The click: only a narrow nub at the trailing end of each plug lug reaches
    the groove's outer wall (the rest of the lug is relieved by bay_relief),
    so the nub rides over the bump once, in the last few degrees of the turn,
    and then sits behind it. The bump is radial, so it prints in XY where the
    printer is accurate (a floor ramp would only be one or two layers)."""
    detent = P.bay_detent if detent is None else detent
    bump_w = getattr(P, "bay_bump_w", 2.0) if bump_w is None else bump_w
    c = P.tol_slide
    r = P.bay_d / 2.0 + c / 2.0
    r_lug = P.bay_d / 2.0 + P.bay_lug_r + c / 2.0
    depth = P.bay_depth
    tool = Part.makeCylinder(r, depth + 1 + depth_extra, V(0, 0, 0))
    gz0 = P.bay_lug_z - c / 2.0
    gz1 = P.bay_lug_z + P.bay_lug_h + c / 2.0
    pad = math.degrees(c / r_lug)                 # angular clearance
    w = P.bay_lug_w + 2 * pad
    bumps = []
    for i in range(P.bay_lug_n):
        a = i * 360.0 / P.bay_lug_n
        # entry slot, from the mouth down to the groove floor
        tool = tool.fuse(_sector(r - 0.5, r_lug, a - w / 2, a + w / 2, gz0, depth + 1 + depth_extra))
        # locking groove, sweeping the turn (its far end is the hard stop)
        tool = tool.fuse(_sector(r - 0.5, r_lug, a - w / 2, a + P.bay_turn + w / 2, gz0, gz1))
        if detent > 0:
            # bump just behind where the nub (trailing end of the lug) rests
            if bump_w > 2.0:            # v3: ramped, ends just short of where the nub rests
                a_end = a + P.bay_turn - P.bay_lug_w / 2.0 - 0.5
                bumps.append(_ramp_bump(r_lug, detent, a_end, bump_w, gz0 - 0.1, gz1 + 0.1))
            else:
                ab = a + P.bay_turn - P.bay_lug_w / 2.0 - 2.5
                bumps.append(_sector(r_lug - detent, r_lug + 0.1, ab - 1.0, ab + 1.0, gz0 - 0.1, gz1 + 0.1))
    for b in bumps:
        tool = tool.cut(b)
    for i in range(P.bay_lug_n):
        wd = _wedge(P, i * 360.0 / P.bay_lug_n, r, r_lug, gz1, w)
        if wd is not None:
            tool = tool.cut(wd)
    return tool.removeSplitter()


def _wedge(P, a, r, r_lug, gz1, w, seg=4.0):
    """Material left under the groove ceiling at the end of the turn: a ramp
    of bay_wedge_deg (measured at the lug's mid radius) that meets the lug top
    a couple of degrees before the turn ends and then sits bay_wedge_int below
    it, so the last of the twist clamps the plug down on the socket floor.
    Returns None when bay_wedge_deg is 0 (older params)."""
    deg = getattr(P, "bay_wedge_deg", 0.0)
    if not deg:
        return None
    rm = (r + r_lug) / 2.0
    slope = math.tan(math.radians(deg)) * rm * math.pi / 180.0     # mm of drop per degree of turn
    lug_top = P.bay_lug_z + P.bay_lug_h
    z_low = lug_top - getattr(P, "bay_wedge_int", 0.05)
    a_end = a + P.bay_turn + w / 2.0                                # groove end (hard stop)
    a_touch = a + P.bay_turn + P.bay_lug_w / 2.0 - 2.0              # lug leading edge 2 deg before the stop
    a_start = a_touch - (gz1 - lug_top) / slope

    def zc(ang):
        return max(z_low, gz1 - (ang - a_start) * slope)

    def face(ang, z):
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        pts = [V(rr * c, rr * s, zz) for rr, zz in ((r, z), (r_lug + 0.2, z), (r_lug + 0.2, gz1 + 0.2),
                                                   (r, gz1 + 0.2))]
        return Part.makePolygon(pts + [pts[0]])

    out = None
    angs = [a_start]
    while angs[-1] < a_end - 1e-6:
        angs.append(min(a_end, angs[-1] + seg))
    for a0, a1 in zip(angs[:-1], angs[1:]):
        piece = Part.makeLoft([face(a0, min(zc(a0), gz1 + 0.1)), face(a1, zc(a1))], True, True)
        out = piece if out is None else out.fuse(piece)
    return out.removeSplitter() if out is not None else None


def socket_boss_d(P, wall=3.0):
    return P.bay_d + 2 * (P.bay_lug_r + wall)


def plug(P, length=None):
    """Plug solid: cylinder bay_d - tol_fit with lugs, bottom at z=0.
    length defaults to bay_depth (flush with the socket mouth). Each lug is
    relieved by bay_relief except a bay_nub_w nub at its trailing end
    (the lower-angle side: the plug turns anticlockwise seen from above)."""
    length = length or P.bay_depth
    r = P.bay_d / 2.0 - P.tol_fit / 2.0
    r_full = P.bay_d / 2.0 + P.bay_lug_r - P.tol_fit / 2.0
    z0, z1 = P.bay_lug_z, P.bay_lug_z + P.bay_lug_h
    s = Part.makeCylinder(r, length)
    for i in range(P.bay_lug_n):
        a = i * 360.0 / P.bay_lug_n
        a0, a1 = a - P.bay_lug_w / 2.0, a + P.bay_lug_w / 2.0
        s = s.fuse(_sector(r - 1.0, r_full - P.bay_relief, a0, a1, z0, z1))
        s = s.fuse(_sector(r - 1.0, r_full, a0, a0 + P.bay_nub_w, z0, z1))
    return s.removeSplitter()
