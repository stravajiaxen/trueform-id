"""Verify opposed weights and check the fitted control mesh against the prior fit."""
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
prior = json.loads((folder.parent/"Silhouette Fit/results.json").read_text())
for name,ends in json.loads((folder/"native.json").read_text()).items():
    for prefix in (["l-","r-"] if name.startswith("eye-") else [""]):
        a,b = [keys[prefix+name+"-"+end].value for end in ends]
        assert a*b==0 and abs(b-a-result["native_signed"][name][1])<1e-5


def mix():
    key = obj.shape_key_add(name="Inspect surface",from_mix=True)
    points = np.array([v.co[:] for v in key.data])
    obj.shape_key_remove(key)
    return points


after = mix()
for name,(start,_,_) in result["sliders"].items():
    keys[name].value = prior["sliders"][name][1] if name in prior["sliders"] else start
    if name.startswith("l-eye-"):
        keys["r-"+name[2:]].value = start
before = mix()
mesh = obj.data
mesh.calc_loop_triangles()
faces = np.array([t.vertices[:] for t in mesh.loop_triangles if max(t.vertices)<13380])
hits = crossings(after,faces)-crossings(before,faces)
flips = (normals(before,faces)*normals(after,faces)).sum(axis=1)<0
print("New crossings",len(hits),"flips",int(flips.sum()))
if hits:
    print("Example",[(faces[i].tolist(),faces[j].tolist()) for i,j in sorted(hits)[:4]])
assert not hits and not flips.any()
