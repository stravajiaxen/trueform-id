"""Pilot a handful of actual MPFB sliders with a fresh scene per measurement."""
import json
from pathlib import Path

import bpy
import numpy as np

from bl_ext.blender_org.mpfb.ui.model._modelsubpanels import _category_identifier
from bl_ext.blender_org.mpfb.ui.model.modelpanel import MODEL_PROPERTIES


here = Path(__file__).resolve().parent
source = here.parent / "Head Review 07 - Anatomy Refinement" / "Zoth review head.blend"
assert Path(bpy.data.filepath).resolve() == source


def evaluated_points(body):
    bpy.context.view_layer.update()
    mesh = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    points = np.empty((len(mesh.vertices), 3), dtype=np.float32)
    mesh.vertices.foreach_get("co", points.ravel())
    return points.astype(np.float64)


def key_values(body):
    return {key.name: key.value for key in body.data.shape_keys.key_blocks}


trials = [
    ("torso", "measure-shoulder-dist-decr-incr", ("unsided",), 1.0),
    ("torso", "torso-vshape-decr-incr", ("unsided",), 1.0),
    ("arms", "upperarm-shoulder-muscle-decr-incr", ("left", "right"), 1.0),
    ("neck", "neck-scale-horiz-decr-incr", ("unsided",), 1.0),
    ("macro", "height", ("unsided",), 0.75),
    ("macro", "weight", ("unsided",), 0.79),
    ("macro", "muscle", ("unsided",), 0.75),
    ("macro", "proportions", ("unsided",), 0.75),
    ("macro", "weight", ("unsided",), None),
]
results = []
for section, name, sides, setting in trials:
    bpy.ops.wm.open_mainfile(filepath=str(source), use_scripts=False)
    scene = bpy.context.scene
    body = bpy.data.objects["Zoth MPFB"]
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    MODEL_PROPERTIES.set_value("refit", False, entity_reference=scene)
    MODEL_PROPERTIES.set_value("prune", False, entity_reference=scene)
    MODEL_PROPERTIES.set_value("symmetry", False, entity_reference=scene)
    body.modifiers["Review subdivision"].levels = 2
    before = evaluated_points(body)
    before_keys = key_values(body)
    ids = [
        "mpfb_macropanel_" + name if section == "macro"
        else _category_identifier(section, name, side)
        for side in sides
    ]
    initial = [getattr(scene, prop) for prop in ids]
    head_objects = ("Preview eye", "Preview eye.001", "Mandibular tusk.L",
                    "Mandibular tusk.R", "Zoth | beard")
    attachments_before = {
        object_name: scene.objects[object_name].matrix_world.translation.copy()
        for object_name in head_objects
    }
    for prop in ids:
        setattr(scene, prop, getattr(scene, prop) if setting is None else setting)
    after = evaluated_points(body)
    after_keys = key_values(body)
    assert after.shape == before.shape
    stature = float(np.ptp(before[:, 2]))
    delta = (after - before) / stature * 1000
    movement = np.linalg.norm(delta, axis=1)
    # Broad proxy pending annotation of the actual jaw, ears and nape.
    head = before[:, 2] >= 0.65
    transition = (before[:, 2] >= 0.54) & ~head
    p, q = before[head], after[head]
    p0, q0 = p.mean(axis=0), q.mean(axis=0)
    u, _, vt = np.linalg.svd((p - p0).T @ (q - q0))
    orientation = np.diag([1, 1, np.linalg.det(u @ vt)])
    rigid = (p - p0) @ (u @ orientation @ vt) + q0
    residual = np.linalg.norm(q - rigid, axis=1) / stature * 1000
    entry = {
        "section": section, "slider": name, "sides": sides, "initial": initial,
        "same_value_reapply": setting is None,
        "requested": setting, "readback": [getattr(scene, prop) for prop in ids],
        "changed_keys": {
            key: [before_keys.get(key), value] for key, value in after_keys.items()
            if abs(before_keys.get(key, 0) - value) > 1e-6
        },
        "peak_skin_displacement_per_1000_stature": float(movement.max()),
        "stature_change_per_1000_stature": float((np.ptp(after[:, 2]) - stature) / stature * 1000),
        "head_peak_raw_per_1000_stature": float(movement[head].max()),
        "head_peak_rigid_residual_per_1000_stature": float(residual.max()),
        "transition_peak_per_1000_stature": float(movement[transition].max()),
        "head_centroid_shift_per_1000_stature_xyz": ((q0 - p0) / stature * 1000).tolist(),
        "attachment_origin_shifts_world_per_1000_stature_xyz": {
            object_name: list(
                (scene.objects[object_name].matrix_world.translation - origin)
                / (stature * body.scale.z) * 1000
            )
            for object_name, origin in attachments_before.items()
        },
    }
    assert setting is None or entry["changed_keys"], name
    results.append(entry)
    print(name, initial, entry["head_peak_rigid_residual_per_1000_stature"], flush=True)

(here / "pilot-controls.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
