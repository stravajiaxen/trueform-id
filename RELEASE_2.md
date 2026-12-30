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

### Equip the Misty Step greataxe

Keep the unarmed Release 1 prototype intact. Fit an editable axe head
and haft to the double-bladed silhouette and record the donor license.
Fit the grip with the gauntlet in place. Inspect thumb bases, fingers,
wrists, upper arms and armor in the display pose. Recheck the attachment
and print strength on a separate armed export. Use these pose tests to
inform [artist-controlled posing in Release 3](RELEASE_3.md).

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
  Verify the accepted anatomy after each pass. Calibrate close-ups on
  stable landmarks. Fit ears, nose, eyes and lids, mouth and jaw, then
  facial hair with only the relevant controls active. Finish with a
  bounded joint refinement and save cameras, settings and regional evidence.
- **Muscle definition.** Compare trapezius slope, deltoid shape and
  muscle separation on two builds. Evaluate surface relief as well as
  silhouettes and internal landmarks in rest and raised-arm poses.
  Check joint clearance and preserve accepted proportions. Zoth's
  shoulder correction is a character-specific example.
- **Zoth variants.** Test poses and expressions. Check identity, eyelid
  closure, lips, teeth, tusks, grip and armor clearance as the rig moves.

Compare the arm and leg passes in `fit_fixed_region.py` before adding a
solver. Record missing evidence and character-specific assumptions.
Test the color fit on the second character before claiming it transfers.

**Acceptance test.** Apply the same measurement and validation methods
to both characters. Document where configuration sufficed, where new
observations were needed and where the solver had to change.

### Shape from shading for muscle definition

Start with [Zoth's calf](Blender/Body-First%20Study%2001%20-%20Camera%20and%20Pose/LEG_FIT.md).
The calf muscle slider reached its limit, and the transition below the
muscle belly still looks too full. Can shading inside the outline help
locate the bulge and the groove below it?

**What brightness tells us.** Approximate the skin as a matte surface
under ambient light and one distant light per illustration. In linear
luminance, the Lambertian model predicts

```text
I = ρ (A + L max(0, n · ℓ))
```

Here ρ is diffuse reflectance, A is ambient illumination, L is directional
light strength, n is the outward unit normal and ℓ is the unit direction
toward the light. The dot product is the cosine of the angle between them.
A side-lit calf can be brightest on the slope facing the light, away from
the peak. With uniform skin color and lighting, a brightness gradient can
reveal a change in orientation. Even with known lighting, one intensity
cannot determine the full normal or the height of a bulge.

**Experiment.** Keep the approved leg as a control. On a branch of the
accepted body, use a separate reversible shape key for each candidate.
Move each vertex from its starting position p to `p + d n₀`, where n₀
is its original outward unit normal. Bound the signed distance d and taper
it to zero at the calf boundary. Lock the cameras, pose and other regions.

1. **Direct displacement.** Test `d = clamp(k (I − local_mean(I)), −D, D)`
   on a visible patch. Positive contrast moves outward and negative contrast
   inward. Record the averaging radius, gain k and distance limit D. The
   gain converts contrast to model units and must be chosen experimentally.
2. **Inverse rendering.** Estimate lighting per view on the unchanged leg
   using a neutral material, then freeze it. Fit one shared displacement
   field to front and right observations. Recompute normals after each
   change and minimize weighted squared differences between rendered and
   reference luminance, with penalties for large displacements, abrupt
   changes between neighbors and silhouette drift.

For both trials, use visible skin only and downweight cast shadows,
highlights, pigment changes and painted accents. Keep the back view out
of fitting. Compare all three legs from the back and under rotated light.
Record per-view outline errors, mesh defects and reviewer preference for
the calf bulge and lower transition. Retain the original if the improvement
depends on the source lighting. Recheck dependent fits before promoting
any body change.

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
[Release 4 experiment](RELEASE_4.md).
