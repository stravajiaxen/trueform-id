# Release 3 — Workflow accessibility and Inspector

**Planned.** Can another artist run the fit, inspect it and keep editing?
Start with the reproducible example and usability findings from the
[Release 2 pilot](RELEASE_2.md#3-run-the-independent-character-pilot).
Keep manual annotations available while testing the artist workflow.

## Work and acceptance criteria

| Epic | Acceptance criterion |
| --- | --- |
| 1. Workflow accessibility | Use the Release 2 pilot to identify and address setup and onboarding friction. Verify that a new user can install the dependencies, run the example, and review its output using the documented workflow. |
| 2. Inspector expansion | Open a fit from the [character website](RELEASE_1_5.md) in the Inspector. Let an artist compare inputs, start a related study and return to the same character. Test which review tools belong directly in the website. |
| 3. AI and programmatic access | Prototype an AI skill that lets a Blender artist use individual fitting and review tools alongside manual sculpting. Test a request to refit one region while preserving a sculpt elsewhere. Verify the artist can inspect and undo the changes. Decide whether existing scripts suffice or a small SDK would help. |
| 4. Character posing | Let an artist pose the fitted character, save a named pose, reopen it and return to the approved stance without changing anatomy or overwriting the fit. Verify the armor and held equipment follow the rig. Preview contacts and export a separate posed print model. |

### Product experiments

- **User acceptance.** Invite creators who already use AI artwork to bring a character they know. Observe whether they can get a recognizable 3D starting point, what they correct and whether they choose to keep editing it. Record preparation effort and reasons for abandoning the result.
- **One-image entry.** Compare a supplied reference set with a single three-quarter image of the same character. Try reusable prompts to generate head close-ups, unarmored views and equipped turnarounds. Track invented or lost identity details against the creator's intent. Keep generated views distinguishable from supplied evidence and offer optional review, replacement or regeneration before fitting.
- **Refinement in Blender.** Compare a specific edit in Blender alone with an assisted workflow, such as widening the shoulders while preserving the face and chest. Try regional fitting, locks and multi-view feedback. Compare time, effort and unintended changes before deciding whether the feature belongs in Blender, the Inspector or neither.

## Release review

Have a new user run the example and demonstrate a reversible edit and
pose change. Record where help was needed, which interface the artist
used and which manual reference tasks took the most time. Use those
findings to prioritize [Release 4](RELEASE_4.md).
