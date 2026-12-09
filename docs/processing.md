# Processing on this PC: COLMAP + OpenMVS (CPU)

`tools/process.py` turns a scan folder into a checked mesh. The scan folder is the
one `tools/scan.py` writes (`scans/<name>/`). It runs COLMAP for alignment and
OpenMVS for the dense cloud, mesh and texture, all on the CPU. It finishes with a
report that says PASS, WARN or FAIL and what to do next.

Why the CPU: the PC's Quadro K4000 is CUDA compute 3.0. That is too old for
RealityScan's GPU steps and for current Meshroom builds (decision 1 in
[workflow-plan.md](workflow-plan.md)). COLMAP's alignment and all of OpenMVS run
on the CPU. They're slower, but they work.

The older [processing guide](processing-guide.md) still covers the other packages,
Blender clean-up, scale checks with calipers and printing.

---

## 1. Install (once)

Nothing gets installed by `process.py` itself. It looks for the tools in this order:
- the command-line option (`--colmap`, `--openmvs-dir`);
- the environment variables (`COLMAP_EXE`, `OPENMVS_DIR`);
- the PATH;
- the usual folders (`C:\Tools\COLMAP`, `C:\Tools\OpenMVS`, ...).

### COLMAP
1. Open <https://github.com/colmap/colmap/releases> and download the **Windows
   no-CUDA** zip. The name is something like `colmap-x64-windows-nocuda.zip`. The
   CUDA build would also run on the CPU, but the no-CUDA one avoids CUDA DLL
   trouble on the K4000.
2. Unzip it to `C:\Tools\COLMAP`. You should then have `C:\Tools\COLMAP\COLMAP.bat` and `bin\colmap.exe`.
3. Optional: double-click `COLMAP.bat` to check that the GUI opens. The GUI is
   handy later for looking at the sparse model (File > Import model >
   `process\sparse\0`).
4. Tell `process.py` where it is (then open a new terminal):
   ```
   setx COLMAP_EXE C:\Tools\COLMAP\bin\colmap.exe
   ```
   `process.py` puts the zip's `lib` folder on the PATH, as `COLMAP.bat` does, so
   the DLLs are found.

### OpenMVS
1. Open <https://github.com/cdcseacave/openMVS/releases> and download the
   **Windows x64** archive. It may be a `.7z` file: 7-Zip opens it. If the newest
   release has no Windows build, take the most recent one that does.
2. Unzip it to `C:\Tools\OpenMVS`. The binaries needed are `InterfaceCOLMAP`,
   `DensifyPointCloud`, `ReconstructMesh`, `RefineMesh` and `TextureMesh` (`.exe`).
3. If they complain about `VCRUNTIME140.dll` or `MSVCP140.dll`, install the
   Microsoft Visual C++ Redistributable (x64).
4. Then, in a new terminal:
   ```
   setx OPENMVS_DIR C:\Tools\OpenMVS
   ```
   If the build knows `--cuda-device`, `process.py` passes `--cuda-device -2`,
   which means CPU.

### Python extras
- `numpy` and `Pillow` are already on this PC. They give the blur and exposure
  checks and the masks.
- Optional: `pip install opencv-contrib-python trimesh`. OpenCV adds ArUco target
  detection and trimesh adds the watertight check. A built-in check is used without
  trimesh.
- Decision 8 says to use a venv for these. Either way works.

### Check
```
python tools/process.py doctor
```
It lists each tool with its path and version, the CPU flags it will use, Python
modules, RAM and free disk. Anything missing comes with the line that installs it.
The exit code is 0 when it's ready.

Free disk: OpenMVS depth maps take roughly 20-60 MB per photo at `high`. Keep
30 GB free for a 300-photo scan. Delete `process\mvs\*.dmap` once a model is good.

---

## 2. Run

```
python tools/process.py run wing01                       # = scans/wing01, quality medium
python tools/process.py run scans/wing01 --quality high --resume
python tools/process.py report wing01                    # rebuild and print the report
python tools/process.py scale wing01 --mm 50 --model-dist 0.4213
```

| Option | What it does |
|---|---|
| `--quality low/medium/high` | See the table below. Start with `low` on a quick scan. |
| `--resume` | Skip every step whose output is already there. After any step re-runs, all later steps re-run too. |
| `--fresh` | Start again. The old `process` folder is kept as `process.old-<time>`. |
| `--force` | Carry on past failed photo or alignment checks, which otherwise stop the run before the slow dense steps. |
| `--mask` | Experimental background masks (section 5). |
| `--skip-blurry` | Leave out soft photos. Identical duplicates and unreadable files are always left out. |
| `--matcher` | `auto` (the default): exhaustive up to 300 photos, above that pose pairs from `poses.csv`. Also `exhaustive`, `pairs`, `sequential`, or `vocab --vocab-tree FILE`. |
| `--pair-angle 45` | For pose pairs: only match photos whose views are within this angle of each other. |
| `--camera-model` | `SIMPLE_RADIAL` (the default; phone JPEGs are already mostly undistorted) or `OPENCV`. |
| `--refine` / `--no-refine` | RefineMesh. By default it runs at `high` only. |
| `--scale-mm`, `--scale-model-dist`, `--scale-points`, `--camera-distance-mm` | Scale (section 6). |
| `-v` | Also show the tools' own output. Otherwise it goes only to `process\log.txt`. |

A run with no `--resume` refuses to touch an existing `process` folder.
Changing `--quality` on a `--resume` run doesn't redo steps that are already done:
use `--fresh` for that.

| Quality | SIFT size | Undistorted size | OpenMVS dense level | Refine | Texture level |
|---|---|---|---|---|---|
| low | 1600 px | 2000 px | 2 (about 500 px depth maps) | no | 2 |
| medium | 2400 px | 3200 px | 2 (about 800 px) | no | 1 |
| high | 3200 px | full (4080) | 1 (about 2040 px) | yes | 0 |

Each dense level halves the image. For the 76 mm wing filling about 60 % of the
frame, `medium` gives roughly 0.15 mm per depth pixel and `high` about 0.06 mm.

### Expected run times on this PC (CPU, 4 cores / 8 threads, 24 GB)

These are **rough estimates, not yet measured** on this PC. `process\log.txt` and the report's step table record the
real times. Update this table after the first real runs.

| Step | ~150 photos | ~300 photos |
|---|---|---|
| Photo checks | under 1 min | 1-2 min |
| Feature extraction (CPU SIFT) | 3-6 min | 6-12 min |
| Matching, exhaustive | 15-40 min | 1-2.5 h |
| Matching, pose pairs (`--matcher pairs`) | 5-15 min | 15-40 min |
| Mapper | 5-15 min | 15-45 min |
| Undistort + OpenMVS import | 2-4 min | 4-8 min |
| Densify, medium / high | 20-60 min / 1.5-3 h | 40-120 min / 3-6 h |
| Mesh | 5-15 min | 10-30 min |
| Refine (high only) | 1-3 h | 2-5 h |
| Texture | 5-15 min | 10-25 min |
| **Total, medium / high** | **about 1-2.5 h / 4-8 h** | **about 2-5 h / 8-14 h (overnight)** |

Tips:
- Use pose pairs above about 200 photos.
- Run `low` first to check the alignment in minutes. A change of quality needs a
  fresh run, so start the real one with `--fresh --quality high` overnight.
- If alignment fails, the run stops before the dense steps, so a bad scan doesn't
  cost hours.

---

## 3. The steps

| # | Step | Tool | Output in `scans/<name>/process/` |
|---|---|---|---|
| 1 | validate | Python | `images.json`, `image_list.txt` |
| 2 | masks (with `--mask`) | Python | `masks/*.png`, `masks.json` |
| 3 | features | `colmap feature_extractor`: one camera, CPU (`--SiftExtraction.use_gpu 0`), focal prior from the EXIF 35 mm value | `database.db` |
| 4 | matching | `colmap exhaustive_matcher` / `matches_importer` (pose pairs) / `sequential_matcher`, CPU | `database.db`, `pairs.txt` |
| 5 | mapper | `colmap mapper` | `sparse/0`, `sparse/1`, ... |
| 6 | analyse | `colmap model_converter` (TXT) + `model_analyzer`, then Python | `sparse_txt/`, `sparse_stats.json` |
| 7 | undistort | `colmap image_undistorter` (+ a TXT copy for OpenMVS) | `dense/` |
| 8 | interface | `InterfaceCOLMAP` | `mvs/scene.mvs` |
| 9 | densify | `DensifyPointCloud` | `mvs/scene_dense.ply` |
| 10 | mesh | `ReconstructMesh` | `mvs/scene_mesh.ply` |
| 11 | refine (high) | `RefineMesh` | `mvs/scene_refined.ply` |
| 12 | texture | `TextureMesh --export-type obj` | `mvs/scene_textured.obj` + `.mtl` + `.png` |
| 13 | export | Python | `export/` (OBJ, `mesh.ply`, `dense.ply`); `export/scaled/` once scaled (`mesh_mm.ply`, `mesh_mm.stl`, OBJ in mm) |

What the validate step checks:
- the photo count against what `scan.json` recorded and what the profile plans;
- that every photo is the same size;
- that the EXIF focal length and zoom are present and constant;
- identical files (left out);
- neighbouring photos that look almost identical (did the rig move?);
- sharpness, as the variance of the Laplacian per tile, flagging photos under
  half the median;
- exposure, from the EXIF shutter and ISO and from the brightness spread;
- ArUco markers, if OpenCV is installed.

What COLMAP options are called changes between versions (`SiftExtraction.*` in
3.x, `FeatureExtraction.*` in newer builds). `process.py` reads each command's
`-h` and uses whichever name that build knows.

Every step writes `process\done\<step>.ok` when it finishes. `--resume` needs
that file and the step's outputs both to be there, so a step that crashed halfway
runs again.

---

## 4. Reading the report

`process\report.md` (for you) and `process\report.json` (for tools). The table:

| Check | PASS | WARN | FAIL | Usual fix |
|---|---|---|---|---|
| Photo count | ≥ 60 | 20-59, or some missing | < 20 | Bigger profile; `scan.py pull` again |
| Image size | one size | | mixed | Same zoom, ratio and orientation for the whole scan |
| EXIF focal length | constant | missing | changed | Lock zoom at 1x on the main lens |
| Sharpness | ≤ 5 % soft | ≤ 25 % | more | Lock focus, longer settle, more light, `--skip-blurry` |
| Exposure | locked | varied | | Manual ISO and shutter in Open Camera; check the panel batteries |
| Models | 1 | | 0 or 2+ | **2+ = fail**: the still background is fighting the turning object; plainer background, `--mask`, add a ring |
| Photos registered | ≥ 95 % | 80-95 % | < 80 % | Add a ring or a smaller yaw step, more texture, check focus |
| Mean reprojection error | < 1.0 px | 1-2 px | ≥ 2 px | Blur, a wobbly mount, focus drift; `--camera-model OPENCV` |
| 3D points | ≥ 5,000 | ≥ 1,000 | fewer | Object bigger in frame, more texture |
| Mean track length | ≥ 3.0 | 2.5-3.0 | < 2.5 | More overlap: smaller yaw step, more rings |
| Angles vs the rig | median < 1.5° | < 4° | more | See below |
| Mesh faces | ≥ 50,000 | fewer | 0 | Higher `--quality` |
| Watertight | yes | no | | Expected where the holder was: fix in Blender |
| Scale applied | yes | no | | Section 6 |

The overall verdict is the worst row. Any FAIL in the photo checks or the
alignment stops the run before the dense steps, unless you add `--force`. The
"What to do next" list gathers the advice from every row that isn't a PASS. A
failed tool (non-zero exit) is a FAIL that names the step. Look in
`process\log.txt`, fix it, then run again with `--resume`.

**Angles vs the rig** is a check only a rig can do. For every pair of registered
photos it compares how far the model says the camera turned with how far the
turntable and tilt actually moved. It reads `poses.csv`. A good alignment agrees
to a fraction of a degree. Big differences mean one of two things:
- COLMAP locked onto something that doesn't move with the object (the background,
  the post, the stand);
- the object slipped on its holder during the scan.

Photos that disagree are listed as "odd photos".

---

## 5. Masks (experimental, off by default)

`--mask` writes a COLMAP mask per photo (`masks\<photo>.jpg.png`, black =
ignore). It follows the capture guide's idea: whatever stays the same across a
ring of photos is the still background, because the object and platter turn and
the background doesn't.

It's deliberately conservative:
- It only drops pixels that are **dark** (darker than `--mask-dark`, 80 of 255) **and**
  match the ring's median image.
- It closes small holes and adds a margin of about 4 % round what's kept.
- If almost nothing would be left, it falls back to no mask for that photo.
- A bright stand or post is kept. The textured platter turns, so it's kept too,
  and it helps the alignment.

The masks only affect alignment (features). The dense cloud still includes the
platter and the background, so you cut those away in Blender anyway.

Try it when the report says the alignment split or the angles disagree with the
rig, and the background shows in the photos. Check a few masks against their
photos before trusting it.

---

## 6. Scale

COLMAP models have no units. There are four ways to put the model in mm. Pick
one; the report says which was used.

**A. Crosshairs, measured (use this for now).** The platter has two crosshairs
50.0 mm apart.
1. Run the scan as normal.
2. Open `process\export\scene_textured.obj` in MeshLab. The texture shows the
   crosshairs best; `dense.ply` also works.
3. Use the **Measuring Tool** (the ruler icon) to click from the centre of one
   crosshair to the other. Note the distance. It's in model units, often well
   under 1. Measure three times and take the average.
4. Apply it:
   ```
   python tools/process.py scale wing01 --mm 50 --model-dist 0.4213
   ```
   This writes `export\scaled\` (`mesh_mm.ply`, `mesh_mm.stl`, and the textured OBJ
   in mm, which keeps its `.mtl` and texture) and updates the report. The report
   then shows the bounding box in mm.

   In Blender, the Measure tool with vertex snapping gives the same number. Read
   it before you change the scene units: a distance of 0.4213 m means
   `--model-dist 0.4213`. A distance doesn't change when an importer swaps axes,
   which is why `--model-dist` is easier than typing coordinates.

**B. Two picked points.** MeshLab's PickPoints tool shows the coordinates of
points you click.
```
python tools/process.py scale wing01 --mm 50 --points="-0.1021,0.0412,0.3307;0.3187,0.0398,0.3311"
```
Use `=` when the first number is negative. In a single `run`, the same values
work as `--scale-mm 50 --scale-points=...`.

**C. Rig geometry (a rough check).** With the camera fixed and the object
turning, every camera position in the model sits on a sphere centred where the
tilt and turn axes cross. Give the real lens-to-that-point distance from the rail
scale (the centring gauge marks the point):
```
python tools/process.py run wing01 --camera-distance-mm 182
```
- It needs two or more rings.
- The report shows how well the cameras fit a sphere. Above 2 % rms it warns.
- Expect only 1-2 % accuracy (the lens's optical centre and the rail reading are
  both approximate).
- Used alongside A or B, it becomes a cross-check: the report shows how far the
  two agree and warns above 3 %.
- `scan.py run --distance 182` records the distance in `manifest.json`, and
  `process.py` then uses it without being asked. Scan by scan, crosshairs (A or
  B) still win when given.

**D. Coded targets (planned).** ArUco/AprilTag targets will go in the platter
inlay (decision 2). With `opencv-contrib-python` installed, the validate step
already finds `DICT_4X4_50` markers in every photo. It reports which IDs are seen
in how many photos, and saves the corners to `process\markers.json`. Turning them
into scale is the hook `scale_from_markers()` in `process.py`: triangulate the
marker corners using the registered cameras and divide the known side length by
the triangulated one. It isn't written yet. Write it when the inlay exists.

Whichever you use, check the result against calipers before printing (the
[processing guide, section 6](processing-guide.md#6-check-scale-with-calipers)).

---

## 7. Blender: clean up and mirror the wing (brief)

Full detail is in the [processing guide, section 5](processing-guide.md#5-blender).

1. **Import** `process\export\scaled\scene_textured.obj` (textured) or
   `mesh_mm.stl`. Both are in mm.
2. **Units:** Scene Properties > Units: Unit Scale **0.001**, Length
   **Millimetres**. Otherwise the 76 mm wing shows as 76 m. Check its size in the
   N panel.
3. **Cut away** the platter, the hex key and any loose bits: in Edit mode, select
   them and press **X**. Then Mesh > Clean Up > Merge by Distance (0.01 mm).
4. **Close the hole** where the holder was: 3D Print Toolbox > Make Manifold, or
   Grid Fill.
5. **Mirror:**
   - Duplicate (**Shift+D**, then right-click so it stays in place).
   - Press **S X -1** Enter. Use the axis that runs across the bird.
   - **Ctrl+A > Scale**.
   - Edit mode > **Shift+N** to recalculate normals.
   - Overlays > Face Orientation should be all blue.
6. **3D Print Toolbox > Check All**. Remesh (voxel 0.1-0.15 mm) if it won't go
   manifold. Copy the mounting peg or hole from the original.
7. **Export** STL with *Selection only* ticked and scale 1.0, then slice it on the
   P1S ([processing guide, section 7](processing-guide.md#7-printing-on-the-p1s)).

---

## 8. What `process.py` assumes about the scan folder

From `tools/scan.py` (it's read, never changed):
- **Photos:**
  - in `scans/<name>/images/`, named `NNNN_rR_yYYY.YY_p±PP.PP.jpg`;
  - a plain folder of JPEGs works too (no poses then, so no pose pairs or angle
    check);
  - DNGs are ignored.
- **Poses**, read in this order (later sources win):
  1. `scan.json` (`shots`, `profile`, `rig.camera_distance_mm`);
  2. `poses.csv` (`file`, `ring`, `yaw_deg`, `pitch_deg`);
  3. `manifest.json`, which scan.py writes for this tool (`shots[].file/yaw/pitch`,
     `profile`, `rig.camera_distance_mm`);
  4. for anything still missing, the angles in the file names.

  The ring comes from the file name, or failing that one ring per pitch level.
  The angles are the ones the rig reported after each move.
- **Counts:**
  - planned photos = turns per ring × rings × shots, from the profile;
  - recorded photos = the number of `shots`.
- `scan.py check` writes its own `check.json`. `process.py` doesn't need it: it
  runs its own photo checks.
- **Geometry:**
  - the object is turned about the platter axis (yaw) and then tilted about a
    horizontal axis at right angles to it (pitch);
  - the camera never moves;
  - the angle check and pose pairs don't depend on the sign conventions.
- **Two-pass (flipped) scans:**
  - process each pass on its own;
  - to combine them in one run you'd need wing-only masks, and the angle check
    wouldn't hold across the flip;
  - that isn't supported yet.
- **Pose priors:**
  - the rig's poses pick the match pairs and check the result;
  - they aren't yet given to COLMAP's mapper as priors, because COLMAP's
    pose-prior support differs between versions. That is the next step if
    alignment of the plain wing proves unreliable.
