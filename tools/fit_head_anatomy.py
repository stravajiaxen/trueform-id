"""Focused anatomy refinement using the selected orthogonal review as a frozen base.

The local target generator is topology-specific, not a universal MakeOrc pack.
Run with Blender on the source review blend; pass a new study folder and native
MPFB data/targets directory after --. All scores use the evaluated surface.
"""
import bpy, gzip, json, sys, math
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root),str(root/'assets'),str(root/'tools')]
from experiment import Recorder, fingerprint, relative_artifact
from inspector.manifest import publish
from check_targets import crossings, normals

folder,native=map(Path,sys.argv[sys.argv.index('--')+1:])
folder=folder.resolve();folder.mkdir(exist_ok=False)
source=Path(bpy.data.filepath)
old=json.loads((source.parent/'inspector.json').read_text())
scene=bpy.context.scene;head=scene.objects['Zoth MPFB'];keys=head.data.shape_keys.key_blocks
sub=head.modifiers['Review subdivision'];original_level=sub.levels;sub.levels=sub.render_levels
views=['front','side','commanding']
def projection(v,p):
    q=world_to_camera_view(scene,scene.objects[v],head.matrix_world@Vector(p))
    return np.array([501*q.x,585*(1-q.y)])
maps={}
for v in views:
    zero=projection(v,[0,0,0]);maps[v]=(np.array([projection(v,p)-zero for p in np.eye(3)]),zero)
def evaluated():
    bpy.context.view_layer.update()
    mesh=head.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    a=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',a)
    return a.reshape(-1,3)
def mix():
    k=head.shape_key_add(name='Temporary mix',from_mix=True)
    p=np.array([v.co[:] for v in k.data]);head.shape_key_remove(k);return p
def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
base=mix()
basis=np.array([v.co[:] for v in head.data.vertices])
base_eval=evaluated()
head.data.calc_loop_triangles()
faces=np.array([t.vertices[:] for t in head.data.loop_triangles if max(t.vertices)<13380])
original_hits=crossings(base,faces);original_normals=normals(base,faces)
def add(name,d):
    k=head.shape_key_add(name=name,from_mix=False)
    for i in np.flatnonzero(np.linalg.norm(d,axis=1)>1e-8): k.data[int(i)].co+=Vector(d[i])
    k.value=0
    return k
native_files=[]
def stock(name,region):
    p=native/region/(name+'.target.gz');native_files.append(p)
    if name in keys:return
    d=np.zeros_like(base)
    with gzip.open(p,'rt') as f:
        for row in f:
            i,x,h,dep=map(float,row.split());d[int(i)]=np.array([x,-dep,h])*.1
    add(name,d)
stock('head-scale-vert-incr','head')
stock('forehead-scale-vert-incr','forehead')
# Smooth, independently controllable ear tip vectors. The same envelope
# preserves attachment vertices and mirrors the corresponding standard topology.
tip=base[5416];anchor=(base[5414]+base[5769])/2;axis=tip-anchor
ear_weights=np.zeros(len(base))
for i in range(5413,5771):
    t=(base[i]-anchor)@axis/(axis@axis)
    w=smooth((t-.22)/.78)*smooth((-base[i,0]-.06)/.025)
    j=int(np.argmin(((basis-basis[i]*[-1,1,1])**2).sum(axis=1)))
    assert np.linalg.norm(basis[j]-basis[i]*[-1,1,1])<.0001
    ear_weights[i]=ear_weights[j]=w
custom={}
for name,offset in [('Ear_tip_posterior',(0,.011,0)),('Ear_tip_outward',(.008,0,0)),('Ear_tip_lower',(0,0,-.008)),('Ear_tip_raise',(0,0,.008))]:
    d=ear_weights[:,None]*np.array(offset)
    d[:,0]*=np.sign(basis[:,0]);custom[name]=d
x,y,z=base[:13380].T
radius=np.sqrt(((abs(x)-.035)/.033)**2+((z-.771)/.037)**2)
d=np.zeros_like(base);d[:13380,1]=.008*smooth((1-radius)/.55)*smooth((-y-.085)/.025)
custom['Socket_recession']=d
target_dir=folder/'experimental_targets';target_dir.mkdir()
for name,d in custom.items():
    add(name,d)
    with (target_dir/(name+'.target')).open('w') as f:
        for i in np.flatnonzero(np.linalg.norm(d,axis=1)>1e-8):
            x,y,z=d[i]*10;f.write(f'{i} {x:.9f} {z:.9f} {-y:.9f}\n')
params=[
 ('Skull_height',-.15,.5,-float(keys['head-scale-vert-decr'].value),['head-scale-vert-incr'],['head-scale-vert-decr']),
 ('Forehead_height',0,.4,0,['forehead-scale-vert-incr'],[]),
 ('Socket_recession',0,1,0,['Socket_recession'],[]),
 ('Ear_tip_posterior',0,1,0,['Ear_tip_posterior'],[]),
 ('Ear_tip_outward',0,1,0,['Ear_tip_outward'],[]),
 ('Ear_tip_vertical',-.8,.8,0,['Ear_tip_raise'],['Ear_tip_lower'])]
ids=[p[0] for p in params];start=np.array([p[3] for p in params]);bounds=np.array([[p[1],p[2]] for p in params])
bound_keys={n for p in params for n in p[4]+p[5]}
fixed={k.name:float(k.value) for k in keys if k.name!='Basis' and k.name not in bound_keys}
def apply(a):
    for p,v in zip(params,a):
        for n in p[4]:keys[n].value=max(0,float(v))
        for n in p[5]:keys[n].value=max(0,-float(v))
    bpy.context.view_layer.update()
# Evaluate eye perimeter translation per shape key, using actual subdivided skin.
# Drivers follow the centroid of each lid aperture for all relevant keys.
apply(start)
eye_ids=[[18,1,44,63,7,36,57],[6802,6785,6828,6847,6791,6820,6841]]
eyes=sorted([o for o in scene.objects if o.name.startswith('Preview eye')],key=lambda o:o.location.x)
assert len(eyes)==2 and all(o.parent is None for o in eyes)
eye_initial=[np.array(o.location[:]) for o in eyes]
key_names=sorted(bound_keys)
def centers(p):
    return np.array([p[which].mean(axis=0) for which in eye_ids])
original_values={n:float(keys[n].value) for n in key_names}
baseline_centers=centers(evaluated()); deltas={}
for n in key_names:
    oldval=keys[n].value;keys[n].value=0
    zero=centers(evaluated());keys[n].value=1
    one=centers(evaluated());keys[n].value=oldval
    deltas[n]=np.array([head.matrix_world.to_3x3()@Vector(p) for p in one-zero])
apply(start)
for side,o in enumerate(eyes):
    for dim in range(3):
        coeff={n:float(deltas[n][side,dim]) for n in key_names if abs(deltas[n][side,dim])>1e-6}
        if not coeff:continue
        f=o.driver_add('location',dim);driver=f.driver;driver.type='SCRIPTED'
        intercept=eye_initial[side][dim]-sum(v*original_values[n] for n,v in coeff.items())
        parts=[f'{intercept:.12g}']
        for i,(n,v) in enumerate(coeff.items()):
            var=driver.variables.new();var.name=f'k{i}';var.type='SINGLE_PROP'
            var.targets[0].id_type='KEY';var.targets[0].id=head.data.shape_keys
            var.targets[0].data_path=keys[n].path_from_id('value')
            parts.append(f'({v:.12g})*{var.name}')
        driver.expression='+'.join(parts)
bpy.context.view_layer.update()
assert np.max(np.abs(evaluated()-base_eval))<1e-6
# Crown samples are measured from the first warm skin pixel in each reference
# column (RGB R-B>15 and R-G>6), verified on central skull only.
xs=[170,190,210,230,250,270,290,310,330]
crown={'front':[93,76,64,57,55,58,65,78,97],
       'side':[72,64,59,57,58,62,69,80,95],
       'commanding':[31,16,10,7,3,5,8,15,26]}
observations=[dict(o,measurements={}) for o in old['observations'] if o['kind']=='image_landmark']
for o in observations:
    o['weight']=0
    if o['view']!='commanding' and (o['region']=='lid' or (o['region']=='ear' and o['label'].startswith('Tip'))):
        o['weight']=1
for v in views:
    for x,t in zip(xs,crown[v]):
        observations.append(dict(id=f'crown:{v}:{x}',kind='crown_silhouette_sample',label=f'Crown silhouette at x={x}',region='crown',view=v,unit='px',target=t,sample_x=x,weight=0 if v=='commanding' else 1,measurements={}))
# A narrow-strip upper contour of the evaluated skull; no ear or beard points.
def measurements(p):
    result={}
    skull=p[p[:,2]>.79]
    if not len(skull):raise RuntimeError('Missing crown samples')
    for v,(mat,zero) in maps.items():
        xy=p@mat+zero; top=skull@mat+zero
        for o in observations:
            if o['view']!=v:continue
            if o['kind']=='image_landmark':q=xy[o['vertex']].tolist()
            else:
                column=top[np.abs(top[:,0]-o['sample_x'])<=2.5,1]
                if not len(column):column=top[np.argsort(np.abs(top[:,0]-o['sample_x']))[:5],1]
                q=float(column.min())
            result[o['id']]=q
    return result
policy={'camera_weights':{'front':1,'side':1,'commanding':0},'region_weights':{'crown':1,'lid':1,'ear':1},'regularization':.3}
def components(m,a):
    comp={}
    for region,w in policy['region_weights'].items():
        loss=[]
        for v in views:
            view_weight=policy['camera_weights'][v]
            if not view_weight:continue
            errors=[float(np.sum((np.asarray(m[o['id']])-np.asarray(o['target']))**2)) for o in observations if o['region']==region and o['view']==v and o['weight']]
            loss.append((view_weight,float(np.mean(errors))))
        comp[region]=w*sum(weight*value for weight,value in loss)/sum(weight for weight,value in loss)
    comp['regularization']=policy['regularization']*float(np.sum((a-start)**2))
    return comp
rec=Recorder(folder,ids)
def score(a,phase,iteration=None):
    apply(a);p=evaluated();m=measurements(p);c=components(m,a)
    return rec.score(a,sum(c.values()),c,phase,iteration=iteration,source='evaluated_surface'),m
def validate(a,row):
    apply(a);p=mix();hits=len(crossings(p,faces)-original_hits);flips=int(((normals(p,faces)*original_normals).sum(axis=1)<0).sum())
    checks=[dict(id='new_control_cage_crossings',status='failed' if hits else 'passed',count=hits),
            dict(id='reversed_control_cage_normals',status='failed' if flips else 'passed',count=flips)]
    rec.validation(row,checks,'candidate_geometry');return not (hits or flips),checks
initial,mi=score(start,'initial',0);good,checks=validate(start,initial);assert good
initial_checks=checks
scene['Study']=folder.name
sub.levels=original_level
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Prepared anatomy.blend'))
sub.levels=sub.render_levels
a=start.copy();best=initial;best_m=mi;best_checks=checks;numerical=initial;numerical_m=mi
print('INITIAL',initial['value'],initial['components'],flush=True)
# Deterministic coordinate search. Geometry is checked before accepting a move.
for step in [.25,.125,.0625,.03125]:
    for sweep in range(3):
        changed=False
        for i in range(len(a)):
            trials=[]
            for direction in [-1,1]:
                b=a.copy();b[i]=np.clip(b[i]+step*direction,*bounds[i])
                if np.array_equal(a,b):continue
                row,m=score(b,'candidate')
                if row['value']<numerical['value']:numerical,numerical_m=row,m
                if row['value']<best['value']-1e-6:trials.append((row['value'],b,row,m))
            for _,b,row,m in sorted(trials,key=lambda t:t[0]):
                ok,ck=validate(b,row)
                if ok:
                    a=b;best=row;best_m=m;best_checks=ck;changed=True
                    break
        if changed:
            best,best_m=score(a,'accepted_step',rec.evaluations)
            print('ACCEPT',np.round(a,4),best['value'],best['components'],flush=True)
        else:break
apply(a);after=evaluated()
# Verify eye center follows the actual lid centroid, retaining initial offset.
eye_checks=[]
for i,o in enumerate(eyes):
    expected=head.matrix_world.to_3x3()@Vector(centers(after)[i]-baseline_centers[i])
    actual=o.matrix_world.translation-Vector(eye_initial[i])
    err=float((actual-expected).length)
    eye_checks.append(dict(id='eye_aperture_coupling:'+o.name,status='passed' if err<.002 else 'failed',offset_error_world=err,actual_shift_world=list(actual),expected_shift_world=list(expected)))
assert all(c['status']=='passed' for c in eye_checks),eye_checks
rec.validation(best,best_checks+eye_checks,'accepted_geometry')
sub.levels=original_level
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Zoth anatomy fit.blend'))
final_values={n:float(keys[n].value) for n in key_names}
for o in observations:
    o['measurements']={'initial':mi[o['id']],'accepted_fit':best_m[o['id']]}
    if numerical['value']<best['value']-1e-6:o['measurements']['numerical_best']=numerical_m[o['id']]
states={'initial':rec.state(initial,'Orthogonal-only starting model',blend='Prepared anatomy.blend',renders={v:relative_artifact(folder,source.parent/f'review_model-{v}.png') for v in views},render_resolution=[501,585]),
        'accepted_fit':rec.state(best,'Anatomy refinement — validated cage and eye coupling',blend='Zoth anatomy fit.blend',validation=best_checks+eye_checks)}
roles={'initial':'initial','solver_start':'initial','accepted_fit':'accepted_fit','best_feasible':'accepted_fit','final_solver':'accepted_fit','numerical_best':'accepted_fit'}
if numerical['value']<best['value']-1e-6:
    states['numerical_best']=rec.state(numerical,'Lowest observed objective (not accepted; no saved geometry)');roles['numerical_best']='numerical_best'
metrics=[]
for region in ['crown','lid','ear']:
    for v in views:
        selected=[o for o in observations if o['region']==region and o['view']==v and (region!='ear' or o['label'].startswith('Tip'))]
        def err(m):return float(np.mean([np.linalg.norm(np.asarray(m[o['id']])-np.asarray(o['target'])) for o in selected]))
        metrics.append(dict(name=f'{region} / {v}',initial=err(mi),optimized=err(best_m),unit='px',kind='Mean absolute point/contour error'))
manifest=dict(schema_version=2,name=folder.name,description='Focused crown, eye socket and ear-tip refinement from Orthogonal Only',status='Evaluated anatomy fit; cage and eye coupling passed',algorithm='Bounded coordinate search on evaluated mesh',references=old['references'],landmark_grid=[501,585],states=states,state_roles=roles,default_state='accepted_fit',parameters=[dict(id=p[0],name=p[0],active=True,unit='shape key weight',lower=p[1],upper=p[2],initial=p[3],optimized=float(a[i]),bindings={'positive':p[4],'negative':p[5]},relationship='signed' if p[5] else 'direct') for i,p in enumerate(params)],fixed_shape_keys=fixed,observations=observations,metrics=metrics,history_file='history.jsonl',objective=dict(id='anatomy-orthogonal-v1',direction='minimize',unit='mean squared px loss',definition='Equal per-view regional mean squared point or crown silhouette errors, plus small parameter regularization. Commanding held out.',components=[dict(id=k,unit='squared px loss') for k in initial['components']]),provenance=dict(old['provenance'],input_model=dict(path=relative_artifact(folder,source),**fingerprint(source)),inputs=[dict(path=relative_artifact(folder,p),**fingerprint(p)) for p in [Path(__file__),*native_files,*target_dir.glob('*.target')]]),configuration=dict(objective_policy=policy,crown_sample_x=xs,render_subdivision=sub.render_levels),summary={'Initial objective':initial['value'],'Accepted objective':best['value'],'Evaluations':rec.evaluations,'Eye coupling':'Passed','Cage validation':'Passed'},started_at=rec.started_at,notes=['The crown contour is an upper envelope of evaluated skull vertices within a 5 px strip; extracted reference samples are color-thresholded and not anatomical correspondences.','The front and profile cameras are weighted equally; commanding is validation only.','Other existing shape keys frozen. Crown movement can affect facial geometry via stock targets; ears and socket use localized symmetric fitted-dependent fields.','Eye drivers preserve the baseline center-to-lid-centroid offset, not a certification of absolute anatomical placement.','Experimental target files use standard MPFB coordinates but were generated on this fitted character, not yet validated on other morph combinations.'])
(folder/'results.json').write_text(json.dumps(dict(sliders={n:[original_values[n],final_values[n]] for n in key_names},eye_checks=eye_checks,metrics=metrics),indent=2))
publish(folder,manifest,artifact_root=root/'Blender')
print('FINAL',json.dumps(dict(parameters=best['parameters'],metrics=metrics,eye_checks=eye_checks)),flush=True)
