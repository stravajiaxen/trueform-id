from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
d=Path(__file__).resolve().parent
s=bpy.context.scene
o=s.objects['Body-first MPFB base']
tree=o.active_material.node_tree
tex=next(n for n in tree.nodes if n.type=='TEX_IMAGE')
im=tex.image
a=np.empty(len(im.pixels),np.float32)
im.pixels.foreach_get(a)
rgb=a.reshape(-1,4)[:,:3]
import json,sys
root=d
sys.path.insert(0,str(root))
from grade import grade
variant=sys.argv[-1]
trial='--trial' in sys.argv
params=json.loads((root/'trials.json' if trial or variant=='Fitted' else root/'recipes.json').read_text())[variant]
d=root/variant
d.mkdir(exist_ok=True)
mask=np.load(root/'masks.npz')
w,h=im.size
assert im.colorspace_settings.name=='sRGB' and not im.is_float
grade(rgb.reshape(h,w,3)[::-1],mask['skin'],mask['head'],params['body'],params['head'])
im.pixels.foreach_set(a)
im.update()
im.filepath_raw=str(d/'Zoth Skin.png')
im.file_format='PNG'
im.save()
bpy.data.images.remove(im)
tex.image=bpy.data.images.load(str(d/'Zoth Skin.png'))
tex.image.pack()
o.active_material.name='Zoth | dark olive skin and training shorts'
lights=[(s.objects[k],Vector(t)) for k,t in [('Key',(-2,-2.3,2.3)),('Fill',(2,-1.5,.5)),('Edge',(.9,2,1.5))]]
def setup(v,flip=1):
    head=v.islower()
    s.camera=s.objects['Head close-up · '+v if head else v+' · camera 2']
    s.render.resolution_x,s.render.resolution_y=(501,585) if head else (768,1024)
    center=Vector((0,0,1.16))
    for obj,delta in lights:
        q=delta.copy()
        q.x*=flip
        obj.location=center+(q if head else s.camera.matrix_world.to_3x3()@Vector((q.x,q.z,-q.y)))
        obj.rotation_euler=(center-obj.location).to_track_quat('-Z','Y').to_euler()
setup('Front')
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.shading.color_type='TEXTURE'
            a.spaces.active.overlay.show_overlays=False
bpy.context.preferences.filepaths.save_version=0
if not trial: bpy.ops.wm.save_as_mainfile(filepath=str(d/'Zoth - Olive.blend'))
for v in ['front','Front'] if trial else ['front','Front','side','commanding','Reverse','Right','Back','Rest','Hand']:
    setup('front' if v=='Reverse' else 'Front' if v in ['Rest','Hand'] else v,-1 if v=='Reverse' else 1)
    s.objects['MPFB pose rig'].data.pose_position='REST' if v=='Rest' else 'POSE'
    if v=='Rest':s.camera.data.ortho_scale*=1.1
    if v=='Hand':
        s.camera.data.ortho_scale/=1.1
        r=s.render
        r.resolution_percentage=300
        r.use_border=r.use_crop_to_border=True
        r.border_min_x,r.border_max_x=150/768,280/768
        r.border_min_y,r.border_max_y=1-625/1024,1-410/1024
    s.render.filepath=str(d/(v+(' body' if v in ['Front','Right','Back'] else '')+'.png'))
    bpy.ops.render.render(write_still=True)



