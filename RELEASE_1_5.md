# Release 1.5 — Character website

**Next on the [roadmap](README.md#release-roadmap).** Can a creator bring
artwork to Trueform ID, start a model and come back later to dress and
pose the same character?

The character is the thing someone saves and returns to. It can exist
with a name and a single sketch, long before it has a model. A new fit,
a change of armor or a different stance should never require a new character.

## Local implementation

Open [Start Trueform.cmd](Start%20Trueform.cmd) and follow the
[studio guide and ZIP format](studio/README.md). The library, character
sheet, reference and landmark editor, background fitting, 3D review and
Advanced diagnostics are available locally. Use the sheet for identity
and the studio for interactive geometry. Zoth is a prepared example.

The five anatomy views drive fitting. All three equipped views can be
stored and compared separately. The armor framing check follows the
[Study 02 evidence](Blender/Armor%20Study%2002/README.md) and leaves the
body cameras unchanged. Marker placement is manual unless a bundle
supplies observations. The basic route fits through body segments, head
and sampled color. Prepared observations enable fingers and regional
body passes. Review each candidate before using it.

On image-only fits, the regional anatomy pass fits chest, back, abdomen,
pelvis, glutes and limb muscles. After pose reconciliation, the shoulder
pass adapts the [Zoth slope and cap study](Blender/Body-First%20Study%2001%20-%20Camera%20and%20Pose/STAGE_4_REVIEW.md)
to the current rest body. It fits the trapezius-to-deltoid contour against
front and rear masks before head fitting and texture projection. The fit
inspector exposes the pre-correction body and the editable result.

**Optional features.** Pointed ears, tusks and beard default off. Each
selection adds its own front and profile points. Existing picks survive
toggling a trait. The sheet and ZIP preserve these settings.

**Prepared replay.** After the body fit, a compatible archive can
reapply saved shoulder, hand, skull and face controls, eye and tusk
placements, beard growth parameters and the approved skin atlas.
The site can also build an initial interpretation from landmarks.
Reproducing an artist's approved choices requires the expanded ZIP.
See [pack authoring](studio/README.md#authoring-another-local-pack).
Saved equipment and poses remain planned.

## First version for one person

Run the site on this PC alongside Blender and [Zoth Inspector](inspector/README.md).
Use one local launcher and a browser. Keep characters on disk across browser
and server restarts. Skip accounts, hosting, sharing and cloud storage.
The build order below is a proposal. The first useful milestone is opening
Zoth and reviewing his existing work without running Blender again.

### What the site looks like

**My characters** shows a portrait, name, status and last activity for each
character. Put **New character** beside the collection and **Continue with
Zoth** on the most recent card when Zoth was last open. A running fit or a
result waiting for review should be visible here.

Within a character, keep the name, save status and **Advanced** available
throughout. Use the center of the page for the artwork or model and a side
panel for the current task. Give each character a stable address so it can
be bookmarked. Let the user move freely between these sections.

| Section | What you see and do |
| --- | --- |
| Overview | See the current character, switch saved sets and poses, edit the profile and resume unfinished work. |
| References | Drop artwork in batches, label views and select inputs. Keep unused artwork in the gallery. |
| Model | Review readiness, adjust starting parameters, run a fit and compare versions. |
| Equipment | Manage inventory, placement and named sets against the current model. |
| Poses | Preview and recall saved stances with the current equipment. |

Let the character's state determine the main action on Overview. A draft
offers **Add artwork** or **Choose right view**. A prepared character offers
**Start fit** with the exact stage named. During a run, show **View progress**.
When it finishes, offer **Review result**. Keep the accepted model visible
until a replacement is chosen. A failed run offers **See what happened**
with the last completed step and a way to correct the inputs and retry.

## Proposed build order

Build each phase as a usable change. Leave sections out of navigation
until they work.

| Phase | Build | How to know it works |
| --- | --- | --- |
| 1. Open Zoth | Build My characters and Overview around one local Zoth record. Explicitly associate the approved base, a preview and selected studies. Add Advanced links. | Open Zoth, inspect a body study and return to the same character. Show Head Review 07 separately as a likeness benchmark. A missing mesh still leaves a useful saved image. |
| 2. Collect artwork | Add new characters, local saving, profile links, image import, subject and angle labels, view selection and the preparation checklist. | Start with one sketch, close the server, reopen the draft and supply a missing view. See which preparation still requires manual work. |
| 3. Review an existing result | Build Model history and the comparison screen using a saved candidate and its actual parent on a working copy. Record a choice and optional notes. | Compare the same angle before and after, inspect evidence, keep the previous version and recover the decision after restart. |
| 4. Launch one fit | Connect one prepared Zoth step to that review screen. Start with unarmored camera calibration. Save its inputs, status, log and outputs separately. | Start from the browser, close the tab and return to the correct run. Review the calibrated views or diagnose a failure. Accepting cameras advances preparation for pose fitting. |
| 5. Build the base model | Connect shared pose, macros, body and head in order as each step becomes runnable. Expose editable starting parameters and manual handoffs. | Follow one prepared character through review to an editable unarmored version. Revisit an earlier step and see which downstream results need checking. |
| 6. Dress and pose | Connect inventory and placement first, then named sets, then saved poses. Use existing fitted assets and supplied stances. | Switch two sets and two poses independently, return to the base and reopen the last selection. |

Review comes before execution so we can decide what a useful result
looks like using work already on disk. The first live run then has a
specific destination and a testable outcome. A camera fit produces
calibrated views. Reserve **Create model** for a workflow that can actually
deliver a model.

## How Zoth Inspector fits

The website opens a **character**. Inspector opens a **study**. A character
can link to many studies, including experiments that were never accepted.
Keep the existing standalone Inspector available throughout the build.

| Reuse | First integration | Later refinement |
| --- | --- | --- |
| Study discovery and manifests in [server.py](inspector/server.py) and [manifest.py](inspector/manifest.py) | Match linked study IDs against `/api/studies` and read details from `/api/study/<id>`. Report missing links explicitly. | Record the study ID and result state when a run produces review evidence. |
| Study links and comparisons in [app.js](inspector/app.js) | Open Inspector in a separate tab with `?study=<id>`. Show the expected state name beside the link because Inspector opens the study's default state. | Add direct selection of state and view. Share the image slider and overlay with Model review. |
| Saved mesh export and [viewer.js](inspector/viewer.js) | Use Inspector for orbit, wireframe and calibrated camera views when available. | Reuse the viewer on Overview after checking the selected version has a compatible export. Test equipment and pose support separately. |

**Advanced** follows the selected version or run. Show its parent, stage,
selected references, settings, log and associated studies where available.
Keep landmark overlays, diagnostic sheets, per-view errors, iteration
charts and parameter bounds in Inspector initially. Show absent evidence
as unavailable. Never substitute a different study or treat the lowest
recorded score as approval.

### Local implementation

- Start with the existing Python and browser stack. Keep Inspector's study
  endpoints read-only. Give character edits and job control their own
  handlers, bound to the local machine. Launch only configured fitting
  steps with validated inputs.
- Use a separate local data folder outside the historical study tree.
  Give each character a stable ID, a small JSON record, original images
  and a directory per run. Link existing Blender artifacts in place.
  Keep local data out of source control.
- Save each run's starting version, selected views and parameter values
  before launching Blender. Write new outputs to a fresh location.
  Keep review decisions separate from solver output. After interruption,
  show the last known step and preserve evidence for a retry.

## What belongs to a character?

| Concept | What the creator can do |
| --- | --- |
| Character | Give it a name, choose a portrait and reopen it from **My characters**. Optionally link a D&D Beyond character profile. |
| Reference art | Upload images together. Identify what each shows, from a face or unarmored body to an outfit or one particular item. Assign a named view when known. |
| Base parameters | Inspect and save the starting values for the model, such as height, proportions, muscle and weight. Leave unknown values at their defaults. |
| Base model | Keep an editable, unarmored character with the fitted body and head. Choose which reviewed version to use when dressing the character. |
| Equipment | Add an item from a pack or create a custom item with its own artwork and model. Keep it in the character's inventory even when unequipped. |
| Equipment set | Name and save a selection of items and where each is worn, held or carried. Switch sets or remove all equipment. |
| Pose | Give a stance a name and save it independently of the outfit. Return to the original fitting stance at any time. |

For example, Zoth might have **On duty** and **Traveling** sets. Both
use the same sword. On duty he holds it in his right hand. Traveling,
he wears it at his left hip. The sword knows its supported locations.
Each set remembers the chosen location. Changing his stance keeps the
selected set, and removing the sword keeps it available in his inventory.

## From artwork to the first model

1. **My characters.** Start with **Add artwork**, open an existing character
   or try Zoth as a prepared example. Save the new character immediately
   so the creator can leave halfway through gathering references.
2. **References.** Show thumbnails and let the creator label the subject
   and angle separately. A front portrait and a front view in armor serve
   different purposes. Offer front, back, left, right, three-quarter,
   other and unknown. Label left and right from the character's perspective.
   Keep multiple images of the same view and let the creator choose which
   to use for a given fit. Keep a turnaround sheet intact when selecting
   individual views from it.
3. **Prepare model.** Show which inputs the selected workflow will use,
   what still needs attention and what can wait. For the current body fit,
   show unarmored front, right and back views together. A missing right
   view should lead straight to adding or relabeling an image. Distinguish
   missing artwork from work an artist still needs to do, such as marking
   landmarks. Keep base parameters available here for optional adjustment.
4. **Create model.** Start a supported fit from the website. Record the
   selected images, parameters and starting model with the run. Show its
   current stage, any request for review and an actionable reason if it
   stops. Reopening the character should reconnect to that run.
5. **Review.** Compare the candidate with its references and the previous
   model when available. Let the creator accept it or keep the current
   version. A later change to inputs applies to a new run. If the base
   changes, flag affected equipment and poses for another fit check.

## Returning to a character

Open the character on a preview with controls for **Base model**,
**Equipment set** and **Pose**. Let the creator change one at a time.
Before a model exists, show the chosen artwork and the next preparation
step in the same space.

- **Equipment.** Browse a pack or add a custom piece. Retain the source
  pack or custom asset and its fit to this character separately. An item
  with only artwork can be saved while it awaits modeling.
- **Placement.** Offer valid locations for the selected item. If a hand
  is occupied, show what would be displaced and let the creator choose.
  Allow compatible layers such as a tunic under a breastplate.
- **Sets and poses.** Preview changes before saving over a named set.
  Offer **Save as new set** and **Revert**. Save and recall poses supplied
  with the model. Flag combinations needing grip or clearance review.
  Preserve the originals when a combination needs adjustment.
- **Profile.** Start with an optional D&D Beyond character URL that the
  creator can open, replace or unlink. All character features work without
  it. Importing or synchronizing character data remains an open question.

## Release review

Use a working copy of Zoth and a fresh character to test these journeys.

| Test | Pass condition |
| --- | --- |
| Inspect an existing result | Open the linked study from Advanced, verify the study and state, and return without losing the current selection. A missing study shows a warning. |
| Start with one image | Save a draft, leave and return. Identify the next useful view without knowing the fitting terminology. |
| Run the prepared example | Select the prepared Zoth inputs, launch a real fitting step, reopen its status and reach the resulting review. Verify that declining the candidate preserves the accepted model. |
| Change the starting build | Save a changed parameter and verify that the earlier run still shows its original value and reference selections. |
| Dress the character | Use a pack item and a supplied custom model. Save two sets, switch between them, then unequip everything. Verify placement, inventory and unchanged base geometry. |
| Change the stance | Recall two named poses with the same set, switch sets in one pose and reopen the character. Verify the selections and restore the fitting stance. |
| Manage the profile | Link and unlink a D&D Beyond profile without losing local artwork, models or saved choices. |

## Boundaries and open decisions

Release 1.5 owns the website experience and the connection to the
existing workflow. Accepting artwork is possible before a fit is ready.
Use prepared inputs to demonstrate execution and expose manual preparation
honestly for new characters.

- [Release 2](RELEASE_2.md) tests fitting custom equipment from drawings
  and transferring the workflow to a second character.
- [Release 3](RELEASE_3.md) tests the experience with artists, explores
  generating missing views and adds hands-on pose editing and deeper review.
- [Release 4](RELEASE_4.md) tests automated reference annotation.

After trying the first three phases, decide which Inspector controls deserve
a permanent place in the main review screen. After trying equipment and
poses together, decide whether to save a combined display scene.
