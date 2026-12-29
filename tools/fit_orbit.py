"""Local fit on evaluated skin. Use --detail to include the expanded MPFB controls."""
from pathlib import Path
import bpy, json, sys
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native_controls import Group
from head_objective import config as objective_config, effective, RIM_WEIGHTS

out=Path(sys.argv[-1]).resolve()
record="--experiment" in sys.argv
if record:
    # Never replace an earlier run. The sibling layout retains the existing input lookup.
    assert out.parent.name=="Blender" and not out.exists(), "Experiment requires a new direct child of Blender"
    out.mkdir()
extended="--extended-wrap" in sys.argv
jaw_fit="--jaw" in sys.argv or extended
full_head="--full-head" in sys.argv
assert not (full_head and jaw_fit), 'Full head mode cannot be combined with jaw-only mode'
detail="--detail" in sys.argv or jaw_fit or full_head
jaw_targets=jaw_fit or full_head
config_path=Path(sys.argv[sys.argv.index('--config')+1]).resolve() if '--config' in sys.argv else None
policy=objective_config(json.loads(config_path.read_text()) if config_path else None)
source=out.parent/"Orbit Study" if detail or record else out
def read(name):
    return json.loads((source/(name+".json")).read_text())

scene=bpy.context.scene
body_fit="--body-fit" in sys.argv
if body_fit:
    assert full_head and not record
    from parameters import ShapeKeyBindings
    camera_before=scene.camera
    resolution_before=scene.render.resolution_x,scene.render.resolution_y
    scene.render.resolution_x,scene.render.resolution_y=501,585
head=scene.objects["Body-first MPFB base" if body_fit else "Zoth MPFB"]
keys=head.data.shape_keys.key_blocks
sculpt=read("sculpt")
if body_fit:
    # Reuse the archived endpoint groups without depending on donor scene text blocks.
    definitions=json.loads((out.parent/"Head Review 03 - Orthogonal Only"/"inspector.json").read_text(encoding="utf8"))["parameters"]
    bindings=ShapeKeyBindings(definitions,keys)
    bindings.read()
    blocks,opposites=[],[]
    for param in definitions:
        for sign in ("positive","negative"):
            names=param["bindings"][sign]
            if names:
                blocks.append(Group([keys[n] for n in names]))
                if sign=="negative":
                    opposites.append((len(blocks)-1,len(blocks)-2))
else:
    blocks=[keys[n] for n in list(sculpt)+[
        "Brow_ridge_projection","Brow_upper_fullness","Brow_outer_sweep","Brow_inner_press",
        "Brow_center_furrow","eyebrows-trans-forward","eyebrows-trans-down","eyebrows-angle-down",
        "Helix_inset","Helix_sweep","Helix_lower","Ear_apex","Ear_root_pitch","Ear_rim_turn"]]
    for name in ["ear-trans-up","ear-trans-backward","ear-rot-backward","ear-flap-incr","ear-wing-incr",
                 "ear-scale-incr","ear-scale-depth-incr","eye-height1-decr","eye-height2-decr",
                 "eye-corner1-up","eye-corner2-down","eye-bag-incr",
                 "cheek-trans-up","cheek-bones-incr","cheek-volume-decr","cheek-inner-decr"]:
        blocks.append(Group([keys[s+"-"+name] for s in ("l","r")]))
    opposites=[]
    if detail:
        sys.path.insert(0,str(out.parent/"Detail Study"))
        from controls import controls
        # Keep one response column per direction, but fit each pair as one slider.
        lookup={k.name:i for i,k in enumerate(blocks)}
        def register(group):
            key=group[0].name
            if key not in lookup:
                lookup[key]=len(blocks)
                blocks.append(Group(group))
            return lookup[key]
        for control in controls().values():
            pos=register(control.positive)
            if control.negative:
                opposites.append((register(control.negative),pos))
        for name in ["Nose_tip_projection","Nose_tip_lift","Nose_wing_flare",
                     "Muzzle_cheek_fold","Muzzle_side_fullness","Lip_lower_roll","Lip_cushion",
                     "Lip_corner_lift","Chin_forward","Chin_length","mindfront_ear_details","elvs_flap_ears_3"]:
            register([keys[name]])
        for name in ["nose-point","nose-scale-depth","mouth-lowerlip-volume","chin-prominent"]:
            ends=["down","up"] if name=="nose-point" else ["decr","incr"]
            opposites.append(tuple(register([keys[name+"-"+end]]) for end in ends))
        if jaw_fit:
            # Hold the previous upper-face fit fixed during the lower-face pass.
            keep=[i for i,k in enumerate(blocks) if k.name.lower().startswith(
                ("jaw","mandible","masseter","chin","mouth","lip","muzzle"))]
            remap={old:new for new,old in enumerate(keep)}
            blocks=[blocks[i] for i in keep]
            opposites=[(remap[i],remap[j]) for i,j in opposites if i in remap and j in remap]
        print("Controls",len(blocks)-len(opposites),flush=True)
upper=np.ones(len(blocks))
if extended:
    assert Path(bpy.data.filepath).resolve()==out.parent/"Jaw Wrap Fit/Zoth jaw fit.blend"
    wrap=keys["Mouth_corner_wrap"]
    wrap.slider_max=2.
    upper[[k.name for k in blocks].index(wrap.name)]=wrap.slider_max
if full_head:
    # Preserve the previously approved extended range, without altering the input.
    wrap=keys['Mouth_corner_wrap']
    upper[[k.name for k in blocks].index(wrap.name)]=wrap.slider_max
start=np.array([k.value for k in blocks])
if full_head: assert np.all(start>=-1e-6) and np.all(start<=upper+1e-6), 'Input values outside declared optimizer bounds'
prior=start.copy() if detail else np.array([sculpt.get(k.name,k.value) for k in blocks])
sub=head.modifiers["Head review subdivision" if body_fit else "Review subdivision"]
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
    if body_fit:
        z-=.8186111  # MPFB floor origin vs historical centered origin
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
    q=world_to_camera_view(scene,scene.objects["Head close-up · "+v if body_fit else v],head.matrix_world@Vector(p))
    return np.array([501*q.x,585*(1-q.y)])
def camera(v):
    origin=uv(v,[0,0,0])
    return np.vstack([uv(v,p)-origin for p in np.eye(3)]),origin
cams={v:camera(v) for v in views}
marks=[]
rows=read("landmarks")
if jaw_targets:
    rows+=json.loads((out.parent/"Jaw Wrap Fit/landmarks.json").read_text())
for group,name,i,w,*targets in rows:
    for view,goal in zip(views,targets):
        if goal is None:
            continue
        weight=w*({"front":1.,"side":1.5,"commanding":.68}[view] if group=="ear" else
                  {"front":1.2,"side":.68,"commanding":1.1}[view])
        if group in ("jaw","corner"):
            weight=w*{"front":1.45,"commanding":1.,"side":1.35}[view]
        marks.append((group,view,name,i,goal,weight))
        if view=="front":
            axis={"ear":249,"jaw":248}.get(group,255)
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
rim_counts={name:len(np.arange(line[0][1]+6,line[-1][1]-3,6)) for name,line in rims.items()}
effective_weights,pairs,rim_weights=effective(policy,marks,pairs,rim_counts)
weights=np.array(effective_weights)
marks=[(*m[:5],w) for m,w in zip(marks,effective_weights)]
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

def residual_parts(xy,curves):
    err=xy-goal
    parts=[(err*np.sqrt(weights[:,None])).ravel()]
    parts.extend((err[i]-err[j])*np.sqrt(w) for i,j,w in pairs)
    for name,c in curves.items():
        parts.append((c[:,2]-c[:,1])*np.sqrt(rim_weights[name]))
    return parts

def residual(t):
    return np.concatenate(residual_parts(*observe(predict(t))))

def value(t,phase="search",iteration=None,measured=None):
    parts=residual_parts(*observe(predict(t) if measured is None else measured))
    e=abs(np.concatenate(parts))
    losses=e**2-np.maximum(e-10,0)**2
    reg=penalty@((t-prior)**2)
    total=losses.sum()+reg
    if evidence:
        n=len(parts[0]); k=n+sum(len(p) for p in parts[1:1+len(pairs)])
        components=dict(landmarks=float(losses[:n].sum()),relative_vectors=float(losses[n:k].sum()),
                        rims=float(losses[k:].sum()),regularization=float(reg))
        evidence.last=evidence.score(t,total,components,phase,iteration=iteration,
                            source="predicted_surface" if measured is None else "evaluated_surface")
    return total
penalty=np.array([90 if k.name in sculpt else 170 for k in blocks])*policy['component_weights']['regularization']
evidence=None
if record:
    from orbit_evidence import OrbitEvidence
    sys.path.insert(0,str(out.parents[1]))
    inputs=[source/(n+'.json') for n in ('sculpt','landmarks','rims')]+[Path(__file__),Path(__file__).with_name('orbit_evidence.py'),Path(__file__).with_name('experiment.py'),Path(__file__).with_name('native_controls.py'),out.parents[1]/'assets/check_targets.py']
    if detail: inputs.append(out.parent/'Detail Study/controls.py')
    if jaw_targets: inputs.append(out.parent/'Jaw Wrap Fit/landmarks.json')
    inputs.extend(Path(__file__).with_name(n) for n in ('head_objective.py','parameters.py','observations.py'))
    if config_path: inputs.append(config_path)
    evidence=OrbitEvidence(out,blocks,opposites,upper,start,prior,inputs,bpy,views,scene)
    active={b.name for k in blocks for b in getattr(k,'blocks',[k])}
    # Basis vertices are not a slider. Fixed values are read from the input (the probes only change active keys).
    fixed={k.name:float(k.value) for k in keys if k.name not in active and k!=keys[0]}
    value(start,'baseline'); initial_score=evidence.last
    value(prior,'solver_start'); solver_start_score=evidence.last
def interpolate(a,b,f):
    result=a+f*(b-a)
    for i,j in opposites:
        signed=result[j]-result[i]
        result[i],result[j]=max(-signed,0),max(signed,0)
    return result

single=sorted(set(range(len(blocks)))-{i for pair in opposites for i in pair})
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
        for i in single:
            col=A[:,i]
            grad=col@(A@proposal-b)+penalty[i]*(proposal[i]-prior[i])
            proposal[i]=np.clip(proposal[i]-grad/(col@col+penalty[i]),0,upper[i])
        for pair in opposites:
            idx=list(pair)
            proposal[idx]=0
            cols=A[:,idx]
            d=(cols**2).sum(axis=0)+penalty[idx]
            g=cols.T@(A@proposal-b)-penalty[idx]*prior[idx]
            x=np.clip(-g/d,0,upper[idx])
            best=np.argmin(x*(d*x+2*g))
            proposal[idx[best]]=x[best]
    steps=[interpolate(current,proposal,alpha) for alpha in (1,.5,.25,.125,0)]
    current=min(steps,key=lambda t:value(t,'line_search',iteration))
    print("Step",iteration,value(current,'accepted_step',iteration),flush=True)
    if evidence:
        evidence.recorder.event('step_accepted',phase='search',iteration=iteration,evaluation=evidence.last['evaluation'])
        final_solver_score=evidence.last

sys.path.insert(0,str(out.parents[1]/"assets"))
from check_targets import crossings,normals
def mix(t):
    if body_fit:
        sub.show_viewport=False
        mesh=evaluate(t)
        pts=np.empty((len(mesh.vertices),3),dtype="f")
        mesh.vertices.foreach_get("co",pts.ravel())
        sub.show_viewport=True
        return pts.astype(float)
    evaluate(t)
    tmp=head.shape_key_add(name="Verify",from_mix=True)
    pts=np.array([v.co[:] for v in tmp.data])
    head.shape_key_remove(tmp)
    return pts
head.data.calc_loop_triangles()
faces=np.array([t.vertices[:] for t in head.data.loop_triangles if max(t.vertices)<13380])
if body_fit:
    faces=faces[(basis[faces,2]>1.37).any(axis=1)]
a=mix(start)
old=crossings(a,faces)
if evidence:
    evidence.recorder.event('validation_baseline',phase='geometry',checks=[dict(id='existing_crossings',count=len(old),scope='control mesh triangles with vertex indices < 13380')])

def record_check(t,phase,hits,flips,**fields):
    if evidence:
        value(t,phase)
        return evidence.recorder.validation(evidence.last,[
            dict(id='new_crossings',status='failed' if hits else 'passed' if hits is not None else 'not_performed',count=hits),
            dict(id='normal_reversals',status='failed' if flips else 'passed',count=flips)],phase,**fields)
ear=np.array(["ear" in k.name.lower() or k.name.startswith("Helix") for k in blocks])
chosen=start.copy()
steps={}
lower=np.array([k.name.lower().startswith(("mouth","lip","chin","nose","muzzle")) for k in blocks])
regions=[("orbit",~ear & ~lower),("ear",ear)]
if detail:
    regions.append(("lower",lower))
if jaw_fit:
    width=np.array([k.name.startswith(("Jaw","Mandible","Masseter","chin-width")) for k in blocks])
    regions=[("jaw",width),("mouth",~width)]
for region,sel in regions:
    for frac in [1,.9,.8,.7,.6,.5,.4,.25,.1,.05,.02,0]:
        chosen[sel]=interpolate(start,current,frac)[sel]
        b=mix(chosen)
        hits=crossings(b,faces)-old
        flip=(normals(a,faces)*normals(b,faces)).sum(axis=1)<0
        print("Check",region,frac,len(hits),int(flip.sum()),flush=True)
        record_check(chosen,'regional_validation',len(hits),int(flip.sum()),region=region,fraction=frac)
        if not hits and not flip.any():
            break
    assert frac>0 or detail
    steps[region]=frac
if detail:
    # Recover safe individual changes lost to a region-wide backoff.
    # Rank by cost reduction, keeping opposite endpoints together.
    groups=[[i] for i in single]+[list(pair) for pair in opposites]
    candidates=[]
    for group in groups:
        t=chosen.copy()
        t[group]=current[group]
        candidates.append((value(t,'recovery_ranking'),group))
    score=value(chosen,'regional_result')
    print("Regional score",score,flush=True)
    for _,group in sorted(candidates):
        t=chosen.copy()
        t[group]=current[group]
        for fraction in [1,.5,.25,.125]:
            trial=interpolate(chosen,t,fraction)
            cost=value(trial,'recovery_trial')
            if cost>=score-.1:
                if evidence: evidence.recorder.event('candidate_rejected',phase='recovery',evaluation=evidence.last['evaluation'],reason='insufficient objective improvement')
                continue
            b=mix(trial)
            flip=(normals(a,faces)*normals(b,faces)).sum(axis=1)<0
            if flip.any():
                record_check(trial,'recovery_validation',None,int(flip.sum()),fraction=fraction)
                continue
            hits=crossings(b,faces)-old
            record_check(trial,'recovery_validation',len(hits),0,fraction=fraction)
            if not hits:
                chosen=trial
                score=cost
                if evidence: evidence.recorder.event('step_accepted',phase='recovery',evaluation=evidence.last['evaluation'])
                break
    print("Recovered score",score,flush=True)
    assert all(chosen[i]*chosen[j]==0 for i,j in opposites)
measured=capture(chosen)
if evidence:
    # Confirm the complete accepted configuration, not just the previous partial check.
    b=mix(chosen)
    check=record_check(chosen,'accepted_validation',len(crossings(b,faces)-old),int(((normals(a,faces)*normals(b,faces)).sum(axis=1)<0).sum()))
    accepted_score=evidence.last
    if not check['feasible']: raise ValueError('Accepted configuration failed control mesh validation')
    measured=capture(chosen)
    value(chosen,'accepted_measurement',measured=measured); actual_score=evidence.last
xy,curves=observe(measured)
before,original=observe(base)
assert np.max(abs(xy-observe(predict(chosen))[0]))<.02
report=dict(step=steps,sliders={},observations=[],rims={},errors={})
if config_path or full_head:
    report['objective_config']=policy
for k,x,y in zip(blocks,start,chosen):
    for block in getattr(k,"blocks",[k]):
        report["sliders"][block.name]=[float(x),float(y)]
for m,p,q in zip(marks,before,xy):
    report["observations"].append([*m[:5],p.tolist(),q.tolist()])
for group in sorted(set(m[0] for m in marks)):
    idx=[i for i,m in enumerate(marks) if m[0]==group]
    report["errors"][group]=[float(np.linalg.norm((a-goal)[idx],axis=1).mean()) for a in (before,xy)]
for name,c in curves.items():
    report["rims"][name]=np.column_stack([original[name],c[:,2]]).tolist()
    report["errors"]["rim "+name]=[float(np.mean(abs(t[:,2]-t[:,1]))) for t in (original[name],c)]
if full_head:
    # Identical unweighted benchmark, independent of configuration (all views).
    err=[np.linalg.norm(a-goal,axis=1) for a in (before,xy)]
    groups=sorted(set(m[0] for m in marks))
    report['errors']['all']=[float(e.mean()) for e in err]
    report['errors']['balanced region mean']=[float(np.mean([e[[i for i,m in enumerate(marks) if m[0]==g]].mean() for g in groups])) for e in err]
    report['errors']['balanced rim mean']=[float(np.mean([report['errors']['rim '+r][i] for r in rims])) for i in (0,1)]
print(report["errors"])
(out/"results.json").write_text(json.dumps(report,indent=2)+"\n")
sub.levels=oldlevel
head.active_shape_key_index=0
if body_fit:
    bindings.read()
    scene.camera=camera_before
    scene.render.resolution_x,scene.render.resolution_y=resolution_before
else:
    scene.camera=scene.objects["commanding"]
scene.render.filepath="//commanding.png"
scene["Study"]=out.name
dest=out/("Zoth extended wrap.blend" if extended else "Zoth jaw fit.blend" if jaw_fit else "Zoth detail fit.blend" if detail else "Zoth orbital.blend")
if body_fit:
    dest=out/"Full head.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
if evidence:
    evidence.finish(initial_score,solver_start_score,final_solver_score,accepted_score,actual_score,chosen,dest,report,marks,before,xy,curves,original,pairs,penalty,fixed,
                    dict(mode='full_head' if full_head else 'extended_wrap' if extended else 'jaw' if jaw_fit else 'detail' if detail else 'orbit',outer_iterations=5,inner_sweeps=70,render_subdivision=sub.render_levels,objective_policy=policy,rim_weights=rim_weights))
