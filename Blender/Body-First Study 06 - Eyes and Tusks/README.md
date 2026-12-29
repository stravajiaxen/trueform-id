# Body-First Study 06 — eyes and tusks

Use [Eyes and tusks.blend](Eyes%20and%20tusks.blend) for Release 1 beard
work. The four objects in **Facial attachments** retain their materials
and editable transforms. Preview eye and Preview eye.001 follow eye.L
and eye.R respectively. Both mandibular tusks follow the jaw.

[Portrait comparison](Portraits.jpg) · [Contact details](Details.jpg) ·
[Saved-file checks](checks.json)

## Decision

Use the seated version for this expression. The initial eye transfer
showed iris through the lower lid. Sampling the skin below the aperture
moved each globe back 2.71 mm, leaving about 0.40 mm minimum sampled
cover in both rest and pose. The lids still show a narrow strip of iris
and pupil. The eyes sit deeper in shadow than in the artwork.

Both tusks meet the mouth corners. Contact with the skin is intentional
at the roots and ends below 48% of local tusk height. From ring 5 upward
the closest sampled surface vertex is 1.85 mm from skin. Neither tusk
crosses the MPFB dental guides. Minimum sampled distances are 3.37 mm
to the lower guide and 9.98 mm to the upper. These hidden guides are
proxies. No separate dentition was added. Measurements use model scale.

| Tip error in the original portrait grid | R | L |
|---|---:|---:|
| Front | 2.4 px | 4.5 px |
| Profile | 12.1 px | Occluded target |
| Three-quarter | 23.5 px | 39.1 px |

The far tusk peeks out in profile. The three-quarter placement differs
most from the painting. Preserve symmetric placement and the existing
mouth over chasing those tip targets. Recheck the silhouette with beard
coverage. No blink, moving jaw, expression transfer or print test was run.

## Method and reuse

The parent is Study 05 Transition. The donor is Head Review 07's Zoth
review head. Reuse its eye globes, iris materials and subdivided enamel
meshes. Discard donor eye animation data tied to the old coordinate frame.
Study 05 already includes tusk support at 0.301. Leave that key and all
other anatomy alone. No additional sculpt, camera adjustment or body fit.

[Shared placement functions](../../tools/attachment_fit.py) estimate
radius from the eye helper, determine the center from the lid margins,
sample cover by ray casting and transfer a root offset between paired
anchors. They assume a Z-up mesh facing negative Y and a spherical eye.
The Blender adapter handles parenting in rest space. Placement is computed
at build time. Refit after changing facial proportions.

[Profile](profile.json) records Zoth's mesh names, MPFB correspondences,
portrait picks and design choices. Central upper and lower margins come
first. The radius factor is 1.10, initial inset 1.4 mm and additional
setback bounded below 5 mm for 0.4 mm cover. The 48-vertex tusk rings
use 92% donor scale and a shared −0.035 radian X rotation. The transfer
uses the same paired mouth anchors as the earlier head finalizer. Tip
picks are manual diagnostics. No weighted portrait optimization was used.

## Reproduce

Use Blender 5.3 in background with autoexec disabled and a fresh process
per script. Run attach.py against Study 05 Transition in a fresh output
directory with the same study layout. It refuses to overwrite the result.
Run verify.py against the saved file. It compares both cages and level-2
surfaces with the parent in rest and pose. Coordinates match exactly.
All 363 prior keys, 163 bones and nine cameras passed preservation checks.

Run render.py on Transition for the first transfer and on the saved model
for the seated views. Run review.py with ordinary Python and Pillow for
the sheets. Initial previews used fewer samples and lower resolution.
Generated files stay local.
