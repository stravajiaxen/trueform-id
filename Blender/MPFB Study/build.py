"""Blender 5.3 -b -P build.py  (add -- draft for fast previews).
Requires the official MPFB Blender extension and the sibling Commanding Alignment folder.
"""
import bpy, bmesh, sys, json, math
from math import sin, cos, pi, sqrt
from pathlib import Path
from mathutils import Vector
import numpy as np
out=Path(__file__).resolve().parent
align=out.parent/'Commanding Alignment'
sys.path.insert(0,str(align))
from optimize_head import camera_frame,PARAM_NAMES,SIZE
run=next((align/'Optimization runs').glob('Surface follow-up 2026-12-26*'))
views=json.loads((run/'Fit input.json').read_text())['views']
fit=json.loads((run/'Best fit.json').read_text())['parameters']
draft='draft' in sys.argv
bpy.ops.wm.read_homefile(use_empty=True)
scene=bpy.context.scene
def material(name,color,rough=.65):
 m=bpy.data.materials.new(name)
 m.diffuse_color=(*color,1)
 m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(*color,1)
 bs.inputs['Roughness'].default_value=rough
 return m
clay=material('Fired stone',(.42,.286,.19))
shadow=material('Recess',(.065,.033,.018))
white=material('Eye',(.36,.27,.15),.28)
iris=material('Ochre',(.32,.105,.015),.32)
black=material('Pupil',(.012,.006,.004),.23)

import bl_ext.blender_org.mpfb as mpfb
from bl_ext.blender_org.mpfb.services.humanservice import HumanService
from bl_ext.blender_org.mpfb.services.targetservice import TargetService
root=Path(mpfb.__file__).parent/'data'/'targets'
macro=TargetService.get_default_macro_info_dict()
macro.update(gender=1.,age=.76,muscle=1.,weight=.69,proportions=.59)
head=HumanService.create_human(macro_detail_dict=macro,feet_on_ground=False)
head.name='Zoth MPFB'
values={}
def apply(name,value):
 paths=list(root.glob('*/'+name+'.target.gz'))
 if not paths:paths=list(root.glob('*/[lr]-'+name+'.target.gz'))
 if not paths: raise ValueError(name)
 for path in paths:
  key=TargetService.load_target(head,str(path),weight=value)
  values[key.name]=value
for item in """
head-square:.5 head-round:.49 head-scale-horiz-incr:.55 head-scale-vert-decr:.15 head-scale-depth-decr:.34
chin-bones-incr:1 chin-prognathism-incr:1 chin-prominent-incr:1 chin-width-incr:.88 chin-jaw-drop-decr:.1
cheek-bones-incr:1 cheek-volume-decr:.54 cheek-inner-decr:.35 cheek-trans-up:.36
ear-shape-pointed:1 ear-scale-incr:1 ear-flap-incr:.95 ear-rot-backward:1 ear-trans-up:.83 ear-trans-backward:1 ear-wing-incr:.73 ear-scale-depth-incr:.1
eyebrows-trans-forward:.60 eyebrows-trans-down:.70 eyebrows-angle-down:1
eye-corner1-up:.86 eye-corner2-down:.62 eye-trans-out:.20 eye-height1-decr:.4 eye-height2-decr:.36 eye-bag-incr:.55
nose-scale-horiz-incr:.75 nose-width1-incr:.5 nose-width2-incr:.55 nose-point-width-incr:.61 nose-flaring-incr:.85 nose-scale-vert-decr:.42 nose-trans-up:.23 nose-point-down:.16 nose-nostrils-angle-up:.21 nose-scale-depth-incr:.09 nose-curve-convex:.19 nose-nostrils-width-incr:.46
mouth-trans-forward:.80 mouth-scale-horiz-incr:.69 mouth-angles-down:1 mouth-lowerlip-height-decr:.23 mouth-trans-down:.16 mouth-lowerlip-volume-incr:.19 mouth-upperlip-volume-incr:.14 mouth-laugh-lines-in:.72
neck-scale-horiz-incr:.95 neck-scale-depth-incr:.82 neck-scale-vert-decr:.38
""".split():
 n,v=item.split(':');apply(n,float(v))
# Stock bundled expression unit targets, equally blended like the base.
for part,amt in [('eyebrows-left-down',.84),('eyebrows-right-down',.84),('mouth-compression',.26),('mouth-depression',.26),('eyebrows-left-extern-up',.32),('eyebrows-right-extern-up',.32)]:
 paths=list(root.glob('expression/units/*/'+part+'.target.gz'))
 for path in paths:
  label='Expression '+path.parent.name+' '+part
  key=TargetService.load_target(head,str(path),name=label,weight=amt/len(paths))
  values[key.name]=key.value
head.data.materials.clear()
head.data.materials.append(clay)
for p in head.data.polygons:p.use_smooth=True
bpy.context.view_layer.update()
def group(name):
 i=head.vertex_groups[name].index
 return [v.index for v in head.data.vertices if any(g.group==i for g in v.groups)]
def coords():
 temp=head.shape_key_add(name='Measurement',from_mix=True)
 arr=np.array([tuple(v.co) for v in temp.data])
 head.shape_key_remove(temp)
 return arr
arr=coords()
eyes=[arr[group('helper-'+side+'-eye')] for side in 'lr']
centers=np.array([(e.min(0)+e.max(0))/2 for e in eyes])
body=arr[group('body')]
print('bounds',body.min(0),body.max(0),'eyes',centers,'sizes',np.ptp(eyes[0],axis=0))
scale=1.20/(body[:,2].max()-centers[0,2])
offset=np.array([0,-.825,2.92])-centers.mean(0)*scale
head.scale=(scale,)*3
head.location=offset
print('scale',scale,'eye',centers*scale+offset)
sub=head.modifiers.new('Review subdivision','SUBSURF')
sub.levels=1;sub.render_levels=1 if draft else 2
for e,c in zip(eyes,centers):
 side=np.sign(c[0])
 rad=np.ptp(e,axis=0).mean()*.50*scale
 bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=rad,location=c*scale+offset)
 obj=bpy.context.object;obj.name='Preview eye'
 obj.rotation_euler.x=pi/2
 for mat in [white,iris,black]:obj.data.materials.append(mat)
 for f in obj.data.polygons:
  f.use_smooth=True
  x,z,y=f.center; y=-y
  dist=math.hypot(x+side*.009,z-.004)/rad
  f.material_index=0 if y>0 or dist>.46 else (2 if dist<.22 or dist>.40 else 1)
(out/'Controls.json').write_text(json.dumps(dict(macro=macro,targets=values),indent=2))
def light(name,loc,power,size,col):
 data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=col
 o=bpy.data.objects.new(name,data);scene.collection.objects.link(o)
 o.location=loc;o.rotation_euler=(Vector((0,0,2.65))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
light('Key',(-4,-3,7.5),740,2.6,(1,.91,.78))
light('Fill',(3,-4,3),146,4,(.78,.865,1))
light('Edge',(1,2.5,5),830,3,(1,.86,.69))
scene.world=bpy.data.worlds.new('Slate')
scene.world.color=(.092,.103,.12)
scene.render.engine='CYCLES';scene.cycles.samples=4 if draft else 12
scene.cycles.use_denoising=True;scene.render.film_transparent=True
scene.render.resolution_x,scene.render.resolution_y=SIZE
scene.render.resolution_percentage=100 if draft else 200
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.view_settings.view_transform='AgX'
cams={}
for v,base in views.items():
 params=np.array([fit[('' if v=='commanding' else v+'_')+k] for k in PARAM_NAMES[:5]])
 center,right,up,n,origin,ppu=camera_frame(base,params)
 aim=Vector(center-right*(origin[0]-SIZE[0]/2)/ppu+up*(origin[1]-SIZE[1]/2)/ppu)
 cam=bpy.data.cameras.new(v);cam.type='ORTHO';cam.ortho_scale=max(SIZE)/ppu
 o=bpy.data.objects.new(v,cam);scene.collection.objects.link(o)
 o.location=aim+Vector(n)*14;o.rotation_euler=Vector(-n).to_track_quat('-Z','Y').to_euler()
 cams[v]=o
scene.camera=cams['commanding']
bpy.ops.object.select_all(action='DESELECT')
head.select_set(True);bpy.context.view_layer.objects.active=head
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  sp=area.spaces.active;sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL'
  sp.region_3d.view_perspective='CAMERA'
scene.render.filepath='//commanding.png'
scene['Study']='Zoth | bundled MPFB targets, static eye proxies. No custom head sculpt.'
head.active_shape_key_index=0
# Keep the review focused on the face in camera view.
scene.unit_settings.scale_length=.1
print('TARGETS',len(values))
if not draft:
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(out/'Zoth - MPFB.blend'))
for v,cam in cams.items():
 scene.camera=cam
 scene.render.filepath=str(out/(v+'.png'))
 bpy.ops.render.render(write_still=True)


