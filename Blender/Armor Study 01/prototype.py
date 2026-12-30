"""Build a disposable display print in mm. Never save over the editable rig."""
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector
import numpy as np
import sys

folder = Path(__file__).resolve().parent
unarmored = "--unarmored" in sys.argv
if unarmored:
    folder = folder / "Unarmored"
    folder.mkdir(exist_ok=True)
scene = bpy.context.scene
assert any(".matcreator" in o.name for o in scene.objects) != unarmored
body = scene.objects["Body-first MPFB base"]
for m in body.modifiers:
    if m.name.startswith("Delete."):
        m.show_viewport = False
for o in scene.objects:
    if ".matcreator" in o.name:
        sub = o.modifiers.new("Print smoothing","SUBSURF")
        sub.levels = 1
        m = o.modifiers.new("Print backing","SOLIDIFY")
        m.thickness = .018
        m.offset = 1 if "jupiter7" in o.name else -1
bpy.context.view_layer.update()
graph = bpy.context.evaluated_depsgraph_get()
parts = []
for o in list(scene.objects):
    if o.type != "MESH" or o.hide_render:
        continue
    mesh = bpy.data.meshes.new_from_object(o.evaluated_get(graph))
    mesh.transform(o.matrix_world)
    if unarmored and o == body:
        # The atlas shorts have no physical edge. Emboss only the print copy.
        mesh.update()
        coords = np.empty((len(mesh.vertices), 3), "f")
        normals = np.empty_like(coords)
        mesh.vertices.foreach_get("co", coords.ravel())
        mesh.vertices.foreach_get("normal", normals.ravel())
        x, y, z = coords.T
        top = 1.046 - .024 * np.clip(-y/.12, 0, 1) - z
        hem = z - (.692 + .012*np.cos(x*29))
        edge = np.minimum(top, hem)
        amount = np.clip(edge/.009, 0, 1) * (.010 + .007*np.clip((.032-edge)/.008, 0, 1))
        amount *= np.clip((.241-np.abs(x))/.012, 0, 1)
        coords += normals * amount[:, None]
        mesh.vertices.foreach_set("co", coords.ravel())
        mesh.update()
    part = bpy.data.objects.new("Print " + o.name, mesh)
    scene.collection.objects.link(part)
    parts.append(part)
    o.hide_render = True
hair = scene.objects["Beard"]
hair.hide_render = True
p = np.empty((len(hair.data.points),3),'f')
hair.data.attributes["position"].data.foreach_get("vector",p.ravel())
bm = bmesh.new()
for point in p[::7]:
    bm.verts.new(hair.matrix_world @ Vector(point))
hull = bmesh.ops.convex_hull(bm,input=list(bm.verts))
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context="VERTS")
mesh = bpy.data.meshes.new("Solid beard")
bm.to_mesh(mesh)
bm.free()
beard = bpy.data.objects.new("Beard proxy",mesh)
scene.collection.objects.link(beard)
parts.append(beard)
bpy.ops.object.select_all(action="DESELECT")
for o in parts:
    o.select_set(True)
obj = parts[0]
bpy.context.view_layer.objects.active = obj
bpy.ops.object.join()
xyz = np.empty((len(obj.data.vertices),3),"f")
obj.data.vertices.foreach_get("co",xyz.ravel())
print("bounds",xyz.min(0),xyz.max(0),flush=True)
scale = 100 / np.ptp(xyz[:,2])
xyz[:,2] -= xyz[:,2].min()
xyz *= scale
obj.data.vertices.foreach_set("co",xyz.ravel())
obj.data.update()
bpy.ops.mesh.primitive_cylinder_add(vertices=128,radius=23,depth=3,location=(0,0,-.65))
base = bpy.context.object
base.scale.y = .75
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.ops.object.join()
obj.data.remesh_voxel_size = .18
obj.data.use_remesh_preserve_volume = False
bpy.ops.object.voxel_remesh()
bm = bmesh.new()
bm.from_mesh(obj.data)
# Retain the largest connected outer surface, removing sealed inner shells.
groups = []
for seed in bm.verts:
    if seed.tag:
        continue
    seed.tag = True
    group = [seed]
    for v in group:
        for edge in v.link_edges:
            w = edge.other_vert(v)
            if not w.tag:
                w.tag = True
                group.append(w)
    groups.append(group)
groups.sort(key=len,reverse=True)
print("shells",list(map(len,groups[:12])),flush=True)
bmesh.ops.delete(bm,geom=[v for group in groups[1:] for v in group],context="VERTS")
for _ in range(3):
    bmesh.ops.smooth_vert(bm,verts=list(bm.verts),factor=.55,use_axis_x=True,use_axis_y=True,use_axis_z=True)
z = min(v.co.z for v in bm.verts)
for v in bm.verts:
    v.co.z = max(0,v.co.z-z-.18)
bmesh.ops.triangulate(bm,faces=list(bm.faces))
bad = sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)
print("bad edges",bad,"volume",bm.calc_volume(signed=True),"height",max(v.co.z for v in bm.verts),flush=True)
assert not bad and bm.calc_volume(signed=True)>0
bm.to_mesh(obj.data)
bm.free()
bpy.ops.wm.stl_export(filepath=str(folder/"Zoth prototype.stl"),export_selected_objects=True)


