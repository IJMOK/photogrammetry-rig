# Processing guide

From photos to a printable mirrored wing on the Bambu P1S. Windows only.

> On this PC (Quadro K4000, too old for the GPU tools) the route is COLMAP + OpenMVS on the CPU, scripted by
> `tools/process.py`: see [processing.md](processing.md). The Blender, calipers and printing sections below still apply.

Facts checked December 2026. Software menus change between versions; names below may differ slightly in yours.

---

## 1. Software options

| Software | Cost (Dec 2026) | Good | Not so good |
|---|---|---|---|
| **RealityScan** (desktop, was RealityCapture) | Free for individuals and businesses under US$1 million revenue a year; no feature limit ([licence](https://www.realityscan.com/license?lang=en-us); [All3DP](https://all3dp.com/4/realitycapture-is-now-realityscan-its-free-and-has-powerful-new-ai-features/)). Not included in Unreal subscriptions from 27 May 2026 ([Epic](https://www.unrealengine.com/blog/we-are-updating-unreal-engine-twinmotion-and-realitycapture-pricing-in-late-april?lang=en-US)). | Fast. Built-in AI masking for turntable shots ([RealityScan 2.0 notes](https://www.realityscan.com/news/realityscan-20-new-release-brings-powerful-new-features-to-a-rebranded-realitycapture); [CG Channel](https://www.cgchannel.com/2025/06/epic-games-releases-realityscan-2-0-and-realityscan-mobile-1-7/)). Easy scale constraints. | Needs an Epic account. NVIDIA GPU (CUDA) needed for meshing. AI masking wants ~10 GB VRAM ([Radiance Fields](https://radiancefields.com/realityscan-2-0-released)). |
| **Meshroom** (AliceVision) | Free, open source. Latest stable 2025.1.0 ([releases](https://github.com/alicevision/Meshroom/releases)). | Node graph. Templates. Segmentation plugin for masks ([Digital Production](https://digitalproduction.com/2025/08/20/meshroom-2025-1-templates-plugins-and-photometric-stereo.md)). | Slow. Depth maps need NVIDIA CUDA. Won't start from Program Files; unzip to e.g. `C:\Meshroom` ([report](https://groups.google.com/g/alicevision/c/a9xGujkF-6c)). |
| **COLMAP + OpenMVS** | Free, open source. COLMAP 4.x Windows builds ([COLMAP install](https://colmap.github.io/install); [releases](https://github.com/colmap/colmap/releases)). | Very controllable. Good alignment. | Most steps by hand. OpenMVS is a separate tool. Steepest learning curve. |
| **Agisoft Metashape** | 30-day full trial, then demo mode with no save or export ([Agisoft support](https://agisoft.freshdesk.com/support/solutions/articles/31000135259)). Standard about US$179 one-off ([FileHorse](https://www.filehorse.com/download-agisoft-metashape)). | Mature. Good masking tools and scale bars. | Trial expires. Standard is paid after that. |

**Recommendation:** RealityScan. It is free for you, handles masks well and has scale tools built in. Use Meshroom if you have no NVIDIA GPU or want fully open source.

---

## 2. The turntable problem

- The object moves. The background does not.
- To the software, the still background looks like a camera that never moved. The moving object says it did. Alignment fails or splits.
- Fix it with **masks** that hide everything except what moves with the object.
- A dark plain background (capture guide, section 2) makes masks easy and sometimes unnecessary.

What to keep in the mask:
- **Pass 1 alone**: wing + hex key + platter (they all move together; the platter's blobs help alignment and the crosshairs give scale).
- **Pass 1 + pass 2 together**: **wing only**. The wing moved on the key between passes, so the key and platter would disagree.

---

## 3. Recommended path: RealityScan

### 3.1 Prepare
1. Copy photos to the PC: `scan\wing\pass1`, `scan\wing\pass2`.
2. Delete blurred or empty frames. Check the count matches the profile.
3. Use the JPEGs. Keep DNGs aside.

### 3.2 Quick test
1. New project. Add the `pass1` folder.
2. Run **Align Images**.
3. You want **one component** with nearly all images. If you get several, masks are needed (next step) or the capture needs fixing.

### 3.3 Masks
1. Select all images. Run the **AI masking** tool (in the image/mask tools; exact name varies by version).
2. Check a sample of masks at each ring, especially edge-on views of the wing.
3. Fix bad masks with the built-in mask editor.
4. For pass 1 alone you can keep the platter in the mask. For a combined pass 1 + 2 project, mask to the **wing only**.
5. Make sure alignment is set to use the masks, then re-run **Align Images**.

### 3.4 Combine the two passes
1. Add `pass2` to the same project, with wing-only masks on all images.
2. Align again. Ideally both passes land in **one component**.
3. If they stay separate, add **control points**: pick 4 or more distinct marks on the wing (paint edges, corners, the hex hole). Place each in 3 or more photos from each pass. Align again.
4. Fallback: process each pass separately and join the meshes in Blender (align by hand, then boolean union or remesh).

### 3.5 Scale with the 50 mm crosshairs
Do this in a project that contains the platter (pass 1 with platter in the mask).
1. Place a control point on the centre of crosshair A in at least 3 photos.
2. Do the same for crosshair B.
3. Create a **distance constraint** between A and B. Set it to **50 mm** (0.050 m if units are metres).
4. Run **Update** or re-align so the scale applies.
5. Check: measure another known distance. It should be within about 0.1 mm.

If the combined wing-only project has no platter, scale in Blender instead (section 5.2).

### 3.6 Build the mesh
1. Set the reconstruction region tight around the wing.
2. **Calculate Model** at Normal detail first. Use High detail for the final.
3. Use **Filter** or **Clean** tools to drop floating bits.
4. Simplify to about 500k–1M triangles for export.
5. Texture is optional. It helps with paint matching later.
6. Export **OBJ** or **PLY**. Units: millimetres if offered.

---

## 4. Alternative: Meshroom

1. Unzip Meshroom outside Program Files, e.g. `C:\Meshroom`.
2. Open it. Choose the **Photogrammetry** pipeline (or an object/turntable template if listed).
3. Drop the photos in.
4. Masks:
   - **Dark plain background**: add an **ImageMasking** node (HSV key on the background colour). Feed it into the depth map and meshing nodes.
   - **Busy background**: use the **segmentation** plugin node to produce masks.
5. Start. Check the **StructureFromMotion** node: nearly all cameras should be placed.
6. Meshroom output is not to scale. Scale it in Blender (section 5.2).

COLMAP + OpenMVS follows the same idea: feature extraction with masks, matching, mapping, then OpenMVS densify, mesh, refine. Use it only if you want full control.

---

## 5. Blender

Blender with the **3D Print Toolbox** extension. Install it from **Edit → Preferences → Get Extensions** and search "3D Print Toolbox" ([Blender project page](https://projects.blender.org/extensions/print3d_toolbox/wiki); [manual](https://docs.blender.org/manual/en/4.1/addons/mesh/3d_print_toolbox.html)).

### 5.1 Import and set units
1. **File → Import** the OBJ or PLY.
2. **Scene Properties → Units**: Metric, Unit Scale **0.001**, Length **Millimetres**.
3. Check the wing's size in the N-panel (**Item → Dimensions**).

### 5.2 Scale (if not done in RealityScan)
1. Import a mesh that includes the platter crosshairs.
2. Enable **Edge Length** display (Overlays → Measurement) or use the **Measure** tool.
3. Snap between the two crosshair centres. Note the distance `d`.
4. Scale factor = 50 / `d`. Select all, **S**, type the factor, Enter.
5. **Ctrl+A → Scale** to apply.
6. Re-measure. It should read 50.0 mm.

### 5.3 Clean up
1. Delete the hex key, platter and any stray bits (Edit mode, select, **X**).
2. **Select → Select All by Trait → Loose Geometry**, delete.
3. **Mesh → Clean Up → Merge by Distance** (0.01 mm).
4. Fill holes left by the hex key: select the hole edge, **F** or **Grid Fill**, or use 3D Print Toolbox **Make Manifold**.
5. Smooth lumpy patches with the Smooth sculpt brush. Do not smooth the edges.

### 5.4 Decimate
1. Add a **Decimate** modifier, Collapse.
2. Aim for 100k–300k triangles. Plenty for a 76 mm part.
3. Check edges and painted detail lines still look right. Apply.

### 5.5 Mirror to make the lost wing
The lost wing is the mirror image of the one you scanned.

Option A, quick:
1. Duplicate the wing (**Shift+D**, right-click to cancel move).
2. **S X -1** Enter (mirror across X; pick the axis that runs across the bird's body).
3. **Ctrl+A → Scale** to apply.
4. Edit mode, select all, **Mesh → Normals → Recalculate Outside** (**Shift+N**).

Option B, modifier:
1. Add a **Mirror** modifier, choose the axis, untick the original if you only want the copy (or apply then delete the original half).
2. Apply. Recalculate normals.

Always check normals afterwards: **Overlays → Face Orientation**. Outside should be blue, not red.

### 5.6 Solidify and repair
- A scan of a solid wing should already be closed. Do **not** add Solidify to a closed mesh.
- If the scan is only a shell (one side open), add **Solidify** with the real thickness from your calipers. Apply.
- Run 3D Print Toolbox **Check All**:
  - Non-manifold edges: 0
  - Intersecting faces: 0
  - Zero-area faces and edges: 0
  - Thickness: no area thinner than 0.8 mm (two 0.4 mm lines).
- Use **Make Manifold** to fix. Run **Check All** again.
- If it will not go manifold, add a **Remesh** modifier (Voxel, 0.1–0.15 mm). Apply. Check again.

### 5.7 Fixing to the bird
- Copy the mounting feature (hole, peg or slot) from the original, mirrored.
- Measure it with calipers. Make holes about 0.1–0.2 mm bigger for a push fit.
- If the mount is hidden, model it fresh with a boolean.

### 5.8 Export
- **File → Export → STL**. Tick **Selection only**. Scale 1.0. Units mm.
- Bambu Studio reads STL and 3MF. STL is enough here.
- Open in Bambu Studio and check the size before slicing.

---

## 6. Check scale with calipers

Measure the original wing and the model. Note each in a table.

| Measure | Original (mm) | Model (mm) |
|---|---|---|
| Overall length (tip to root) | ~76 | |
| Max width | ~31 | |
| Thickness at root | | |
| Thickness near tip | | |
| Mounting hole or peg diameter | | |
| Hole centre to root edge | | |
| One feather groove spacing or painted line, if crisp | | |

- Aim for within **±0.2 mm**. A consistent error (say all 2 % big) means scale is off; rescale.
- Uneven errors mean a bad mesh or bad alignment; re-check the capture.
- Print the first copy fast and **compare it to the original side by side** before the final.

---

## 7. Printing on the P1S

### Material and settings
- **PLA** (matte PLA hides layer lines and takes primer well).
- Layer height **0.08 mm** (Extra Fine) for the final, **0.12 mm** for a test. Bambu Studio has system profiles at these heights for the 0.4 mm nozzle.
- Consider **variable layer height** to keep curved areas fine and flat areas fast.
- Walls: 3. Infill: 15–20 % gyroid (it is mostly wall anyway).
- Seam: **Back** or **Aligned**, placed on the root or the hidden side.
- A 0.2 mm nozzle gives sharper feather detail if you have one. Expect a much slower print.

### Orientation
- Lay the wing **flat, show side up**. The top surface will be the smoothest.
- If the wing is curved, tilt it slightly so the curve is gentle against the layers, and use **tree supports** on the underside only.
- Put supports on the hidden (back) face, never the show face.
- Try **ironing** on the top surface if it is flat enough.
- Use a brim (3–5 mm) if the contact area is small.

### Painting to match
1. Light sand: 400 then 800 grit. Wet sand for the final pass.
2. **Filler primer** (grey or white), 2 thin coats. Sand 800 again.
3. Match colours under the same light as the clock will live in. Daylight is best.
4. Take the original wing to the paint shelf and compare swatches, or mix acrylics and test on a scrap print.
5. Paint thin coats. Mask hard lines with fine masking tape.
6. Match the finish: the original is **glossy**, so finish with a gloss clear coat. Test on scrap: some clears yellow or react with acrylics.
7. Let it cure 24 h before fitting.
