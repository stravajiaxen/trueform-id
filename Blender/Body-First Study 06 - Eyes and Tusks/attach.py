import sys
from pathlib import Path
dest=Path(__file__).resolve().parent
sys.path.insert(0,str(dest.parent/'Body-First Study 05 - Skull'))
from adapter import *
from mathutils.bvhtree import BVHTree
start=folder/'Transition'/'Transition.blend'
donor=ref/'Zoth review head.blend'
result=dest/'Eyes and tusks.blend'

from mathutils import Matrix
cfg=read(dest/'profile.json')
def group(obj,name):
    idx=obj.vertex_groups[name].index
    return np.array([v.index for v in obj.data.vertices if any(g.group==idx for g in v.groups)])
from attachment_fit import sphere_seat,seat_clearance,transfer_anchor
def bind(o,bone,local):
    # Set the object in armature rest space and retain editable local transforms.
    b=rig.data.bones[bone]
    o.parent=rig
    o.parent_type='BONE'
    o.parent_bone=bone
    o.matrix_parent_inverse=(b.matrix_local@Matrix.Translation((0,b.length,0))).inverted()@rig.matrix_world.inverted()@head.matrix_world
    o.matrix_basis=local
    o.hide_render=False
    o.hide_viewport=False
def mesh(obj):
    p=points(obj)
    m=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    m.calc_loop_triangles()
    f=np.empty((len(m.loop_triangles),3),np.int32)
    m.loop_triangles.foreach_get('vertices',f.ravel())
    return p,f
def bvh(p,f):
    return BVHTree.FromPolygons(p.tolist(),f.tolist(),all_triangles=True)
def body_coords(o):
    p,f=mesh(o)
    m=np.array(head.matrix_world.inverted()@o.matrix_world)
    return p@m[:3,:3].T+m[:3,3],f
def teeth_proxy():
    sub.show_viewport=False
    hide=head.modifiers['Hide helpers']
    hide.show_viewport=False
    p,f=mesh(head)
    out={}
    for name in ['helper-lower-teeth','helper-upper-teeth']:
        ids=group(head,name)
        faces=f[np.isin(f,ids).all(1)]
        assert len(faces)
        out[name]=bvh(p,faces)
    hide.show_viewport=True
    sub.show_viewport=True
    return out
def distances(tree,verts):
    def one(x):
        p,n,i,d=tree.find_nearest(x)
        return d if (Vector(x)-p).dot(n)>0 else -d
    return np.array([one(x) for x in verts])*1000
def build(initial=False):
    assert Path(bpy.data.filepath)==start
    state=sub.show_viewport,sub.levels,head.active_shape_key_index
    sub.show_viewport=True
    sub.levels=2
    rig.data.pose_position='REST'
    rest,faces=mesh(head)
    tree=bvh(rest,faces[(rest[faces,2]>1.48).any(1)])
    cage_xyz=mix(head)
    with bpy.data.libraries.load(str(donor),link=False) as (_,out):
        out.objects=['Zoth MPFB']+[side[k] for side in cfg['sides'].values() for k in ['eye','tusk']]
    old=out.objects[0]
    old_xyz=coords(old.data.shape_keys.key_blocks[0].data)
    for key in list(old.data.shape_keys.key_blocks)[1:]:
        if not key.mute and key.value:
            old_xyz+=key.value*(coords(key.data)-coords(key.relative_key.data))
    col=bpy.data.collections.new('Facial attachments')
    scene.collection.children.link(col)
    for suffix,side in cfg['sides'].items():
        eye,tooth=[bpy.data.objects[side[k]] for k in ['eye','tusk']]
        for obj in [eye,tooth]:col.objects.link(obj)
        center,r=sphere_seat(cage_xyz[group(head,side['helper'])],rest[side['margins']],cfg['radius_factor'],cfg['lid_inset_mm']/1000)
        eye.animation_data_clear()
        margin=seat_clearance(tree,center,r)
        shift=0 if initial else max(0,.0004-margin)
        assert shift<.005
        center[1]+=shift
        print('eye setback',shift)
        scale=r/np.linalg.norm(coords(eye.data.vertices),axis=1).max()
        bind(eye,'eye.'+suffix,Matrix.Translation(center)@eye.rotation_euler.to_matrix().to_4x4()@Matrix.Scale(scale,4))
        ids=side['corner']
        scale=cfg['tusk_scale']
        root=transfer_anchor(tooth.location,old_xyz[ids],cage_xyz[ids],scale)
        print(suffix,'eye',center,r,'root',root,'old',old_xyz[ids].mean(0))
        bind(tooth,'jaw',Matrix.Translation(root)@Matrix.Rotation(0 if initial else cfg.get('rake',0),4,'X')@Matrix.Scale(scale,4))
    bpy.data.objects.remove(old,do_unlink=True)
    rig.data.pose_position='POSE'
    bpy.context.view_layer.update()

    sub.show_viewport,sub.levels,head.active_shape_key_index=state

if __name__=='__main__':
    build()
    assert not result.exists()
    bpy.ops.wm.save_as_mainfile(filepath=str(result),copy=True)
