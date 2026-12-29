"""Compare the reopened original, control and revised assemblies in Blender."""
from pathlib import Path
import bpy,sys,json,hashlib
import numpy as np
h=Path(__file__).resolve().parent
study='Body-First Study 07 - Beard'
archive=np.load(h/'review.npz')
name='Hands - palm and wrist volume'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def points(obj):
    bpy.context.view_layer.update()
    v=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
    p=np.empty((len(v),3),'f')
    v.foreach_get('co',p.ravel())
    m=np.array(obj.matrix_world)
    return p@m[:3,:3].T+m[:3,3]
def snapshot(folder,modified=False):
    model=folder/'Unarmored Zoth.blend'
    checks=json.loads((folder/'checks.json').read_text())
    assert digest(model)==checks['model']
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    body=scene.objects['Body-first MPFB base']
    bones=scene.objects['MPFB pose rig']
    keys=body.data.shape_keys.key_blocks
    assert (name in keys)==modified
    data={'rig':np.array([[b.matrix_basis,b.bone.matrix_local] for b in bones.pose.bones]),
          'cameras':np.array([np.r_[np.array(o.matrix_world).ravel(),o.data.ortho_scale] for o in sorted(scene.objects,key=lambda o:o.name) if o.type=='CAMERA']),
          'controls':np.array([k.value for k in keys if k.name!=name])}
    hair=scene.objects['Beard']
    xyz=np.empty((len(hair.data.points),3),'f')
    hair.data.attributes['position'].data.foreach_get('vector',xyz.ravel())
    data['strands']=xyz
    sub=body.modifiers['Head review subdivision']
    for mode in ('REST','POSE'):
        bones.data.pose_position=mode
        sub.show_viewport=False
        p=points(body)
        if modified:
            assert keys[name].value==1
            key=keys[name]
            key.value=0
            baseline=points(body)
            delta=archive['C_'+mode]-archive['A_'+mode]
            assert np.max(abs(p-baseline-delta))<1e-6
            print('Hand displacement mm',mode,1000*np.linalg.norm(p-baseline,axis=1).max())
        data[mode+' cage']=points(body)
        sub.show_viewport=True
        sub.levels=2
        data[mode+' smooth']=points(body)
        for o in scene.objects:
            if o.name.startswith(('Preview eye','Mandibular tusk')):data[mode+' '+o.name]=points(o)
        data[mode+' beard matrix']=np.array(hair.matrix_world)
        if modified:key.value=1
    return data
baseline=snapshot(h.parent/study)
report={}
for run in ['control','hands']:
    folder=h/('run-'+run)/'Blender'/study
    if not (folder/'checks.json').exists():
        assert 'partial' in sys.argv
        continue
    values=snapshot(folder,run=='hands')
    assert values.keys()==baseline.keys()
    errors={k:float(np.max(abs(baseline[k]-values[k]))) for k in values}
    print(run,errors,flush=True)
    report[run]=dict(model=digest(folder/'Unarmored Zoth.blend'),max_component_errors=errors)
    assert max(errors.values())<1e-6
(h/'comparison.json').write_text(json.dumps(report,indent=2))
