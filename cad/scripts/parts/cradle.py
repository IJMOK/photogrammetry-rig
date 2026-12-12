"""Phone cradle for the camera post (v2, 8 Dec): drop-in with a printed spring.

A spine with an Arca dovetail plate underneath carries two U-shaped end jaws
that hold the phone's short edges:
  cradle_jaw         fixed (camera end, +X): M4 + knob_m4 into a nut in the spine's
                     T-channel; slide it to suit the phone, then leave it
  cradle_jaw_spring  one PETG piece: jaw + zigzag flexure + anchor block. The anchor
                     is clamped once (M4 + knob); the flexure presses the jaw onto
                     the phone. Pinch the thumb wing, drop the phone in, let go.
                     Flexure (10 Dec v3): SP_NV upright strips in the X-Z plane, the
                     full spine width deep, 1.0 mm slits with round ends. All jaws
                     print on their side (front face down), so the strips are upright
                     walls whose bending stress runs IN the layers; the slits close on
                     each other after SP_NV * SP_GAP / 2 = 5 mm: a built-in hard stop.
  (portrait dropped 10 Dec: its dovetail put the lens ~60 mm off the yaw axis;
   scan in landscape)

The jaws are U-channels open at the top (landscape), so the phone drops in
from above; the spring only takes up the slack and holds it. No bought spring.

Polariser (no arm): pol_clip hooks over the phone's top long edge (clear of
both jaws, so it works either way round) with a rotating film disc over the
main lens: pol_ring turns in the clip's housing and pol_retainer presses in
behind the film, its flange holding the ring in.

Landscape: phone along X, back (camera) facing -Y towards the object,
buttons edge DOWN so the main lens sits low. Phone sizes, lens and bar come
from cad/phones/<phone>.json (any null value uses its *_est guess).

Frame: the camera module's (clamp top at camera.clamp_top_z, dovetail
centred on the tilt axis y). The cradle is drawn sitting in the clamp.
"""
import copy
import json
import math
import os

import FreeCAD as App
import Part

from lib import body as B
from lib.body import cyl
from parts import camera as cam

V = App.Vector

SPINE_W, SPINE_H = 22.0, 14.0
JAW_WALL, LIP_FRONT, LIP_BACK = 4.0, 3.0, 2.5
JAW_BASE_L = 34.0                    # fixed jaw: base beyond the wall (knob sits on it)
LIP_T = 2.0
LEDGE = 1.5                          # phone floats this far above the spine
C = 0.3                              # phone in the jaws
JAW_COVER = 0.6                      # jaws cover this share of the short edge
BASE_H = 6.0 + LEDGE                 # jaw / anchor base height (on the spine top)
ROT_SIDE = (1, 0, 0, -90)            # every jaw prints on its side: front (+Y) face on the bed
C_ROOT = 3.0                         # 45 deg chamfer, wall outer face to base top (knob edge 4 mm away)
LEAD_LIP, LEAD_WALL = 2.0, 2.0       # 45 deg lead-ins on the lips' / wall's top inner edges

# spring jaw: SP_NV upright strips (X-Z plane, SPINE_W deep) between U-turn blocks
SP_BASE = 6.0                        # jaw base beyond the wall, before the flexure
SP_NV = 10                           # strips (even: both ends root at the bottom)
SP_T = 1.6                           # strip thickness (4 lines of 0.4)
SP_GAP = 1.0                         # slit (pitch 2.6); the slits close after SP_NV*SP_GAP/2 = 5 mm
SP_L = 20.0                          # free strip length (vertical)
SP_HC = 2.5                          # U-turn block height
SP_Z0 = 0.4                          # flexure clear of the spine top
SP_PRELOAD = 2.0                     # mm the flexure is squeezed with the phone in (3 mm left to the stop)
SP_RAMP = 3.0                        # 45 deg drop-in ramp on the wall's inner top edge (below the USB slot)
ANCHOR_L = 28.0                      # M4 in the middle: the 26 mm knob clears the strips by 1 mm
SPINE_SPARE = 12.0                   # anchor adjustment beyond the drawn position
TAB_L, TAB_H = 12.0, 6.0             # thumb wing on the bed (+Y) side of the wall top
TAB_NOTCH = 16.0                     # the wing stops this wide: the USB-C plug passes between

# polariser clip
CLIP_W = 30.0
CLIP_ARM_T = 4.0
CLIP_BRIDGE_T = 3.0
CLIP_FRONT_T, CLIP_FRONT_DROP = 3.0, 8.0
CLIP_STAND = 1.5                     # arm stands off the camera bar by this
CLIP_GRIP = 0.6                      # total interference across the phone (PETG flexes)
# aperture 17 (10 Dec, was 13): at 1x the main camera's ~80 deg diagonal needs r ~7.8 at the
# ring's front face; 13 darkened the corners (2x zoom was fine)
FILM_D, APERTURE = 22.0, 17.0
RING_OD = 26.0
RING_FL = 2.0                        # knurled flange (object side)

# universal ("any phone") jaws, alongside the per-phone ones: the phone's BACK sits on a
# fixed plane (back lips), a sprung front leaf takes up 7-12 mm thickness
UNI_L = (140.0, 170.0)               # phone length range
UNI_W = (64.0, 80.0)                 # width (landscape height)
UNI_T = (7.0, 12.0)                  # thickness incl. case
UNI_LENS_TOP = (8.0, 35.0)           # main lens from the phone's +X (top) end
# front leaf (10 Dec v3): flat plate on the jaw's front (+Y) face (the bed in print), free
# from the ledge top up to a contact bump near the phone's top edge, 1 mm clear of the wall
LEAF_T, LEAF_W = 2.0, 10.0           # thickness (Y), width over the screen (X)
LEAF_GAP = 1.0                       # leaf to end wall
LEAF_PRE = 1.5                       # leaf presses this much on the thinnest phone
LEAF_TOP_OFF = 12.0                  # contact line this far below the narrowest phone's top edge
LEAF_BUMP = 4.0                      # contact bump length (Z) below the contact line
UNI_ARM_Z = 3.75                     # polariser arm inserts: height above the jaw base bottom
UNI_ARM_X = (8.0, 26.0)              # ... and x beyond the fixed jaw's wall (2x M3, into the base's -Y face)


def _phone_json(P):
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "phones")
    return json.load(open(os.path.join(root, P.phone + ".json"), encoding="utf-8"))


def phone(P):
    d = _phone_json(P)
    size = d[d.get("use", "cased")]

    def val(group, key, default=None):
        g = d.get(group, {})
        v = g.get(key)
        if v is None:
            v = g.get(key + "_est", default)
        return v
    return dict(L=size["length"] + P.case_allowance, W=size["width"] + P.case_allowance,
                T=size["depth"] + P.case_allowance,
                lens_top=val("camera", "lens_from_top"), lens_left=val("camera", "lens_from_left"),
                proud=val("camera", "bar_proud_of_case_back"),
                bar_top=val("camera", "bar_top_from_top"), bar_bottom=val("camera", "bar_bottom_from_top"),
                uw_offset=val("camera", "ultrawide_from_main", 13.0),
                flash_offset=val("camera", "flash_from_main", 30.0),
                corner_r=val("case", "corner_radius", 9.0),
                btn_from=val("buttons", "from_top"), btn_to=val("buttons", "to_top"),
                buttons_up=d.get("buttons_edge", "down") == "up",
                usb_c=val("usb_c", "centre_from_left"))


def _frame(P):
    yt, _ = cam.tilt_axis(P)
    zc = cam.clamp_top_z(P)
    ph = phone(P)
    zs = zc + P.arca_t                 # spine bottom
    zp = zs + SPINE_H + LEDGE          # phone's lower (buttons) edge, on the jaw ledges
    yb = yt - ph["T"] / 2.0            # phone back face (towards the object)
    return yt, zc, zs, zp, yb, ph


def _x_spring(P, ph):
    """x stations on the spring (-X) side: wall outer face, flexure, anchor."""
    xw0 = -ph["L"] / 2.0 - C
    xw1 = xw0 - JAW_WALL
    xj = xw1 - SP_BASE                                # flexure starts
    xa = xj - _flex_len()                             # anchor inner face
    return xw0, xw1, xj, xa, xa - ANCHOR_L


def _flex_len():
    """Flexure length along X: SP_NV strips and SP_NV + 1 slits (one each side of the ends)."""
    return (SP_NV + 1) * SP_GAP + SP_NV * SP_T


def _alt(P):
    """P for the second phone (phone_alt): its jaws and clip are built too, as *_cased."""
    q = copy.copy(P)
    q.phone = getattr(P, "phone_alt", P.phone)
    return q


def _spine_x(P, ph):
    """Spine ends: long enough for both phones' jaws (they slide in the channel) and for
    the universal jaws over UNI_L x UNI_LENS_TOP with the lens over the dovetail."""
    phs = [phone(P)]
    if getattr(P, "phone_alt", None):
        phs.append(phone(_alt(P)))
    x_lo = min(_x_spring(P, q)[4] for q in phs) - SPINE_SPARE
    x_hi = max(q["L"] for q in phs) / 2.0 + C + JAW_WALL + JAW_BASE_L
    xm = mount_x(P)
    stack = JAW_WALL + SP_BASE + _flex_len() + ANCHOR_L                       # spring jaw to anchor end
    x_lo = min(x_lo, xm + UNI_LENS_TOP[0] - UNI_L[1] - C - stack - SPINE_SPARE / 2.0)
    x_hi = max(x_hi, xm + UNI_LENS_TOP[1] + C + JAW_WALL + JAW_BASE_L)
    return x_lo, x_hi


def mount_x(P):
    """Arca dovetail x in this module's frame: under the main lens (landscape), so the
    lens sits on the clamp's centre line = the yaw axis. rig.placements shifts the
    cradle by -mount_x. The jaws slide in the spine, so another phone (or the cased
    one) is set by sliding them until its lens is over the dovetail's centre mark."""
    return _lens(P)[0]


def _dovetail(P, x, y, z):
    """Arca plate (38 wide across X, 45 deg bevels, 40 long along Y), bottom at z."""
    hw, bev = P.arca_w / 2.0, P.arca_bev
    L = 40.0
    h2 = hw - bev
    sec = [(-hw, 0), (hw, 0), (h2, bev), (h2, P.arca_t), (-h2, P.arca_t), (-h2, bev)]
    vs = [V(x + a, y - L / 2.0, z + b) for a, b in sec]
    vs.append(vs[0])
    return Part.Face(Part.makePolygon(vs)).extrude(V(0, L, 0))


def cradle_spine(P):
    yt, zc, zs, zp, yb, ph = _frame(P)
    x_lo, x_hi = _spine_x(P, ph)
    s = Part.makeBox(x_hi - x_lo, SPINE_W, SPINE_H, V(x_lo, yt - SPINE_W / 2.0, zs))
    xm = mount_x(P)
    s = s.fuse(_dovetail(P, xm, yt, zc))
    skin, slot_w = 3.0, P.m4_clear + 0.1
    ch_w, ch_h = P.m4_nut_af + 0.6, 3.6
    zst = zs + SPINE_H
    L = x_hi - x_lo
    s = s.cut(Part.makeBox(L + 2, slot_w, skin + 1, V(x_lo - 1, yt - slot_w / 2.0, zst - skin)))
    s = s.cut(Part.makeBox(L + 2, ch_w, ch_h, V(x_lo - 1, yt - ch_w / 2.0, zst - skin - ch_h)))
    s = s.cut(cyl(6.6, P.arca_t + 0.5, xm, yt, zc - 0.5))          # 1/4"-20 clearance, stops at the spine
    # inside corners plate / spine, 45 deg (printed top face down these are the plate's
    # overhangs): 8 mm along the long sides (the plate stands 9 out: 1 mm land left), 2.5 mm
    # across the plate's ends (the Arca clamp's jaws top out 3.5 mm below the spine).
    # The dovetail flanks (bevels + 33.5 neck) are not touched: the clamp grips them.
    h2 = P.arca_w / 2.0 - P.arca_bev
    for sg in (-1, 1):
        ys = yt + sg * SPINE_W / 2.0
        s = s.fuse(_x_prism([(ys, zs - 0.01), (ys + sg * 8.0, zs - 0.01), (ys, zs + 8.0)], xm - h2, xm + h2))
        xs = xm + sg * h2
        s = s.fuse(_y_prism([(xs, zs + 0.01), (xs + sg * 2.5, zs + 0.01), (xs, zs - 2.5)],
                            yt - SPINE_W / 2.0, yt + SPINE_W / 2.0))
    # lens scale on both side faces (replaces the 1 mm notch): 0 at the dovetail centre (lens
    # on the yaw axis), ticks every 5 mm (longer every 10). Read the fixed jaw wall's inner face
    # against it: wall face = 0 + lens_from_top + C puts the lens on the axis for any phone.
    for yy in (yt - SPINE_W / 2.0, yt + SPINE_W / 2.0):
        for i in range(-12, 13):
            x = xm + 5.0 * i
            if not (x_lo + 3 < x < x_hi - 3):
                continue
            ln = 7.0 if i == 0 else (4.5 if i % 2 == 0 else 2.5)
            s = s.cut(Part.makeBox(0.6, 0.8, ln, V(x - 0.3, yy - 0.4, zst - ln)))
    return s.removeSplitter()


def _x_prism(pts_yz, x0, x1):
    """Prism of a (y, z) polygon from x0 to x1."""
    vs = [V(x0, y, z) for y, z in pts_yz]
    return Part.Face(Part.makePolygon(vs + [vs[0]])).extrude(V(x1 - x0, 0, 0))


def _y_prism(pts_xz, y0, y1):
    """Prism of an (x, z) polygon from y0 to y1."""
    vs = [V(x, y0, z) for x, z in pts_xz]
    return Part.Face(Part.makePolygon(vs + [vs[0]])).extrude(V(0, y1 - y0, 0))


def _lead_ins(s, P, side, xw0, zt, y_in0, y_in1, lips, wall_y, lead_wall=LEAD_WALL):
    """45 deg lead-ins: lips' top inner edges (lips = [(x0, x1, y_face, +-1 into the slot)])
    and the wall's top inner edge over wall_y = (y0, y1)."""
    for x0, x1, yf, d in lips:
        c = LEAD_LIP
        s = s.cut(_x_prism([(yf, zt - c), (yf - d * c, zt), (yf + d * 1.0, zt + 1.0)], x0, x1))
    if wall_y and lead_wall > 0:
        c = lead_wall
        s = s.cut(_y_prism([(xw0, zt - c), (xw0 + side * c, zt), (xw0 - side * 1.0, zt + 1.0)], *wall_y))
    return s


def _u_jaw(P, side, wide_back=False, lead_wall=LEAD_WALL):
    """U-channel jaw on the phone's end: wall, front/back lips, corner ledge.
    The wall and the front lip reach the spine's +Y face (the bed in print); with
    wide_back the wall and back lip also reach its -Y face (spring end: nothing there).
    Returns (solid, xw0, xw1, zst, zt)."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    xe = side * ph["L"] / 2.0
    t_in = ph["T"] + 2 * C
    yF = max(yt + t_in / 2.0 + LIP_T, yt + SPINE_W / 2.0)
    y0 = yt - t_in / 2.0 - LIP_T
    yB = min(y0, yt - SPINE_W / 2.0) if wide_back else y0
    zt = zp + ph["W"] * JAW_COVER
    xw0 = xe + side * C
    xw1 = xw0 + side * JAW_WALL
    zst = zp - LEDGE
    s = Part.makeBox(JAW_WALL, yF - yB, zt - zst, V(min(xw0, xw1), yB, zst))
    lips = []
    for (ya, yb_), lip, yf, d in (((yt + t_in / 2.0, yF), LIP_FRONT, yt + t_in / 2.0, -1),
                                  ((yB, yt - t_in / 2.0), LIP_BACK, yt - t_in / 2.0, 1)):
        xl0 = xw0 - side * lip
        s = s.fuse(Part.makeBox(abs(xw0 - xl0) + 0.01, yb_ - ya, zt - zp, V(min(xl0, xw0), ya, zp)))
        lips.append((min(xl0, xw0) - 0.01, max(xl0, xw0) + 0.01, yf, d))
    xl_in = xe - side * LIP_FRONT
    s = s.fuse(Part.makeBox(abs(xw0 - xl_in) + 0.01, yF - yB, LEDGE - 0.01, V(min(xl_in, xw0), yB, zst)))
    for _, _, yf, d in lips:
        s = s.fuse(_corner_fill(side, xw0, yf, d, zp, zt - LEAD_LIP))
    s = _lead_ins(s, P, side, xw0, zt, None, None, lips, (yt - t_in / 2.0, yt + t_in / 2.0), lead_wall)
    return s, xw0, xw1, zst, zt


def _corner_fill(side, xw0, yf, d, z0, z1, c=1.0):
    """c x 45 deg in the pocket corner between the wall's inner face (xw0) and a lip's
    inner face (yf; d = +-1 points into the pocket). Phone edge radius 2.5: 1 mm clears it."""
    vs = [V(xw0 + side * 0.01, yf - d * 0.01, z0), V(xw0 - side * c, yf - d * 0.01, z0), V(xw0 + side * 0.01, yf + d * c, z0)]
    return Part.Face(Part.makePolygon(vs + [vs[0]])).extrude(V(0, 0, z1 - z0))


def _tongue(P, x0, x1, zst, yt):
    w = P.m4_clear - 0.2
    return Part.makeBox(abs(x1 - x0), w, 2.5, V(min(x0, x1), yt - w / 2.0, zst - 2.5))


def _m4(P, x, yt, zst):
    """M4 clearance through a base (axis Z: horizontal in the side print, so a teardrop)."""
    return B.teardrop(P.m4_clear, BASE_H + 5.0, V(x, yt, zst - 3.5), V(0, 0, 1), B.up_for(ROT_SIDE))


def _root_chamfer(side, xw1, zst, y0, y1):
    """C_ROOT x 45 deg where the wall's outer face meets the base top (side: +1 = base on +X)."""
    zb = zst + BASE_H
    return _y_prism([(xw1 - side * 0.01, zb - 0.01), (xw1 + side * C_ROOT, zb - 0.01), (xw1 - side * 0.01, zb + C_ROOT)],
                    y0, y1)


def cradle_jaw(P):
    """Fixed jaw, camera end (+X)."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    s, xw0, xw1, zst, zt = _u_jaw(P, +1)
    xb1 = xw1 + JAW_BASE_L
    s = s.fuse(Part.makeBox(xb1 - xw0, SPINE_W, BASE_H, V(xw0, yt - SPINE_W / 2.0, zst)))
    s = s.fuse(_tongue(P, xw0, xb1, zst, yt))
    y0 = yt - (ph["T"] + 2 * C) / 2.0 - LIP_T
    s = s.fuse(_root_chamfer(+1, xw1, zst, y0, yt + SPINE_W / 2.0))
    # the wall's back face meets the base top too (base is spine-wide, wall stops at the back lip)
    zb = zst + BASE_H
    cb = min(2.5, y0 - (yt - SPINE_W / 2.0) - 0.5)
    if cb > 0.5:
        s = s.fuse(_x_prism([(y0 + 0.01, zb - 0.01), (y0 - cb, zb - 0.01), (y0 + 0.01, zb + cb)], xw0, xw1))
    s = s.cut(_m4(P, xw1 + JAW_BASE_L / 2.0, yt, zst))
    return s.removeSplitter()


def _flexure(P, xj, zst, yt):
    """SP_NV upright strips (X-Z profile, SPINE_W deep in Y) from the jaw base face (xj)
    to the anchor face (xj - _flex_len()). Both ends root on bottom U-turn blocks; every
    slit has a round closed end (radius SP_GAP / 2). Printed on its side, the profile is
    the layer plane: the strips are upright walls bending in their layers."""
    t, g, N = SP_T, SP_GAP, SP_NV
    zb0 = zst + SP_Z0
    zb1 = zb0 + SP_HC
    zt1 = zb1 + SP_L
    ztop = zt1 + SP_HC
    xa = xj - _flex_len()
    y0, w = yt - SPINE_W / 2.0, SPINE_W
    s = Part.makeBox(xj - xa, w, ztop - zb0, V(xa, y0, zb0))
    for i in range(N + 1):
        x1 = xj - i * (t + g)
        xc = x1 - g / 2.0
        if i % 2 == 0:                       # open at the top, closed (round) at zb1
            cut = Part.makeBox(g, w + 2, ztop + 1 - (zb1 + g / 2.0), V(x1 - g, y0 - 1, zb1 + g / 2.0))
            cut = cut.fuse(Part.makeCylinder(g / 2.0, w + 2, V(xc, y0 - 1, zb1 + g / 2.0), V(0, 1, 0)))
        else:                                # open at the bottom, closed (round) at zt1
            cut = Part.makeBox(g, w + 2, zt1 - g / 2.0 - (zb0 - 1), V(x1 - g, y0 - 1, zb0 - 1))
            cut = cut.fuse(Part.makeCylinder(g / 2.0, w + 2, V(xc, y0 - 1, zt1 - g / 2.0), V(0, 1, 0)))
        s = s.cut(cut)
    return s


def _flex_top(zst):
    return zst + SP_Z0 + 2 * SP_HC + SP_L


def _usb_slot(side, xw0, xw1, yc, w, zb, ztop, yt):
    """Cable slot through the end wall, open at the top: its bottom corners chamfered 2 mm,
    and a SP_RAMP x 45 deg ramp on the wall's inner top edge below it (drop-in lead)."""
    cc = 2.0
    x0, x1 = min(xw0, xw1) - 1.0, max(xw0, xw1) + 1.0
    prof = [(yc - w / 2.0, ztop), (yc - w / 2.0, zb + cc), (yc - w / 2.0 + cc, zb), (yc + w / 2.0 - cc, zb),
            (yc + w / 2.0, zb + cc), (yc + w / 2.0, ztop)]
    cut = _x_prism(prof, x0, x1)
    # the -Y (top-in-print) edge of the slot through the wall: 45 deg, so the back column
    # doesn't hang flat over the pocket in the side print; leaves >= 2 mm of column
    dpt = min(JAW_WALL, (yc - w / 2.0) - (yt - SPINE_W / 2.0) - 2.0)
    if dpt > 0.5:
        ye = yc - w / 2.0
        vs = [V(xw0, ye + 0.01, zb), V(xw0 + side * dpt, ye - dpt, zb), V(xw1 + side * 1.0, ye - dpt, zb),
              V(xw1 + side * 1.0, ye + 0.01, zb)]
        cut = cut.fuse(Part.Face(Part.makePolygon(vs + [vs[0]])).extrude(V(0, 0, ztop - zb)))
    r = SP_RAMP
    cut = cut.fuse(_y_prism([(xw0, zb - r), (xw0 + side * r, zb + 0.01), (xw0 - side * 1.0, zb + 1.0)],
                            yc - w / 2.0, yc + w / 2.0))
    return cut


def _spring_common(P, s, xw0, xw1, zst, zt, ph_len, yt, slot):
    """Base, thumb wing, flexure, anchor, slot: shared by the bare/cased and universal spring jaws.
    slot = (yc, w, zb) of the USB-C slot."""
    ph = dict(_frame(P)[5], L=ph_len)
    _, _, xj, xa, xa1 = _x_spring(P, ph)
    y0, y1 = yt - SPINE_W / 2.0, yt + SPINE_W / 2.0
    s = s.fuse(Part.makeBox(xw0 - xj, SPINE_W, BASE_H, V(xj, y0, zst)))
    s = s.fuse(_tongue(P, xj, xw0, zst, yt))
    s = s.fuse(_root_chamfer(-1, xw1, zst, y0, y1))
    # thumb wing: the +Y side of the wall top only (prints on the bed); the plug passes the notch
    yc, w, zb = slot
    yn = max(yt + TAB_NOTCH / 2.0, yc + w / 2.0)
    if y1 - yn > 1.5:
        s = s.fuse(Part.makeBox(TAB_L + 0.01, y1 - yn, TAB_H, V(xw1 - TAB_L, yn, zt - TAB_H)))
        s = s.fuse(_y_prism([(xw1 + 0.01, zt - TAB_H - C_ROOT), (xw1 + 0.01, zt - TAB_H + 0.01),
                             (xw1 - C_ROOT, zt - TAB_H + 0.01)], yn, y1))
    s = s.fuse(_flexure(P, xj, zst, yt))
    s = s.fuse(Part.makeBox(ANCHOR_L, SPINE_W, BASE_H, V(xa1, y0, zst)))
    s = s.fuse(_tongue(P, xa1, xa, zst, yt))
    s = s.cut(_m4(P, (xa + xa1) / 2.0, yt, zst))
    s = s.cut(_usb_slot(-1, xw0, xw1, yc, w, zb, zt + 1.0, yt))
    return s


def cradle_jaw_spring(P):
    """Spring jaw, USB-C end (-X): jaw + printed flexure + anchor, one piece.
    Drawn free (as printed) at the phone's end; the anchor is clamped SP_PRELOAD closer."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    s, xw0, xw1, zst, zt = _u_jaw(P, -1, wide_back=True, lead_wall=0.0)
    # USB-C cable slot in the end wall: phone-thick, open at the top so the cable drops in
    zu = zp + ph["usb_c"]
    s = _spring_common(P, s, xw0, xw1, zst, zt, ph["L"], yt, (yt, ph["T"] + 2 * C, zu - 7.0))
    return s.removeSplitter()


# ---- universal jaws ---------------------------------------------------------

def _uni_yb(P):
    """The phone's back face plane with the universal jaws (the back lips' inner face + C)."""
    yt = cam.tilt_axis(P)[0]
    return yt - UNI_T[1] / 2.0


def _leaf_geo(P, zp):
    """(y_L outer face, y_tip contact, z_c contact line, z_top) of the leaf."""
    yt = cam.tilt_axis(P)[0]
    yb = _uni_yb(P)
    yL = yt + SPINE_W / 2.0
    y_tip = yb + UNI_T[0] - LEAF_PRE                 # contact face, drawn free
    zc = zp + UNI_W[0] - LEAF_TOP_OFF
    yfo = yb + UNI_T[1] + C + 0.5                     # flare: the thickest phone's edge lands on it
    return yL, y_tip, zc, yfo, zc + (yfo - y_tip)


def _leaf(P, side, xw0, zp):
    """Sprung front leaf: a flat plate on the jaw's +Y face, rooted in the ledge, LEAF_GAP
    clear of the end wall, with a contact bump + 45 deg flare (lead-in) at the top.
    Drawn free (no phone)."""
    yL, y_tip, zc, yfo, z_top = _leaf_geo(P, zp)
    yLi = yL - LEAF_T
    zr = zp - LEDGE
    pts = [(yL, zr), (yL, z_top), (yfo, z_top), (y_tip, zc), (y_tip, zc - LEAF_BUMP), (yLi, zc - LEAF_BUMP), (yLi, zr)]
    xa = xw0 - side * LEAF_GAP
    xb = xa - side * LEAF_W
    return _x_prism(pts, min(xa, xb), max(xa, xb))


def leaf_strain(P):
    """Leaf (cantilever from the ledge top to the contact line): peak strain (%) and stress
    (MPa) at the thickest phone, force (N) at the thinnest and the thickest. E 2000 MPa."""
    E = 2000.0
    h = UNI_W[0] - LEAF_TOP_OFF
    d1 = UNI_T[1] - UNI_T[0] + LEAF_PRE
    I = LEAF_W * LEAF_T ** 3 / 12.0
    eps = 1.5 * LEAF_T * d1 / h ** 2
    return 100 * eps, E * eps, 3 * E * I / h ** 3 * LEAF_PRE, 3 * E * I / h ** 3 * d1


def _u_jaw_uni(P, side, L, wide_back=False, lead_wall=LEAD_WALL):
    """Universal U-jaw at the end of a phone of length L (drawn for P.phone's length):
    end wall, fixed back lip (the reference), sprung front leaf, corner ledge."""
    yt, zc, zs, zp, _, ph = _frame(P)
    yb = _uni_yb(P)
    xe = side * L / 2.0
    zt = zp + UNI_W[0] * JAW_COVER
    xw0 = xe + side * C
    xw1 = xw0 + side * JAW_WALL
    zst = zp - LEDGE
    y0 = yb - C - LIP_T                                # back lip outer face
    yB = min(y0, yt - SPINE_W / 2.0) if wide_back else y0
    yF = yt + SPINE_W / 2.0                            # front of the wall = the leaf's outer face
    s = Part.makeBox(JAW_WALL, yF - yB, zt - zst, V(min(xw0, xw1), yB, zst))
    xl0 = xw0 - side * LIP_BACK
    s = s.fuse(Part.makeBox(abs(xw0 - xl0) + 0.01, yb - C - yB, zt - zp, V(min(xl0, xw0), yB, zp)))   # back lip
    xl_in = xw0 - side * (LEAF_GAP + LEAF_W)
    s = s.fuse(Part.makeBox(abs(xw0 - xl_in) + 0.01, yF - yB, LEDGE - 0.01, V(min(xl_in, xw0), yB, zst)))
    s = s.fuse(_leaf(P, side, xw0, zp))
    lips = [(min(xl0, xw0) - 0.01, max(xl0, xw0) + 0.01, yb - C, 1)]
    s = s.fuse(_corner_fill(side, xw0, yb - C, 1, zp, zt - LEAD_LIP))
    s = _lead_ins(s, P, side, xw0, zt, None, None, lips, (yb - C, yF + 0.01), lead_wall)
    return s, xw0, xw1, zst, zt


def _uni_L(P):
    return min(max(phone(P)["L"], UNI_L[0]), UNI_L[1])


def cradle_jaw_uni(P):
    """Universal fixed jaw (+X): any phone 7-12 thick. 2x M3 inserts in the base's -Y
    face carry the universal polariser arm (parts/polariser.py)."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    s, xw0, xw1, zst, zt = _u_jaw_uni(P, +1, _uni_L(P))
    xb1 = xw1 + JAW_BASE_L
    s = s.fuse(Part.makeBox(xb1 - xw0, SPINE_W, BASE_H, V(xw0, yt - SPINE_W / 2.0, zst)))
    s = s.fuse(_tongue(P, xw0, xb1, zst, yt))
    y0 = _uni_yb(P) - C - LIP_T
    s = s.fuse(_root_chamfer(+1, xw1, zst, y0, yt + SPINE_W / 2.0))
    zb = zst + BASE_H
    cb = min(2.5, y0 - (yt - SPINE_W / 2.0) - 0.5)
    if cb > 0.5:
        s = s.fuse(_x_prism([(y0 + 0.01, zb - 0.01), (y0 - cb, zb - 0.01), (y0 + 0.01, zb + cb)], xw0, xw1))
    # back lip relief: corner camera islands (lens 8 mm from the end) sit over the lip's
    # upper part, so above zp + 18 it is only 1 mm deep
    ybk = _uni_yb(P) - C
    s = s.cut(Part.makeBox(LIP_BACK - 1.0, ybk - y0 + 1.0, zt - (zp + 18.0) + 1.0,
                           V(xw0 - LIP_BACK - 0.01, y0 - 1.0, zp + 18.0)))
    s = s.cut(_m4(P, xw1 + JAW_BASE_L / 2.0, yt, zst))
    for x in UNI_ARM_X:
        s = B.cut_checked(s, Part.makeCylinder(P.insert_d / 2.0, P.insert_l,
                                               V(xw1 + x, yt - SPINE_W / 2.0 - 0.01, zst + UNI_ARM_Z), V(0, 1, 0)),
                          "cradle_jaw_uni insert")
    return s.removeSplitter()


def uni_arm_mount(P):
    """Where the polariser arm bolts on (cradle frame): [(x, y, z) of each insert mouth], axis +Y."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    xw1 = _uni_L(P) / 2.0 + C + JAW_WALL
    return [(xw1 + x, yt - SPINE_W / 2.0, zp - LEDGE + UNI_ARM_Z) for x in UNI_ARM_X]


def cradle_jaw_spring_uni(P):
    """Universal spring jaw (-X): the same flexure + anchor as cradle_jaw_spring; the end
    wall has a tall open slot so a USB-C plug fits wherever the phone has it."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    L = _uni_L(P)
    s, xw0, xw1, zst, zt = _u_jaw_uni(P, -1, L, wide_back=True, lead_wall=0.0)
    ybu = _uni_yb(P)
    zu0 = zp + 14.0                                    # USB-C sits mid-edge: 32-40 up on 64-80 phones
    s = _spring_common(P, s, xw0, xw1, zst, zt, L, yt, (ybu + UNI_T[1] / 2.0, UNI_T[1] + 2 * C, zu0))
    return s.removeSplitter()


def flexure_rate(P=None):
    """Spring jaw flexure, PETG E 2000 MPa, strips as guided beams in series:
    rate (N/mm), force + stress at the preload, travel to the hard stop (the slits'
    open ends close by 2 * D / N), force + stress at the stop (= the most it can see)."""
    E = 2000.0
    t, h, l, N = SP_T, SPINE_W, SP_L, SP_NV
    k = E * h * t ** 3 / (N * l ** 3)
    sig = lambda D: 3 * E * t * (D / N) / l ** 2
    D_stop = N * SP_GAP / 2.0
    return dict(k=k, F_pre=k * SP_PRELOAD, s_pre=sig(SP_PRELOAD), D_stop=D_stop,
                F_stop=k * D_stop, s_stop=sig(D_stop), top_above_phone_edge=SP_Z0 + 2 * SP_HC + SP_L - LEDGE)


def _lens(P):
    yt, zc, zs, zp, yb, ph = _frame(P)
    # seen from the back the Pixel's lenses are near its left edge = the buttons
    # edge: turned so that edge is down, the top is at +X
    # buttons_edge "up" (phones.json): the lens edge is at the top, clear of the jaws
    z = zp + ph["W"] - ph["lens_left"] if ph["buttons_up"] else zp + ph["lens_left"]
    return ph["L"] / 2.0 - ph["lens_top"], z


def _clip_y(P):
    yt, zc, zs, zp, yb, ph = _frame(P)
    y_in = yb - ph["proud"] - CLIP_STAND
    return y_in - CLIP_ARM_T, y_in


ROT_CLIP = (0, 1, 0, 90)               # pol_clip prints on its +X end: the end stop is the bed face
CLIP_ROOF = 1.0                        # ring bores: 45 deg roof cut flat this far above the circle
CLIP_STOP = 4.0                        # X end stop on the phone's +X end face
CLIP_STOP_DROP = 12.0                  # ... reaching this far below the top edge
CLIP_C = 1.5                           # inside chamfers of the C (phone edge radius 2.5)


def pol_clip(P):
    """Hooks over the phone's top long edge; its arm hangs over the camera bar
    and carries the rotating film disc on the main lens. An end stop on the phone's
    +X end face sets it along X (the same datum as the jaws: lens_from_top)."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    xl, zl = _lens(P)
    y_out, y_in = _clip_y(P)
    yf = yb + ph["T"]
    ze = zp + ph["W"]                               # top edge
    hw = CLIP_W / 2.0 + 1.0                         # 1 mm more than the ring needs: wall over the bore roof
    xpe = ph["L"] / 2.0 + 0.1                       # phone's +X end face (+0.1)
    x0, x1 = xl - hw, max(xl + hw, xpe + CLIP_STOP)
    W = x1 - x0
    s = Part.makeBox(W, y_in - y_out, ze + CLIP_BRIDGE_T - zl, V(x0, y_out, zl))
    s = s.fuse(_ycyl(2 * hw, y_out, y_in, xl, zl))                 # round end round the housing
    s = s.fuse(Part.makeBox(W, yf + CLIP_FRONT_T - y_out, CLIP_BRIDGE_T, V(x0, y_out, ze)))
    g = CLIP_GRIP / 2.0
    s = s.fuse(Part.makeBox(W, CLIP_FRONT_T + g, CLIP_FRONT_DROP + 0.01, V(x0, yf - g, ze - CLIP_FRONT_DROP)))
    pad_y0 = yb - ph["proud"] + g                                  # pad presses on the bar / case back
    s = s.fuse(Part.makeBox(W, pad_y0 - y_in + 0.01, 6.0, V(x0, y_in - 0.01, ze - 6.0)))
    # end stop: over the phone's +X end face, from the arm to 2 mm onto the phone's back
    zst = max(ze - CLIP_STOP_DROP, zl - hw + 2.0)
    s = s.fuse(Part.makeBox(x1 - xpe, yb + 2.0 - y_out, ze + CLIP_BRIDGE_T - zst, V(xpe, y_out, zst)))
    # inside corners of the C: pad / bridge and front drop / bridge
    c = CLIP_C
    s = s.fuse(_x_prism([(pad_y0 - 0.01, ze + 0.01), (pad_y0 + c, ze + 0.01), (pad_y0 - 0.01, ze - c)], x0, x1))
    s = s.fuse(_x_prism([(yf - g + 0.01, ze + 0.01), (yf - g - c, ze + 0.01), (yf - g + 0.01, ze - c)], x0, x1))
    # angle index: a finger just outside the ring's flange at the top, pointing at its scale,
    # on a tab (45 deg flanks) when the arm's top is below it (lens near the top edge)
    r0 = (RING_OD + 6.0) / 2.0 + 0.5
    z_f = zl + r0 + 3.3
    z_arm = ze + CLIP_BRIDGE_T
    if z_f > z_arm - 0.5:
        hg = z_f - z_arm + 0.5
        s = s.fuse(_y_prism([(xl - 3.0 - hg, z_arm - 0.5), (xl + 3.0 + hg, z_arm - 0.5), (xl + 3.0, z_f), (xl - 3.0, z_f)],
                            y_out, y_in))
    yf0 = y_out - RING_FL + 0.2
    fin = Part.makeBox(2.0, y_out - yf0 + 0.5, 2.5, V(xl - 1.0, yf0, zl + r0 + 0.8))
    tip = Part.makePolygon([V(xl - 1.0, yf0, zl + r0 + 0.8), V(xl + 1.0, yf0, zl + r0 + 0.8),
                            V(xl, yf0, zl + r0), V(xl - 1.0, yf0, zl + r0 + 0.8)])
    tip = Part.Face(tip).extrude(V(0, y_out - yf0 + 0.5, 0))
    s = s.fuse(fin.fuse(tip))
    # ring bore + the retainer flange's relief behind the arm: horizontal in print, so
    # truncated teardrops (45 deg roof, flat CLIP_ROOF above the circle)
    up = B.up_for(ROT_CLIP)
    for d, ya, yb_ in ((RING_OD + P.tol_slide, y_out - 1, y_in + 1), (RING_OD + 3.0 + 1.0, y_in - 0.01, pad_y0 + 1.0)):
        r = d / 2.0
        s = s.cut(B.teardrop(d, yb_ - ya, V(xl, ya, zl), V(0, 1, 0), up, flat=(r + CLIP_ROOF) / r))
    return s.removeSplitter()


def _ycyl(d, y0, y1, x, z):
    return Part.makeCylinder(d / 2.0, y1 - y0, V(x, y0, z), V(0, 1, 0))


def pol_ring(P):
    """Turns in the clip: knurled flange on the object side, the film disc sits
    on a seat inside, the retainer presses in from the phone side."""
    xl, zl = _lens(P)
    y_out, y_in = _clip_y(P)
    s = _ycyl(RING_OD, y_out - 0.01, y_in + 0.2, xl, zl)
    s = s.fuse(_ycyl(RING_OD + 6.0, y_out - RING_FL, y_out, xl, zl))
    r = (RING_OD + 6.0) / 2.0
    for i in range(18):
        a = 2 * math.pi * i / 18
        s = s.cut(_ycyl(2.4, y_out - RING_FL - 1, y_out + 0.01, xl + r * math.cos(a), zl + r * math.sin(a)))
    s = s.cut(_ycyl(APERTURE, y_out - RING_FL - 1, y_in + 1, xl, zl))
    s = s.cut(_ycyl(FILM_D + 0.4, y_out - RING_FL + 1.2, y_in + 1, xl, zl))      # film seat + retainer bore
    # angle scale on the flange's front face (prints on the bed): 15 deg ticks (0.8 wide, 0.4 deep),
    # longer every 45, longest at 0 / 180 (the film's axis; the 0 tick is the ring's index mark);
    # read against the clip's index finger at the top
    yfr = y_out - RING_FL - 0.01
    for i in range(24):
        a = math.radians(90 + 15 * i)
        r1 = APERTURE / 2.0 + 1.0 + (0.0 if i % 12 == 0 else (1.5 if i % 3 == 0 else 2.7))
        r2 = (RING_OD + 6.0) / 2.0 - 2.0            # inside the knurl scallops (they reach r - 1.2)
        t = Part.makeBox(r2 - r1, 0.41, 0.8, V(r1, yfr, -0.4))
        t.rotate(V(0, 0, 0), V(0, -1, 0), math.degrees(a))
        t.translate(V(xl, 0, zl))
        s = s.cut(t)
    # 0.5 mm lead-in on the film pocket's mouth (film + retainer go in there; top face in print)
    ym = y_in + 0.2
    rb = (FILM_D + 0.4) / 2.0
    s = s.cut(Part.makeCone(rb, rb + 0.5 + 0.3, 0.8, V(xl, ym - 0.5, zl), V(0, 1, 0)))
    return s.removeSplitter()


RET_FL = 1.0          # retainer flange (was 0.8): 0.3 mm left to the camera bar behind the clip


def pol_retainer(P):
    xl, zl = _lens(P)
    y_out, y_in = _clip_y(P)
    y_film = y_out - RING_FL + 1.2 + 0.3                       # film 0.2-0.3 on the seat
    rp = (FILM_D + 0.4 + P.tol_press) / 2.0
    s = _ycyl(2 * rp, y_film, y_in + 0.2, xl, zl)
    # 0.5 mm lead-in on the end that presses into the ring (top face in print)
    s = s.cut(_ycyl(2 * rp + 2, y_film - 0.01, y_film + 0.5, xl, zl).cut(
        Part.makeCone(rp - 0.5, rp + 0.01, 0.51, V(xl, y_film - 0.01, zl), V(0, 1, 0))))
    s = s.fuse(_ycyl(RING_OD + 3.0, y_in + 0.2, y_in + 0.2 + RET_FL, xl, zl))     # flange keeps the ring in
    s = s.cut(_ycyl(APERTURE + 2.0, y_film - 1, y_in + 2, xl, zl))
    return s.removeSplitter()


PARTS = {
    "cradle_spine": (cradle_spine, "PETG", "top face (jaw seat) down, dovetail up", (1, 0, 0, 180)),
    "cradle_jaw": (cradle_jaw, "PETG", "on its side, front (+Y) face down: base, wall and front lip on the bed", ROT_SIDE),
    "cradle_jaw_spring": (cradle_jaw_spring, "PETG", "on its side, front (+Y) face down: the flexure strips are upright walls, bending in their layers", ROT_SIDE),
    "pol_clip": (pol_clip, "PETG (black)", "on its +X end (the end stop on the bed): the C profile in the layers", ROT_CLIP),
    "pol_ring": (pol_ring, "PETG (black)", "flange down", (1, 0, 0, 90)),
    "pol_retainer": (pol_retainer, "PETG (black)", "flange down", (1, 0, 0, -90)),
    # the same for the second phone (phone_alt: the cased 8a); ring + retainer are the same parts
    "cradle_jaw_cased": (lambda P: cradle_jaw(_alt(P)), "PETG", "on its side, front face down (cased phone)", ROT_SIDE),
    "cradle_jaw_spring_cased": (lambda P: cradle_jaw_spring(_alt(P)), "PETG", "on its side, front face down (cased phone)", ROT_SIDE),
    "pol_clip_cased": (lambda P: pol_clip(_alt(P)), "PETG (black)", "on its +X end (cased phone)", ROT_CLIP),
    # any phone 140-170 x 64-80 x 7-12 (alongside the per-phone jaws; same spine)
    "cradle_jaw_uni": (cradle_jaw_uni, "PETG", "on its side, front face down: the leaf lies on the bed, bending in its layers", ROT_SIDE),
    "cradle_jaw_spring_uni": (cradle_jaw_spring_uni, "PETG", "on its side, front face down: leaf on the bed, strips upright", ROT_SIDE),
}
ALT = [k for k in PARTS if k.endswith("_cased") or k.endswith("_uni")]


def vitamins(P):
    """The phone (P.phone: the bare 8a by default), close enough to judge
    clearances: rounded body, camera bar with the two lenses and flash, buttons."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    L, W, T = ph["L"], ph["W"], ph["T"]
    body = Part.makeBox(L, T, W, V(-L / 2.0, yb, zp))
    try:
        body = body.makeFillet(ph["corner_r"], [e for e in body.Edges if abs(e.BoundBox.YLength - T) < 1e-6])
        body = body.makeFillet(2.5, body.Edges)
    except Exception:
        pass
    bt, bb = ph["bar_top"], ph["bar_bottom"]
    bar = Part.makeBox(bb - bt, ph["proud"] + 0.5, W - 4.0, V(L / 2.0 - bb, yb - ph["proud"], zp + 2.0))
    try:
        bar = bar.makeFillet((bb - bt) / 2.0 - 0.2, [e for e in bar.Edges if abs(e.BoundBox.YLength - (ph["proud"] + 0.5)) < 1e-6])
    except Exception:
        pass
    xl, zl = _lens(P)
    sgn = -1.0 if ph["buttons_up"] else 1.0                # ultrawide + flash are further from the lens edge
    for dz, d in ((0.0, 10.0), (ph["uw_offset"], 9.0), (ph["flash_offset"], 4.0)):
        bar = bar.cut(_ycyl(d, yb - ph["proud"] - 1, yb - ph["proud"] + 0.6, xl, zl + sgn * dz))
    out = body.fuse(bar)
    if ph["btn_from"] is not None:
        zb = zp + W if ph["buttons_up"] else zp - 0.8
        out = out.fuse(Part.makeBox(ph["btn_to"] - ph["btn_from"], min(6.0, T - 2), 0.8,
                                    V(L / 2.0 - ph["btn_to"], yt - min(6.0, T - 2) / 2.0, zb)))
    return {"phone": out}


# the clip grips the phone by design; ring and retainer are pressed together
# the *_cased parts are alternatives for the other phone: not checked against this one
CLASH_SKIP = [("pol_ring", "pol_retainer"), ("pol_clip", "vit_phone")] + \
    [(a, b) for a in ALT for b in list(PARTS) + ["vit_phone"] if a != b]


# edge finishing (lib/soften.py): lighter rounds on the sliding and dovetail parts;
# the flexure strips keep their sharp edges (rounding them would change the spring)
def _flex_keep(P, L=None):
    yt, zc, zs, zp, yb, ph = _frame(P)
    if L is not None:
        ph = dict(ph, L=L)
    _, _, xj, xa, _ = _x_spring(P, ph)
    zst = zp - LEDGE
    return [Part.makeBox(xj - xa + 1.0, SPINE_W + 2, _flex_top(zst) - zst + 1.0, V(xa - 0.5, yt - SPINE_W / 2.0 - 1, zst - 0.5))]


# cradle_spine: no r_top (printed top face down, its "top" is the dovetail's bottom face:
# a round there eats the gripped bevel flank)
SOFTEN = {"cradle_spine": {"r_v": 1.0, "r_top": 0.0}, "cradle_jaw": {"r_v": 1.0},
          "cradle_jaw_spring": {"r_v": 1.0, "protect": _flex_keep},
          "pol_ring": {"r_v": 1.0, "r_top": 0.6},          # knurls: big radii distort it
          "cradle_jaw_cased": {"r_v": 1.0},
          "cradle_jaw_spring_cased": {"r_v": 1.0, "protect": lambda P: _flex_keep(_alt(P))},
          "cradle_jaw_uni": {"r_v": 1.0},
          "cradle_jaw_spring_uni": {"r_v": 1.0, "protect": lambda P: _flex_keep(P, _uni_L(P))}}
