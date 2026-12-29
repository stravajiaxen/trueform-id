"""Inspect the accepted scene in Blender background mode without saving it."""
import json
from pathlib import Path
from collections import Counter

import bpy
import numpy as np

import bl_ext.blender_org.mpfb as mpfb
from bl_ext.blender_org.mpfb.services import LocationService, ObjectService, TargetService


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "Head Review 07 - Anatomy Refinement" / "Zoth review head.blend"
assert Path(bpy.data.filepath).resolve() == BASE
body = bpy.data.objects["Zoth MPFB"]
keys = body.data.shape_keys.key_blocks
root = Path(mpfb.__file__).parent / "data" / "targets"
user_root = Path(LocationService.get_user_data("targets"))


def coordinates(vertices):
    points = np.empty((len(vertices), 3), dtype=np.float32)
    vertices.foreach_get("co", points.ravel())
    return points


def bounds(points):
    return [points.min(axis=0).tolist(), points.max(axis=0).tolist()]


def inventory(directory):
    return sorted(
        p.relative_to(directory).as_posix()
        for p in directory.rglob("*")
        if p.name.endswith((".target", ".target.gz"))
    )


stock = inventory(root)
user = inventory(user_root)
stock_names = {Path(p).name.split(".target")[0] for p in stock}
user_names = {Path(p).name.split(".target")[0] for p in user}
old = json.loads((HERE.parent / "MPFB Study" / "Controls.json").read_text())
stored = TargetService.get_macro_info_dict_from_basemesh(body)
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
evaluated = body.evaluated_get(depsgraph).data
body_group = body.vertex_groups["body"].index
body_ids = [v.index for v in body.data.vertices if any(g.group == body_group for g in v.groups)]

objects = []
for obj in bpy.context.scene.objects:
    animation = obj.animation_data
    objects.append({
        "name": obj.name, "type": obj.type,
        "parent": obj.parent.name if obj.parent else None,
        "hidden_render": obj.hide_render,
        "modifiers": [
            {name: getattr(m, name) for name in (
                "name", "type", "show_viewport", "show_render", "vertex_group",
                "invert_vertex_group", "levels", "render_levels",
            ) if hasattr(m, name)}
            for m in obj.modifiers
        ],
        "drivers": [
            {"path": d.data_path, "index": d.array_index, "expression": d.driver.expression,
             "valid": d.driver.is_valid}
            for d in (animation.drivers if animation else ())
        ],
    })

key_inventory = []
for key in keys:
    if key.name == "Basis":
        source = "basis"
    elif key.name.startswith("$md"):
        source = "MPFB macro"
    elif key.name in stock_names or key.name.startswith("Expression "):
        source = "bundled name"
    elif key.name in user_names:
        source = "user target name"
    else:
        source = "scene-only or renamed"
    delta = coordinates(key.data) - coordinates(key.relative_key.data)
    key_inventory.append({
        "name": key.name, "value": key.value, "source_by_name": source,
        "relative_to": key.relative_key.name, "muted": key.mute, "group": key.vertex_group,
        "limits": [key.slider_min, key.slider_max],
        "affected_vertices": int(np.count_nonzero(np.any(delta != 0, axis=1))),
    })

result = {
    "blender": bpy.app.version_string,
    "build": bpy.app.build_hash.decode(),
    "mpfb_enabled": mpfb.__package__ in bpy.context.preferences.addons,
    "recognized_basemesh": ObjectService.object_is_basemesh(body),
    "stored_macros": stored,
    "preset_macros": old["macro"],
    "object_properties": {name: body[name] for name in body.keys()},
    "objects": objects,
    "groups": [g.name for g in body.vertex_groups],
    "mesh": {
        "base_vertices": len(body.data.vertices),
        "base_faces": len(body.data.polygons),
        "skin_vertices": len(body_ids),
        "skin_basis_bounds_local": bounds(coordinates(keys[0].data)[body_ids]),
        "evaluated_vertices": len(evaluated.vertices),
        "evaluated_faces": len(evaluated.polygons),
        "evaluated_bounds_local": bounds(coordinates(evaluated.vertices)),
        "object_transform": [list(row) for row in body.matrix_world],
        "scene_unit_scale": bpy.context.scene.unit_settings.scale_length,
        "linked_libraries": [library.filepath for library in bpy.data.libraries],
    },
    "shape_keys": key_inventory,
    "preset_target_changes": {
        name: [value, keys[name].value if name in keys else None]
        for name, value in old["targets"].items()
        if name not in keys or abs(keys[name].value - value) > 1e-5
    },
    "installed_stock_targets": stock,
    "installed_user_targets": user,
    "stock_slider_definitions": json.loads((root / "target.json").read_text(encoding="utf-8")),
    "makehuman_asset_root": LocationService.get_mh_user_data(),
}
(HERE / "scene-audit.json").write_text(json.dumps(result, indent=2, default=str) + "\n", encoding="utf-8")
print(result["mesh"])
print(stored, Counter(item["source_by_name"] for item in key_inventory))
print("User targets", len(user), "MakeHuman data", result["makehuman_asset_root"])
