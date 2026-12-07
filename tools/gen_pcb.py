"""Milled controller PCB for the photogrammetry rig (7 Dec 2026): an ESP32-DevKitC-32U, two TMC2209
StepSticks and a Mini560 5V buck on single-sided 1.2mm FR4, cut on the PrintNC with ONE 1.0mm flat end
mill: isolation, holes and the cut-out. Adapted from StairTreeChoir/tools/gen_pcb.py (its v2 rules,
after the first tree panel: no copper under 1.0mm, 1.2mm tracks, thin pour pocketed out, thermal
reliefs on GND pads, wire links where single-sided copper can't get through).

  python tools/gen_pcb.py          (or python -m tools.gen_pcb from the repo root)

writes electronics/pcb/:
  cam/0_air_frame.nc          spindle off, traces the job's footprint 5mm above the sheet (placement check)
  cam/1_isolation_1mm.nc      end mill: one pass round every copper area, thermal reliefs, pockets
  cam/2_holes_1mm.nc          same end mill: pecks every 1.0 hole, helical bores for the bigger ones
  cam/3_outline_1mm.nc        same end mill: cuts the boards out, no tabs (the tape holds them)
  gerber/                     the board as Gerber + Excellon, for a viewer or other CAM
  board-*.svg, panel.svg      drawings; checks.md: the design and the G-code checked against the netlist
  outline.json                board size and fixing holes for the CAD holder
  bom.md                      the board's parts

Isolation is one pass of the 1mm cutter round every signal track, every pad and every unused pad,
0.5mm out, so nets are exactly 1.0mm apart; all the copper that's left is the GND pour. Pads on
2.54 pitch are 1.5mm wide ovals for that reason.

Frames: "component view" = looking at the component side (x right, y up, origin at the board's
bottom-left corner). The copper is milled face up, so the CNC sees it mirrored: x_cnc = BOARD_W - x.
G-code zero: X0 Y0 = the panel's bottom-left corner (board A's corner), Z0 = the top of the copper.
"""

from __future__ import annotations

import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "electronics" / "pcb"
NAME = "rig-controller"

# ---- board ----
BOARD_W, BOARD_H = 98.0, 69.0
HOLE_IN = 4.0            # fixing hole centres in from both edges
FIX_HOLE_D = 3.2         # M3 clearance, into heat-set inserts in the printed holder
HOLE_KEEP = 2.5          # no copper at all within this of a fixing hole's edge (brief, 7 Dec 2026)
KEEP_R = FIX_HOLE_D / 2 + HOLE_KEEP
THICK = 1.2              # FR4 sheet, single-sided

# ---- the one tool and how it cuts (PrintNC, 18,000 rpm like the tread job) ----
EM_D = 1.0                         # flat 2-flute carbide end mill: everything
R = EM_D / 2
CLEAR = EM_D                       # copper to copper between nets = one pass of the cutter
MIN_CU = 1.0                       # v2 rule: no copper narrower than this anywhere
SLIVER = MIN_CU                    # pour narrower than this is cleared out, not kept
POCKET_STEP = 0.45                 # between pocket passes (under the cutter radius, so they overlap)
SPOKE_W = 1.2                      # thermal relief spokes on GND pads
SPOKES = 2
ISO_DEPTH = 0.20                   # through 35um copper; a flat cutter's width doesn't change with depth
ISO_FEED, ISO_PLUNGE = 350, 60
EM_DEPTH = THICK + 0.3             # holes and cut-out: through the board, into the tape
EM_PLUNGE, EM_HELIX_FEED = 60, 150
RPM = 18000

# 1.0 holes: the end mill pecks straight down (a flat 1mm end mill makes a 1.0 hole; slow plunge,
# out above the copper between pecks to clear the glass dust)
DR_D = EM_D
DR_DEPTH = EM_DEPTH
DR_PECK = 0.4
DR_FEED = 40

# cut-out: the same 1mm end mill, shallow passes (the StairTreeChoir v1 cut-out settings)
CUT_D = EM_D
CUT_R = CUT_D / 2
CUT_STEPDOWN = 0.5                 # three passes: 0.5, 1.0, 1.5
CUT_FEED, CUT_PLUNGE = 300, 60
Z_SAFE, Z_CLEAR = 3.0, 15.0
Z_HOP, HOP_MAX = 1.0, 20.0         # short hops between isolation loops stay 1mm up
Z_APPROACH = 0.3                   # rapids stop this far above the copper

# ---- panel: one board and a spare, 4mm apart ----
PANEL_COLS, PANEL_ROWS, PANEL_GAP = 1, 2, 4.0

W_PWR, W_SIG = 1.2, 1.2            # track widths (v2: 1.2 everywhere; 12V carries ~2A peak)

# ---- parts ----
P = 2.54
# ESP32-DevKitC V4 (38 pin): header rows 25.4 (1.0in) apart, measured on Espressif's V4 drawing and
# Rob's tree boards. Some 38-pin clones are 0.9in (22.86): change this and re-run if yours is.
ESP_ROW_GAP = 25.4
XE = 44.0                          # J2.1 / J3.1 x (antenna end at the left, USB at the right edge)
Y_J3 = 50.0                        # J3 is the top row seen from the component side
Y_J2 = Y_J3 - ESP_ROW_GAP
J2 = ["3V3", "EN", "VP", "VN", "IO34", "IO35", "IO32", "IO33", "IO25", "IO26",
      "IO27", "IO14", "IO12", "GND", "IO13", "D2", "D3", "CMD", "5V"]
J3 = ["GND", "IO23", "IO22", "TX", "RX", "IO21", "GND", "IO19", "IO18", "IO5",
      "IO17", "IO16", "IO4", "IO0", "IO2", "IO15", "D1", "D0", "CLK"]
ESP_NETS = {("J2", 1): "3V3", ("J2", 7): "P_STEP", ("J2", 8): "P_DIR", ("J2", 9): "Y_STEP",
            ("J2", 10): "Y_DIR", ("J2", 14): "GND", ("J2", 15): "P_EN", ("J2", 19): "5V",
            ("J3", 1): "GND", ("J3", 2): "LED", ("J3", 7): "GND", ("J3", 8): "HOME", ("J3", 9): "ESTOP",
            ("J3", 11): "TX", ("J3", 12): "UART", ("J3", 13): "Y_EN"}

# TMC2209 StepSticks, both turned 180 degrees from the Pololu drawing: logic row on the right (DIR at
# the top), power row on the left (motor pins face the left edge). Pin order = Pololu footprint as
# BTT's TMC2209 V1.3 uses it (EN MS1 MS2 PDN_UART PDN CLK STEP DIR / VM GND 2B 2A 1A 1B VDD GND).
X_LOGIC, X_POWER = 26.3, 13.6      # 12.7 apart
LOGIC = ["DIR", "STEP", "CLK", "PDN", "PDN_UART", "MS2", "MS1", "EN"]   # top to bottom
POWER = ["GND", "VDD", "1B", "1A", "2A", "2B", "GND", "VM"]
Y_TOP = {"UY": 60.0, "UP": 30.0}   # yaw above, pitch below
DRV_NETS = {
    "UY": {"DIR": "Y_DIR", "STEP": "Y_STEP", "PDN_UART": "UART", "MS2": "GND", "MS1": "GND", "EN": "Y_EN",
           "GND": "GND", "VDD": "3V3", "VM": "12V", "1B": "MY_1B", "1A": "MY_1A", "2A": "MY_2A", "2B": "MY_2B"},
    "UP": {"DIR": "P_DIR", "STEP": "P_STEP", "PDN_UART": "UART", "MS2": "GND", "MS1": "3V3", "EN": "P_EN",
           "GND": "GND", "VDD": "3V3", "VM": "12V", "1B": "MP_1B", "1A": "MP_1A", "2A": "MP_2A", "2B": "MP_2B"},
}
X_MOTOR = 6.0                      # motor headers at the left edge, level with the coil pins

PIN_W, PIN_L = 1.5, 2.3            # 2.54-pitch pins: 1.5 wide along the row, 2.3 across it
DRV_OUT = 0.4                      # driver pads reach 0.4 outwards, away from the channel between rows


def yk(drv: str, k: int) -> float:
    return Y_TOP[drv] - (k - 1) * P


def xe(i: int) -> float:
    return XE + (i - 1) * P


@dataclass
class Pad:
    ref: str            # e.g. "UY.EN"
    net: str
    x: float            # hole centre, component view
    y: float
    w: float = 2.0      # copper across (x) and along (y); equal = round, else a stadium
    h: float = 2.0
    dx: float = 0.0     # copper centre offset from the hole
    dy: float = 0.0
    hole: float = 1.0

    @property
    def xy(self) -> tuple[float, float]:
        return self.x, self.y

    @property
    def cxy(self) -> tuple[float, float]:
        return self.x + self.dx, self.y + self.dy

    def shape(self) -> Polygon:
        cx, cy = self.cxy
        if abs(self.w - self.h) < 1e-9:
            return Point(cx, cy).buffer(self.w / 2, quad_segs=16)
        r = min(self.w, self.h) / 2
        if self.h > self.w:
            seg = LineString([(cx, cy - self.h / 2 + r), (cx, cy + self.h / 2 - r)])
        else:
            seg = LineString([(cx - self.w / 2 + r, cy), (cx + self.w / 2 - r, cy)])
        return seg.buffer(r, quad_segs=16)

    def ring(self) -> float:
        """Thinnest copper between the hole and the pad's edge."""
        return min(self.w / 2 - abs(self.dx), self.h / 2 - abs(self.dy)) - self.hole / 2


# Small parts and connectors: ref -> (x, y, net, kind). kinds: "v" = 2.54 pin, oval long in y;
# "h" = oval long in x; "r" = 2.0 round; "t" = screw terminal (2.6 round, 1.4 hole).
POS = {
    # J1 12V in, KF301/KF2EDG 5.08, wire entries to the left edge
    "J1.+12V": (5.5, 38.6, "12V", "t"), "J1.GND": (5.5, 33.52, "GND", "t"),
    # C1 100uF 35V for yaw VM (3.5 pitch, 8mm can, in the gap between the drivers)
    "C1.+": (12.0, 35.6, "12V", "r"), "C1.-": (15.5, 35.6, "GND", "r"),
    # C2 100uF 35V for pitch VM, under the pitch driver's bottom end
    "C2.+": (13.2, 6.0, "12V", "r"), "C2.-": (16.7, 6.0, "GND", "r"),
    # C3 / C4 0.1uF VDD decoupling, 5.08 pitch, in each driver's channel next to VDD
    "C3.GND": (16.1, 52.38, "GND", "v"), "C3.3V3": (16.1, 57.46, "3V3", "v"),
    "C4.GND": (16.1, 22.38, "GND", "v"), "C4.3V3": (16.1, 27.46, "3V3", "v"),
    # R1 1k TX -> UART, standing above J3.11 / J3.12
    "R1.TX": (xe(11), 55.0, "TX", "v"), "R1.UART": (xe(12), 55.0, "UART", "v"),
    # R2 10k yaw EN pull-up, standing across the 3V3 trunk and Y_EN just above the yaw driver
    # (a standing 1/4W resistor is too tall to sit under a socketed StepStick)
    "R2.3V3": (18.46, 63.0, "3V3", "v"), "R2.EN": (21.0, 63.0, "Y_EN", "v"),
    # R3 10k pitch EN pull-up, standing across the 3V3 and P_EN runs right of the pitch driver
    "R3.3V3": (35.0, 14.76, "3V3", "h"), "R3.EN": (35.0, 12.22, "P_EN", "h"),
    # R4 1k LED, standing above J3.2
    "R4.IO23": (xe(2), 55.0, "LED", "v"), "R4.LED": (xe(3), 55.0, "LED_A", "v"),
    # J4 home switch / hall: GND, IO19, 5V (top right)
    "J4.GND": (80.0, 59.5, "GND", "v"), "J4.IO19": (82.54, 59.5, "HOME", "v"), "J4.5V": (85.08, 59.5, "5V", "v"),
    # J5 E-stop: IO18, GND
    "J5.IO18": (xe(9), 57.0, "ESTOP", "v"), "J5.GND": (xe(10), 57.0, "GND", "v"),
    # J6 status LED: anode (through R4), GND
    "J6.A": (xe(3), 59.5, "LED_A", "v"), "J6.K": (xe(4), 59.5, "GND", "v"),
    # Mini560 on its 90 degree header, OUT end down (both pins of each pair), IN by two short wires
    "M.OUT+a": (86.0, 19.5, "5V", "r"), "M.OUT+b": (86.0, 16.96, "5V", "r"),
    "M.OUT-a": (86.0, 9.34, "GND", "r"), "M.OUT-b": (86.0, 6.8, "GND", "r"),
    "M.IN+": (80.0, 6.5, "12V", "r"), "M.IN-": (77.0, 6.5, "GND", "r"),
    # wire links (component side, a resistor-lead offcut lying flat)
    "W1.a": (23.6, 45.3, "UART", "v"), "W1.b": (23.6, 36.5, "UART", "v"),
    "W2.a": (30.9, 50.0, "GND", "r"), "W2.b": (39.0, 50.0, "GND", "r"),
    "W3.a": (18.46, 39.6, "3V3", "v"), "W3.b": (18.46, 32.2, "3V3", "v"),
}
JUMPERS = [("W1.a", "W1.b"), ("W2.a", "W2.b"), ("W3.a", "W3.b")]


def pads() -> list[Pad]:
    out = []
    for header, names, y in (("J3", J3, Y_J3), ("J2", J2, Y_J2)):
        for i, name in enumerate(names, 1):
            net = ESP_NETS.get((header, i), f"nc:{header}.{i}")
            out.append(Pad(f"{header}.{i} {name}", net, xe(i), y, PIN_W, PIN_L))
    for drv in ("UY", "UP"):
        for k, name in enumerate(LOGIC, 1):
            net = DRV_NETS[drv].get(name, f"nc:{drv}.{name}")
            out.append(Pad(f"{drv}.{name}", net, X_LOGIC, yk(drv, k), PIN_L, PIN_W, dx=DRV_OUT))
        for k, name in enumerate(POWER, 1):
            ref = f"{drv}.{name}" + ("" if name != "GND" else ("a" if k == 1 else "b"))
            out.append(Pad(ref, DRV_NETS[drv][name], X_POWER, yk(drv, k), PIN_L, PIN_W, dx=-DRV_OUT))
        hdr = "MY" if drv == "UY" else "MP"
        for k, name in enumerate(POWER[2:6], 3):
            out.append(Pad(f"{hdr}.{name}", DRV_NETS[drv][name], X_MOTOR, yk(drv, k), PIN_L, PIN_W))
    for ref, (x, y, net, kind) in POS.items():
        if kind == "v":
            out.append(Pad(ref, net, x, y, PIN_W, PIN_L))
        elif kind == "h":
            out.append(Pad(ref, net, x, y, PIN_L, PIN_W))
        elif kind == "t":
            out.append(Pad(ref, net, x, y, 2.6, 2.6, hole=1.4))
        else:
            out.append(Pad(ref, net, x, y))
    return out


def pad(ref: str) -> Pad:
    return next(p for p in pads() if p.ref.split()[0] == ref)


def pc(ref: str) -> tuple[float, float]:
    """A pad's copper centre (where a track should end)."""
    return pad(ref).cxy


# Channel x positions: in each driver's channel (between its rows) the 3V3 trunk, yaw EN, UART
X_TRUNK, X_YEN, X_UART = 18.46, 21.0, 23.6
# Track levels in the inter-row area under the ESP32 (component view mm)
Y_PSTEP, Y_PDIR, Y_YSTEP, Y_YDIR = 27.4, 29.65, 31.85, 34.05
X_YSTEP, X_YDIR = 34.2, 36.4       # where yaw STEP / DIR turn up to the yaw driver
Y_HOME_IR = 47.1                   # IO19 under J3, out to the USB end
X_HOME_R, X_5V_R = 92.07, 94.27    # risers past the USB end
Y_UART_TOP, Y_YEN_TOP = 63.0, 65.2 # the top bus: UART and yaw EN, over to the yaw driver
Y_12V_BOT = 9.6                    # 12V run under the pitch driver
X_12V_EDGE = 2.5                   # 12V down the left edge
Y_12V_MINI = 3.2                   # 12V run along the bottom edge to the Mini560

# net -> [(width, [(x, y), ...]), ...], component view mm
TRACKS = {
    "12V": [
        (W_PWR, [pc("J1.+12V"), (pc("UY.VM")[0], 38.6), pc("UY.VM")]),            # to yaw VM
        (W_PWR, [(pc("C1.+")[0], 38.6), pc("C1.+")]),
        (W_PWR, [pc("J1.+12V"), (X_12V_EDGE, 38.6), (X_12V_EDGE, Y_12V_BOT),
                 (pc("UP.VM")[0], Y_12V_BOT), pc("UP.VM")]),                         # down the edge to pitch VM
        (W_PWR, [(pc("UP.VM")[0], Y_12V_BOT), pc("C2.+")]),
        (W_PWR, [pc("C2.+"), (pc("C2.+")[0], Y_12V_MINI), (pc("M.IN+")[0], Y_12V_MINI), pc("M.IN+")]),
    ],
    "3V3": [
        # yaw VDD -> C3 -> trunk; trunk down the yaw channel, through the gap, down the pitch channel
        # W3 carries it across the gap, so the GND pour there stays in one piece
        (W_PWR, [pc("UY.VDD"), (X_TRUNK, pc("UY.VDD")[1]), pc("W3.a")]),
        (W_PWR, [(X_TRUNK, pc("UY.VDD")[1]), pc("R2.3V3")]),
        (W_PWR, [pc("W3.b"), (X_TRUNK, pc("UP.MS1")[1]), pc("UP.MS1")]),
        (W_PWR, [pc("UP.VDD"), (X_TRUNK, pc("UP.VDD")[1])]),
        # J2.1 (the ESP32's 3V3) into pitch MS1 from the right: the pad joins it to the trunk
        (W_PWR, [pc("J2.1"), (xe(1), pc("UP.MS1")[1]), pc("UP.MS1")]),
    ],
    "5V": [
        (W_PWR, [pc("M.OUT+a"), pc("M.OUT+b")]),
        (W_PWR, [pc("M.OUT+a"), (pc("M.OUT+a")[0], 21.2), (xe(19), 21.2), pc("J2.19")]),
        (W_PWR, [pc("J2.19"), (xe(19), 40.0), (X_5V_R, 40.0), (X_5V_R, 55.2), (pc("J4.5V")[0], 55.2), pc("J4.5V")]),
    ],
    "UART": [
        (W_SIG, [pc("J3.12"), pc("R1.UART"), (pc("R1.UART")[0], Y_UART_TOP), (X_UART, Y_UART_TOP),
                 (X_UART, pc("W1.a")[1])]),
        (W_SIG, [(X_UART, pc("UY.PDN_UART")[1]), pc("UY.PDN_UART")]),
        (W_SIG, [pc("W1.b"), (X_UART, pc("UP.PDN_UART")[1]), pc("UP.PDN_UART")]),
    ],
    "TX": [(W_SIG, [pc("J3.11"), pc("R1.TX")])],
    "Y_EN": [
        (W_SIG, [pc("J3.13"), (xe(13), Y_YEN_TOP), (X_YEN, Y_YEN_TOP), (X_YEN, pc("UY.EN")[1]), pc("UY.EN")]),
    ],
    "P_EN": [
        (W_SIG, [pc("J2.15"), (xe(15), pc("UP.EN")[1]), pc("UP.EN")]),
    ],
    "Y_STEP": [(W_SIG, [pc("J2.9"), (xe(9), Y_YSTEP), (X_YSTEP, Y_YSTEP), (X_YSTEP, pc("UY.STEP")[1]), pc("UY.STEP")])],
    "Y_DIR": [(W_SIG, [pc("J2.10"), (xe(10), Y_YDIR), (X_YDIR, Y_YDIR), (X_YDIR, pc("UY.DIR")[1]), pc("UY.DIR")])],
    "P_STEP": [(W_SIG, [pc("J2.7"), (xe(7), Y_PSTEP), (pc("UP.STEP")[0], Y_PSTEP)])],
    "P_DIR": [(W_SIG, [pc("J2.8"), (xe(8), Y_PDIR), (30.2, Y_PDIR), (29.6, pc("UP.DIR")[1]), pc("UP.DIR")])],
    "HOME": [(W_SIG, [pc("J3.8"), (xe(8), Y_HOME_IR), (X_HOME_R, Y_HOME_IR), (X_HOME_R, 53.0),
                      (pc("J4.IO19")[0], 53.0), pc("J4.IO19")])],
    "ESTOP": [(W_SIG, [pc("J3.9"), pc("J5.IO18")])],
    "LED": [(W_SIG, [pc("J3.2"), pc("R4.IO23")])],
    "LED_A": [(W_SIG, [pc("R4.LED"), pc("J6.A")])],
}
for _drv, _hdr in (("UY", "MY"), ("UP", "MP")):
    for _c in ("1B", "1A", "2A", "2B"):
        TRACKS[f"{_hdr}_{_c}"] = [(W_PWR, [pc(f"{_drv}.{_c}"), pc(f"{_hdr}.{_c}")])]

# No label grooves: the pour is busy, and the parts' placement is on the assembly drawing.
LABEL_STROKES: list = []


def fix_holes() -> list[tuple[float, float]]:
    i = HOLE_IN
    return [(i, i), (BOARD_W - i, i), (i, BOARD_H - i), (BOARD_W - i, BOARD_H - i)]


def keep_zones():
    """Copper-free discs round the fixing holes (the inserts and screw heads never touch copper)."""
    return unary_union([Point(*h).buffer(KEEP_R + 0.1, quad_segs=32) for h in fix_holes()])


def track_shapes(net: str):
    return unary_union([LineString(pts).buffer(w / 2, quad_segs=16) for w, pts in TRACKS.get(net, [])])


def nets_copper() -> dict:
    """Every net's pads + tracks, before the pour. Unused pads are nets of their own."""
    by_net: dict[str, list] = {}
    for p in pads():
        by_net.setdefault(p.net, []).append(p.shape())
    return {net: unary_union(shapes + [track_shapes(net)]) for net, shapes in by_net.items()}


def board_outline() -> Polygon:
    return box(0, 0, BOARD_W, BOARD_H)


def mirror(g):
    """Component view <-> CNC view of one board (copper face up). Its own inverse."""
    return affinity.scale(g, xfact=-1, yfact=1, origin=(BOARD_W / 2, 0))


def label_paths_cnc() -> list[list[tuple[float, float]]]:
    return [list(s) for s in LABEL_STROKES]


def thermals(nets: dict, raw) -> tuple[list, list]:
    """Thermal reliefs for the GND pads: (cutter centre lines, component view; [(pad ref, spoke count)]).
    The cutter runs round each GND pad half a cutter out, broken where a spoke crosses, and never
    within a cutter radius of any other pad or of signal copper."""
    pad_list = pads()
    signal = unary_union([g for n, g in nets.items() if n != "GND"])
    lines, report = [], []
    for p in pad_list:
        if p.net != "GND":
            continue
        shape = p.shape()
        others = unary_union([q.shape() for q in pad_list if q is not p])
        avoid = unary_union([others.buffer(R + 0.02, quad_segs=16), signal.buffer(R + 0.02, quad_segs=16)])
        cx, cy = p.cxy
        reach = max(p.w, p.h) / 2 + EM_D + 0.8
        good = []
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            spoke = LineString([(cx, cy), (cx + dx * reach, cy + dy * reach)]).buffer(SPOKE_W / 2, cap_style=2)
            outside = spoke.difference(shape)
            if outside.area > 0 and raw.intersection(outside).area > 0.98 * outside.area:
                good.append(((dx, dy), spoke))
        # prefer an opposite pair along the pad's long axis, then any pair, then one
        long_y = p.h >= p.w
        good.sort(key=lambda t: (t[0][1] == 0) if long_y else (t[0][0] == 0))
        pick = good[:1]
        for d, sp in good[1:]:
            if len(pick) < SPOKES and (d[0] == -pick[0][0][0] and d[1] == -pick[0][0][1]):
                pick.append((d, sp))
        for d, sp in good[1:]:
            if len(pick) < SPOKES and (d, sp) not in pick:
                pick.append((d, sp))
        report.append((p.ref, len(pick)))
        if not pick:
            continue                      # no room for a spoke: left joined to the pour
        ring = shape.buffer(R, quad_segs=16).exterior
        cut = ring.difference(unary_union([avoid] + [sp.buffer(R, quad_segs=16) for _, sp in pick]))
        for part in ([cut] if cut.geom_type == "LineString" else getattr(cut, "geoms", [])):
            if part.length > 0.05:
                lines.append(list(part.coords))
    return lines, report


def raw_pour(nets: dict):
    """Everything that isn't signal copper or within CLEAR of it, less the label and the fixing
    holes' keep-out: the pour before any thermal reliefs or clearing."""
    keepout = unary_union([g.buffer(CLEAR, quad_segs=16) for n, g in nets.items() if n != "GND"])
    raw = board_outline().difference(keepout).difference(keep_zones())
    if LABEL_STROKES:
        raw = raw.difference(mirror(unary_union([LineString(s).buffer(R, quad_segs=8) for s in label_paths_cnc()])))
    return raw


def design() -> tuple[dict, list, list]:
    """(final copper per net in the component view, regions that get pocketed out (thin pour and the
    fixing holes' keep-out), the GND pads' thermal-relief cutter lines)."""
    nets = nets_copper()
    raw = raw_pour(nets)
    therm, _ = thermals(nets, raw)
    if therm:
        raw = raw.difference(unary_union([LineString(t).buffer(R, quad_segs=16) for t in therm]))
    opened = raw.buffer(-SLIVER / 2, quad_segs=16).buffer(SLIVER / 2, quad_segs=16).intersection(raw)
    protect = unary_union([p.shape() for p in pads() if p.net == "GND"]).buffer(R + 0.02, quad_segs=16)
    slivers = [g for g in components(raw.difference(opened).difference(protect)) if g.area > 0.02]
    pour = raw.difference(unary_union(slivers)) if slivers else raw
    gnd = unary_union([pour, nets["GND"]])
    gnd_pads = [p.shape() for p in pads() if p.net == "GND"]
    nets["GND"] = unary_union([g for g in components(gnd) if any(g.intersects(s) for s in gnd_pads)])
    # pour pieces touching no GND pad would float: clear them out too
    floating = [g for g in components(gnd) if not any(g.intersects(s) for s in gnd_pads) and g.area > 0.02]
    clear = slivers + floating + [keep_zones().intersection(board_outline().buffer(R))]
    return nets, clear, therm


def copper() -> dict:
    return design()[0]


# ------------------------------------------------------------------ toolpaths (CNC frame of one board)
def ring_coords(g) -> list[list[tuple[float, float]]]:
    out = []
    for p in components(g):
        out.append(list(p.exterior.coords))
        out += [list(r.coords) for r in p.interiors]
    return out


def pocket_loops(region, keep) -> list[list[tuple[float, float]]]:
    """Cutter centre loops that clear `region` without touching `keep` (both component view): rings
    POCKET_STEP apart, from the outside in."""
    allowed = board_outline().buffer(R + 0.3).difference(keep.buffer(R + 0.02, quad_segs=16))
    t = allowed.intersection(region.buffer(R - 0.02, quad_segs=16))
    loops = []
    while not t.is_empty and t.area > 1e-4:
        loops += ring_coords(t)
        t = t.buffer(-POCKET_STEP, quad_segs=16)
    return loops


def isolation_loops() -> list[list[tuple[float, float]]]:
    """One pass 0.5 out round every piece of signal copper (each net, each unused pad), the GND pads'
    thermal reliefs, and pocket passes clearing thin pour and the fixing holes' keep-out; CNC view."""
    nets, clear, therm = design()
    loops = []
    for net, g in nets_copper().items():
        if net == "GND":
            continue
        for piece in components(g):
            loops += ring_coords(mirror(piece.buffer(R, quad_segs=16)).simplify(0.003))
    loops += [list(mirror(LineString(t)).simplify(0.003).coords) for t in therm]
    if clear:
        keep = unary_union(list(nets.values()))
        for l in pocket_loops(unary_union(clear), keep):
            loops.append(list(mirror(LineString(l)).simplify(0.003).coords))
    return loops


def drill_list() -> list[tuple[float, float, float]]:
    """(x, y, diameter) in the CNC view of one board."""
    out = [(BOARD_W - p.x, p.y, p.hole) for p in pads()]
    out += [(BOARD_W - x, y, FIX_HOLE_D) for x, y in fix_holes()]
    return out


def panel_offsets() -> list[tuple[str, float, float]]:
    out = []
    for r in range(PANEL_ROWS):
        for c in range(PANEL_COLS):
            out.append((chr(ord("A") + r * PANEL_COLS + c), c * (BOARD_W + PANEL_GAP), r * (BOARD_H + PANEL_GAP)))
    return out


def panel_size() -> tuple[float, float]:
    return (PANEL_COLS * BOARD_W + (PANEL_COLS - 1) * PANEL_GAP,
            PANEL_ROWS * BOARD_H + (PANEL_ROWS - 1) * PANEL_GAP)


def components(g) -> list[Polygon]:
    """The polygons in any shapely result (Polygon, MultiPolygon or a mixed collection)."""
    if g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    if not hasattr(g, "geoms"):
        return []                      # lines and points left by an intersection
    return [p for part in g.geoms for p in components(part)]


def join_by_jumpers(groups: list[set]) -> list[set]:
    """Merge groups (sets of pad refs) that a wire link joins."""
    groups = [set(g) for g in groups]
    for a, b in JUMPERS:
        ga = next((g for g in groups if a in g), None)
        gb = next((g for g in groups if b in g), None)
        if ga is not None and gb is not None and ga is not gb:
            ga |= gb
            groups.remove(gb)
    return groups


# ------------------------------------------------------------------ G-code
def f(v: float) -> str:
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


TOOL = f"{EM_D:g}MM FLAT 2-FLUTE CARBIDE END MILL"
TITLE = "PHOTOGRAMMETRY RIG CONTROLLER PCB"


class G:
    def __init__(self, title: str, notes: list[str], spindle: bool = True, tool: str = TOOL, rpm: int = RPM):
        def c(t: str) -> str:            # no brackets inside a comment: LinuxCNC rejects nested ones
            return "(" + t.replace("(", "[").replace(")", "]") + ")"
        self.lines = ["%", c(title), c(f"TOOL: {tool}")] + [c(n) for n in notes] + [
            "(ZERO: X0 Y0 = PANEL BOTTOM-LEFT CORNER, Z0 = TOP OF THE COPPER)",
            "G21 G90 G17 G40 G94 G54",
            f"G00 Z{f(Z_CLEAR)}"]
        if spindle:
            self.lines += [f"S{rpm} M03", "G04 P3"]
        self.x = self.y = None
        self.z = Z_CLEAR

    def rapid_to(self, x: float, y: float, hop: float = Z_SAFE) -> None:
        """Up to `hop` (Z_HOP for a short move over the flat taped sheet, else Z_SAFE), then across."""
        if self.x is not None and math.dist((self.x, self.y), (x, y)) > HOP_MAX:
            hop = Z_SAFE
        if self.z < hop:
            self.lines.append(f"G00 Z{f(hop)}")
            self.z = hop
        self.lines.append(f"G00 X{f(x)} Y{f(y)}")
        self.x, self.y = x, y

    def plunge(self, z: float, feed: float) -> None:
        if z < 0 < self.z and self.z > Z_APPROACH:
            self.lines.append(f"G00 Z{f(Z_APPROACH)}")     # rapid to just above the copper, then feed
        self.lines.append(f"G01 Z{f(z)} F{f(feed)}")
        self.z = z

    def lift(self, z: float = Z_SAFE) -> None:
        self.lines.append(f"G00 Z{f(z)}")
        self.z = z

    def line_to(self, x: float, y: float, feed: float | None = None) -> None:
        self.lines.append(f"G01 X{f(x)} Y{f(y)}" + (f" F{f(feed)}" if feed else ""))
        self.x, self.y = x, y

    def end(self) -> str:
        self.lines += [f"G00 Z{f(Z_CLEAR)}", "M05", "G00 X0 Y0", "M30", "%"]
        return "\n".join(self.lines) + "\n"


def order_paths(paths, start=(0.0, 0.0)):
    """Nearest-neighbour order. Closed loops start at their vertex nearest the last point; open paths
    run from whichever end is nearer."""
    todo = [list(p) for p in paths]
    out, cur = [], start
    while todo:
        def cost(p):
            if p[0] == p[-1]:
                return min(math.dist(cur, q) for q in p[::max(1, len(p) // 24)])
            return min(math.dist(cur, p[0]), math.dist(cur, p[-1]))
        p = todo.pop(min(range(len(todo)), key=lambda i: cost(todo[i])))
        if p[0] == p[-1]:
            ring = p[:-1]
            k = min(range(len(ring)), key=lambda i: math.dist(cur, ring[i]))
            p = ring[k:] + ring[:k] + [ring[k]]
        elif math.dist(cur, p[-1]) < math.dist(cur, p[0]):
            p = p[::-1]
        out.append(p)
        cur = p[-1]
    return out


def cut_paths(g: G, paths, depth: float, feed: float, plunge: float) -> None:
    for path in order_paths(paths, (g.x or 0.0, g.y or 0.0)):
        g.rapid_to(*path[0], hop=Z_HOP)
        g.plunge(-depth, plunge)
        first = True
        for x, y in path[1:]:
            g.line_to(x, y, feed if first else None)
            first = False
        g.lift(Z_HOP)


def isolation_moves(g: G) -> None:
    loops, label = isolation_loops(), label_paths_cnc()
    for name, ox, oy in panel_offsets():
        g.lines.append(f"(BOARD {name}: ISOLATION, Z-{f(ISO_DEPTH)})")
        cut_paths(g, [[(x + ox, y + oy) for x, y in l] for l in loops + label], ISO_DEPTH, ISO_FEED, ISO_PLUNGE)
    g.lift()


def helix(g: G, x: float, y: float, hole_d: float) -> None:
    """Helical bore: G02 full circles stepping down, then a flat circle at depth."""
    r = (hole_d - EM_D) / 2
    g.rapid_to(x + r, y)
    g.plunge(0.2, EM_PLUNGE * 2)
    z, step = 0.2, 0.3
    while z > -EM_DEPTH:
        z = max(z - step, -EM_DEPTH)
        g.lines.append(f"G02 X{f(x + r)} Y{f(y)} Z{f(z)} I{f(-r)} J0 F{f(EM_HELIX_FEED)}")
    g.lines.append(f"G02 X{f(x + r)} Y{f(y)} I{f(-r)} J0")
    g.lines.append(f"G01 X{f(x)} Y{f(y)}")
    g.z = z
    g.lift()


def board_holes(ox: float, oy: float, g: G, keep) -> list[tuple[float, float, float]]:
    """One board's holes that `keep(d)` picks, nearest-neighbour from where the tool is."""
    holes = [(x + ox, y + oy, d) for x, y, d in drill_list() if keep(d)]
    cur = (g.x if g.x is not None else ox, g.y if g.y is not None else oy)
    out = []
    while holes:
        i = min(range(len(holes)), key=lambda k: math.dist(cur, holes[k][:2]))
        out.append(holes.pop(i))
        cur = out[-1][:2]
    return out


def hole_moves(g: G) -> None:
    """End mill: pecks every 1.0 hole straight down; bores the bigger ones helically."""
    for name, ox, oy in panel_offsets():
        g.lines.append(f"(BOARD {name}: HOLES)")
        for x, y, d in board_holes(ox, oy, g, lambda d: True):
            if d > DR_D + 0.05:
                helix(g, x, y, d)
                continue
            g.rapid_to(x, y, hop=Z_HOP)
            g.lines.append(f"G00 Z{f(Z_APPROACH)}")
            depth = 0.0
            while depth > -DR_DEPTH:
                if depth < 0:
                    g.lines.append(f"G00 Z{f(depth + 0.2)}")    # back down to just above the last peck
                depth = max(depth - DR_PECK, -DR_DEPTH)
                g.lines.append(f"G01 Z{f(depth)} F{f(DR_FEED)}")
                g.lines.append(f"G00 Z{f(Z_APPROACH)}")
            g.z = Z_APPROACH
    g.lift()


def outline_loop(ox: float, oy: float) -> list[tuple[float, float]]:
    """The cutter's centre round one board: outside the edge by its radius, corners stay square."""
    p = box(ox, oy, ox + BOARD_W, oy + BOARD_H).buffer(CUT_R, quad_segs=4)
    pts = list(p.exterior.coords)[:-1]
    if p.exterior.is_ccw:                 # clockwise round the outside (a climb cut with M03)
        pts = pts[::-1]
    k = min(range(len(pts)), key=lambda i: math.dist(pts[i], (ox + BOARD_W / 2, oy - CUT_R)))
    pts = pts[k:] + pts[:k]
    return pts + [pts[0]]


def outline_moves(g: G) -> None:
    for name, ox, oy in panel_offsets():
        g.lines.append(f"(BOARD {name}: CUT OUT)")
        loop = outline_loop(ox, oy)
        g.rapid_to(*loop[0])
        g.plunge(0.2, CUT_PLUNGE * 4)
        z = 0.0
        while z > -EM_DEPTH:
            z = max(z - CUT_STEPDOWN, -EM_DEPTH)
            g.plunge(z, CUT_PLUNGE)
            first = True
            for x, y in loop[1:]:
                g.line_to(x, y, CUT_FEED if first else None)
                first = False
        g.lift()


N_BOARDS = PANEL_COLS * PANEL_ROWS
NOTE_ISO = f"ISOLATION: ONE PASS ROUND EVERY COPPER AREA, Z-{f(ISO_DEPTH)}, F{ISO_FEED}"
NOTE_HOLES = (f"1.0 HOLES PECKED TO Z-{f(DR_DEPTH)} IN {f(DR_PECK)} STEPS AT F{DR_FEED}; "
              f"1.4 AND {f(FIX_HOLE_D)} HOLES BORED HELICALLY")
NOTE_CUT = (f"CUT-OUT: OUTSIDE EACH {f(BOARD_W)} X {f(BOARD_H)} BOARD, {f(CUT_STEPDOWN)} PER PASS TO "
            f"Z-{f(EM_DEPTH)}, F{CUT_FEED}, NO TABS")
SAME_TOOL = "SAME END MILL AS FILE 1: NO TOOL CHANGE. RE-TOUCH Z0 ONLY IF THE TOOL WAS DISTURBED"


def gcode_isolation() -> str:
    g = G(f"{TITLE} - 1 ISOLATION, {N_BOARDS} BOARDS", [NOTE_ISO, "TOUCH OFF Z ON THE COPPER"])
    isolation_moves(g)
    return g.end()


def gcode_holes() -> str:
    g = G(f"{TITLE} - 2 HOLES, {N_BOARDS} BOARDS", [NOTE_HOLES, SAME_TOOL])
    hole_moves(g)
    return g.end()


def gcode_outline() -> str:
    g = G(f"{TITLE} - 3 CUT OUT, {N_BOARDS} BOARDS", [NOTE_CUT, SAME_TOOL])
    outline_moves(g)
    return g.end()


JOB = ("cam/1_isolation_1mm.nc", "cam/2_holes_1mm.nc", "cam/3_outline_1mm.nc")


def gcode_job() -> dict[str, str]:
    """The job, one file per stage, in the order they run."""
    return dict(zip(JOB, (gcode_isolation(), gcode_holes(), gcode_outline())))


def gcode_all() -> str:
    """The job files back to back: what the checks re-read."""
    return "".join(gcode_job().values())


def gcode_frame() -> str:
    w, h = panel_size()
    m = CUT_D
    g = G(f"{TITLE} - 0 AIR FRAME (SPINDLE OFF)", [
        f"TRACES THE AREA THE JOB CUTS ({f(w + 2 * m)} X {f(h + 2 * m)}) 5MM ABOVE THE SHEET",
        "CHECK IT STAYS ON THE COPPER CLAD AND CLEAR OF THE TAPE EDGES"], spindle=False)
    g.rapid_to(-m, -m)
    g.lines.append("G00 Z5")
    g.z = 5
    for x, y in ((w + m, -m), (w + m, h + m), (-m, h + m), (-m, -m)):
        g.line_to(x, y, 2000)
    return g.end()


# ------------------------------------------------------------------ checks: simulate the G-code
MOVE = re.compile(r"([GXYZIJF])(-?\d+(?:\.\d+)?)")


def simulate(text: str, width: float, zmax: float = 0.0, zmin: float = -99.0):
    """Area cut by moves with the tool tip between zmin and zmax (below 0 = cutting), lines and arcs."""
    x = y = 0.0
    z = Z_CLEAR
    mode = 0
    paths = []
    cur: list[tuple[float, float]] = []

    def cutting(zz):
        return zmin <= zz < zmax

    for raw in text.splitlines():
        line = raw.split("(")[0].strip()
        if not line or line == "%":
            continue
        words = {}
        for k, v in MOVE.findall(line):
            if k == "G" and v in ("0", "00", "1", "01", "2", "02", "3", "03"):
                mode = int(v)
            elif k != "G":
                words[k] = float(v)
        nx, ny, nz = words.get("X", x), words.get("Y", y), words.get("Z", z)
        if mode in (2, 3) and ("I" in words or "J" in words):
            cx, cy = x + words.get("I", 0), y + words.get("J", 0)
            r = math.hypot(x - cx, y - cy)
            a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
            if mode == 2:
                while a1 >= a0:
                    a1 -= 2 * math.pi
            else:
                while a1 <= a0:
                    a1 += 2 * math.pi
            n = max(8, int(abs(a1 - a0) / (math.pi / 32)))
            pts = [(cx + r * math.cos(a0 + (a1 - a0) * t / n), cy + r * math.sin(a0 + (a1 - a0) * t / n),
                    z + (nz - z) * t / n) for t in range(1, n + 1)]
        else:
            pts = [(nx, ny, nz)]
        for px, py, pz in pts:
            if cutting(pz) and cutting(z) and mode != 0:
                if not cur:
                    cur = [(x, y)]
                cur.append((px, py))
            else:
                if len(cur) > 1:
                    paths.append(cur)
                cur = []
                if cutting(pz) and mode != 0:          # plunge: a hole as big as the tool
                    paths.append([(px, py)])
            x, y, z = px, py, pz
    if len(cur) > 1:
        paths.append(cur)
    geoms = [LineString(p).buffer(width / 2, quad_segs=8) if len(p) > 1 else Point(p[0]).buffer(width / 2, quad_segs=8)
             for p in paths]
    return unary_union(geoms)


def checks(cu: dict, job: str, width: float = EM_D) -> tuple[list[str], list[str]]:
    """Design rules on the drawn copper, then the copper the G-code actually leaves on board A.
    Failures about nets start with "nets:" (the 0.95 / 1.05 cutter runs check only those)."""
    out, fails = [], []

    def check(ok: bool, text: str, nets_rule: bool = False) -> None:
        out.append(f"- {'PASS' if ok else '**FAIL**'}: {text}")
        if not ok:
            fails.append(("nets: " if nets_rule else "") + text)

    pad_list = pads()
    raw = nets_copper()
    names = sorted(raw)
    worst = min((raw[a].distance(raw[b]), a, b) for i, a in enumerate(names) for b in names[i + 1:] if "GND" not in (a, b))
    check(worst[0] >= CLEAR - 0.005, f"drawn clearance between signal nets and unused pads {worst[0]:.3f}mm "
                                     f"(min {CLEAR}; closest {worst[1]} / {worst[2]})")
    gnd_gap = min(raw["GND"].distance(g) for n, g in raw.items() if n != "GND")
    check(gnd_gap >= CLEAR - 0.005, f"GND pads {gnd_gap:.3f}mm from any other net (min {CLEAR})")
    all_cu = unary_union(list(cu.values()))
    keep = min(Point(*h).distance(all_cu) for h in fix_holes()) - FIX_HOLE_D / 2
    check(keep >= HOLE_KEEP - 0.005, f"no copper within {keep:.2f}mm of a fixing hole's edge (min {HOLE_KEEP}: "
                                     f"the inserts and screw heads never touch copper)")
    inside = all(board_outline().buffer(-0.5).contains(g) for n, g in raw.items() if n != "GND")
    check(inside, "signal copper at least 0.5mm in from the board edge")
    ring = min(p.ring() for p in pad_list)
    check(ring >= 0.24, f"smallest annular ring {ring:.2f}mm")
    gnd_parts = components(cu["GND"])
    gnd_groups = join_by_jumpers([{p.ref.split()[0] for p in pad_list if p.net == "GND" and g.intersects(p.shape())}
                                  for g in gnd_parts])
    used = sorted({a.split(".")[0] for a, _ in JUMPERS if pad(a).net == "GND"})
    links = f", joined by {', '.join(used)}" if len(gnd_parts) > 1 and used else ""
    check(len(gnd_groups) == 1, f"GND pour is {len(gnd_parts)} piece(s){links}, reaching all "
                                f"{sum(p.net == 'GND' for p in pad_list)} GND pads", True)

    ox, oy = panel_offsets()[0][1:]
    board_a = box(ox, oy, ox + BOARD_W, oy + BOARD_H)
    iso_part = job.split("(BOARD A: HOLES")[0]
    iso = simulate(iso_part, width, zmin=-ISO_DEPTH - 0.01)
    before_cut, cut_part = job.split("(BOARD A: CUT OUT)", 1) if "(BOARD A: CUT OUT)" in job else (job, "")
    holes = unary_union([simulate(before_cut, width, zmax=-ISO_DEPTH - 0.01),
                         simulate("(BOARD A: CUT OUT)" + cut_part, width * CUT_D / EM_D, zmax=-ISO_DEPTH - 0.01)])
    left = mirror(board_a.difference(iso).difference(holes))
    pieces = components(left)
    piece_nets: dict[int, set] = {}
    for p in pad_list:
        hit = [i for i, g in enumerate(pieces) if g.intersects(p.shape().buffer(-0.05))]
        for i in hit:
            piece_nets.setdefault(i, set()).add(p.net)
        if len(hit) != 1:
            check(False, f"{p.ref}: its pad is in {len(hit)} copper pieces after milling", True)
    shorts = [nets for nets in piece_nets.values() if len(nets) > 1]
    check(not shorts, "milled copper: no piece joins two nets" + (f" (shorts: {shorts})" if shorts else ""), True)
    piece_refs: dict[int, set] = {}
    for p in pad_list:
        for i, g in enumerate(pieces):
            if g.intersects(p.shape().buffer(-0.05)):
                piece_refs.setdefault(i, set()).add(p.ref.split()[0])
    net_of = {p.ref.split()[0]: p.net for p in pad_list}
    joined = join_by_jumpers(list(piece_refs.values()))
    for net in sorted({p.net for p in pad_list if not p.net.startswith("nc:")}):
        n = sum(1 for refs in joined if any(net_of[r] == net for r in refs))
        linked = sum(1 for refs in piece_refs.values() if any(net_of[r] == net for r in refs)) > 1
        check(n == 1, f"milled copper: {net} is {('one piece' + (' with a wire link' if linked else '')) if n == 1 else f'{n} pieces'} "
                      f"({sum(p.net == net for p in pad_list)} pads)", True)
    floating = [round(g.area, 2) for i, g in enumerate(pieces) if i not in piece_nets and g.area > 0.05]
    check(not floating, f"milled copper: {len(floating)} floating scraps over 0.05mm2 {floating if floating else ''}", True)
    if abs(width - EM_D) < 1e-9:
        undrilled = mirror(board_a.difference(iso))
        op = undrilled.buffer(-(MIN_CU - 0.02) / 2, quad_segs=16).buffer((MIN_CU - 0.02) / 2, quad_segs=16)
        thin = [g for g in components(undrilled.difference(op)) if g.area > 0.05]
        where = ", ".join(f"{g.area:.2f}mm2 at ({g.representative_point().x:.1f}, {g.representative_point().y:.1f})"
                          for g in sorted(thin, key=lambda g: -g.area)[:6])
        check(not thin, f"milled copper: nothing narrower than {MIN_CU:g}mm ({len(thin)} thin bits over 0.05mm2"
                        + (f": {where}" if thin else "") + "; component view, before drilling)")
        _, therm_rep = thermals(raw, raw_pour(raw))
        few = [f"{r} {n}" for r, n in therm_rep if n < 1]
        check(not few, f"every GND pad has a thermal relief with at least one {SPOKE_W:g}mm spoke "
                       f"({len(therm_rep)} pads, {sum(n for _, n in therm_rep)} spokes)" + (f": none on {few}" if few else ""))
        milled_keep = min(Point(*h).distance(left) for h in fix_holes()) - FIX_HOLE_D / 2
        check(milled_keep >= HOLE_KEEP - 0.02, f"milled copper: nearest copper {milled_keep:.2f}mm from a fixing "
                                               f"hole's edge (min {HOLE_KEEP})")
    nicked = mirror(iso).intersection(unary_union([g.buffer(-0.02) for n, g in raw.items()])).area
    check(nicked < 0.01, f"the isolation pass never cuts drawn pads or tracks ({nicked:.4f}mm2 overlap)")
    keep_ring = min(left.intersection(p.shape()).area / (p.shape().area - math.pi * (p.hole / 2) ** 2) for p in pad_list)
    check(keep_ring > 0.97, f"every pad keeps {keep_ring:.0%} or more of its copper after drilling")
    drilled = mirror(holes.intersection(board_a.buffer(-0.01)))
    bad = []
    for p in pad_list:
        hole = drilled.intersection(Point(*p.xy).buffer(p.hole / 2 + 0.3))
        dia = 2 * math.sqrt(hole.area / math.pi) if not hole.is_empty else 0
        if abs(dia - p.hole) > 0.06:
            bad.append(f"{p.ref} {dia:.2f}")
    check(not bad, f"every part hole cut to size ({len(pad_list)} holes)" + (f": {bad}" if bad else ""))
    fixes = [2 * math.sqrt(drilled.intersection(Point(*h).buffer(FIX_HOLE_D)).area / math.pi) for h in fix_holes()]
    check(all(abs(d - FIX_HOLE_D) < 0.06 for d in fixes), f"fixing holes cut at {', '.join(f'{d:.2f}' for d in fixes)} "
                                                          f"(want {FIX_HOLE_D}), centres {HOLE_IN} in from both edges")
    slot = holes.intersection(box(ox - 3, oy - 3, ox + BOARD_W + 3, oy + BOARD_H + 3))
    outer = [g for g in components(slot) if g.interiors]
    if outer:
        inner = Polygon(max(outer, key=lambda g: g.area).interiors[0]).bounds
        check(abs(inner[2] - inner[0] - BOARD_W) < 0.05 and abs(inner[3] - inner[1] - BOARD_H) < 0.05,
              f"board A cuts out at {inner[2] - inner[0]:.2f} x {inner[3] - inner[1]:.2f} (want {BOARD_W:g} x {BOARD_H:g})")
    else:
        check(False, "board A's cut-out isn't a closed loop")
    check(len(re.findall(r"\(BOARD [A-Z]: CUT OUT\)", job)) == N_BOARDS, f"{N_BOARDS} boards in the job")
    return out, fails


# ------------------------------------------------------------------ drawings
def svg_path(g, **attrs) -> str:
    d = []
    for p in components(g):
        for ring in [p.exterior] + list(p.interiors):
            d.append("M" + " L".join(f"{x:.3f},{-y:.3f}" for x, y in ring.coords) + " Z")
    a = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return f'<path d="{" ".join(d)}" fill-rule="evenodd" {a}/>'


# Bodies seen from the component side (x0, y0, x1, y1, label, colour), component view mm
def bodies() -> list[tuple]:
    out = [(xe(1) - 4.34, Y_J2 - 1.25, xe(19) + 4.34, Y_J3 + 1.25,
            "ESP32-DevKitC-32U: USB at the right edge, J3 (GND, IO23 ...) at the top", "#3a6ea5")]
    for drv, name in (("UY", "YAW"), ("UP", "PITCH")):
        top = Y_TOP[drv]
        out.append((X_POWER - 1.27, top - 7 * P - 1.27, X_LOGIC + 1.27, top + 1.27,
                    f"{name} TMC2209 (EN bottom right)", "#7a3fa0"))
    out.append((85.0, 5.0, 87.0, 21.3, "Mini560 (stands up)", "#a35a00"))
    return out


PART_LABELS = {"R1": "R1 1k", "R2": "R2 10k", "R3": "R3 10k", "R4": "R4 1k", "C1": "C1 100µF, + left", "C2": "C2 100µF, + left",
               "C3": "C3 0.1µF", "C4": "C4 0.1µF", "J1": "J1 12V IN", "J4": "J4 HOME: GND IO19 5V",
               "J5": "J5 E-STOP", "J6": "J6 LED + −", "MY": "MY yaw motor", "MP": "MP pitch motor",
               "W1": "W1", "W2": "W2", "W3": "W3", "M": "Mini560 (IN wires)"}
# label (x, y, angle) where the default (centred above the part) would collide
LABEL_AT = {"MY": (3.0, 49.0, -90), "MP": (3.0, 19.0, -90), "C3": (16.1, 49.6, 0), "C4": (16.1, 19.6, 0),
            "M": (83.0, 13.0, -90)}


def board_svg(cu: dict, component_side: bool, loops=None) -> str:
    pad_list = pads()
    m = 4
    parts = []
    if component_side:
        title = "Component side: parts go in here (copper faint, seen through the board)"
        tf = lambda g: g  # noqa: E731
    else:
        title = "Copper side, as milled (mirror image); blue = the 1mm cutter's centre line"
        tf = mirror
    parts.append(svg_path(board_outline(), fill="#2f5d3a" if not component_side else "#d9c99a", stroke="#222", stroke_width=0.2))
    for net, g in cu.items():
        parts.append(svg_path(tf(g), fill="#c8803a", opacity=0.35 if component_side else 1))
    if loops and not component_side:
        for l in loops:
            parts.append('<polyline points="' + " ".join(f"{x:.3f},{-y:.3f}" for x, y in l)
                         + '" fill="none" stroke="#0af" stroke-width="0.08"/>')
    for p in pad_list:
        x = p.x if component_side else BOARD_W - p.x
        parts.append(f'<circle cx="{x:.3f}" cy="{-p.y:.3f}" r="{p.hole / 2}" fill="#111"/>')
    for hx, hy in fix_holes():
        x = hx if component_side else BOARD_W - hx
        parts.append(f'<circle cx="{x:.3f}" cy="{-hy:.3f}" r="{FIX_HOLE_D / 2}" fill="#fff" stroke="#222" stroke-width="0.15"/>')
    if component_side:
        for x0, y0, x1, y1, label, col in bodies():
            parts.append(f'<rect x="{x0:.2f}" y="{-y1:.2f}" width="{x1 - x0:.2f}" height="{y1 - y0:.2f}" fill="{col}" '
                         f'fill-opacity="0.08" stroke="{col}" stroke-width="0.25" stroke-dasharray="1 0.6"/>')
            if "Mini560" in label:
                continue
            if "TMC2209" in label:           # up the channel between the driver's rows
                tx, ty = X_YEN + 0.55, (y0 + y1) / 2
                parts.append(f'<text x="{tx:.2f}" y="{-ty:.2f}" font-size="1.5" text-anchor="middle" fill="{col}" '
                             f'transform="rotate(-90 {tx:.2f} {-ty:.2f})">{label}</text>')
                continue
            parts.append(f'<text x="{(x0 + x1) / 2:.2f}" y="{-(y0 + y1) / 2:.2f}" font-size="1.6" text-anchor="middle" '
                         f'fill="{col}">{label}</text>')
        groups: dict[str, list] = {}
        for p in pad_list:
            g = p.ref.split(".")[0]
            if g in PART_LABELS:
                groups.setdefault(g, []).append(p)
        for g, ps in groups.items():
            xs, ys = [p.x for p in ps], [p.y for p in ps]
            x0, x1, y0, y1 = min(xs) - 1.4, max(xs) + 1.4, min(ys) - 1.4, max(ys) + 1.4
            col = "#a33" if not g.startswith("W") else "#06a"
            parts.append(f'<rect x="{x0:.2f}" y="{-y1:.2f}" width="{x1 - x0:.2f}" height="{y1 - y0:.2f}" rx="0.6" '
                         f'fill="none" stroke="{col}" stroke-width="0.22"/>')
            if g.startswith("W"):
                (ax, ay), (bx, by) = ps[0].xy, ps[1].xy
                parts.append(f'<line x1="{ax:.2f}" y1="{-ay:.2f}" x2="{bx:.2f}" y2="{-by:.2f}" stroke="#06a" stroke-width="0.5"/>')
            tx, ty, ang = (x0 + x1) / 2, y1 + 0.5, 0
            if g in LABEL_AT:
                tx, ty, ang = LABEL_AT[g]
            parts.append(f'<text x="{tx:.2f}" y="{-ty:.2f}" font-size="1.4" text-anchor="middle" fill="{col}" '
                         f'transform="rotate({ang} {tx:.2f} {-ty:.2f})">{PART_LABELS[g]}</text>')
        for p in pad_list:
            if p.ref.split(".")[0] in ("UY", "UP"):
                pin = p.ref.split(".")[1].rstrip("ab").replace("PDN_UART", "UART")
                tx = p.x + (2.0 if p.x > (X_LOGIC + X_POWER) / 2 else -2.0)
                anchor = "start" if p.x > (X_LOGIC + X_POWER) / 2 else "end"
                parts.append(f'<text x="{tx:.2f}" y="{-p.y + 0.45:.2f}" font-size="1.1" text-anchor="{anchor}" fill="#222">{pin}</text>')
        for name, i in (("J3.1 GND", 1), ("J2.1 3V3", 1)):
            y = Y_J3 if name.startswith("J3") else Y_J2
            parts.append(f'<text x="{xe(i):.2f}" y="{-y - (2.2 if name.startswith("J3") else -3.0):.2f}" font-size="1.1" '
                         f'text-anchor="middle" fill="#3a6ea5">{name}</text>')
    w, h = BOARD_W + 2 * m, BOARD_H + 2 * m + 6
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w * 10:.0f}" height="{h * 10:.0f}" '
            f'viewBox="{-m} {-BOARD_H - m - 6} {w} {h}" font-family="sans-serif">'
            f'<rect x="{-m}" y="{-BOARD_H - m - 6}" width="{w}" height="{h}" fill="#fff"/>'
            f'<text x="0" y="{-BOARD_H - 2.5}" font-size="2.2">{title}</text>' + "".join(parts) + "</svg>\n")


def panel_svg(cu: dict) -> str:
    w, h = panel_size()
    m = 6
    cnc_cu = mirror(unary_union(list(cu.values())))
    parts = []
    for name, ox, oy in panel_offsets():
        parts.append(svg_path(affinity.translate(board_outline(), ox, oy), fill="#2f5d3a"))
        parts.append(svg_path(affinity.translate(cnc_cu, ox, oy), fill="#c8803a"))
        for x, y, d in drill_list():
            parts.append(f'<circle cx="{x + ox:.2f}" cy="{-(y + oy):.2f}" r="{d / 2}" fill="#111"/>')
        parts.append(f'<text x="{ox + BOARD_W / 2:.1f}" y="{-(oy + 12):.1f}" font-size="9" text-anchor="middle" '
                     f'fill="#fff" fill-opacity="0.6">{name}</text>')
    parts.append(f'<circle cx="0" cy="0" r="1.6" fill="none" stroke="#e00" stroke-width="0.5"/>'
                 f'<text x="2" y="4.5" font-size="3.5" fill="#e00">X0 Y0</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{(w + 2 * m) * 4:.0f}" height="{(h + 2 * m + 8) * 4:.0f}" '
            f'viewBox="{-m} {-h - m} {w + 2 * m} {h + 2 * m + 8}" font-family="sans-serif">'
            f'<rect x="{-m}" y="{-h - m}" width="{w + 2 * m}" height="{h + 2 * m + 8}" fill="#fff"/>'
            + "".join(parts) +
            f'<text x="0" y="{m + 3}" font-size="3.5">Panel as it sits on the PrintNC, copper up: {w:g} x {h:g}mm '
            f'(cut-out reaches {CUT_D:g}mm further all round)</text></svg>\n')


# ------------------------------------------------------------------ Gerber / Excellon (component view = top view)
def gerber(geom, layer: str) -> str:
    def c(v):
        return f"{round(v * 1e6):d}"
    lines = ["%FSLAX46Y46*%", "%MOMM*%", f"G04 Photogrammetry rig controller, {layer}, tools/gen_pcb.py*", "%LPD*%", "G01*"]
    for p in sorted(components(geom), key=lambda q: -q.area):   # containers first: LPC holes must not clear islands
        for i, ring in enumerate([p.exterior] + list(p.interiors)):
            lines.append("%LPD*%" if i == 0 else "%LPC*%")
            pts = list(ring.coords)
            lines += ["G36*", f"X{c(pts[0][0])}Y{c(pts[0][1])}D02*"] + [f"X{c(x)}Y{c(y)}D01*" for x, y in pts[1:]] + ["G37*"]
        lines.append("%LPD*%")
    lines.append("M02*")
    return "\n".join(lines) + "\n"


def gerber_outline() -> str:
    lines = ["%FSLAX46Y46*%", "%MOMM*%", "%ADD10C,0.100*%", "D10*", "G01*", "X0Y0D02*",
             f"X{int(BOARD_W * 1e6)}Y0D01*", f"X{int(BOARD_W * 1e6)}Y{int(BOARD_H * 1e6)}D01*",
             f"X0Y{int(BOARD_H * 1e6)}D01*", "X0Y0D01*", "M02*"]
    return "\n".join(lines) + "\n"


def excellon() -> str:
    holes = [(p.xy, p.hole) for p in pads()] + [(h, FIX_HOLE_D) for h in fix_holes()]
    sizes = sorted({d for _, d in holes})
    lines = ["M48", "METRIC,TZ"] + [f"T{i + 1}C{d:.3f}" for i, d in enumerate(sizes)] + ["%", "G05"]
    for i, d in enumerate(sizes):
        lines.append(f"T{i + 1}")
        lines += [f"X{x:.3f}Y{y:.3f}" for (x, y), dd in holes if dd == d]
    lines.append("M30")
    return "\n".join(lines) + "\n"


def outline_json() -> str:
    """For the CAD holder: board size, holes and the tall parts (component view, mm, origin bottom-left)."""
    data = {
        "_note": "Generated by tools/gen_pcb.py. Component side up, origin = board bottom-left corner, mm. "
                 "Copper (bottom) side sits on the holder's bosses; M3 screws from the top into heat-set inserts.",
        "board": {"w": BOARD_W, "h": BOARD_H, "thickness": THICK},
        "fixing_holes": {"d": FIX_HOLE_D, "screw": "M3", "copper_free_r": round(KEEP_R, 2),
                         "centres": [[x, y] for x, y in fix_holes()]},
        "keep_clear_above": [
            {"name": label.split(":")[0], "x0": round(x0, 2), "y0": round(y0, 2), "x1": round(x1, 2), "y1": round(y1, 2)}
            for x0, y0, x1, y1, label, _ in bodies()],
        "edge_access": {
            "usb": {"edge": "right", "y": round((Y_J2 + Y_J3) / 2, 2), "note": "ESP32 micro-USB plugs in from the right"},
            "power_in": {"edge": "left", "y": round((POS["J1.+12V"][1] + POS["J1.GND"][1]) / 2, 2),
                         "note": "J1 screw terminal, wire entries face the left edge"},
            "motors": {"edge": "left", "yaw_y": round(yk("UY", 4.5), 2), "pitch_y": round(yk("UP", 4.5), 2)},
        },
        "heights_above_board": {"esp32_top": 21, "tmc2209_heatsink_top": 25, "c1_c2": 12.5,
                                "mini560_standing": 22, "note": "rough, for clearance only"},
    }
    return json.dumps(data, indent=2) + "\n"


BOM = [
    ("ESP32", "ESP32-DevKitC-32U (38 pin, 25.4mm rows) + U.FL antenna", 1, "on 2 x 19-way 2.54 female headers"),
    ("UY, UP", "TMC2209 StepStick (BTT V1.3 or equal), with heatsink", 2, "each on 2 x 8-way 2.54 female headers"),
    ("M", "Mini560 5V buck module (from the tree project)", 1, "on a 6-way 90° pin header (pins 1, 2, 5, 6 used); IN by two short wires"),
    ("J1", "2-way 5.08 screw terminal (KF301 / KF2EDG)", 1, "12V in; 3A blade fuse in the lead, off the board"),
    ("MY, MP", "4-way 2.54 pin header (straight)", 2, "motor cables (4-pin XH/Dupont end)"),
    ("J4", "3-way 2.54 pin header", 1, "home sensor: GND, IO19, 5V"),
    ("J5, J6", "2-way 2.54 pin header", 2, "E-stop (IO18, GND); status LED (+, −)"),
    ("C1, C2", "100µF 35V electrolytic, 8mm, 3.5mm pitch", 2, "+ marked on the drawing"),
    ("C3, C4", "0.1µF ceramic, 5.08mm pitch", 2, ""),
    ("R1, R4", "1kΩ 1/4W", 2, "standing"),
    ("R2, R3", "10kΩ 1/4W", 2, "standing"),
    ("W1, W2, W3", "wire link (resistor-lead offcut)", 3, "component side, lying flat; fit before the sockets"),
    ("", "M3 x 8 screw + M3 heat-set insert", 4, "into the printed holder"),
    ("", "LED + 2-way Dupont lead (panel LED)", 1, "the 1k R4 is on the board"),
    ("", "FR4 single-sided 1.2mm, at least 102 x 146", 1, "two boards (one spare)"),
]


def bom_md() -> str:
    lines = ["# Controller PCB: parts", "", "Generated by tools/gen_pcb.py; don't edit.", "",
             "| Ref | Part | Qty | Note |", "|---|---|---|---|"]
    lines += [f"| {r} | {p} | {q} | {n} |" for r, p, q, n in BOM]
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ main
def stats(text: str) -> tuple[float, float]:
    """(cutting length mm, rough minutes) from the G-code."""
    x = y = z = 0.0
    feed, length, minutes = 1000.0, 0.0, 0.0
    for raw in text.splitlines():
        line = raw.split("(")[0]
        w = dict(MOVE.findall(line))
        if "F" in w:
            feed = float(w["F"])
        nx, ny, nz = float(w.get("X", x)), float(w.get("Y", y)), float(w.get("Z", z))
        d = math.dist((x, y, z), (nx, ny, nz))
        if re.search(r"\bG0?[23]\b", line):
            d = max(d, 2 * math.pi * math.hypot(float(w.get("I", 0)), float(w.get("J", 0))))
        if re.search(r"\bG0?0\b", line):
            minutes += d / 5000
        elif d:
            length += d
            minutes += d / feed
        x, y, z = nx, ny, nz
    return length, minutes


def write() -> tuple[list[str], list[str]]:
    cu = copper()
    files = {"cam/0_air_frame.nc": gcode_frame(), **gcode_job()}
    job = "".join(files[n] for n in JOB)
    report, fails = checks(cu, job)
    robust = []
    for wd in (0.95, 1.05):
        _, f2 = checks(cu, job, wd)
        f2 = [x[len("nets: "):] for x in f2 if x.startswith("nets: ")]
        robust.append(f"- {'PASS' if not f2 else '**FAIL**'}: the same G-code with a {wd}mm cutter: "
                      + ("same nets, no shorts, no breaks" if not f2 else "; ".join(f2)))
        fails += f2
    files[f"gerber/{NAME}-B_Cu.gbr"] = gerber(unary_union(list(cu.values())), "bottom copper, seen from the top")
    files[f"gerber/{NAME}-Edge_Cuts.gbr"] = gerber_outline()
    files[f"gerber/{NAME}.drl"] = excellon()
    files["board-component-side.svg"] = board_svg(cu, True)
    files["board-copper-side.svg"] = board_svg(cu, False, isolation_loops() + label_paths_cnc())
    files["panel.svg"] = panel_svg(cu)
    files["outline.json"] = outline_json()
    files["bom.md"] = bom_md()
    times = []
    for name in JOB:
        length, minutes = stats(files[name])
        times.append(f"| {name.split('/')[-1]} | {length / 1000:.1f} m | ~{minutes:.0f} min |")
    length, minutes = stats(job)
    times.append(f"| 1 to 3 together | {length / 1000:.1f} m | ~{minutes:.0f} min, no tool change |")
    pw, ph = panel_size()
    files["checks.md"] = "\n".join([
        "# Controller PCB: checks", "",
        "Generated by tools/gen_pcb.py; don't edit. The first block checks the drawn copper; the rest re-reads "
        "cam/1 to 3 in order, works out the copper and holes they actually leave on board A, and compares that "
        "with the netlist.", "", f"One {EM_D:g}mm flat end mill does it all: isolation one pass, {ISO_DEPTH}mm deep; "
        f"the holes; the cut-out. Wire links W1, W2 and W3 count as joins.", ""]
        + report + robust + ["", f"Panel {pw:g} x {ph:g}mm ({PANEL_COLS} x {PANEL_ROWS} boards, {PANEL_GAP:g}mm apart); "
                             f"the cut-out reaches {CUT_D:g}mm past it all round.", "",
                             "| File | Cutting | Time (feeds only, rough) |", "|---|---|---|"] + times + [""])
    for stale in (OUT / "cam").glob("*.nc"):
        if f"cam/{stale.name}" not in files:
            stale.unlink()
    for name, text in files.items():
        path = OUT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    return report + robust, fails


def main() -> None:
    report, fails = write()
    print("\n".join(report))
    if fails:
        raise SystemExit(f"gen_pcb: {len(fails)} check(s) failed")


if __name__ == "__main__":
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    main()
