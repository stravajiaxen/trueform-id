# Release 1 priorities — Zoth Trueblood

**Goal.** Turn the approved artwork into a recognizable, editable 3D
foundation for Zoth's display miniature. An artist should be able to open
the model in Blender and start refining it without first repairing the
anatomy or separating the equipment.

This is step 3 of the [character workflow](PROJECT_DIRECTION.md#character-workflow).
Use the [fitting stages](PROJECT_DIRECTION.md#canonical-fitting-workflow)
to run each experiment and the [study audit](ZOTH_AUDIT.md)
to find the latest checkpoint. The numbers below give priority order.

## Current checkpoint

**Functionally complete as of 2026-12-29.** The reviewer reported that
Zoth is printing. The variant and physical outcome are still unknown.
Record print feedback separately from approval of the editable character.

| Steps | Outcome |
| --- | --- |
| 1–3. Anatomy | Selected the shoulder body and Study 05 vault and nape transition. |
| 4–6. Unarmored character | Restored eyes, tusks and beard. The reviewer approved Study 08 C and Texture Study 02 trial 2 on 2026-12-29. |
| 7. Replay | Documented the accepted route after building the first equipment prototype. |
| 8. Equipment and print | Built the default kit. Both unarmed variants passed slicing at 0.12 and 0.20 mm. Armor appearance remains open for review. |

Resume from the [packed olive scene](Blender/Texture%20Study%2002/Fitted/Zoth%20-%20Olive.blend)
for [Release 2](RELEASE_2.md). Preserve Study 07, the shoulder baseline and
the default kit. Steps 1–6 below record the original fitting criteria.

### Zoth reference priorities

Use only the front, right and back version 02 unarmored body studies for
stages 1-4. Treat shorts, sandals and hidden joints as uncertain. Use the
canonical head close-ups for stage 5. Reserve the upright armored front
(Draft 02) and right side (01) for equipment and assembled silhouette review.
Record conflicts. The prototypes use a nominal 100 mm figure height.

## Starting point

Keep the accepted shoulder body and its neutral and posed states intact.
The skull experiment started from the local Body-First Study 04 candidate
at `Blender/Body-First Study 04 - Regional Face/Regional/Regional face.blend`.
Keep the profile trial and Head Review 07 as independent comparisons.

The candidate averaged 8.07 px over 217 facial landmarks against 9.15 px
for Study 07. Its crown error was 11.01 px against 5.34 px. The peaked
vault and posterior bulge are visible in profile. Better point scores
alone cannot settle the choice.

## 1. Diagnose the skull and improve the fitting objective

Run one bounded experiment on the cranial vault, back of the skull and
nape. First check reference conflicts, camera alignment, occlusion and gaps
between samples. Keep the camera transforms fixed when ranking shapes.
Report any separate calibration trial on its own.

Compare the current fit with a continuous contour fit. Add contour direction,
curvature and surface continuity checks where the outline still looks wrong.
Inspect front, profile, back, three-quarter and additional angles between
the supplied views. The three-quarter portrait was used in regional fitting.
Record where visual judgment disagrees with the score. Only introduce a
new structural control if the existing controls cannot reach a plausible shape.

## 2. Test reference choices and the skull-to-neck transition

Record which image governs each disputed measurement. The unarmored views
can govern head-to-body scale while close-ups govern local skull shape.
Mark hidden contours as uncertain and identify which visible feature owns
each edge. Keep separate calibrations for body views and close-ups.

Compare a locked boundary with a narrow, bounded upper-neck transition
using the same evidence. Preserve shoulders, lower neck, rig and pose.
Measure drift in accepted facial features and check the mesh in rest and
pose. Save a separate candidate and record any intentional movement.

## 3. Accept the underlying anatomy

Stop anatomical fitting when the vault and nape read naturally across
views, the face retains its likeness, and the editable model passes the
geometry and preservation checks. Record the selected checkpoint and
remaining compromises. Defer individual creases and muscle detailing.

## 4. Restore eyes and tusks

Reuse the existing geometry and placement work. Check eye seating and
eyelid coupling, tusk emergence, lip clearance and tooth contact. Reopen
only the neighboring anatomy needed for contact. Keep placement editable
and document which inputs describe Zoth specifically.

## 5. Generate an editable beard

Review the existing beard recipe first. Separate facial attachment and
coverage from length, volume, silhouette, style and growth direction.
Check the result against the portraits and around the tusks. Beard edges
describe hair volume wherever the jaw is hidden. Leave strand detailing
and fabrication adjustments to later artistic work.

## 6. Approve unarmored Zoth

Review the assembled character at portrait and full-body scale in rest
and pose. Check recognizable identity, proportions, neck continuity,
attachment contacts and editability. Save the approved unarmored model
as the parent for equipment fitting.

## 7. Document the repeatable workflow

**Completed for Zoth.** This is the replay guide for Release 1. The six
[fitting stages](PROJECT_DIRECTION.md#canonical-fitting-workflow) describe
what changes in the model. Release steps track decisions and deliverables.
Study numbers identify saved experiments, including branches.

### Choose where to resume

Paths in this table are relative to the local `Blender/` directory.

| Task | Open this checkpoint | Preserve |
| --- | --- | --- |
| Revisit hand proportions | `Body-First Study 01 - Camera and Pose/Stage 4 review/Shoulder trial.blend` | Shoulder correction at 1, shared pose and body cameras |
| Rebuild the skin projection | `Body-First Study 08 - Hands/Unarmored Zoth.blend` | Candidate C, head, attachments and beard |
| Fit or replace equipment | `Texture Study 02/Fitted/Zoth - Olive.blend` | Approved unarmored parent with packed skin |
| Inspect the equipped prototype | `Armor Study 01/Default armor.blend` | Separate armor and liner, original rig and clothing mask |

For a visual review, run `python inspector/server.py` from the project
root and open [Inspector](http://127.0.0.1:8765/). Select the relevant
study. The available comparisons depend on local artifacts.

### Prepare a replay

Use Blender 5.3, MPFB 2.0.18 with its default rig and targets, and Python
3.8 with NumPy, Pillow and SciPy. Run the linked study commands from the
repository root. Use the MPFB-enabled profile for native fitting and
clothing import. Use factory startup where a study specifies it.

Git contains scripts, selected annotations, presets and review evidence.
A full replay also needs the local `References/` images, saved Blender
scenes, donor data and intermediate arrays. Study 08's
[replay driver](Blender/Body-First%20Study%2008%20-%20Hands/replay.py)
lists the inputs it copies, including archived head scenes, skull data
and beard roots. Check its Windows Blender and MPFB paths before running.
Use a separate working copy with those inputs. Several scripts replace
generated outputs, and the replay driver reuses existing input trees.
Start each changed-input comparison with fresh `run-control` and
`run-hands` directories created by the driver.

### Calibrate and fit the body

1. **Annotate the three unarmored version 02 images.** Use the original
   768 × 1024 grid with the origin at top left. Left and right labels
   follow the subject. Record x, y and uncertainty in pixels for each
   joint center and framing anchor in
   [landmarks.json](Blender/Body-First%20Study%2001%20-%20Camera%20and%20Pose/landmarks.json).
   Pick left and right outline edges on horizontal rows in the regional
   `*-observations.json` files. Downweight overlap, shorts, sandals and
   inferred joints. The knee and ankle picks were revised by eye before
   the macro fit. Reserve the equipped art for equipment review.
2. **Run [camera and pose fitting](Blender/Body-First%20Study%2001%20-%20Camera%20and%20Pose/README.md#reproduce).**
   Start with MPFB gender 1 and age, muscle, weight, proportions and height
   at 0.5. Fit three orthographic cameras from crown, neck, pelvis and floor.
   Hold them fixed for one shared skeletal pose. Use visible limb directions,
   soft symmetry for hidden depth and foot contact. Recalibrate once with
   weak ankle framing. Freeze pass 2 and refine finger rotations separately.

The table rounds the local `fit-results.json` pass 2 settings. Use the
saved camera transforms for scoring. Yaw is relative to each nominal view.

| View | Yaw offset ° | Pitch ° | Roll ° | ln(pixels per unit) | Origin x, y in px |
| --- | ---: | ---: | ---: | ---: | --- |
| Front | 0.0253 | 0.0826 | −0.0300 | 6.350033 | 382.73, 1002.02 |
| Right | −0.0432 | −0.1979 | −0.0310 | 6.350513 | 358.69, 1002.31 |
| Back | 0.0232 | −0.0848 | 0.0456 | 6.350100 | 384.08, 1002.04 |

3. **Fit [global proportions](Blender/Body-First%20Study%2001%20-%20Camera%20and%20Pose/MACRO_PASS.md).**
   Score widths and midpoints, refitting the rest rig at each evaluation.
   Alternate macro fit, bounded pose correction and macro refit. Zoth
   finished at muscle 0.778, weight 1.000, proportions 0.610 and height
   0.500. Weight reached its limit. Record profile gains and front losses.
4. **Refine regions in dependency order.** Follow the
   [body audit](ZOTH_AUDIT.md#body-first-study-01---camera-and-pose) through
   segment lengths, torso, waist, arms, legs, joint reconciliation and
   feet. The joint score predates the foot changes. Remeasure the complete
   body in all views and inspect rest, pose and three-quarter renders.
   The [shoulder review](Blender/Body-First%20Study%2001%20-%20Camera%20and%20Pose/STAGE_4_REVIEW.md)
   selected **Shoulder slope and cap** at 1 after checking 163 rows and
   finding no new body intersection pairs. Keep Foot fit as the fallback.

### Assemble the head on the accepted body

| Studies | Replay and decision |
| --- | --- |
| [02](Blender/Body-First%20Study%2002%20-%20Head%20Proportions/README.md) and [03](Blender/Body-First%20Study%2003%20-%20Full%20Head/README.md) | Apply the six saved skull values to the shoulder trial. Align close-ups using a common scale and per-view eye-corner centering. Keep body cameras fixed for head scale. Run the full-head fit and choose the profile trial for reduced rear projection. Head Review 07 stays a separate likeness benchmark. |
| [04](Blender/Body-First%20Study%2004%20-%20Regional%20Face/README.md) and [05](Blender/Body-First%20Study%2005%20-%20Skull/README.md) | Apply the regional settings. The three-quarter portrait contributed at weight 0.22 here. Inspect crown, nape and intermediate angles. Reject the contour-only trial after its normal check failed. Keep **Vault and nape** at 1 with the local upper-neck exception. Verify all 217 facial landmarks stayed fixed during that correction. |
| [06](Blender/Body-First%20Study%2006%20-%20Eyes%20and%20Tusks/README.md) and [07](Blender/Body-First%20Study%2007%20-%20Beard/README.md) | Place eyes and tusks using the attachment profile. Check eye and jaw parenting, lip contact and exposed tips. Build the beard from the saved roots and recipe. Reopen both scenes and compare protected skin in rest and pose. Preserve this first assembly for the hand comparison. |

### Replay the hand revision and color fit

The reviewer retained the beard and flagged small hands. Reopen body
stage 4 on a branch of the shoulder trial. Follow the
[Study 08 replay](Blender/Body-First%20Study%2008%20-%20Hands/README.md)
to compare original A, uniform enlargement B and regional C at fixed pose.
Hand-picked outlines cover the outer spans across disconnected fingers. The
regional fit used wrist-centered axis scales and a tapered transition.
Mean span errors across 70 rows were 17.57, 12.27 and 7.58 px respectively.
Rear fingertips still extend about 8–11 px below the illustration.

Run the control and hands branches through the head and beard stages.
Check that the control reproduces Study 07 and setting **Hands - palm
and wrist volume** from 1 to 0 restores the original surface in rest
and pose. Verify the rig, cameras,
prior controls, attachments and strand paths on both branches. The
reviewer accepted C for its fuller fingers.

Run [Texture Study 01](Blender/Texture%20Study%2001/README.md) on C to
project five views. Review the manually adjusted brow, shorts and ankle
masks. Then run [Texture Study 02](Blender/Texture%20Study%2002/README.md)
with geometry, lighting and color management fixed. Fit gains on front
portrait and body patches. Check profile, right and back separately,
then inspect the three-quarter portrait and reversed light. The reviewer
approved trial 2 on 2026-12-29. Recheck the packed atlas and unchanged
geometry when reopening the olive scene. Baked highlights can remain.

### Repeat safely on another branch

Record the parent path and hash, image versions, annotation grid,
uncertainties, camera transforms, active controls and bounds, locked
regions, manual edits and per-view residuals. Save the candidate and
comparison views separately. Record the reviewer's choice and remaining
issues alongside the solver result. After a geometry change, replay
dependent fits, regenerate projection masks and recheck equipment.

Reuse the camera and pose sequence, fixed-region measurement tools,
protected-geometry checks and color objective. Replace Zoth's landmarks,
region masks, wrist pivots, donor roots, appearance patches and equipment
choice for another character. [Release 2](RELEASE_2.md) must test transfer
with independent inputs. The current replay assumes this topology,
directory structure and archived donors.

## 8. Fit armor and equipment

[Armor Study 01](Blender/Armor%20Study%2001/README.md) fitted a CC0
MakeHuman kit with anatomy and pose fixed. Open the default armor scene
to review the liner and armor. Disable the liner mask when hiding the kit.
Compare both editable checkpoints against the approved views, especially
at the wrists, upper arms and boots. Some fingers meet the thigh guards.

The [slice checks](Blender/Armor%20Study%2001/README.md#bambu-studio-print-check)
cover separate armored and unarmored STLs. Both use the unarmed stance.
After printing, record the variant, settings, support removal around the
hands and beard, and any damage or loss of detail at the ears and tusks.
Keep fabrication changes separate from the editable parents.

[Release 2](RELEASE_2.md) takes up bespoke plates, cape, tabard, insignia,
the Misty Step greataxe and grip checks.
