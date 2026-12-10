"""Picture of a printed part as it sits on the bed, for reviewing printability.

    python tools/render_part.py <part> [<part> ...] [--out DIR]

Reads cad/out/stl/<part>.stl (print orientation, bed = z 0) and writes
<out>/<part>.png: four views (two isometric from opposite sides, front, top).
Faces are grey, the bed is a pale square; faces pointing down more steeply than
45 deg that are NOT on the bed are RED (overhangs and bridges: supports or a
fix needed), and faces between 45 and 35 deg are ORANGE (borderline). Default
out: cad/out/review.
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent


def read_stl(path: Path) -> np.ndarray:
    data = path.read_bytes()
    n = struct.unpack("<I", data[80:84])[0]
    if len(data) == 84 + 50 * n:
        rec = np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
        return rec["v"].reshape(-1, 3, 3).astype(float)
    pts = [[float(x) for x in ln.split()[1:4]] for ln in data.decode("ascii", "replace").splitlines()
           if ln.strip().startswith("vertex")]
    return np.array(pts, float).reshape(-1, 3, 3)


def colours(tri: np.ndarray) -> list:
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(n, axis=1)
    ln[ln == 0] = 1
    nz = n[:, 2] / ln
    zmin = tri[:, :, 2].min(axis=1)
    out = []
    shade = 0.55 + 0.35 * np.abs(n[:, 0] / ln * 0.3 + n[:, 1] / ln * 0.5 + nz * 0.8)
    for k in range(len(tri)):
        on_bed = zmin[k] < 0.3 and nz[k] < -0.99
        if nz[k] < -0.7071 and not on_bed:
            out.append((0.9, 0.1, 0.1))
        elif nz[k] < -0.5736 and not on_bed:
            out.append((1.0, 0.6, 0.1))
        else:
            g = min(1.0, shade[k])
            out.append((g * 0.8, g * 0.82, g * 0.86))
    return out


def render(part: str, out_dir: Path) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    stl = ROOT / "cad" / "out" / "stl" / f"{part}.stl"
    tri = read_stl(stl)
    if len(tri) > 120000:                                   # keep it quick: drop tiny facets evenly
        tri = tri[:: len(tri) // 120000 + 1]
    cols = colours(tri)
    lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0)
    span = (hi - lo).max()
    mid = (hi + lo) / 2
    views = [("iso", 25, -55), ("iso, other side", 25, 125), ("front (-Y)", 0, -90), ("top", 90, -90)]
    fig = plt.figure(figsize=(14, 11))
    for i, (name, el, az) in enumerate(views, 1):
        ax = fig.add_subplot(2, 2, i, projection="3d")
        b = span * 0.55
        bed = np.array([[[mid[0] - b, mid[1] - b, 0], [mid[0] + b, mid[1] - b, 0], [mid[0] + b, mid[1] + b, 0],
                         [mid[0] - b, mid[1] + b, 0]]])
        ax.add_collection3d(Poly3DCollection(bed, facecolors=(0.85, 0.9, 1.0, 0.5), edgecolors="none"))
        ax.add_collection3d(Poly3DCollection(tri, facecolors=cols, edgecolors=(0, 0, 0, 0.08), linewidths=0.1))
        ext = np.maximum(hi - lo, span * 0.05)
        ax.set_xlim(lo[0], lo[0] + ext[0])
        ax.set_ylim(lo[1], lo[1] + ext[1])
        ax.set_zlim(0, max(hi[2], ext[2]))
        ax.set_box_aspect((ext[0], ext[1], max(hi[2], ext[2])))
        ax.computed_zorder = False
        ax.view_init(el, az)
        ax.set_title(name)
        ax.set_xlabel("x")
        ax.set_ylabel("y")
        ax.set_zlabel("z (up)")
    size = hi - lo
    fig.suptitle(f"{part}: {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} mm as printed "
                 "(red = overhang > 45 deg, orange = 35-45 deg, blue = bed)")
    fig.tight_layout()
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{part}.png"
    fig.savefig(out, dpi=80)
    plt.close(fig)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("parts", nargs="+")
    ap.add_argument("--out", default=str(ROOT / "cad" / "out" / "review"))
    a = ap.parse_args(argv)
    for p in a.parts:
        print(render(p, Path(a.out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
