# Body-First Study 01 — Joint body refinement

[Joint body fit.blend](Joint%20body%20fit.blend) is the final body-first candidate. It uses the grounded pose and staged regional shape in [Leg fit.blend](Leg%20fit.blend). The generic head is the body-first placeholder. The accepted Study 07 head is a separate likeness benchmark.

![Unarmored reference, staged regional fit, and joint body fit](joint-comparison.jpg)

## Joint search

The search reopened all 34 stock regional sliders used for the torso, waist and pelvis, arms, and legs. Changes were limited to the existing study bounds and a neighborhood of ±0.22 around the staged values. The score balances those four anatomical blocks in each of the three fixed views using 163 outline rows. Shorts-covered rows retain the earlier 85% weighting. A pose recheck is unnecessary for this run because the existing rest skeleton and local pose matrices are locked. The saved macro and segment settings, body placement, cameras and previous foot contact are also locked.

The full-width unconstrained step lowered the objective more than the accepted step. The accepted fit passed the contact and prior-region checks and changed only four sliders. Neck depth, pelvis tone and thigh muscle increased by 0.045, and nape depth decreased by 0.045. The evaluated combined objective moved from 88.946 to 88.857. This is a small refinement of the prior shape.

| Mean outline-width error | Staged regional fit | Joint result |
| --- | ---: | ---: |
| Front | 7.860 px | 7.828 px |
| Right | 5.845 px | 5.835 px |
| Back | 6.932 px | 6.944 px |

At the evaluated control mesh there were 188 existing intersection pairs across the checked body rows and zero newly flagged pairs. Both soles kept their previous support heights at the control mesh and at review subdivision. The upper neck-to-shoulder slope remains the largest regional mismatch. These measurements describe the available stock controls under this pose and their local bounds.

[Fit settings and measured results](joint-results.json)

## Inspector

Open **Zoth Full Body — Body-First Study 01** using the **Full body** study filter. The stage buttons select the articulated pose, macro, segments, torso, waist and pelvis, arms, staged regional body, or final joint fit. Comparison uses the original 768 × 1024 unarmored views, with side-by-side, overlay, and slider modes. Select **Observations** in a detailed view to see the joint pass's outline targets for the staged and final bodies. **3D Model** opens the exact saved mesh for each stage, with the calibrated front, right, and back cameras.

To regenerate the final fit and its Inspector entry with Blender 5.3.0 and MPFB 2.0.18, use the environment from [the leg fit notes](LEG_FIT.md) and run from the repository root.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$study = 'Blender/Body-First Study 01 - Camera and Pose'
& $blender --disable-autoexec -b "$study/Leg fit.blend" --python-exit-code 1 -P "$study/fit_joint.py"
& $blender --disable-autoexec -b "$study/Joint body fit.blend" --python-exit-code 1 -P "$study/render_review.py"
python "$study/make_macro_comparison.py" --joint
python "$study/publish_inspector.py"
```
