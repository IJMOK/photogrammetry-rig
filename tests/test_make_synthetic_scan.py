"""tools/make_synthetic_scan.py: the pose and manifest maths, plus a tiny render. Not the reconstruction.
Run: python -m pytest tests/test_make_synthetic_scan.py -q"""

import json
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import make_synthetic_scan as ms  # noqa: E402
from tools import process as pr  # noqa: E402


def test_rig_poses_counts_and_order():
    p = ms.rig_poses((-15, 15, 45), 18)
    assert len(p) == 60
    assert [x["index"] for x in p] == list(range(1, 61))
    assert [x["ring"] for x in p[:21]] == [0] * 20 + [1]
    assert p[0]["yaw"] == 0 and p[19]["yaw"] == 342 and p[20]["pitch"] == 15.0
    assert len(ms.rig_poses((-15, 15, 45), 15)) == 72


def test_shot_name_matches_scan_pattern():
    name = ms.shot_name({"index": 7, "ring": 1, "yaw": 342.0, "pitch": -15.0})
    assert name == "0007_r1_y342.00_p-15.00.jpg"
    m = pr.POSE_RE.search(name)
    assert m and (int(m.group(1)), float(m.group(2)), float(m.group(3))) == (1, 342.0, -15.0)


def test_object_to_world_is_rotation_and_matches_rig_relative_angle():
    def mm(a, b):
        return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]

    def tr(a):
        return [[a[j][i] for j in range(3)] for i in range(3)]

    for y, p in ((0, 0), (30, -15), (200, 45)):
        R = ms.object_to_world(y, p)
        i = mm(R, tr(R))
        assert all(abs(i[a][b] - (a == b)) < 1e-12 for a in range(3) for b in range(3))
    # process.py's pose check expects exactly this relative-rotation angle
    ra, rb = ms.object_to_world(10, -15), ms.object_to_world(70, 45)
    ang = pr.rot_angle(mm(ra, tr(rb)))
    assert ang == pytest.approx(pr.rig_relative_angle(10, -15, 70, 45), abs=1e-9)


def test_intrinsics():
    K = ms.intrinsics(1200, 900, 65.0)
    assert K["f_px"] == pytest.approx(600 / math.tan(math.radians(32.5)))
    assert 26.5 < K["f35"] < 27.5
    assert pr.focal_px_from_exif({"focal_length_35mm": round(K["f35"])}, 1200, 900) == pytest.approx(K["f_px"], rel=0.01)


def test_manifest_is_in_scan_format_and_loads_in_process(tmp_path):
    poses = ms.rig_poses((-15, 15, 45), 18)
    man = ms.build_manifest(poses, (-15, 15, 45), 18, 175.0, (1200, 900), t0=0)
    assert set(man) == {"shots", "phone", "profile", "rig"}
    assert all(set(s) == {"file", "yaw", "pitch", "t"} for s in man["shots"])
    assert all(0 <= s["yaw"] < 360 for s in man["shots"])
    (tmp_path / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    meta = pr.load_scan_meta(tmp_path)
    assert meta["source"] == "manifest.json" and meta["camera_distance_mm"] == 175.0
    assert len(meta["poses"]) == 60 and meta["planned"] == 60
    assert meta["poses"][ms.shot_name(poses[25])]["pitch"] == 15.0


def test_render_tiny_image_and_exif(tmp_path):
    np = pytest.importorskip("numpy")
    pytest.importorskip("PIL")
    a = ms.render(30, 45, width=120, height=90)
    assert a.shape == (90, 120, 3) and a.dtype == np.uint8
    assert a[45, 60].max() > 60                          # the object is in the middle, not just background
    assert a[2, 2].max() < 60                            # dark background in the corner
    K = ms.intrinsics(120, 90, 65.0)
    f = tmp_path / "x.jpg"
    ms.save_jpeg(a, f, K)
    ex = pr.read_jpeg_info(f)["exif"]
    assert ex["make"] == "Google" and ex["focal_length"] == pytest.approx(4.38) and ex["focal_length_35mm"] == 27
