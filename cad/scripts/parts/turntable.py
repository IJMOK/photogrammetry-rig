"""Turntable (yaw axis), modelled in its assembled pose.

Assembly frame: yaw axis = Z through the origin, deck top at z=0. The
camera sits on +Y; the yaw motor hangs under the deck behind the platter
(-Y), and the pitch axis (later) runs along X, so the yoke arms bolt to the
housing's +/-X walls (insert bosses are already there).

Stack on the axle, bottom to top: M8 bolt head-up from the top, through
the hub's two stacked 608s, an M8 washer (yaw_gap) on the deck, the deck
and the axle boss, nyloc underneath. The hub gear's outer races are pressed
in from below and held by the lip at the top of the seat.

Parts:
  yaw_housing      deck + walls enclosing the motor; stands on the table on
                   its own for yaw-only testing
  yaw_pinion       15T herringbone on the motor's D-shaft, M3 grub in a nut trap
  platter_hub_gear 60T herringbone + bearing hub + flange with 3 inserts
  socket_boss      bayonet socket + flange; 3 M3 caps clamp it and the disc to the hub
  platter_disc     140 flat disc printed face down, pattern pockets 0.2 deep, ArUco
                   markers + yaw-0 arrow/notch at +Y (layout: lib/targets.py -> cad/targets.json)
  platter_inlay    the pattern itself (AMS white, first layer)
  holder_hex_key   bayonet plug + column with a 5 mm hex socket and M3 thumbscrew
  yaw_switch_mount KW11-3Z bracket on the -X wall (yaw home switch; the alternative is
                   the A3144 in the deck under the gear's magnet)
"""
import math

import FreeCAD as App
import Part

from lib import bayonet, gears, targets
from lib import body as B
from lib.body import cyl, d_prism

V = App.Vector


def _up(name):
    """Print +Z in the part's modelling frame (for teardrops)."""
    return B.up_for(PARTS[name][3])

HUB_H = 29.0            # hub height above its base (26 -> 29, 10 Dec: KW11 screw heads cleared the disc by -2.5)
HUB_BODY_D = 40.0
FLANGE_T = 3.0
INSERT_R = 24.0
RECESS_D = 17.0         # bolt head + washer above the top bearing
CORNER_R = 6.0


def _motor_y(P):
    return -gears.centre_distance(P.yaw_z1, P.yaw_z2, P.yaw_mod, P.gear_ca_extra)


def _hub_z(P):
    return P.yaw_gap


def _disc_z(P):
    return _hub_z(P) + HUB_H


def _rounded_rect(x0, x1, y0, y1, r, z0, h):
    box = Part.makeBox(x1 - x0 - 2 * r, y1 - y0, h, V(x0 + r, y0, z0))
    box = box.fuse(Part.makeBox(x1 - x0, y1 - y0 - 2 * r, h, V(x0, y0 + r, z0)))
    for cx in (x0 + r, x1 - r):
        for cy in (y0 + r, y1 - r):
            box = box.fuse(cyl(2 * r, h, cx, cy, z0))
    return box.removeSplitter()


def _slot(d, length, h, x, y, z):
    """Slot of width d, centres `length` apart along Y."""
    s = cyl(d, h, x, y - length / 2.0, z).fuse(cyl(d, h, x, y + length / 2.0, z))
    return s.fuse(Part.makeBox(d, length, h, V(x - d / 2.0, y - length / 2.0, z))).removeSplitter()


def housing_extent(P):
    my = _motor_y(P)
    y0 = my - P.nema_face / 2.0 - 2.0 - P.wall_t
    y1 = 22.0
    return -P.housing_hw, P.housing_hw, y0, y1


def _rr_wire(x0, x1, y0, y1, r, z):
    """Closed rounded-rectangle wire at height z (8 edges, starts at (x0+r, y0))."""
    k = r * (1 - math.sqrt(0.5))
    e = [Part.makeLine(V(x0 + r, y0, z), V(x1 - r, y0, z)),
         Part.Arc(V(x1 - r, y0, z), V(x1 - k, y0 + k, z), V(x1, y0 + r, z)).toShape(),
         Part.makeLine(V(x1, y0 + r, z), V(x1, y1 - r, z)),
         Part.Arc(V(x1, y1 - r, z), V(x1 - k, y1 - k, z), V(x1 - r, y1, z)).toShape(),
         Part.makeLine(V(x1 - r, y1, z), V(x0 + r, y1, z)),
         Part.Arc(V(x0 + r, y1, z), V(x0 + k, y1 - k, z), V(x0, y1 - r, z)).toShape(),
         Part.makeLine(V(x0, y1 - r, z), V(x0, y0 + r, z)),
         Part.Arc(V(x0, y0 + r, z), V(x0 + k, y0 + k, z), V(x0 + r, y0, z)).toShape()]
    return Part.Wire(e)


HS_C = 3.0              # housing deck/wall inside chamfer (long walls and the far end)
HS_C_MOTOR = 1.5        # at the motor-side end wall (the motor face is only 2.0 from it)
HS_PATCH_T = 1.6        # extra wall thickness round the yoke bosses (2.4 -> 4.0)
HS_PATCH_Y = (-33.0, 13.0)
HS_PATCH_Z = (-33.0, -11.0)
HS_BOSS_R = 6.0


def yaw_housing(P):
    up = _up("yaw_housing")
    my = _motor_y(P)
    x0, x1, y0, y1 = housing_extent(P)
    zb = -P.housing_depth
    outer = _rounded_rect(x0, x1, y0, y1, CORNER_R, zb, P.housing_depth)
    w = P.wall_t
    ri = CORNER_R - w
    # the pocket: straight walls, then a 45 deg lead into the deck underside (inside chamfer, 3 mm;
    # 1.5 at the end wall nearest the motor). Added material only: the motor face keeps |x| < 21.15.
    ztop = -P.deck_t
    low = _rounded_rect(x0 + w, x1 - w, y0 + w, y1 - w, ri, zb - 1, (ztop - HS_C) - (zb - 1))
    wb = _rr_wire(x0 + w, x1 - w, y0 + w, y1 - w, ri, ztop - HS_C)
    wt = _rr_wire(x0 + w + HS_C, x1 - w - HS_C, y0 + w + HS_C_MOTOR, y1 - w - HS_C, 0.8, ztop)
    lead = Part.makeLoft([wb, wt], True, False)
    s = outer.cut(low.fuse(lead))

    # axle boss under the deck (the nyloc bears on it)
    s = s.fuse(cyl(24.0, 10.0, 0, 0, -P.deck_t - 10.0))
    # side insert bosses for the yoke arms (pitch stage), 2 per side, d12, on a 4 mm thick wall patch
    pads = []
    for sx in (-1, 1):
        xa = sx * (P.housing_hw - w)
        pt = Part.makeBox(HS_PATCH_T + 0.02, HS_PATCH_Y[1] - HS_PATCH_Y[0], HS_PATCH_Z[1] - HS_PATCH_Z[0],
                          V(min(xa, xa - sx * HS_PATCH_T) - 0.01, HS_PATCH_Y[0], HS_PATCH_Z[0]))
        s = s.fuse(pt)
        for y in (5.0, -25.0):
            b = Part.makeCylinder(HS_BOSS_R, 6.0, V(sx * (P.housing_hw - w), y, -22.0), V(-sx, 0, 0))   # screw heads inside (inserts in the arms)
            pads.append((sx, y))
            s = s.fuse(b)
    cuts = [cyl(P.m8_clear, 30.0, 0, 0, -P.deck_t - 12.0)]
    # motor: boss clearance and screw slots, 2 mm of mesh adjustment along Y
    cuts.append(_slot(P.nema_boss + 1.0, 2.0, P.deck_t + 2, 0, my, -P.deck_t - 1))
    hb = P.nema_bolt / 2.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            cuts.append(_slot(P.m3_clear, 2.0, P.deck_t + 2, sx * hb, my + sy * hb, -P.deck_t - 1))
    for sx, y in pads:
        cuts.append(B.teardrop(P.m3_clear, w + 6.0 + 1.0, V(sx * (P.housing_hw + 0.01), y, -22.0), V(-sx, 0, 0), up))
    # yaw home A3144 (TO-92S) face up in the deck under the gear's magnet; legs bent down through a slot
    hx, hy = yaw_mag_xy()
    cuts.append(Part.makeBox(4.3, 3.3, 1.8 + 0.01, V(hx - 2.15, hy - 1.65, -1.8)))
    cuts.append(Part.makeBox(4.3, 1.2, P.deck_t + 1, V(hx - 2.15, hy - 1.65 - 0.6, -P.deck_t - 0.5)))
    # yaw switch bracket: 2x M3 countersunk through the -X wall; a d10 x 2 pad inside carries the heads
    # (the wall alone left 0.75 mm under the head), heads flush with the pad face
    for y, z in YS_SCREW_YZ:
        s = s.fuse(Part.makeCylinder(5.0, 2.0 + 0.01, V(-P.housing_hw + w - 0.01, y, z), V(1, 0, 0)))
        cuts.append(B.teardrop(P.m3_clear, w + 2 + 2.0, V(-P.housing_hw - 1, y, z), V(1, 0, 0), up))
        cuts.append(Part.makeCone(1.7, 3.3, 1.65, V(-P.housing_hw + w + 2.0 - 1.65 + 0.01, y, z), V(1, 0, 0)))
    # cable: wire path for the KW11 (2.5 hole next to the bracket) and two tie-wrap slots either side of the notch
    cuts.append(B.teardrop(2.5, w + 2.0, V(-P.housing_hw - 1, YS_PLATE_Y[1] + 4.0, -14.0), V(1, 0, 0), up))
    for sx in (-1, 1):
        cuts.append(Part.makeBox(3.0, w + 2, 1.5, V(sx * 12.5 - 1.5, y0 - 1, -30.0)))
    # cable slot in the back wall, open at the bottom edge
    cuts.append(Part.makeBox(16.0, w + 2, 12.0, V(-8.0, y0 - 1, zb - 1)))
    for i, c in enumerate(cuts):
        s = B.cut_checked(s, c, f"yaw_housing cut {i}", 0.3)
    return s.removeSplitter()


def yaw_pinion(P):
    my = _motor_y(P)
    z0 = _hub_z(P)
    up = _up("yaw_pinion")
    g = gears.gear(P.yaw_z1, P.yaw_mod, P.yaw_w, P.gear_pa, P.gear_backlash, P.helix_deg, +1)
    collar_h = 7.0
    g = g.fuse(cyl(18.0, collar_h, 0, 0, P.yaw_w - 0.01))
    # 0.6 mm 45 deg lead where the collar meets the gear top (more would touch the hub's rim tip at r 46.5)
    g = g.fuse(Part.makeCone(9.6, 9.0, 0.6, V(0, 0, P.yaw_w - 0.01)))
    g = g.cut(d_prism(P.dbore_d, P.shaft_flat + (P.dbore_d - P.shaft_d), P.yaw_w + collar_h + 2, 0, 0, -1))
    zc = P.yaw_w + collar_h / 2.0
    # grub screw (M3x6) along +X onto the flat, M3 nut dropped in from the top, corners up.
    # Slot moved in to x 4.2..6.9 so its corners stay 1.5 mm inside the collar (was 1.1)
    g = B.cut_checked(g, B.teardrop(P.m3_clear, 10.0, V(0, 0, zc), V(1, 0, 0), up), "pinion grub hole")
    g = B.cut_checked(g, Part.makeBox(2.7, 5.9, collar_h, V(4.2, -2.95, zc - 2.95)), "pinion nut slot")
    g.translate(V(0, my, z0))
    return g.removeSplitter()


def _revolve(pts):
    """Solid of revolution about Z from (r, z) points (closed triangle/polygon)."""
    v = [V(r, 0, z) for r, z in pts] + [V(pts[0][0], 0, pts[0][1])]
    return Part.Face(Part.makePolygon(v)).revolve(V(0, 0, 0), V(0, 0, 1), 360)


WEB_T = 3.0             # gear web thickness between rim and hub
YAW_MAG_R, YAW_MAG_DEG = 30.0, 300.0     # yaw home magnet (6x3) under the web, between two windows, over the deck
MAG_D, MAG_H = 6.3, 3.2


def yaw_mag_xy():
    a = math.radians(YAW_MAG_DEG)
    return YAW_MAG_R * math.cos(a), YAW_MAG_R * math.sin(a)


# ---- yaw home microswitch (alternative to the hall): a KW11-3Z lying flat under
# the platter's edge, outside the housing's -X wall, roller facing the axis. A fin
# on the gear (between two web windows) has a ramped tip that pushes the roller
# outwards as it passes, either way round.
# Local frame for the switch: s = along the tangent, -r = local Y, z absolute;
# turned by YS_DEG + 90 about Z into place.
YS_DEG = 245.0                       # where the switch sits (and the fin is drawn: yaw 0 = home)
YS_RIN = 54.0                        # switch body inner edge from the yaw axis
YS_S1 = 3.0                          # body's roller end along the tangent
YS_ZB = 17.8                         # switch body bottom (abs z): roller level with the fin tip (16.2 + the 1.6 that yaw_gap grew)
KW_L, KW_H, KW_T, KW_HOLES = 27.8, 15.9, 10.3, 22.2
KW_HOLE_IN = 5.15                    # hole line in from the body edge opposite the lever
FIN_R1, FIN_R2 = 44.0, 52.0          # fin tip from / to (roller pushed out to ~52: a KW11 lever has ~4 mm of travel)
FIN_Z0, FIN_Z1 = 18.0, 21.5          # fin tip, gear-local z (abs = + yaw_gap)
YS_PLATE_Y = (-70.0, -46.0)          # bracket plate on the -X wall
YS_PLATE_T = 7.0
YS_SCREW_YZ = ((-52.0, -8.0), (-64.0, -8.0))   # 2x M3 csk through the wall into inserts


def _ys_place(shape):
    shape.rotate(V(0, 0, 0), V(0, 0, 1), YS_DEG + 90.0)
    return shape


def _ys_holes_local():
    s0 = YS_S1 - KW_L
    y = -(YS_RIN + KW_H - KW_HOLE_IN)
    return [(YS_S1 - (KW_L - KW_HOLES) / 2.0, y), (s0 + (KW_L - KW_HOLES) / 2.0, y)]


def _fin(P):
    """Fin + ramped tip along +X (gear-local), to be turned to YS_DEG."""
    w = 2.5
    # inside the rim's solid band up to the rim top (the pinion's teeth reach r 43.6 there), then out to FIN_R1
    wall = Part.makeBox(40.0 - 19.0, 2 * w, FIN_Z1 - WEB_T, V(19.0, -w, WEB_T))
    zs = P.yaw_w + 1.5                              # 1.5 over the pinion teeth
    prof = [V(39.0, -w, zs), V(40.0, -w, zs), V(FIN_R1, -w, zs + FIN_R1 - 40.0), V(FIN_R1, -w, FIN_Z1), V(39.0, -w, FIN_Z1), V(39.0, -w, zs)]
    wall = wall.fuse(Part.Face(Part.makePolygon(prof)).extrude(V(0, 2 * w, 0)))     # 45 deg underside beyond the rim top
    zt0 = FIN_Z0 - (FIN_R2 - 4.0 - FIN_R1)          # 45 deg underside starts here at FIN_R1
    pts = [(FIN_R1, -8.0), (FIN_R2 - 4.0, -8.0), (FIN_R2, -2.0), (FIN_R2, 2.0), (FIN_R2 - 4.0, 8.0), (FIN_R1, 8.0)]
    lobe = Part.Face(Part.makePolygon([V(x, y, zt0) for x, y in pts] + [V(pts[0][0], pts[0][1], zt0)])).extrude(V(0, 0, FIN_Z1 - zt0))
    # 45 deg sides in Y (no tangential overhang) and in X (no radial overhang)
    vy = Part.Face(Part.makePolygon([V(FIN_R1 - 1, -w, zt0), V(FIN_R1 - 1, w, zt0), V(FIN_R1 - 1, w + 20, zt0 + 20),
                                     V(FIN_R1 - 1, -w - 20, zt0 + 20), V(FIN_R1 - 1, -w, zt0)])).extrude(V(FIN_R2 - FIN_R1 + 2, 0, 0))
    vx = Part.Face(Part.makePolygon([V(FIN_R1 - 0.01, -10, zt0), V(FIN_R1 - 0.01, -10, FIN_Z1 + 1), V(FIN_R2 + 1, -10, FIN_Z1 + 1),
                                     V(FIN_R2 + 1, -10, FIN_Z0), V(FIN_R2 - 4.0, -10, FIN_Z0), V(FIN_R1 - 0.01, -10, zt0)])).extrude(V(0, 20, 0))
    tip = lobe.common(vy).common(vx)
    f = wall.fuse(tip).removeSplitter()
    f.rotate(V(0, 0, 0), V(0, 0, 1), YS_DEG)
    return f


YS_FILLET = 6.0         # root fillet (45 deg wedge) between the plate and the platform underside


def yaw_switch_mount(P):
    """KW11-3Z bracket on the housing's -X wall (2x M3 csk from inside, fitted
    before the motor). The switch sits on the platform: 2x M3 through radial
    slots into nuts underneath, slide it to set the roller pressure.
    Printed upside down (switch seat on the bed, plate standing up)."""
    up = _up("yaw_switch_mount")
    s0 = YS_S1 - KW_L
    m = 2.0
    plat = Part.makeBox(KW_L + 2 * m, KW_H + 2 * m, 4.0, V(s0 - m, -(YS_RIN + KW_H + m), YS_ZB - 4.0))
    tools = []
    for x, y in _ys_holes_local():
        tools.append(Part.makeBox(P.m3_clear, P.m3_clear + 6.0, 6.0, V(x - P.m3_clear / 2.0, y - P.m3_clear / 2.0 - 3.0, YS_ZB - 5.0)))
        tools.append(Part.makeBox(5.9, 5.9 + 6.0, 2.6, V(x - 2.95, y - 2.95 - 3.0, YS_ZB - 4.01)))   # nut slot
    for t in tools:
        plat = plat.cut(t)
    plat = _ys_place(plat)
    x0 = -P.housing_hw
    ty0, ty1 = YS_PLATE_Y
    zp = YS_ZB - 4.0
    plate = Part.makeBox(YS_PLATE_T, ty1 - ty0, zp + 0.01 + 16.0, V(x0 - YS_PLATE_T, ty0, -16.0))
    s = plate.fuse(plat)
    # web joining the plate top to the platform
    s = s.fuse(Part.makeBox(YS_PLATE_T, ty1 - ty0, 4.0, V(x0 - YS_PLATE_T, ty0, zp)))
    # 6 mm root fillets (45 deg wedges) under the platform on both faces of the plate; kept clear of the nut and screw slots
    for xf, d in ((x0 - YS_PLATE_T, -1.0), (x0, 1.0)):
        wdg = Part.Face(Part.makePolygon([V(xf, ty0, zp + 0.01), V(xf + d * YS_FILLET, ty0, zp + 0.01),
                                          V(xf, ty0, zp - YS_FILLET), V(xf, ty0, zp + 0.01)])).extrude(V(0, ty1 - ty0, 0))
        for t in tools:
            wdg = wdg.cut(_ys_place(t.copy()))
        s = s.fuse(wdg)
    for y, z in YS_SCREW_YZ:
        s = B.cut_checked(s, B.teardrop(P.insert_d, P.insert_l + 0.5, V(x0 + 0.01, y, z), V(-1, 0, 0), up), "switch mount insert hole")
        s = s.cut(Part.makeCone(P.insert_d / 2.0 + 0.5, P.insert_d / 2.0, 0.5, V(x0 + 0.01, y, z), V(-1, 0, 0)))   # lead-in for the insert
    return s.removeSplitter()


def kw11_yaw(P):
    s0 = YS_S1 - KW_L
    body = Part.makeBox(KW_L, KW_H, KW_T, V(s0, -(YS_RIN + KW_H), YS_ZB))
    roller = Part.makeCylinder(2.4, 4.0, V(YS_S1 - 3.0, -(YS_RIN - 3.5), YS_ZB + KW_T / 2.0 - 2.0))
    lever = Part.makeBox(KW_L - 4.0, 3.5, 1.0, V(s0 + 2.0, -YS_RIN - 0.01, YS_ZB + KW_T / 2.0 - 0.5))
    return _ys_place(body.fuse(roller).fuse(lever))


def platter_hub_gear(P):
    """60T rim on a thin web, with the bearing hub. The loft gear has ~1000
    faces, so it gets exactly two booleans: one combined cut, one fuse."""
    z0 = _hub_z(P)
    g = gears.gear(P.yaw_z2, P.yaw_mod, P.yaw_w, P.gear_pa, P.gear_backlash, P.helix_deg, -1)
    rim_in = gears.tip_d(P.yaw_z2, P.yaw_mod) / 2.0 - 2.25 * P.yaw_mod - 3.0   # 3 mm below the roots
    hub_r = HUB_BODY_D / 2.0
    tool = cyl(HUB_BODY_D - 0.2, P.yaw_w + 2, 0, 0, -1)                       # hub replaces the centre
    tool = tool.fuse(cyl(2 * rim_in, P.yaw_w, 0, 0, WEB_T))                     # pocket above the web
    for i in range(6):                                                          # windows in the web
        a = math.radians(30 + 60 * i)
        rw = (hub_r + rim_in) / 2.0
        tool = tool.fuse(cyl(rim_in - hub_r - 4.0, P.yaw_w + 2, rw * math.cos(a), rw * math.sin(a), -1))
    mx, my_ = yaw_mag_xy()
    tool = tool.fuse(cyl(MAG_D, MAG_H + 1, mx, my_, -1))                          # yaw home magnet, face flush underneath
    g = g.cut(tool.removeSplitter())

    # 3 mm inside chamfers where the web meets the hub and the rim wall (45 deg wedges, kept off the windows)
    wins = None
    for i in range(6):
        a = math.radians(30 + 60 * i)
        rw = (hub_r + rim_in) / 2.0
        c = cyl(rim_in - hub_r - 4.0, 12.0, rw * math.cos(a), rw * math.sin(a), -1)
        wins = c if wins is None else wins.fuse(c)
    wedges = _revolve([(hub_r - 0.5, WEB_T - 0.01), (hub_r + 3.0, WEB_T - 0.01), (hub_r - 0.5, WEB_T + 3.5)]).fuse(
        _revolve([(rim_in + 0.5, WEB_T - 0.01), (rim_in - 3.0, WEB_T - 0.01), (rim_in + 0.5, WEB_T + 3.5)]))
    wedges = wedges.cut(wins)

    hub = cyl(HUB_BODY_D, HUB_H)
    hub = hub.fuse(cyl(P.hub_flange_d, FLANGE_T, 0, 0, HUB_H - FLANGE_T))
    # 45 deg skirt under the flange and the screw bosses: r 20 at HUB_H-11.5 out to r 28.5 at the flange underside
    zf = HUB_H - FLANGE_T
    hub = hub.fuse(_revolve([(hub_r - 1.0, zf - 8.5 - 1.0), (hub_r + 8.5, zf), (hub_r - 1.0, zf)]))
    bosses = []
    for x, y in _screw_xy():
        hub = hub.fuse(cyl(9.0, P.insert_l + 1.0, x, y, HUB_H - P.insert_l - 1.0))
        bosses.append((x, y))
    seat_h = 2 * P.b608_w
    hub = hub.cut(cyl(P.b608_seat, seat_h + 1, 0, 0, -1))
    hub = hub.cut(Part.makeCone(P.b608_seat / 2.0 + 1.0, P.b608_seat / 2.0, 1.0, V(0, 0, -0.5)))   # 0.5 mm lead-in at the seat mouth (bed face)
    hub = hub.cut(cyl(RECESS_D, HUB_H, 0, 0, seat_h))        # leaves a lip over the outer races
    for x, y in bosses:
        hub = hub.cut(cyl(P.insert_d, P.insert_l + 0.01, x, y, HUB_H - P.insert_l))
    mag_boss = cyl(10.0, WEB_T + 1.8, mx, my_, 0).cut(cyl(MAG_D, MAG_H + 1, mx, my_, -1))   # closes the pocket above the web
    s = g.fuse(hub.fuse(mag_boss).fuse(_fin(P)).fuse(wedges))
    s.translate(V(0, 0, z0))
    return s.removeSplitter()


def _blob(cx, cy, r, rng):
    """Irregular 6-7 sided blob."""
    n = rng.choice((6, 7))
    a0 = rng.uniform(0, 2 * math.pi)
    pts = []
    for k in range(n):
        a = a0 + 2 * math.pi * k / n + rng.uniform(-0.25, 0.25)
        rr = r * rng.uniform(0.65, 1.0)
        pts.append(V(cx + rr * math.cos(a), cy + rr * math.sin(a), 0))
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts))


def _cross(cx, cy, arm=8.0, w=1.0):
    h = Part.Face(Part.makePolygon([V(cx - arm / 2, cy - w / 2, 0), V(cx + arm / 2, cy - w / 2, 0),
                                    V(cx + arm / 2, cy + w / 2, 0), V(cx - arm / 2, cy + w / 2, 0),
                                    V(cx - arm / 2, cy - w / 2, 0)]))
    v = h.copy()
    v.rotate(V(cx, cy, 0), V(0, 0, 1), 90)
    return h.fuse(v).removeSplitter()


def _marker_solid(m, h):
    """ArUco marker as inlay: white quiet zone + white cells; the black cells
    (border and 0 bits) are left out so the dark disc shows through."""
    s6 = m["size"]
    mod = s6 / 6.0
    q = 4.0 * mod                                      # half side of the quiet zone
    sol = Part.makeBox(2 * q, 2 * q, h, V(-q, -q, 0))
    blk = None
    for col, row in targets.black_cells(m["id"]):
        b = Part.makeBox(mod, mod, h + 2, V(-s6 / 2 + col * mod, s6 / 2 - (row + 1) * mod, -1))
        blk = b if blk is None else blk.fuse(b)
    sol = sol.cut(blk).removeSplitter()
    sol.rotate(V(0, 0, 0), V(0, 0, 1), m["rot_deg"])
    sol.translate(V(m["center"][0], m["center"][1], 0))
    return sol


def scale_points(P, dia):
    """Crosshair centres: two pairs exactly scale_mm apart, at 90 degrees."""
    d = P.scale_mm / 2.0
    off = dia / 2.0 - 12.0
    return [(-d, -off), (d, -off), (-off, -d), (-off, d)]


def texture_faces(P, dia):
    """Flat faces (z=0) for everything raised on the platter: blobs, crosses, labels."""
    import random
    from lib.body import text_solid
    rng = random.Random(P.tex_seed)
    r_out = dia / 2.0 - 2.0
    r_in = bayonet.socket_boss_d(P) / 2.0 + 2.0
    r_in = SB_FL_D / 2.0 + 1.5                          # outside the socket boss flange
    keep_out = []                                       # (x, y, radius)
    marks = scale_points(P, dia)
    for x, y in marks:
        keep_out.append((x, y, 7.0))
    # labels between each pair
    d = P.scale_mm / 2.0
    off = dia / 2.0 - 12.0
    labels = [(0.0, -off, 0.0), (-off, 0.0, 90.0)]
    for x, y, _ in labels:
        keep_out.append((x, y, 9.0))

    faces = [_cross(x, y) for x, y in marks]
    marker_list = targets.layout(dia, P.scale_mm)
    ax0, ax1, ay0, ay1 = targets.arrow_keep(dia)
    faces.append(Part.Face(Part.makePolygon([V(x, y, 0) for x, y in targets.arrow_polygon(dia)]
                                            + [V(*targets.arrow_polygon(dia)[0], 0)])))
    placed, cell = [], 8.0
    grid = {}
    for _ in range(int(9000 * (dia / 140.0) ** 2)):
        r = rng.uniform(P.tex_min, P.tex_max) if rng.random() < 0.6 else rng.uniform(P.tex_min, (P.tex_min + P.tex_max) / 2)
        a = rng.uniform(0, 2 * math.pi)
        rad = math.sqrt(rng.uniform((r_in + r) ** 2, (r_out - r) ** 2))
        x, y = rad * math.cos(a), rad * math.sin(a)
        if any(math.hypot(x - kx, y - ky) < kr + r for kx, ky, kr in keep_out):
            continue
        if ax0 - r < x < ax1 + r and y > ay0 - r:                       # yaw arrow
            continue
        if any(targets.dist_to_square(x, y, m) < r + P.tex_gap for m in marker_list):
            continue
        gx, gy = int(x // cell), int(y // cell)
        ok = True
        for ix in (gx - 1, gx, gx + 1):
            for iy in (gy - 1, gy, gy + 1):
                for (px, py, pr) in grid.get((ix, iy), ()):
                    if math.hypot(x - px, y - py) < r + pr + P.tex_gap:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if not ok:
            continue
        grid.setdefault((gx, gy), []).append((x, y, r))
        placed.append((x, y, r))
    faces += [_blob(x, y, r, rng) for x, y, r in placed]
    solids = [f.extrude(V(0, 0, P.tex_h)) for f in faces]
    solids += [_marker_solid(m, P.tex_h) for m in marker_list]
    for x, y, rot in labels:
        t = text_solid(f"{P.scale_mm:g} mm", 5.0, P.tex_h, 0, 0, 0)
        if t:
            t.rotate(V(0, 0, 0), V(0, 0, 1), rot)
            t.translate(V(x, y, 0))
            solids.append(t)
    return solids, len(placed)


SB_FLOOR = 2.0          # socket floor under the plug
SB_FL_D = 2 * INSERT_R + 11.0   # socket boss flange, over the 3 screws
SB_LIFT = 0.2           # spigot bottom stands this far off the hub, so the flange (not the spigot) clamps the disc
SB_FL_T = 7.0           # flange 4.0 .. 11.0: top flush with the socket mouth (prints flat on the bed); 3.2 counterbore + 3.8 under the head
SB_CLEAR = 0.3          # spigot in the disc's centre hole (diametral)


# disc screws: NOT evenly spaced (198 not 210), so the disc only fits one way round and its
# yaw-0 arrow + coded targets always sit where the home sensor says yaw 0 is
SCREW_DEG = (90.0, 198.0, 330.0)


def _screw_xy():
    for d in SCREW_DEG:
        a = math.radians(d)
        yield INSERT_R * math.cos(a), INSERT_R * math.sin(a)


def socket_boss(P):
    """Bayonet socket as its own part, so the disc can be a flat plate printed
    face down. Its spigot passes through the disc's centre hole onto the hub
    (so the socket floor is where it always was) and its flange clamps the disc
    with the same 3 M3 screws. Shared by both platters."""
    z0 = _disc_z(P)
    boss_d = bayonet.socket_boss_d(P)
    s = cyl(boss_d, SB_FLOOR + P.bay_depth - SB_LIFT, 0, 0, SB_LIFT)
    s = s.fuse(cyl(SB_FL_D, SB_FL_T, 0, 0, P.disc_t))
    tool = bayonet.socket_tool(P)
    tool.translate(V(0, 0, SB_FLOOR))
    s = s.cut(tool)
    top = P.disc_t + SB_FL_T
    for x, y in _screw_xy():
        s = B.cut_checked(s, cyl(P.m3_clear, top + 2, x, y, -1), "socket_boss screw hole", 0.4)
        s = B.cut_checked(s, cyl(6.5, 3.2 + 1, x, y, top - 3.2), "socket_boss counterbore", 0.4)      # socket-cap counterbore
    s.translate(V(0, 0, z0))
    return s.removeSplitter()


CHAMFER_DISC = True


def _frustum(r1, r2, h, x, y, z, n):
    """Faceted cone frustum (n sides, r1 at z, r2 at z + h); circumscribes the circles so the lead-in is never smaller."""
    k = 1.0 / math.cos(math.pi / n)
    def ring(r, zz):
        return Part.makePolygon([V(x + r * k * math.cos(2 * math.pi * i / n), y + r * k * math.sin(2 * math.pi * i / n), zz) for i in range(n + 1)])
    return Part.makeLoft([ring(r1, z), ring(r2, z + h)], True, True)


def _disc_parts(P, dia):
    """(disc, inlay): flat disc with the pattern sunk tex_h deep in its top,
    and the pattern itself, flush, for the AMS's second colour."""
    z0 = _disc_z(P)
    s = cyl(dia, P.disc_t)
    s = s.cut(cyl(bayonet.socket_boss_d(P) + SB_CLEAR, P.disc_t + 2, 0, 0, -1))
    for x, y in _screw_xy():
        s = s.cut(cyl(P.m3_clear, P.disc_t + 2, x, y, -1))
    # yaw-0 notch on the rim at +Y (camera side): a V through the full thickness
    a = targets.arrow(dia)
    r = dia / 2.0
    s = s.cut(Part.Face(Part.makePolygon([V(0, r - a["notch_d"], 0), V(a["notch_w"] / 2 + 1.0, r + 1.0, 0),
                                          V(-a["notch_w"] / 2 - 1.0, r + 1.0, 0), V(0, r - a["notch_d"], 0)]))
              .extrude(V(0, 0, P.disc_t + 2)).translated(V(0, 0, -1)))
    # 0.3 mm 45 deg lead-ins on the bore and screw holes at the bed face (the top: the disc prints face down).
    # Faceted frusta, not cones: tight_zmin's distToShape never finishes on a textured disc with conical faces.
    rb = bayonet.socket_boss_d(P) / 2.0 + SB_CLEAR / 2.0
    if CHAMFER_DISC:
      s = s.cut(_frustum(rb, rb + 0.6, 0.6, 0, 0, P.disc_t - 0.3, 72))
    for x, y in _screw_xy():
      if CHAMFER_DISC:
        s = s.cut(_frustum(P.m3_clear / 2.0, P.m3_clear / 2.0 + 0.6, 0.6, x, y, P.disc_t - 0.3, 16))
    solids, n = texture_faces(P, dia)
    tex = Part.makeCompound(solids)
    tex.translate(V(0, 0, P.disc_t - P.tex_h))
    s = s.cut(tex)
    s.translate(V(0, 0, z0))
    tex.translate(V(0, 0, z0))
    print(f"    platter texture: {n} blobs, {len(targets.layout(dia, P.scale_mm))} ArUco markers, yaw arrow")
    return s, tex


_DISC_CACHE = {}


def _disc_cached(P, dia):
    key = (dia, P.tex_seed, P.tex_h, P.disc_t)
    if key not in _DISC_CACHE:
        _DISC_CACHE[key] = _disc_parts(P, dia)
    return _DISC_CACHE[key]


def platter_disc(P, dia=None):
    """Removable platter, printed FACE DOWN: the pattern is a flush inlay one
    layer (tex_h) thick, so it prints as the first layer in white on the bed."""
    d = dia or P.platter_d
    s = _disc_cached(P, d)[0]
    if abs(d - P.platter_max_d) < 1e-6 and abs(d - P.platter_d) > 1e-6:
        key = ("ribbed", d, P.tex_seed, P.tex_h, P.disc_t)
        if key not in _DISC_CACHE:
            _DISC_CACHE[key] = s.fuse(_disc_ribs(P, d)).removeSplitter()
        s = _DISC_CACHE[key]
    return s


RIB_H, RIB_W, RIB_N, RIB_R0, RIB_EDGE = 3.0, 2.6, 12, 75.0, 3.0


def _disc_ribs(P, dia):
    """Underside stiffening for the big platter (prints face down: ribs grow upward, no supports).
    12 radial ribs at 15 + 30k deg (clear of the +Y notch at 90) with a sloped inner end, plus a
    ring rib 3 mm inside the rim, broken at the notch. Built in disc-local z (underside z = 0), placed at _disc_z."""
    z0 = _disc_z(P)
    ro = dia / 2.0 - RIB_EDGE
    ri = ro - RIB_W
    h, w = RIB_H, RIB_W
    ring = cyl(2 * ro, h + 0.5, 0, 0, -h).cut(cyl(2 * ri, h + 2, 0, 0, -h - 1))
    a = targets.arrow(dia)
    gap = a["notch_w"] / 2 + 1.0 + 3.0 + (a["notch_d"] + RIB_EDGE) * 0.0
    ring = ring.cut(Part.makeBox(2 * gap, 30, h + 4, V(-gap, dia / 2.0 - 30, -h - 2)))
    ribs = ring
    prof = Part.Face(Part.makePolygon([V(RIB_R0, 0, 0.5), V(RIB_R0, 0, 0), V(RIB_R0 + 2 * h, 0, -h),
                                       V(ri + 0.5, 0, -h), V(ri + 0.5, 0, 0.5), V(RIB_R0, 0, 0.5)]))
    rib = prof.extrude(V(0, w, 0)).translated(V(0, -w / 2.0, 0))
    for k in range(RIB_N):
        r_ = rib.copy()
        r_.rotate(V(0, 0, 0), V(0, 0, 1), 15.0 + 30.0 * k)
        ribs = ribs.fuse(r_)
    ribs.translate(V(0, 0, z0))
    return ribs


def platter_inlay(P, dia=None):
    """The pattern: blobs, 50 mm scale crosshairs and labels, tex_h thick."""
    return _disc_cached(P, dia or P.platter_d)[1]


def holder_hex_key(P):
    z0 = _disc_z(P) + 2.0                                 # plug bottom on the socket floor
    up = _up("holder_hex_key")
    s = bayonet.plug(P)
    col_d = 20.0
    top = P.bay_depth + P.holder_h
    s = s.fuse(cyl(col_d, P.holder_h + 0.01, 0, 0, P.bay_depth - 0.01))
    # 1.5 mm 45 deg chamfer where the column meets the plug top (inside r 11.5 < the socket mouth r 12.15)
    s = s.fuse(Part.makeCone(col_d / 2.0 + 1.5, col_d / 2.0, 1.5, V(0, 0, P.bay_depth - 0.01)))
    af = P.hex_af + P.hex_clear
    depth = 15.0
    # hex socket with a 0.8 mm 45 deg lead-in on all six mouth edges (af already includes the fit: clear = 0)
    s = B.cut_checked(s, B.hex_pocket(af, depth, V(0, 0, top), V(0, 0, -1), lead=0.8, through=1.0, clear=0.0), "hex key socket")
    zt = top - 7.0                                        # thumbscrew into an insert, onto a flat
    s = B.cut_checked(s, B.teardrop(P.insert_d, P.insert_l, V(col_d / 2.0 + 0.01, 0, zt), V(-1, 0, 0), up), "hex key insert hole")
    # the rest of the screw hole runs through the insert bore and into the hex socket: little of it is new material
    s = B.cut_checked(s, B.teardrop(P.m3_clear, col_d / 2.0, V(col_d / 2.0, 0, zt), V(-1, 0, 0), up), "hex key screw hole", min_frac=0.08)
    s.translate(V(0, 0, z0))
    return s.removeSplitter()


def yaw_mesh_jig(P):
    """Printed gauge for setting the motor with the hub OFF: lay it on the deck, the 8.3 hole on the M8 axle
    bolt (fitted without washers) and the 5.2 hole on the motor shaft, centres exactly the gear centre
    distance apart; tighten the 4 motor screws, remove the jig, then fit washers, hub and pinion.
    (The motor boss sits 2 mm below the deck top inside the 23 slot, so the jig locates on the shaft.)"""
    my = _motor_y(P)
    t, wd = 3.0, 14.0
    s = Part.makeBox(wd, -my, t, V(-wd / 2.0, my, 0)).fuse(cyl(wd, t, 0, 0, 0)).fuse(cyl(wd, t, 0, my, 0))
    s = s.cut(cyl(P.m8_clear, t + 2, 0, 0, -1)).cut(cyl(P.shaft_d + 0.2, t + 2, 0, my, -1))
    return s.removeSplitter()


# name -> (builder, material, print note, print rotation (axis xyz, deg) or None)
# second-colour parts exported in their disc's print frame (build.py), so the inlay
# sits exactly in the disc's pockets when both are loaded as one object
PRINT_WITH = {"platter_inlay": "platter_disc", "platter_inlay_250": "platter_disc_250"}

PARTS = {
    "yaw_housing": (yaw_housing, "PETG", "deck down on the bed, walls up, no supports", (1, 0, 0, 180)),
    "yaw_pinion": (yaw_pinion, "PETG", "gear down, collar up (nut trap opens upward)", None),
    "platter_hub_gear": (platter_hub_gear, "PETG", "gear teeth down, flange up; bearing seat opens at the bed", None),
    "socket_boss": (socket_boss, "PETG", "flange down on the bed, spigot up (socket floor bridges 2 mm), no supports", (1, 0, 0, 180)),
    "platter_disc": (platter_disc, "PLA/PETG black (AMS slot 1)", "FACE DOWN, one object with platter_inlay as a second part in white", (1, 0, 0, 180)),
    "platter_inlay": (platter_inlay, "PLA/PETG white (AMS slot 2)", "part of platter_disc: the first 0.2 mm layer", (1, 0, 0, 180)),
    "platter_disc_250": (lambda P: platter_disc(P, P.platter_max_d), "PLA/PETG black (AMS slot 1)", "fills the bed, FACE DOWN, with platter_inlay_250 in white", (1, 0, 0, 180)),
    "platter_inlay_250": (lambda P: platter_inlay(P, P.platter_max_d), "PLA/PETG white (AMS slot 2)", "part of platter_disc_250", (1, 0, 0, 180)),
    "yaw_mesh_jig": (yaw_mesh_jig, "PETG", "flat, any face down: setting gauge for the yaw motor (not part of the finished rig)", None),
    "holder_hex_key": (holder_hex_key, "PETG", "plug down, hex socket up", None),
    "yaw_switch_mount": (yaw_switch_mount, "PETG", "upside down: switch seat on the bed, plate standing up; alternative to the deck hall", (1, 0, 0, 180)),
}


def vitamins(P):
    """Bought parts for the preview (not exported)."""
    my = _motor_y(P)
    out = {}
    m = Part.makeBox(P.nema_face, P.nema_face, P.nema_len,
                     V(-P.nema_face / 2.0, my - P.nema_face / 2.0, -P.deck_t - P.nema_len))
    m = m.fuse(cyl(P.nema_boss, 2.0, 0, my, -P.deck_t - 0.01))
    m = m.fuse(d_prism(P.shaft_d, P.shaft_flat, P.nema_shaft_l, 0, my, -P.deck_t))
    out["nema17_yaw"] = m
    z = P.yaw_gap
    for k in range(2):
        b = cyl(P.b608_od, P.b608_w, 0, 0, z + k * P.b608_w).cut(cyl(P.b608_id, 20, 0, 0, z - 5))
        out[f"608_{k + 1}"] = b
    zt = z + 2 * P.b608_w
    out["m8_bolt"] = cyl(13.0, 8.0, 0, 0, zt + 1.6).fuse(cyl(8.0, 45.0, 0, 0, zt + 1.6 - 45.0 + 0.01))
    out["washers"] = cyl(16.0, P.yaw_gap, 0, 0, 0).fuse(cyl(16.0, 1.6, 0, 0, zt)).cut(cyl(8.4, 50, 0, 0, -10))
    out["kw11_yaw"] = kw11_yaw(P)
    return out


# meshing gears (checked by tooth profile) and parts that touch by design
CLASH_SKIP = [("yaw_pinion", "platter_hub_gear"),
              # at yaw 0 the fin's lobe presses the KW11's roller (home = switch pressed);
              # the vitamin is drawn with its lever at rest. Clear elsewhere (checked over a turn)
              ("platter_hub_gear", "vit_kw11_yaw"),
              ("platter_disc", "platter_disc_250"), ("holder_hex_key", "platter_disc_250"),
              ("platter_disc", "platter_inlay"), ("platter_disc_250", "platter_inlay_250"),
              ("platter_disc", "platter_inlay_250"), ("platter_disc_250", "platter_inlay"),
              ("platter_inlay", "platter_inlay_250"), ("socket_boss", "platter_disc_250"),
              ("socket_boss", "platter_inlay_250"), ("holder_hex_key", "platter_inlay_250"),
              ("platter_hub_gear", "vit_608_1"), ("platter_hub_gear", "vit_608_2"),
              ("yaw_switch_mount", "vit_kw11_yaw"), ("yaw_switch_mount", "yaw_housing"),   # bolted together
              # the setting jig sits on the deck only while the motor is set (hub, washers, pinion off)
              ("yaw_mesh_jig", "vit_washers"), ("yaw_mesh_jig", "vit_m8_bolt"), ("yaw_mesh_jig", "vit_nema17_yaw"),
              ("yaw_mesh_jig", "yaw_pinion"), ("yaw_mesh_jig", "platter_hub_gear"), ("yaw_mesh_jig", "vit_608_1")]


def preview_placements(P):
    """The two discs are alternatives: show the big one beside the rig."""
    off = App.Placement(V(P.platter_max_d / 2.0 + P.platter_d / 2.0 + 40.0, 0, 0), App.Rotation())
    return {"platter_disc_250": off, "platter_inlay_250": off}


def _bay_keep(z_floor, r_extra=1.0):
    """Protected zone round a bayonet (plug or socket) on the yaw axis."""
    def f(P):
        r = P.bay_d / 2.0 + P.bay_lug_r + r_extra
        return [cyl(2 * r, P.bay_depth + 1.0, 0, 0, z_floor(P) - 0.5)]
    return f


# edge finishing (lib/soften.py): gears and the patterned discs stay as drawn
SOFTEN = {
    "yaw_pinion": False, "platter_hub_gear": False,
    "yaw_housing": {"r_v": 6.0, "r_top": 2.0},
    "platter_disc": False, "platter_inlay": False, "platter_disc_250": False, "platter_inlay_250": False,
    "socket_boss": {"protect": _bay_keep(lambda P: _disc_z(P) + SB_FLOOR, 0.5)},
    "holder_hex_key": {"protect": _bay_keep(lambda P: _disc_z(P) + 2.0)},
    "yaw_switch_mount": {"r_v": 1.5, "r_top": 0.8},
    "yaw_mesh_jig": {"r_v": 3.0, "r_top": 0.5},
}
