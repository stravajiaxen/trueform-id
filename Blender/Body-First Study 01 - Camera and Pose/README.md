# Body-First Study 01 — Camera and Pose

The study starts with a new masculine MPFB base and the bundled default rig. It uses only the front, right and back unarmored 02 illustrations. The primary result is [Shared pose.blend](Shared%20pose.blend), with one set of editable bone rotations, both camera passes, and packed reference backgrounds. [Neutral MPFB base.blend](Neutral%20MPFB%20base.blend) provides the rest state as a separate file. The saved posed scene also supports the armature's Rest Position switch. Enable viewport overlays to see and edit the rig in Pose Mode.

![Unarmored references, original MPFB stance and shared fitted pose](pose-comparison.jpg)

## What was fitted

1. **Camera pass 1.** Fit one orthographic camera per reference on the neutral body. Front, right and back supply the nominal angles. Crown and sole set the vertical frame. Crown, neck and pelvis center provide horizontal anchors. Bounded yaw, pitch and roll stay close to the nominal views. Limb landmarks have no role in this pass.
2. **Shared pose.** Keep those cameras fixed. Fit the spine, neck, head, clavicles, upper arms, elbows, forearm twist, wrists, hips, knees and feet of the default MPFB rig. Use hand-estimated joint centers and segment directions, with weaker vertical constraints where differences in limb length could pull joints out of a natural stance. The visible right-side limbs supply the profile evidence. The first trial let the hidden far hand drift forward. The saved fit uses a soft left/right depth-symmetry prior for the partly occluded limbs. Foot contact proxies constrain the stance. The fingers use a light preset curl with a soft palm orientation prior. Individual fingers and joint centers hidden by clothing remain weakly determined.
3. **Camera pass 2.** Keep the resulting pose fixed and calibrate the same three cameras again. Add weak ankle framing observations after the stance is established. Final yaw offsets from the nominal directions are about +0.03°, −0.04° and +0.02° for front, right and back. The priors and the selected landmarks put the cameras close to their nominal orthographic directions. These observations do not uniquely determine the original image cameras.

Gender was set to 1.0 when creating the base. Its age, muscle, weight, proportions and height started at the MPFB defaults of 0.50. Every macro value and embedded shape-key coordinate was verified against the neutral file after reopening the saved posed scene. Both scenes retain the skin, helpers, weights and the default MPFB armature. Study 07 was used in the earlier characterization study and is independent of this model.

## Landmark evidence

Values are mean Euclidean distances in pixels on the original 768 × 1024 images. They include approximate joint centers as well as visible landmarks, and measure agreement with the annotations used in fitting.

| View | Neutral, camera 1 | Shared pose, camera 1 | Shared pose, camera 2 |
| --- | ---: | ---: | ---: |
| Front | 63.5 | 14.4 | 14.1 |
| Right | 53.7 | 14.4 | 13.9 |
| Back | 65.0 | 17.1 | 16.9 |

[Front overlay](landmarks-front.png) · [Right overlay](landmarks-right.png) · [Back overlay](landmarks-back.png) · [Measured residuals, camera values and bone rotations](fit-results.json)

Most of the improvement came from fitting the stance. The neutral base leaves the projected knees and ankle pivots about 30–39 px below the estimated reference centers. These residuals combine differences in fixed segment proportions and uncertainty in matching a rig pivot to the visible anatomy. The ankle targets are particularly approximate because of sandals and the heel outline. The right fingers also differ between views. Preserve these residuals as evidence for the later morphology pass and recheck the landmark definitions before using them as length targets. The first pass establishes a reusable stance and camera starting point.

The Blender rig evaluation agreed with the solver's forward kinematics to within 0.000001 scene units. Blender's independent camera projection agreed to within 0.001 px. Pose values are saved as native local bone quaternions. The model requires MPFB for subsequent native macro editing and rig refitting. Viewing and posing the saved Blender armature uses standard Blender features.

## Articulated hand refinement

[Shared pose - articulated hands.blend](Shared%20pose%20-%20articulated%20hands.blend) carries the fitted finger and thumb pose. The original fit used a fixed four-finger curl. The refinement fits base-joint flexion and spread for each finger, middle and distal flexion with a coupled distal angle, and thumb opposition and flexion. Only finger bones were changed. The wrists, rest of the body pose, cameras and MPFB keys were verified against the original fit. Front and back observations capture the inward curl and thumb placement. The profile adds landmarks on the visible right fingers, and a soft bilateral prior constrains the hidden hand.

![Reference hands, fixed preset curl and the fitted hand pose](hand-comparison.jpg)

Mean hand-landmark error went from 21.8 to 8.1 px in front, 9.2 to 7.2 px in profile, and 20.6 to 11.0 px in back on the original image grid. The fit brings the thumbs down and in and curls the fingertips toward the thighs. Some fingers remain more separated in profile than in the artwork. The close-ups show visible contours, while the fit works with bone tips and joint centers and keeps the base hand proportions. [Hand landmark picks and fitted angles](hand-fit-results.json)

## Macro fit

The [macro study](MACRO_PASS.md) starts from the articulated-hands scene, rechecks the knee and ankle picks, and evaluates the macro / pose / macro sequence in the same camera views.

## Reproduce

Run with Blender 5.3.0 and MPFB 2.0.18 enabled, from the repository root. The comparison sheet script uses Pillow. The source references stay under `References/`. The camera backgrounds in `Shared pose.blend` are packed for review.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$study = 'Blender/Body-First Study 01 - Camera and Pose'
& $blender --disable-autoexec -b --python-exit-code 1 -P "$study/create_base.py"
& $blender --disable-autoexec -b "$study/Neutral MPFB base.blend" --python-exit-code 1 -P "$study/fit_pose.py"
& $blender --disable-autoexec -b "$study/Shared pose.blend" --python-exit-code 1 -P "$study/render_review.py"
python "$study/make_comparison.py"
& $blender --factory-startup --disable-autoexec -b "$study/Shared pose.blend" --python-exit-code 1 -P "$study/fit_hands.py"
& $blender --disable-autoexec -b "$study/Shared pose - articulated hands.blend" --python-exit-code 1 -P "$study/render_review.py"
python "$study/make_comparison.py" --hands
```

With restricted write permissions, set `BLENDER_USER_RESOURCES` to a writable temporary directory and retain the installed `BLENDER_USER_CONFIG` and `BLENDER_USER_EXTENSIONS` paths. This lets MPFB write its log without touching the normal Blender profile.
