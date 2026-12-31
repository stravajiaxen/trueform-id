# Trueform ID engineering backlog

The [release roadmap](README.md#release-roadmap) owns scope, order and
acceptance criteria. Keep supporting tasks and deferred engineering here.
When work enters a release, move its criteria into that release document.

## Zoth workflow audit

See the [study history](ZOTH_AUDIT.md) and [Release 1 handoff](RELEASE_1.md#current-checkpoint).
Resume from the approved olive scene for [Release 2 equipment](RELEASE_2.md#first-follow-up--fit-zoths-armor-from-the-artwork).
Keep the default kit for comparison.

[Armor Study 02](Blender/Armor%20Study%2002/README.md) trial 3 is ready for
silhouette review. The approved olive parent is unchanged. Review the cape,
shoulder width and tabard depth before refining the coat, cuirass and collar.
The static blockout has recorded intersections and is not cleared for posing or printing.

### Can reference shading reveal muscle relief?

The [Release 2 muscle experiment](RELEASE_2.md#shape-from-shading-for-muscle-definition)
covers the lighting model and the calf comparison.

## Supporting work

### Image-only human fits

**Collins regional fitting, 2026-12-31.** The user endorsed the visual
improvement in the [latest fit](http://127.0.0.1:8766/#be62b470855a/inspect/4a544156ffb1)
and requested the shared fitter as the default for image-only runs.
The remaining refinements are deferred. This review leaves the body
checks, portrait gate and selected character unchanged. See the local
comparison at `.trueform/Collins-fit-comparison/Compare.html`.
Starting from the same images,
`ecc42874703c` ran from neutral. Three branches reused its segment checkpoint.
`4cb6270c3908` isolated rig refits, `0dc9b0698824` delayed limb girths and
added inner contours, and `4a544156ffb1` tapered the medial upper-arm control
below the axilla. The last two meshes agree exactly before the inner contour
pass. On the earlier trial even a 0.0625 increase caused two posed crossings.
The revised control reached 0.625 with zero new rest or posed crossings or
normal reversals. Sole height drift reached 3.31 mm.

| Measure | Previous automatic fit | Manual trial | Updated automatic fit |
| --- | ---: | ---: | ---: |
| Front overlap | 91.21% | 91.36% | 92.57% |
| Profile overlap | 91.41% | 91.48% | 91.22% |
| Back overlap | 86.93% | 87.32% | 88.03% |
| Upper arm width error | 10.00 | 3.55 | 2.73 |
| Forearm width error | 4.04 | 2.00 | 1.32 |
| Upper thigh width error | 6.90 | 4.22 | 3.51 |
| Lower thigh width error | 0.71 | 1.28 | 1.29 |
| Calf width error | 1.69 | 1.44 | 1.41 |
| Shoulder contour error | 4.17 | 3.92 | 2.60 |

Errors use the same dense bands in 768 × 1024 camera pixels as the manual
trial. Shorts obscure the upper thigh. Compare the shoulders in three-quarter
view, especially both cap controls at their upper limits. The front underarm
opening remains 46 px high. Check the neck estimate, frontal head scale and
both ankle landmarks before locking the body. A manual profile canal point
at (562, 644) on the 1254-pixel portrait yielded a separate ear preview
with 54.4 → 22.0 px error. Recheck framing, neck, contacts and projected
color after the body is accepted. The portrait preview remains unapplied.

**Reference pose experiment.** The paired synthetic tests in
`.trueform/Collins-pose-test/final/` used the manual trial as ground truth.
After resetting local controls, rest mesh RMS error was 0.727 mm relaxed
and 0.748 mm with 25° additional arm abduction. Oblique rest overlap was
99.23% and 99.22%. Both locked after one broad cycle and completed three
fine cycles. Rechecking the fold taper produced identical geometry on
both. Retain relaxed views and consider supplemental A-pose artwork for
occlusions. This experiment used known cameras and joints on one topology.
See [probe and replay instructions](studio/README.md#measuring-control-responses-and-pose-sensitivity).

**Collins control audit, 2026-12-31.** The local manual branch in
`.trueform/Collins-limb-review/Review/` reopens regional anatomy from
`3f9c10b1a5c0/Silhouette fit.blend` with pose and cameras fixed. Open
`Compare.html` alongside `measurements.json`. The editable muscle trial
is for review only. No change to the website candidate or the shared fitter.

At +0.30, the current upper-arm horizontal scale moved hand vertices by
21.6 mm. Probe vertical scale and upper-arm circumference as width controls
instead. Fit visible inner and outer edges densely and check the underarm
gap separately. The manual combination reduced mean absolute frontal width
errors on the 768 × 1024 grid from 10.00 to 3.55 px above the elbow, 4.04
to 2.00 on the forearms and 6.90 to 4.22 on the shorts-covered upper thighs.
Lower thigh error rose from 0.71 to 1.28 px. The shoulder contour improved
but slope error rose from 2.90° to 5.13°. Review clavicle height and cap
shape together. Rest and pose passed crossing and normal checks and sole
heights held. Resolve front head scale, estimated neck and both ankles
before full refinement. Check ear landmarks and translation controls at
portrait fitting, then recheck the neck, attachments and texture projection.

**Front-outline and rear-color trial.** New neutral-start candidates use the
front silhouette for frontal anatomy and the profile for depth. Rear artwork
is smoothly registered to the mirrored front for texture projection. Both
remain broad-body review candidates. Compare the editable finger posture,
the trapezius slope and the upper-arm and calf volumes in the inspector.

| Candidate | Front body IoU, previous → trial | Front shoulder slope error, before → after local correction | Rear color mask IoU, before → after warp |
| --- | ---: | ---: | ---: |
| [Mercer](http://127.0.0.1:8766/#400e79c4d4aa/inspect/3aaac416a64c) | 86.30% → 89.00% | 17.6° → 5.2° | 91.29% → 97.43% |
| [Collins](http://127.0.0.1:8766/#be62b470855a/inspect/3f9c10b1a5c0) | 89.35% → 91.21% | 18.0° → 2.9° | 91.51% → 97.49% |

Across sampled frontal rows, mean absolute leg-width error fell from 4.05 to
3.64 source pixels on Mercer and 4.73 to 3.38 on Collins. Mean arm-width error
remained 4.86 px on Mercer and fell from 10.13 to 7.60 px on Collins. The
arms still tend narrow. These measures describe outlines; inspect the shaded
surface for muscle relief. Both runs used 45% of the previous relaxed-hand
flexion and retained the earlier checkpoints.

**Broad-body review, 2026-12-30.** The image-only workflow now starts with
relaxed digits, weights front/back/profile silhouettes 25/25/50 and checks
structural alignment before refining local contours. Both neutral-start
candidates stopped for broad-body review. Earlier checkpoints retain their
review decisions. See the [fitting sequence](BODY_FITTING_PLAN.md).

| Candidate | Weighted body overlap, earlier shoulder fit → new broad fit | Mean overlap in visible hand crops | Absolute frontal head-axis error |
| --- | ---: | ---: | ---: |
| [Mercer](http://127.0.0.1:8766/#400e79c4d4aa/inspect/43dcddc1065d) | 87.06% → 87.32% | 71.60% → 80.92% | 6.45° → 1.48° |
| [Collins](http://127.0.0.1:8766/#be62b470855a/inspect/f4e33b1d1038) | 89.34% → 89.14% | 77.54% → 86.05% | 3.34° → 1.91° |

Both columns of each comparison use identical target masks. The hand measure
averages observable wrist-to-finger crops; it includes the wrist and any
overlapping body contour. The head-axis comparison uses the upper cranial
outline at a common reference neck row. It measures projected outline tilt.
The front and mirrored rear references themselves overlap by 90.67% for
Mercer and 90.95% for Collins.

Review ankle alignment and bilateral sole contact on both characters, profile
head alignment on Mercer and frontal/rear head proportions on Collins. Mercer
stopped after four cycles. Collins restored the first cycle after the second
failed the contact check. Both report zero new cage crossings and normal
reversals in rest and pose. Fine anatomy and portrait likeness are deferred
on these candidates. An exact-projection Blender fixture exercised broad lock,
fine convergence, shoulder verification and portrait reprojection separately.

The local studio imported nine images apiece for Collins and Mercer.
Each run started from the neutral rig with zero supplied marks and exported
an editable unarmored model and viewer mesh. Collins used front and profile
face detections. Mercer's profile used the silhouette and an estimated nose
tip. The first Mercer run reverted the entire head adjustment during geometry
verification. The revised automatic search checks improving moves individually.

The final head objectives were 36.54 → 23.39 for Collins and 61.30 → 15.62
for Mercer within their respective runs. Both reported zero new cage crossings,
normal reversals and protected body vertex movement. Review likeness and eye
seating on the two candidates, then compare manual corrections and time saved.
The rear headshots and armored views are available for review.

**Full-silhouette and projected-color candidates.** The follow-up pass reopened
body widths and depths after segment fitting, holding the pose and cameras
fixed. It refit the head in locked portrait cameras and rebuilt the color atlas
on the resulting mesh. Mean body mask overlap increased from 82.6% to 84.1%
for Collins and 79.7% to 80.6% for Mercer. Mean portrait overlap reached
94.0% and 93.8%, respectively. Both head passes preserved protected body
vertices and reported zero new crossings or reversed normals. The front facial
point RMS for Collins fell from 39.5 px in the outline-only shape pass to
30.8 px with landmarks included. These points also contributed to camera setup.

About 81% of occupied UV texels had direct image coverage on each character.
Inspect the fitted body in profile, texture seams at the neck and ears, eye
seating, and the shorts boundary before selecting a model. The site exposes
the before/after mask overlays, a clay view and the packed texture.

**Shared pose and regional anatomy candidates.** Two fresh image-only runs
reopened pose and local proportions in the calibrated body cameras. The
width-only stage reproduced the preceding candidates' body scores. Mean mask
overlap across front, profile and back progressed as follows.

| Candidate | Widths and depths | Shared pose | Regional anatomy | Pose recheck |
| --- | ---: | ---: | ---: | ---: |
| [Collins](http://127.0.0.1:8766/#be62b470855a/inspect/d8ad502fbdca) | 84.07% | 88.36% | 89.00% | 89.11% |
| [Mercer](http://127.0.0.1:8766/#400e79c4d4aa/inspect/43f3622befc5) | 80.64% | 85.18% | 86.31% | 86.94% |

Profile overlap rose from 76.95% to 89.71% for Collins and from 73.87% to
87.66% for Mercer. Below the knee in profile, overlap rose from 61.5% to
79.6% and from 63.1% to 84.3%, respectively. The anatomy stage searched
nine muscle/volume controls and revisited twelve width/depth controls. These
measurements assess visible outlines. Interior muscle relief needs its own
observations. Each candidate had zero new rest or posed cage crossings and
zero reversed normals relative to the width stage. Sole height changed by up
to 3.47 mm for Collins and 0.14 mm for Mercer.

The downstream head pass preserved protected body vertices. The mean
portrait overlaps fell from 93.95% to 91.59% for Collins and from 93.84% to
90.69% for Mercer. Both textures were rebuilt, with direct UV coverage of
81.1% and 80.8%. Both runs are pending visual review. Use **Fit inspector**
to compare the leg posture and ground shadows, then review portrait framing,
facial likeness and texture registration before selecting a candidate.

**Release 1.5 shoulder contour review.** Fresh image-only candidates reopened
the regional body stage, including pelvis tone alongside the other nine native
muscle and volume controls. After the pose recheck, three editable rest-space
controls fit the inner trapezius slope and outer deltoid cap. A smooth mask
protects the underarm fold. Cameras and pose stay fixed for this comparison.

| Candidate | Slope error, front | Slope error, back | Contour error, front | Contour error, back |
| --- | ---: | ---: | ---: | ---: |
| [Mercer](http://127.0.0.1:8766/#400e79c4d4aa/inspect/0d91f4b607f8) | 19.1° → 6.5° | 19.5° → 7.2° | 5.0 → 4.7 px | 5.1 → 4.4 px |
| [Collins](http://127.0.0.1:8766/#be62b470855a/inspect/82d40d0e60dc) | 17.4° → 2.6° | 17.8° → 2.9° | 8.8 → 4.6 px | 7.8 → 4.5 px |

Compare **Pose recheck** with **Trapezius and deltoid contour**, or open the
[shoulder comparison sheet](studio/evidence/shoulder-fit-mercer-collins.jpg).
The errors measure the outlines used for fitting. Mercer uses ridge drop,
inner rise and cap strengths of 0.625, 0.750 and 0.750. Collins uses 0.750,
0 and 0.875. Whole-body overlap in Mercer dropped by 0.12 percentage points
in front and 0.18 in back, and rose by 0.25 in profile. Each candidate had
zero new rest or posed cage crossings and zero normal reversals. Both remain
candidates for visual review, including the residual slope on Mercer, the
neck-to-clavicle transition and the pronounced cap in the rest three-quarter
view. The downstream head fits moved protected body vertices by zero.
Reopening both packed Blender files reproduced the inspected shoulder
displacements within 0.000001 m. Both front and back comparison layers and
measurements were verified in the live fit inspector.

### Release 1.5 local replay

**Prepared replay verified on 2026-12-29.** A fresh website ZIP import
ran from the neutral MPFB rig through the foot fit and applied the saved
refinement pack. Neither character name nor the approved scene selects
the result. The approved olive file served as the source when authoring
the pack and as an independent comparison after the run. The uploader
received no Blender scene. The [comparison](studio/compare_recipe.py)
found zero measured difference in controls, rest and posed rig and mesh
coordinates, attachments, and all 86,808 strand paths and radii. Decoded
texture pixels and the exported viewer buffer matched exactly. Two
close-up camera matrices differed by at most 1.35e-7. The original
equipment parent remains approved. No candidate was promoted.

For another character, test the landmark-based features without a saved
pack. Review eye seating, tusk and lip contact, ear contours, beard
coverage and any baked skin shading before accepting. The prepared
route preserves artistic decisions. It does not infer them from scratch.

**Earlier reduced-landmark experiments**

The [studio](studio/README.md) ran an isolated replay from the neutral
rig through the prepared body observations and a two-view head fit.
The second candidate reuses the replay's Foot fit, adds facial controls
and samples skin color. The head objective went from 54.39 to 31.61
with no new cage crossings or normal reversals and no measured movement
outside the head mask. These are candidate checks only. Neither run
changes the approved olive parent or any equipment review decision.
Keep Head Review 07 separate. Before promoting a new base, recheck body
and neck in rest and pose, facial likeness, attachments, texture and
equipment. Test the basic annotations on an independent character next.

### Other work

| Item | Priority | Acceptance criterion |
| --- | --- | --- |
| Dependency setup and publishing review | Before publishing | Verify reproducible installation of Blender/MPFB and external assets, review staged files for unintended artifacts, and publish the consolidation and licensing changes. The source and asset licensing decisions are recorded in [LICENSING.md](LICENSING.md). |
| Head-only print trial | When ready to print | Export a separate print variant. Document scale, slicer checks, fragile features and geometry concessions. Compare physical likeness. Preserve accepted anatomy. |

## Deferred platform work

| Item | Trigger / acceptance criterion |
| --- | --- |
| Full logical parameter abstraction across model families | A second model family needs non-shape-key controls. Add adapters for transforms, linked objects, rig controls and constraints, preserving an intentional distinction between logical parameters and numerical response columns. |
| General-purpose observation evaluators | A second character exposes new measurement methods. Separate camera/projection, visibility, measurement and uncertainty; support relative vectors, landmarks, silhouettes, masks and explicit validation observations. |
| Generalize MakeOrc target pack | Independent demand beyond Zoth. Generate neutral-topology targets and test combinations, limits, symmetry, continuity and eye/ear attachments on representative shapes. Document compatibility and licensing. |
| Migrate historical fitters | A historical fitter must be actively maintained or rerun. Use an adapter and test against archived scores; don't replace historical manifests or recreate missing evidence. |
| Rich parameter trajectory visualization | A study requires debugging convergence or bounds. Show accepted vs rejected points, logical parameter groups, source-specific objective and geometric feasibility; distinguish predicted from measured scores. |
| Cross-study comparison dashboard | Several experiments have truly comparable evidence. Match cameras, reference hashes, units, targets and objective identity before ranking; offer Pareto/regression views and explicit holdouts. |
| Comprehensive printability framework | Physical-print workflow demands it. Separate anatomical from fabrication constraints; evaluate watertightness, normal consistency, intersections, wall thickness, fragile features, clearance, support and slicer evidence. |
| Generalize rig adaptation and expression transfer | The Release 2 studies demonstrate a need to reuse rig or expression controls across characters. Verify joint/pivot adaptation, lid closure, mouth movement, lip/tusk/teeth contacts, and mesh behavior across stances and shapes. |
| Models beyond humanoid characters | Adopt a distinct anatomy adapter and reference/visibility conventions; demonstrate second-family geometry and validation before promising general inverse design. |
| Calibration and uncertainty | Reference inconsistencies dominate. Separate camera calibration from anatomy, support visibility/confidence and multiple plausible outputs, and evaluate held-out evidence without calling previously used views unseen. |
| Independent Trueform interoperability experiment | Author interest and compatible terms. Compare the same camera/mask/candidate inputs; propose a small exchange adapter only after demonstrating value. No partnership is assumed. |
| Public contributor and CI workflow | More contributors or reproducible examples. Add setup matrices, fixture runs, automated checks, contribution guidelines and a lightweight issue/project board as appropriate. |

## Completed engineering work

- Repository inventory and rights review; software GPL-3.0-or-later,
  reusable neutral-base anatomy targets CC0-1.0, and Zoth-specific technical
  demonstration permission. The upstream notices and illustration provenance
  are documented separately from the software license.
- Shared logical shape-key binding validation and reversible read/apply interface;
  orbital response-column mapping preserves the existing solver's search space.
- Shared scalar and point observation residuals, contour representation and
  region/view loss reducer for the anatomy solver.
- Explicit objective-comparison source in Recorder; predicted and evaluated
  objectives are never silently ranked against each other.
- Study 07 weights and crown evidence exposed as configuration.
- Inspector contour overlays and launcher protocol check.
- Archived-evidence replay plus optional local Blender geometry verification.

These are first adapters, not claims of universal solver, model or observation
support. See [verification instructions](inspector/OPTIMIZATION_WORKFLOW.md).
