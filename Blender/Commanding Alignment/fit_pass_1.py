from pathlib import Path
import csv
import math

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

folder = Path.cwd() / 'Blender' / 'Commanding Alignment'
scene = bpy.context.scene
camera = scene.camera
head = bpy.data.objects['01 | Head and neck sculpt']
width, height = scene.render.resolution_x, scene.render.resolution_y
scale, tx, ty = 1.36787, -87.60, -67.69
# Hand-picked corresponding points, in the original render and enlarged crop.
# Crown and nose tip are alignment anchors and receive higher retention weights.
targets = [
    ('Crown', (247, 62), (255, 16), 2.0),
    ('Rear upper skull', (171, 99), (155, 67), 1.0),
    ('Front upper skull', (309, 87), (349, 41), 1.0),
    ('Near outer brow', (191, 166), (231, 185), 1.0),
    ('Near brow crest', (230, 174), (269, 184), 1.0),
    ('Inner brow', (295, 198), (337, 218), 1.0),
    ('Far brow crest', (363, 172), (403, 203), 1.0),
    ('Nose bridge', (314, 219), (344, 244), 1.0),
    ('Nose tip', (337, 246), (373, 267), 2.0),
    ('Near nasal wing', (307, 251), (328, 255), 1.0),
    ('Chin above beard', (326, 346), (352, 398), 1.0),
    ('Near jaw above beard', (286, 335), (308, 384), 1.0),
    ('Far jaw above beard', (356, 334), (388, 384), 1.0),
]
# Gaussian controls in world coordinates. Each has independent screen-right
# and screen-up motion, with regularization to keep the changes modest.
controls = [
    ('Upper skull', (0,.08,3.58), (.86,.78,.52)),
    ('Rear skull', (0,.57,3.10), (.83,.54,.56)),
    ('Forehead', (0,-.57,3.36), (.76,.42,.44)),
    ('Near outer brow', (-.68,-.70,3.08), (.36,.38,.25)),
    ('Near inner brow', (-.28,-.93,2.99), (.34,.34,.23)),
    ('Far brow', (.53,-.79,3.07), (.45,.38,.24)),
    ('Bridge', (0,-1.02,2.77), (.25,.33,.29)),
    ('Nose tip', (0,-1.32,2.53), (.40,.28,.19)),
    ('Chin', (0,-1.00,1.82), (.67,.44,.24)),
    ('Near jaw', (-.65,-.54,1.94), (.40,.48,.36)),
    ('Far jaw', (.65,-.54,1.94), (.40,.48,.36)),
]

transform = head.matrix_world.copy()
inverse = transform.inverted()
rotation = camera.matrix_world.to_quaternion()
right, up, forward = [rotation @ Vector(axis) for axis in [(1,0,0),(0,1,0),(0,0,-1)]]
pixels_per_unit = max(width,height)/camera.data.ortho_scale
positions = np.asarray([tuple(transform @ vertex.co) for vertex in head.data.vertices])

def project(point):
    uv = world_to_camera_view(scene, camera, point)
    return np.array([uv.x * width, (1 - uv.y) * height])

def world_at_pixel(pixel):
    center = camera.matrix_world.translation
    ray = center + right*((pixel[0]-width/2)/pixels_per_unit)
    ray += up*((height/2-pixel[1])/pixels_per_unit)
    hit, local, _, _ = head.ray_cast(inverse @ ray, inverse.to_3x3() @ forward)
    return transform @ local if hit else None

def influences(points):
    x, y, z = points.T
    # Fade out around the ears and low neck. Mask the narrow eye and mouth
    # bands to keep the unchanged accessory meshes seated in the sculpt.
    mask = np.clip((1.12-abs(x))/.20,0,1)*np.clip((z-1.25)/.32,0,1)
    eye_zone = np.exp(-((z-2.822)/.095)**2-((abs(x)-.48)/.33)**4-((y+.87)/.39)**4)
    mouth_zone = np.exp(-((z-2.18)/.12)**2-(x/.67)**4-((y+1.05)/.46)**4)
    mask *= (1-.88*eye_zone)*(1-.83*mouth_zone)
    return np.column_stack([
        np.exp(-.5*np.sum(((points-center)/np.array(radius))**2,axis=1))*mask
        for _,center,radius in controls
    ])

points, desired, selected, weights = [], [], [], []
for name, pixel, reference_pixel, weight in targets:
    point = world_at_pixel(pixel)
    if point is None:
        print(f'Skipping {name}: selected pixel did not intersect the head mesh')
        continue
    points.append(tuple(point))
    desired.append((np.array(reference_pixel)-np.array([tx,ty]))/scale)
    selected.append(name)
    weights.append(weight)
if len(points) < 9:
    raise RuntimeError('Too few valid surface landmarks to fit.')
points = np.asarray(points)
desired = np.asarray(desired)
before = np.asarray([project(Vector(p)) for p in points])
basis = influences(points)
weight = np.sqrt(weights)[:, None]
jacobian = basis * pixels_per_unit
ridge = .29 * pixels_per_unit
matrix = np.vstack((weight*jacobian, ridge*np.eye(len(controls))))
rhs = np.vstack((weight*(desired-before), np.zeros((len(controls),2))))
params = np.clip(np.linalg.lstsq(matrix, rhs, rcond=None)[0], -.18, .18)
directions = np.array([tuple(right), tuple(-up)])
fitted_positions = positions + influences(positions) @ params @ directions
for vertex, location in zip(head.data.vertices, fitted_positions):
    vertex.co = inverse @ Vector(location)
head.data.update()
after_points = points + basis @ params @ directions
after = np.asarray([project(Vector(p)) for p in after_points])

with (folder/'Pass 1 fit.csv').open('w',newline='',encoding='utf-8') as out:
    writer=csv.writer(out)
    writer.writerow(['landmark','reference_crop_x','reference_crop_y','before_crop_x','before_crop_y',
                     'after_crop_x','after_crop_y','before_error_px','after_error_px'])
    for name,target,old,new in zip(selected,desired,before,after):
        coords=np.concatenate([target,old,new])*scale+np.tile([tx,ty],3)
        errors=[scale*np.linalg.norm(p-target) for p in (old,new)]
        writer.writerow([name,*[round(v,2) for v in coords],*[round(v,2) for v in errors]])
with (folder/'Pass 1 controls.csv').open('w',newline='',encoding='utf-8') as out:
    writer=csv.writer(out)
    writer.writerow(['control','camera_right_blender_units','camera_down_blender_units'])
    for (name,_,_), delta in zip(controls,params):
        writer.writerow([name,*delta])
rms = lambda p: scale*np.sqrt(np.average(np.sum((p-desired)**2,axis=1),weights=weights))
print(f'Weighted landmark RMS in crop pixels: {rms(before):.2f} -> {rms(after):.2f}')
scene['Stage']='Pass 1: fixed-camera shape fit for skull, brow, nose and jaw.'
scene.render.filepath=str(folder/'Pass 1 render.png')
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Zoth Head - Fit Pass 1.blend'))
bpy.ops.render.render(write_still=True)

