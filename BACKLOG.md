# Trueform ID engineering backlog

This is the working backlog for the architecture described in
[PROJECT_DIRECTION.md](PROJECT_DIRECTION.md). It is not a release promise.
Zoth is the first use case; we prioritize demonstrated needs rather than
building general abstractions speculatively.

## Character workflow

1. Create a 2D concept that establishes the character's identity, role and equipment.
2. Iterate on the artwork until the defining features feel right.
3. Use the approved references to generate an editable 3D starting point. Automate as much of the fit as practical and record where an artist intervened.
4. Refine the result in Blender. Test whether additional tools make specific edits easier.

Release 1 tackles step 3 for Zoth. Release 2 tests how much of that process
transfers to another character. Release 3 explores how people enter the
workflow and refine the result.

## Release 1 — Zoth's full model

See [Release 1 priorities](RELEASE_1.md) for the sequence and stopping criteria.

Build an editable, modular full-body model for the display piece. Follow the
[canonical fitting workflow](PROJECT_DIRECTION.md#canonical-fitting-workflow).
Keep the original Head Review 07 intact as a separate likeness benchmark.

| Epic | Acceptance criterion |
| --- | --- |
| 1A. Body and build | Approve one editable unarmored body in rest and shared pose. Record proportions, calibrated cameras, evidence across all three views, three-quarter inspection and remaining compromises. |
| 1B. Head and likeness | Fit the face on the approved body. Review close-ups, overall head scale, neck continuity and attachments. Verify body preservation before accepting the integrated character. |
| 2. Armor | Equip a licensed default kit on the approved rig. Review fit and a separate solid print prototype. Image matching is deferred to Release 2. |
| 3. Misty Step Greataxe | Adapt an existing double-bladed axe to match the reference silhouette. Keep the head and haft editable, and check the grip, gauntlet clearance, and attachment in the display pose. |
| 4. Print prototype | Check exported dimensions, manifold geometry, support needs and fragile details at the selected scale. |

### Zoth reference priorities

Use only the front, right and back version 02 unarmored body studies for
stages 1-4. Treat shorts, sandals and hidden joints as uncertain. Use the
canonical head close-ups for stage 5. Reserve the upright armored front
(Draft 02) and right side (01) for equipment and assembled silhouette review.
Record conflicts and choose physical display scale separately.

## Zoth workflow audit

**Current handoff** is [Armor Study 01](Blender/Armor%20Study%2001/README.md).
On 2026-12-29 the reviewer approved Study 08 C (fuller fingers) and
Texture Study 02 trial 2 (coloration). Step 6 passed. Use the packed
olive scene as the unarmored equipment parent. [Release 1 Step 7](RELEASE_1.md#7-document-the-repeatable-workflow)
now documents the replay, including the Step 8 prototype built ahead of
the write-up. Armor and printing await review.
The [Stage 4 shoulder trial](Blender/Body-First%20Study%2001%20-%20Camera%20and%20Pose/STAGE_4_REVIEW.md)
is the accepted Release 1 body with Shoulder slope and cap set to 1.
Preserve that scene and the starting skull. Study 05 remains the skin-only baseline.
The Blender review remeasured Foot fit and the separate shoulder candidate
across 163 rows. Mean absolute width errors improved from 7.49 / 5.62 / 6.68
to 4.50 / 5.58 / 4.49 px. No new body intersection pairs appeared. Keep
the original foot scene and skull experiment intact for comparison.

Earlier stage entries summarize saved records. Errors are in the respective
study image pixels, with triples in front / right / back order.

### Body-First Study 01 - Camera and Pose

Evidence lives under `Blender/Body-First Study 01 - Camera and Pose/`.

| Stage and evidence | What ran | Remaining checks |
| --- | --- | --- |
| 1. Cameras, `README.md` and `fit-results.json` | Neutral MPFB base, three orthographic views, central anchors, no limb angle constraints. Second pass after posing used weak ankle framing. | Near-nominal angles reflect the priors. Keep them fixed unless a separate calibration test justifies a change. |
| 2. Pose, same notes and `hand-fit-results.json` | One rig across views. Mean landmark distances fell from 63.5 / 53.7 / 65.0 to 14.1 / 13.9 / 16.9 after pose and recalibration. Separate finger articulation followed. | Far-side depth relies on symmetry. Review finger separation and distinguish hand pose from hand proportions. |
| 3. Build, `MACRO_PASS.md` | Two macro fits around a pose correction. Mean absolute width errors fell from 19.0 / 30.7 / 16.8 to 9.9 / 17.1 / 10.1. | Weight reached 1.0. The second pass improved profile width while giving up some front accuracy. |
| 4A. Lengths, `SEGMENT_FIT.md` | Segment fit and pose recheck reduced mean joint errors to 6.3 / 10.4 / 7.1. | Thigh length nearly reached its lower bound. Recheck inferred knee and ankle picks, especially the roughly 15 px profile knee offset. |
| 4B-C. Trunk, `TORSO_FIT.md`, `WAIST_FIT.md` | Profile chest and pelvic widths improved. | At the torso pass the upper shoulder slope was 58 / 55 px too wide in front / back. Recheck this and the narrow waistband on the latest model. |
| 4D-E. Limbs, `ARM_FIT.md`, `LEG_FIT.md` | Sampled widths improved in all views. Forearm and calf muscle reached 1.0. | Inspect wrist taper, upper-arm depth, lower calf transition and ankle shape after the foot changes. |
| 4. Reconciliation, `JOINT_FIT.md` | Bounded search over 34 controls and 163 rows changed four controls. Objective fell from 88.946 to 88.857. Back width error rose from 6.932 to 6.944. | This ran **before** feet. The scoped test found 188 existing intersection pairs and zero new ones. Inspect relevant contacts before approval. |
| 4. Feet, `FOOT_FIT.md` | Horizontal error fell from 12.87 / 17.48 / 10.80 to 6.42 / 9.69 / 3.09. Sole support was retained. | Width and depth reached 1.0. Sandals obscure the instep. See the Stage 4 review for the post-foot comparison and hand limitations. |

**Provenance checks.** The neutral scene and three unarmored images match
the recorded SHA-256 values. Each recorded input hash from segment through
foot matches its preceding scene. Camera matrices and scales match across
macro, segment, torso, waist, arm, leg, joint and foot records. Hand and
macro result files lack equivalent input-scene hashes. Record these on
future runs and retain the historical files.

### Body-First Study 02 - Head Proportions

The Release 1 replay applied all six values from Calibrated Macro Pass
to the accepted shoulder body. Close-up measurements and cameras matched
the earlier pass exactly. The recorded protected body displacement was zero with no
new scoped cage crossings or normal reversals. Front/profile crown errors
fell from 10.8 / 25.7 to 4.5 / 16.2 px, while eye and nose errors rose
from 7.1 / 8.5 to 7.8 / 8.3 px. Skull depth at the back reached its bound.
Regional likeness, attachments and final head reconciliation remain open.
Stage 6 equipment is deferred.

### Body-First Study 03 - Full Head

Reused all 85 facial controls and the orthogonal solver, then adapted Study 07
anatomy refinement. The profile trial reduces rear projection at a cost to the
front crown. Both candidates average 10.05 px over 217 landmarks against
9.15 px for Study 07. Neither includes attachments. The approved body is unchanged.

### Body-First Study 04 - Regional Face

The profile trial is the chosen starting point. Six editable adjustments
reduced mean error over the same 217 landmarks from 10.05 to 8.07 px.
Study 07 averaged 9.15 px. The selected run used the three-quarter image
at 0.22 weight. Its crown and ear contour still merit separate review.
The candidate is `Regional/Regional face.blend`. It retains the accepted
body and has no eyes, tusks or beard attached yet.

### Body-First Study 05 - Skull

Use `Blender/Body-First Study 05 - Skull/Transition/Transition.blend` as the
Release 1 skin foundation. The reversible Vault and nape key rounds the
profile and reduces visible nape error from 10.62 to 1.97 px. All 217
facial landmarks are unchanged. Keep the upper posterior neck exception
local to this key. The contour-only run failed geometry checks.

### Body-First Study 06 - Eyes and Tusks

The attachment baseline is `Blender/Body-First Study 06 - Eyes and Tusks/Eyes and tusks.blend`.
Study 07 eyes and tusks follow the eye and jaw bones. The Study 05 skin
is unchanged in rest and pose. Preserve the mouth-corner contact and
exposed tusk clearance during beard fitting. Inspect the far tusk in
profile and both tips in three-quarter view. Motion remains untested.

### Body-First Study 07 - Beard

Review `Blender/Body-First Study 07 - Beard/Unarmored Zoth.blend` in
[Inspector](http://127.0.0.1:8765/?study=Body-First%20Study%2007%20-%20Beard&view=3d).
The beard has 86,808 editable strands. Study 06 meshes remain unchanged
in rest and pose. Retain the independent Head Review 07 likeness benchmark.

### Body-First Study 08 - Hands

The reviewer retained the beard for now and flagged small hands. Stage 4
reopened on a separate branch of the accepted shoulder body. The [replayed assembly](Blender/Body-First%20Study%2008%20-%20Hands/README.md)
is approved with candidate C. Hand span error across 70 rows fell from 17.57 to 12.27 px with uniform
enlargement and 7.58 px with regional fitting. The reviewer accepted the regional fit. All three earlier body view means improved. Existing posed
contacts remain. Replaying the original and revised bodies preserved the
rig, cameras, facial fit, eyes, tusks and beard. The revised assembly
returns to Study 07 geometry with the hands key off. Keep Study 07 and
the accepted shoulder baseline for comparison.

### Texture Study 01

[Five-view color test](Blender/Texture%20Study%2001/README.md) branches from
the Study 08 assembly. Geometry and camera checks passed. Review the neck,
temples, shoulder highlights and hands under changed lighting. This appearance
experiment leaves step 6 and the fitting checkpoints unchanged.

### Texture Study 02

[Inverse skin color fit](Blender/Texture%20Study%2002/README.md) uses
Study 01's projection and the same lighting. The solver selected trial 2
on front patches. The reviewer accepted the palette for Zoth. Check a second character before
claiming transfer.

### Next work in order

1. Review the equipped copy and its separate unarmed STL in a slicer.
   Check the base, supports, fingers, ears and tusks. Physical printing is unverified.
2. Track thumb-base and upper-arm contacts for the display pose and
   Misty Step grip. Recheck clearance after adding the axe.
3. Start Release 2 with bespoke armor from the equipped images.

For reuse, compare the existing `fit_fixed_region.py` arm and leg passes
before writing another solver. Record what varies by character or region
and where the shared experiment protocol lacks evidence. Leave the current
study layout intact.

## Release 2 — Zoth variants and a second character

See [Release 2 priorities](RELEASE_2.md) for feature composition,
refinement experiments and the independent character pilot.

| Epic | Acceptance criterion |
| --- | --- |
| 0. Bespoke armor and heraldry | Optimize editable plates and cloth against front and right artwork. Compare with the Release 1 kit and review the tree, rank and unit marks at print scale. |
| 1. Zoth poses and expressions | Try new poses and expressions using the Release 1 model. Check that Zoth remains recognizable and review armor clearance, axe grip, and contact between the lips, teeth, and tusks where relevant. |
| 2. Second character pilot | Run the workflow on an independent original character with substantially different facial proportions. Identify which steps work through configuration and which still require code changes or manual preparation. Provide a small reproducible example with baseline and expected results. Clear and license the character design, references, presets, annotations, and example outputs for broad reuse, preferably under CC0-1.0 where rights permit. |

For the second character, repeat the path from approved artwork to an
editable 3D baseline. Include a different body build and report separately
what transferred for the head, body and any equipment attempted.

### Optional physical features and refinement

Start with an editable bald human with standard ears and no facial hair,
eyebrows or eyelashes. Enable features independently. A feature may reshape
existing anatomy (pointed ears), add geometry (tusks) or grow from a
surface (beard, brows, lashes). Reuse a feature across characters.

- **Character presets.** A preset can require or suggest features and
  supply starting values and plausible ranges for shared controls such as
  skull proportions. Allow character overrides. Keep species names out of
  the solver. Distinguish a feature required for a character from one
  that happens to be visible in a given image.
- **Fitting and review.** Each enabled feature declares its controls,
  observations, affected anatomy, dependencies and validation checks.
  Assign visible edges to their physical source. A beard edge constrains
  beard volume. A hidden jaw remains uncertain. Skip disabled features
  and their scoring terms. Recheck adjacent anatomy when features change.
- **Acceptance test.** Fit the base without extras, reuse the same pointed
  ear controls with and without tusks, and vary beard coverage independently
  of both. Verify that disabling a feature removes its effects and scores,
  preserves unrelated edits and leaves an editable model. Demonstrate the
  combinations through configuration without a species-specific solver.

### Regional muscle definition

Develop and validate controls for trapezius slope, rounded deltoid caps and
muscle separation on Zoth and a second build. Measure internal landmarks
and surface relief alongside silhouettes. Test rest and raised-arm poses,
joint clearance and preservation of accepted proportions. The Stage 4
corrective is a character-specific example.

### Reference consistency and staged head fitting

- **Check the reference set before fitting.** Retain separate camera calibration for body views and close-ups. For each landmark or contour segment, record what it represents, the governing reference, supporting views, visibility, uncertainty and conflicting evidence. Allow different sources for scale and local shape. Resolve identity-critical conflicts before optimizing.
- **Test transitions and visual agreement.** Compare a locked boundary with a bounded transition at the skull and neck using the same cameras and reference choices. Check silhouette continuity, local distortion and drift in previously accepted anatomy alongside landmark error. Record cases where the preferred shape scores worse and why.
- **Test a staged head fit.** Calibrate the head comparison cameras on stable landmarks. Fit the overall skull shape, then the ears, nose, eyes and eyelids, mouth and jaw, and facial hair. Open the relevant parameter group for each pass and record effects on regions already fitted. Finish with a bounded joint refinement over selected head parameters to reconcile their interactions. Review the result against the canonical close-ups and save an accepted head with cameras, parameters and per-region evidence.
- **Test the body-to-head handoff.** Repeat stages 1-4 with the second character's unarmored views. Verify that stage 5 preserves the accepted body and record any character-specific code changes or manual intervention.

## Release 3 — Workflow accessibility and Inspector

| Epic | Acceptance criterion |
| --- | --- |
| 1. Workflow accessibility | Use the Release 2 pilot to identify and address setup and onboarding friction. Verify that a new user can install the dependencies, run the example, and review its output using the documented workflow. |
| 2. Inspector expansion | Explore the Inspector as a possible entry point for the workflow. Prototype starting or opening a study, selecting its inputs, and reaching the existing review views. Use that prototype to decide how much of the workflow the Inspector should own. |
| 3. AI and programmatic access | Prototype an AI skill that lets a Blender artist use individual fitting and review tools alongside manual sculpting. Test a request to refit one region while preserving a sculpt elsewhere. Verify the artist can inspect and undo the changes. Decide whether existing scripts suffice or a small SDK would help. |

### Product experiments

- **User acceptance.** Invite creators who already use AI artwork to bring a character they know. Observe whether they can get a recognizable 3D starting point, what they correct and whether they choose to keep editing it. Record preparation effort and reasons for abandoning the result.
- **One-image entry.** Compare a supplied reference set with a single three-quarter image of the same character. Try reusable prompts to generate head close-ups, unarmored views and equipped turnarounds. Track invented or lost identity details against the creator's intent. Keep generated views distinguishable from supplied evidence and offer optional review, replacement or regeneration before fitting.
- **Refinement in Blender.** Compare a specific edit in Blender alone with an assisted workflow, such as widening the shoulders while preserving the face and chest. Try regional fitting, locks and multi-view feedback. Compare time, effort and unintended changes before deciding whether the feature belongs in Blender, the Inspector or neither.

## Release 4 — Automated reference annotation

Test whether computer vision can replace most manual annotation while
preserving the quality of the editable 3D fit.

| Epic | Acceptance criterion |
| --- | --- |
| 1. Detect landmarks and silhouettes | Detect facial and body landmarks and segment the character in each reference view. Map visible points and contours to the observations used by the existing fitter. Flag uncertain or unsupported features such as tusks and pointed ear tips for correction. |
| 2. Validate the fit across views | Apply the Release 2 consistency checks. On Zoth and the second character, compare automated and manual annotations using the same fitting setup. Report fit quality by region and view, corrections needed and preparation time saved. |

## Supporting work

| Item | Priority | Acceptance criterion |
| --- | --- | --- |
| Dependency setup and publishing review | Next | Verify reproducible installation of Blender/MPFB and external assets, review staged files for unintended artifacts, and publish the consolidation and licensing changes. The source and asset licensing decisions are recorded in [LICENSING.md](LICENSING.md). |
| Head-only print trial | When ready to print | Export a separate print variant; document scale, slicer checks, fragile features and geometry concessions; compare physical likeness. Preserve accepted anatomy. |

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

## Consolidation completed in this pass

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
