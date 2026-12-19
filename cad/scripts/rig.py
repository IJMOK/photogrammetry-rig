"""Where each module's parts sit in the full rig. Used by assembly.py (the
whole-rig model) and by the base-board footprints.

Rig frame = turntable/pitch frame: yaw axis Z, deck top z=0, camera on +Y,
pitch axis along X at pt.axis_z(P). The base board's top is pt.base_z(P).
"""
import math

import FreeCAD as App

from parts import pitch as pt
from parts import lights as lt
from parts import electronics as el

V = App.Vector

# electronics box: on the base behind the platter (-Y), long side along X. Its top is
# 142 mm below the pitch axis, where the 175.3 mm swing circle reaches only |y| < 102,
# so y -111..-189 stays clear of everything that tilts (python tools/cad.py sweep)
EBOX_XY = (64.0, -164.0)      # (-150 -> -164, 11 Dec: room for cable clips beside the drive foot; gen_base hugs the channel to the foot) tray x -24..122 in its frame: x >= 40, clear of the yaw housing (x +-28) as it swings
EBOX_ROT = 0.0

# which modules' parts tilt with the platter (rotate about the pitch axis)
TILTING_MODULES = {"turntable", "holders"}
TILTING_PARTS = {"cradle_arm_r", "cradle_arm_l", "pl_carrier", "pl_carrier_cap", "counterweight", "planet_pins"}


def camera_dz(P):
    """The camera module is drawn standing on a table at z = -housing_depth."""
    return pt.base_z(P) + P.housing_depth


def light_places(P):
    """(name suffix, Placement) for the two light stands, aimed at the object."""
    out = []
    a = math.radians(45)
    for sx, tag in ((-1, "l"), (1, "r")):
        pos = V(sx * lt.RADIUS * math.sin(a), lt.RADIUS * math.cos(a), 0)
        out.append((tag, App.Placement(pos, App.Rotation(V(0, 0, 1), sx * 135))))
    return out


def ebox_place(P):
    """The tray is drawn with its floor TOP at z = 0."""
    return App.Placement(V(EBOX_XY[0], EBOX_XY[1], pt.base_z(P) + el.FLOOR), App.Rotation(V(0, 0, 1), EBOX_ROT))


def tilt(P, deg):
    """Pitch +deg turns the platter top towards the camera: -deg about +X."""
    return App.Placement(V(0, 0, 0), App.Rotation(V(1, 0, 0), -deg), V(0, 0, pt.axis_z(P)))


def placements(P, module, part, pitch_deg=0.0):
    """List of (instance name, Placement) for one part in the rig ([] = not shown)."""
    if module == "coupon":
        return []
    if module == "holders":
        return []                         # alternatives to holder_hex_key: not in the rig view
    if module == "turntable" and part.endswith("_250"):
        return []                         # the big platter is the alternative
    if module == "camera" and part == "arca_plate_test":
        return []
    if part.endswith("_cased") or part.endswith("_uni"):
        return []                         # cradle parts for the other phone / any phone
    if part == "pl_pin":
        return []                         # printed stand-in for the steel planet pins shown
    if part == "yaw_mesh_jig":
        return []                         # setting jig, not part of the rig
    if part in ("kw11_home", "kw11_yaw", "yaw_switch_mount"):
        return []                         # 19 Dec: A3144 halls home both axes; the KW11-3Z parts are the alternative
    if module == "lights":
        return [(f"{part}_{tag}", pl) for tag, pl in light_places(P)]
    if module == "electronics":
        return [(part, ebox_place(P))]
    if module == "camera":
        return [(part, App.Placement(V(0, 0, camera_dz(P)), App.Rotation()))]
    if module in ("cradle", "polariser"):  # (polariser parts end in _uni: hidden above) dovetail (under the lens) on the clamp's centre line
        from parts import cradle as cr
        return [(part, App.Placement(V(-cr.mount_x(P), 0, camera_dz(P)), App.Rotation()))]
    if module in TILTING_MODULES or part in TILTING_PARTS:
        return [(part, tilt(P, pitch_deg))]
    return [(part, App.Placement())]


# parts standing on the base board: their footprints become locating pockets
ON_BASE = {"pitch": ["upright_drive", "upright_idle"], "camera": ["camera_rail"],
           "lights": ["light_foot"], "electronics": ["ebox_tray"]}
