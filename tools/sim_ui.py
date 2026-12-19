#!/usr/bin/env python3
"""ScanRig UI simulator: click around the real web UI with no hardware.

Serves firmware/web/index.html and fakes the rig behind the same WebSocket
(/ws) and REST (/api/...) interface as the firmware. Python standard library
only (includes a minimal WebSocket server).

    python tools/sim_ui.py            # then open http://localhost:8080/
    python tools/sim_ui.py --port 9000 --fast 10   # scans run 10x faster

Extra commands understood only by the simulator (from the browser devtools
console: send({cmd:"sim_ble"})):
    sim_ble       toggle the fake phone connection
    sim_switch    toggle a stuck home switch ({cmd:"sim_switch",axis:"yaw"} for yaw)
    sim_slip      make the turntable slip 45 deg (trips the yaw lost-steps check)
"""
import argparse
import base64
import copy
import hashlib
import json
import math
import os
import struct
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "firmware", "web", "index.html")
WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

# ------------------------------------------------------------------ model --

SCHEMA = [  # mirrors firmware/src/settings.cpp
    ("yaw_ma", "float", 100, 1500, "yaw run current, mA RMS", 800),
    ("pitch_ma", "float", 100, 1500, "pitch run current, mA RMS", 1000),
    ("yaw_hold_pct", "float", 0, 100, "yaw hold current, % of run", 30),
    ("pitch_hold_pct", "float", 0, 100, "pitch hold current, % of run", 80),
    ("yaw_idle_off", "bool", 0, 1, "disable yaw driver when idle", True),
    ("r_sense", "float", 0.05, 0.5, "driver sense resistor, ohm", 0.11),
    ("microsteps", "int", 1, 256, "microsteps (1,2,4..256)", 16),
    ("yaw_ratio", "float", 0.1, 100, "yaw gear ratio (motor turns per turn)", 4),
    ("pitch_ratio", "float", 0.1, 100, "pitch gear ratio", 5),
    ("yaw_invert", "bool", 0, 1, "reverse yaw direction", False),
    ("pitch_invert", "bool", 0, 1, "reverse pitch direction", False),
    ("pitch_min", "float", -90, 0, "pitch soft limit low, deg", -45),
    ("pitch_max", "float", 0, 92, "pitch soft limit high, deg", 90),
    ("pitch_home_deg", "float", -90, 120, "pitch angle at the home switch", 90),
    ("pitch_park_deg", "float", -90, 120, "pitch after homing", 0),
    ("home_fast", "float", 0.5, 60, "homing speed, deg/s", 8),
    ("home_slow", "float", 0.1, 10, "homing re-approach speed, deg/s", 1.5),
    ("home_backoff", "float", 0.5, 20, "back-off after first touch, deg", 4),
    ("home_travel", "float", 10, 400, "max homing travel, deg", 160),
    ("home_timeout_s", "float", 5, 600, "homing timeout, s", 90),
    ("home_high_trig", "bool", 0, 1, "home pin HIGH = triggered (1 = KW11-3Z NC, 0 = A3144 hall)", False),
    ("yaw_home", "bool", 0, 1, "yaw home sensor fitted (GPIO21)", True),
    ("yaw_home_deg", "float", -360, 360, "yaw angle at the yaw home sensor", 0),
    ("yaw_home_dir", "int", -1, 1, "yaw homing direction (1 or -1)", 1),
    ("yaw_home_high", "bool", 0, 1, "yaw home pin HIGH = triggered (1 = KW11-3Z NC, 0 = A3144 hall)", False),
    ("estop_button", "bool", 0, 1, "physical E-stop on GPIO18 fitted", False),
    ("yaw_speed", "float", 1, 360, "jog/goto yaw speed, deg/s", 30),
    ("yaw_accel", "float", 1, 720, "jog/goto yaw accel, deg/s^2", 60),
    ("pitch_speed", "float", 1, 180, "jog/goto pitch speed, deg/s", 15),
    ("pitch_accel", "float", 1, 720, "jog/goto pitch accel, deg/s^2", 30),
    ("shutter_ms", "int", 20, 1000, "shutter key press length, ms", 80),
    ("default_profile", "string", 0, 0, "profile used by 'scan start'", "standard"),
]


def builtin_profiles():
    base = dict(settle_ms=1000, post_shot_ms=1500, shots=1, serpentine=True,
                yaw_speed=30, yaw_accel=60, pitch_speed=15, pitch_accel=30)
    return [
        dict(base, name="quick", rings=[0, 30], yaw_step=20),
        dict(base, name="standard", rings=[-30, 0, 30, 60], yaw_step=10),
        dict(base, name="detailed", rings=[-30, -10, 10, 30, 50, 70], yaw_step=7.5),
    ]


def ring_step(p, r):
    """Yaw step of ring r: ring_steps[r] if set and non-zero, else yaw_step (rigcore ringStepDeg)."""
    rs = p.get("ring_steps") or []
    return rs[r] if r < len(rs) and rs[r] > 0 else p["yaw_step"]


def stops_in_ring(p, r):
    return max(1, round(360 / ring_step(p, r)))


def plan_stops(p, start_yaw=0.0):
    out, yaw = [], start_yaw
    for r, pitch in enumerate(p["rings"]):
        n = stops_in_ring(p, r)
        step = 360 / n
        back = p["serpentine"] and r % 2 == 1
        if r > 0 and not p["serpentine"]:
            yaw += step
        for i in range(n):
            if i > 0:
                yaw += -step if back else step
            out.append((pitch, yaw, r, i))
    return out


def wrap180(d):
    return (d + 180) % 360 - 180


def move_time(d, v, a):
    d = abs(d)
    if d <= 0 or v <= 0 or a <= 0:
        return 0
    return d / v + v / a if d >= v * v / a else 2 * math.sqrt(d / a)


def estimate(p, stops, i0, pitch, yaw):
    t = 0
    per = (p["settle_ms"] + p["shots"] * (120 + p["post_shot_ms"])) / 1000
    for (sp, sy, _, _) in stops[i0:]:
        t += max(move_time(sp - pitch, p["pitch_speed"], p["pitch_accel"]),
                 move_time(sy - yaw, p["yaw_speed"], p["yaw_accel"])) + per
        pitch, yaw = sp, sy
    return t


def validate(p, s):
    name = p.get("name")
    if not isinstance(name, str) or not 1 <= len(name) <= 24:
        return "name must be 1-24 characters"
    rings = p.get("rings")
    if not isinstance(rings, list) or not 1 <= len(rings) <= 12:
        return "need 1-12 rings"
    if any(not isinstance(r, (int, float)) or r < s["pitch_min"] or r > s["pitch_max"] for r in rings):
        return "ring pitch outside the soft limits"
    if not 1 <= p.get("yaw_step", 0) <= 360:
        return "yaw step must be 1-360 deg"
    rs = p.get("ring_steps") or []
    if not isinstance(rs, list) or len(rs) > len(rings):
        return "ring_steps has more entries than rings"
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not (x == 0 or 1 <= x <= 360) for x in rs):
        return "ring_steps must be 0 (use yaw_step) or 1-360 deg"
    if not 1 <= p.get("shots", 0) <= 10:
        return "shots per stop must be 1-10"
    return None


class Axis:
    """Trapezoidal point-to-point motion, good enough for a UI."""

    def __init__(self):
        self.pos = 0.0
        self.target = 0.0
        self.v = 0.0
        self.vmax, self.acc = 30.0, 60.0

    def move_to(self, t, vmax, acc):
        self.target, self.vmax, self.acc = t, vmax, acc

    def stop(self):
        d = self.v * self.v / (2 * self.acc) if self.acc else 0
        self.target = self.pos + math.copysign(d, self.v)

    def running(self):
        return abs(self.target - self.pos) > 1e-6 or abs(self.v) > 1e-6

    def step(self, dt):
        dist = self.target - self.pos
        if abs(dist) < 1e-4 and abs(self.v) < self.acc * dt * 1.5:
            self.pos, self.v = self.target, 0.0
            return
        direction = math.copysign(1, dist)
        stop_d = self.v * self.v / (2 * self.acc)
        if self.v * direction < 0 or stop_d < abs(dist):
            self.v += direction * self.acc * dt
        else:
            self.v -= math.copysign(self.acc * dt, self.v)
        self.v = max(-self.vmax, min(self.vmax, self.v))
        nxt = self.pos + self.v * dt
        if (self.target - self.pos) * (self.target - nxt) < 0:  # overshoot
            nxt, self.v = self.target, 0.0
        self.pos = nxt


class Rig:
    def __init__(self, fast):
        self.lock = threading.RLock()
        self.fast = fast
        self.s = {k: d for (k, _, _, _, _, d) in SCHEMA}
        self.profiles = builtin_profiles()
        self.yaw, self.pitch = Axis(), Axis()
        self.pitch.pos = self.pitch.target = 37.0  # wherever it was left
        self.homed = False      # pitch
        self.yaw_homed = False  # yaw, only with a yaw home sensor
        self.homing = ""
        self.home_axis, self.home_queue = "pitch", []
        self.home_t0 = 0
        self.yaw_slip = 0.0  # platter angle minus what the steps say (sim_slip)
        self.yaw_sw_prev = False
        self.estop, self.estop_reason, self.error = False, "", ""
        self.ble, self.presses = True, 0
        self.stuck_switch = self.stuck_yaw_switch = False
        self.scan = dict(state="idle", reason="", profile="standard", dry=False)
        self.stops, self.idx, self.sub, self.t_sub = [], 0, "", 0
        self.shots, self.shots_here, self.total = 0, 0, 0
        self.t_start = self.t_end = 0
        self.eta, self.eta_stamp = 0, 0
        self.prof = None
        self.t0 = time.time()

    # ---- helpers ----
    def now(self):
        return time.time()

    def switch(self):
        return self.stuck_switch or self.pitch.pos >= self.s["pitch_home_deg"] - 0.05

    def yaw_switch(self):
        """Yaw sensor: a ~10 deg zone starting at yaw_home_deg, on the side homing comes from."""
        if not self.s["yaw_home"]:
            return False
        d = wrap180(self.yaw.pos + self.yaw_slip - self.s["yaw_home_deg"]) * self.home_dir("yaw")
        return self.stuck_yaw_switch or -0.05 <= d < 10

    def home_dir(self, axis):
        return (1 if self.s["yaw_home_dir"] >= 0 else -1) if axis == "yaw" else 1

    def trig(self, axis):
        return self.yaw_switch() if axis == "yaw" else self.switch()

    def all_homed(self):
        return self.homed and (not self.s["yaw_home"] or self.yaw_homed)

    def active(self):
        return self.scan["state"] in ("homing", "running", "paused")

    def do_estop(self, why):
        self.yaw.target, self.yaw.v = self.yaw.pos, 0
        self.pitch.target, self.pitch.v = self.pitch.pos, 0
        self.homing, self.homed, self.yaw_homed, self.home_queue = "", False, False, []
        self.estop, self.estop_reason = True, why
        if self.active():
            self.abort("E-stop: " + why)

    def abort(self, why):
        self.yaw.stop()
        self.pitch.stop()
        self.scan.update(state="aborted", reason=why)
        self.t_end = self.now()

    def start_homing(self, pitch=True, yaw=True):
        """Same rules and replies as motion::startHoming: pitch first, then yaw (if fitted)."""
        if self.estop:
            return False, "E-stop active: clear it first"
        if self.homing:
            return False, "already homing"
        yaw = yaw and self.s["yaw_home"]
        if not pitch and not yaw:
            return False, "nothing to home" if self.s["yaw_home"] else "no yaw home sensor fitted (set yaw_home 1)"
        if self.yaw.running() or self.pitch.running():
            return False, "wait for motion to stop"
        self.error = ""
        self.home_queue = ["yaw"] if pitch and yaw else []
        self.begin_axis("pitch" if pitch else "yaw")
        return True, "homing pitch, then yaw" if pitch and yaw else ("homing pitch" if pitch else "homing yaw")

    def begin_axis(self, axis):
        s, ax, d = self.s, getattr(self, axis), self.home_dir(axis)
        if axis == "yaw":
            self.yaw_homed = False
        else:
            self.homed = False
        self.home_axis, self.homing, self.home_t0 = axis, "seeking", self.now()
        travel = 400 if axis == "yaw" else s["home_travel"]
        if self.trig(axis):  # already on the sensor: move away first
            ax.move_to(ax.pos - d * s["home_backoff"] * 3, s["home_fast"], s["home_fast"] * 4)
            self.homing = "clearing switch"
        else:
            ax.move_to(ax.pos + d * travel, s["home_fast"], s["home_fast"] * 4)

    def homing_fail(self, why):
        getattr(self, self.home_axis).stop()
        self.homing, self.home_queue = "", []
        self.error = "%s homing failed: %s" % (self.home_axis, why)

    def homing_tick(self):
        s, a = self.s, self.home_axis
        ax, d, on = getattr(self, a), self.home_dir(a), self.trig(a)
        home = s["yaw_home_deg"] if a == "yaw" else s["pitch_home_deg"]
        if self.now() - self.home_t0 > s["home_timeout_s"] / self.fast:
            self.homing_fail("timeout")
        elif self.homing == "clearing switch":
            if not on:
                ax.target, ax.v = ax.pos, 0
                ax.move_to(ax.pos - d * s["home_backoff"], s["home_fast"], s["home_fast"] * 4)
                self.homing = "backing off"
            elif not ax.running():
                self.homing_fail("sensor still triggered after moving away (wire broken? NC switch? polarity setting?)")
        elif self.homing == "seeking" and on:
            ax.pos = ax.target = home
            ax.v = 0
            if a == "yaw":
                self.yaw_slip = 0.0  # the step count now matches the platter
            ax.move_to(ax.pos - d * s["home_backoff"], s["home_fast"], s["home_fast"] * 4)
            self.homing = "backing off"
        elif self.homing == "seeking" and not ax.running():
            self.homing_fail("sensor not found within %.0f deg" % (400 if a == "yaw" else s["home_travel"]))
        elif self.homing == "backing off" and not ax.running():
            if on:
                self.homing_fail("sensor did not release after back-off")
            else:
                ax.move_to(ax.pos + d * (2 * s["home_backoff"] + 2), s["home_slow"], s["home_slow"] * 10)
                self.homing = "re-approaching"
        elif self.homing == "re-approaching" and on:
            ax.pos = ax.target = home
            ax.v = 0
            if a == "yaw":
                self.yaw_homed, self.yaw_slip = True, 0.0
                ax.move_to(0, s["yaw_speed"], s["yaw_accel"])  # yaw 0 faces the camera
            else:
                self.homed = True
                ax.move_to(s["pitch_park_deg"], s["pitch_speed"], s["pitch_accel"])
            self.error = ""
            self.homing = "parking"
        elif self.homing == "re-approaching" and not ax.running():
            self.homing_fail("sensor not found on slow re-approach")
        elif self.homing == "parking" and not ax.running():
            self.homing = ""
            if self.home_queue:
                self.begin_axis(self.home_queue.pop(0))

    def release(self, pitch, yaw):
        """motion::release: drivers off without the E-stop latch; the axis must be homed again."""
        if self.homing or self.yaw.running() or self.pitch.running():
            return False, "stop first: still moving"
        if yaw:
            self.yaw_homed = False
        if pitch:
            self.homed = False
        return True, "%s off (not an E-stop): turn by hand, then home again" % (
            "both drivers" if pitch and yaw else "pitch driver" if pitch else "yaw driver")

    def level_here(self):
        """motion::levelPitchHere: the platter is level now, so pitch = 0 and pitch_home_deg follows."""
        if not self.homed:
            return False, "home pitch first"
        if self.homing or self.pitch.running():
            return False, "pitch is moving"
        p = self.pitch.pos
        if abs(p) > 10:
            return False, "more than 10 deg from 0: jog near level first"
        new = self.s["pitch_home_deg"] - p
        self.s["pitch_home_deg"] = new
        self.pitch.pos = self.pitch.target = 0.0
        self.homed = True
        return True, "pitch is level here: pitch_home_deg %.2f (was %.2f)" % (new, new + p)

    def begin_running(self):
        y = self.yaw.pos
        self.stops = plan_stops(self.prof, round(y / 360) * 360)
        self.idx, self.shots_here, self.sub = 0, 0, "move"
        self.scan.update(state="running", reason="")
        self.update_eta()

    def update_eta(self):
        self.eta = estimate(self.prof, self.stops, self.idx, self.pitch.pos, self.yaw.pos) / self.fast
        self.eta_stamp = self.now()

    # ---- simulation tick ----
    def tick(self, dt):
        with self.lock:
            sdt = dt * self.fast
            self.yaw.step(sdt)
            self.pitch.step(sdt)
            s = self.s
            if self.homing:
                self.homing_tick()
            # yaw lost-steps check (motion.cpp safetyLoop): sensor seen far from yaw_home_deg
            ysw = self.yaw_switch()
            if ysw and not self.yaw_sw_prev and self.yaw_homed and not self.homing and \
                    abs(wrap180(self.yaw.pos - s["yaw_home_deg"])) > 30:
                self.yaw_homed = False
                self.error = "yaw home seen at yaw %.1f deg: yaw lost steps, home again" % self.yaw.pos
            self.yaw_sw_prev = ysw
            st = self.scan["state"]
            if st == "homing" and not self.homing:
                if self.all_homed():
                    self.begin_running()
                else:
                    self.abort(self.error or "homing failed")
            elif st == "running":
                self.scan_step()

    def scan_step(self):
        p, now = self.prof, self.now()
        if not self.scan["dry"] and not self.ble:
            self.yaw.stop()
            self.pitch.stop()
            self.scan.update(state="paused", reason="phone disconnected: reconnect, then resume")
            return
        pitch, yaw, _, _ = self.stops[self.idx]
        if self.sub == "move":
            self.pitch.move_to(pitch, p["pitch_speed"], p["pitch_accel"])
            self.yaw.move_to(yaw, p["yaw_speed"], p["yaw_accel"])
            self.sub = "wait"
        elif self.sub == "wait" and not self.yaw.running() and not self.pitch.running():
            self.sub, self.t_sub = "settle", now
        elif self.sub == "settle" and now - self.t_sub >= p["settle_ms"] / 1000 / self.fast:
            self.sub = "shoot"
        elif self.sub == "shoot":
            self.shots += 1
            self.shots_here += 1
            if not self.scan["dry"]:
                self.presses += 1
            self.sub, self.t_sub = "post", now
        elif self.sub == "post" and now - self.t_sub >= (p["post_shot_ms"] + self.s["shutter_ms"]) / 1000 / self.fast:
            if self.shots_here < p["shots"]:
                self.sub = "shoot"
            else:
                self.idx += 1
                if self.idx >= len(self.stops):
                    self.scan.update(state="done", reason="%d shots" % self.shots)
                    self.t_end = now
                    self.yaw.move_to(round(self.yaw.pos / 360) * 360, self.s["yaw_speed"], self.s["yaw_accel"])
                    self.pitch.move_to(self.s["pitch_park_deg"], self.s["pitch_speed"], self.s["pitch_accel"])
                else:
                    self.shots_here, self.sub = 0, "move"
                    self.update_eta()

    # ---- commands (same names and replies as firmware/src/commands.cpp) ----
    def run(self, req):
        with self.lock:
            ok, msg, extra = self._run(req)
            out = {"cmd": req.get("cmd", ""), "ok": ok, "msg": msg}
            out.update(extra)
            return out

    def _run(self, r):
        c, s = r.get("cmd", ""), self.s
        busy = self.active() or self.yaw.running() or self.pitch.running() or bool(self.homing)
        profs = lambda: {"profiles": {"default": s["default_profile"], "profiles": copy.deepcopy(self.profiles)}}
        if c in ("estop", "stop!"):
            self.do_estop(r.get("reason", "E-stop (command)"))
            return True, "E-stop: drivers off", {}
        if c == "clear_estop":
            self.estop, self.estop_reason = False, ""
            return True, "E-stop cleared: home before moving pitch", {}
        if c == "stop":
            if self.active():
                self.abort("stopped")
            if self.homing:
                self.homing, self.home_queue, self.error = "", [], "homing cancelled"
            self.yaw.stop()
            self.pitch.stop()
            return True, "stopping", {}
        if c in ("home", "jog", "goto", "zero", "release", "level_here") and self.active():
            return False, "not while a scan is running", {}
        if c == "home":
            ax = str(r.get("axis") or "all")
            ok, m = self.start_homing(ax not in ("yaw", "y"), ax not in ("pitch", "p"))
            return ok, m, {}
        if c in ("jog", "goto"):
            if self.estop:
                return False, "E-stop active: clear it first", {}
            if self.homing:
                return False, "busy homing", {}
            if c == "jog":
                ax, deg = str(r.get("axis", "")), r.get("deg")
                if not ax or deg is None:
                    return False, "usage: jog y|p <deg>", {}
                if ax[0] in "yY":
                    self.yaw.move_to(self.yaw.target + deg, s["yaw_speed"], s["yaw_accel"])
                    return True, "jogging", {}
                r = {"pitch": self.pitch.target + deg}
            msg = "moving"
            if "pitch" in r:
                if not self.homed:
                    return False, "pitch not homed: run home first", {}
                t = max(s["pitch_min"], min(s["pitch_max"], r["pitch"]))
                if t != r["pitch"]:
                    msg = "pitch clamped to %.1f" % t
                self.pitch.move_to(t, s["pitch_speed"], s["pitch_accel"])
            if "yaw" in r:
                self.yaw.move_to(r["yaw"], s["yaw_speed"], s["yaw_accel"])
            return True, msg, {}
        if c == "release":
            ax = str(r.get("axis") or "all")
            return (*self.release(ax not in ("yaw", "y"), ax not in ("pitch", "p")), {})
        if c == "level_here":
            return (*self.level_here(), {})
        if c == "zero":
            self.yaw.pos = self.yaw.target = 0
            self.yaw_homed = False  # a hand-set zero, not the sensor's
            return True, "yaw zeroed", {}
        if c == "scan_start":
            if self.active():
                return False, "a scan is already running", {}
            if self.estop:
                return False, "E-stop active", {}
            name = r.get("profile") or s["default_profile"]
            p = next((x for x in self.profiles if x["name"].lower() == name.lower()), None)
            if not p:
                return False, "no profile '%s'" % name, {}
            dry = bool(r.get("dry"))
            if not dry and not self.ble:
                return False, "phone not connected over Bluetooth (or use a dry run)", {}
            self.prof = p
            self.scan.update(profile=p["name"], dry=dry, reason="")
            self.shots, self.total = 0, len(plan_stops(p)) * p["shots"]
            self.t_start, self.t_end = self.now(), 0
            self.stops = []
            if not self.all_homed():
                ok, m = self.start_homing()
                if not ok:
                    return False, m, {}
                self.scan.update(state="homing", reason="homing first")
                self.eta = estimate(p, plan_stops(p), 0, self.pitch.pos, 0) / self.fast
                self.eta_stamp = self.now()
                return True, "homing, then scanning '%s'" % p["name"], {}
            self.begin_running()
            return True, "scanning '%s'%s" % (p["name"], " (dry run)" if dry else ""), {}
        if c == "pause":
            if self.scan["state"] != "running":
                return False, "not running", {}
            self.yaw.stop()
            self.pitch.stop()
            self.scan.update(state="paused", reason="paused by user")
            return True, "paused", {}
        if c == "resume":
            if self.scan["state"] != "paused":
                return False, "not paused", {}
            if not self.scan["dry"] and not self.ble:
                return False, "phone still not connected", {}
            if self.estop or not self.all_homed():
                return False, "can't resume: E-stop or not homed", {}
            self.scan.update(state="running", reason="")
            self.sub = "move"
            self.update_eta()
            return True, "resumed", {}
        if c == "abort":
            if not self.active():
                return False, "no scan running", {}
            self.abort("aborted by user")
            return True, "aborted", {}
        if c == "scan_reset":
            if not self.active():
                self.scan.update(state="idle", reason="")
            return True, "ok", {}
        if c == "shutter":
            if not self.ble:
                return False, "no phone connected", {}
            self.presses += 1
            return True, "click", {}
        if c == "get_settings":
            return True, "ok", {"settings": dict(s), "schema": [
                dict(key=k, type=t, min=lo, max=hi, help=h) if t in ("float", "int") else dict(key=k, type=t, help=h)
                for (k, t, lo, hi, h, _) in SCHEMA]}
        if c == "set":
            if busy:
                return False, "not while moving", {}
            vals = r.get("values") or {r.get("key", ""): r.get("value")}
            errs = []
            for k, v in vals.items():
                d = next((x for x in SCHEMA if x[0] == k), None)
                if not d:
                    errs.append("unknown setting '%s'" % k)
                    continue
                if d[1] == "string":
                    s[k] = str(v)
                elif d[1] == "bool":
                    s[k] = v in (True, 1, "1", "true", "on")
                else:
                    try:
                        v = float(v)
                    except (TypeError, ValueError):
                        errs.append("'%s' is not a number" % v)
                        continue
                    if not d[2] <= v <= d[3]:
                        errs.append("%s must be %g..%g" % (k, d[2], d[3]))
                        continue
                    s[k] = int(v) if d[1] == "int" else v
                if k == "pitch_home_deg" and self.homed and not self.homing:
                    self.homed = False  # the reported pitch is wrong until the next homing
                    self.error = "pitch_home_deg changed: home again"
                if k in ("yaw_invert", "yaw_home", "yaw_home_deg", "yaw_home_dir"):
                    self.yaw_homed = False
            return not errs, "; ".join(errs) or "settings saved", {"settings": dict(s)}
        if c == "settings_reset":
            self.s = {k: d for (k, _, _, _, _, d) in SCHEMA}
            self.yaw_homed = False
            return True, "settings reset to defaults", {}
        if c == "get_profiles":
            return True, "ok", profs()
        if c == "profile_save":
            p = dict(builtin_profiles()[1])
            p.update(r.get("profile") or {})
            err = validate(p, s)
            if err:
                return False, err, profs()
            i = next((i for i, x in enumerate(self.profiles) if x["name"].lower() == p["name"].lower()), None)
            if i is None:
                if len(self.profiles) >= 12:
                    return False, "too many profiles (max 12)", profs()
                self.profiles.append(p)
            else:
                self.profiles[i] = p
            return True, "profile '%s' saved" % p["name"], profs()
        if c == "profile_delete":
            n = r.get("name", "")
            if len(self.profiles) == 1:
                return False, "can't delete the last profile", profs()
            before = len(self.profiles)
            self.profiles = [x for x in self.profiles if x["name"].lower() != n.lower()]
            if len(self.profiles) == before:
                return False, "no profile '%s'" % n, profs()
            if s["default_profile"].lower() == n.lower():
                s["default_profile"] = self.profiles[0]["name"]
            return True, "deleted '%s'" % n, profs()
        if c == "profile_default":
            n = r.get("name", "")
            p = next((x for x in self.profiles if x["name"].lower() == n.lower()), None)
            if not p:
                return False, "no profile '%s'" % n, profs()
            s["default_profile"] = p["name"]
            return True, "default_profile saved", profs()
        if c == "profiles_restore":
            for b in builtin_profiles():
                i = next((i for i, x in enumerate(self.profiles) if x["name"] == b["name"]), None)
                if i is None:
                    self.profiles.append(b)
                else:
                    self.profiles[i] = b
            return True, "built-in profiles restored", profs()
        if c == "status":
            return True, "ok", {"status": self.status()}
        if c == "drivers":
            return True, "ok", {"drivers": self.status()["drivers"]}
        if c == "reboot":
            return True, "rebooting (simulated)", {}
        if c == "sim_ble":
            self.ble = not self.ble
            return True, "fake phone %s" % ("connected" if self.ble else "disconnected"), {}
        if c == "sim_switch":
            if str(r.get("axis", "")).startswith("y"):
                self.stuck_yaw_switch = not self.stuck_yaw_switch
                return True, "yaw home sensor stuck: %s" % self.stuck_yaw_switch, {}
            self.stuck_switch = not self.stuck_switch
            return True, "home switch stuck: %s" % self.stuck_switch, {}
        if c == "sim_slip":
            self.yaw_slip += 45
            return True, "platter slipped 45 deg", {}
        return False, "unknown command '%s'" % c, {}

    def status(self):
        with self.lock:
            sc, now = self.scan, self.now()
            have = bool(self.stops) and sc["state"] != "idle"
            i = min(self.idx, len(self.stops) - 1) if self.stops else 0
            per_ring = stops_in_ring(self.prof, self.stops[i][2] if have else 0) if self.prof else 0
            eta = 0
            if sc["state"] in ("running", "homing"):
                eta = max(0, self.eta - (now - self.eta_stamp))
            elif sc["state"] == "paused":
                eta = self.eta
            end = now if self.active() else self.t_end
            state = sc["state"]
            if not self.active() and self.homing:
                state = "homing"
            enabled = not self.estop
            drv = lambda axis, addr, on: dict(axis=axis, addr=addr, comm=True, configured=True, version=0x21,
                                              ifcnt=12, gconf="0x000001C0", drv_status="0x80100000" if on else "0x80000000",
                                              ot=False, otpw=False, s2g=False, ol=False, stst=True, cs=16 if on else 0,
                                              resets=0, enabled=on)
            return {
                "state": state, "estop": self.estop, "estop_reason": self.estop_reason, "error": self.error,
                "homed": self.homed, "yaw_homed": self.yaw_homed, "all_homed": self.all_homed(),
                "yaw_home": self.s["yaw_home"], "homing": self.homing, "moving": self.yaw.running() or self.pitch.running(),
                "yaw": round(self.yaw.pos, 2), "pitch": round(self.pitch.pos, 2),
                "yaw_target": round(self.yaw.target, 2), "pitch_target": round(self.pitch.target, 2),
                "home_switch": self.switch(), "yaw_home_switch": self.yaw_switch(), "estop_button": False,
                "pitch_min": self.s["pitch_min"], "pitch_max": self.s["pitch_max"],
                "ble": {"connected": self.ble, "linked": self.ble, "peer": "aa:bb:cc:dd:ee:ff" if self.ble else "",
                        "shots": self.presses},
                "wifi": {"mode": "sta", "ssid": "simulator", "ip": "127.0.0.1", "rssi": -55, "connected": True,
                         "host": "scanrig.local"},
                "drivers": [drv("yaw", 0, enabled and (self.active() or self.yaw.running())),
                            drv("pitch", 1, enabled and self.homed)],
                "scan": {"state": sc["state"], "reason": sc["reason"], "profile": sc["profile"], "dry": sc["dry"],
                         "ring": self.stops[i][2] + 1 if have else 0,
                         "rings": len(self.prof["rings"]) if self.prof else 0,
                         "stop": self.stops[i][3] + 1 if have else 0, "stops": per_ring,
                         "shots": self.shots, "total_shots": self.total,
                         "elapsed_s": int(end - self.t_start) if self.t_start and sc["state"] != "idle" else 0,
                         "eta_s": round(eta)},
                "uptime_s": int(now - self.t0), "heap": 123456, "fw": "0.3.0-sim", "api": 3, "drivers_ok": True,
            }


# -------------------------------------------------------------- websocket --

def ws_recv(sock):
    """Read one frame. Returns (opcode, payload) or (None, None) on close."""
    def read(n):
        buf = b""
        while len(buf) < n:
            chunk = sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError
            buf += chunk
        return buf
    b1, b2 = read(2)
    op, masked, n = b1 & 0x0F, b2 & 0x80, b2 & 0x7F
    if n == 126:
        n = struct.unpack(">H", read(2))[0]
    elif n == 127:
        n = struct.unpack(">Q", read(8))[0]
    mask = read(4) if masked else b"\0\0\0\0"
    data = bytes(b ^ mask[i % 4] for i, b in enumerate(read(n)))
    return op, data


def ws_frame(text, op=1):
    data = text.encode() if isinstance(text, str) else text
    n = len(data)
    head = bytes([0x80 | op])
    if n < 126:
        head += bytes([n])
    elif n < 65536:
        head += bytes([126]) + struct.pack(">H", n)
    else:
        head += bytes([127]) + struct.pack(">Q", n)
    return head + data


class Client:
    def __init__(self, sock):
        self.sock, self.lock, self.alive = sock, threading.Lock(), True

    def send(self, text, op=1):
        with self.lock:
            try:
                self.sock.sendall(ws_frame(text, op))
            except OSError:
                self.alive = False


CLIENTS = []
CLIENTS_LOCK = threading.Lock()
RIG = None


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def _cmd(self, req):
        out = RIG.run(req)
        self._send(200 if out["ok"] else 400, json.dumps(out))

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/ws" and self.headers.get("Upgrade", "").lower() == "websocket":
            return self._websocket()
        if path in ("/", "/index.html"):
            with open(INDEX, "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        if path == "/api/status":
            return self._send(200, json.dumps(RIG.status()))
        cmd = {"/api/settings": "get_settings", "/api/profiles": "get_profiles", "/api/drivers": "drivers"}.get(path)
        if cmd:
            return self._cmd({"cmd": cmd})
        self._send(404, "not found", "text/plain")

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return self._send(400, '{"ok":false,"msg":"bad JSON"}')
        path = self.path.split("?")[0]
        if path == "/api/cmd":
            return self._cmd(body)
        if path == "/api/settings":
            return self._cmd({"cmd": "set", "values": body})
        if path == "/api/profiles/default":
            return self._cmd({"cmd": "profile_default", "name": body.get("name", "")})
        if path == "/api/profiles":
            return self._cmd({"cmd": "profile_save", "profile": body})
        if path == "/api/estop":
            return self._cmd({"cmd": "estop"})
        self._send(404, "not found", "text/plain")

    def do_DELETE(self):
        from urllib.parse import parse_qs, urlparse
        u = urlparse(self.path)
        if u.path == "/api/profiles":
            return self._cmd({"cmd": "profile_delete", "name": parse_qs(u.query).get("name", [""])[0]})
        self._send(404, "not found", "text/plain")

    def _websocket(self):
        key = self.headers["Sec-WebSocket-Key"]
        accept = base64.b64encode(hashlib.sha1((key + WS_GUID).encode()).digest()).decode()
        self.send_response(101, "Switching Protocols")
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", accept)
        self.end_headers()
        self.wfile.flush()
        client = Client(self.connection)
        with CLIENTS_LOCK:
            CLIENTS.append(client)
        client.send(json.dumps(dict(RIG.status(), type="status")))
        try:
            while client.alive:
                op, data = ws_recv(self.connection)
                if op == 8:  # close
                    client.send(b"", 8)
                    break
                if op == 9:  # ping
                    client.send(data, 10)
                    continue
                if op != 1:
                    continue
                try:
                    req = json.loads(data)
                except ValueError:
                    client.send('{"type":"result","ok":false,"msg":"bad JSON"}')
                    continue
                out = RIG.run(req)
                out["type"] = "result"
                if "id" in req:
                    out["id"] = req["id"]
                client.send(json.dumps(out))
                client.send(json.dumps(dict(RIG.status(), type="status")))
        except (ConnectionError, OSError):
            pass
        finally:
            client.alive = False
            with CLIENTS_LOCK:
                if client in CLIENTS:
                    CLIENTS.remove(client)
        self.close_connection = True


def sim_loop():
    last = time.time()
    last_push = 0
    while True:
        time.sleep(0.02)
        now = time.time()
        RIG.tick(now - last)
        last = now
        if now - last_push >= 0.2:
            last_push = now
            msg = json.dumps(dict(RIG.status(), type="status"))
            with CLIENTS_LOCK:
                clients = list(CLIENTS)
            for c in clients:
                c.send(msg)


def main():
    global RIG
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--host", default="127.0.0.1", help="use 0.0.0.0 to reach it from a phone")
    ap.add_argument("--fast", type=float, default=1.0, help="time speed-up for motion and waits")
    args = ap.parse_args()
    RIG = Rig(max(0.1, args.fast))
    threading.Thread(target=sim_loop, daemon=True).start()
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    srv.daemon_threads = True
    print("ScanRig simulator: http://%s:%d/  (Ctrl+C to stop)" % (args.host, args.port))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
