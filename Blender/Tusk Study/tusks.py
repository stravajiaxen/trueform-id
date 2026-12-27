"""Build separate mirrored tusks in the fitted head's local coordinate frame."""
from pathlib import Path
import bpy,json,sys,math
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

folder=globals().get("study_folder",Path(__file__).resolve().parent)
s=bpy.context.scene
head=s.objects["Zoth MPFB"]
settings=globals().get("design") or json.loads((folder/"tusks.json").read_text())
rings=settings["rings"]
# An additive, reversible lip pad on the fitted skin, strongest under each root.
temp=head.shape_key_add(name="Measure",from_mix=True)
xyz=np.array([tuple(v.co) for v in temp.data])
head.shape_key_remove(temp)
pad=head.shape_key_add(name="Zoth tusk support",from_mix=False)
for i,(x,y,z) in enumerate(xyz[:13380]):
    if -y<.075 or z<.635 or z>.72:
        continue
    def fade(t):
        t=max(0,min(1,t))
        return t*t*(3-2*t)
    w=math.exp(-.5*(((abs(x)-settings.get("socket_x",.047))/.012)**2+((z-settings.get("socket_z",.682))/.0105)**2))
    w*=fade((-y-.075)/.040)*fade((abs(x)-.019)/.014)*fade((.704-z)/.013)
    pad.data[i].co+=Vector((math.copysign(.0028,x),-.026,.001))*w
pad.value=settings["socket"]
head.active_shape_key_index=0
bpy.context.view_layer.update()
collection=bpy.data.collections.new("Zoth | lower tusks")
s.collection.children.link(collection)
ivory=bpy.data.materials.new("Ivory | warm roots")
ivory.use_nodes=True
ivory.diffuse_color=(.83,.65,.39,1)
nodes=ivory.node_tree.nodes
bsdf=nodes.get("Principled BSDF")
bsdf.inputs["Roughness"].default_value=.34
attr=nodes.new("ShaderNodeVertexColor")
attr.layer_name="Enamel"
attr.location=(-450,300)
ivory.node_tree.links.new(attr.outputs["Color"],bsdf.inputs["Base Color"])
tips={}
segments=48
for side,suffix in [(-1,"R"),(1,"L")]:
    origin=Vector((side*rings[0][0],-rings[0][1],rings[0][2]))
    verts,faces,colors=[],[],[]
    for i,(x,d,h,w,r) in enumerate(rings):
        a=math.radians(settings.get("tilt",[61,53,41,26,12,3,0,-3,-6,-9,-9])[i])
        for j in range(segments):
            u=j*math.tau/segments
            groove=.005*math.cos(9*u+.1*i)+.002*math.sin(14*u)
            lateral=w*math.cos(u)*(1+groove)
            depth=r*math.sin(u)*(1+groove)
            verts.append(Vector((side*x+lateral,-d+depth*math.cos(a),h+depth*math.sin(a)))-origin)
            f=[0,.06,.22,.43,.57,.71,.82,.9,.96,.99,1][i]
            colors.append(tuple((lo+(hi-lo)*f)*(1+groove*4) for lo,hi in
                                zip((.44,.212,.085),(.96,.826,.61)))+(1.,))
            if i:
                k=i*segments+j
                n=i*segments+(j+1)%segments
                faces.append((k-segments,n-segments,n,k))
    faces.extend([tuple(reversed(range(segments))),tuple(range(len(verts)-segments,len(verts)))])
    name="Mandibular tusk."+suffix
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    assert not mesh.validate()
    enamel=mesh.color_attributes.new(name="Enamel",type="FLOAT_COLOR",domain="POINT")
    enamel.data.foreach_set("color",np.array(colors,dtype=np.float32).ravel())
    for poly in mesh.polygons:
        poly.use_smooth=True
    mesh.materials.append(ivory)
    obj=bpy.data.objects.new(name,mesh)
    collection.objects.link(obj)
    obj.parent=head
    obj.location=origin
    mod=obj.modifiers.new("Enamel smoothing","SUBSURF")
    mod.levels=2
    mod.render_levels=2
    tip=Vector((side*rings[-1][0],-rings[-1][1],rings[-1][2]))
    tips[suffix]={}
    for v in ("commanding","front","side"):
        uv=world_to_camera_view(s,s.objects[v],head.matrix_world@tip)
        tips[suffix][v]=[round(uv.x*501,2),round((1-uv.y)*585,2)]
print("Tips",tips,flush=True)
sys.path.insert(0,str(folder.parents[1]/"assets"))
from check_targets import crossings,normals
def mix():
    key=head.shape_key_add(name="Check",from_mix=True)
    a=np.array([tuple(v.co) for v in key.data])
    head.shape_key_remove(key)
    return a
new=mix()
pad.value=0
old=mix()
pad.value=settings["socket"]
head.data.calc_loop_triangles()
tri=np.array([t.vertices[:] for t in head.data.loop_triangles if max(t.vertices)<13380])
assert not crossings(new,tri)-crossings(old,tri)
assert not ((normals(new,tri)*normals(old,tri)).sum(axis=1)<0).any()
for tooth in collection.objects:
    tooth.data.calc_loop_triangles()
    assert not crossings(np.array([tuple(v.co) for v in tooth.data.vertices]),np.array([t.vertices[:] for t in tooth.data.loop_triangles]))

if not globals().get("design"):
    s.camera=s.objects["commanding"]
    draft="draft" in sys.argv
    if draft:
        s.render.resolution_percentage=100
        s.cycles.samples=5
    else:
        s["Study"]="Tusk Study"
        s.render.filepath="//tusks-commanding.png"
        (folder/"tips.json").write_text(json.dumps(tips,indent=2)+"\n")
        bpy.ops.wm.save_as_mainfile(filepath=str(folder/"Zoth with tusks.blend"))
    s.render.use_persistent_data=True
    for v in ["commanding","front","side"]:
        s.camera=s.objects[v]
        s.render.filepath=str(folder/(("draft-" if draft else "tusks-")+v+".png"))
        bpy.ops.render.render(write_still=True)
