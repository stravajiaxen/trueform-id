"""Feasibility probes for two new localized, symmetric skin deformation fields.

This is deliberately a read-only diagnostic, not a production target pack.
The face and ear displacement fields are defined on the selected fitted model;
do not treat them as generally safe MPFB targets. Eyeballs are not moved here.
"""
import bpy, json, sys
import numpy as np
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'assets'))
from check_targets import crossings,normals
scene=bpy.context.scene;head=scene.objects['Zoth MPFB'];sub=head.modifiers['Review subdivision'];sub.levels=sub.render_levels
def mixed():
    k=head.shape_key_add(name='Probe mix',from_mix=True);p=np.array([v.co[:] for v in k.data]);head.shape_key_remove(k);return p
def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
def project(v,p):
    q=world_to_camera_view(scene,scene.objects[v],head.matrix_world@Vector(p));return np.array([501*q.x,585*(1-q.y)])
def measures():
    bpy.context.view_layer.update();mesh=head.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    return {v:{'tip':project(v,mesh.vertices[5416].co).tolist(),
               'lid_mean_x':float(np.mean([project(v,mesh.vertices[i].co)[0] for i in [18,1,44]]))} for v in ('front','side','commanding')}
base=mixed();basis=np.array([v.co[:] for v in head.data.vertices]);head.data.calc_loop_triangles()
faces=np.array([t.vertices[:] for t in head.data.loop_triangles if max(t.vertices)<13380]);original_cross=crossings(base,faces);original_normals=normals(base,faces)
# Ear tip direction measured from the midpoint of the two attachments.
tip=base[5416];anchor=(base[5414]+base[5769])/2;axis=tip-anchor
ear=np.zeros_like(base)
for i in range(5413,5771):
    t=(base[i]-anchor)@axis/(axis@axis)
    w=smooth((t-.22)/.78)
    # Extra taper near the scalp, to leave the skull and root stationary.
    w*=smooth((-base[i,0]-.06)/.025)
    j=int(np.argmin(((basis-basis[i]*[-1,1,1])**2).sum(axis=1)))
    assert np.linalg.norm(basis[j]-basis[i]*[-1,1,1])<.0001
    ear[i]=w*np.array([-.008,.011,0.]);ear[j]=ear[i]*[-1,1,1]
# Local socket depth probe: smooth posterior shift around eye aperture, with
# support faded to zero away from the orbit and only on anterior facial skin.
eye=np.zeros_like(base);x,y,z=base[:13380].T
radius=np.sqrt(((abs(x)-.035)/.033)**2+((z-.771)/.037)**2)
w=smooth((1.0-radius)/.55)*smooth((-y-.085)/.025)
eye[:13380,1]=.008*w
print('BASE',json.dumps(measures()),flush=True)
for name,offset in [('Ear tip extension',ear),('Socket recession skin-only',eye)]:
    k=head.shape_key_add(name=name,from_mix=False);k.value=0
    for i in np.flatnonzero(np.linalg.norm(offset,axis=1)>1e-8):k.data[int(i)].co+=Vector(offset[i])
    for amount in (.25,.5,.75,1.):
        k.value=amount;p=mixed();hits=len(crossings(p,faces)-original_cross);flips=int(((normals(p,faces)*original_normals).sum(1)<0).sum())
        print(name,amount,json.dumps(dict(measures=measures(),new_crossings=hits,reversed_normals=flips)),flush=True)
    head.shape_key_remove(k)
assert np.max(np.abs(mixed()-base))<1e-6
print('No geometry saved; separate eye proxy transforms require dedicated validation.',flush=True)
