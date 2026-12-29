# Zoth head print trial 01

Import `Zoth Study 07 - Head Print.stl` with millimeter units at 100% scale.
The upright head is **101.6 mm (4 in)** from the flat neck cut to the crown.
The footprint envelope is **78.64 × 74.68 mm**.
The separate `Zoth Study 07 - Head Print.blend` contains the baked print mesh
with scene units set to millimeters.

## Bambu Lab A1 mini

The model fits the A1 mini's 180 × 180 × 180 mm build volume. [Bambu Lab technical specification](https://store.bblcdn.eu/s8/default/2579b71bf8d14b938507edd76253d5c8/A1_mini_TDS.pdf#page=1)

Start with the flat neck cut on the plate. For a first pass with a 0.4 mm
nozzle, try a 0.16 mm layer profile and preview the layers with supports
enabled. Check the underside of the beard, the ear tips, both tusks, and the
chin and jaw for islands or short unsupported paths. Keep support contact
off the front of the face where possible. Check the first-layer footprint
and add a brim if the neck needs more adhesion. Inspect tusk and ear-tip toolpaths
before printing, and compare those features and the beard silhouette to the
[Study 07 renders](../Head%20Review%2007%20-%20Anatomy%20Refinement/) afterward.

## Geometry changes

The trial starts from the finalized Study 07 head with the fitted shape keys,
render subdivision, eyes, and reseated tusks evaluated. The shoulders are
removed and the neck section extends to a flat base below the beard. The hair
curves supply a solid beard envelope for FDM. The head, beard, eyes, and tusks
are fused at 0.32 mm voxel resolution and lightly smoothed. These operations
can soften fine strands, tips, and narrow creases. The source scene is read
as input.

The exported mesh has one closed shell with 627,470 triangles, consistent
winding, and no detected non-adjacent triangle intersections on the curved
surface. All 635 sampled cross-sections of the STL at 0.16 mm spacing produced
closed contours. This checks mesh sections. Bambu Studio toolpaths and
physical print results are pending.

Run `prepare_print.py` in Blender 5.3.0 with the finalized Study 07 scene
open in background mode. Pass a fresh output folder after `--`.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
& $blender --factory-startup --disable-autoexec -b 'Blender/Head Review 07 - Anatomy Refinement/Zoth review head.blend' --python-exit-code 1 -P 'Blender/Head Print Trial 01/prepare_print.py' -- 'Blender/Head Print Trial 02'
```
