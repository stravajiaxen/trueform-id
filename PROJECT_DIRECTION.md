# Where Trueform ID is headed

Trueform ID has two goals. The first is to make a display miniature that
Zoth Trueblood's player recognizes as his character. The second is to let
someone else bring their own character references and fit an editable
humanoid character without rewriting the optimizer.

## Character workflow

1. Create a 2D concept that establishes the character's identity, role and equipment.
2. Iterate on the artwork until the defining features feel right.
3. Use the approved references to generate an editable 3D starting point. Automate as much of the fit as practical and record where an artist intervened.
4. Refine the result in Blender. Test whether additional tools make specific edits easier.

Release 1 tackles step 3 for Zoth. [Release 1.5](RELEASE_1_5.md) gives
creators a website to manage characters and start the workflow. Release 2
tests how much of the fit transfers to another character. Release 3 tests
the workflow with artists and expands editing and review. Release 4 tests
automated annotation.

## Canonical fitting workflow

Follow this order for full characters. See the [Release 1 handoff](RELEASE_1.md#current-checkpoint)
for the current checkpoint. A focused experiment can branch from any saved
stage. Record its parent and review it before promoting it to the main fit.

| Stage | What changes | Evidence and checks before moving on |
| --- | --- | --- |
| 1. Cameras | Start from a neutral rigged human with documented base macros. Fit orientation, scale and framing per unarmored view. | Use front, right and back. Anchor on the midline, crown, neck, pelvis and floor. Exclude limb positions from the initial angle estimate. Record projection assumptions and ambiguity. |
| 2. Shared pose | Fit spine, head, shoulders, arms, elbows, forearm twist, wrists, hands, hips, knees and feet across all views. | Keep shape fixed. Favor segment directions over lengths, discount occluded joints and check ground contact. Recalibrate once with pose fixed, then freeze the cameras. |
| 3. Macro build | Fit global controls such as muscle, weight, proportions and height against unarmored outlines and landmarks. | Refit the rig as needed. Isolate small pose corrections and rescore with fixed cameras. Record bounds and tradeoffs by view. |
| 4. Body | Establish segment lengths, then fit torso and shoulders, waist and pelvis, arms, legs, hands, feet and transitions. | Preserve the macro baseline. Reconcile interacting regions within bounds. Check the latest complete body in rest and posed states, including three-quarter inspection, contact and earlier regional fits. Save the accepted editable body. |
| 5. Head | Calibrate separate close-up cameras. Fit skull proportions, facial regions and attachments, then reconcile them together. | Use headshots for likeness and body views for overall scale. Preserve the accepted body, pose and body cameras. Measure protected geometry and review the neck boundary explicitly. |
| 6. Equipment | Release 1 equips a licensed default kit on accepted anatomy via MPFB. Release 2 optimizes bespoke armor from equipped views. | Check coverage, pose, contacts and print clearance. Keep the rigged kit, approved anatomy and print derivative separate. |

For MPFB bodies with unarmored masks, review the neck-to-deltoid transition
after reconciling the regional muscles and shared pose. Use the rest
shoulder pivots to place the slope and cap controls. For image-only fits,
use the front for vertical contour and inner shoulder angle, with the back
as a fallback. Review the rear projection separately when both are available.
Check profile overlap, protected geometry, and rest and posed contacts. Save the
editable strengths and a comparison with the pre-shoulder body before
fitting the head. See the [website fitting guide](studio/README.md).

For **every pass**, name the question, input checkpoint, references, uncertain
observations, active controls, bounds and locks. Save an editable candidate,
settings and comparable before/after evidence by region and view. Report
regressions, geometry checks, manual edits and unresolved conflicts. Record
the review decision and rationale separately from solver selection. If an
earlier stage changes, recheck dependent results against the new baseline.

Keep character-specific picks, weights and artistic choices identifiable.
For an appearance experiment, branch from a saved textured character and
freeze the fit, lights and color management. Use the [inverse skin color
workflow](Blender/Texture%20Study%2002/README.md) to fit reference colors,
keep validation views separate and record any artistic palette overrides
independently. Rebuild projection and masks when the geometry, UVs or source
cameras change.

Before adding another regional script, check whether an existing fitter can
use different inputs. Record reusable behavior and any remaining hard-coded
assumptions. Preserve study paths and historical results during this work.

## Why inverse design?

An artist can push a jaw outward until the profile looks right. We want to
answer a related question. **Which combination of jaw depth, muzzle shape
and camera angle explains the profile while preserving the likeness from
the front?**

The forward model turns named controls and a camera into a projected shape.
The inverse problem starts with observations from the artwork and searches
for control values that could have produced them. Keeping those values
means an artist can revisit the jaw, lock an approved brow or try a
different interpretation of the ears without starting over.

Several shapes can explain the same image. Zoth's beard hides part of his
jaw, and his illustrations disagree in places. We want the person reviewing
a fit to see where the evidence is weak and decide which features matter
most to the character's identity.

## What works today

The Blender studies combine MPFB geometry, custom anatomical controls and
numerical fitting. The [Inspector](inspector/README.md) shows how candidate
models compare with the reference views. The repository includes examples
of changing camera weights, balancing facial regions and refining individual
features. Rebuilding some studies still requires local Blender scenes and
assets outside this repository.

## How we evaluate progress

### 1. Make improvement visible

Start each experiment with a named checkpoint and a specific question.
For example, can we improve the ear tips in profile without changing the
expression in the three-quarter portrait?

- Save the baseline, cameras, active controls, bounds, weights and software
  versions with each run. Record manual adjustments separately.
- Show before-and-after overlays and errors by view and anatomical region.
  Flag regressions even when the combined score improves.
- Compare candidates under the same cameras. If camera calibration changes,
  show its effect separately so a camera move cannot pass for a better jaw.
- Keep the best numerical fit and the artist's accepted model distinct.
  Record why the reviewer chose one over the other.

Head Review 07 offers a starting example. The three-quarter portrait had
zero weight during that refinement, so we can inspect how the changes
carried over. Earlier work used the same portrait, which limits what this
comparison tells us about performance on unseen images.

### 2. Preserve the approved Zoth baseline

Study 08 C and Texture Study 02 trial 2 are approved for Release 1.
Use the [default armor workflow](Blender/Armor%20Study%2001/README.md) for the prototype.
Use Head Review 07 as an independent likeness benchmark and optional source
of starting values. Keep its saved model intact. Fit equipment after the
integrated character is accepted.

A head-only test print can proceed independently. Check the silhouette,
eyes, tusks and expression under real lighting, and inspect the export
for open surfaces, intersections and fragile details. Keep fabrication
changes in a separate print version.

### 3. Fit a second character

Choose a humanoid with substantially different proportions. Supply new
views, annotations and controls through configuration. Track every place
the code assumes Zoth's anatomy, file layout or camera setup.

The test is whether another contributor can run the fit, inspect the
result and edit the resulting character without changing solver code. Publish
a small reproducible example with redistributable inputs and expected
outputs. Document any manual preparation it still requires.

Use a new, independent original character for this example, with explicitly
open rights to reuse its design and artistic assets. Zoth is a publicly
documented prototype, not an openly licensed character. See
[Licensing](LICENSING.md) for the distinction.

## Where the modules should meet

| Part | Responsibility | Example |
| --- | --- | --- |
| Character study | Describe the evidence and artistic priorities | Mark the beard-covered jaw as uncertain |
| Anatomy model | Define controls, limits and how geometry responds | Move the jaw corner while preserving the chin |
| Camera and projection | Map geometry into each reference view | Project visible ear contours into image coordinates |
| Evaluation | Measure agreement and report tradeoffs | Report profile improvement and front-view drift separately |
| Optimizer | Propose and compare bounded parameter changes | Search only the unlocked controls |
| Inspector | Present evidence and preserve decisions | Compare the accepted head with the lowest-error candidate |

These are proposed responsibilities. The current scripts still combine
some of them. We'll separate them where a second use case demonstrates
what needs to vary. The [experiment protocol](inspector/OPTIMIZATION_WORKFLOW.md)
is the starting point for exchanging results.

### Repository boundaries

| Layer | Current home | Intended boundary |
| --- | --- | --- |
| Inverse design core | `tools/experiment.py`, `tools/observations.py`, logical parts of `tools/parameters.py` | Model- and renderer-independent contracts, objective primitives and experiment recording |
| Modeling adapters | Blender-facing `tools/` modules, `inspector/export_mesh.py`, and the shape-key bindings | Geometry evaluation, camera projection, rendering and model-specific parameter realization |
| Anatomy extensions | `assets/` and experimental head-fitting modules | Reusable MPFB-topology controls; experimental fitted-mesh fields remain study-specific until validated on neutral geometry |
| Inspector | `inspector/` | Display artifacts and compare evidence; legacy study mappings remain compatibility adapters |
| Character studies | `Blender/`, `tools/head_experiments/` | Zoth's references, presets, landmarks, weights, study scripts, results and visual evidence |

The target organization is a standalone core, model-family and renderer
adapters, an Inspector, and separate character examples. The existing file
locations are preserved for reproducibility: historical experiments and
manifests depend on those relative paths. Extract new reusable functionality
at the demonstrated boundaries and migrate existing code incrementally, as
additional use cases justify it. A new openly reusable example will exercise
these boundaries without making Zoth's identity a platform dependency.

## What editable geometry could enable

Known topology and named controls give us a way to trace which parts of
the face moved. A useful first rigging experiment would be to widen the
jaw, adapt its pivot, then open and close the mouth. Check the lips,
teeth and tusks for collisions across the motion. A successful neutral
pose alone tells us little about how the face will deform.

If that works across multiple heads, expression transfer and rig adaptation
become worthwhile directions to explore. Extending the approach beyond
humanoid characters would require new anatomy
models and validation examples.

## A collaboration experiment

[shidenkai0/trueform](https://github.com/shidenkai0/trueform) is an
independent project with a closely related approach to multi-view model
review. A first experiment could give both workflows the same reference
masks, fixed cameras and two Zoth candidates. Compare where the tools
agree, where their contour measurements differ and whether either catches
a regression the other misses.

If the comparison proves useful, a small adapter for exchanging masks,
camera conventions and per-view results would be a concrete contribution
to discuss with the author. No integration or partnership is assumed.

## Planning

Use the [release roadmap](README.md#release-roadmap) for priorities and
acceptance criteria, the [Zoth audit](ZOTH_AUDIT.md) for study evidence
and the [engineering backlog](BACKLOG.md) for supporting and deferred work.
