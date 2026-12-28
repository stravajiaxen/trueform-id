# Detail controls

Open `Zoth detail controls.blend` and select `Zoth MPFB`. The additional targets are embedded under Object Data Properties → Shape Keys. The Blender text block `Detail controls.json` maps each control to its keys. When editing individual keys manually, match left and right and zero the opposite direction first.

For scripted use, import `controls.py` from this folder and call `controls()`. Each returned slider has a signed `value` between `minimum` and 1. Assigning a value updates both sides and clears the opposite direction. The four community targets start at zero and only accept positive amounts. No drivers are installed. The previous orbital fitter still uses its original control list.

To rebuild from the project root, use Blender with MPFB and the installed ear and cheek packs. The second command tests each direction at quarter strength against the orbital landmarks in memory and exits without saving.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
& $blender -b 'Blender/Orbit Study/Zoth orbital.blend' --python-exit-code 1 -P 'Blender/Detail Study/prepare.py'
& $blender --factory-startup -b 'Blender/Detail Study/Zoth detail controls.blend' --python-exit-code 1 -P 'Blender/Detail Study/controls.py'
```

## Three-view fit

Run these commands from the project root after preparing the controls. Keep the input copy for later passes.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$study = 'Blender/Detail Study'
& $blender --factory-startup -b "$study/Zoth detail controls.blend" --python-exit-code 1 -P tools/fit_orbit.py -- --detail "$study"
& $blender --factory-startup -b "$study/Zoth detail fit.blend" --python-exit-code 1 -P "$study/groom.py"
& $blender --factory-startup -b "$study/Zoth detail fit.blend" --python-exit-code 1 -P "Blender/Orbit Study/verify.py"
& $blender --factory-startup -b "$study/Zoth detail fit.blend" --python-exit-code 1 -P "Blender/Orbit Study/render.py"
python "Blender/Orbit Study/compare.py" --detail
```

The groom step regenerates the beard on the fitted jaw with the original seed and length settings.

The detail mode uses the 42 landmark rows and rim traces in Orbit Study with fixed cameras. It fits 77 controls, including the 36 detail controls. The saved starting weights anchor regularization. Opposing directions are mutually exclusive. The step field in results.json records the initial regional backoff before individual control adjustments. The sliders field holds the actual starting and final weights. The geometry checks cover skin self-intersections and base triangle orientation. They do not test contact with the separate tusks, eyes or beard.

Mean Euclidean errors in pixels on the 501 × 585 grid include mirrored front observations. Ear rim errors are separate horizontal distances. These are in-sample measurements of the hand-marked targets.

| Observations | Orbital | Detail |
| --- | ---: | ---: |
| All 153 | 11.05 | 10.69 |
| 59 from new landmarks | 11.43 | 10.81 |
| Front | 5.56 | 5.48 |
| Commanding | 19.28 | 17.95 |
| Profile | 12.31 | 12.51 |

## Jaw width and mouth curvature

Run the following after the groom step to create a separate neutral copy and optional MPFB target pack.

```powershell
& $blender --factory-startup -b "$study/Zoth detail fit.blend" --python-exit-code 1 -P "$study/jaw_wrap.py"
```

In Zoth jaw and wrap.blend select Zoth MPFB and open Object Data Properties → Shape Keys. Jaw_body_width broadens the lower jaw between the chin and rear angle. Mouth_corner_wrap sweeps both lip corners backward and outward around a fixed center. Both start at zero. The embedded mapping also exposes Mandible_angle_width, Masseter_fullness, Jaw_chin_breadth, Muzzle_width, Lip_span and signed mouth depth to controls.py. Existing fitted values remain unchanged.

The Zoth-JawWrap.zip targets are optional for other copies of this character. They were derived from the fitted Zoth mesh. Avoid loading duplicate targets in the prepared copy. Check tusk seating after bending the lips and refresh the beard after changing jaw width. Neither accessory follows the new sliders automatically. The current landmark table lacks direct jaw-angle and lip-corner constraints.
