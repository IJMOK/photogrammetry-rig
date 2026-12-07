"""Pairwise clash check for a module in its assembled pose (headless):
    freecadcmd with CAD_MODULES=<module>  (tools/cad.py clash <module>)
Gear pairs are skipped (checked by profile in check_mesh); everything else
must have zero common volume."""
import itertools, os, sys
sys.path.insert(0, os.path.join(os.environ["CAD_ROOT"], "scripts"))
import importlib
from lib import params
P = params.load()
mod = importlib.import_module("parts." + os.environ["CAD_MODULES"])
shapes = {n: e[0](P) for n, e in mod.PARTS.items()}
if hasattr(mod, "vitamins"):
    shapes.update({"vit_" + k: v for k, v in mod.vitamins(P).items()})
skip = set(getattr(mod, "CLASH_SKIP", []))
bad = 0
for a, b in itertools.combinations(shapes, 2):
    if (a, b) in skip or (b, a) in skip or (a.startswith("vit_") and b.startswith("vit_")):
        continue
    if not shapes[a].BoundBox.intersect(shapes[b].BoundBox):
        continue
    v = shapes[a].common(shapes[b]).Volume
    if v > 0.01:
        bad += 1
        print(f"CLASH {a} x {b}: {v:.2f} mm3")
print("no clashes" if not bad else f"{bad} clashes")
