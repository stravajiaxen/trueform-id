"""Run on the accepted shoulder trial in factory mode."""
from pathlib import Path
import sys,gzip,json,hashlib
h=Path(__file__).resolve().parent
d=h.parent/'Body-First Study 01 - Camera and Pose'
sys.path[:0]=[str(d),str(h.parents[1]/'assets')]
import bpy,numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
HERE=d
shared=(d/'fit_macros.py').read_text(encoding='utf8')
exec(shared[shared.index('scene = bpy'):shared.index('macro_names =')])
exec(shared[shared.index('def pose_basis'):shared.index('def set_macros')])
exec(shared[shared.index('def row_spans'):shared.index('bone_for =')])
from check_targets import crossings,normals
import os
source=d/'Stage 4 review/Shoulder trial.blend'
assert Path(bpy.data.filepath)==source
frozen=pose_basis()
def state(mode):
    rig.data.pose_position=mode
    return skin()[0]
rest=state('REST')
posed=state('POSE')
# Hand outline picks in the 768 x 1024 unarmored views. Earliest rows
# govern wrist taper, the last four include uncertain curled digits.
rows=[430,450,465,475,485,495,505,515,525,535,545,555,565,575]
picks={
'frontR':([185,185,183,181,181,182,181,181,181,181,183,188,191,199],
          [240,230,226,223,224,234,238,240,241,245,245,246,224,233],595),
'frontL':([526,536,542,546,543,534,531,530,529,525,525,524,546,537],
          [580,581,583,586,586,585,585,586,586,586,584,581,577,571],595),
'backR':([531,539,544,544,535,530,528,527,524,523,523,547,539,531],
         [580,580,584,583,583,583,584,584,584,581,577,573,569,557],585),
'backL':([187,186,183,182,182,182,182,182,182,185,189,191,195,206],
         [235,228,223,223,230,236,239,240,242,244,245,220,228,236],585),
'rightR':([329,339,349,354,357,357,355,356,358,360,362,363,363,365],
          [389,394,399,402,405,413,419,425,426,429,429,430,426,424],596)}
def smooth(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)
y=project('front',posed)[:,1]
side=np.sign(rest[:,0])
zone=(abs(rest[:,0])>.395)&(rest[:,1]<-.065)&(y>360)
w=smooth((y-375)/90)*zone
palm=smooth((y-462)/40)
finger=smooth((y-525)/32)
local=posed.copy()
for sign,arm in [(-1,'R'),(1,'L')]:
    local[side==sign]-=np.array(rig.matrix_world@rig.pose.bones['wrist.'+arm].head)
sel={k:tris[(zone&(side==(-1 if k[-1]=='R' else 1)))[tris].all(1)] for k in picks}
def outline(p,k):
    uv=project(k[:-1],p)[sel[k]]
    a=uv.min((1,))[:,1]
    b=uv.max((1,))[:,1]
    result=[]
    for r in rows:
        s=row_spans(uv[(a<r+.031)&(b>r+.031)],r+.031)
        result.append([s[0,0],s[-1,1]])
    return np.array(result),b.max()
def report(p):
    out={}
    for k,(l,r,end) in picks.items():
        edges,tip=outline(p,k)
        err=edges-np.array([l,r]).T
        width=err[:,1]-err[:,0]
        out[k]=dict(edges=edges,tip=tip,tip_error=tip-end,width_error=width,mae=abs(width).mean(),edge_mae=abs(err).mean())
    return out
def save(name,data):
    (h/(name+'.json')).write_text(json.dumps(data,indent=1,default=lambda a:a.tolist()))
def summary(p):
    for k,v in report(p).items():
        print(k,np.round(v['width_error'],1),round(v['tip_error'],1),round(v['mae'],1))
summary(posed)
faces=tris[(y[tris].max(1)>82)&(y[tris].min(1)<1007)]
before=[crossings(p,faces) for p in (rest,posed)]
key=body.shape_key_add(name='Hand study',from_mix=False)
key.value=1
basis=np.empty((len(key.data),3),'f')
key.data.foreach_get('co',basis.ravel())
def apply(delta):
    q=basis.copy()
    q[:len(rest)]+=delta
    key.data.foreach_set('co',q.ravel())
    body.data.update()
# Derive the local linear skinning response for this frozen pose.
J=np.stack([(apply(.01*axis*zone[:,None]),state('POSE')-posed)[1]/.01 for axis in np.eye(3)],2)
inv=np.linalg.inv(J[zone])
def unpose(delta):
    result=np.zeros_like(rest)
    result[zone]=np.einsum('ijk,ik->ij',inv,delta[zone])
    return result
def native(name):
    path=Path(os.environ['APPDATA'])/'Blender Foundation/Blender/5.3/extensions/blender_org/mpfb/data/targets/hands'
    a=np.zeros_like(rest)
    for arm in 'lr':
        with gzip.open(path/f'{arm}-hand-{name}-incr.target.gz','rt') as f:
            for line in f:
                if line.strip() and not line.startswith('#'):
                    i,x,z,t=map(float,line.split())
                    if i<len(a):a[int(i)]=.1*np.array([x,-t,z])
    return a
def check(delta):
    apply(delta)
    out={}
    for mode,p,old in zip(['REST','POSE'],[rest,posed],before):
        q=state(mode)
        now=crossings(q,faces)
        flips=(normals(p,faces)*normals(q,faces)).sum(1)<0
        out[mode]=dict(new=len(now-old),removed=len(old-now),total=len(now),flips=int(flips.sum()),outside_mm=1000*np.linalg.norm(q-p,axis=1)[~zone].max())
    return out
native_checks={}
for n in ['scale','fingers-diameter']:
    delta=native(n)
    native_checks[n]=check(delta)
    summary(state('POSE'))
def shape(v):
    wrist,depth,thick,length,digits=v
    return unpose(w[:,None]*local*np.stack([wrist*(1-palm)+palm*thick+finger*digits,
        wrist*(1-palm)+palm*depth,np.full_like(y,length)],1))

def loss(data):
    return np.mean([np.average(np.hypot(v['width_error'],5),weights=[1]*10+[.35]*4)
        +.4*v['edge_mae']+.55*abs(v['tip_error']) for v in data.values()])
def trial(v):
    delta=shape(v)
    r=report(posed+np.einsum('ijk,ik->ij',J,delta))
    return loss(r)
def candidate(v):
    checks=check(shape(v))
    r=report(state('POSE'))
    print('candidate',v,loss(r),checks,flush=True)
    return dict(values=v,checks=checks,views=r,score=loss(r))
def safe(item):
    return not any(c['new'] or c['flips'] or c['outside_mm']>.001 for c in item['checks'].values())
A=candidate([0]*5)
for v in sorted([[u]*4+[0] for u in np.arange(.04,.161,.01)],key=trial):
    B=candidate(v)
    if safe(B):break
assert safe(B)
v=[.22,.15,.32,.10,0]
for repeat in range(2):
    for i,opts in enumerate([[.16,.20,.24,.28],[.10,.14,.18,.22],[.26,.30,.34,.38],[.07,.08,.09,.10,.11,.12],[-.08,-.04,0,.04]]):
        v=min([v[:i]+[x]+v[i+1:] for x in opts],key=trial)
for k in [1,.95,.90,.85,.80,.75]:
    C=candidate([t*k for t in v])
    if safe(C):break
assert safe(C) and C['score']<B['score']
assert_basis(frozen)
key.name='Hands - palm and wrist volume'
key.value=0
assert np.max(abs(state('POSE')-posed))<1e-6
key.value=1
state('POSE')
save('measurements',dict(source=hashlib.sha256(source.read_bytes()).hexdigest(),rows=rows,targets=picks,native=native_checks,A=A,B=B,C=C))
bpy.ops.wm.save_as_mainfile(filepath=str(h/'Hands.blend'),copy=True)
np.savez(h/'review.npz',faces=tris,**{label+'_'+mode:state(mode) for label,it in zip('ABC',[A,B,C]) for _ in [apply(shape(it['values']))] for mode in ['REST','POSE']},**{v:np.vstack((camera_axes[v],camera_origins[v])) for v in cameras})

