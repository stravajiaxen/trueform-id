"""Stage 4 diagnostic, run from Foot fit.blend. Reuse existing measurement definitions."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def code(name):
    return (HERE/name).read_text(encoding='utf8')
# Use the archived validation and row selectors without running their solvers.
exec(code('render_review.py').split('subdivision =')[0])
assert stage=='foot'
FIT_REGION='joint'
src=code('fit_fixed_region.py')
exec(src[:src.index('assert Path(bpy.data.filepath)')])
exec(src[src.index('config_data ='):src.index('base_helpers =')])
guards={v:[] for v in config}
exec(src[src.index('row_cache ='):src.index('base_guards =')])
from fit_macros import inspect
out=HERE/'Stage 4 review'
out.mkdir(exist_ok=True)
def save(name,data):
    (out/(name+'.json')).write_text(json.dumps(data,indent=1,default=lambda v:v.tolist()))
def measure(p):
    rows=outlines(p,config,True)
    return {v:{block:np.mean([abs(r['width_error_px']) for r in rr if r['block']==block]) for block in ('torso','waist','arm','leg')} for v,rr in rows.items()},rows
def contact(p):
    pairs=crossings(p,tris[(frontal_y[tris].max(1)>82)&(frontal_y[tris].min(1)<1007)])
    faces=tris[(frontal_y[tris].max(1)>82)&(frontal_y[tris].min(1)<1007)]
    return pairs, np.array([p[faces[i]].mean(0) for i,j in sorted(pairs)])
def state(mode):
    rig.data.pose_position=mode
    return skin()[0]
def render_set(tag,modes):
    exec(code('render_review.py').split('subdivision = body.modifiers.new',1)[1].split('if stage or macro_baseline:')[0].replace('("Review subdivision", "SUBSURF")','subdivision = body.modifiers.new("Review subdivision", "SUBSURF")'),globals())
    scene.cycles.samples=5
    scene.render.resolution_percentage=62
    cam=bpy.data.objects['Front · camera 2'].copy()
    cam.name='Review · camera 2'
    scene.collection.objects.link(cam)
    from mathutils import Matrix
    cam.matrix_world=Matrix.Rotation(math.radians(39),4,'Z') @ bpy.data.objects['Front · camera 2'].matrix_world
    for mode,views in modes:
        rig.data.pose_position=mode
        bpy.context.view_layer.update()
        for v in views:
            render(v,2,out/f'{tag}-{mode}-{v}.png')

if __name__=='__main__':
    m,rows=measure(base_skin)
    data={'means':m,'rows':rows,'joints':inspect()[0]['joints'],'source':hashlib.sha256(source.read_bytes()).hexdigest()}
    for mode in ['POSE','REST']:
        p=state(mode)
        pairs,xyz=contact(p)
        data[mode]={'pairs':len(pairs),'contacts':xyz,'floor':supports(p)-ground}
        print(mode,len(pairs),supports(p)-ground,flush=True)
    state('POSE')
    sub=body.modifiers.new('check','SUBSURF')
    sub.levels=1
    data['sub_floor']=supports(skin()[0])-ground
    body.modifiers.remove(sub)
    save('baseline',data)
    print(m,flush=True)
    print('PARAMS',list(zip([x[0] for x in SPECS],initial_values)),flush=True)
    render_set('body',[('POSE',['review']),('REST',['front','review','back'])])
