"""Phone cradle for the camera post: a spine with an Arca dovetail plate
underneath, two sliding end jaws that hook over the phone's short edges
(M4 + knob_m4 into a nut in the spine's T-channel), and a rotating
linear-polariser disc on an arm in front of the main lens.

Landscape by default: the phone lies along X above the spine, its back (and
camera) facing -Y towards the object, buttons edge DOWN so the main lens
(close to that edge) sits low, near the object's height. The phone rests on
ledges inside the two jaws and floats LEDGE mm above the spine, so the spine
never touches the buttons. For portrait, the second dovetail plate on the end jaw goes in the
clamp instead (jaw_portrait has one under its end).

Phone sizes and the lens position come from cad/phones/<phone>.json. Any
value still null there uses its *_est guess: measure and fill them in.

Frame: the camera module's (clamp top at camera.clamp_top_z, dovetail
centred on the tilt axis y). The cradle is drawn sitting in the clamp.
"""
import json
import math
import os

import FreeCAD as App
import Part

from lib.body import cyl, hex_prism
from parts import camera as cam

V = App.Vector

SPINE_W, SPINE_H = 22.0, 14.0
JAW_WALL, LIP_FRONT, LIP_BACK = 4.0, 3.0, 2.5
JAW_BASE_L = 34.0                    # base beyond the phone end (knob sits on it)
LIP_T = 2.0
LEDGE = 1.5                          # phone floats this far above the spine
POL_FILM_D, POL_APERTURE = 30.0, 22.0
POL_RING_OD = 34.0


def phone(P):
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "phones")
    d = json.load(open(os.path.join(root, P.phone + ".json")))
    size = d[d.get("use", "cased")]

    def val(group, key):
        v = d[group].get(key)
        return v if v is not None else d[group].get(key + "_est")
    return dict(L=size["length"] + P.case_allowance, W=size["width"] + P.case_allowance,
                T=size["depth"] + P.case_allowance,
                lens_top=val("camera", "lens_from_top"), lens_left=val("camera", "lens_from_left"),
                proud=val("camera", "bar_proud_of_case_back"),
                usb_c=val("usb_c", "centre_from_left"))


def _frame(P):
    yt, _ = cam.tilt_axis(P)
    zc = cam.clamp_top_z(P)
    ph = phone(P)
    zs = zc + P.arca_t                 # spine bottom
    zp = zs + SPINE_H + LEDGE          # phone's lower (buttons) edge, on the jaw ledges
    yb = yt - ph["T"] / 2.0            # phone back face (towards the object)
    return yt, zc, zs, zp, yb, ph


def _dovetail(P, x, y, z, along_y=True):
    """Arca plate (38 wide, 45 deg bevels) with its bottom at z."""
    hw, bev = P.arca_w / 2.0, P.arca_bev
    L = 40.0
    h2 = hw - bev
    if along_y:
        sec = [(-hw, 0), (hw, 0), (h2, bev), (h2, P.arca_t), (-h2, P.arca_t), (-h2, bev)]
        vs = [V(x + a, y - L / 2.0, z + b) for a, b in sec]
        vs.append(vs[0])
        return Part.Face(Part.makePolygon(vs)).extrude(V(0, L, 0))
    sec = [(-hw, 0), (hw, 0), (h2, bev), (h2, P.arca_t), (-h2, P.arca_t), (-h2, bev)]
    vs = [V(x - L / 2.0, y + a, z + b) for a, b in sec]
    vs.append(vs[0])
    return Part.Face(Part.makePolygon(vs)).extrude(V(L, 0, 0))


def cradle_spine(P):
    yt, zc, zs, zp, yb, ph = _frame(P)
    L = ph["L"] + 2 * (JAW_WALL + JAW_BASE_L)
    s = Part.makeBox(L, SPINE_W, SPINE_H, V(-L / 2.0, yt - SPINE_W / 2.0, zs))
    s = s.fuse(_dovetail(P, 0, yt, zc))
    skin, slot_w = 3.0, P.m4_clear + 0.1
    ch_w, ch_h = P.m4_nut_af + 0.6, 3.6
    zst = zs + SPINE_H
    s = s.cut(Part.makeBox(L + 2, slot_w, skin + 1, V(-L / 2.0 - 1, yt - slot_w / 2.0, zst - skin)))
    s = s.cut(Part.makeBox(L + 2, ch_w, ch_h, V(-L / 2.0 - 1, yt - ch_w / 2.0, zst - skin - ch_h)))
    # a 1/4"-20 clearance in the dovetail too, for a tripod/other clamp
    s = s.cut(cyl(6.6, P.arca_t + 1, 0, yt, zc - 0.5))
    return s.removeSplitter()


def _jaw(P, side, portrait=False):
    """side = +1 (camera end, +X) or -1 (USB-C end)."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    xe = side * ph["L"] / 2.0                       # phone end face
    c = 0.3
    t_in = ph["T"] + 2 * c
    y0 = yt - t_in / 2.0 - LIP_T
    y1 = yt + t_in / 2.0 + LIP_T
    zt = zp + ph["W"] * 0.6                         # jaw covers 60 % of the short edge
    # end wall (down to the spine top)
    xw0 = xe + side * c
    xw1 = xw0 + side * JAW_WALL
    s = Part.makeBox(abs(xw1 - xw0), y1 - y0, zt - zp + LEDGE, V(min(xw0, xw1), y0, zp - LEDGE))
    # lips over the screen edge (+Y) and the back edge (-Y)
    for (ya, yb_) , lip in (((yt + t_in / 2.0, y1), LIP_FRONT), ((y0, yt - t_in / 2.0), LIP_BACK)):
        xl0 = xw0 - side * lip
        s = s.fuse(Part.makeBox(abs(xw0 - xl0) + 0.01, yb_ - ya, zt - zp, V(min(xl0, xw0), ya, zp)))
    # base on the spine, reaching outwards under the knob
    xb1 = xw1 + side * JAW_BASE_L
    zst = zp - LEDGE                                # spine top
    s = s.fuse(Part.makeBox(abs(xb1 - xw0) + 0.01, SPINE_W, 6.0 + LEDGE, V(min(xw0, xb1), yt - SPINE_W / 2.0, zst)))
    # ledge under the phone's corner, inside the lips
    xl_in = xe - side * LIP_FRONT
    s = s.fuse(Part.makeBox(abs(xw0 - xl_in) + 0.01, y1 - y0, LEDGE - 0.01, V(min(xl_in, xw0), y0, zst)))
    # fill between the wall and the base so it is one solid
    s = s.fuse(Part.makeBox(abs(xw1 - xw0), SPINE_W, zt - zp, V(min(xw0, xw1), yt - SPINE_W / 2.0, zp)))
    # tongue in the spine slot keeps it straight
    s = s.fuse(Part.makeBox(abs(xb1 - xw0), P.m4_clear - 0.2, 2.5, V(min(xw0, xb1), yt - (P.m4_clear - 0.2) / 2.0, zst - 2.5)))
    xk = xw1 + side * (JAW_BASE_L / 2.0)
    s = s.cut(cyl(P.m4_clear, 20.0, xk, yt, zst - 5))
    # USB-C / cable slot in the end wall
    if side < 0:
        zu = zp + ph["usb_c"]                       # usb measured from the left seen from the back = buttons edge (down)
        s = s.cut(Part.makeBox(JAW_WALL + 2, 16.0, 40.0, V(min(xw0, xw1) - 1, yt - 8.0, min(zu, zt) - 40.0 + 8.0)))
    else:
        # vertical slot in the back of the camera-end wall for the polariser arm (M3 into insert)
        yk = _y_back(P, ph, yt)
        for zz in (zp + 12.0, zp + 32.0):
            s = s.cut(_xcyl_y(P.insert_d, yk - 0.01, yk + P.insert_l, xw0 + side * JAW_WALL / 2.0, zz))
    return s.removeSplitter()


def _y_back(P, ph, yt):
    """The camera-end jaw's back face (the fill block is wider than the lips)."""
    return min(yt - (ph["T"] + 0.6) / 2.0 - LIP_T, yt - SPINE_W / 2.0)


def _xcyl_y(d, y0, y1, x, z):
    return Part.makeCylinder(d / 2.0, y1 - y0, V(x, y0, z), V(0, 1, 0))


def cradle_jaw(P):
    """Camera-end jaw (+X): print 1. Holds the polariser arm."""
    return _jaw(P, +1)


def cradle_jaw_usb(P):
    """USB-C end jaw (-X): print 1, cable slot."""
    return _jaw(P, -1)


def _lens(P):
    yt, zc, zs, zp, yb, ph = _frame(P)
    # landscape, back towards -Y. Seen from the back (from the object, looking
    # +Y, so +X is on the viewer's left) the Pixel's lenses are near its left
    # edge, which is the buttons edge: turned so that edge is down, the top
    # is at +X and the lens is lens_left above the lower edge.
    x = ph["L"] / 2.0 - ph["lens_top"]
    z = zp + ph["lens_left"]
    return x, z


def pol_arm(P):
    """Arm from the camera-end jaw's back face across to the lens, with a
    bore the polariser ring turns in. Slotted for +/-8 mm of height."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    xl, zl = _lens(P)
    c = 0.3
    y_jaw = _y_back(P, ph, yt)                             # jaw back face
    y_arm1 = min(y_jaw, yb - ph["proud"] - 0.8)            # arm back face clears the camera bar
    t = 4.0
    y_arm0 = y_arm1 - t
    xw = ph["L"] / 2.0 + c + JAW_WALL / 2.0
    # plate from the jaw (screw slots) to the lens
    x0, x1 = xl - POL_RING_OD / 2.0 - 3.0, xw + 6.0
    z0 = min(zp + 4.0, zl - POL_RING_OD / 2.0 - 3.0)
    z1 = max(zl + POL_RING_OD / 2.0 + 3.0, zp + 40.0)
    s = Part.makeBox(x1 - x0, t, z1 - z0, V(x0, y_arm0, z0))
    s = s.cut(_xcyl_y(POL_RING_OD + P.tol_slide, y_arm0 - 1, y_arm1 + 1, xl, zl))
    for zc_ in (zp + 12.0, zp + 32.0):                     # slots for 2x M3 into the jaw inserts
        sl = Part.makeBox(P.m3_clear, t + 2, 16.0, V(xw - P.m3_clear / 2.0, y_arm0 - 1, zc_ - 8.0))
        sl = sl.fuse(_xcyl_y(P.m3_clear, y_arm0 - 1, y_arm1 + 1, xw, zc_ - 8.0)).fuse(_xcyl_y(P.m3_clear, y_arm0 - 1, y_arm1 + 1, xw, zc_ + 8.0))
        s = s.cut(sl)
    # spacer pads so the arm meets the jaw face when it sits further out
    if y_arm1 < y_jaw - 0.01:
        s = s.fuse(Part.makeBox(10.0, y_jaw - y_arm1, z1 - z0, V(xw - 5.0, y_arm1 - 0.01, z0)))
        for zc_ in (zp + 12.0, zp + 32.0):
            s = s.cut(Part.makeBox(P.m3_clear, 20, 16.0, V(xw - P.m3_clear / 2.0, y_arm0 - 1, zc_ - 8.0)))
            s = s.cut(_xcyl_y(P.m3_clear, y_arm0 - 1, y_jaw + 1, xw, zc_ - 8.0)).cut(_xcyl_y(P.m3_clear, y_arm0 - 1, y_jaw + 1, xw, zc_ + 8.0))
    return s.removeSplitter()


def pol_ring(P):
    """Turns in the arm: knurled flange on the object side, the film disc sits
    on a seat inside and a retainer ring presses in behind it."""
    yt, zc, zs, zp, yb, ph = _frame(P)
    xl, zl = _lens(P)
    c = 0.3
    y_jaw = _y_back(P, ph, yt)
    y_arm1 = min(y_jaw, yb - ph["proud"] - 0.8)
    y_arm0 = y_arm1 - 4.0
    fl_t = 2.5
    tube = _xcyl_y(POL_RING_OD, y_arm0 - 0.01, y_arm1 - 0.2, xl, zl)
    flange = _xcyl_y(POL_RING_OD + 8.0, y_arm0 - fl_t, y_arm0, xl, zl)
    s = tube.fuse(flange)
    for i in range(16):
        a = 2 * math.pi * i / 16
        r = (POL_RING_OD + 8.0) / 2.0
        s = s.cut(_xcyl_y(3.0, y_arm0 - fl_t - 1, y_arm0 + 1, xl + r * math.cos(a), zl + r * math.sin(a)))
    s = s.cut(_xcyl_y(POL_APERTURE, y_arm0 - fl_t - 1, y_arm1 + 1, xl, zl))
    s = s.cut(_xcyl_y(POL_FILM_D + 0.4, y_arm0 - fl_t + 1.2, y_arm1, xl, zl))       # film seat + retainer bore
    # tick mark on the flange to read the angle
    s = s.cut(Part.makeBox(1.0, 1.0, 4.0, V(xl - 0.5, y_arm0 - fl_t - 0.5, zl + POL_RING_OD / 2.0)))
    return s.removeSplitter()


def pol_retainer(P):
    yt, zc, zs, zp, yb, ph = _frame(P)
    xl, zl = _lens(P)
    c = 0.3
    y_jaw = _y_back(P, ph, yt)
    y_arm1 = min(y_jaw, yb - ph["proud"] - 0.8)
    y_arm0 = y_arm1 - 4.0
    fl_t = 2.5
    y_film = y_arm0 - fl_t + 1.2 + 0.3                     # film 0.2-0.3 thick on the seat
    s = _xcyl_y(POL_FILM_D + 0.4 + P.tol_press, y_film, y_arm1 - 0.2, xl, zl)
    s = s.cut(_xcyl_y(POL_APERTURE + 2.0, y_film - 1, y_arm1 + 1, xl, zl))
    return s.removeSplitter()


PARTS = {
    "cradle_spine": (cradle_spine, "PETG", "on its side (slot sideways), dovetail bevels need no supports", (1, 0, 0, 90)),
    "cradle_jaw": (cradle_jaw, "PETG", "end wall down", (0, 1, 0, -90)),
    "cradle_jaw_usb": (cradle_jaw_usb, "PETG", "end wall down", (0, 1, 0, 90)),
    "pol_arm": (pol_arm, "PETG (black)", "flat", (1, 0, 0, 90)),
    "pol_ring": (pol_ring, "PETG (black)", "flange down", (1, 0, 0, -90)),
    "pol_retainer": (pol_retainer, "PETG (black)", "flat", (1, 0, 0, -90)),
}


def vitamins(P):
    yt, zc, zs, zp, yb, ph = _frame(P)
    body = Part.makeBox(ph["L"], ph["T"], ph["W"], V(-ph["L"] / 2.0, yb, zp))
    xl, zl = _lens(P)
    # Pixel 8a camera bar: a visor across the width, bar_top..bar_bottom from the top
    d = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "phones", P.phone + ".json")))
    cmv = d["camera"]
    bt = cmv.get("bar_top_from_top") or cmv["bar_top_from_top_est"]
    bb = cmv.get("bar_bottom_from_top") or cmv["bar_bottom_from_top_est"]
    bar = Part.makeBox(bb - bt, ph["proud"], ph["W"] - 4.0, V(ph["L"] / 2.0 - bb, yb - ph["proud"], zp + 2.0))
    return {"phone_cased": body.fuse(bar)}


CLASH_SKIP = [("pol_ring", "pol_retainer")]
