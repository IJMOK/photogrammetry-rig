"""Light stands and polariser frames for the two Ulanzi VL49 panels.

Each stand: a foot screwed to the base board, a round post that slides and
turns in the foot (M3 thumbscrew into an insert: height and pan), a serrated
tilt joint at the top (same teeth as the camera head, M4 bolt + knob_m4),
and a plate with a 1/4"-20 x 3/8" socket cap up into the light's foot.
The polariser frame slips over the light's front: linear film clamped
between the sleeve's lip and a bezel with press-in pins.

Modelled in a local frame: post axis = Z at the origin, base board top at
base_z (as the pitch stage), light facing +Y. preview_placements puts the
two stands at +/-45 deg on the camera side, aimed at the object.

VL49 RGB size from retailer listings (80 x 66 x 30 mm, B&H / Tanotis):
measure yours and change LIGHT_W/H/D.
"""
import math

import FreeCAD as App
import Part

from lib import body as B
from lib.body import cyl
from parts import camera as cam
from parts import pitch as pt

V = App.Vector

LIGHT_W, LIGHT_H, LIGHT_D = 80.0, 66.0, 30.0
LIGHT_FOOT_H = 6.0            # accessory foot under the body (guess)
FOOT_T, FOOT_W, BOSS_H = 6.0, 64.0, 36.0
BOSS_D = 36.0                 # boss OD: 7.85 mm wall round the post bore (insert 5.5 deep)
POST_RAISE = 15.0             # post bottom sits this far above the bore floor at nominal: -15 / +8 range
PLATE_X = -16.0               # light + 1/4-20 hole x offset: screw head (d9.5) clears the post ear (starts x -10)
EAR_BACK = 2.0                # post ear extended back to the tube's tangent plane so it lies on the bed
POST_D, POST_L = 20.0, 110.0
PLATE_T = 5.0
SLEEVE_DEPTH, SLEEVE_WALL, LIP = 7.0, 2.0, 4.0
LIP_T = 2.4                   # front lip thickness (pin holes go into it)
BEZEL_T = 1.6
FILM_GAP = 0.4
RADIUS = 220.0                # stand distance from the object axis


def _bz(P):
    return pt.base_z(P)


def _tilt_z(P):
    """Tilt axis height, so the light centre is level with the pitch axis."""
    above = P.ear_d / 2.0 + 2.0 + PLATE_T + LIGHT_FOOT_H + LIGHT_H / 2.0
    return pt.axis_z(P) - above


def light_foot(P):
    bz = _bz(P)
    s = Part.makeBox(FOOT_W, FOOT_W, FOOT_T, V(-FOOT_W / 2.0, -FOOT_W / 2.0, bz))
    s = s.fuse(cyl(BOSS_D, BOSS_H, 0, 0, bz))
    s = s.cut(cyl(POST_D + P.tol_slide, BOSS_H, 0, 0, bz + 3.0))
    s = s.cut(Part.makeCone((POST_D + P.tol_slide) / 2.0 + 0.8, (POST_D + P.tol_slide) / 2.0 - 0.01, 0.81, V(0, 0, bz + BOSS_H - 0.8)))   # lead-in
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (FOOT_W / 2.0 - 8.0), sy * (FOOT_W / 2.0 - 8.0)
            s = s.cut(cyl(4.5, FOOT_T + 2, x, y, bz - 1))
            s = s.cut(Part.makeCone(2.25, 4.75, 2.5, V(x, y, bz + FOOT_T - 2.5)))
    zt = bz + BOSS_H - 8.0
    r = BOSS_D / 2.0
    up = B.up_for(None)
    s = B.cut_checked(s, B.teardrop(P.insert_d, 5.5, V(r + 0.01, 0, zt), V(-1, 0, 0), up), "light_foot insert")
    s = B.cut_checked(s, B.teardrop(P.m3_clear, 3.1, V(r - 5.4, 0, zt), V(-1, 0, 0), up), "light_foot m3")
    return s.removeSplitter()


def light_post(P):
    """Round post with the fixed half of the tilt joint on top. Its length
    sets the nominal height; it slides -15 / +8 mm in the foot."""
    bz = _bz(P)
    up = B.up_for(PARTS["light_post"][3])
    zt = _tilt_z(P)
    z0 = bz + 3.0 + POST_RAISE
    top = zt - P.ear_d / 2.0 - 2.0          # tube stays clear of the moving ear
    s = cyl(POST_D, top - z0, 0, 0, z0)
    s = s.cut(B.teardrop(POST_D - 2 * 3.6, top - z0 - 10.0, V(0, 0, z0 - 1), V(0, 0, 1), up))
    d = P.serr_depth
    et = P.ear_t + EAR_BACK
    ear = Part.makeCylinder(P.ear_d / 2.0, et - d / 2.0, V(-et, 0, zt), V(1, 0, 0))
    web = Part.makeBox(et - d / 2.0, POST_D - 4.0, zt - top + 6.0, V(-et, -(POST_D - 4.0) / 2.0, top - 6.0))
    s = s.fuse(cyl(POST_D, 0.01, 0, 0, top - 0.01))
    s = s.fuse(ear).fuse(web).fuse(cam.serrations(P, 0.0, +1, 0.0, 0.0, zt))
    # M4 nut seated from the back face (x = -et), going +x into the ear
    s = B.cut_checked(s, B.hex_pocket(P.m4_nut_af, 3.4, V(-et, 0, zt), V(1, 0, 0), up), "light_post nut")
    s = B.cut_checked(s, B.teardrop(P.m4_clear, 8.0, V(-et + 3.3, 0, zt), V(1, 0, 0), up), "light_post m4")
    return s.removeSplitter()


def light_plate(P):
    """Moving half of the tilt joint + the plate the light sits on."""
    zt = _tilt_z(P)
    d = P.serr_depth
    zp = zt + P.ear_d / 2.0 + 2.0
    ear = Part.makeCylinder(P.ear_d / 2.0, P.ear_t - d / 2.0, V(d / 2.0, 0, zt), V(1, 0, 0))
    web = Part.makeBox(P.ear_t - d / 2.0, 20.0, zp - zt + 0.01, V(d / 2.0, -10.0, zt))
    plate = Part.makeBox(44.0, 36.0, PLATE_T, V(PLATE_X - 14.0, -18.0, zp))
    s = plate.fuse(ear).fuse(web).fuse(cam.serrations(P, 0.0, -1, 180.0 / P.serr_n, 0.0, zt))
    s = B.cut_checked(s, B.teardrop(P.m4_clear, P.ear_t + 2.0, V(-1.0, 0, zt), V(1, 0, 0), B.up_for(PARTS["light_plate"][3])), "light_plate m4")
    s = s.cut(cyl(6.6, PLATE_T + 2, PLATE_X, 0, zp - 1))           # 1/4"-20 clearance, off the ear
    # no head recess: a 3/8" screw through the 5 mm plate leaves ~4.5 mm in the light's foot
    return s.removeSplitter()


def _light_box(P):
    """Where the light sits (for the frame and the preview)."""
    zp = _tilt_z(P) + P.ear_d / 2.0 + 2.0 + PLATE_T + LIGHT_FOOT_H
    return V(PLATE_X - LIGHT_W / 2.0, -LIGHT_D / 2.0, zp)


def polariser_sleeve(P):
    o = _light_box(P)
    yf = o.y + LIGHT_D                                     # light's front face
    c = P.tol_fit
    iw, ih = LIGHT_W + c, LIGHT_H + c
    ow, oh = iw + 2 * SLEEVE_WALL, ih + 2 * SLEEVE_WALL
    x0, z0 = o.x - c / 2.0 - SLEEVE_WALL, o.z - c / 2.0 - SLEEVE_WALL
    s = Part.makeBox(ow, SLEEVE_DEPTH + LIP_T, oh, V(x0, yf - SLEEVE_DEPTH, z0))
    s = s.cut(Part.makeBox(iw, SLEEVE_DEPTH + 0.01, ih, V(x0 + SLEEVE_WALL, yf - SLEEVE_DEPTH - 0.01, z0 + SLEEVE_WALL)))
    s = s.cut(Part.makeBox(iw - 2 * LIP, 5.0, ih - 2 * LIP, V(x0 + SLEEVE_WALL + LIP, yf - 1, z0 + SLEEVE_WALL + LIP)))
    for px, pz in _pins(P):                               # pin holes
        s = s.cut(Part.makeCylinder(1.5 + P.tol_hole / 2.0 - P.tol_press / 2.0, 2.0, V(px, yf + LIP_T + 0.01, pz), V(0, -1, 0)))
    return s.removeSplitter()


def _pins(P):
    o = _light_box(P)
    c = P.tol_fit
    x0, z0 = o.x - c / 2.0 - SLEEVE_WALL, o.z - c / 2.0 - SLEEVE_WALL
    ow, oh = LIGHT_W + c + 2 * SLEEVE_WALL, LIGHT_H + c + 2 * SLEEVE_WALL
    m = SLEEVE_WALL + LIP / 2.0
    return [(x0 + m, z0 + m), (x0 + ow - m, z0 + m), (x0 + m, z0 + oh - m), (x0 + ow - m, z0 + oh - m)]


def polariser_bezel(P):
    o = _light_box(P)
    yf = o.y + LIGHT_D + LIP_T + FILM_GAP
    c = P.tol_fit
    x0, z0 = o.x - c / 2.0 - SLEEVE_WALL, o.z - c / 2.0 - SLEEVE_WALL
    ow, oh = LIGHT_W + c + 2 * SLEEVE_WALL, LIGHT_H + c + 2 * SLEEVE_WALL
    s = Part.makeBox(ow, BEZEL_T, oh, V(x0, yf, z0))
    s = s.cut(Part.makeBox(ow - 2 * (SLEEVE_WALL + LIP), 5.0, oh - 2 * (SLEEVE_WALL + LIP),
                           V(x0 + SLEEVE_WALL + LIP, yf - 1, z0 + SLEEVE_WALL + LIP)))
    for px, pz in _pins(P):
        s = s.fuse(Part.makeCylinder(1.5, 2.0 + FILM_GAP, V(px, yf + 0.01, pz), V(0, -1, 0)))
    # film-axis mark on the front face (the bed in print, 0.4 deep): a double-headed arrow along X
    # in the top border (6 mm wide, clear of the pins, which are on the back). Lay the film's
    # polarising axis along it; the same on both lights = parallel films.
    md = 0.4
    yfront = yf + BEZEL_T
    zc = z0 + oh / 2.0
    xc = x0 + ow / 2.0
    yb = oh / 2.0 - (SLEEVE_WALL + LIP) / 2.0                      # local y of the border's centre line
    hl, hw, sw = 22.0, 1.9, 0.9                                    # half length, head half width, shaft width
    hd = 3.6                                                       # head length
    arrow = Part.makeBox(2 * (hl - hd) + 0.02, sw, md + 0.5, V(-(hl - hd) - 0.01, yb - sw / 2.0, -md))
    for sg in (-1, 1):
        pts = [V(sg * hl, yb, -md), V(sg * (hl - hd), yb + hw, -md), V(sg * (hl - hd), yb - hw, -md), V(sg * hl, yb, -md)]
        arrow = arrow.fuse(Part.Face(Part.makePolygon(pts)).extrude(V(0, 0, md + 0.5)))
    tools = [arrow.removeSplitter()]
    # local frame seen from the front: x = -X (viewer's right), y = +Z, out of the face = +Y
    mark = cam._on_face(tools, V(-1, 0, 0), V(0, 0, 1), V(xc, yfront, zc))
    s = B.cut_checked(s, mark, "polariser_bezel film-axis arrow", min_frac=0.4)
    return s.removeSplitter()


PARTS = {
    "light_foot": (light_foot, "PETG", "flat, boss up; print 2", None),
    "light_post": (light_post, "PETG", "on its side (ear down)", (0, 1, 0, -90)),
    "light_plate": (light_plate, "PETG", "plate down, ear up; print 2", (1, 0, 0, 180)),
    "polariser_sleeve": (polariser_sleeve, "PETG or PLA (black)", "lip face down; print 2", (1, 0, 0, -90)),
    "polariser_bezel": (polariser_bezel, "PETG or PLA (black)", "flat, pins up; print 2", (1, 0, 0, -90)),
}


def vitamins(P):
    o = _light_box(P)
    zp = _tilt_z(P) + P.ear_d / 2.0 + 2.0
    return {"vl49": Part.makeBox(LIGHT_W, LIGHT_D, LIGHT_H, o),
            "screw_qtr20": cyl(9.5, 6.35, PLATE_X, 0, zp - 6.35)}


CLASH_SKIP = [("polariser_sleeve", "vit_vl49")]


# edge finishing (lib/soften.py): serrated tilt faces stay sharp; the foot sits in a ply pocket
SOFTEN = {
    "light_foot": {"r_foot": 6.0, "r_v": 6.0, "r_top": 2.0, "c_in": 6.0},
    "light_post": {"c_in": 3.0, "protect": lambda P: cam._serr_keep(P, 0.0, _tilt_z(P))},
    "light_plate": {"c_in": 6.0, "protect": lambda P: cam._serr_keep(P, 0.0, _tilt_z(P))},
}
