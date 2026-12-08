"""Edge finishing for printed parts, applied by build.py after each part is
generated: corner rounds and an elephant-foot chamfer, without touching fits.

Only CONVEX edges are changed, so a part only ever loses material: it can't
grow into a neighbour (the clash checks stay valid) and no hole, slot, bore
or pocket changes size. Edges are picked by geometry in the part's PRINT
orientation:

  chamfer  edges lying in the bed face        -> 45 deg chamfer (no elephant foot)
  r_v      straight edges parallel to print Z -> round (outside corners)
  r_top    edges lying in the top face        -> small round
  r_foot   straight edges parallel to ASSEMBLY Z that touch the part's
           assembly bottom (feet that drop into the ply base's pockets,
           whose inside corners the 5 mm bit leaves at R2.5)

If OpenCASCADE can't do a whole group it's split and retried, then retried
at half radius, so a part keeps every round it can get. Each step must
leave a valid shape with the same number of solids and a sane volume, or
it's thrown away.

Per-part options: a module may define SOFTEN = {"part": False | {...}};
"*" applies to the whole module. Set CAD_NO_SOFTEN=1 to skip it all.
"""
import os

import FreeCAD as App
import Part

V = App.Vector
DEFAULT = {"chamfer": 0.4, "r_v": 3.0, "r_top": 1.5, "r_foot": 0.0, "min_len": 2.0}
EPS = 1e-3


def options(mod, name, P=None):
    """Options for one part, or None to leave it alone. "protect" may be a
    callable(P) giving solids (assembly frame): edges inside them are skipped
    (serrations, bayonet lugs and detents)."""
    if os.environ.get("CAD_NO_SOFTEN"):
        return None
    table = getattr(mod, "SOFTEN", {})
    o = table.get(name, table.get("*", {}))
    if o is False:
        return None
    o = {**DEFAULT, **o}
    if callable(o.get("protect")):
        o["protect"] = o["protect"](P)
    return o


def _rotations(rot):
    if not rot:
        return []
    return rot if isinstance(rot[0], (tuple, list)) else [rot]


def _to_print(shape, rot):
    s = shape.copy()
    for r in _rotations(rot):
        s.rotate(V(0, 0, 0), V(*r[:3]), r[3])
    return s


def _from_print(shape, rot):
    s = shape.copy()
    for r in reversed(_rotations(rot)):
        s.rotate(V(0, 0, 0), V(*r[:3]), -r[3])
    return s


def _convex(shape, e):
    """True if the solid's material angle at the edge is under 180 deg."""
    faces = shape.ancestorsOfType(e, Part.Face)
    if len(faces) != 2:
        return False
    try:
        m = e.valueAt((e.FirstParameter + e.LastParameter) / 2.0)
        n = []
        for f in faces:
            u, v = f.Surface.parameter(m)
            nn = f.normalAt(u, v)
            n.append(nn)
        if n[0].dot(n[1]) > 0.999:          # tangent (e.g. the edge of a round)
            return False
        d = 0.05
        p = m + n[1] * d - n[0] * d
        q = m + n[0] * d - n[1] * d
        return not shape.isInside(p, 1e-4, True) and not shape.isInside(q, 1e-4, True)
    except Exception:
        return False


def _sig(e):
    m = e.valueAt((e.FirstParameter + e.LastParameter) / 2.0)
    return (round(m.x, 2), round(m.y, 2), round(m.z, 2))


def _line_along(e, axis):
    c = getattr(e, "Curve", None)
    if c is None or c.TypeId != "Part::GeomLine":
        return False
    d = e.Vertexes[-1].Point - e.Vertexes[0].Point
    return d.Length > 0 and abs(abs(d.normalize().dot(axis)) - 1) < 1e-6


def _ok(before, after):
    try:
        if not after.isValid() or len(after.Solids) != len(before.Solids):
            return False
        return abs(after.Volume - before.Volume) < 0.05 * before.Volume
    except Exception:
        return False


MAX_TRIES = 40            # rounding attempts per group per part (each one is a full OCC fillet)
MAX_EDGES = 400           # groups bigger than this are skipped (knurls, text): too slow to be worth it


def _apply(shape, sigs, op, r, budget):
    """Round/chamfer the edges whose signatures are in `sigs`; on failure split
    the set in two and retry each half, within budget[0] attempts."""
    edges = [e for e in shape.Edges if _sig(e) in sigs]
    if not edges or budget[0] <= 0:
        return shape, 0
    budget[0] -= 1
    try:
        out = shape.makeFillet(r, edges) if op == "fillet" else shape.makeChamfer(r, edges)
        if _ok(shape, out):
            return out, len(edges)
    except Exception:
        pass
    if len(edges) == 1:
        return shape, 0
    order = sorted({_sig(e) for e in edges})
    done = 0
    for half in (set(order[: len(order) // 2]), set(order[len(order) // 2:])):
        shape, n = _apply(shape, half, op, r, budget)
        done += n
    return shape, done

def soften(shape, rot, opt, log=None):
    """Finished copy of `shape` (assembly pose); rot = the part's print rotation."""
    s = _to_print(shape, rot)
    bb = s.BoundBox
    z0, z1 = bb.ZMin, bb.ZMax
    Z = V(0, 0, 1)
    report = []
    keep = [_to_print(k, rot) for k in (opt.get("protect") or [])]

    def free(e):
        m = e.valueAt((e.FirstParameter + e.LastParameter) / 2.0)
        return not any(k.isInside(m, 1e-3, True) for k in keep)

    def run(label, pick, op, r):
        nonlocal s
        if not r:
            return
        n_total = 0
        budget = [MAX_TRIES]
        for rr in [x for x in (r, r / 2.0, r / 4.0) if x >= 0.5 or x == r]:   # big radius first, smaller where it won't fit
            sigs = {_sig(e) for e in s.Edges if pick(s, e) and free(e) and _convex(s, e)}
            if len(sigs) > MAX_EDGES:
                report.append(f"{label} skipped ({len(sigs)} edges)")
                return
            s, n = _apply(s, sigs, op, rr, budget)
            n_total += n
        report.append(f"{label} {n_total}")

    long_enough = lambda e: e.Length >= opt["min_len"]
    # feet first (largest radius), in assembly Z
    if opt["r_foot"]:
        za = shape.BoundBox.ZMin
        Za = _to_print_dir(V(0, 0, 1), rot)
        def foot(sh, e):
            if not _line_along(e, Za):
                return False
            # touches the assembly bottom: an end at the assembly zmin
            ends = [_from_print(Part.Vertex(v.Point), rot).Point.z for v in e.Vertexes]
            return min(ends) < za + 0.01 and long_enough(e)
        run("feet", foot, "fillet", opt["r_foot"])
    run("corners", lambda sh, e: _line_along(e, Z) and long_enough(e), "fillet", opt["r_v"])
    run("top", lambda sh, e: e.BoundBox.ZMin > z1 - EPS and e.BoundBox.ZMax < z1 + EPS, "fillet", opt["r_top"])
    run("bed", lambda sh, e: e.BoundBox.ZMax < z0 + EPS, "chamfer", opt["chamfer"])
    if log is not None:
        log.append(", ".join(report))
    return _from_print(s, rot)


def _to_print_dir(v, rot):
    p = Part.Vertex(v)
    o = Part.Vertex(V(0, 0, 0))
    a = _to_print(p, rot).Point - _to_print(o, rot).Point
    return a.normalize()
