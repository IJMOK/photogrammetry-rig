"""Pitch balance: centre of gravity of everything on the cradle and the
gravity torque the pitch drive must hold over pitch_min..pitch_max.
Printed parts: volume x PETG 1.27 g/cm3 x FILL (3 walls, 20 % infill
comes out about 0.6 of solid on parts this size: compare the slicer grams).
    python tools/cad.py balance"""
import math, os, sys
sys.path.insert(0, os.path.join(os.environ["CAD_ROOT"], "scripts"))
import FreeCAD as App, Part
from lib import params
from parts import turntable as tt, pitch as pt
P = params.load()
V = App.Vector
FILL, RHO = 0.6, 1.27e-3          # g/mm3
az = pt.axis_z(P)


def com(s):
    sol = s.Solids
    vol = sum(x.Volume for x in sol)
    return sum((x.CenterOfMass * x.Volume for x in sol), V()) * (1.0 / vol)


items = []
for name, fn in [("yaw_housing", tt.yaw_housing), ("yaw_pinion", tt.yaw_pinion),
                 ("platter_hub_gear", tt.platter_hub_gear), ("holder_hex_key", tt.holder_hex_key),
                 ("cradle_arm_r", pt.cradle_arm_r), ("cradle_arm_l", pt.cradle_arm_l),
                 ("counterweight", pt.counterweight)]:
    s = fn(P)
    items.append((name, s.Volume * RHO * FILL, com(s)))
disc = Part.makeCylinder(P.platter_d / 2.0, P.disc_t, V(0, 0, tt._disc_z(P)))
items.append(("platter_disc (140)", disc.Volume * RHO * 0.8, com(disc)))
my = tt._motor_y(P)
items.append(("nema17_yaw", P.nema_mass, V(0, my, -P.deck_t - P.nema_len / 2.0)))
items.append(("2x 608 + M8 bolt", 2 * 12 + 30, V(0, 0, 10)))
items.append(("object (wing)", 30, V(0, 0, az)))
items.append((f"cw washers + M8 bolt", P.cw_mass + 30, V(0, 0, az + P.cw_r)))
m = sum(i[1] for i in items)
cg = sum((i[2] * i[1] for i in items), V()) * (1.0 / m)
print(f"{'part':22s} {'g':>6s}  centre y, z")
for n, g, c in items:
    print(f"{n:22s} {g:6.0f}  {c.y:7.1f} {c.z:7.1f}")
dy, dz = cg.y, cg.z - az
print(f"total {m:.0f} g, CoG y {cg.y:.1f}, z {cg.z:.1f} = {-dz:.1f} mm below the pitch axis, {dy:.1f} mm off in y")
worst = 0
for a in range(int(P.pitch_min), int(P.pitch_max) + 1, 5):
    t = math.radians(-a)              # pitch +a = rotation -a about +X
    y = dy * math.cos(t) - dz * math.sin(t)          # lever arm (horizontal)
    tq = m / 1000.0 * 9.81 * abs(y) / 1000.0
    worst = max(worst, tq)
print(f"worst gravity torque at the output: {worst:.2f} N m ({worst / 5 * 1000:.0f} mN m at the motor through 5:1)")
