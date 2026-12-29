from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from transfer_common import *
"""Project displaced triangles onto local signed-area constraints in rest space."""
assert Path(bpy.data.filepath).resolve()==here/'Zoth full head fit.blend'
sub.show_viewport=False
rig.data.pose_position='REST'
q=points()
prior=np.load(here/'baseline.npz')
f,p=prior['f'],prior['p']
fixed=read(here/'transfer.json')['fixed']
values={k.name:k.value for k in keys}
for k in keys:k.value=fixed.get(k.name,0)
rest=points()
for k in keys:k.value=values[k.name]
a=q.copy()
n=normals(rest,f)
area=np.linalg.norm(n,axis=1)
n/=area[:,None]
# Minimum signed projected area and angular margin with small symmetric corrections.
for iteration in range(100):
    current=normals(a,f)
    gap=np.maximum(.12*area,.12*np.linalg.norm(current,axis=1))-(n*current).sum(1)
    active=gap>1e-10
    if not active.any():break
    i=f[active]
    t=a[i]
    grad=np.cross(t[:,[1,2,0]]-t[:,[2,0,1]],n[active,None,:])
    grad*=mask[i,None]
    delta=grad*(gap[active]/(grad**2).sum((1,2)))[:,None,None]
    np.add.at(a,i,.6*delta)
move=a-q
assert np.all(mask[:len(move)][np.linalg.norm(move,axis=1)>0]>.001)
d=np.zeros_like(base)
d[:len(move)]=move/np.maximum(.001,mask[:len(move),None])
k=add('Facial cage clearance',d)
k.value=1
head.data.update()
r=points()
checks={'rest':geometry(rest,r,f)}
rig.data.pose_position='POSE'
t=points()
checks['pose']=geometry(p,t,f)
checks['delta']=np.linalg.norm(move,axis=1).max()
checks['count']=int((np.linalg.norm(move,axis=1)>0).sum())
print(checks,flush=True)
assert not any(checks['pose'].values()) and not any(checks['rest'].values())
write('guard.json',checks)
sub.show_viewport=True
save('Zoth validated head.blend')
