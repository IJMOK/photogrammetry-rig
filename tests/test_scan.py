"""Tests for tools/scan.py: pure logic only. No rig, no phone, no network:
the rig is a fake firmware behind Rig(transport=...), adb is a fake runner."""
import io
import json
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import scan  # noqa: E402

PIL = pytest.importorskip("PIL")
from PIL import Image, ImageFilter, TiffImagePlugin  # noqa: E402

PROFILE_KEYS = {"name", "rings", "yaw_step", "ring_steps", "settle_ms", "post_shot_ms", "shots", "serpentine",
                "yaw_speed", "yaw_accel", "pitch_speed", "pitch_accel"}  # rigcore profileToJson


# ------------------------------------------------------------------ fake firmware
class FakeFirmware:
    """Enough of firmware/src/commands.cpp to drive Rig: status, settings, profiles, cmd."""

    def __init__(self, homed=False, yaw_home=False, old_fw=False):
        self.homed, self.yaw_homed, self.yaw_home, self.old_fw = homed, homed and yaw_home, yaw_home, old_fw
        self.pitch = self.yaw = 0.0
        self.estop = False
        self.settings = {"pitch_home_deg": 90.0, "yaw_home_deg": 0.0, "yaw_invert": False}
        self.profiles = [dict(scan.PROFILE_DEFAULTS),
                         {**scan.PROFILE_DEFAULTS, "name": "quick", "rings": [0.0, 30.0], "yaw_step": 20.0}]
        self.default = "standard"
        self.cmds = []

    def status(self):
        s = {"fw": "0.1.0" if self.old_fw else "0.3.0", "state": "idle", "homed": self.homed, "estop": self.estop,
             "estop_reason": "", "error": "", "homing": "", "moving": False, "yaw": self.yaw, "pitch": self.pitch,
             "yaw_target": self.yaw, "pitch_target": self.pitch, "home_switch": False, "estop_button": False,
             "pitch_min": -45, "pitch_max": 90, "ble": {"connected": False, "peer": ""},
             "wifi": {"mode": "sta", "ip": "192.168.0.240", "ssid": "home", "rssi": -60, "connected": True},
             "drivers": [{"axis": a, "comm": True, "configured": True, "ot": False, "otpw": False, "s2g": False,
                          "ol": False} for a in ("yaw", "pitch")],
             "scan": {"state": "idle"}}
        if not self.old_fw:
            s.update({"yaw_homed": self.yaw_homed, "yaw_home": self.yaw_home, "yaw_home_switch": False,
                      "all_homed": self.homed and (not self.yaw_home or self.yaw_homed)})
        return s

    def __call__(self, method, path, body):
        if path == "/api/status":
            return self.status()
        if path == "/api/settings":
            return {"settings": dict(self.settings)}
        if path == "/api/profiles":
            return {"profiles": {"default": self.default, "profiles": self.profiles}}
        assert path == "/api/cmd" and method == "POST"
        self.cmds.append(body)
        c = body["cmd"]
        if c == "home":
            ax = body.get("axis", "all")
            if ax != "yaw":
                self.homed, self.pitch = True, 0.0
            if ax != "pitch" and self.yaw_home:
                self.yaw_homed, self.yaw = True, 0.0
        elif c == "goto":
            self.yaw = body.get("yaw", self.yaw)
            self.pitch = body.get("pitch", self.pitch)
        elif c == "jog":
            if body["axis"] == "yaw":
                self.yaw += body["deg"]
            else:
                self.pitch += body["deg"]
        elif c == "set":
            self.settings[body["key"]] = body["value"]
        elif c == "profile_save":
            self.profiles.append(body["profile"])
        elif c == "profile_default":
            self.default = body["name"]
        elif c not in ("stop", "zero"):
            return {"ok": False, "msg": f"unknown command '{c}'"}
        return {"ok": True, "msg": "ok"}


def fake_rig(**kw):
    fw = FakeFirmware(**kw)
    return scan.Rig("http://fake", transport=fw), fw


# ------------------------------------------------------------------ plan maths
def cam(**kw):
    return scan.camera_params({"name": "test phone"}, hfov=kw.pop("hfov", 66.0), **kw)


def test_fill_distance_inverts_fill_at():
    t = math.tan(math.radians(25))
    for fill in (0.6, 0.7, 0.8):
        d = scan.fill_distance(40, t, fill)
        assert scan.fill_at(40, d, t) == pytest.approx(fill)


def test_camera_params_from_dfov_zoom_and_orientation():
    c = scan.camera_params({"name": "x"}, dfov=80)            # 4:3 default
    assert c["hfov"] == pytest.approx(2 * math.degrees(math.atan(math.tan(math.radians(40)) * 0.8)))
    assert c["hfov"] > c["vfov"]
    z = scan.camera_params({"name": "x"}, dfov=80, zoom=2)
    assert z["tan_h"] == pytest.approx(c["tan_h"] / 2)
    p = scan.camera_params({"name": "x"}, dfov=80, orientation="portrait")
    assert p["tan_h"] == pytest.approx(c["tan_v"]) and p["image_px"][0] < p["image_px"][1]


def test_camera_params_profile_and_spec_fallback():
    c = scan.camera_params({"name": "x", "camera": {"hfov_deg": 70, "close_focus_mm": 120}})
    assert c["hfov"] == pytest.approx(70) and c["close_focus_mm"] == 120
    spec = scan.camera_params({"name": "Google Pixel 8a, bare"})
    assert "spec sheet" in spec["source"] and spec["focal_mm"] == pytest.approx(5.5, abs=0.2)
    with pytest.raises(ValueError):
        scan.camera_params({"name": "unknown phone"})


def test_real_phone_profile_loads():
    prof, path = scan.load_phone_profile("pixel_8a_bare")
    if path is None:
        pytest.skip("no cad/phones/pixel_8a_bare.json")
    assert scan.camera_params(prof)["hfov"] > 50


def test_image_shift_step_smaller_for_more_overlap():
    t = math.tan(math.radians(33))
    a = scan.image_shift_step(40, 150, t, 0.7)
    b = scan.image_shift_step(40, 150, t, 0.85)
    assert 0 < b < a <= 90


def test_plan_wing_shape_and_firmware_rules():
    res = scan.plan_scan((76, 31, 5), cam(), overlap=0.75, fill=0.7, rail=(150, 400))
    p = res["profile"]
    assert set(p) == PROFILE_KEYS
    assert scan.validate_profile(p) == [] and res["profile_errors"] == []
    n = round(360 / p["yaw_step"])                          # what the firmware will compute
    assert n == res["stops_per_ring"] and n * p["yaw_step"] == pytest.approx(360, abs=0.01)
    assert p["yaw_step"] <= 0.25 * 48 + 1e-9                  # matching-window rule at 75 %
    assert p["rings"][0] == -30 and p["rings"][-1] == 60 and len(p["rings"]) <= scan.MAX_RINGS
    gaps = [b - a for a, b in zip(p["rings"], p["rings"][1:])]
    assert max(gaps) <= 12.05
    assert res["shots"] == scan.total_shots(p) == res["ideal_shots"] < len(p["rings"]) * n   # per-ring steps
    assert 150 <= res["distance"] <= 400
    assert res["eta_s"] == round(scan.estimate_seconds(p))
    json.dumps(res)                                           # all serialisable


def test_plan_recommends_fill_distance_when_it_fits():
    c = cam()
    res = scan.plan_scan((200, 100, 100), c, fill=0.7, rail=(150, 600))
    assert res["fill"] == pytest.approx(0.7, abs=0.01)
    assert res["distance"] == pytest.approx(res["fill_distance"], abs=0.1)


def test_plan_clamps_to_rail_and_warns():
    res = scan.plan_scan((20, 10, 5), cam(), rail=(150, 400))
    assert res["distance"] == 150 and res["fill"] < 0.6
    assert any("can't come closer" in w for w in res["warnings"])


def test_plan_more_overlap_more_photos():
    lo = scan.plan_scan((76, 31, 5), cam(), overlap=0.7)
    hi = scan.plan_scan((76, 31, 5), cam(), overlap=0.8)
    assert hi["shots"] > lo["shots"] and hi["yaw_step"] < lo["yaw_step"]


def test_plan_ring_limit_and_top_ring():
    res = scan.plan_scan((76, 31, 5), cam(), overlap=0.95, pitch_range=(-45, 89), top=True)
    assert len(res["rings"]) == scan.MAX_RINGS and res["rings"][-1] == 90.0
    assert any("firmware takes" in w for w in res["warnings"])
    assert res["per_ring"][-1]["stops"] == 4                 # top-down: 90 deg steps would do


def test_plan_clips_pitch_to_limits_and_uses_base_timing():
    res = scan.plan_scan((50, 50, 50), cam(), pitch_range=(-60, 60), limits=(-40, 80),
                         base={"settle_ms": 800, "post_shot_ms": 900, "name": "ignored"})
    assert res["rings"][0] == -40 and any("clipped" in w for w in res["warnings"])
    assert res["profile"]["settle_ms"] == 800 and res["profile"]["post_shot_ms"] == 900


def test_dof_and_warning():
    near, far = scan.depth_of_field(150, 5.5, 1.89, 0.0036)
    assert near < 150 < far
    assert scan.depth_of_field(10000, 5.5, 1.89, 0.0036)[1] == float("inf")
    res = scan.plan_scan((76, 31, 5), scan.camera_params({"name": "Pixel 8a"}))
    assert res["dof"] and not res["dof"]["ok"] and any("depth of field" in w for w in res["warnings"])


def test_estimate_seconds_matches_rigcore():
    p = {**scan.PROFILE_DEFAULTS, "rings": [0.0], "yaw_step": 90.0}
    # 4 stops; 3 moves of 90 deg at 30 deg/s, 60 deg/s^2 = 3.5 s each; per stop 0.5 + 0.12 + 1.5
    assert scan.estimate_seconds(p) == pytest.approx(4 * 2.12 + 3 * 3.5)
    assert scan.move_time_s(5, 30, 60) == pytest.approx(2 * math.sqrt(5 / 60))   # triangular


def test_validate_profile_catches_firmware_rejections():
    good = dict(scan.PROFILE_DEFAULTS)
    assert scan.validate_profile(good) == []
    assert scan.validate_profile({**good, "name": "bad/name"})
    assert scan.validate_profile({**good, "name": "x" * 25})
    assert scan.validate_profile({**good, "rings": list(range(13))})
    assert scan.validate_profile({**good, "rings": [-50.0]})
    assert scan.validate_profile({**good, "yaw_step": 0.5})
    assert scan.validate_profile({**good, "shots": 11})


def test_plan_stops_serpentine():
    stops = scan.plan_stops({"rings": [0, 30], "yaw_step": 90})
    assert [s[1] for s in stops] == [0, 90, 180, 270, 270, 180, 90, 0]


def test_parse_size():
    ns = type("A", (), {"size": "76x31x5", "len": None, "w": None, "h": None})
    assert scan.parse_size(ns) == (76, 31, 5)
    ns.size = "76"
    assert scan.parse_size(ns) == (76, 0, 0)


def test_plan_command_writes_and_uploads(tmp_path, capsys):
    rig, fw = fake_rig()
    out = tmp_path / "p.json"
    rc = scan.main(["plan", "--size", "76x31x5", "--hfov", "66", "--name", "wing", "--out", str(out),
                    "--upload", "--make-default"], rig=rig)
    assert rc == 0
    prof = json.loads(out.read_text())
    assert set(prof) == PROFILE_KEYS and prof["name"] == "wing"
    assert fw.profiles[-1] == prof and fw.default == "wing"


# ------------------------------------------------------------------ EXIF and image checks
def jpeg(path, img, exif=None, quality=95):
    kw = {"exif": exif} if exif is not None else {}
    img.save(path, "JPEG", quality=quality, **kw)
    return path


def make_exif(focal=5.43, et=(1, 60), iso=100):
    e = Image.Exif()
    e[0x010F], e[0x0110] = "Google", "Pixel 8a"
    ifd = e.get_ifd(0x8769)
    ifd[0x920A] = TiffImagePlugin.IFDRational(int(focal * 100), 100)
    ifd[0x829A] = TiffImagePlugin.IFDRational(*et)
    ifd[0x8827] = iso
    ifd[0xA405] = 26
    return e


def scene(seed=0, size=(320, 240), bright=200):
    """Dark background with a lit, detailed object in the middle."""
    import random
    rnd = random.Random(seed)
    img = Image.new("L", size, 10)
    w, h = size
    px = img.load()
    for y in range(h // 4, 3 * h // 4):
        for x in range(w // 4, 3 * w // 4):
            px[x, y] = rnd.randint(bright - 80, bright)
    return img.convert("RGB")


@pytest.fixture
def small_ok(monkeypatch):
    monkeypatch.setattr(scan, "MIN_BYTES", 100)


def test_read_exif_roundtrip(tmp_path):
    p = jpeg(tmp_path / "a.jpg", scene(), make_exif())
    ex = scan.read_exif(p.read_bytes())
    assert ex["model"] == "Pixel 8a" and ex["iso"] == 100 and ex["focal_length_35mm"] == 26
    assert ex["focal_length"] == pytest.approx(5.43) and ex["exposure_time"] == pytest.approx(1 / 60)
    assert scan.read_exif(jpeg(tmp_path / "b.jpg", scene()).read_bytes()) is None
    assert scan.read_exif(b"not a jpeg") is None


def test_check_image_good(tmp_path, small_ok):
    r = scan.check_image(jpeg(tmp_path / "a.jpg", scene(), make_exif()))
    assert r["level"] == scan.PASS, r["flags"]
    assert r["sharpness"] > 0 and r["p99"] > 150 and len(r["dhash"]) == 16


def test_check_image_flags(tmp_path):
    tiny = jpeg(tmp_path / "t.jpg", scene())
    r = scan.check_image(tiny)
    codes = {f["code"] for f in r["flags"]}
    assert "tiny" in codes and "no_exif" in codes and r["level"] == scan.FAIL

    data = (tmp_path / "t.jpg").read_bytes()
    cut = tmp_path / "cut.jpg"
    cut.write_bytes(data[: len(data) // 2])
    assert "truncated" in {f["code"] for f in scan.check_image(cut)["flags"]}


def test_check_image_exposure(tmp_path, small_ok):
    blown = Image.new("RGB", (200, 150), (255, 255, 255))
    assert "clipped" in {f["code"] for f in scan.check_image(jpeg(tmp_path / "w.jpg", blown, make_exif()))["flags"]}
    dark = scene(bright=60)
    assert "dark" in {f["code"] for f in scan.check_image(jpeg(tmp_path / "d.jpg", dark, make_exif()))["flags"]}


def test_laplacian_blur_is_lower():
    sharp = scene().convert("L")
    soft = sharp.filter(ImageFilter.GaussianBlur(3))
    assert scan.laplacian_var(soft) < 0.2 * scan.laplacian_var(sharp)


def make_scan(tmp_path, n=8):
    d = tmp_path / "scan1"
    (d / "images").mkdir(parents=True)
    paths = []
    for i in range(n):
        paths.append(jpeg(d / "images" / f"{i:04d}.jpg", scene(seed=i), make_exif()))
    return d, paths


def test_check_set_blur_duplicate_jump_exif(tmp_path, small_ok):
    d, paths = make_scan(tmp_path)
    jpeg(paths[2], scene(seed=2).filter(ImageFilter.GaussianBlur(4)), make_exif())     # blurred
    paths[5].write_bytes(paths[4].read_bytes())                                       # duplicate
    jpeg(paths[6], scene(seed=6, bright=120), make_exif())                            # darker
    jpeg(paths[7], scene(seed=7), make_exif(focal=2.0))                               # lens changed
    jpeg(paths[3], scene(seed=3), make_exif(et=(1, 30)))                              # exposure unlocked
    rep = scan.check_scan(d)
    by = {Path(r["file"]).name: {f["code"] for f in r["flags"]} for r in rep["images"]}
    assert "blur" in by["0002.jpg"]
    assert "duplicate" in by["0005.jpg"]
    assert "exposure_jump" in by["0006.jpg"]
    assert "focal_length_changed" in by["0007.jpg"]
    assert "exposure_time_changed" in by["0003.jpg"]
    assert not by["0000.jpg"] and not by["0001.jpg"]
    saved = json.loads((d / "check.json").read_text())
    assert saved["summary"]["images"] == 8 and saved["summary"]["fail"] >= 3
    assert saved["consistency"]["focal_length"]["differs"] == ["images/0007.jpg"]


def test_check_set_near_duplicate():
    a = {"file": "a", "sha1": "1", "flags": [], "dhash": "00000000000000ff", "exif": {}}
    b = {"file": "b", "sha1": "2", "flags": [], "dhash": "00000000000000fe", "exif": {}}
    scan.check_set([a, b])
    assert b["flags"][0]["code"] == "near_duplicate" and b["level"] == scan.WARN


def test_check_command_exit_code(tmp_path, small_ok, capsys):
    d, _ = make_scan(tmp_path, 4)
    assert scan.main(["check", str(d)]) == 0
    (d / "images" / "0001.jpg").write_bytes(b"\xff\xd8junk")
    assert scan.main(["check", str(d)]) == 1


def test_shot_report_flags_ultrawide(tmp_path, small_ok):
    e = make_exif()
    e.get_ifd(0x8769)[0xA405] = 13
    r = scan.check_image(jpeg(tmp_path / "u.jpg", scene(), e))
    rep = {c.name: c for c in scan.shot_report(r)}
    assert rep["focal length"].level == scan.FAIL and rep["EXIF"].level == scan.PASS


# ------------------------------------------------------------------ aim
def test_find_object_box_annotate_and_guidance():
    img = Image.new("RGB", (400, 300), (8, 8, 8))
    img.paste((220, 220, 220), (220, 160, 300, 260))         # object right of and below centre
    box = scan.find_object_box(img)
    assert box == pytest.approx((220, 160, 300, 260), abs=2)
    out = scan.annotate(img, box)
    assert out.size == img.size and out.getpixel((200, 10)) == (255, 0, 0)   # vertical crosshair
    c = scan.camera_params({"name": "x"}, hfov=66)
    tips = " ".join(scan.aim_guidance(box, img.size, 200, c))
    assert "lower the camera" in tips and "right of centre" in tips and "closer" in tips
    assert scan.find_object_box(Image.new("RGB", (100, 100))) is None


def test_aim_moves_to_zero(tmp_path):
    rig, fw = fake_rig(homed=False)
    fw.yaw, fw.pitch = 40.0, 0.0

    class Shot:
        serial = "x"

        def screencap(self):
            b = io.BytesIO()
            img = Image.new("RGB", (200, 150), (5, 5, 5))
            img.paste((230, 230, 230), (80, 55, 120, 95))
            img.save(b, "PNG")
            return b.getvalue()

    rc = scan.main(["aim", "--yes", "--no-scrcpy", "--out", str(tmp_path)], rig=rig, phone=Shot())
    assert rc == 0 and fw.homed and fw.yaw == 0 and fw.pitch == 0
    assert (tmp_path / "aim.png").exists() and (tmp_path / "aim_raw.png").exists()


# ------------------------------------------------------------------ rig helpers and calibrate
def test_ensure_homed_uses_all_homed():
    rig, fw = fake_rig(homed=True, yaw_home=True)
    fw.yaw_homed = False                                     # pitch homed, yaw not
    rig.ensure_homed()
    assert fw.cmds[0] == {"cmd": "home", "axis": "all"} and fw.yaw_homed
    rig2, fw2 = fake_rig(homed=True, old_fw=True)            # no all_homed field: fall back to homed
    rig2.ensure_homed()
    assert fw2.cmds == []


def test_stop_sends_stop_not_halt():
    rig, fw = fake_rig()
    rig.stop()
    assert fw.cmds == [{"cmd": "stop"}]
    with pytest.raises(RuntimeError):
        rig.cmd(cmd="halt")                                   # the HTTP API has no 'halt'


def test_calibrate_yes_path_needs_no_input(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda *a: pytest.fail("prompted despite --yes"))
    rig, fw = fake_rig()
    rc = scan.main(["calibrate", "sensors", "home", "level", "yaw", "lock", "--yes", "--pitch-offset", "0.5"],
                   rig=rig)
    assert rc == 0 and fw.homed
    assert fw.settings["pitch_home_deg"] == pytest.approx(89.5)
    assert {"cmd": "jog", "axis": "yaw", "deg": 90} in fw.cmds
    assert "Camera2" in capsys.readouterr().out


# ------------------------------------------------------------------ doctor
def test_grade_rig_good_and_bad():
    fw = FakeFirmware(homed=True, yaw_home=True)
    good = scan.grade_rig(fw.status())
    assert scan.worst(c.level for c in good) == scan.PASS
    homed = next(c for c in good if c.name == "homed")
    assert "yaw homed" in homed.detail

    fw.yaw_homed = False
    homed = next(c for c in scan.grade_rig(fw.status()) if c.name == "homed")
    assert homed.level == scan.WARN and "yaw not homed" in homed.detail

    s = fw.status()
    s["estop"], s["estop_reason"] = True, "button"
    s["drivers"][1]["comm"] = False
    bad = {c.name: c for c in scan.grade_rig(s)}
    assert bad["E-stop"].level == scan.FAIL and bad["drivers"].level == scan.FAIL and bad["E-stop"].fix

    assert scan.grade_rig(None, "timeout")[0].level == scan.FAIL
    old = {c.name: c for c in scan.grade_rig(FakeFirmware(homed=True, old_fw=True).status())}
    assert old["firmware"].level == scan.WARN
    ble = {c.name: c for c in scan.grade_rig(fw.status(), adb_shutter=False)}
    assert ble["BLE shutter"].level == scan.WARN


ADB_OUT = {
    ("devices", "-l"): "List of devices attached\n192.168.0.50:5555 device product:akita model:Pixel_8a device:akita\n",
    ("getprop", "ro.product.model"): "Pixel 8a\n",
    ("dumpsys", "battery"): "Current Battery Service state:\n  AC powered: false\n  USB powered: true\n  level: 45\n  temperature: 312\n",
    ("df", "-k", "/sdcard"): "Filesystem 1K-blocks Used Available Use% Mounted on\n/dev/fuse 115000000 60000000 55000000 53% /storage/emulated\n",
    ("dumpsys", "power"): "  mWakefulness=Awake\n  mStayOnWhilePluggedInSetting=7\n",
    ("settings", "get", "global", "zen_mode"): "1\n",
    ("settings", "get", "global", "low_power"): "0\n",
    ("pm", "list", "packages"): "package:com.android.chrome\npackage:net.sourceforge.opencamera\n",
    ("dumpsys", "window"): "  mCurrentFocus=Window{1 u0 net.sourceforge.opencamera/net.sourceforge.opencamera.MainActivity}\n",
    ("ls", "/sdcard/DCIM/OpenCamera"): "IMG_1.jpg\n",
}


def fake_adb(table):
    def run(args, timeout=20):
        key = tuple(args[3:]) if args[:1] == ["-s"] else tuple(args)
        if args[:1] == ["connect"]:
            return 0, f"connected to {args[1]}"
        return (0, table[key]) if key in table else (1, "error")
    return run


def test_probe_and_grade_phone_good():
    info = scan.probe_phone(fake_adb(ADB_OUT), "192.168.0.50:5555", "opencamera")
    assert info["state"] == "device" and info["battery"] == {"level": 45, "powered": True, "temp_c": 31.2}
    assert info["free_kb"] == 55000000 and info["installed"]["opencamera"]
    checks = scan.grade_phone(info, "opencamera", "adb")
    assert scan.worst(c.level for c in checks) == scan.PASS, checks


def test_grade_phone_problems():
    t = dict(ADB_OUT)
    t[("devices", "-l")] = "List of devices attached\nABC unauthorized usb:1\n"
    info = scan.probe_phone(fake_adb(t), None, "opencamera")
    c = scan.grade_phone(info, "opencamera", "adb")
    assert c[-1].level == scan.FAIL and "unauthorised" in c[-1].detail

    t = dict(ADB_OUT)
    t[("dumpsys", "battery")] = "  AC powered: false\n  USB powered: false\n  level: 15\n"
    t[("df", "-k", "/sdcard")] = "Filesystem 1K-blocks Used Available Use% Mounted on\n/dev/fuse 1 1 500000 99% /x\n"
    t[("dumpsys", "power")] = "  mWakefulness=Asleep\n  mStayOnWhilePluggedInSetting=0\n"
    t[("pm", "list", "packages")] = "package:com.android.chrome\n"
    t[("settings", "get", "global", "zen_mode")] = "0\n"
    c = {x.name: x for x in scan.grade_phone(scan.probe_phone(fake_adb(t), "192.168.0.50:5555", "opencamera"),
                                             "opencamera", "adb")}
    assert c["battery"].level == scan.FAIL and c["phone storage"].level == scan.FAIL
    assert c["screen on"].level == scan.WARN and c["stay awake"].level == scan.WARN
    assert c["camera app"].level == scan.FAIL and c["do not disturb"].level == scan.WARN

    assert scan.grade_phone(None, "opencamera", None)[0].level == scan.FAIL       # no adb
    missing = scan.probe_phone(fake_adb(ADB_OUT), "10.0.0.9:5555", "opencamera")
    assert scan.grade_phone(missing, "opencamera", "adb")[-1].level == scan.FAIL


def test_grade_pc():
    c = {x.name: x for x in scan.grade_pc(int(500e9), int(1e9), {"scrcpy": "scrcpy.exe", "pillow": True, "numpy": True})}
    assert all(x.level == scan.PASS for x in c.values())
    c = {x.name: x for x in scan.grade_pc(int(0.5e9), int(1e9), {})}
    assert c["PC disk"].level == scan.FAIL and c["scrcpy"].level == scan.WARN and c["Pillow"].level == scan.WARN


def test_run_doctor_all_injected():
    rig, fw = fake_rig(homed=True)
    a = scan.build_parser().parse_args(["doctor", "--phone", "192.168.0.50:5555"])
    checks = scan.run_doctor(rig, a, run=fake_adb(ADB_OUT), adb="adb", disk=int(500e9),
                             which=lambda name: f"C:/bin/{name}.exe")
    names = {c.name for c in checks}
    assert {"rig reachable", "firmware", "drivers", "E-stop", "homed", "BLE shutter", "adb", "phone connected",
            "battery", "phone storage", "screen on", "camera app", "PC disk"} <= names
    assert scan.worst(c.level for c in checks if c.name not in ("Pillow", "numpy")) == scan.PASS

    class Down:
        url = "http://scanrig.local"

        def status(self):
            raise OSError("no route")
    checks = scan.run_doctor(Down(), a, run=fake_adb(ADB_OUT), adb="adb", disk=int(500e9), which=lambda n: None)
    assert checks[0].name == "rig reachable" and checks[0].level == scan.FAIL


# ------------------------------------------------------------------ manifest and scan
def test_build_manifest_shape_and_old_rows():
    st = {"started": "2026-12-09 23:59:50", "profile": {"name": "quick"}, "phone": {"model": "Pixel 8a"},
          "rig": {"fw": "0.2.0"},
          "shots": [{"index": 1, "phone_file": "a.jpg", "ring": 0, "stop": 0, "shot": 0, "yaw": 0.0, "pitch": 0.0,
                     "time": "23:59:55"},
                    {"index": 2, "phone_file": "b.jpg", "ring": 0, "stop": 1, "shot": 0, "yaw": -20.0, "pitch": 0.0,
                     "time": "00:00:05", "file": "images/x.jpg"}]}
    m = scan.build_manifest(st)
    assert set(m) == {"shots", "phone", "profile", "rig"}
    assert all(set(s) == {"file", "yaw", "pitch", "t"} for s in m["shots"])
    assert m["shots"][0]["file"] == "images/0001_r0_y000.00_p+00.00.jpg"
    assert m["shots"][1] == {"file": "images/x.jpg", "yaw": 340.0, "pitch": 0.0, "t": "2026-12-10T00:00:05"}
    assert m["shots"][0]["t"] == "2026-12-09T23:59:55"


def test_run_scan_writes_manifest(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(scan, "SCANS", tmp_path)
    rig, fw = fake_rig(homed=False)
    d = scan.run_scan(rig, scan.FakePhone(), "t1", "quick", False, time_scale=1000,
                      phone_info={"profile": "pixel_8a_bare"}, rig_extra={"camera_distance_mm": 180})
    m = json.loads((d / "manifest.json").read_text())
    assert set(m) == {"shots", "phone", "profile", "rig"}
    assert len(m["shots"]) == 2 * 18 == scan.total_shots(m["profile"])
    for s in m["shots"]:
        assert set(s) == {"file", "yaw", "pitch", "t"} and 0 <= s["yaw"] < 360 and (d / s["file"]).exists()
    assert m["shots"][18]["pitch"] == 30.0
    assert m["phone"]["profile"] == "pixel_8a_bare" and m["phone"]["model"] == "fake"
    assert m["rig"]["camera_distance_mm"] == 180 and m["rig"]["fw"] == "0.3.0"
    assert m["profile"]["name"] == "quick" and fw.homed
    assert fw.cmds[-1] == {"cmd": "goto", "yaw": 0, "pitch": 0}             # parked
    assert (d / "poses.csv").exists()


def test_run_scan_live_check_reshoots_bad_photos(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(scan, "SCANS", tmp_path)
    rig, fw = fake_rig(homed=True)
    fw.profiles.append({**scan.PROFILE_DEFAULTS, "name": "one", "rings": [0.0], "yaw_step": 120.0})
    d = scan.run_scan(rig, scan.FakePhone(), "t2", "one", False, time_scale=1000, check=True, reshoots=1)
    st = json.loads((d / "scan.json").read_text())
    assert len(st["shots"]) == 3
    assert all(len(r["reshot"]) == 1 and r["check"]["level"] == scan.FAIL for r in st["shots"])  # fake files are tiny
    assert "3 reshot" in capsys.readouterr().out


def test_manifest_command(tmp_path):
    d = tmp_path / "s"
    d.mkdir()
    (d / "scan.json").write_text(json.dumps({"started": "2026-12-09 10:00:00", "profile": {}, "shots": [
        {"index": 1, "phone_file": "a.jpg", "ring": 0, "stop": 0, "shot": 0, "yaw": 10, "pitch": 5, "time": "10:00:01"}]}))
    assert scan.main(["manifest", str(d)]) == 0
    assert json.loads((d / "manifest.json").read_text())["shots"][0]["yaw"] == 10


def test_plan_per_ring_steps_match_firmware():
    res = scan.plan_scan((76, 31, 5), cam(), overlap=0.75, fill=0.7, rail=(150, 400))
    p = res["profile"] if "profile" in res else res["prof"]
    rs = p["ring_steps"]
    assert len(rs) == len(p["rings"]) and all(1 <= x <= 360 for x in rs)
    # same rule as rigcore: stops per ring = round(360 / step), summed
    want = sum(max(1, round(360 / x)) for x in rs) * p["shots"]
    assert scan.total_shots(p) == want == res["shots"]
    assert len(scan.plan_stops(p)) == want // p["shots"]
    assert not scan.validate_profile(p, scan.PITCH_LIMITS)
    same = scan.plan_scan((76, 31, 5), cam(), overlap=0.75, fill=0.7, rail=(150, 400), per_ring_steps=False)
    ps = same["profile"] if "profile" in same else same["prof"]
    assert "ring_steps" not in ps and same["shots"] >= res["shots"]


def test_validate_ring_steps():
    good = {**scan.PROFILE_DEFAULTS, "rings": [0.0, 30.0], "ring_steps": [10, 0]}
    assert not scan.validate_profile(good, scan.PITCH_LIMITS)
    assert scan.validate_profile({**good, "ring_steps": [10, 0.5]}, scan.PITCH_LIMITS)
    assert scan.validate_profile({**good, "ring_steps": [10, 0, 20]}, scan.PITCH_LIMITS)
