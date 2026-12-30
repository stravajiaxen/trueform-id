"""Author a data-only refinement pack from an approved MPFB study.
Blender arguments after -- are the pre-refinement body, output directory,
and optional groom anchor archive. Never runs on an uploaded scene.
"""
import bpy, json, sys, re
from pathlib import Path
import numpy as np

args=sys.argv[sys.argv.index("--")+1:]
tags=json.loads(Path(args[3]).read_text(encoding="utf8")) if len(args)>3 else {}
out=Path(args[1])
out.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
body=scene.objects["Body-first MPFB base"]
rig=scene.objects["MPFB pose rig"]
keys=body.data.shape_keys.key_blocks
with bpy.data.libraries.load(str(Path(args[0]).resolve()),link=False) as (_,data):
    data.objects=[body.name]
base=data.objects[0].data.shape_keys.key_blocks
def coords(rows,attr="co",dim=3):
    a=np.empty((len(rows),dim),np.float32)
    rows.foreach_get(attr,a.ravel())
    return a
def mat(m):
    info=dict(rgb=list(m.diffuse_color))
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.type=="BSDF_PRINCIPLED":
                info["color"]=list(n.inputs["Base Color"].default_value)
                info["roughness"]=n.inputs["Roughness"].default_value
                info["specular"]=n.inputs["Specular IOR Level"].default_value
            if n.type=="VALTORGB":
                info["ramp"]=[[e.position,list(e.color)] for e in n.color_ramp.elements]
    return info
def mount(o):
    return dict(name=o.name,bone=o.parent_bone,location=list(o.location),
        scale=list(o.scale),rotation=list(o.rotation_euler),inverse=np.array(o.matrix_parent_inverse).tolist(),
        materials=[mat(m) for m in o.data.materials])
recipe=dict(version=1,vertices=len(body.data.vertices),layers=[],attachments=[],cameras=[],lights=[],
            skin=mat(body.active_material),base={k.name:k.value for k in base})
basis=coords(keys[0].data)
assert np.array_equal(basis,coords(base[0].data))
for k in base:
    assert k.name in keys and abs(keys[k.name].value-k.value)<1e-5,k.name
with (out/"morphs.bin").open("wb") as stream:
    for key in keys:
        if key.name in base:continue
        assert key.relative_key==keys[0] and not key.vertex_group
        xyz=coords(key.data)
        idx=np.flatnonzero(np.any(xyz!=basis,axis=1))
        feature=None
        if re.search(r'(^|[-_ ])ears?([-_ ]|$)',key.name,re.I):feature="ears"
        if re.search(r'tusk',key.name,re.I):feature="tusks"
        feature=tags.get("controls",{}).get(key.name,feature)
        recipe["layers"].append(dict(name=key.name,count=len(idx),value=key.value,feature=feature,
            lo=key.slider_min,hi=key.slider_max,mute=key.mute))
        idx.astype("<u4").tofile(stream)
        (xyz[idx]-basis[idx]).astype("<f4").tofile(stream)
for o in scene.objects:
    if o==body:continue
    if o.type=="MESH" and o.parent==rig and o.parent_type=="BONE":
        mesh=o.data
        item=mount(o)
        default="tusks" if "tusk" in o.name.lower() else None
        item.update(feature=tags.get("attachments",{}).get(o.name,default),vertices=coords(mesh.vertices).tolist(),
            faces=[list(p.vertices) for p in mesh.polygons],slots=[p.material_index for p in mesh.polygons],
            sub=next((m.levels for m in o.modifiers if m.type=="SUBSURF"),0))
        for a in mesh.color_attributes:
            if a.domain=="POINT":item["color"]=coords(a.data,"color",4).tolist()
        recipe["attachments"].append(item)
    if o.type=="CURVES" and o.get("recipe"):
        if len(args)<3 or not args[2]:
            raise ValueError("Provide the original groom population and exclusion mask")
        item=mount(o)
        item["style"]=json.loads(o["recipe"])["style"]
        anchors=np.load(args[2])
        roots,norm=anchors["roots"],anchors["norm"]
        keep=anchors["keep"]
        assert keep.sum()==len(o.data.curves)
        item["excluded"]=np.flatnonzero(~keep).tolist()
        item["chin"]=anchors["chin"].tolist()
        np.column_stack([roots,norm]).astype("<f8").tofile(out/"groom.bin")
        recipe["groom"]=item
    if o.type=="CAMERA" and o.name.startswith("Head close-up"):
        recipe["cameras"].append(dict(name=o.name,matrix=np.array(o.matrix_world).tolist(),scale=o.data.ortho_scale))
    if o.type=="LIGHT" and o.data.type=="AREA":
        recipe["lights"].append(dict(name=o.name,matrix=np.array(o.matrix_world).tolist(),energy=o.data.energy,size=o.data.size))
image=next(n.image for n in body.active_material.node_tree.nodes if n.type=="TEX_IMAGE")
(out/"albedo.png").write_bytes(image.packed_file.data)
(out/"recipe.json").write_text(json.dumps(recipe,ensure_ascii=False,separators=(",",":")),encoding="utf8")
print("Exported",len(recipe["layers"]),len(recipe["attachments"]),recipe.get("groom",{}).get("chin"))

