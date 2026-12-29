# Body-First Study 08 — Hands

[Hand comparison](Hands.jpg) · [Before and after](Before%20and%20after.jpg) · [Front, right and back](Full%20body.jpg) · [Rest](Rest.png) · [Blender](Unarmored%20Zoth.blend)

**Step 6 passed on 2026-12-29.** The reviewer approved candidate C with the fuller fingers and the Texture Study 02 coloration. The reviewer was comfortable retaining
the Study 07 beard and questioned hand size. Stage 4 reopened locally from
the accepted [shoulder body](../Body-First%20Study%2001%20-%20Camera%20and%20Pose/Stage%204%20review/Shoulder%20trial.blend).
Study 07 and the independent Head Review 07 remain untouched.
[Hands.blend](Hands.blend) is the revised body before downstream replay.

## Review recommendation

Prefer C for the broader palms and fuller taper into the wrists. The fingers
still separate more than in the profile art, and the thumb gap remains visible.
The hand in profile hangs farther back than the reference. The fingertips
end within 2.1 px in front and profile but extend about 8–11 px below the
back reference. Keep pose and finger matching out of this decision. Check
the thumb bases again with the axe and gauntlets. No grip, motion or print
clearance is certified.

| Mean absolute span error, px | Front | Right | Back | All 70 rows |
| --- | ---: | ---: | ---: | ---: |
| A · Original | 20.63 | 12.28 | 17.16 | 17.57 |
| B · Uniform 13% | 15.70 | 5.85 | 12.06 | 12.27 |
| C · Regional | 9.99 | 4.56 | 6.69 | 7.58 |

Front and back include both hands. Profile includes the visible right only.
Mean absolute edge error dropped from 10.52 to 8.41 px. Width improves
more than alignment. These are in-sample errors on hand-picked outlines,
not estimates of accuracy on new images. See [measurements](measurements.json)
for the manual picks, every signed span residual, endpoints and controls.

## Method and limits

The arm and leg wrappers share Study 01's fixed-region fitter. Its cross
sections and limb selectors work for body reconciliation. The generic arm
mask excludes most fingers and its stock controls protect the hands.
This adapter reuses the shared camera, scanline, contact and normal checks
and measures the whole outer envelope across disconnected finger spans.
The native MPFB hand scale and finger diameter endpoints on this fixed rig
introduced 145 and 119 new posed cage pairs respectively. This tests full
positive targets only. The comparison uses a tapered, wrist-centered
uniform scale for B and independent axis scales for C.

Zoth-specific inputs are the unarmored 02 front, right and back, 768 × 1024
picks, distal arm mask, world axes, wrist pivots, bounds and frozen pose.
The width loss uses sqrt(error² + 25) with the last four rows weighted
0.35 for uncertain finger overlap. Add 0.4 times mean absolute edge error
and 0.55 times absolute fingertip error per view and side. Compare uniform
4–16% against two coordinate sweeps over the regional grid. Use the same
settings bilaterally. Reject new cage pairs, normal reversals or protected
drift. The search selected the upper bounds for wrist expansion (28%),
profile palm span (22%), frontal palm span (38%) and vertical extent
(12%). The fingertip region backs off frontal expansion by eight percentage
points, the lower bound. These are field coefficients applied about the
wrist in pose, not bone lengths. The solution is bounded, with residual
narrowness and no claim of a global optimum.

Three small axis probes measure the skinning response at each affected
vertex. Inverting that response transfers the posed change to one editable
rest-space key, **Hands - palm and wrist volume**. Set it to 0 for the
original shape or 1 for the candidate. No edits to finger rotations,
rig, topology, cameras or macros. The key is calibrated to this pose.
Recheck joint alignment before using a different pose.

## Body checks

The [163 original rows](body-check.json) improved from 4.50 / 5.58 / 4.49
to 4.01 / 5.08 / 4.19 px in front / right / back order. No displacement
outside the local mask. The same 188 scoped posed cage pairs remain
(99 thumb-base and 89 upper-arm pairs in the parent audit), zero in rest.
The separate hand-area subdivision level 1 check retained its 183 posed
pairs and zero rest pairs. Neither check found new pairs or normal reversals.
[Posed](C-posed.png) and [rest](C-rest.png) three-quarter views show the
body before head replay. The near image edge clips one resting fingertip
in the three-quarter view. Use the assembled frontal rest render for extent.

## Replay and reproduction

Use Blender 5.3 with factory startup and auto-execution disabled, the installed
MPFB target data, and Python with Pillow. Work in a fresh local copy with
the earlier scenes, references, archives and recipes available. Use the
project root as working directory. The replay script copies dependencies
into run-control and run-hands, preserving the relative paths expected by
the historical scripts. The shoulder filename in each private tree is an
input slot. The hands tree receives Hands.blend there.

1. Run fit.py on Shoulder trial.blend. Run body_check.py and render.py
   separately on Hands.blend. Run sheet.py with Python.
2. Run python replay.py control and python replay.py hands using the script
   path in this study. Both repeat the saved skull settings, full-head solve,
   guard and profile trial, regional solve, selected vault and nape deformation,
   attachment placement and beard build with saved donor roots and recipe.
   The skull basis and fitted coefficients are reused. Cameras, pose, macros
   and earlier body regions stay frozen. The original contour-only skull
   alternative still fails its normal check and is excluded.
3. Run verify.py in a fresh background Blender session, then run finish.py
   --render with Python. The [comparison](comparison.json) checks both
   branches against Study 07. The [attachment and hair checks](checks.json)
   use the saved revised assembly. The large scenes and renders remain local.

The control reproduced Study 07 exactly in the compared arrays. On the
revised assembly the enabled key reproduced the intended local cage change
(maximum 34.45 mm at model scale). Turning it off restored the original
cage and level 2 surface in rest and pose with zero measured drift.
Both replays matched rig, cameras, prior key values, eyes, tusks and all
86,808 strand paths. The facial mean stayed at 8.07 px over 217 landmarks.

The per-stage scripts depend on fixed directory names, archived donor data
and specific source sections in the shared measurement scripts. The replay
covers this character and this topology. A portable replay still needs
explicit input and output paths and independent measurement imports.
