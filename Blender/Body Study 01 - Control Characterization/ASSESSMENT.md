# Trueform ID — Body Study 01

## Initial assessment

The accepted Study 07 scene is a viable starting point for a slider-only body experiment. It contains the full, unrigged MPFB skin from crown to soles, including hands and feet, in the original modeling stance. MPFB recognizes the mesh and its native modeling properties work. The limiting factor is which deformations preserve the already fitted head. The pilot found one promising shoulder control and several whose names understate their effect on the head.

![Study 07 full-body baseline](baseline-overview.jpg)

[Front](baseline-front.png) · [Right](baseline-right.png) · [Back](baseline-back.png) · [Three-quarter](baseline-three-quarter.png) · [Camera matrices](baseline-cameras.json) · [Reference overview](reference-overview.jpg)

### What is actually in the scene

- `Zoth MPFB` retains 19,158 cage vertices and 18,486 faces. The `Hide helpers` modifier exposes the 13,380-vertex skin group. `Review subdivision` uses level 1 in the viewport and level 2 for rendering. There is no armature or linked library. The object transform and scene units come from the earlier head framing workflow. This study uses crown-to-sole height as a normalization unit and leaves physical standing height undecided.
- The scene contains 300 deformation keys plus Basis, with 198 deformation keys above the audit's activity threshold. The installed filenames and MPFB naming conventions account for 206 bundled-name keys, 14 encoded macro keys, 70 keys matching user target names and 10 scene-specific or renamed keys. Name matches describe likely provenance. Use the embedded coordinates, relative-key bindings and weights when reproducing the accepted model.
- Stored macro values match the original preset, including muscle 1.00, weight 0.69, proportions 0.59, height 0.50, age 0.76 and gender 1.00. Of the preset's target weights, 54 differ in Study 07. Additional keys include the fitted cranial vault, lip clearance and tusk support, jaw and mouth controls, and Study 07 ear-tip and socket fields. The original preset alone cannot reconstruct this scene. Existing neck width is already 0.95, neck depth 0.82 and neck vertical decrease 0.38.
- The approved head is the upper part of the continuous skin. The two lower tusks and beard are parented to the body object. The eye proxies are separate unparented meshes with location drivers tied to the Study 07 socket and skull controls. Those drivers do not follow an unrelated body-slider change. No separate conventional dentition objects were found in this scene. Verify the visible mouth and any tooth geometry on the skin along with the separate tusks.
- Blender 5.3.0 build `02f0899d78e3` and MPFB 2.0.18 are installed. MPFB has no configured standalone MakeHuman data root, and a separate MakeHuman installation did not appear in the application registry or standard directories checked. MPFB's bundled MakeHuman topology and targets are the verified test environment.

### Available controls

[Scene audit and installed inventory](scene-audit.json) records every bundled and user target path, the stock slider definitions and signed target bindings, embedded key names and values, and the scene's object and modifier inventory. There are 1,258 bundled target files across body, head, macro and expression families. A target file is a deformation component. A UI slider can mix several files or select between opposite files.

| Region | Bundled controls to characterize |
| --- | --- |
| Height and overall proportions | Height and proportions macros. Segment length and height targets for arms and legs. Measure effects on soles, hip and shoulder landmarks, and head size separately. |
| Weight and muscularity | Weight and muscle macros, plus regional muscle, fat, scale and circumference controls. Muscle already starts at its maximum. |
| Neck and trapezius | Neck width, depth, length, nape depth, circumference and translations. Evaluate relative contributions from nape, shoulder-muscle and back targets. A dedicated trapezius slider did not surface in the inspected body families. |
| Shoulder breadth and shape | Shoulder distance, upper-arm shoulder muscle and upper-arm horizontal/depth scales. Shoulder distance and cap development require separate measurements. |
| Chest, rib cage and back | Pectoral and dorsal muscle, torso width/depth/height, V-shape, chest and underbust measures, and nape-to-waist distance. Measure the response of the lower ribs and the chest together. |
| Waist, abdomen and pelvis | Waist circumference, stomach tone, waist-to-hip distance, hip scales and translations, buttock volume and pelvic tone. |
| Arms and hands | Upper/forearm muscle, fat, cross-section and length, wrist circumference, hand and finger size, finger spacing and hand translation. |
| Legs and feet | Thigh/calf muscle, fat, scales and circumferences, knee/ankle circumference, valgus, leg height, and foot size and translation. |

The user target directory contains 33 targets from the Animal, Cheek, Ears and Nose packs and 48 in the local MakeOrc pack. The installed extensions found here are head-oriented. The existing scene-only deformations also serve the accepted head. There is no verified independent installed control for trapezius shape, segmented abdominal definition or arbitrary skeletal joint locations. Test whether combinations of stock controls give an adequate result before treating any of those as development requirements. The segment-length morphs can change limb geometry in the neutral stance. Rig joint placement and pose behavior are separate checks on a later rigged copy.

### Pilot on native MPFB sliders

Each row starts with a fresh reload of Study 07. The script sets actual MPFB properties with refit, symmetry and zero-key pruning disabled. The bilateral shoulder control sets both sides explicitly. It compares corresponding level-2 evaluated skin vertices. The provisional head region is baseline local Z ≥ 0.65. The transition band is 0.54 ≤ Z < 0.65. The final head check needs anatomical vertex sets because a height split can include nape skin and miss lower features.

Distances are parts per thousand of baseline stature. Head residual is peak point displacement after a single best-fit rigid alignment allowing translation and rotation. A value of 1 is 0.1% of stature.

| Native control | Setting | Peak skin motion | Peak raw head motion | Peak rigid head residual | Peak transition motion |
| --- | --- | ---: | ---: | ---: | ---: |
| Shoulder distance | 0 → 1 | 14.720 | 1.207 | 1.207 | 14.720 |
| Torso V-shape | 0 → 1 | 15.784 | 4.395 | 4.395 | 15.784 |
| Shoulder muscle, both sides | 0 → 1 | 8.688 | 0 | 0 | 8.688 |
| Neck width | 0.95 → 1 | 0.330 | 0.330 | 0.330 | 0.312 |
| Height macro | 0.50 → 0.75 | 198.342 | 198.342 | 14.962 | 182.129 |
| Weight macro | 0.69 → 0.79 | 7.490 | 7.473 | 6.974 | 7.490 |
| Muscle macro | 1 → 0.75 | 12.323 | 6.136 | 5.723 | 8.352 |
| Proportions macro | 0.59 → 0.75 | 6.184 | 0.276 | 0.276 | 6.184 |
| Weight macro, same-value reapply | 0.69 → 0.69 | 0 | 0 | 0 | 0 |

[Pilot settings, changed keys, and measurements](pilot-controls.json)

The native slider setters successfully loaded stock shapes that were absent from Study 07. Bilateral shoulder muscle left every vertex in the provisional head region unchanged at the tested setting. The shoulder distance and V-shape endpoints moved vertices in that region, so hold those out of a strict pass until the anatomical sets distinguish head movement from neck movement. Height moved the head centroid up by about 18.8% of baseline stature and left roughly 1.5% of stature in peak non-rigid head change. The eye, tusk and beard object origins stayed fixed during that change. Reapplying the stored weight through its native setter was a geometric no-op under these settings. The first pass should hold the macros fixed and evaluate regional controls.

### Preliminary read against the artwork

The field to improve is mostly the distribution and definition of mass. The baseline already has a broad torso, tapered waist, substantial thighs and a thick upper neck. The unarmored front emphasizes a fuller deltoid cap and upper chest, more distinct upper-arm and forearm mass, and a sharper abdominal and oblique transition. The back emphasizes trapezius and lat structure, rear deltoids, and stronger calf bellies tapering into the ankle. The profile suggests more chest projection and clearer separation of the chest, abdomen and upper arm. Avoid treating shading, skin texture or generated muscle striations as measured surface displacement.

The stance is the largest obstacle to a direct silhouette score. The model's arms are held out with the hands forward. The reference arms hang near the torso and mask much of the rib cage, waist and hip in profile. Shorts obscure the hip crease and upper-thigh boundary, and sandals affect the floor and foot outlines. The front and back may describe different widths at corresponding levels. The upright armored pair supplies standing proportion and character continuity, especially head-to-stature and gross silhouette. Armor, cloak and boots affect the visible breadth and cross sections. Use exposed landmarks and confidence bands rather than averaging inferred anatomy from all views.

## Proposed experiment

1. **Lock the baseline and the head test.** The canonical close-up governs head geometry. Keep the Study 07 head parameter values and its placement fixed in the first body fit. Record source and target hashes and annotate fixed vertex sets for face, skull, jaw, ears and lids, with the mandible-to-neck and nape transition tracked separately. Measure repeatability at cage and render subdivision and use it to set numerical tolerances. Compare corresponding vertices in the baseline coordinate frame for acceptance. Use a shared rigid alignment with no scale as a diagnostic to distinguish movement from shape change. Check facial landmarks, eye-to-lid gaps, tusk-root contacts, tooth clearance and beard seating. Check the transition for seams, inversions and new crossings. Verify finalists in the original Study 07 cameras.
2. **Calibrate the body cameras against the accepted head.** Use reliable head landmarks where visible to estimate the projected angle, position and scale of the fixed model. Use the nominal view and other stance and framing cues for sparse views such as the back. Record head discrepancies that calibration leaves behind and flag ambiguous observations. Freeze the cameras before comparing body shapes. Annotate shoulders, elbows, wrists, pelvis, knees, ankles and support line where visible, with confidence-weighted outlines for exposed body segments. Test how much of the silhouette difference comes from stance. If a posing rig proves necessary, use an evidence copy with the same pose for each candidate.
3. **Characterize the controls on the actual mesh.** Sweep each relevant signed slider at its baseline, matched local steps and both legal endpoints when available. Link bilateral inputs explicitly. Measure deltoid and acromion breadth, chest and rib cage width/depth at fixed landmark-relative sections, waist and hip girths, upper-/lower-limb lengths and circumferences, and projected outline distances. Record the response on the protected regions and the transition. Use the matrix of local derivatives to identify redundant controls, then test important combinations and macro dependencies against full geometry. Keep raw deltas, range endpoints, key weights, affected regions and interaction results with the run.
4. **Fit a limited head-safe subset.** Start with regional controls that pass the anatomical and attachment checks. Establish limb and torso proportions, then fit regional mass and silhouette. Test a small hand-picked profile and a bounded solver with the same observations, cameras and starting mesh. Finish with a joint pass over the selected body controls while the head stays locked. Reuse the existing observation loss and experiment record utilities where they suit the body evidence. Gate each finalist on the evaluated head and neck checks. Save the editable shape-key stack and native slider values in a new study file, along with fixed-camera comparison renders and residuals by region. Evaluate three-quarter coherence and armored continuity visually.
5. **Use residuals to choose the next study.** Report where the available sliders plateau or where a desired change always brings head drift. If local controls leave meaningful gaps, use those gaps to prioritize a follow-up on localized neck/shoulder morphology or a body-to-head preservation method. Keep those interventions outside this first slider-only result.

## Reproduce this assessment

The source scene SHA-256 is `6d820f16250d76aa3f1c24bd5a702205f441a79b05dfb16d5949d4c36cd536cb`. The original preset SHA-256 is `db8bb24419b8e31d82c21704b5b3ccf0aed848c3f980c39bbdde91fd6006922`. These scripts read the accepted scene and write only assessment outputs. Run from the project root with MPFB enabled in Blender preferences.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$source = 'Blender/Head Review 07 - Anatomy Refinement/Zoth review head.blend'
$study = 'Blender/Body Study 01 - Control Characterization'
& $blender --disable-autoexec -b $source --python-exit-code 1 -P "$study/audit_scene.py"
& $blender --disable-autoexec -b $source --python-exit-code 1 -P "$study/probe_controls.py"
& $blender --factory-startup --disable-autoexec -b $source --python-exit-code 1 -P "$study/render_baseline.py"
```

In the restricted workspace, MPFB's first startup failed when it tried to open its regular log file for writing. The audit and pilot used a temporary `BLENDER_USER_RESOURCES` and retained the original `BLENDER_USER_CONFIG` and `BLENDER_USER_EXTENSIONS` paths to read the installed preferences and targets. Study 07's archived objectives also replayed at 459.222049 and 224.726015.
