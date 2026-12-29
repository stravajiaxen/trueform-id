"""Recheck the saved branch using Study 01 selectors and frozen camera planes."""
from pathlib import Path
h=Path(__file__).resolve().parent
src=(h/'fit.py').read_text(encoding='utf8')
exec(src[:src.index('assert Path(bpy.data.filepath)')])
assert Path(bpy.data.filepath)==h/'Hands.blend'
archive=np.load(h/'review.npz')
key=body.data.shape_keys.key_blocks['Hands - palm and wrist volume']
assert key.value==1
joint=True
FIT_REGION='joint'
arms=legs=False
shared=(d/'fit_fixed_region.py').read_text(encoding='utf8')
exec(shared[shared.index('config_data ='):shared.index('macros = TargetService')])
base_skin,base_mesh=skin()
exec(shared[shared.index('limb_faces ='):shared.index('if arms or legs:',shared.index('limb_faces ='))])
guards={v:[] for v in config}
exec(shared[shared.index('row_cache ='):shared.index('base_guards =')])
results={}
for label in 'AC':
    key.value=float(label=='C')
    p=skin()[0]
    assert np.max(abs(p-archive[label+'_POSE']))<1e-6
    rows=outlines(p,config,True)
    assert sum(map(len,rows.values()))==163
    results[label]={v:np.mean([abs(row['width_error_px']) for row in rr]) for v,rr in rows.items()}
    results[label]['arm']={v:np.mean([abs(row['width_error_px']) for row in rr if row['block']=='arm']) for v,rr in rows.items()}
    results[label]['rows']=rows
    print(label,{k:v for k,v in results[label].items() if k!='rows'},flush=True)
sub=body.modifiers.new('test','SUBSURF')
sub.levels=1
for mode in ('REST','POSE'):
    rig.data.pose_position=mode
    key.value=0
    a,m=skin()
    m.calc_loop_triangles()
    f=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get('vertices',f.ravel())
    key.value=1
    b=skin()[0]
    changed=np.linalg.norm(a-b,axis=1)>1e-7
    # All triangles touching the change plus neighboring body within 5 cm.
    close=np.zeros(len(a),bool)
    for sign in [-1,1]:
        c=b[changed&(sign*b[:,0]>0)]
        close|=((b>=c.min(0)-.05)&(b<=c.max(0)+.05)).all(1)
    f=f[close[f].any(1)]
    u,v=crossings(a,f),crossings(b,f)
    results[mode]=dict(before=len(u),after=len(v),new=len(v-u),flips=int(((normals(a,f)*normals(b,f)).sum(1)<0).sum()))
    print(mode,results[mode],flush=True)
(h/'body-check.json').write_text(json.dumps(results,indent=1,default=lambda v:v.tolist()))
