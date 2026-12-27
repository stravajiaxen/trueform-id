# Commanding landmark fitter

Run these commands from the Zoth Trueblood project folder. Edit
`Optimization targets.csv` to change the target pixels, original render
pixels, group, or weight. Render coordinates refer to the original
510 × 570 opposite-angle render. Reference coordinates refer to the
501 × 585 Commanding crop. Each row pairs a visible detail in those images.

```powershell
$fit = 'Blender/Commanding Alignment'
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
& $blender -b "$fit/Commanding Camera Study.blend" --python-exit-code 1 --python "$fit/blender_fit_bridge.py" -- collect
python "$fit/optimize_head.py" --backend pymoo --stages camera skull ears face
& $blender -b "$fit/Commanding Camera Study.blend" --python-exit-code 1 --python "$fit/blender_fit_bridge.py" -- apply
```

Recollect the surface landmarks after editing the target table. Use
`--stages camera` to fit the camera alone. Run `--stages skull --resume
"Blender/Commanding Alignment/Staged fit.json"` to continue with only
the skull and jaw controls. Use `--stages all` to enable every parameter
in one optimization. Each optimizer invocation writes the result at the
same path. Copy the JSON if you want to retain a checkpoint.

The optimizer uses Python with NumPy and Pymoo. It also looks for Pymoo
in the local `.fit_deps` folder. `--backend numpy` selects the built-in
differential evolution implementation. The Blender bridge uses Blender's
bundled NumPy. Each stage holds the other parameter groups fixed and gives
its own landmarks higher weight. The score uses fixed surface
correspondences and one orthographic view. Depth and the opposite
silhouette remain underconstrained.

The script applies regional translation and scale controls to the
existing mesh. It does not rerun voxel remeshing during optimization.

## Front and profile references

The front and profile preview renders use fixed starting cameras. The
profile looks at the same side of the head as the Commanding reference.
Use `Original front.png` and `Original side.png` to mark the source
pixels for the sculpt. Use the corresponding reference to mark target
pixels. Prepare both reference crops at 501 × 585, with a uniform
image scale. Add a table named `Optimization targets - front.csv` or
`Optimization targets - side.csv` alongside the original targets table.
Use the same columns and mark at least five visible points per view.
The `object` column accepts `head`, `face`, `tusk`, or `beard`. A blank
entry accepts any visible head mesh at that pixel.

Re-run `collect`, then the staged commands above. Each view has its own
yaw, pitch, zoom, and pan. All views share the same shape controls and
contribute equal total landmark weight before stage weighting. The JSON
reports errors by view. The Blender bridge renders the other fitted
views with their fitted cameras after saving the Blender file.

To compare shape changes from the existing three-quarter fit using
exactly the same front and profile cameras, use the `Original` and
`Three-quarter fit` previews. Those previews depict the sculpt and should
not be used as likeness targets.

## Generated Commanding reference run

The generated front and profile originals are in References. Their
uniformly scaled fitting crops are `Reference - front.png` and
`Reference - side.png`. The three-view run used 56 landmarks and
retained the prior single-view fit as a separate Blender file.

```powershell
python "$fit/optimize_head.py" --backend pymoo --stages camera skull ears face --generations 60 --output 'Three-view fit'
& $blender -b "$fit/Commanding Camera Study.blend" --python-exit-code 1 --python "$fit/blender_fit_bridge.py" -- apply 'Three-view fit' 'Zoth Head - Three-view Fit'
```

## Run the director

Double-click `Run Optimization.cmd` in this folder. The default is
90 minutes of optimization plus Blender setup and rendering time.
Edit the settings at the top of `optimization_director.py` to change
the time or generation limits, repeat the shape cycle, or choose the
starting checkpoint. A stage stops when its first configured limit is
reached, checked between generations. The camera stage adjusts 15
parameters. The final joint stage adjusts 61 shape parameters.

Each launch creates a dated folder under `Optimization runs`. Open a
`Candidates` CSV in Excel to see every evaluated vector, the active
groups, the per-view errors, and the objective. The log rolls over at
100,000 rows by default and is flushed every generation. `Run plan.json`
lists the exact editable parameter names by stage. `Best fit.json`
contains the best vector and is updated as the run progresses. The
objective sums each view's landmark and contour terms as described below.

A completed run exports a Blender file and three view renders in its
run folder. Ctrl+C stops the run and keeps its saved progress. To render
the last saved vector from a run, use the following from this folder:

```powershell
& '.\Run Optimization.cmd' --render-checkpoint 'Optimization runs/YOUR RUN FOLDER'
```

## Contour fitting

The three-view vector now has 76 parameters. The new ear controls
change length, backward sweep, tilt, and attachment height. The beard
controls change chin length, taper, and projection. Older checkpoints
start those seven controls at zero.

The director adds 0.65 times the contour error to each view's landmark
error. Both terms are in pixels, and the views still contribute equally.
`Silhouette traces.json` records the sample points for each outline.
Blender places the source samples on the rest mesh. Candidates project
the deformed samples and compare their curves to the target curves in
both directions. This measures selected edge traces without searching
for a new occluding edge on every candidate. `Fit scores.csv` reports
the two terms separately for a completed run.

Run a short ears, beard and jaw trial with every camera held fixed:

```powershell
& '.\Run Optimization.cmd' --contour-trial --start-from 'Optimization runs/YOUR RUN FOLDER/Best fit.json'
```


## Jaw and cheek review

`Jaw and cheek targets.csv` marks the chin skin, jaw and under-eye
cheeks in three views. Use `--jaw-cheek-trial --start-from CHECKPOINT`
to fit jaw and cheek controls while holding the cameras fixed. This
preset excludes beard landmarks and silhouette traces and emphasizes
the new skin landmarks. It renders the result with the beard hidden
for review. The saved Blender file retains the beard.

## Thin beard review

The surface-beard review uses the fitted jaw mesh for the entire
silhouette. Its beard coverage is a mesh attribute painted in the skin
material, with capped shader relief. In `surface_beard.py`,
`MAX_BEARD_RELIEF` caps the normalized `beard_chin_length` input at
0.025 Blender units. It does not affect geometry in this review mode.
The older volume-beard experiments remain available as separate files.

## Tusk controls

The eight dedicated tusk controls move the base in X, Y, and Z,
adjust lean sideways and front-to-back, change length, and set curvature
in two planes. Both tusks share mirrored controls. Lean, length, and
curve preserve the root, while the three base controls move the root
and shaft together. A tusk-only optimization batch is available with
`optimize_head.py --stages tusks`. These parameters also participate in
the director's facial stage. Existing checkpoints initialize all eight
controls to zero.

## Cheek and tusk follow-up

```powershell
& '.\Run Optimization.cmd' --surface-followup --start-from 'Optimization runs/Cheeks and tusks review/Cheeks and tusks.json'
```

The focused stage uses four cheek controls and eight dedicated tusk controls
for the time or generation limit set by `CHEEK_TUSK_MINUTES` and
`CHEEK_TUSK_GENERATIONS`. The director saves that checkpoint before running
the configured skull, ear, face, and joint shape stages. Cameras are fixed.
Old volume-beard targets and parameters are excluded, and the legacy generic
tusk controls stay fixed. The focused and final Blender files and reviews use
the thin-beard material.
