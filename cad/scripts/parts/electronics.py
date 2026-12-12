"""Box for the milled controller PCB, driven by electronics/pcb/outline.json
(written by tools/gen_pcb.py). Copper side down on 4 bosses with M3
inserts; M3x8 from the top through the board's fixing holes.

  ebox_tray  floor + walls + bosses; cable slot on the left (both motors),
             USB slot on the right, slot on the top edge for the home / LED
             leads; two tabs for wood screws to the base board. Power panel
             on the -Y wall (away from the camera): 5.5x2.1 panel jack
             ("12V") and a KCD1 rocker ("O/I"), in a bay in front of the
             board's bottom edge so their bodies clear the board
  ebox_lid   vented over the drivers and the ESP32; 4x M3x8 into inserts in
             the tray's corner posts; 16 mm latching E-stop ("STOP") over
             the bay, on a boss under the lid, wired to J5 (IO18 / GND)

12 V path: jack -> rocker -> along the bay and up the left gap -> J1.

Local frame: board bottom-left corner at the origin, board copper face at
z = BOSS_H above the tray floor top (floor top z = 0).
"""
import json
import os

import FreeCAD as App
import Part

from lib import body as B
from lib.body import cyl, engrave, hex_prism, text_solid

V = App.Vector

WALL, FLOOR, BOSS_H, GAP = 2.4, 2.0, 6.0, 2.0
GAP_X = POST_X = 10.0      # room at each end for the lid posts, clear of the board
LID_T = 2.0
POST = 9.0                 # corner posts for the lid screws

# ---- power panel ----
# Bay on the -Y side: inside the -Y wall there's 28 mm to the board edge (was 2), so
# the jack and rocker bodies (~20-23 mm behind the wall) and the E-stop's contact
# block stand beside the board, not over it. The board's bottom strip x 38..76 is
# empty, so the E-stop may overhang it.
BAY = 26.0
PANEL_Z = 17.0             # jack / rocker centre above the floor top (wall is 35.6 inside)
LABEL_Z = PANEL_Z + 12.0   # labels above each
# DC-022 style 5.5x2.1 panel jack: M11 thread with a flat; 11.2 hole, flat on TOP
# (prints as a short bridge). Wall 2.4: the ~9 mm thread takes the 2 mm nut easily.
# If yours has a round thread, file the flat off (or set JACK_FLAT = JACK_D / 2).
JACK_X, JACK_D, JACK_FLAT = 10.0, 11.2, 4.7          # flat 4.7 from centre = 10.3 across
# KCD1 rocker, 21x15 bezel. Its snap-in hole is 19.2 x 13.0 (the bezel covers 0.9
# per side); the clips want a 1.5-2 mm panel, so the 2.4 wall is thinned to 1.8 by a
# pocket inside. If yours is the larger KCD1 (21.2 x 15 hole), change SW_CUT.
SW_X, SW_CUT, SW_WALL, SW_POCKET = 32.0, (19.2, 13.0), 1.8, 2.5
# 22 mm 2-pole latching mushroom E-stop on the lid, over the bay (cuts the +12 V lead,
# wiring.md); a 2 mm boss under the lid stiffens it and gives the nut a seat (panel 4 mm
# at the button). 22.3 hole + 0.2 for print shrink, anti-rotation notch toward +Y.
ES_X, ES_Y, ES_D = 60.0, -10.0, 22.5
ES_NOTCH_W, ES_NOTCH_D = 3.0, 1.4
ES_BOSS_D, ES_BOSS_H = 32.0, 2.0
ES_BELOW = 24.0            # contact block + terminals below the boss
ES_LABEL_DX = 28.0
# cable-tie anchors in the floor of the left gap, one pair per motor lead (same pattern as
# pitch.py: slot 5.0 x 2.2 through, pair centres 12 apart, 1.6 deep groove under the floor
# joins them so the tray still sits flat in its pocket)
TIE_W, TIE_T, TIE_GROOVE, TIE_PAIR, TIE_X = 5.0, 2.2, 1.6, 6.0, -5.0


def _tie_cuts(o):
    ea = o["edge_access"]["motors"]
    cuts = []
    for yc in (ea["pitch_y"], ea["yaw_y"]):
        for sy in (-1, 1):
            cuts.append(Part.makeBox(TIE_W, TIE_T, FLOOR + 2, V(TIE_X - TIE_W / 2.0, yc + sy * TIE_PAIR - TIE_T / 2.0, -FLOOR - 1)))
        cuts.append(Part.makeBox(TIE_W, 2 * TIE_PAIR + TIE_T, TIE_GROOVE + 1, V(TIE_X - TIE_W / 2.0, yc - TIE_PAIR - TIE_T / 2.0, -FLOOR - 1)))
    return cuts


USB_Z0, USB_Z1, USB_CH = 3.0, 19.0, 4.0     # above the board top
TEXT_H, TEXT_D = 5.0, 0.4  # debossed labels


def outline():
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    return json.load(open(os.path.join(root, "electronics", "pcb", "outline.json")))


def _box(P):
    o = outline()
    w, h = o["board"]["w"], o["board"]["h"]
    top_parts = max(v for k, v in o["heights_above_board"].items() if k != "note")
    x0, y0 = -GAP_X - WALL, -GAP - BAY - WALL
    x1, y1 = w + GAP_X + WALL, h + GAP + WALL
    zt = BOSS_H + o["board"]["thickness"] + top_parts + 3.0     # tray wall top
    return o, w, h, x0, y0, x1, y1, zt


def _posts(x0, y0, x1, y1):
    return ((x0 + WALL, y0 + WALL), (x1 - WALL - POST, y0 + WALL), (x0 + WALL, y1 - WALL - POST), (x1 - WALL - POST, y1 - WALL - POST))


def _dhole_y(d, flat, x, y, z, length):
    """Cylinder along +Y from y, axis at (x, z), cut flat on top at z + flat."""
    c = Part.makeCylinder(d / 2.0, length, V(x, y, z), V(0, 1, 0))
    return c.cut(Part.makeBox(d + 2, length + 2, d, V(x - d / 2.0 - 1, y - 1, z + flat)))


def _wall_text(text, x, z, y_face):
    """Text cut TEXT_D into a wall whose outer face (facing -Y) is at y_face,
    reading upright from outside."""
    t = text_solid(text, TEXT_H, TEXT_D + 1.0, 0, 0, 0)
    if t is None:
        return None
    t.rotate(V(0, 0, 0), V(1, 0, 0), 90)          # up -> +Z, depth -> -Y
    t.translate(V(x, y_face + TEXT_D, z))
    return t


def _prism_x(yc, zb, w, z0, z1, ch, x, length):
    """Window in a wall facing X: width w about yc, z zb+z0..zb+z1, top corners chamfered ch (print roof)."""
    a, b = zb + z0, zb + z1
    pts = [V(x, yc - w / 2.0, a), V(x, yc + w / 2.0, a), V(x, yc + w / 2.0, b - ch), V(x, yc + w / 2.0 - ch, b),
           V(x, yc - w / 2.0 + ch, b), V(x, yc - w / 2.0, b - ch)]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(length, 0, 0))


def _prism_y(xc, zlo, w, h, ch, y, length):
    """Window in a wall facing Y: x width w about xc, z zlo..zlo+h, top corners chamfered ch."""
    pts = [V(xc - w / 2.0, y, zlo), V(xc + w / 2.0, y, zlo), V(xc + w / 2.0, y, zlo + h - ch), V(xc + w / 2.0 - ch, y, zlo + h),
           V(xc - w / 2.0 + ch, y, zlo + h), V(xc - w / 2.0, y, zlo + h - ch)]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, length, 0))


def ebox_tray(P):
    o, w, h, x0, y0, x1, y1, zt = _box(P)
    s = Part.makeBox(x1 - x0, y1 - y0, zt + FLOOR, V(x0, y0, -FLOOR))
    s = s.cut(Part.makeBox(x1 - x0 - 2 * WALL, y1 - y0 - 2 * WALL, zt + 1, V(x0 + WALL, y0 + WALL, 0)))
    for cx, cy in o["fixing_holes"]["centres"]:
        s = s.fuse(cyl(8.0, BOSS_H, cx, cy, -0.01))
        s = s.cut(cyl(P.insert_d, P.insert_l, cx, cy, BOSS_H - P.insert_l + 0.01))
    for cx, cy in _posts(x0, y0, x1, y1):
        post = Part.makeBox(POST, POST, zt, V(cx, cy, 0))
        s = s.fuse(post)
        s = s.cut(cyl(P.insert_d, P.insert_l, cx + POST / 2.0, cy + POST / 2.0, zt - P.insert_l + 0.01))
    zb = BOSS_H + o["board"]["thickness"]                       # board top face
    ea = o["edge_access"]
    # left: one slot for both motor leads (12 V now comes in on the panel jack)
    ylo = min(ea["motors"]["pitch_y"], ea["power_in"]["y"]) - 8.0
    yhi = max(ea["motors"]["yaw_y"], ea["power_in"]["y"]) + 8.0
    s = s.cut(Part.makeBox(WALL + 2, yhi - ylo, zt - zb + 1, V(x0 - 1, ylo, zb)))
    # right: USB
    yu = ea["usb"]["y"]
    s = s.cut(_prism_x(yu, zb, 14.0, USB_Z0, USB_Z1, USB_CH, x1 - WALL - 1, WALL + 2))
    # top edge: sensor leads
    s = s.cut(Part.makeBox(30.0, WALL + 2, 10.0, V(w / 2.0 - 15.0, y1 - WALL - 1, zt - 10.0)))
    # power panel on the -Y wall: jack, rocker (wall thinned from inside), labels
    s = s.cut(_dhole_y(JACK_D, JACK_FLAT, JACK_X, y0 - 1, PANEL_Z, WALL + 2))
    cw, ch = SW_CUT
    s = s.cut(Part.makeBox(cw + 2 * SW_POCKET, WALL - SW_WALL + 1, ch + 2 * SW_POCKET,
                           V(SW_X - cw / 2.0 - SW_POCKET, y0 + SW_WALL, PANEL_Z - ch / 2.0 - SW_POCKET)))
    s = s.cut(_prism_y(SW_X, PANEL_Z - ch / 2.0, cw, ch, 0.3, y0 - 1, WALL + 2))
    for txt, x in (("12V", JACK_X), ("O/I", SW_X)):
        t = _wall_text(txt, x, LABEL_Z, y0)
        if t is not None:
            s = s.cut(t)
    for c in _tie_cuts(o):
        s = s.cut(c)
    # tabs for the base board
    for x in (x0 - 12.0, x1):
        tab = Part.makeBox(12.0, 24.0, 4.0, V(x, (y0 + y1) / 2.0 - 12.0, -FLOOR))
        s = s.fuse(tab)
        cx = x + 6.0
        s = s.cut(cyl(4.5, 6, cx, (y0 + y1) / 2.0, -FLOOR - 1))
    return s.removeSplitter()


def ebox_lid(P):
    o, w, h, x0, y0, x1, y1, zt = _box(P)
    s = Part.makeBox(x1 - x0, y1 - y0, LID_T, V(x0, y0, zt))
    for cx, cy in _posts(x0, y0, x1, y1):
        s = s.cut(cyl(P.m3_clear, LID_T + 2, cx + POST / 2.0, cy + POST / 2.0, zt - 1))
    # vent slots over each keep-clear area (drivers and ESP32)
    for k in o["keep_clear_above"]:
        if "Mini560" in k["name"]:
            continue
        n = int((k["x1"] - k["x0"]) // 4.0)
        for i in range(n):
            x = k["x0"] + 1.0 + 4.0 * i
            s = s.cut(Part.makeBox(2.0, k["y1"] - k["y0"] - 2.0, LID_T + 2, V(x, k["y0"] + 1.0, zt - 1)))
    # locating lip inside the walls
    lip = Part.makeBox(x1 - x0 - 2 * WALL - 0.6, y1 - y0 - 2 * WALL - 0.6, 2.0, V(x0 + WALL + 0.3, y0 + WALL + 0.3, zt - 2.0))
    lip = lip.cut(Part.makeBox(x1 - x0 - 2 * WALL - 4.6, y1 - y0 - 2 * WALL - 4.6, 4.0, V(x0 + WALL + 2.3, y0 + WALL + 2.3, zt - 3.0)))
    for cx, cy in _posts(x0, y0, x1, y1):
        lip = lip.cut(Part.makeBox(POST + 0.6, POST + 0.6, 4.0, V(cx - 0.3, cy - 0.3, zt - 3.0)))
    s = s.fuse(lip)
    # E-stop: boss under the lid (prints lip-side up, no support), hole, label
    s = s.fuse(cyl(ES_BOSS_D, ES_BOSS_H + 0.01, ES_X, ES_Y, zt - ES_BOSS_H))
    s = s.cut(cyl(ES_D, LID_T + ES_BOSS_H + 2, ES_X, ES_Y, zt - ES_BOSS_H - 1))
    s = s.cut(Part.makeBox(ES_NOTCH_W, ES_D / 2.0 + ES_NOTCH_D, LID_T + ES_BOSS_H + 2, V(ES_X - ES_NOTCH_W / 2.0, ES_Y, zt - ES_BOSS_H - 1)))   # anti-rotation key (+Y)
    s = s.cut(Part.makeCone(ES_D / 2.0 + 0.5, ES_D / 2.0, 0.5, V(ES_X, ES_Y, zt + LID_T - 0.5)))      # lead-in on the bed face
    s = engrave(s, "STOP", TEXT_H, TEXT_D, ES_X + ES_LABEL_DX, ES_Y, zt + LID_T)
    return s.removeSplitter()


PARTS = {
    "ebox_tray": (ebox_tray, "PETG", "floor down", None),
    "ebox_lid": (ebox_lid, "PETG", "top face down (lip up)", (1, 0, 0, 180)),
}


def _run(pts, wd):
    """Square-section lead along axis-aligned points (a cable keep-clear)."""
    out = None
    for a, b in zip(pts, pts[1:]):
        lo = [min(a[i], b[i]) - wd / 2.0 for i in range(3)]
        hi = [max(a[i], b[i]) + wd / 2.0 for i in range(3)]
        bx = Part.makeBox(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], V(*lo))
        out = bx if out is None else out.fuse(bx)
    return out.removeSplitter()


def _jack(y0):
    """DC-022 5.5x2.1 panel jack, axis along Y at (JACK_X, PANEL_Z)."""
    yi = y0 + WALL
    j = Part.makeCylinder(6.5, 2.0, V(JACK_X, y0 - 2.0, PANEL_Z), V(0, 1, 0))         # front flange
    j = j.fuse(_dhole_y(10.8, 4.6, JACK_X, y0, PANEL_Z, 9.0))                           # thread
    nut = hex_prism(14.0, 2.0, 0, 0, 0)                                                 # M11 nut, 14 AF
    nut.rotate(V(0, 0, 0), V(1, 0, 0), -90)
    nut.translate(V(JACK_X, yi, PANEL_Z))
    j = j.fuse(nut)
    j = j.fuse(Part.makeCylinder(5.0, yi + 14.0 - (y0 + 9.0), V(JACK_X, y0 + 9.0, PANEL_Z), V(0, 1, 0)))  # body
    j = j.fuse(Part.makeBox(8.0, 6.0, 3.0, V(JACK_X - 4.0, yi + 14.0, PANEL_Z - 1.5)))  # solder lugs
    return j.removeSplitter()


def _rocker(y0):
    """KCD1 rocker: 21x15 bezel outside, body through the hole, QC tabs."""
    r = Part.makeBox(21.0, 2.5, 15.0, V(SW_X - 10.5, y0 - 2.5, PANEL_Z - 7.5))
    r = r.fuse(Part.makeBox(18.8, 16.0, 12.8, V(SW_X - 9.4, y0, PANEL_Z - 6.4)))
    r = r.fuse(Part.makeBox(12.0, 7.0, 6.0, V(SW_X - 6.0, y0 + 16.0, PANEL_Z - 3.0)))
    return r.removeSplitter()


def _estop(zt):
    """16 mm latching mushroom E-stop through the lid at (ES_X, ES_Y)."""
    top, zb = zt + LID_T, zt - ES_BOSS_H
    e = cyl(30.0, 10.0, ES_X, ES_Y, top)                                     # collar / bezel
    e = e.fuse(cyl(40.0, 12.0, ES_X, ES_Y, top + 10.0))                      # mushroom head
    e = e.fuse(cyl(22.0, top - zb + 1.0, ES_X, ES_Y, zb - 1.0))              # thread in the hole
    e = e.fuse(cyl(30.0, 4.0, ES_X, ES_Y, zb - 4.0))                         # nut (round = any angle)
    e = e.fuse(Part.makeBox(26.0, 22.0, 18.0, V(ES_X - 13.0, ES_Y - 11.0, zb - 22.0)))   # 2-pole contact block
    e = e.fuse(Part.makeBox(16.0, 10.0, ES_BELOW - 22.0, V(ES_X - 8.0, ES_Y - 5.0, zb - ES_BELOW)))  # terminals
    return e.removeSplitter()


def vitamins(P):
    o = outline()
    b = o["board"]
    pcb = Part.makeBox(b["w"], b["h"], b["thickness"], V(0, 0, BOSS_H))
    for cx, cy in o["fixing_holes"]["centres"]:
        pcb = pcb.cut(cyl(o["fixing_holes"]["d"], 3, cx, cy, BOSS_H - 1))
    out = {"pcb": pcb}
    zb = BOSS_H + b["thickness"]
    hts = o["heights_above_board"]
    for k in o["keep_clear_above"]:
        hgt = hts["esp32_top"] if "ESP32" in k["name"] else hts["mini560_standing"] if "Mini560" in k["name"] else hts["tmc2209_heatsink_top"]
        out[k["name"].split()[0].lower()] = Part.makeBox(k["x1"] - k["x0"], k["y1"] - k["y0"], hgt, V(k["x0"], k["y0"], zb))
    _, w, h, x0, y0, x1, y1, zt = _box(P)
    out["dc_jack"] = _jack(y0)
    out["rocker"] = _rocker(y0)
    out["estop"] = _estop(zt)
    # leads (keep-clear): rocker -> along the bay -> up the left gap -> J1's wire entries
    yj1 = o["edge_access"]["power_in"]["y"]
    out["lead_12v"] = _run([(SW_X, -4.5, PANEL_Z), (-5.0, -4.5, PANEL_Z), (-5.0, yj1, PANEL_Z),
                            (-5.0, yj1, zb + 4.0), (-2.5, yj1, zb + 4.0)], 5.0)
    # E-stop -> over the empty bottom strip, up past the ESP32's edge, over it, down to J5
    out["lead_estop"] = _run([(ES_X, ES_Y, zt - ES_BOSS_H - ES_BELOW), (ES_X, 20.0, zt - ES_BOSS_H - ES_BELOW),
                              (ES_X, 20.0, 31.0), (ES_X, 57.0, 31.0), (ES_X, 57.0, zb + 15.0)], 3.0)
    return out


def _tray_keep(P):
    """Panel cut-outs and labels on the -Y wall: no rounds on their rims."""
    _, w, h, x0, y0, x1, y1, zt = _box(P)
    xa, xb = JACK_X - 9.0, SW_X + SW_CUT[0] / 2.0 + SW_POCKET + 1.0
    za, zb = PANEL_Z - SW_CUT[1] / 2.0 - SW_POCKET - 1.0, LABEL_Z + 4.0
    return [Part.makeBox(xb - xa, WALL + 2.0, zb - za, V(xa, y0 - 1.0, za))]


def _lid_keep(P):
    _, w, h, x0, y0, x1, y1, zt = _box(P)
    return [Part.makeBox(20.0, 10.0, 2.0, V(ES_X + ES_LABEL_DX - 10.0, ES_Y - 5.0, zt + LID_T - 1.0))]


# edge finishing (lib/soften.py): the tray sits in a ply pocket
def _tray_keep2(P):
    _, w, h, x0, y0, x1, y1, zt = _box(P)
    k = _tray_keep(P)
    for cx, cy in _posts(x0, y0, x1, y1):                  # post/wall corners stay square (lid lip)
        k.append(Part.makeBox(POST + 1.0, POST + 1.0, zt + 1.0, V(cx - 0.5, cy - 0.5, 0)))
    return k


def _tray_zone(P):
    _, w, h, x0, y0, x1, y1, zt = _box(P)               # inside the box only (tabs and outside stay as they are)
    return [Part.makeBox(x1 - x0 - 2 * WALL + 0.2, y1 - y0 - 2 * WALL + 0.2, 8.0, V(x0 + WALL - 0.1, y0 + WALL - 0.1, -0.1))]


def _lid_zone(P):
    _, w, h, x0, y0, x1, y1, zt = _box(P)
    return [cyl(ES_BOSS_D + 4.0, 4.0, ES_X, ES_Y, zt - 3.0)]


SOFTEN = {"ebox_tray": {"r_foot": 6.0, "r_v": 6.0, "r_top": 2.0, "c_in": 3.0, "protect": _tray_keep2, "in_zone": _tray_zone},
          "ebox_lid": {"r_v": 6.0, "r_top": 2.0, "c_in": 1.0, "protect": _lid_keep, "in_zone": _lid_zone}}
