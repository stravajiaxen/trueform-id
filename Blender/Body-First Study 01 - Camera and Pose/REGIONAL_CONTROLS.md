# Body-First Study 01 — Regional MPFB controls

Use regional fitting passes on the macro result. Group controls by their measured effects. Keep enough observations outside each active region to catch changes that spill across a joint or a shared contour.

## Probe setup

[Macro fit.blend](Macro%20fit.blend) supplies the pose, cameras, and macro settings. The probe sweeps 20 stock sliders at −1, −0.5, +0.5, and +1 through MPFB's modeling properties. It moves bilateral controls together. Every sample uses MPFB to refit the default armature to the changed rest mesh, then evaluates the saved local pose rotations. Each single-slider sweep restores the baseline before the next control. Four paired trials compare the response at +0.5 on both sliders with the sum of their individual +0.5 responses.

The [response data](regional-probes.json) records signed changes in the 40 sampled outline widths, joint landmark shifts, segment length and foot support changes, and movement in a coarse upper-head band. Outline changes include both shape and changes in how the posed surface crosses a fixed image row. A flagged interval can merge with a neighboring outline. The response is specific to this character, stance, camera set, and point in the macro range. The sweeps produce measurements rather than a fitted replacement Blender scene.

## What the probes showed

| Fit block | Measured response on the macro base | Implication |
| --- | --- | --- |
| Chest and rib cage | Pectoral muscle at +1 added 17.4 px of profile chest depth and less than 1 px at the sampled shoulder and abdomen rows. Torso depth at +1 added 28.2 px at the chest and 7.9 px at the abdomen. Pairing them at +0.5 added 23.3 px at the chest, against a 33 px baseline gap. | Use pectoral muscle for a local correction and fit torso depth with abdomen constraints. |
| Shoulder girdle and back | Shoulder distance and torso V-shape at +1 each added around 30 px to the upper shoulder envelope and moved a shoulder joint about 14–15 px sideways. Deltoid muscle at +1 added 17.5 px at the same outline. Dorsal muscle at +1 merged the projected torso and arm outlines at one sampled row. | Consider shoulder width, cap development, and dorsal shape together. The macro model is already too wide at the upper shoulder row, so test both directions and review large lat changes visually. |
| Waist and pelvis | Hip depth at +1 added 39.1 px at the profile pelvis row and 30.7 px at the abdomen row. The waist circumference control also affected profile rib-cage depth. | Keep pelvic and abdominal depth in the same fit block. Give shorts-obscured observations less influence. |
| Forearms | Forearm muscle at +1 added about 10 px of front/back width against a 10–16 px gap. Positive forearm length moved the right wrist nearly 39 px in profile at its endpoint. | Resolve hand placement and length before fitting muscle. Forearm mass is a good local fit candidate. |
| Calves | Calf muscle at +1 added 13.3 px at the calf belly and 2.0 px at the lower calf. Horizontal calf scale added about 10.0 px at the belly and 11.0 px below it. Calf circumference added 17.0 and 6.7 px, respectively. | The macro model needs a fuller belly and a tighter lower calf. Favor the muscle control and measure multiple rows. |
| Leg lengths | The upper-leg-height slider at −1 moved the knee about 43 px upward. The lower-leg-height slider at −1 moved the profile ankle about 34 px upward. Both lifted the soles off the original ground line. | Re-establish ground contact when accepting a length change. Do not infer the change from a single knee or ankle pick. |

The forearm-muscle and calf-width pair was additive to numerical precision across the sampled outlines. Length and circumference on the same lower leg differed from their summed response by up to 1.1 px at +0.5. The tested chest and shoulder pairs were also close to additive at this amplitude, even where both sliders affected the same outline. This supports fitting in blocks with a short joint pass. The overlap matters mainly because several controls can explain the same discrepancy.

## Proposed fitting order

1. **Segment proportions and alignment.** Resolve credible upper- and lower-leg length changes and screen the arm lengths. Check the limbs against the revised knee and ankle picks, visible contours, floor contact, and wrist placement. Any material segment-length change warrants a pose check in the same cameras before adjusting regional mass.
2. **Torso and shoulder girdle.** Fit rib-cage depth, shoulder breadth, upper-back shape, and the neck transition as an overlapping block. Keep the waist in the objective and defer the head likeness to the canonical close-ups.
3. **Abdomen and pelvis.** Use the exposed torso contours to guide the waist and abdomen. Keep the pelvis targets lower-confidence where the shorts obscure the body. Check the side-view continuity against the completed torso block.
4. **Limb mass.** Fit upper arms and forearms with the shoulder already established. Fit thighs and calves against multiple heights so the solver can distinguish maximum width from taper. These blocks can be evaluated separately if their measured cross-effects stay small.
5. **Joint refinement.** Reopen the useful regional controls in a bounded pass against front, right and back together. Carry forward the length, alignment, and contact constraints and check each earlier fit for regression.

## Reproduce

Run from the repository root with Blender 5.3.0 and MPFB 2.0.18 enabled. The temporary user-resource setup in the [macro pass notes](MACRO_PASS.md) and the [camera and pose notes](README.md) applies in the sandbox.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$study = 'Blender/Body-First Study 01 - Camera and Pose'
& $blender --disable-autoexec -b "$study/Macro fit.blend" --python-exit-code 1 -P "$study/probe_regional.py"
```
