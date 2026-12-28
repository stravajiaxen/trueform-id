# Body-First Study 01 — Thighs and calves

[Leg fit.blend](Leg%20fit.blend) adds stock thigh and calf controls to [Arm fit.blend](Arm%20fit.blend). The torso, pelvis, arms, macro and segment key values, rest bones, pose rotations, rigid placement and three cameras are held fixed.

![Unarmored references, arm fit baseline, and leg fit](leg-comparison.jpg)

## Method

The 55 projected measurements cover upper and lower thigh, knee outline, calf belly, lower calf and ankle taper. The profile samples use the visible near leg. The stock thigh, shin and foot weighting groups identify the corresponding leg surfaces on the posed model, including where the two legs overlap in profile. The existing clothing policy assigns shorts-covered observations 85% of the bare-skin weight and uses their visible edges directly.

The fit uses eight stock opposed sliders for muscle, width, depth and circumference over the thighs and calves. Bilateral controls use common values. The ground and prior fits are screened in each candidate. The fit checks protected surface displacement above the thigh and at the feet, neighboring outlines, stock rest-joint helpers and local control-mesh intersections. The chosen values are applied through the native MPFB sliders and measured on the resulting Blender geometry.

[Outline overlays](leg-outline-review.jpg) · [Reference picks](leg-observations.json) · [Native slider values and results](leg-results.json)

## Results

| Mean leg outline-width error | Arm fit | Leg fit |
| --- | ---: | ---: |
| Front | 6.3 px | 3.4 px |
| Right | 14.8 px | 4.9 px |
| Back | 7.2 px | 4.6 px |

The thigh fit took advantage of independent depth and width controls. Thigh depth reached its +0.750 study bound while width moved to −0.402. In the profile at y = 594 the baseline was 22.3 px too shallow and the fit is 3.0 px too deep. Some lower-thigh profile depth remains missing.

Calf muscle reached +1.000. The fore-aft deficit at the two sampled calf belly heights fell from about 17–18 px to within 2 px. The front and back calf belly widths also improved. The transition is still too full immediately below the belly, particularly in back, while the ankle taper remains 10–13 px too narrow depending on view.

The greatest change on a guarded outline edge was 0.64 px at the hip-to-thigh transition. The protected surface moved by at most 0.00130 Blender units. The native ground check found zero change in sole supports at the control mesh and identical clearance at review subdivision. The leg-region crossing check found the same 99 intersecting triangle pairs.

## Reproduce

Use Blender 5.3.0 and MPFB 2.0.18 with the environment in the [arm fit notes](ARM_FIT.md). Run from the repository root.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$study = 'Blender/Body-First Study 01 - Camera and Pose'
& $blender --disable-autoexec -b "$study/Arm fit.blend" --python-exit-code 1 -P "$study/fit_legs.py"
& $blender --disable-autoexec -b "$study/Leg fit.blend" --python-exit-code 1 -P "$study/render_review.py"
python "$study/make_torso_comparison.py" --legs
```
