import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from adapter import *

dest=Path(bpy.data.filepath).parent
key=keys['Vault and nape']
assert key.value==1
def snapshot():
    return (np.array([[np.array(b.matrix_basis),np.array(b.bone.matrix_local)] for b in rig.pose.bones]),
        {o.name:(np.array(o.matrix_world),o.data.ortho_scale) for o in scene.objects if o.type=='CAMERA'},
        {k.name:(k.value,coords(k.data)) for k in keys})
bones,cams,values=snapshot()
report=dict(model=digest(Path(bpy.data.filepath)),parent=digest(parent),bones=len(bones),cameras=len(cams))
for level in (1,2):
    sub.show_viewport=True
    sub.levels=level
    for mode in ['POSE','REST']:
        rig.data.pose_position=mode
        key.value=1
        final=points()
        mesh=head.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        mesh.calc_loop_triangles()
        tri=np.empty((len(mesh.loop_triangles),3),np.int32)
        mesh.loop_triangles.foreach_get('vertices',tri.ravel())
        key.value=0
        initial=points()
        changed=abs(initial-final).max(axis=1)>1e-7
        faces=tri[(initial[tri,2]>min(initial[changed,2].min(),1.4)-.02).any(axis=1)]
        a=crossings(initial,faces)
        b=crossings(final,faces)
        result=dict(before=len(a),after=len(b),new=len(b-a),reversed=int(((normals(initial,faces)*normals(final,faces)).sum(1)<=0).sum()),triangles=len(faces))
        report[mode+str(level)]=result
        print(level,mode,result,flush=True)
        assert result['new']==result['reversed']==0
sub.show_viewport=False
off=pair()
bpy.ops.wm.open_mainfile(filepath=str(parent),use_scripts=False)
scene=bpy.context.scene
head=scene.objects['Body-first MPFB base']
rig=scene.objects['MPFB pose rig']
keys=head.data.shape_keys.key_blocks
b,c,k=snapshot()
assert np.allclose(b,bones,atol=1e-6,rtol=0)
assert c.keys()==cams.keys()
for name,(m,scale) in c.items():
    assert np.allclose(m,cams[name][0],atol=1e-6,rtol=0) and scale==cams[name][1]
assert len(k)+1==len(values)
for name,(v,xyz) in k.items():
    assert values[name][0]==v and np.array_equal(values[name][1],xyz)
head.modifiers['Head review subdivision'].show_viewport=False
rig.data.pose_position='REST'
assert np.array_equal(points(head),off[0])
rig.data.pose_position='POSE'
assert np.array_equal(points(head),off[1])
report.update(prior_keys=len(k),reversible=True)
(dest/'surface.json').write_text(json.dumps(report,indent=2))
print('Verified',len(k),flush=True)
