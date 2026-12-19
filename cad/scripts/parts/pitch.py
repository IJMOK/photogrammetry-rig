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
                     can go in), _b also holds the motor. 19 Dec (no M3x40s):
                     _a: 4x M3x20 SHCS at 0/90/180/270 into the upright's inserts,
                     heads in shallow seats + pockets in _b; _b: 4x M3x20 at 45 deg
                     from counterbores in the motor face into 4 inserts in _a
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
from lib import body as B
from lib.body import cyl, d_prism, hex_prism
from parts import turntable as tt

V = App.Vector

LEG_T = 12.0             # arm leg thickness (X)
UP_T = 15.4              # upright thickness: 2x 608 (7) + 1.4 mm lip; a 1.6 mm steel washer between the inner races is the stop
WASH_T = 1.6             # M8 steel washers: between the 608 inner races and under the carrier
WASH_OD = 14.0
BRG_PROUD = (WASH_T - (UP_T - 14.0)) / 2.0   # each 608 stands this far proud of its seat (0.1)
CH_ARM = 20.0            # arm leg/beam inside chamfer (swept clear: disc is 15 mm above its tip)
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
PIN_D = 6.0              # planet axles: 6 mm steel dowels (6x20..6x24) or printed pl_pin stand-ins (11 Dec, was printed 7 mm pins)
PIN_L = 20.0             # stand-in / dowel length: flush with the cap's outer face
PIN_PRESS = 0.1          # holes print this much under the pin (press); run a 6.0 drill through carrier + cap together if a pin goes in tight or crooked
PIN_BOSS_D = PIN_D + 6.0 # boss round each pin under the planet: 3 mm wall
RING_OD = 78.0
RING_BOLT_R = 35.0         # 34 -> 35: 1.7 mm wall to the tooth roots
GAP = 1.0                # spacer under each planet (pin-root fillet room)
REG_D, REG_H = 60.0, 1.0  # centring spigot on the upright face / rabbet at the ring split
LIP_R0, LIP_H = 38.0, 1.0
# ring fixing (19 Dec): M3x20 socket caps (head 5.5 x 3, 23 overall)
SHCS_HEAD_D, SHCS_HEAD_H, SHCS_L = 5.5, 3.0, 20.0
CB_D = SHCS_HEAD_D + 0.7      # counterbore / head pocket
RA_SEAT = 0.4                 # ring_a head seat depth: the upright's 6 mm insert hole caps it (tip 5.7 into it)
RB_CB = 5.0                   # ring_b motor-face counterbore depth -> tip 5.0 into ring_a's insert
MEMBRANE = 0.2                # one layer over each ring_b counterbore (prints face down): drill / poke it through

# print rotations (the 4th PARTS entry), needed here for teardrops / hex pockets
ROT = {"arm": (1, 0, 0, -90), "sun": (0, 1, 0, -90), "ring_b": (0, 1, 0, 90)}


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
    """Base board top: 4 mm under the tilt sweep, plus up_extra (taller uprights:
    room for the lens below the object centre, and for bigger builds)."""
    return axis_z(P) - swing_r(P) - 4.0 - P.up_extra


def _xs(P):
    """X stations along the drive side, outwards from the upright face."""
    u1 = up_x0(P) + UP_T
    c0 = u1 + BRG_PROUD + WASH_T          # carrier plate: steel washer between it and the inner race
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
def _prism(pts, ext):
    return Part.Face(Part.makePolygon(list(pts) + [pts[0]])).extrude(ext)


def _hex_pocket(af, depth, p, axis, up=None, lead=0.8, clear=0.3):
    """B.hex_pocket (vertex up, `clear` on the AF) plus the 45 deg lead-in on all six mouth edges as a RULED
    loft: the helper's smooth loft makes B-spline faces, which give the softened arm a junk bounding box."""
    body = B.hex_pocket(af, depth, p, axis, up, lead=0.0, through=0.0, clear=clear)
    a, u, sd = B._frame(axis, up if up is not None else (V(1, 0, 0) if abs(V(axis).x) < 0.9 else V(0, 1, 0)))
    R = (af + clear) / math.sqrt(3.0)
    Rl = ((af + clear) / 2.0 + lead) / math.sqrt(3.0) * 2.0

    def ring(rr, at):
        c = V(p) + a * at
        return Part.makePolygon([c + u * (rr * math.cos(math.radians(60 * i))) + sd * (rr * math.sin(math.radians(60 * i))) for i in range(7)])
    def pts(rr, at):
        c = V(p) + a * at
        return [c + u * (rr * math.cos(math.radians(60 * i))) + sd * (rr * math.sin(math.radians(60 * i))) for i in range(6)]
    big, small = pts(Rl, 0.0), pts(R, lead)
    faces = [Part.Face(Part.makePolygon([big[i], big[(i + 1) % 6], small[(i + 1) % 6], small[i], big[i]])) for i in range(6)]
    faces += [Part.Face(Part.makePolygon(big + [big[0]])), Part.Face(Part.makePolygon(small + [small[0]]))]
    cone = Part.makeSolid(Part.makeShell(faces))
    out = Part.Face(ring(Rl, -1.0)).extrude(a * 1.0)
    return body.fuse(cone).fuse(out).removeSplitter()


def _nut_pocket(P, sg):
    """M8 nut pocket in the leg's inner face, vertex up (sg = -1: the mirrored arm, built in place)."""
    return _hex_pocket(M8_NUT_AF, M8_NUT_H, V(sg * leg_x0(P), 0, axis_z(P)), V(sg, 0, 0), B.up_for(ROT["arm"]), lead=0.8, clear=0.3)


def _arm(P, nut=True):
    """+X arm; the -X arm is its mirror. v2 (9 Dec): one flat side at y = +ARM_HW
    so it prints lying on it (layers along the leg). The beam is a C-channel
    open on the -Y side (the top while printing); the leg is solid. M3 inserts
    in the pad take screws from inside the housing.
    v3 (10 Dec): 20 mm leg/beam inside chamfer, 3 mm chamfers in the channel,
    8 / 3 mm at the pad, 45 deg flat on the pivot end's bed quadrant, teardrop
    holes, hex pocket with a 0.8 mm lead-in."""
    az = axis_z(P)
    x0 = P.housing_hw
    lx0 = leg_x0(P)
    lx1 = lx0 + LEG_T
    h = ARM_HW
    up = B.up_for(ROT["arm"])
    pad = Part.makeBox(12.0, h + 32.0, -14.0 - ARM_ZB, V(x0, -32.0, ARM_ZB))
    beam = Part.makeBox(lx1 - x0, 2 * h, BEAM_H, V(x0, -h, ARM_ZB))
    leg = Part.makeBox(LEG_T, 2 * h, az - ARM_ZB, V(lx0, -h, ARM_ZB))
    boss = _xcyl(2 * PIVOT_R, lx0, lx1, 0, az)
    face = _xcyl(14.0, lx1 - 0.01, lx1 + 1.0 - BRG_PROUD, 0, az)      # bears on the inner race only
    s = pad.fuse(beam).fuse(leg).fuse(boss).fuse(face)
    bt = ARM_ZB + BEAM_H
    # leg/beam inside corner: 45 deg chamfer, full width (Rob: the "rife" corner)
    s = s.fuse(_prism([V(lx0 - CH_ARM, -h, bt - 0.01), V(lx0 + 0.01, -h, bt - 0.01), V(lx0 + 0.01, -h, bt + CH_ARM)], V(0, 2 * h, 0)))
    # pivot end: 45 deg flat on the bed-side (+Y) upper quadrant of the d36 boss
    t = PIVOT_R * math.cos(math.radians(45.0))
    zf = t - (h - t)
    s = s.fuse(_prism([V(lx0, 0, az), V(lx0, h, az), V(lx0, h, az + zf), V(lx0, t, az + t)], V(LEG_T, 0, 0)))
    # pad / flange inside corner: 8 mm on the bottom flange, 3 mm (the end wall) above it
    px = x0 + 12.0
    s = s.fuse(_prism([V(px - 0.01, -h + 0.01, ARM_ZB), V(px + 8.0, -h + 0.01, ARM_ZB), V(px - 0.01, -h - 8.0, ARM_ZB)], V(0, 0, CH_FLANGE)))
    s = s.fuse(_prism([V(px - 0.01, -h + 0.01, ARM_ZB + CH_FLANGE), V(px + CH_WALL, -h + 0.01, ARM_ZB + CH_FLANGE), V(px - 0.01, -h - CH_WALL, ARM_ZB + CH_FLANGE)],
                      V(0, 0, -14.0 - ARM_ZB - CH_FLANGE)))
    # C-channel: pocket from the -Y side, leaving flanges top + bottom and a web at +Y;
    # 3 mm chamfers on the pocket floor edges and the four corners
    pk = Part.makeBox(lx0 - CH_WALL - (x0 + 12.0 + CH_WALL), 2 * h - CH_WEB + 0.01, BEAM_H - 2 * CH_FLANGE,
                      V(x0 + 12.0 + CH_WALL, -h - 0.01, ARM_ZB + CH_FLANGE))
    ymin = -h - 0.01
    try:
        pk = pk.makeChamfer(3.0, [e for e in pk.Edges if e.CenterOfMass.y > ymin + 0.5])
    except Exception as ex:
        B.WARN.append(f"cradle_arm pocket chamfer failed: {ex}")
    s = B.cut_checked(s, pk, "arm channel")
    for y in (5.0, -25.0):                                     # M3 inserts: screws come from inside the housing
        s = B.cut_checked(s, B.teardrop(P.insert_d, P.insert_l + 1.01, V(x0 - 0.01, y, -22.0), V(1, 0, 0), up), "arm insert")
    # home magnet (6x3) in the leg face that meets the switch roller / hall at pitch +90
    s = B.cut_checked(s, Part.makeCylinder(MAG_D / 2.0, MAG_H, V((lx0 + lx1) / 2.0, -h - 0.01, az + HOME_SW_Y), V(0, 1, 0)), "arm magnet")
    s = B.cut_checked(s, B.teardrop(P.m8_clear, LEG_T + 3, V(lx0 - 1, 0, az), V(1, 0, 0), up), "arm M8")
    for c in _arm_tie_tools(P)[0]:
        s = B.cut_checked(s, c, "arm cable tie", 0.3)
    if nut:
        s = B.cut_checked(s, _nut_pocket(P, 1), "arm nut pocket", 0.4)
    return s.removeSplitter()


def cradle_arm_r(P):
    return _arm(P)


def cradle_arm_l(P):
    s = _arm(P, nut=False).mirror(V(0, 0, 0), V(1, 0, 0))
    return B.cut_checked(s, _nut_pocket(P, -1), "arm nut pocket", 0.4).removeSplitter()


# ---------------------------------------------------------------- cable ties
# 11 Dec (Rob: "nothing to clip the cables down"): cable-tie anchors for up to
# 4.8 mm ties. A pair of slots through a wall; the tie goes in one, round the
# cable, out the other. Where the tie's band crosses a face that something
# moves past (the arm leg 1 mm from the upright's inner face), it runs in a
# 1.6 mm groove so it sits below the face.
TIE_W, TIE_T, TIE_GROOVE = 5.0, 2.2, 1.6
TIE_PAIR = 6.0            # slot centres either side of the cable
TIE_EDGE = 11.0           # pair centre this far in from the upright's edge (4 mm wall outside the outer slot)
UP_HW_B = 45.0            # upright half width at the foot
IDLE_HW_T, IDLE_TOP = 30.0, 36.0   # idle plate: half width at/above the axis, top above the axis (was 24 / 24; 36: wall over the gate tie)
YAW_SLOT_Y, YAW_SLOT_Z, YAW_SLOT_W = 16.0, 20.0, 8.0   # idle upright: open slot from the +Y edge for the yaw cables
YAW_GATE_Y = 24.0         # gate tie across the slot's mouth (Rob 11 Dec: keeps the cable in): slots above + below
LEG_TIE_Z = (28.0, 75.0)  # arm leg ties: this far below the pitch axis, cable on the leg's flat +Y face
LEG_TIE_WALL = 3.5        # leg wall between the slot and the +Y face
BEAM_TIE_X = (60.0, 100.0)   # arm beam ties (cable inside the C-channel): x stations
BEAM_HOLE_X, BEAM_HOLE_D = 122.0, 8.0   # hole through the beam web: cable from the channel to the leg's +Y face


def _up_hw(P, drive, z):
    az, bz = axis_z(P), base_z(P)
    hw_t = RING_OD / 2.0 if drive else IDLE_HW_T
    if z >= az:
        return hw_t
    return UP_HW_B + (hw_t - UP_HW_B) * (z - bz) / (az - bz)


def _up_tie_zs(P, drive):
    """Tie heights on the upright's -Y edge (towards the base channel): pitch motor /
    home switch (+ yaw) cables down the outer face to the foot."""
    az, bz = axis_z(P), base_z(P)
    top = [az - 52.0, az - 100.0] if drive else [az + 6.0, az - 40.0, az - 86.0]
    return top + [bz + 60.0, bz + 25.0]


TILT_TICKS = (-30.0, -15.0, 0.0, 15.0)           # pitch marks near the idle upright's top edge, read against the counterweight's +Y edge
TICK_W, TICK_D = 0.8, 0.5


def _tilt_tick_tools(P):
    """(cuts, keep) on the idle upright's outer face, +X pre-mirror frame. At pitch p the counterweight
    (straight up at 0, CW_W wide) has its +Y (camera-side) edge at y = (z - az) tan p + (CW_W / 2) / cos p:
    the ticks sit where that edge crosses the middle of the tick band, so each shows beside the plate's
    edge when aligned. 0 is long."""
    az = axis_z(P)
    x1 = up_x0(P) + UP_T
    ztop = az + IDLE_TOP
    cuts, keep = [], []
    for a in TILT_TICKS:
        h = 9.0 if a == 0 else 5.0
        zm = ztop - 2.5 - 2.5                           # band 2.5 mm below the top edge (soften rounds the edge itself)
        y = (zm - az) * math.tan(math.radians(a)) + (CW_W / 2.0) / math.cos(math.radians(a))
        cuts.append(Part.makeBox(TICK_D + 1.0, TICK_W, h, V(x1 - TICK_D, y - TICK_W / 2.0, ztop - 2.5 - h)))
    keep.append(Part.makeBox(4.0, 2 * IDLE_HW_T + 4, 16.0, V(x1 - 2.0, -IDLE_HW_T - 2, ztop - 16.0)))
    return cuts, keep


def _up_tie_tools(P, drive):
    """(cuts, keep-sharp regions) for the upright's tie slots, in the +X (pre-mirror) frame."""
    x0 = up_x0(P)
    x1 = x0 + UP_T
    cuts, keep = [], []
    for z in _up_tie_zs(P, drive):
        yc = -(_up_hw(P, drive, z) - TIE_EDGE)
        for sy in (-1, 1):
            cuts.append(Part.makeBox(UP_T + 2, TIE_T, TIE_W, V(x0 - 1, yc + sy * TIE_PAIR - TIE_T / 2, z - TIE_W / 2)))
        # band groove across the inner face (the arm leg passes 1 mm away)
        cuts.append(Part.makeBox(TIE_GROOVE + 1, 2 * TIE_PAIR + TIE_T, TIE_W, V(x0 - 1, yc - TIE_PAIR - TIE_T / 2, z - TIE_W / 2)))
        keep.append(Part.makeBox(UP_T + 4, 2 * TIE_PAIR + TIE_T + 4, TIE_W + 4, V(x0 - 2, yc - TIE_PAIR - TIE_T / 2 - 2, z - TIE_W / 2 - 2)))
    if not drive:
        az = axis_z(P)
        z0 = az + YAW_SLOT_Z
        slot = Part.makeBox(UP_T + 2, IDLE_HW_T - YAW_SLOT_Y + 1, YAW_SLOT_W, V(x0 - 1, YAW_SLOT_Y, z0 - YAW_SLOT_W / 2))
        slot = slot.fuse(_xcyl(YAW_SLOT_W, x0 - 1, x1 + 1, YAW_SLOT_Y, z0))
        cuts.append(slot)
        # gate tie: a slot above and below the mouth, the band crosses the mouth on both faces
        gz = YAW_SLOT_W / 2.0 + 2.5 + TIE_T / 2.0
        for sz in (-1, 1):
            cuts.append(Part.makeBox(UP_T + 2, TIE_W, TIE_T, V(x0 - 1, YAW_GATE_Y - TIE_W / 2, z0 + sz * gz - TIE_T / 2)))
        cuts.append(Part.makeBox(TIE_GROOVE + 1, TIE_W, 2 * gz + TIE_T, V(x0 - 1, YAW_GATE_Y - TIE_W / 2, z0 - gz - TIE_T / 2)))
        keep.append(Part.makeBox(UP_T + 4, IDLE_HW_T - YAW_SLOT_Y + 8, 2 * gz + TIE_T + 4, V(x0 - 2, YAW_SLOT_Y - YAW_SLOT_W / 2 - 2, z0 - gz - TIE_T / 2 - 2)))
    return cuts, keep


def _arm_tie_tools(P):
    """(cuts, keep-sharp regions) for the arm's tie slots, +X arm frame. The yaw cables
    lie in the beam's C-channel (open -Y), go through the web near the leg, then up the
    leg's flat +Y face; they leave the leg about 28 mm below the pivot and loop up to
    the idle upright's slot above the axis, a region the leg never sweeps."""
    az = axis_z(P)
    lx0 = leg_x0(P)
    lx1 = lx0 + LEG_T
    h = ARM_HW
    cuts, keep = [], []
    for dz in LEG_TIE_Z:
        z = az - dz
        y0 = h - LEG_TIE_WALL - TIE_T
        cuts.append(Part.makeBox(LEG_T + 2, TIE_T, TIE_W, V(lx0 - 1, y0, z - TIE_W / 2)))
        # band grooves on both X faces, slot to the +Y edge (outer: the upright is 1 mm away)
        for gx in (lx0 - 1, lx1 - TIE_GROOVE):
            cuts.append(Part.makeBox(TIE_GROOVE + 1, LEG_TIE_WALL + TIE_T + 1, TIE_W, V(gx, y0, z - TIE_W / 2)))
        keep.append(Part.makeBox(LEG_T + 4, LEG_TIE_WALL + TIE_T + 4, TIE_W + 4, V(lx0 - 2, y0 - 2, z - TIE_W / 2 - 2)))
    zc = ARM_ZB + BEAM_H / 2.0
    for x in BEAM_TIE_X:
        for sz in (-1, 1):
            cuts.append(Part.makeBox(TIE_W, CH_WEB + 2, TIE_T, V(x - TIE_W / 2, h - CH_WEB - 1, zc + sz * TIE_PAIR - TIE_T / 2)))
        keep.append(Part.makeBox(TIE_W + 4, CH_WEB + 4, 2 * TIE_PAIR + TIE_T + 4, V(x - TIE_W / 2 - 2, h - CH_WEB - 2, zc - TIE_PAIR - TIE_T / 2 - 2)))
    cuts.append(Part.makeCylinder(BEAM_HOLE_D / 2.0, CH_WEB + 2, V(BEAM_HOLE_X, h - CH_WEB - 1, zc), V(0, 1, 0)))
    keep.append(Part.makeCylinder(BEAM_HOLE_D / 2.0 + 2, CH_WEB + 4, V(BEAM_HOLE_X, h - CH_WEB - 2, zc), V(0, 1, 0)))
    return cuts, keep


# ---------------------------------------------------------------- uprights
def _upright(P, drive):
    az = axis_z(P)
    bz = base_z(P)
    x0 = up_x0(P)
    x1 = x0 + UP_T
    top = az + RING_OD / 2.0 if drive else az + IDLE_TOP
    # tapered plate in YZ, extruded along X
    hw_b, hw_t = UP_HW_B, (RING_OD / 2.0 if drive else IDLE_HW_T)
    pts = [V(x0, -hw_b, bz), V(x0, hw_b, bz), V(x0, hw_t, az), V(x0, hw_t, top),
           V(x0, -hw_t, top), V(x0, -hw_t, az), V(x0, -hw_b, bz)]
    s = Part.Face(Part.makePolygon(pts)).extrude(V(UP_T, 0, 0))
    # R8 on the plate's two top corners (explicit: soften's r_v fails on this part and leaves bad edges)
    try:
        s = s.makeFillet(8.0, [e for e in s.Edges if abs(e.CenterOfMass.z - top) < 0.01 and abs(e.Length - UP_T) < 0.01])
    except Exception as ex:
        B.WARN.append(f"upright top corner round failed: {ex}")
    if drive:
        s = s.fuse(_xcyl(RING_OD, x0, x1, 0, az))
    else:
        s = s.fuse(_xcyl(48.0, x0, x1, 0, az))
        # switch bracket reaching out towards -Y above the leg's sweep
        s = s.fuse(Part.makeBox(UP_T, 60.0 + STOP_EXT, 22.0, V(x0, HOME_SW_Y - 18.0 - STOP_EXT, az + SW_Z0 - 2.0)))
    # foot flange outboard (the arm swings inboard), wood-screw holes
    foot_l = 40.0
    foot = Part.makeBox(foot_l, 2 * hw_b, 8.0, V(x1 - 0.01, -hw_b, bz))
    # R3 on the foot's two outer corners (they drop into the ply pockets; done here, not by soften's r_foot)
    foot = foot.makeFillet(3.0, [e for e in foot.Edges if abs(e.CenterOfMass.x - (x1 - 0.01 + foot_l)) < 0.01 and abs(e.Length - 8.0) < 0.01])
    s = s.fuse(foot)
    # foot/plate inside corner: 8 mm chamfer, trimmed to the tapered plate outline
    wedge = Part.Face(Part.makePolygon([V(x1 - 0.01, -hw_b, bz + 7.99), V(x1 + 7.0, -hw_b, bz + 7.99),
                                        V(x1 - 0.01, -hw_b, bz + 15.99), V(x1 - 0.01, -hw_b, bz + 7.99)])).extrude(V(0, 2 * hw_b, 0))
    outline = Part.Face(Part.makePolygon(pts)).extrude(V(UP_T + foot_l, 0, 0))
    s = s.fuse(wedge.common(outline))
    up = V(1, 0, 0)                                   # print +Z in this (pre-mirror) frame: outer face up, inner face on the bed
    for y in (-hw_b + 10, hw_b - 10):
        # inner screw clear of the 8 mm foot/plate chamfer (x1..x1+7): seat r 4.75 + 1.25 web
        for x in (x1 + 13.0, x1 + foot_l - 10.0):
            s = B.cut_checked(s, B.teardrop(4.5, 10, V(x, y, bz - 1), V(0, 0, 1), up), "upright wood screw")
            # 90 deg countersink, round so the csk head seats all round, teardrop roof (horizontal in print)
            s = B.cut_checked(s, B.teardrop_cone(2.25, 4.75 + 0.01, 2.51, V(x, y, bz + 8.0 - 2.5), V(0, 0, 1), up), "upright countersink", 0.3)
    # ribs between upright and foot: a 10 mm centre rib and two 6 mm side ribs
    # (clear of the wood screws at y +-35)
    for yc_, t_, h_ in ((0.0, 10.0, 90.0), (-22.0, 6.0, 70.0), (22.0, 6.0, 70.0)):
        rib = Part.Face(Part.makePolygon([V(x1 - 0.01, yc_ - t_ / 2, bz + 7.9), V(x1 + foot_l - 2, yc_ - t_ / 2, bz + 7.9),
                                          V(x1 - 0.01, yc_ - t_ / 2, bz + h_), V(x1 - 0.01, yc_ - t_ / 2, bz + 7.9)])).extrude(V(0, t_, 0))
        s = s.fuse(rib)
    if drive:                                       # d60 x 1 spigot centres ring_a on the upright
        s = s.fuse(_xcyl(REG_D, x1 - 0.01, x1 + REG_H, 0, az))
    # two 608s back to back with a 1.4 mm lip between them (a steel washer is the real stop);
    # 0.4 mm lead-in at the bed-side (x0) seat mouth against elephant foot
    s = s.cut(_xcyl(P.b608_seat, x0 - 1, x0 + 7.0, 0, az))
    s = s.cut(Part.makeCone(P.b608_seat / 2.0 + 0.4, P.b608_seat / 2.0, 0.4, V(x0 - 0.01, 0, az), V(1, 0, 0)))
    s = s.cut(_xcyl(P.b608_seat, x1 - 7.0, x1 + 1, 0, az))
    s = s.cut(_xcyl(19.0, x0, x1, 0, az))
    if drive:                                       # inserts for the ring bolts
        for k in range(4):
            a = math.radians(90 * k)
            s = s.cut(_xcyl(P.insert_d, x1 - P.insert_l, x1 + 1, RING_BOLT_R * math.cos(a), az + RING_BOLT_R * math.sin(a)))
    else:                                           # KW11-3Z home switch: 2 inserts in the bracket's inner face (bed side)
        for dy in (-SW_HOLES / 2.0, SW_HOLES / 2.0):
            s = s.cut(_xcyl(P.insert_d, x0 - 1, x0 + P.insert_l, HOME_SW_Y + dy, az + HOME_SW_Z))
            s = s.cut(Part.makeCone(P.insert_d / 2.0 + 0.4, P.insert_d / 2.0, 0.4, V(x0 - 0.01, HOME_SW_Y + dy, az + HOME_SW_Z), V(1, 0, 0)))
        for z in _stop_screw_zs(P):              # pitch_stop: 2 inserts in the bracket's inner face
            s = s.cut(_xcyl(P.insert_d, x0 - 1, x0 + P.insert_l, STOP_Y, z))
            s = s.cut(Part.makeCone(P.insert_d / 2.0 + 0.4, P.insert_d / 2.0, 0.4, V(x0 - 0.01, STOP_Y, z), V(1, 0, 0)))
    for c in _up_tie_tools(P, drive)[0]:
        s = B.cut_checked(s, c, "upright cable tie", 0.1)   # the gate groove is mostly the open slot
    if not drive:
        for c in _tilt_tick_tools(P)[0]:
            s = B.cut_checked(s, c, "tilt tick", 0.2)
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
HALL_GAP = 4.0            # carrier underside above the leg face at pitch 90 (was 1.5: 1.2 deg of overtravel; now ~4 deg)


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
        s = B.cut_checked(s, B.teardrop(P.m3_clear, SW_T + 2, V(x0 - 1, HOME_SW_Y + dy, az + HOME_SW_Z), V(1, 0, 0), B.up_for(None)), "hall M3")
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


# ---------------------------------------------------------------- pitch stop (bumper)
# 11 Dec (Rob): a modelled soft stop behind the firmware's 92 deg cap. The leg's
# -Y face meets a 2 mm rubber pad under `pitch_stop` at STOP_DEG, before the
# KW11-3Z body (hit at ~95). The block screws to the idle upright's bracket
# (extended STOP_EXT towards -Y), beyond the switch, over the leg.
STOP_DEG = 91.6         # rubber touches here; the block itself ~92.8 (rubber flat), KW11 body 93.1; firmware cap 91
STOP_RUB = 2.0            # self-adhesive rubber bumper, stuck on the block's underside
STOP_EXT = 20.0           # bracket extension past the switch
STOP_Y0, STOP_Y1 = -94.0, -82.0
STOP_Y = (STOP_Y0 + STOP_Y1) / 2.0


def _stop_face_z(P):
    """Underside of the block: the leg face's far corner (s = -STOP_Y0) touches the rubber at STOP_DEG."""
    d = math.radians(STOP_DEG - 90.0)
    return axis_z(P) + ARM_HW * math.cos(d) + (-STOP_Y0) * math.sin(d) + STOP_RUB


def _stop_screw_zs(P):
    az = axis_z(P)
    top = az + SW_Z0 + 20.0
    return (top - 11.0, top - 4.5)


def _pitch_stop(P):
    """+X (pre-mirror) frame: the block sits between the bracket's inner face and the leg's inner face line."""
    az = axis_z(P)
    x0 = up_x0(P)
    xi = leg_x0(P) + 1.0
    zb = _stop_face_z(P)
    top = az + SW_Z0 + 20.0
    s = Part.makeBox(x0 - xi, STOP_Y1 - STOP_Y0, top - zb, V(xi, STOP_Y0, zb))
    for z in _stop_screw_zs(P):
        s = s.cut(_xcyl(P.m3_clear, xi - 1, x0 + 1, STOP_Y, z))
        s = s.cut(_xcyl(6.2, xi - 1, xi + 3.0, STOP_Y, z))        # M3 head counterbore (inboard face)
    return s.removeSplitter()


def pitch_stop(P):
    return _pitch_stop(P).mirror(V(0, 0, 0), V(1, 0, 0))


# ---------------------------------------------------------------- counterweight
# 11 Dec (Rob): balances part of the cradle (CoG ~105 mm below the axis, see
# python tools/cad.py balance). An arm on the idle pivot, outboard of the
# upright, keyed to the M8 bolt head (the bolt turns with the cradle: its nut
# is captive in the arm), pointing straight up at pitch 0. Its end takes an
# M8 bolt with a stack of M8 x 30 penny washers (cw_mass). It stands CW_STAND
# off the upright so the cables on the upright's outer face pass under it.
CW_STAND = 8.0            # plate's inner face off the upright's outer face
CW_T = 6.0                # plate thickness
CW_W = 20.0
CW_HUB_D = 28.0
M8_HEAD_AF, M8_HEAD_H = 13.0, 5.3


def _cw_x(P):
    x1 = up_x0(P) + UP_T
    c0 = x1 + BRG_PROUD                  # outer 608 inner race face
    c1 = x1 + CW_STAND + CW_T            # outer face (on the bed)
    return c0, c1


def _counterweight(P):
    az = axis_z(P)
    c0, c1 = _cw_x(P)
    r = P.cw_r
    s = _xcyl(14.0, c0, c0 + 1.0, 0, az)                                  # bears on the inner race only
    s = s.fuse(_xcyl(CW_HUB_D, c0 + 1.0, c1, 0, az))
    s = s.fuse(Part.makeBox(CW_T, CW_W, r, V(c1 - CW_T, -CW_W / 2.0, az)))
    s = s.fuse(_xcyl(26.0, c1 - CW_T, c1, 0, az + r))
    s = s.removeSplitter()
    s = B.cut_checked(s, _xcyl(P.m8_clear, c0 - 1, c1 + 1, 0, az), "cw pivot hole")
    s = B.cut_checked(s, _hex_pocket(M8_HEAD_AF, M8_HEAD_H + 0.5, V(c1, 0, az), V(-1, 0, 0), V(0, 0, 1), lead=0.6, clear=0.3), "cw bolt head", 0.4)
    s = B.cut_checked(s, _xcyl(P.m8_clear, c1 - CW_T - 1, c1 + 1, 0, az + r), "cw weight bolt")
    return s.removeSplitter()


def counterweight(P):
    return _counterweight(P).mirror(V(0, 0, 0), V(1, 0, 0))


def cw_weights(P):
    """The washer stack (M8 x 30 x 1.5 steel penny washers, ~7.7 g each) outboard of the arm end, for the sweep."""
    az = axis_z(P)
    _, c1 = _cw_x(P)
    n = max(1, round(P.cw_mass / 7.7))
    s = Part.makeCylinder(15.0, n * 1.5 + 8.0, V(c1, 0, az + P.cw_r), V(1, 0, 0))
    return s.mirror(V(0, 0, 0), V(1, 0, 0))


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
    # radial grub: self-tapping M3 straight into the collar (pilot 2.5, 4 mm of wall); no nut trap
    zc = P.pl_w + collar_h / 2.0
    g = _gear_x(g, X["g0"], P)
    up = B.up_for(ROT["sun"])
    g = B.cut_checked(g, B.teardrop(2.5, 10.0, V(X["g0"] + zc, 0, axis_z(P)), V(0, 0, -1), up), "sun grub", 0.3)
    return g.removeSplitter()


def _planet(P, i):
    X = _xs(P)
    th = planet_angles(P)[i]
    g = gears.gear(P.pl_planet, P.pl_mod, P.pl_w, P.gear_pa, P.gear_backlash, P.helix_deg, -1,
                   bore=PIN_D + P.pin_clear + P.hole_shrink)
    rb = (PIN_D + P.pin_clear + P.hole_shrink) / 2.0          # 1 mm lead-in both ends of the bore (matches the pin-root fillet)
    g = g.cut(Part.makeCone(rb + 1.01, rb, 1.01, V(0, 0, -0.01), V(0, 0, 1)))
    g = g.cut(Part.makeCone(rb, rb + 1.01, 1.01, V(0, 0, P.pl_w - 1.0), V(0, 0, 1)))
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
    """Plate flat on the bed (no spigot: the 1.6 mm steel washer sits between plate and inner race)."""
    X = _xs(P)
    az = axis_z(P)
    r = _a_planet(P) + PIN_D / 2.0 + 3.0
    s = _xcyl(2 * r, X["c0"], X["c0"] + CAR_T, 0, az)
    # two 14 mm wide holding flats on the rim (vice with soft jaws instead of pliers on the pins)
    fy = math.sqrt(r * r - 7.0 ** 2)
    for sg in (1, -1):
        s = s.cut(Part.makeBox(CAR_T + 2, r, 14.0, V(X["c0"] - 1, fy if sg > 0 else -fy - r, az - 7.0)))
    for i in range(P.pl_n):
        y, z = _planet_pos(P, i)
        s = s.fuse(_xcyl(PIN_BOSS_D, X["c0"] + CAR_T - 0.01, X["g0"], y, z))   # spacer boss under the planet
    for i in range(P.pl_n):                       # blind press holes: the pin is held here and in the cap (both ends)
        y, z = _planet_pos(P, i)
        s = B.cut_checked(s, _xcyl(_pin_hole_d(P), _pin_x0(P), X["g0"] + 1, y, z), "planet pin hole")
    s = s.cut(_xcyl(P.m8_clear, X["u1"] - 1, X["c0"] + CAR_T + 1, 0, az))
    s = B.cut_checked(s, _hex_pocket(M8_HEAD_AF, M8_HEAD_H + 0.2, V(X["c0"] + CAR_T, 0, az), V(-1, 0, 0), None, lead=0.8, clear=0.3), "carrier head", 0.4)
    return s.removeSplitter()


def pl_carrier_cap(P):
    X = _xs(P)
    az = axis_z(P)
    r = _a_planet(P) + PIN_D / 2.0 + 3.0
    s = _xcyl(2 * r, X["k0"], X["k1"], 0, az)
    s = s.cut(_xcyl(16.0, X["k0"] - 1, X["k1"] + 1, 0, az))              # sun collar passes through
    for i in range(P.pl_n):
        y, z = _planet_pos(P, i)
        s = s.cut(_xcyl(_pin_hole_d(P), X["k0"] - 1, X["k1"] + 1, y, z))   # press onto the pin tips (a drop of CA if loose)
    return s.removeSplitter()


def _pin_hole_d(P):
    return PIN_D - PIN_PRESS + P.hole_shrink


def _pin_x0(P):
    """Pin's inner end: PIN_L back from the cap's outer face (floor under it in the carrier plate)."""
    return _xs(P)["k1"] - PIN_L


def _pin_at(P, i, d):
    y, z = _planet_pos(P, i)
    p = _xcyl(d, _pin_x0(P), _pin_x0(P) + PIN_L, y, z)
    return p


def pl_pin(P):
    """Printed stand-in for a 6x20 steel dowel (print 3; drawn tol_pin oversize so it prints at 6.0).
    0.4 mm chamfer each end for the press."""
    p = _pin_at(P, 0, PIN_D + P.tol_pin)
    try:
        p = p.makeChamfer(0.4, [e for e in p.Edges if e.Curve.__class__.__name__ == "Circle"])
    except Exception as ex:
        B.WARN.append(f"pl_pin chamfer failed: {ex}")
    return p


def _ring_full(P):
    X = _xs(P)
    g = gears.ring_gear(P.pl_ring, P.pl_mod, P.pl_w, RING_OD, P.gear_pa, P.gear_backlash, P.helix_deg, -1)
    return _gear_x(g, X["g0"], P, math.pi / P.pl_ring)


def _ring_yz(P, phase):
    """(y, z) of the 4 ring screws: phase 0 = ring_a -> upright (0/90/180/270), 45 = ring_b -> ring_a."""
    az = axis_z(P)
    return [(RING_BOLT_R * math.cos(math.radians(phase + 90 * k)), az + RING_BOLT_R * math.sin(math.radians(phase + 90 * k)))
            for k in range(4)]


def pl_ring_a(P):
    """Inboard half: spacer from the upright face round the carrier plate,
    then the first half of the herringbone teeth."""
    X = _xs(P)
    az = axis_z(P)
    teeth = _ring_full(P).common(Part.makeBox(X["gm"] - X["g0"], 200, 200, V(X["g0"], -100, az - 100)))
    car_r = _a_planet(P) + PIN_D / 2.0 + 3.0
    sp = _xcyl(RING_OD, X["u1"], X["g0"] + 0.01, 0, az).cut(_xcyl(2 * car_r + 2.0, X["u1"] - 1, X["g0"] + 1, 0, az))
    sp = sp.cut(_xcyl(REG_D + 0.4, X["u1"] - 1, X["u1"] + REG_H + 0.2, 0, az))     # rabbet over the upright's d60 spigot
    s = teeth.fuse(sp)
    # 1 mm lip at the split: ring_b has the matching recess, so the two halves can't slip
    lip = _xcyl(RING_OD, X["gm"] - 0.01, X["gm"] + LIP_H, 0, az).cut(_xcyl(2 * LIP_R0, X["gm"] - 1, X["gm"] + 2, 0, az))
    s = s.fuse(lip)
    for y, z in _ring_yz(P, 0):                     # M3x20 into the upright's inserts; head seat (+ room through the lip)
        s = s.cut(_xcyl(P.m3_clear, X["u1"] - 1, X["gm"] + 1, y, z))
        s = s.cut(_xcyl(CB_D, X["gm"] - RA_SEAT, X["gm"] + LIP_H + 1, y, z))
    for y, z in _ring_yz(P, 45):                    # inserts for ring_b's screws (gm face is up when printing)
        s = s.cut(_xcyl(P.insert_d, X["gm"] - P.insert_l, X["gm"] + LIP_H + 1, y, z))
        s = s.cut(Part.makeCone(P.insert_d / 2.0, P.insert_d / 2.0 + 0.4, 0.4, V(X["gm"] - 0.4 + 0.01, y, z), V(1, 0, 0)))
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
    r_in = car_r + 1.0                                                                 # 2 mm chamfer at the cup floor
    body = body.fuse(_xcyl(2 * r_in, X["wall0"] - 2.0, X["wall0"] + 0.01, 0, az).cut(
        Part.makeCone(r_in, r_in - 2.0, 2.0, V(X["wall0"] - 2.0, 0, az), V(1, 0, 0))))
    body = body.cut(_xcyl(16.5, X["wall0"] - 1, X["face"] + 1, 0, az))                 # sun collar / shaft
    body = body.cut(_xcyl(P.nema_boss + 0.4, X["face"] - 2.2, X["face"] + 1, 0, az))   # motor boss
    body = body.cut(Part.makeCone((P.nema_boss + 0.4) / 2.0, (P.nema_boss + 0.4) / 2.0 + 0.4, 0.4, V(X["face"] - 0.4, 0, az), V(1, 0, 0)))   # bed-side lead-in
    hb = P.nema_bolt / 2.0
    for sy in (-1, 1):
        for sz in (-1, 1):
            body = body.cut(_xcyl(P.m3_clear, X["wall0"] - 1, X["face"] + 1, sy * hb, az + sz * hb))
    s = teeth.fuse(body)
    s = s.cut(_xcyl(80.0, X["gm"] - 0.01, X["gm"] + LIP_H + 0.2, 0, az).cut(
        _xcyl(2 * (LIP_R0 - 0.2), X["gm"] - 1, X["gm"] + 3, 0, az)))             # recess for ring_a's lip
    for y, z in _ring_yz(P, 0):                     # pockets for ring_a's screw heads
        s = s.cut(_xcyl(CB_D, X["gm"] - 1, X["gm"] - RA_SEAT + SHCS_HEAD_H + 0.4, y, z))
    for y, z in _ring_yz(P, 45):                    # M3x20 from motor-face counterbores into ring_a's inserts
        s = s.cut(_xcyl(P.m3_clear, X["gm"] - 1, X["face"] - RB_CB - MEMBRANE, y, z))
        s = s.cut(_xcyl(CB_D, X["face"] - RB_CB, X["face"] + 1, y, z))
        s = s.cut(Part.makeCone(CB_D / 2.0, CB_D / 2.0 + 0.4, 0.4, V(X["face"] - 0.4 + 0.01, y, z), V(1, 0, 0)))   # bed-side lead-in
    # d6 access hole for the sun grub screw, horizontal towards +Y (the 45 deg lines now carry ring_b's screws)
    xc = X["g1"] + (X["wall0"] - X["g1"] - 0.5) / 2.0
    d = V(0, 1, 0)
    s = B.cut_checked(s, B.teardrop(6.0, 45.0, V(xc, 0, az), d, B.up_for(ROT["ring_b"])), "ring_b grub access", 0.15)
    return s.removeSplitter()


PARTS = {
    "cradle_arm_r": (cradle_arm_r, "PETG", "lying on its flat side (C-channel open upwards)", (1, 0, 0, -90)),
    "cradle_arm_l": (cradle_arm_l, "PETG", "lying on its flat side (C-channel open upwards; mirror of _r)", (1, 0, 0, -90)),
    "upright_drive": (upright_drive, "PETG", "on its inner face (608 seat down)", (0, 1, 0, -90)),
    "upright_idle": (upright_idle, "PETG", "on its inner face (608 seat down)", (0, 1, 0, 90)),
    "pl_sun": (pl_sun, "PETG", "collar up", (0, 1, 0, -90)),
    "pl_planet": (pl_planet, "PETG", "flat; print 3", (0, 1, 0, -90)),
    "pl_carrier": (pl_carrier, "PETG", "plate down, pin bosses up", (0, 1, 0, -90)),
    "pl_pin": (pl_pin, "PETG", "standing up (brim); print 3, stand-ins for 6x20 steel dowels", (0, 1, 0, -90)),
    "pl_carrier_cap": (pl_carrier_cap, "PETG", "flat", (0, 1, 0, -90)),
    "pl_ring_a": (pl_ring_a, "PETG", "upright-face side down", (0, 1, 0, -90)),
    "pl_ring_b": (pl_ring_b, "PETG", "motor face down", (0, 1, 0, 90)),
    "hall_home_pitch": (hall_home_pitch, "PETG", "as modelled (sensor skin on the bed); alternative to the KW11-3Z", None),
    "pitch_stop": (pitch_stop, "PETG", "bracket face down (counterbores up); 2 mm rubber bumper on the underside", (0, 1, 0, -90)),
    "counterweight": (counterweight, "PETG", "outer face down (bolt-head pocket on the bed); 4 walls, 40 % infill", (0, 1, 0, -90)),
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
        tag = "r" if side > 0 else "l"
        for k, xa in enumerate((x0 - BRG_PROUD, x0 + UP_T - 7.0 + BRG_PROUD)):
            b = _xcyl(22.0, xa, xa + 7.0, 0, az).cut(_xcyl(8.0, xa - 1, xa + 8, 0, az))
            if side < 0:
                b = b.mirror(V(0, 0, 0), V(1, 0, 0))
            out[f"608_{tag}{k}"] = b
        w = _xcyl(WASH_OD, x0 + 7.0 - BRG_PROUD, x0 + 7.0 - BRG_PROUD + WASH_T, 0, az).cut(_xcyl(8.4, x0, x0 + UP_T, 0, az))
        out[f"washer_mid_{tag}"] = w if side > 0 else w.mirror(V(0, 0, 0), V(1, 0, 0))
    out["washer_carrier"] = _xcyl(WASH_OD, X["u1"] + BRG_PROUD, X["u1"] + BRG_PROUD + WASH_T, 0, az).cut(_xcyl(8.4, X["u1"], X["c0"] + 1, 0, az))
    sw = Part.makeBox(SW_T, SW_L, SW_H, V(up_x0(P) - SW_T, HOME_SW_Y - SW_L / 2.0, az + SW_Z0))
    out["kw11_home"] = sw.mirror(V(0, 0, 0), V(1, 0, 0))
    out["planet_pins"] = Part.makeCompound([_pin_at(P, i, PIN_D) for i in range(P.pl_n)])
    return out


# pairs that touch by design or are checked by 2D profile instead
CLASH_SKIP = [("pl_sun", "pl_planet"), ("pl_planet", "pl_ring_a"), ("pl_planet", "pl_ring_b"),
              ("pl_sun", "vit_nema17_pitch"), ("pl_planet", "pl_carrier"),
              ("pl_carrier", "vit_planet_pins"), ("pl_carrier_cap", "vit_planet_pins"),      # press fits
              ("pl_pin", "vit_planet_pins"), ("pl_pin", "pl_carrier"), ("pl_pin", "pl_carrier_cap"),   # stand-in, same place
              ("hall_home_pitch", "vit_kw11_home")]          # alternatives: same place


def _up_protect(P):
    """Bearing seats, bore, ring-bolt inserts, switch inserts and the centring spigot stay sharp."""
    az = axis_z(P)
    x0 = up_x0(P)
    out = [_xcyl(P.b608_seat + 3.0, x0 - 2, x0 + UP_T + 2, 0, az)]
    for sg in (1, -1):
        for k in range(4):
            a = math.radians(90 * k)
            out.append(_xcyl(8.0, x0 - 2, x0 + UP_T + 2, RING_BOLT_R * math.cos(a), az + RING_BOLT_R * math.sin(a)))
    out += _up_tie_tools(P, True)[1] + _up_tie_tools(P, False)[1]
    out += [k.mirror(V(0, 0, 0), V(1, 0, 0)) for k in _up_tie_tools(P, False)[1]]
    out += [k.mirror(V(0, 0, 0), V(1, 0, 0)) for k in _tilt_tick_tools(P)[1]]
    return [o if True else o for o in out] + [_xcyl(REG_D + 4.0, x0 + UP_T - 1, x0 + UP_T + REG_H + 1, 0, az).cut(_xcyl(REG_D - 4.0, x0, x0 + UP_T + 5, 0, az))]


# edge finishing (lib/soften.py): gears as drawn; upright feet sit in the ply pockets
SOFTEN = {"pl_pin": False, "pitch_stop": False, "counterweight": False, "pl_sun": False, "pl_planet": False, "pl_ring_a": False, "pl_ring_b": False,
          "upright_drive": {"r_v": 0.0, "r_top": 2.5, "c_in": 4.0, "protect": _up_protect},
          "upright_idle": {"r_v": 0.0, "r_top": 2.5, "c_in": 4.0, "protect": _up_protect},
          "cradle_arm_r": {"r_v": 5.0, "r_top": 2.0, "protect": lambda P: _arm_tie_tools(P)[1]},
          "cradle_arm_l": {"r_v": 5.0, "r_top": 2.0, "protect": lambda P: [k.mirror(V(0, 0, 0), V(1, 0, 0)) for k in _arm_tie_tools(P)[1]]},
          "hall_home_pitch": {"r_v": 1.5, "r_top": 0.8}}
