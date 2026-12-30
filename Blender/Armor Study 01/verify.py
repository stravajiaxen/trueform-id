"""Reimport the actual STL, validate topology and render a three-quarter view."""
from pathlib import Path
import bpy
import bmesh
import sys
from mathutils import Vector
folder = Path(__file__).resolve().parent
if "--unarmored" in sys.argv:
    folder = folder / "Unarmored"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=str(folder/"Zoth prototype.stl"))
obj = bpy.context.object
bm = bmesh.new()
bm.from_mesh(obj.data)
print("size",obj.dimensions,"edges",sum(not e.is_contiguous for e in bm.edges),
      "vertices",sum(not v.is_manifold for v in bm.verts),
      "degenerate",sum(f.calc_area()<1e-10 for f in bm.faces),flush=True)
bm.free()
scene = bpy.context.scene
bpy.ops.object.camera_add(location=(85,-180,82))
cam = bpy.context.object
cam.rotation_euler = (Vector((0,0,50))-cam.location).to_track_quat("-Z","Y").to_euler()
scene.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = 115
cam.data.clip_end = 500
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.show_cavity = True
scene.render.resolution_x = 540
scene.render.resolution_y = 760
scene.render.filepath = str(folder/"Prototype.png")
bpy.ops.render.render(write_still=True)
