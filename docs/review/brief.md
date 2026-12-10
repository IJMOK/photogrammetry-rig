# Part review brief (10 Dec 2026)

Rob reviewed the rig in NX and found the design "rife" with two kinds of fault:

1. **Strength:** sharp inside corners everywhere (e.g. where the cradle arm's leg meets
   its beam; where the spine meets the Arca dovetail). `lib/soften.py` only rounds
   OUTSIDE edges, so no inside corner has ever been chamfered. Rob wants good-sized
   45 deg chamfers on inside corners, as big as the space allows, wherever nothing
   mates with that corner.
2. **Printability:** e.g. the cradle arm prints on its side, so its round pivot end and
   the horizontal M8 hole have flat round tops that sag; the M8 nut hex has a lopsided
   half-chamfer. Nut pockets should have a lead-in chamfer on all six sides.

Nothing gets changed until Rob has seen the reviews. **Your job is to review, not fix.**
Do not edit any file except your own review file. Do not run FreeCAD (freecadcmd);
everything you need is already generated.

## The printer and rules of thumb

- Bambu Lab P1S, 0.4 nozzle, 0.2 mm layers, PETG for structural parts (PLA for some
  holders/platter). Bed 256 x 256, keep the 18 x 28 mm front-left cutter corner clear.
- No supports, unless a part truly can't avoid them (then say how much and where).
- Overhangs: 45 deg from vertical is the limit. Bridges: flat ceilings are OK up to
  ~10 mm span, poor above ~20 mm.
- Holes with a horizontal axis (as printed) need a teardrop (45 deg pointed roof) or a
  flat/diamond top over ~3 mm diameter. Vertical holes are fine.
- Nut/bolt-head hex pockets: if the axis is horizontal as printed, a vertex should point
  up (pointed roof, no flat ceiling). Every hex pocket wants a 0.5-1 mm lead-in chamfer on
  all six edges at the mouth.
- Elephant foot: bed-face edges have a 0.4 mm chamfer already (soften.py).
- Minimum wall ~1.2 mm (3 lines), minimum printable feature ~0.8 mm.
- Layer direction: printed parts are weakest across layers. Check that the main load in
  service doesn't try to peel layers apart (e.g. a cantilever whose bending stress is
  across the layer lines, a screw boss that splits along a layer).
- Inside corners: a sharp inside corner under load is where it cracks. Recommend a 45 deg
  chamfer size per corner (or a fillet if it prints better), unless the corner must stay
  sharp because something mates into it (nut seat, bearing shoulder, dovetail that a
  clamp grips, a slot a T-nut slides in, the bed face).

## Evidence (already generated, read these)

- `cad/scripts/parts/<module>.py`: the source of truth. Each part is a function; the
  `PARTS` dict at the bottom gives (function, material, print note, print rotation).
  `SOFTEN` gives the outside-edge rounding per part. `vitamins()` (where present)
  models bought parts (motors, bearings, bolts) for the clash check.
- `docs/print-review.md`: automatic scan per part in PRINT orientation (bed = z 0):
  sharp inside edges (count, total length, the longest ones with positions), horizontal
  holes with a round (sagging) top, and downward faces steeper than 45 deg not on the
  bed (overhangs/bridges; "span" = the narrower size of that face). The scan skips
  parts with >1500 edges (gears, textured discs): judge those by eye.
- `cad/out/review/<part>.png`: four views of each part as it sits on the bed. RED faces
  are overhangs > 45 deg, ORANGE 35-45 deg, the pale square is the bed. The renderer is
  matplotlib, so depth sorting is imperfect: trust the colours more than the occlusion.
  Make extra views if you need them:
  `python tools/render_part.py <part> --out <your scratch folder>` (edit nothing in the
  repo; pass a scratch folder).
- `cad/out/stl/<part>.stl`: the printed mesh (print orientation). You may analyse it
  with Python/numpy (read-only).
- `cad/out/review/clash.txt`: clash results per module and the pitch sweep.
- `docs/assembly.md`, `docs/bom.md`, `cad/parts.csv`, `docs/print-guide.md`,
  `cad/scripts/rig.py` (where each module sits in the rig), `cad/params.csv`.

## Output

Write `docs/review/<your group>.md`. One section per part, in this form:

```
### <part> (<module>.py: <function>, printed <how>)
Verdict: OK | minor | needs fix | redesign
Printability:
- [severity] finding. Where (print-frame mm or the feature in the code). Proposed fix,
  with numbers (e.g. "45 deg chamfer 6 mm on the leg/beam inside corner, both sides";
  "teardrop the 8.3 M8 hole, point up (+z as printed)").
Strength:
- ...
```

Severity: **[high]** will fail to print, needs supports, or will break in use;
**[med]** prints badly or is weak but works; **[low]** cosmetic or nice to have.

End the file with a short ranked "Top fixes for this group" list (max 10), and a list of
any finding you are unsure about (say why).

Be concrete and honest. If a part is fine, say "OK" in one line. Don't invent problems.
Do not propose changes that would break a fit (bearing seats, inserts, gear teeth,
dovetails, bayonets, sliding fits): flag them as "must stay sharp" instead.
