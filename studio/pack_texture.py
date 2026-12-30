"""Pack the fitted UV atlas in the editable model and retain its base-color material."""
from pathlib import Path
import bpy
from workflow import read,write
from features import set_pigment

folder=Path(bpy.data.filepath).parent
body=bpy.data.objects["Body-first MPFB base"]
material=body.active_material
image=bpy.data.images.load(str(folder/"reference-color.png"),check_existing=True)
image.reload()
image.pack()
texture=next((n for n in material.node_tree.nodes if n.type=="TEX_IMAGE" and n.image==image),None)
if texture is None:
    texture=material.node_tree.nodes.new("ShaderNodeTexImage")
texture.image=image
shader=next(n for n in material.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
material.node_tree.links.new(texture.outputs["Color"],shader.inputs["Base Color"])
material.name="Projected reference color"
for name in ("Eye.R","Eye.L"):
    eye=bpy.data.objects.get(name)
    if eye:
        for mat in eye.data.materials:
            set_pigment(mat,mat.diffuse_color[:3])
if body.data.color_attributes.get("Trueform skin"):
    body.data.color_attributes.remove(body.data.color_attributes["Trueform skin"])
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.shading.color_type="TEXTURE"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"Character.blend"))
report=read(folder/"texture-results.json")
report["packed_bytes"]=image.packed_file.size
write(folder/"texture-results.json",report)
