from pathlib import Path
import bpy,sys
from mathutils import Vector
d=Path(__file__).resolve().parent
s=bpy.context.scene
o=s.objects['Body-first MPFB base']
o.modifiers[-1].show_viewport=True
o.modifiers[-1].levels=o.modifiers[-1].render_levels=2
mat=bpy.data.materials.new('Zoth | projected skin and training shorts')
mat.use_nodes=True
tree=mat.node_tree
shader=tree.nodes.get('Principled BSDF')
shader.inputs['Roughness'].default_value=.61
shader.inputs['Specular IOR Level'].default_value=.27
tex=tree.nodes.new('ShaderNodeTexImage')
tex.location=(-600,300)
tex.image=bpy.data.images.load(str(d/'Zoth Skin.png'))
tex.image.pack()
tree.links.new(tex.outputs[0],shader.inputs[0])
o.data.materials.clear()
o.data.materials.append(mat)
for poly in o.data.polygons:
    poly.material_index=0
    poly.use_smooth=True
s.world=bpy.data.worlds.new('Slate studio')
s.world.color=(.16,.17,.19)
s.render.engine='CYCLES'
s.cycles.samples=5
s.cycles.use_denoising=True
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.render.image_settings.file_format='PNG'
s.render.resolution_percentage=100
s.render.film_transparent=False
lights=[]
for name,offset,power in [('Key',(-2,-2.3,2.3),132),('Fill',(2,-1.5,.5),62),('Edge',(.9,2,1.5),128)]:
    lamp=bpy.data.lights.new(name,'AREA')
    lamp.energy=power
    lamp.size=2
    obj=bpy.data.objects.new(name,lamp)
    s.collection.objects.link(obj)
    lights.append((obj,Vector(offset)))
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
bpy.ops.wm.save_as_mainfile(filepath=str(d/'Zoth - Projected.blend'))
for v in ['front','Front','side','commanding','Reverse','Right','Back','Rest','Hand']:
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
