# Body-First Study 01 — Waist, abdomen, and pelvis

[Waist and pelvis fit.blend](Waist%20and%20pelvis%20fit.blend) adds a stock regional fit to [Torso fit.blend](Torso%20fit.blend). The input torso and segment shape-key values, macros, rest bones, pose rotations, world placement, and three comparison cameras are held fixed.

![Unarmored references, torso fit, and waist and pelvis fit](waist-comparison.jpg)

## Fit evidence

The study uses 33 front, right, and back measurements. The head and existing upper torso are guarded, as are the adjacent arm and leg outlines. The front and back waist and pelvis measurements use the central body silhouette. Where the legs part at the hip transition, the measurement spans the outer edges of both sides and excludes separated hands. The right view uses the outer silhouette and can include an arm where it overlaps the body.

Shorts-covered rows receive **85% of the corresponding bare-skin weight** before robust loss. The visible shorts edges are used directly, including at the gluteal and hip-to-thigh rows. The annotated silhouette has no clothing-depth offset.

Eight native sliders were available in the fit: waist and hip circumference, stomach tone, hip width and depth, glute volume, pelvis tone, and hip front/back offset. The search uses their measured surface responses on the frozen rig. The final values are applied through native MPFB properties and the resulting evaluated skin is checked against the predicted fit.

[Outline overlays](waist-outline-review.jpg) · [Reference picks](waist-observations.json) · [Native slider values and measured results](waist-results.json)

## Results

| Mean outline width error on the sampled rows | Torso fit | Waist and pelvis fit |
| --- | ---: | ---: |
| Front | 12.6 px | 3.6 px |
| Right | 18.7 px | 2.0 px |
| Back | 13.8 px | 3.7 px |

Most of the improvement came from the pelvis. Hip circumference (+0.672) and hip depth (+0.342) filled the overall outline. Glute volume (−0.700) reached its lower search bound, reducing posterior prominence relative to the broader hip shape. At the 465 px row the profile changed from 25.6 px too shallow to 0.9 px too deep. The pelvis is still too narrow near the waistband in front and back, by roughly 13 px, while lower rows are considerably closer. Preserve that distinction when judging the waist taper.

The largest shift among guarded outline edges was 0.37 px. The locked upper torso skin moved by at most 0.00107 Blender units from the new regional targets. The rest and pose transforms are identical and both soles retain their previous clearance at review subdivision. The evaluated control-mesh intersection check found the same 103 triangle pairs in the lower torso region before and after the fit.

## Reproduce

Use Blender 5.3.0 and MPFB 2.0.18 with the environment described in the [torso fit notes](TORSO_FIT.md). Run from the repository root.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$study = 'Blender/Body-First Study 01 - Camera and Pose'
& $blender --disable-autoexec -b "$study/Torso fit.blend" --python-exit-code 1 -P "$study/fit_waist.py"
& $blender --disable-autoexec -b "$study/Waist and pelvis fit.blend" --python-exit-code 1 -P "$study/render_review.py"
python "$study/make_torso_comparison.py" --waist
```
