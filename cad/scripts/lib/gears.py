"""Involute gears for printing: spur profiles, herringbone solids, internal
ring gears and centre distances. No Gears workbench needed.

Conventions: module m (mm), pressure angle pa (deg), tooth count z.
backlash is the total tooth thinning budget for one mesh; each gear takes
half. Herringbone teeth are a ruled loft through three sections (bottom,
twisted middle, top), which approximates the helix closely for short gears.
Mating external gears need opposite `hand`; a planet and its ring use the
same hand.
"""
import math

import FreeCAD as App
import Part

V = App.Vector


def _inv(a):
    return math.tan(a) - a


def _rot(p, ang):
    c, s = math.cos(ang), math.sin(ang)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)


def profile_points(z, m, pa=20.0, backlash=0.0, add=1.0, ded=1.25,
                   flank_n=6, tip_n=3, root_n=3):
    """Closed list of (x, y) points for an external gear outline.

    add/ded are addendum/dedendum coefficients (x m). For an internal gear's
    cavity call with add=1.25, ded=1.0 and a negative backlash (the space
    widens), see ring_cavity_points().
    """
    a = math.radians(pa)
    r = m * z / 2.0
    rb = r * math.cos(a)
    ra = r + add * m
    rf = r - ded * m
    s = math.pi * m / 2.0 - backlash / 2.0       # tooth thickness at pitch
    psi = s / (2.0 * r)                           # half tooth angle at pitch
    phi0 = -(psi + _inv(a))                       # lower flank start angle at base circle

    r_start = max(rb, rf)
    t0 = math.sqrt(max((r_start / rb) ** 2 - 1.0, 0.0))
    t1 = math.sqrt((ra / rb) ** 2 - 1.0)
    flank = []
    for i in range(flank_n + 1):
        t = t0 + (t1 - t0) * i / flank_n
        x = rb * (math.cos(t) + t * math.sin(t))
        y = rb * (math.sin(t) - t * math.cos(t))
        flank.append(_rot((x, y), phi0))
    phi_a = math.atan2(flank[-1][1], flank[-1][0])
    if phi_a >= 0:
        raise ValueError(f"pointed teeth: z={z} m={m} add={add}")

    pts = []
    step = 2.0 * math.pi / z
    for k in range(z):
        c = k * step
        tooth = []
        if rb > rf:                               # radial line down to root
            tooth.append(_rot((rf * math.cos(phi0), rf * math.sin(phi0)), c))
        tooth += [_rot(p, c) for p in flank]
        for i in range(1, tip_n):                 # tip arc
            ang = phi_a + (-2 * phi_a) * i / tip_n
            tooth.append(_rot((ra * math.cos(ang), ra * math.sin(ang)), c))
        tooth += [_rot((p[0], -p[1]), c) for p in reversed(flank)]
        if rb > rf:
            tooth.append(_rot((rf * math.cos(-phi0), rf * math.sin(-phi0)), c))
        # root arc to the next tooth
        a_from = -phi0 if rb > rf else math.atan2(-flank[0][1], flank[0][0])
        a_to = step + (phi0 if rb > rf else math.atan2(flank[0][1], flank[0][0]))
        for i in range(1, root_n):
            ang = a_from + (a_to - a_from) * i / root_n
            tooth.append(_rot((rf * math.cos(ang), rf * math.sin(ang)), c))
        pts += tooth
    return pts


def ring_cavity_points(z, m, pa=20.0, backlash=0.0, **kw):
    """Outline of the hole in an internal ring gear (its tooth spaces are the
    teeth of this outline). Ring tips at r - m, roots at r + 1.25 m."""
    return profile_points(z, m, pa, backlash=-backlash, add=1.25, ded=1.0, **kw)


def _wire(pts, zc=0.0, ang=0.0):
    vs = [V(*_rot(p, ang), zc) for p in pts]
    vs.append(vs[0])
    return Part.makePolygon(vs)


def twist_angle(h, helix_deg, r_pitch, hand=1):
    """Rotation (rad) of a section at height h for a helix at the pitch radius."""
    return hand * h * math.tan(math.radians(helix_deg)) / r_pitch


def extrude_profile(pts, h, helix_deg=0.0, hand=1, herringbone=True, r_pitch=None):
    """Solid from a profile. helix 0 = spur. r_pitch must be the pitch radius
    (m z / 2) so that mating gears twist in step."""
    if helix_deg == 0:
        return Part.Face(_wire(pts)).extrude(V(0, 0, h))
    if herringbone:
        twist = twist_angle(h / 2.0, helix_deg, r_pitch, hand)
        wires = [_wire(pts, 0.0), _wire(pts, h / 2.0, twist), _wire(pts, h, 0.0)]
    else:
        twist = twist_angle(h, helix_deg, r_pitch, hand)
        wires = [_wire(pts, 0.0), _wire(pts, h, twist)]
    return Part.makeLoft(wires, True, True)


def gear(z, m, h, pa=20.0, backlash=0.0, helix_deg=0.0, hand=1, bore=None):
    """External gear solid, base at z=0, axis Z. bore = round hole diameter."""
    s = extrude_profile(profile_points(z, m, pa, backlash), h, helix_deg, hand,
                        r_pitch=m * z / 2.0)
    if bore:
        s = s.cut(Part.makeCylinder(bore / 2.0, h + 2, V(0, 0, -1)))
    return s


def ring_gear(z, m, h, od, pa=20.0, backlash=0.0, helix_deg=0.0, hand=1):
    """Internal ring gear: a cylinder of diameter od with the cavity cut."""
    outer = Part.makeCylinder(od / 2.0, h)
    cav = extrude_profile(ring_cavity_points(z, m, pa, backlash), h, helix_deg, hand,
                          r_pitch=m * z / 2.0)
    return outer.cut(cav)


def centre_distance(z1, z2, m, extra=0.0):
    return m * (z1 + z2) / 2.0 + extra


def ring_centre_distance(z_ring, z_planet, m, extra=0.0):
    return m * (z_ring - z_planet) / 2.0 - extra


def tip_d(z, m, add=1.0):
    return m * (z + 2 * add)


def mesh_phase(z):
    """Rotation (rad) for a gear of z teeth placed on the +X side of a gear
    whose tooth points along +X: puts a tooth gap of ours facing -X.
    Teeth sit at 2*pi*k/z, so -X (angle pi) is already a gap when z is odd."""
    return 0.0 if z % 2 else math.pi / z
