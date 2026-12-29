import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from adapter import *

from math import radians,sin,cos
assert Path(bpy.data.filepath)==parent
sub.show_viewport=True
sub.levels=sub.render_levels=2
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=501,585,85
scene.render.engine='CYCLES'
scene.cycles.samples=4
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
cam=bpy.data.objects.new('Orbit',bpy.data.cameras.new('Orbit'))
scene.collection.objects.link(cam)
cam.data.type='ORTHO'
cam.data.ortho_scale=.355
key=head.shape_key_add(name='Preview',from_mix=False)
key.value=1
for v,angle in [('side',None),('front',None),('back',180),('rear',125),('high',-145),('oblique',65),('commanding',None)]:
    if angle is None:scene.camera=scene.objects['Head close-up · '+v]
    else:
        a=radians(angle)
        vec=Vector((-sin(a),-cos(a),.45 if v=='high' else 0))
        cam.location=Vector((0,-.04,1.60))+vec*1.5
        cam.rotation_euler=(-vec).to_track_quat('-Z','Y').to_euler()
        scene.camera=cam
    for label,band,_ in [['Regional',None,None]]+read(folder/'evidence.json')['tests']:
        if label=='Regional' and (folder/label/f'{v}.png').exists():continue
        if label in ('Contour','FairLocked') and v!='side':continue
        q=base.copy()
        if band:
            data=np.load(folder/(band+'.npz'))
            q[data['active']]+=data['basis']@np.load(folder/(label+'.npy'))
        key.data.foreach_set('co',q.astype('f').ravel())
        head.data.update()
        scene.render.filepath=str(folder/label/f'{v}.png')
        bpy.ops.render.render(write_still=True)
