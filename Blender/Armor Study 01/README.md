# Armor Study 01 — Release 1 default equipment

[Editable armor](Default%20armor.blend) · [Front](Front.png) · [Right](Right.png) · [Back](Back.png) · [STL](Zoth%20prototype.stl) · [Reimport](Prototype.png)

Can an existing kit follow the approved character without changing anatomy?
The parent is [Texture Study 02 trial 2](../Texture%20Study%2002/README.md)
on Study 08 C, approved 2026-12-29. No anatomy stage reopened.
Release 1 tests the route to a printable object. The upright artwork
will govern bespoke armor in Release 2.

## Default and replay

Use MatCreator's MC-SkinSuit_2022 and MC-SciFi-Armor_Jupiter7 from
[MakeHuman Suits 02](https://static.makehumancommunity.org/assets/assetpacks/suits02.html).
Both are CC0. Cache the [archive](https://files.makehumancommunity.org/asset_packs/suits02/suits02_cc0.zip)
in Blender/MPFB Packs/suits02.zip. The driver pins both input hashes,
extracts only these assets and sets navy and steel materials. This is a
prototype choice for Zoth. MPFB handles clothing placement and weight
transfer. There is no armor image objective in this pass.

Run in order from the repository root with Blender 5.3 and MPFB enabled
for the first command. The scripts regenerate this study's outputs.

    blender -b --python-exit-code 1 -P "Blender/Armor Study 01/equip.py"
    blender --factory-startup -b "Blender/Armor Study 01/Default armor.blend" --python-exit-code 1 -P "Blender/Armor Study 01/prototype.py"
    blender --factory-startup -b --python-exit-code 1 -P "Blender/Armor Study 01/verify.py"
    python "Blender/Armor Study 01/publish.py"

## Review evidence

The liner and armor are separate rigged meshes. With the new clothing
mask off, all 214,050 evaluated body vertices matched the parent within
0.000001 m in rest and pose. The equipped scene enables the liner mask.
Disable that mask when hiding the kit or return to the unarmored parent.

The STL uses millimeters, a nominal 100 mm figure, an oval base, a
solid beard proxy, thickened garments and a 0.18 mm voxel union. The
largest connected surface was retained. The first print test flared at
the cuffs and knees. Smoothing the kit and changing the armor offset
reduced this. Fine details soften and some fingers meet the thigh guards.
The reimport measured 45.99 × 34.49 × 101.96 mm with zero inconsistent
edges, nonmanifold vertices or degenerate triangles. The base is flat.
Review supports and fragile fingers, ears and tusks for the target printer.
No physical print, motion clearance, weapon grip or aesthetic approval
is implied.

## Bambu Studio print check

On 2026-12-29 Bambu Studio 02.09.02.65 sliced the unarmed STL upright at
100% on its oval base. The local presets specified an A1 mini, 0.4 mm
nozzle and Bambu PLA Basic. The validation used Textured PEI Plate,
automatic tree supports, two wall loops and 15% infill. Confirm these
match the physical setup before printing.

| Local project | Layers | Estimated total | PLA | Result |
| --- | ---: | ---: | ---: | --- |
| [0.12 mm High Quality](Zoth%20A1%20mini%200.12%20mm.3mf) | 849 | 2 h 22 min | 20.05 g | Passed |
| [0.20 mm Standard](Zoth%20A1%20mini%200.20%20mm.3mf) | 510 | 1 h 26 min | 21.59 g | Passed |

To repeat, import the STL in Bambu Studio, select the settings above,
leave the model centered with its base at Z = 0, then slice the plate.
Inspect the first layer, hand and chin supports, ear outlines and tusks
in Preview. Use 0.12 mm for the finer vertical steps on the face or
0.20 mm for a faster fit test. The 3MF files and slicer logs stay local.

Both runs returned success with empty warning messages. The slicer read
1,040,144 triangles at 45.99 × 34.49 × 101.96 mm. Both archives passed
integrity checks and contained the same toolpaths as their respective
slicer outputs. Model extrusion was present on every layer. Tree branches
reach the hands and underside of the beard. Some fingers meet the thigh
guards in the mesh. Support removal could damage fingers or mark the
chin. Ear and tusk tips may lose detail with the 0.4 mm nozzle.
The slicing check itself sent no print job. Adhesion, finish and strength remain untested.

Armored STL SHA-256 for comparison on replay:
`ed3fbd5de4c1ddad91004b216fa756274b4d910a39e9fbeedb7aabd50cdfa8b8`.

### Unarmored print comparison

[Unarmored STL](Unarmored/Zoth%20prototype.stl) · [Reimport](Unarmored/Prototype.png) · [Both variants and all four projects](Zoth%20print%20set.zip)

Start from the approved olive scene. The shorts are painted into the
texture, so the print branch uses their boundaries to add raised hems
and a waistband. Both figures use a solid beard, an oval base and the
same nominal figure height. Neither print branch saves over its parent.

    blender --factory-startup -b "Blender/Texture Study 02/Fitted/Zoth - Olive.blend" --python-exit-code 1 -P "Blender/Armor Study 01/prototype.py" -- --unarmored
    blender --factory-startup -b --python-exit-code 1 -P "Blender/Armor Study 01/verify.py" -- --unarmored

The unarmored STL reimport measured 45.99 × 34.49 × 101.96 mm with
828,144 triangles and zero inconsistent edges, nonmanifold vertices
or degenerate triangles. Use the same A1 mini settings as above.
The fingers have less protection without the thigh guards. Check
support removal there and inspect the toes where they meet the base.

Unarmored STL SHA-256:
`3b5dff29608e6d5e683fdd4924a372da5e2736621fe3854c627c80a97eba2b45`.

| Unarmored project | Layers | Estimated total | PLA | Result |
| --- | ---: | ---: | ---: | --- |
| [0.12 mm High Quality](Unarmored/Zoth%20A1%20mini%200.12%20mm.3mf) | 849 | 2 h 12 min | 16.72 g | Passed |
| [0.20 mm Standard](Unarmored/Zoth%20A1%20mini%200.20%20mm.3mf) | 510 | 1 h 18 min | 16.23 g | Passed |

Both generated model paths on every layer with no slicer warnings.
The fine slice adds a tree branch to the face. Inspect that contact
before removing supports. The reviewer reported a print in progress on 2026-12-29.
The variant and physical results have yet to be recorded.
