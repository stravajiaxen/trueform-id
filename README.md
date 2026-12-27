# Zoth Trueblood head studies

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
- Git records code and selected parameters. Source portraits, binary models, installed assets, renders and run folders stay local. Back them up separately. The earlier experiments may depend on those local files. No upstream affiliation or redistribution license is implied.

## Mandible experiment

The [target pack](assets/mandible/README.md) is independent of the fitting tools. Its MakeOrc name is a local panel label. The Zoth-specific slider weights live in the study folder. With the pack installed, use the same preset renderer as above.

```powershell
blender -b "Blender/MPFB Packs/Zoth expanded.blend" --python-exit-code 1 -P tools/render_mpfb.py -- "Blender/Jaw Study/Zoth mandible.json"
blender -b "Blender/Jaw Study/Zoth mandible.blend" --python-exit-code 1 -P "Blender/Jaw Study/sweep.py"
```
