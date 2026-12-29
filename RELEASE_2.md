# Release 2 priorities — Reuse across characters

**Goal.** Show that the [Release 1 workflow](RELEASE_1.md) can produce an
editable foundation for another humanoid. Test what transfers through
configuration, what needs an artist and what still requires code changes.
Use Zoth as a regression case throughout.

**After the [character website](RELEASE_1_5.md).** Choose the second character early so its differences can inform the
experiments below. Run the complete pilot after testing the parts.

## First follow-up — Fit Zoth's armor from the artwork

Start from the approved unarmored parent. Keep the Release 1 kit as a
comparison and fallback. Calibrate equipped cameras for upright front
Draft 02 and right 01. Mark visible plate edges, cloth boundaries and
attachment landmarks. Treat hidden surfaces as explicit design choices.

Optimize placement, dimensions and overlap of editable armor parts against
those observations with anatomy and pose fixed. Compare silhouette and
landmark errors per view against the default kit. Check clearance and
grip separately. Review the asymmetric cape, tabard, House Trueblood
tree, rank and unit marks at print scale. Preserve editable geometry
and regenerate the print copy after approval.

## 1. Make optional physical features independent

Start with an editable bald human with standard ears and no facial hair,
eyebrows or eyelashes. A feature can reshape existing anatomy, add separate
geometry or grow from a surface. Pointed ears, tusks and beards exercise
all three cases.

| Decision | What the workflow must support |
| --- | --- |
| Character preset | Set shared proportions, plausible ranges and required or suggested features. Allow individual overrides. |
| Feature definition | Declare controls, placement, affected anatomy, dependencies, observations and validation checks. |
| Visibility | Distinguish absent, present but hidden, and unknown. A hidden tusk can still be required by the design. |
| Refinement | Enable only relevant scoring terms. Recheck neighboring anatomy after a change and preserve unrelated edits. |

Keep species names in presets. For example, an elf and an orc can use the
same pointed-ear controls with different parameter values. The orc preset
can also enable tusks. A dwarf's beard style can be used on either character.
Shared skull controls should accommodate different plausible ranges.

**Acceptance test.** Fit the base, enable pointed ears with and without
tusks, then vary beard coverage independently. Disable each feature and
verify that its geometry changes and scoring terms disappear while other
edits survive. Run these combinations without species-specific solver code.

## 2. Generalize reference handling and regional refinement

Keep separate camera calibration for each reference set. For each landmark
or contour segment, record the physical feature, governing image, supporting
views, visibility, confidence and conflicts. Allow different sources for
scale and local shape. Resolve identity-critical disagreements before fitting.

Build on the Release 1 skull experiment. Compare landmark error, silhouette
agreement, curvature, local distortion and drift in accepted regions. Test
hard locks, bounded transitions and preservation penalties at anatomical
boundaries. Record when a reviewer prefers a higher-error shape and why.
Keep geometry checks explicit so a lower score cannot excuse mesh defects.

Exercise the approach in three ways.

- **Head and body.** Repeat the body-first handoff. Fit skull, facial
  regions and enabled features in stages, then reconcile them together.
  Verify the accepted anatomy after each pass.
- **Muscle definition.** Compare trapezius slope, deltoid shape and
  muscle separation on two builds. Evaluate surface relief as well as
  silhouettes in rest and raised-arm poses.
- **Zoth variants.** Test poses and expressions. Check identity, eyelid
  closure, lips, teeth, tusks, grip and armor clearance as the rig moves.

**Acceptance test.** Apply the same measurement and validation methods
to both characters. Document where configuration sufficed, where new
observations were needed and where the solver had to change.

## 3. Run the independent character pilot

Choose an original humanoid with substantially different facial proportions,
build and feature combination. Secure permission to redistribute the design,
images, annotations, presets and example outputs, preferably under CC0 where
appropriate. Follow the [project licensing guidance](LICENSING.md).

Repeat the [canonical fitting workflow](PROJECT_DIRECTION.md#canonical-fitting-workflow)
from approved images to an editable model. Report body, head, attachments
and any equipment attempted separately. Track manual preparation and
character-specific code changes, including assumptions about landmarks,
topology, files and cameras.

**Release review.** Provide a small reproducible example with inputs,
settings, baseline, expected results and review evidence. Have another
contributor reproduce and inspect the fit. Record remaining limitations
and prioritize the resulting usability issues for Release 3. Manual
annotation is acceptable here. Automated annotation remains a later
[backlog item](BACKLOG.md#release-4--automated-reference-annotation).
