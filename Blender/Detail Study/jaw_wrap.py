"""Add bilateral controls in Zoth's fitted coordinates, leaving both at zero."""
from pathlib import Path
import json
import sys
import zipfile
import bpy
from mathutils import Vector
import numpy as np

folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parents[1] / "assets"))
from check_targets import crossings, normals

obj = bpy.data.objects["Zoth MPFB"]
keys = obj.data.shape_keys.key_blocks
names = ("Jaw_body_width", "Mouth_corner_wrap")
assert Path(bpy.data.filepath).resolve() == folder / "Zoth detail fit.blend"
assert not any(n in keys for n in names)
original = {k.name:k.value for k in keys}

def fade(t):
    t = np.clip(t, 0., 1.)
    return t*t*(3-2*t)

def mix():
    temp = obj.shape_key_add(name="Measure", from_mix=True)
    points = np.array([v.co[:] for v in temp.data])
    obj.shape_key_remove(temp)
    return points

base = mix()
x, y, z = base[:13380].T
w, d = abs(x), -y
# Follow the rising lower edge from the chin to the angle behind the tusks.
height = .667 + .024*fade((.143-d)/.067)
jaw = fade((w-.022)/.041)*fade((d-.046)/.039)*fade((.164-d)/.045)
jaw *= fade((z-height+.042)/.030)*fade((height+.048-z)/.037)
# Bend both lips together in plan view. Keep the central seam and nose fixed.
band = fade((z-.672)/.021)*fade((.726-z)/.021)
wrap = band*fade((d-.099)/.039)*fade((.066-w)/.027)*fade((w-.003)/.035)
offsets = {names[0]: np.column_stack((np.sign(x)*.006*jaw,0*x,0*x)),
           names[1]: np.column_stack((np.sign(x)*.0025*wrap,.008*wrap,0*x))}

with zipfile.ZipFile(folder/"Zoth-JawWrap.zip","w",zipfile.ZIP_DEFLATED) as pack:
    meta = {}
    for name, delta in offsets.items():
        key = obj.shape_key_add(name=name,from_mix=False)
        indices = np.flatnonzero(np.abs(delta).max(axis=1)>1e-6)
        rows = []
        for i in indices:
            dx,dy,dz = delta[i]
            rows.append(f"{i} {10*dx:.7f} {10*dz:.7f} {-10*dy:.7f}")
            key.data[int(i)].co += Vector(delta[i])
        key.value = 0
        meta[name] = dict(type="target",category="MakeOrc",description=name.replace("_"," "))
        pack.writestr("targets/MakeOrc/"+name+".target","\n".join(rows)+"\n")
        print(name,len(rows),"max mm",1000*np.abs(delta).max(axis=0),flush=True)
    pack.writestr("packs/makeorc_jawwrap.json",json.dumps(meta,indent=2))

text = bpy.data.texts["Detail controls.json"]
mapping = json.loads(text.as_string())
for name in (*names,"Mandible_angle_width","Masseter_fullness","Jaw_chin_breadth",
             "Muzzle_width","Lip_span"):
    assert name in keys
    mapping[name] = {"positive":[name]}
mapping["mouth-scale-depth-decr-incr"] = {"negative":["mouth-scale-depth-decr"],
                                         "positive":["mouth-scale-depth-incr"]}
text.clear()
text.write(json.dumps(mapping,indent=2))
obj.data.calc_loop_triangles()
faces = np.array([t.vertices[:] for t in obj.data.loop_triangles if max(t.vertices)<13380])
old = crossings(base,faces)
for width,curve in [(1,0),(0,1),(.5,.5),(1,1),(0,0)]:
    keys[names[0]].value,keys[names[1]].value = width,curve
    current = mix()
    hits = crossings(current,faces)-old
    flips = (normals(base,faces)*normals(current,faces)).sum(axis=1)<0
    print(width,curve,len(hits),int(flips.sum()),"corner mm",1000*(current[424]-base[424]),flush=True)
    assert not hits and not flips.any()
assert np.array_equal(base,current)
obj.active_shape_key_index = keys.find(names[0])
path = folder/"Zoth jaw and wrap.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(path))
bpy.ops.wm.open_mainfile(filepath=str(path))
obj = bpy.data.objects["Zoth MPFB"]
keys = obj.data.shape_keys.key_blocks
assert all(keys[n].value==v for n,v in original.items())
assert all(keys[n].value==0 for n in names) and np.array_equal(base,mix())
print("Verified unchanged starting shape")
