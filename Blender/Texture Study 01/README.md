# Texture Study 01 — Five-view skin projection

[Blender](Zoth%20-%20Projected.blend) · [Portraits](Portraits.jpg) · [Body comparison](Comparison.jpg) · [Turnaround](Full%20body.jpg) · [Relighting](Light%20test.jpg) · [Hand](Hand.png) · [Rest](Rest.png)

Can the fitted cameras recover useful skin color without changing Study 08?
This appearance branch starts at [Study 08](../Body-First%20Study%2008%20-%20Hands/README.md),
candidate C with the downstream head and beard. No fitting stage reopened.
Step 6 later passed with Texture Study 02 trial 2. The three-quarter portrait was reserved for visual review.
The portrait clay column uses the previous Study 07 render. The body comparison
uses the actual Study 08 parent. Studio materials and contrast also differ.

## Assessment

Keep for review. The front scar, brows and muzzle read well from three quarters.
The broad skin tone carries across the neck. A faint line remains near each
trapezius, detail fades at the temples and fingers, and some painted creases
and highlights stay put when the key light moves. Inspect the [first profile](First%20profile.png)
against the final right view. The second pass suppresses rim light and ankle
straps, extends the shorts over the outer thighs and softens the brow mask.
The dark shorts are painted directly on the UV map. Feet use inferred skin.

## Method and limits

The reusable part in geometry.py rasterizes depth and UV triangles with
barycentric coordinates. extract.py reads the evaluated subdivision-2 mesh
and five fixed orthographic cameras. project.py uses the 768 × 1024 unarmored
02 front, right and back and the aligned 501 × 585 Commanding front and side.
Hand-picked facial correspondences drive thin-plate spline sampling offsets.
The side hand uses an approximate horizontal correction. Depth, facing angle,
skin masks and neck height weight the views. Both sides sample the same
profile using absolute local X. The front scar remains asymmetric.

Zoth-specific choices include masks, hand offsets, a 1.438–1.503 m local
neck blend, warm RGB fallback (151, 106, 70) and shorts boundaries. A masked
local brightness estimate and view medians reduce lighting in sRGB. This is
an approximation. Sparse areas blend toward nearby UV samples and the palette.
UV neighbours can cross seams or fingers. [Weights](Confidence.png) exceed
0.10 on 53.3% of non-shorts UV texels, including mirrored samples. This
measures sampling support, not accuracy or 3D surface area.

[Checks](checks.json) compare the reopened scene with the parent in pose and
rest, including evaluated mesh coordinates, hair points, transforms and camera
settings. The packed [3072 px texture](Zoth%20Skin.png) matches the external PNG.
The saved scene uses the front camera. Use Material Preview or Rendered for
the shader. The rest and reversed-light tests run after saving.

## Rebuild from the project root in PowerShell

Use Blender 5.3 and Python 3.8 with NumPy, Pillow and the existing SciPy
installation under Commanding Alignment. Rebuilding replaces this study's outputs.

```powershell
$bl='C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$src='Blender/Body-First Study 08 - Hands/Unarmored Zoth.blend'
$study='Blender/Texture Study 01'
$env:OPENBLAS_NUM_THREADS='1'
& $bl --factory-startup -b $src --python-exit-code 1 -P "$study/extract.py"
python "$study/geometry.py"
python "$study/project.py"
& $bl --factory-startup -b $src --python-exit-code 1 -P "$study/build.py"
& $bl --factory-startup -b $src --python-exit-code 1 -P "$study/verify.py"
python "$study/review.py"
```
