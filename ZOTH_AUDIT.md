# Zoth workflow audit

See [Release 1](RELEASE_1.md#current-checkpoint) for the accepted route and
[Armor Study 01](Blender/Armor%20Study%2001/README.md) for equipment and
slice evidence. The unarmored parent is Texture Study 02 trial 2 on Study 08 C.
The entries below record decisions and open questions **at each study**.
Later studies supersede earlier instructions to review or defer work.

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
This pass covered proportions only. Studies 03–08 describe the subsequent
face, attachment and hand work.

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
