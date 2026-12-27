# Nose and muzzle targets

Install MakeOrc-Muzzle.zip as an MPFB asset pack. Restart Blender, select the MPFB human, then open Model > MakeOrc. These eight symmetric sliders work independently of the jaw and brow packs.

| Target | At higher values |
| --- | --- |
| Nose bridge breadth | Spreads and slightly flattens the bridge |
| Nose tip projection | Extends the tip forward |
| Nose tip lift | Raises the nose base and tip |
| Nose wing flare | Spreads the nostril wings and rolls their upper edges outward |
| Muzzle projection | Carries both lips forward |
| Muzzle width | Broadens the mouth and adjacent muzzle |
| Muzzle side fullness | Adds depth to either side of the upper lip |
| Muzzle cheek fold | Emphasizes the diagonal transition from cheek to mouth |

The pack changes the standard MPFB skin surface. It does not reposition teeth, add tusks, or correct pre-existing lip intersections. Check the mouth after combining targets with expressions.

Build from the project root with `python assets/muzzle/build_pack.py PATH_TO_MPFB/data/3dobjs/base.obj`. Test with `blender -b INPUT.blend --python-exit-code 1 -P assets/check_targets.py -- assets/muzzle/MakeOrc-Muzzle.zip` on a selected, 0.1 import-scale human before applying the pack. This compares all 256 endpoint combinations on the control surface to their initial states. Intermediate values, posed geometry and other characters need separate checks.
