from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from transfer_common import *
"""Independent, read-only comparison of a saved candidate to the Release 1 skull."""
candidate=Path(bpy.data.filepath)
assert candidate.parent==here
params=read(old/'inspector.json')['parameters']
binding=ShapeKeyBindings(params,keys)
values=binding.read()
binding.verify(values)
assert keys['Shoulder slope and cap'].value==1
sub.show_viewport=False
cameras={c.name:(np.array(c.matrix_world),c.data.ortho_scale) for c in scene.objects if c.type=='CAMERA'}
assert len(cameras)==9
def skeleton():
    return np.array([[np.array(b.matrix_basis),np.array(b.bone.matrix_local)] for b in rig.pose.bones])
bones=skeleton()
fixed={k.name:k.value for k in keys}
posed=points()
rig.data.pose_position='REST'
rest=points()
rig.data.pose_position='POSE'
response={}
for param in params:
    name=param['id']
    trial=values.copy()
    trial[name]=param['upper'] if values[name]<param['upper']/2 else param['lower']
    binding.apply(trial)
    binding.verify(trial)
    delta=abs(points()-posed)
    assert delta[mask[:len(delta)]==0].max()<1e-7,name
    response[name]=float(delta.max())
    assert response[name]>1e-7,name
binding.apply(values)
assert np.max(abs(points()-posed))<1e-6
bpy.ops.wm.open_mainfile(filepath=str(source),use_scripts=False)
scene=bpy.context.scene
rig=scene.objects['MPFB pose rig']
original=scene.objects['Body-first MPFB base']
original.modifiers['Head review subdivision'].show_viewport=False
bpy.context.view_layer.update()
assert np.allclose(bones,skeleton(),atol=1e-6,rtol=0)
for n,(m,scale) in cameras.items():
    o=scene.objects[n]
    assert np.allclose(m,o.matrix_world,atol=1e-6,rtol=0) and o.data.ortho_scale==scale
changed=[k.name for k in original.data.shape_keys.key_blocks if fixed[k.name]!=k.value]
assert all(n.startswith('Head study · ') for n in changed)
f=np.load(here/'baseline.npz')['f']
checks={}
for mode,q in [('POSE',posed),('REST',rest)]:
    rig.data.pose_position=mode
    a=points(original)
    checks[mode]=geometry(a,q,f)
    assert not any(checks[mode].values())
print('Validated',len(response),changed,checks,flush=True)
write('verify-'+candidate.stem+'.json',dict(sha256=digest(candidate),changed=changed,checks=checks,responses=response,cameras=len(cameras),bones=len(bones)))
