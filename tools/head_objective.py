"""Configurable weighting policy for the existing orbital-family loss.

Weights multiply squared residuals before the existing robust transform.
Camera balancing equalizes the *sum of weights* in each component per view,
not the realized loss or the count of observations.
"""
import math

VIEWS=('front','side','commanding')
COMPONENTS=('landmarks','relative_vectors','rims','regularization')
RIM_WEIGHTS={'side':.53,'front':.34,'right':.34,'commanding':.22}

def config(raw=None):
    raw=raw or {}
    allowed={'name','camera_weights','region_balance','region_weights','component_weights'}
    if set(raw)-allowed: raise ValueError('Unknown objective settings: '+str(set(raw)-allowed))
    c=dict(name=raw.get('name','Historical'),camera_weights=raw.get('camera_weights'),
           region_balance=raw.get('region_balance',False),region_weights=raw.get('region_weights',{}),
           component_weights={**dict.fromkeys(COMPONENTS,1.),**raw.get('component_weights',{})})
    if c['camera_weights'] is not None and set(c['camera_weights'])!=set(VIEWS):
        raise ValueError('Specify all three camera weights')
    if set(c['component_weights'])!=set(COMPONENTS): raise ValueError('Unknown component')
    for mapping in (c['camera_weights'] or {},c['region_weights'],c['component_weights']):
        if any(not isinstance(x,(int,float)) or not math.isfinite(x) or x<0 for x in mapping.values()):
            raise ValueError('Weights must be finite nonnegative numbers')
    if c['camera_weights'] is not None and not sum(c['camera_weights'].values()): raise ValueError('No active view')
    return c

def balance(weights,labels,targets):
    """Keep the overall weight budget while allocating it by category."""
    total=sum(weights); sums={k:sum(w for w,label in zip(weights,labels) if label==k) for k in targets}
    denom=sum(v for k,v in targets.items() if sums[k]>0)
    if not denom: raise ValueError('No positively weighted observations')
    return [w*total*targets[label]/(denom*sums[label]) if sums[label] else 0. for w,label in zip(weights,labels)]

def effective(c,marks,pairs,rim_counts):
    # marks: (region, view, name, vertex, target, historical weight)
    weights=[m[5] for m in marks]; regions=[m[0] for m in marks]; views=[m[1] for m in marks]
    region_weights=c['region_weights']
    if set(region_weights)-set(regions): raise ValueError('Unknown landmark region')
    if c['region_balance']:
        if c['camera_weights'] is None:
            weights=balance(weights,regions,{r:region_weights.get(r,1.) for r in set(regions)})
        else:
            # Equal region budgets within each view, then allocate camera budgets.
            for view in VIEWS:
                ids=[i for i,v in enumerate(views) if v==view]
                rs=[regions[i] for i in ids]
                ws=balance([weights[i] for i in ids],rs,{r:region_weights.get(r,1.) for r in set(rs)})
                for i,w in zip(ids,ws): weights[i]=w
    else:
        weights=[w*region_weights.get(r,1.) for w,r in zip(weights,regions)]
    pair_weights=[w for _,_,w in pairs]; pair_views=[views[i] for i,_,_ in pairs]
    rim_names=list(rim_counts); rim_views=['front' if r=='right' else r for r in rim_names]
    rim_totals=[RIM_WEIGHTS[r]*rim_counts[r] for r in rim_names]
    if c['camera_weights'] is not None:
        weights=balance(weights,views,c['camera_weights'])
        pair_weights=balance(pair_weights,pair_views,c['camera_weights'])
        rim_totals=balance(rim_totals,rim_views,c['camera_weights'])
    comp=c['component_weights']
    return ([w*comp['landmarks'] for w in weights],
            [(i,j,w*comp['relative_vectors']) for (i,j,_),w in zip(pairs,pair_weights)],
            {r:w/rim_counts[r]*comp['rims'] for r,w in zip(rim_names,rim_totals)})
