# Texture Study 02 — Inverse skin color fit

[Fitted Blender scene](Fitted/Zoth%20-%20Olive.blend) · [Portraits](Portraits.jpg) · [Body comparison](Comparison.jpg) · [Turnaround](Full%20body.jpg) · [Reversed light](Light%20test.jpg) · [Hand](Fitted/Hand.png) · [Rest](Fitted/Rest.png)

The question is whether a render of the projected skin can match the artwork
more closely with the same geometry, lighting, camera, shader response and
color management. This branches from Texture Study 01 on the Study 08 assembly.
No anatomy stage reopened. The reviewer approved trial 2 with Study 08 C on 2026-12-29. The packed olive scene is the Release 1 equipment parent.

## Results

Trial 2 lowered the objective from 4.826 to 2.114. The saved atlas matches
trial 2 byte for byte. The face reads darker and less red. The temples,
hands and neck still show the original texture's limitations. All five
views improved in both robust loss and median patch error. Individual
patches vary. See [validation](validation.json) for the full breakdown.

| View | Role | Original median ΔE76 | Fitted median ΔE76 |
| --- | --- | ---: | ---: |
| Front portrait | Fit | 10.10 | 3.01 |
| Front body | Fit | 7.66 | 4.93 |
| Profile portrait | Check | 9.02 | 4.78 |
| Right body | Check | 4.56 | 3.75 |
| Back body | Check | 7.31 | 3.91 |

## Repeat the workflow

Run from the project root with Blender 5.3, Python 3.8, Pillow, NumPy and
SciPy from the existing Commanding Alignment environment. Start with the
saved [Study 01](../Texture%20Study%2001/README.md) scene, atlas, mesh.npz
and matching renders. Rebuild that study first if those inputs changed.
The command replaces this study's generated trials and fitted output.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
python 'Blender/Texture Study 02/fit.py' 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
python tools/test_skin_fit.py
```

The driver generates UV masks, measures the baseline, renders proposals,
saves the winner with a packed 3072 px texture, renders review views,
checks geometry and protected pixels and publishes Inspector comparisons.
The manual palettes in recipes.json are optional historical comparisons.
The solver starts from unity and reads none of those gains.

## How selection works

The [shared solver](../../tools/skin_fit.py) receives regional patch samples
and a renderer callback. Each patch contributes its median sRGB triplet
converted to D65 CIELAB. The error is the Euclidean Lab distance, ΔE76.
The objective averages sqrt(36 + error²) − 6 within each region and gives
head and body equal weight. This limits the influence of a bad patch.

The solver uses bounded least squares on log gains, with channel gains
between 0.55 and 1.45. The initial local model assumes proportional response.
Subsequent renders estimate channel sensitivity from observed changes.
The solver shrinks the search radius after a worse result and keeps the
lowest measured loss. Stop after four proposals, negligible gain change,
repeated proposals or less than 0.015 improvement on a new best.
The original run repeated a near-identical final proposal. A duplicate
check now skips it. [History](history.json) includes both attempts.

## Character inputs and limitations

[Regions](regions.json) contains Zoth-specific reference paths, manually
selected rectangles and fit/check assignments. The seven portrait and
twelve body samples use the front views. The profile, right and back are
reserved for checking gain transfer. All five already informed Study 01's
projection. These checks do not demonstrate transfer to unseen artwork.

The Blender adapter expects the Study 01 material, cameras, rig and lights.
It works on an 8-bit sRGB atlas. The mask adapter uses the known shorts
color and local mesh heights 1.400–1.545 m for a gradual neck blend.
For a new character supply its masks, matching cameras, reference patches
and render adapter. Avoid copying Zoth's absolute heights or shorts color.
The gains correct overall appearance under the review lighting. Existing
baked highlights, local mismatches and missing skin detail can persist.
Reversed lighting is a stress test only.

The [reopened file checks](Fitted/checks.json) cover the packed image,
mesh coordinates, transforms, hair and cameras in rest and pose. Pixel
tests protect the painted shorts and allow one code value of rounding
when replaying the gains. The shared tests cover Lab conversion, outlier
resistance, rejection of worse proposals and an already matching input.
