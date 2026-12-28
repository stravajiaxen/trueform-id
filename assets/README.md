# Reusable anatomy extensions

MakeOrc is the local name of our experimental anatomy control family for the
standard MakeHuman/MPFB base topology. It is a model-family extension, not a
Zoth preset or a universal mesh deformation system.

The generators for [mandible](mandible/README.md), [brow](brow/README.md),
[muzzle](muzzle/README.md), [lower face](lower_face/README.md),
[contour](contour/README.md) and [orbit](orbit/README.md) create reusable
displacement targets from the standard base mesh. Their code is licensed
under GPL-3.0-or-later; the reusable neutral-base target data they generate
is dedicated under [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/)
to the extent of the project's rights. See [Licensing](../LICENSING.md).

The generated packs and base mesh are not committed. Obtain the MPFB base
mesh separately and follow each pack's build instructions. Experimental
targets generated on Zoth's fitted mesh (including Study 07) are not covered
by this general dedication; neutral-base versions require separate testing.
