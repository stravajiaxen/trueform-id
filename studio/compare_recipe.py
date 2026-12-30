"""Offline regression check. Never used by the studio fitting process.
Open the trusted control scene and pass -- <candidate.blend> <report.json>.
"""
from pathlib import Path
import bpy,sys,json
import numpy as np
from hashlib import sha256

def snapshot():
    scene=bpy.context.scene
    rig=scene.objects["MPFB pose rig"]
    body=scene.objects["Body-first MPFB base"]
    image=next(n.image for n in body.active_material.node_tree.nodes if n.type=="TEX_IMAGE")
    pixels=np.empty(len(image.pixels),np.float32)
    image.pixels.foreach_get(pixels)
    values={"atlas":sha256(pixels.tobytes()).hexdigest()}
    arrays={"controls":np.array([k.value for k in body.data.shape_keys.key_blocks])}
    values["bindings"]=[k.name for k in body.data.shape_keys.key_blocks]
    arrays["rest rig"]=np.asarray([np.array(b.matrix_local) for b in rig.data.bones])
    for obj in scene.objects:
        if obj.type=="CURVES":
            hair=obj.data
            for name,attr,n in [("position","vector",3),("radius","value",1)]:
                a=np.empty(n*len(hair.points),np.float32)
                hair.attributes[name].data.foreach_get(attr,a)
                arrays[obj.name+" "+name]=a
            values["strands"]=len(hair.curves)
        if obj.type=="CAMERA":
            arrays[obj.name]=np.array(obj.matrix_world)
            arrays[obj.name+" scale"]=np.array([obj.data.ortho_scale])
    for pose in ("REST","POSE"):
        rig.data.pose_position=pose
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        arrays[pose+" rig"]=np.asarray([np.array(b.matrix) for b in rig.pose.bones])
        for o in scene.objects:
            if o.type=="CURVES":
                arrays[pose+" "+o.name+" transform"]=np.array(o.matrix_world)
            if o.type!="MESH":continue
            ev=o.evaluated_get(dg)
            coords=np.empty(len(ev.data.vertices)*3,np.float32)
            ev.data.vertices.foreach_get("co",coords)
            m=np.asarray(ev.matrix_world)
            arrays[pose+" "+o.name]=coords.reshape(-1,3)@m[:3,:3].T+m[:3,3]
    values["bindings"]=sha256(json.dumps(values["bindings"]).encode()).hexdigest()
    return values,arrays

candidate,report=sys.argv[-2:]
info,expected=snapshot()
bpy.ops.wm.open_mainfile(filepath=str(Path(candidate).resolve()),use_scripts=False)
actual,arrays=snapshot()
assert set(arrays)==set(expected),set(arrays)^set(expected)
errors={k:float(np.max(np.abs(a-arrays[k]))) for k,a in expected.items()}
output=dict(max_errors=errors,reference=info,replay=actual)
Path(report).write_text(json.dumps(output,indent=2))
print(output)
assert actual==info and max(errors.values())<1e-5
