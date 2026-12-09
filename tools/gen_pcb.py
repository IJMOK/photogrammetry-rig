"""Milled controller PCB for the photogrammetry rig (7 Dec 2026, CAM reworked 8 Dec): an ESP32-DevKitC-32U,
two TMC2209 StepSticks and a Mini560 5V buck on single-sided 1.6mm FR4, cut on the PrintNC. Adapted from
StairTreeChoir/tools/gen_pcb.py (its v2 rules, after the first tree panel: no copper under 1.0mm, 1.2mm
tracks, no slivers or floating copper, thermal reliefs on GND pads, wire links where single-sided copper
can't get through).

  python tools/gen_pcb.py          (or python -m tools.gen_pcb from the repo root)

writes electronics/pcb/ (one file per tool, in the order they run; re-touch Z0 after every change):
  cam/0_air_frame.nc          spindle off, traces the fixture pocket 5mm up (placement check)
  cam/1_fixture_pocket_2mm.nc 2mm end mill: pocket for the blank in the sacrificial board (faces the seat
                              flat) + 2 dowel holes on the flip axis. Once per fixture; Z0 on the board
  cam/2_isolation_vbit.nc     30deg x 0.2 V-bit: passes round every copper edge
  cam/3_clearing_2mm.nc       2mm end mill: clears the wide rings round pads and unused copper (never a
                              copper edge), then the dowel holes through the blank
  cam/4_drill_1mm.nc          1mm drill: every 1.0 hole + pilots for the 1.4s, pecked longhand
  cam/5_holes_1mm_endmill.nc  1mm end mill: opens the 1.4 terminal holes helically
  cam/6_cutout_2mm.nc         2mm end mill: the 3.2 fixing holes (helical), then the cut-out, no tabs
  cam/legacy_1mm/             the original one-1mm-end-mill job, frozen (not written by this script)
  gerber/                     the board as Gerber + Excellon, for a viewer or other CAM
  board-*.svg, panel.svg      drawings; checks.md: the design and the G-code checked against the netlist
  outline.json                board size and fixing holes for the CAD holder
  bom.md                      the board's parts and the cutters

Copper: tracks keep TRACK_GAP (0.4) from the pour, 1.0 from other nets; each pad gets a copper-free ring to
the pour (PAD_RING 2.7 where the GND pour stays in one piece, else smaller); no solder mask, so the rings
keep solder off the pour, and tracks neck to 1.0 into pads. Everything not kept is cleared: the V-bit cuts
every copper edge, the 2mm mill clears what it can reach M2_MARGIN off the copper, the V-bit the rest.

Frames: "component view" = looking at the component side (x right, y up, origin at the board's
bottom-left corner). The copper is milled face up, so the CNC sees it mirrored: x_cnc = BOARD_W - x.
G-code zero: X0 Y0 = the panel's bottom-left corner (board A's corner), Z0 = the top of the copper
(the fixture job: the top of the sacrificial board).
"""

from __future__ import annotations

import json
import math
import re
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from shapely import affinity
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.prepared import prep
from shapely.ops import linemerge, nearest_points, unary_union

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "electronics" / "pcb"
NAME = "rig-controller"

# ---- board ----
BOARD_W, BOARD_H = 98.0, 69.0
HOLE_IN = 4.0            # fixing hole centres in from both edges
FIX_HOLE_D = 3.2         # M3 clearance, into heat-set inserts in the printed holder
HOLE_KEEP = 2.5          # no copper at all within this of a fixing hole's edge (brief, 7 Dec 2026)
KEEP_R = FIX_HOLE_D / 2 + HOLE_KEEP
THICK = 1.6              # FR4 sheet, single-sided (Rob's blanks: 150 x 200 x 1.6, 8 Dec)

# ---- copper rules (v2, no solder mask) ----
CLEAR = 1.0                        # copper to copper between nets (drawn), and pad to pour at least
TRACK_GAP = 0.4                    # track to pour: two V-bit passes (tracks aren't soldered; the rings
                                   # round the pads keep solder off the pour)
MIN_CU = 1.0                       # v2 rule: no copper narrower than this anywhere
SLIVER = MIN_CU                    # pour narrower than this is cleared out, not kept
PAD_RING = 2.7                     # copper-free ring round each pad to the pour, where the GND pour stays
RING_TRY = (PAD_RING, 2.0, 1.5)    # in one piece (else the next size, else CLEAR): no mask, so solder
                                   # can't bridge to the pour; the 2mm mill (+2 x M2_MARGIN) fits in 2.7.
                                   # GND pads' rings are crossed by their thermal spokes.
SPOKE_W = 1.2                      # thermal relief spokes on GND pads
SPOKES = 2
NECK_W, NECK_L = MIN_CU, 1.0       # tracks narrow to 1.0 for the last 1.0mm before a pad (less wicking)

# ---- tools: one job per tool, in the order they run (PrintNC, 18,000 rpm like the tread job) ----
RPM = 18000
# 1) 30 degree x 0.2mm-tip V-bit (engraving bit): isolation. Its cut width depends on depth, so the
#    bed and blank must be flat (the fixture pocket faces the seat): +-0.05 width = +-0.19 depth.
VBIT_ANGLE, VBIT_TIP = 30.0, 0.2
ISO_DEPTH = 0.10                   # constant depth: through 35um copper with 0.06 to spare


def vbit_width(depth: float) -> float:
    """Width a V-bit cuts at the surface when its tip is `depth` down."""
    return VBIT_TIP + 2 * depth * math.tan(math.radians(VBIT_ANGLE / 2))


VBIT_W = vbit_width(ISO_DEPTH)     # 0.254
VBIT_TOL = 0.05                    # the G-code must still be right with a V-bit cut 0.05 wider / narrower
VBIT_STEP = 0.15                   # between V-bit passes (under the narrowest cut, 0.204, so they overlap)
ISO_FEED, ISO_PLUNGE = 400, 100
LINK_MAX = 1.0                     # V-bit stays down between passes up to this far apart, off the copper
# 2) 2mm flat 2-flute carbide end mill: clearing copper, the fixture pocket, the 3.2 and dowel holes,
#    the cut-out. It never cuts a copper edge: it stays M2_MARGIN off the copper and the V-bit does
#    the edges.
M2_D = 2.0
M2_R = M2_D / 2
M2_TOL = 0.05                      # checked at 1.95 and 2.05
M2_MARGIN = 0.25
CLR_DEPTH = 0.15                   # clearing: through the copper, just into the glass
CLR_STEP = 1.2                     # between clearing passes (60% of the cutter)
CLR_FEED, CLR_PLUNGE = 500, 100
M2_HELIX_FEED = 200
# 3) 1.0mm drill (carbide PCB drill): every 1.0 hole, pecked straight down, written out longhand
DR_D = 1.0
DR_DEPTH = THICK + 0.5             # through, plus the drill point, into the tape/fixture
DR_PECK = 0.5
DR_FEED = 50
# 4) 1.0mm flat end mill: opens the 1.4 terminal holes helically (the 2mm can't make a 1.4)
EM_D = 1.0
R = EM_D / 2
EM_DEPTH = THICK + 0.3             # holes and cut-out: through the board, into the tape
EM_PLUNGE, EM_HELIX_FEED = 60, 150
# 5) 2mm again: the fixing holes (helical) and the cut-out
CUT_D = M2_D
CUT_R = CUT_D / 2
CUT_STEPDOWN = 0.75                # two passes: 0.75, 1.5 (the 1mm job took 0.5; still conservative)
CUT_FEED, CUT_PLUNGE = 400, 60
Z_SAFE, Z_CLEAR = 3.0, 15.0
Z_HOP, HOP_MAX = 1.0, 20.0         # short hops between isolation loops stay 1mm up
Z_APPROACH = 0.3                   # rapids stop this far above the copper
TOOL_CHANGE_MIN = 3                # allowed per tool change + Z re-touch in the time estimates

# ---- fixture: a pocket in the sacrificial board that the blank drops into ----
# Ask Rob his real blank size. 100 x 160 is too narrow: the 2-up panel needs 102 x 146 with the 2mm
# cut-out, so 150 x 200 is assumed (a common size; the panel sits in the middle).
BLANK_W, BLANK_H = 150.0, 200.0
BLANK_CLEAR = 0.2                  # pocket = blank + this all round
POCKET_DEPTH = 0.5                 # faces the seat flat for the V-bit; the blank stands 0.7 proud
POCKET_STEP = 1.4                  # 70% of the 2mm cutter in MDF
POCKET_FEED, POCKET_PLUNGE = 1200, 150
USE_DOWELS = False                 # single-sided on double-sided tape: no flip, no dowels (Rob, 8 Dec).
                                   # True adds 2 registration holes for a second side.
DOWEL_D = 3.0                      # registration dowels (3mm pins or drill shanks), on the flip axis
DOWEL_IN = 8.0                     # dowel centres in from the blank's short edges
SAC_T = 3.0                        # Rob's sacrificial MDF is only 3 mm thick (8 Dec)
DOWEL_DEPTH = SAC_T - POCKET_DEPTH - 0.5   # 2.0 below the pocket floor, 0.5 of MDF left under the pin
assert POCKET_DEPTH + max(THICK + 0.5, THICK + 0.3) - THICK < SAC_T - 0.4, "a cut would go through the sacrificial MDF"
DOWEL_STEP = 0.5

# ---- panel: one board and a spare, 4mm apart ----
PANEL_COLS, PANEL_ROWS, PANEL_GAP = 1, 2, 4.0
PANEL_W = PANEL_COLS * BOARD_W + (PANEL_COLS - 1) * PANEL_GAP
PANEL_H = PANEL_ROWS * BOARD_H + (PANEL_ROWS - 1) * PANEL_GAP
BLANK_X0, BLANK_Y0 = (PANEL_W - BLANK_W) / 2, (PANEL_H - BLANK_H) / 2   # blank's corner, G-code frame
FLIP_X = PANEL_W / 2               # flip axis (vertical): a second side would be x -> 2 * FLIP_X - x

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
            ("J3", 1): "GND", ("J3", 2): "LED", ("J3", 6): "YHOME", ("J3", 7): "GND", ("J3", 8): "HOME", ("J3", 9): "ESTOP",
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
    # J7 yaw home (KW11-3Z or A3144): GND, IO21, 5V, above J4 (same order). IO21 can't get out past the
    # UART / yaw-EN bus on copper, so W4 (insulated wire, component side) carries it from W4.a over J3.6
    # to W4.b above J7
    "J7.GND": (80.0, 62.8, "GND", "v"), "J7.IO21": (82.54, 62.8, "YHOME", "v"), "J7.5V": (85.08, 62.8, "5V", "v"),
    "W4.a": (xe(6), 57.0, "YHOME", "r"), "W4.b": (82.54, 65.4, "YHOME", "r"),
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
JUMPERS = [("W1.a", "W1.b"), ("W2.a", "W2.b"), ("W3.a", "W3.b"), ("W4.a", "W4.b")]


def pads() -> list[Pad]:
    return list(_pads())


@lru_cache(maxsize=None)
def _pads() -> tuple[Pad, ...]:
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
    return tuple(out)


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
        (W_PWR, [pc("J4.5V"), pc("J7.5V")]),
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
    "YHOME": [(W_SIG, [pc("J3.6"), pc("W4.a")]), (W_SIG, [pc("W4.b"), pc("J7.IO21")])],
    "ESTOP": [(W_SIG, [pc("J3.9"), pc("J5.IO18")])],
    "LED": [(W_SIG, [pc("J3.2"), pc("R4.IO23")])],
    "LED_A": [(W_SIG, [pc("R4.LED"), pc("J6.A")])],
}
for _drv, _hdr in (("UY", "MY"), ("UP", "MP")):
    for _c in ("1B", "1A", "2A", "2B"):
        TRACKS[f"{_hdr}_{_c}"] = [(W_PWR, [pc(f"{_drv}.{_c}"), pc(f"{_hdr}.{_c}")])]


def fix_holes() -> list[tuple[float, float]]:
    i = HOLE_IN
    return [(i, i), (BOARD_W - i, i), (i, BOARD_H - i), (BOARD_W - i, BOARD_H - i)]


def keep_zones():
    """Copper-free discs round the fixing holes (the inserts and screw heads never touch copper)."""
    return unary_union([Point(*h).buffer(KEEP_R + 0.1, quad_segs=32) for h in fix_holes()])


def track_shapes(net: str):
    """A net's tracks. Where a track ends on one of its net's pads it narrows to NECK_W for the last
    NECK_L before the pad's edge: with no solder mask, less copper for the solder to run along."""
    net_pads = [p for p in pads() if p.net == net]
    out = []
    for w, pts in TRACKS.get(net, []):
        line = LineString(pts)
        shape = line.buffer(w / 2, quad_segs=16)
        for end in (pts[0], pts[-1]):
            p = next((q for q in net_pads if math.dist(q.cxy, end) < 1e-6), None)
            if p is None or w <= NECK_W:
                continue
            zone = p.shape().buffer(NECK_L, quad_segs=16)
            shape = shape.difference(zone.difference(line.buffer(NECK_W / 2, quad_segs=16)))
        out.append(shape)
    return unary_union(out)


def nets_copper() -> dict:
    """Every net's pads + tracks, before the pour. Unused pads are nets of their own."""
    return dict(_nets_copper())


@lru_cache(maxsize=None)
def _nets_copper() -> tuple:
    by_net: dict[str, list] = {}
    for p in pads():
        by_net.setdefault(p.net, []).append(p.shape())
    return tuple((net, unary_union(shapes + [track_shapes(net)])) for net, shapes in by_net.items())


def board_outline() -> Polygon:
    return box(0, 0, BOARD_W, BOARD_H)


def mirror(g):
    """Component view <-> CNC view of one board (copper face up). Its own inverse."""
    return affinity.scale(g, xfact=-1, yfact=1, origin=(BOARD_W / 2, 0))


def base_pour(nets: dict):
    """The pour before any rings are widened: the board less TRACK_GAP round signal copper, CLEAR round
    every pad and the fixing holes' keep-out; anything narrower than SLIVER is dropped (it would flake)."""
    signal = unary_union([g for n, g in nets.items() if n != "GND"])
    all_pads = unary_union([p.shape() for p in pads()])
    keepout = unary_union([signal.buffer(TRACK_GAP, quad_segs=16), all_pads.buffer(CLEAR, quad_segs=16)])
    raw = board_outline().difference(keepout).difference(keep_zones())
    return raw.buffer(-SLIVER / 2, quad_segs=16).buffer(SLIVER / 2, quad_segs=16).intersection(raw)


def pad_spokes(p: Pad, gap: float, signal, pour) -> list:
    """Thermal-relief spokes for GND pad `p` across a `gap` ring: up to SPOKES SPOKE_W spokes, each
    TRACK_GAP from other nets' copper and CLEAR from their pads, out of the fixing holes' keep-out,
    ending with MIN_CU of its length in `pour` beyond the ring."""
    sig_pads = _sig_pads()
    cx, cy = p.cxy
    ring = p.shape().buffer(gap, quad_segs=16)
    keep = keep_zones()
    near = box(cx - gap - 8, cy - gap - 8, cx + gap + 8, cy + gap + 8)
    avail = pour.intersection(near).difference(ring)
    good = []
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        half = (p.w if dx else p.h) / 2
        reach = half + gap + MIN_CU
        while reach <= half + gap + 4.0:
            end = (cx + dx * reach, cy + dy * reach)
            sp = LineString([(cx, cy), end]).buffer(SPOKE_W / 2, quad_segs=16)   # round end: no square corner
            if (sp.distance(signal) < TRACK_GAP - 0.005 or sp.distance(sig_pads) < CLEAR - 0.005
                    or sp.intersects(keep) or not board_outline().contains(sp)):
                break
            tip = LineString([(end[0] - dx * MIN_CU, end[1] - dy * MIN_CU), end]).buffer(SPOKE_W / 2, cap_style=2)
            if avail.intersection(tip).area > 0.98 * tip.area:
                good.append(((dx, dy), sp))
                break
            reach += 0.25
    # prefer an opposite pair along the pad's long axis, then any pair, then one; short spokes first
    long_y = p.h >= p.w
    good.sort(key=lambda t: ((t[0][1] == 0) if long_y else (t[0][0] == 0), t[1].area))
    pick = good[:1]
    for d, sp in good[1:]:
        if len(pick) < SPOKES and (d[0] == -pick[0][0][0] and d[1] == -pick[0][0][1]):
            pick.append((d, sp))
    for d, sp in good[1:]:
        if len(pick) < SPOKES and all(d != q for q, _ in pick):
            pick.append((d, sp))
    return [sp for _, sp in pick]


@lru_cache(maxsize=None)
def _sig_pads():
    return unary_union([p.shape() for p in pads() if p.net != "GND"])


def gnd_groups(g) -> list[set]:
    """GND pad refs grouped by the copper pieces of `g` they touch, merged by the wire links."""
    gp_ = [p for p in pads() if p.net == "GND"]
    return join_by_jumpers([{p.ref.split()[0] for p in gp_ if c.intersects(p.shape())} for c in components(g)])


@lru_cache(maxsize=None)
def _design() -> tuple:
    """Start from CLEAR (1.0) rings round every pad, each GND pad with spokes, then widen each pad's
    copper-free ring to the first of RING_TRY that keeps the GND copper one piece (with the wire links)
    and every GND pad on a spoke; the 2mm mill fits in the widest. Non-GND pads first: their rings
    keep solder off the pour."""
    nets = nets_copper()
    signal = unary_union([g for n, g in nets.items() if n != "GND"])
    gnd_pads = [p for p in pads() if p.net == "GND"]
    pour = base_pour(nets)
    spokes = {p.ref: pad_spokes(p, CLEAR, signal, pour) for p in gnd_pads}
    pad_cu = unary_union([p.shape() for p in gnd_pads])

    def tidy(g, cut, protect):
        """Take `cut` out of `g`, then any pour left narrower than SLIVER near it (keeping `protect`)
        and any piece with no GND pad."""
        win = cut.buffer(SLIVER + 0.05, quad_segs=8)
        local = g.intersection(win.buffer(SLIVER + 0.2, quad_segs=8)).difference(cut)
        opened = local.buffer(-SLIVER / 2, quad_segs=16).buffer(SLIVER / 2, quad_segs=16)
        removed = local.difference(opened).difference(protect).intersection(win)
        g = g.difference(unary_union([cut, removed]))
        return unary_union([c for c in components(g) if any(c.intersects(p.shape()) for p in gnd_pads)])

    g = unary_union([pour, pad_cu] + [s for v in spokes.values() for s in v])
    g = unary_union([c for c in components(g) if any(c.intersects(p.shape()) for p in gnd_pads)])
    rings = {}
    for p in sorted(pads(), key=lambda q: (q.net == "GND", q.x, q.y)):
        rings[p.ref] = CLEAR
        for gap in RING_TRY:
            ring = p.shape().buffer(gap, quad_segs=16)
            if p.net != "GND" and not ring.intersects(g):
                rings[p.ref] = gap               # nothing to take away
                break
            if p.net == "GND":
                new = pad_spokes(p, gap, signal, g)
                if not new:
                    continue
                trial_sp = {**spokes, p.ref: new}
            else:
                trial_sp = spokes
            protect = unary_union([pad_cu] + [s for v in trial_sp.values() for s in v])
            cand = tidy(g, ring.difference(protect), protect)
            if (len(gnd_groups(cand)) == 1
                    and all(any(cand.contains(s.buffer(-0.01)) for s in v) for v in trial_sp.values())):
                g, spokes, rings[p.ref] = cand, trial_sp, gap
                break
    nets["GND"] = g
    report = [(p.ref, len(spokes[p.ref])) for p in gnd_pads]
    return tuple(nets.items()), tuple(report), tuple(rings.items())


def design() -> tuple[dict, list]:
    """(final copper per net in the component view, [(GND pad ref, spoke count)])."""
    nets, report, _ = _design()
    return dict(nets), list(report)


def pad_rings() -> dict[str, float]:
    """Each pad's copper-free ring to the pour (mm)."""
    return dict(_design()[2])


def copper() -> dict:
    return design()[0]


def copper_union():
    return unary_union(list(copper().values()))


# ------------------------------------------------------------------ toolpaths (component view of one board)
def ring_coords(g) -> list[list[tuple[float, float]]]:
    out = []
    for p in components(g):
        out.append(list(p.exterior.coords))
        out += [list(r.coords) for r in p.interiors]
    return out


def line_parts(g) -> list[list[tuple[float, float]]]:
    """The lines in any shapely result, joined end to end where they meet."""
    if g.is_empty:
        return []
    if g.geom_type in ("LineString", "LinearRing"):
        return [list(g.coords)] if g.length > 0.02 else []
    parts = [p for p in getattr(g, "geoms", []) if p.geom_type in ("LineString", "LinearRing", "MultiLineString")]
    lines = [q for p in parts for q in (getattr(p, "geoms", None) or [p])]
    if not lines:
        return []
    merged = linemerge(MultiLineString([list(q.coords) for q in lines]))
    return [list(q.coords) for q in (getattr(merged, "geoms", None) or [merged]) if q.length > 0.02]


def path_cut(paths, width: float):
    """Area a round tool `width` across clears following `paths` (1-point paths are plunges)."""
    return unary_union([(LineString(p) if len(p) > 1 else Point(p[0])).buffer(width / 2, quad_segs=8) for p in paths])


@lru_cache(maxsize=None)
def mill2_paths() -> tuple:
    """2mm clearing passes: rings CLR_STEP apart through every area the cutter fits in while staying
    M2_MARGIN off the copper, then a plunge on any spot the rings missed (checked with a 1.95 cutter)."""
    cu = copper_union()
    allowed = board_outline().difference(cu.buffer(M2_R + M2_MARGIN + 0.01, quad_segs=16))
    allowed = unary_union([g for g in components(allowed) if g.area > 0.01])
    paths: list = []
    t = allowed
    while not t.is_empty and t.area > 1e-4:
        paths += [[(round(x, 4), round(y, 4)) for x, y in LineString(r).simplify(0.003).coords] for r in ring_coords(t)]
        t = t.buffer(-CLR_STEP, quad_segs=16)
    target = allowed.buffer((M2_D - M2_TOL) / 2 - 0.05, quad_segs=16)
    for _ in range(4):
        missed = [g for g in components(target.difference(path_cut(paths, M2_D - M2_TOL - 0.02))) if g.area > 1e-4]
        if not missed:
            break
        for g in missed:
            q = nearest_points(allowed, g.centroid)[0]
            paths.append([(round(q.x, 4), round(q.y, 4))])
    return tuple(tuple(p) for p in paths)


@lru_cache(maxsize=None)
def vbit_paths() -> tuple:
    """V-bit isolation: passes VBIT_STEP apart, offset from the copper, the first one VBIT_W / 2 out (so
    the V-bit cuts every copper edge), out until they meet the 2mm clearing (or fill the gap where the
    2mm doesn't fit). Then a pass round anything still missed with the narrowest V-bit cut."""
    cu = copper_union()
    wmin = VBIT_W - VBIT_TOL
    k2 = path_cut(mill2_paths(), M2_D - M2_TOL).buffer(-0.03, quad_segs=8)
    todo = board_outline().difference(cu).difference(k2)
    reach = todo.buffer(wmin / 2, quad_segs=16)
    paths: list = []
    for k in range(60):
        ring = cu.buffer(VBIT_W / 2 + k * VBIT_STEP, quad_segs=16).boundary
        part = line_parts(ring.intersection(reach))
        if not part:
            break
        paths += part
    safe = board_outline().buffer(1.0).difference(cu.buffer(VBIT_W / 2 - 0.001, quad_segs=16))
    for _ in range(4):
        cut = path_cut(paths, wmin - 0.01)
        rem = [g for g in components(todo.difference(cut)) if g.area > 2e-4 and g.distance(cu) > 0.01]
        if not rem:
            break
        for g in rem:
            add = line_parts(g.exterior.intersection(safe))
            if not add:
                q = g.representative_point()
                add = [[(q.x, q.y)]] if safe.contains(q) else []
            paths += add
    return tuple(tuple((round(x, 4), round(y, 4)) for x, y in LineString(p).simplify(0.003).coords) if len(p) > 1
                 else tuple(p) for p in paths)


@lru_cache(maxsize=None)
def vbit_safe():
    """Where the V-bit may cut (component view): everywhere at least half its widest cut off the copper."""
    return board_outline().buffer(0.5).difference(copper_union().buffer((VBIT_W + VBIT_TOL) / 2 + 0.01, quad_segs=16))


def to_cnc(paths, ox: float = 0.0, oy: float = 0.0) -> list[list[tuple[float, float]]]:
    """Component-view paths -> CNC frame (mirrored), shifted to a board's place on the panel."""
    return [[(BOARD_W - x + ox, y + oy) for x, y in p] for p in paths]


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


TITLE = "PHOTOGRAMMETRY RIG CONTROLLER PCB"
T_VBIT = f"{VBIT_ANGLE:g} DEG X {VBIT_TIP:g}MM TIP V-BIT - ENGRAVING BIT"
T_M2 = f"{M2_D:g}MM FLAT 2-FLUTE CARBIDE END MILL"
T_DRILL = f"{DR_D:g}MM CARBIDE PCB DRILL"
T_EM1 = f"{EM_D:g}MM FLAT 2-FLUTE CARBIDE END MILL"
ZERO_PCB = "ZERO: X0 Y0 = PANEL BOTTOM-LEFT CORNER, Z0 = TOP OF THE COPPER"
ZERO_FIX = "ZERO: X0 Y0 = PANEL BOTTOM-LEFT CORNER, Z0 = TOP OF THE SACRIFICIAL BOARD"


class G:
    def __init__(self, title: str, notes: list[str], spindle: bool = True, tool: str = T_M2, rpm: int = RPM,
                 zero: str = ZERO_PCB):
        def c(t: str) -> str:            # no brackets inside a comment: LinuxCNC rejects nested ones
            return "(" + t.replace("(", "[").replace(")", "]") + ")"
        self.lines = ["%", c(title), c(f"TOOL: {tool}")] + [c(n) for n in notes] + [
            c(zero), "G21 G90 G17 G40 G94 G54", f"G00 Z{f(Z_CLEAR)}"]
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
            self.lines.append(f"G00 Z{f(Z_APPROACH)}")     # rapid to just above the work, then feed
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
    run from whichever end is nearer; 1-point paths are plunges."""
    todo = [list(p) for p in paths]
    out, cur = [], start
    while todo:
        def cost(p):
            if len(p) > 2 and p[0] == p[-1]:
                return min(math.dist(cur, q) for q in p[::max(1, len(p) // 24)])
            return min(math.dist(cur, p[0]), math.dist(cur, p[-1]))
        p = todo.pop(min(range(len(todo)), key=lambda i: cost(todo[i])))
        if len(p) > 2 and p[0] == p[-1]:
            ring = p[:-1]
            k = min(range(len(ring)), key=lambda i: math.dist(cur, ring[i]))
            p = ring[k:] + ring[:k] + [ring[k]]
        elif math.dist(cur, p[-1]) < math.dist(cur, p[0]):
            p = p[::-1]
        out.append(p)
        cur = p[-1]
    return out


def cut_paths(g: G, paths, depth: float, feed: float, plunge: float, link=None) -> None:
    """Cut each path at `depth`. Where `link(a, b)` says the straight move from the end of one path to
    the start of the next (within LINK_MAX) cuts nothing it shouldn't, stay down instead of hopping."""
    down = False
    for path in order_paths(paths, (g.x or 0.0, g.y or 0.0)):
        if down and math.dist((g.x, g.y), path[0]) <= LINK_MAX and link((g.x, g.y), path[0]):
            g.line_to(*path[0], feed)
        else:
            if down:
                g.lift(Z_HOP)
            g.rapid_to(*path[0], hop=Z_HOP)
            g.plunge(-depth, plunge)
            down = link is not None
        first = True
        for x, y in path[1:]:
            g.line_to(x, y, feed if first else None)
            first = False
        if link is None:
            g.lift(Z_HOP)
    if down:
        g.lift(Z_HOP)


def helix(g: G, x: float, y: float, hole_d: float, tool_d: float, depth: float, feed: float,
          step: float = 0.3, z_top: float = 0.0) -> None:
    """Helical bore: G02 full circles stepping down from just above `z_top`, then a flat circle at depth."""
    r = (hole_d - tool_d) / 2
    g.rapid_to(x + r, y)
    z = z_top + 0.2
    g.plunge(z, EM_PLUNGE * 2)
    while z > -depth:
        z = max(z - step, -depth)
        g.lines.append(f"G02 X{f(x + r)} Y{f(y)} Z{f(z)} I{f(-r)} J0 F{f(feed)}")
    g.lines.append(f"G02 X{f(x + r)} Y{f(y)} I{f(-r)} J0")
    g.lines.append(f"G01 X{f(x)} Y{f(y)}")
    g.z = z
    g.lift()


def peck(g: G, x: float, y: float) -> None:
    """Drill straight down in DR_PECK steps, out to just above the copper between pecks (no canned cycle)."""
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


def outline_loop(ox: float, oy: float) -> list[tuple[float, float]]:
    """The cutter's centre round one board: outside the edge by its radius, corners stay square."""
    p = box(ox, oy, ox + BOARD_W, oy + BOARD_H).buffer(CUT_R, quad_segs=4)
    pts = list(p.exterior.coords)[:-1]
    if p.exterior.is_ccw:                 # clockwise round the outside (a climb cut with M03)
        pts = pts[::-1]
    k = min(range(len(pts)), key=lambda i: math.dist(pts[i], (ox + BOARD_W / 2, oy - CUT_R)))
    pts = pts[k:] + pts[:k]
    return pts + [pts[0]]


def pocket_rect() -> tuple[float, float, float, float]:
    """The fixture pocket (x0, y0, x1, y1), G-code frame: the blank plus BLANK_CLEAR all round."""
    return (BLANK_X0 - BLANK_CLEAR, BLANK_Y0 - BLANK_CLEAR,
            BLANK_X0 + BLANK_W + BLANK_CLEAR, BLANK_Y0 + BLANK_H + BLANK_CLEAR)


def dowels() -> list[tuple[float, float]]:
    """Registration dowel centres, G-code frame: on the flip axis, near the blank's short edges."""
    if not USE_DOWELS:
        return []
    return [(FLIP_X, BLANK_Y0 + DOWEL_IN), (FLIP_X, BLANK_Y0 + BLANK_H - DOWEL_IN)]


def fixture_moves(g: G) -> None:
    """Face the pocket from the middle out (rings POCKET_STEP apart), dog-bone the corners so the
    blank's square corners drop in, then bore the dowel holes from the pocket floor."""
    x0, y0, x1, y1 = pocket_rect()
    r = M2_R
    half = min(x1 - x0, y1 - y0) / 2
    insets, d = [], r
    while d < half - 1e-6:
        insets.append(d)
        d += POCKET_STEP
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    if x1 - x0 <= y1 - y0:
        centre = [(xm, y0 + half), (xm, y1 - half)]
    else:
        centre = [(x0 + half, ym), (x1 - half, ym)]
    g.lines.append(f"(POCKET {f(x1 - x0)} X {f(y1 - y0)}, Z-{f(POCKET_DEPTH)} IN ONE PASS, FACES THE SEAT)")
    g.rapid_to(*centre[0])
    g.plunge(-POCKET_DEPTH, POCKET_PLUNGE)
    g.line_to(*centre[1], POCKET_FEED)
    for i, d in enumerate(reversed(insets)):
        pts = [(x0 + d, y0 + d), (x1 - d, y0 + d), (x1 - d, y1 - d), (x0 + d, y1 - d)]   # CCW: climb inside
        k = min(range(4), key=lambda j: math.dist(pts[j], (g.x, g.y)))
        pts = pts[k:] + pts[:k] + [pts[k]]
        last = i == len(insets) - 1
        for x, y in pts:
            g.line_to(x, y)
            if last:                                  # dog-bone: the cutter's edge reaches the corner
                cx = x0 if x < xm else x1
                cy = y0 if y < ym else y1
                g.line_to(cx + (x - cx) / math.sqrt(2), cy + (y - cy) / math.sqrt(2))
                g.line_to(x, y)
    g.lift()
    if USE_DOWELS:
        g.lines.append(f"(DOWEL HOLES {f(DOWEL_D)} ON THE FLIP AXIS X{f(FLIP_X)}, {f(DOWEL_DEPTH)} BELOW THE POCKET FLOOR)")
    for x, y in dowels():
        helix(g, x, y, DOWEL_D, M2_D, POCKET_DEPTH + DOWEL_DEPTH, M2_HELIX_FEED, DOWEL_STEP, -POCKET_DEPTH)


N_BOARDS = PANEL_COLS * PANEL_ROWS
RETOUCH = "TOOL CHANGE: FIT THE {}, THEN RE-TOUCH Z0 ON THE COPPER. X0 Y0 STAY AS THEY ARE"


def gcode_fixture() -> str:
    x0, y0, x1, y1 = pocket_rect()
    g = G(f"{TITLE} - 1 FIXTURE POCKET IN THE SACRIFICIAL BOARD", [
        f"JOB 1 OF 6. ONCE PER FIXTURE: MILLS A {f(x1 - x0)} X {f(y1 - y0)} X {f(POCKET_DEPTH)} POCKET FOR THE "
        f"{f(BLANK_W)} X {f(BLANK_H)} BLANK, FACING THE SEAT FLAT" + (f", AND 2 DOWEL HOLES, {f(DOWEL_D)}MM, ON THE FLIP AXIS" if USE_DOWELS else ": TAPE THE BLANK INTO IT WITH DOUBLE-SIDED TAPE"),
        f"TOUCH Z0 ON THE SACRIFICIAL BOARD, NOT THE COPPER. F{POCKET_FEED}",
        "AFTER THIS: DON'T MOVE X0 Y0. TAPE THE BLANK INTO THE POCKET, COPPER UP"], zero=ZERO_FIX)
    fixture_moves(g)
    return g.end()


def gcode_isolation() -> str:
    g = G(f"{TITLE} - 2 ISOLATION, {N_BOARDS} BOARDS", [
        f"JOB 2 OF 6. ISOLATION: PASSES {f(VBIT_STEP)} APART ROUND EVERY COPPER EDGE, Z-{f(ISO_DEPTH)} "
        f"= {VBIT_W:.2f} WIDE, F{ISO_FEED}",
        RETOUCH.format("V-BIT") + ". THE CUT WIDTH FOLLOWS THE DEPTH: TOUCH OFF CAREFULLY"], tool=T_VBIT)
    for name, ox, oy in panel_offsets():
        g.lines.append(f"(BOARD {name}: ISOLATION, Z-{f(ISO_DEPTH)})")
        safe = prep(affinity.translate(mirror(vbit_safe()), ox, oy))
        cut_paths(g, to_cnc(vbit_paths(), ox, oy), ISO_DEPTH, ISO_FEED, ISO_PLUNGE,
                  link=lambda a, b: safe.contains(LineString([a, b])))
    g.lift()
    return g.end()


def gcode_clearing() -> str:
    g = G(f"{TITLE} - 3 CLEARING, {N_BOARDS} BOARDS", [
        f"JOB 3 OF 6. CLEARS THE COPPER-FREE RINGS AND UNUSED COPPER, Z-{f(CLR_DEPTH)}, F{CLR_FEED}, STAYING "
        f"{f(M2_MARGIN)} OFF THE COPPER EDGES THE V-BIT CUT" + (f"; THEN THE 2 DOWEL HOLES, {f(DOWEL_D)}MM, THROUGH THE BLANK" if USE_DOWELS else ""),
        RETOUCH.format(f"{f(M2_D)}MM END MILL")])
    for name, ox, oy in panel_offsets():
        g.lines.append(f"(BOARD {name}: CLEARING, Z-{f(CLR_DEPTH)})")
        cut_paths(g, to_cnc(mill2_paths(), ox, oy), CLR_DEPTH, CLR_FEED, CLR_PLUNGE)
    g.lift()
    if USE_DOWELS:
        g.lines.append("(DOWEL HOLES THROUGH THE BLANK, INTO THE FIXTURE'S)")
    for x, y in dowels():
        helix(g, x, y, DOWEL_D, M2_D, EM_DEPTH, M2_HELIX_FEED)
    return g.end()


def gcode_drill() -> str:
    g = G(f"{TITLE} - 4 DRILL, {N_BOARDS} BOARDS", [
        f"JOB 4 OF 6. EVERY {DR_D:.1f} HOLE, AND A PILOT IN EACH 1.4 HOLE: PECKED TO Z-{f(DR_DEPTH)} IN "
        f"{f(DR_PECK)} STEPS AT F{DR_FEED}, OUT TO Z{f(Z_APPROACH)} BETWEEN PECKS",
        RETOUCH.format(f"{f(DR_D)}MM DRILL")], tool=T_DRILL)
    for name, ox, oy in panel_offsets():
        g.lines.append(f"(BOARD {name}: DRILL)")
        for x, y, d in board_holes(ox, oy, g, lambda d: d < 1.5):
            peck(g, x, y)
    g.lift()
    return g.end()


def gcode_open_holes() -> str:
    g = G(f"{TITLE} - 5 OPEN THE 1.4 HOLES, {N_BOARDS} BOARDS", [
        f"JOB 5 OF 6. THE 1.4 TERMINAL HOLES, BORED HELICALLY FROM THE PILOT TO Z-{f(EM_DEPTH)}, F{EM_HELIX_FEED}",
        RETOUCH.format(f"{f(EM_D)}MM END MILL")], tool=T_EM1)
    for name, ox, oy in panel_offsets():
        g.lines.append(f"(BOARD {name}: HOLES)")
        for x, y, d in board_holes(ox, oy, g, lambda d: DR_D + 0.05 < d < 1.5):
            helix(g, x, y, d, EM_D, EM_DEPTH, EM_HELIX_FEED)
    g.lift()
    return g.end()


def gcode_cutout() -> str:
    g = G(f"{TITLE} - 6 FIXING HOLES AND CUT OUT, {N_BOARDS} BOARDS", [
        f"JOB 6 OF 6. THE {f(FIX_HOLE_D)} FIXING HOLES HELICALLY, THEN OUTSIDE EACH {f(BOARD_W)} X {f(BOARD_H)} "
        f"BOARD, {f(CUT_STEPDOWN)} PER PASS TO Z-{f(EM_DEPTH)}, F{CUT_FEED}, NO TABS: THE TAPE HOLDS THEM",
        RETOUCH.format(f"{f(M2_D)}MM END MILL")])
    for name, ox, oy in panel_offsets():
        g.lines.append(f"(BOARD {name}: FIXING HOLES)")
        for x, y, d in board_holes(ox, oy, g, lambda d: d >= 1.5):
            helix(g, x, y, d, M2_D, EM_DEPTH, M2_HELIX_FEED)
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
    return g.end()


# The job in the order it runs, one tool each. JOB[0] is cut with Z0 on the sacrificial board; the rest
# cut the copper clad (Z0 on the copper) and are what the checks re-read.
JOB = ("cam/1_fixture_pocket_2mm.nc", "cam/2_isolation_vbit.nc", "cam/3_clearing_2mm.nc",
       "cam/4_drill_1mm.nc", "cam/5_holes_1mm_endmill.nc", "cam/6_cutout_2mm.nc")
PCB_JOB = JOB[1:]
JOB_TOOL = dict(zip(JOB, ("m2", "vbit", "m2", "drill", "em1", "m2")))
TOOL_NAME = {"m2": T_M2, "vbit": T_VBIT, "drill": T_DRILL, "em1": T_EM1}


def gcode_job() -> dict[str, str]:
    """The job, one file per tool, in the order they run."""
    return dict(zip(JOB, (gcode_fixture(), gcode_isolation(), gcode_clearing(), gcode_drill(),
                          gcode_open_holes(), gcode_cutout())))


def gcode_frame() -> str:
    x0, y0, x1, y1 = pocket_rect()
    g = G(f"{TITLE} - 0 AIR FRAME (SPINDLE OFF)", [
        f"TRACES THE FIXTURE POCKET ({f(x1 - x0)} X {f(y1 - y0)}) 5MM ABOVE THE SACRIFICIAL BOARD",
        "RUN IT BEFORE JOB 1 WITH THE 2MM FITTED: CHECK THE POCKET FITS ON THE BOARD, CLEAR OF CLAMPS AND SCREWS"],
        spindle=False, zero=ZERO_FIX)
    g.rapid_to(x0, y0)
    g.lines.append("G00 Z5")
    g.z = 5
    for x, y in ((x1, y0), (x1, y1), (x0, y1), (x0, y0)):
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


def checks(cu: dict, files: dict, vbit_w: float = VBIT_W, m2_d: float = M2_D) -> tuple[list[str], list[str]]:
    """Design rules on the drawn copper, then the copper the G-code (each file re-read with its own
    tool's width) actually leaves on board A, and the fixture. Failures about nets start with "nets:"
    (the runs with a wider / narrower V-bit or 2mm mill check only those)."""
    out, fails = [], []
    nominal = abs(vbit_w - VBIT_W) < 1e-9 and abs(m2_d - M2_D) < 1e-9

    def check(ok: bool, text: str, nets_rule: bool = False) -> None:
        out.append(f"- {'PASS' if ok else '**FAIL**'}: {text}")
        if not ok:
            fails.append(("nets: " if nets_rule else "") + text)

    width = {"vbit": vbit_w, "m2": m2_d, "drill": DR_D, "em1": EM_D}
    pad_list = pads()
    raw = nets_copper()
    names = sorted(raw)
    worst = min((raw[a].distance(raw[b]), a, b) for i, a in enumerate(names) for b in names[i + 1:] if "GND" not in (a, b))
    check(worst[0] >= CLEAR - 0.005, f"drawn clearance between signal nets and unused pads {worst[0]:.3f}mm "
                                     f"(min {CLEAR}; closest {worst[1]} / {worst[2]})")
    gnd_gap = min(raw["GND"].distance(g) for n, g in raw.items() if n != "GND")
    check(gnd_gap >= CLEAR - 0.005, f"GND pads {gnd_gap:.3f}mm from any other net (min {CLEAR})")
    signal = unary_union([g for n, g in raw.items() if n != "GND"])
    pour_gap = cu["GND"].distance(signal)
    check(pour_gap >= TRACK_GAP - 0.005, f"GND pour {pour_gap:.3f}mm from signal copper (min {TRACK_GAP}, tracks)")
    pour_pad = cu["GND"].distance(_sig_pads())
    check(pour_pad >= CLEAR - 0.005, f"GND pour {pour_pad:.2f}mm from any non-GND pad (min {CLEAR})")
    rings = pad_rings()
    full = sum(abs(r - PAD_RING) < 1e-9 for r in rings.values())
    count = {gap: sum(abs(r - gap) < 1e-9 for r in rings.values()) for gap in RING_TRY + (CLEAR,)}
    out.append(f"- INFO: copper-free ring round each pad to the pour: {', '.join(f'{f(k)}mm on {v}' for k, v in count.items())} "
               f"pads ({full} of {len(rings)} at the full {f(PAD_RING)}; GND pads' rings are crossed by their spokes)")
    all_cu = unary_union(list(cu.values()))
    keep = min(Point(*h).distance(all_cu) for h in fix_holes()) - FIX_HOLE_D / 2
    check(keep >= HOLE_KEEP - 0.005, f"no copper within {keep:.2f}mm of a fixing hole's edge (min {HOLE_KEEP}: "
                                     f"the inserts and screw heads never touch copper)")
    inside = all(board_outline().buffer(-0.5).contains(g) for n, g in raw.items() if n != "GND")
    check(inside, "signal copper at least 0.5mm in from the board edge")
    ring = min(p.ring() for p in pad_list)
    check(ring >= 0.24, f"smallest annular ring {ring:.2f}mm")
    gnd_parts = components(cu["GND"])
    used = sorted({a.split(".")[0] for a, _ in JUMPERS if pad(a).net == "GND"})
    links = f", joined by {', '.join(used)}" if len(gnd_parts) > 1 and used else ""
    check(len(gnd_groups(cu["GND"])) == 1, f"GND pour is {len(gnd_parts)} piece(s){links}, reaching all "
                                           f"{sum(p.net == 'GND' for p in pad_list)} GND pads", True)

    # ---- re-read the G-code: board A
    ox, oy = panel_offsets()[0][1:]
    board_a = box(ox, oy, ox + BOARD_W, oy + BOARD_H)
    sim = {n: (simulate(files[n], width[JOB_TOOL[n]], zmin=-0.5), simulate(files[n], width[JOB_TOOL[n]], zmax=-0.5))
           for n in PCB_JOB}
    iso = unary_union([sim[n][0] for n in (JOB[1], JOB[2])])           # V-bit + clearing, at the copper
    holes = unary_union([s[1] for s in sim.values()] + [sim[n][0] for n in JOB[3:]])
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
    floating = [round(g.area, 3) for i, g in enumerate(pieces) if i not in piece_nets and g.area > 0.02]
    check(not floating, f"milled copper: {len(floating)} floating scraps over 0.02mm2 {floating if floating else ''}", True)
    if nominal:
        undrilled = mirror(board_a.difference(iso))
        op = undrilled.buffer(-(MIN_CU - 0.02) / 2, quad_segs=16).buffer((MIN_CU - 0.02) / 2, quad_segs=16)
        thin = [g for g in components(undrilled.difference(op)) if g.area > 0.05]
        where = ", ".join(f"{g.area:.2f}mm2 at ({g.representative_point().x:.1f}, {g.representative_point().y:.1f})"
                          for g in sorted(thin, key=lambda g: -g.area)[:6])
        check(not thin, f"milled copper: nothing narrower than {MIN_CU:g}mm ({len(thin)} thin bits over 0.05mm2"
                        + (f": {where}" if thin else "") + "; component view, before drilling)")
        therm_rep = design()[1]
        few = [r for r, n in therm_rep if n < 1]
        check(not few, f"every GND pad has a thermal relief: a copper-free ring crossed by {SPOKE_W:g}mm spokes "
                       f"({len(therm_rep)} pads, {sum(n for _, n in therm_rep)} spokes)" + (f": none on {few}" if few else ""))
        milled_keep = min(Point(*h).distance(left) for h in fix_holes()) - FIX_HOLE_D / 2
        check(milled_keep >= HOLE_KEEP - 0.02, f"milled copper: nearest copper {milled_keep:.2f}mm from a fixing "
                                               f"hole's edge (min {HOLE_KEEP})")
        gnd_left = unary_union([g for i, g in enumerate(pieces) if piece_nets.get(i) == {"GND"}])
        near = min(p.shape().distance(gnd_left) for p in pad_list if p.net != "GND")
        check(near >= CLEAR - 0.03, f"milled copper: GND copper at least {near:.2f}mm from any "
                                                        f"non-GND pad (min {CLEAR})")
        nicked = mirror(iso).intersection(unary_union([g.buffer(-0.02) for g in cu.values()])).area
        check(nicked < 0.01, f"the V-bit and the clearing never cut the copper the design keeps ({nicked:.4f}mm2 overlap)")
        centres = simulate(files[JOB[2]].split("(DOWEL")[0], 0.001, zmin=-0.5).intersection(board_a.buffer(2))
        m2_gap = mirror(centres).distance(all_cu) - M2_R
        check(m2_gap >= M2_MARGIN - 0.01, f"the 2mm clearing stays {m2_gap:.2f}mm off the copper (min {M2_MARGIN}): "
                                          f"the V-bit cuts every copper edge")
        keep_ring = min(left.intersection(p.shape()).area / (p.shape().area - math.pi * (p.hole / 2) ** 2) for p in pad_list)
        check(keep_ring > 0.97, f"every pad keeps {keep_ring:.0%} or more of its copper after drilling")
        drilled = mirror(holes.intersection(board_a.buffer(-0.01)))
        bad = []
        for p in pad_list:
            hole = drilled.intersection(Point(*p.xy).buffer(p.hole / 2 + 0.3))
            dia = 2 * math.sqrt(hole.area / math.pi) if not hole.is_empty else 0
            if abs(dia - p.hole) > 0.06:
                bad.append(f"{p.ref} {dia:.2f}")
        n14 = sum(p.hole > DR_D + 0.05 for p in pad_list)
        check(not bad, f"every part hole cut to size ({len(pad_list) - n14} x {f(DR_D)} drilled, {n14} x 1.4 opened "
                       f"with the {f(EM_D)}mm end mill)" + (f": {bad}" if bad else ""))
        fixes = [2 * math.sqrt(drilled.intersection(Point(*h).buffer(FIX_HOLE_D)).area / math.pi) for h in fix_holes()]
        check(all(abs(d - FIX_HOLE_D) < 0.06 for d in fixes),
              f"fixing holes cut at {', '.join(f'{d:.2f}' for d in fixes)} by the {f(M2_D)}mm mill "
              f"(want {FIX_HOLE_D}), centres {HOLE_IN} in from both edges")
    slot = holes.intersection(box(ox - 3, oy - 3, ox + BOARD_W + 3, oy + BOARD_H + 3))
    outer = [g for g in components(slot) if g.interiors]
    if outer:
        inner = Polygon(max(outer, key=lambda g: g.area).interiors[0]).bounds
        check(abs(inner[2] - inner[0] - BOARD_W) < 0.05 + abs(m2_d - M2_D)
              and abs(inner[3] - inner[1] - BOARD_H) < 0.05 + abs(m2_d - M2_D),
              f"board A cuts out at {inner[2] - inner[0]:.2f} x {inner[3] - inner[1]:.2f} (want {BOARD_W:g} x {BOARD_H:g})", True)
    else:
        check(False, "board A's cut-out isn't a closed loop", True)
    check(len(re.findall(r"\(BOARD [A-Z]: CUT OUT\)", files[JOB[-1]])) == N_BOARDS, f"{N_BOARDS} boards in the job")

    # ---- the fixture and the blank
    if nominal:
        x0, y0, x1, y1 = pocket_rect()
        rect = box(x0, y0, x1, y1)
        fx = files[JOB[0]]
        pocket = simulate(fx, m2_d, zmin=-POCKET_DEPTH - 0.01)
        missed, over = rect.difference(pocket).area, pocket.difference(rect.buffer(0.35)).area
        check(missed < 0.05 and over < 0.01, f"fixture pocket {f(x1 - x0)} x {f(y1 - y0)} x {f(POCKET_DEPTH)} faced "
                                             f"all over, square corners dog-boned ({missed:.3f}mm2 missed)")
        deep = simulate(fx, m2_d, zmax=-POCKET_DEPTH - 0.01)
        thru = unary_union([s[1] for s in sim.values()])
        sizes = []
        for x, y in dowels():
            for g in (deep, thru):
                a = g.intersection(Point(x, y).buffer(DOWEL_D)).area
                sizes.append(2 * math.sqrt(a / math.pi))
        sym = all(abs(x - FLIP_X) < 1e-9 for x, _ in dowels())
        if not USE_DOWELS:
            check(True, "no dowel holes (single-sided on double-sided tape; USE_DOWELS = False)")
        else:
          check(all(abs(d - DOWEL_D) < 0.06 for d in sizes) and sym,
              f"dowel holes {', '.join(f'{d:.2f}' for d in sizes)} (want {f(DOWEL_D)}; fixture, then blank, same "
              f"centres) on the flip axis X{f(FLIP_X)}")
        blank = box(BLANK_X0, BLANK_Y0, BLANK_X0 + BLANK_W, BLANK_Y0 + BLANK_H)
        cuts = unary_union([s for v in sim.values() for s in v])
        margin = min(blank.exterior.distance(cuts), min((Point(*d).distance(holes.difference(
            unary_union([Point(*q).buffer(DOWEL_D) for q in dowels()]))) for d in dowels()), default=1e9) - DOWEL_D / 2)
        check(blank.buffer(-3).contains(cuts), f"every cut is on the {f(BLANK_W)} x {f(BLANK_H)} blank, "
                                               f"{margin:.1f}mm or more from its edge and the dowels")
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
               "C3": "C3 0.1µF", "C4": "C4 0.1µF", "J1": "J1 12V IN", "J4": "J4 HOME: GND IO19 5V", "J7": "J7 YAW HOME: GND IO21 5V",
               "J5": "J5 E-STOP", "J6": "J6 LED + −", "MY": "MY yaw motor", "MP": "MP pitch motor",
               "W1": "W1", "W2": "W2", "W3": "W3", "W4": "W4", "M": "Mini560 (IN wires)"}
# label (x, y, angle) where the default (centred above the part) would collide
LABEL_AT = {"MY": (3.0, 49.0, -90), "MP": (3.0, 19.0, -90), "C3": (16.1, 49.6, 0), "C4": (16.1, 19.6, 0),
            "M": (83.0, 13.0, -90)}


def board_svg(cu: dict, component_side: bool, vbit=None, mill=None) -> str:
    pad_list = pads()
    m = 4
    parts = []
    if component_side:
        title = "Component side: parts go in here (copper faint, seen through the board)"
        tf = lambda g: g  # noqa: E731
    else:
        title = "Copper side, as milled (mirror image); blue = V-bit passes, red = 2mm clearing (centre lines)"
        tf = mirror
    parts.append(svg_path(board_outline(), fill="#2f5d3a" if not component_side else "#d9c99a", stroke="#222", stroke_width=0.2))
    for net, g in cu.items():
        parts.append(svg_path(tf(g), fill="#c8803a", opacity=0.35 if component_side else 1))
    if not component_side:
        for paths, col, w in ((vbit or [], "#0af", 0.05), (mill or [], "#e33", 0.12)):
            for l in to_cnc(paths):
                if len(l) == 1:
                    parts.append(f'<circle cx="{l[0][0]:.3f}" cy="{-l[0][1]:.3f}" r="0.2" fill="{col}"/>')
                    continue
                parts.append('<polyline points="' + " ".join(f"{x:.3f},{-y:.3f}" for x, y in l)
                             + f'" fill="none" stroke="{col}" stroke-width="{w}"/>')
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
            f'(cut-out reaches {CUT_D:g}mm further all round), in the middle of the {BLANK_W:g} x {BLANK_H:g} blank</text></svg>\n')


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
    ("J4", "3-way 2.54 pin header", 1, "pitch home sensor: GND, IO19, 5V"),
    ("J7", "3-way 2.54 pin header", 1, "yaw home sensor (optional): GND, IO21, 5V"),
    ("J5, J6", "2-way 2.54 pin header", 2, "E-stop (IO18, GND); status LED (+, −)"),
    ("C1, C2", "100µF 35V electrolytic, 8mm, 3.5mm pitch", 2, "+ marked on the drawing"),
    ("C3, C4", "0.1µF ceramic, 5.08mm pitch", 2, ""),
    ("R1, R4", "1kΩ 1/4W", 2, "standing"),
    ("R2, R3", "10kΩ 1/4W", 2, "standing"),
    ("W1, W2, W3", "wire link (resistor-lead offcut)", 3, "component side, lying flat; fit before the sockets"),
    ("W4", "insulated wire link, ~30mm", 1, "component side, IO21 to J7; route it clear of the J5 plug"),
    ("", "M3 x 8 screw + M3 heat-set insert", 4, "into the printed holder"),
    ("", "LED + 2-way Dupont lead (panel LED)", 1, "the 1k R4 is on the board"),
    ("", f"FR4 single-sided {THICK:g}mm blank, {BLANK_W:g} x {BLANK_H:g} (BLANK_W/H; at least 102 x 146)", 1,
     "two boards (one spare); drops into the fixture pocket"),
    ("tool", f"V-bit {VBIT_ANGLE:g}° x {VBIT_TIP:g}mm tip, 3.175 shank", 1, "isolation (cam/2)"),
    ("tool", f"{M2_D:g}mm flat 2-flute carbide end mill", 1, "fixture pocket, clearing, 3.2 holes, cut-out (cam/1, 3, 6)"),
    ("tool", f"{DR_D:g}mm carbide PCB drill", 1, "1.0 holes + pilots (cam/4)"),
    ("tool", f"{EM_D:g}mm flat 2-flute carbide end mill", 1, "opens the 1.4 holes (cam/5)"),
    *([("", f"2 x {DOWEL_D:g}mm dowel pins (or drill shanks)", 2, "registration in the fixture, for a second side")]
      if USE_DOWELS else [("", "double-sided tape", 1, "holds the blank in the fixture pocket")]),
]


def bom_md() -> str:
    lines = ["# Controller PCB: parts and cutters", "", "Generated by tools/gen_pcb.py; don't edit.", "",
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


ROBUST = (("V-bit", VBIT_W - VBIT_TOL, M2_D), ("V-bit", VBIT_W + VBIT_TOL, M2_D),
          ("2mm mill", VBIT_W, M2_D - M2_TOL), ("2mm mill", VBIT_W, M2_D + M2_TOL))


def robust_checks(cu: dict, files: dict) -> tuple[list[str], list[str]]:
    """The same G-code with each tool cutting VBIT_TOL / M2_TOL wider or narrower: nets only."""
    lines, fails = [], []
    for what, vw, md in ROBUST:
        _, f2 = checks(cu, files, vw, md)
        f2 = [x[len("nets: "):] for x in f2 if x.startswith("nets: ")]
        size = f"{vw:.3f}mm-wide V-bit cut" if what == "V-bit" else f"{md:g}mm mill"
        lines.append(f"- {'PASS' if not f2 else '**FAIL**'}: the same G-code with a {size} (others nominal): "
                     + ("same nets, no shorts, no breaks, no floating copper" if not f2 else "; ".join(f2)))
        fails += f2
    return lines, fails


def job_times(files: dict) -> list[tuple[str, str, float, float]]:
    """[(file, tool, cutting m, minutes incl. a tool change and Z re-touch)]."""
    out = []
    for name in JOB:
        length, minutes = stats(files[name])
        out.append((name, TOOL_NAME[JOB_TOOL[name]], length / 1000, minutes + TOOL_CHANGE_MIN))
    return out


def write() -> tuple[list[str], list[str]]:
    cu = copper()
    files = {"cam/0_air_frame.nc": gcode_frame(), **gcode_job()}
    report, fails = checks(cu, files)
    robust, f2 = robust_checks(cu, files)
    fails += f2
    files[f"gerber/{NAME}-B_Cu.gbr"] = gerber(unary_union(list(cu.values())), "bottom copper, seen from the top")
    files[f"gerber/{NAME}-Edge_Cuts.gbr"] = gerber_outline()
    files[f"gerber/{NAME}.drl"] = excellon()
    files["board-component-side.svg"] = board_svg(cu, True)
    files["board-copper-side.svg"] = board_svg(cu, False, vbit_paths(), mill2_paths())
    files["panel.svg"] = panel_svg(cu)
    files["outline.json"] = outline_json()
    files["bom.md"] = bom_md()
    times = [f"| {n.split('/')[-1]} | {t.lower()} | {m:.1f} m | ~{mins:.0f} min |" for n, t, m, mins in job_times(files)]
    total = sum(x[3] for x in job_times(files))
    times.append(f"| all six | 5 tool changes | | ~{total:.0f} min (~{total - job_times(files)[0][3]:.0f} without "
                 f"the fixture, which is milled once) |")
    pw, ph = panel_size()
    files["checks.md"] = "\n".join([
        "# Controller PCB: checks", "",
        "Generated by tools/gen_pcb.py; don't edit. The first block checks the drawn copper; the rest re-reads "
        "cam/2 to 6 in order, each with its own tool's width, works out the copper and holes they actually leave "
        "on board A, and compares that with the netlist; then the fixture (cam/1) and the blank.", "",
        f"Tools: {VBIT_ANGLE:g}° x {VBIT_TIP:g}mm V-bit at {f(ISO_DEPTH)}mm deep = {VBIT_W:.3f}mm cut "
        f"(w = {VBIT_TIP:g} + 2·d·tan {VBIT_ANGLE / 2:g}°); {f(M2_D)}mm flat end mill; {f(DR_D)}mm drill; {f(EM_D)}mm "
        f"flat end mill. Wire links W1, W2 and W3 count as joins.", ""]
        + report + robust + ["", f"Panel {pw:g} x {ph:g}mm ({PANEL_COLS} x {PANEL_ROWS} boards, {PANEL_GAP:g}mm "
                             f"apart) in the middle of a {f(BLANK_W)} x {f(BLANK_H)} blank; the cut-out reaches "
                             f"{CUT_D:g}mm past it all round.", "",
                             f"| File | Tool | Cutting | Time (feeds, rapids at 5 m/min, +{TOOL_CHANGE_MIN} min "
                             f"tool change; rough) |", "|---|---|---|---|"] + times + [""])
    for stale in (OUT / "cam").glob("*.nc"):          # cam/legacy_1mm/ is left alone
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
