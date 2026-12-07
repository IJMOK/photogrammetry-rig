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
  platter_disc     140 disc, 3 M3 socket caps into the flange, bayonet socket
  holder_hex_key   bayonet plug + column with a 5 mm hex socket and M3 thumbscrew
"""
import math

import FreeCAD as App
import Part

from lib import bayonet, gears
from lib.body import cyl, d_prism, hex_prism

V = App.Vector

HUB_H = 26.0            # hub height above its base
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


def yaw_housing(P):
    my = _motor_y(P)
    x0, x1, y0, y1 = housing_extent(P)
    zb = -P.housing_depth
    outer = _rounded_rect(x0, x1, y0, y1, CORNER_R, zb, P.housing_depth)
    w = P.wall_t
    inner = _rounded_rect(x0 + w, x1 - w, y0 + w, y1 - w, CORNER_R - w, zb - 1, P.housing_depth - P.deck_t + 1)
    s = outer.cut(inner)

    # axle boss under the deck (the nyloc bears on it)
    s = s.fuse(cyl(24.0, 10.0, 0, 0, -P.deck_t - 10.0))
    # side insert bosses for the yoke arms (pitch stage), 2 per side
    pads = []
    for sx in (-1, 1):
        for y in (5.0, -25.0):
            b = Part.makeCylinder(4.5, 8.0, V(sx * (P.housing_hw - w), y, -22.0), V(-sx, 0, 0))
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
        cuts.append(Part.makeCylinder(P.insert_d / 2.0, P.insert_l + 1.0,
                                      V(sx * (P.housing_hw + 0.01), y, -22.0), V(-sx, 0, 0)))
    # cable slot in the back wall, open at the bottom edge
    cuts.append(Part.makeBox(16.0, w + 2, 12.0, V(-8.0, y0 - 1, zb - 1)))
    for c in cuts:
        s = s.cut(c)
    return s.removeSplitter()


def yaw_pinion(P):
    my = _motor_y(P)
    z0 = _hub_z(P)
    g = gears.gear(P.yaw_z1, P.yaw_mod, P.yaw_w, P.gear_pa, P.gear_backlash, P.helix_deg, +1)
    collar_h = 7.0
    g = g.fuse(cyl(18.0, collar_h, 0, 0, P.yaw_w - 0.01))
    g = g.cut(d_prism(P.dbore_d, P.shaft_flat + (P.dbore_d - P.shaft_d), P.yaw_w + collar_h + 2, 0, 0, -1))
    zc = P.yaw_w + collar_h / 2.0
    # grub screw along +X onto the flat, M3 nut dropped in from the top
    g = g.cut(Part.makeCylinder(P.m3_clear / 2.0, 10.0, V(0, 0, zc), V(1, 0, 0)))
    g = g.cut(Part.makeBox(2.7, 5.9, collar_h, V(4.6, -2.95, zc - 2.95)))
    g.translate(V(0, my, z0))
    return g.removeSplitter()


WEB_T = 3.0             # gear web thickness between rim and hub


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
    g = g.cut(tool.removeSplitter())

    hub = cyl(HUB_BODY_D, HUB_H)
    hub = hub.fuse(cyl(P.hub_flange_d, FLANGE_T, 0, 0, HUB_H - FLANGE_T))
    bosses = []
    for i in range(3):
        a = math.radians(90 + 120 * i)
        x, y = INSERT_R * math.cos(a), INSERT_R * math.sin(a)
        hub = hub.fuse(cyl(9.0, P.insert_l + 1.0, x, y, HUB_H - P.insert_l - 1.0))
        bosses.append((x, y))
    seat_h = 2 * P.b608_w
    hub = hub.cut(cyl(P.b608_seat, seat_h + 1, 0, 0, -1))
    hub = hub.cut(cyl(RECESS_D, HUB_H, 0, 0, seat_h))        # leaves a lip over the outer races
    for x, y in bosses:
        hub = hub.cut(cyl(P.insert_d, P.insert_l + 0.01, x, y, HUB_H - P.insert_l))
    s = g.fuse(hub)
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
    keep_out = []                                       # (x, y, radius)
    for i in range(3):                                  # screw counterbores
        a = math.radians(90 + 120 * i)
        keep_out.append((INSERT_R * math.cos(a), INSERT_R * math.sin(a), 6.5 / 2 + 1.5))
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
    placed, cell = [], 8.0
    grid = {}
    for _ in range(int(9000 * (dia / 140.0) ** 2)):
        r = rng.uniform(P.tex_min, P.tex_max) if rng.random() < 0.6 else rng.uniform(P.tex_min, (P.tex_min + P.tex_max) / 2)
        a = rng.uniform(0, 2 * math.pi)
        rad = math.sqrt(rng.uniform((r_in + r) ** 2, (r_out - r) ** 2))
        x, y = rad * math.cos(a), rad * math.sin(a)
        if any(math.hypot(x - kx, y - ky) < kr + r for kx, ky, kr in keep_out):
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
    for x, y, rot in labels:
        t = text_solid(f"{P.scale_mm:g} mm", 4.0, P.tex_h, 0, 0, 0)
        if t:
            t.rotate(V(0, 0, 0), V(0, 0, 1), rot)
            t.translate(V(x, y, 0))
            solids.append(t)
    return solids, len(placed)


def platter_disc(P, dia=None):
    """Removable platter: base in one colour, raised texture + 50 mm scale
    crosshairs in a second colour (pause at layer z = disc_t)."""
    dia = dia or P.platter_d
    z0 = _disc_z(P)
    s = cyl(dia, P.disc_t)
    boss_d = bayonet.socket_boss_d(P)
    floor = 2.0
    s = s.fuse(cyl(boss_d, floor + P.bay_depth))
    solids, n = texture_faces(P, dia)
    tex = Part.makeCompound(solids)
    tex.translate(V(0, 0, P.disc_t - 0.01))
    s = s.fuse(tex)
    tool = bayonet.socket_tool(P)
    tool.translate(V(0, 0, floor))
    s = s.cut(tool)
    for i in range(3):
        a = math.radians(90 + 120 * i)
        x, y = INSERT_R * math.cos(a), INSERT_R * math.sin(a)
        s = s.cut(cyl(P.m3_clear, P.disc_t + 2, x, y, -1))
        s = s.cut(cyl(6.5, P.disc_t, x, y, P.disc_t - 2.0))   # socket-cap counterbore
    s.translate(V(0, 0, z0))
    print(f"    platter texture: {n} blobs")
    return s


def holder_hex_key(P):
    z0 = _disc_z(P) + 2.0                                 # plug bottom on the socket floor
    s = bayonet.plug(P)
    col_d = 20.0
    top = P.bay_depth + P.holder_h
    s = s.fuse(cyl(col_d, P.holder_h + 0.01, 0, 0, P.bay_depth - 0.01))
    af = P.hex_af + P.tol_hole
    depth = 15.0
    s = s.cut(hex_prism(af, depth + 1, 0, 0, top - depth))
    zt = top - 7.0                                        # thumbscrew into an insert, onto a flat
    s = s.cut(Part.makeCylinder(P.insert_d / 2.0, P.insert_l, V(col_d / 2.0 + 0.01, 0, zt), V(-1, 0, 0)))
    s = s.cut(Part.makeCylinder(P.m3_clear / 2.0, col_d / 2.0, V(col_d / 2.0, 0, zt), V(-1, 0, 0)))
    s.translate(V(0, 0, z0))
    return s.removeSplitter()


# name -> (builder, material, print note, print rotation (axis xyz, deg) or None)
PARTS = {
    "yaw_housing": (yaw_housing, "PETG", "deck down on the bed, walls up, no supports", (1, 0, 0, 180)),
    "yaw_pinion": (yaw_pinion, "PETG", "gear down, collar up (nut trap opens upward)", None),
    "platter_hub_gear": (platter_hub_gear, "PETG", "gear teeth down, flange up; bearing seat opens at the bed", None),
    "platter_disc": (platter_disc, "PLA or PETG, 2 colours", "flat side down; pause at layer z=4.0 mm (disc_t) and swap to the contrast colour", None),
    "platter_disc_250": (lambda P: platter_disc(P, P.platter_max_d), "PLA or PETG, 2 colours", "fills the bed: flat side down, pause at z=4.0 mm for the colour change", None),
    "holder_hex_key": (holder_hex_key, "PETG", "plug down, hex socket up", None),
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
    out["washers"] = cyl(16.0, 1.6, 0, 0, 0).fuse(cyl(16.0, 1.6, 0, 0, zt)).cut(cyl(8.4, 50, 0, 0, -10))
    return out


# meshing gears (checked by tooth profile) and parts that touch by design
CLASH_SKIP = [("yaw_pinion", "platter_hub_gear"),
              ("platter_disc", "platter_disc_250"), ("holder_hex_key", "platter_disc_250"),
              ("platter_hub_gear", "vit_608_1"), ("platter_hub_gear", "vit_608_2")]


def preview_placements(P):
    """The two discs are alternatives: show the big one beside the rig."""
    return {"platter_disc_250": App.Placement(V(P.platter_max_d / 2.0 + P.platter_d / 2.0 + 40.0, 0, 0), App.Rotation())}
