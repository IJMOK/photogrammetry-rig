"""Pitch stage: the whole turntable tilts about an X axis through the object
centre, carried by two cradle arms that pivot in two uprights. Modelled at
pitch 0 in the turntable frame (yaw axis Z, deck top z=0, camera +Y).

  cradle_arm_r / _l  bolt to the yaw housing's +/-X insert bosses (2x M3
                     each), run out under the platter (clearing the 250 mm
                     disc) and up to the pivot. M8 nut captive in the leg.
  upright_drive      +X side: 2x 608 on the M8 pivot bolt; carries the
                     planetary gearbox and the pitch motor on its outside
  upright_idle       -X side: 2x 608 on the M8 pivot bolt; KW11-3Z home
                     switch mount
  pl_sun             12T on the motor's D-shaft, grub screw
  pl_planet          18T x3 on printed pins
  pl_carrier         output plate + 3 pins + captive M8 bolt head
  pl_carrier_cap     plate screwed to the pin tips (M3 self-tapped)
  pl_ring_a / _b     48T herringbone ring split at the apex (so the planets
                     can go in), _b also holds the motor; 4x M3x40 through
                     both into inserts in the upright
  (home)             the idle arm's leg itself presses the KW11-3Z roller, or
                     hall_home_pitch (A3144) takes its place over a 6x3 magnet in the leg

The pivot bolt is the output shaft: carrier, bolt, the 608 inner races and
the arm are clamped into one stack, driven by the bolt head hex in the
carrier and the nut hex in the arm. The uprights stand on a base board
(any ~450 x 550 offcut of ply or MDF) with wood screws; the camera rail
screws to the same board.
"""
import math

import FreeCAD as App
import Part

from lib import gears
from lib.body import cyl, d_prism, hex_prism
from parts import turntable as tt

V = App.Vector

LEG_T = 12.0             # arm leg thickness (X)
UP_T = 16.0              # upright thickness: 2x 608 (7) + 2 mm lip
ARM_HW = 18.0            # arm half-width (Y): flat print face at +ARM_HW, = PIVOT_R
BEAM_H = 36.0
CH_FLANGE, CH_WEB, CH_WALL = 4.0, 3.0, 3.0   # C-channel beam
MAG_D, MAG_H = 6.3, 3.2   # 6x3 home magnet pocket
ARM_ZB = -44.0           # bottom of the arm (flat for printing)
PIVOT_R = 18.0
M8_HEAD_AF, M8_HEAD_H = 13.0, 5.3
M8_NUT_AF, M8_NUT_H = 13.0, 6.5
CAR_T = 7.0              # carrier output plate
CAP_T = 3.0
PIN_D = 7.0
RING_OD = 78.0
RING_BOLT_R = 34.0
GAP = 0.5


def axis_z(P):
    return tt._disc_z(P) + P.disc_t + P.obj_centre_h


def leg_x0(P):
    return P.platter_max_d / 2.0 + 8.0


def up_x0(P):
    return leg_x0(P) + LEG_T + 1.0


def swing_r(P):
    """Largest distance from the pitch axis of anything on the cradle."""
    x0, x1, y0, y1 = tt.housing_extent(P)
    zb = -P.housing_depth
    az = axis_z(P)
    return max(math.hypot(y, az - zb) for y in (y0, y1)) + 3.0


def base_z(P):
    return axis_z(P) - swing_r(P) - 4.0


def _xs(P):
    """X stations along the drive side, outwards from the upright face."""
    u1 = up_x0(P) + UP_T
    c0 = u1 + 1.0                         # carrier plate
    g0 = c0 + CAR_T + GAP                 # gear faces
    g1 = g0 + P.pl_w
    k0 = g1 + GAP                         # cap plate
    k1 = k0 + CAP_T
    wall0 = k1 + 6.0                      # sun collar room
    face = wall0 + 5.0                    # motor face
    return dict(u1=u1, c0=c0, g0=g0, g1=g1, gm=(g0 + g1) / 2.0, k0=k0, k1=k1,
                wall0=wall0, face=face)


def _to_x(shape, x0, P):
    """A Z-axis part with its base at z=0 -> along +X from x0 on the pitch axis."""
    shape.rotate(V(0, 0, 0), V(0, 1, 0), 90)
    shape.translate(V(x0, 0, axis_z(P)))
    return shape


def _xcyl(d, x0, x1, y, z):
    return Part.makeCylinder(d / 2.0, x1 - x0, V(x0, y, z), V(1, 0, 0))


def _hex_x(h, x0, y, z):
    h.rotate(V(0, 0, 0), V(0, 1, 0), 90)
    h.translate(V(x0, y, z))
    return h


# ---------------------------------------------------------------- cradle
def _arm(P):
    """+X arm; the -X arm is its mirror. v2 (9 Dec): one flat side at y = +ARM_HW
    so it prints lying on it (layers along the leg). The beam is a C-channel
    open on the -Y side (the top while printing); the leg is solid. M3 inserts
    in the pad take screws from inside the housing."""
    az = axis_z(P)
    x0 = P.housing_hw
    lx0 = leg_x0(P)
    lx1 = lx0 + LEG_T
    h = ARM_HW
    pad = Part.makeBox(12.0, h + 32.0, -14.0 - ARM_ZB, V(x0, -32.0, ARM_ZB))
    beam = Part.makeBox(lx1 - x0, 2 * h, BEAM_H, V(x0, -h, ARM_ZB))
    leg = Part.makeBox(LEG_T, 2 * h, az - ARM_ZB, V(lx0, -h, ARM_ZB))
    boss = _xcyl(2 * PIVOT_R, lx0, lx1, 0, az)
    face = _xcyl(14.0, lx1 - 0.01, lx1 + 1.0, 0, az)          # bears on the inner race only
    s = pad.fuse(beam).fuse(leg).fuse(boss).fuse(face)
    # C-channel: pocket from the -Y side, leaving flanges top + bottom and a web at +Y
    s = s.cut(Part.makeBox(lx0 - CH_WALL - (x0 + 12.0 + CH_WALL), 2 * h - CH_WEB + 0.01, BEAM_H - 2 * CH_FLANGE,
                           V(x0 + 12.0 + CH_WALL, -h - 0.01, ARM_ZB + CH_FLANGE)))
    for y in (5.0, -25.0):                                     # M3 inserts: screws come from inside the housing
        s = s.cut(_xcyl(P.insert_d, x0 - 0.01, x0 + P.insert_l + 1.0, y, -22.0))
    # home magnet (6x3) in the leg face that meets the switch roller / hall at pitch +90
    s = s.cut(Part.makeCylinder(MAG_D / 2.0, MAG_H, V((lx0 + lx1) / 2.0, -h - 0.01, az + HOME_SW_Y), V(0, 1, 0)))
    s = s.cut(_xcyl(P.m8_clear, lx0 - 1, lx1 + 2, 0, az))
    s = s.cut(_hex_x(hex_prism(M8_NUT_AF + 0.3, M8_NUT_H, 0, 0, 0, 30), lx0 - 0.01, 0, az))
    return s.removeSplitter()


def cradle_arm_r(P):
    return _arm(P)


def cradle_arm_l(P):
    return _arm(P).mirror(V(0, 0, 0), V(1, 0, 0))


# ---------------------------------------------------------------- uprights
def _upright(P, drive):
    az = axis_z(P)
    bz = base_z(P)
    x0 = up_x0(P)
    x1 = x0 + UP_T
    top = az + RING_OD / 2.0 if drive else az + 24.0
    # tapered plate in YZ, extruded along X
    hw_b, hw_t = 45.0, (RING_OD / 2.0 if drive else 24.0)
    pts = [V(x0, -hw_b, bz), V(x0, hw_b, bz), V(x0, hw_t, az), V(x0, hw_t, top),
           V(x0, -hw_t, top), V(x0, -hw_t, az), V(x0, -hw_b, bz)]
    s = Part.Face(Part.makePolygon(pts)).extrude(V(UP_T, 0, 0))
    if drive:
        s = s.fuse(_xcyl(RING_OD, x0, x1, 0, az))
    else:
        s = s.fuse(_xcyl(48.0, x0, x1, 0, az))
        # switch bracket reaching out towards -Y above the leg's sweep
        s = s.fuse(Part.makeBox(UP_T, 60.0, 22.0, V(x0, HOME_SW_Y - 18.0, az + SW_Z0 - 2.0)))
    # foot flange outboard (the arm swings inboard), wood-screw holes
    foot_l = 40.0
    s = s.fuse(Part.makeBox(foot_l, 2 * hw_b, 8.0, V(x1 - 0.01, -hw_b, bz)))
    for y in (-hw_b + 10, hw_b - 10):
        for x in (x1 + 12.0, x1 + foot_l - 10.0):
            s = s.cut(cyl(4.5, 10, x, y, bz - 1))
            s = s.cut(Part.makeCone(2.25, 4.75, 2.5, V(x, y, bz + 8.0 - 2.5)))
    # ribs between upright and foot: a 10 mm centre rib and two 6 mm side ribs
    # (clear of the wood screws at y +-35)
    for yc_, t_, h_ in ((0.0, 10.0, 90.0), (-22.0, 6.0, 70.0), (22.0, 6.0, 70.0)):
        rib = Part.Face(Part.makePolygon([V(x1 - 0.01, yc_ - t_ / 2, bz + 7.9), V(x1 + foot_l - 2, yc_ - t_ / 2, bz + 7.9),
                                          V(x1 - 0.01, yc_ - t_ / 2, bz + h_), V(x1 - 0.01, yc_ - t_ / 2, bz + 7.9)])).extrude(V(0, t_, 0))
        s = s.fuse(rib)
    # two 608s back to back with a 2 mm lip between them
    s = s.cut(_xcyl(P.b608_seat, x0 - 1, x0 + 7.0, 0, az))
    s = s.cut(_xcyl(P.b608_seat, x1 - 7.0, x1 + 1, 0, az))
    s = s.cut(_xcyl(19.0, x0, x1, 0, az))
    if drive:                                       # inserts for the ring bolts
        for k in range(4):
            a = math.radians(90 * k)
            s = s.cut(_xcyl(P.insert_d, x1 - P.insert_l, x1 + 1, RING_BOLT_R * math.cos(a), az + RING_BOLT_R * math.sin(a)))
    else:                                           # KW11-3Z home switch: 2 inserts in the bracket's inner face
        for dy in (-SW_HOLES / 2.0, SW_HOLES / 2.0):
            s = s.cut(_xcyl(P.insert_d, x0 - 1, x0 + P.insert_l, HOME_SW_Y + dy, az + HOME_SW_Z))
    return s.removeSplitter()


# KW11-3Z (27.8 x 15.9 x 10.3, 2x M3 holes 22.2 apart). It hangs from a
# bracket on the idle upright above the arm leg's sweep: at pitch ~88 the
# leg's top edge reaches the roller (home = pitch 90, approached upwards).
# Pitch +90 turns the platter top towards the camera (+Y); the leg then
# points along -Y.
SW_L, SW_H, SW_T, SW_HOLES = 27.8, 15.9, 10.3, 22.2
HOME_SW_Y = -60.0
HOME_SW_Z = 30.0          # hole line above the pitch axis
SW_Z0 = 22.0              # switch body bottom above the axis (roller below it); leg face at +ARM_HW at pitch 90


# A3144 hall (TO-92S "UA": 4.0 x 3.0 x 1.52, legs ~14) as the alternative to
# the KW11-3Z: same two inserts, same place. Branded face down towards the
# leg; legs bent 90 deg up out of the top. The magnet's SOUTH pole must face it
# (check with the sensor before gluing: IO19 goes LOW).
HALL_W, HALL_H, HALL_T = 4.0, 3.0, 1.52
HALL_SKIN = 0.4
HALL_GAP = 1.5            # carrier underside above the leg face at pitch 90


def hall_shaft(w=HALL_W, h=HALL_H, t=HALL_T, depth=20.0, c=0.3):
    """Vertical shaft for the sensor lying face down (body w x h horizontal),
    from the top; the caller places it."""
    return Part.makeBox(w + c, h + c, depth)


def hall_home_pitch(P):
    """Carrier for an A3144 in place of the KW11-3Z on the idle upright."""
    az = axis_z(P)
    x1 = up_x0(P)
    x0 = x1 - SW_T
    zb = az + ARM_HW + HALL_GAP
    zt = az + SW_Z0 + SW_H
    s = Part.makeBox(SW_T, SW_L, zt - zb, V(x0, HOME_SW_Y - SW_L / 2.0, zb))
    for dy in (-SW_HOLES / 2.0, SW_HOLES / 2.0):
        s = s.cut(_xcyl(P.m3_clear, x0 - 1, x1 + 1, HOME_SW_Y + dy, az + HOME_SW_Z))
    xs = leg_x0(P) + LEG_T / 2.0                          # over the magnet
    c = 0.3
    sh = hall_shaft(depth=zt - zb)
    sh.translate(V(xs - (HALL_H + c) / 2.0, HOME_SW_Y - (HALL_W + c) / 2.0, zb + HALL_SKIN))
    s = s.cut(sh)
    s = s.cut(Part.makeBox(6.0, 9.0, 4.0, V(xs - 3.0, HOME_SW_Y - 4.5, zt - 4.0 + 0.01)))   # solder joints + wires
    return s.mirror(V(0, 0, 0), V(1, 0, 0)).removeSplitter()


def upright_drive(P):
    return _upright(P, True)


def upright_idle(P):
    return _upright(P, False).mirror(V(0, 0, 0), V(1, 0, 0))


# ---------------------------------------------------------------- planetary
def _a_planet(P):
    return P.pl_mod * (P.pl_sun + P.pl_planet) / 2.0


def planet_angles(P):
    return [2 * math.pi * i / P.pl_n for i in range(P.pl_n)]


def planet_rotation(P, theta):
    """Planet spin so it meshes with the sun (sun unrotated, tooth at +Y... angle 0)."""
    zs, zp = P.pl_sun, P.pl_planet
    fs = (theta * zs / (2 * math.pi)) % 1.0
    return theta + math.pi + math.pi / zp + fs * 2 * math.pi / zp


# ring phase: planet 0 has a tooth gap facing outwards (zp even), so a ring
# tooth must face it: half a ring pitch (2D check: 0.09 mm on every mesh)


def _gear_x(shape, x0, P, spin=0.0, y=0.0, z=0.0):
    """Z-axis gear (base z=0) spun by `spin` rad about its own axis, then laid
    along +X at x0 with its centre at (y, axis_z + z)."""
    shape.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(spin))
    shape.rotate(V(0, 0, 0), V(0, 1, 0), 90)       # Z -> +X, (x,y)->( . , y), x -> -z
    shape.translate(V(x0, y, axis_z(P) + z))
    return shape


def pl_sun(P):
    X = _xs(P)
    g = gears.gear(P.pl_sun, P.pl_mod, P.pl_w, P.gear_pa, P.gear_backlash, P.helix_deg, +1)
    collar_h = X["wall0"] - X["g1"] - 0.5
    g = g.fuse(cyl(13.0, collar_h, 0, 0, P.pl_w - 0.01))
    g = g.cut(d_prism(P.dbore_d, P.shaft_flat + (P.dbore_d - P.shaft_d), P.pl_w + collar_h + 2, 0, 0, -1))
    zc = P.pl_w + collar_h / 2.0
    g = g.cut(Part.makeCylinder(P.m3_clear / 2.0, 10.0, V(0, 0, zc), V(1, 0, 0)))
    g = g.cut(Part.makeBox(2.7, 5.9, collar_h, V(3.6, -2.95, zc - 2.95)))
    return _gear_x(g, X["g0"], P).removeSplitter()


def _planet(P, i):
    X = _xs(P)
    th = planet_angles(P)[i]
    g = gears.gear(P.pl_planet, P.pl_mod, P.pl_w, P.gear_pa, P.gear_backlash, P.helix_deg, -1,
                   bore=PIN_D + P.tol_slide + P.tol_hole)
    a = _a_planet(P)
    # planet centre in the gear's own XY before the Z->X turn: (a cos th, a sin th);
    # after rotating about Y by 90: x->-z, so the centre lands at (y=a sin th, z=-a cos th)
    return _gear_x(g, X["g0"], P, planet_rotation(P, th), y=a * math.sin(th), z=-a * math.cos(th))


def pl_planet(P):
    return _planet(P, 0)


def _planet_pos(P, i):
    a = _a_planet(P)
    th = planet_angles(P)[i]
    return a * math.sin(th), axis_z(P) - a * math.cos(th)


def pl_carrier(P):
    X = _xs(P)
    az = axis_z(P)
    r = _a_planet(P) + PIN_D / 2.0 + 3.0
    s = _xcyl(2 * r, X["c0"], X["c0"] + CAR_T, 0, az)
    s = s.fuse(_xcyl(14.0, X["u1"] + 0.01, X["c0"] + 0.01, 0, az))      # bears on the inner race
    for i in range(P.pl_n):
        y, z = _planet_pos(P, i)
        s = s.fuse(_xcyl(PIN_D, X["c0"] + CAR_T - 0.01, X["k0"], y, z))
        s = s.fuse(_xcyl(PIN_D + 3.0, X["c0"] + CAR_T - 0.01, X["g0"], y, z))   # spacer under the planet
        s = s.cut(_xcyl(2.6, X["k0"] - 8.0, X["k0"] + 1, y, z))               # M3 self-tapping pilot
    s = s.cut(_xcyl(P.m8_clear, X["u1"] - 1, X["c0"] + CAR_T + 1, 0, az))
    s = s.cut(_hex_x(hex_prism(M8_HEAD_AF + 0.3, M8_HEAD_H + 0.2, 0, 0, 0, 30), X["c0"] + CAR_T - M8_HEAD_H - 0.2 + 0.01, 0, az))
    return s.removeSplitter()


def pl_carrier_cap(P):
    X = _xs(P)
    az = axis_z(P)
    r = _a_planet(P) + PIN_D / 2.0 + 3.0
    s = _xcyl(2 * r, X["k0"], X["k1"], 0, az)
    s = s.cut(_xcyl(16.0, X["k0"] - 1, X["k1"] + 1, 0, az))              # sun collar passes through
    for i in range(P.pl_n):
        y, z = _planet_pos(P, i)
        s = s.cut(_xcyl(P.m3_clear, X["k0"] - 1, X["k1"] + 1, y, z))
    return s.removeSplitter()


def _ring_full(P):
    X = _xs(P)
    g = gears.ring_gear(P.pl_ring, P.pl_mod, P.pl_w, RING_OD, P.gear_pa, P.gear_backlash, P.helix_deg, -1)
    return _gear_x(g, X["g0"], P, math.pi / P.pl_ring)


def _ring_bolts(P, x0, x1):
    az = axis_z(P)
    out = []
    for k in range(4):
        a = math.radians(90 * k)
        out.append(_xcyl(P.m3_clear, x0, x1, RING_BOLT_R * math.cos(a), az + RING_BOLT_R * math.sin(a)))
    return out


def pl_ring_a(P):
    """Inboard half: spacer from the upright face round the carrier plate,
    then the first half of the herringbone teeth."""
    X = _xs(P)
    az = axis_z(P)
    teeth = _ring_full(P).common(Part.makeBox(X["gm"] - X["g0"], 200, 200, V(X["g0"], -100, az - 100)))
    car_r = _a_planet(P) + PIN_D / 2.0 + 3.0
    sp = _xcyl(RING_OD, X["u1"], X["g0"] + 0.01, 0, az).cut(_xcyl(2 * car_r + 2.0, X["u1"] - 1, X["g0"] + 1, 0, az))
    s = teeth.fuse(sp)
    for b in _ring_bolts(P, X["u1"] - 1, X["gm"] + 1):
        s = s.cut(b)
    return s.removeSplitter()


def pl_ring_b(P):
    """Outboard half: the other half of the teeth, room for the cap plate
    and sun collar, then the end wall that the motor bolts to."""
    X = _xs(P)
    az = axis_z(P)
    teeth = _ring_full(P).common(Part.makeBox(X["g1"] - X["gm"], 200, 200, V(X["gm"], -100, az - 100)))
    car_r = _a_planet(P) + PIN_D / 2.0 + 3.0
    body = _xcyl(RING_OD, X["g1"] - 0.01, X["face"], 0, az)
    body = body.cut(_xcyl(2 * car_r + 2.0, X["g1"] - 1, X["wall0"], 0, az))
    body = body.cut(_xcyl(16.5, X["wall0"] - 1, X["face"] + 1, 0, az))                 # sun collar / shaft
    body = body.cut(_xcyl(P.nema_boss + 0.4, X["face"] - 2.2, X["face"] + 1, 0, az))   # motor boss
    hb = P.nema_bolt / 2.0
    for sy in (-1, 1):
        for sz in (-1, 1):
            body = body.cut(_xcyl(P.m3_clear, X["wall0"] - 1, X["face"] + 1, sy * hb, az + sz * hb))
    s = teeth.fuse(body)
    for b in _ring_bolts(P, X["gm"] - 1, X["face"] + 1):
        s = s.cut(b)
    return s.removeSplitter()


PARTS = {
    "cradle_arm_r": (cradle_arm_r, "PETG", "lying on its flat side (C-channel open upwards)", (1, 0, 0, -90)),
    "cradle_arm_l": (cradle_arm_l, "PETG", "lying on its flat side (C-channel open upwards; mirror of _r)", (1, 0, 0, -90)),
    "upright_drive": (upright_drive, "PETG", "on its inner face (608 seat down)", (0, 1, 0, -90)),
    "upright_idle": (upright_idle, "PETG", "on its inner face (608 seat down)", (0, 1, 0, 90)),
    "pl_sun": (pl_sun, "PETG", "collar up", (0, 1, 0, -90)),
    "pl_planet": (pl_planet, "PETG", "flat; print 3", (0, 1, 0, -90)),
    "pl_carrier": (pl_carrier, "PETG", "plate down, pins up", (0, 1, 0, -90)),
    "pl_carrier_cap": (pl_carrier_cap, "PETG", "flat", (0, 1, 0, -90)),
    "pl_ring_a": (pl_ring_a, "PETG", "upright-face side down", (0, 1, 0, -90)),
    "pl_ring_b": (pl_ring_b, "PETG", "motor face down", (0, 1, 0, 90)),
    "hall_home_pitch": (hall_home_pitch, "PETG", "as modelled (sensor skin on the bed); alternative to the KW11-3Z", None),
}


def vitamins(P):
    X = _xs(P)
    az = axis_z(P)
    out = {}
    m = Part.makeBox(P.nema_len, P.nema_face, P.nema_face, V(X["face"], -P.nema_face / 2.0, az - P.nema_face / 2.0))
    m = m.fuse(_xcyl(P.nema_boss, X["face"] - 2.0, X["face"] + 0.01, 0, az))
    shaft = d_prism(P.shaft_d, P.shaft_flat, P.nema_shaft_l, 0, 0, 0)
    shaft.rotate(V(0, 0, 0), V(0, 1, 0), -90)
    shaft.translate(V(X["face"] - 2.0 + 2.0, 0, az))
    out["nema17_pitch"] = m.fuse(shaft)
    for side in (1, -1):
        x0 = up_x0(P)
        for k, xa in enumerate((x0, x0 + UP_T - 7.0)):
            b = _xcyl(22.0, xa, xa + 7.0, 0, az).cut(_xcyl(8.0, xa - 1, xa + 8, 0, az))
            if side < 0:
                b = b.mirror(V(0, 0, 0), V(1, 0, 0))
            out[f"608_{'r' if side > 0 else 'l'}{k}"] = b
    sw = Part.makeBox(SW_T, SW_L, SW_H, V(up_x0(P) - SW_T, HOME_SW_Y - SW_L / 2.0, az + SW_Z0))
    out["kw11_home"] = sw.mirror(V(0, 0, 0), V(1, 0, 0))
    return out


# pairs that touch by design or are checked by 2D profile instead
CLASH_SKIP = [("pl_sun", "pl_planet"), ("pl_planet", "pl_ring_a"), ("pl_planet", "pl_ring_b"),
              ("pl_sun", "vit_nema17_pitch"), ("pl_planet", "pl_carrier"),
              ("hall_home_pitch", "vit_kw11_home")]          # alternatives: same place


# edge finishing (lib/soften.py): gears as drawn; upright feet sit in the ply pockets
SOFTEN = {"pl_sun": False, "pl_planet": False, "pl_ring_a": False, "pl_ring_b": False,
          "upright_drive": {"r_foot": 3.0, "r_v": 8.0, "r_top": 2.5},
          "upright_idle": {"r_foot": 3.0, "r_v": 8.0, "r_top": 2.5},
          "cradle_arm_r": {"r_v": 5.0, "r_top": 2.0}, "cradle_arm_l": {"r_v": 5.0, "r_top": 2.0},
          "hall_home_pitch": {"r_v": 1.5, "r_top": 0.8}}
