# Reproduce Head Review 07

The published checkout contains the Study 07 manifest, evaluation journal, and
review renders. It can replay both objective scores with ordinary Python.
Rebuilding the evaluated mesh and its projections also requires the
maintainer's attachment-corrected Study 03 Blender file.

## Verified environment and inputs

- Windows x64, Blender **5.3.0** release build `02f0899d78e3`. Use Blender's
  bundled Python and NumPy for the fit, finalization, and projection check.
  The standalone score replay was run with Python **3.8.2**.
- [MPFB **2.0.18**](https://extensions.blender.org/add-ons/mpfb/) supplies two
  stock target files. Check the installed extension's
  `blender_manifest.toml` for its version. The headless commands use factory
  settings and read the target files directly.
- Obtain the exact `Zoth review head.blend` from the maintainer and put it
  under `Blender/Head Review 03 - Orthogonal Only/`. The file provides the
  fitted mesh, existing shape keys, attachments, and three cameras. The
  published [asset rights](../Blender/ZOTH_ASSET_RIGHTS.md) describe the
  terms for the public study evidence. Arrange access to the local scene
  separately.
- The Study 03 manifest and renders, reference crops under
  `Blender/Commanding Alignment/`, Study 07 config, and beard recipe under
  `Blender/Beard Study/` are in Git. The fit generates the five custom ear
  and socket targets from the Study 03 mesh. No separate community target
  packs or original illustration files were supplied for the rerun.

Check the SHA-256 hashes against the archived Study 07 provenance.

| Input | SHA-256 |
| --- | --- |
| `Blender/Head Review 03 - Orthogonal Only/Zoth review head.blend` | `595977820dc0b7c5213ad886e0eaa5cb933ead39b51792e4cc2289c8d57e3231` |
| MPFB `data/targets/head/head-scale-vert-incr.target.gz` | `be8b270ec67817578128396433d6e8ab9d530c9d81ea21db92cd1b9627a8110b` |
| MPFB `data/targets/forehead/forehead-scale-vert-incr.target.gz` | `af68b78524f49e4b02976ff0006cb27db55d680c02fc1345945043de42a48bd0` |

## Replay the published evidence

Run these PowerShell commands from the root of a fresh clone. The verified
revision was `b7140726b554503a125ba87865f48a800672f4cc`.

```powershell
$study = 'Head Review 07 - Anatomy Refinement'
python tools/verify_workflow.py $study
```

Expect `459.222049` for the initial objective and `224.726015` for the
accepted fit. This check reads the journal and saved observations. To check
the archived meshes themselves, also obtain the three original scene files
from the maintainer and place them in `Blender/$study/` using these names:
`Prepared anatomy.blend`, `Zoth anatomy fit.blend`, and
`Zoth review head.blend`. Then run the geometry verifier shown below with
`$study` as its sole study argument. The fresh rerun only needs the Study 03
scene and the two MPFB targets.

## Rebuild the geometry and verify its projections

Adjust the executable and target paths for your installation. Choose an unused
output directory directly under `Blender/` whose name starts with
`_verification-`. Run each command after the preceding one succeeds.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$native = "$env:APPDATA/Blender Foundation/Blender/5.3/extensions/blender_org/mpfb/data/targets"
$base = 'Blender/Head Review 03 - Orthogonal Only/Zoth review head.blend'
$run = '_verification-study07'
$out = "Blender/$run"
Get-FileHash -LiteralPath $base, "$native/head/head-scale-vert-incr.target.gz", "$native/forehead/forehead-scale-vert-incr.target.gz"

& $blender --factory-startup --disable-autoexec -b $base --python-exit-code 1 -P tools/fit_head_anatomy.py -- $out $native
& $blender --factory-startup --disable-autoexec -b "$out/Zoth anatomy fit.blend" --python-exit-code 1 -P tools/finalize_head_experiment.py -- $out
& $blender --factory-startup --disable-autoexec -b --python-exit-code 1 -P tools/verify_workflow.py -- --geometry $run
python -c "import sys; from tools.verify_workflow import ROOT, compare_rerun; base = ROOT / 'Blender'; compare_rerun(base / sys.argv[1], base / sys.argv[2])" $study $run
```

The fit saves the prepared and accepted meshes. Finalization reseats the
tusks and rebuilds the beard in `Zoth review head.blend`. The geometry
verifier checks the saved shape keys and reprojects the evaluated mesh at
render subdivision into the front, side, and commanding cameras. It checks
landmarks and crown samples on the 501 × 585 reference grid with a maximum
error tolerance of 0.03 px. The comparison command checks the fresh fit's
controls, objective values, and accepted observations against the archived
manifest. The commanding view is projected and checked even though its fit
weight is zero.

The clean-checkout run matched the archived controls, objectives, and
accepted observations. The original and regenerated scenes each passed
244 landmark and crown checks per state for the initial, accepted, and
final models, with a maximum reported projection error of 0.000000 px.
Finalization reported zero new subdivided skin crossings in the checked
region and contact at both tusks.

To render the three final review views for Inspector:

```powershell
& $blender --factory-startup --disable-autoexec -b --python-exit-code 1 -P tools/render_experiment.py -- $out --preview final_model
```

The verified run produced `review_model-front.png`,
`review_model-side.png`, and `review_model-commanding.png` in the output
directory at 501 × 585.
