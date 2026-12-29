from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from attach import *

if Path(bpy.data.filepath)==start:
    build(initial=True)
    dest=dest/'Initial'
    dest.mkdir(exist_ok=True)
else:
    assert Path(bpy.data.filepath)==result
sub.show_viewport=True
sub.levels=sub.render_levels=2
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=501,585,160
scene.render.engine='CYCLES'
scene.cycles.samples=10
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
for offset,power in [((-.38,-.45,.45),8),((.42,-.25,.08),3),((.20,.42,.35),7)]:
    lamp=bpy.data.lights.new('Light','AREA')
    lamp.energy=power
    lamp.size=.42
    light=bpy.data.objects.new('Light',lamp)
    scene.collection.objects.link(light)
    light.location=center+Vector(offset)
    light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()

for v in views:
    scene.camera=scene.objects['Head close-up · '+v]
    scene.render.filepath=str(dest/(v+'.png'))
    bpy.ops.render.render(write_still=True)
