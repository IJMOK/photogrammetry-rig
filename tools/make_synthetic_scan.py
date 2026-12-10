#!/usr/bin/env python3
"""Synthetic turntable scan for testing tools/process.py without a rig or a phone.

Ray-casts a textured ellipsoid (+ a smaller "head" ellipsoid) sitting above a textured platter
disc, from rig-style poses: the camera is fixed, the object turns by yaw about the platter
axis and is then tilted by pitch about a horizontal axis (the convention process.py checks:
object-to-world = Rx(pitch) . Rz(yaw)). Only numpy + Pillow.

  python tools/make_synthetic_scan.py                       # -> scans/_synthetic (60 JPEGs)
  python tools/make_synthetic_scan.py --yaw-step 15 --rings=-15,15,45,70 --out scans/_synth2

Writes images/NNNN_rR_yYYY.YY_p+PP.PP.jpg (names as scan.py's local_name), with EXIF
Make/Model/FocalLength/FocalLengthIn35mmFilm/ISO/ExposureTime, plus manifest.json in the
format scan.py writes, plus synthetic_truth.json (real sizes in mm, for checking the scale).
"""
from __future__ import annotations

import argparse
import json
import math
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DEFAULTS = dict(rings=(-15.0, 15.0, 45.0), yaw_step=18.0, distance_mm=175.0, hfov_deg=65.0,
                width=1200, height=900, seed=7)

# the object, in its own frame (mm): centre, radii. Platter: z of the top face and radius.
ELLIPSOIDS = (((0.0, 0.0, 0.0), (36.0, 28.0, 32.0)),
              ((18.0, 8.0, 38.0), (16.0, 14.0, 17.0)))
PLATTER_Z, PLATTER_R = -48.0, 60.0
LIGHT = (0.30, -0.60, 0.74)                     # world direction towards the light (fixed, like the rig's panels)
MAKE, MODEL = "Google", "Pixel 8a"
PHYS_FOCAL_MM = 4.38


# ====================================================================== pure geometry (tested)
def rig_poses(rings=DEFAULTS["rings"], yaw_step=DEFAULTS["yaw_step"]) -> list[dict]:
    """[{index, ring, yaw, pitch}] in shot order: ring by ring, yaw 0 .. 360 - step."""
    n = max(1, round(360.0 / yaw_step))
    out = []
    for r, pitch in enumerate(rings):
        for k in range(n):
            out.append({"index": len(out) + 1, "ring": r, "yaw": round(360.0 * k / n, 3), "pitch": float(pitch)})
    return out


def shot_name(p: dict) -> str:
    """Same pattern as scan.py local_name."""
    return f"{p['index']:04d}_r{p['ring']}_y{p['yaw'] % 360:06.2f}_p{p['pitch']:+06.2f}.jpg"


def object_to_world(yaw_deg: float, pitch_deg: float):
    """3x3 nested lists: Rx(pitch) . Rz(yaw)."""
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    cy, sy, cp, sp = math.cos(y), math.sin(y), math.cos(p), math.sin(p)
    rz = [[cy, -sy, 0.0], [sy, cy, 0.0], [0.0, 0.0, 1.0]]
    rx = [[1.0, 0.0, 0.0], [0.0, cp, -sp], [0.0, sp, cp]]
    return [[sum(rx[i][k] * rz[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def intrinsics(width: int, height: int, hfov_deg: float) -> dict:
    """Pinhole camera: focal length in px, the matching physical and 35 mm-equivalent focal lengths."""
    f_px = (width / 2) / math.tan(math.radians(hfov_deg) / 2)
    diag_px = math.hypot(width, height)
    f35 = f_px * math.hypot(36, 24) / diag_px
    sensor_w = width / f_px * PHYS_FOCAL_MM                 # sensor width that goes with the physical focal length
    return {"f_px": f_px, "cx": width / 2, "cy": height / 2, "f35": f35, "sensor_w_mm": sensor_w,
            "focal_mm": PHYS_FOCAL_MM}


def build_manifest(poses: list[dict], rings, yaw_step, distance_mm, size, t0: float | None = None) -> dict:
    """manifest.json in scan.py's format: {"shots": [{"file", "yaw", "pitch", "t"}], "phone", "profile", "rig"}."""
    t0 = time.time() if t0 is None else t0
    shots = []
    for i, p in enumerate(poses):
        shots.append({"file": "images/" + shot_name(p), "yaw": round(p["yaw"] % 360, 3),
                      "pitch": round(p["pitch"], 3), "t": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0 + 6 * i))})
    return {"shots": shots,
            "phone": {"make": MAKE, "model": MODEL, "synthetic": True},
            "profile": {"name": "synthetic", "rings": list(rings), "yaw_step": yaw_step, "shots": 1,
                        "settle_ms": 0},
            "rig": {"camera_distance_mm": distance_mm, "synthetic": True, "width": size[0], "height": size[1]}}


def truth() -> dict:
    return {"ellipsoids_mm": [{"centre": c, "radii": r} for c, r in ELLIPSOIDS],
            "platter": {"z_mm": PLATTER_Z, "radius_mm": PLATTER_R},
            "note": "object frame, mm; the camera distance is rig.camera_distance_mm in manifest.json"}


# ====================================================================== rendering (numpy)
def _hash(np, ix, iy, iz, seed):
    h = (ix.astype(np.int64) * 73856093) ^ (iy.astype(np.int64) * 19349663) ^ (iz.astype(np.int64) * 83492791) \
        ^ (seed * 2654435761)
    h &= 0xFFFFFFFF
    h = ((h >> 16) ^ h) * 0x45D9F3B & 0xFFFFFFFF
    h = ((h >> 16) ^ h) * 0x45D9F3B & 0xFFFFFFFF
    h = (h >> 16) ^ h
    return (h & 0xFFFF).astype(np.float32) / 65535.0


def value_noise(np, p, cell, seed):
    """Smooth 3D value noise at points p (N,3), lattice spacing `cell` mm. Returns N floats in 0..1."""
    q = p / cell
    i = np.floor(q)
    f = (q - i).astype(np.float32)
    u = f * f * (3 - 2 * f)
    ix, iy, iz = i[:, 0], i[:, 1], i[:, 2]
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2])
                out = out + w * _hash(np, ix + dx, iy + dy, iz + dz, seed)
    return out


def texture(np, p, seed, base):
    """High-frequency random-blob colour (N,3) in 0..255: four octaves (5 .. 0.8 mm) per channel."""
    cols = []
    for ch in range(3):
        v = 0.0
        amp, tot = 1.0, 0.0
        for k, cell in enumerate((5.0, 2.6, 1.4, 0.8)):
            v = v + amp * value_noise(np, p + ch * 17.3, cell, seed * 31 + ch * 7 + k)
            tot += amp
            amp *= 0.8
        v = v / tot
        v = np.clip((v - 0.5) * 3.2 + 0.5, 0, 1)            # more contrast: blobs, not a haze
        cols.append(v)
    c = np.stack(cols, axis=1)
    return np.clip((0.25 + 0.75 * c) * np.asarray(base, dtype=np.float32), 0, 255)


def render(yaw_deg, pitch_deg, width=1200, height=900, hfov_deg=65.0, distance_mm=175.0, seed=7, noise_sigma=1.5):
    """One photo as an (H, W, 3) uint8 array."""
    import numpy as np
    K = intrinsics(width, height, hfov_deg)
    R = np.array(object_to_world(yaw_deg, pitch_deg), dtype=np.float64)
    u, v = np.meshgrid(np.arange(width) + 0.5, np.arange(height) + 0.5)
    d = np.stack([(u - K["cx"]) / K["f_px"], np.ones_like(u), -(v - K["cy"]) / K["f_px"]], axis=-1).reshape(-1, 3)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    o_w = np.array([0.0, -distance_mm, 0.0])
    d_o = d @ R                                              # R^T d for row vectors
    o_o = o_w @ R
    n = d.shape[0]
    best_t = np.full(n, np.inf)
    mat = np.full(n, -1, dtype=np.int8)                      # 0.. ellipsoids, 9 platter
    for k, (c, r) in enumerate(ELLIPSOIDS):
        c, r = np.array(c), np.array(r)
        oc = (o_o - c) / r
        dd = d_o / r
        a = (dd * dd).sum(1)
        b = (dd * oc).sum(1)
        cc = (oc * oc).sum() - 1.0
        disc = b * b - a * cc
        ok = disc > 0
        t = np.where(ok, (-b - np.sqrt(np.where(ok, disc, 0))) / a, np.inf)
        t = np.where(t > 0, t, np.inf)
        hit = t < best_t
        best_t = np.where(hit, t, best_t)
        mat[hit] = k
    with np.errstate(divide="ignore", invalid="ignore"):
        tp = (PLATTER_Z - o_o[2]) / d_o[:, 2]
    px = o_o[0] + tp * d_o[:, 0]
    py = o_o[1] + tp * d_o[:, 1]
    hit = (tp > 0) & (tp < best_t) & (px * px + py * py < PLATTER_R ** 2)
    best_t = np.where(hit, tp, best_t)
    mat[hit] = 9
    img = np.full((n, 3), (18, 20, 24), dtype=np.float32)    # still, dark, featureless background
    idx = np.nonzero(mat >= 0)[0]
    if idx.size:
        P = o_o + best_t[idx, None] * d_o[idx]                # hit points, object frame
        m = mat[idx]
        N = np.zeros_like(P)
        base = np.zeros_like(P)
        for k, (c, r) in enumerate(ELLIPSOIDS):
            s = m == k
            if s.any():
                nn = (P[s] - np.array(c)) / np.array(r) ** 2
                N[s] = nn / np.linalg.norm(nn, axis=1, keepdims=True)
                base[s] = (235, 215, 190) if k == 0 else (200, 225, 235)
        s = m == 9
        N[s] = (0.0, 0.0, 1.0)
        base[s] = (220, 225, 200)
        col = np.zeros_like(P, dtype=np.float32)
        for mid in np.unique(m):
            s = m == mid
            col[s] = texture(np, P[s], seed + int(mid), base[s][0])
        Nw = N @ R.T                                          # normals to the world frame
        Nw[(Nw * d[idx]).sum(1) > 0] *= -1                    # face the camera (platter seen from below)
        L = np.array(LIGHT) / np.linalg.norm(LIGHT)
        shade = 0.45 + 0.55 * np.clip(Nw @ L, 0, 1)
        img[idx] = col * shade[:, None]
    rng = np.random.default_rng(seed * 100003 + int(yaw_deg * 10) * 997 + int(pitch_deg * 10))
    img += rng.normal(0, noise_sigma, img.shape).astype(np.float32)
    return np.clip(img, 0, 255).astype(np.uint8).reshape(height, width, 3)


def save_jpeg(arr, path: Path, K: dict):
    from PIL import ExifTags, Image
    from PIL.TiffImagePlugin import IFDRational   # phones write RATIONALs; a bare float becomes a DOUBLE
    im = Image.fromarray(arr)
    ex = Image.Exif()
    ex[0x010F] = MAKE
    ex[0x0110] = MODEL
    ex[0x0112] = 1
    sub = ex.get_ifd(ExifTags.IFD.Exif)
    sub[0x829A] = IFDRational(1, 120)                                   # exposure time
    sub[0x8827] = 100                                        # ISO
    sub[0x920A] = IFDRational(round(K["focal_mm"] * 100), 100)                             # FocalLength
    sub[0xA405] = int(round(K["f35"]))                       # FocalLengthIn35mmFilm
    ex[0x8769] = sub
    im.save(path, "JPEG", quality=93, exif=ex)


def _job(args):
    p, out, kw = args
    arr = render(p["yaw"], p["pitch"], **kw)
    K = intrinsics(kw["width"], kw["height"], kw["hfov_deg"])
    save_jpeg(arr, out / "images" / shot_name(p), K)
    return p["index"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=str(ROOT / "scans" / "_synthetic"))
    ap.add_argument("--rings", default=",".join(str(int(x)) for x in DEFAULTS["rings"]),
                    help="pitch of each ring in degrees, comma separated (use --rings=-15,15,45)")
    ap.add_argument("--yaw-step", type=float, default=DEFAULTS["yaw_step"])
    ap.add_argument("--distance", type=float, default=DEFAULTS["distance_mm"], help="camera to turn/tilt axes (mm)")
    ap.add_argument("--hfov", type=float, default=DEFAULTS["hfov_deg"])
    ap.add_argument("--size", default=f"{DEFAULTS['width']}x{DEFAULTS['height']}")
    ap.add_argument("--seed", type=int, default=DEFAULTS["seed"])
    ap.add_argument("--jobs", type=int, default=0, help="worker processes (0 = all cores)")
    a = ap.parse_args(argv)
    rings = [float(x) for x in a.rings.split(",") if x.strip()]
    w, h = (int(x) for x in a.size.lower().split("x"))
    out = Path(a.out)
    (out / "images").mkdir(parents=True, exist_ok=True)
    poses = rig_poses(rings, a.yaw_step)
    kw = dict(width=w, height=h, hfov_deg=a.hfov, distance_mm=a.distance, seed=a.seed)
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=a.jobs or None) as ex:
        for k, _ in enumerate(ex.map(_job, [(p, out, kw) for p in poses]), 1):
            if k % 10 == 0 or k == len(poses):
                print(f"  rendered {k}/{len(poses)}", flush=True)
    (out / "manifest.json").write_text(json.dumps(build_manifest(poses, rings, a.yaw_step, a.distance, (w, h)),
                                                  indent=1), encoding="utf-8")
    (out / "synthetic_truth.json").write_text(json.dumps(truth(), indent=1), encoding="utf-8")
    print(f"wrote {len(poses)} photos + manifest.json to {out} in {time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
