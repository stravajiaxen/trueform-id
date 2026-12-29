from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from transfer_common import *
"""Measure seven posterior skull rows above the ear under locked cameras."""
from observations import error
assert Path(bpy.data.filepath).resolve()==here/'Zoth validated head.blend'
positive=keys['Head study · head-back-scale-depth-incr']
negative=keys['Head study · head-back-scale-depth-decr']
assert abs(positive.value-.8)<1e-6 and negative.value==0
prior=np.load(here/'baseline.npz')
before=read(here/'comparison.json')
size=scene.render.resolution_x,scene.render.resolution_y
scene.render.resolution_x,scene.render.resolution_y=501,585
obs=read(ref/'inspector.json')['observations']
maps={}
for view in views:
    def uv(x):
        c=scene.objects['Head close-up · '+view]
        v=world_to_camera_view(scene,c,head.matrix_world@Vector(x))
        return np.array([v.x*501,(1-v.y)*585])
    origin=uv([0,0,0])
    maps[view]=np.array([uv(x)-origin for x in np.eye(3)]),origin
sub.levels=2
targets=np.array([156,144,134,127,120,115,111])
def set_depth(x):
    positive.value=max(x,0)
    negative.value=max(-x,0)
def metrics():
    q=points()
    front=q[:,2]>1.4
    a,c={},{}
    for v,(m,o) in maps.items():
        xy=q@m+o
        for r in obs:
            if r['view']!=v:continue
            if r['kind']=='image_landmark':
                a[r['id']]=error(r,xy[r['vertex']].tolist())
            else:
                c[r['id']]=error(r,float(xy[front&(abs(xy[:,0]-r['sample_x'])<=2.5),1].min()))
        if v=='side':
            left=[float(xy[front&(abs(xy[:,1]-y)<1.5),0].min()) for y in range(80,141,10)]
    return dict(rows=left,posterior=np.mean(abs(targets-left)),landmarks=np.mean(list(a.values())),crown=np.mean(list(c.values())))
tests=[]
for x in np.linspace(.8,-.8,17):
    set_depth(x)
    row=metrics()
    tests.append(dict(x=x,**row))
    print('depth',x,row['posterior'],row['landmarks'],row['crown'],flush=True)
sub.show_viewport=False
p,f=prior['p'],prior['f']
for row in sorted(tests,key=lambda r:r['posterior']+r['crown']):
    if row['landmarks']>tests[0]['landmarks']+.5:continue
    set_depth(row['x'])
    q=points()
    checks=geometry(p,q,f)
    if not any(checks.values()):break
else:raise ValueError('No safe depth')
scene.render.resolution_x,scene.render.resolution_y=size
sub.show_viewport=True
sub.levels=1
write('depth.json',dict(tests=tests,selected=row,checks=checks))
save('Zoth profile trial.blend')
