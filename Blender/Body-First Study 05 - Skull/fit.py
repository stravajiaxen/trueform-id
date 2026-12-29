from pathlib import Path
import sys,json
import numpy as np
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parents[1]/'tools'))
from contour_fit import curve_terms,solve,continuity

cfg=json.loads((folder/'evidence.json').read_text())
mesh=dict(np.load(folder/'mesh.npz'))
for c in cfg['curves']:
    c['relative']=c['axis']==0
report={}
for label,band,fair in cfg['tests']:
    data=dict(np.load(folder/(band+'.npz')))
    A,B,ids=[data[k] for k in ('A','basis','active')]
    n=A.shape[-1]
    neck=mesh['mask'][ids]==0
    faces=mesh['faces']
    diff,strain=continuity(mesh['rest'],faces,ids,B,.005)
    def objective(c,metrics=None):
        move=np.einsum('ijk,k->ij',B,c)
        length=np.linalg.norm(move,axis=1)
        drift=length[neck].max(initial=0)
        if length.max()>.023 or drift>cfg['transition_limit']:return None
        p=data['p']+np.einsum('ijk,k->ij',A,c)
        blocks=[np.column_stack([c,np.eye(n)])*cfg['ridge']]
        blocks.append(np.column_stack([move.ravel(),B.reshape(-1,n)])*240)
        if fair:
            blocks.append(np.column_stack([strain@c,strain])*28)
            blocks.append(np.column_stack([diff@c,diff])*480)
        if metrics is not None:metrics.update(max_mm=1000*length.max(),neck_mm=1000*drift)
        for curve in cfg['curves']:
            cam=mesh[curve['view']]
            xy=p@cam[:3]+cam[3]
            block,err=curve_terms((xy,data['edges']),A,cam,curve,cfg['offset'],fair*cfg['turn'],fair*cfg['bend'])
            blocks.append(block)
            if metrics is not None:
                metrics[curve['name']]=[float(x) for x in [abs(err).mean(),err.mean(),err.std(),abs(err).max()]]
        for v in ('Front','Right','Back'):
            cam=mesh[v][:,1]
            y=p@cam[:3]+cam[3]
            i=y.argmin()
            blocks.append(np.r_[y[i]-cfg['body_crown'],cam[:3]@A[i]]*cfg['body_weight'])
            if metrics is not None:metrics[v]=y[i]
        return np.vstack(blocks)
    if not report:
        report['Regional']={}
        objective(np.zeros(n),report['Regional'])
    result=solve(objective,n)
    report[label]={}
    objective(result,report[label])
    np.save(folder/(label+'.npy'),result)
for name,row in report.items():
    print(name,{k:np.round(v,2).tolist() for k,v in row.items()})
(folder/'scores.json').write_text(json.dumps(report,indent=2)+'\n')
