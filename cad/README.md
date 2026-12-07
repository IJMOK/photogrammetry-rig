# CAD

FreeCAD 1.1. The **Python scripts are the source of truth**: every printed part
is generated from `params.csv` by a script in `scripts/parts/`. The `.FCStd`
files in `parts/` and the STEP/STL in `out/` are build outputs (committed so
they can be opened without building).

| Path | What |
|---|---|
| `params.csv` | master parameters: printer, tolerances, fasteners, gears, bayonet, object, camera. Edit and rebuild |
| `parts.csv` | register of every printed part with the bought hardware it uses (feeds `docs/bom.md`) |
| `phones/` | one parameter file per phone (Pixel 8a first) |
| `scripts/lib/` | `params.py` (CSV → namespace + Spreadsheet), `gears.py` (involute, herringbone, ring gears), `bayonet.py`, `body.py` (Bodies, labels, holes, export) |
| `scripts/parts/` | one module per group of parts, each with a `PARTS` table |
| `build.py` | builds Bodies → `parts/<module>.FCStd`, exports `out/step` + `out/stl`, writes `docs/cad-checks.md` |
| `finish_gui.py` | run in the FreeCAD GUI after a headless build so the files open with their Bodies shown |
| `bambu/` | Bambu Studio process preset for slicing |

## Build

```
python tools/cad.py                # every module, headless (freecadcmd)
python tools/cad.py coupon         # one module
python tools/slice.py coupon cad/out/stl/coupon_*.stl   # slice a plate, grams/time into docs/print-guide.md
```

Then in FreeCAD (or via the MCP): `exec(open(r"<repo>/cad/finish_gui.py").read())`.

Each `.FCStd` holds a `params` Spreadsheet with the values it was built from,
and one PartDesign Body per printed part (the generated solid is the Body's
base feature, so you can add your own features on top in FreeCAD if needed,
but they'll be lost on the next rebuild unless they go into the script).

## Fasteners

M3 brass heat-set inserts (hole `insert_d`, depth `insert_l`) for every
part-to-part joint; M4 bolts with printed knobs over captive nuts for the
adjusters; 1/4"-20 only where the two LED panels mount.

## Gears

Involute, 20° pressure angle, herringbone (helix 25°) so printed gears don't
walk axially. Backlash and centre-distance allowance come from the coupon.
Yaw: 15T → 60T, module 1.5 (4:1). Pitch: planetary sun 12 / planets 18 /
ring 48, module 1.25 (5:1).
