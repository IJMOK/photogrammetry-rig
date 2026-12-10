"""Universal polariser arm: a rotating linear-polariser film disc in front of the main
lens of ANY phone held by the universal jaws (cradle.cradle_jaw_uni).

It is an alternative to cradle.pol_clip (which hooks over one phone's edge). The same
pol_ring (knurled, 10 deg scale, film seat) and pol_retainer drop into its housing: the
housing bore is pol_clip's (RING_OD + tol_slide) and it is 4 mm deep like the clip's arm.

Cradle frame (same as cradle.py): phone along X, back (camera) facing -Y, jaw fixed at +X.
Three plates, all behind the camera as seen from the object and outside the lens cone:

  Yf = the jaw base's -Y face (where the two M3 inserts of uni_arm_mount are)

  pol_arm_post_uni   foot [Yf-5.4, Yf] bolted to the jaw base (2x M3x10 into the inserts,
                     heads in counterbores through the upright), upright [Yf-9.4, Yf-5.4]
                     from the foot's bottom to zp+91 with TWO vertical slots (Z). Prints
                     flat (upright on the bed): every hole and slot is vertical.
  pol_arm_bar_uni    [Yf-5.4, Yf-1.4]: ring housing + a tongue going +X behind the upright,
                     one long horizontal slot (X). 2x M3x10 through the post's slots and
                     the bar's slot, M3 nuts in a groove on the bar's +Y face (they
                     cannot turn): one bolt pair sets both X and Z. Thumb-tighten with
                     an M3 wing nut or knob if wanted (plain socket heads + washers do).

The ring seat plane (y_in) is Yf - 1.4 so the retainer's back flange (y_in + 0.2..1.2)
stops at the jaw base's face: no relief needed even with the lens in the corner next to
the jaw. The film then sits ~6.5 mm in front of a 3 mm camera bar tip (the clip's is ~6).

Adjustment (relative to the phone): lens 8-35 mm from the +X end (UNI_LENS_TOP), lens
height zp+8 .. zp+75 (zp = the phone's lower edge). Drawn on the bare Pixel 8a's lens.
"""
import math

import FreeCAD as App
import Part

from lib import body as B
from parts import cradle as cr
from parts import camera as cam

V = App.Vector

ZL_MIN, ZL_MAX = 8.0, 75.0           # lens height above the phone's lower edge: range
BAR_DZ = 10.0                        # bar slot / bolt line above the ring centre
BAR_H = 10.0                         # tongue height (z)
HOUSE_R = 17.0                       # ring housing disc radius
PL_T = 4.0                           # housing / bar / upright thickness (= clip arm)
Y_IN_OFF = 1.4                       # ring seat plane this far in front of the jaw base face (retainer flange 1.0)
FOOT_T = Y_IN_OFF + 4.0              # the bar slides on the upright's front face
SLOT_PITCH = 14.0                    # bolt pair spacing along X
BOLT_X0 = 10.0                       # first bolt, beyond the jaw wall's outer face
M3_NUT_AF, M3_NUT_T = 5.5, 2.4
M3_HEAD_D, M3_HEAD_H = 5.5, 3.0
FOOT_X = 3.0                         # foot / upright margin beyond the insert bolts
KNOB_D = 26.0                        # knob_m4 on the jaw's M4 (camera.py): the foot is notched for it


def _g(P):
    """Geometry in the cradle frame."""
    yt, zc, zs, zp, yb, ph = cr._frame(P)
    m = cr.uni_arm_mount(P)
    Yf = m[0][1]
    xw1 = cr._uni_L(P) / 2.0 + cr.C + cr.JAW_WALL
    xl, zl = cr._lens(P)
    return dict(yt=yt, zp=zp, Yf=Yf, xw1=xw1, x1=m[0][0], x2=m[1][0], zb=m[0][2], xl=xl, zl=zl,
                y_in=Yf - Y_IN_OFF, ph=ph)


def _ycyl(d, y0, y1, x, z):
    return Part.makeCylinder(d / 2.0, y1 - y0, V(x, y0, z), V(0, 1, 0))


def _slot_z(d, y0, y1, x, z0, z1):
    """Vertical slot (along Z), width d, through y0..y1, rounded ends: z0..z1 are the end centres."""
    s = Part.makeBox(d, y1 - y0, z1 - z0, V(x - d / 2.0, y0, z0))
    return s.fuse(_ycyl(d, y0, y1, x, z0)).fuse(_ycyl(d, y0, y1, x, z1))


def _slot_x(d, y0, y1, x0, x1, z):
    s = Part.makeBox(x1 - x0, y1 - y0, d, V(x0, y0, z - d / 2.0))
    return s.fuse(_ycyl(d, y0, y1, x0, z)).fuse(_ycyl(d, y0, y1, x1, z))


def _bolt_x(g):
    return g["xw1"] + BOLT_X0, g["xw1"] + BOLT_X0 + SLOT_PITCH


def _bar_slot_span():
    """Slot extent in the bar's own frame (x from the ring centre), for lens 35..8 mm from the end."""
    j = cr.C + cr.JAW_WALL
    d_min = BOLT_X0 + j + cr.UNI_LENS_TOP[0]
    d_max = BOLT_X0 + j + cr.UNI_LENS_TOP[1] + SLOT_PITCH
    return d_min, d_max


def pol_arm_post(P):
    g = _g(P)
    Yf, zp, zb = g["Yf"], g["zp"], g["zb"]
    xa, xb = _bolt_x(g)
    x_lo, x_hi = g["x1"] - FOOT_X, g["x2"] + FOOT_X
    z_s0, z_s1 = zp + ZL_MIN + BAR_DZ, zp + ZL_MAX + BAR_DZ
    sw = P.m3_clear + 0.2
    z_top = z_s1 + sw / 2.0 + 4.5
    z_ft = zb + 9.25                                                # foot top (the bar tongue passes 1.5 above)
    yu = Yf - FOOT_T - PL_T                                         # upright's back face (the bed in print)
    s = Part.makeBox(x_hi - x_lo, FOOT_T, z_ft - (zb - 4.0), V(x_lo, Yf - FOOT_T, zb - 4.0))
    s = s.fuse(Part.makeBox(x_hi - x_lo, PL_T, z_top - (zb - 4.0), V(x_lo, yu, zb - 4.0)))
    # foot top / upright front face: 1 mm x 45 deg (tongue clearance 1.5)
    yfu = Yf - FOOT_T
    s = s.fuse(cr._x_prism([(yfu - 0.01, z_ft - 0.01), (yfu + 1.0, z_ft - 0.01), (yfu - 0.01, z_ft + 1.0)], x_lo, x_hi))
    for x in (g["x1"], g["x2"]):                                    # foot bolts into the jaw's inserts
        s = B.cut_checked(s, _ycyl(M3_HEAD_D + 0.6, yu - 0.5, Yf - FOOT_T + 0.01, x, zb), "pol_arm_post counterbore")
        s = s.cut(_ycyl(P.m3_clear, yu - 1, Yf + 1, x, zb))
    for x in (xa, xb):                                              # Z slots for the bar bolts
        s = s.cut(_slot_z(sw, yu - 1, Yf - FOOT_T + 0.01, x, z_s0, z_s1))
    # notch for the jaw bolt's knob: it overhangs the jaw base's -Y face by KNOB_D/2 - SPINE_W/2
    xk = g["xw1"] + cr.JAW_BASE_L / 2.0
    over = KNOB_D / 2.0 - cr.SPINE_W / 2.0
    half = math.sqrt((KNOB_D / 2.0) ** 2 - (cr.SPINE_W / 2.0) ** 2) + 1.5
    zk = zp - cr.LEDGE + cr.BASE_H                                  # knob seat = jaw base top
    s = B.cut_checked(s, Part.makeBox(2 * half, over + 0.5 + 0.01, z_ft - zk + 1.0, V(xk - half, Yf - over - 0.5, zk)),
                      "pol_arm_post knob notch")
    return s.removeSplitter()


def pol_arm_bar(P):
    g = _g(P)
    Yf, xl, zl, y_in = g["Yf"], g["xl"], g["zl"], g["y_in"]
    y_out = y_in - PL_T
    d0, d1 = _bar_slot_span()
    sw = P.m3_clear + 0.2
    s = _ycyl(2 * HOUSE_R, y_out, y_in, xl, zl)
    # index tab above the housing, carrying the finger that reads the ring's angle scale
    r0 = (cr.RING_OD + 6.0) / 2.0 + 0.5
    s = s.fuse(Part.makeBox(6.0, PL_T, r0 + 3.3 - 12.0, V(xl - 3.0, y_out, zl + 12.0)))
    yf0 = y_out - cr.RING_FL + 0.2
    fin = Part.makeBox(2.0, y_out - yf0 + 0.5, 2.5, V(xl - 1.0, yf0, zl + r0 + 0.8))
    tip = Part.Face(Part.makePolygon([V(xl - 1.0, yf0, zl + r0 + 0.8), V(xl + 1.0, yf0, zl + r0 + 0.8),
                                      V(xl, yf0, zl + r0), V(xl - 1.0, yf0, zl + r0 + 0.8)])).extrude(V(0, y_out - yf0 + 0.5, 0))
    s = s.fuse(fin.fuse(tip))
    # tongue to the post (+X), behind its upright
    x_end = xl + d1 + 1.8 + 3.0
    zt0 = zl + BAR_DZ - BAR_H / 2.0
    s = s.fuse(Part.makeBox(x_end - (xl + 6.0), PL_T, BAR_H, V(xl + 6.0, y_out, zt0)))
    # 3 mm 45 deg-ish fillers where the tongue's top and bottom faces leave the housing disc
    for zf, sg in ((zt0 + BAR_H, 1), (zt0, -1)):
        dz = zf - zl
        xj = math.sqrt(HOUSE_R ** 2 - dz ** 2)
        th = math.atan2(dz, xj) + sg * 3.0 / HOUSE_R
        pts = [(xl + xj + 3.0, zf), (xl + HOUSE_R * math.cos(th), zl + HOUSE_R * math.sin(th)), (xl + xj - 1.0, zf - sg * 1.0)]
        vs = [V(x, y_out, z) for x, z in pts]
        s = s.fuse(Part.Face(Part.makePolygon(vs + [vs[0]])).extrude(V(0, PL_T, 0)))
    s = s.cut(_ycyl(cr.RING_OD + P.tol_slide, y_out - 1, y_in + 1, xl, zl))     # pol_clip's housing bore
    zs = zl + BAR_DZ
    s = s.cut(_slot_x(sw, y_out - 1, y_in + 1, xl + d0, xl + d1, zs))
    gw = M3_NUT_AF + 0.4                                                        # nut groove, open to +Y and at the end
    s = s.cut(Part.makeBox(x_end + 1 - (xl + d0), M3_NUT_T + 1.0, gw, V(xl + d0, y_in - M3_NUT_T, zs - gw / 2.0)))
    return s.removeSplitter()


def _bolt(x, z, y_head, y_tip):
    b = _ycyl(3.0, y_head, y_tip, x, z)
    return b.fuse(_ycyl(M3_HEAD_D, y_head - M3_HEAD_H, y_head, x, z))


def vitamins(P):
    """Phone (back on the jaws' back-lip plane, as with the universal jaws), the jaw, the
    ring + retainer from cradle (moved to this seat), a worst-case 3 mm camera bar, the bolts."""
    g = _g(P)
    Yf, xl, zl, zb = g["Yf"], g["xl"], g["zl"], g["zb"]
    yt, ph = g["yt"], g["ph"]
    yb0 = cr._uni_yb(P)
    phone = cr.vitamins(P)["phone"].copy()
    phone.translate(V(0, yb0 - (yt - ph["T"] / 2.0), 0))
    dy = g["y_in"] - cr._clip_y(P)[1]
    ring = cr.pol_ring(P).copy()
    ring.translate(V(0, dy, 0))
    ret = cr.pol_retainer(P).copy()
    ret.translate(V(0, dy, 0))
    bar3 = Part.makeBox(24.0, 3.0, 24.0, V(xl - 12.0, yb0 - 3.0, zl - 12.0))
    out = {"phone": phone, "jaw_uni": cr.cradle_jaw_uni(P), "ring": ring, "retainer": ret, "bar_worst": bar3}
    for i, x in enumerate((g["x1"], g["x2"])):
        out[f"bolt_foot{i}"] = _bolt(x, zb, Yf - FOOT_T, Yf + 5.0)
    for i, x in enumerate(_bolt_x(g)):
        out[f"bolt_bar{i}"] = _bolt(x, zl + BAR_DZ, Yf - FOOT_T - PL_T, Yf + 1.0)
    return out


PARTS = {
    "pol_arm_post_uni": (pol_arm_post, "PETG (black)", "flat: the upright's back face on the bed, foot on top; holes + slots vertical",
                         (1, 0, 0, 90)),
    "pol_arm_bar_uni": (pol_arm_bar, "PETG (black)", "back face down, front (scale) up",
                        (1, 0, 0, -90)),
}

# ring + retainer are cradle's pol_ring / pol_retainer (moved onto this seat as vitamins);
# the post sits on the jaw's face and the vitamins overlap each other by design
CLASH_SKIP = []

SOFTEN = {"pol_arm_post_uni": {"r_v": 1.0, "r_top": 0.0},
          "pol_arm_bar_uni": {"r_v": 1.5, "r_top": 0.0}}
