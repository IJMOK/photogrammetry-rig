"""Platter targets: ArUco markers (DICT_4X4_50) and the yaw-0 arrow.

Pure Python (no FreeCAD) so tools/gen_targets.py can write cad/targets.json
from the very same layout that turntable.py cuts into the platters.

Frame: platter top surface seen from above, origin on the yaw axis, +Y
towards the camera at yaw 0, +X to the right, z up.

The inlay is WHITE on a dark disc: a marker's black cells are the dark disc
showing through, its white cells and 1-module quiet zone are inlay.
"""
import math

# DICT_4X4_50, ids 0..15: the 4x4 inner bits, row 0 on top, '1' = white.
# (from cv2.aruco.generateImageMarker; the 1-module black border is added here)
BITS = [
    ("1011", "0101", "0011", "0010"), ("0000", "1111", "1001", "1010"),
    ("0011", "0011", "0010", "1101"), ("1001", "1001", "0100", "0110"),
    ("0101", "0100", "1001", "1110"), ("0111", "1001", "1100", "1101"),
    ("1001", "1110", "0010", "1110"), ("1100", "0100", "1111", "0010"),
    ("1111", "1110", "1101", "1010"), ("1100", "1111", "0101", "0110"),
    ("1111", "1001", "1001", "0001"), ("0001", "0001", "1010", "0111"),
    ("0000", "1110", "1011", "0111"), ("0010", "1010", "0000", "1111"),
    ("0010", "0100", "1011", "0001"), ("0010", "0110", "0011", "1110"),
]

# disc diameter -> (marker count, marker size incl. its black border, mm)
# sizes from a blur test (10 Dec): with multi-scale detection 18 mm markers survive ~32 px of
# defocus blur at 60 deg tilt vs ~24 px for 13.5 mm; 7 of them no longer fit the 140 disc
SPEC = {140: (6, 18.0), 250: (12, 21.0)}
NOZZLE_MIN = 1.5            # smallest printed cell, mm
CROSS_KEEP = 6.5            # radius kept clear round a crosshair
LABEL_KEEP = 10.0           # ... and round a "50 mm" label
EDGE = 1.5                  # quiet zone's outer corner stays this far inside the rim


def black_cells(mid):
    """(col, row) of black cells in the 6x6 grid (0,0 = top-left, border included)."""
    out = []
    for r in range(6):
        for c in range(6):
            if r in (0, 5) or c in (0, 5) or BITS[mid][r - 1][c - 1] == "0":
                out.append((c, r))
    return out


def arrow(dia):
    """Yaw-0 arrow on +Y, pointing at the camera: dict of mm values."""
    k = dia / 140.0
    return dict(tip=62.0 * k if dia < 200 else 113.0, head_len=9.0 * k, head_w=9.0 * k,
                shaft_w=3.0 * k, shaft_len=12.0 * k, notch_w=4.0, notch_d=3.5 * (1 + 0.5 * (k > 1)))


def arrow_polygon(dia):
    a = arrow(dia)
    t, hl, hw, sw, sl = a["tip"], a["head_len"], a["head_w"], a["shaft_w"], a["shaft_len"]
    b = t - hl
    return [(0, t), (hw / 2, b), (sw / 2, b), (sw / 2, b - sl), (-sw / 2, b - sl), (-sw / 2, b), (-hw / 2, b)]


def arrow_keep(dia):
    """Rectangle (x0, x1, y0, y1) blobs keep out of."""
    a = arrow(dia)
    return (-a["head_w"] / 2 - 1.0, a["head_w"] / 2 + 1.0,
            a["tip"] - a["head_len"] - a["shaft_len"] - 1.0, dia / 2.0)


def _pt_rot(u, v, cx, cy, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (cx + u * c - v * s, cy + u * s + v * c)


def square_corners(m, scale=1.0):
    h = m["size"] * 8.0 / 6.0 / 2.0 * scale          # quiet-zone half side
    return [_pt_rot(u, v, m["center"][0], m["center"][1], m["rot_deg"])
            for u, v in ((-h, h), (h, h), (h, -h), (-h, -h))]


def dist_to_square(px, py, m):
    """Distance from a point to the marker's quiet-zone square (0 inside)."""
    h = m["size"] * 8.0 / 6.0 / 2.0
    c, s = math.cos(math.radians(-m["rot_deg"])), math.sin(math.radians(-m["rot_deg"]))
    dx, dy = px - m["center"][0], py - m["center"][1]
    u, v = dx * c - dy * s, dx * s + dy * c
    return math.hypot(max(abs(u) - h, 0.0), max(abs(v) - h, 0.0))


def _fixed_keepouts(dia, scale_mm):
    off = dia / 2.0 - 12.0
    d = scale_mm / 2.0
    circles = [(x, y, CROSS_KEEP) for x, y in ((-d, -off), (d, -off), (-off, -d), (-off, d))]
    circles += [(0.0, -off, LABEL_KEEP), (-off, 0.0, LABEL_KEEP)]
    return circles


def layout(dia, scale_mm=50.0):
    """Marker list for a disc of diameter dia (140 or 250)."""
    n, size = SPEC[int(round(dia))]
    mod = size / 6.0
    assert mod >= NOZZLE_MIN, "marker cell below the printable minimum"
    h = size * 8.0 / 6.0 / 2.0
    circles = _fixed_keepouts(dia, scale_mm)
    ax0, ax1, ay0, ay1 = arrow_keep(dia)
    R = math.sqrt(max((dia / 2.0 - EDGE) ** 2 - h ** 2, 0)) - h   # outer corners on r = rim - EDGE

    def make(a):
        cx, cy = R * math.cos(math.radians(a)), R * math.sin(math.radians(a))
        return dict(center=[cx, cy], size=size, rot_deg=a - 90.0)    # marker top points outwards

    def feasible(a):
        m = make(a)
        for x, y, r in circles:
            if dist_to_square(x, y, m) < r + 1.0:
                return False
        cs = square_corners(m)
        xs, ys = [p[0] for p in cs], [p[1] for p in cs]
        if min(xs) < ax1 + 1.0 and max(xs) > ax0 - 1.0 and max(ys) > ay0 - 1.0:
            return False
        return True

    cand = [k * 0.5 for k in range(720) if feasible(k * 0.5)]
    sep = 2.0 * math.degrees(math.asin(min((h * 1.0 + 1.0) / R, 1.0)))   # no overlap between neighbours

    def adist(a, b):
        d = abs(a - b) % 360.0
        return min(d, 360.0 - d)

    chosen = [min(cand, key=lambda a: adist(a, 0.0))]
    while len(chosen) < n:
        best = max((a for a in cand if min(adist(a, c) for c in chosen) >= sep),
                   key=lambda a: min(adist(a, c) for c in chosen))
        chosen.append(best)
    chosen.sort()
    out = []
    for i, a in enumerate(chosen):
        m = make(a)
        m["id"] = i
        m["angle_deg"] = a
        out.append(m)
    return out


def marker_json(m):
    """Marker entry for targets.json (corners TL, TR, BR, BL of the marker's
    black border, as seen from above, in OpenCV order)."""
    hs = m["size"] / 2.0
    cx, cy = m["center"]
    corners = [_pt_rot(u, v, cx, cy, m["rot_deg"]) for u, v in ((-hs, hs), (hs, hs), (hs, -hs), (-hs, -hs))]
    r = lambda v: round(v, 4)
    return {"id": m["id"], "center": [r(cx), r(cy)], "size": m["size"], "rot_deg": r(m["rot_deg"]),
            "corners": [[r(x), r(y)] for x, y in corners]}


def targets_json(scale_mm=50.0):
    return {"dictionary": "DICT_4X4_50", "units": "mm",
            "frame": "platter top surface, origin on the yaw axis, +Y towards the camera at yaw 0, z up",
            "discs": {str(d): {"markers": [marker_json(m) for m in layout(d, scale_mm)]} for d in SPEC},
            "crosshair_mm": scale_mm}
