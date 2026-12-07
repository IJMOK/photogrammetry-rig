"""Base-board drilling template: every wood-screw hole (uprights, camera
rail, light feet) taken from the CAD, written as a 1:1 SVG and a CSV of
coordinates. Origin = yaw axis; +Y towards the camera.
    python tools/cad.py template   ->  docs/base-board.svg + docs/base-board.csv"""
import math, os, sys
sys.path.insert(0, os.path.join(os.environ["CAD_ROOT"], "scripts"))
import FreeCAD as App
from lib import params
from parts import pitch as pt, camera as cam, lights as lt
P = params.load()
V = App.Vector
ROOT = os.path.dirname(os.environ["CAD_ROOT"])


def holes(shape, r=2.25, tag=""):
    """Centres of the r-radius vertical circular edges at the shape's bottom."""
    zb = shape.BoundBox.ZMin
    out = set()
    for e in shape.Edges:
        c = getattr(e, "Curve", None)
        if c is not None and c.TypeId == "Part::GeomCircle" and abs(c.Radius - r) < 0.01 \
                and abs(abs(c.Axis.z) - 1) < 1e-6 and abs(e.BoundBox.ZMin - zb) < 0.01:
            out.add((round(c.Center.x, 1), round(c.Center.y, 1), tag))
    return sorted(out)


pts = []
pts += holes(pt.upright_drive(P), tag="upright drive")
pts += holes(pt.upright_idle(P), tag="upright idle")
pts += holes(cam.camera_rail(P), tag="camera rail")
LIGHT_R = lt.RADIUS
for sx in (-1, 1):
    a = math.radians(45)
    cx, cy = sx * LIGHT_R * math.sin(a), LIGHT_R * math.cos(a)
    for (x, y, _) in holes(lt.light_foot(P), tag=""):
        # foot square turned to face the object
        t = math.radians(-sx * 45)
        pts.append((round(cx + x * math.cos(t) - y * math.sin(t), 1),
                    round(cy + x * math.sin(t) + y * math.cos(t), 1), f"light {'right' if sx > 0 else 'left'}"))
xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
m = 25.0
x0, x1, y0, y1 = min(xs) - m, max(xs) + m, min(ys) - m, max(ys) + m
W, H = x1 - x0, y1 - y0
csv = ["label,x_from_yaw_axis,y_from_yaw_axis,x_from_board_left,y_from_board_front"]
for x, y, t in pts:
    csv.append(f"{t},{x},{y},{round(x - x0, 1)},{round(y1 - y, 1)}")
open(os.path.join(ROOT, "docs", "base-board.csv"), "w", newline="\n").write("\n".join(csv) + "\n")
sv = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.1f}mm" height="{H:.1f}mm" viewBox="0 0 {W:.1f} {H:.1f}">',
      f'<rect x="0" y="0" width="{W:.1f}" height="{H:.1f}" fill="none" stroke="#000" stroke-width="0.5"/>']
X = lambda x: x - x0
Y = lambda y: y1 - y          # camera at the top of the sheet
sv.append(f'<line x1="{X(0)}" y1="0" x2="{X(0)}" y2="{H}" stroke="#888" stroke-width="0.3" stroke-dasharray="4 3"/>')
sv.append(f'<circle cx="{X(0)}" cy="{Y(0)}" r="3" fill="none" stroke="#c00" stroke-width="0.4"/>')
sv.append(f'<text x="{X(0) + 5}" y="{Y(0) - 4}" font-size="6" font-family="Arial">yaw axis (object)</text>')
for x, y, t in pts:
    sv.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="2.25" fill="none" stroke="#000" stroke-width="0.3"/>')
    sv.append(f'<line x1="{X(x) - 4:.1f}" y1="{Y(y):.1f}" x2="{X(x) + 4:.1f}" y2="{Y(y):.1f}" stroke="#000" stroke-width="0.2"/>')
    sv.append(f'<line x1="{X(x):.1f}" y1="{Y(y) - 4:.1f}" x2="{X(x):.1f}" y2="{Y(y) + 4:.1f}" stroke="#000" stroke-width="0.2"/>')
seen = set()
for x, y, t in pts:
    if t not in seen:
        seen.add(t)
        sv.append(f'<text x="{X(x) + 5:.1f}" y="{Y(y) + 8:.1f}" font-size="5" font-family="Arial">{t}</text>')
sv.append(f'<text x="5" y="10" font-size="7" font-family="Arial">Base board {W:.0f} x {H:.0f} mm, holes 4.5 mm for 4x20 csk wood screws. Camera end at the top. Print at 100 %.</text>')
# 50 mm check bar
sv.append(f'<line x1="5" y1="{H - 8}" x2="55" y2="{H - 8}" stroke="#000" stroke-width="0.6"/><text x="5" y="{H - 11}" font-size="5" font-family="Arial">50 mm (check the print scale)</text>')
sv.append("</svg>")
open(os.path.join(ROOT, "docs", "base-board.svg"), "w", newline="\n").write("\n".join(sv) + "\n")
print(f"board {W:.0f} x {H:.0f} mm, {len(pts)} holes")
for p in pts: print(p)
