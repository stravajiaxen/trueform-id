"""Export actual evaluated render-visible Blender geometry, without saving the blend.
Binary: interleaved float32 position, normal, linear material RGB, barycentric edge.
"""
import bpy, sys, json, array, os
from pathlib import Path
from mathutils import Vector

out=Path(sys.argv[sys.argv.index("--")+1])
scene=bpy.context.scene
# Match render subdivision and render visibility in a disposable Blender process.
for obj in scene.objects:
    if obj.type=="MESH":
        for mod in obj.modifiers:
            if mod.type=="SUBSURF": mod.levels=mod.render_levels
            mod.show_viewport=mod.show_render
        if not obj.hide_render:
            obj.hide_set(False)
            obj.hide_viewport=False
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
buf=array.array("f")
lo=[float("inf")]*3; hi=[-float("inf")]*3
components=[]
for item in dg.object_instances:
    obj=item.object
    if obj.type!="MESH" or obj.original.hide_render: continue
    # Ignore objects excluded from render via collection.
    collections=obj.original.users_collection
    if collections and all(c.hide_render for c in collections): continue
    mat=item.matrix_world.copy()
    norm=mat.to_3x3().inverted_safe().transposed()
    mesh=obj.to_mesh()
    if not mesh: continue
    mesh.calc_loop_triangles()
    count=0
    for tri in mesh.loop_triangles:
        poly=mesh.polygons[tri.polygon_index]
        material=mesh.materials[poly.material_index] if poly.material_index<len(mesh.materials) else None
        color=(.55,.58,.62)
        if material:
            color=tuple(material.diffuse_color[:3])
            if material.use_nodes and material.node_tree:
                n=next((n for n in material.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
                if n: color=tuple(n.inputs["Base Color"].default_value[:3])
        for j,idx in enumerate(tri.vertices):
            v=mesh.vertices[idx]
            p=mat@v.co
            n=norm@(mesh.corner_normals[tri.loops[j]].vector if poly.use_smooth else poly.normal)
            n.normalize()
            buf.extend((*p,*n,*color,*[float(k==j) for k in range(3)]))
            for k in range(3):
                lo[k]=min(lo[k],p[k]);hi[k]=max(hi[k],p[k])
        count+=1
    components.append({"name":obj.name,"triangles":count})
    obj.to_mesh_clear()
if not buf: raise RuntimeError("No render-visible mesh geometry")
def flat(m): return [m[r][c] for c in range(4) for r in range(4)]
cameras={}
for o in scene.objects:
    if o.type=="CAMERA":
        w=scene.render.resolution_x;h=scene.render.resolution_y
        cameras[o.name]={"view":flat(o.matrix_world.inverted()),"projection":flat(o.calc_matrix_camera(dg,x=w,y=h,scale_x=scene.render.pixel_aspect_x,scale_y=scene.render.pixel_aspect_y)),"aspect":w/h,"eye":list(o.matrix_world.translation),"type":o.data.type}
out.mkdir(parents=True,exist_ok=True)
with (out/"mesh.tmp").open("wb") as f: buf.tofile(f)
os.replace(out/"mesh.tmp",out/"mesh.bin")
meta={"vertices":len(buf)//12,"bounds":[lo,hi],"components":components,"cameras":cameras,"source":Path(bpy.data.filepath).name}
(out/"meta.tmp").write_text(json.dumps(meta))
os.replace(out/"meta.tmp",out/"mesh.json")
print("Inspector export:",meta["vertices"],"vertices",len(components),"components")
