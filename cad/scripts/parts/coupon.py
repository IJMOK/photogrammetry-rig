"""Tolerance coupon: print this first, measure, then set the tol/fit values in
params.csv before printing the real parts.

On the plate (left to right, front to back):
  row A  M3 insert holes (insert_d -0.1/0/+0.1), motor D-bores
         (dbore_d -0.1/0/+0.1) and hex-key sockets (hex_af+tol -0.1/0/+0.1)
  row B  608 seats (b608_seat -0.15/0/+0.15) and M8 holes
  row C  two pegs for the herringbone test gears (yaw module, real backlash
         and centre distance) and a bayonet socket
Loose parts: the 15T and 20T test gears and a bayonet plug.

Each feature has its drawn size engraved beside it. Pick the one that fits
how you want and put that number (or the offset) into params.csv.
"""
import FreeCAD as App
import Part

from lib import bayonet, gears
from lib.body import cyl, d_prism, engrave, hex_prism

V = App.Vector

PLATE_T = 1.2
LABEL_H = 3.2
LABEL_D = 0.4
PEG_D = 6.0
GEAR_Z = (15, 20)


def _f(v):
    """3.9 -> '3.9', 4.0 -> '4.0', 22.25 -> '22.25'."""
    s = f"{v:.2f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


def _layout(P):
    a = gears.centre_distance(GEAR_Z[0], GEAR_Z[1], P.yaw_mod, P.gear_ca_extra)
    return {
        "rowA_y": 15.0, "rowB_y": 42.0, "rowC_y": 84.0,
        "gear_x": (16.0, 16.0 + a),
        "bay_x": 90.0,
        "w": 124.0, "h": 106.0,
    }


def plate(P):
    L = _layout(P)
    s = Part.makeBox(L["w"], L["h"], PLATE_T)
    cuts, labels = [], []

    # row A: 9 bosses at 12 mm pitch
    y = L["rowA_y"]
    for i in range(9):
        x = 10.0 + 12.0 * i
        group, k = divmod(i, 3)
        off = (k - 1) * 0.1
        if group == 0:                                   # inserts
            d = P.insert_d + off
            s = s.fuse(cyl(9.0, 8.0, x, y))
            cuts.append(cyl(d, P.insert_l + 0.01, x, y, 8.0 - P.insert_l))
            labels.append((_f(d), x, y - 9.0))
        elif group == 1:                                 # motor D-bores
            d = P.dbore_d + off
            s = s.fuse(cyl(10.0, 8.0, x, y))
            cuts.append(d_prism(d, P.shaft_flat + (d - P.shaft_d), 10.0, x, y, -1.0))
            labels.append(("D" + _f(d), x, y - 9.0))
        else:                                            # hex-key sockets
            af = P.hex_af + P.hex_clear + off
            s = s.fuse(cyl(10.5, 8.0, x, y))
            cuts.append(hex_prism(af, 10.0, x, y, -1.0))
            labels.append(("H" + _f(af), x, y - 9.0))

    # row B: three 608 seats + two M8 holes
    y = L["rowB_y"]
    for k in range(3):
        x = 17.0 + 32.0 * k
        d = P.b608_seat + (k - 1) * 0.15
        s = s.fuse(cyl(d + 6.0, PLATE_T + P.b608_w, x, y))
        cuts.append(cyl(d, P.b608_w + 1.0, x, y, PLATE_T))
        cuts.append(cyl(19.0, PLATE_T + 2, x, y, -1.0))     # push-out hole, lip holds outer race
        labels.append((_f(d), x, y + d / 2.0 + 6.5))
    for k, d in enumerate((P.m8_clear - 0.1, P.m8_clear + 0.2)):
        x, yy = 106.0, y - 8.0 + 16.0 * k
        s = s.fuse(cyl(14.0, 6.0, x, yy))
        cuts.append(cyl(d, 8.0, x, yy, -1.0))
        labels.append((_f(d), 119.0, yy))

    # row C: gear pegs + bayonet socket boss
    y = L["rowC_y"]
    for x in L["gear_x"]:
        s = s.fuse(cyl(12.0, 7.5, x, y))                    # boss for a 6x20 steel dowel or printed pl_pin (11 Dec)
        cuts.append(cyl(PEG_D - 0.1 + P.hole_shrink, 7.5, x, y, 0.8))   # blind press hole, 0.8 floor
    bx = L["bay_x"]
    boss_h = 3.0 + P.bay_depth
    s = s.fuse(cyl(bayonet.socket_boss_d(P), boss_h, bx, y))
    tool = bayonet.socket_tool(P)
    tool.translate(V(bx, y, 3.0))
    cuts.append(tool)

    for c in cuts:
        s = s.cut(c)
    for text, x, yy in labels:
        s = engrave(s, text, LABEL_H, LABEL_D, x, yy, PLATE_T)
    return s.removeSplitter()


def _test_gear(P, z, hand):
    g = gears.gear(z, P.yaw_mod, P.yaw_w, P.gear_pa, P.gear_backlash, P.helix_deg,
                   hand, bore=PEG_D + P.pin_clear + P.hole_shrink)
    return g


def gear15(P):
    return _test_gear(P, GEAR_Z[0], +1)


def gear20(P):
    return _test_gear(P, GEAR_Z[1], -1)


def bay_plug(P):
    """Plug with a knurled grip on top so it can be twisted in and out."""
    p = bayonet.plug(P)
    grip = cyl(P.bay_d + 8.0, 5.0, 0, 0, P.bay_depth)
    for i in range(12):
        n = cyl(3.0, 6.0, 0, 0, P.bay_depth - 0.5)
        n.translate(V((P.bay_d + 8.0) / 2.0, 0, 0))
        n.rotate(V(0, 0, 0), V(0, 0, 1), i * 30.0)
        grip = grip.cut(n)
    # print grip-down: flip so the lugs face up (no overhang under the grip)
    s = p.fuse(grip).removeSplitter()
    s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    s.translate(V(0, 0, P.bay_depth + 5.0))
    return s


BAY_TEST = (0.4, 0.5, 0.6)
BAY_TEST_V3 = (0.4, 0.55, 0.7)          # ramped bump heights (gap past the relieved lug = 0.85 - h)
BUMP_W_V3 = 6.0


def bay_test(P, heights=BAY_TEST, bump_w=None, tag=""):
    """Bayonet v2 test strip: three sockets with radial bumps of 0.4/0.5/0.6
    (nub interference 0.15/0.25/0.35). Push the plug in, twist: pick the one
    that clicks firmly but still turns by hand, and set bay_detent to it."""
    boss = bayonet.socket_boss_d(P)
    pitch = boss + 4.0
    w = pitch * len(BAY_TEST) + 4.0
    floor = 1.6
    h = floor + P.bay_depth
    s = Part.makeBox(w, boss + 12.0, PLATE_T)
    s.translate(V(-2.0 - pitch / 2.0, -boss / 2.0 - 8.0, 0))
    for i, d in enumerate(heights):
        x = pitch * i
        b = cyl(boss, h, x, 0)
        t = bayonet.socket_tool(P, detent=d, bump_w=bump_w)
        t.translate(V(x, 0, floor))
        s = s.fuse(b).cut(t)
        s = engrave(s, tag + _f(d), LABEL_H, LABEL_D, x, -boss / 2.0 - 4.0, PLATE_T)
    return s.removeSplitter()


def bay_test_v3(P):
    """Bayonet v3 detent strip: ramped 6 deg bumps 0.4 / 0.55 / 0.7 (labels R..).
    Same plug. If one clicks better than the 0.6 narrow bump, set bay_bump_w 6
    and bay_detent to it, and reprint socket_boss only."""
    return bay_test(P, BAY_TEST_V3, BUMP_W_V3, "R")


# name -> (builder, material, print note)
PARTS = {
    "coupon_plate": (plate, "PETG", "flat on the bed as modelled, no supports"),
    "coupon_gear15": (gear15, "PETG", "flat, no supports"),
    "coupon_gear20": (gear20, "PETG", "flat, no supports"),
    "coupon_bay_plug": (bay_plug, "PETG", "grip down on the bed, no supports (v2 plug: lugs with nubs)"),
    "coupon_bay_test": (bay_test, "PETG", "flat, sockets up, no supports (bayonet v2 detent test)"),
    "coupon_bay_test_v3": (bay_test_v3, "PETG", "flat, sockets up, no supports (bayonet v3 ramped detent test)"),
}


def preview_placements(P):
    """Where each part sits for the assembled screenshot (gears on their pegs,
    plug in the socket)."""
    L = _layout(P)
    y = L["rowC_y"]
    g20 = App.Placement(V(L["gear_x"][1], y, 3.0), App.Rotation(V(0, 0, 1), 180.0 / GEAR_Z[1] if GEAR_Z[1] % 2 == 0 else 0))
    return {
        "coupon_plate": App.Placement(),
        "coupon_gear15": App.Placement(V(L["gear_x"][0], y, 3.0), App.Rotation()),
        "coupon_gear20": g20,
        "coupon_bay_plug": App.Placement(V(L["bay_x"], y, 3.0 + P.bay_depth + 5.0), App.Rotation(V(1, 0, 0), 180)),
        "coupon_bay_test": App.Placement(V(20.0, -40.0, 0), App.Rotation()),
        "coupon_bay_test_v3": App.Placement(V(20.0, -80.0, 0), App.Rotation()),
    }


# fit coupons: leave every edge exactly as tested
SOFTEN = {"*": False}
