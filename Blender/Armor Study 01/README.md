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
