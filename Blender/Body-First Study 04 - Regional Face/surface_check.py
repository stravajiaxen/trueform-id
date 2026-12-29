from pathlib import Path
import sys,json
folder=Path(__file__).resolve().parent
cfg=json.loads((folder/'settings.json').read_text())
sys.path.insert(0,str(folder.parent/cfg['source']))
from transfer_common import *
"""Check the saved fit against the profile trial at review subdivision."""
dest=Path(bpy.data.filepath).parent
report={}
for level in [1,2]:
    sub.levels=level
    for mode in ['POSE','REST']:
        rig.data.pose_position=mode
        for key in keys:
            if key.name.startswith('Regional · '):
                key.value=next(row['value'] for row in read(dest/'trace.json') if key.name.endswith(row['label']))
        final=points()
        mesh=head.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        mesh.calc_loop_triangles()
        tri=np.empty((len(mesh.loop_triangles),3),np.int32)
        mesh.loop_triangles.foreach_get('vertices',tri.ravel())
        for key in keys:
            if key.name.startswith('Regional · '):key.value=0
        initial=points()
        changed=abs(initial-final).max(axis=1)>1e-7
        # Check the whole head and adjacent neck, using identical triangles.
        faces=tri[(initial[tri,2]>min(initial[changed,2].min(),1.4)-.02).any(axis=1)]
        a=crossings(initial,faces)
        b=crossings(final,faces)
        result=dict(before=len(a),after=len(b),new=len(b-a),reversed=int(((normals(initial,faces)*normals(final,faces)).sum(1)<0).sum()),triangles=len(faces))
        report[mode+str(level)]=result
        print(level,mode,result,flush=True)
(dest/'surface.json').write_text(json.dumps(report,indent=2))

