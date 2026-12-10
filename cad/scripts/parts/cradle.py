"""Phone cradle for the camera post (v2, 8 Dec): drop-in with a printed spring.

A spine with an Arca dovetail plate underneath carries two U-shaped end jaws
that hold the phone's short edges:
  cradle_jaw         fixed (camera end, +X): M4 + knob_m4 into a nut in the spine's
                     T-channel; slide it to suit the phone, then leave it
  cradle_jaw_spring  one PETG piece: jaw + zigzag flexure + anchor block. The anchor
                     is clamped once (M4 + knob); the flexure presses the jaw onto
                     the phone. Pull the thumb tab, drop the phone in, let go.
  cradle_portrait    second dovetail plate on the spine's +X end (2x M3 into
                     inserts): clamp that one instead and the cradle stands upright
                     (portrait, fixed jaw at the bottom)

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

# spring jaw
SP_BASE = 6.0                        # jaw base beyond the wall, before the flexure
SP_NV = 8                            # flexure: vertical strips across the spine
SP_PITCH = 4.0                       # strip to strip
SP_T = 1.8                           # strip thickness (4 lines of 0.45)
SP_H = 5.6                           # strip height
SP_PRELOAD = 3.0                     # mm the flexure is squeezed with the phone in
ANCHOR_L = 20.0
SPINE_SPARE = 12.0                   # anchor adjustment beyond the drawn position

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
LEAF_T, LEAF_W = 2.0, 8.0            # front leaf: thickness (Y), width over the screen (X)
LEAF_PRE = 1.0                       # leaf presses this much on the thinnest phone
LEAF_FLARE = 5.0                     # top of the leaf flares out: lead-in for the phone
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
    xa = xj - (SP_NV + 1) * SP_PITCH / 2.0            # anchor inner face
    return xw0, xw1, xj, xa, xa - ANCHOR_L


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
    stack = JAW_WALL + SP_BASE + (SP_NV + 1) * SP_PITCH / 2.0 + ANCHOR_L     # spring jaw to anchor end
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
    s = s.cut(cyl(6.6, P.arca_t + 1, xm, yt, zc - 0.5))            # 1/4"-20 clearance in the dovetail
    # lens centre mark: a V notch across the spine's top (+Y/-Y faces) at the dovetail centre
    for yy in (yt - SPINE_W / 2.0, yt + SPINE_W / 2.0):
        n = Part.makeBox(1.0, 1.2, SPINE_H - 1.0, V(xm - 0.5, yy - 0.6, zs + 0.5))
        s = s.cut(n)
    for y in _portrait_screw_y(yt):                                 # portrait plate inserts in the +X end
        s = s.cut(Part.makeCylinder(P.insert_d / 2.0, P.insert_l, V(x_hi + 0.01, y, zs + 4.0), V(-1, 0, 0)))
    return s.removeSplitter()


def _portrait_screw_y(yt):
    return (yt - 6.5, yt + 6.5)


def cradle_portrait(P):
    """Second dovetail on the spine's +X end. Turn the cradle 90 deg (+X end
    down) and clamp this: portrait, phone standing in the fixed jaw."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    x_hi = _spine_x(P, ph)[1]
    hw, bev, t = P.arca_w / 2.0, P.arca_bev, P.arca_t
    L = 40.0
    zm = zs + SPINE_H / 2.0                       # plate centred on the spine's height
    # section in the XZ plane: width along Z, depth along +X, extruded along Y
    h2 = hw - bev
    sec = [(0, -hw), (0, hw), (bev, h2), (t, h2), (t, -h2), (bev, -h2)]
    xb = x_hi + 4.0                               # 4 mm web, then the plate
    vs = [V(xb + t - a, yt - L / 2.0, zm + b) for a, b in sec]
    vs.append(vs[0])
    s = Part.Face(Part.makePolygon(vs)).extrude(V(0, L, 0))
    s = s.fuse(Part.makeBox(4.0 + 0.01, SPINE_W, SPINE_H, V(x_hi, yt - SPINE_W / 2.0, zs)))
    for y in _portrait_screw_y(yt):
        s = s.cut(Part.makeCylinder(P.m3_clear / 2.0, 4.0 + t + 2, V(x_hi - 1, y, zs + 4.0), V(1, 0, 0)))
        s = s.cut(Part.makeCylinder(3.2, t + 1, V(xb + t + 0.01, y, zs + 4.0), V(-1, 0, 0)))   # head recess
    s = s.cut(Part.makeCylinder(3.3, t + 2, V(xb - 1, yt, zm), V(1, 0, 0)))                  # 1/4"-20 clearance
    return s.removeSplitter()


def _u_jaw(P, side):
    """U-channel jaw on the phone's end: wall, front/back lips, corner ledge.
    Returns (solid, xw0, xw1, zst, zt)."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    xe = side * ph["L"] / 2.0
    t_in = ph["T"] + 2 * C
    y0 = yt - t_in / 2.0 - LIP_T
    y1 = yt + t_in / 2.0 + LIP_T
    zt = zp + ph["W"] * JAW_COVER
    xw0 = xe + side * C
    xw1 = xw0 + side * JAW_WALL
    zst = zp - LEDGE
    s = Part.makeBox(JAW_WALL, y1 - y0, zt - zst, V(min(xw0, xw1), y0, zst))
    for (ya, yb_), lip in (((yt + t_in / 2.0, y1), LIP_FRONT), ((y0, yt - t_in / 2.0), LIP_BACK)):
        xl0 = xw0 - side * lip
        s = s.fuse(Part.makeBox(abs(xw0 - xl0) + 0.01, yb_ - ya, zt - zp, V(min(xl0, xw0), ya, zp)))
    xl_in = xe - side * LIP_FRONT
    s = s.fuse(Part.makeBox(abs(xw0 - xl_in) + 0.01, y1 - y0, LEDGE - 0.01, V(min(xl_in, xw0), y0, zst)))
    return s, xw0, xw1, zst, zt


def _tongue(P, x0, x1, zst, yt):
    w = P.m4_clear - 0.2
    return Part.makeBox(abs(x1 - x0), w, 2.5, V(min(x0, x1), yt - w / 2.0, zst - 2.5))


def cradle_jaw(P):
    """Fixed jaw, camera end (+X)."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    s, xw0, xw1, zst, zt = _u_jaw(P, +1)
    xb1 = xw1 + JAW_BASE_L
    s = s.fuse(Part.makeBox(xb1 - xw0, SPINE_W, 6.0 + LEDGE, V(xw0, yt - SPINE_W / 2.0, zst)))
    s = s.fuse(Part.makeBox(JAW_WALL, SPINE_W, 6.0 + LEDGE, V(xw0, yt - SPINE_W / 2.0, zst)))   # spine-wide at the base only
    s = s.fuse(_tongue(P, xw0, xb1, zst, yt))
    s = s.cut(cyl(P.m4_clear, 20.0, xw1 + JAW_BASE_L / 2.0, yt, zst - 5))
    return s.removeSplitter()


def _flexure(P, xj, xa, zst, yt):
    """Zigzag of SP_NV strips across the spine joining the jaw base (xj) to the anchor (xa)."""
    a = SPINE_W / 2.0 - SP_T / 2.0
    pts = [V(xj + 0.5, yt + a, 0)]
    y = a
    for k in range(1, SP_NV + 1):
        x = xj - k * SP_PITCH / 2.0
        pts.append(V(x, yt + y, 0))
        y = -y
        pts.append(V(x, yt + y, 0))
    pts.append(V(xa - 0.5, yt + y, 0))
    w = Part.makePolygon(pts)
    band = w.makeOffset2D(SP_T / 2.0, 0, False, False, False)
    f = Part.Face(band)
    sol = f.extrude(V(0, 0, SP_H))
    sol.translate(V(0, 0, zst + 0.4))
    return sol


def cradle_jaw_spring(P):
    """Spring jaw, USB-C end (-X): jaw + printed flexure + anchor, one piece.
    Drawn with the phone in (flexure squeezed SP_PRELOAD from free)."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    s, xw0, xw1, zst, zt = _u_jaw(P, -1)
    _, _, xj, xa, xa1 = _x_spring(P, ph)
    hb = 6.0 + LEDGE
    s = s.fuse(Part.makeBox(xw0 - xj, SPINE_W, hb, V(xj, yt - SPINE_W / 2.0, zst)))
    s = s.fuse(Part.makeBox(JAW_WALL, SPINE_W, 6.0 + LEDGE, V(xw1, yt - SPINE_W / 2.0, zst)))   # spine-wide at the base only
    s = s.fuse(_tongue(P, xj, xw0, zst, yt))
    # thumb tab at the top of the wall, reaching out over the flexure
    s = s.fuse(Part.makeBox(12.0 + 1.0, SPINE_W, 6.0, V(xw1 - 12.0, yt - SPINE_W / 2.0, zt - 6.0)))
    s = s.fuse(_flexure(P, xj, xa, zst, yt))
    # anchor block: M4 + knob into the channel nut sets it for the phone
    s = s.fuse(Part.makeBox(ANCHOR_L, SPINE_W, hb, V(xa1, yt - SPINE_W / 2.0, zst)))
    s = s.fuse(_tongue(P, xa1, xa, zst, yt))
    s = s.cut(cyl(P.m4_clear, 20.0, (xa + xa1) / 2.0, yt, zst - 5))
    # USB-C cable slot in the end wall: phone-thick, open at the top so the cable
    # drops in; the front/back walls + lips either side stay (and hold the thumb tab)
    zu = zp + ph["usb_c"]
    sw = ph["T"] + 2 * C
    s = s.cut(Part.makeBox(JAW_WALL + 2, sw, zt - zu + 7.0 + 1.0, V(xw1 - 1, yt - sw / 2.0, zu - 7.0)))
    return s.removeSplitter()


# ---- universal jaws ---------------------------------------------------------

def _uni_yb(P):
    """The phone's back face plane with the universal jaws (the back lips' inner face + C)."""
    yt = cam.tilt_axis(P)[0]
    return yt - UNI_T[1] / 2.0


def _leaf(P, side, xw0, zp, zt):
    """Sprung front leaf: rooted in the jaw's ledge, leaning in to press LEAF_PRE on the
    thinnest phone, its top flaring out as a lead-in. Drawn free (no phone)."""
    yb = _uni_yb(P)
    y_root = yb + UNI_T[1] + C                       # inner face at the root: clear of the thickest
    y_tip = yb + UNI_T[0] - LEAF_PRE                 # inner face at the contact line
    zc = zt - LEAF_FLARE                             # contact line
    zr = zp - LEDGE
    pts = [(y_root, zr), (y_root + LEAF_T, zr), (y_tip + LEAF_T, zc), (y_tip + LEAF_T + 2.0, zt),
           (y_tip + 2.0, zt), (y_tip, zc)]
    x0 = xw0 - side * LEAF_W
    vs = [V(min(x0, xw0), y, z) for y, z in pts]
    vs.append(vs[0])
    return Part.Face(Part.makePolygon(vs)).extrude(V(LEAF_W + 0.01, 0, 0)), y_root


def leaf_strain(P):
    """Peak strain (%) and force (N) of the leaf at the thickest phone."""
    E = 2000.0
    h = UNI_W[0] * JAW_COVER - LEAF_FLARE + LEDGE
    d = UNI_T[1] - UNI_T[0] + LEAF_PRE
    I = LEAF_W * LEAF_T ** 3 / 12.0
    return 100 * 1.5 * LEAF_T * d / h ** 2, 3 * E * I / h ** 3 * d


def _u_jaw_uni(P, side, L):
    """Universal U-jaw at the end of a phone of length L (drawn for P.phone's length):
    end wall, fixed back lip (the reference), sprung front leaf, corner ledge."""
    yt, zc, zs, zp, _, ph = _frame(P)
    yb = _uni_yb(P)
    xe = side * L / 2.0
    zt = zp + UNI_W[0] * JAW_COVER
    xw0 = xe + side * C
    xw1 = xw0 + side * JAW_WALL
    zst = zp - LEDGE
    leaf, y_root = _leaf(P, side, xw0, zp, zt)
    y0 = yb - C - LIP_T                                # back lip outer face
    y1 = y_root + LEAF_T                               # front of the wall = the leaf root
    s = Part.makeBox(JAW_WALL, y1 - y0, zt - zst, V(min(xw0, xw1), y0, zst))
    xl0 = xw0 - side * LIP_BACK
    s = s.fuse(Part.makeBox(abs(xw0 - xl0) + 0.01, LIP_T, zt - zp, V(min(xl0, xw0), y0, zp)))   # back lip
    xl_in = xe - side * LEAF_W
    s = s.fuse(Part.makeBox(abs(xw0 - xl_in) + 0.01, y1 - y0, LEDGE - 0.01, V(min(xl_in, xw0), y0, zst)))
    s = s.fuse(leaf)
    return s, xw0, xw1, zst, zt


def _uni_L(P):
    return min(max(phone(P)["L"], UNI_L[0]), UNI_L[1])


def cradle_jaw_uni(P):
    """Universal fixed jaw (+X): any phone 7-12 thick. 2x M3 inserts in the base's -Y
    face carry the universal polariser arm (parts/polariser.py)."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    s, xw0, xw1, zst, zt = _u_jaw_uni(P, +1, _uni_L(P))
    xb1 = xw1 + JAW_BASE_L
    hb = 6.0 + LEDGE
    s = s.fuse(Part.makeBox(xb1 - xw0, SPINE_W, hb, V(xw0, yt - SPINE_W / 2.0, zst)))
    s = s.fuse(_tongue(P, xw0, xb1, zst, yt))
    s = s.cut(cyl(P.m4_clear, 20.0, xw1 + JAW_BASE_L / 2.0, yt, zst - 5))
    for x in UNI_ARM_X:
        s = s.cut(Part.makeCylinder(P.insert_d / 2.0, P.insert_l, V(xw1 + x, yt - SPINE_W / 2.0 - 0.01, zst + UNI_ARM_Z),
                                    V(0, 1, 0)))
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
    s, xw0, xw1, zst, zt = _u_jaw_uni(P, -1, L)
    q = dict(ph, L=L)
    _, _, xj, xa, xa1 = _x_spring(P, q)
    hb = 6.0 + LEDGE
    s = s.fuse(Part.makeBox(xw0 - xj, SPINE_W, hb, V(xj, yt - SPINE_W / 2.0, zst)))
    s = s.fuse(_tongue(P, xj, xw0, zst, yt))
    s = s.fuse(Part.makeBox(12.0 + 1.0, SPINE_W, 6.0, V(xw1 - 12.0, yt - SPINE_W / 2.0, zt - 6.0)))
    s = s.fuse(_flexure(P, xj, xa, zst, yt))
    s = s.fuse(Part.makeBox(ANCHOR_L, SPINE_W, hb, V(xa1, yt - SPINE_W / 2.0, zst)))
    s = s.fuse(_tongue(P, xa1, xa, zst, yt))
    s = s.cut(cyl(P.m4_clear, 20.0, (xa + xa1) / 2.0, yt, zst - 5))
    ybu = _uni_yb(P)
    zu0 = zp + 14.0                                    # USB-C sits mid-edge: 32-40 up on 64-80 phones
    s = s.cut(Part.makeBox(JAW_WALL + 2, UNI_T[1] + 2 * C, zt - zu0 + 1.0, V(xw1 - 1, ybu - C, zu0)))
    return s.removeSplitter()


def flexure_rate(P):
    """Rough spring rate (N/mm) and stress at full pull, PETG E 2000 MPa."""
    E = 2000.0
    l = SPINE_W - SP_T
    I = SP_H * SP_T ** 3 / 12.0
    per = 12 * E * I / l ** 3                     # guided beam, N/mm per strip
    k = per / SP_NV
    pull = SP_PRELOAD + 4.0
    F = k * pull
    sigma = (F * l / 2.0) * (SP_T / 2.0) / I
    return k, F, sigma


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


def pol_clip(P):
    """Hooks over the phone's top long edge; its arm hangs over the camera bar
    and carries the rotating film disc on the main lens."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    xl, zl = _lens(P)
    y_out, y_in = _clip_y(P)
    yf = yb + ph["T"]
    ze = zp + ph["W"]                               # top edge
    x0 = xl - CLIP_W / 2.0
    s = Part.makeBox(CLIP_W, y_in - y_out, ze + CLIP_BRIDGE_T - zl, V(x0, y_out, zl))
    s = s.fuse(_ycyl(CLIP_W, y_out, y_in, xl, zl))                 # round end round the housing
    s = s.fuse(Part.makeBox(CLIP_W, yf + CLIP_FRONT_T - y_out, CLIP_BRIDGE_T, V(x0, y_out, ze)))
    g = CLIP_GRIP / 2.0
    s = s.fuse(Part.makeBox(CLIP_W, CLIP_FRONT_T + g, CLIP_FRONT_DROP + 0.01, V(x0, yf - g, ze - CLIP_FRONT_DROP)))
    pad_y0 = yb - ph["proud"] + g                                  # pad presses on the bar / case back
    s = s.fuse(Part.makeBox(CLIP_W, pad_y0 - y_in + 0.01, 6.0, V(x0, y_in - 0.01, ze - 6.0)))
    s = s.cut(_ycyl(RING_OD + P.tol_slide, y_out - 1, y_in + 1, xl, zl))
    # room for the retainer flange behind the arm (lens near the edge: it reaches the bridge + pad)
    s = s.cut(_ycyl(RING_OD + 3.0 + 1.0, y_in - 0.01, pad_y0 + 1.0, xl, zl))
    # angle index: a finger just outside the ring's flange at the top, pointing at its scale
    r0 = (RING_OD + 6.0) / 2.0 + 0.5
    yf0 = y_out - RING_FL + 0.2
    fin = Part.makeBox(2.0, y_out - yf0 + 0.5, 2.5, V(xl - 1.0, yf0, zl + r0 + 0.8))
    tip = Part.makePolygon([V(xl - 1.0, yf0, zl + r0 + 0.8), V(xl + 1.0, yf0, zl + r0 + 0.8),
                            V(xl, yf0, zl + r0), V(xl - 1.0, yf0, zl + r0 + 0.8)])
    tip = Part.Face(tip).extrude(V(0, y_out - yf0 + 0.5, 0))
    s = s.fuse(fin.fuse(tip))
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
    # angle scale on the flange's front face (prints on the bed): 10 deg ticks, longer every 30,
    # longest at 0 / 180 (the film's axis); read against the clip's index finger at the top
    yfr = y_out - RING_FL - 0.01
    for i in range(36):
        a = math.radians(90 + 10 * i)
        r1 = APERTURE / 2.0 + 1.0 + (0.0 if i % 18 == 0 else (1.5 if i % 3 == 0 else 2.7))
        r2 = (RING_OD + 6.0) / 2.0 - 2.0            # inside the knurl scallops (they reach r - 1.2)
        t = Part.makeBox(r2 - r1, 0.41, 0.8, V(r1, yfr, -0.4))
        t.rotate(V(0, 0, 0), V(0, -1, 0), math.degrees(a))
        t.translate(V(xl, 0, zl))
        s = s.cut(t)
    return s.removeSplitter()


def pol_retainer(P):
    xl, zl = _lens(P)
    y_out, y_in = _clip_y(P)
    y_film = y_out - RING_FL + 1.2 + 0.3                       # film 0.2-0.3 on the seat
    s = _ycyl(FILM_D + 0.4 + P.tol_press, y_film, y_in + 0.2, xl, zl)
    s = s.fuse(_ycyl(RING_OD + 3.0, y_in + 0.2, y_in + 1.0, xl, zl))     # flange keeps the ring in
    s = s.cut(_ycyl(APERTURE + 2.0, y_film - 1, y_in + 2, xl, zl))
    return s.removeSplitter()


PARTS = {
    "cradle_spine": (cradle_spine, "PETG", "on its side (slot sideways), dovetail bevels need no supports", (1, 0, 0, 90)),
    "cradle_jaw": (cradle_jaw, "PETG", "end wall down", (0, 1, 0, -90)),
    "cradle_jaw_spring": (cradle_jaw_spring, "PETG", "on its side (back lip down): flexure strips print as upright walls", (1, 0, 0, -90)),
    "cradle_portrait": (cradle_portrait, "PETG", "plate face down", (0, 1, 0, 90)),
    "pol_clip": (pol_clip, "PETG (black)", "on its side: the C profile on the bed", (0, 1, 0, -90)),
    "pol_ring": (pol_ring, "PETG (black)", "flange down", (1, 0, 0, -90)),
    "pol_retainer": (pol_retainer, "PETG (black)", "flange down", (1, 0, 0, 90)),
    # the same for the second phone (phone_alt: the cased 8a); ring + retainer are the same parts
    "cradle_jaw_cased": (lambda P: cradle_jaw(_alt(P)), "PETG", "end wall down (cased phone)", (0, 1, 0, -90)),
    "cradle_jaw_spring_cased": (lambda P: cradle_jaw_spring(_alt(P)), "PETG", "on its side (cased phone)", (1, 0, 0, -90)),
    "pol_clip_cased": (lambda P: pol_clip(_alt(P)), "PETG (black)", "on its side (cased phone)", (0, 1, 0, -90)),
    # any phone 140-170 x 64-80 x 7-12 (alongside the per-phone jaws; same spine)
    "cradle_jaw_uni": (cradle_jaw_uni, "PETG", "end wall down: the leaf prints flat in its layers", (0, 1, 0, -90)),
    "cradle_jaw_spring_uni": (cradle_jaw_spring_uni, "PETG", "on its side (back lip down)", (1, 0, 0, -90)),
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
def _flex_keep(P):
    yt, zc, zs, zp, yb, ph = _frame(P)
    _, _, xj, xa, _ = _x_spring(P, ph)
    zst = zp - LEDGE
    return [Part.makeBox(xj - xa + 1.0, SPINE_W + 2, SP_H + 2, V(xa - 0.5, yt - SPINE_W / 2.0 - 1, zst - 0.5))]


def _leaf_keep(P, side):
    """The leaf stays sharp (rounding changes its spring)."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    xe = side * _uni_L(P) / 2.0
    x0 = xe - side * (LEAF_W + 1.0)
    return [Part.makeBox(LEAF_W + 2.0, UNI_T[1] + 8.0, 60.0, V(min(x0, xe + side * 1.0), _uni_yb(P), zp - LEDGE - 1.0))]


SOFTEN = {"cradle_spine": {"r_v": 1.0, "r_top": 2.0}, "cradle_jaw": {"r_v": 1.0},
          "cradle_jaw_spring": {"r_v": 1.0, "protect": _flex_keep},
          "cradle_portrait": {"r_v": 1.0, "r_top": 0.0},
          "pol_ring": {"r_v": 1.0, "r_top": 0.6},          # knurls: big radii distort it
          "cradle_jaw_cased": {"r_v": 1.0},
          "cradle_jaw_spring_cased": {"r_v": 1.0, "protect": lambda P: _flex_keep(_alt(P))},
          "cradle_jaw_uni": {"r_v": 1.0, "protect": lambda P: _leaf_keep(P, +1)},
          "cradle_jaw_spring_uni": {"r_v": 1.0, "protect": lambda P: _flex_keep(P) + _leaf_keep(P, -1)}}
