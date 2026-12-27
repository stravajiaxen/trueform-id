"""Seed tapered hair curves on the evaluated MPFB jaw and chin."""
import bpy
import numpy as np
from mathutils import Vector

rng=np.random.default_rng(474)
def fade(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)

sub=head.modifiers["Review subdivision"]
level=sub.levels
sub.levels=sub.render_levels
bpy.context.view_layer.update()
mesh=head.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
xyz=np.empty(len(mesh.vertices)*3,dtype=np.float32)
mesh.vertices.foreach_get("co",xyz)
mesh.calc_loop_triangles()
ids=np.empty(len(mesh.loop_triangles)*3,dtype=np.int32)
mesh.loop_triangles.foreach_get("vertices",ids)
tri=xyz.reshape(-1,3)[ids.reshape(-1,3)]
sub.levels=level
centers=tri.mean(axis=1)
x,d,z=centers.T
tri=tri[(d<-.034)&(z>.605)&(z<.772)&(abs(x)<.096)]
v=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
area=np.linalg.norm(v,axis=1)
n=240000
idx=rng.choice(len(area),n,p=area/area.sum())
u=rng.dirichlet([1,1,1],n)
p=np.einsum("ij,ijk->ik",u,tri[idx])
normal=v[idx]/area[idx,None]
x,y,z=p.T
d=-y
w=abs(x)
upper=np.interp(d,[.036,.057,.066,.077,.095,.117,.132,.15,.175],
                   [.683,.751,.777,.763,.721,.698,.684,.669,.679])
upper+=.014*np.exp(-(x/.014)**2)+.002*np.sin(340*d+210*w)
edge=fade((upper-z)/.026)*fade((z-.608)/.013)
edge*=fade((d-.042)/.012)*fade((.089-w)/.009)
edge*=fade((d+.75*w-.095)/.013)*fade((z-.655+.054*fade((d-.080)/.026))/.012)
edge*=fade((d-.092)/.016)+fade((w-.037)/.018)*(1-fade((d-.092)/.016))
edge*=fade((.72-normal[:,1])/.52)*fade((.092-w)/.011)
edge*=fade((.739-z)/.016)+fade((d-.060)/.009)*(1-fade((.739-z)/.016))
# Only the outside skin, excluding oral cavity and ear folds.
edge*=fade((d-.095)/.025)+fade((w-.032)/.020)*(1-fade((d-.095)/.025))
edge*=fade((.086-w)/.008+(.750-z)*45)
keep=np.where(rng.random(n)<edge)[0]
p=p[keep]
normal=normal[keep]
n=len(p)
x,y,z=p.T
print("Beard strands",n,flush=True)
center=fade((-y-.083)/.065)*np.exp(-(x/.029)**2)
low=fade((.714-z)/.071)
length=(.009+low*.003+center*low*(settings["beard_length"]-.012))
length*=rng.uniform(.67,1.12,n)*(.40+.60*edge[keep])
drift=rng.normal(size=(n,3))*[.115,.10,.06]
drift[:,0]-=x*8.5
drift[:,1]-=.13-.25*center+.34*(1-low)
drift[:,2]-=1
drift+=normal*.22
drift/=np.linalg.norm(drift,axis=1)[:,None]
t=np.linspace(0,1,6)[None,:,None]
waves=np.sin(6.3*t+rng.random((n,1,1))*6.28)*rng.normal(size=(n,1,3))*.025
points=p[:,None,:]-.00036*normal[:,None,:]+length[:,None,None]*t*(drift[:,None,:]+waves+(.52-.50*t)*normal[:,None,:])
radius=rng.uniform(.000088,.000164,(n,1))*np.array([.7,1,.85,.64,.38,.035])
hair=bpy.data.hair_curves.new("Beard | tapered strands")
hair.add_curves([6]*n)
hair.attributes["position"].data.foreach_set("vector",points.astype(np.float32).ravel())
hair.attributes.new("radius","FLOAT","POINT").data.foreach_set("value",radius.astype(np.float32).ravel())
beard=bpy.data.objects.new("Zoth | beard",hair)
bpy.context.scene.collection.objects.link(beard)
beard.parent=head
mat=bpy.data.materials.new("Umber | beard")
mat.use_nodes=True
mat.diffuse_color=(.058,.028,.017,1)
nodes=mat.node_tree.nodes
shader=nodes.get("Principled BSDF")
shader.inputs["Roughness"].default_value=.64
info=nodes.new("ShaderNodeHairInfo")
info.location=(-670,250)
colors=nodes.new("ShaderNodeValToRGB")
colors.location=(-440,250)
el=colors.color_ramp.elements
el[0].color=(.014,.007,.004,1)
el[1].color=(.19,.103,.049,1)
el.new(.79).color=(.06,.028,.014,1)
mat.node_tree.links.new(info.outputs["Random"],colors.inputs[0])
mat.node_tree.links.new(colors.outputs[0],shader.inputs["Base Color"])
hair.materials.append(mat)
