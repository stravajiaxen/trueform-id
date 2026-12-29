from pathlib import Path
import sys
work=Path(__file__).resolve().parent
import bpy,numpy as np
scene=bpy.context.scene
def mesh(obj):
    bpy.context.view_layer.update()
    m=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    p=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('co',p.ravel())
    m.calc_loop_triangles()
    f=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get('vertices',f.ravel())
    return p,f
obj=scene.objects['Zoth MPFB']
print([(m.name,m.type,m.show_viewport) for m in obj.modifiers])
print([(o.name,o.type) for o in scene.objects if o.type=='CURVES'])
obj.modifiers['Review subdivision'].levels=2
p,f=mesh(obj)
print(len(p),len(f),p[:3])
hair=scene.objects['Zoth | beard'].data
q=np.empty((len(hair.points),3),'f')
hair.attributes['position'].data.foreach_get('vector',q.ravel())
print(len(hair.curves),q.shape,q.min(0),q.max(0))
np.savez(work/'donor.npz',skin=p,faces=f,roots=q[::6])
