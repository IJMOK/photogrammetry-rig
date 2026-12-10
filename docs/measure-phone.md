# Measure your phone

For a phone other than the Pixel 8a. Five minutes with calipers; it lets the CAD, the clash checks and
`scan.py plan` know your phone. The universal jaws (`cradle_jaw_uni`) and the universal polariser arm
work without any of this. You only need the file to check clearances or to get `plan`'s numbers right.

1. Copy `cad/phones/_template.json` to `cad/phones/<make_model>.json`.
2. **Size** (calipers, in mm): length, width, thickness. Measure **with the case you'll scan with**, and
   fill in `cased` (or `bare` if no case). Set `use` to match. The universal jaws take 140-170 x 64-80 x 7-12.
3. **Camera**, looking at the back with the phone upright (top edge up):
   - `lens_from_top`, `lens_from_left`: the main lens's centre from the top edge and the left edge.
     The main lens is usually the biggest; check by covering lenses one at a time with the camera app open.
   - `bar_top_from_top`, `bar_bottom_from_top`: the camera bump's top and bottom edges.
   - `bar_proud_of_case_back`: how far the bump stands off the back (or off the case).
4. **Field of view** (for `scan.py plan`): put a ruler flat on a table, the phone face up 200 mm above it
   (lens at 200 mm), main camera at 1×, and read the ruler's width across the frame: `hfov_deg =
   2 * atan(width / 2 / 200)` in degrees; the same for height → `vfov_deg`. Or run
   `python tools/scan.py calibrate phone` with the centring gauge.
5. **Close focus**: the nearest distance at which a printed page is sharp at 1× → `close_focus_mm`
   (`scan.py calibrate focus` measures it on the rig).
6. Which way up: for the universal jaws put the **lens edge down** unless the lens sits near the middle
   of the edge (`buttons_edge` = whichever edge that puts on the ledges).
7. To build the CAD for it: set `phone,<make_model>` in `cad/params.csv` and run `python tools/cad.py
   cradle`, then `python tools/cad.py clash cradle`; `python tools/scan.py plan --phone-profile <make_model> ...` picks up the camera block.
