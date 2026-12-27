# MakeOrc lower face and ears

Build with `python assets/lower_face/build_pack.py PATH_TO_MPFB/data/3dobjs/base.obj`. Install MakeOrc-LowerFace.zip as an MPFB asset pack. Restart Blender, select a standard MPFB human and open Model > MakeOrc.

| Region | Controls |
| --- | --- |
| Chin | Length stretches the lower chin and moves its underside slightly forward. Forward adds more projection. Taper narrows the bottom. |
| Outer ears | Helix sweep moves the tips back, inset draws them toward the head and lower drops their height. The displacement blends through the surrounding ear base and temple. |
| Lips | Upper and lower roll add projection independently. Seam compression reduces separation. Corner lift adjusts curvature. Span broadens the mouth. |

These symmetric targets move the skin of the standard MakeHuman mesh. They do not relocate teeth or change rig bones. Check the fit of facial hair, accessories and mouth poses after large changes. These are additive targets. Slider limits depend on the other morphs already in use.
