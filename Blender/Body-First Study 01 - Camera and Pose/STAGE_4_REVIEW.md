# Stage 4 review of Foot fit

**Accepted for Release 1.** The canonical body is `Stage 4 review/Shoulder trial.blend`
with Shoulder slope and cap at 1. Keep its rest and posed states intact.
SHA-256 is `0a399c231043fe67a9feac6f8a737a17294d97088802cad99d7e98ad4cbafa2f`.
Foot fit remains the fallback. The display pose needs contact work before printing.

[Shoulder trial.blend](Stage%204%20review/Shoulder%20trial.blend) contains
one added relative shape key, **Shoulder slope and cap**. Set it to 0 for
the original body or 1 for the proposed shape. The zero state reproduced
the original evaluated pose within 0.000001 Blender units.

![Front and back shoulders](Stage%204%20review/Shoulders.jpg)

## What changed

The old silhouette carries the width of the upper arm too high. At image
row 160 the body was 57.7 px too wide in front and 54.8 px too wide in
back. At 210 the excess was just 2.7 and 0.7 px. Narrowing the whole
shoulder sacrifices the lower breadth. In isolated stock tests, moving
deltoid muscle from -0.70 to +0.55 increased the front row 160 error to
67.4 px. Setting V-shape to +0.30 gave 66.2 px. Reducing shoulder
distance to -0.25 still left 52.9 px and made row 235 about 15 px narrow.

The trial lowers the outer slope and gives the cap a small outward bulge
using a smooth bilateral field on the rest skin. This is a manually tuned
corrective specific to this build. It uses a 0.031 Blender unit drop and
0.007 cap amplitude after comparing four nearby settings. The silhouette
now slopes from the neck into the arm. The transition is still smoother
and straighter than the illustrated trapezius and rounded deltoid. The
rest pose shows a stronger dip inside the cap. Check it again if the arm
is raised in the display pose.

## Evidence

Mean absolute width error in original 768 by 1024 image pixels. All 163
rows use the same camera and regional selectors. These are fitting samples,
so they do not independently measure likeness or muscle definition.

| Checkpoint | Front | Right | Back |
| --- | ---: | ---: | ---: |
| Leg fit, saved measurements | 7.86 | 5.84 | 6.93 |
| Joint body fit, saved measurements | 7.83 | 5.83 | 6.94 |
| Foot fit, remeasured | 7.49 | 5.62 | 6.68 |
| Shoulder trial, remeasured | 4.50 | 5.58 | 4.49 |

| Region | Front, before / after | Right, before / after | Back, before / after |
| --- | ---: | ---: | ---: |
| Slope rows 150, 160, 170, 185 | 48.3 / 3.1 | Different profile rows | 41.4 / 4.3 |
| Torso including neck | 21.9 / 4.7 | 5.1 / 5.1 | 19.3 / 6.5 |
| Waist and pelvis | 3.7 / 3.7 | 1.8 / 1.8 | 3.8 / 3.8 |
| Arms | 7.2 / 7.4 | 12.5 / 12.4 | 4.2 / 4.4 |
| Legs | 2.4 / 2.4 | 4.1 / 4.1 | 3.9 / 3.9 |

The back neck at 140 went from 2.6 to 13.8 px narrow. At 210 the front
cap is now 5 px wide of target. Recheck the neck against the integrated
head. At 235 front and back widths are now within 1.4 px.

[Full comparison](Stage%204%20review/Full%20body.jpg) shows front, back
and right. [Pose and rest](Stage%204%20review/Pose%20and%20rest.jpg) shows
Foot fit posed, trial posed, Foot fit rest and trial rest in that order.
Three-quarter views are visual inspections without target images.

## Remaining decisions

- **Arms and hands.** The profile upper arm lacks 15–16 px of depth while
  upper arms read wide at row 258 from front and back. The distal forearm
  and wrist are about 15–16 px shallow in profile. Fingers appear thinner
  and more separated in profile. Keep the current lengths. Review wrist
  thickness and thumb placement when fitting the axe and gauntlets.
- **Lower body.** Foot fitting reduced the front ankle taper errors from
  roughly 11 px to under 0.5 px. The profile knee and ankle joint centers
  still miss the estimates by about 16 and 13 px. Rear calf taper is up
  to 10 px full. Shorts obscure the waistband and sandals obscure the
  instep. These are weak reasons to disturb stance or leg proportions.
- **Geometry.** Blender 5.3 reopened the trial with the original active
  key values, pose quaternions, camera transforms and scales. The posed
  skin above row 110 and below row 320 had zero displacement. Subdivided
  soles stayed 0.000804 and 0.000883 Blender units above the support plane.
  The control mesh had no new reversed triangles in pose or rest.
- **Contacts.** In the existing body band (front rows 82–1007), the
  identical 188 non-adjacent intersecting triangle pairs remain in pose
  with the key off or on. Dominant rig weights locate 99 at thumb bases
  and 89 around upper arms and torso. Zero pairs in rest. Counts describe
  triangle pairs, not penetration depth. Resolve actual contacts in the
  final display pose and recheck subdivided geometry before fabrication.
- **Handoff.** [Stage 5](../Body-First%20Study%2002%20-%20Head%20Proportions/README.md)
  reapplied the previous skull values to this body. Defer individual muscle definition to Release 2.

## Reproduction

Use the Blender and MPFB setup in [README](README.md). From this folder
run Blender in background mode with Foot fit.blend and each script in
order using `--python-exit-code 1 -P`. Run `review_stage4.py` for the
baseline, `review_probe.py` for the isolated slider tests and
`review_shoulders.py` for the trial. These scripts reuse portions of the
local saved study scripts and depend on their current layout. Run
`verify_stage4.py` against the saved trial. Run `python stage4_sheet.py`
with Pillow for the comparisons. Rerunning replaces local review outputs.
See [baseline](Stage%204%20review/baseline.json),
[trial](Stage%204%20review/shoulder.json) and
[reopen checks](Stage%204%20review/verified.json).
