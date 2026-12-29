# Zoth Inspector

Local, read-only engineering workbench for Zoth's parametric head and body studies. The
artifact directory remains the source of truth. No npm, pip, database, cloud
service, authentication, or internet connection is needed.

## Launch

From the project root in PowerShell:

    python inspector/server.py

Open http://127.0.0.1:8765/ in Chrome or Edge. Keep the terminal open; Ctrl+C
stops the server. Use a modern browser with WebGL 2 for the mesh viewer. Python
3.8 or later is supported. The existing Blender installation is needed only
for the first mesh export for a saved model.

Options:

    python inspector/server.py --port 8766
    python inspector/server.py --artifacts "Blender" --cache "inspector/.cache"
    $env:ZOTH_BLENDER = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'

The server automatically checks PATH and the existing Blender installation if
ZOTH_BLENDER is not set. It listens only on 127.0.0.1. Do not expose it to a
network or use it with untrusted blend files.

## Inspection workflow

- Choose **Full body** in the study filter for Zoth's Body-First Study 01. The
  stage buttons switch between the saved pose, macro, segment, regional and
  joint fits. Click a view for the full-height reference comparison and optional
  outline observations. **3D Model** opens the corresponding Blender geometry
  and offers the calibrated front, right and back cameras.
- Select any discovered study. Search by name or change sort order. Refresh
  scans the configured root again and rereads the selected study.
- Comparison defaults to a saved fitted result (or an explicitly declared
  best state). Hide baseline to see larger comparisons; click any angle for
  paired inspection. Scroll to zoom, drag to pan. Overlay has a model opacity
  control; Slider has a draggable divider. Compare against reference or another
  available state. In detailed view: 1/2/3 switch views, [ and ] switch states,
  R resets, F fullscreens. Browser Escape exits fullscreen.
- Landmarks are shown in the common reference-pixel grid, gold target versus
  mint model, with displacement lines. Only plotted for states with matching
  coordinate sets. Existing diagnostic sheets open directly from the study.
- Optimization separates descriptive error measurements (px) from recorded
  iteration scores. Hover chart points for the original values. The best
  observed line is computed from the recorded steps only. A manifest can link
  an iteration to a retained image state; click the point to inspect it.
- Parameters show actual slider identifiers, initial and accepted values, signed
  changes, and limits found in the fitter. Near-bound means within 1% of the
  range; it is not proof that the optimizer was limited or that a key was
  active. The gold and mint marks represent the initial and fitted values.
- 3D Model opens an exact saved geometry export. Drag to orbit, Shift/right drag
  to pan, wheel to zoom. Reference camera presets reproduce the stored Blender
  matrices, with letterbox-equivalent framing for the viewport aspect ratio.
  Reset frames the calibrated head when a front camera exists; Frame all
  includes the rest of the model (the MPFB mesh includes the body). Clay,
  flat material base colors, and triangle wireframe are provided.

## Discovery and compatibility

The server scans for results.json or inspector.json within Blender recursively.
There are ten current result files with three matching rendered PNGs each.
Legacy adapters explicitly associate their saved blends, comparison-script
baselines, and shared references; older runs that predate results.json
(e.g. manual sweeps and Commanding Alignment) are not optimization results
indexed by default. Give these an inspector.json if they should be browsable.
Unknown result formats are listed with available conventional render names,
but no guessed refs or blend association. Invalid JSON appears as unreadable
without breaking other studies.

The shared reference crops are in Blender/Commanding Alignment:
Commanding crop.png, Reference - front.png, Reference - side.png.
All ten studies' reference crops are 501 x 585; fitted renders are 1002 x 1170.
The common raster geometry is preserved; images are not cropped independently.

Three historic families:

| Family | Recorded coordinates | Summary |
|---|---|---|
| Surface, Silhouette, Native | points with target/manual/fit; contour mae for later fits | mean Euclidean error per view and all |
| Chin, Tusk, Beard | measurements with target/previous/fitted, including scalar features | landmark means and contour MAE |
| Orbit, Detail, Jaw, Extended Wrap | observations with anatomical group, view, target/prior/fitted; rim samples | group and rim means; per-view unweighted means derived by Inspector |

The Native and Silhouette errors baseline is the manual Muzzle preset, not the
immediately preceding accepted fit; both previous visual states are also
available. Tusk Study exposes the fitted skin and the final attached tusks as
separate states. Beard Study and recent jaw fits include post-fit attachments;
landmark metrics do not measure every attachment. Historic fit.log lines give
some accepted search-step scores but are not complete objective evaluations,
and some geometry checks alter the candidate afterward. Extended Wrap Fit
has no fit.log in this snapshot. No total objective best or final score is
invented. Modification dates are filesystem metadata, not proven run dates.
The old native_signed values and other audit information remain in raw JSON.

## Browser mesh export

The server launches Blender in a separate background process with factory
startup, automatic script execution disabled, and the explicitly selected blend.
export_mesh.py evaluates render-visible meshes, sets subdivision to the render
levels, respects render modifier flags, applies world transforms, and writes
positions, corner normals, flat material colors and triangle barycentrics to
a compact typed-array format plus camera/bounds metadata. It never saves the
blend. This is a deliberately small, dependency-free equivalent to a mesh
viewer transport, not a general-purpose glTF exporter. It includes actual
saved geometry, not a reconstruction from slider values. Packed textures,
procedural shader appearance and volume effects are omitted. Hair curves
with radii use sampled two-sided ribbons with a flat material color. Use
the portraits for full density. Append `&view=3d` to a study link to open
the model directly. Large meshes may take a minute to export and tens of MB
to load; export runs asynchronously. A source-file stat and exporter version
key invalidate the cache when changed. The .cache directory is disposable
and ignored by Git.

## Standardized studies and future work

See [OPTIMIZATION_WORKFLOW.md](OPTIMIZATION_WORKFLOW.md) for the proposed
common contract and producer helper. The orbital fitter now supports opt-in
`--experiment` recording into a new directory; its numerical search is retained.
No historical artifacts are altered. A version 2 manifest exposes state roles,
logical controls, state-specific landmarks, predicted and measured objectives,
and structured validation evidence without a study-specific adapter. The
state renderer publishes verified calibrated images without saving the source
blend. A run with a manifest can
declare arbitrary views, parameters, baseline/best/final states, checkpoint
renders and objective metadata. The comparison aspect follows the declared
reference grid, including the 768 × 1024 full-body views. A body manifest can
declare named Blender cameras for each comparison view and link diagnostic
images and measurement files. The manifest is
optional for legacy studies and required for reliable state/model mapping
for new study families.

## Validation and caveats

Run from the root:

    python -m unittest discover -s inspector -p "test_*.py"

Validated all ten actual study mappings and image dimensions, the latest
evaluated mesh export, and the browser's comparison overlay, calibrated 3D
camera, optimization chart and parameter filtering on real studies.
No full end-to-end rerun of a Blender optimization was required. Cross-study
comparisons, notes, complete evaluation/parameter trajectories, live monitoring,
raw pixel error heatmaps and native-material texture playback are not included.
Existing diagnostic images are exposed instead of synthesizing a misleading
pixel loss map. Current history plots a recorded score series, not arbitrary
component time series; structured objective detail is displayed as recorded
metadata. Manifest checkpoints can only show images, not checkpoint meshes,
unless an explicit saved blend is associated with them.
