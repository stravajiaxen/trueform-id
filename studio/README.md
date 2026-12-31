# Trueform ID on this PC

Double-click **Start Trueform.cmd** or run `python studio/server.py --open`
from the repository root. Keep the terminal running. The local site uses
[port 8766](http://127.0.0.1:8766/) and starts [Inspector](http://127.0.0.1:8765/)
if needed. Install Pillow and NumPy in the host Python. Fitting requires
Blender with the MPFB extension enabled. Set `ZOTH_BLENDER` to the Blender
executable if the installed copy is elsewhere. Use your own trusted input
files. Uploaded ZIPs cannot supply scripts or Blender scenes.

## Fit from an image-only ZIP

Choose **Import ZIP**, select the archive, then **Start fitting**. Supply the
three unarmored views and two close-ups listed below. With local detection
installed, the studio measures visible human joints, picks facial points and
a cheek sample, extracts outlines, and starts the Blender fit. A rear head
view and three armored views can travel with the character for review.
Use upright front, right-facing profile and back views on a simple background.

With local detection installed, **Start fitting** runs the shared regional
fitter automatically on image-only imports. No preset or prior character
is required. Prepared observations and saved refinement packs keep their
existing replay paths.

Fresh image-only fits initialize the digits in an editable relaxed pose. The
body outline solver gives the front and profile equal weight. The rear outline
is a diagnostic when a front mask is available. Camera and landmark initialization
still use the captured views. For texture projection, a smooth horizontal warp
registers rear artwork to the mirrored front outline in normalized body coordinates.
Matched contour intervals constrain a thin-plate spline across each limb and
its interior. Vertical coordinates stay fixed after height normalization.
The sampler checks horizontal ordering and overlap, applies the same mapping
to color and foreground, and saves the intermediate artwork in
`registered-rear.png`. The UV bake registers that image to the rear mesh
projection. `rear-warp-results.json` measures image-to-image registration.
The original images remain available. The inspector shows observation sources
and uncertainty, mirrored rear and reference outlines, hand crops, head axis
and signed limb errors. Source-image limb errors use positive values for a
model center displaced to image right or a model span wider than the reference.

After the initial camera, macro and segment fits, up to four broad cycles
revisit proportions, limb lengths, gross skull size, stance and regional volume
in frozen cameras. Each joint refit is checked before it can move the
starting skeleton for pose fitting. An unsuccessful refit restores the
previous pivots and local pose. Each cycle checks geometry and floor contact.

The arm fit uses MPFB vertical scale, depth, muscle and upper-arm circumference.
Horizontal arm scale moves the hands substantially on this rig. Leg controls
include thigh, knee and calf circumference. The solver tries combinations of
size, depth and small counterrotations alongside single-control moves.
Front and rear measurements sample each eligible scanline between 10% and 95%
of each segment's projected height. Scoring distinguishes widths, centers,
left and right edges, missing spans and the first persistent underarm gap.
Profile arm width is excluded because the torso and arm usually overlap.
Near-horizontal arms need different cross-sections. Use a relaxed or moderate
A-pose and keep hands inside the frame.

Broad lock starts up to three contour and digit cycles. When broad checks
fail, a preview of limb and shoulder changes runs on the saved skeleton.
Compare **Regional volume** to **Before shoulder contour** to see the inner
upper-arm and thigh controls. Those use the rest bone axes and skin weights.
Five shoulder keys adjust ridge drop, trapezius rise and fullness, deltoid
cap width and outer cap height. Their support follows
the rest shoulder pivots. The front contour selects the strength
on each build, with the profile silhouette and rest and posed geometry
checked before each move. Compare **Before shoulder contour** with **Trapezius and
deltoid contour** in the fit inspector. Shoulder errors use the 768 × 1024
body camera grid. The search also compares the angle of each visible shoulder
with its reference slope. Both measurements describe the outer contour.

Check the inspector's regional review list before choosing a body. At the
384-pixel scoring resolution, eligible limbs need at least four rows, 80%
matched coverage and at most two pixels of mean absolute width, center and
edge error. A visible underarm opening must agree within four pixels.
Review a body band below 80% overlap, a visible hand crop below 70%, or a
shoulder contour above two scoring pixels or six degrees. These are initial
review tolerances. Rear measurements are diagnostics when a front view exists.

For human ears, mark **ear canal** in the profile close-up to constrain
bilateral height and forward position. The front silhouette can constrain
height alone. When body review is pending, the inspector can show an
unapplied ear preview if the canal error improves. The prepared character
pack and pointed-ear shape controls remain separate.

Once both structural and regional checks pass, the studio calibrates the
close-ups, tries an outline-only head pass, then combines
silhouettes with visible facial landmarks. The scoring grid is at most 384
pixels on its long edge. The rear portrait stays available for review.

Open **Fit inspector** on a character, or **Inspect fit** in the 3D studio.
Choose a fitting attempt, stage and view. Overlay the clay model on the
artwork, drag a split wipe, compare stages side by side, or inspect the mask
difference. Orange marks pixels unique to the comparison, blue marks pixels
unique to the selected stage, and gray marks agreement. Turn on landmarks
to compare joint or facial positions. New runs also support orbiting each
stage in 3D. Earlier silhouette fits offer their saved before and after masks.

The final appearance pass projects color from the unarmored references and
close-ups onto a 2048 × 2048 UV atlas. It checks depth and surface direction,
registers visible features, and fills unseen texels from nearby samples.
Reference shading and clothing details can appear in the texture. The studio
viewer and downloadable Blender file use the same atlas. Select **clay**
in the viewer to inspect the geometry. **Advanced → Reference projection**
opens the atlas and reports direct texture coverage.

After detection, **References → Review points** shows suggested positions.
Click any label's position to override it for the next run. Clearing a manual
point restores its suggestion. Imported manual coordinates have the same
precedence. **Advanced → detection-results.json** records the automatic
measurements, head outlines and per-view notes. A missing face in profile can
use the visible skull and nose outline. If framing or required joints cannot
be measured, review the named view and retry. Selected pointed ears, beard
and tusks still use explicit feature marks.

For a new Windows installation, run these commands from the project root with
64-bit Python 3.12 installed. The studio's existing host Python can continue
to launch the site. Model downloads are a one-time setup.

```powershell
py -3.12 -m venv .trueform/vision-env
.\.trueform\vision-env\Scripts\python.exe -m pip install mediapipe==0.10.21 Pillow
python studio/download_models.py
```

The worker loads Google's versioned Face Landmarker and Pose Landmarker Full
bundles from `.trueform/vision-models` and runs inference locally on CPU.

## First run

1. Open an existing character or choose **New character**. Select pointed
   ears, tusks and beard independently. All three are off by default.
   Change them later on the sheet with **Save details**. The sheet keeps the
   name, profile and selected model. The local example uses the original
   approved render. **3D studio** lists separate fitting attempts.
2. In **References**, choose a full-body front, right and back, and head
   front and right. Keep the subject upright, with the right profile facing
   image right. Use a similar stance across the body views. Upload the
   three armored views when available. They do not feed the anatomy solver.
3. **Mark points** saves clicks on each image. R and L are anatomical.
   Outline edges mean image left and right. Mark opposite edges at the same
   height. For the waist and hips, exclude arms. Place floor at the soles.
   Click a label to correct it. Choose a midtone skin patch on the face.
   Prepared measurements skip the corresponding manual steps. Feature
   prompts appear only for selected traits. Switching a trait off keeps
   its old marks available for a later fit.
4. Compare matching armor and body views with **Check alignment**. Pick
   crown, a matching point on one ear, right wrist and floor on both.
   The preview uses the crown and ear to estimate framing. Check wrist and
   floor independently. Perspective, head tilt and footwear can disagree.
   No camera, mesh or original image is updated from this preview.
5. Select **Start fitting**. Keep the server open while Blender runs.
   Closing the tab is fine. **Advanced** links to the snapshot, measurements,
   stage reports and log. An interrupted run needs a fresh start.
6. Review the result from several angles, download the editable Blender
   file or choose **Use this model**. This updates the character's selection
   only. The archived studies and prior candidates remain intact.

## ZIP format

Use **Download input ZIP** on the sheet, then **Import ZIP** in the library
to make an independent draft. Put files at archive root. Limits are 40
entries, 100 MB compressed or expanded, 20 megapixels per image and
2 MB per JSON file. Use PNG, JPEG or WebP. `-side` is an alias for `-right`.

    character.json               optional name, profile and features
    body-front.png
    body-right.png
    body-back.png
    head-front.png
    head-right.png
    head-back.png                optional review view
    armor-front.png              optional
    armor-right.png              optional
    armor-back.png               optional
    marks.json                   optional original-image picks by slot

An incomplete archive is a draft. The marks file maps slot names without
extensions to point names and top-left pixel coordinates. For example,
`{"body-front":{"crown":[383,12,12]},"head-front":{"skin sample":[242,135]}}`.
The optional third value is uncertainty in pixels. The existing body
`landmarks.json` and a `head.json` with a matching `views` object can
supply picks by view. See [inputs.py](inputs.py) for labels.

For instance, a character with pointed ears, a beard and no tusks can use

    {"name":"Pilot","features":{"ears":true,"beard":true,"tusks":false}}

| Feature | Additional front points | Additional right profile points |
| --- | --- | --- |
| Pointed ears | Ear tips on image left and right | Visible ear tip |
| Tusks | Tusk tips on image left and right | Visible tip and base |
| Beard | Lowest tip and a color sample | Start of coverage and lowest tip |

For the prepared route, include the original **768 × 1024** body views,
`macro-observations.json` and optionally `fingers.json`. Supply the complete
set of torso, waist, arm, leg and foot `*-observations.json` files to run
regional refinement. These use the [body study](../Blender/Body-First%20Study%2001%20-%20Camera%20and%20Pose/)
measurement formats. Inspect the Zoth input ZIP as a working example.
Replacing any body image clears these derived measurements in the draft.

## Replaying an accepted design

Use **Import ZIP** with the expanded local Zoth archive. Once the site
shows five anatomy views ready, open **3D studio** and choose **Start
fitting**. The first run can take several minutes. **Advanced** shows the
fitted build and the separate refinement report. The site runs the body
fit from the neutral rig every time. An imported character has no link to
the historical scene. The character name has no effect on the result.

The extra files capture artistic decisions that the photographs or drawings
alone cannot specify. They are data, without an executable or finished body.

| File | Purpose |
| --- | --- |
| `recipe.json` | Compatible base settings, control bindings, attachment meshes and bone transforms, hair style, close-up cameras and lights |
| `morphs.bin` | Per-control sparse vertex indices and XYZ offsets on the MPFB basis |
| `groom.bin` | Optional rest-space strand roots and normals, before obstacle filtering |
| `albedo.png` | Approved skin atlas to pack into the new file |

The replay checks the fitted base settings before adding the saved layers.
Feature flags gate the associated controls, attachments and groom. The
saved atlas is shared across variants. Changing features requires visual
review for painted shadows, clearance and coverage. Editing a fit point
turns off **Use saved refinements** for the next fit. Check it again on
the sheet to reapply the original choices. Replacing an anatomy image
removes the pack from the draft. Existing run snapshots remain intact.

### Authoring another local pack

Use an input ZIP with the full prepared observations, the fitted foot-stage
scene and an approved derivative with matching MPFB topology, unchanged
body controls and a packed color atlas. Use only trusted authoring scenes.
The baseline supplies the boundary between the shared solver and the
additional editable controls. For example, from the project root run

    python studio/package_replay.py --inputs inputs.zip --baseline body.blend --approved approved.blend --settings choices.json --groom roots.npz --output replay.zip

Omit `--groom` for a character without hair curves. For a Study 07 groom,
run the original beard builder on its attachment parent with
`-- --export-groom roots.npz` to capture the population before trimming.
This path exits without saving the historical study. Reusing the initial
sample order matters because discarded strands also consumed random draws.

Optional `--settings` accepts `features` and `marks` in the formats above.
Its `controls` and `attachments` maps override ear and tusk naming defaults
by assigning a Blender key or object name to a feature ID or null. The
exporter supports this project's MPFB rig, bone-parented meshes, a single
six-point procedural groom and the existing simple shader families. It is
not a general Blender scene interchange format.

To compare a candidate with a trusted approval, open the approval in
background Blender with auto-execution disabled and pass
`--python-exit-code 1 -P studio/compare_recipe.py -- candidate.blend report.json`.
The comparison is separate from fitting.

## What is shared

[workflow.py](workflow.py) runs the existing camera, shared pose, optional
finger, macro, segment and optional regional fitters in order. Each run
has a private directory under `.trueform/characters`. Fresh manual inputs
are scaled uniformly to the solver grid using crown and floor, with the
pelvis centered. The original images are retained. [finish.py](finish.py)
uses the shared MPFB head controls and bounded study search with a smaller
two-view landmark set. It checks fixed body vertices, cage intersections,
normal reversals and crown framing. The preview uses Inspector's mesh exporter
and WebGL viewer. Each run is an unapproved candidate.

The current adapter assumes the MPFB neutral rig and an upright stance.
Reference patches provide the base colors. On fresh basic fits with full
masks the studio also projects the artwork onto the finished surface.
It places eyes and creates selected features using the two head views.
Review eye seating, tusk contacts, beard coverage and texture alignment.
The original Zoth scene is a
separate local asset. Its cached preview can be rebuilt with Blender in
background mode from the approved olive file using
`-P inspector/export_mesh.py -- .trueform/approved --sample-atlas`.
Head Review 07 contributes only original reference annotations to the
example. Its geometry remains a separate benchmark.

Run `python -m unittest discover -s studio -v` for input and lifecycle checks.

## Measuring control responses and pose sensitivity

Run Blender in background mode with the trusted image-only `Character.blend`,
then `-P studio/paths.py -P studio/audit_controls.py`. The audit writes
`control-audit.json` and `control-deltas.npz` beside the scene. It records the
peak change in millimeters, joint displacement, changed silhouette pixels,
net occupied width change per row and rest and posed vertex deltas in meters.
Structural controls use a separately measured zero-change rig refit baseline.
The audit probes active shape controls, individual signed portrait targets
and both retired horizontal arm scales. It leaves the scene file untouched.

For a paired study, open the trusted body checkpoint in background Blender
and use `-P studio/paths.py -P studio/pose_experiment.py -- SOURCE_RUN NEW_DIRECTORY`.
Supply its matching studio run for the rig and camera definitions. Both
synthetic studies render a known body with the same mask extraction and
calibration. One adds 25 degrees of bilateral arm abduction. The script
resets the limb controls and shoulder keys on each starting body. Run
`-P studio/paths.py -P studio/fit_silhouette.py` on each generated
`Segment fit.blend`. Compare `body-rest.npz` against the matching
`truth.npz` in meters using the same vertex order. This isolates recovery
with exact joint observations. Drawings, detector noise and camera estimation
require separate validation.
