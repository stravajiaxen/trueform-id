# Brow and supraorbital ridge

This pack adds five symmetric shape targets to the standard MPFB human. Use MPFB's asset pack installer to load MakeOrc-Brow.zip, then restart Blender and select the basemesh. Open Model > MakeOrc. The jaw pack is optional.

| Slider | Effect |
| --- | --- |
| Ridge projection | Pushes the brow shelf forward above the eye socket. |
| Upper fullness | Adds volume between the upper ridge and forehead. |
| Outer sweep | Raises and spreads the outer brow toward the temples. |
| Inner press | Draws the inner ends down and slightly inward. |
| Center furrow | Creates a groove between paired raised areas over the bridge. |

Zero removes only that target. Existing forehead and expression keys still apply. Use small changes to inner press and projection when the subject already has deep-set eyes. These controls move skin, leaving eye proxies, hair and rigs unchanged.

## Build and check

From the repository root, pass the path to MPFB's standard OBJ to the builder. For testing, use a blend with a selected MPFB basemesh created at import scale 0.1, before adding the brow targets.

```powershell
python assets/brow/build_pack.py PATH_TO_MPFB/data/3dobjs/base.obj
blender -b INPUT.blend --python-exit-code 1 -P assets/check_targets.py -- assets/brow/MakeOrc-Brow.zip
```

The checker compares the active shape and neutral mesh against all endpoint combinations, looking for new nonadjacent intersections and reversed triangle normals on the control surface. It does not check every intermediate value, separate eyeballs or other rig poses.
