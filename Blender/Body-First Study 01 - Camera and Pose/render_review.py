"""Render the saved shared pose and its rig's rest state for comparison."""
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector

from bl_ext.blender_org.mpfb.services import ObjectService, TargetService


HERE = Path(__file__).resolve().parent
source = Path(bpy.data.filepath).resolve()
stages = {
    "Macro fit.blend": "macro", "Segment fit.blend": "segment", "Torso fit.blend": "torso",
    "Waist and pelvis fit.blend": "waist", "Arm fit.blend": "arm", "Leg fit.blend": "leg",
    "Joint body fit.blend": "joint", "Foot fit.blend": "foot",
}
stage = stages.get(source.name)
macro_baseline = "--macro-baseline" in sys.argv
hand_review = source.name == "Shared pose - articulated hands.blend" and not macro_baseline
assert source.parent == HERE and (
    stage or macro_baseline or hand_review or source.name == "Shared pose.blend"
)
scene = bpy.context.scene
body = bpy.data.objects["Body-first MPFB base"]
rig = bpy.data.objects["MPFB pose rig"]
fit = json.loads((HERE / "fit-results.json").read_text())
body_rotations = fit["local_pose_quaternions_wxyz"]
hand_rotations = (
    json.loads((HERE / "hand-fit-results.json").read_text())["local_pose_quaternions_wxyz"]
    if hand_review or macro_baseline else {}
)


def shape_key_digest(obj):
    digest = hashlib.sha256()
    for key in obj.data.shape_keys.key_blocks:
        coordinates = np.empty(len(key.data)*3, dtype=np.float32)
        key.data.foreach_get("co", coordinates)
        digest.update(key.name.encode("utf-8"))
        digest.update(coordinates.tobytes())
    return digest.hexdigest()


assert ObjectService.object_is_basemesh(body)
assert body.parent == rig and any(m.type == "ARMATURE" and m.object == rig for m in body.modifiers)
if stage:
    report = json.loads((HERE / f"{stage}-results.json").read_text())
    expected = report["stages"]["macro_2"] if stage == "macro" else report
    values = TargetService.get_macro_info_dict_from_basemesh(body)
    actual = {k.name: k.value for k in body.data.shape_keys.key_blocks}
    required = {
        TargetService.macrodetail_filename_to_shapekey_name(path, encode_name=True): weight
        for path, weight in TargetService.calculate_target_stack_from_macro_info_dict(values)
    }
    assert values == expected["macros" if stage == "macro" else "source_macro_values"]
    assert all(abs(actual[key]-weight) < 1e-6 for key, weight in required.items())
    assert all(abs(weight) < 1e-6 for key, weight in actual.items()
               if key.startswith("$md") and key not in required)
    if stage != "macro":
        assert {k: v for k, v in actual.items() if abs(v)>1e-6} == expected["final_keys"]
        z = report["stages"]["shared_pose"]["root_world_z"] if stage == "segment" else report["root_world_z"]
        assert math.isclose(rig.location.z, z, abs_tol=1e-7)
    for name, quat in expected["pose_quaternions_wxyz"].items():
        assert abs(rig.pose.bones[name].matrix_basis.to_quaternion().dot(Quaternion(quat))) > .999999
    for view, matrix in report["camera_matrices"].items():
        camera = bpy.data.objects[f"{view.title()} · camera 2"]
        assert np.allclose(np.array(camera.matrix_world), matrix, atol=1e-6)
        assert camera.data.ortho_scale == report["camera_scales"][view]
else:
    with bpy.data.libraries.load(str(HERE / "Neutral MPFB base.blend")) as (_, dest):
        dest.objects = ["Body-first MPFB base"]
    neutral = dest.objects[0]
    assert TargetService.get_macro_info_dict_from_basemesh(body) == fit["macros_before_after"]
    assert shape_key_digest(body) == shape_key_digest(neutral)
    assert {k.name: k.value for k in body.data.shape_keys.key_blocks} == fit["key_values_before_after"]
    for name, quat in {**body_rotations, **hand_rotations}.items():
        assert np.allclose(rig.pose.bones[name].rotation_quaternion, quat, atol=1e-6)
    bpy.data.objects.remove(neutral, do_unlink=True)

subdivision = body.modifiers.new("Review subdivision", "SUBSURF")
subdivision.levels = 1
subdivision.render_levels = 1
material = bpy.data.materials.new("Warm gray review clay")
material.diffuse_color = (.45, .37, .30, 1)
material.use_nodes = True
shader = material.node_tree.nodes.get("Principled BSDF")
shader.inputs["Base Color"].default_value = material.diffuse_color
shader.inputs["Roughness"].default_value = .67
body.data.materials.clear()
body.data.materials.append(material)
for face in body.data.polygons:
    face.use_smooth = True
    face.material_index = 0

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 12
scene.cycles.use_denoising = True
scene.render.film_transparent = False
scene.render.resolution_percentage = 75
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
scene.world = bpy.data.worlds.new("Neutral review background")
scene.world.use_nodes = True
scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (.14, .14, .14, 1)

center = Vector((0, 0, .87))
lights = []
for name, energy, size in (("key", 220, 2.4), ("fill", 110, 2.6), ("rim", 180, 1.8)):
    lamp = bpy.data.lights.new(name, "AREA")
    lamp.energy, lamp.size = energy, size
    obj = bpy.data.objects.new(name, lamp)
    scene.collection.objects.link(obj)
    lights.append(obj)

def render(view, pass_index, filename):
    scene.camera = bpy.data.objects[f"{view.title()} · camera {pass_index}"]
    basis = scene.camera.matrix_world.to_3x3()
    for obj, offset in zip(lights, ((-2, 2.4, 2.7), (2.5, .7, 2.2), (1.1, 1.9, -2))):
        obj.location = center + basis @ Vector(offset)
        obj.rotation_euler = (center - obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(HERE / filename)
    bpy.ops.render.render(write_still=True)


if stage or macro_baseline:
    prefix = f"{stage}-final" if stage else "macro-baseline"
    for view in ("front", "right", "back"):
        render(view, 2, f"{prefix}-{view}.png")
elif hand_review:
    views = (
        ("front", "R", (164, 455, 258, 618)), ("right", "R", (346, 455, 440, 618)),
        ("back", "R", (512, 451, 606, 614)), ("front", "L", (511, 455, 605, 618)),
    )
    (HERE / "hand-review-crops.json").write_text(json.dumps(views)+"\n", encoding="utf-8")
    scene.render.resolution_percentage = 200
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    for hand_stage, quats in (("before", body_rotations), ("refined", hand_rotations)):
        for name in hand_rotations:
            rig.pose.bones[name].rotation_quaternion = Quaternion(quats.get(name, [1, 0, 0, 0]))
        for view, side, (left, top, right, bottom) in views:
            scene.render.border_min_x = left/768
            scene.render.border_max_x = right/768
            scene.render.border_min_y = 1-bottom/1024
            scene.render.border_max_y = 1-top/1024
            render(view, 2, f"hands-{hand_stage}-{view}-{side}.png")
else:
    for prefix, armature_mode, pass_index in (("neutral", "REST", 1), ("posed", "POSE", 2)):
        rig.data.pose_position = armature_mode
        for view in ("front", "right", "back"):
            render(view, pass_index, f"{prefix}-{view}.png")

if stage:
    print("Verified saved native key weights, rig, pose rotations and comparison cameras.", flush=True)
else:
    print("Verified saved macro weights, shape-key coordinates, native rig and pose rotations.", flush=True)
