"""Starter MPFB features for new characters without fitted attachment assets."""
import bpy
import numpy as np
from mathutils import Matrix
from attachment_fit import sphere_seat
from beard_fit import grow, surface

def bind(obj,rig,body,bone):
    joint=rig.data.bones[bone]
    obj.parent=rig
    obj.parent_type="BONE"
    obj.parent_bone=bone
    obj.matrix_parent_inverse=(joint.matrix_local @ Matrix.Translation((0,joint.length,0))).inverted() @ rig.matrix_world.inverted() @ body.matrix_world

def set_pigment(mat,rgb):
    mat.diffuse_color=tuple(rgb)+(1.,)
    mat.use_nodes=True
    shader=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value=mat.diffuse_color

def pigment(obj,name,rgb):
    mat=bpy.data.materials.new(name)
    set_pigment(mat,rgb)
    obj.data.materials.append(mat)
    return mat

def add_tusk(root,tip,side,rig,body):
    verts=[]
    faces=[]
    sides=20
    for t in np.linspace(0,1,12):
        center=root+t*(tip-root)
        center[1]-=.005*np.sin(t*np.pi)
        radius=(1-t**1.8)*np.linalg.norm(tip-root)*.18+.0003
        for theta in np.linspace(0,2*np.pi,sides,endpoint=False):
            a=len(verts)
            verts.append(center+[radius*np.cos(theta),radius*np.sin(theta),0])
            if a>=sides:
                b=a+1 if (a+1)%sides else a+1-sides
                faces.append([a-sides,b-sides,b,a])
    faces.extend([list(reversed(range(sides))),list(range(len(verts)-sides,len(verts)))])
    mesh=bpy.data.meshes.new("Tusk")
    mesh.from_pydata(verts,[],faces)
    obj=bpy.data.objects.new("Tusk."+side,mesh)
    bpy.context.scene.collection.objects.link(obj)
    for poly in mesh.polygons:
        poly.use_smooth=True
    pigment(obj,"Ivory",(.84,.67,.42))
    bind(obj,rig,body,"jaw")

def attachments(body,rig,doc,folder):
    flags=doc.get("features",{})
    marks=doc["marks"]
    front,side=marks["head-front"],marks["head-right"]
    rig.data.pose_position="REST"
    rigmod=next(m for m in body.modifiers if m.type=="MASK")
    rigmod.show_viewport=False
    bpy.context.view_layer.update()
    mesh=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    cage=np.array([v.co[:] for v in mesh.vertices])
    rigmod.show_viewport=True
    bpy.context.view_layer.update()
    mesh=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    points=np.array([v.co[:] for v in mesh.vertices])
    mesh.calc_loop_triangles()
    triangles=np.array([t.vertices[:] for t in mesh.loop_triangles])
    if flags.get("tusks") or flags.get("beard"):
        scale=abs(points[18,0]-points[6802,0])/max(1,abs(front["outer eye · image left"][0]-front["outer eye · image right"][0]))
        profile_scale=abs(points[18,2]-points[424,2])/max(1,abs(side["outer eye"][1]-side["mouth corner"][1]))
    summary={"eyes":2,"tusks":0,"strands":0}
    for suffix,rim,corner,label in (("R",[1,44,7,36,57],500,"left"),("L",[6785,6828,6791,6820,6841],7249,"right")):
        idx=body.vertex_groups["helper-"+suffix.lower()+"-eye"].index
        helper=cage[[v.index for v in body.data.vertices if any(g.group==idx for g in v.groups)]]
        center,radius=sphere_seat(helper,points[rim],1.05,.0014)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,radius=float(radius),location=center)
        eye=bpy.context.object
        eye.name="Eye."+suffix
        bind(eye,rig,body,"eye."+suffix)
        pigment(eye,"Sclera",(.65,.58,.48))
        pigment(eye,"Iris",(.095,.047,.026))
        pigment(eye,"Pupil",(.008,.006,.005))
        for poly in eye.data.polygons:
            poly.use_smooth=True
            q=-poly.center.y/radius
            poly.material_index=2 if q>.965 else 1 if q>.87 else 0
        if flags.get("tusks"):
            root=points[corner]+[0,-.002,-.008]
            tip=front["tusk tip · image "+label]
            dx=(tip[0]-front["mouth corner · image left"][0])*scale if label=="left" else (tip[0]-2*np.mean([front[k][0] for k in ("outer eye · image left","outer eye · image right")])+front["mouth corner · image left"][0])*scale
            dy,dz=(np.array(side["tusk base"][:2])-side["tusk tip"][:2])*profile_scale
            rise=(front["mouth corner · image left"][1]-tip[1])*scale+.008
            add_tusk(root,root+np.clip([dx,dy-.006,(rise+dz)/2],[-.025,-.03,.009],[.025,.02,.09]),suffix,rig,body)
            summary["tusks"]+=1
    if flags.get("beard"):
        # Follow the lower jaw and the visible cheek band. Sample in rest space.
        rng=np.random.default_rng(42)
        chin=points[[5165,11778]].mean(0)
        lip=points[424]
        top=lip[2]+np.clip((side["mouth corner"][1]-side["beard start"][1])*profile_scale,0,.08)
        xyz=points[triangles].mean(1)
        x,y,z=xyz.T
        band=(z<top)&(z>chin[2]-.023)&(y<points[5455,1]-.003)&(y>points[297,1]-.01)
        band&=(abs(x)>.04)|(z<lip[2]-.012)
        faces=triangles[band]
        a,b,d=points[faces].transpose(1,0,2)
        area=np.linalg.norm(np.cross(b-a,d-a),axis=1)
        if not len(faces) or not area.sum():
            raise ValueError("Review beard landmarks")
        chosen=rng.choice(len(faces),30000,p=area/area.sum())
        roots,normals=surface(points[faces[chosen]],rng.dirichlet([1,1,1],len(chosen)))
        ends=[(front["beard tip"][1]-front["chin edge · image left"][1])*scale,
              (side["beard tip"][1]-side["chin edge"][1])*profile_scale]
        style=dict(seed=42,width=.036,height=.07,depth=.07,side_length=.009,
                   chin_length=float(np.clip(np.mean(ends),.01,.16)),growth=[0,-.12,-1],convergence=7.,
                   lift=.24,outward=.18,wave=.026,volume=.5,embed=.0003,radius=[.00009,.00017])
        paths,radii=grow(roots,normals,chin,style)
        hair=bpy.data.hair_curves.new("Groom")
        hair.add_curves([6]*len(paths))
        hair.attributes["position"].data.foreach_set("vector",paths.astype("f").ravel())
        hair.attributes.new("radius","FLOAT","POINT").data.foreach_set("value",radii.astype("f").ravel())
        beard=bpy.data.objects.new("Beard",hair)
        bpy.context.scene.collection.objects.link(beard)
        bind(beard,rig,body,"head")
        image=bpy.data.images.load(str(folder/"head-front.png"))
        x,y=map(int,front["beard color"][:2])
        offset=((image.size[1]-1-y)*image.size[0]+x)*4
        pigment(beard,"Beard",image.pixels[offset:offset+3])
        bpy.data.images.remove(image)
        summary["strands"]=len(paths)
    rig.data.pose_position="POSE"
    bpy.context.view_layer.update()
    return summary
