"""Read-only sensitivity audit of crown, orbital depth, and ear tip controls.

Open a saved Zoth blend in background Blender, then run this script. Optional
stock target root is supplied after --. Missing native targets are embedded
temporarily in memory, never installed or saved. Projections are reference px.
"""
import bpy, gzip, json, sys
import numpy as np
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'assets'))
from check_targets import crossings,normals
scene=bpy.context.scene;head=scene.objects['Zoth MPFB'];keys=head.data.shape_keys.key_blocks
native=Path(sys.argv[-1]) if '--' in sys.argv else None
sub=head.modifiers['Review subdivision'];sub.levels=sub.render_levels
views=['front','side','commanding'];cams={v:scene.objects[v] for v in views}
def project(v,p):
    q=world_to_camera_view(scene,cams[v],head.matrix_world@Vector(p));return [501*q.x,585*(1-q.y)]
def projection_map(v):
    zero=np.array(project(v,[0,0,0]));return np.vstack([np.array(project(v,p))-zero for p in np.eye(3)]),zero
maps={v:projection_map(v) for v in views}
def evaluated():
    bpy.context.view_layer.update();mesh=head.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    a=np.empty(3*len(mesh.vertices),dtype=np.float32);mesh.vertices.foreach_get('co',a);return a.reshape(-1,3)
def mix():
    tmp=head.shape_key_add(name='Audit mix',from_mix=True)
    a=np.array([v.co[:] for v in tmp.data]);head.shape_key_remove(tmp);return a
def measures():
    p=evaluated(); crown=p[p[:,2]>.75]; result={}
    for v,(mat,zero) in maps.items():
        xy=crown@mat+zero;result[v]={'crown_top_y':float(xy[:,1].min()),'ear_tip':project(v,p[5416]),
            'lid_mean_x':float(np.mean([project(v,p[i])[0] for i in [18,1,44]]))}
    return result

def ensure(name,region):
    if name in keys:return keys[name],True
    path=native/region/(name+'.target.gz') if native else None
    if not path or not path.is_file():return None,False
    k=head.shape_key_add(name=name,from_mix=False)
    with gzip.open(path,'rt') as f:
        for row in f:
            i,x,h,d=map(float,row.split());k.data[int(i)].co+=Vector((x,-d,h))*.1
    k.value=0.
    return k,False

baseline=measures();base=mix();head.data.calc_loop_triangles()
faces=np.array([t.vertices[:] for t in head.data.loop_triangles if max(t.vertices)<13380]);old_hits=crossings(base,faces);old_normals=normals(base,faces)
print('BASELINE',json.dumps(baseline),flush=True)
print('OBJECTS',[(o.name,list(o.location),o.parent.name if o.parent else None) for o in scene.objects if 'eye' in o.name.lower()],flush=True)
tests=[('Rounded vault',None,1),('head-round','head',1),('head-scale-vert-incr','head',1),('forehead-scale-vert-incr','forehead',1),
       ('eye-push1-in','eyes',1),('eye-push1-out','eyes',1),('eye-push2-in','eyes',1),('eye-push2-out','eyes',1),('ear-shape-pointed','ears',1),('Ear_apex',None,1),('Helix_sweep',None,1),
       ('ear-trans-backward','ears',1),('ear-rot-backward','ears',1),('ear-scale-depth-incr','ears',1)]
for name,region,target in tests:
    names=['l-'+name,'r-'+name] if region in ('eyes','ears') else [name]
    blocks=[];loaded=[]
    for n in names:
        k,had=ensure(n,region)
        if k is not None:blocks.append(k);loaded.append(had)
    if len(blocks)!=len(names): print('MISSING',name,flush=True);continue
    saved={k.name:k.value for k in blocks}
    # Replace the opposing endpoint instead of combining mutually exclusive keys.
    for k in blocks:
        for end,other in [('in','out'),('out','in'),('incr','decr'),('backward','forward')]:
            if k.name.endswith('-'+end):
                opposing=keys.get(k.name[:-len(end)]+other)
                if opposing:saved[opposing.name]=opposing.value;opposing.value=0
        k.value=target
    result=measures();a=mix();hits=len(crossings(a,faces)-old_hits);flips=int(((normals(a,faces)*old_normals).sum(axis=1)<0).sum())
    result['checks']={'new_crossings':hits,'reversed_normals':flips}
    print('TEST',name,json.dumps({'already_embedded':loaded,'initial':saved,'endpoint':target,'measures':result}),flush=True)
    for n,value in saved.items(): keys[n].value=value
    for k,had in zip(blocks,loaded):
        if not had:head.shape_key_remove(k)
assert np.max(np.abs(mix()-base))<1e-6
print('Projection maps',json.dumps({v:a.tolist() for v,(a,_) in maps.items()}),flush=True)
print('Ear and lid control coordinates',json.dumps({str(i):base[i].tolist() for i in (5416,5414,5769,5428,18,1,44,63)}),flush=True)
print('Restored model in memory; no files saved.',flush=True)
