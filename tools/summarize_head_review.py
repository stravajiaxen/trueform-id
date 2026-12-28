"""Compare head-review experiments using the same unweighted observations.

No optimization losses are compared because their configured definitions differ.
"""
import json, math
from pathlib import Path

root=Path(__file__).resolve().parents[1]/'Blender'
signature=None; baseline=None; rows=[]
for p in sorted(root.glob('Head Review [0-9][0-9] */inspector.json')):
    m=json.loads(p.read_text())
    # Anatomy follow-up (07) is not part of this common-input weighting study.
    if m['objective']['id']!='orbit-weighted-huber-v1': continue
    obs=m['observations']; fit=m['state_roles']['accepted_fit']; initial=m['state_roles']['initial']
    sig=(m['provenance']['input_model']['sha256'],[(o['id'],o['kind'],o['view'],o['target']) for o in obs])
    if signature is None: signature=sig
    assert sig==signature, 'Common input or observation set differs: '+str(p)
    def metrics(state):
        lm=[o for o in obs if o['kind']=='image_landmark']; rims=[o for o in obs if o['kind']=='horizontal_contour_sample']
        def mean(items): return sum(items)/len(items)
        def error(o):
            a=o['measurements'][state]; b=o['target']
            return math.dist(a,b) if isinstance(a,list) else abs(a-b)
        groups=sorted({o['region'] for o in lm}); views=('front','side','commanding')
        by_region={g:mean([error(o) for o in lm if o['region']==g]) for g in groups}
        by_view={v:mean([error(o) for o in lm if o['view']==v]) for v in views}
        by_rim={v:mean([error(o) for o in rims if o['label']==v]) for v in sorted({o['label'] for o in rims})}
        return dict(all_landmarks=mean([error(o) for o in lm]),balanced_region_mean=mean(list(by_region.values())),balanced_rim_mean=mean(list(by_rim.values())),regions=by_region,views=by_view,rims=by_rim)
    start=metrics(initial)
    if baseline is None: baseline=start
    assert baseline==start,'Common baseline measurement differs: '+str(p)
    final=m['states'].get(m['state_roles'].get('final_model'),{})
    rows.append(dict(study=m['name'],policy=m['configuration']['objective_policy'],metrics=metrics(fit),status=m['status'],review_renders=len(final.get('renders',{}))))
print(json.dumps(dict(unit='reference pixels',baseline=baseline,studies=rows),indent=2))
