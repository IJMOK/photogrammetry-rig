"""Camera side: rail, carriage, column, sliding head block with a serrated
tilt joint, Arca-Swiss clamp, knobs and a test Arca plate.

Same frame as the turntable (yaw axis Z, deck top z=0, table at
z = -housing_depth). The rail runs along +Y towards the camera; the
camera looks back along -Y at the object.

Every adjuster is an M4 socket cap with a printed knob on its head, screwed
into a captive nut: carriage lock (nut slides in the rail's T-channel),
head-block height lock, tilt joint, Arca jaw.
"""
import math

import FreeCAD as App
import Part

from lib.body import cyl, hex_prism

V = App.Vector

CAR_W, CAR_L, CAR_T, SKIRT = 46.0, 70.0, 8.0, 7.0
COL_OFF = 12.0           # column centre behind the carriage centre (+Y)
LOCK_OFF = -22.0         # carriage lock bolt in front of the carriage centre
BOSS_W, BOSS_H = 34.0, 20.0
SLEEVE_WALL, SLEEVE_H = 3.0, 40.0
CLAMP_W, CLAMP_L, CLAMP_T = 64.0, 50.0, 14.0
JAW_EXTRA = 2.0          # vertical jaw above the bevel


def _table(P):
    return -P.housing_depth


def _rail_top(P):
    return _table(P) + P.rail_h


def _col_xy(P):
    return 0.0, P.cam_dist + COL_OFF


def _sleeve_o(P):
    return P.col_w + P.tol_slide + 2 * SLEEVE_WALL


def tilt_axis(P):
    """(y, z) of the tilt joint axis (along X)."""
    _, yc = _col_xy(P)
    zh = _table(P) + P.head_z
    # clamp body clear of the sleeve (and of the column, which is narrower)
    return yc - _sleeve_o(P) / 2.0 - CLAMP_L / 2.0 - 2.0, zh


def _xprism(pts_xz, y0, y1):
    """Prism from an XZ polygon, extruded along Y from y0 to y1."""
    vs = [V(x, y0, z) for x, z in pts_xz] + [V(pts_xz[0][0], y0, pts_xz[0][1])]
    return Part.Face(Part.makePolygon(vs)).extrude(V(0, y1 - y0, 0))


# ---------------------------------------------------------------- rail
def camera_rail(P):
    zt = _table(P)
    y0 = P.rail_y0
    s = Part.makeBox(P.rail_w, P.rail_len, P.rail_h, V(-P.rail_w / 2.0, y0, zt))
    skin = 3.0
    slot_w = P.m4_clear + 0.1
    ch_w, ch_h = P.m4_nut_af + 0.6, 3.6
    top = zt + P.rail_h
    s = s.cut(Part.makeBox(slot_w, P.rail_len + 2, skin + 1, V(-slot_w / 2.0, y0 - 1, top - skin)))
    s = s.cut(Part.makeBox(ch_w, P.rail_len + 2, ch_h, V(-ch_w / 2.0, y0 - 1, top - skin - ch_h)))
    for y in (y0 + 8.0, y0 + P.rail_len - 8.0):   # 4x20 wood screws into the base board, beside the slot
        for sx in (-1, 1):
            s = s.cut(cyl(4.5, P.rail_h + 2, sx * 9.5, y, zt - 1))
            s = s.cut(cyl(8.0, P.rail_h - 6.0 + 1, sx * 9.5, y, zt + 6.0))   # 1.5 mm walls each side
    return s.removeSplitter()


# ---------------------------------------------------------------- carriage + column
def camera_carriage(P):
    z0 = _rail_top(P)
    yc = P.cam_dist
    _, ycol = _col_xy(P)
    s = Part.makeBox(CAR_W, CAR_L, CAR_T, V(-CAR_W / 2.0, yc - CAR_L / 2.0, z0))
    inner = P.rail_w / 2.0 + P.tol_slide / 2.0
    for sx in (-1, 1):
        x0 = inner if sx > 0 else -CAR_W / 2.0
        s = s.fuse(Part.makeBox(CAR_W / 2.0 - inner, CAR_L, SKIRT, V(x0, yc - CAR_L / 2.0, z0 - SKIRT)))
    zb = z0 + CAR_T
    s = s.fuse(Part.makeBox(BOSS_W, BOSS_W, BOSS_H, V(-BOSS_W / 2.0, ycol - BOSS_W / 2.0, zb)))
    sq = P.col_w + P.tol_fit
    s = s.cut(Part.makeBox(sq, sq, BOSS_H + 1, V(-sq / 2.0, ycol - sq / 2.0, zb)))
    s = s.cut(cyl(P.m4_clear, CAR_T + 2, 0, yc + LOCK_OFF, z0 - 1))
    for sx in (-1, 1):                      # 2x M3 into inserts in the column foot
        s = s.cut(Part.makeCylinder(P.m3_clear / 2.0, BOSS_W / 2.0, V(sx * (BOSS_W / 2.0 + 0.01), ycol, zb + 10.0), V(-sx, 0, 0)))
    return s.removeSplitter()


def camera_column(P):
    _, ycol = _col_xy(P)
    zb = _rail_top(P) + CAR_T
    w, t = P.col_w, P.col_wall
    s = Part.makeBox(w, w, P.col_len, V(-w / 2.0, ycol - w / 2.0, zb))
    foot = 30.0                              # solid foot takes the inserts
    s = s.cut(Part.makeBox(w - 2 * t, w - 2 * t, P.col_len - foot - t, V(-w / 2.0 + t, ycol - w / 2.0 + t, zb + foot)))
    for sx in (-1, 1):
        s = s.cut(Part.makeCylinder(P.insert_d / 2.0, P.insert_l, V(sx * (w / 2.0 + 0.01), ycol, zb + 10.0), V(-sx, 0, 0)))
    return s.removeSplitter()


# ---------------------------------------------------------------- tilt joint
def serrations(P, x_face, direction, phase_deg, y, z):
    """V teeth on a face in the YZ plane, pointing along +X (direction=1) or
    -X (-1). Valleys at x_face - direction*d/2, ridges at x_face + direction*d/2."""
    n, d = P.serr_n, P.serr_depth
    r1, r2 = 6.0, P.ear_d / 2.0
    half = math.pi / n
    teeth = []
    for i in range(n):
        a = math.radians(phase_deg) + 2 * math.pi * i / n
        secs = []
        for r in (r1, r2):
            base = x_face - direction * d / 2.0
            ridge = x_face + direction * d / 2.0
            p1 = V(base, y + r * math.cos(a - half), z + r * math.sin(a - half))
            p2 = V(base, y + r * math.cos(a + half), z + r * math.sin(a + half))
            p3 = V(ridge, y + r * math.cos(a), z + r * math.sin(a))
            secs.append(Part.makePolygon([p1, p2, p3, p1]))
        teeth.append(Part.makeLoft(secs, True, True))
    return Part.makeCompound(teeth)


def head_block(P):
    _, yc = _col_xy(P)
    yt, zt = tilt_axis(P)
    so = _sleeve_o(P)
    si = P.col_w + P.tol_slide
    s = Part.makeBox(so, so, SLEEVE_H, V(-so / 2.0, yc - so / 2.0, zt - SLEEVE_H / 2.0))
    s = s.cut(Part.makeBox(si, si, SLEEVE_H + 2, V(-si / 2.0, yc - si / 2.0, zt - SLEEVE_H / 2.0 - 1)))
    # height lock: boss on the back with a captive nut, bolt presses the column
    by = yc + so / 2.0
    s = s.fuse(Part.makeBox(14.0, 7.0, 14.0, V(-7.0, by - 0.01, zt - 7.0)))
    # ear: valleys at x = -d/2, body back to -ear_t, joined to the sleeve by a web
    d = P.serr_depth
    ear = Part.makeCylinder(P.ear_d / 2.0, P.ear_t - d / 2.0, V(-P.ear_t, yt, zt), V(1, 0, 0))
    web = Part.makeBox(P.ear_t - d / 2.0, (yc - so / 2.0) - yt + 0.5, 28.0, V(-P.ear_t, yt, zt - 14.0))
    s = s.fuse(ear).fuse(web).fuse(serrations(P, 0.0, +1, 0.0, yt, zt))
    s = s.cut(Part.makeCylinder(P.m4_clear / 2.0, 40.0, V(-20.0, yt, zt), V(1, 0, 0)))
    # tilt nut pocket on the outside of the ear, height-lock nut pocket + bolt hole
    nut = hex_prism(P.m4_nut_af + 0.3, 3.4, 0, 0, 0, 30)
    nut.rotate(V(0, 0, 0), V(0, 1, 0), -90)
    nut.translate(V(-P.ear_t - 0.01, yt, zt))
    s = s.cut(nut)
    nut2 = hex_prism(P.m4_nut_af + 0.3, 3.4, 0, 0, 0, 30)
    nut2.rotate(V(0, 0, 0), V(1, 0, 0), 90)
    nut2.translate(V(0, by + 7.0 + 0.01, zt))
    s = s.cut(nut2)
    s = s.cut(Part.makeCylinder(P.m4_clear / 2.0, 20.0, V(0, by + 8.0, zt), V(0, -1, 0)))
    return s.removeSplitter()


def _tilted(P, shape):
    yt, zt = tilt_axis(P)
    if P.tilt_deg:
        shape.rotate(V(0, yt, zt), V(1, 0, 0), -P.tilt_deg)
    return shape


def clamp_top_z(P):
    return tilt_axis(P)[1] + P.ear_d / 2.0 + 2.0 + CLAMP_T


def arca_clamp(P):
    """Clamp body with the fixed jaw, the guide groove for the moving jaw,
    the jaw-screw nut pocket and the mating tilt ear."""
    yt, zt = tilt_axis(P)
    zc = clamp_top_z(P)
    c, bev = 0.15, P.arca_bev
    hw = P.arca_w / 2.0
    s = Part.makeBox(CLAMP_W, CLAMP_L, CLAMP_T, V(-CLAMP_W / 2.0, yt - CLAMP_L / 2.0, zc - CLAMP_T))
    jaw = [(-CLAMP_W / 2.0, 0), (-hw - c, 0), (-hw - c + bev, bev), (-hw - c + bev, bev + JAW_EXTRA),
           (-CLAMP_W / 2.0, bev + JAW_EXTRA)]
    s = s.fuse(_xprism([(x, zc + z) for x, z in jaw], yt - CLAMP_L / 2.0, yt + CLAMP_L / 2.0))
    d = P.serr_depth
    ear = Part.makeCylinder(P.ear_d / 2.0, P.ear_t - d / 2.0, V(d / 2.0, yt, zt), V(1, 0, 0))
    web = Part.makeBox(P.ear_t - d / 2.0, 28.0, zc - CLAMP_T - zt + 0.5, V(d / 2.0, yt - 14.0, zt))
    s = s.fuse(ear).fuse(web).fuse(serrations(P, 0.0, -1, 180.0 / P.serr_n, yt, zt))
    s = s.cut(Part.makeCylinder(P.m4_clear / 2.0, 40.0, V(-20.0, yt, zt), V(1, 0, 0)))
    # moving-jaw groove (open at +X), nut pocket dropped in from the top, blind bolt hole
    gw, gd = 10.3, 8.0
    s = s.cut(Part.makeBox(CLAMP_W / 2.0 - 6.0 + 1, gw, gd + 1, V(6.0, yt - gw / 2.0, zc - gd)))
    s = s.cut(Part.makeBox(3.6, P.m4_nut_af + 0.6, 8.6, V(2.0, yt - (P.m4_nut_af + 0.6) / 2.0, zc - 8.3)))
    s = s.cut(Part.makeCylinder(P.m4_clear / 2.0, 14.0, V(-6.0, yt, zc - 4.0), V(1, 0, 0)))
    return _tilted(P, s.removeSplitter())


def arca_jaw(P):
    """Moving jaw, shown in the clamped position."""
    yt, _ = tilt_axis(P)
    zc = clamp_top_z(P)
    c, bev = 0.15, P.arca_bev
    hw = P.arca_w / 2.0
    jaw = [(CLAMP_W / 2.0, 0), (hw + c, 0), (hw + c - bev, bev), (hw + c - bev, bev + JAW_EXTRA),
           (CLAMP_W / 2.0, bev + JAW_EXTRA)]
    s = _xprism([(x, zc + z) for x, z in reversed(jaw)], yt - CLAMP_L / 2.0, yt + CLAMP_L / 2.0)
    s = s.fuse(Part.makeBox(CLAMP_W / 2.0 - 1.0 - 9.0, 9.9, 7.6, V(9.0, yt - 4.95, zc - 7.6)))
    s = s.cut(Part.makeCylinder(P.m4_clear / 2.0, 40.0, V(5.0, yt, zc - 4.0), V(1, 0, 0)))
    return _tilted(P, s.removeSplitter())


def arca_plate_test(P):
    """38 mm square Arca plate, bevelled on all four sides, to try the clamp
    before the phone cradle exists (and a template for the cradle's plate)."""
    yt, _ = tilt_axis(P)
    zc = clamp_top_z(P)
    hw, bev = P.arca_w / 2.0, P.arca_bev
    lo = Part.makePolygon([V(-hw, yt - hw, zc), V(hw, yt - hw, zc), V(hw, yt + hw, zc), V(-hw, yt + hw, zc), V(-hw, yt - hw, zc)])
    h2 = hw - bev
    hi = Part.makePolygon([V(-h2, yt - h2, zc + bev), V(h2, yt - h2, zc + bev), V(h2, yt + h2, zc + bev),
                           V(-h2, yt + h2, zc + bev), V(-h2, yt - h2, zc + bev)])
    s = Part.makeLoft([lo, hi], True, True)
    s = s.fuse(Part.makeBox(2 * h2, 2 * h2, P.arca_t - bev, V(-h2, yt - h2, zc + bev)))
    s = s.cut(cyl(6.6, P.arca_t + 2, 0, yt, zc - 1))
    return _tilted(P, s.removeSplitter())


# ---------------------------------------------------------------- knob
def knob_m4(P):
    """Knob for an M4 socket cap: the head sits in the pocket and a printed
    3 mm hex pin drives its socket. Shown on the carriage lock."""
    yc = P.cam_dist + LOCK_OFF
    z0 = _rail_top(P) + CAR_T
    h = 10.0
    s = cyl(P.knob_d, h)
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        s = s.cut(cyl(6.0, h + 2, P.knob_d / 2.0 * math.cos(a), P.knob_d / 2.0 * math.sin(a), -1))
    s = s.cut(cyl(P.m4_head_d + 0.4, 4.2, 0, 0, -0.01))
    s = s.fuse(hex_prism(2.9, 2.2, 0, 0, 4.2 - 2.2))   # drives the 3 mm hex socket
    s.translate(V(0, yc, z0 + 0.5))
    return s.removeSplitter()


PARTS = {
    "camera_rail": (camera_rail, "PETG", "flat, slot up, turned 45 deg to fit the bed diagonal", [(0, 0, 1, 45)]),
    "camera_carriage": (camera_carriage, "PETG", "skirts down as modelled", None),
    "camera_column": (camera_column, "PETG", "on its side", (0, 1, 0, 90)),
    "head_block": (head_block, "PETG", "sleeve upright as modelled", None),
    "arca_clamp": (arca_clamp, "PETG", "upside down (jaw on the bed, ear up)", (1, 0, 0, 180)),
    "arca_jaw": (arca_jaw, "PETG", "upside down (tongue up)", (1, 0, 0, 180)),
    "arca_plate_test": (arca_plate_test, "PETG", "wide face down", None),
    "knob_m4": (knob_m4, "PETG", "print 4 (+2 for the lights later); pocket up", (1, 0, 0, 180)),
}

CLASH_SKIP = []


def _serr_keep(P, y, z, tilted=False):
    """Protected zone round a serrated tilt face (axis along X through y, z)."""
    d = P.serr_depth
    k = Part.makeCylinder(P.ear_d / 2.0 + 0.5, 2 * d + 1.0, V(-d - 0.5, y, z), V(1, 0, 0))
    return [_tilted(P, k) if tilted else k]


# edge finishing (lib/soften.py)
SOFTEN = {
    "camera_rail": {"r_foot": 3.0, "r_v": 4.0, "r_top": 2.0},
    "camera_carriage": {"r_v": 5.0, "r_top": 2.0},
    "head_block": {"r_v": 4.0, "protect": lambda P: _serr_keep(P, *tilt_axis(P))},
    "arca_clamp": {"r_v": 1.0, "r_top": 0.0, "protect": lambda P: _serr_keep(P, *tilt_axis(P), tilted=True)},
    "arca_jaw": {"r_v": 1.0, "r_top": 0.0},
    "arca_plate_test": {"r_v": 1.0, "r_top": 0.0},
}
