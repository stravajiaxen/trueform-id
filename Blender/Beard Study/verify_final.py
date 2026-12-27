"""Check the saved preset and compare render-level skin intersections in the edited regions."""
from pathlib import Path
import bpy
import json
import sys
import numpy as np

folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parents[1]/"assets"))
from check_targets import crossings
o=bpy.context.scene.objects["Zoth MPFB"]
keys=o.data.shape_keys.key_blocks
changes={n:v[:2] for n,v in json.loads((folder/"results.json").read_text())["sliders"].items()}
cfg=json.loads((folder/"design.json").read_text())
changes["Zoth tusk support"]=[0.,cfg["socket"]]
changes["Rounded vault"]=[0.,cfg["crown"]]
for name,(old,new) in changes.items():
    assert abs(keys[name].value-new)<1e-5
hair=bpy.context.scene.objects["Zoth | beard"]
assert hair.parent==o and len(hair.data.curves)>0
print("Saved beard strands",len(hair.data.curves))
for suffix in ("L","R"):
    tusk=bpy.context.scene.objects["Mandibular tusk."+suffix]
    assert tusk.parent==o and len(tusk.data.vertices)==528
o.modifiers["Review subdivision"].levels=2


def geometry():
    bpy.context.view_layer.update()
    mesh=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    coords=np.empty(3*len(mesh.vertices),dtype=np.float32)
    mesh.vertices.foreach_get("co",coords)
    mesh.calc_loop_triangles()
    triangles=np.empty(3*len(mesh.loop_triangles),dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices",triangles)
    return coords.reshape(-1,3),triangles.reshape(-1,3)


after,faces=geometry()
for name,(old,new) in changes.items():
    keys[name].value=old
before,old_faces=geometry()
# Restrict to head and upper neck. Reuse the original diagonals for stable triangle IDs.
assert len(old_faces)==len(faces)
selection=old_faces[(before[old_faces,2].max(axis=1)>.56)]
hits=crossings(after,selection)-crossings(before,selection)
print("New subdivided skin crossings",len(hits))
assert not hits
