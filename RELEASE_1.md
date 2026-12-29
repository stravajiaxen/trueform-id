# Release 1 priorities — Zoth Trueblood

**Goal.** Turn the approved artwork into a recognizable, editable 3D
foundation for Zoth's display miniature. An artist should be able to open
the model in Blender and start refining it without first repairing the
anatomy or separating the equipment.

This is step 3 of the [character workflow](BACKLOG.md#character-workflow).
Use the [fitting stages](PROJECT_DIRECTION.md#canonical-fitting-workflow)
to run each experiment and the [study audit](BACKLOG.md#zoth-workflow-audit)
to find the latest checkpoint. The numbers below give priority order.

## Current checkpoint

Steps 1–5 are complete for the display pose. Review the
[assembled Study 07 candidate](Blender/Body-First%20Study%2007%20-%20Beard/README.md)
at [step 6](#6-approve-unarmored-zoth) before starting equipment.
The starting point below records the inputs to the skull experiment.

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

Record the route from images to the accepted model, including annotations,
camera settings, controls, manual interventions, dependencies and review
decisions. Identify reusable operations and remaining character assumptions.
Preserve historical study paths. Carry demonstrated needs into
[Release 2](RELEASE_2.md).

## 8. Fit armor and equipment

Use equipped artwork for the assembled silhouette. Keep plates, cape,
tabard, Misty Step greataxe, House Trueblood heraldry and rank insignia
independently editable. Record asset sources and licenses. Check the grip,
gauntlets, thumb bases, upper arms and armor clearances in the display pose.
Keep print-specific changes in a separate version.

**Release review.** Demonstrate both editable checkpoints, unarmored and
equipped. Show the character against the approved views, disclose unresolved
contacts and artistic choices, and explain how to resume from either state.
