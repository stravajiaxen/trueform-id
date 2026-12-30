# Armor Study 02 — House Trueblood

[Open the editable candidate](House%20Trueblood.blend) · [Turnaround](Turnaround.jpg) · [Artwork and default kit](Comparison.jpg) · [Inventory and contacts](contacts.json)

**Review pending.** Does the complete suit read like Zoth before investing in finished plates, cloth, heraldry and rigging? This is an unarmed, static fitting-stance blockout. No anatomy stages reopened. The packed olive trial 2 on Study 08 C remains the approved base. Armor Study 01 remains the fallback.

## Inspect the scene

Use the **02 / House Trueblood** collection to hide the entire outfit or expand its children to inspect each assembly. R and L refer to Zoth. The child collections store suggested attachment bones. These are notes for rigging, not live constraints. Keep the rig in its saved pose. The gray values distinguish plate, edge, cloth, glove lining and leather. The chest bar and clasp reserve space for insignia. The cape is a hand-shaped surface. The hidden back, underside of the shoulder plates and cape folds are provisional design choices.

The inventory in contacts.json describes fitted objects in this scene. Source construction lives in build.py. Website inventory, transferable item assets and set switching are separate work. The garment and glove surfaces depend on this character. The ring, panel, trim and section builders are candidates for reuse.

## Construction and evidence

**Reference scale caveat.** The reviewer flagged a possible scale mismatch.
In the [equal-height comparison](Measurements/framing.jpg), each pair shows
unarmored then equipped. The 768 × 1024 and 1024 × 1536 originals have
different aspect ratios. At 500 px image height, crown to footwear measures
roughly 484 vs 474 px in front and 484 vs 475 px in profile. These visual
estimates include different footwear. Do not apply a global 2% body correction.
Before refining plate dimensions, check the equipped framing against exposed
head and ear landmarks, record residuals at the hands and floor separately,
and rescore both kits if the cameras change. Keep the approved body locked.

- Verified the approved parent hash. Measured the posed body in horizontal sections and used the bone positions for limb centers. The driver builds open shells with editable thickness, edge profiles, overlapping plates and independent trim. Glove liners copy the evaluated hand surfaces. All dimensions in the construction functions are millimeters.
- Locked anatomy, pose, body cameras and approved skin. Adjusted equipment sections by hand within the visible figure, using the wrist, belt, knees and boot tops as placement guides. No numerical optimizer or inferred rear reference. In the first revision the sleeve ends moved down 44 mm, the lowest tassets moved up 18 mm and their outer radius decreased 8 mm. The next revision pulled the bib forward up to 18 mm and adjusted the shoulder drape and toe closure. Trial 1 and Trial 2 keep the earlier scenes.
- Used separate orthographic cameras for upright front Draft 02 and right 01. Estimated framing from crown, centerline and floor. Front height 1.815 m, center X −0.036 m and Z 0.833 m. Right height 1.790 m, center Y −0.012 m and Z 0.845 m. The right framing shifted 60 mm after checking head placement. Both kits use the final settings. The artwork and stance differ, especially at the arms. Back and three-quarter views are inspection only.
- Reopened the saved scene and compared all 214,050 evaluated body vertices in world space. Maximum absolute coordinate change was zero in rest and pose. Blender reported a thumbnail cache write error. The saved scene reopened and rendered independently of that cache.

## Reproduce locally

From this directory with Blender 5.3, Python, NumPy, Pillow and Windows Segoe UI fonts, run the following. The driver replaces generated candidate files, so save artist edits under a different name.

    blender --factory-startup -b --python-exit-code 1 -P build.py -- --default
    blender --factory-startup -b --python-exit-code 1 -P build.py
    blender --factory-startup -b --python-exit-code 1 -P audit.py
    python review.py

The default run reads the existing Release 1 scene. The candidate does not import its equipment. Review uses the original images and rendered alpha. The intersection audit compares evaluated body and item surfaces, plus selected neighbors. It cannot detect every containment, measure minimum gaps or validate motion.


## Trial 3 review

Mean absolute error of the two outer edges at 12 hand-marked rows per view, in pixels at 333 × 500. [Raw samples](edges.json) list y, reference left/right and rendered left/right. This sparse comparison includes the cape and counts no internal contours. It cannot establish individual plate fit.

| View | Default | Trial 3 |
| --- | ---: | ---: |
| Front | 22.57 | 8.74 |
| Right | 28.14 | 10.39 |

The cape accounts for much of the improvement. The top two right-view rows regress against the default. The shoulder reads high and broad, the cape covers too much arm, the binding disappears into folds, and the tabard hangs forward in profile. Keep the rear design open for review.

24 collections contain 194 objects. 14 collections have at least one surface crossing the body, including liners and inward-facing parts of full shells. Inspect the collar and shoulder returns first. Trim open armholes and fit the coat and cuirass together. Check the glove against the left tasset, bracers against belt and pouches, and right elbow against cape. The bib and cuirass no longer have a detected surface crossing. Inspect the boot soles and glove liners before rigging. Recheck contacts after every layer change. Motion, grip, print strength and appearance remain unapproved. Do not derive a print mesh from this pass.

