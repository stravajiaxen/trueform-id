from pathlib import Path
import sys
work=Path(__file__).resolve().parent
sys.path.insert(0,str(work.parent/'Body-First Study 06 - Eyes and Tusks'))
from attach import *
model=work/'Unarmored Zoth.blend'

assert Path(bpy.data.filepath)==model
obj=scene.objects['Beard']
assert obj.parent==rig and obj.parent_bone=='head'
a=np.load(work/'anchors.npz')
hair=obj.data
xyz=np.empty((len(hair.points),3),'f')
hair.attributes['position'].data.foreach_get('vector',xyz.ravel())
xyz=xyz.reshape(-1,6,3)
recipe=read(work/'recipe.json')
assert json.loads(obj['recipe'])==recipe
assert np.isfinite(xyz).all()
assert np.allclose(xyz[:,0],a['roots']-recipe['style']['embed']*a['norm'],atol=1e-6,rtol=0)
report=dict(count=len(xyz),model=digest(model),parent=digest(result))
def snapshot():
    return dict(rig=np.array([[np.array(b.matrix_basis),np.array(b.bone.matrix_local)] for b in rig.pose.bones]),
        cameras={o.name:(np.array(o.matrix_world),o.data.ortho_scale) for o in scene.objects if o.type=='CAMERA'},
        keys={k.name:k.value for k in head.data.shape_keys.key_blocks})
def state():
    out={}
    for mode in ['REST','POSE']:
        rig.data.pose_position=mode
        sub.show_viewport=False
        out[mode]=points(head)
        sub.show_viewport=True
        sub.levels=2
        p=points(head)
        out[mode+'2']=p
        for o in scene.objects:
            if o.type=='MESH' and o!=head:
                m=np.array(head.matrix_world.inverted()@o.matrix_world)
                out[mode+o.name]=points(o)@m[:3,:3].T+m[:3,3]
        if 'Beard' not in scene.objects:continue
        m=np.array(head.matrix_world.inverted()@obj.matrix_world)
        q=xyz@m[:3,:3].T+m[:3,3]
        target=np.einsum('ij,ijk->ik',a['weights'],p[a['faces']])
        delta=np.linalg.norm(q[:,0]-target,axis=1)*1000
        checks=dict(root_p99_mm=np.percentile(delta,99),root_max_mm=delta.max())
        for name in recipe['obstacles']:
            v,t=body_coords(scene.objects[name])
            tooth=bvh(v,t)
            near=q[((q>v.min(0)-.01)&(q<v.max(0)+.01)).all(2).any(1)]
            count=0
            for strand in near:
                for x,y in zip(strand,strand[1:]):
                    if tooth.ray_cast(x,y-x,np.linalg.norm(y-x))[0] is not None:count+=1
            checks[name]=dict(crossings=count,nearest_mm=float(np.min(distances(tooth,near.reshape(-1,3)))))
        print(mode,checks,flush=True)
        report[mode]=checks
    return out
before=snapshot()
fitted=state()
bpy.ops.wm.open_mainfile(filepath=str(result),use_scripts=False)
scene=bpy.context.scene
head=scene.objects['Body-first MPFB base']
rig=scene.objects['MPFB pose rig']
sub=head.modifiers['Head review subdivision']
after=snapshot()
assert before['keys']==after['keys']
assert np.allclose(before['rig'],after['rig'],atol=1e-6,rtol=0)
for name,(m,scale) in before['cameras'].items():
    n,t=after['cameras'][name]
    assert np.allclose(m,n,atol=1e-6,rtol=0) and scale==t
original=state()
assert fitted.keys()==original.keys()
report['max_drift_mm']={k:float(np.max(abs(fitted[k]-v))*1000) for k,v in original.items()}
assert max(report['max_drift_mm'].values())<.001
(work/'checks.json').write_text(json.dumps(report,indent=2))
print('Verified',report['max_drift_mm'])
