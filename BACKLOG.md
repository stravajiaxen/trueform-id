# Trueform ID engineering backlog

This is the working backlog for the architecture described in
[PROJECT_DIRECTION.md](PROJECT_DIRECTION.md). It is not a release promise.
Zoth is the first use case; we prioritize demonstrated needs rather than
building general abstractions speculatively.

## Next: Zoth and reproducibility

| Item | Priority | Acceptance criterion |
| --- | --- | --- |
| Dependency setup and publishing review | Next | Verify reproducible installation of Blender/MPFB and external assets, review staged files for unintended artifacts, and publish the consolidation and licensing changes. The source and asset licensing decisions are recorded in [LICENSING.md](LICENSING.md). |
| Head-only print trial | When ready to print | Export a separate print variant; document scale, slicer checks, fragile features and geometry concessions; compare physical likeness. Preserve accepted anatomy. |
| Unarmored master body | Next modeling stage | Establish Zoth's canonical proportions and preserve Study 07 head; retain editable neutral geometry and record artistic choices. |
| Greataxe, armor and military insignia | Next modeling stage | Fit practical modular armor to the body, model signature weapon and rank/unit marks; validate pose, attachment and assembly separately. |
| Second character pilot and openly reusable example | After first display milestone | Design an independent original character with no connection to Zoth's identity, with a substantially different face. Explicitly clear and license the character design, references, presets, annotations and example outputs for broad reuse (prefer CC0-1.0 where rights permit). Provide a small reproducible workflow, baseline and expected results; identify assumptions requiring code changes rather than configuration. |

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
| Rig adaptation and expression transfer | Neutral heads are reproducible. Verify joint/pivot adaptation, lid closure, mouth movement, lip/tusk/teeth contacts and mesh behavior across stances and shapes. |
| Anthropomorphic models beyond humanoid heads | Adopt a distinct anatomy adapter and reference/visibility conventions; demonstrate second-family geometry and validation before promising general inverse design. |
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
