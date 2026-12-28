"""Editable bilateral shoulder profile experiment. Run on Foot fit.blend only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from review_stage4 import *
rest=state('REST')
rp=contact(rest)[0]
state('POSE')
bp=contact(base_skin)[0]
key=body.shape_key_add(name='Shoulder slope and cap',from_mix=False)
temp=body.shape_key_add(name='verify',from_mix=True)
assert np.max(abs(np.array([body.matrix_world @ v.co for v in temp.data[:len(rest)]])-rest))<1e-5
body.shape_key_remove(temp)
x,y,z=rest.T
u=abs(x)
def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)
def bell(t):
    return np.exp(-t*t)
ridge=smooth((u-.090)/.075)*smooth((.287-u)/.105)*smooth((z-1.314)/.144)*smooth((1.55-z)/.046)
cap=smooth((u-.175)/.10)*smooth((.35-u)/.06)*bell((z-1.346)/.048)*smooth((z-1.26)/.06)
def normal(p):
    a,b,c=p[tris].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    return n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-14)
def apply_shape(drop,bulk):
    delta=np.stack((np.sign(x)*cap*bulk,cap*bulk*np.tanh(y/.04),-ridge*drop),1)
    local=delta@np.linalg.inv(np.array(body.matrix_world)[:3,:3]).T
    for i in np.flatnonzero(np.linalg.norm(local,axis=1)>0):
        key.data[int(i)].co=key.relative_key.data[int(i)].co+Vector(local[i])
    key.value=1
    body.data.update()
def checks(p,b,pairs):
    a=contact(p)[0]
    return dict(new=len(a-pairs),removed=len(pairs-a),flips=int(((normal(p)*normal(b)).sum(1)<0).sum()))
for drop,bulk in [(.029,.006),(.031,.007),(.033,.007),(.035,.008)]:
    apply_shape(drop,bulk)
    p=state('POSE')
    m,rr=measure(p)
    print('TEST',drop,bulk,[[round(float(r['width_error_px']),1) for r in rr[v][:8]] for v in rr],checks(p,base_skin,bp),checks(state('REST'),rest,rp),flush=True)
from collections import Counter
faces=tris[(frontal_y[tris].max(1)>82)&(frontal_y[tris].min(1)<1007)]
def group(i):
    weights=Counter()
    for idx in faces[i]:
        for g in body.data.vertices[int(idx)].groups:
            name=body.vertex_groups[g.group].name
            if name in rig.pose.bones: weights[name]+=g.weight
    return weights.most_common(1)[0][0]
groups=Counter(' / '.join(sorted([group(i),group(j)])) for i,j in bp)
print('CONTACTS',groups,flush=True)
apply_shape(.031,.007)
r=state('REST')
p=state('POSE')
m,rows=measure(p)
data=dict(means=m,rows=rows,pose=checks(p,base_skin,bp),rest=checks(r,rest,rp),contacts=groups,
          floor=supports(p)-ground,source=hashlib.sha256(source.read_bytes()).hexdigest())
for name,mask in [('head',frontal_y<110),('lower',frontal_y>320)]:
    data[name]=np.linalg.norm(p-base_skin,axis=1)[mask].max()
for mode in ['pose','rest']:
    assert not data[mode]['new'] and not data[mode]['flips']
assert data['head']<1e-6 and data['lower']<1e-6
assert_basis(frozen_pose)
assert all(body.data.shape_keys.key_blocks[k].value==v for k,v in report['final_keys'].items())
key.value=0
assert np.max(abs(skin()[0]-base_skin))<1e-6
key.value=1
assert np.max(abs(skin()[0]-p))<1e-6
save('shoulder',data)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Shoulder trial.blend'),copy=True)
render_set('trial',[('POSE',['front','back','right','review']),('REST',['review','front','back'])])
