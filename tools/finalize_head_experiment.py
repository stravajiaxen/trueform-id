"""Seat teeth and rebuild beard on an accepted experiment skin, saving a new model.

The historical input and accepted skin blend are never written. Validation is
reported rather than conflating an attachment-corrected model with printability.
"""
import json, runpy, sys, time
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root));sys.path.insert(0,str(root/'assets'));sys.path.insert(0,str(root/'tools'))
from inspector.manifest import publish
from experiment import fingerprint,relative_artifact
from check_targets import crossings

folder=Path(sys.argv[-1]).resolve(); folder.relative_to(root/'Blender')
m=json.loads((folder/'inspector.json').read_text())
fit=m['state_roles']['accepted_fit']; state=m['states'][fit]
assert Path(bpy.data.filepath).resolve()==(folder/state['blend']).resolve()
dest=folder/'Zoth review head.blend'
assert not dest.exists()
start_time=time.monotonic()
head=bpy.data.objects['Zoth MPFB']; keys=head.data.shape_keys.key_blocks
changes=json.loads((folder/'results.json').read_text())['sliders']
teeth=list(bpy.data.collections['Zoth | lower tusks'].objects)
assert len(teeth)==2
shifts={}
for tooth in teeth:
    assert tooth.parent==head
    ids=(500,501) if tooth.location.x<0 else (7249,7250)
    delta=Vector((0,0,0))
    for name,(old,new) in changes.items():
        key=keys[name]; assert abs(key.value-new)<1e-5
        for i in ids: delta+=(key.data[i].co-key.relative_key.data[i].co)*((new-old)/len(ids))
    tooth.location+=delta; shifts[tooth.name]=list(delta)
source=folder.parent/'Beard Study'
beard=bpy.data.objects['Zoth | beard']; assert beard.parent==head
bpy.data.objects.remove(beard,do_unlink=True)
runpy.run_path(str(source/'beard.py'),init_globals=dict(head=head,settings=json.loads((source/'design.json').read_text())))
sub=head.modifiers['Review subdivision']; level=sub.levels; sub.levels=sub.render_levels
def geometry():
    bpy.context.view_layer.update(); mesh=head.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    p=np.empty(len(mesh.vertices)*3,dtype=np.float32); mesh.vertices.foreach_get('co',p)
    mesh.calc_loop_triangles(); f=np.empty(len(mesh.loop_triangles)*3,dtype=np.int32); mesh.loop_triangles.foreach_get('vertices',f)
    return p.reshape(-1,3),f.reshape(-1,3)
after,faces=geometry()
for name,(old,new) in changes.items(): keys[name].value=old
before,old_faces=geometry()
assert len(faces)==len(old_faces)
selection=old_faces[before[old_faces,2].max(axis=1)>.56]
hits=len(crossings(after,selection)-crossings(before,selection))
for name,(old,new) in changes.items(): keys[name].value=new
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
def tree(o):
    mesh=o.evaluated_get(dg).data
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in mesh.vertices],[p.vertices[:] for p in mesh.polygons])
skin=tree(head); contacts={tooth.name:len(skin.overlap(tree(tooth))) for tooth in teeth}
sub.levels=level; bpy.context.view_layer.update()
checks=[dict(id='new_subdivided_skin_crossings',status='failed' if hits else 'passed',count=hits,scope='head and upper neck relative to input')]
checks.extend(dict(id='tusk_contact:'+name,status='passed' if count else 'failed',count=count) for name,count in contacts.items())
passed=all(c['status']=='passed' for c in checks)
bpy.context.scene['Study']=folder.name
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
sid='review_model'
m['states'][sid]=dict(label='Attachment-corrected review model' if passed else 'Review model — geometry check failed',parameters=state['parameters'],blend=dest.name,
    skin_measurement_state=fit,finalization=dict(tusk_shifts=shifts,beard_rebuilt=True,checks=checks))
m['state_roles']['final_model']=sid;m['default_state']=sid
for o in m['observations']:
    if fit in o['measurements']: o['measurements'][sid]=o['measurements'][fit]
m['status']='Review model; checks passed' if passed else 'Review model; geometry check failed'
m['summary']['New subdivided skin crossings']=hits
m['summary']['Tusk contact checks']='Passed' if all(contacts.values()) else 'Failed'
m['notes'].append('Review model reseats the tusks and regenerates the beard using the existing recipes. Skin metrics are shared with the accepted skin state; attachment appearance is not scored. Printability is not certified.')
m['provenance']['finalization_inputs']=[dict(path=relative_artifact(folder,p),**fingerprint(p)) for p in (Path(__file__),source/'beard.py',source/'design.json')]
journal=folder/m['history_file']; lines=journal.read_text().splitlines(); last=json.loads(lines[-1]); elapsed=last['elapsed_s']+time.monotonic()-start_time
with journal.open('a',encoding='utf-8') as f:
    f.write(json.dumps(dict(event_id=last['event_id']+1,kind='validation',phase='finalization',evaluation=state['evaluation'],elapsed_s=elapsed,feasible=passed,checks=checks))+'\n')
publish(folder,m,artifact_root=root/'Blender')
print('Final review checks',hits,contacts,flush=True)
