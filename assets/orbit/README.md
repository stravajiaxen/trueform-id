# MakeOrc Orbit

Build the local MPFB asset archive with Python and NumPy using the unmodified MakeHuman base mesh.

```powershell
python assets/orbit/build_pack.py "path/to/mpfb/data/3dobjs/base.obj"
```

Install MakeOrc-Orbit.zip as an MPFB asset pack and restart Blender. Find the nine bilateral targets under MakeOrc. Each runs from zero to one on standard base topology.

| Region | Controls |
| --- | --- |
| Lid | Upper reveal lifts the upper lid. Lower roll rounds the lower margin. Outer tilt raises the outer corner. |
| Crease | Glabella shapes the furrow between the brows. Brow arc sculpts the fold above the ridge. Outer eye shapes the temple folds. |
| Malar | Crest projects the cheekbone. Tear trough deepens the groove below the eye. Hollow recesses the lower cheek. |

The pack contains no Zoth preset. Check eyelid clearance against the character's eyes after combining targets. The study tests all eight endpoint combinations within each region independently on neutral and bearded Zoth skin.
