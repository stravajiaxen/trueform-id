from pathlib import Path
import bpy,sys
folder=Path(bpy.data.filepath).parent
sys.path.insert(0,str(folder.parent/"Detail Study"))
from controls import controls
slider=controls()["Mouth_corner_wrap"]
print("Range and fit",slider.minimum,slider.maximum,slider.value)
assert slider.maximum==2 and 1<slider.value<2
from mathutils.bvhtree import BVHTree
h=bpy.data.objects['Zoth MPFB']
h.modifiers['Review subdivision'].levels=2
dg=bpy.context.evaluated_depsgraph_get()
def tree(o):
 m=o.evaluated_get(dg).data
 return BVHTree.FromPolygons([o.matrix_world@v.co for v in m.vertices],[p.vertices[:] for p in m.polygons])
skin=tree(h)
for o in bpy.data.collections['Zoth | lower tusks'].objects:
 hits=skin.overlap(tree(o))
 print(o.name,len(hits))
 assert hits
