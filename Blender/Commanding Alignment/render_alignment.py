import bpy
from mathutils import Vector
from pathlib import Path

folder = Path.cwd() / 'Blender' / 'Commanding Alignment'
scene = bpy.context.scene
camera = scene.camera
camera.location = (-7.4, -12.0, 3.5)
target = Vector((0, -.10, 2.15))
camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.ortho_scale = 4.75
scene.render.film_transparent = True
scene.render.resolution_x = 510
scene.render.resolution_y = 570
scene.cycles.samples = 12
scene.render.filepath = str(folder / 'Opposite-angle render.png')
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=str(folder / 'Commanding Camera Study.blend'))
bpy.ops.render.render(write_still=True)
