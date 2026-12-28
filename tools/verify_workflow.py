"""Replay existing study evidence without generating or modifying a study.

Run with ordinary Python for manifest/journal/score verification. Optionally run
with Blender and --geometry to check saved local blends and projected points.
"""
import json
import math
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from inspector.manifest import validate
from parameters import ShapeKeyBindings
from observations import residual, region_view_components

DEFAULT=['Head Review 03 - Orthogonal Only','Head Review 07 - Anatomy Refinement']


def require_close(actual, expected, label, tolerance=1e-5):
    if not math.isclose(actual,expected,rel_tol=1e-8,abs_tol=tolerance):
        raise AssertionError(f'{label}: expected {expected}, got {actual}')


def orbit_components(m,sid,bindings):
    obs=m['observations']; obj=m['objective'];state=m['states'][sid]
    points=[o for o in obs if o['kind']=='image_landmark']
    rims=[o for o in obs if o['kind']=='horizontal_contour_sample']
    r=[residual(o['target'],o['measurements'][sid]) for o in points]
    def huber(x):return x*x-max(abs(x)-10,0)**2
    landmarks=sum(huber(x*math.sqrt(o['weight'])) for o,e in zip(points,r) for x in e)
    relative=sum(huber((x-y)*math.sqrt(p['weight'])) for p in obj['relative_pairs'] for x,y in zip(r[p['first']],r[p['second']]))
    contours=sum(huber(residual(o['target'],o['measurements'][sid])[0]*math.sqrt(o['weight'])) for o in rims)
    prior=bindings.expand({p['id']:p['regularization_reference'] for p in m['parameters']})
    current=bindings.expand(state['parameters'])
    reg=sum(w*(current[n]-prior[n])**2 for n,w in obj['penalties'].items())
    return dict(landmarks=landmarks,relative_vectors=relative,rims=contours,regularization=reg)


def anatomy_components(m,sid,bindings):
    state=m['states'][sid];policy=m['configuration']['objective_policy']
    measured={o['id']:o['measurements'][sid] for o in m['observations']}
    c=region_view_components(m['observations'],measured,policy)
    c['regularization']=policy['regularization']*sum((state['parameters'][p['id']]-p['initial'])**2 for p in m['parameters'])
    return c


def replay(folder):
    m=json.loads((folder/'inspector.json').read_text(encoding='utf-8-sig'));validate(m)
    bindings=ShapeKeyBindings(m['parameters'])
    journal=[json.loads(line) for line in (folder/m['history_file']).read_text().splitlines()]
    by_eval={e['evaluation']:e for e in journal if e['kind']=='objective_evaluation'}
    for sid,s in m['states'].items():
        if 'parameters' in s:bindings.expand(s['parameters'])
        if 'objective' in s:
            row=by_eval[s['evaluation']]
            assert row['parameters']==s['parameters'],sid
            assert row['source']==s['objective']['source'],sid
            require_close(row['value'],s['objective']['value'],sid)
            require_close(sum(row['components'].values()),row['value'],sid)
    compute={'orbit-weighted-huber-v1':orbit_components,'anatomy-orthogonal-v1':anatomy_components}[m['objective']['id']]
    for role in ('initial','accepted_fit'):
        sid=m['state_roles'][role]
        expected=m['states'][sid]['objective']
        values=compute(m,sid,bindings)
        for k,v in values.items():require_close(v,expected['components'][k],f'{folder.name} {role} {k}')
        require_close(sum(values.values()),expected['value'],f'{folder.name} {role} total')
        print(f'{folder.name}: {role} objective replay {sum(values.values()):.6f}',flush=True)
    return m


def geometry(folder,m):
    import bpy
    import numpy as np
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    for role in ('initial','accepted_fit','final_model'):
        sid=m['state_roles'].get(role)
        if not sid:continue
        state=m['states'][sid]
        if 'blend' not in state:continue
        path=folder/state['blend']
        if not path.is_file():
            raise FileNotFoundError(path)
        bpy.ops.wm.open_mainfile(filepath=str(path))
        scene=bpy.context.scene;head=scene.objects['Zoth MPFB']
        bindings=ShapeKeyBindings(m['parameters'],head.data.shape_keys.key_blocks)
        bindings.verify(state['parameters'],m.get('fixed_shape_keys',{}))
        head.modifiers['Review subdivision'].levels=head.modifiers['Review subdivision'].render_levels
        bpy.context.view_layer.update()
        mesh=head.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        p=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',p);p=p.reshape(-1,3)
        w,h=m['landmark_grid'];max_error=0.;count=0
        for view in m['references']:
            def project(v):
                q=world_to_camera_view(scene,scene.objects[view],head.matrix_world@Vector(v))
                return np.array([w*q.x,h*(1-q.y)])
            origin=project([0,0,0]);matrix=np.array([project(a)-origin for a in np.eye(3)])
            xy=p@matrix+origin
            for o in m['observations']:
                if o['view']!=view or sid not in o['measurements']:continue
                if o['kind']=='image_landmark':
                    value=xy[o['vertex']]
                elif o['kind']=='crown_silhouette_sample':
                    top=xy[p[:,2]>.79]
                    col=top[np.abs(top[:,0]-o['sample_x'])<=2.5,1]
                    if not len(col):col=top[np.argsort(np.abs(top[:,0]-o['sample_x']))[:5],1]
                    value=col.min()
                else:continue # horizontal rim objective was replayed from archived contour evidence
                max_error=max(max_error,float(np.max(np.abs(value-np.asarray(o['measurements'][sid])))))
                count+=1
        if max_error>.03:raise AssertionError((folder.name,role,max_error))
        print(f'{folder.name}: {role} saved key bindings passed; {count} projected point/crown samples, max error {max_error:.6f} px',flush=True)


def compare_rerun(original, rerun):
    """Compare compatible saved objective/parameter/observation evidence."""
    old=replay(original);new=replay(rerun)
    assert old['objective']['id']==new['objective']['id']
    for role in ('initial','accepted_fit','numerical_best'):
        a=old['states'][old['state_roles'][role]]
        b=new['states'][new['state_roles'][role]]
        assert a['parameters']==b['parameters'],(role,'parameter mismatch')
        require_close(a['objective']['value'],b['objective']['value'],role)
    a_id=old['state_roles']['accepted_fit']; b_id=new['state_roles']['accepted_fit']
    for a,b in zip(old['observations'],new['observations']):
        assert a['id']==b['id'] and a['target']==b['target'] and a['weight']==b['weight']
        for delta in residual(a['measurements'][a_id],b['measurements'][b_id]):
            require_close(delta,0,a['id'])
    assert len(old['observations'])==len(new['observations'])
    print(f'{original.name}: rerun controls, objectives and accepted observations match',flush=True)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    if '--compare-reruns' in args:
        for name,rerun in zip(DEFAULT,('_verification-orthogonal','_verification-anatomy')):
            compare_rerun(ROOT/'Blender'/name,ROOT/'Blender'/rerun)
    else:
        names=[a for a in args if a!='--geometry'] or DEFAULT
        for name in names:
            folder=ROOT/'Blender'/name;m=replay(folder)
            if '--geometry' in args:geometry(folder,m)
