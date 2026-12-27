"""Apply the hand-authored preset and validate it before saving or rendering."""
import bpy
import numpy as np
import sys,json
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view

out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parents[1]/"assets"))
from check_targets import crossings,normals
s=bpy.context.scene
o=s.objects["Zoth MPFB"]
keys=o.data.shape_keys.key_blocks

def sample():
    key=o.shape_key_add(name="Temporary check",from_mix=True)
    try:
        return np.array([v.co[:] for v in key.data])
    finally:
        o.shape_key_remove(key)

a=sample()
settings=json.loads((out/"manual.json").read_text())
changes={}
for name,value in settings.items():
    assert 0<=value<=1
    changes[name]=[keys[name].value,value]
    keys[name].value=value
b=sample()
o.data.calc_loop_triangles()
faces=np.array([t.vertices[:] for t in o.data.loop_triangles if max(t.vertices)<13380])
hits=crossings(b,faces)-crossings(a,faces)
flips=(normals(a,faces)*normals(b,faces)).sum(axis=1)<0
print("Crossings",len(hits),[faces[i].tolist() for i,j in list(hits)[:4]],"reversals",faces[flips][:6],flush=True)
assert not hits and not flips.any()

sub=o.modifiers["Review subdivision"]
old=sub.levels
sub.levels=sub.render_levels
s.camera=s.objects["commanding"]
bpy.context.view_layer.update()
m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
views=["commanding","front","side"]
def point(view,i):
    p=world_to_camera_view(s,s.objects[view],o.matrix_world@m.vertices[i].co)
    return [501*p.x,585*(1-p.y)]
landmarks={v:{str(i):point(v,i) for i in [5416,12015,747,468,493,449,476,7209,7231,500,7249]} for v in views}
print("Landmarks",[(v,landmarks[v]["5416"],landmarks[v]["747"]) for v in views],flush=True)
sub.levels=old
draft="draft" in sys.argv
if draft:
    s.render.resolution_percentage=100
    s.cycles.samples=5
else:
    s["Study"]=out.name
    s.render.filepath="//commanding.png"
    (out/"measurements.json").write_text(json.dumps(dict(changes=changes,points=landmarks),indent=2)+"\n")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"Zoth refined.blend"))
s.render.use_persistent_data=True
for v in views:
    s.camera=s.objects[v]
    s.render.filepath=str(out/(("draft-" if draft else "")+v+".png"))
    bpy.ops.render.render(write_still=True)
