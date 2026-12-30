"""Export actual evaluated render-visible Blender geometry, without saving the blend.
Binary: interleaved float32 position, normal, linear material RGB, barycentric edge.
"""
import bpy, sys, json, array, os
import numpy as np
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
texture_ranges=[]
def preview_curves(obj, matrix):
    """Thin dense grooms and draw tapered, two-sided ribbons for orbit review."""
    hair=obj.data
    if not len(hair.curves) or 'radius' not in hair.attributes:
        return
    offsets=np.empty(len(hair.curves)+1,'i')
    hair.curve_offset_data.foreach_get('value',offsets)
    pos=np.empty((len(hair.points),3),'f')
    radii=np.empty(len(pos),'f')
    hair.attributes['position'].data.foreach_get('vector',pos.ravel())
    hair.attributes['radius'].data.foreach_get('value',radii)
    rng=np.random.default_rng(7)
    stride=max(1,int(np.ceil(len(hair.curves)/25000)))
    chosen=np.arange(0,len(hair.curves),stride)
    rgb=hair.materials[0].diffuse_color[:3] if len(hair.materials) and hair.materials[0] else (.08,)*3
    transform=np.array(matrix)
    count=0
    for batch in np.array_split(chosen,1+len(chosen)//2000):
        sizes=np.maximum(offsets[batch+1]-offsets[batch]-1,0)
        if not sizes.sum():continue
        i=np.repeat(offsets[batch]+sizes-sizes.cumsum(),sizes)+np.arange(sizes.sum())
        direction=pos[i+1]-pos[i]
        across=np.cross(direction,np.repeat(rng.normal(size=(len(batch),3)),sizes,axis=0))
        across/=np.maximum(np.linalg.norm(across,axis=1,keepdims=True),1e-12)
        a,b=pos[i],pos[i+1]
        ra,rb=[across*radii[j,None]*min(3,stride) for j in (i,i+1)]
        tri=np.stack([a-ra,a+ra,b+rb,a-ra,b+rb,b-rb],axis=1).reshape(-1,3,3)
        tri=tri@transform[:3,:3].T+transform[:3,3]
        normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-12)
        data=np.empty((len(tri),3,12),'f')
        data[:,:,:3]=tri
        data[:,:,3:6]=normal[:,None,:]
        data[:,:,6:9]=rgb
        data[:,:,9:]=np.eye(3)
        buf.frombytes(data.tobytes())
        for k in range(3):
            lo[k]=min(lo[k],float(tri[:,:,k].min()))
            hi[k]=max(hi[k],float(tri[:,:,k].max()))
        count+=len(tri)
    components.append(dict(name=obj.name+" (curve preview)",triangles=count))

for item in dg.object_instances:
    obj=item.object
    if obj.type not in ("MESH","CURVES") or obj.original.hide_render: continue
    # Ignore objects excluded from render via collection.
    collections=obj.original.users_collection
    if collections and all(c.hide_render for c in collections): continue
    mat=item.matrix_world.copy()
    if obj.type=="CURVES":
        preview_curves(obj,mat)
        continue
    norm=mat.to_3x3().inverted_safe().transposed()
    mesh=obj.to_mesh()
    if not mesh: continue
    mesh.calc_loop_triangles()
    skin_colors=mesh.color_attributes.get("Trueform skin")
    atlas=None
    if "--sample-atlas" in sys.argv and mesh.uv_layers.active and obj.active_material:
        tree=obj.active_material.node_tree
        images=[n.image for n in tree.nodes if n.type=="TEX_IMAGE" and n.image] if tree else []
        if len(images)==1 and images[0].channels==4:
            tex=images[0]
            w,h=tex.size
            pixels=np.empty(w*h*4,dtype="f")
            tex.pixels.foreach_get(pixels)
            uv=np.empty(len(mesh.loops)*2,dtype="f")
            mesh.uv_layers.active.data.foreach_get("uv",uv)
            xy=(uv.reshape(-1,2)*[w,h]).astype(int).clip([0,0],[w-1,h-1])
            atlas=pixels.reshape(h,w,4)[xy[:,1],xy[:,0],:3]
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
            if skin_colors and skin_colors.domain=="POINT":
                color=skin_colors.data[idx].color[:3]
            elif atlas is not None:
                color=atlas[tri.loops[j]]
            p=mat@v.co
            n=norm@(mesh.corner_normals[tri.loops[j]].vector if poly.use_smooth else poly.normal)
            n.normalize()
            buf.extend((*p,*n,*color,*[float(k==j) for k in range(3)]))
            for k in range(3):
                lo[k]=min(lo[k],p[k]);hi[k]=max(hi[k],p[k])
        count+=1
    if atlas is not None and obj.active_material.name=="Projected reference color" and (out/"reference-color.png").is_file():
        loop_ids=np.empty((len(mesh.loop_triangles),3),np.int32)
        mesh.loop_triangles.foreach_get("loops",loop_ids.ravel())
        texture_ranges.append((len(buf)//12-count*3,uv.reshape(-1,2)[loop_ids.ravel()]))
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
if texture_ranges:
    texcoords=np.full((meta["vertices"],2),-1,"<f4")
    for start,coords in texture_ranges:
        texcoords[start:start+len(coords)]=coords
    texcoords.tofile(out/"mesh.uv")
    meta["texture"]="reference-color.png"
(out/"meta.tmp").write_text(json.dumps(meta))
os.replace(out/"meta.tmp",out/"mesh.json")
print("Inspector export:",meta["vertices"],"vertices",len(components),"components")
