"""Helpers shared by the part generators: PartDesign Bodies from script-made
shapes, engraved labels, simple holes and the per-part export."""
import os

import FreeCAD as App
import Part

V = App.Vector

FONT_DIRS = [r"C:\Windows\Fonts", "/usr/share/fonts/truetype/dejavu", "/Library/Fonts"]
FONT_FILES = ["arialbd.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"]


def make_body(doc, name, shape, color=None):
    """PartDesign Body whose BaseFeature is the generated shape. The script is
    the source of truth; the Body makes it a normal, editable FreeCAD part."""
    # A shape moved with translate()/rotate() keeps the move as its Placement,
    # which a Body's BaseFeature ignores: give that placement to the Body.
    pl = shape.Placement
    raw = shape.copy()
    raw.Placement = App.Placement()
    src = doc.addObject("Part::Feature", name + "_src")
    src.Shape = raw
    body = doc.addObject("PartDesign::Body", name)
    body.BaseFeature = src
    body.Placement = pl
    body.Label = name
    # object-level Visibility is stored in the file, so it also works headless
    src.Visibility = False
    body.Visibility = True
    doc.recompute()
    if body.Tip:                       # a Body displays its tip feature
        body.Tip.Visibility = True
    if App.GuiUp and color:
        body.ViewObject.ShapeColor = color
    return body


COLOURS = [(0.85, 0.85, 0.88), (0.95, 0.55, 0.15), (0.2, 0.55, 0.9), (0.3, 0.75, 0.35),
           (0.85, 0.3, 0.3), (0.6, 0.4, 0.8), (0.95, 0.8, 0.2), (0.4, 0.4, 0.4)]


def show_bodies(doc):
    """Make every Body and its tip visible, hide the rest, colour the Bodies.
    Files saved by freecadcmd carry no display state, so run this in the GUI
    and save (cad/finish_gui.py does it for every built file)."""
    bodies = [o for o in doc.Objects if o.TypeId == "PartDesign::Body"]
    for o in doc.Objects:
        o.Visibility = False
    for i, b in enumerate(bodies):
        b.Visibility = True
        if b.Tip:
            b.Tip.Visibility = True
        if App.GuiUp:
            b.ViewObject.ShapeColor = COLOURS[i % len(COLOURS)]
    for o in doc.Objects:                      # bought parts: grey, see-through
        if o.Name.startswith("vit_"):
            o.Visibility = True
            if App.GuiUp:
                o.ViewObject.ShapeColor = (0.45, 0.45, 0.5)
                o.ViewObject.Transparency = 40
    return bodies


def _font():
    for d in FONT_DIRS:
        for f in FONT_FILES:
            if os.path.exists(os.path.join(d, f)):
                return d, f
    return None, None


def text_solid(text, size, depth, x=0.0, y=0.0, z=0.0, center=True):
    """Extruded text, base at z, for engraving (cut) or embossing (fuse).
    Returns None if no font is available."""
    d, f = _font()
    if not d:
        return None
    chars = Part.makeWireString(text, d + os.sep, f, size, 0)
    faces = []
    for ch in chars:
        if ch:
            try:
                faces.append(Part.makeFace(ch, "Part::FaceMakerBullseye"))
            except Exception:
                pass
    if not faces:
        return None
    solid = Part.makeCompound([fc.extrude(V(0, 0, depth)) for fc in faces])
    bb = solid.BoundBox
    dx = x - (bb.XMin + bb.XLength / 2.0 if center else bb.XMin)
    dy = y - (bb.YMin + bb.YLength / 2.0 if center else bb.YMin)
    solid.translate(V(dx, dy, z))
    return solid


def engrave(shape, text, size, depth, x, y, top_z):
    t = text_solid(text, size, depth + 1.0, x, y, top_z - depth)
    return shape.cut(t) if t else shape


def cyl(d, h, x=0.0, y=0.0, z=0.0):
    return Part.makeCylinder(d / 2.0, h, V(x, y, z))


def hex_prism(af, h, x=0.0, y=0.0, z=0.0, rot=0.0):
    import math
    R = af / math.sqrt(3.0)
    pts = [V(x + R * math.cos(math.radians(rot + 60 * i)),
             y + R * math.sin(math.radians(rot + 60 * i)), z) for i in range(7)]
    return Part.Face(Part.makePolygon(pts)).extrude(V(0, 0, h))


def d_prism(d, flat, h, x=0.0, y=0.0, z=0.0):
    """D-shaped prism (motor shaft hole): circle d cut flat at `flat` across."""
    c = Part.makeCylinder(d / 2.0, h, V(x, y, z))
    # remove everything beyond the flat, at local x = flat - d/2
    box = Part.makeBox(d * 2, d * 2, h + 2, V(x + flat - d / 2.0, y - d, z - 1))
    return c.cut(box)


def export(shape, name, out_dir, stl_tol=0.03):
    """STEP + STL for one part."""
    import MeshPart
    step_dir = os.path.join(out_dir, "step")
    stl_dir = os.path.join(out_dir, "stl")
    os.makedirs(step_dir, exist_ok=True)
    os.makedirs(stl_dir, exist_ok=True)
    shape.exportStep(os.path.join(step_dir, name + ".step"))
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=stl_tol,
                                  AngularDeflection=0.2, Relative=False)
    mesh.write(os.path.join(stl_dir, name + ".stl"))
    return mesh.CountFacets


# ---------------------------------------------------------------------------
# Print-aware helpers (added after the 10 Dec part review)
# ---------------------------------------------------------------------------
import math as _m

WARN = []        # warnings from checked cuts; build.py prints them and writes them to cad-checks.md


def _tight_z(s, sign):
    """Exact extreme z of a shape (sign -1 = lowest, +1 = highest). BoundBox is
    loose on curved faces (up to 1.4 mm), which left STLs floating over the bed.
    Vertices give an exact bound; only faces whose loose box goes past it are
    measured with distToShape (doing the whole shape took 15-40 min on gears)."""
    vz = [v.Point.z for v in s.Vertexes]
    best = (max(vz) if sign > 0 else min(vz)) if vz else None
    for f in s.Faces:
        fb = f.BoundBox
        lo = fb.ZMax if sign > 0 else fb.ZMin
        if best is not None and (lo - best) * sign <= 1e-6:
            continue
        zp = (fb.ZMax + 5) if sign > 0 else (fb.ZMin - 5)
        pl = Part.makePlane(fb.XLength + 20, fb.YLength + 20, V(fb.XMin - 10, fb.YMin - 10, zp))
        z = zp - sign * f.distToShape(pl)[0]
        if best is None or (z - best) * sign > 0:
            best = z
    return best


def tight_zmin(s):
    return _tight_z(s, -1)


def tight_zmax(s):
    return _tight_z(s, +1)


def up_for(rot):
    """The print-bed's +Z expressed in the part's modelling (assembly) frame,
    for rot = the part's print rotation (the 4th PARTS entry). Use it as the
    `up` of teardrop() and hex_pocket() so the point faces up when printed."""
    v = Part.Vertex(V(0, 0, 1))
    o = Part.Vertex(V(0, 0, 0))
    rots = rot if (rot and isinstance(rot[0], (tuple, list))) else ([rot] if rot else [])
    for r in reversed(rots):
        v.rotate(V(0, 0, 0), V(*r[:3]), -r[3])
        o.rotate(V(0, 0, 0), V(*r[:3]), -r[3])
    return (v.Point - o.Point).normalize()


def _frame(axis, up):
    a = V(axis).normalize()
    u = V(up) - a * V(up).dot(a)
    if u.Length < 1e-6:            # hole is vertical in print: no teardrop needed
        return a, None, None
    u.normalize()
    s = a.cross(u)
    return a, u, s


def teardrop(d, h, p=V(0, 0, 0), axis=V(0, 0, 1), up=V(0, 0, 1), flat=1.08):
    """Hole of diameter d, length h from point p along axis, with a 45 deg
    roof toward `up` (print +Z, see up_for) so it prints without a sagging top.
    flat = where the point is cut off, as a fraction of r (1.0 = round top
    height, sqrt(2) = full point). If the axis is vertical in print it's a
    plain cylinder."""
    r = d / 2.0
    a, u, s = _frame(axis, up)
    c = Part.makeCylinder(r, h, V(p), a)
    if u is None:
        return c
    k = r * _m.sqrt(0.5)
    tip = r * _m.sqrt(2.0)
    top = min(flat * r, tip)
    w = (tip - top)                        # half width of the flat at height `top`
    P0 = V(p)
    pts = [P0 + s * k + u * k, P0 + s * w + u * top, P0 - s * w + u * top, P0 - s * k + u * k, P0 + s * k + u * k]
    if w < 1e-6:
        pts = [pts[0], pts[1], pts[3], pts[4]]
    roof = Part.Face(Part.makePolygon(pts)).extrude(a * h)
    # fill between the chord and the arc under the roof
    return c.fuse(roof).removeSplitter()


def _roof_wire(r, c, u, s, flat):
    k = r * _m.sqrt(0.5)
    tip = r * _m.sqrt(2.0)
    top = min(flat * r, tip)
    w = max(tip - top, 0.0)
    return Part.makePolygon([c + s * k + u * k, c + s * w + u * top, c - s * w + u * top,
                             c - s * k + u * k, c + s * k + u * k])


def teardrop_cone(r0, r1, h, p=V(0, 0, 0), axis=V(0, 0, 1), up=V(0, 0, 1), flat=1.08):
    """Countersink: a true cone (r0 at p to r1 at p + h*axis, so a round head
    seats all round) with a 45 deg teardrop roof toward `up`, for a hole that is
    horizontal in print. Plain cone when the axis is vertical in print."""
    a, u, s = _frame(axis, up)
    c = Part.makeCone(r0, r1, h, V(p), a)
    if u is None:
        return c
    roof = Part.makeLoft([_roof_wire(r0, V(p), u, s, flat), _roof_wire(r1, V(p) + a * h, u, s, flat)], True, True)
    return c.fuse(roof).removeSplitter()


def hex_pocket(af, depth, p=V(0, 0, 0), axis=V(0, 0, 1), up=None, lead=0.6, through=1.0, clear=0.2):
    """Nut pocket: hex across-flats af (+clear) and depth from p (the mouth, on
    the part's surface) along axis into the part, with a `lead` 45 deg lead-in
    chamfer on all six edges of the mouth and `through` mm of extra length out
    of the mouth so the cut is clean. When the pocket lies flat in print, give
    up = print +Z (up_for): a vertex points up so the roof prints without a
    bridge."""
    a = V(axis).normalize()
    af = af + clear
    R = af / _m.sqrt(3.0)
    u = None
    if up is not None:
        _, u, s = _frame(a, up)
    if u is None:                          # any perpendicular pair
        t = V(1, 0, 0) if abs(a.x) < 0.9 else V(0, 1, 0)
        s = a.cross(t).normalize()
        u = s.cross(a).normalize()

    def ring(rr, at):                      # vertex 0 on +u (points up in print when up is given)
        c = V(p) + a * at
        pts = [c + u * (rr * _m.cos(_m.radians(60 * i))) + s * (rr * _m.sin(_m.radians(60 * i))) for i in range(7)]
        return Part.makePolygon(pts)

    body = Part.Face(ring(R, 0.0)).extrude(a * depth)
    if lead > 0:
        Rl = (af / 2.0 + lead) / _m.sqrt(3.0) * 2.0
        cone = Part.makeLoft([ring(Rl, 0.0), ring(R, lead)], True, True)     # ruled: flat faces
        body = body.fuse(cone)
        if through:
            body = body.fuse(Part.Face(ring(Rl, -through)).extrude(a * through))
    elif through:
        body = body.fuse(Part.Face(ring(R, -through)).extrude(a * through))
    return body.removeSplitter()


def cut_checked(shape, tool, label, min_frac=0.6):
    """shape.cut(tool), but warn (B.WARN) when less than min_frac of the tool
    actually overlaps the part: a pocket or hole cut mostly in thin air (the
    10 Dec review found two nut pockets that never touched their parts)."""
    try:
        inside = shape.common(tool).Volume
        frac = inside / tool.Volume if tool.Volume > 0 else 1.0
    except Exception:
        frac = 1.0
    if frac < min_frac:
        WARN.append(f"{label}: only {frac * 100:.0f}% of the cut is inside the part")
    return shape.cut(tool)
