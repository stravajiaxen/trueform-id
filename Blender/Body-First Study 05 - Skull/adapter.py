from pathlib import Path
import sys
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parent/'Body-First Study 03 - Full Head'))
from transfer_common import *
parent=folder.parent/'Body-First Study 04 - Regional Face'/'Regional'/'Regional face.blend'
def projection(cam,w,h):
    scene.render.resolution_x,scene.render.resolution_y=w,h
    def uv(x):
        q=world_to_camera_view(scene,cam,head.matrix_world@Vector(x))
        return np.array([q.x*w,(1-q.y)*h])
    o=uv([0,0,0])
    return np.vstack([uv(x)-o for x in np.eye(3)]+[o])
def maps():
    size=scene.render.resolution_x,scene.render.resolution_y
    out={v:projection(scene.objects['Head close-up · '+v],501,585) for v in views}
    for v in ['Front','Right','Back']:
        out[v]=projection(scene.objects[v+' · camera 2'],768,1024)
    scene.render.resolution_x,scene.render.resolution_y=size
    return out
def pair():
    rig.data.pose_position='REST'
    rest=points()
    rig.data.pose_position='POSE'
    return rest,points()

