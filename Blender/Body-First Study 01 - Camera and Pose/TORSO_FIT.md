# Body-First Study 01 — Torso and shoulder girdle

[Torso fit.blend](Torso%20fit.blend) adds a joint stock-target fit for the chest, upper back, shoulders, and neck to [Segment fit.blend](Segment%20fit.blend). The macros, previous segment keys, world placement, rest bones, local pose rotations, and comparison cameras are held fixed.

![Unarmored references, segment fit, and stock torso fit](torso-comparison.jpg)

## Evidence and method

- The three unarmored views supply neck and shoulder slope outlines, chest and upper-back widths, and profile depths. Where the arm merges with the torso in projection, score the combined outer envelope. Isolated torso widths are measured at rows with visible gaps. In profile the posterior contour can include the upper arm, so profile depth describes the visible envelope.
- Sample the positive and negative stock target shapes at the ends of their native sliders. The numerical search combines those surface responses on the fixed rig. Apply the selection through the native MPFB properties and verify the evaluated geometry against the prediction. The accepted Blender scene retains the original relative shape-key stack and active regional sliders.
- Compare the outline of the adjacent waist, arms and pelvis with the baseline. Check that native rest-joint helpers stay near the frozen rig, that the fit introduces no increase in upper-body crossing count at the control mesh, and that the soles hold their position relative to the support plane. Recheck the feet at review subdivision.

[Scanline overlays](torso-outline-review.jpg) · [Reference picks](torso-observations.json) · [Control values and measured results](torso-results.json)

## Results

| Mean width error on the sampled upper-body rows | Segment fit | Torso fit |
| --- | ---: | ---: |
| Front | 23.6 px | 21.9 px |
| Right | 21.9 px | 5.2 px |
| Back | 20.6 px | 19.3 px |

At the right-view chest row (y = 253), the fit increased depth by 30.2 px and reduced the deficit from 33.3 to 3.1 px. The front and back still have an overly wide, high neck-to-shoulder slope. Around y = 160 the remaining width excess is 58 px in front and 55 px in back. The profile gain comes mainly from pectoral muscle (+0.499), chest circumference (+0.529), torso depth (+0.190), and neck depth (+0.555). Dorsal muscle (−0.600) and deltoid muscle (−0.700) reached their search bounds as the optimizer trimmed the outer upper-body envelope. The reference's individual back and shoulder muscle shapes remain more defined.

The largest shift on a guarded outline edge was 1.8 px. The greatest measured rest-joint helper displacement was 0.00061 Blender units, with the saved rig transforms identical to the segment fit. Both feet retained their previous clearance in the review subdivision. The upper-body control-mesh intersection count decreased from 107 to 89 non-neighbor triangle pairs. Forty-nine pairs were newly flagged as the contact locations changed, with the largest shifts near the existing underarm contacts. Treat the file as a neutral morphology candidate with residual contacts.

## Reproduce

Use Blender 5.3.0 and MPFB 2.0.18 with the same setup as [the segment fit](SEGMENT_FIT.md). Run from the repository root.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$study = 'Blender/Body-First Study 01 - Camera and Pose'
& $blender --disable-autoexec -b "$study/Segment fit.blend" --python-exit-code 1 -P "$study/fit_torso.py"
& $blender --disable-autoexec -b "$study/Torso fit.blend" --python-exit-code 1 -P "$study/render_review.py"
python "$study/make_torso_comparison.py"
```
