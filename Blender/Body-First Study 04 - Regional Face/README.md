# Regional facial refinement

Open [Regional face.blend](Regional/Regional%20face.blend) or choose
**Zoth | Regional facial refinement** in the Inspector. This is a skin
candidate for review. The source is Study 03's profile trial. The
Release 1 body and the original Study 07 are unchanged.

[Full comparison including the starting head](Regional%20comparison.jpg)

![Reference, Study 07 and regional candidate](Review.jpg)

## Reading the comparison

Mean Euclidean distance to the same 217 reference landmarks in 501 by
585 image pixels. The overall mean weights individual points equally.
Crown and rim samples are separate. The two older studies share viewing
directions but use their own established framing. No camera was refitted.
The benchmark supplies annotations. Its fitted surface and scores do not
enter the solver. The three-quarter image was used in the selected run.

| Candidate | Front | Profile | Three-quarter | Overall |
| --- | ---: | ---: | ---: | ---: |
| Profile trial | 6.57 | 6.67 | 19.50 | 10.05 |
| Study 07 | 4.25 | 6.19 | 20.73 | 9.15 |
| TwoView | 3.42 | 4.27 | 20.14 | 8.10 |
| Regional | 4.18 | 4.57 | 18.37 | 8.07 |

The front/profile-only experiment improved both fitted views and lost
0.64 px in three-quarter. The selected model uses weights 1, 1 and 0.22.
It gives up some front precision for a stronger three-quarter result.
Discrepancies across drawings and framing limit the conclusions we can
draw about likeness. In particular, the reference includes facial hair,
eyes and tusks absent from both comparison skins.

| Region or observation | Profile trial | Study 07 | Regional |
| --- | ---: | ---: | ---: |
| Lid | 6.23 | 5.20 | 3.89 |
| Brow creases | 9.91 | 7.56 | 7.25 |
| Cheeks | 7.17 | 7.65 | 6.27 |
| Ear landmarks | 16.13 | 16.75 | 13.13 |
| Nose | 10.07 | 7.86 | 9.07 |
| Mouth | 11.32 | 9.76 | 7.74 |
| Mouth corners | 7.67 | 5.48 | 7.45 |
| Jaw | 10.31 | 8.70 | 7.94 |
| Crown, 27 samples | 11.43 | 5.34 | 11.01 |

The upper rear outline improved from 16.0 to 0.79 px at the seven
training rows above the ear. A bulge remains lower down at the nape.
Average three-quarter ear rim error on crossing rows fell from 57.64 to
49.37 px, still substantial. The ear remains partially cropped. The
three-quarter crown worsened from 17.43 to 19.04 px. The extra front
nose tip sample regressed from 1.57 to 2.49 px. The mouth seam moved
closer to the reference, although the new jaw remains more flared than
Study 07. Review those contours before accepting the skin.

## Generalization and selection

The existing 85 facial settings remain editable and untouched. Each
regional pass adds a relative shape key. Set all six keys beginning with
**Regional** to zero to recover the profile trial. The selected build uses
1 for the first five passes and 0.65 for the final reconciliation.
Report files in Regional contain the initial and final measurements,
per-pass fields, candidate steps and geometry checks.

- [Solver](../../tools/regional_fit.py) builds smooth mirrored displacement
  fields around annotated samples, estimates a robust regularized step
  and constrains projected triangle area. The solver knows no Zoth vertex
  IDs or Blender object names. Shape keys are generated for this mesh.
- [Adapter](fit.py) uses the existing MPFB transfer mask, posed projection,
  subdivided contours and rest-space symmetry. It approximates the local
  pose rotation for proposals and uses actual Blender evaluation to select
  steps. The adapter retains MPFB-specific topology, camera names and
  study paths. A second character has yet to demonstrate portability.
- [Policy](regional.json) sets the region order, widths, weights, step
  bounds and extra artwork samples. The posterior samples above the ear
  come from Study 03. Eight lower profile samples use the left warm-pixel
  boundary as a one-sided limit because the ear overlaps the skull.
  Two additional front annotations estimate the mouth seam and nasal tip
  heights using the earlier muzzle study indices. None are added to the
  217-point comparison.
- Balanced scored 7.95 but showed a peaked crown and uneven lip. Broad
  improved lip continuity. Outline reached 7.92 but two posed triangles
  reversed relative to the profile trial. Regional checks each step
  against both the Release 1 source and the profile trial. The broader
  edits still leave some crown asymmetry in profile. Earlier diagnostic
  runs are not accepted checkpoints.

## Verification and reproduction

Reopening verified all 163 rig bones, nine cameras and original key
values. Disabling the six adjustments recovered the starting cage.
Protected displacement was zero in rest and pose, with no new crossings
or reversed head/neck cage triangles against either starting mesh.
At subdivision levels one and two the scoped head and neck had zero
intersections and no reversals relative to the profile trial. These tests
cover the saved shape and stance only. Attachment and print checks remain.

Run with Blender 5.3 from the repository root. The local Study 03 scenes,
baseline archive and observation files must be present. Use a fresh run
name. The review publisher expects the selected run in Regional.

```powershell
$bl = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$r = 'Blender/Body-First Study 04 - Regional Face'
$src = 'Blender/Body-First Study 03 - Full Head/Zoth profile trial.blend'
$run = 'Replay'
& $bl --factory-startup --disable-autoexec -b $src --python-exit-code 1 -P "$r/fit.py" -- --policy regional.json $run
$model = "$r/$run/Regional face.blend"
& $bl --factory-startup --disable-autoexec -b $model --python-exit-code 1 -P "$r/check_render.py" -- --verify
& $bl --factory-startup --disable-autoexec -b $model --python-exit-code 1 -P "$r/surface_check.py"
& $bl --factory-startup --disable-autoexec -b $model --python-exit-code 1 -P "$r/check_render.py"
```

