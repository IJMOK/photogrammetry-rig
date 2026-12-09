"""tools/process.py: the pure parts, with no COLMAP or OpenMVS installed. A fake runner stands in
for the binaries and writes the files they would, so the step order, CPU flags, resume and the
validity gates are all exercised. Run: python -m pytest tests/test_process.py -q"""

import json
import math
import shutil
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import process as pr  # noqa: E402

try:
    from PIL import Image, ImageFilter
except ImportError:  # pragma: no cover
    Image = None

needs_pil = pytest.mark.skipif(Image is None, reason="Pillow not installed")


# ====================================================================== helpers
def build_exif(focal=4.38, f35=26, exposure=(1, 100), iso=100, make=b"Google\0", model=b"Pixel 8a\0") -> bytes:
    """A little-endian TIFF/EXIF block: IFD0 (Make, Model, Exif pointer) + Exif IFD."""
    ifd0_off = 8
    exif_off = ifd0_off + 2 + 12 * 3 + 4
    data_off = exif_off + 2 + 12 * 4 + 4
    data = bytearray()

    def put(b):
        off = data_off + len(data)
        data.extend(b)
        return off

    make_off, model_off = put(make), put(model)
    exp_off = put(struct.pack("<II", *exposure))
    foc_off = put(struct.pack("<II", round(focal * 1000), 1000))

    def ent(tag, typ, cnt, val):
        v = val.ljust(4, b"\0") if isinstance(val, bytes) else struct.pack("<I", val)
        return struct.pack("<HHI", tag, typ, cnt) + v

    ifd0 = (struct.pack("<H", 3) + ent(0x010F, 2, len(make), make_off) + ent(0x0110, 2, len(model), model_off)
            + ent(0x8769, 4, 1, exif_off) + b"\0\0\0\0")
    exif = (struct.pack("<H", 4) + ent(0x829A, 5, 1, exp_off) + ent(0x8827, 3, 1, struct.pack("<H", iso))
            + ent(0x920A, 5, 1, foc_off) + ent(0xA405, 3, 1, struct.pack("<H", f35)) + b"\0\0\0\0")
    return b"II*\0" + struct.pack("<I", 8) + ifd0 + exif + bytes(data)


def minimal_jpeg(w, h, exif=None) -> bytes:
    """Header-only JPEG (SOI, APP1, SOF0, EOI): enough for the size/EXIF reader."""
    b = b"\xff\xd8"
    if exif:
        p = b"Exif\0\0" + exif
        b += b"\xff\xe1" + struct.pack(">H", len(p) + 2) + p
    sof = bytes([8]) + struct.pack(">HH", h, w) + bytes([1, 1, 0x11, 0])
    return b + b"\xff\xc0" + struct.pack(">H", len(sof) + 2) + sof + b"\xff\xd9"


def noise_image(size=(160, 120)):
    return Image.effect_noise(size, 70).convert("RGB")


def save_jpeg(path: Path, img, focal=4.38):
    img.save(path, "JPEG", quality=95, exif=b"Exif\0\0" + build_exif(focal=focal))


def Rx(a):
    a = math.radians(a)
    return [[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]


def Rz(a):
    a = math.radians(a)
    return [[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]


def rig_R(yaw, pitch):
    """World-to-camera rotation for a shot: camera looks along +y at the object; object-to-world
    is Rx(pitch)·Rz(yaw)."""
    rc = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]
    return pr._matmul(rc, pr._matmul(Rx(pitch), Rz(yaw)))


def rot_to_quat(r):
    tr = r[0][0] + r[1][1] + r[2][2]
    if tr > 0:
        s = math.sqrt(tr + 1) * 2
        return 0.25 * s, (r[2][1] - r[1][2]) / s, (r[0][2] - r[2][0]) / s, (r[1][0] - r[0][1]) / s
    if r[0][0] > r[1][1] and r[0][0] > r[2][2]:
        s = math.sqrt(1 + r[0][0] - r[1][1] - r[2][2]) * 2
        return (r[2][1] - r[1][2]) / s, 0.25 * s, (r[0][1] + r[1][0]) / s, (r[0][2] + r[2][0]) / s
    if r[1][1] > r[2][2]:
        s = math.sqrt(1 + r[1][1] - r[0][0] - r[2][2]) * 2
        return (r[0][2] - r[2][0]) / s, (r[0][1] + r[1][0]) / s, 0.25 * s, (r[1][2] + r[2][1]) / s
    s = math.sqrt(1 + r[2][2] - r[0][0] - r[1][1]) * 2
    return (r[1][0] - r[0][1]) / s, (r[0][2] + r[2][0]) / s, (r[1][2] + r[2][1]) / s, 0.25 * s


def write_model(d: Path, shots, D=0.3, err=0.5, npts=6000, track=4):
    """COLMAP text model: cameras on a sphere of radius D, posed exactly as the rig says."""
    d.mkdir(parents=True, exist_ok=True)
    (d / "cameras.txt").write_text("# Camera list\n# CAMERA_ID, MODEL, WIDTH, HEIGHT, PARAMS[]\n"
                                   "1 SIMPLE_RADIAL 160 120 150 80 60 0.01\n", encoding="utf-8")
    lines = ["# Image list with two lines of data per image:", "#   IMAGE_ID, QW, QX, QY, QZ, TX, TY, TZ, CAMERA_ID, NAME",
             "#   POINTS2D[] as (X, Y, POINT3D_ID)", f"# Number of images: {len(shots)}"]
    for i, (name, yaw, pitch) in enumerate(shots, 1):
        q = rot_to_quat(rig_R(yaw, pitch))
        lines.append(f"{i} {q[0]:.12f} {q[1]:.12f} {q[2]:.12f} {q[3]:.12f} 0 0 {D} 1 {name}")
        lines.append("" if i == 2 else "10.5 20.5 1 30.0 40.0 -1 50 60 2")    # image 2: no 2D points
    (d / "images.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    pts = ["# 3D point list", "#   POINT3D_ID, X, Y, Z, R, G, B, ERROR, TRACK[] as (IMAGE_ID, POINT2D_IDX)"]
    for k in range(1, npts + 1):
        tr = " ".join(f"{j} 0" for j in range(1, track + 1))
        pts.append(f"{k} {0.01 * k} 0.02 -0.01 200 180 160 {err} {tr}")
    (d / "points3D.txt").write_text("\n".join(pts) + "\n", encoding="utf-8")


TETRA = ([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)])


def write_ply(path: Path, verts, faces, binary=True, extra_vertex_prop=True):
    head = ["ply", "format " + ("binary_little_endian" if binary else "ascii") + " 1.0", "comment test",
            f"element vertex {len(verts)}", "property float x", "property float y", "property float z"]
    if extra_vertex_prop:
        head += ["property uchar red"]
    head += [f"element face {len(faces)}", "property list uchar uint vertex_indices", "end_header"]
    hb = ("\n".join(head) + "\n").encode()
    if binary:
        body = b"".join(struct.pack("<fff", *v) + (b"\x07" if extra_vertex_prop else b"") for v in verts)
        body += b"".join(struct.pack("<B", len(f)) + struct.pack(f"<{len(f)}I", *f) for f in faces)
    else:
        body = "".join(" ".join(map(str, v)) + (" 7" if extra_vertex_prop else "") + "\n" for v in verts).encode()
        body += "".join(f"{len(f)} " + " ".join(map(str, f)) + "\n" for f in faces).encode()
    path.write_bytes(hb + body)


def make_scan(tmp: Path, rings=(0, 30), yaw_step=30) -> tuple[Path, list]:
    d = tmp / "wing01"
    (d / "images").mkdir(parents=True)
    n = round(360 / yaw_step)
    shots, rows, k = [], [], 0
    for r, p in enumerate(rings):
        for i in range(n):
            k += 1
            y = (i * yaw_step) % 360
            name = f"{k:04d}_r{r}_y{y:06.2f}_p{p:+06.2f}.jpg"
            if Image is not None:
                save_jpeg(d / "images" / name, noise_image())
            else:
                (d / "images" / name).write_bytes(minimal_jpeg(160, 120, build_exif()) + bytes([k]))
            shots.append((name, float(y), float(p)))
            rows.append({"index": k, "file": f"images/{name}", "phone_file": f"P{k}.jpg", "ring": r, "stop": i,
                         "shot": 0, "yaw": float(y), "pitch": float(p), "time": "12:00:00"})
    (d / "scan.json").write_text(json.dumps({"name": "wing01", "profile": {"name": "test", "rings": list(rings),
                                             "yaw_step": yaw_step, "shots": 1}, "shots": rows}), encoding="utf-8")
    with open(d / "poses.csv", "w", encoding="utf-8", newline="") as f:
        f.write("index,file,phone_file,ring,stop,shot,yaw_deg,pitch_deg,time\n")
        for r in rows:
            f.write(f"{r['index']},{r['file']},{r['phone_file']},{r['ring']},{r['stop']},0,{r['yaw']},{r['pitch']},x\n")
    return d, shots


class FakeRunner:
    """Pretends to be colmap and the OpenMVS binaries: records each command, writes its outputs."""

    def __init__(self, shots, registered=None, models=1, fail_on=None):
        self.shots, self.calls, self.fail_on, self.models = shots, [], fail_on, models
        self.registered = len(shots) if registered is None else registered

    def __call__(self, cmd, cwd, log):
        self.calls.append(list(cmd))
        exe = Path(cmd[0]).stem
        sub = cmd[1] if exe == "colmap" else exe
        if self.fail_on and sub == self.fail_on:
            return 1, "boom"

        def arg(name):
            return cmd[cmd.index(name) + 1]

        if exe == "colmap":
            if sub == "feature_extractor":
                Path(arg("--database_path")).write_bytes(b"db")
            elif sub == "mapper":
                for m in range(self.models):
                    d = Path(arg("--output_path")) / str(m)
                    d.mkdir(parents=True)
                    n = self.registered if m == 0 else 3
                    (d / "images.bin").write_bytes(struct.pack("<Q", n))
            elif sub == "model_converter":
                write_model(Path(arg("--output_path")), self.shots[:self.registered])
            elif sub == "model_analyzer":
                return 0, f"I1209 12:00:00 model.cc:1] Registered images: {self.registered}\n" \
                          "I1209 12:00:00 model.cc:2] Mean reprojection error: 0.500000px\n"
            elif sub == "image_undistorter":
                out = Path(arg("--output_path"))
                (out / "sparse").mkdir(parents=True)
                (out / "images").mkdir()
            return 0, ""
        w = Path(arg("-w"))
        if exe == "InterfaceCOLMAP":
            (w / "scene.mvs").write_text("mvs")
        elif exe == "DensifyPointCloud":
            (w / "scene_dense.mvs").write_text("mvs")
            write_ply(w / "scene_dense.ply", *TETRA)
        elif exe == "ReconstructMesh":
            (w / "scene_mesh.mvs").write_text("mvs")
            write_ply(w / "scene_mesh.ply", *TETRA)
        elif exe == "RefineMesh":
            (w / "scene_refined.mvs").write_text("mvs")
            write_ply(w / "scene_refined.ply", *TETRA)
        elif exe == "TextureMesh":
            (w / "scene_textured.obj").write_text("mtllib scene_textured.mtl\nv 0 0 0\nv 1 0 0\nv 0 1 0\n"
                                                  "vt 0 0\nf 1/1 2/1 3/1\n")
            (w / "scene_textured.mtl").write_text("newmtl m\nmap_Kd scene_textured_map_Kd.png\n")
            (w / "scene_textured_map_Kd.png").write_bytes(b"png")
        return 0, ""

    def subs(self):
        return [c[1] if Path(c[0]).stem == "colmap" else Path(c[0]).stem for c in self.calls]


def fake_tools(openmvs=True):
    return pr.Tools(colmap="colmap", openmvs={b: (b if openmvs else None) for b in pr.OPENMVS_BINS},
                    env=None, prober=lambda *a, **k: None)


def pipeline(scan, runner, **kw):
    o = pr.Options(**kw)
    return pr.Pipeline(scan, o, kw.pop("tools", None) or fake_tools(), runner=runner, out=lambda *a: None)


# ====================================================================== EXIF / JPEG
def test_exif_and_size_from_header_only_jpeg(tmp_path):
    p = tmp_path / "a.jpg"
    p.write_bytes(minimal_jpeg(4080, 3072, build_exif(focal=6.1, f35=26, exposure=(1, 125), iso=200)))
    info = pr.read_jpeg_info(p)
    assert info["jpeg"] and (info["width"], info["height"]) == (4080, 3072)
    e = info["exif"]
    assert e["make"] == "Google" and e["model"] == "Pixel 8a"
    assert e["focal_length"] == pytest.approx(6.1) and e["focal_length_35mm"] == 26
    assert e["exposure_time"] == pytest.approx(1 / 125) and e["iso"] == 200
    assert pr.focal_px_from_exif(e, 4080, 3072) == pytest.approx(26 * 5107.2 / 43.267, rel=1e-3)


def test_not_a_jpeg(tmp_path):
    p = tmp_path / "fake.jpg"
    p.write_bytes(b"\xff\xd8fake\xff\xd9")                   # what scan.py --fake-phone writes
    assert pr.read_jpeg_info(p)["jpeg"] is False


# ====================================================================== image checks
@needs_pil
def test_image_checks_blur_duplicates_focal(tmp_path):
    paths = []
    for i in range(9):
        p = tmp_path / f"{i:04d}.jpg"
        save_jpeg(p, noise_image())
        paths.append(p)
    soft = tmp_path / "0009.jpg"
    save_jpeg(soft, noise_image().filter(ImageFilter.GaussianBlur(4)))
    paths.append(soft)
    dup = tmp_path / "0010.jpg"
    shutil.copy(paths[0], dup)
    paths.append(dup)
    res = pr.check_images(paths)
    s = res["summary"]
    assert s["count"] == 11 and s["readable"] == 11
    assert s["sizes"] == {"160x120": 11}
    assert s["focal"] == {"4.38": 11} and s["focal_missing"] == 0
    assert s["blur"]["available"] and s["blur"]["blurry"] == ["0009.jpg"]
    assert s["duplicates"] == [["0000.jpg", "0010.jpg"]]
    crit = {c["key"]: c for c in pr.grade_images(s)}
    assert crit["focal"]["grade"] == "PASS" and crit["sizes"]["grade"] == "PASS"
    assert crit["blur"]["grade"] == "WARN" and "skip-blurry" in crit["blur"]["advice"]
    assert crit["duplicates"]["grade"] == "WARN"
    assert crit["photos"]["grade"] == "FAIL"                  # 11 photos: too few
    used = pr.usable_images(res, skip_blurry=True)
    assert "0010.jpg" not in used and "0009.jpg" not in used and len(used) == 9


@needs_pil
def test_image_checks_focal_change_and_size_change_fail(tmp_path):
    paths = []
    for i in range(4):
        p = tmp_path / f"{i}.jpg"
        save_jpeg(p, noise_image(), focal=4.38 if i < 3 else 6.0)
        paths.append(p)
    p = tmp_path / "9.jpg"
    save_jpeg(p, noise_image((120, 160)))
    paths.append(p)
    crit = {c["key"]: c for c in pr.grade_images(pr.check_images(paths)["summary"])}
    assert crit["focal"]["grade"] == "FAIL" and "zoom" in crit["focal"]["advice"]
    assert crit["sizes"]["grade"] == "FAIL"


@needs_pil
def test_masks_keep_the_moving_object(tmp_path):
    pytest.importorskip("numpy")
    names = []
    for i in range(10):
        im = Image.new("L", (200, 150), 20)                    # still, dark background
        x = 40 + i * 10                                         # bright object moves across
        im.paste(230, (x, 60, x + 30, 90))
        n = f"{i}.jpg"
        im.convert("RGB").save(tmp_path / n, quality=95)
        names.append(n)
    s = pr.make_masks(tmp_path, names, tmp_path / "masks", {}, log=lambda m: None)
    assert s["masks"] == 10 and s["fallback"] == 0
    m = Image.open(tmp_path / "masks" / "3.jpg.png")
    assert m.size == (200, 150)
    assert m.getpixel((70 + 15, 75)) == 255                    # object kept
    assert m.getpixel((3, 3)) == 0                             # far background masked


# ====================================================================== COLMAP text model
def test_quaternion_round_trip():
    for y, p in ((0, 0), (37, -20), (200, 60), (359, 90)):
        r = rig_R(y, p)
        r2 = pr.qvec_to_rot(*rot_to_quat(r))
        assert all(abs(r[i][j] - r2[i][j]) < 1e-9 for i in range(3) for j in range(3))


def test_parse_text_model(tmp_path):
    shots = [(f"{i:04d}.jpg", 30.0 * (i % 12), 0.0 if i < 12 else 30.0) for i in range(24)]
    write_model(tmp_path, shots, D=0.3, err=0.5, npts=60, track=4)
    m = pr.load_text_model(tmp_path)
    assert m["cameras"][1]["model"] == "SIMPLE_RADIAL" and m["cameras"][1]["params"] == [150, 80, 60, 0.01]
    assert len(m["images"]) == 24
    assert m["images"][2]["points2d"] == 0                     # empty POINTS2D line kept in step
    assert m["images"][1]["points2d"] == 3 and m["images"][1]["observations"] == 2
    assert m["images"][24]["name"] == "0023.jpg"
    for im in m["images"].values():
        assert math.dist(im["centre"], (0, 0, 0)) == pytest.approx(0.3)
    st = pr.model_stats(m, total_images=25)
    assert st["registered"] == 24 and st["registered_pct"] == 96.0
    assert st["points"] == 60 and st["mean_reproj_px"] == 0.5 and st["mean_track_length"] == 4.0
    poses = {n: {"yaw": y, "pitch": p} for n, y, p in shots}
    pc = pr.pose_check(m["images"], poses)
    assert pc["pairs"] == 24 * 23 // 2 and pc["median_deg"] < 1e-3 and pc["bad_images"] == []
    sph = pr.fit_sphere([im["centre"] for im in m["images"].values()])
    assert sph["radius"] == pytest.approx(0.3) and sph["rms_pct"] < 1e-6


def test_pose_check_catches_wrong_angles(tmp_path):
    shots = [(f"{i:04d}.jpg", 30.0 * (i % 12), 0.0 if i < 12 else 30.0) for i in range(24)]
    write_model(tmp_path, [(n, y * 0.5, p) for n, y, p in shots])   # model turned half as far as the rig
    m = pr.load_text_model(tmp_path)
    pc = pr.pose_check(m["images"], {n: {"yaw": y, "pitch": p} for n, y, p in shots})
    assert pc["median_deg"] > 10
    crit = {c["key"]: c for c in pr.grade_sparse({"models": 1, "stats": pr.model_stats(m, 24), "pose_check": pc})}
    assert crit["pose"]["grade"] == "FAIL" and "mask" in crit["pose"]["advice"]


def test_single_ring_has_no_sphere():
    pts = [(math.cos(a), math.sin(a), 0.2) for a in (k * math.pi / 6 for k in range(12))]
    assert pr.fit_sphere(pts) is None


def test_model_analyzer_and_bin_count(tmp_path):
    text = ("I1209 10:00:00.1 model.cc:10] Cameras: 1\nI1209 model.cc:11] Images: 180\n"
            "I1209 model.cc:12] Registered images: 178\nI1209 model.cc:13] Points: 54321\n"
            "I1209 model.cc:15] Mean track length: 4.512\nI1209 model.cc:16] Mean reprojection error: 0.63px\n")
    a = pr.parse_model_analyzer(text)
    assert a["registered_images"] == 178 and a["points"] == 54321
    assert a["mean_track_length"] == pytest.approx(4.512) and a["mean_reprojection_error"] == pytest.approx(0.63)
    for k, n in (("0", 150), ("1", 12)):
        (tmp_path / k).mkdir()
        (tmp_path / k / "images.bin").write_bytes(struct.pack("<Q", n) + b"rest")
    assert pr.list_models(tmp_path) == [("0", 150), ("1", 12)]


# ====================================================================== geometry
def test_view_and_relative_angles():
    assert pr.view_angle(0, 0, 90, 0) == pytest.approx(90)
    assert pr.view_angle(0, 90, 180, 90) == pytest.approx(0, abs=1e-6)      # top-down views all coincide
    assert pr.view_angle(350, 0, 10, 0) == pytest.approx(20)
    assert pr.rig_relative_angle(30, 0, 0, 0) == pytest.approx(30)
    assert pr.rig_relative_angle(0, 20, 0, -10) == pytest.approx(30)
    # matches the rotation matrices it stands for
    r = pr._matmul(pr._matmul(Rx(25), Rz(40 - 10)), Rx(-5))
    assert pr.rig_relative_angle(40, 25, 10, 5) == pytest.approx(pr.rot_angle(r))


def test_pose_pairs():
    poses = {f"{i}": {"yaw": 30.0 * i, "pitch": 0.0} for i in range(12)}
    pairs = pr.pose_pairs(sorted(poses, key=int), poses, 45)
    assert ("0", "1") in pairs and ("0", "11") in pairs and ("0", "2") not in pairs
    assert len(pairs) == 12                                     # each neighbour once round the ring


# ====================================================================== grading
def test_thresholds():
    assert pr.grade_hi(96, *pr.THRESH["registered_pct"]) == "PASS"
    assert pr.grade_hi(90, *pr.THRESH["registered_pct"]) == "WARN"
    assert pr.grade_hi(70, *pr.THRESH["registered_pct"]) == "FAIL"
    assert pr.grade_lo(0.8, *pr.THRESH["reproj_px"]) == "PASS"
    assert pr.grade_lo(1.4, *pr.THRESH["reproj_px"]) == "WARN"
    assert pr.grade_lo(2.5, *pr.THRESH["reproj_px"]) == "FAIL"


def _stats(reg=180, total=180, err=0.6, pts=40000, track=4.5):
    return {"registered": reg, "total_images": total, "registered_pct": round(100 * reg / total, 1), "points": pts,
            "mean_reproj_px": err, "mean_track_length": track}


def test_grade_sparse_and_overall():
    good = pr.grade_sparse({"models": 1, "stats": _stats()})
    assert {c["grade"] for c in good} == {"PASS"} and pr.overall(good) == "PASS"
    split = pr.grade_sparse({"models": 3, "stats": _stats(reg=120)})
    g = {c["key"]: c for c in split}
    assert g["models"]["grade"] == "FAIL" and "split" in g["models"]["advice"]
    assert g["registered"]["grade"] == "FAIL" and "add a ring" in g["registered"]["advice"]
    assert pr.overall(split) == "FAIL"
    none = pr.grade_sparse({"models": 0})
    assert none[0]["grade"] == "FAIL" and pr.overall(none) == "FAIL"
    meh = pr.grade_sparse({"models": 1, "stats": _stats(reg=170, err=1.3, track=2.8)})
    assert pr.overall(meh) == "WARN" and len([c for c in meh if c["advice"]]) == 3
    assert pr.overall(good, failed_step="densify") == "FAIL"


def test_grade_scale_and_mesh():
    assert pr.grade_scale(None)[0]["grade"] == "WARN"
    assert "--model-dist" in pr.grade_scale({"pending_mm": 50})[0]["advice"]
    ok = pr.grade_scale({"applied": True, "method": "known distance", "factor": 118.2})
    assert ok[0]["grade"] == "PASS"
    off = pr.grade_scale({"applied": True, "method": "known distance", "factor": 100, "cross_check_pct": 5.0})
    assert off[0]["grade"] == "WARN"
    assert pr.grade_mesh(None)[0]["grade"] == "SKIP"
    m = {c["key"]: c for c in pr.grade_mesh({"faces": 2_000_000, "watertight": False, "boundary_edges": 120})}
    assert m["faces"]["grade"] == "PASS" and m["watertight"]["grade"] == "WARN"
    assert pr.grade_mesh({"faces": 0, "watertight": False})[0]["grade"] == "FAIL"


# ====================================================================== command construction
def test_colmap_commands_are_cpu_only():
    c = pr.colmap_feature_cmd("colmap", "db", "imgs", "list.txt", "OPENCV", 2400, "3000,3000,2040,1536,0,0,0,0",
                              "masks")
    s = " ".join(c)
    assert c[1] == "feature_extractor" and "--SiftExtraction.use_gpu 0" in s
    assert "--ImageReader.single_camera 1" in s and "--ImageReader.camera_model OPENCV" in s
    assert "--SiftExtraction.max_image_size 2400" in s and "--ImageReader.mask_path masks" in s
    assert "--image_list_path list.txt" in s
    for m in ("exhaustive", "pairs", "sequential", "vocab"):
        mc = pr.colmap_match_cmd("colmap", "db", m, "pairs.txt", 40, "tree.bin")
        assert "--SiftMatching.use_gpu" in mc and mc[mc.index("--SiftMatching.use_gpu") + 1] == "0"
    assert pr.colmap_match_cmd("colmap", "db", "pairs", "p.txt")[1] == "matches_importer"
    # newer COLMAP names the options FeatureExtraction/FeatureMatching: follow its help text
    h = "  --FeatureExtraction.use_gpu arg (=1)\n  --FeatureExtraction.max_image_size arg (=3200)\n"
    c = pr.colmap_feature_cmd("colmap", "db", "imgs", "l", help_text=h)
    assert "--FeatureExtraction.use_gpu" in c and "--SiftExtraction.use_gpu" not in c
    mc = pr.colmap_match_cmd("colmap", "db", "exhaustive", help_text="--FeatureMatching.use_gpu arg")
    assert mc[-2:] == ["--FeatureMatching.use_gpu", "0"]


def test_camera_params_and_undistort():
    assert pr.camera_params_for("SIMPLE_RADIAL", 3000, 4080, 3072) == "3000,2040,1536,0"
    assert pr.camera_params_for("OPENCV", 3000, 4080, 3072) == "3000,3000,2040,1536,0,0,0,0"
    u = pr.colmap_undistort_cmd("colmap", "imgs", "sparse/0", "dense", 3200)
    assert u[-2:] == ["--max_image_size", "3200"] and "--output_type" in u
    assert "--max_image_size" not in pr.colmap_undistort_cmd("colmap", "imgs", "sparse/0", "dense", 0)


def test_openmvs_commands():
    d = pr.mvs_densify_cmd("DensifyPointCloud", "mvs", 2)
    assert d[d.index("--resolution-level") + 1] == "2" and "--cuda-device" not in d
    d = pr.mvs_densify_cmd("DensifyPointCloud", "mvs", 1, help_text="--cuda-device arg (=-1)")
    assert d[d.index("--cuda-device") + 1] == "-2"               # -2 = CPU
    m = pr.mvs_mesh_cmd("ReconstructMesh", "mvs", "-p [ --pointcloud-file ] arg")
    assert m[m.index("--pointcloud-file") + 1] == "scene_dense.ply"
    assert pr.mvs_refine_cmd("RefineMesh", "mvs", 1)[2] == "scene_mesh.mvs"
    r = pr.mvs_refine_cmd("RefineMesh", "mvs", 1, "--mesh-file arg")
    assert r[r.index("--mesh-file") + 1] == "scene_mesh.ply"
    t = pr.mvs_texture_cmd("TextureMesh", "mvs", 0, refined=True)
    assert t[2] == "scene_refined.mvs" and t[t.index("--export-type") + 1] == "obj"
    for q in pr.QUALITY.values():
        assert q["dense_level"] in (1, 2, 3)


# ====================================================================== meshes
def test_ply_read_stats_scale_stl(tmp_path):
    p = tmp_path / "t.ply"
    write_ply(p, *TETRA)
    v, f = pr.read_ply_mesh(p)
    assert v[1] == (1, 0, 0) and [tuple(x) for x in f] == TETRA[1]
    st = pr.mesh_stats(p)
    assert st["faces"] == 4 and st["watertight"] is True and st["bbox"] == [1, 1, 1]
    open_ = tmp_path / "o.ply"
    write_ply(open_, TETRA[0], TETRA[1][:3])
    st = pr.mesh_stats(open_)
    assert st["watertight"] is False and st.get("boundary_edges", 3) == 3
    pr.scale_ply(p, tmp_path / "s.ply", 50.0)
    v2, f2 = pr.read_ply_mesh(tmp_path / "s.ply")
    assert v2[3] == (0, 0, 50) and len(f2) == 4
    pr.write_stl(tmp_path / "s.stl", v2, f2)
    assert (tmp_path / "s.stl").stat().st_size == 84 + 50 * 4
    a = tmp_path / "a.ply"
    write_ply(a, *TETRA, binary=False)
    pr.scale_ply(a, tmp_path / "as.ply", 2.0)
    assert pr.read_ply_mesh(tmp_path / "as.ply")[0][1] == (2.0, 0.0, 0.0)


def test_scale_obj_and_points(tmp_path):
    (tmp_path / "m.obj").write_text("mtllib m.mtl\nv 1 2 3\nvt 0.5 0.5\nvn 0 0 1\nf 1/1/1 1/1/1 1/1/1\n")
    pr.scale_obj(tmp_path / "m.obj", tmp_path / "s.obj", 10)
    lines = (tmp_path / "s.obj").read_text().splitlines()
    assert lines[1] == "v 10.000000 20.000000 30.000000" and lines[2] == "vt 0.5 0.5" and lines[3] == "vn 0 0 1"
    a, b = pr.parse_point_pair("-0.1,0.2,0.3; 0.2,0.6,0.3")
    assert math.dist(a, b) == pytest.approx(0.5)
    with pytest.raises(ValueError):
        pr.parse_point_pair("1,2,3")


# ====================================================================== pipeline (fake binaries)
def test_full_run_then_resume(tmp_path):
    scan, shots = make_scan(tmp_path)
    fr = FakeRunner(shots)
    pl = pipeline(scan, fr, quality="high", scale_mm=50, scale_model_dist=0.5)
    rc = pl.run()
    assert rc == 0
    assert fr.subs() == ["feature_extractor", "exhaustive_matcher", "mapper", "model_converter", "model_analyzer",
                         "image_undistorter", "model_converter", "InterfaceCOLMAP", "DensifyPointCloud",
                         "ReconstructMesh", "RefineMesh", "TextureMesh"]
    for c in fr.calls:                                          # every feature/matching call is CPU-only
        if c[1] == "feature_extractor":
            assert c[c.index("--SiftExtraction.use_gpu") + 1] == "0"
            assert c[c.index("--SiftExtraction.max_image_size") + 1] == "3200"
            assert "--ImageReader.camera_params" in c          # focal prior from the EXIF 35 mm value
        if c[1].endswith("matcher"):
            assert c[c.index("--SiftMatching.use_gpu") + 1] == "0"
    rep = json.loads((scan / "process" / "report.json").read_text())
    g = {c["key"]: c["grade"] for c in rep["criteria"]}
    assert g["registered"] == "PASS" and g["models"] == "PASS" and g["pose"] == "PASS"
    assert g["scale"] == "PASS" and g["watertight"] == "PASS" and g["faces"] == "WARN"
    assert rep["overall"] == "WARN"                             # 24 photos, tiny mesh
    assert rep["scale"]["factor"] == pytest.approx(100)
    scaled = scan / "process" / "export" / "scaled"
    assert {"mesh_mm.ply", "mesh_mm.stl", "scene_textured.obj", "scene_textured.mtl",
            "scene_textured_map_Kd.png"} <= set(x.name for x in scaled.iterdir())
    assert pr.read_ply_mesh(scaled / "mesh_mm.ply")[0][1] == (100, 0, 0)
    md = (scan / "process" / "report.md").read_text()
    assert "**Overall: WARN**" in md and "| Photos registered | 24/24 (100.0%) | >= 95% | PASS |" in md
    log = (scan / "process" / "log.txt").read_text()
    assert "step densify done in" in log and "feature_extractor" in log

    fr2 = FakeRunner(shots)                                     # resume: nothing left to do
    assert pipeline(scan, fr2, quality="high", resume=True).run() == 0
    assert fr2.calls == []
    assert json.loads((scan / "process" / "scale.json").read_text())["factor"] == pytest.approx(100)  # kept

    (scan / "process" / "mvs" / "scene_mesh.ply").unlink()      # lose one output: redo from there on
    fr3 = FakeRunner(shots)
    pipeline(scan, fr3, quality="high", resume=True).run()
    assert fr3.subs() == ["ReconstructMesh", "RefineMesh", "TextureMesh"]


def test_existing_results_need_resume_or_fresh(tmp_path):
    scan, shots = make_scan(tmp_path)
    pipeline(scan, FakeRunner(shots), quality="low").run()
    with pytest.raises(SystemExit, match="--resume"):
        pipeline(scan, FakeRunner(shots), quality="low").run()
    fr = FakeRunner(shots)
    pipeline(scan, fr, quality="low", fresh=True).run()
    assert fr.subs()[0] == "feature_extractor" and "RefineMesh" not in fr.subs()   # low: no refine
    assert len(list(scan.glob("process.old-*"))) == 1


def test_low_registration_stops_before_dense_then_force(tmp_path):
    scan, shots = make_scan(tmp_path)
    fr = FakeRunner(shots, registered=15)                       # 15/24 = 62 %
    assert pipeline(scan, fr, quality="medium").run() == 2
    assert "image_undistorter" not in fr.subs()
    rep = json.loads((scan / "process" / "report.json").read_text())
    assert rep["overall"] == "FAIL" and rep["halt"]["after"] == "analyse"
    assert any("add a ring" in a for a in rep["advice"])
    fr2 = FakeRunner(shots, registered=15)
    pipeline(scan, fr2, quality="medium", resume=True, force=True).run()
    assert fr2.subs()[0] == "image_undistorter" and "feature_extractor" not in fr2.subs()


def test_split_model_fails(tmp_path):
    scan, shots = make_scan(tmp_path)
    fr = FakeRunner(shots, registered=20, models=2)
    assert pipeline(scan, fr).run() == 2
    sp = json.loads((scan / "process" / "sparse_stats.json").read_text())
    assert sp["models"] == 2 and sp["best_model"] == "0"


def test_failed_step_then_resume(tmp_path):
    scan, shots = make_scan(tmp_path)
    fr = FakeRunner(shots, fail_on="DensifyPointCloud")
    assert pipeline(scan, fr).run() == 1
    st = json.loads((scan / "process" / "state.json").read_text())
    assert st["failed"] == "densify" and st["steps"]["densify"]["status"] == "failed"
    rep = json.loads((scan / "process" / "report.json").read_text())
    assert rep["overall"] == "FAIL" and "densify" in rep["advice"][0]
    fr2 = FakeRunner(shots)
    assert pipeline(scan, fr2, resume=True).run() == 0
    assert fr2.subs() == ["DensifyPointCloud", "ReconstructMesh", "TextureMesh"]


def test_without_openmvs_runs_colmap_only(tmp_path):
    scan, shots = make_scan(tmp_path)
    fr = FakeRunner(shots)
    pl = pr.Pipeline(scan, pr.Options(camera_distance_mm=300), fake_tools(openmvs=False), runner=fr,
                     out=lambda *a: None)
    pl.run()
    assert fr.subs() == ["feature_extractor", "exhaustive_matcher", "mapper", "model_converter", "model_analyzer"]
    rep = json.loads((scan / "process" / "report.json").read_text())
    g = {c["key"]: c["grade"] for c in rep["criteria"]}
    assert g["mesh"] == "SKIP"
    assert rep["scale"]["method"] == "camera-distance"          # 300 mm / radius 0.3 in the fake model
    assert rep["scale"]["factor"] == pytest.approx(1000)


def test_pairs_matcher_for_big_scans(tmp_path, monkeypatch):
    scan, shots = make_scan(tmp_path)
    monkeypatch.setattr(pr, "EXHAUSTIVE_MAX", 10)
    fr = FakeRunner(shots)
    pipeline(scan, fr).run()
    mi = next(c for c in fr.calls if c[1] == "matches_importer")
    pairs = (scan / "process" / "pairs.txt").read_text().splitlines()
    assert mi[mi.index("--match_type") + 1] == "pairs" and 0 < len(pairs) < 24 * 23 // 2


def test_report_and_scale_commands(tmp_path, capsys):
    scan, shots = make_scan(tmp_path)
    pipeline(scan, FakeRunner(shots), scale_mm=50).run()       # no measurement yet: not to scale
    assert pr.main(["report", str(scan)]) == 0
    out = capsys.readouterr().out
    assert "| Scale applied | no |" in out and "--model-dist" in out
    assert pr.main(["scale", str(scan), "--mm", "50", "--model-dist", "0.25"]) == 0
    sc = json.loads((scan / "process" / "scale.json").read_text())
    assert sc["applied"] and sc["factor"] == pytest.approx(200)
    assert (scan / "process" / "export" / "scaled" / "mesh_mm.stl").exists()


def test_manifest_json_from_scan_py(tmp_path):
    """scan.py's manifest.json: shots [{file, yaw, pitch, t}], profile, rig.camera_distance_mm.
    Rings come from the file names, or one per pitch level if the names don't say."""
    d = tmp_path / "s"
    (d / "images").mkdir(parents=True)
    shots = [{"file": f"images/IMG_{k:03d}.jpg", "yaw": (30.0 * k) % 360, "pitch": 0.0 if k < 12 else 30.0,
              "t": "2026-12-09T12:00:00"} for k in range(24)]
    (d / "manifest.json").write_text(json.dumps({"shots": shots, "phone": {"model": "Pixel 8a"},
                                                 "profile": {"rings": [0, 30], "yaw_step": 30, "shots": 1},
                                                 "rig": {"camera_distance_mm": 182.5}}), encoding="utf-8")
    meta = pr.load_scan_meta(d, [Path(s["file"]).name for s in shots])
    assert meta["source"] == "manifest.json" and meta["shots_recorded"] == 24 and meta["planned"] == 24
    assert meta["camera_distance_mm"] == 182.5
    assert meta["poses"]["IMG_013.jpg"] == {"yaw": 30.0, "pitch": 30.0, "ring": 1}
    assert meta["poses"]["IMG_000.jpg"]["ring"] == 0
    # with scan.py's own names the ring comes from the name
    (d / "manifest.json").write_text(json.dumps({"shots": [{"file": "images/0007_r2_y060.00_p+15.00.jpg",
                                                            "yaw": 60, "pitch": 15}]}), encoding="utf-8")
    assert pr.load_scan_meta(d)["poses"]["0007_r2_y060.00_p+15.00.jpg"]["ring"] == 2
