"""Show the integrated head and neck in the three locked body cameras."""
from pathlib import Path
import bpy
from mathutils import Vector

scene = bpy.context.scene
folder = Path(bpy.data.filepath).parent
skin = scene.objects["Body-first MPFB base"]
assert skin.data.shape_keys.key_blocks["Shoulder slope and cap"].value == 1
assert len([c for c in scene.objects if c.type == "CAMERA"]) == 9
scene.render.engine = "CYCLES"
scene.cycles.samples = 8
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 768, 1024
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.world = bpy.data.worlds.new("Review")
scene.world.color = (.17, .17, .17)
clay = bpy.data.materials.new("Clay")
clay.diffuse_color = (.45, .37, .30, 1)
skin.data.materials.clear()
skin.data.materials.append(clay)
for face in skin.data.polygons:
    face.material_index = 0
    face.use_smooth = True
center = Vector((0, 0, 1.25))
lights = []
for energy, size in ((170, 2.4), (85, 2.6), (155, 1.8)):
    lamp = bpy.data.lights.new("Review", "AREA")
    lamp.energy, lamp.size = energy, size
    light = bpy.data.objects.new("Review", lamp)
    scene.collection.objects.link(light)
    lights.append(light)
for view in ("front", "right", "back"):
    scene.camera = scene.objects[f"{view.title()} · camera 2"]
    basis = scene.camera.matrix_world.to_3x3()
    for light, offset in zip(lights, ((-2, 2.4, 2.7), (2.5, .7, 2.2), (1.1, 1.9, -2))):
        light.location = center + basis @ Vector(offset)
        light.rotation_euler = (center - light.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(folder / f"integrated-{view}.png")
    bpy.ops.render.render(write_still=True)
