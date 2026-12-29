# Release 1.5 — Character website

**Next on the [roadmap](README.md#release-roadmap).** Can a creator bring
artwork to Trueform ID, start a model and come back later to dress and
pose the same character?

The character is the thing someone saves and returns to. It can exist
with a name and a single sketch, long before it has a model. A new fit,
a change of armor or a different stance should never require a new character.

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
- Release 3 tests the experience with artists, explores
  generating missing views and adds hands-on pose editing and deeper review.
- Release 4 tests automated reference annotation.

Decide during design whether the first website runs locally or as a hosted
service, whether the Inspector shares its interface, and whether creators
also want to save a particular pose and outfit together as a display scene.
