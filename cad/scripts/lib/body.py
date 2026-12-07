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
