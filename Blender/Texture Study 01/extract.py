from pathlib import Path
import bpy,numpy as np
d=Path(__file__).resolve().parent
s=bpy.context.scene
o=s.objects['Body-first MPFB base']
sub=o.modifiers[-1]
sub.show_viewport=True
sub.levels=2
bpy.context.view_layer.update()
m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
def arr(seq,key,n,t=np.float32):
    a=np.empty(len(seq)*n,t)
    seq.foreach_get(key,a)
    return a.reshape(-1,n)
p=arr(m.vertices,'co',3)
n=arr(m.vertices,'normal',3)
f=arr(m.loop_triangles,'vertices',3,np.int32)
uv=arr(m.uv_layers.active.data,'uv',2)[arr(m.loop_triangles,'loops',3,np.int32)]
print(o.matrix_world,p.shape,p.min(0),p.max(0),uv.min((0,1)),uv.max((0,1)),s.objects['MPFB pose rig'].data.pose_position)
cams={}
for name in ['Front · camera 2','Right · camera 2','Back · camera 2','Head close-up · front','Head close-up · side']:
    c=s.objects[name]
    w,h=(501,585) if name.startswith('Head') else (768,1024)
    a=c.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(),x=w,y=h)@c.matrix_world.inverted()@o.matrix_world
    print(name,c.data.type,a)
    cams[name]=np.array(a)
np.savez(d/'mesh.npz',p=p,n=n,f=f,uv=uv,**cams)
