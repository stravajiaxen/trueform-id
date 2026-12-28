# Common optimization workflow

## Head review weighting experiments

The six versioned JSON policies in `tools/head_experiments/` are runnable with
`python tools/run_head_review.py --workers 2`. The runner uses the same saved
Extended Wrap Fit input, activates the full-head control set with the existing
mouth-wrap upper bound, and includes the jaw landmark additions. It does not
modify the input. Existing complete stages are reused; an incomplete optimizer
directory is not overwritten. Use `--start` / `--end` to select a subset.

`--full-head --experiment --config <json> <new-run-directory>` is the individual
fitter invocation. Policies can specify camera weights, per-region weights,
regional balancing and component weights. Camera balancing allocates each
component's total pre-robust weight budget by view (including relative vectors
and ear-rim samples); zero means no objective contribution from that view.
Regional balance divides the landmark budget among anatomical regions within
each camera, then applies camera budgets. This is not a guarantee of equal
realized loss: robust transformation and residual magnitudes still matter.
The historical control does not change the previously established relative
observation weights. Component and reduced-regularization runs change one
policy relative to orthogonal emphasis. Equal perspectives can be configured
by supplying 1 for all three cameras.

The batch saves accepted skin fits separately from attachment-corrected review
models, checks subdivided skin crossings relative to the common input and tooth
contact, and generates final review images at the native 501 x 585 grid. The
historical calibrated 1002 x 1170 input images are reused. Review models are
not certified printable, and failed geometric checks are explicitly surfaced.
Use `python tools/summarize_head_review.py` for a comparison of common unweighted
landmark and contour errors; this checks identical inputs, targets and baseline
metrics before comparing. Never compare total weighted objective scores across
these policies as though the mathematical loss were unchanged.

## Lightweight v2 workflow (implemented for orbital-family fits)

The original v1 description below remains the compatibility contract for earlier
producers. New orbital-family experiments can use the following from the project
root (PowerShell; use the installed Blender executable if not on PATH):

```powershell
blender --factory-startup --disable-autoexec -b "Blender/Detail Study/Zoth jaw and wrap.blend" --python-exit-code 1 -P tools/fit_orbit.py -- --jaw --experiment "Blender/My new jaw run"
blender --factory-startup --disable-autoexec -b --python-exit-code 1 -P tools/render_experiment.py -- "Blender/My new jaw run"
```

`--experiment` requires a **new** immediate child of `Blender/`; it refuses to
overwrite a historical or existing run. The mode flags `--detail`, `--jaw`, and
`--extended-wrap` keep their existing meanings and input requirements. The new
run reads the original study target files; it does not modify them. Without
`--experiment`, the original invocation remains supported.

The fitter automatically writes:

- `results.json`: the unchanged fitter-specific descriptive report.
- `history.jsonl`: append-only event journal, with monotonically increasing
  event and score-evaluation IDs, explicit phases, elapsed recording time,
  logical parameter vectors, actual weighted loss contributions, and validation
  outcomes. Finite-difference residual probes and inner linearized coordinate
  updates are not full objective evaluations and are not journaled as such.
- `inspector.json` (schema v2): state roles, scores, logical parameter definitions,
  typed observations, camera/reference metadata, input and source fingerprints,
  fixed shape-key values, and the original solver configuration.
- A saved accepted **skin fit** blend. No post-fit attachment work is implied.

The renderer reopens only the explicitly declared saved models, verifies their
logical and fixed key values and camera calibration, renders the reference views,
and publishes each existing image to the manifest. It never saves the source
blend. Optional role arguments select particular retained states (default:
initial and accepted fit). Do not attach an old comparison image unless it is
verified to represent the exact state. The browser mesh is still exported on
demand by Inspector.

The recorder tracks the lowest recorded predicted-surface objective separately
from the lowest candidate passing the scoped control-mesh checks. Unchecked
evaluations are not marked feasible. Accepted geometry also gets a separate
objective measurement on the actual evaluated surface; its loss is not included
in the predicted-surface best-so-far series. A baseline is the input geometry;
the solver start and regularization reference can differ from it. The accepted
skin geometry is not a final attachment-corrected or certified printable model.

`state_roles` maps semantic roles to concrete entries in `states`; identical
vectors on the same measurement basis can share a state. Prediction-only states
do not claim a blend. `parameters[].bindings` declares linked or opposing keys;
`observations[].measurements` is keyed by actual state ID and differentiates
image landmarks from horizontal contour samples. The expensive actual mesh is
measured only for selected states. The Inspector exposes the recorded solver
steps and validation events, with the full journal available in raw evidence.

New fitters can reuse `tools/experiment.py` (`Recorder`, `fingerprint`,
`relative_artifact`) and `inspector.manifest.publish`. The orbital-specific
adapter is in `tools/orbit_evidence.py`; its key binding and objective definitions
are not requirements for other model families. The current recorder is designed
for minimizing objectives. The journal starts after the orbital response basis
is prepared, so its runtime measures the instrumented fit/validation phase, not
Blender startup or response-matrix construction. A failed run may retain a
partial journal but is not published as a completed experiment.

This is intentionally not a migration of historical artifacts or a universal
solver framework. Cross-study comparison, rich trajectories, attachment
finalization automation, and comprehensive printability checks remain future work.

## Original v1 protocol

The anatomical research can remain specialized. Standardize the *protocol*
around each experiment rather than forcing every solver into one loss function.

## Findings

The current pipeline uses calibrated orthographic cameras, hand-picked
landmarks and traces, MPFB shape keys, robust search and follow-up geometric
validity checks. Different studies have different target populations, weights,
regularization centers, bounds and candidate acceptance/recovery logic. Some
optimizations are followed by manual or scripted attachment work. Therefore:

- "best objective" is not necessarily "saved fit"; distinguish these.
- A shared base geometry and camera grid do not prove comparable losses.
- Manual contour/brow/muzzle work is valuable, but should be a study with
  an explicit manual method, not falsely labeled optimization.
- Do not overwrite earlier experiments. Retain the input and accepted output.
- Do not duplicate existing reference images, checkpoints or model files.

## Recommended protocol

1. **Define study.** Name, timestamp, goal, preceding study/model, authoring
   script/version, seed if relevant, active parameter IDs, bounds, fixed
   controls, paired/linked constraints, reference crop identities, camera
   transforms and projection, target definitions and intended measurement grid.
2. **Preserve baseline.** Save or reference the exact source blend and calibrated
   baseline renders. Save actual parameter values. If adding zero-valued keys,
   confirm the geometry is unchanged; otherwise render the prepared base.
3. **Run solver.** Record an initial objective and actual total objective after
   each accepted iteration (or sampled evaluations). Record evaluation and
   iteration indices distinctly, component raw values and weighted contributions,
   regularizers, feasibility/constraint results, active bounds, and parameter
   vector. Use the same objective across measurements within a run. Record
   objective version and comparison key only if weights, units, targets and
   normalization genuinely match. No need to render each evaluation.
4. **Select states.** Record numerical best candidate and final solver candidate,
   plus accepted model after geometric checks. If a state is rejected, label it
   as such and do not imply it has a saved mesh. Record collision/normal reversal
   checks, visibility and any rollback/scaling. If attachments change afterward,
   record a separate final state. Record reason each selected state was chosen.
5. **Render once.** Save three calibrated renders for accepted fit and optional
   significant checkpoints. Prefer full 501:585 frame at 501x585 or
   integer-multiple resolution with consistent camera shifts and render aspect.
   Save the actual blend matching each declared mesh state. Reuse existing
   files if unchanged; let Inspector generate the mesh cache only on demand.
6. **Publish manifest.** Use the shared producer helper (below) after assets
   are available. For ongoing runs publish an incomplete manifest with only
   available paths. Do not put empty or zero placeholder values in metrics;
   omit unknown or write null where appropriate. Keep results.json as raw
   solver-specific evidence. Refresh Inspector to see the run.

## inspector.json v1

A manifest is placed in the study directory next to results.json. All artifact
paths are relative to that directory and must resolve within configured
artifact root. Relative references to neighboring directories are encouraged.
Here's an illustrative minimal template (values and paths are examples, not an
actual result):

    {
      "schema_version": 1,
      "name": "Example fit",
      "description": "Fit a specific anatomical feature",
      "algorithm": "Bounded robust search",
      "status": "Completed",
      "references": {
        "commanding": "../Commanding Alignment/Commanding crop.png",
        "front": "../Commanding Alignment/Reference - front.png",
        "side": "../Commanding Alignment/Reference - side.png"
      },
      "states": {
        "initial": {
          "label": "Prepared input",
          "blend": "../Previous Study/Accepted.blend",
          "renders": {
            "commanding": "../Previous Study/commanding.png",
            "front": "../Previous Study/front.png",
            "side": "../Previous Study/side.png"
          }
        },
        "best": {
          "label": "Best feasible fit",
          "iteration": 12,
          "blend": "Best.blend",
          "renders": {
            "commanding": "commanding.png",
            "front": "front.png",
            "side": "side.png"
          }
        }
      },
      "default_state": "best",
      "objective": {
        "id": "feature-fit-v1",
        "definition": "Describe robust weighted landmark and regularization terms",
        "comparison_key": "Only set if mathematically compatible",
        "components": [
          {"name":"landmarks","weight":1,"unit":"squared pixel"}
        ]
      },
      "summary": {
        "Initial objective": 1200,
        "Best objective": 700,
        "Final objective": 720,
        "Evaluations": 90,
        "Runtime (s)": 42,
        "Termination": "Iteration limit"
      },
      "history": [
        {"iteration":0,"value":1200,"phase":"search","evaluation":1},
        {"iteration":12,"value":700,"phase":"search","evaluation":80}
      ],
      "parameters": [
        {"name":"Mouth_corner_wrap","initial":0,"optimized":0.8,
         "lower":0,"upper":1,"unit":"shape key weight","active":true}
      ],
      "metrics": [
        {"name":"front","kind":"Recorded mean landmark distance",
         "unit":"px","initial":7.2,"optimized":5.4}
      ],
      "landmark_grid": [501,585],
      "landmarks": [
        {"view":"front","label":"Sample landmark",
         "target":[200,220],"initial":[202,225],"fit":[201,221]}
      ]
    }

State IDs are arbitrary; choose the best meaningful state as default. The UI's
historic landmark overlay currently recognizes initial and fit coordinate sets;
for a richer state/checkpoint coordinate contract extend the adapter rather
than mislabel coordinates. The current summary UI shows supplied named values;
historical metrics lack total-objective summaries. Objective objects may carry
component weights, unweighted values, contributions, constraint definitions,
camera metadata, and other structured evidence. Optional additional history
fields can store component values, parameter vectors and feasibility for future
visualizations; they remain accessible in the manifest and do not need to
be displayed immediately. Only explicit retained states with an iteration field
are clickable on the history chart.

## Integrate with the next solver

Import the helper from the project root in the existing optimization script
(or add the project root to sys.path inside Blender):

    from inspector.manifest import publish
    publish(out, manifest)

The helper validates fields and declared paths, writes a temp file then
atomically publishes inspector.json. No large files are copied. It does not
alter results.json or .blend files. Call only when the named files exist.
If running in progress, omit unavailable states/artifact paths until ready.
For a complete run create the manifest from the optimizer's in-memory config
and recorded history, not by retyping scores or manually preparing comparison
sheets. Keep the existing scripts working; adopt this contract on the next
study and gradually refactor common history collection, rendering and validation
into shared helpers as natural opportunities arise.

## Next refactor candidates

- Shared state and objective recorder across fit_surface, fit_features and
  fit_orbit; capture actual solver initial, candidate, accepted and final scores.
- Shared render command that verifies state parameter vectors and uses the
  declared camera grid, with independent geometry and appearance settings.
- Stable semantic landmark IDs, uncertainty and weights; distinguish actual
  2D coordinates, scalar lip measurements, rim scans, and surface visibility.
- Common constraint audit, including which key bounds are optimizer bounds
  versus Blender UI limits and whether opposing controls are tied.
- Explicit parent study, model digest, camera digest, objectives and versions
  to enable legitimate cross-study comparisons and reproducibility.

The existing bespoke algorithms are not changed by adopting this protocol.

## Consolidated workflow adapters

Study 03 uses the historical orbital response columns; Study 07 searches
logical parameters directly on evaluated geometry. Both use the shared
experiment manifest and recorder; the two numerical algorithms are unchanged.

- `tools/parameters.py`: shape-key binding specifications, logical ID/bounds,
  signed-exclusive and linked key expansion, read/apply/verify, and the orbital
  column-to-logical adapter. Raw independent response columns remain in the
  orbital solver for differentiation. Attachment drivers follow Blender
  evaluation; this adapter is not a general rig or object transform API.
- `tools/observations.py`: scalar and vector residuals, point/contour evidence,
  display projection of scalar contour samples, and weighted regional means.
  Measurement algorithms (projected vertices, ear-rim intersection, crown
  strip envelope) stay in their model/camera adapters. A zero observation or
  camera weight excludes it from the fit, not from the evidence. The orbital
  robust objective remains distinct from the anatomy mean-squared objective.
- `tools/experiment.py`: set `comparison_source` when creating a Recorder;
  default predicted-surface fits retain historical behavior, whereas Study 07
  compares evaluated-surface scores. Other sources remain logged.
- `tools/head_experiments/07-anatomy.json`: the exact Study 07 camera and
  region weights, regularization and hand-checked crown image samples.
  Optionally pass a different JSON as the third argument to
  `fit_head_anatomy.py` (after output directory and native targets path).
- Inspector preserves the point-landmark overlay and also displays scalar
  contour samples as squares, distinguishing them from fixed-vertex circles.
- On Windows the launcher checks the running server's protocol before reusing
  port 8765; if an old version is running, stop it and relaunch rather than
  silently starting another server. The API remains local and read-only.

### Regression verification

From the root:

```powershell
python -m unittest discover -s inspector -p 'test_*.py'
python tools/verify_workflow.py
blender --factory-startup --disable-autoexec -b --python-exit-code 1 -P tools/verify_workflow.py -- --geometry
```

The ordinary-Python verification replays Study 03 and 07 initial and accepted
loss components from the archived observations, weights and parameter vectors,
and checks state/evaluation journal consistency. Local Blender verification
opens the initial, accepted, and attachment-corrected model for each study,
checks declared active/fixed key bindings, and checks recorded projected
landmark and crown samples (within 0.03 px). Horizontal ear-rim samples are
replayed from archived evidence rather than re-extracted in this verifier.
No historical model, journal or render is rewritten. Blender verification
requires the local scenes (not included in the public repository).

See [BACKLOG.md](../BACKLOG.md) for deferred engineering work.

### Consolidation verification result

The pre-consolidation Study 03 and Study 07 records were replayed and their
local Blender states checked without modification. Fresh local runs were
performed in ignored `Blender/_verification-orthogonal` and
`Blender/_verification-anatomy` directories. For both runs the initial,
accepted and numerical-best logical parameter vectors and objectives matched;
all accepted observation measurements matched within 0.00001 reference pixels.

| Study | Initial objective | Accepted evaluated objective | Saved states verified |
| --- | ---: | ---: | ---: |
| 03 Orthogonal Only | 17974.457509 | 12811.674015 | 3 |
| 07 Anatomy Refinement | 459.222049 | 224.726015 | 3 |

The two losses have different definitions and must not be compared across
rows. Projected landmark/crown sample checks matched all 1,383 measurements
across six saved states to the printed precision. The fresh fits retained
their original geometry acceptance checks; the original review models were
not rebuilt or rerendered. When the local verification rerun folders exist,
`python tools/verify_workflow.py --compare-reruns` repeats that comparison.
