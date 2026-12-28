# Third-party notices and provenance

Trueform ID calls upstream software and uses separately installed assets.
It is not affiliated with or endorsed by the upstream projects. Their
licenses remain in effect; the root software license does not replace them.

## Software dependencies

| Dependency | License | Use / upstream notice |
| --- | --- | --- |
| Blender (current workflow: 5.3) | GPL-2.0-or-later; distributed Blender builds are GPL-3.0-or-later compatible | Geometry, Python API and rendering; [Blender licensing](https://www.blender.org/about/license/) |
| MPFB (current workflow: 2.0.18) | GPL-3.0-or-later | Parametric human generator; copyright MakeHuman Team; [MPFB software and asset licensing](https://github.com/makehumancommunity/mpfb2/blob/master/LICENSE.md) |
| NumPy | BSD-3-Clause (main project) | Numerical computation; [upstream license](https://github.com/numpy/numpy/blob/main/LICENSE.txt) |
| Pillow | MIT-CMU | Image processing; [upstream license](https://github.com/python-pillow/Pillow/blob/main/LICENSE) |
| pymoo | Apache-2.0 | Optional legacy optimization backend; [upstream license](https://www.pymoo.org/license.html) |

Software is obtained separately; installed packages and upstream source
distributions are not included in the repository. Binary distributions of
these dependencies may include components with additional licenses. If we
bundle them in a future distribution, preserve the applicable notices and
fulfill their distribution requirements.

## MPFB and community geometry assets

MPFB's bundled base mesh, targets, proxies and other graphical assets are
released under CC0-1.0; the MPFB project distinguishes these from GPL code and
does not claim ownership of its users' generated geometry or rendered output.
The specific external asset packs used in this project are:

| Pack | License | Source |
| --- | --- | --- |
| animal01 | CC0-1.0 | [Asset list and creator credits](https://static.makehumancommunity.org/assets/assetpacks/animal01.html) |
| cheek01 | CC0-1.0 | [Asset list and creator credits](https://static.makehumancommunity.org/assets/assetpacks/cheek01.html) |
| ears01 | CC0-1.0 | [Asset list and creator credits](https://static.makehumancommunity.org/assets/assetpacks/ears01.html) |
| nose01 | CC0-1.0 | [Asset list and creator credits](https://static.makehumancommunity.org/assets/assetpacks/nose01.html) |

We acknowledge the MakeHuman Team and the listed community asset authors.
The [pack manifest](Blender/MPFB%20Packs/packs.json) records the individual
target names, official source URLs and archive SHA-256 fingerprints. The
archives and individual upstream target files are not included in Git.
Check licenses for any additional assets before use or redistribution; not
all community asset packs are CC0.

## Character illustrations

The Zoth reference illustrations were generated using ChatGPT from the
maintainer's character design. See [Zoth asset rights and provenance](Blender/ZOTH_ASSET_RIGHTS.md)
for the separately scoped demonstration permission. No third-party
illustrations were identified by the maintainer as reference inputs.
