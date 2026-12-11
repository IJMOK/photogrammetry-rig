"""Cable clips for the base board's top-face channels (tools/gen_base.py mills
the channel and the two round seats; the numbers all come from params.csv rows
base_*).

  cable_clip   bridge over the channel, a round foot at each end dropping into a
               seat (flush with the ply), a countersunk hole in each foot for a
               3.5 x 12 wood screw (12 mm ply: never through). One clip every
               <= base_clip_pitch mm of channel and at each bend.

Local frame: channel runs along Y, clip long axis along X, centred on the
channel, z = 0 is the ply top. Feet z = -seat_depth..0, bridge z = 0..clip_top.
Printed top face down (rot 180 about X): the feet point up, nothing overhangs.
"""
import FreeCAD as App
import Part

V = App.Vector


def cable_clip(P):
    seat_d, depth = P.base_seat_d, P.base_seat_depth
    foot_d = seat_d - 2 * P.base_seat_clear
    top = P.base_clip_top
    c = P.base_ch_w / 2.0 + P.base_seat_web + seat_d / 2.0     # seat centre offset from the channel axis
    r = foot_d / 2.0
    # bridge: stadium, width = foot diameter (no inside corners where the feet meet it)
    bar = Part.makeBox(2 * c, foot_d, top, V(-c, -r, 0))
    s = bar
    for sx in (-1, 1):
        s = s.fuse(Part.makeCylinder(r, top, V(sx * c, 0, 0)))
        s = s.fuse(Part.makeCylinder(r, depth, V(sx * c, 0, -depth)))
    s = s.removeSplitter()
    # countersunk screw holes, vertical in print (plain): 90 deg cone from the top face
    hd, hh = P.base_screw_d + 0.3, P.base_screw_head + 0.2
    cone_h = (hh - hd) / 2.0
    for sx in (-1, 1):
        s = s.cut(Part.makeCylinder(hd / 2.0, top + depth + 2, V(sx * c, 0, -depth - 1)))
        s = s.cut(Part.makeCone(hd / 2.0, hh / 2.0 + 0.5, cone_h + 0.5, V(sx * c, 0, top - cone_h)))
    return s


PARTS = {
    "cable_clip": (cable_clip, "PETG", "top face down (feet up), no supports; print 7 + 1 spare (gen_base places 7); screws 3.5x12 countersunk wood", (1, 0, 0, 180)),
}

SOFTEN = {"*": False}
