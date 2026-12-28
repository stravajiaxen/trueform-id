"""Publish a visual-only collection of completed head-review states to Inspector."""
import json, os, sys
from pathlib import Path

root=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(root))
from inspector.manifest import publish
from experiment import relative_artifact

artifact=root/'Blender'; folder=artifact/'Head Review - Comparison'
states={}; landmarks={}; refs=None; signature=None
for p in sorted(artifact.glob('Head Review [0-9][0-9] */inspector.json')):
    m=json.loads(p.read_text())
    # Only the original weighting family shares this collection's baseline.
    if m['objective']['id']!='orbit-weighted-huber-v1': continue
    roles=m['state_roles']; initial=m['states'][roles['initial']]
    final=m['states'].get(roles.get('final_model'),{})
    if set(final.get('renders',{}))!=set(m['references']): continue
    sig=(m['provenance']['input_model']['sha256'],[(o['id'],o['kind'],o['view'],o['target']) for o in m['observations']])
    if signature is None: signature=sig
    assert signature==sig,'Incompatible comparison inputs'
    def link(path): return relative_artifact(folder,p.parent/path)
    def state(s,label): return dict(label=label,blend=link(s['blend']),renders={v:link(path) for v,path in s['renders'].items()})
    if refs is None:
        refs={v:link(path) for v,path in m['references'].items()}
        states['initial']=state(initial,'Common starting model')
    sid='variant_'+p.parent.name.split(' ')[2]
    states[sid]=state(final,p.parent.name[12:]+(' â€” check failed' if 'failed' in m['status'].lower() else ''))
    for o in m['observations']:
        if o['kind']!='image_landmark': continue
        row=landmarks.setdefault(o['id'],dict(view=o['view'],label=o['label'],target=o['target'],initial=o['measurements'][roles['initial']]))
        row[sid]=o['measurements'][roles['accepted_fit']]
assert len(states)>1,'No completed states'
folder.mkdir(exist_ok=True)
publish(folder,dict(schema_version=1,name='Head Review - Comparison',description='Visual collection of attachment-corrected head variants; inspect individual runs for objective and validation evidence.',
    algorithm='Comparison only â€” objectives differ',status='Visual comparison',references=refs,states=states,default_state=next(k for k in states if k!='initial'),landmark_grid=[501,585],landmarks=list(landmarks.values())),artifact_root=artifact)
print('Published visual comparison with',len(states)-1,'variants')
