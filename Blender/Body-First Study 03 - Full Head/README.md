# Stage 5 full-head review

Open **Zoth profile trial.blend** first. **Zoth validated head.blend** retains
the prior rear depth. These local files are editable candidates. The approved
body, generic skull checkpoint and earlier head studies remain unchanged.

[All stages](Comparison.jpg) · [Profile](Profile.jpg) · [Integrated body](Body.jpg)

## Results

Both candidates retain the armature and shoulder corrective. The comparison
shows skin only. Eyes, tusks and beard still need fitting and contact checks.

| Mean landmark distance (px) | Front | Side | Three-quarter | All 217 |
| --- | ---: | ---: | ---: | ---: |
| Release 1 skull | 17.31 | 17.76 | 24.05 | 19.23 |
| Transferred start | 10.31 | 9.75 | 18.38 | 12.33 |
| Full solver before anatomy | 6.75 | 6.63 | 18.94 | 9.98 |
| Validated full fit | 6.57 | 6.67 | 19.50 | 10.05 |
| Profile trial | 6.57 | 6.67 | 19.50 | 10.05 |
| Study 07 | 4.25 | 6.19 | 20.73 | 9.15 |

These are unweighted distances to shared targets on the 501 by 585 grid.
Study 07 retains its framing. The body cameras use its orientation and
registered scale with the previously calibrated eye-centering pan. Replaying
Study 07 reproduced the archived mean within 0.001 px. The three-quarter
portrait had zero fit weight in these passes but informed earlier work.
The landmark table excludes crown and ear contours. The three-quarter
rim error rose from 28.7 to 47.8 px in the full solver before anatomy.
The ear extends off-frame there. Review it independently of point scores.

The main visual gap is posterior projection. Seven profile rows at y=80
through 140 in 10 px steps sample the exposed skull above the ear. Targets
are the first warm skin pixels (R minus B above 15) in the profile crop.
A 17-value sweep of back depth from +0.8 to -0.8 favored the lower bound.
Mean absolute horizontal error fell from 79.3 to 16.0 px. Front crown
error rose from 4.3 to 9.2 px. Three-quarter crown error fell from
21.5 to 17.4 px, still above Study 07's 3.5. The nape has a small bulge.
The new jaw flares at the corners and narrows toward the chin. Study 07
has stronger muzzle and cheek definition. Revisit these before finalizing.

## Transfer and validation

Study 03's 85 parameter groups bind 166 keys. Transfer also included 80
supporting keys at fixed weights. Matching topology lets us apply relative
deltas at the registered scale. The facial mask extends forward below the
skull to include the chin, excludes helpers and fades out at the throat.
It differs from the earlier skull-only mask. Existing macro and neck
controls stay fixed. Full donor strength produced 10 new intersecting
pairs. A 5% ramp first found intersections at 80%. We used 70% to leave
room for the solver. The archived orthogonal objective, signed controls,
rim and landmark terms and regional recovery ran on the posed mesh.

The second pass adapts Study 07's six controls and regional objective.
Skull height can reach -0.45 to include the -0.30 starting value. It
reached that limit. The crown stayed within 5 px of the body target.
This pass prioritizes crown, lids and ear tips, which explains why point
error alone rises slightly. No eye drivers were generated without eyes.

Despite passing incremental checks, 33 triangles rotated over 90 degrees
relative to the original skull. A separate **Facial cage clearance** key
projects local triangles onto signed-area constraints. It moved 90 vertices
by at most 0.00238 Blender units. Leave it enabled on these candidates and
recheck it after changes. Both saved candidates passed rest and posed
head/neck cage checks against the starting skull with zero new crossings,
normal reversals or protected vertex displacement. The profile trial also
passed a separate 85-control response test, restored its fitted values,
and matched the original rig and nine cameras. This does not certify every
combination of controls, subdivided collisions or print readiness.

## Reproduction

Use Blender 5.3 in background factory mode with auto-execution disabled.
Work in a separate checkout or back up generated study outputs before a rerun.
The local source scenes and references are required. Each line below gives
the input, script and any arguments after Blender's double dash. Run from
the project root with this study folder as the output argument.

1. Release 1 body and skull → prepare.py → Transferred.blend.
2. Transferred.blend → tools/fit_orbit.py with
   `--full-head --body-fit --config tools/head_experiments/03-orthogonal-only.json "Blender/Body-First Study 03 - Full Head"`.
3. Full head.blend → refine.py → Zoth full head fit.blend → guard.py →
   Zoth validated head.blend.
4. Run compare.py on the validated head, then profile.py on that same
   input. Run compare.py with `--profile --fit-only` on Zoth profile trial.blend.
5. Run verify.py and Study 02's render_handoff.py on the profile trial.
   Run review.py with ordinary Python and Pillow to publish the local
   Inspector entry. Keep the two comparison JSONs, transfer, anatomy,
   guard, verification and depth reports alongside the scenes.

