"""Static intersection triage, not a clearance certificate."""
from pathlib import Path
import bpy,json
from mathutils.bvhtree import BVHTree
D=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(D/'House Trueblood.blend'),load_ui=False,use_scripts=False)
dg=bpy.context.evaluated_depsgraph_get()
def tree(o):
    e=o.evaluated_get(dg)
    m=e.to_mesh()
    t=BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],[tuple(p.vertices) for p in m.polygons])
    e.to_mesh_clear()
    return t
body=tree(bpy.data.objects['Body-first MPFB base'])
data={}
trees={}
for c in bpy.data.collections['02   /   House Trueblood'].children:
    hits=[]
    for o in c.objects:
        t=tree(o)
        if c.name[:2] in ('08','10','14','02','04','07','15','06'):trees[o.name]=(c.name[:2],t)
        if t.overlap(body):hits.append(o.name)
    data[c.name]=dict(anchor=c['suggested anchor'],objects=len(c.objects),body_crossings=hits)
report={'inventory':data,'selected_contacts':{}}
for a,b in [('08','10'),('14','02'),('07','04'),('15','06'),('15','07')]:
    report['selected_contacts'][a+' / '+b]=[(i,j) for i,(k,t) in trees.items() if k==a for j,(l,u) in trees.items() if l==b and t.overlap(u)]
(D/'contacts.json').write_text(json.dumps(report,indent=2))
print(len(data),sum(d['objects'] for d in data.values()),flush=True)
