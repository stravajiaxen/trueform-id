# Where Trueform ID is headed

Trueform ID has two goals. The first is to make a display miniature that
Zoth Trueblood's player recognizes as his character. The second is to let
someone else bring their own character references and fit an editable
humanoid head without rewriting the optimizer.

Zoth comes first. We'll build reusable pieces as we need them, then test
our assumptions on a second face. The milestones below describe intended
work. The [study notes](README.md#zoth-trueblood-head-studies) document
what has actually been tried.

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

## What we'll try next

### 1. Make improvement visible

Start each experiment with an accepted head and a specific question.
For example, can we improve the ear tips in profile without changing the
expression in the three-quarter portrait?

- Save the baseline, cameras, active controls, bounds, weights and software
  versions with each run. Record manual adjustments separately.
- Show before-and-after overlays and errors by view and facial region.
  Flag regressions even when the combined score improves.
- Compare candidates under the same cameras. If camera calibration changes,
  show its effect separately so a camera move cannot pass for a better jaw.
- Keep the best numerical fit and the artist's accepted model distinct.
  Record why the reviewer chose one over the other.

Head Review 07 offers a starting example. The three-quarter portrait had
zero weight during that refinement, so we can inspect how the changes
carried over. Earlier work used the same portrait, which limits what this
comparison tells us about performance on unseen images.

### 2. Print Zoth's head

Use a head-only test print at the intended display scale to judge the
silhouette, eyes, tusks and expression under real lighting. Check the
export for open surfaces, intersections and fragile details. Keep any
thickening or support-related edits in a separate print version so they
don't silently become anatomical assumptions in later fits.

Once the head reads as Zoth, the greataxe and military insignia are the
next priorities. A conventional armored body is enough for the first
display piece. Pose and assembly can change to accommodate printing.

### 3. Fit a second character

Choose a humanoid with substantially different proportions. Supply new
views, annotations and controls through configuration. Track every place
the code assumes Zoth's anatomy, file layout or camera setup.

The test is whether another contributor can run the fit, inspect the
result and edit the resulting head without changing solver code. Publish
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
become worthwhile directions to explore. Extending the approach to full
bodies or other anthropomorphic characters would require new anatomy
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

## Working backlog

See [BACKLOG.md](BACKLOG.md) for current implementation priorities, deferred
work and acceptance criteria. It is scoped by Zoth's needs and the next
reproducible character study, rather than a commitment to every future feature.
