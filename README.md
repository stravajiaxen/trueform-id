# Zoth Trueblood head studies

The current experiment uses Blender 5.3 and MPFB 2.0.18. The question is how far existing morphs can reproduce the commanding portrait across three fixed cameras. The front and side references were generated separately and may disagree with the portrait.

## Reproduce the MPFB comparison

Install [MPFB](https://extensions.blender.org/add-ons/mpfb/) and enable it. Install the Animal 01, Cheek 01, Ears 01 and Nose 01 CC0 target packs through MPFB. [Pack manifest](Blender/MPFB%20Packs/packs.json) lists official pages, archive SHA-256 hashes and target names.

Run these commands from the repository root with Blender on PATH. These commands regenerate the named studies and PNGs. Save any manual edits under separate names first.

```powershell
blender -b --python-exit-code 1 -P "Blender/MPFB Study/build.py"
blender -b "Blender/MPFB Study/Zoth - MPFB.blend" --python-exit-code 1 -P tools/render_mpfb.py -- "Blender/MPFB Packs/Zoth expanded.json"
```

The second command also accepts a trailing `--draft` to write smaller draft images without saving a blend. Run it against the stock file each time. The preset lists new targets relative to MPFB's user targets folder and overrides for existing shape keys. The camera, lights and static eye proxies come from the stock study. Recheck eye placement after large changes.

## Review and development

- Compare commanding, front and side at the same framing. Prioritize the brow, cheek-to-muzzle fold, ear sweep and rear jaw. This pass combines pack targets and stock weight changes. It does not measure each pack in isolation.
- Next, compare one region at a time with the stock overrides held fixed. Consider custom targets only for persistent gaps. The legacy optimizer in Blender/Commanding Alignment still uses its own mesh.
- Keep reusable Blender adapters in tools and character settings inside each study. Before proposing an upstream change, reproduce it on a generic MPFB human with a minimal test and check the destination project's contribution and licensing requirements.
- Git records code and selected parameters. Source portraits, binary models, installed assets, renders and run folders stay local. Back them up separately. The earlier experiments may depend on those local files. No upstream affiliation or redistribution license is implied.
