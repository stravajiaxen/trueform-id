"""Fit the default kit to a separate candidate with Blender and MPFB."""
from pathlib import Path
from zipfile import ZipFile
import hashlib
import json
import bpy
import numpy as np
from bl_ext.blender_org.mpfb.services.humanservice import HumanService

HERE = Path(__file__).resolve().parent
parent = HERE.parent / "Texture Study 02" / "Fitted"
model = parent / "Zoth - Olive.blend"
pack = HERE.parent / "MPFB Packs" / "suits02.zip"
kit = ["matcreator_mc-skinsuit_2022", "matcreator_mc-scifi-armor_jupiter7"]
digest = hashlib.sha256(model.read_bytes()).hexdigest()
assert digest == "d19f375b83fa338119802be4af29afca8ef832aa19e32a26f14221d2f0aedfad"
assert hashlib.sha256(pack.read_bytes()).hexdigest() == "437f4d7ab92b698c1fb1047e7d62b22c11f195b2473e936118661dc8e6b7eb7a"

bpy.ops.wm.open_mainfile(filepath=str(model), load_ui=False, use_scripts=False)
scene = bpy.context.scene
body = scene.objects["Body-first MPFB base"]
rig = scene.objects["MPFB pose rig"]


def points(obj):
    bpy.context.view_layer.update()
    mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    xyz = np.empty((len(mesh.data.vertices), 3), dtype="f")
    mesh.data.vertices.foreach_get("co", xyz.ravel())
    return xyz @ np.array(mesh.matrix_world)[:3, :3].T + np.array(mesh.matrix_world)[:3, 3]


pose = rig.data.pose_position
before = {}
for state in ("POSE", "REST"):
    rig.data.pose_position = state
    before[state] = points(body)
assets = []
with ZipFile(pack) as archive:
    for item in kit:
        folder = "clothes/" + item + "/"
        for name in archive.namelist():
            if name.startswith(folder):
                archive.extract(name, HERE)
        path = HERE / folder / (item + ".mhclo")
        obj = HumanService.add_mhclo_asset(str(path), body, subdiv_levels=0)
        print("KIT", obj.name, [(m.name,m.type) for m in obj.modifiers], flush=True)
        assert any(m.type == "ARMATURE" and m.object == rig for m in obj.modifiers)
        mat = bpy.data.materials.new("Navy liner" if not assets else "Steel")
        mat.diffuse_color = (.023,.048,.10,1) if not assets else (.25,.29,.34,1)
        mat.metallic = .55 if assets else 0
        mat.roughness = .42 if assets else .8
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = mat.diffuse_color
        shader.inputs["Roughness"].default_value = mat.roughness
        shader.inputs["Metallic"].default_value = mat.metallic
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        assets.append(obj)
print("BODY", [(m.name,m.type) for m in body.modifiers], flush=True)
for m in body.modifiers:
    if m.type == "MASK" and m.vertex_group.startswith("Delete.matcreator"):
        m.show_viewport = m.show_render = False
for state in ("REST", "POSE"):
    rig.data.pose_position = state
    print(state, before[state].shape, points(body).shape, flush=True)
    np.testing.assert_allclose(points(body), before[state], atol=1e-6, rtol=0)
    for obj in assets:
        xyz = points(obj)
        print(obj.name, xyz.min(0), xyz.max(0), flush=True)
rig.data.pose_position = pose
for m in body.modifiers:
    if m.type == "MASK" and m.vertex_group.startswith("Delete.matcreator"):
        m.show_viewport = m.show_render = True
bpy.context.view_layer.update()
for o in scene.objects:
    if o.type in {"MESH","CURVES","CURVE"}:
        print("OBJECT", o.name, o.type, o.hide_render, flush=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Default armor.blend"))
scene.cycles.samples = 5
scene.render.resolution_percentage = 80
scene.render.use_border = False
scene.render.image_settings.file_format = "PNG"
for view in ("Front", "Right", "Back"):
    scene.camera = scene.objects[view + " · camera 2"]
    from mathutils import Vector
    center = Vector((0,0,1.16))
    for name, offset in zip(("Key","Fill","Edge"), ((-2,2.3,2.3),(2,.5,1.5),(.9,1.5,-2))):
        lamp = scene.objects[name]
        lamp.location = center + scene.camera.matrix_world.to_3x3() @ Vector(offset)
        lamp.rotation_euler = (center - lamp.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath = str(HERE / (view + ".png"))
    bpy.ops.render.render(write_still=True)
