from pathlib import Path
import sys
work=Path(__file__).resolve().parent
sys.path.insert(0,str(work.parent/'Body-First Study 06 - Eyes and Tusks'))
from attach import *
model=work/'Unarmored Zoth.blend'

assert Path(bpy.data.filepath)==model
sub.show_viewport=True
sub.levels=sub.render_levels=2
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=501,585,110
scene.render.engine='CYCLES'
scene.cycles.samples=5
scene.cycles.use_denoising=True
scene.render.image_settings.file_format='PNG'
scene.render.film_transparent=False
scene.world=bpy.data.worlds.new('Clay')
scene.world.color=(.12,.12,.12)
scene.view_settings.view_transform='AgX'
mat=bpy.data.materials.new('Skin')
mat.diffuse_color=(.40,.325,.265,1)
head.data.materials.clear()
head.data.materials.append(mat)
for poly in head.data.polygons:
    poly.material_index=0
    poly.use_smooth=True
center=Vector((0,0,1.6))
lights=[]
for offset,power in [((-.38,-.45,.45),8),((.42,-.25,.08),3),((.20,.42,.35),7)]:
    lamp=bpy.data.lights.new('Light','AREA')
    lights.append((offset,lamp))
    lamp.energy=power
    lamp.size=.42
    light=bpy.data.objects.new('Light',lamp)
    scene.collection.objects.link(light)
    light.location=center+Vector(offset)
    light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()


def render(v,cam):
    scene.camera=scene.objects[cam]
    scene.render.filepath=str(work/(v+'.png'))
    bpy.ops.render.render(write_still=True)
if 'body' not in sys.argv:
    for v in ('side','front','commanding'):render(v,'Head close-up · '+v)
else:
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=768,1024,100
    center=Vector((0,0,.92))
    for offset,lamp in lights:
        light=next(o for o in scene.objects if o.data==lamp)
        lamp.energy*=22
        lamp.size*=5
        light.location=center+Vector(offset)*5
        light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
    for v in ('Front','Right','Back'):render(v+' body',v+' · camera 2')
    rig.data.pose_position='REST'
    scene.objects['Front · camera 2'].data.ortho_scale*=1.1
    render('Rest','Front · camera 2')
