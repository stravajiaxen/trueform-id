# Image-only body fitting and the Mercer starting-body experiment

**Status.** The [shared image-only fitter](studio/README.md#fit-from-an-image-only-zip) runs by default, including the relaxed-hand starting pose. The proposed Mercer experiment asks whether a Collins-derived starting body changes the quality or speed of fitting **Mercer** compared with starting from neutral. Both Mercer runs should use the same version of the fitter.

The [Collins and Mercer studies](BACKLOG.md#image-only-human-fits) provide historical comparisons, including a useful failure case in Mercer's lower legs. Follow the [canonical fitting workflow](PROJECT_DIRECTION.md#canonical-fitting-workflow) and save new runs alongside the earlier studies. Keep Zoth Head Review 07 separate as a likeness benchmark.

## 1. Establish the evidence and common defaults

- **Hard-code an editable relaxed-hand pose first.** Start with arms naturally at the sides, slight coordinated finger flexion and relaxed thumbs. Check the pose from front, profile and three-quarter views. Apply it on ordinary image-only imports, including runs without finger annotations. Save the starting joint values so the fitter can regularize toward them. Use the same hand preset in both experimental arms.
- **Expose the automatic observations.** Use the existing body and face detectors and foreground masks. In the inspector, overlay source image, detected point and uncertainty, reference outline, and projected mesh independently. Show which points were directly detected, estimated from a mask, manually corrected or unavailable. Add hand crops and derive visible fingertip or hand-outline evidence there. A coarse hand endpoint alone provides little evidence of curl.
- **Measure direction as well as overlap.** Record crown-to-neck height and head-to-stature ratio, head axis, shoulder and pelvis levels, and joint centers. At matched heights along each visible limb, measure both edges, their midpoint and their separation. Use the profile for depth. Keep signed residuals in source-image pixels so a reviewer can see which way a contour needs to move. Discount rows where overlapping limbs obscure an edge.
- **Weight silhouettes by viewing direction.** The initial trial used 25% front, 25% back and 50% profile. The current fitter gives equal weight to front and profile and uses the rear outline as a check when the front is available. Flag a missing direction and report the effective weights. Keep landmark weights tied to visibility and uncertainty. Report raw per-view IoU and the historical unweighted mean alongside the weighted score. Apply both score definitions to the same saved masks when comparing methods.
- **Set tolerances before comparing starts.** Use the scoring-grid pixel size, source-resolution contours, landmark uncertainty and disagreement between aligned reference masks to set meaningful-change tolerances. Save the chosen tolerances with the run. Track 95% overlap as an experimental target. Judge acceptance using local residuals and anatomy as well as IoU.

## 2. Fit and lock the broad body

1. **Calibrate cameras and initialize shared pose.** Use midline, crown, neck, pelvis and floor for camera framing. Fit one pose across all views using segment directions, visible joints and floor contact. Recalibrate once with that pose held fixed, then freeze the cameras. Mirror and align the rear outline against the front in the calibrated frame. Record agreements and conflicts before changing body shape.
2. **Run one complete broad cycle.** Fit global muscle, weight, proportions and height. Revisit segment lengths and shared stance, including pelvis, knees, ankles and foot contact. Fit gross head height, width, depth and neck placement. Set shoulder pivots, clavicle angles and breadth, then torso and limb widths and depths. Allow enough regional volume to evaluate the outline fairly. Rescore the complete body after these interacting changes.
3. **Protect head posture and hands explicitly.** Penalize drift of the projected head axis from the reliable target-image orientation, with a smaller penalty on changes to neck and head rotations from the initialized pose. This catches tilt introduced by the spine as well. Use front/back views for roll and cranial width and profile for pitch and depth. Discount unreliable ear, hair and beard edges locally and retain raw full-head overlays. Regularize digit rotations toward the relaxed preset, allowing clear hand-crop evidence of a fist to overcome that preference.
4. **Resolve structural disagreements using the images.** For a disputed knee, verify anatomical side and compare the mirrored outlines, thigh/shin centerlines, detected joint and hip-to-ankle chain. Give a visibly misplaced or occluded detection less weight. Use profile to check flexion and fore–aft position. If credible outlines conflict, inspect masks and camera alignment, record the uncertainty, and review the best shared stance. Reopen a camera only on specific evidence and recheck all dependent projections.

**Broad lock criteria.** Reliable joint centers and segment directions agree within the recorded tolerances. Soles meet the floor. Head scale, tilt and neck placement pass their own checks. Major lengths, joint angles and gross head size have stabilized across complete cycles. The remaining contour errors are local enough for the fine controls to explain. For example, matching calf centerlines with excess width points to contour work. Increasing centerline drift toward the ankle calls for another look at stance or length. Review any saturated control whose region still shows a corresponding error.

## 3. Refine contours and verify the character

With cameras, major-joint pose, segment lengths, shoulder pivots and gross head proportions locked, let reliable silhouettes drive the fine loop. Reconcile trapezius slope, deltoid cap, torso transitions, arm volume, calves, ankles and feet. Refine digit curl from visible hand evidence. Keep joint alignment, head axis and contact within their broad-fit tolerances. Check the shoulder in rest and posed views, including three-quarter inspection. Verify protected geometry, floor contact, new cage crossings and normal reversals against the parent.

| Loop rule | Decision |
| --- | --- |
| First trial budgets | Allow up to four complete broad cycles and three complete fine cycles. Record the baseline and each completed cycle. |
| Meaningful improvement | Save the best valid checkpoint. Continue while the phase has unresolved work and budget remains. |
| Change within tolerance | Stop for convergence and retain the best valid cycle. Assess improvement over a full cycle so a temporary width error after a length adjustment can recover. |
| Regression beyond tolerance or failed geometry/contact check | Restore the best valid checkpoint and end the phase. Record the affected view, region and control changes. |
| Cap reached | Retain the best valid checkpoint and report the remaining residuals. A stalled or capped broad fit with a failed lock criterion goes to review. |

If fine fitting reveals a misplaced joint, branch from the broad checkpoint, reopen the implicated controls and recheck the dependent regions. Once the body passes review, fit facial likeness in separate portrait cameras. Reproject the detailed head in the frozen body cameras to verify scale, tilt and neck continuity. Record the accepted editable character before fitting equipment.

## 4. Derive a lightweight Collins starting body

Run the completed common fitter on Collins from neutral. Review how much it already fixes at the shoulders, hands and head before adjusting defaults. Make a small manual pass on transferable body controls only where there is a visible, repeatable discrepancy. Save control deltas and comparison views after each pass. Stop once gross proportions, shoulder placement and limb volumes make a plausible initializer, or a further pass yields no meaningful broad improvement. Detailed Collins likeness is outside the stopping criteria.

Save the resulting editable preset with its parent and manual changes. Transfer body-shape values only. Mercer supplies its own cameras, observed head axis, shared pose, portrait identity and texture. Keep the common relaxed-hand preset and regularization identical for both Mercer runs. Freeze the Collins preset before looking at the comparison results.

## 5. Fit Mercer twice and make the review decision

| Run | Initial body | Everything shared |
| --- | --- | --- |
| A | Neutral MakeHuman/MPFB body | Mercer images and extracted observations, hand pose, camera-calibration procedure, controls and bounds, regularization, weighting, tolerances, solver settings and cycle caps |
| B | Frozen Collins-derived body | Same as A |

Run the normal entry point from each start. Save camera parameters because initialization can affect calibration. Compare each run at initialization, broad lock, fine completion and final head reprojection. For each checkpoint report weighted and per-view IoU, signed regional contour errors, knee and ankle alignment, floor contact, head dimensions and tilt, shoulder slope and hand curl. Include solver evaluations and completed cycles, lock failures, saturated controls and geometry checks. Inspect the overlays for residual Collins-specific proportions, particularly around Mercer's legs and shoulders.

Prefer the Collins preset for this workflow if it yields a better valid Mercer fit, or reaches equivalent quality with less fitting work. If the starts trade gains across regions, record the tradeoff and retain both candidates for review. One comparison establishes what happened on Mercer; broader use of the preset can be tested on subsequent characters.

Keep implementation changes in separable Git commits and preserve run settings, editable checkpoints and comparison evidence with each study. Update the backlog handoff when a review decision or checkpoint changes.
