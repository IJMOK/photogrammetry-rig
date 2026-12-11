"""Rail travel: slide the camera post + cradle + phone along the whole rail in
5 mm steps and check it against the light stands (posts, heads, panels). The
pitch sweep counts the camera and the lights as fixed, so it never tests them
against each other. Prints, for each carriage position, the lens-to-object
distance (what the rail scale reads) and any clash.
    python tools/cad.py rail"""
import copy
import os
import sys
sys.path.insert(0, os.path.join(os.environ["CAD_ROOT"], "scripts"))
import FreeCAD as App
from lib import params
from parts import camera as cam, cradle as cr, lights as lt
import rig

P = params.load()
MODS = {"camera": cam, "cradle": cr, "lights": lt}
SKIP = {"knob_m4", "camera_rail"}      # the rail never moves; the knob is drawn loose


def shapes(P, mods):
    out = {}
    for mod in mods:
        m = MODS[mod]
        items = [(n, e[0]) for n, e in m.PARTS.items() if n not in SKIP]
        vits = m.vitamins(P) if hasattr(m, "vitamins") else {}
        items += [("vit_" + n, (lambda s: (lambda P: s))(s)) for n, s in vits.items()]
        for n, fn in items:
            base = n[4:] if n.startswith("vit_") else n
            pls = rig.placements(P, mod, base, 0.0)
            if not pls:
                continue
            shp = fn(P)
            for inst, pl in pls:
                s = shp.copy()
                s.Placement = pl.multiply(s.Placement)
                out[f"{mod}:{n if n.startswith('vit_') else inst}" if len(pls) == 1 else f"{mod}:{inst}"] = s
    return out


lights = shapes(P, ["lights"])
# moving parts built once at the preview position, then shifted along Y
cam0 = shapes(P, ["camera", "cradle"])
lens0 = cam.lens_point(P)[1]
y_lo = P.rail_y0 + cam.CAR_L / 2.0          # carriage centre at the near end of the rail
y_hi = P.rail_y0 + P.rail_len - cam.CAR_L / 2.0
print(f"lights at radius {lt.RADIUS:g}, +-45 deg; carriage centre travel {y_lo:.0f}..{y_hi:.0f}")
print(f"lens at preview: {lens0:.1f} mm from the axis (cam_dist {P.cam_dist:g})")
first_clear = None
last_hit = None
d = y_lo
while d <= y_hi + 1e-6:
    dy = d - P.cam_dist
    hits = []
    for mn, m in cam0.items():
        s = m.copy()
        s.translate(App.Vector(0, dy, 0))
        for fn, f in lights.items():
            if not s.BoundBox.intersect(f.BoundBox):
                continue
            v = s.common(f).Volume
            if v > 0.01:
                hits.append(f"{mn} x {fn}: {v:.0f}")
    lens = lens0 + dy
    print(f"carriage {d:5.0f}  lens {lens:5.0f}: " + ("clear" if not hits else "; ".join(hits)), flush=True)
    if hits:
        last_hit = lens
    elif last_hit is not None and first_clear is None:
        first_clear = lens
    d += 5.0
if last_hit is None:
    print("RAIL CLEAR: no contact with the lights anywhere on the rail")
else:
    print(f"RAIL CLASH: last contact at lens {last_hit:.0f} mm; clear from {first_clear} mm")
