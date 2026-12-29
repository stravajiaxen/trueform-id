from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent
d=HERE.parent/'Body-First Study 01 - Camera and Pose'
scene=bpy.context.scene
body=scene.objects['Body-first MPFB base']
rig=scene.objects['MPFB pose rig']
key=body.data.shape_keys.key_blocks['Hands - palm and wrist volume']
base=np.load(HERE/'review.npz')
offset=base['B_REST']-base['A_REST']
other=body.shape_key_add(name='Uniform test',from_mix=False)
for i in np.flatnonzero(np.linalg.norm(offset,axis=1)>0):
    other.data[int(i)].co+=Vector(offset[i])
code=(d/'render_review.py').read_text(encoding='utf8')
exec(code[code.index('subdivision = body.modifiers.new'):code.index('if stage or macro_baseline:')])
scene.cycles.samples=4
r=scene.render
r.resolution_percentage=200
r.use_border=r.use_crop_to_border=True
cam=scene.objects['Front · camera 2'].copy()
cam.name='Review · camera 2'
scene.collection.objects.link(cam)
cam.matrix_world=Matrix.Rotation(.68,4,'Z')@scene.objects['Front · camera 2'].matrix_world
for label in 'CAB':
    key.value=float(label=='C')
    other.value=float(label=='B')
    rig.data.pose_position='POSE'
    for v,x in [('front',150),('right',330),('back',495)]:
        r.border_min_x=x/768
        r.border_max_x=(x+125)/768
        r.border_min_y=1-625/1024
        r.border_max_y=1-410/1024
        render(v,2,label+'-'+v+'.png')
    if label!='B':
        r.use_border=False
        r.resolution_percentage=85
        render('review',2,label+'-posed.png')
        rig.data.pose_position='REST'
        render('review',2,label+'-rest.png')
        r.resolution_percentage=200
        r.use_border=True
