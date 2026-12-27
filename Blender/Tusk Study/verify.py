"""Check the fitted control mesh against the prior fit."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np

folder = Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parents[1]/"assets"))
from check_targets import crossings, normals

obj = bpy.context.scene.objects["Zoth MPFB"]
keys = obj.data.shape_keys.key_blocks
result = json.loads((folder/"results.json").read_text())
def mix():
    key = obj.shape_key_add(name="Inspect surface",from_mix=True)
    points = np.array([v.co[:] for v in key.data])
    obj.shape_key_remove(key)
    return points


from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
scene = bpy.context.scene
obj.modifiers["Review subdivision"].levels = 2
bpy.context.view_layer.update()
surf = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
prior = json.loads((folder.parent/"Native Fit/results.json").read_text())
for r,(name,_,_,xy) in zip(prior["points"],result["measurements"]):
    p = Vector(np.array(r["barycentric"]) @ np.array([surf.data.vertices[i].co for i in r["triangle"]]))
    camera = scene.objects[r["view"]]
    uv = world_to_camera_view(scene,camera,obj.matrix_world @ p)
    assert np.max(abs(np.array([uv.x*501,(1-uv.y)*585])-xy))<.02
    direction = (obj.matrix_world.inverted()@camera.matrix_world).to_3x3()@Vector((0,0,-1))
    ok,hit,_,_ = surf.ray_cast(p-direction*3,direction)
    if not ok or (obj.matrix_world.to_3x3()@(hit-p)).length>.00005:
        print("Occluded",name,(obj.matrix_world.to_3x3()@(hit-p)).length)
print("Materials", [(m.name,m.diffuse_color[:]) for m in obj.data.materials])
after = mix()
for name,(start,value,_) in result["sliders"].items():
    assert abs(keys[name].value-value)<1e-5
    keys[name].value = start
before = mix()
mesh = obj.data
mesh.calc_loop_triangles()
faces = np.array([t.vertices[:] for t in mesh.loop_triangles if max(t.vertices)<13380])
hits = crossings(after,faces)-crossings(before,faces)
flips = (normals(before,faces)*normals(after,faces)).sum(axis=1)<0
print("New crossings",len(hits),"flips",int(flips.sum()))
if hits:
    print("Example",[(faces[i].tolist(),faces[j].tolist()) for i,j in sorted(hits)[:4]])
print("Reversed",faces[flips][:5])
assert not hits and not flips.any()
