# Body-First Study 01 — Ankles and feet

[Foot fit.blend](Foot%20fit.blend) adds an ankle and foot fit to [Joint body fit.blend](Joint%20body%20fit.blend). Previous slider values, the rest skeleton, local pose rotations, rigid body placement and calibrated cameras are fixed.

![Unarmored references, joint body baseline and fitted feet](foot-comparison.jpg)

## Landmarks and controls

The fit uses ankle and instep widths, front toe-fan widths, rear heel and forefoot spans, and the right-profile heel and toe ends. The five ankle-center picks are diagnostics against the frozen joint positions. The sandals partly obscure ankle and skin outlines, so the fit gives more weight to horizontal extents than to heel and toe height. Only the visible anatomical outlines were used. Sole thickness and floor shadows were excluded.

Foot width and depth both reached +1.000. Ankle circumference increased to +0.364. A small stock fore-aft adjustment and small per-foot vertical translations maintained support without moving the rig.

| Mean horizontal foot-observation error | Joint body fit | Foot fit |
| --- | ---: | ---: |
| Front | 12.87 px | 6.42 px |
| Right | 17.48 px | 9.69 px |
| Back | 10.80 px | 3.09 px |

The projected right-foot length increased from 149 to 182 px, compared with about 178 px between the reference endpoint picks. Front toe-fan widths grew by roughly 20 px per foot and are still about 10–13 px narrower than the sampled reference widths. The ankle-pivot offsets remain in the diagnostic overlay. The bare instep profile also differs from the sandaled reference. Both sole heights at the control mesh match the input within 0.000001 Blender units, and both review-subdivision soles remain within 0.001 Blender units of the floor. The local control-mesh check found zero newly flagged intersections.

[Landmark overlays](foot-outline-review.jpg) · [Reference picks](foot-observations.json) · [Slider values and measurements](foot-results.json)

## Inspector and reproduction

**Ankles and feet** is the latest saved stage under **Zoth Full Body — Body-First Study 01**. In a detailed view, enable **Observations** to see the ankle, heel and forefoot evidence. The joint body fit is available as the before state.

Use Blender 5.3.0 and MPFB 2.0.18 with the environment from the [joint fit notes](JOINT_FIT.md).

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$study = 'Blender/Body-First Study 01 - Camera and Pose'
& $blender --disable-autoexec -b "$study/Joint body fit.blend" --python-exit-code 1 -P "$study/fit_feet.py"
& $blender --disable-autoexec -b "$study/Foot fit.blend" --python-exit-code 1 -P "$study/render_review.py"
python "$study/make_torso_comparison.py" --feet
python "$study/publish_inspector.py"
```
