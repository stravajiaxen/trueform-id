# Release 4 — Automated reference annotation

**Local humanoid pilot implemented.** The [studio](studio/README.md#fit-from-an-image-only-zip)
can fit from an image-only archive using local face and pose detection plus
silhouette measurements. Manual marks override individual measurements.
The first trial uses Private Collins and Corporal Mercer. Use the
[Release 2](RELEASE_2.md) manual examples as controls
and the [Release 3](RELEASE_3.md) observations to choose tasks to automate.

Test whether computer vision can replace most manual annotation while
preserving the quality of the editable 3D fit.

| Epic | Acceptance criterion |
| --- | --- |
| 1. Detect landmarks and silhouettes | Detect facial and body landmarks and segment the character in each reference view. Map visible points and contours to the observations used by the existing fitter. Flag uncertain or unsupported features such as tusks and pointed ear tips for correction. |
| 2. Validate the fit across views | Apply the Release 2 consistency checks. On Zoth and the second character, compare automated and manual annotations using the same fitting setup. Report fit quality by region and view, corrections needed and preparation time saved. |

## Release review

Compare the resulting editable models alongside the annotation scores.
Record which features can be accepted automatically, which need artist
review and where manual annotation remains necessary.
