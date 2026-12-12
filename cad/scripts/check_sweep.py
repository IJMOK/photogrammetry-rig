"""Pitch sweep: tilt everything on the cradle from pitch_min to pitch_max in
5 deg steps and check it against the fixed parts (uprights, ring halves,
pitch motor, home switch) and the base board. The 250 mm disc is stood in
for by a plain 250 x 11 cylinder plus its real underside ribs (the textured one takes minutes to build).
Pitch +90 turns the platter top towards the camera (+Y): rotation -angle
about +X through the pitch axis.

Also swept (10 Dec review): the object's envelope (a d obj_w x obj_len
cylinder centred obj_centre_h above the platter), angles past pitch_max up to
OVERTRAVEL (home switch overtravel), and the camera post + phone at several
rail positions (CAD_SWEEP_DIST = carriage centre positions, default the preview and the rail's near end): the closest
clear one is the minimum to mark on the rail scale.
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
    "disc_250": Part.makeCylinder(P.platter_max_d / 2.0, 11.0, V(0, 0, tt._disc_z(P))).fuse(tt._disc_ribs(P, P.platter_max_d)),
    "cradle_arm_r": pt.cradle_arm_r(P),
    "cradle_arm_l": pt.cradle_arm_l(P),
    "counterweight": pt.counterweight(P),
    "cw_weights": pt.cw_weights(P),
    "nema17_yaw": tt.vitamins(P)["nema17_yaw"],
    "yaw_switch_mount": tt.yaw_switch_mount(P),
    "kw11_yaw": tt.vitamins(P)["kw11_yaw"],
    "object": Part.makeCylinder(P.obj_w / 2.0, P.obj_len,
                                V(0, 0, tt._disc_z(P) + P.disc_t + P.obj_centre_h - P.obj_len / 2.0)),
}
OVERTRAVEL = 95
FW_PITCH_MAX = 91        # firmware settings.cpp caps pitch_max at 91 (11 Dec, was 92): contact past it is the hard stop, reported, not failed
vit = pt.vitamins(P)
fixed = {
    "upright_drive": pt.upright_drive(P),
    "upright_idle": pt.upright_idle(P),
    "pl_ring_a": pt.pl_ring_a(P),
    "pl_ring_b": pt.pl_ring_b(P),
    "nema17_pitch": vit["nema17_pitch"],
    "kw11_home": vit["kw11_home"],
    "pitch_stop": pt.pitch_stop(P),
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


fixed.update(module_shapes(P, ["electronics", "lights"]))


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
angles += [a for a in range(int(P.pitch_max) + 1, OVERTRAVEL + 1, 2)]
dists = [float(x) for x in os.environ.get("CAD_SWEEP_DIST", "").split(",") if x] or [P.cam_dist, P.rail_y0 + cam.CAR_L / 2.0]   # carriage centres: preview, near end of the rail
bad_total = 0
clear_dists = []
for d in dists:
    q = copy.copy(P)
    q.cam_dist = d
    fx = dict(fixed)
    fx.update(module_shapes(q, ["camera", "cradle"]))
    res = sweep(moving, fx, angles)
    bad = 0
    print(f"--- cam_dist {d:g}")
    stop = None
    for a in angles:
        hits = res[a]
        if a > FW_PITCH_MAX:
            if hits and stop is None:
                stop = a
        else:
            bad += bool(hits)
        tag = " (overtravel)" if a > P.pitch_max else ""
        print(f"pitch {a:4d}{tag}: " + ("clear" if not hits else "; ".join(f"{m} x {f}: {v:.1f}" for m, f, v in hits)))
    print(f"cam_dist {d:g}: " + ("sweep clear" if not bad else f"{bad} angles with clashes")
          + (f"; first hard contact at {stop} deg ({stop - FW_PITCH_MAX} past the firmware cap)" if stop else ""))
    if not bad:
        clear_dists.append(d)
    elif d == P.cam_dist:
        bad_total += bad
print(f"clear at cam_dist: {', '.join(f'{d:g}' for d in clear_dists) or 'none'}"
      + (f"; minimum on the rail scale: {min(clear_dists):g}" if clear_dists else ""))
print("SWEEP OK at the preview distance" if not bad_total else "SWEEP CLASH at the preview distance")
sys.stdout.flush()
sys.stderr.flush()
os._exit(1 if bad_total else 0)          # freecadcmd loses buffered output on sys.exit
