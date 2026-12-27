"""Fixed-correspondence, orthographic head fitting with selectable parameter groups."""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np

FOLDER = Path(__file__).resolve().parent
SIZE = (501, 585)
GROUPS = ('camera', 'skull', 'ears', 'face')
# Center, influence radius, and maximum displacement or fractional scale.
CONTROLS = {
    'skull': [
        ('dome', (0,.15,3.49), (1.0,.82,.68), (.13,.09,.15)),
        ('temple', (0,.21,2.93), (.99,.64,.51), (.10,.08,.10)),
        ('jaw', (0,-.65,1.87), (.76,.53,.32), (.12,.07,.10)),
    ],
    'ears': [
        ('ear', (.99,.02,2.66), (.80,.46,.56), (.21,.10,.20)),
    ],
    'face': [
        ('brow', (.39,-.83,3.03), (.46,.34,.24), (.12,.08,.13)),
        ('nose', (0,-1.12,2.55), (.42,.34,.27), (.09,.08,.11)),
        ('muzzle', (0,-1.02,2.20), (.64,.33,.21), (.10,.07,.10)),
        ('tusk', (.59,-1.17,2.13), (.29,.31,.45), (.13,.09,.23)),
        ('beard', (0,-.77,1.60), (.76,.41,.37), (.10,.09,.16)),
    ],
}
SLICES = {'camera': slice(0,5)}
offset = 5
for group, controls in CONTROLS.items():
    SLICES[group] = slice(offset,offset+6*len(controls))
    offset += 6*len(controls)
EAR_DETAIL = ('ear_length', 'ear_sweep', 'ear_tilt', 'ear_attachment_height')
BEARD_DETAIL = ('beard_chin_length', 'beard_chin_taper', 'beard_chin_projection')
SLICES['ear_detail'] = slice(offset, offset + len(EAR_DETAIL))
offset += len(EAR_DETAIL)
SLICES['beard_detail'] = slice(offset, offset + len(BEARD_DETAIL))
offset += len(BEARD_DETAIL)
JAW_DETAIL = ('jaw_hinge_drop', 'chin_drop', 'chin_projection', 'jaw_taper')
CHEEK_DETAIL = ('cheek_projection', 'cheek_width', 'cheek_height', 'lower_cheek_hollow')
SLICES['jaw_detail'] = slice(offset, offset + len(JAW_DETAIL))
offset += len(JAW_DETAIL)
SLICES['cheeks'] = slice(offset, offset + len(CHEEK_DETAIL))
offset += len(CHEEK_DETAIL)
TUSK_DETAIL = ('tusk_base_x', 'tusk_base_y', 'tusk_base_z', 'tusk_lean_x',
               'tusk_lean_y', 'tusk_length', 'tusk_curve_x', 'tusk_curve_y')
SLICES['tusks'] = slice(offset, offset + len(TUSK_DETAIL))
N_PARAMS = offset + len(TUSK_DETAIL)
PARAM_NAMES = ['yaw', 'pitch', 'zoom', 'pan_x', 'pan_y'] + [
    f'{name}_{kind}_{axis}'
    for controls in CONTROLS.values() for name, *_ in controls
    for kind in ('move','scale') for axis in 'xyz'
] + list(EAR_DETAIL + BEARD_DETAIL + JAW_DETAIL + CHEEK_DETAIL + TUSK_DETAIL)

def parameter_parts(group):
    if group == 'skull':
        return SLICES['skull'], SLICES['jaw_detail']
    if group == 'ears':
        return SLICES['ears'], SLICES['ear_detail']
    if group == 'face':
        return SLICES['face'], SLICES['beard_detail'], SLICES['cheeks'], SLICES['tusks']
    if group == 'jaw':
        return slice(SLICES['skull'].stop - 6, SLICES['skull'].stop), SLICES['jaw_detail']
    if group == 'beard':
        return slice(SLICES['face'].stop - 6, SLICES['face'].stop), SLICES['beard_detail']
    return (SLICES[group],)


def deform(points, params, tags):
    points = np.asarray(points)
    tags = np.asarray(tags)
    adjustment = np.zeros_like(points)
    side = np.where(points[:,0] < 0,-1.,1.)
    symmetric = points.copy()
    symmetric[:,0] *= side
    for group, controls in CONTROLS.items():
        values = params[SLICES[group]].reshape(-1,2,3)
        for (name, center, radius, limits), (move, stretch) in zip(controls,values):
            # Bilateral controls share values. Central controls retain signed X.
            bilateral = center[0] != 0
            delta = (symmetric if bilateral else points) - center
            weight = np.exp(-.5*np.sum((delta/radius)**2,axis=1))
            if group == 'skull':
                weight *= np.clip((1.20-abs(points[:,0]))/.23,0,1)
            if group == 'ears':
                weight *= np.clip((abs(points[:,0])-.98)/.33,0,1)
                weight *= np.isin(tags, ('head','ear_fold'))
            elif name in ('tusk','beard'):
                weight *= tags == name
            elif group == 'face':
                weight *= ~np.isin(tags, ('tusk','beard'))
                weight *= np.clip((1.16-abs(points[:,0]))/.18,0,1)
            displacement = move*np.array(limits) + delta*stretch*.16
            if bilateral:
                displacement[:,0] *= side
            else:
                # Keep control centers on the symmetry plane.
                displacement[:,0] -= move[0]*limits[0]
                displacement[:,0] += move[0]*limits[0]*np.tanh(points[:,0]/.45)
            adjustment += weight[:,None]*displacement
    ear_length, ear_sweep, ear_tilt, attachment = params[SLICES['ear_detail']]
    x, y, z = points.T
    ear_region = np.clip((abs(x)-.93)/.24, 0, 1) * np.isin(tags, ('head','ear_fold'))
    along_ear = np.clip((abs(x)-1.02)/.82, 0, 1)
    adjustment[:,0] += side * ear_region * along_ear * ear_length * .46
    adjustment[:,1] += ear_region * along_ear * ear_sweep * .74
    adjustment[:,2] += ear_region * (along_ear * ear_tilt * .38 + attachment * .17)

    chin_length, chin_taper, chin_projection = params[SLICES['beard_detail']]
    chin = np.clip((1.99-z)/.54, 0, 1) * np.clip((-.34-y)/.47, 0, 1)
    chin *= (tags == 'beard')
    adjustment[:,0] -= x * chin * chin_taper * .64
    adjustment[:,1] -= chin * chin_projection * .26
    adjustment[:,2] -= chin * chin_length * .72 * (1-.72*np.clip(abs(x)/.67, 0, 1))
    hinge_drop, chin_drop, chin_projection, jaw_taper = params[SLICES['jaw_detail']]
    skin = np.isin(tags, ('head','cheek_scar'))
    mouth_fade = np.clip((2.31-z)/.27, 0, 1)
    neck_fade = np.clip((z-1.18)/.40, 0, 1)
    jaw_gate = mouth_fade * neck_fade * np.isin(tags, ('head','beard','tusk'))
    hinge_mask = np.exp(-.5*(((abs(x)-.73)/.32)**2 + ((y+.19)/.43)**2
                            + ((z-1.94)/.42)**2)) * jaw_gate
    chin_mask = np.exp(-.5*((x/.67)**2 + ((y+.99)/.42)**2
                           + ((z-1.88)/.33)**2)) * jaw_gate
    adjustment[:,2] -= .29*hinge_drop*hinge_mask + .37*chin_drop*chin_mask
    adjustment[:,1] -= .29*chin_projection*chin_mask
    adjustment[:,0] -= .33*x*jaw_taper*(.5*hinge_mask+.5*chin_mask)

    projection, width, height, hollow = params[SLICES['cheeks']]
    # Under-eye bone and lower cheek have separate support. Fade out at the
    # nose, outer ear and lower eyelid so these controls stay local.
    eye_guard = np.clip((2.83-z)/.15, 0, 1)
    lateral = abs(x)
    face_gate = skin * eye_guard * np.clip((lateral-.27)/.17,0,1)
    face_gate *= np.clip((1.15-lateral)/.18,0,1)
    ridge = np.exp(-.5*(((lateral-.67)/.25)**2 + ((y+.72)/.31)**2
                        + ((z-2.59)/.22)**2)) * face_gate
    lower = np.exp(-.5*(((lateral-.72)/.26)**2 + ((y+.69)/.35)**2
                        + ((z-2.36)/.19)**2)) * face_gate
    adjustment[:,1] += -.29*projection*ridge + .32*hollow*lower
    adjustment[:,0] += .21*side*width*ridge
    adjustment[:,2] += .23*height*ridge
    # Parameterize the existing tapered tube along its rest centerline.
    # The constant, linear and quadratic terms set its root, initial lean
    # and bend respectively. The bend has no displacement or slope at the root.
    root_x, root_y, root_z, lean_x, lean_y, length, curve_x, curve_y = params[SLICES['tusks']]
    tusks = tags == 'tusk'
    along = np.clip((z-2.02)/.65,0,1)
    bend = along**2
    adjustment[:,0] += tusks * side * (.16*root_x + .25*lean_x*along + .34*curve_x*bend)
    adjustment[:,1] += tusks * (.20*root_y + .24*lean_y*along + .29*curve_y*bend)
    adjustment[:,2] += tusks * (.19*root_z + .30*length*along)
    return points + adjustment

def camera_frame(base, params):
    yaw,pitch,zoom,pan_x,pan_y = params[SLICES['camera']]
    azimuth = base['yaw'] + np.deg2rad(14*yaw)
    elevation = base['pitch'] + np.deg2rad(10*pitch)
    outward = np.array([np.sin(azimuth)*np.cos(elevation),
                        -np.cos(azimuth)*np.cos(elevation),np.sin(elevation)])
    right = np.array([np.cos(azimuth),np.sin(azimuth),0.])
    up = np.cross(outward,right)
    center = np.array(base['target'])
    pixel_origin = np.array(base['origin']) + np.array([pan_x,pan_y])*30
    pixel_scale = base['pixel_scale']*np.exp(.18*zoom)
    return center,right,up,outward,pixel_origin,pixel_scale

def project(points, base, params):
    center,right,up,_,origin,scale = camera_frame(base,params)
    return (points-center) @ np.stack([right,-up]).T * scale + origin

def fallback_optimize(objective, start, rng, generations):
    """Bounded differential evolution when Pymoo is unavailable."""
    count = max(24, 4*len(start))
    pop = rng.uniform(-1,1,(count,len(start)))
    pop[:count//2] = np.clip(start+rng.normal(0,.20,(count//2,len(start))),-1,1)
    pop[0] = start
    costs = np.array([objective(individual) for individual in pop])
    for _ in range(generations):
        for i in range(count):
            pool = np.delete(np.arange(count),i)
            a,b,c = rng.choice(pool,3,replace=False)
            candidate = np.clip(pop[a]+.65*(pop[b]-pop[c]),-1,1)
            mask = rng.random(len(start)) < .75
            mask[rng.integers(len(start))] = True
            candidate = np.where(mask,candidate,pop[i])
            score = objective(candidate)
            if score < costs[i]:
                pop[i],costs[i] = candidate,score
    return pop[np.argmin(costs)]

def run(args):
    data=json.loads((FOLDER/'Fit input.json').read_text(encoding='utf-8'))
    cameras = data.get('views', {'commanding': data['camera']})
    view_ids = np.array([row.get('view', 'commanding') for row in data['marks']])
    extra_cameras = {
        name: slice(N_PARAMS+5*i, N_PARAMS+5*(i+1))
        for i,name in enumerate(view for view in cameras if view != 'commanding')
    }
    names = PARAM_NAMES + [
        f'{view}_{parameter}' for view in extra_cameras for parameter in PARAM_NAMES[:5]
    ]
    camera_indices = np.concatenate([
        np.arange(len(names))[SLICES['camera']],
        *[np.arange(len(names))[part] for part in extra_cameras.values()]
    ])
    points=np.array([row['world'] for row in data['marks']])
    desired=np.array([row['reference'] for row in data['marks']])
    tags=np.array([row['object'] for row in data['marks']])
    groups=np.array([row['group'] for row in data['marks']])
    weights=np.array([row['weight'] for row in data['marks']])
    # Give each supplied view equal total weight regardless of landmark count.
    for view in cameras:
        selected = view_ids == view
        total = weights[selected].sum()
        if total <= 0:
            raise ValueError(f'View {view} needs positive landmark weights.')
        weights[selected] /= total
    params=np.zeros(len(names))
    if args.resume:
        saved=json.loads(args.resume.read_text(encoding='utf-8'))
        params=np.array([saved['parameters'].get(name,0.) for name in names],dtype=float)
    rng=np.random.default_rng(args.seed)
    schedule = [GROUPS] if args.stages == ['all'] else [(name,) for name in args.stages]
    if args.backend != 'numpy':
        try:
            sys.path.append(str(FOLDER/'.fit_deps'))
            from pymoo.algorithms.soo.nonconvex.de import DE
            from pymoo.core.problem import ElementwiseProblem
            from pymoo.optimize import minimize
        except ImportError:
            if args.backend == 'pymoo':
                raise
            backend='numpy'
        else:
            backend='pymoo'
    else:
        backend='numpy'

    def residual(values):
        shaped = deform(points,values,tags)
        pixels = np.empty_like(desired)
        for view, base in cameras.items():
            selected = view_ids == view
            camera_values = values[extra_cameras.get(view,SLICES['camera'])]
            pixels[selected] = project(shaped[selected],base,camera_values)
        return pixels-desired

    def rms(values, weight):
        return float(np.sqrt(np.average(np.sum(residual(values)**2,axis=1),weights=weight)))

    initial=params.copy()
    history=[]
    jobs = [
        (active, view)
        for active in schedule
        for view in (cameras if active == ('camera',) else [None])
    ]
    for active, view in jobs:
        indices=np.concatenate([
            camera_indices if group == 'camera' else np.concatenate([np.arange(len(names))[part] for part in parameter_parts(group)])
            for group in active
        ])
        if active == ('camera',):
            part = extra_cameras.get(view,SLICES['camera'])
            indices = np.arange(len(names))[part]
            stage_weights=weights*(view_ids==view)*np.where(groups=='camera',1.,.12)
        else:
            focused = tags == 'tusk' if active == ('tusks',) else np.isin(groups,active)
            stage_weights=weights*np.where(focused,1.,.32)
        start=params[indices].copy()

        def objective(vector):
            trial=params.copy()
            trial[indices]=vector
            distances=np.linalg.norm(residual(trial),axis=1)
            # Pseudo-Huber loss, in pixel-squared units.
            loss=2*18**2*(np.sqrt(1+(distances/18)**2)-1)
            penalty=20*np.mean(vector**2)
            return float(np.average(loss,weights=stage_weights)+penalty)

        if backend=='pymoo':
            class FitProblem(ElementwiseProblem):
                def __init__(self):
                    super().__init__(n_var=len(indices),n_obj=1,xl=-1.,xu=1.)
                def _evaluate(self,x,out,*args,**kwargs):
                    out['F']=objective(x)
            count=max(32,4*len(indices))
            population=rng.uniform(-1,1,(count,len(indices)))
            population[:count//2]=np.clip(start+rng.normal(0,.20,(count//2,len(indices))),-1,1)
            population[0]=start
            result=minimize(FitProblem(),DE(pop_size=count,sampling=population),
                            ('n_gen',args.generations),seed=int(rng.integers(2**30)))
            candidate=result.X
        else:
            candidate=fallback_optimize(objective,start,rng,args.generations)
        before=rms(params,stage_weights)
        accepted=bool(candidate is not None and objective(candidate)<objective(start))
        if accepted:
            params[indices]=candidate
        after=rms(params,stage_weights)
        history.append(dict(groups=active,view=view,rms_before=before,rms_after=after,accepted=accepted))
        label = '+'.join(active) if view is None else f'camera ({view})'
        print(f'{label}: {before:.2f} -> {after:.2f} px')
    result=dict(backend=backend,seed=args.seed,history=history,initial_rms=rms(initial,weights),
                                final_rms=rms(params,weights),parameters=dict(zip(names,params)),
                views={
                    view: {
                        'before': rms(initial,weights*(view_ids==view)),
                        'after': rms(params,weights*(view_ids==view)),
                    } for view in cameras
                })
    (FOLDER/(args.output + '.json')).write_text(json.dumps(result,indent=2),encoding='utf-8')
    fitted=residual(params)+desired
    with (FOLDER/(args.output + ' landmarks.csv')).open('w',newline='',encoding='utf-8') as stream:
        writer=csv.writer(stream)
        writer.writerow(['landmark','view','group','target_x','target_y','fit_x','fit_y','error_px'])
        for row,target,fit in zip(data['marks'],desired,fitted):
            writer.writerow([row['name'],row.get('view','commanding'),row['group'],*target,*fit,np.linalg.norm(fit-target)])
    print(f'{backend}: overall {result["initial_rms"]:.2f} -> {result["final_rms"]:.2f} px')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stages',nargs='+',choices=(*GROUPS,'tusks','all'),default=list(GROUPS))
    parser.add_argument('--resume',type=Path)
    parser.add_argument('--output',default='Staged fit')
    parser.add_argument('--seed',type=int,default=42)
    parser.add_argument('--generations',type=int,default=65)
    parser.add_argument('--backend',choices=('auto','pymoo','numpy'),default='auto')
    arguments=parser.parse_args()
    if 'all' in arguments.stages and arguments.stages != ['all']:
        parser.error('Use all by itself.')
    run(arguments)










