"""Verify the reopened shoulder trial with its key enabled and disabled."""
from pathlib import Path
import sys,json
import bpy,numpy as np
from mathutils import Quaternion
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from fit_macros import body,rig,skin,cameras,supports,project,tris
sys.path.insert(0,str(here.parents[1]/'assets'))
from check_targets import crossings
folder=here/'Stage 4 review'
report=json.loads((here/'foot-results.json').read_text())
key=body.data.shape_keys.key_blocks['Shoulder slope and cap']
assert key.value==1
assert all(body.data.shape_keys.key_blocks[k].value==v for k,v in report['final_keys'].items())
for v,cam in cameras.items():
    assert np.allclose(np.array(cam.matrix_world),report['camera_matrices'][v],atol=1e-6)
    assert cam.data.ortho_scale==report['camera_scales'][v]
for name,q in report['pose_quaternions_wxyz'].items():
    assert abs(rig.pose.bones[name].matrix_basis.to_quaternion().dot(Quaternion(q)))>.999999
ground=json.loads((here/'segment-results.json').read_text())['ground_plane_z']
results={}
for mode in ['POSE','REST']:
    rig.data.pose_position=mode
    key.value=0
    p=skin()[0]
    y=project('front',p)[:,1]
    faces=tris[(y[tris].max(1)>82)&(y[tris].min(1)<1007)]
    key.value=1
    q=skin()[0]
    a,b=[crossings(points,faces) for points in (p,q)]
    assert a==b
    results[mode]=dict(contacts=len(b),max_move=float(np.linalg.norm(q-p,axis=1).max()))
    if mode=='POSE':
        sub=body.modifiers.new('review','SUBSURF')
        sub.levels=1
        results[mode]['floor_subdiv']=(supports(skin()[0])-ground).tolist()
        body.modifiers.remove(sub)
print('VERIFIED',results)
(folder/'verified.json').write_text(json.dumps(results,indent=2))
