# Body-first head proportions

## Release 1 handoff

The approved body is the [shoulder checkpoint](../Body-First%20Study%2001%20-%20Camera%20and%20Pose/STAGE_4_REVIEW.md).
The local Stage 5 starting scene is `Release 1/Zoth body and head proportions.blend`.
Keep Shoulder slope and cap at 1.0. The [preset](release1-skull.json) restores
all six Calibrated Macro Pass values without a new search. The two evaluations
measure the generic head and the replay. [Results](Release%201/results.json)
match the original close-up cameras, metrics and crown framing. The protected
body did not move. No new head and neck cage crossings or reversals appeared.

![Integrated front, side and back](Release%201/Neck%20review.jpg)

The slope flows into the neck in front and back. In profile the skull projects
sharply above the narrow nape. Review this against the profile before locking
the skull. Keep the head controls editable. Regional fitting has not started.

[Reference, baseline and replay comparison](Release%201/Head%20proportions%20comparison.jpg)

## Original calibration

The calibrated macro pass starts from the posed **Foot fit.blend** and uses
six head-only MPFB controls. The saved result retains the body shape keys,
rest rig, pose, placement, and all six full-body cameras. On the evaluated
control mesh, the protected vertices had zero displacement. The scoped
head and neck check found zero new crossings or flipped cage triangles.

The close-up cameras use Study 07's angles and relative scale. A common
similarity places them around the posed head, then a separate pan in each
view centers the visible outer eye corners. The cameras stay fixed during
the fit. Front and profile crown samples and eyelid landmarks drive the
close-up objective. The three-quarter portrait is a review view. The three
unarmored body views constrain crown height at the existing body scale.

| Mean close-up error | Body baseline | Head proportions |
| --- | ---: | ---: |
| Front crown | 10.8 px | 4.5 px |
| Profile crown | 25.7 px | 16.2 px |
| Front eye and nose | 7.1 px | 7.8 px |
| Profile eye and nose | 8.5 px | 8.3 px |

The back-of-skull depth control reached its +0.8 search bound. The accepted
crown is about 2.5 px below the unarmored target in each body view. The original scene remains a comparison. Ears, nose, mouth,
jaw, eyelids, eyes, tusks, and beard have yet to get their own passes.

## Reproduce

Run from the project root with Blender 5.3 and the installed MPFB 2.0.18
targets. Choose a new output folder under this study. The comparison sheet
requires Pillow and Segoe UI.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$body = 'Blender/Body-First Study 01 - Camera and Pose'
$study = 'Blender/Body-First Study 02 - Head Proportions'
$out = "$study/My macro pass"
$targets = "$env:APPDATA/Blender Foundation/Blender/5.3/extensions/blender_org/mpfb/data/targets"
& $blender --factory-startup --disable-autoexec -b "$body/Foot fit.blend" --python-exit-code 1 -P "$study/fit_head.py" -- $out $targets
& $blender --factory-startup --disable-autoexec -b --python-exit-code 1 -P "$study/render_review.py" -- $out
python "$study/make_comparison.py" $out
```

For the Release 1 replay, use the same variables and a fresh output folder.
The Blender scenes and MPFB data are local dependencies.

```powershell
$out = "$study/My Release 1 replay"
& $blender --factory-startup --disable-autoexec -b "$body/Stage 4 review/Shoulder trial.blend" --python-exit-code 1 -P "$study/fit_head.py" -- --release1 $out $targets
& $blender --factory-startup --disable-autoexec -b --python-exit-code 1 -P "$study/render_review.py" -- $out
& $blender --factory-startup --disable-autoexec -b "$out/Zoth body and head proportions.blend" --python-exit-code 1 -P "$study/render_handoff.py"
python "$study/make_comparison.py" $out
```
