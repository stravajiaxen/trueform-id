"""Apply a portable layer recipe to a *newly fitted* MPFB body in Blender."""
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix
from workflow import read, write
from beard_fit import grow

folder=Path(bpy.data.filepath).parent
doc=read(folder/"character.json")
features=doc["features"]
recipe=read(folder/"recipe.json")
scene=bpy.context.scene
body=scene.objects["Body-first MPFB base"]
rig=scene.objects["MPFB pose rig"]
keys=body.data.shape_keys.key_blocks
if len(body.data.vertices)!=recipe["vertices"] or set(keys.keys())!=set(recipe["base"]):
    raise ValueError("Recipe requires the corresponding MPFB body and all regional fits")
drift=max(abs(keys[k].value-v) for k,v in recipe["base"].items())
if drift>1e-4:
    raise ValueError("Fitted body differs from the refinement baseline. Review the observations.")

def material(spec,label):
    mat=bpy.data.materials.new(label)
    mat.diffuse_color=spec["rgb"]
    mat.use_nodes=True
    tree=mat.node_tree
    shader=next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value=spec.get("color",spec["rgb"])
    shader.inputs["Roughness"].default_value=spec.get("roughness",.5)
    shader.inputs["Specular IOR Level"].default_value=spec.get("specular",.5)
    if "ramp" in spec:
        node=tree.nodes.new("ShaderNodeValToRGB")
        stops=node.color_ramp.elements
        for i,(pos,col) in enumerate(spec["ramp"]):
            stop=stops[i] if i<2 else stops.new(pos)
            stop.position=pos
            stop.color=col
        hair=tree.nodes.new("ShaderNodeHairInfo")
        tree.links.new(hair.outputs["Intercept"],node.inputs[0])
        tree.links.new(node.outputs[0],shader.inputs["Base Color"])
    return mat

def mount(data,spec):
    obj=bpy.data.objects.new(spec["name"],data)
    scene.collection.objects.link(obj)
    obj.parent=rig
    obj.parent_type="BONE"
    obj.parent_bone=rig.data.bones[spec["bone"]].name
    obj.matrix_parent_inverse=Matrix(spec["inverse"])
    obj.location=spec["location"]
    obj.rotation_euler=spec["rotation"]
    obj.scale=spec["scale"]
    for m in spec["materials"]:
        data.materials.append(material(m,obj.name))
    return obj

def subdivide(obj,levels):
    if levels:
        mod=obj.modifiers.new("Surface","SUBSURF")
        mod.levels=mod.render_levels=min(2,levels)

def enabled(row):
    return row["feature"] is None or features[row["feature"]]

basis=np.empty((len(keys[0].data),3),dtype=np.float32)
keys[0].data.foreach_get("co",basis.ravel())
applied={}
with (folder/"morphs.bin").open("rb") as src:
    for layer in recipe["layers"]:
        count=layer["count"]
        if not 0<=count<=len(basis):
            raise ValueError("Invalid morph count")
        indices=np.fromfile(src,dtype="<u4",count=count)
        delta=np.fromfile(src,dtype="<f4",count=count*3).reshape(count,3)
        if not np.isfinite(delta).all() or (indices>=len(basis)).any():
            raise ValueError("Invalid morph data")
        if not enabled(layer):
            continue
        key=body.shape_key_add(name=layer["name"],from_mix=False)
        coords=basis.copy()
        coords[indices]+=delta
        key.data.foreach_set("co",coords.ravel())
        key.slider_min=layer["lo"]
        key.slider_max=layer["hi"]
        key.value=layer["value"]
        key.mute=layer["mute"]
        if key.value:
            applied[key.name]=key.value
    if src.read(1):
        raise ValueError("Unexpected morph data")
subdivide(body,2)
body.active_shape_key_index=0
for poly in body.data.polygons:
    poly.use_smooth=True
objects=[]
for spec in recipe["attachments"]:
    if not enabled(spec):
        continue
    mesh=bpy.data.meshes.new(spec["name"])
    vertices=spec["vertices"]
    if any(len(face)<3 or any(type(i)!=int or not 0<=i<len(vertices) for i in face) for face in spec["faces"]):
        raise ValueError("Invalid attachment face")
    mesh.from_pydata(vertices,[],spec["faces"])
    if mesh.validate():
        raise ValueError("Invalid attachment topology")
    obj=mount(mesh,spec)
    for face,slot in zip(mesh.polygons,spec["slots"]):
        face.material_index=slot
        face.use_smooth=True
    if "color" in spec:
        colors=mesh.color_attributes.new(name="Tint",type="FLOAT_COLOR",domain="POINT")
        colors.data.foreach_set("color",np.asarray(spec["color"],dtype="f").ravel())
        tree=mesh.materials[0].node_tree
        node=tree.nodes.new("ShaderNodeVertexColor")
        node.layer_name=colors.name
        tree.links.new(node.outputs[0],tree.nodes.get("Principled BSDF").inputs[0])
    subdivide(obj,spec["sub"])
    objects.append(obj.name)
print("Attachments",objects,flush=True)
strands=0
if features["beard"]:
    spec=recipe["groom"]
    anchors=np.fromfile(folder/"groom.bin","<f8").reshape(-1,6)
    if not 0<len(anchors)<=300000 or not np.isfinite(anchors).all():
        raise ValueError("Invalid groom anchors")
    paths,radii=grow(anchors[:,:3],anchors[:,3:],np.asarray(spec["chin"]),spec["style"])
    if spec.get("excluded"):
        keep=np.ones(len(paths),dtype=bool)
        keep[spec["excluded"]]=False
        paths,radii=paths[keep],radii[keep]
    hair=bpy.data.hair_curves.new("Groom")
    strands=len(paths)
    hair.add_curves([6]*strands)
    hair.attributes["position"].data.foreach_set("vector",paths.astype("f").ravel())
    hair.attributes.new("radius","FLOAT","POINT").data.foreach_set("value",radii.astype("f").ravel())
    mount(hair,spec)

skin=material(recipe["skin"],"Fitted skin")
tree=skin.node_tree
tex=tree.nodes.new("ShaderNodeTexImage")
tex.image=bpy.data.images.load(str(folder/"albedo.png"))
tex.image.pack()
tree.links.new(tex.outputs[0],tree.nodes.get("Principled BSDF").inputs[0])
body.data.materials.clear()
body.data.materials.append(skin)
for kind in ("cameras","lights"):
    for row in recipe[kind]:
        if kind=="cameras":
            data=bpy.data.cameras.new(row["name"])
            data.type="ORTHO"
            data.ortho_scale=row["scale"]
            data.clip_start=.005
        else:
            data=bpy.data.lights.new(row["name"],"AREA")
            data.energy=row["energy"]
            data.size=row["size"]
        obj=bpy.data.objects.new(row["name"],data)
        scene.collection.objects.link(obj)
        obj.matrix_world=Matrix(row["matrix"])
scene.camera=scene.objects["Front · camera 2"]
scene.world=bpy.data.worlds.new("Studio")
scene.world.color=(.16,.17,.19)
scene.render.engine="CYCLES"
scene.view_settings.view_transform="AgX"
scene.view_settings.look="AgX - Medium High Contrast"
bpy.context.view_layer.update()
write(folder/"refinement-results.json",dict(method="Editable refinement replay",features=features,
      controls=applied,attachments=objects,strands=strands,base_max_error=drift,texture="Packed input atlas"))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"Character.blend"))
