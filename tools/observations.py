"""Observation exchange and residual primitives, with no Blender dependency.

Measurement methods belong to model/camera adapters; observations record what
is measured. Loss aggregation remains an explicit solver policy.
"""
import math


def residual(target, measured):
    """Signed residual vector for a scalar or an image point."""
    a=target if isinstance(target,(list,tuple)) else [target]
    b=measured if isinstance(measured,(list,tuple)) else [measured]
    if len(a)!=len(b) or not a:
        raise ValueError('Observation measurement dimension mismatch')
    d=tuple(float(y)-float(x) for x,y in zip(a,b))
    if not all(math.isfinite(x) for x in d):
        raise ValueError('Nonfinite observation residual')
    return d


def squared_error(observation, measured):
    return sum(x*x for x in residual(observation['target'],measured))


def error(observation, measured):
    return math.sqrt(squared_error(observation,measured))


def point_observation(id, region, view, label, vertex, target, weight, measurements):
    return dict(id=id,kind='image_landmark',label=label,region=region,view=view,
        vertex=int(vertex),unit='px',target=list(map(float,target)),weight=float(weight),
        measurements=measurements)


def contour_observation(id, region, view, label, coordinate, target, weight, measurements, *, axis):
    if axis not in ('x','y'):
        raise ValueError('Unknown contour axis')
    return dict(id=id,kind='crown_silhouette_sample' if axis=='y' else 'horizontal_contour_sample',
        label=label,region=region,view=view,unit='px',target=float(target),weight=float(weight),
        measurements=measurements,**({'sample_x':float(coordinate)} if axis=='y' else {'row':float(coordinate)}))


def overlay_point(observation, value):
    """Map a measured scalar contour to a display point, not a vertex landmark."""
    kind=observation['kind']
    if kind=='image_landmark':
        return list(value)
    if kind=='horizontal_contour_sample':
        return [float(value),observation['row']]
    if kind=='crown_silhouette_sample':
        return [observation['sample_x'],float(value)]
    return None


def overlay_record(o):
    p=overlay_point(o,o['target'])
    if p is None:
        return None
    return dict(view=o['view'],label=o['label'],kind=o['kind'],target=p,
        **{s:overlay_point(o,v) for s,v in o['measurements'].items()})


def region_view_components(observations, measurements, policy):
    """Weighted mean squared residual per region/view; zero weights are holdouts."""
    result={}
    for region,rw in policy['region_weights'].items():
        loss=[]
        for view,vw in policy['camera_weights'].items():
            if not vw:
                continue
            rows=[o for o in observations if o['region']==region and o['view']==view and o['weight']>0]
            if not rows:
                continue
            w=sum(o['weight'] for o in rows)
            mean=sum(o['weight']*squared_error(o,measurements[o['id']]) for o in rows)/w
            loss.append((vw,mean))
        if rw and not loss:
            raise ValueError('No active observations for '+region)
        result[region]=rw*sum(w*v for w,v in loss)/sum(w for w,_ in loss) if loss else 0.
    return result


def validate_weights(policy):
    for name in ('camera_weights','region_weights'):
        values=policy[name].values()
        if any(not isinstance(v,(int,float)) or not math.isfinite(v) or v<0 for v in values) or not any(values):
            raise ValueError('Invalid '+name)
    reg=policy['regularization']
    if not isinstance(reg,(int,float)) or not math.isfinite(reg) or reg<0:
        raise ValueError('Invalid regularization')
