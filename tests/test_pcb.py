"""Controller PCB (tools/gen_pcb.py): the circuit matches the pin map, the job is one 1mm end mill,
and the G-code, re-read, leaves the copper the netlist asks for. Run: python -m pytest tests/test_pcb.py"""

import json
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
            "IO32": "P_STEP", "IO33": "P_DIR", "IO13": "P_EN", "IO19": "HOME", "IO18": "ESTOP", "IO23": "LED",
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


def test_one_tool_no_tool_changes(job):
    for text in job.values():
        assert "M06" not in text and "M6 " not in text and "G43" not in text and "G28" not in text
        assert "G81" not in text and "G83" not in text
        assert text.splitlines()[2] == "(TOOL: 1MM FLAT 2-FLUTE CARBIDE END MILL)"
    assert gp.EM_D == gp.DR_D == gp.CUT_D == 1.0
    assert list(job) == list(gp.JOB)


def test_milled_copper_matches_the_netlist(cu, job):
    report, fails = gp.checks(cu, "".join(job.values()))
    assert not fails, "\n".join(report)


def test_v2_no_thin_copper_drawn():
    # Rob, 5 Dec 2026: slim tracks flaked off the first tree panel
    assert gp.MIN_CU >= 1.0 and gp.SLIVER >= gp.MIN_CU and gp.SPOKE_W > gp.MIN_CU
    for net, runs in gp.TRACKS.items():
        for w, _ in runs:
            assert w >= gp.MIN_CU + 0.2, (net, w)


def test_fixing_holes_copper_free(cu):
    from shapely.geometry import Point
    from shapely.ops import unary_union
    allc = unary_union(list(cu.values()))
    for h in gp.fix_holes():
        assert Point(*h).distance(allc) >= gp.FIX_HOLE_D / 2 + gp.HOLE_KEEP


def test_wire_links_join_gnd(cu):
    parts = gp.components(cu["GND"])
    groups = gp.join_by_jumpers([{p.ref.split()[0] for p in gp.pads() if p.net == "GND" and g.intersects(p.shape())}
                                 for g in parts])
    assert len(groups) == 1


def test_outline_json_for_cad():
    data = json.loads(gp.outline_json())
    assert (data["board"]["w"], data["board"]["h"]) == (gp.BOARD_W, gp.BOARD_H)
    assert data["fixing_holes"]["centres"] == [list(h) for h in gp.fix_holes()]
    assert len(data["fixing_holes"]["centres"]) == 4


def test_no_nested_comments(job):
    for text in (*job.values(), gp.gcode_frame()):
        for line in text.splitlines():
            if "(" in line:
                inner = line[line.index("(") + 1:line.rindex(")")]
                assert "(" not in inner and ")" not in inner, line
