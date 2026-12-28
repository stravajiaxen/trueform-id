from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from review_stage4 import *
p=state('REST')
key=body.shape_key_add(name="test",from_mix=True)
q=np.array([body.matrix_world @ v.co for v in key.data])
body.shape_key_remove(key)
print('MAP',p.shape,q.shape,np.max(abs(p-q[:len(p)])),body.matrix_world,flush=True)
for x in range(40,161,10):
    sel=np.abs(abs(project('front',base_skin)[:,0]-384)-x)<7
    ids=np.where(sel & (frontal_y>120))[0]
    i=ids[np.argmin(frontal_y[ids])]
    print('RIDGE',x,frontal_y[i],p[i],base_skin[i])
state('POSE')
for i,v in [(4,0),(4,.55),(3,-.25),(9,.3),(1,0),(4,-1)]:
    w=initial_values.copy()
    w[i]=v
    for j in {i,4,3,9,1}:
        for prop in channels[j]:setattr(scene,prop,float(w[j]))
    pts=skin()[0]
    m,rr=measure(pts)
    print('TRIAL',SPECS[i][0],v,[round(r['width_error_px'],1) for r in rr['front'][:8]], len(contact(pts)[0]),flush=True)
print('OTHER', [c['name'] for k in target_data for c in target_data[k].get('categories',[]) if any(u in c['name'] for u in ('clavic','trap','shoulder'))])
