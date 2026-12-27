"""Local fit on evaluated skin. Keep the lower face, teeth, eyes and vault fixed."""
from pathlib import Path
import bpy, json, sys
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native_controls import Group

out=Path(sys.argv[-1]).resolve()
def read(name):
    return json.loads((out/(name+".json")).read_text())

scene=bpy.context.scene
head=scene.objects["Zoth MPFB"]
keys=head.data.shape_keys.key_blocks
sculpt=read("sculpt")
blocks=[keys[n] for n in list(sculpt)+[
    "Brow_ridge_projection","Brow_upper_fullness","Brow_outer_sweep","Brow_inner_press",
    "Brow_center_furrow","eyebrows-trans-forward","eyebrows-trans-down","eyebrows-angle-down",
    "Helix_inset","Helix_sweep","Helix_lower","Ear_apex","Ear_root_pitch","Ear_rim_turn"]]
for name in ["ear-trans-up","ear-trans-backward","ear-rot-backward","ear-flap-incr","ear-wing-incr",
             "ear-scale-incr","ear-scale-depth-incr","eye-height1-decr","eye-height2-decr",
             "eye-corner1-up","eye-corner2-down","eye-bag-incr",
             "cheek-trans-up","cheek-bones-incr","cheek-volume-decr","cheek-inner-decr"]:
    blocks.append(Group([keys[s+"-"+name] for s in ("l","r")]))
start=np.array([k.value for k in blocks])
prior=np.array([sculpt.get(k.name,k.value) for k in blocks])
sub=head.modifiers["Review subdivision"]
oldlevel=sub.levels
sub.levels=sub.render_levels
basis=np.array([v.co[:] for v in head.data.vertices])
def mirror(i):
    j=np.argmin(((basis-basis[i]*[-1,1,1])**2).sum(axis=1))
    assert np.linalg.norm(basis[j]-basis[i]*[-1,1,1])<.0001
    return int(j)

def evaluate(values):
    for k,v in zip(blocks,values):
        k.value=float(v)
    bpy.context.view_layer.update()
    return head.evaluated_get(bpy.context.evaluated_depsgraph_get()).data

# Propagate a pinna mask through subdivision to isolate the rim from the skull.
mask=head.data.attributes.new("Temporary ear mask","FLOAT","POINT")
for i in range(5413,5771):
    x,y,z=basis[i]
    if x<-.059 and .676<z<.75:
        mask.data[i].value=-1
        mask.data[mirror(i)].value=1
mesh=evaluate(start)
m=np.empty(len(mesh.vertices),dtype='f')
mesh.attributes[mask.name].data.foreach_get("value",m)
edge=np.empty(len(mesh.edges)*2,dtype=np.int32)
mesh.edges.foreach_get("vertices",edge)
edge=edge.reshape(-1,2)
edges=[edge[(m[edge]*side>.53).all(axis=1)] for side in [-1,1]]
views=["front","commanding","side"]
def uv(v,p):
    q=world_to_camera_view(scene,scene.objects[v],head.matrix_world@Vector(p))
    return np.array([501*q.x,585*(1-q.y)])
def camera(v):
    origin=uv(v,[0,0,0])
    return np.vstack([uv(v,p)-origin for p in np.eye(3)]),origin
cams={v:camera(v) for v in views}
marks=[]
for group,name,i,w,*targets in read("landmarks"):
    for view,goal in zip(views,targets):
        if goal is None:
            continue
        weight=w*({"front":1.,"side":1.5,"commanding":.68}[view] if group=="ear" else
                  {"front":1.2,"side":.68,"commanding":1.1}[view])
        marks.append((group,view,name,i,goal,weight))
        if view=="front":
            axis=249 if group=="ear" else 255
            marks.append((group,view,name+" R",mirror(i),[2*axis-goal[0],goal[1]],weight))

used,index=np.unique(np.concatenate([np.array([m[3] for m in marks]),* [e.ravel() for e in edges]]),return_inverse=True)
index=index.ravel()
mid=index[:len(marks)]
edges=[np.searchsorted(used,e) for e in edges]
def capture(t):
    mesh=evaluate(t)
    p=np.empty(len(mesh.vertices)*3,dtype="f")
    mesh.vertices.foreach_get("co",p)
    return p.reshape(-1,3)[used].astype(float)

base=capture(start)
basis_columns=[]
for i,x in enumerate(start):
    t=start.copy()
    t[i]=float(x<.5)
    basis_columns.append((capture(t)-base)/(t[i]-x))
D=np.stack(basis_columns,axis=-1).reshape(-1,len(start))
head.data.attributes.remove(mask)
def predict(t):
    return base+(D@(t-start)).reshape(-1,3)

rims=read("rims")
goal=np.array([m[4] for m in marks])
weights=np.array([m[5] for m in marks])
pairs=[]
for v in views:
    for suffix in ([""," R"] if v=="front" else [""]):
        def find(n):
            return next(i for i,m in enumerate(marks) if m[1]==v and m[2]==n+suffix)
        pairs.extend([(find("Tip"),find("Lobe"),.62),(find("Tip"),find("Upper attachment"),.45),
                      (find("Upper margin"),find("Lower margin"),2.5)])
def observe(p):
    projs={v:p@mat+origin for v,(mat,origin) in cams.items()}
    xy=np.array([projs[m[1]][j] for j,m in zip(mid,marks)])
    curves={}
    for name,line in rims.items():
        right=name=="right"
        v="front" if right else name
        e=projs[v][edges[int(right)]]
        # Intersect each row with the moving subdivided rim, not fixed vertices.
        X,Y=np.array(line).T
        ys=np.arange(Y[0]+6,Y[-1]-3,6)
        x,y=e[:,:,0],e[:,:,1]
        row=[]
        for h in ys:
            cross=(y[:,0]<h)!=(y[:,1]<h)
            if cross.any():
                ix=x[cross]; iy=y[cross]
                z=ix[:,0]+(h-iy[:,0])*(ix[:,1]-ix[:,0])/(iy[:,1]-iy[:,0])
                row.append(z.max() if right else z.min())
            else:
                row.append(x.ravel()[np.argmin(abs(y.ravel()-h))])
        curves[name]=np.column_stack([ys,np.interp(ys,Y,X),row])
    return xy,curves

def residual(t):
    xy,curves=observe(predict(t))
    err=xy-goal
    parts=[(err*np.sqrt(weights[:,None])).ravel()]
    parts.extend((err[i]-err[j])*np.sqrt(w) for i,j,w in pairs)
    for name,c in curves.items():
        parts.append((c[:,2]-c[:,1])*np.sqrt({"side":.53,"front":.34,"right":.34,"commanding":.22}[name]))
    return np.concatenate(parts)

def value(t):
    e=abs(residual(t))
    return (e**2-np.maximum(e-10,0)**2).sum()+penalty@((t-prior)**2)
penalty=np.array([90 if k.name in sculpt else 170 for k in blocks])
current=prior.copy()
for iteration in range(5):
    e=residual(current)
    columns=[]
    for i,x in enumerate(current):
        t=current.copy()
        t[i]+=.045 if x<.5 else -.045
        columns.append((residual(t)-e)/(t[i]-x))
    w=np.sqrt(10/np.maximum(10,abs(e)))
    A=np.array(columns).T*w[:,None]
    b=A@current-e*w
    proposal=current.copy()
    for _ in range(70):
        for i,col in enumerate(A.T):
            grad=col@(A@proposal-b)+penalty[i]*(proposal[i]-prior[i])
            proposal[i]=np.clip(proposal[i]-grad/(col@col+penalty[i]),0,1)
    steps=[current+alpha*(proposal-current) for alpha in (1,.5,.25,.125,0)]
    current=min(steps,key=value)
    print("Step",iteration,value(current),flush=True)

sys.path.insert(0,str(out.parents[1]/"assets"))
from check_targets import crossings,normals
def mix(t):
    evaluate(t)
    tmp=head.shape_key_add(name="Verify",from_mix=True)
    pts=np.array([v.co[:] for v in tmp.data])
    head.shape_key_remove(tmp)
    return pts
head.data.calc_loop_triangles()
faces=np.array([t.vertices[:] for t in head.data.loop_triangles if max(t.vertices)<13380])
a=mix(start)
old=crossings(a,faces)
ear=np.array(["ear" in k.name.lower() or k.name.startswith("Helix") for k in blocks])
chosen=start.copy()
steps={}
for region,sel in [("orbit",~ear),("ear",ear)]:
    for frac in [1,.9,.8,.7,.6,.5,.4,.25,.1,0]:
        chosen[sel]=start[sel]+frac*(current-start)[sel]
        b=mix(chosen)
        hits=crossings(b,faces)-old
        flip=(normals(a,faces)*normals(b,faces)).sum(axis=1)<0
        print("Check",region,frac,len(hits),int(flip.sum()),flush=True)
        if not hits and not flip.any():
            break
    assert frac>0
    steps[region]=frac
measured=capture(chosen)
xy,curves=observe(measured)
before,original=observe(base)
assert np.max(abs(xy-observe(predict(chosen))[0]))<.02
report=dict(step=steps,sliders={},observations=[],rims={},errors={})
for k,x,y in zip(blocks,start,chosen):
    for block in getattr(k,"blocks",[k]):
        report["sliders"][block.name]=[float(x),float(y)]
for m,p,q in zip(marks,before,xy):
    report["observations"].append([*m[:5],p.tolist(),q.tolist()])
for group in ["lid","crease","cheek","ear"]:
    idx=[i for i,m in enumerate(marks) if m[0]==group]
    report["errors"][group]=[float(np.linalg.norm((a-goal)[idx],axis=1).mean()) for a in (before,xy)]
for name,c in curves.items():
    report["rims"][name]=np.column_stack([original[name],c[:,2]]).tolist()
    report["errors"]["rim "+name]=[float(np.mean(abs(t[:,2]-t[:,1]))) for t in (original[name],c)]
print(report["errors"])
(out/"results.json").write_text(json.dumps(report,indent=2)+"\n")
sub.levels=oldlevel
head.active_shape_key_index=0
scene.camera=scene.objects["commanding"]
scene.render.filepath="//commanding.png"
scene["Study"]=out.name
bpy.ops.wm.save_as_mainfile(filepath=str(out/"Zoth orbital.blend"))
