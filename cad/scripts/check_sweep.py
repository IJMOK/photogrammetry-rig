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
    "yaw_switch_mount": tt.yaw_switch_mount(P),
    "kw11_yaw": tt.vitamins(P)["kw11_yaw"],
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
# everything else around the cradle: electronics box, the whole camera post +
# cradle + phone, lights (with their bought parts), as placed in the rig
from parts import cradle as cr
import copy
MODS = {"electronics": el, "camera": cam, "cradle": cr, "lights": lt}
SKIP = {"knob_m4"}                    # drawn loose at the origin, not in its working place


def module_shapes(P, mods):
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
                out[f"{mod}:{'vit_' if n.startswith('vit_') else ''}{inst}"] = s
    return out


fixed.update(module_shapes(P, ["electronics", "camera", "cradle", "lights"]))


def sweep(moving, fixed, angles):
    res = {}
    for a in angles:
        hits = []
        for mn, m in moving.items():
            s = m.copy()
            s.rotate(V(0, 0, az), V(1, 0, 0), -a)
            for fn, f in fixed.items():
                if not s.BoundBox.intersect(f.BoundBox):
                    continue
                v = s.common(f).Volume
                if v > 0.01:
                    hits.append((mn, fn, v))
        res[a] = hits
    return res


print(f"pitch axis z {az:.1f}, base board top z {pt.base_z(P):.1f}, swing r {pt.swing_r(P):.1f}")
angles = list(range(int(P.pitch_min), int(P.pitch_max) + 1, 5))
res = sweep(moving, fixed, angles)
bad = 0
for a in angles:
    hits = res[a]
    bad += bool(hits)
    print(f"pitch {a:4d}: " + ("clear" if not hits else "; ".join(f"{m} x {f}: {v:.1f}" for m, f, v in hits)))
print("sweep clear" if not bad else f"{bad} angles with clashes")

# camera side vs the 250 disc: if they meet, how far back must the carriage go?
cam_hit = sorted({a for a in angles for m, f, v in res[a] if f.split(":")[0] in ("camera", "cradle")})
if cam_hit:
    rail_max = P.rail_y0 + P.rail_len - 40.0
    print(f"camera/cradle meets the swing at {cam_hit}: cam_dist {P.cam_dist:g} too close")
    d = P.cam_dist
    while d < rail_max:
        d += 10.0
        q = copy.copy(P)
        q.cam_dist = d
        fx = module_shapes(q, ["camera", "cradle"])
        r2 = sweep(moving, fx, cam_hit)
        if not any(r2.values()):
            print(f"  clear from cam_dist ~{d:g} (rail allows up to ~{rail_max:g})")
            break
    else:
        print(f"  still meets it at the end of the rail (~{rail_max:g})")
