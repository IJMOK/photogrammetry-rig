"""Controller PCB (tools/gen_pcb.py): the circuit matches the pin map, the job is one file per tool
(fixture pocket, V-bit, 2mm clearing, 1mm drill, 1mm end mill, 2mm cut-out), and the G-code, re-read with
each tool's width (and the V-bit / 2mm a little wider and narrower), leaves the copper the netlist asks
for. Run: python -m pytest tests/test_pcb.py (a few minutes: the geometry is heavy)"""

import json
import math
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("shapely")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import gen_pcb as gp  # noqa: E402


@pytest.fixture(scope="module")
def nets_of():
    return {p.ref.split()[0]: p.net for p in gp.pads()}


@pytest.fixture(scope="module")
def job():
    return gp.gcode_job()


@pytest.fixture(scope="module")
def cu():
    return gp.copper()


def test_esp32_pin_map_matches_firmware(nets_of):
    # docs/pinmap.md and firmware/src/config.h: GPIO -> net
    want = {"IO17": "TX", "IO16": "UART", "IO25": "Y_STEP", "IO26": "Y_DIR", "IO4": "Y_EN",
            "IO32": "P_STEP", "IO33": "P_DIR", "IO13": "P_EN", "IO19": "HOME", "IO21": "YHOME", "IO18": "ESTOP", "IO23": "LED",
            "3V3": "3V3", "5V": "5V"}
    got = {}
    for p in gp.pads():
        parts = p.ref.split()
        if len(parts) == 2 and parts[0][:2] in ("J2", "J3") and not p.net.startswith("nc:"):
            got[parts[1]] = p.net
    for gpio, net in want.items():
        assert got[gpio] == net, gpio
    # strapping, flash and input-only pins stay unconnected
    for p in gp.pads():
        parts = p.ref.split()
        if len(parts) == 2 and parts[1] in ("IO0", "IO2", "IO5", "IO12", "IO15", "D0", "D1", "D2", "D3", "CMD", "CLK",
                                            "IO34", "IO35", "VP", "VN", "EN"):
            assert p.net.startswith("nc:"), p.ref


def test_driver_straps_and_power(nets_of):
    # yaw address 0 (MS1 GND, MS2 GND), pitch address 1 (MS1 VIO, MS2 GND); VIO = 3V3; both on one UART
    assert (nets_of["UY.MS1"], nets_of["UY.MS2"]) == ("GND", "GND")
    assert (nets_of["UP.MS1"], nets_of["UP.MS2"]) == ("3V3", "GND")
    for d in ("UY", "UP"):
        assert nets_of[f"{d}.VDD"] == "3V3" and nets_of[f"{d}.VM"] == "12V"
        assert nets_of[f"{d}.PDN_UART"] == "UART"
        assert nets_of[f"{d}.PDN"].startswith("nc:") and nets_of[f"{d}.CLK"].startswith("nc:")
    # EN pull-ups to 3V3 (drivers off at boot), 1k from TX onto the UART wire
    assert {nets_of["R2.EN"], nets_of["R2.3V3"]} == {"Y_EN", "3V3"}
    assert {nets_of["R3.EN"], nets_of["R3.3V3"]} == {"P_EN", "3V3"}
    assert {nets_of["R1.TX"], nets_of["R1.UART"]} == {"TX", "UART"}
    # bulk caps across VM, 0.1uF across VDD
    assert {nets_of["C1.+"], nets_of["C1.-"]} == {nets_of["C2.+"], nets_of["C2.-"]} == {"12V", "GND"}
    assert {nets_of["C3.3V3"], nets_of["C3.GND"]} == {nets_of["C4.3V3"], nets_of["C4.GND"]} == {"3V3", "GND"}
    # home header carries 5V for an A3144 (rated 4.5V min); its output is open collector, pulled up to 3V3
    assert (nets_of["J4.GND"], nets_of["J4.IO19"], nets_of["J4.5V"]) == ("GND", "HOME", "5V")


def test_stepstick_footprint():
    # Pololu footprint, rows 12.7 apart, EN opposite VM, DIR opposite GND
    assert abs((gp.X_LOGIC - gp.X_POWER) - 12.7) < 1e-9
    assert gp.LOGIC[0] == "DIR" and gp.LOGIC[-1] == "EN" and gp.POWER[0] == "GND" and gp.POWER[-1] == "VM"
    assert gp.ESP_ROW_GAP == 25.4


def test_one_tool_per_file_in_order(job):
    # Rob, 8 Dec 2026: fixture (2mm) -> V-bit -> 2mm clearing -> 1mm drill -> 1mm end mill -> 2mm cut-out
    assert list(job) == list(gp.JOB)
    assert [gp.JOB_TOOL[n] for n in gp.JOB] == ["m2", "vbit", "m2", "drill", "em1", "m2"]
    for name, text in job.items():
        lines = text.splitlines()
        assert "M06" not in text and "M6 " not in text and "G43" not in text and "G28" not in text
        assert not re.search(r"\bG(73|8[0-9])\b", text), name          # no canned cycles
        assert lines[2] == f"(TOOL: {gp.TOOL_NAME[gp.JOB_TOOL[name]]})", name
        head = " ".join(lines[:8])
        assert "Z0" in head and ("RE-TOUCH Z0" in head or "TOUCH Z0 ON THE SACRIFICIAL BOARD" in head), name
    assert "TOP OF THE SACRIFICIAL BOARD" in job[gp.JOB[0]]
    assert gp.JOB[1].endswith("vbit.nc") and "V-BIT" in job[gp.JOB[1]].splitlines()[2]


def test_vbit_width_and_tools():
    assert abs(gp.vbit_width(0.1) - (0.2 + 2 * 0.1 * math.tan(math.radians(15)))) < 1e-12
    assert abs(gp.VBIT_W - 0.2536) < 1e-3 and gp.VBIT_STEP < gp.VBIT_W - gp.VBIT_TOL
    assert gp.M2_D == 2.0 and gp.DR_D == 1.0 and gp.EM_D == 1.0 and gp.CUT_D == gp.M2_D
    assert gp.CUT_STEPDOWN <= 0.75 and gp.PAD_RING >= gp.M2_D + 2 * gp.M2_MARGIN


def test_milled_copper_matches_the_netlist(cu, job):
    report, fails = gp.checks(cu, job)
    assert not fails, " | ".join(report)


def test_wider_and_narrower_tools_keep_the_nets(cu, job):
    # V-bit nominal +-0.05, 2mm mill 1.95 / 2.05
    lines, fails = gp.robust_checks(cu, job)
    assert len(lines) == 4 and not fails, " | ".join(lines)


def test_drill_is_written_longhand(job):
    text = job[gp.JOB[3]]
    plunges = re.findall(r"G01 Z(-?[\d.]+) F", text)
    assert plunges and min(float(z) for z in plunges) == -round(gp.DR_DEPTH, 3)
    assert "G02" not in text and "G03" not in text


def test_fixture_dowels_on_the_flip_axis():
    bx0, by0 = gp.BLANK_X0, gp.BLANK_Y0
    if not gp.USE_DOWELS:                   # single-sided on tape: no registration holes at all
        assert gp.dowels() == []
        text = "".join(p.read_text(encoding="utf-8") for p in (gp.OUT / "cam").glob("*.nc"))
        assert "DOWEL" not in text
    else:
        (x1, y1), (x2, y2) = gp.dowels()
        assert x1 == x2 == gp.FLIP_X == gp.PANEL_W / 2
        assert by0 < y1 < -gp.CUT_D - 3 and gp.PANEL_H + gp.CUT_D + 3 < y2 < by0 + gp.BLANK_H
    # the 2-up panel and its cut-out fit the blank with margin
    assert bx0 <= -gp.CUT_D - 3 and bx0 + gp.BLANK_W >= gp.PANEL_W + gp.CUT_D + 3


def test_legacy_one_tool_job_kept():
    legacy = gp.OUT / "cam" / "legacy_1mm"
    for name in ("0_air_frame.nc", "1_isolation_1mm.nc", "2_holes_1mm.nc", "3_outline_1mm.nc"):
        text = (legacy / name).read_text(encoding="utf-8")
        assert text.splitlines()[2] == "(TOOL: 1MM FLAT 2-FLUTE CARBIDE END MILL)"


def test_v2_no_thin_copper_drawn():
    # Rob, 5 Dec 2026: slim tracks flaked off the first tree panel
    assert gp.MIN_CU >= 1.0 and gp.SLIVER >= gp.MIN_CU and gp.SPOKE_W > gp.MIN_CU and gp.NECK_W >= gp.MIN_CU
    for net, runs in gp.TRACKS.items():
        for w, _ in runs:
            assert w >= gp.MIN_CU + 0.2, (net, w)
    # necks: no track narrower than MIN_CU (shrinking it by just under half of that doesn't split it)
    for net in gp.TRACKS:
        g = gp.track_shapes(net)
        assert len(gp.components(g.buffer(-(gp.MIN_CU - 0.02) / 2))) == len(gp.components(g)), net


def test_fixing_holes_copper_free(cu):
    from shapely.geometry import Point
    from shapely.ops import unary_union
    allc = unary_union(list(cu.values()))
    for h in gp.fix_holes():
        assert Point(*h).distance(allc) >= gp.FIX_HOLE_D / 2 + gp.HOLE_KEEP


def test_wire_links_join_gnd(cu):
    assert len(gp.gnd_groups(cu["GND"])) == 1


def test_outline_json_for_cad():
    data = json.loads(gp.outline_json())
    assert (data["board"]["w"], data["board"]["h"]) == (gp.BOARD_W, gp.BOARD_H)
    assert data["fixing_holes"]["centres"] == [list(h) for h in gp.fix_holes()]
    assert len(data["fixing_holes"]["centres"]) == 4


def test_pads_have_rings_and_gnd_pads_spokes(cu):
    rings = gp.pad_rings()
    assert len(rings) == len(gp.pads())
    assert all(r >= gp.CLEAR for r in rings.values())
    assert sum(r == gp.PAD_RING for r in rings.values()) > 0.7 * len(rings)
    assert all(n >= 1 for _, n in gp.design()[1])


def test_no_nested_comments(job):
    for text in (*job.values(), gp.gcode_frame()):
        for line in text.splitlines():
            if "(" in line:
                inner = line[line.index("(") + 1:line.rindex(")")]
                assert "(" not in inner and ")" not in inner, line
