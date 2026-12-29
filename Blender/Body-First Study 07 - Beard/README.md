# Body-First Study 07 — unarmored review

[Inspector](http://127.0.0.1:8765/?study=Body-First%20Study%2007%20-%20Beard&view=3d) ·
[Blender](Unarmored%20Zoth.blend) · [Portraits](Portraits.jpg) ·
[Full body](Full%20body.jpg) · [Rest](Rest.png)

**Step 5 complete. Step 6 awaits visual approval.** This is a first assembled
character for review. Preserve Study 06 as the bare attachment baseline.
The skin underneath the beard stays fixed. The profile reads as a connected
beard. The sideburns have a sharper upper boundary than the portrait, the
cheek line sits farther from the tusks, and the chin is rounder. The
three-quarter tusk mismatch from Study 06 remains.

## Reuse and limits

The historical Beard Study used fixed height and depth thresholds on
the old head, six-point tapered curves and an umber material. Head Review
07 supplied the actual 48,253 donor roots and material. Each root is
projected onto a donor triangle and transferred by its corner weights to
the matching Study 06 rest surface, then snapped to the target triangles.
This needs corresponding vertex order at subdivision 2. A different
topology needs another correspondence map or its own roots.

The [shared generator](../../tools/beard_fit.py) separates root placement
from strand shape. The first transfer left gaps on the cheeks. The
[recipe](recipe.json) adds a manually annotated band in the 501 × 585
profile grid, mirrored across X. Density and feathering control coverage.
A minimum outward growth component prevents converging strands from
disappearing into broad cheeks. Style settings cover length, chin width,
depth, lift, volume, taper radii, direction and waves. The 27 mm chin
setting, 10 mm sides, profile picks and color are artistic choices.
The band assumes a symmetric, Z-up head facing negative Y. This is one
character test. Coverage discovery from arbitrary images is still open.

Edit the **Beard** hair curves directly in Blender or change the recipe
and rebuild from Study 06. The object stores a copy of the recipe.
Regeneration replaces the generated output, including direct edits.
The hair follows the head bone rigidly. It does not follow changes in
expression or future jaw edits automatically.

## Checks and reproduction

[Saved-file checks](checks.json) found no change to the rest or posed
skin, eyes or tusks. No tested strand centerline segments crossed either
tusk. Nearest sampled points were 0.89 mm or farther away. The intended
root embed is 0.36 mm. Maximum distance to the corresponding skin anchors
was 0.36 mm in rest and 0.95 mm in pose, including embed and tangential
movement. These checks do not certify animation, strand thickness or
fabrication. The Inspector preview draws a quarter of the strands as
widened ribbons. Use the full-density renders for fine review.

Use fresh Blender 5.3 background sessions with autoexec disabled. Run
sample.py on Head Review 07's Zoth review head.blend, then build.py on
Study 06's Eyes and tusks.blend. Run verify.py and render.py on the
saved Unarmored Zoth.blend. Repeat render.py with `-- body` for the body
views. Run publish.py in Python with Pillow for the Inspector manifest
and sheets. The comparison uses archived first-transfer renders under
Transfer. To regenerate those, omit the coverage band, use 31 mm chin
length and disable the outward correction for that trial in a separate
working copy. The Blender files and render outputs stay local.
