"""Box for the milled controller PCB, driven by electronics/pcb/outline.json
(written by tools/gen_pcb.py). Copper side down on 4 bosses with M3
inserts; M3x8 from the top through the board's fixing holes.

  ebox_tray  floor + walls + bosses; cable slot on the left (12 V + both
             motors), USB slot on the right, slot on the top edge for the
             home / E-stop / LED leads; two tabs for wood screws to the
             base board
  ebox_lid   vented over the drivers and the ESP32; 4x M3x8 into inserts in
             the tray's corner posts

Local frame: board bottom-left corner at the origin, board copper face at
z = BOSS_H above the tray floor top (floor top z = 0).
"""
import json
import os

import FreeCAD as App
import Part

from lib.body import cyl

V = App.Vector

WALL, FLOOR, BOSS_H, GAP = 2.4, 2.0, 6.0, 2.0
GAP_X = POST_X = 10.0      # room at each end for the lid posts, clear of the board
LID_T = 2.0
POST = 9.0                 # corner posts for the lid screws


def outline():
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    return json.load(open(os.path.join(root, "electronics", "pcb", "outline.json")))


def _box(P):
    o = outline()
    w, h = o["board"]["w"], o["board"]["h"]
    top_parts = max(v for k, v in o["heights_above_board"].items() if k != "note")
    x0, y0 = -GAP_X - WALL, -GAP - WALL
    x1, y1 = w + GAP_X + WALL, h + GAP + WALL
    zt = BOSS_H + o["board"]["thickness"] + top_parts + 3.0     # tray wall top
    return o, w, h, x0, y0, x1, y1, zt


def ebox_tray(P):
    o, w, h, x0, y0, x1, y1, zt = _box(P)
    s = Part.makeBox(x1 - x0, y1 - y0, zt + FLOOR, V(x0, y0, -FLOOR))
    s = s.cut(Part.makeBox(x1 - x0 - 2 * WALL, y1 - y0 - 2 * WALL, zt + 1, V(x0 + WALL, y0 + WALL, 0)))
    for cx, cy in o["fixing_holes"]["centres"]:
        s = s.fuse(cyl(7.0, BOSS_H, cx, cy, -0.01))
        s = s.cut(cyl(P.insert_d, P.insert_l, cx, cy, BOSS_H - P.insert_l + 0.01))
    for cx, cy in ((x0 + WALL, y0 + WALL), (x1 - WALL - POST, y0 + WALL), (x0 + WALL, y1 - WALL - POST), (x1 - WALL - POST, y1 - WALL - POST)):
        post = Part.makeBox(POST, POST, zt, V(cx, cy, 0))
        s = s.fuse(post)
        s = s.cut(cyl(P.insert_d, P.insert_l, cx + POST / 2.0, cy + POST / 2.0, zt - P.insert_l + 0.01))
    zb = BOSS_H + o["board"]["thickness"]                       # board top face
    ea = o["edge_access"]
    # left: one slot for 12 V and both motor leads (y from below pitch to above yaw)
    ylo = min(ea["motors"]["pitch_y"], ea["power_in"]["y"]) - 8.0
    yhi = max(ea["motors"]["yaw_y"], ea["power_in"]["y"]) + 8.0
    s = s.cut(Part.makeBox(WALL + 2, yhi - ylo, zt - zb + 1, V(x0 - 1, ylo, zb)))
    # right: USB
    yu = ea["usb"]["y"]
    s = s.cut(Part.makeBox(WALL + 2, 14.0, 10.0, V(x1 - WALL - 1, yu - 7.0, zb + 2.0)))
    # top edge: sensor leads
    s = s.cut(Part.makeBox(30.0, WALL + 2, 10.0, V(w / 2.0 - 15.0, y1 - WALL - 1, zt - 10.0)))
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
    for cx, cy in ((x0 + WALL, y0 + WALL), (x1 - WALL - POST, y0 + WALL), (x0 + WALL, y1 - WALL - POST), (x1 - WALL - POST, y1 - WALL - POST)):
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
    for cx, cy in ((x0 + WALL, y0 + WALL), (x1 - WALL - POST, y0 + WALL), (x0 + WALL, y1 - WALL - POST), (x1 - WALL - POST, y1 - WALL - POST)):
        lip = lip.cut(Part.makeBox(POST + 0.6, POST + 0.6, 4.0, V(cx - 0.3, cy - 0.3, zt - 3.0)))
    s = s.fuse(lip)
    return s.removeSplitter()


PARTS = {
    "ebox_tray": (ebox_tray, "PETG", "floor down", None),
    "ebox_lid": (ebox_lid, "PETG", "top face down (lip up)", (1, 0, 0, 180)),
}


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
    return out


# edge finishing (lib/soften.py): the tray sits in a ply pocket
SOFTEN = {"ebox_tray": {"r_foot": 6.0, "r_v": 6.0, "r_top": 2.0}, "ebox_lid": {"r_v": 6.0, "r_top": 2.0}}
