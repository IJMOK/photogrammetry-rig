"""Object holders on the bayonet, shown seated in the platter socket (same
frame as the turntable). The hex-key holder lives in turntable.py.

  holder_cup        Blu-Tack cup: ribbed dish for a blob of tack
  holder_collet_3/5/8  slotted collet for round shanks (grips nominal
                    -0.5..+0.2 mm), squeezed by collet_collar
  collet_collar     split ring + M3 screw and nut (fits all three collets)
  holder_clamp      push-in flexure clamp for thin things (cards, leaves,
                    up to ~5 mm): push the item down between the lead-in
                    tips, the prongs spring open and grip it on flat pads;
                    pull it out to release (no tabs)
  centring_gauge    setting aid: post with a 1 mm-flat point exactly at the
                    pitch-axis height, inside a ring + cross; groove on the
                    ring at axis height. Centre the camera on it, then scan.
  level_plug        setting aid: 60 x 30 plate, top parallel to the platter,
                    1 mm channel for a mini spirit level (<= 20 mm wide), its
                    back wall the reference edge along X; arrows point at the
                    camera (+Y). A phone with a level app can lie on it too.

The two setting aids are drawn in the LOCKED pose (plug turned bay_turn
anticlockwise from the entry slots), the others at the entry pose.
"""
import math

import FreeCAD as App
import Part

from lib import bayonet
from lib import body as B
from lib.body import cyl
from parts import pitch as pt
from parts import turntable as tt

V = App.Vector

COL_D = 16.0             # collet outer diameter
COL_H = 22.0
SLOT_W = 1.4             # 1.4: slicers keep a gap this wide open
SLOT_L = 18.0            # long slits: root stress ~ 1/L^2 (review)
LEDGE_C = 3.0            # 45 deg gusset where a stem meets the plug-top ledge
CLAMP_STEM_H = 8.0       # neck under the clamp head: grip band lands near the pitch axis


def _z0(P):
    return tt._disc_z(P) + 2.0          # plug bottom on the socket floor


def holder_cup(P):
    s = bayonet.plug(P)
    stem_h, cup_d, cup_h = 8.0, 40.0, 7.0
    s = s.fuse(cyl(18.0, stem_h + 0.01, 0, 0, P.bay_depth - 0.01))
    s = s.fuse(Part.makeCone(9.0 + 2.5, 9.0, 2.5, V(0, 0, P.bay_depth - 0.01)))    # 2.5 mm ledge gusset
    zc = P.bay_depth + stem_h
    # cone flare from the stem to the cup, 14 mm tall for the 11 mm run (52 deg from
    # horizontal, a cleaner underside than the old exact 45)
    flare_h = 14.0
    s = s.fuse(Part.makeCone(9.0, cup_d / 2.0, flare_h, V(0, 0, zc - 0.01)))
    zt = zc + flare_h
    s = s.fuse(cyl(cup_d, cup_h, 0, 0, zt - 0.01))
    zf = zt + cup_h - 5.0                                # cup floor
    r_c = (cup_d - 4.0) / 2.0
    cav = cyl(cup_d - 4.0, cup_h, 0, 0, zf + 1.5)
    cav = cav.fuse(Part.makeCone(r_c - 1.5, r_c, 1.5, V(0, 0, zf)))   # 1.5 mm chamfer floor/wall
    s = s.cut(cav)
    for i in range(8):                                  # ribs key the tack
        rib = Part.makeBox(cup_d / 2.0 - 4.0, 1.6, 2.5, V(4.0, -0.8, zf))
        rib.rotate(V(0, 0, 0), V(0, 0, 1), 45 * i)
        s = s.fuse(rib)
    s.translate(V(0, 0, _z0(P)))
    return s.removeSplitter()


def _collet(P, nominal):
    s = bayonet.plug(P)
    s = s.fuse(cyl(COL_D, COL_H + 0.01, 0, 0, P.bay_depth - 0.01))
    s = s.fuse(Part.makeCone(COL_D / 2.0 + LEDGE_C, COL_D / 2.0, LEDGE_C, V(0, 0, P.bay_depth - 0.01)))
    top = P.bay_depth + COL_H
    bore = nominal + P.tol_hole + 0.1
    s = s.cut(cyl(bore, COL_H + 3.0, 0, 0, top - COL_H - 2.0))
    s = s.cut(Part.makeCone(bore / 2.0, bore / 2.0 + 1.0, 1.0, V(0, 0, top - 1.0 + 0.01)))   # lead-in
    for i in range(4):
        r = SLOT_W / 2.0                                 # half-round root (no sharp notch)
        sl = Part.makeBox(COL_D, SLOT_W, SLOT_L + 1 - r, V(0, -r, top - SLOT_L + r))
        sl = sl.fuse(Part.makeCylinder(r, COL_D, V(0, 0, top - SLOT_L + r), V(1, 0, 0)))
        sl.rotate(V(0, 0, 0), V(0, 0, 1), 45 + 90 * i)
        s = s.cut(sl)
    s.translate(V(0, 0, _z0(P)))
    return s.removeSplitter()


def holder_collet_3(P):
    return _collet(P, 3.0)


def holder_collet_5(P):
    return _collet(P, 5.0)


def holder_collet_8(P):
    return _collet(P, 8.0)


def collet_collar(P):
    """Split ring round the collet fingers. Shown on the 5 mm collet. The 4.5 mm
    split lets the screw close the ID by ~1 mm (a 1.6 mm split closed it 0.1)."""
    h = 9.0                                  # 6.6 mm vertex-to-vertex nut pocket + 1.2 roof and floor
    split = 4.5
    ri = COL_D / 2.0 + 0.1                   # ID 16.2
    yl = 7.0                                 # lug half width (Y): M3x16 reaches
    s = cyl(COL_D + 8.0, h)
    s = s.fuse(Part.makeBox(10.0, 2 * yl, h, V(ri + 1.0, -yl, 0)))          # screw lugs
    ro = COL_D / 2.0 + 4.0
    xe = 11.5
    for sy in (-1, 1):                       # 3 mm-ish chamfers where each lug meets the ring (full height)
        yr = 10.0
        xr = (ro * ro - yr * yr) ** 0.5
        tri = Part.Face(Part.makePolygon([V(8.0, sy * yl, 0), V(xe, sy * yl, 0), V(xr, sy * yr, 0),
                                          V(8.0, sy * yl, 0)])).extrude(V(0, 0, h))
        s = s.fuse(tri)
    s = s.cut(cyl(2 * ri, h + 2, 0, 0, -1))
    s = s.cut(Part.makeBox(20.0, split, h + 2, V(ri - 2.0, -split / 2.0, -1)))        # the split
    xs = ri + 6.5
    up = B.up_for(PARTS["collet_collar"][3])
    s = B.cut_checked(s, B.teardrop(P.m3_clear, 2 * yl + 2.0, V(xs, -yl - 1.0, h / 2.0), V(0, 1, 0), up),
                      "collet_collar M3 hole", min_frac=0.4)   # passes through the split
    s = B.cut_checked(s, B.hex_pocket(5.5, 2.8, V(xs, yl, h / 2.0), V(0, -1, 0), up),
                      "collet_collar nut pocket", min_frac=0.4)    # 1 mm through + lead-in are outside by design
    s.translate(V(0, 0, _z0(P) + P.bay_depth + COL_H - h - 1.0))
    return s.removeSplitter()


def holder_clamp(P):
    """Push-in tweezer clamp. Two prongs lean in from the root and end in
    vertical 8 mm pads (tilted 3 deg in so they sit flat once sprung open), tips
    0.6 mm apart with a 1.5 mm x 45 deg lead-in. Push a card or leaf down
    between the tips: the prongs spring open and grip on the pads; pull it out
    to release. There are no tabs. An 8 mm neck (plus the 6 mm flare and 4 mm head) lifts the grip band so a card's
    centre lands near the pitch axis; the prong roots have 4-5 mm chamfers
    outside and 2.5 mm inside (bending tension there runs across the layers)."""
    s = bayonet.plug(P)
    s = s.fuse(cyl(20.0, CLAMP_STEM_H + 0.01, 0, 0, P.bay_depth - 0.01))
    s = s.fuse(Part.makeCone(10.0 + 1.5, 10.0, 1.5, V(0, 0, P.bay_depth - 0.01)))      # ledge gusset
    zs = P.bay_depth + CLAMP_STEM_H
    s = s.fuse(Part.makeCone(10.0, 15.0, 6.0, V(0, 0, zs - 0.01)))                      # 50 deg flare to the head
    zh = zs + 6.0
    s = s.fuse(cyl(30.0, 4.0, 0, 0, zh - 0.01))
    zb = zh + 4.0 - 0.5                   # prongs start inside the head
    t, L, w = 3.0, 34.0, 12.0             # prong thickness, length, width (Y)
    pad, lead, gap = 8.0, 1.5, 0.6
    x_tip = gap / 2.0
    x_pad = x_tip + pad * math.tan(math.radians(3.0))   # pad bottom (leans in 3 deg to the tip)
    x_root = 6.0
    zpad = zb + L - pad
    ztip = zb + L
    slope = (x_root - x_pad) / (L - pad)
    zt_head = zh + 3.9                   # a hair inside the head so the chamfers fuse to it
    for sx in (-1, 1):
        # inner face: root -> pad bottom -> (pad) -> lead-in; outer face = inner + t
        inner = [(x_root, zb), (x_pad, zpad), (x_tip, ztip - lead), (x_tip + lead, ztip)]
        pts = [V(sx * x_root, -w / 2, zb)] + [V(sx * x, -w / 2, z) for x, z in inner[1:]]
        pts += [V(sx * (x_tip + t), -w / 2, ztip),
                V(sx * (x_pad + t), -w / 2, zpad), V(sx * (x_root + t), -w / 2, zb)]
        pts.append(pts[0])
        s = s.fuse(Part.Face(Part.makePolygon(pts)).extrude(V(0, w, 0)))
        # root chamfers (the head top is z = zt_head): outside 4.9 x 4.9, inside 2.5
        xo = lambda z: x_root + t - slope * (z - zb)
        co = 4.0
        out = [V(sx * (xo(zt_head + co) - 2.0), -w / 2, zt_head), V(sx * (xo(zt_head) + co), -w / 2, zt_head),
               V(sx * xo(zt_head + co), -w / 2, zt_head + co), V(sx * (xo(zt_head + co) - 2.0), -w / 2, zt_head + co)]
        out.append(out[0])
        s = s.fuse(Part.Face(Part.makePolygon(out)).extrude(V(0, w, 0)))
        xi = lambda z: x_root - slope * (z - zb)
        ci = 2.5
        inn = [V(sx * (xi(zt_head) - ci), -w / 2, zt_head), V(sx * xi(zt_head + ci), -w / 2, zt_head + ci),
               V(sx * (xi(zt_head + ci) + 1.5), -w / 2, zt_head + ci), V(sx * (xi(zt_head) + 1.5), -w / 2, zt_head)]
        inn.append(inn[0])
        s = s.fuse(Part.Face(Part.makePolygon(inn)).extrude(V(0, w, 0)))
        # serrations on the pad: 3 shallow horizontal grooves, cut into each prong's inner face
        for k in range(3):
            zg = ztip - 2.5 - 2.0 * k
            xf = x_tip + (ztip - zg) * math.tan(math.radians(3.0))      # inner face x at the groove top
            x0, x1 = (xf - 1.0, xf + 0.6)
            g = Part.makeBox(x1 - x0, w + 2, 0.8, V(min(sx * x0, sx * x1), -w / 2 - 1, zg - 0.8))
            s = s.cut(g)
    s.translate(V(0, 0, _z0(P)))
    return s.removeSplitter()


# ---- setting aids ----------------------------------------------------------

def _locked_plug(P):
    """The plug turned to where it ends up once locked: the twist is bay_turn
    anticlockwise seen from above (+Z), so a feature drawn on the X/Y axes here
    sits on the rig's X/Y axes at yaw home. The 3 equal lugs let it lock in any
    of three positions 120 deg apart: step yaw by 120/240 deg (or re-seat) if
    the marks don't face the camera."""
    s = bayonet.plug(P)
    s.rotate(V(0, 0, 0), V(0, 0, 1), P.bay_turn)
    return s


def gauge_tip_h(P):
    """Height of the gauge tip above the plug bottom = the pitch axis.

    pitch.axis_z = disc_z + disc_t + obj_centre_h   (platter top + 70)
    plug bottom  = disc_z + 2.0                     (socket floor: SB_FLOOR = 2)
    tip_h        = disc_t + obj_centre_h - 2.0 = 4 + 70 - 2 = 72 mm above the
                   plug bottom, i.e. obj_centre_h = 70 mm above the platter top.
    Computed from the parts so it follows any change to the params."""
    return pt.axis_z(P) - _z0(P)


GAUGE_POST_R = 5.0       # slim post, 10 mm
GAUGE_TIP_R = 0.5        # 1 mm flat on the point
GAUGE_HALF_ANGLE = 17.5  # 35 deg included cone
GAUGE_RING_R = 10.0      # crosshair ring, 20 mm
GAUGE_WALL = 1.7         # horizontal wall of the cup/ring (1.2 normal on the 45 deg cone)


def centring_gauge(P):
    """Plug, 45 deg taper to a 10 mm post, then a 1 mm-flat 35 deg point whose
    tip is exactly on the pitch axis (gauge_tip_h). Round the tip: an open
    20 mm cup whose rim runs from H-1.5 to H+1 with a V-groove at H on the
    outside (seen edge-on at pitch 0 it's a line through the axis), and a
    cross of two 1.2 mm fins (tops 1 mm below the tip) so the point shows at
    the middle of the cross from above. Prints plug down without supports:
    taper and cup are 45 deg, the fins stand on the cup's inner cone."""
    H = gauge_tip_h(P)
    r_plug = (P.bay_d - P.tol_fit) / 2.0
    s = _locked_plug(P)
    z = P.bay_depth - 0.01
    s = s.fuse(Part.makeCone(r_plug, GAUGE_POST_R, r_plug - GAUGE_POST_R, V(0, 0, z)))   # 45 deg taper
    z_post = z + r_plug - GAUGE_POST_R
    s = s.fuse(Part.makeCone(GAUGE_POST_R + 2.0, GAUGE_POST_R, 4.0, V(0, 0, z_post - 2.0)))   # post-base gusset (63 deg)
    rim0 = H - 1.5                              # rim straight from here to H + 1
    z_a = rim0 - (GAUGE_RING_R - GAUGE_POST_R)  # cup's outer 45 deg cone starts on the post
    s = s.fuse(cyl(2 * GAUGE_POST_R, z_a - z_post + 0.02, 0, 0, z_post - 0.01))
    s = s.fuse(Part.makeCone(GAUGE_POST_R, GAUGE_POST_R + 2.0, 4.0, V(0, 0, z_a - 2.0)))     # under the cup cone
    cup = Part.makeCone(GAUGE_POST_R, GAUGE_RING_R, rim0 - z_a, V(0, 0, z_a))
    cup = cup.fuse(cyl(2 * GAUGE_RING_R, H + 1.0 - rim0 + 0.01, 0, 0, rim0 - 0.01))
    r_in = GAUGE_RING_R - GAUGE_WALL
    z_ci = rim0 - r_in                          # apex of the inner 45 deg cone
    cav = Part.makeCone(0.01, r_in, r_in, V(0, 0, z_ci))
    cav = cav.fuse(cyl(2 * r_in, H + 3.0 - rim0, 0, 0, rim0 - 0.01))
    s = s.fuse(cup).cut(cav)
    # the point: 35 deg included, 1 mm flat at exactly H
    tan_h = math.tan(math.radians(GAUGE_HALF_ANGLE))
    h_pt = (GAUGE_POST_R - GAUGE_TIP_R) / tan_h
    s = s.fuse(Part.makeCone(GAUGE_POST_R, GAUGE_TIP_R, h_pt, V(0, 0, H - h_pt)))
    # cross: two fins inside the cup, tops 1 mm below the tip
    fin_w, fin_top = 1.2, H - 1.0
    for ang in (0, 90):
        f = Part.makeBox(2 * r_in + 1.0, fin_w, fin_top - z_ci, V(-r_in - 0.5, -fin_w / 2.0, z_ci))
        f.rotate(V(0, 0, 0), V(0, 0, 1), ang)
        s = s.fuse(f.common(cav))
    # V-groove round the rim at exactly H (0.4 deep, 0.8 wide)
    g = Part.Face(Part.makePolygon([V(GAUGE_RING_R + 0.5, 0, H - 0.9), V(GAUGE_RING_R - 0.4, 0, H),
                                    V(GAUGE_RING_R + 0.5, 0, H + 0.9), V(GAUGE_RING_R + 0.5, 0, H - 0.9)]))
    s = s.cut(g.revolve(V(0, 0, 0), V(0, 0, 1), 360))
    s.translate(V(0, 0, _z0(P)))
    return s.removeSplitter()


LEVEL_L, LEVEL_W, LEVEL_T = 60.0, 30.0, 4.0    # plate X x Y x thickness
LEVEL_RISE = 22.0        # height of the ribbed 45 deg pyramid under the plate
LEVEL_CH = (-12.0, 8.0)  # channel Y range: back wall y = -12 is the reference edge
LEVEL_CH_D = 1.0         # channel depth
MARK_D = 0.6             # debossed marks


def _level_top(P):
    return P.bay_depth + 1.0 + LEVEL_RISE + LEVEL_T


def _frustum(hx0, hy0, hx1, hy1, z0, z1):
    """Truncated pyramid: half sizes (hx0, hy0) at z0 to (hx1, hy1) at z1."""
    wx = Part.Face(Part.makePolygon([V(-hx0, 0, z0), V(hx0, 0, z0), V(hx1, 0, z1), V(-hx1, 0, z1),
                                     V(-hx0, 0, z0)]))
    wx = wx.extrude(V(0, 2 * hy1 + 2, 0))
    wx.translate(V(0, -hy1 - 1, 0))
    wy = Part.Face(Part.makePolygon([V(0, -hy0, z0), V(0, hy0, z0), V(0, hy1, z1), V(0, -hy1, z1),
                                     V(0, -hy0, z0)]))
    wy = wy.extrude(V(2 * hx1 + 2, 0, 0))
    wy.translate(V(-hx1 - 1, 0, 0))
    return wx.common(wy)


def level_plug(P):
    """Plug, a 1 mm collar, then a 45 deg pyramid (1.6 mm skin; inside, one rib
    along X and five along Y, so the plate bridges 8.4 mm cells) under a 60 x 30 x 4
    plate whose top is square to the plug axis, so parallel to the platter.
    Top: a 20 mm wide x 1 mm deep channel along X, open at both ends (any
    level up to 60+ mm long, <= 20 mm wide); its back (-Y) wall is the
    reference edge, parallel to the pitch axis when locked at yaw home. Two
    arrows in the front strip point at the camera (+Y), a tick marks x = 0.

    A level in the channel lies along X: it reads the pitch AXIS (base level);
    yaw 90 deg to read pitch itself (or lay a phone / bullseye on the plate).
    Prints plug down without supports."""
    r_plug = (P.bay_d - P.tol_fit) / 2.0
    zb = P.bay_depth + 1.0                     # pyramid bottom: 1 mm above the socket mouth
    zt = zb + LEVEL_RISE                       # plate underside
    hx, hy = LEVEL_L / 2.0, LEVEL_W / 2.0
    h0 = 8.0                                   # pyramid bottom 16 x 16: corners at r 11.3, inside the collar
    s = _locked_plug(P)
    s = s.fuse(cyl(2 * r_plug, zb - P.bay_depth + 0.02, 0, 0, P.bay_depth - 0.01))
    outer = _frustum(h0, h0, hx, hy, zb, zt + 0.01)
    # skin: horizontal offsets for a ~1.6 mm normal wall on each slope
    ox = 1.6 / math.cos(math.atan((hx - h0) / LEVEL_RISE))
    oy = 1.6 / math.cos(math.atan((hy - h0) / LEVEL_RISE))
    void = _frustum(h0 - ox, h0 - oy, hx - ox, hy - oy, zb, zt)
    void = void.common(Part.makeBox(2 * hx, 2 * hy, LEVEL_RISE - 2.0, V(-hx, -hy, zb + 2.0)))
    ribs = [Part.makeBox(2 * hx, 1.6, LEVEL_RISE, V(-hx, -0.8, zb))]                       # along X
    ribs += [Part.makeBox(1.6, 2 * hy, LEVEL_RISE, V(x - 0.8, -hy, zb)) for x in (-20, -10, 0, 10, 20)]
    rib = ribs[0].fuse(ribs[1:])
    s = s.fuse(outer.cut(void).fuse(rib.common(void)))
    s = s.fuse(Part.makeBox(LEVEL_L, LEVEL_W, LEVEL_T, V(-hx, -hy, zt)))
    top = zt + LEVEL_T
    # level channel, through in X
    y0, y1 = LEVEL_CH
    s = s.cut(Part.makeBox(LEVEL_L + 2, y1 - y0, LEVEL_CH_D + 1, V(-hx - 1, y0, top - LEVEL_CH_D)))
    # arrows towards the camera (+Y) in the front strip, and an x = 0 tick in the back strip
    ya, yb, yc = y1 + 1.2, y1 + 3.8, hy - 1.0   # shaft start, head base, tip
    for x in (-18.0, 18.0):
        sh = Part.makeBox(1.4, yb - ya + 0.2, MARK_D + 1, V(x - 0.7, ya, top - MARK_D))
        hd = Part.Face(Part.makePolygon([V(x - 2.5, yb, 0), V(x + 2.5, yb, 0), V(x, yc, 0), V(x - 2.5, yb, 0)]))
        hd = hd.extrude(V(0, 0, MARK_D + 1))
        hd.translate(V(0, 0, top - MARK_D))
        s = s.cut(sh.fuse(hd))
    s = s.cut(Part.makeBox(1.0, (y0 - (-hy)) - 1.0, MARK_D + 1, V(-0.5, -hy + 0.5, top - MARK_D)))
    s = s.cut(Part.makeBox(1.0, 2.0, MARK_D + 1, V(-0.5, y1 + 0.6, top - MARK_D)))       # front tick
    s.translate(V(0, 0, _z0(P)))
    return s.removeSplitter()


PARTS = {
    "holder_cup": (holder_cup, "PETG or PLA", "plug down, cup up (flare prints without supports)", None),
    "holder_collet_3": (holder_collet_3, "PETG", "plug down", None),
    "holder_collet_5": (holder_collet_5, "PETG", "plug down", None),
    "holder_collet_8": (holder_collet_8, "PETG", "plug down", None),
    "collet_collar": (collet_collar, "PETG", "flat; M3x16 + nut", None),
    "holder_clamp": (holder_clamp, "PETG (must flex: not PLA)", "plug down, prongs up (push-in, no tabs)", None),
    "centring_gauge": (centring_gauge, "PETG or PLA (contrasting colour helps)", "plug down, point up, no supports", None),
    "level_plug": (level_plug, "PETG or PLA", "plug down, plate up (45 deg ribbed pyramid), no supports", None),
}


def preview_placements(P):
    """Spread the alternatives out in a row beside the platter."""
    out = {}
    for i, n in enumerate(ALTERNATIVES):
        dx = 15.0 if n == "level_plug" else 0.0         # 60 mm plate: keep it off the gauge
        out[n] = App.Placement(V(-100.0 + 50.0 * i + dx, 0, 0), App.Rotation())
    out["collet_collar"] = out["holder_collet_5"]
    return out


# every holder sits in the same socket, so they overlap each other
ALTERNATIVES = ["holder_cup", "holder_collet_3", "holder_collet_5", "holder_collet_8", "holder_clamp",
                "centring_gauge", "level_plug"]

# the clash check ignores preview_placements: the alternatives all sit in the same socket
CLASH_SKIP = [("collet_collar", n) for n in ALTERNATIVES if n != "holder_collet_5"] + \
             [(a, b) for a in ALTERNATIVES for b in ALTERNATIVES if a < b]


def _bay_keep(P):
    r = P.bay_d / 2.0 + P.bay_lug_r + 1.0
    return [Part.makeCylinder(r, P.bay_depth + 1.0, V(0, 0, _z0(P) - 0.5))]


def _level_keep(P):
    """The level plug's channel walls (the reference edge) and marks stay sharp;
    the plate's outer edges still get rounded."""
    top = _z0(P) + _level_top(P)
    m = 1.0
    return _bay_keep(P) + [Part.makeBox(LEVEL_L - 2 * m, LEVEL_W - 2 * m, 3.0,
                                        V(-LEVEL_L / 2.0 + m, -LEVEL_W / 2.0 + m, top - 2.0))]


# edge finishing (lib/soften.py): bayonet lugs and nubs stay sharp
# collets: slotted fingers + taper make the big default radii crawl (minutes per part)
_SMALL = {"protect": _bay_keep, "r_v": 0.8, "r_top": 0.5}
SOFTEN = {"*": {"protect": _bay_keep}, "level_plug": {"protect": _level_keep},
          "holder_collet_3": _SMALL, "holder_collet_5": _SMALL, "holder_collet_8": _SMALL,
          "collet_collar": _SMALL, "holder_clamp": _SMALL}
