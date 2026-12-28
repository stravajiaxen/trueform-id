# Body-First Study 01 — Macro fit

[Macro fit.blend](Macro%20fit.blend) contains the native MPFB targets and editable shared pose. It starts from [Shared pose - articulated hands.blend](Shared%20pose%20-%20articulated%20hands.blend) and uses its final front, right and back cameras for every comparison. The unarmored 02 illustrations supply all fit evidence. Study 07 is a separate asset.

![Reference, starting macros, and macro fit in the same cameras](macro-comparison.jpg)

## Knee and ankle review

![Original and revised picks beside projected model joints](leg-landmark-review.jpg)

The knees were estimated from the patellar level in front and the popliteal region behind. The profile center is inside the leg, behind the patellar contour. The recheck moved the knee picks 7–13 px lower. The ankle targets moved 15–18 px lower, toward the widening around the malleoli and above the sandal hardware. These are inferred joint centers. The pose and macro losses give them moderate uncertainty, especially in profile and back. Use the leg overlays and the exposed silhouette alongside the point residuals when judging segment lengths.

## Fitting sequence

1. **Macro 1.** Fit stock muscle, weight, proportions and height with the articulated stance fixed. Use MPFB's macro interpolation and native armature refit at each evaluation. Refit the rest joints to the shaped mesh and preserve the local bone rotations.
2. **Pose check.** Keep the macro settings fixed. Fit small rotation corrections to the spine, neck, shoulders, upper arms, elbows, hips, knees and feet. Retain the wrist and finger pose and all three camera transforms. Continue using the same pose for all views.
3. **Macro 2.** Refit the same four macros with the revised stance fixed. Sample muscle and weight jointly before the local search because the stock macro stack couples them. This includes maximum muscle as a comparison in both macro passes.

The main fit evidence is 40 horizontal outline measurements across the three views. The score uses both widths and midpoints, alongside lower-weight joint landmarks and crown/floor framing. Rows under shorts and profile rows where the arm overlaps the torso carry larger uncertainty. The model is scored in the saved cameras at its evaluated mesh. The rendered clay review adds one subdivision level. Gender, age, ancestry and the breast macros stay at the starting values. All of the shape changes come from native macro targets.

[Image picks and weights](macro-observations.json) · [All trial values, stage measurements, and poses](macro-results.json)

## Results and limits

The starting muscle, weight, proportions and height values were all 0.50. Pass 1 selected 0.745, 1.000, 0.678 and 0.500, respectively. The largest pose correction was 1.9°. Pass 2 selected **0.778 muscle, 1.000 weight, 0.610 proportions and 0.500 height**.

| Stage | Front outline width MAE | Right outline width MAE | Back outline width MAE |
| --- | ---: | ---: | ---: |
| Starting build and pose | 19.0 px | 30.7 px | 16.8 px |
| Macro 1 | 9.4 px | 18.7 px | 10.0 px |
| Pose check | 9.7 px | 18.1 px | 10.2 px |
| Macro 2 | 9.9 px | 17.1 px | 10.1 px |

The first macro pass supplied most of the mass correction. The pose check improved the mean joint error from 12.9 to 11.9 px in front, 16.9 to 14.6 px in profile and 13.9 to 13.0 px in back compared with Macro 1. The final macro pass favored profile width with a small tradeoff in front-view width and joint error. With the rechecked picks, final knee and ankle offsets range from about 18 to 30 px. These still combine joint placement, pose, segment proportions and ambiguity in the art.

The macros brought the waist widths within roughly 1 px at the sampled front and back rows. The model still has about 33 px less chest depth in profile and 10–16 px less forearm width in front and back. The upper thighs are 13–18 px wider while the calf bellies are 15–17 px narrower in front and back. The result adds broad mass without recovering the reference's concentration of mass in the upper chest, forearms and upper calves. Treat the pelvis estimates cautiously because of the shorts.

The width fit reached the upper limit of the weight slider. A maximum-muscle trial with weight 0.88 improved the profile-width error to 14.1 px and increased the front and back errors to 11.2 and 12.0 px. The selected result is a starting point for regional fitting. The trial results give a direct comparison of how far overall macros can trade one region against another under these cameras and observations.

## Reproduce

Use the environment and earlier study steps in the [camera and pose notes](README.md) to produce the articulated-hands input. Run the following from the repository root with Blender 5.3.0 and MPFB 2.0.18 enabled.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$study = 'Blender/Body-First Study 01 - Camera and Pose'
& $blender --disable-autoexec -b "$study/Shared pose - articulated hands.blend" --python-exit-code 1 -P "$study/fit_macros.py"
& $blender --disable-autoexec -b "$study/Shared pose - articulated hands.blend" --python-exit-code 1 -P "$study/render_review.py" -- --macro-baseline
& $blender --disable-autoexec -b "$study/Macro fit.blend" --python-exit-code 1 -P "$study/render_review.py"
python "$study/make_macro_comparison.py"
```
