"""Routed 12 mm ply base board: layout, G-code for the PrintNC (one 5 mm flat
end mill), drawing and checks. Everything is milled from the top, one setup.

    python tools/cad.py assembly      # writes cad/out/base/footprints.json
    python tools/gen_base.py          # this: features + G-code + drawing + checks
    python tools/cad.py assembly      # again, to show the routed board in the rig

Inputs: cad/out/base/footprints.json (outline at the board's top of every part
that stands on it, from the CAD) and cad/params.csv rows base_* (channel, clip seats:
shared with cad/scripts/parts/base_clips.py). Outputs in cad/out/base/:
  base_features.json   outline, pockets (incl. channels + clip seats), through cuts, screw pilots
  cam/A1..A4 *.nc      G-code: channels + clip seats, pockets, hand holds, outline
  base-board.svg       1:1 drawing with the clip seats and screw pilot marks
  checks.md            what was checked

Cables run on top in a 14 mm channel from each upright to the electronics box
and are held down by printed bridge clips (parts/base_clips.py: cable_clip), each
sitting flush in two round seats and held by two 3.5 x 12 countersunk wood screws.
There are no cable-drop slots any more: the cables run over the surface and into
the box's side wall slot, nothing has to pass under a part.

Rig frame: origin on the yaw axis, +Y towards the camera. Machine frame:
X0 Y0 = the board's bottom-left corner (camera end away from you = +Y), Z0 = top of
the ply.

G-code dialect as the PCB and Rob's NX jobs: G21 G90 G17 G40 G94 G54, no tool
changes, no G43/G28, no canned cycles; LinuxCNC-safe comments.
"""
from __future__ import annotations

import csv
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
CABLE_HOLE = (14.0, 24.0) # clearance a cable start needs beside each upright (the old drop slot's size)


def _params():
    rows = {}
    with open(ROOT / "cad" / "params.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(l for l in f if l.strip() and not l.lstrip().startswith("#")):
            if r["group"] == "base":
                rows[r["name"]] = float(r["value"])
    return rows


BP = _params()            # shared with cad/scripts/parts/base_clips.py
CHANNEL_W, CHANNEL_D = BP["base_ch_w"], BP["base_ch_d"]
SEAT_D, SEAT_DEPTH, SEAT_WEB = BP["base_seat_d"], BP["base_seat_depth"], BP["base_seat_web"]
CLIP_PITCH, CLIP_CLEAR = BP["base_clip_pitch"], BP["base_seat_clear"]
SCREW_L = BP["base_screw_len"]
CLIP_OFF = CHANNEL_W / 2 + SEAT_WEB + SEAT_D / 2     # seat centre offset from the channel axis
BEND_CLIP = 24.0          # clip this far (centre) from a bend, along the leg
CH_POCKET_WEB = 4.0       # wood between a channel (or seat) and a locating pocket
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
    hw = max(abs(x0), abs(x1))                     # symmetric about x = 0
    outline = rounded_rect(-hw, y0, hw, y1, CORNER_R)

    pockets = []
    for name, poly in sorted(parts.items()):
        pockets.append({"name": name, "poly": relieved_pocket(poly), "depth": POCKET_DEPTH})

    # cable channel starts: beside each upright (towards the electronics box), and at the box's
    # cable wall. No through slots: the cables lie on top in the channel and enter the box's
    # wall slot, nothing has to reach under a part (the old underside route needed drops).
    through = []
    holes = {}
    horiz_first = set()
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
            if ebox is not None and ebox.bounds[0] < bx1 and ebox.bounds[2] > bx0 and ebox.bounds[3] < by0:
                # the box sits right behind this upright: run in the gap between them (cables now lie
                # on top, so they can no longer pass under the box's pocket as the old underside route did)
                # hug the upright (4 mm web + 1), not the gap's middle: past the foot's end the clips
                # then only have the box to clear on their far side
                c = (cx, relieved_pocket(p).bounds[1] - CH_POCKET_WEB - CHANNEL_W / 2 - 1.0)
                horiz_first.add(name)
            holes[name] = c
    if ebox is not None:
        bx0, by0, bx1, by1 = ebox.bounds
        holes["ebox_tray"] = (bx0 - CLIP_OFF - SEAT_D / 2 - CH_POCKET_WEB - 1.0, (by0 + by1) / 2)   # room for a clip across the last leg

    # top-face channels: each upright's start to the box's, square runs
    channels = []
    if "ebox_tray" in holes:
        ex, ey = holes["ebox_tray"]
        for name in ("upright_drive", "upright_idle"):
            if name in holes:
                hx, hy = holes[name]
                if name in horiz_first:
                    path = LineString([(hx, hy), (ex, hy), (ex, ey)])
                else:
                    path = LineString([(hx, hy), (hx, ey), (ex, ey)]) if abs(hx - ex) > 1 else LineString([(hx, hy), (ex, ey)])
                channels.append({"name": f"channel: {name}", "path": list(path.coords),
                                 "poly": path.buffer(CHANNEL_W / 2, quad_segs=12), "depth": CHANNEL_D})

    # cable clips: seats (counterbores) either side of the channel, a pair per clip
    pk_union = unary_union([pk["poly"] for pk in pockets])
    ch_union = unary_union([c["poly"] for c in channels]) if channels else Polygon()
    thr_union = unary_union([t["poly"] for t in through]) if through else Polygon()
    clips, noroom = [], []

    def clip_geom(x, y, ux, uy):
        """Seats and body of a clip centred (x, y) across a channel running along (ux, uy)."""
        nx, ny = -uy, ux
        seats = [Point(x + sg * nx * CLIP_OFF, y + sg * ny * CLIP_OFF).buffer(SEAT_D / 2, quad_segs=24) for sg in (-1, 1)]
        body = LineString([(x - nx * CLIP_OFF, y - ny * CLIP_OFF), (x + nx * CLIP_OFF, y + ny * CLIP_OFF)]).buffer(SEAT_D / 2 - CLIP_CLEAR, quad_segs=24)
        return seats, body

    def clip_ok(x, y, ux, uy):
        seats, body = clip_geom(x, y, ux, uy)
        for sp in seats:
            if sp.distance(ch_union) < SEAT_WEB - 0.01 or sp.distance(pk_union) < CH_POCKET_WEB - 0.01:
                return False
            if not sp.within(outline.buffer(-MIN_WEB)) or sp.distance(thr_union) < MIN_WEB:
                return False
            if any(sp.distance(q) < SEAT_WEB for c in clips for q in c["seats"]):
                return False
        return body.distance(pk_union) >= 1.0 and not body.intersects(thr_union)

    def stations(path):
        pts = [tuple(c) for c in path]
        segs = [(pts[i], pts[i + 1], math.dist(pts[i], pts[i + 1])) for i in range(len(pts) - 1)]
        tot = sum(sg[2] for sg in segs)
        ss, acc = [min(20.0, tot / 2), max(tot - 20.0, tot / 2)], 0.0
        for sg in segs[:-1]:
            acc += sg[2]
            ss += [acc - BEND_CLIP, acc + BEND_CLIP]
        ss = sorted(ss)
        out = [ss[0]]
        for v in ss[1:]:
            if v - out[-1] >= 30.0:
                out.append(v)
        fill = []
        for u, v in zip(out, out[1:]):
            n = math.ceil((v - u) / CLIP_PITCH - 1e-9)
            fill += [u + (v - u) * k / n for k in range(1, n)]
        return sorted(out + fill), segs

    for ch in channels:
        ss, segs = stations(ch["path"])
        for s0 in ss:
            acc, k = 0.0, 0
            while k < len(segs) - 1 and s0 > acc + segs[k][2]:
                acc += segs[k][2]
                k += 1
            (ax, ay), (bx_, by_), L = segs[k]
            ux, uy = (bx_ - ax) / L, (by_ - ay) / L
            if any(math.dist((c["x"], c["y"]), (ax + ux * (s0 - acc), ay + uy * (s0 - acc))) < 40.0
                   and abs(c["ux"] * ux + c["uy"] * uy) > 0.99 for c in clips):
                continue                                    # shared run: the other channel's clip serves
            for d in sorted(range(-40, 41, 2), key=abs):
                t = s0 - acc + d
                if not (0 <= t <= L):
                    continue
                x, y = ax + ux * t, ay + uy * t
                if clip_ok(x, y, ux, uy):
                    seats, body = clip_geom(x, y, ux, uy)
                    clips.append({"x": x, "y": y, "ux": ux, "uy": uy, "seats": seats, "body": body, "channel": ch["name"]})
                    break
            else:
                noroom.append((ax + ux * (s0 - acc), ay + uy * (s0 - acc)))   # between two pockets: no room for seats

    oy0, oy1 = outline.bounds[1], outline.bounds[3]

    # hand holds: one on each long side, slot along the edge, as near the middle as is clear
    busy = unary_union([pk_union, ch_union, thr_union] + [q for c in clips for q in c["seats"]]).buffer(15.0)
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
        busy_all = unary_union([pk_union, ch_union] + [t["poly"] for t in through]
                               + [q for c in clips for q in c["seats"]]).buffer(LIGHT_KEEP)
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

    return {"outline": outline, "pockets": pockets, "through": through, "channels": channels,
            "clips": clips, "noroom": noroom, "half_width": hw}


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


def minutes(g: G):
    return g.length / FEED * 1.25 + 0.5


def jobs(L):
    x0, y0, x1, y1 = L["outline"].bounds
    W, H = y1 - y0, x1 - x0                     # on the machine: long side along X
    setup = [f"STOCK: {PLY_T:g} MM PLY ON A {SAC_T:g} MM SACRIFICIAL SHEET, CLAMPED OUTSIDE {W:.0f} X {H:.0f}",
             "BOARD LONG SIDE ALONG X, CAMERA END TOWARDS +X",
             "ZERO SIDE A: X0 Y0 = BOARD FRONT-LEFT CORNER, Z0 = TOP OF THE PLY"]
    files = {}

    g = G("BASE BOARD - A1 CABLE CHANNELS + CLIP SEATS", setup + [
        f"CHANNELS {CHANNEL_W:g} WIDE {CHANNEL_D:g} DEEP, THEN {len(L['clips'])} CLIP SEATS D{SEAT_D:g} {SEAT_DEPTH:g} DEEP (FLUSH FEET)",
        "SCREW PILOTS ARE MARKED IN THE DRAWING ONLY: DRILL 2.5 MM, 10 MM DEEP, BY HAND"])
    chans = unary_union([c["poly"] for c in L["channels"]]) if L["channels"] else None
    if chans is not None:
        crs = []
        for part in (chans.geoms if hasattr(chans, "geoms") else [chans]):
            crs += clearing_rings(to_machine_a(part, x0, y0))
        z_prev = 0.0
        for z in depth_steps(CHANNEL_D):
            for k, ring in enumerate(crs):
                cut_ring(g, ring, z, z_prev, link=k > 0)
            z_prev = z
        g.lines.append(f"G00 Z{FMT(Z_SAFE)}")
        g.z = Z_SAFE
    for c in order([c for c in L["clips"] if c["seats"]], key=lambda c: (c["x"] - x0, c["y"] - y0)):
        for sp in c["seats"]:
            for k, ring in enumerate(clearing_rings(to_machine_a(sp, x0, y0))):
                cut_ring(g, ring, -SEAT_DEPTH, 0.0, link=k > 0)
            g.lines.append(f"G00 Z{FMT(Z_SAFE)}")
            g.z = Z_SAFE
    files["A1_channels_clip_seats.nc"] = g

    g = G("BASE BOARD - A2 LOCATING POCKETS", setup + [f"POCKETS {POCKET_DEPTH:g} MM DEEP, ONE PASS, CLEARED FROM THE MIDDLE OUT"])
    for pk in order(L["pockets"], key=lambda p: (p["poly"].centroid.x - x0, p["poly"].centroid.y - y0)):
        for k, ring in enumerate(clearing_rings(to_machine_a(pk["poly"], x0, y0))):
            cut_ring(g, ring, -pk["depth"], 0.0, link=k > 0)
        g.lines.append(f"G00 Z{FMT(Z_SAFE)}")
        g.z = Z_SAFE
    files["A2_pockets.nc"] = g

    g = G("BASE BOARD - A3 HAND HOLDS + WALL KEYHOLES", setup + [f"THROUGH CUTS WITH {TAB_H:g} MM TABS: CUT THE TABS BY HAND AFTER THE OUTLINE"])
    for t in order([t for t in L["through"] if t["name"] in ("hand hold", "lightening", "wall keyhole")],
                   key=lambda t: (t["poly"].centroid.x - x0, t["poly"].centroid.y - y0)):
        for ring in rings(to_machine_a(t["poly"], x0, y0).buffer(-R)):
            profile(g, ring, THROUGH, t["tabs"])
    files["A3_handholds_keyholes.nc"] = g

    g = G("BASE BOARD - A4 OUTLINE", setup + ["OUTSIDE PROFILE WITH 6 TABS, LAST. CUT THE TABS WITH A FLUSH SAW / CHISEL, THEN SAND"])
    for ring in rings(to_machine_a(L["outline"], x0, y0).buffer(R, quad_segs=16)):
        profile(g, ring[::-1] if Polygon(ring).exterior.is_ccw else ring, THROUGH, 6)   # climb-free: conventional on the outside
    files["A4_outline.nc"] = g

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
        if t["name"] in ("hand hold", "lightening", "wall keyhole"):
            room = t["poly"].buffer(-R)
            row(f"{t['name']}: tool fits", not room.is_empty, "")
    pk_union = unary_union([p["poly"] for p in L["pockets"]])
    ch_union = unary_union([c["poly"] for c in L["channels"]])
    seats = [q for c in L["clips"] for q in c["seats"]]
    st_union = unary_union(seats) if seats else Polygon()
    row(f"channels leave {PLY_T - CHANNEL_D:g} mm of ply", PLY_T - CHANNEL_D >= 5.0, f"{CHANNEL_W:g} wide x {CHANNEL_D:g} deep")
    row(f"clip seats leave {PLY_T - SEAT_DEPTH:g} mm of ply", PLY_T - SEAT_DEPTH >= 5.0, f"D{SEAT_D:g} x {SEAT_DEPTH:g} deep")
    row(f"{SCREW_L:g} mm screws stay in the ply (never through)", SCREW_L - BP["base_clip_top"] < PLY_T - 1.0,
        f"tip {SCREW_L - BP['base_clip_top']:.1f} deep of {PLY_T:g} ({PLY_T - (SCREW_L - BP['base_clip_top']):.1f} mm left)")
    row("clips placed", bool(L["clips"]), f"{len(L['clips'])} clips, {len(seats)} seats, {len(seats)} screws")
    row(f"channels {MIN_WEB:g} mm from the edge", ch_union.within(L["outline"].buffer(-MIN_WEB)), "")
    dch = ch_union.distance(pk_union)
    row(f"channels at least {CH_POCKET_WEB:g} mm from pockets", dch >= CH_POCKET_WEB - 1e-6, f"closest {dch:.1f} mm")
    dtc = ch_union.distance(unary_union([t["poly"] for t in L["through"]]))
    row(f"channels at least {MIN_WEB:g} mm from through cuts", dtc >= MIN_WEB - 1e-6, f"closest {dtc:.1f} mm")
    if seats:
        row(f"seats at least {SEAT_WEB:g} mm from channels, {CH_POCKET_WEB:g} mm from pockets", st_union.distance(ch_union) >= SEAT_WEB - 0.02
            and st_union.distance(pk_union) >= CH_POCKET_WEB - 1e-6,
            f"channel {st_union.distance(ch_union):.1f}, pockets {st_union.distance(pk_union):.1f} mm")
        row("seats tool fits", all(not sp.buffer(-R).is_empty for sp in seats), "")
        row("clip bodies clear of the printed feet", not any(c["body"].intersects(pk_union) for c in L["clips"] if c["body"]), "")
    # unclipped stretches: every point of every channel against the nearest clip
    cl = [Point(k["x"], k["y"]) for k in L["clips"]]
    gap, worst = 0.0, None
    for c in L["channels"]:
        ln = LineString(c["path"])
        for i in range(0, int(ln.length) + 1, 5):
            pt = Point(*ln.interpolate(i).coords[0])
            d = min(pt.distance(q) for q in cl)
            if d > gap:
                gap, worst = d, (pt.x, pt.y)
    nr = L["noroom"]
    row(f"clips every <= {CLIP_PITCH:g} mm (and at bends)", gap <= CLIP_PITCH / 2 + 1 or bool(nr),
        f"worst point {gap:.0f} mm from a clip" + (f"; {len(nr)} stations have no room for seats between two pockets "
        f"(unclipped run, see cross-cutting.md): " + ", ".join(f"({x:.0f},{y:.0f})" for x, y in nr) if nr else ""))
    x0, y0, x1, y1 = L["outline"].bounds
    if EXTENT:
        e = box(*EXTENT)
        row(f"nothing overhangs the board ({EDGE_CLEAR:g} mm clear)", e.within(L["outline"].buffer(-EDGE_CLEAR + 0.01)),
            f"rig extent {EXTENT[2] - EXTENT[0]:.0f} x {EXTENT[3] - EXTENT[1]:.0f}")
    row("board fits the PrintNC (900 x 600)", max(x1 - x0, y1 - y0) <= 900 and min(x1 - x0, y1 - y0) <= 600,
        f"{x1 - x0:.0f} x {y1 - y0:.0f} mm")
    return ok_all, rows


def svg(L):
    """1:1 drawing as it lies on the machine, camera end on the right."""
    x0, y0, x1, y1 = L["outline"].bounds
    W, H = y1 - y0, x1 - x0                     # machine frame: long side along X

    def path(geom):
        g = to_machine_a(geom, x0, y0)
        d = ""
        for r in rings(g):
            d += "M" + " L".join(f"{x:.2f},{H - y:.2f}" for x, y in r) + " Z "
        return d

    total = H + 70
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.1f}mm" height="{total:.1f}mm" '
           f'viewBox="0 -30 {W:.1f} {total:.1f}" font-family="Arial">',
           '<text x="2" y="-6" font-size="8">Top face (the only side). Camera end on the right (+X), machine X0 Y0 bottom-left</text>',
           f'<path d="{path(L["outline"])}" fill="#e8d3a8" stroke="#000" stroke-width="0.6"/>']
    for pk in L["pockets"]:
        out.append(f'<path d="{path(pk["poly"])}" fill="#c9a86b" stroke="#6b4e1f" stroke-width="0.4"/>')
        c = to_machine_a(pk["poly"], x0, y0).centroid
        out.append(f'<text x="{c.x:.1f}" y="{H - c.y:.1f}" font-size="5" text-anchor="middle">{pk["name"]}</text>')
    for ch in L["channels"]:
        out.append(f'<path d="{path(ch["poly"])}" fill="#b08a4c" stroke="#6b4e1f" stroke-width="0.4"/>')
    for c in L["clips"]:
        for sp in c["seats"]:
            out.append(f'<path d="{path(sp)}" fill="#c9a86b" stroke="#6b4e1f" stroke-width="0.4"/>')
            m = to_machine_a(sp, x0, y0).centroid
            out.append(f'<path d="M{m.x - 3:.2f},{H - m.y:.2f} L{m.x + 3:.2f},{H - m.y:.2f} M{m.x:.2f},{H - m.y - 3:.2f} L{m.x:.2f},{H - m.y + 3:.2f}" '
                       f'stroke="#c00" stroke-width="0.4"/>')
    for tt in L["through"]:
        out.append(f'<path d="{path(tt["poly"])}" fill="#fff" stroke="#000" stroke-width="0.4"/>')
    out.append(f'<text x="5" y="{total - 52}" font-size="5">Red cross = wood screw pilot (2.5 mm, 10 mm deep, drill by hand), '
               f'{len(L["clips"])} clips / {sum(len(c["seats"]) for c in L["clips"])} screws 3.5x12 countersunk</text>')
    out.append(f'<line x1="5" y1="{total - 40}" x2="55" y2="{total - 40}" stroke="#000" stroke-width="0.8"/>'
               f'<text x="5" y="{total - 43}" font-size="5">50 mm (check the print scale)</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def features_json(L):
    def pts(poly):
        return [[round(x, 3), round(y, 3)] for x, y in poly.exterior.coords]
    return {
        "_note": "Generated by tools/gen_base.py: rig frame (yaw axis origin, +Y camera), mm. "
                 "Pocket depth from the top. Cable channels and clip seats are listed as pockets "
                 "(channel: ... / clip seat) so the assembly cuts them from the top; pilots are the screw marks.",
        "thickness": PLY_T,
        "outline": pts(L["outline"]),
        "pockets": [{"name": p["name"], "poly": pts(p["poly"]), "depth": p["depth"]} for p in L["pockets"]]
                   + [{"name": c["name"], "poly": pts(c["poly"]), "depth": c["depth"]} for c in L["channels"]]
                   + [{"name": "clip seat", "poly": pts(q), "depth": SEAT_DEPTH} for k in L["clips"] for q in k["seats"]],
        "pilots": [[round(q.centroid.x, 3), round(q.centroid.y, 3)] for k in L["clips"] for q in k["seats"]],
        "through": [{"name": t["name"], "poly": pts(t["poly"])} for t in L["through"]],
        "underside": [],
        "clips": [{"x": round(k["x"], 3), "y": round(k["y"], 3), "ux": round(k["ux"], 6), "uy": round(k["uy"], 6)}
                  for k in L["clips"]],       # cable_clip centres + channel direction (the assembly places them)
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
          f"{len(L['pockets'])} pockets, {len(L['through'])} through cuts, {len(L['channels'])} top channels, {len(L['clips'])} clips.", "",
          "| Check | Result | Detail |", "|---|---|---|"] + rows + ["", "| File | Cut length | Time |", "|---|---|---|"] + times
    (OUT / "checks.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print(f"board {W:.0f} x {H:.0f}: {len(L['pockets'])} pockets, {len(L['through'])} through, "
          f"{len(L['channels'])} channels, {len(L['clips'])} clips; checks {'pass' if ok else 'FAIL'}")
    for r in rows:
        if "FAIL" in r:
            print(" ", r)
    for t in times:
        print(" ", t)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
