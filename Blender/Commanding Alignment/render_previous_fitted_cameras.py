from pathlib import Path
import json
import sys
import bpy
from mathutils import Vector
import numpy as np

folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder))
from optimize_head import SIZE, PARAM_NAMES, camera_frame

data=json.loads((folder/'Fit input.json').read_text(encoding='utf-8'))
fit=json.loads((folder/'Three-view fit.json').read_text(encoding='utf-8'))
scene=bpy.context.scene
camera=scene.camera
for index,name in enumerate(('commanding','front','side')):
    prefix='' if name=='commanding' else name+'_'
    values=np.array([fit['parameters'][prefix+key] for key in PARAM_NAMES[:5]])
    center,right,up,outward,origin,ppu=camera_frame(data['views'][name],values)
    aim=Vector(center-right*(origin[0]-SIZE[0]/2)/ppu+up*(origin[1]-SIZE[1]/2)/ppu)
    camera.location=aim+Vector(outward)*14
    camera.rotation_euler=Vector(-outward).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=max(SIZE)/ppu
    scene.render.resolution_x,scene.render.resolution_y=SIZE
    scene.render.filepath=str(folder/f'Previous fit review {index}.png')
    bpy.ops.render.render(write_still=True)
