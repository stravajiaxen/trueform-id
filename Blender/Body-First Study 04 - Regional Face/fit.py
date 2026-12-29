from pathlib import Path
import sys,json
folder=Path(__file__).resolve().parent
cfg=json.loads((folder/'settings.json').read_text())
sys.path.insert(0,str(folder.parent/cfg['source']))
from transfer_common import *
from regional_fit import propose
from collections import defaultdict
from observations import error
run=sys.argv[-1]
dest=folder/run
assert dest.parent==folder and not dest.exists()
assert Path(bpy.data.filepath).resolve()==here/cfg['input']
if '--multiview' in sys.argv:cfg['views']['commanding']=.25
if '--policy' in sys.argv:cfg=read(folder/sys.argv[sys.argv.index('--policy')+1])
dest.mkdir()
def dump(file,data):
    (dest/file).write_text(json.dumps(data,indent=1,default=lambda v:v.tolist(),allow_nan=False),encoding='utf8')
dump('policy.json',cfg)
rows=read(ref/'inspector.json')['observations']
rims=read(root/'Orbit Study/rims.json')
size=scene.render.resolution_x,scene.render.resolution_y
def projection(cam,w,h):
    scene.render.resolution_x,scene.render.resolution_y=w,h
    def uv(x):
        q=world_to_camera_view(scene,cam,head.matrix_world@Vector(x))
        return np.array([q.x*w,(1-q.y)*h])
    o=uv([0,0,0])
    return np.array([uv(x)-o for x in np.eye(3)]),o
maps={v:projection(scene.objects['Head close-up · '+v],501,585) for v in views}
bodymaps=[projection(scene.objects[v+' · camera 2'],768,1024) for v in ['Front','Right','Back']]
scene.render.resolution_x,scene.render.resolution_y=size
values={k.name:k.value for k in keys}
fixed=read(here/'transfer.json')['fixed']
sub.show_viewport=False
def both():
    rig.data.pose_position='REST'
    a=points()
    rig.data.pose_position='POSE'
    return a,points()
original=both()
faces=cage()
for k in keys:k.value=fixed.get(k.name,0)
neutral=both()
for k in keys:k.value=values[k.name]
assert abs(points()-original[1]).max()<1e-6
n=len(original[0])
active=mask[:n]
# Obtain pose rotation from corresponding vertices on the fitted head.
ids=active>.99
a,b=[p[ids]-p[ids].mean(0) for p in original]
u,_,vt=np.linalg.svd(a.T@b)
rot=u@vt
# Propagate the original ear selector through the review subdivision.
attr=head.data.attributes.new("Regional pinna","FLOAT","POINT")
donorbasis=np.load(here/'baseline.npz')['donor_basis']
for i in range(5413,5771):
    x,y,z=donorbasis[i]
    if x<-.059 and .676<z<.75:
        j=int(np.argmin(((base-base[i]*[-1,1,1])**2).sum(1)))
        attr.data[i].value=-1
        attr.data[j].value=1
sub.show_viewport=True
sub.levels=2
rig.data.pose_position='REST'
rest=points()
rig.data.pose_position='POSE'
q=points()
mesh=head.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
ear=np.empty(len(q),'f')
mesh.attributes[attr.name].data.foreach_get('value',ear)
edge=np.empty((len(mesh.edges),2),np.int32)
mesh.edges.foreach_get('vertices',edge.ravel())
ears={side:edge[(ear[edge]*side>.53).all(1)] for side in [-1,1]}
top=np.flatnonzero(q[:,2]>1.42)
def measure(q):
    bins=defaultdict(list)
    samples=[]
    values={}
    def put(reg,v,point,axis,err):
        samples.append(dict(point=point,jacobian=rot@maps[v][0][:,axis],error=err,
            region=reg,weight=cfg['weights'][reg]*cfg['views'][v]))
    def record(reg,v,d):
        bins[reg].append(d)
        bins[v+'/'+reg].append(d)
    for v,(m,o) in maps.items():
        xy=q@m+o
        for row in rows:
            if row['view']!=v:continue
            reg=row['region']
            if row['kind']=='image_landmark':
                i=row['vertex']
                val=xy[i].tolist()
                diff=row['target']-xy[i]
                for ax in (0,1):put(reg,v,rest[i],ax,diff[ax])
                bins['all'].append(np.linalg.norm(diff))
                bins[v].append(np.linalg.norm(diff))
            else:
                near=top[abs(xy[top,0]-row['sample_x'])<=2.5]
                i=near[xy[near,1].argmin()]
                val=float(xy[i,1])
                put(reg,v,rest[i],1,row['target']-val)
            values[row['id']]=val
            record(reg,v,error(row,val))
        for sample in cfg.get('additional_points',[]):
            if sample['view']==v:
                i=sample['vertex']
                ax=sample['axis']
                err=sample['target']-xy[i,ax]
                record(sample['region'],v,abs(err))
                put(sample['region'],v,rest[i],ax,err)
        if v=='side':
            for y,x in cfg.get('rear_outline',[]):
                near=top[(abs(xy[top,1]-y)<1.5)&(abs(ear[top])<.1)]
                i=near[xy[near,0].argmin()]
                # Samples adjacent to the pinna are upper bounds on cranium extent.
                diff=max(0,x-xy[i,0])
                record('rear',v,diff)
                put('rear',v,rest[i],0,diff)
            for y,x in cfg['posterior']:
                near=top[abs(xy[top,1]-y)<1.5]
                i=near[xy[near,0].argmin()]
                record('posterior',v,abs(x-xy[i,0]))
                put('posterior',v,rest[i],0,x-xy[i,0])
        for label in ([v,'right'] if v=='front' else [v]):
            sign=1 if label=='right' else -1
            links=ears[sign]
            pts=xy[links]
            X,Y=np.array(rims[label]).T
            for y in np.arange(Y[0]+6,Y[-1]-3,6):
                sel=(pts[:,0,1]<y)!=(pts[:,1,1]<y)
                if not sel.any():continue
                segment=pts[sel]
                t=(y-segment[:,0,1])/(segment[:,1,1]-segment[:,0,1])
                xx=segment[:,0,0]+t*(segment[:,1,0]-segment[:,0,0])
                i=np.argmax(sign*xx)
                l,r=links[sel][i]
                err=np.interp(y,Y,X)-xx[i]
                record('rim',v,abs(err))
                put('rim',v,rest[l]*(1-t[i])+rest[r]*t[i],0,err)
    body_y=[float((q[top]@m+o)[:,1].min()) for m,o in bodymaps]
    for (m,o),y in zip(bodymaps,body_y):
        i=top[(q[top]@m[:,1]).argmin()]
        samples.append(dict(point=rest[i],jacobian=rot@m[:,1],error=cfg['body_top']-y,
                            region='crown',weight=cfg['body_weight']))
    return dict(metrics={k:float(np.mean(v)) for k,v in bins.items()},body_y=body_y,measurements=values),samples
def loss(samples):
    x=np.array([s['error'] for s in samples])
    return float(np.array([s['weight'] for s in samples])@(x**2-np.maximum(abs(x)-cfg['huber_px'],0)**2))
def verify(pair):
    return [geometry(p,t,faces) for baseline in (neutral,original) for p,t in zip(baseline,pair)]
start,samples=measure(q)
study=read(here/'profile-comparison.json')
assert abs(start['metrics']['all']-study['metrics']['profile']['all'])<.005
print('Initial',start['metrics']['all'],start['body_y'],flush=True)
current=start
trace=[]
dump('initial.json',start)
for label,regions in cfg['passes'].items():
    sub.show_viewport=False
    surface=both()[0]
    delta,model=propose(surface,active,samples,regions,cfg)
    # Restore a small signed-area margin where the proposed field folds a triangle.
    from regional_fit import constrain_area
    for _ in range(2):
        for reference in (original[0],neutral[0]):
            delta=constrain_area(reference,surface,delta,faces,active,margin=.12)
    k=head.shape_key_add(name='Regional · '+label,from_mix=False)
    shape=base.copy()
    shape[:n]+=delta
    k.data.foreach_set('co',shape.astype('f').ravel())
    head.data.update()
    before=loss(samples)
    attempts=[]
    accepted=[]
    for fraction in cfg['steps']:
        k.value=fraction
        pair=both()
        checks=verify(pair)
        attempts.append(dict(step=fraction,checks=checks))
        if any(any(check.values()) for check in checks):continue
        sub.show_viewport=True
        test,probes=measure(points())
        sub.show_viewport=False
        val=loss(probes)
        attempts[-1].update(loss=val,body_y=test['body_y'],posterior=test['metrics']['posterior'])
        if val<before and max(abs(y-cfg['body_top']) for y in test['body_y'])<=max(abs(y-cfg['body_top']) for y in start['body_y'])+.01 and test['metrics']['posterior']<=start['metrics']['posterior']+1:
            accepted.append((val,fraction,test,probes))
        if len(attempts)>1 and accepted and val>accepted[-1][0]:break
        if len(accepted)==2 and accepted[-1][0]>accepted[0][0]:break
    if accepted:
        _,step,current,samples=min(accepted,key=lambda a:a[0])
        k.value=step
    else:
        k.value=0
    trace.append(dict(label=label,value=k.value,attempts=attempts,model=model,metrics=current['metrics'],loss=loss(samples)))
    print(label,k.value,loss(samples),current['metrics']['all'],current['metrics']['crown'],flush=True)
    dump('trace.json',trace)
head.data.attributes.remove(attr)
checks=verify(both())
assert not any(any(check.values()) for check in checks)
assert all(keys[name].value==v for name,v in values.items())
sub.show_viewport=True
sub.levels=2
final,_=measure(points())
assert abs(final['metrics']['all']-current['metrics']['all'])<.001
dump('final.json',dict(**final,checks=checks,source_sha256=digest(here/cfg['input'])))
sub.levels=1
head.active_shape_key_index=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest/'Regional face.blend'),copy=True)

