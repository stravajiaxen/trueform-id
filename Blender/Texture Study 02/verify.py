import bpy,numpy as np,hashlib,json
from pathlib import Path
d=Path(__file__).resolve().parent
src=d.parent/'Texture Study 01'/'Zoth - Projected.blend'
import sys
d=d/sys.argv[-1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def snapshot():
    s=bpy.context.scene
    o=s.objects['Body-first MPFB base']
    o.modifiers[-1].levels=2
    o.modifiers[-1].show_viewport=True
    result={}
    for mode in ['POSE','REST']:
        s.objects['MPFB pose rig'].data.pose_position=mode
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        for obj in s.objects:
            if obj.type=='LIGHT':continue
            name=mode+' '+obj.name
            result[name]=np.array(obj.matrix_world)
            if obj.type=='MESH':
                mesh=obj.evaluated_get(dg).data
                a=np.empty(len(mesh.vertices)*3,'f')
                mesh.vertices.foreach_get('co',a)
                result[name+' surface']=a
            if obj.type=='CAMERA':
                result[name+' lens']=np.array([obj.data.ortho_scale,obj.data.shift_x,obj.data.shift_y])
            if obj.type=='CURVES':
                a=np.empty(len(obj.data.points)*3,'f')
                obj.data.points.foreach_get('position',a)
                result[name+' hair']=a
    return result
before=snapshot()
bpy.ops.wm.open_mainfile(filepath=str(d/'Zoth - Olive.blend'))
im=bpy.data.images['Zoth Skin.png']
assert im.packed_file.data==(d/'Zoth Skin.png').read_bytes()
after=snapshot()
assert before.keys()==after.keys()
errors={k:float(np.max(abs(before[k]-after[k]))) for k in before}
assert max(errors.values())==0,errors
(d/'checks.json').write_text(json.dumps(dict(parent_sha256=sha(src),texture_sha256=sha(d/'Zoth Skin.png'),packed=True,max_errors=errors),indent=2))

