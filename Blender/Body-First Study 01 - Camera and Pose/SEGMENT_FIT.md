# Body-First Study 01 — Segment lengths and alignment

[Segment fit.blend](Segment%20fit.blend) starts from [Macro fit.blend](Macro%20fit.blend). It retains the fitted macros and the three comparison cameras. A native shape-key pass establishes segment lengths and alignment, then a small shared pose pass rechecks the stance and ground contact.

![Unarmored references, macro fit, and segment fit](segment-comparison.jpg)

## Method

- The available stock controls are upper-arm length, forearm length, thigh length, lower-leg length, leg valgus, foot height, and nape-to-waist distance. Bilateral controls are linked, and the default MPFB rig is refitted to the rest mesh for each trial. The stored local pose is held fixed during this first solve.
- The length loss uses the revised joint picks, the macro study's outlines at reduced weight, crown framing, the inherited fingertip positions, and foot contact. The fixed floor plane comes from the lowest support point of the macro baseline. A rigid vertical translation seats the lowest sole on that plane as lengths change. There is no camera compensation.
- The pose recheck allows small adjustments in the spine, arms, hips, knees and feet. The wrist and articulated finger rotations are retained. Foot contact is checked separately for both feet and for heel and forefoot regions, then the evaluated soles are checked again at review subdivision level.

[Knee and ankle overlays](segment-alignment.jpg) · [Slider trials, stage measurements, and saved pose rotations](segment-results.json)

## Result

The fitted thigh joint-to-joint length decreased by 11.4% and the lower leg increased by 4.8%. The forearm shortened by 0.9% and the upper arm changed by 0.1%. The native thigh control ended at −0.648, near the study's −0.65 bound. Foot height reached the study bound of +0.55. The knee and ankle picks remain estimates under the artwork, so treat these length values as an editable candidate. The final pose recheck changed individual angles by at most 1.7°.

| Mean joint landmark error | Macro base | Length fit | Shared pose recheck |
| --- | ---: | ---: | ---: |
| Front | 12.3 px | 6.9 px | 6.3 px |
| Right | 14.8 px | 10.7 px | 10.4 px |
| Back | 13.4 px | 7.6 px | 7.1 px |

The front and back knee residuals fell from roughly 22–24 px to 3–4 px. The right-profile knee still sits approximately 15 px forward of the picked center, and the ankle residuals are about 12–15 px. Mean outline-width error improved in front and back and increased slightly in profile, from 17.1 to 17.6 px. The crown moved by about 1 px compared with the macro baseline. These are useful checks while reviewing the new leg proportions and the remaining profile discrepancy.

The pose recheck brought all four heel and forefoot samples within 0.00064 Blender units of the frozen support plane. On the subdivided review skin the lowest point of each sole is within 0.001 Blender units of that plane. The result uses the bare mesh and keeps the existing joint-angle controls editable for stance review.

## Reproduce

Use Blender 5.3.0 and MPFB 2.0.18 with the same user-resource setup as the [macro fit](MACRO_PASS.md). Run from the repository root.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$study = 'Blender/Body-First Study 01 - Camera and Pose'
& $blender --disable-autoexec -b "$study/Macro fit.blend" --python-exit-code 1 -P "$study/fit_segments.py"
& $blender --disable-autoexec -b "$study/Segment fit.blend" --python-exit-code 1 -P "$study/render_review.py"
python "$study/make_macro_comparison.py" --segments
```
