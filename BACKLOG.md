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
