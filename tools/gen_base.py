"""Routed 12 mm ply base board: layout, G-code for the PrintNC (one 5 mm flat
end mill), drawing and checks.

    python tools/cad.py assembly      # writes cad/out/base/footprints.json
    python tools/gen_base.py          # this: features + G-code + drawing + checks
    python tools/cad.py assembly      # again, to show the routed board in the rig

Inputs: cad/out/base/footprints.json (outline at the board's top of every part
that stands on it, from the CAD). Outputs in cad/out/base/:
  base_features.json   outline, pockets, through cuts, underside channels (rig frame)
  cam/A1..A4, B1 *.nc  G-code, side A (top) then side B (underside, after the flip)
  base-board.svg       1:1 drawing, both sides
  checks.md            what was checked

Rig frame: origin on the yaw axis, +Y towards the camera. Machine frame, side A:
X0 Y0 = the board's bottom-left corner (camera end away from you = +Y), Z0 = top of
the ply. Side B: the board flipped left-to-right about the dowel line (rig x = 0),
which stays put because the dowels sit in the sacrificial sheet.

G-code dialect as the PCB and Rob's NX jobs: G21 G90 G17 G40 G94 G54, no tool
changes, no G43/G28, no canned cycles; LinuxCNC-safe comments.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "cad" / "out" / "base"
CAM = OUT / "cam"

# ---- stock and tool (measure the ply: change PLY_T and rerun) ----
PLY_T = 12.0              # ply thickness
SAC_T = 3.0               # sacrificial MDF under it (Rob's is 3 mm)
THROUGH = PLY_T + 0.4     # through cuts go 0.4 into the sacrificial sheet
TOOL_D = 5.0              # flat end mill
R = TOOL_D / 2.0
RPM = 18000
FEED = 1500.0             # mm/min cutting (5 mm 2-flute in ply: ~0.04 mm/tooth)
PLUNGE = 300.0
RAMP_L = 25.0             # ramp in along the path instead of plunging
DOC = 3.0                 # depth per pass
STEPOVER = 2.0            # pocket clearing (40 % of the tool)
Z_SAFE, Z_CLEAR = 5.0, 25.0
TAB_W, TAB_H = 8.0, 2.5   # tabs left on through cuts (width along the path, height)

# ---- layout ----
MARGIN = 30.0             # board edge beyond the outermost footprint
EDGE_CLEAR = 15.0         # ... and beyond anything standing on the board (motors, lights), seen from above
CORNER_R = 25.0
POCKET_DEPTH = 2.0        # locating pockets for the printed feet
POCKET_CLEAR = 0.3        # per side
CABLE_HOLE = (14.0, 24.0) # cable drop slot beside each upright and the electronics box
CHANNEL_W, CHANNEL_D = 10.0, 6.0
DOWEL_D = 6.0             # 6 mm dowels (or drill shanks) in the sacrificial sheet
HANDLE = (110.0, 32.0)    # hand-hold slots
LIGHTEN = False           # Rob 9 Dec: no lightening holes, just hand holds + wall keyholes
KEYHOLE = dict(head_d=12.0, slot_w=6.0, slot_l=15.0, pitch=400.0, from_edge=45.0)   # hangs on 2 pan-head screws (400 = UK stud centres)
LIGHT_KEEP = 30.0         # lightening holes stay this far from everything
LIGHT_RIB = 30.0          # ribs between lightening holes
LIGHT_GRID = 150.0
LIGHT_MIN_AREA = 2500.0
MIN_WEB = 8.0             # thinnest wood allowed between cuts

FMT = lambda v: f"{v:.3f}".rstrip("0").rstrip(".") if abs(v) > 5e-4 else "0"


# ------------------------------------------------------------------ layout
EXTENT = None


def load_footprints():
    global EXTENT
    fp = json.loads((OUT / "footprints.json").read_text(encoding="utf-8"))
    EXTENT = fp.get("extent")
    parts = {}
    for name, rings in fp["parts"].items():
        polys = [Polygon(r).buffer(0) for r in rings if len(r) > 3]
        polys = [p for p in polys if p.area > 1]
        if polys:
            parts[name] = unary_union(polys)
    return parts


def rounded_rect(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=16)


def slot(cx, cy, length, width, angle=0.0):
    s = LineString([(-(length - width) / 2, 0), ((length - width) / 2, 0)]).buffer(width / 2, quad_segs=16)
    return affinity.translate(affinity.rotate(s, angle, origin=(0, 0)), cx, cy)


def relieved_pocket(foot):
    """Foot + POCKET_CLEAR, plus a small round relief wherever the tool's R2.5
    corners would leave wood the foot needs (a sharp outside corner on the foot)."""
    pocket = foot.buffer(POCKET_CLEAR, join_style="mitre").simplify(0.02)
    for _ in range(6):
        milled = pocket.buffer(-R).buffer(R, quad_segs=16)
        miss = foot.difference(milled)
        gs = [g for g in (miss.geoms if hasattr(miss, "geoms") else [miss]) if g.area > 1e-4]
        if not gs:
            break
        for g in gs:
            c = g.centroid
            pocket = pocket.union(Point(c.x, c.y).buffer(R * 1.2).intersection(foot.buffer(R + POCKET_CLEAR)))
            pocket = pocket.union(Point(c.x, c.y).buffer(R + 0.2, quad_segs=16))
    return pocket.buffer(0)


def layout(parts):
    feet = unary_union(list(parts.values()))
    x0, y0, x1, y1 = feet.bounds
    x0, y0, x1, y1 = x0 - MARGIN, y0 - MARGIN, x1 + MARGIN, y1 + MARGIN
    if EXTENT:                                     # nothing overhangs the board
        x0, y0 = min(x0, EXTENT[0] - EDGE_CLEAR), min(y0, EXTENT[1] - EDGE_CLEAR)
        x1, y1 = max(x1, EXTENT[2] + EDGE_CLEAR), max(y1, EXTENT[3] + EDGE_CLEAR)
    hw = max(abs(x0), abs(x1))                     # symmetric about x = 0 (the flip line)
    outline = rounded_rect(-hw, y0, hw, y1, CORNER_R)

    pockets = []
    for name, poly in sorted(parts.items()):
        pockets.append({"name": name, "poly": relieved_pocket(poly), "depth": POCKET_DEPTH})

    # cable drops: beside each upright (towards the electronics box) and the box's cable wall
    through = []
    holes = {}
    ebox = parts.get("ebox_tray")
    for name in ("upright_drive", "upright_idle"):
        if name in parts:
            p = parts[name]
            bx0, by0, bx1, by1 = p.bounds
            cx = (bx0 + bx1) / 2
            # first choice on the -Y side (towards the box); if a pocket is in the way
            # (the box sits behind the drive upright), outboard of the foot
            out_x = bx1 + CABLE_HOLE[0] / 2 + 14.0 if cx > 0 else bx0 - CABLE_HOLE[0] / 2 - 14.0
            others = unary_union([relieved_pocket(q) for n, q in parts.items() if n != name]).buffer(MIN_WEB + 1.0)
            for c in ((cx, by0 - CABLE_HOLE[1] / 2 - 10.0), (out_x, (by0 + by1) / 2)):
                if not slot(c[0], c[1], CABLE_HOLE[1], CABLE_HOLE[0], 90).intersects(others):
                    break
            holes[name] = c
    if ebox is not None:
        bx0, by0, bx1, by1 = ebox.bounds
        holes["ebox_tray"] = (bx0 - CABLE_HOLE[0] / 2 - 12.0, (by0 + by1) / 2)
    for name, (cx, cy) in holes.items():
        through.append({"name": f"cable drop: {name}", "poly": slot(cx, cy, CABLE_HOLE[1], CABLE_HOLE[0], 90), "tabs": 0})

    # underside channels: each upright's drop to the box's drop, square runs
    underside = []
    if "ebox_tray" in holes:
        ex, ey = holes["ebox_tray"]
        for name in ("upright_drive", "upright_idle"):
            if name in holes:
                hx, hy = holes[name]
                path = LineString([(hx, hy), (hx, ey), (ex, ey)]) if abs(hx - ex) > 1 else LineString([(hx, hy), (ex, ey)])
                underside.append({"name": f"channel: {name}", "path": list(path.coords),
                                  "poly": path.buffer(CHANNEL_W / 2, quad_segs=12), "depth": CHANNEL_D})

    # flip dowels on the x = 0 line, clear of everything
    keep = unary_union([pk["poly"] for pk in pockets] + [t["poly"] for t in through])
    dowels = []
    oy0, oy1 = outline.bounds[1], outline.bounds[3]
    for start, step in ((oy0 + 15.0, 5.0), (oy1 - 15.0, -5.0)):
        y = start
        while oy0 + 12 < y < oy1 - 12:
            c = Point(0, y).buffer(DOWEL_D / 2 + MIN_WEB)
            if not c.intersects(keep) and not any(c.intersects(u["poly"]) for u in underside):
                dowels.append((0.0, y))
                break
            y += step
    for x, y in dowels:
        through.append({"name": "flip dowel", "poly": Point(x, y).buffer(DOWEL_D / 2, quad_segs=24), "tabs": 0, "dowel": True})

    # hand holds: one on each long side, slot along the edge, as near the middle as is clear
    busy = unary_union([keep] + [u["poly"] for u in underside] + [t["poly"] for t in through]).buffer(15.0)
    cy_mid = (oy0 + oy1) / 2
    for sx in (-1, 1):
        cx = sx * (hw - 22.0 - HANDLE[1] / 2)
        for k in range(0, 60):
            for sgn in (1, -1):
                cy = cy_mid + sgn * k * 5.0
                s = slot(cx, cy, HANDLE[0], HANDLE[1], 90)
                if s.within(outline.buffer(-15)) and not s.intersects(busy):
                    through.append({"name": "hand hold", "poly": s, "tabs": 2})
                    busy = busy.union(s.buffer(15.0))
                    break
            else:
                continue
            break

    # wall keyholes near the +Y (camera) end: hung from there the heavy end is down.
    # Head hole, then a slot towards the top edge; the screw heads sit on the board's face
    k = KEYHOLE
    for sx in (-1, 1):
        cx, cy = sx * k["pitch"] / 2, oy1 - k["from_edge"]
        kp = unary_union([Point(cx, cy).buffer(k["head_d"] / 2, quad_segs=24),
                          slot(cx, cy + k["slot_l"] / 2, k["slot_l"] + k["slot_w"], k["slot_w"], 90)])
        through.append({"name": "wall keyhole", "poly": kp, "tabs": 0})

    # lightening: what's left, in a grid of ribs
    if LIGHTEN:
        busy_all = unary_union([pk["poly"] for pk in pockets] + [t["poly"] for t in through]
                               + [u["poly"] for u in underside]).buffer(LIGHT_KEEP)
        free = outline.buffer(-LIGHT_KEEP).difference(busy_all)
        ribs = []
        g = LIGHT_GRID
        for i in range(-6, 7):
            ribs.append(box(i * g - LIGHT_RIB / 2, oy0 - 50, i * g + LIGHT_RIB / 2, oy1 + 50))
            ribs.append(box(-hw - 50, cy_mid + i * g - LIGHT_RIB / 2, hw + 50, cy_mid + i * g + LIGHT_RIB / 2))
        free = free.difference(unary_union(ribs))
        free = free.buffer(-12.0).buffer(12.0, quad_segs=12)        # round every corner R12+
        geoms = list(free.geoms) if isinstance(free, MultiPolygon) else [free]
        for gpoly in geoms:
            if gpoly.area >= LIGHT_MIN_AREA:
                through.append({"name": "lightening", "poly": gpoly.simplify(0.05), "tabs": 2})

    return {"outline": outline, "pockets": pockets, "through": through, "underside": underside,
            "dowels": dowels, "half_width": hw}


# ------------------------------------------------------------------ toolpaths
def rings(geom):
    gs = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
    out = []
    for g in gs:
        if g.is_empty:
            continue
        out.append(list(g.exterior.coords))
        out += [list(i.coords) for i in g.interiors]
    return out


def clearing_rings(poly):
    """Concentric tool-centre rings that clear `poly` (inside out at the end = outermost last)."""
    out = []
    cur = poly.buffer(-R, join_style="round")
    while not cur.is_empty and cur.area > 0.01:
        out += rings(cur)
        cur = cur.buffer(-STEPOVER, join_style="round")
    out.reverse()                       # innermost first, finish on the outline
    return out


class G:
    def __init__(self, title, notes):
        c = lambda t: "(" + t.replace("(", "[").replace(")", "]") + ")"
        self.lines = ["%", c(title), c(f"TOOL: {TOOL_D:g}MM FLAT 2-FLUTE END MILL, {RPM} RPM")] + [c(n) for n in notes] + [
            "G21 G90 G17 G40 G94 G54", f"G00 Z{FMT(Z_CLEAR)}", f"S{RPM} M03", "G04 P3"]
        self.z = Z_CLEAR
        self.length = 0.0
        self.pos = None

    def rapid(self, x, y):
        if self.z < Z_SAFE:
            self.lines.append(f"G00 Z{FMT(Z_SAFE)}")
            self.z = Z_SAFE
        self.lines.append(f"G00 X{FMT(x)} Y{FMT(y)}")
        self.pos = (x, y)

    def feed_to(self, x, y, z=None, f=None):
        s = f"G01 X{FMT(x)} Y{FMT(y)}" + (f" Z{FMT(z)}" if z is not None else "") + (f" F{FMT(f)}" if f else "")
        if self.pos:
            self.length += math.dist(self.pos, (x, y))
        self.lines.append(s)
        self.pos = (x, y)
        if z is not None:
            self.z = z

    def down(self, z):
        if self.z > 1.0:
            self.lines.append("G00 Z1")
        self.lines.append(f"G01 Z{FMT(z)} F{FMT(PLUNGE)}")
        self.z = z

    def end(self):
        self.lines += [f"G00 Z{FMT(Z_CLEAR)}", "M05", "G00 X0 Y0", "M30", "%"]
        return "\n".join(self.lines) + "\n"


def _walk(ring, dist):
    """Point at arc length `dist` along a closed ring."""
    d = dist % ring_len(ring)
    for a, b in zip(ring, ring[1:]):
        L = math.dist(a, b)
        if d <= L:
            t = d / L if L else 0
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        d -= L
    return ring[-1]


def ring_len(ring):
    return sum(math.dist(a, b) for a, b in zip(ring, ring[1:]))


def densify(ring, step=2.0):
    out = [ring[0]]
    for a, b in zip(ring, ring[1:]):
        n = max(1, int(math.ceil(math.dist(a, b) / step)))
        for k in range(1, n + 1):
            out.append((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n))
    return out


def cut_ring(g: G, ring, z_target, z_from, tabs=0, tab_top=None, link=False):
    """One loop round a closed ring at z_target, ramping down from z_from over RAMP_L.
    With tabs, the tool rises to tab_top over `tabs` evenly spaced TAB_W gaps."""
    ring = densify(ring, 1.0)
    L = ring_len(ring)
    tab_c = [L * (k + 0.5) / tabs for k in range(tabs)] if tabs else []
    half = (TAB_W + TOOL_D) / 2
    if link and g.pos is not None and abs(g.z - z_target) < 1e-6:
        g.feed_to(*ring[0], f=FEED)          # step out to the next ring at depth (pocket clearing)
        z_from = z_target
    elif g.pos is None or math.dist(g.pos, ring[0]) > 0.01 or g.z > z_from + 1e-6:
        g.rapid(*ring[0])
        g.down(z_from)
    s = 0.0
    ramp = min(RAMP_L, L * 0.8)
    first = True
    pts = ring[1:] + ring[1:]          # second lap finishes the ramped part at full depth
    prev = ring[0]
    for p in pts:
        s += math.dist(prev, p)
        prev = p
        lap = s - L if s > L else s
        if s <= ramp:
            z = z_from + (z_target - z_from) * s / ramp
        else:
            z = z_target
        if tabs and tab_top is not None and any(abs(lap - c) < half for c in tab_c):
            z = max(z, tab_top)
        g.feed_to(p[0], p[1], z, FEED if first else None)
        first = False
        if s >= L + ramp:
            break


def depth_steps(total):
    n = max(1, math.ceil(total / DOC - 1e-9))
    return [-(total * (k + 1) / n) for k in range(n)]


def profile(g: G, ring, total, tabs=0):
    z_prev = 0.0
    tab_top = -total + TAB_H if tabs else None
    for z in depth_steps(total):
        cut_ring(g, ring, z, z_prev, tabs if (tabs and z < tab_top) else 0, tab_top)
        z_prev = z
    g.lines.append(f"G00 Z{FMT(Z_SAFE)}")
    g.z = Z_SAFE


def helix_hole(g: G, cx, cy, d, total):
    r = d / 2 - R
    if r <= 0.05:
        g.rapid(cx, cy)
        for z in depth_steps(total):
            g.down(z)
        g.lines.append(f"G00 Z{FMT(Z_SAFE)}")
        g.z = Z_SAFE
        return
    g.rapid(cx + r, cy)
    g.down(0.5)
    z = 0.5
    pitch = 1.0
    while z > -total:
        z = max(z - pitch, -total)
        g.lines.append(f"G02 X{FMT(cx + r)} Y{FMT(cy)} I{FMT(-r)} J0 Z{FMT(z)} F{FMT(FEED / 2)}")
    g.lines.append(f"G02 X{FMT(cx + r)} Y{FMT(cy)} I{FMT(-r)} J0")
    g.lines.append(f"G00 Z{FMT(Z_SAFE)}")
    g.z = Z_SAFE
    g.length += 2 * math.pi * r * (total + 0.5) / pitch


def order(items, key=lambda it: it[0][0]):
    out, cur = [], (0.0, 0.0)
    todo = list(items)
    while todo:
        i = min(range(len(todo)), key=lambda k: math.dist(cur, key(todo[k])))
        it = todo.pop(i)
        out.append(it)
        cur = key(it)
    return out


# ------------------------------------------------------------------ jobs
def to_machine_a(geom, x0, y0):
    """Side A: the board lies with its long side (rig Y, camera end) along machine +X.
    A rotation (seen from above): machine X = y - y0, machine Y = -x - x0
    (x0 = -half width), so rig +X (the drive upright side) is towards machine -Y."""
    return affinity.affine_transform(geom, [0, 1, -1, 0, -y0, -x0])


def to_machine_b(geom, x0, y0):
    """Side B: the board turned over about its long centre line (rig x = 0, machine
    Y = -x0), which the dowels keep in place: rig x -> -x."""
    return to_machine_a(affinity.scale(geom, -1, 1, origin=(0, 0)), x0, y0)


def minutes(g: G):
    return g.length / FEED * 1.25 + 0.5


def jobs(L):
    x0, y0, x1, y1 = L["outline"].bounds
    W, H = y1 - y0, x1 - x0                     # on the machine: long side along X
    setup = [f"STOCK: {PLY_T:g} MM PLY ON A {SAC_T:g} MM SACRIFICIAL SHEET, CLAMPED OUTSIDE {W:.0f} X {H:.0f}",
             "BOARD LONG SIDE ALONG X, CAMERA END TOWARDS +X",
             "ZERO SIDE A: X0 Y0 = BOARD FRONT-LEFT CORNER, Z0 = TOP OF THE PLY"]
    files = {}

    g = G("BASE BOARD - A1 FLIP DOWELS + CABLE DROPS", setup + [
        f"DOWEL HOLES {DOWEL_D:g} MM GO {SAC_T - 1:g} MM INTO THE SACRIFICIAL SHEET: LEAVE IT CLAMPED UNTIL SIDE B IS DONE"])
    for t in L["through"]:
        if t.get("dowel"):
            c = t["poly"].centroid
            helix_hole(g, c.x - x0, c.y - y0, DOWEL_D, PLY_T + SAC_T - 1.0)
    for t in order([t for t in L["through"] if t["name"].startswith("cable")], key=lambda t: (t["poly"].centroid.x - x0, t["poly"].centroid.y - y0)):
        for ring in rings(to_machine_a(t["poly"], x0, y0).buffer(-R)):
            profile(g, ring, THROUGH)
    files["A1_dowels_cable_drops.nc"] = g

    g = G("BASE BOARD - A2 LOCATING POCKETS", setup + [f"POCKETS {POCKET_DEPTH:g} MM DEEP, ONE PASS, CLEARED FROM THE MIDDLE OUT"])
    for pk in order(L["pockets"], key=lambda p: (p["poly"].centroid.x - x0, p["poly"].centroid.y - y0)):
        for k, ring in enumerate(clearing_rings(to_machine_a(pk["poly"], x0, y0))):
            cut_ring(g, ring, -pk["depth"], 0.0, link=k > 0)
        g.lines.append(f"G00 Z{FMT(Z_SAFE)}")
        g.z = Z_SAFE
    files["A2_pockets.nc"] = g

    g = G("BASE BOARD - A3 HAND HOLDS + WALL KEYHOLES", setup + [f"THROUGH CUTS WITH {TAB_H:g} MM TABS: CUT THE TABS AFTER SIDE B"])
    for t in order([t for t in L["through"] if t["name"] in ("hand hold", "lightening", "wall keyhole")],
                   key=lambda t: (t["poly"].centroid.x - x0, t["poly"].centroid.y - y0)):
        for ring in rings(to_machine_a(t["poly"], x0, y0).buffer(-R)):
            profile(g, ring, THROUGH, t["tabs"])
    files["A3_handholds_keyholes.nc"] = g

    g = G("BASE BOARD - A4 OUTLINE", setup + ["OUTSIDE PROFILE WITH 6 TABS. DON'T UNCLAMP: SEE THE SETUP SHEET FOR THE FLIP"])
    for ring in rings(to_machine_a(L["outline"], x0, y0).buffer(R, quad_segs=16)):
        profile(g, ring[::-1] if Polygon(ring).exterior.is_ccw else ring, THROUGH, 6)   # climb-free: conventional on the outside
    files["A4_outline.nc"] = g

    setup_b = [f"SIDE B: CUT THE TABS, FLIP THE BOARD LEFT-TO-RIGHT ONTO THE TWO {DOWEL_D:g} MM DOWELS, CLAMP AT THE EDGES",
               "ZERO SIDE B: SAME X0 Y0 AS SIDE A - DON'T RE-ZERO XY. Z0 = TOP OF THE FLIPPED BOARD: RE-TOUCH Z"]
    g = G("BASE BOARD - B1 UNDERSIDE CABLE CHANNELS", setup_b + [f"CHANNELS {CHANNEL_W:g} WIDE {CHANNEL_D:g} DEEP"])
    for ch in L["underside"]:
        crs = clearing_rings(to_machine_b(ch["poly"], x0, y0))
        z_prev = 0.0
        for z in depth_steps(ch["depth"]):
            for k, ring in enumerate(crs):
                cut_ring(g, ring, z, z_prev, link=k > 0)
            z_prev = z
        g.lines.append(f"G00 Z{FMT(Z_SAFE)}")
        g.z = Z_SAFE
    files["B1_underside_channels.nc"] = g
    return files, (W, H)


# ------------------------------------------------------------------ checks + drawing
def checks(L, parts):
    rows = []
    ok_all = True

    def row(what, ok, detail):
        nonlocal ok_all
        ok_all &= ok
        rows.append(f"| {what} | {'pass' if ok else '**FAIL**'} | {detail} |")

    for pk in L["pockets"]:
        milled = pk["poly"].buffer(-R).buffer(R, quad_segs=16)          # what a 5 mm tool actually leaves
        foot = parts[pk["name"]]
        fits = foot.within(milled.buffer(0.01))
        worst = foot.difference(milled).area
        row(f"{pk['name']} drops into its pocket", fits, f"overlap with the tool's corner radii {worst:.2f} mm²")
    cuts = [("pocket " + p["name"], p["poly"]) for p in L["pockets"]] + [(t["name"], t["poly"]) for t in L["through"]]
    inner = L["outline"].buffer(-MIN_WEB)
    for name, poly in cuts:
        row(f"{name}: at least {MIN_WEB:g} mm from the edge", poly.within(inner), "")
    worst = 1e9
    for i in range(len(cuts)):
        for j in range(i + 1, len(cuts)):
            worst = min(worst, cuts[i][1].distance(cuts[j][1]))
    row(f"cuts at least {MIN_WEB:g} mm apart", worst >= MIN_WEB - 1e-6, f"closest {worst:.1f} mm")
    for t in L["through"]:
        if t["name"] in ("hand hold", "lightening", "wall keyhole") or t["name"].startswith("cable"):
            room = t["poly"].buffer(-R)
            row(f"{t['name']}: tool fits", not room.is_empty, "")
    row(f"channels leave {PLY_T - CHANNEL_D:g} mm of ply", PLY_T - CHANNEL_D >= 5.0, "")
    row("two flip dowels found", len(L["dowels"]) == 2, ", ".join(f"y {y:.0f}" for _, y in L["dowels"]))
    x0, y0, x1, y1 = L["outline"].bounds
    if EXTENT:
        e = box(*EXTENT)
        row(f"nothing overhangs the board ({EDGE_CLEAR:g} mm clear)", e.within(L["outline"].buffer(-EDGE_CLEAR + 0.01)),
            f"rig extent {EXTENT[2] - EXTENT[0]:.0f} x {EXTENT[3] - EXTENT[1]:.0f}")
    row("board fits the PrintNC (900 x 600)", max(x1 - x0, y1 - y0) <= 900 and min(x1 - x0, y1 - y0) <= 600,
        f"{x1 - x0:.0f} x {y1 - y0:.0f} mm")
    return ok_all, rows


def svg(L):
    """1:1 drawing as it lies on the machine: side A on top, side B (flipped) below."""
    x0, y0, x1, y1 = L["outline"].bounds
    W, H = y1 - y0, x1 - x0                     # machine frame: long side along X
    gap = 40.0

    def path(geom, dy, mirror=False):
        g = to_machine_b(geom, x0, y0) if mirror else to_machine_a(geom, x0, y0)
        d = ""
        for r in rings(g):
            d += "M" + " L".join(f"{x:.2f},{dy + H - y:.2f}" for x, y in r) + " Z "
        return d

    total = 2 * H + gap + 30
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.1f}mm" height="{total:.1f}mm" '
           f'viewBox="0 -30 {W:.1f} {total:.1f}" font-family="Arial">']
    for dy, side, mirror in ((0.0, "A: top. Camera end on the right (+X), machine X0 Y0 bottom-left", False),
                             (H + gap, "B: underside, after turning the board over on the dowels", True)):
        out.append(f'<text x="2" y="{dy - 6:.1f}" font-size="8">Side {side}</text>')
        out.append(f'<path d="{path(L["outline"], dy, mirror)}" fill="#e8d3a8" stroke="#000" stroke-width="0.6"/>')
        if not mirror:
            for pk in L["pockets"]:
                out.append(f'<path d="{path(pk["poly"], dy)}" fill="#c9a86b" stroke="#6b4e1f" stroke-width="0.4"/>')
                c = to_machine_a(pk["poly"], x0, y0).centroid
                out.append(f'<text x="{c.x:.1f}" y="{dy + H - c.y:.1f}" font-size="5" text-anchor="middle">{pk["name"]}</text>')
        else:
            for ch in L["underside"]:
                out.append(f'<path d="{path(ch["poly"], dy, True)}" fill="#c9a86b" stroke="#6b4e1f" stroke-width="0.4"/>')
        for tt in L["through"]:
            out.append(f'<path d="{path(tt["poly"], dy, mirror)}" fill="#fff" stroke="#000" stroke-width="0.4"/>')
    out.append(f'<line x1="5" y1="{total - 40}" x2="55" y2="{total - 40}" stroke="#000" stroke-width="0.8"/>'
               f'<text x="5" y="{total - 43}" font-size="5">50 mm (check the print scale)</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"

def features_json(L):
    def pts(poly):
        return [[round(x, 3), round(y, 3)] for x, y in poly.exterior.coords]
    return {
        "_note": "Generated by tools/gen_base.py: rig frame (yaw axis origin, +Y camera), mm. "
                 "Pocket depth from the top, underside depth from the bottom.",
        "thickness": PLY_T,
        "outline": pts(L["outline"]),
        "pockets": [{"name": p["name"], "poly": pts(p["poly"]), "depth": p["depth"]} for p in L["pockets"]],
        "through": [{"name": t["name"], "poly": pts(t["poly"])} for t in L["through"]],
        "underside": [{"name": u["name"], "poly": pts(u["poly"]), "depth": u["depth"]} for u in L["underside"]],
    }


def main():
    parts = load_footprints()
    L = layout(parts)
    files, (W, H) = jobs(L)
    CAM.mkdir(parents=True, exist_ok=True)
    for old in CAM.glob("*.nc"):
        old.unlink()
    times = []
    for name, g in files.items():
        (CAM / name).write_text(g.end(), encoding="utf-8", newline="\n")
        times.append(f"| {name} | {g.length / 1000:.1f} m | ~{minutes(g):.0f} min |")
    (OUT / "base_features.json").write_text(json.dumps(features_json(L), indent=1), encoding="utf-8", newline="\n")
    (OUT / "base-board.svg").write_text(svg(L), encoding="utf-8", newline="\n")
    ok, rows = checks(L, parts)
    md = ["# Base board checks", "", "Generated by `tools/gen_base.py`; don't edit.", "",
          f"Board {W:.0f} × {H:.0f} mm from {PLY_T:g} mm ply, {TOOL_D:g} mm end mill. "
          f"{len(L['pockets'])} pockets, {len(L['through'])} through cuts, {len(L['underside'])} underside channels.", "",
          "| Check | Result | Detail |", "|---|---|---|"] + rows + ["", "| File | Cut length | Time |", "|---|---|---|"] + times
    (OUT / "checks.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print(f"board {W:.0f} x {H:.0f}: {len(L['pockets'])} pockets, {len(L['through'])} through, "
          f"{len(L['underside'])} channels; checks {'pass' if ok else 'FAIL'}")
    for r in rows:
        if "FAIL" in r:
            print(" ", r)
    for t in times:
        print(" ", t)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
