# Jaw and mouth fit

Run from the project root after preparing the neutral jaw and wrap copy. Use separate Blender processes because verification restores the old slider values in memory.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$dir = 'Blender/Jaw Wrap Fit'
& $blender --factory-startup -b "Blender/Detail Study/Zoth jaw and wrap.blend" --python-exit-code 1 -P tools/fit_orbit.py -- --jaw "$dir"
& $blender --factory-startup -b "$dir/Zoth jaw fit.blend" --python-exit-code 1 -P "$dir/seat.py"
& $blender --factory-startup -b "$dir/Zoth jaw fit.blend" --python-exit-code 1 -P "Blender/Orbit Study/verify.py"
& $blender --factory-startup -b "$dir/Zoth jaw fit.blend" --python-exit-code 1 -P "Blender/Orbit Study/render.py"
python "Blender/Orbit Study/compare.py" --jaw
```

The 16 local rows supplement the 42 Orbit Study rows. Each specifies group, name, MPFB vertex, confidence weight and three reference pixel pairs in front, commanding and profile order. The front jaw targets reflect around x = 248 and the mouth around x = 255 on the 501 × 585 grid. Beard-covered jaw positions estimate underlying skin and receive lower weights. Tusks partly obscure the lip junctions. These are fixed surface correspondences, not silhouette distances.

The 22 lower-face controls share one fit across the three fixed cameras. The initial weights are the detail fit. The two new sliders start at zero. The seat step moves the two separate teeth by their respective mean lip-corner displacement and reseeds the existing groom. Results list mean Euclidean errors before and after on the same observations. No hair or tooth geometry enters the score.
