# Part review brief, wave 2: form, function and collisions (10 Dec 2026)

Wave 1 reviewed every part for printability and strength (`docs/review/<group>.md`).
Wave 2 reviews the same parts for **what they do**: does each part do its job, fit its
neighbours, assemble, and stay clear of everything as the rig moves? **Review only.**
Edit nothing except your own output file. Do not run FreeCAD (freecadcmd).

## The rig in one paragraph

A motorised 2-axis phone photogrammetry rig to scan a ~76 x 31 mm toucan-clock wing.
The object sits on a holder on a 140 mm (or 250 mm) platter. The platter turns (yaw,
printed herringbone 4:1, NEMA17 in `yaw_housing`) and the whole turntable tilts on two
cradle arms about a horizontal pitch axis (printed 5:1 herringbone planetary on a NEMA17
on `upright_drive`; 608 bearings on M8 axles in both uprights; home switches KW11-3Z or
A3144 hall on both axes). The camera (Pixel 8a, or any phone in the universal jaws) is
fixed on a post (rail, column, sliding head, 15 deg tilt, Arca clamp) on +Y, with its lens
on the yaw axis. Two LED panels with polariser film stand either side. An ESP32 + 2x
TMC2209 box drives it. Everything stands on a 12 mm ply base routed on a CNC.
Frame: yaw axis = Z, camera on +Y, pitch axis along X at z 101.6; pitch +90 = platter
faces the camera; pitch range -45..+90.

## What to check, per part

1. **Function:** what is it for, and does the geometry do it? (Loads, travel, adjustment
   range, locking, detent, spring force, the user's hands: can a knob be turned, a
   screw reached, a phone dropped in, a cable routed?)
2. **Fits and tolerances:** every mating feature against its partner (params.csv has
   the fit allowances from Rob's coupon prints: insert 4.0, D-bore 5.4, hex 5.2, 608
   seat 22.25, M8 8.3; tol_fit 0.2 / tol_slide 0.3 / tol_press 0.1). Bought parts:
   check sizes against `docs/bom.md` and `vitamins()` in the module.
3. **Assembly:** can it be put together in the order `docs/assembly.md` says, with the
   tools a person has? Screws that can't be reached, inserts that can't be pressed,
   parts that must be fitted before something else blocks them.
4. **Collisions:** `cad/out/review/clash.txt` (static clash per module, zero found) and
   the pitch sweep (-45..+90 clear). Think about what those checks DON'T cover: cables,
   fingers, the phone and its case, the object on the holder (76 x 31 mm wing on a hex
   key), the yaw rotation combined with pitch, between modules (e.g. a light stand vs a
   pitch arm), screw heads/nuts that aren't modelled. Use `cad/scripts/rig.py`
   (placements) and the module `vitamins()`.
5. **Form:** anything clumsy, over-heavy or wasteful (print time, material), or that
   could be simpler with the same function.

Take wave 1's findings into account: if a printability fix (a chamfer, a teardrop, a
reorientation) would break a fit or a clearance, say so.

## Evidence

Everything from wave 1 (`docs/review/brief.md`), plus `docs/review/<group>.md` (wave 1
findings for your group), `cad/out/review/clash.txt`, `cad/scripts/check_sweep.py`
(what the sweep tests), `cad/scripts/rig.py`, `docs/assembly.md`, `docs/bom.md`,
`docs/open-questions.md`, `docs/workflow-plan.md`. STEP files of each part (print
orientation) are in `cad/out/step`; `cad/out/step/rig_assembly.step` is the whole rig
in place (large). You may analyse STLs with Python/numpy.

## Output

Append to your group's file `docs/review/<group>.md` a new top-level section
`## Wave 2: form, function, collisions`, one sub-section per part:

```
### <part>
Verdict: OK | minor | needs fix | redesign
- [severity] finding, where, proposed fix with numbers.
```

End with "Top fixes (wave 2)" (max 10, ranked) and "Conflicts with wave 1" (any wave 1
fix that would break something, and what to do instead). Be concrete; don't invent
problems; if a part is fine say OK in one line.
