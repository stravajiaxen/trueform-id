# Trueform ID

**Inverse design for editable humanoid characters in Blender**

## Release roadmap

| Release | Status | Goal |
| --- | --- | --- |
| [1. Zoth Trueblood](RELEASE_1.md) | Functionally complete | Produce an editable character and unarmed print prototypes. |
| [1.5. Character website](RELEASE_1_5.md) | Next | Create a character, organize artwork, start a fit and save equipment sets and poses. |
| [2. Reuse across characters](RELEASE_2.md) | Planned | Fit custom equipment and test the workflow on a second character. |
| 3. Workflow accessibility | Planned | Test setup, Inspector, assisted editing and posing with artists. |
| 4. Automated annotation | Planned | Compare automated observations with manual fits. |

Follow [Zoth from illustrations to the approved model](RELEASE_1.md#7-document-the-repeatable-workflow)
for the Release 1 replay and handoff. The [fitting stages](PROJECT_DIRECTION.md#canonical-fitting-workflow)
describe the general method. The [study audit](BACKLOG.md#zoth-workflow-audit)
tracks the evidence and remaining work. The head studies below document
earlier likeness experiments.

How much of a character's likeness can we recover from illustrations?
Trueform ID projects a parametric model into each reference view and
adjusts selected controls to reduce the differences. The result
retains editable controls, so an artist can keep shaping the character after
the solver stops.

The first subject is **Second Lieutenant Zoth Trueblood**, an orc Eldritch
Knight originally destined for a 3D-printed tabletop display. He also gave
Trueform its name.

| View | Reference | Head Review 07 |
| --- | --- | --- |
| Front | ![Zoth from the front](Blender/Commanding%20Alignment/Reference%20-%20front.png) | ![Front render](Blender/Head%20Review%2007%20-%20Anatomy%20Refinement/review_model-front.png) |
| Profile | ![Zoth in profile](Blender/Commanding%20Alignment/Reference%20-%20side.png) | ![Profile render](Blender/Head%20Review%2007%20-%20Anatomy%20Refinement/review_model-side.png) |
| Three-quarter | ![Commanding portrait](Blender/Commanding%20Alignment/Commanding%20crop.png) | ![Three-quarter render](Blender/Head%20Review%2007%20-%20Anatomy%20Refinement/review_model-commanding.png) |

This pass adjusted the crown, eye sockets and ear tips using the front and
profile views. The three-quarter view had zero weight in this pass. Compare
the brow and ear silhouette there to see how the changes carry across views.
The illustrations disagree in places, so the fit is one interpretation.

## Licensing

Trueform ID is open-source software licensed under
[GPL-3.0-or-later](LICENSE). Reusable neutral-base MakeOrc geometry targets
are dedicated under CC0-1.0, separately from their GPL-licensed generators.
Character designs and generated models are not automatically licensed under
the GPL just because the software was used to create them.

Zoth Trueblood is a personal character shared here as a technical example;
his character identity is not licensed for independent reuse. See
[Licensing](LICENSING.md), [Zoth's asset rights](Blender/ZOTH_ASSET_RIGHTS.md)
and [Third-party notices](THIRD_PARTY_NOTICES.md) for scope and provenance.

## Explore the studies

With Python 3.8+ installed, run these commands from a terminal.

```sh
git clone https://github.com/stravajiaxen/trueform-id.git
cd trueform-id
python inspector/server.py
```

Open [Zoth Inspector](http://127.0.0.1:8765/) and start with **Head Review
03** and **07**. The repository includes reference crops, study manifests
and review renders for seven head studies. Some older studies have only
partial artifacts. Interactive mesh export requires Blender and locally
generated scene files. The large `.blend` files, MPFB installation and
intermediate optimizer snapshots are excluded.

## How the pieces fit

- [Anatomical controls](assets/mandible/README.md) describe changes such as
  widening the jaw or moving its corners backward on a shared base mesh.
- [Experiment configurations](tools/head_experiments/) vary the importance
  of each camera, facial region and penalty for moving away from the baseline.
- [The Inspector](inspector/README.md) lets you compare the resulting shapes
  against the same references. The [experiment protocol](inspector/OPTIMIZATION_WORKFLOW.md)
  describes how runs are recorded.

Read [Project direction](PROJECT_DIRECTION.md) for the reusable humanoid
fitting workflow, how we'll test
whether it generalizes, and where rigging and collaboration could fit.

## Zoth Trueblood head studies

The notes below document individual experiments and their local prerequisites.
Several commands depend on scenes or asset packs produced in earlier studies.

## Nose and muzzle study

Install the [eight-slider pack](assets/muzzle/README.md). The brow study has overlapping lip corners. The local lip_clearance script masks MPFB's mouth opening expression to relieve the corners while preserving the central seam. This correction is specific to Zoth. The separate pilot reads the calibrated cameras and original labels, adjusts three relative keys in memory and restores them. It uses a bounded least squares solver and the original projection function. The seven point observations are provisional vertex correspondences on the control mesh, with no occlusion, subdivision or silhouette scoring.

Run from the project root after building the brow study. The pilot writes Pilot results.json in the study directory.

```powershell
blender -b "Blender/Brow Study/Zoth brow.blend" --python-exit-code 1 -P "Blender/Muzzle Study/lip_clearance.py" -P tools/render_mpfb.py -- "Blender/Muzzle Study/Zoth muzzle.json"
blender -b "Blender/Muzzle Study/Zoth muzzle.blend" --python-exit-code 1 -P "Blender/Muzzle Study/sweep.py"
blender -b "Blender/Muzzle Study/Zoth muzzle.blend" --python-exit-code 1 -P tools/fit_mpfb.py -- "Blender/Muzzle Study/pilot.json"
blender -b "Blender/Muzzle Study/Zoth muzzle.blend" --python-exit-code 1 -P "Blender/Muzzle Study/render_pilot.py"
```

## Surface fit

Use the unchanged manual muzzle file and its three orthographic cameras. The loaded keys are embedded, so this pass can run with factory startup. The last step uses Python with Pillow and Windows Segoe UI.

```powershell
blender --factory-startup -b "Blender/Muzzle Study/Zoth muzzle.blend" --python-exit-code 1 -P tools/fit_surface.py -- "Blender/Surface Fit"
blender --factory-startup -b "Blender/Surface Fit/Zoth fitted.blend" --python-exit-code 1 -P "Blender/Surface Fit/render.py"
python "Blender/Surface Fit/compare.py"
```

The 52 hand-picked observations in [points.csv](Blender/Surface%20Fit/points.csv) use top-left pixel coordinates at 501 × 585. Each camera gets separate visible points, including view-dependent outlines. Review the manual and reference columns together when changing picks. The jaw behind the beard and corners beside tusks are estimates with reduced confidence. These images are separate illustrations and may disagree.

The fitter ray casts onto the masked mesh at render subdivision level 2 and tracks each triangle with barycentric coordinates. It measures the response of all 18 keys, solves a bounded least squares problem with a 9 px Huber threshold and a quadratic penalty of 130 for changes from the manual weights. The commanding view has triple weight to preserve the primary portrait. It rechecks projections and visibility on the final evaluated mesh. Fixed surface points can slip relative to a moving silhouette. No continuous outline fitting is included.

[Results](Blender/Surface%20Fit/results.json) record unweighted mean Euclidean errors on those same observations in manual and fitted order. Slider triples are manual value, fitted value and maximum point motion in pixels per unit. The pilot audit reports the closest surface projection shift and absolute ray depth difference from the original cage vertices. The seven-point pilot scores use different labels and are not directly comparable.

## Profile contour fit

Run after Surface Fit, keeping its results and renders. The optional profile.json activates the contour objective in the same optimizer. Start from the manual file so the original anchor rays still hit the same surfaces. The solver checks the previous fit, then starts there. Camera poses, the 52 landmark observations and all non-MakeOrc keys remain fixed.

```powershell
blender --factory-startup -b "Blender/Muzzle Study/Zoth muzzle.blend" --python-exit-code 1 -P tools/fit_surface.py -- "Blender/Silhouette Fit"
blender --factory-startup -b "Blender/Silhouette Fit/Zoth silhouette.blend" --python-exit-code 1 -P "Blender/Surface Fit/render.py"
python "Blender/Silhouette Fit/check.py"
python "Blender/Silhouette Fit/compare.py"
```

In profile.json the brow, nose and muzzle lists are [row, rightmost x] in 501 × 585 reference pixels. The jaw list is [x, y] along the estimated beard/neck transition. It is an internal feature with uncertain anatomy. The solver resamples these traces at 52 horizontal scanlines and 21 jaw spokes. Jaw distances are radial from (284,276), using a weighted peak of receding depth over a local interval. Nose, jaw, brow and muzzle samples have weights 1.7, 0.8, 0.25 and 0.35 respectively. The optimizer recomputes the visible contours and their finite differences on each iteration, accepting only steps that decrease the joint robust loss.

In results.json contour errors compare the landmark-only and joint fits. The errors and sliders fields retain the manual file as the first entry. previous_errors contains the landmark-only comparison. The check script requires NumPy and Pillow and compares the projected nose to both rendered alpha channels.

## Joint native MPFB fit

Run this after the profile comparison. The first command uses the enabled MPFB extension to load missing native shape keys into a separate copy of the manual model. The fit reconstructs the original surface anchors, verifies the previous profile fit and starts the joint search from those weights. The same profile traces, cameras, landmark weights, regularization and 18 MakeOrc controls are used.

```powershell
blender -b "Blender/Muzzle Study/Zoth muzzle.blend" --python-exit-code 1 -P tools/native_controls.py -- "Blender/Native Fit"
blender --factory-startup -b "Blender/Native Fit/Native base.blend" --python-exit-code 1 -P tools/fit_surface.py -- "Blender/Native Fit"
blender --factory-startup -b "Blender/Native Fit/Zoth native.blend" --python-exit-code 1 -P "Blender/Native Fit/verify.py"
blender --factory-startup -b "Blender/Native Fit/Zoth native.blend" --python-exit-code 1 -P "Blender/Surface Fit/render.py"
python "Blender/Silhouette Fit/check.py" --native
python "Blender/Silhouette Fit/compare.py" --native
```

Each entry in [native.json](Blender/Native%20Fit/native.json) lists the negative then positive native target suffix. Each iteration solves for both directions independently, selecting only one sign per control. Left and right eye push controls are linked. The saved results include signed starting and fitted values in native_signed. The fraction records any shortening of the update needed to keep every landmark visible. The mesh check compares nonadjacent triangle intersections and normal reversals on the skin control mesh with the previous profile fit. It does not test animated poses. The forehead and chin have limited direct landmark coverage, so inspect those shapes visually.

## Chin, lips and ear tips

Build the [11-target pack](assets/lower_face/README.md) first. The preparation script installs the pack in MPFB's data directory and saves a separate copy of the previous model. It refuses to replace different targets. Run from the project root.

```powershell
blender --factory-startup -b "Blender/Native Fit/Zoth native.blend" --python-exit-code 1 -P "Blender/Chin Fit/test_pack.py"
blender -b "Blender/Native Fit/Zoth native.blend" --python-exit-code 1 -P "Blender/Chin Fit/prepare.py"
blender --factory-startup -b "Blender/Chin Fit/Chin base.blend" --python-exit-code 1 -P tools/fit_features.py -- "Blender/Chin Fit"
blender --factory-startup -b "Blender/Chin Fit/Zoth chin.blend" --python-exit-code 1 -P "Blender/Chin Fit/verify.py"
blender --factory-startup -b "Blender/Chin Fit/Zoth chin.blend" --python-exit-code 1 -P "Blender/Surface Fit/render.py"
python "Blender/Chin Fit/compare.py"
```

The new pass keeps the prior profile traces and 52 surface anchors. The three lower jaw anchors carry 15% of their previous weight to allow a deeper chin. This pass regularizes changes from the native fit. It adds 11 controls and links the two native ear elevation keys. The side view gets priority for backward sweep. The occluded far ear in the commanding view is recorded with zero weight.

[Targets](Blender/Chin%20Fit/targets.json) are hand estimates on the original 501 × 585 grid. The chin point is the projected bottom of the central chin pad (subdivided vertex 747). Beard tips and plausible vertical ranges are only for visual comparison. Fit the center of each range, allowing the shared geometry to compromise across the views. The two helix landmarks follow vertices 5416 and 12015. The topology indices assume the standard helper mask and two render subdivisions.

In the front and commanding views, four seven-point lip rows track the two inner margins and the two outer lip borders. Seam is mean inner height, opening is signed separation, and thickness measures each inner-to-outer span. Curvature is the average corner height minus center height in image coordinates. These describe projected mesh landmarks and can differ from the apparent dark line in a shaded render. Each measurement in results.json contains the name, target, previous and fitted coordinates. Scalar values occupy the first coordinate.

## Manual contour study

Build the [contour pack](assets/contour/README.md) first. The study starts from the previous fitted file. The preparation script installs missing targets, refuses conflicting files and saves a new base. The [manual preset](Blender/Contour%20Study/manual.json) records the ten new controls and the previous controls changed by hand. The optimizer is not run. The rendering script checks the combined preset for new intersections and reversed normals at the control mesh level. The measurements file records projected points at render subdivision level in the 501 × 585 reference grid.

```powershell
blender --factory-startup -b "Blender/Chin Fit/Zoth chin.blend" --python-exit-code 1 -P "Blender/Contour Study/test_pack.py"
blender -b "Blender/Chin Fit/Zoth chin.blend" --python-exit-code 1 -P "Blender/Contour Study/prepare.py"
blender --factory-startup -b "Blender/Contour Study/Contour base.blend" --python-exit-code 1 -P "Blender/Contour Study/study.py"
python "Blender/Contour Study/compare.py"
```

## Tusk study

Start with the saved manual contour model. The joint fit uses all 39 MakeOrc controls and 27 native parameters. The previous landmark and silhouette definitions remain fixed. The solver checks the lip and muzzle changes for new skin collisions, reversed normals and a hidden front upper lip before accepting the update. The score pairs in results.json are manual and fitted, prior to adding teeth. One lower-bridge anchor in profile remains occluded.

```powershell
blender --factory-startup -b "Blender/Contour Study/Zoth refined.blend" --python-exit-code 1 -P tools/fit_features.py -- "Blender/Tusk Study"
blender --factory-startup -b "Blender/Tusk Study/Zoth fitted.blend" --python-exit-code 1 -P "Blender/Tusk Study/verify.py"
blender --factory-startup -b "Blender/Tusk Study/Zoth fitted.blend" --python-exit-code 1 -P "Blender/Surface Fit/render.py"
blender --factory-startup -b "Blender/Tusk Study/Zoth fitted.blend" --python-exit-code 1 -P "Blender/Tusk Study/tusks.py"
blender --factory-startup -b "Blender/Tusk Study/Zoth with tusks.blend" --python-exit-code 1 -P "Blender/Tusk Study/check_tusks.py"
python "Blender/Tusk Study/compare.py"
```

The two teeth are separate, subdivided objects parented to the MPFB mesh for this static study. They intentionally enter the skin at the roots. The Zoth tusk support shape key adjusts the surrounding lip pad. For the untusked version open Zoth fitted.blend. Each of the eleven rings in tusks.json specifies lateral distance, anterior depth, height, lateral radius and second radius in head-local Blender units. The tips file uses the original reference grid. The tusks were positioned by eye and are outside the face optimizer.

## Rounded crown, corner tusks and beard

Start from the fitted skin before the first tusks were added. The design script adds an editable rounded cranial vault, positions mirrored ivory teeth relative to the two lip commissures and seeds tapered hair curves on the evaluated skin. In design.json the angle rotates the bow of the tusk outward from the anterior direction. At 115 degrees the middle of each tooth bows outward and slightly back, placing the concavity toward the nose. The length and radius measurements use local mesh units.

```powershell
blender --factory-startup -b "Blender/Tusk Study/Zoth fitted.blend" --python-exit-code 1 -P "Blender/Beard Study/design.py" -- hair
blender --factory-startup -b "Blender/Beard Study/Before fit.blend" --python-exit-code 1 -P tools/fit_features.py -- "Blender/Beard Study"
blender --factory-startup -b "Blender/Tusk Study/Zoth fitted.blend" --python-exit-code 1 -P "Blender/Beard Study/design.py" -- final
blender --factory-startup -b "Blender/Beard Study/Zoth bearded.blend" --python-exit-code 1 -P "Blender/Beard Study/verify_final.py"
python "Blender/Beard Study/compare.py"
```

The 66-control optimizer scores the underlying skin with the existing landmarks and profile traces. The crown, tusk curvature and beard are artistic settings outside that score. The intermediate fitted blend has stale attachments. Use Zoth bearded.blend for review. The final script applies the fitted weights to a clean copy, seats the teeth again and regrows the hair. These are static, parented objects. Rebuild after major edits to the jaw or mouth.

## Brow experiment

The [brow pack](assets/brow/README.md) is independent of the mandible pack. The character study starts from the previous mandible result and changes only the five brow controls. The sweep renders each slider at 0%, 50% and 100% while keeping the others at Zoth's settings. Run these commands from the repository root after installing the pack and building the earlier studies.

```powershell
blender -b "Blender/Jaw Study/Zoth mandible.blend" --python-exit-code 1 -P tools/render_mpfb.py -- "Blender/Brow Study/Zoth brow.json"
blender -b "Blender/Brow Study/Zoth brow.blend" --python-exit-code 1 -P "Blender/Brow Study/sweep.py"
```

## Foundation

The current experiment uses Blender 5.3 and MPFB 2.0.18. The question is how far existing morphs can reproduce the commanding portrait across three fixed cameras. The front and side references were generated separately and may disagree with the portrait.

## Reproduce the MPFB comparison

Install [MPFB](https://extensions.blender.org/add-ons/mpfb/) and enable it. Install the Animal 01, Cheek 01, Ears 01 and Nose 01 CC0 target packs through MPFB. [Pack manifest](Blender/MPFB%20Packs/packs.json) lists official pages, archive SHA-256 hashes and target names.

Run these commands from the repository root with Blender on PATH. These commands regenerate the named studies and PNGs. Save any manual edits under separate names first.

```powershell
blender -b --python-exit-code 1 -P "Blender/MPFB Study/build.py"
blender -b "Blender/MPFB Study/Zoth - MPFB.blend" --python-exit-code 1 -P tools/render_mpfb.py -- "Blender/MPFB Packs/Zoth expanded.json"
```

The second command also accepts a trailing `--draft` to write smaller draft images without saving a blend. Run it against the stock file each time. The preset lists new targets relative to MPFB's user targets folder and overrides for existing shape keys. The camera, lights and static eye proxies come from the stock study. Recheck eye placement after large changes.

## Review and development

- Compare commanding, front and side at the same framing. Prioritize the brow, cheek-to-muzzle fold, ear sweep and rear jaw. This pass combines pack targets and stock weight changes. It does not measure each pack in isolation.
- Next, compare one region at a time with the stock overrides held fixed. Consider custom targets only for persistent gaps. The legacy optimizer in Blender/Commanding Alignment still uses its own mesh.
- Keep reusable Blender adapters in tools and character settings inside each study. Before proposing an upstream change, reproduce it on a generic MPFB human with a minimal test and check the destination project's contribution and licensing requirements.
- Git records code, configurations, selected reference crops, experiment history and review renders. Full source portraits, binary models, installed assets, generated packs and intermediate run folders stay local. Back them up separately. Earlier experiments may depend on those local files. See [Licensing](LICENSING.md) for the different rights that apply to software, geometry and character materials.

## Mandible experiment

The [target pack](assets/mandible/README.md) is independent of the fitting tools. Its MakeOrc name is a local panel label. The Zoth-specific slider weights live in the study folder. With the pack installed, use the same preset renderer as above.

```powershell
blender -b "Blender/MPFB Packs/Zoth expanded.blend" --python-exit-code 1 -P tools/render_mpfb.py -- "Blender/Jaw Study/Zoth mandible.json"
blender -b "Blender/Jaw Study/Zoth mandible.blend" --python-exit-code 1 -P "Blender/Jaw Study/sweep.py"
```

## Orbital and ear study

Build the [orbit targets](assets/orbit/README.md). Run the following from the project root using the previous bearded model and the calibrated cameras. The preparation step needs the MPFB extension enabled. It installs missing pack files and stops if a file with the same name differs.

```powershell
blender -b "Blender/Beard Study/Zoth bearded.blend" --python-exit-code 1 -P "Blender/Orbit Study/test_pack.py"
blender -b "Blender/Beard Study/Zoth bearded.blend" --python-exit-code 1 -P "Blender/Orbit Study/prepare.py"
blender -b "Blender/Orbit Study/Orbit base.blend" --python-exit-code 1 -P tools/fit_orbit.py -- "Blender/Orbit Study"
blender -b "Blender/Orbit Study/Zoth orbital.blend" --python-exit-code 1 -P "Blender/Orbit Study/verify.py"
blender -b "Blender/Orbit Study/Zoth orbital.blend" --python-exit-code 1 -P "Blender/Orbit Study/render.py"
python "Blender/Orbit Study/compare.py"
```

The local pass uses 39 controls. Native left and right values stay linked. The rest of the previous fit and camera calibration stay fixed. The landmark rows hold region, name, base vertex, weight and hand estimates for front, commanding and profile on the 501 by 585 grid. Null omits hidden features. Front points are mirrored. The sculpt preset supplies soft priors for details whose depth is ambiguous in the references.

The ear score combines landmarks, relative vectors and horizontal distances to a traced rim. The projected ear mask follows the subdivided mesh. It does not test occlusion against the skull. Missing rows use the nearest available height. The results file records mean Euclidean landmark errors and mean absolute horizontal rim errors separately. Ear and orbital steps back off independently if the base mesh develops crossings or reversed triangle normals. Verification checks saved weights and new skin intersections at subdivision level two.

## Zoth Inspector

Run the artifact inspection workbench with:

```powershell
python inspector/server.py
```

Open http://127.0.0.1:8765/. See [Inspector documentation](inspector/README.md)
and the [standardized optimization protocol](inspector/OPTIMIZATION_WORKFLOW.md)
for the new recorded orbital-family experiment workflow, including automatic
manifest publication, structured objective history, and verified state renders.

## Focused anatomy refinement (Head Review 07)

The selected Orthogonal Only review model is the immutable input. The follow-up
uses six logical controls: signed native skull height, native forehead height,
socket recession, and independent posterior, outward and signed vertical ear-tip
controls. Front and profile have weight 1; commanding has weight 0 and is still
measured and rendered. The objective balances per-view mean squared crown,
lid and ear-tip residuals with a small regularization term. Crown observations
are image-column upper silhouette samples rather than fixed mesh landmarks.

Follow the [Study 07 handoff](inspector/STUDY_07_HANDOFF.md) for verified
Blender and MPFB versions, required inputs, and commands to rebuild the
geometry, check projections, and render the review views.

The fit saves experimental MakeHuman-format target deltas in the study's
experimental_targets directory. These are generated on the fitted MPFB mesh,
with mirrored vertex correspondence and smooth taper from the ear root.
They are **not** installed into MPFB or certified on other characters.
The saved blend embeds the targets and drivers connecting the eye proxies'
centers to evaluated lid-centroid displacement. The coupling preserves their
starting alignment; absolute anatomical correctness and printability remain
separate visual/geometry checks. Before shipping these controls as a MakeOrc
pack, generate and test neutral-body versions across representative shapes,
including combinations and extreme slider limits.
