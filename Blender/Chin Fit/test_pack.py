"""Exercise slider endpoints within each region on Zoth and the neutral mesh."""
import bpy
import sys
from pathlib import Path
from itertools import product
import numpy as np
import zipfile

root = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'assets'))
from check_targets import read_deltas, crossings, normals
obj = bpy.context.scene.objects["Zoth MPFB"]
mesh = obj.data
pack = root/'assets/lower_face/MakeOrc-LowerFace.zip'
deltas = read_deltas(mesh,pack)
with zipfile.ZipFile(pack) as z:
    names = [Path(n).stem for n in sorted(z.namelist()) if n.endswith('.target')]
mesh.calc_loop_triangles()
faces = np.array([t.vertices[:] for t in mesh.loop_triangles if max(t.vertices)<13380])
mix = obj.shape_key_add(name="Inspect",from_mix=True)
for key in [mix,mesh.shape_keys.key_blocks[0]]:
    a = np.array([tuple(v.co) for v in key.data])
    old = crossings(a,faces)
    n = normals(a,faces)
    for part in ("Chin","Helix","Lip"):
        group = deltas[[name.startswith(part+"_") for name in names]]
        for w in product([0,1],repeat=len(group)):
            b = a+np.einsum("i,ijk->jk",w,group)
            hits = crossings(b,faces)-old
            flips = (n*normals(b,faces)).sum(axis=1)<0
            assert not hits and not flips.any(), (key.name,part,w,len(hits),int(flips.sum()))
        print(key.name,part,2**len(group),"passed")
obj.shape_key_remove(mix)
