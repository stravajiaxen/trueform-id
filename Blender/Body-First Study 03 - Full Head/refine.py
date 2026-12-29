from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from transfer_common import *
from observations import region_view_components,error
from bpy_extras.object_utils import world_to_camera_view
assert Path(bpy.data.filepath).resolve()==here/'Full head.blend'
transfer=read(here/'transfer.json')
prior=np.load(here/'baseline.npz')
p,f=prior['p'],prior['f']
sub.show_viewport=False
initial=points()
assert geometry(p,initial,f)['new']==0
r=mix(head)
# Study 07 ear envelope rebuilt from this fitted skin.
tip,anchor=r[5416],(r[5414]+r[5769])/2
axis=tip-anchor
w=np.zeros(len(r))
for i in range(5413,5771):
    j=np.argmin(((base-base[i]*[-1,1,1])**2).sum(1))
    w[i]=w[j]=smooth((((r[i]-anchor)@axis)/(axis@axis)-.22)/.78)*smooth((-r[i,0]-.06)/.025)
for name,offset in [('Ear_tip_posterior',(0,.011,0)),('Ear_tip_outward',(.008,0,0)),('Ear_tip_lower',(0,0,-.008)),('Ear_tip_raise',(0,0,.008))]:
    d=w[:,None]*offset
    d[:,0]*=np.sign(base[:,0])
    add(name,d)
x,y,z=r.T
radius=np.hypot((abs(x)-.035)/.033,(z-r[18,2]-.005)/.037)
d=np.zeros_like(r)
d[:,1]=.008*smooth((1-radius)/.55)*smooth((-y-.085)/.025)
add('Socket_recession',d)
manifest=read(ref/'inspector.json')
defs=manifest['parameters']
for row in defs[:2]:
    for sign,ns in row['bindings'].items():row['bindings'][sign]=['Head study · '+n for n in ns]
# Keep the existing Release 1 height inside the admissible range.
defs[0]['lower']=-.45
bindings=ShapeKeyBindings(defs,keys)
start=np.array(list(bindings.read().values()))
bounds=np.array([(v['lower'],v['upper']) for v in defs])
policy=read(root.parent/'tools/head_experiments/07-anatomy.json')
obs=manifest['observations']
size=scene.render.resolution_x,scene.render.resolution_y
def projection(cam,width,height):
    scene.render.resolution_x,scene.render.resolution_y=width,height
    def pix(v):
        q=world_to_camera_view(scene,cam,head.matrix_world@Vector(v))
        return np.array([width*q.x,height*(1-q.y)])
    o=pix([0,0,0])
    return np.array([pix(v)-o for v in np.eye(3)]),o
maps={v:projection(scene.objects['Head close-up · '+v],501,585) for v in views}
bodymaps=[projection(scene.objects[v+' · camera 2'],768,1024) for v in ('Front','Right','Back')]
scene.render.resolution_x,scene.render.resolution_y=size
sub.show_viewport=True
sub.levels=2
zero=points()
ids=np.flatnonzero(zero[:,2]>np.quantile(initial[:,2],.96))
marks=[o for o in obs if o['kind']=='image_landmark']
subset=np.concatenate(([o['vertex'] for o in marks],ids))
def observe(q):
    a={}
    for v,(mat,o) in maps.items():
        xy=q@mat+o
        for i,row in enumerate(marks):
            if row['view']==v:a[row['id']]=xy[i].tolist()
        top=xy[len(marks):]
        for row in obs[len(marks):]:
            if row['view']==v:
                near=abs(top[:,0]-row['sample_x'])<=2.5
                a[row['id']]=float(top[near,1].min())
    crown=[float((q[len(marks):]@m+o)[:,1].min()) for m,o in bodymaps]
    return a,crown
def score(q,v):
    a,c=observe(q)
    val=sum(region_view_components(obs,a,policy).values())+policy['regularization']*sum((start-v)**2)
    return val if max(abs(y-12) for y in c)<5 else float('inf')
# Sample the actual posed response of each direction, then verify on the mesh.
columns={}
for i,defn in enumerate(defs):
    for sign,names in defn['bindings'].items():
        if names:
            name=names[0]
            k=keys[name]
            oldval=k.value
            k.value=1
            columns[i,sign]=(points()[subset]-zero[subset])/(1-oldval)
            k.value=oldval
bindings.apply(start)
def predict(v):
    q=zero[subset].copy()
    for (i,side),delta in columns.items():
        s=1 if side=='positive' else -1
        q+=delta*(max(s*v[i],0)-max(s*start[i],0))
    return q
def verify(v):
    bindings.apply(v)
    sub.show_viewport=False
    q=points()
    status=geometry(initial,q,f)
    sub.show_viewport=True
    return status
v=start.copy()
best=score(zero[subset],v)
trace=[(best,v.tolist())]
for step in (.25,.125,.0625,.03125):
    for sweep in range(3):
        changed=False
        for i in range(len(v)):
            choices=[]
            for sign in (-1,1):
                t=v.copy()
                t[i]=np.clip(t[i]+sign*step,*bounds[i])
                if t[i]!=v[i]:choices.append((score(predict(t),t),t))
            for val,t in sorted(choices,key=lambda item:item[0]):
                if val<best-1e-6 and not any(verify(t).values()):
                    best,v,changed=val,t,True
                    trace.append((best,v.tolist()))
                    break
        if not changed:break
    print('step',step,best,v,flush=True)
status=verify(v)
assert not any(status.values())
bindings.verify(v)
q=points()[subset]
actual=score(q,v)
assert abs(q-predict(v)).max()<1e-5 and actual<=trace[0][0]+1e-4
write('anatomy.json',dict(start=start,values=bindings.vector(v),steps=trace,actual=actual,checks=status,body_y=observe(q)[1]))
sub.levels=1
save('Zoth full head fit.blend')
