# Body-First Study 01 — Upper arms and forearms

[Arm fit.blend](Arm%20fit.blend) adds stock regional arm controls to [Waist and pelvis fit.blend](Waist%20and%20pelvis%20fit.blend). The torso, pelvis, macro and segment key values, skeleton, pose rotations, rigid placement and three comparison cameras are held fixed.

![Unarmored references, waist baseline, and arm fit](arm-comparison.jpg)

## Method

The 45 measurements cover upper-arm breadth, the elbow transition, forearm belly and wrist taper. The right-profile annotations track the visible near arm. Where its edge runs against the torso it has lower confidence. The evaluated arm outlines use triangles associated with the stock arm and wrist bone groups, so chest projection does not substitute for arm depth. The front and back rows use the same arm selection and give the clearest evidence for width.

Seven native controls cover upper-arm muscle, width, depth and circumference, and forearm muscle, width and depth. Bilateral settings are fitted together. The existing deltoid and length settings remain in the shape-key stack. The optimizer guards the torso and pelvis surface, the deltoid outline, hand skin, native rest-joint helpers, and both sole heights.

The initial silhouette solution increased the control-mesh intersection count. A constrained search considered alternative upper-arm and forearm combinations before validating the final settings on the native evaluated mesh. This gate compares contacts against the same posed baseline and checks the total number of intersecting non-neighbor triangle pairs.

[Outline overlays](arm-outline-review.jpg) · [Reference picks](arm-observations.json) · [Native slider values and measurements](arm-results.json)

## Results

| Mean arm outline-width error on sampled rows | Waist and pelvis fit | Arm fit |
| --- | ---: | ---: |
| Front | 10.6 px | 7.2 px |
| Right | 17.6 px | 12.5 px |
| Back | 7.6 px | 4.2 px |

The forearm belly accounts for most of the improvement. At y = 382 the forearms gained about 11 px in front and back, bringing the back-width samples within 1 px of the reference. The front samples remain about 5–6 px narrow there. The distal taper and wrist still read slimmer than the artwork, especially in profile.

Forearm muscle reached +1.000 and forearm depth reached its study bound of +0.750. The constrained fit increased upper-arm depth to +0.145 and changed the other upper-arm controls only slightly. The upper arm still lacks some front-to-back depth and muscle definition. Its profile targets are less direct than the front and back outline evidence.

The final evaluated arm-region crossing count stayed at 188 non-neighbor triangle pairs. Five pairs changed location relative to the existing contact pattern. The largest displacement on the guarded torso and pelvis surface was 0.00018 Blender units. The projected abdomen edge moved by up to 1.5 px in the right view where it shares the silhouette with the near arm. Hand surface movement peaked at 0.00154 Blender units, with the wrist and finger pose transforms fixed. Both soles retain their previous ground clearance at review subdivision.

## Reproduce

Use Blender 5.3.0 and MPFB 2.0.18 with the environment described in the [waist and pelvis notes](WAIST_FIT.md). Run from the repository root.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$study = 'Blender/Body-First Study 01 - Camera and Pose'
& $blender --disable-autoexec -b "$study/Waist and pelvis fit.blend" --python-exit-code 1 -P "$study/fit_arms.py"
& $blender --disable-autoexec -b "$study/Arm fit.blend" --python-exit-code 1 -P "$study/render_review.py"
python "$study/make_torso_comparison.py" --arms
```
