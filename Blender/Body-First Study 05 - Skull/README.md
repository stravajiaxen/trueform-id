# Body-First Study 05 — skull and nape

**Release 1 decision.** Use [Transition.blend](Transition/Transition.blend)
for eyes and tusks. This is the editable skin foundation for step 3 of
the character workflow. Keep **Vault and nape** at 1. Setting it to 0
restores Study 04 exactly. The originals, Study 07 and the profile trial
remain separate. No attachments, equipment or muscle detail were added.

[Profile comparison](Profile.jpg) · [Portraits with artwork](Portraits.jpg) ·
[Back and intermediate angles](Orbit.jpg)

## What changed

The 27 legacy crown samples could miss a point between samples and did
not cover the nape. The nape bulge fell inside the taper of the prior
head mask. The locked trial left a second bump directly below the ear.
The selected version rounds the peak in profile and removes most of the
ledge at the back of the neck. A small hollow remains behind the ear,
and the forehead still turns into the vault more abruptly than in the art.
From behind and above, the transition looks continuous into the shoulders.
The frontal likeness is stable. The three-quarter crop cuts off the apex.

Mean absolute errors in pixels use the same cameras within each column.
The vault and nape columns use dense outlines at subdivision 1. The legacy
crown uses the previous 27 samples at subdivision 2.

| Trial | Front vault | Profile vault | Nape | Legacy crown | Reversed cage triangles per state |
|---|---:|---:|---:|---:|---:|
| Regional | 6.95 | 6.30 | 10.62 | 11.01 | — |
| Contour only | 1.22 | 3.63 | 5.48 | 9.68 | 2 |
| Locked with continuity | 8.72 | 7.97 | 5.88 | 10.90 | 0 |
| **Transition with continuity** | **8.69** | **7.98** | **1.97** | **10.88** | **0** |

The point winner has an obvious spike and fails in rest and pose.
The selected skull gives up absolute alignment in both vault views.
After removing each curve's mean offset, the residual standard deviation
falls from 1.82 to 0.55 px in front and 6.83 to 4.67 px in profile.
At 25 px either side of the profile apex, the average rise drops from
5.14 to 3.47 px. In front it increases from 3.07 to 3.82 px.
Rear scalp error above the ear increases from 1.58 to 3.95 px.
Study 07 still wins the legacy crown comparison at 5.34 px. The mean
over 217 facial landmarks remains 8.07 px versus 9.15 for Study 07,
with zero movement from Study 04. Stop here for the first editable copy.

## Evidence and constraints

- The unarmored front, right and back views govern overall crown height.
  Their target is row 12 of 1024. The mean goes from about 16.8 to 17.7.
  This soft constraint allows under one pixel of additional body-view
  disagreement. No camera, pose or body scale was refitted.
- The front and profile portraits govern local curvature. The starting
  apex is about 7 px low in front and 13 px high in profile, while mean
  eyelid vertical offsets are about +1.5 and −2.2 px. A shared height
  change cannot satisfy both. Keep 65% of the mean vault residual in the
  position term. Use the central front arc to avoid the ear roots.
- The profile scalp owns rows 80–139, the nape owns 212–303. In the ear
  overlap, enforce only an outward limit. A weak interpolation between
  visible boundaries discourages a notch through the gap. It is an
  assumption about continuity, excluded from reported visible error.
  The three-quarter portrait previously informed Study 04. Use it for
  visual comparison only here. Orbit images are diagnostic renders.
- The locked mask tapers from template height 1.535 to 1.495 m. Transition
  uses 1.508 to 1.467 m posteriorly. Maximum movement under the old lock
  was 7.27 mm against an 18 mm cap. Maximum overall was 14.73 mm against
  23 mm. Measurements use model scale. No movement outside the new mask
  in either cage state. The lower neck, shoulders and throat are protected.
- Reopening the saved file verified 362 existing keys, 163 bones, nine
  cameras and exact recovery of the original rest and posed cages.
  No new cage intersections or reversed triangles in the chosen fit.
  The head and adjacent neck had zero intersections and reversals in
  rest and pose at subdivision levels 1 and 2. This review does not
  certify the hands, arms or print readiness.

## Reproduction

The [shared solver](../../tools/contour_fit.py) intersects projected edges
with scan lines, recomputes silhouette correspondences after each step,
and supports one-sided bounds, tangent, curvature, arc depth, adjacent
displacement and edge strain. It uses the existing bilateral fields.
The study supplies MPFB masks, views, sampling intervals, weights and
limits. No new structural control or hand-sculpted vertex target was needed.
The pixel spans assume the 501 × 585 portrait grid. Recheck sampling and
skin segmentation when changing reference sets.

Use the local Study 04 Regional face.blend and Blender 5.3 with autoexec
disabled. Run each Blender script in a fresh background process against
that source unless specified. Ordinary Python needs NumPy and Pillow.

1. Run inspect_mesh.py in Blender and references.py in ordinary Python.
2. Run probe.py in Blender. Run fit.py and outline.py in ordinary Python.
3. Run build.py in Blender and inspect checks.json before selecting a fit.
   Contour is a rejected diagnostic file. Never promote a failed trial.
4. Run verify.py against Transition/Transition.blend in Blender. Check
   Transition/surface.json for saved-file hashes and subdivision checks.
5. Run render.py on the original in Blender and review.py in ordinary
   Python. Regenerate cached Regional previews if the source changes.

Generated meshes, arrays, reports and review sheets are local study outputs.
The backlog records the next step.
