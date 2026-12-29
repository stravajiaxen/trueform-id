import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from adapter import *

assert Path(bpy.data.filepath)==parent
cfg=read(folder/'evidence.json')
cams=maps()
rows=read(ref/'inspector.json')['observations']
initial=sub.levels,sub.show_viewport
sub.show_viewport=False
original=pair()
faces=cage()
report={}
key=head.shape_key_add(name='Vault and nape',from_mix=False)
for label,band,_ in [['Regional',None,None]]+cfg['tests']:
    dest=folder/label
    dest.mkdir(exist_ok=True)
    checks=[]
    if band:
        data=np.load(folder/(band+'.npz'))
        ids=data['active']
        q=base.copy()
        q[ids]+=data['basis']@np.load(folder/(label+'.npy'))
        key.data.foreach_set('co',q.astype('f').ravel())
        key.value=1
        head.data.update()
        sub.show_viewport=False
        for p,v in zip(original,pair()):
            diff=np.linalg.norm(v-p,axis=1)
            checks.append(dict(new=len(crossings(v,faces)-crossings(p,faces)),
                flips=int(((normals(v,faces)*normals(p,faces)).sum(1)<=0).sum()),
                outside_mm=1000*diff[data['influence']==0].max(),
                old_lock_mm=1000*diff[mask[:len(p)]==0].max(),max_mm=1000*diff.max()))
        sub.levels,sub.show_viewport=initial
        head.active_shape_key_index=0
        bpy.ops.wm.save_as_mainfile(filepath=str(dest/(label+'.blend')),copy=True)
    sub.show_viewport=True
    sub.levels=2
    p=points()
    xy={v:p@m[:3]+m[3] for v,m in cams.items() if v in views}
    landmarks=[]
    crown=[]
    for row in rows:
        a=xy[row['view']]
        if row['kind']=='image_landmark':
            landmarks.append(a[row['vertex']]-row['target'])
        else:
            crown.append(float(a[(abs(a[:,0]-row['sample_x'])<=2.5)&(p[:,2]>1.42),1].min()-row['target']))
    if not band:baseline=np.array(landmarks)
    report[label]=dict(checks=checks,face=np.linalg.norm(landmarks,axis=1).mean(),count=len(landmarks),
        max_drift=np.linalg.norm(landmarks-baseline,axis=1).max(),crown=np.mean(np.abs(crown)),samples=len(crown))
    print(label,report[label],flush=True)
(folder/'checks.json').write_text(json.dumps(report,indent=2))

