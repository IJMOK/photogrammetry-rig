"""Pitch sweep: tilt everything on the cradle from pitch_min to pitch_max in
5 deg steps and check it against the fixed parts (uprights, ring halves,
pitch motor, home switch) and the base board. The 250 mm disc is stood in
for by a plain 250 x 11 cylinder (the textured one takes minutes to build).
Pitch +90 turns the platter top towards the camera (+Y): rotation -angle
about +X through the pitch axis.
    python tools/cad.py sweep"""
import os, sys
sys.path.insert(0, os.path.join(os.environ["CAD_ROOT"], "scripts"))
import FreeCAD as App, Part
from lib import params
from parts import turntable as tt, pitch as pt, electronics as el, camera as cam, lights as lt
import rig
P = params.load()
V = App.Vector
az = pt.axis_z(P)
moving = {
    "yaw_housing": tt.yaw_housing(P),
    "platter_hub_gear": tt.platter_hub_gear(P),
    "disc_250": Part.makeCylinder(P.platter_max_d / 2.0, 11.0, V(0, 0, tt._disc_z(P))),
    "cradle_arm_r": pt.cradle_arm_r(P),
    "cradle_arm_l": pt.cradle_arm_l(P),
    "nema17_yaw": tt.vitamins(P)["nema17_yaw"],
}
vit = pt.vitamins(P)
fixed = {
    "upright_drive": pt.upright_drive(P),
    "upright_idle": pt.upright_idle(P),
    "pl_ring_a": pt.pl_ring_a(P),
    "pl_ring_b": pt.pl_ring_b(P),
    "nema17_pitch": vit["nema17_pitch"],
    "kw11_home": vit["kw11_home"],
    "base_board": Part.makeBox(800, 800, 20, V(-400, -400, pt.base_z(P) - 20)),
}
# everything else standing on the board: electronics box, camera rail, light feet
for mod, names in (("electronics", list(el.PARTS)), ("camera", ["camera_rail"]), ("lights", ["light_foot"])):
    m = {"electronics": el, "camera": cam, "lights": lt}[mod]
    for n in names:
        shp = m.PARTS[n][0](P)
        for inst, pl in rig.placements(P, mod, n, 0.0):
            s = shp.copy()
            s.Placement = pl.multiply(s.Placement)
            fixed[inst] = s

print(f"pitch axis z {az:.1f}, base board top z {pt.base_z(P):.1f}, swing r {pt.swing_r(P):.1f}")
bad = 0
for a in range(int(P.pitch_min), int(P.pitch_max) + 1, 5):
    hits = []
    for mn, m in moving.items():
        s = m.copy()
        s.rotate(V(0, 0, az), V(1, 0, 0), -a)
        for fn, f in fixed.items():
            if not s.BoundBox.intersect(f.BoundBox):
                continue
            v = s.common(f).Volume
            if v > 0.01:
                hits.append(f"{mn} x {fn}: {v:.1f}")
    if hits:
        bad += 1
    print(f"pitch {a:4d}: " + ("clear" if not hits else "; ".join(hits)))
print("sweep clear" if not bad else f"{bad} angles with clashes")
