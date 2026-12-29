from pathlib import Path
import bpy,json,sys,hashlib
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
here=Path(__file__).resolve().parent
root=here.parent
sys.path[:0]=[str(root.parent/'tools'),str(root.parent/'assets')]
from parameters import ShapeKeyBindings
from check_targets import crossings,normals
r1=root/'Body-First Study 02 - Head Proportions'/'Release 1'
source=r1/'Zoth body and head proportions.blend'
old=root/'Head Review 03 - Orthogonal Only'
ref=root/'Head Review 07 - Anatomy Refinement'
def read(path):return json.loads(path.read_text(encoding='utf8'))
def write(name,data):
    (here/name).write_text(json.dumps(data,indent=2,default=lambda x:x.tolist())+'\n',encoding='utf8')
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
scene=bpy.context.scene
head=scene.objects['Body-first MPFB base']
rig=scene.objects['MPFB pose rig']
keys=head.data.shape_keys.key_blocks
sub=head.modifiers['Head review subdivision']
def coords(data):
    v=np.empty((len(data),3),'f')
    data.foreach_get('co',v.ravel())
    return v.astype(float)
def points(obj=head):
    bpy.context.view_layer.update()
    return coords(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices)
def mix(obj):
    k=obj.shape_key_add(name='Reading',from_mix=True)
    v=coords(k.data)
    obj.shape_key_remove(k)
    return v
base=coords(keys[0].data)
def smooth(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)
# Extend into the forward chin while keeping the throat and posterior neck locked.
mask=smooth((base[:,2]-1.495+.091*smooth((-base[:,1]-.054)/.048))/.040)
mask[13380:]=0
def add(name,d):
    assert name not in keys
    key=head.shape_key_add(name=name,from_mix=False)
    key.data.foreach_set('co',np.array(base+d*mask[:,None],'f').ravel())
    key.value=0.
    return key
def cage():
    mesh=head.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    mesh.calc_loop_triangles()
    f=np.array([t.vertices[:] for t in mesh.loop_triangles])
    return f[(base[f,2]>1.37).any(1)]
def geometry(p,q,f):
    return dict(new=len(crossings(q,f)-crossings(p,f)),flips=int(((normals(q,f)*normals(p,f)).sum(1)<0).sum()),protected=float(abs(q[mask[:13380]==0]-p[mask[:13380]==0]).max()))
views=('front','side','commanding')
def save(name):
    head.active_shape_key_index=0
    bpy.ops.wm.save_as_mainfile(filepath=str(here/name),copy=True)

