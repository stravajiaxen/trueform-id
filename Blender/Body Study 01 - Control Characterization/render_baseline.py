"""Render the original full-body scene with four fixed orthographic cameras."""
import json
from pathlib import Path

import bpy
from mathutils import Vector


here = Path(__file__).resolve().parent
source = here.parent / "Head Review 07 - Anatomy Refinement" / "Zoth review head.blend"
assert Path(bpy.data.filepath).resolve() == source
scene = bpy.context.scene
body = bpy.data.objects["Zoth MPFB"]
center = body.matrix_world @ Vector((0, -0.10, 0.025))
camera = bpy.data.objects.new("Body Study 01 orthographic", bpy.data.cameras.new("Body Study 01"))
scene.collection.objects.link(camera)
camera.data.type = "ORTHO"
camera.data.ortho_scale = 21.5
scene.camera = camera
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 12
scene.cycles.use_denoising = True
scene.render.resolution_x = 590
scene.render.resolution_y = 870
scene.render.resolution_percentage = 100
scene.render.film_transparent = False
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"

# Reframe soft studio lights to cover the full body. Existing head cameras
# and all character objects are left intact in memory.
for name, offset, energy, size in (
    ("Key", (-14, -20, 14), 13500, 14),
    ("Fill", (15, -16, 5), 8200, 18),
    ("Edge", (0, 14, 11), 13000, 12),
):
    light = scene.objects[name]
    light.location = center + Vector(offset)
    light.rotation_euler = (center - light.location).to_track_quat("-Z", "Y").to_euler()
    light.data.energy = energy
    light.data.size = size

cameras = {}
for name, direction in (
    ("front", (0, -1, 0)),
    ("right", (-1, 0, 0)),
    ("back", (0, 1, 0)),
    ("three-quarter", (-0.62, -0.78, 0.08)),
):
    camera.location = center + Vector(direction).normalized() * 35
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    cameras[name] = [list(row) for row in camera.matrix_world]
    scene.render.filepath = str(here / f"baseline-{name}.png")
    bpy.ops.render.render(write_still=True)

(here / "baseline-cameras.json").write_text(json.dumps({
    "ortho_scale": camera.data.ortho_scale,
    "resolution": [scene.render.resolution_x, scene.render.resolution_y],
    "world_matrices": cameras,
}, indent=2) + "\n", encoding="utf-8")
