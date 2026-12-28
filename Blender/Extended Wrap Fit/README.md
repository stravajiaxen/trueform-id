# Extended wrap fit

The input is the seated jaw fit. Only the Mouth_corner_wrap shape key and its optimizer bound expand from 1 to 2. The units stay unchanged. The same 22 lower-face controls and 217 observations are used, with regularization centered on the previous jaw fit. The previous target pack and source file stay unchanged.

Run from the project root in separate Blender sessions. The verification script restores the input weights in memory.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$dir = 'Blender/Extended Wrap Fit'
& $blender --factory-startup -b "Blender/Jaw Wrap Fit/Zoth jaw fit.blend" --python-exit-code 1 -P tools/fit_orbit.py -- --extended-wrap "$dir"
& $blender --factory-startup -b "$dir/Zoth extended wrap.blend" --python-exit-code 1 -P "Blender/Jaw Wrap Fit/seat.py" -- --extended-wrap
& $blender --factory-startup -b "$dir/Zoth extended wrap.blend" --python-exit-code 1 -P "$dir/check.py" -P "Blender/Orbit Study/verify.py"
& $blender --factory-startup -b "$dir/Zoth extended wrap.blend" --python-exit-code 1 -P "Blender/Orbit Study/render.py"
python "Blender/Orbit Study/compare.py" --extended-wrap
```

The checks cover the fitted value, contact of each tusk with skin and new skin self-intersections. The upper endpoint is a slider limit, not a tested pose. Later manual changes to the lip corners may require moving the separate tusks.
