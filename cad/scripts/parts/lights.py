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

from lib.body import cyl
from parts import camera as cam
from parts import pitch as pt

V = App.Vector

LIGHT_W, LIGHT_H, LIGHT_D = 80.0, 66.0, 30.0
LIGHT_FOOT_H = 6.0            # accessory foot under the body (guess)
FOOT_T, FOOT_W, BOSS_H = 6.0, 64.0, 24.0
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
    s = s.fuse(cyl(POST_D + 10.0, BOSS_H, 0, 0, bz))
    s = s.cut(cyl(POST_D + P.tol_slide, BOSS_H, 0, 0, bz + 3.0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (FOOT_W / 2.0 - 8.0), sy * (FOOT_W / 2.0 - 8.0)
            s = s.cut(cyl(4.5, FOOT_T + 2, x, y, bz - 1))
            s = s.cut(Part.makeCone(2.25, 4.75, 2.5, V(x, y, bz + FOOT_T - 2.5)))
    zt = bz + BOSS_H - 8.0
    r = POST_D / 2.0 + 5.0
    s = s.cut(Part.makeCylinder(P.insert_d / 2.0, 5.5, V(r + 0.01, 0, zt), V(-1, 0, 0)))
    s = s.cut(Part.makeCylinder(P.m3_clear / 2.0, r, V(r, 0, zt), V(-1, 0, 0)))
    return s.removeSplitter()


def light_post(P):
    """Round post with the fixed half of the tilt joint on top. Its length
    sets the nominal height; it slides +/-15 mm in the foot."""
    bz = _bz(P)
    zt = _tilt_z(P)
    z0 = bz + 3.0
    top = zt - P.ear_d / 2.0 - 2.0          # tube stays clear of the moving ear
    s = cyl(POST_D, top - z0, 0, 0, z0)
    s = s.cut(cyl(POST_D - 2 * 2.4, top - z0 - 10.0, 0, 0, z0 - 1))
    d = P.serr_depth
    ear = Part.makeCylinder(P.ear_d / 2.0, P.ear_t - d / 2.0, V(-P.ear_t, 0, zt), V(1, 0, 0))
    web = Part.makeBox(P.ear_t - d / 2.0, POST_D - 4.0, zt - top + 6.0, V(-P.ear_t, -(POST_D - 4.0) / 2.0, top - 6.0))
    s = s.fuse(cyl(POST_D, 0.01, 0, 0, top - 0.01))
    s = s.fuse(ear).fuse(web).fuse(cam.serrations(P, 0.0, +1, 0.0, 0.0, zt))
    s = s.cut(Part.makeCylinder(P.m4_clear / 2.0, 40.0, V(-20.0, 0, zt), V(1, 0, 0)))
    from lib.body import hex_prism
    nut = hex_prism(P.m4_nut_af + 0.3, 3.4, 0, 0, 0, 30)
    nut.rotate(V(0, 0, 0), V(0, 1, 0), -90)
    nut.translate(V(-P.ear_t - 0.01, 0, zt))
    s = s.cut(nut)
    return s.removeSplitter()


def light_plate(P):
    """Moving half of the tilt joint + the plate the light sits on."""
    zt = _tilt_z(P)
    d = P.serr_depth
    zp = zt + P.ear_d / 2.0 + 2.0
    ear = Part.makeCylinder(P.ear_d / 2.0, P.ear_t - d / 2.0, V(d / 2.0, 0, zt), V(1, 0, 0))
    web = Part.makeBox(P.ear_t - d / 2.0, 20.0, zp - zt + 0.01, V(d / 2.0, -10.0, zt))
    plate = Part.makeBox(44.0, 36.0, PLATE_T, V(-22.0, -18.0, zp))
    s = plate.fuse(ear).fuse(web).fuse(cam.serrations(P, 0.0, -1, 180.0 / P.serr_n, 0.0, zt))
    s = s.cut(Part.makeCylinder(P.m4_clear / 2.0, 40.0, V(-20.0, 0, zt), V(1, 0, 0)))
    s = s.cut(cyl(6.6, PLATE_T + 2, -8.0, 0, zp - 1))           # 1/4"-20 clearance, off the ear
    # no head recess: a 3/8" screw through the 5 mm plate leaves ~4.5 mm in the light's foot
    return s.removeSplitter()


def _light_box(P):
    """Where the light sits (for the frame and the preview)."""
    zp = _tilt_z(P) + P.ear_d / 2.0 + 2.0 + PLATE_T + LIGHT_FOOT_H
    return V(-8.0 - LIGHT_W / 2.0, -LIGHT_D / 2.0, zp)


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
        s = s.cut(Part.makeCylinder(1.5 + P.tol_hole / 2.0 - P.tol_press / 2.0, 2.2, V(px, yf + LIP_T + 0.01, pz), V(0, -1, 0)))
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
    return {"vl49": Part.makeBox(LIGHT_W, LIGHT_D, LIGHT_H, o)}


CLASH_SKIP = [("polariser_sleeve", "vit_vl49")]


# edge finishing (lib/soften.py): serrated tilt faces stay sharp; the foot sits in a ply pocket
SOFTEN = {
    "light_foot": {"r_foot": 6.0, "r_v": 6.0, "r_top": 2.0},
    "light_post": {"protect": lambda P: cam._serr_keep(P, 0.0, _tilt_z(P))},
    "light_plate": {"protect": lambda P: cam._serr_keep(P, 0.0, _tilt_z(P))},
}
