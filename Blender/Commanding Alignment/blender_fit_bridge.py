"""Collect Blender surface correspondences or apply a saved fit."""
import csv
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder))
from optimize_head import SIZE, PARAM_NAMES, camera_frame, deform

scene=bpy.context.scene
ORTHO_VIEWS = {
    'front': dict(yaw=0., pitch=0., target=[0,-.1,2.08],
                  origin=[SIZE[0]/2,SIZE[1]/2], pixel_scale=119.),
    'side': dict(yaw=-math.pi/2, pitch=0., target=[0,-.1,2.08],
                 origin=[SIZE[0]/2,SIZE[1]/2], pixel_scale=119.),
}
camera=scene.camera

def tag(obj):
    name=obj.name.lower()
    if 'scar continuation on cheek' in name:
        return 'cheek_scar'
    if 'inner ear fold' in name:
        return 'ear_fold'
    if 'tusk' in name:
        return 'tusk'
    if 'beard' in name:
        return 'beard'
    if 'head and neck' in name:
        return 'head'
    return 'face'

def collect(output_path=None):
    target=np.array([0,-.10,2.15])
    outward=np.array(camera.matrix_world.to_quaternion() @ Vector((0,0,1)))
    right=camera.matrix_world.to_quaternion() @ Vector((1,0,0))
    up=camera.matrix_world.to_quaternion() @ Vector((0,1,0))
    width,height=scene.render.resolution_x,scene.render.resolution_y
    ppu=max(width,height)/camera.data.ortho_scale
    scale,tx,ty=1.36787,-87.60,-67.69
    base=dict(target=target.tolist(),yaw=math.atan2(outward[0],-outward[1]),
              pitch=math.asin(outward[2]),origin=[width/2*scale+tx,height/2*scale+ty],
              pixel_scale=ppu*scale)
    marks=[]
    graph=bpy.context.evaluated_depsgraph_get()
    def hit_at(x,y,required):
        for dx,dy in [(0,0),(0,2),(2,0),(-2,0),(0,-2),(0,5),(5,0),(-5,0),(0,-5),(0,8)]:
            origin=camera.location+right*((x+dx-width/2)/ppu)+up*((height/2-y-dy)/ppu)
            hit,point,_,_,obj,_=scene.ray_cast(graph,origin,Vector(-outward))
            if hit and (not required or tag(obj)==required):
                return point,obj
        return None

    with (folder/'Optimization targets.csv').open(newline='',encoding='utf-8-sig') as stream:
        for row in csv.DictReader(stream):
            found=hit_at(float(row['render_x']),float(row['render_y']),row['object'])
            if found is None:
                print('No surface for '+row['landmark'])
                continue
            point,obj=found
            marks.append(dict(name=row['landmark'],world=list(point),object=tag(obj),group=row['group'],
                              reference=[float(row['reference_x']),float(row['reference_y'])],
                              weight=float(row['weight'])))
    for mark in marks:
        mark['view']='commanding'
    views={'commanding':base}
    for view, orthographic in ORTHO_VIEWS.items():
        table=folder/f'Optimization targets - {view}.csv'
        if not table.exists():
            continue
        center,ortho_right,ortho_up,normal,origin,ortho_ppu = camera_frame(orthographic,np.zeros(5))
        forward=Vector(-normal)
        ortho_right,ortho_up=Vector(ortho_right),Vector(ortho_up)
        base_location=Vector(center+normal*14)
        added=[]
        with table.open(newline='',encoding='utf-8-sig') as stream:
            for row in csv.DictReader(stream):
                x=float(row['render_x'])-origin[0]
                y=origin[1]-float(row['render_y'])
                ray=base_location+ortho_right*x/ortho_ppu+ortho_up*y/ortho_ppu
                hit,point,_,_,obj,_=scene.ray_cast(graph,ray,forward)
                if not hit or (row['object'] and tag(obj)!=row['object']):
                    raise ValueError(f"{view}: no matching surface at {row['landmark']}")
                added.append(dict(name=row['landmark'],world=list(point),object=tag(obj),
                                  group=row['group'],view=view,weight=float(row['weight']),
                                  reference=[float(row['reference_x']),float(row['reference_y'])]))
        if len(added)<5:
            raise ValueError(f'{view} needs at least five marked points.')
        marks.extend(added)
        views[view]=orthographic
    if len(marks)<15 or not {'camera','skull','ears','face'} <= {m['group'] for m in marks}:
        raise RuntimeError('Insufficient landmark coverage for staged fitting.')
    detail_table = folder/'Jaw and cheek targets.csv'
    if detail_table.exists():
        with detail_table.open(newline='', encoding='utf-8-sig') as stream:
            for row in csv.DictReader(stream):
                view = row['view']
                if view not in views:
                    continue
                x, y = float(row['render_x']), float(row['render_y'])
                if view == 'commanding':
                    found = hit_at(x,y,row['object'])
                else:
                    center, horiz, vert, normal, origin, density = camera_frame(views[view], np.zeros(5))
                    camera_origin = Vector(center+14*normal)
                    right_axis, up_axis, direction = Vector(horiz), Vector(vert), Vector(-normal)
                    found = None
                    for dx,dy in [(0,0),(2,0),(-2,0),(0,2),(0,-2),(4,0),(-4,0),(0,4),(0,-4)]:
                        ray = camera_origin + right_axis*((x+dx-origin[0])/density)
                        ray += up_axis*((origin[1]-y-dy)/density)
                        hit, point, _, _, obj, _ = scene.ray_cast(graph,ray,direction)
                        if hit and tag(obj) == row['object']:
                            found = (point,obj)
                            break
                if found is None:
                    raise ValueError(f"{view}: jaw/cheek sample missed at {row['landmark']}")
                point,obj = found
                marks.append(dict(name=row['landmark'],world=list(point),object=tag(obj),
                                  group=row['group'],view=view,weight=float(row['weight']),
                                  reference=[float(row['reference_x']),float(row['reference_y'])]))
    contours = []
    traces = folder / 'Silhouette traces.json'
    if traces.exists():
        for trace in json.loads(traces.read_text(encoding='utf-8-sig')):
            view = trace['view']
            if view not in views:
                continue
            points = []
            if view != 'commanding':
                center, horiz, vert, normal, origin, density = camera_frame(views[view], np.zeros(5))
                origin_world = Vector(center + 14*normal)
                horiz, vert, forward = Vector(horiz), Vector(vert), Vector(-normal)
            for x,y in trace['render']:
                if view == 'commanding':
                    found = hit_at(x,y,trace['object'])
                else:
                    found = None
                    for dx,dy in [(0,0),(2,0),(-2,0),(0,-2),(0,2),(4,0),(-4,0),(0,-4),(0,4)]:
                        ray = origin_world + horiz*((x+dx-origin[0])/density)
                        ray += vert*((origin[1]-y-dy)/density)
                        hit, point, _, _, obj, _ = scene.ray_cast(graph,ray,forward)
                        if hit and tag(obj) == trace['object']:
                            found = (point,obj)
                            break
                if found is not None:
                    points.append(list(found[0]))
                else:
                    print(f"Contour sample missed: {view} {trace['name']} ({x}, {y})")
            if len(points) < 3:
                raise ValueError(f"Contour needs three surface samples: {view} {trace['name']}")
            contours.append(dict(view=view, name=trace['name'], object=trace['object'],
                                 world=points, reference=trace['reference']))
    output = Path(output_path) if output_path else folder/'Fit input.json'
    output.write_text(json.dumps(dict(camera=base,views=views,marks=marks,contours=contours),indent=2),encoding='utf-8')
    print(f'Collected {len(marks)} surface landmarks and {len(contours)} contour traces.')

def place_camera(base, params):
    center,right,up,outward,origin,ppu=camera_frame(base,params)
    aim=Vector(center-right*(origin[0]-SIZE[0]/2)/ppu+up*(origin[1]-SIZE[1]/2)/ppu)
    camera.location=aim+Vector(outward)*14
    camera.rotation_euler=Vector(-outward).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=max(SIZE)/ppu
    scene.render.resolution_x,scene.render.resolution_y=SIZE

def render_view(name, base, values):
    place_camera(base,values)
    scene.render.filepath=str(folder/name)
    bpy.ops.render.render(write_still=True)

def previews(label):
    for name, base in ORTHO_VIEWS.items():
        render_view(f'{label} {name}.png',base,np.zeros(5))

def apply(stem='Staged fit', blend_name='Zoth Head - Staged Fit', input_path=None, review_mode=None):
    source = Path(input_path) if input_path else folder/'Fit input.json'
    data = json.loads(source.read_text(encoding='utf-8'))
    base = data['camera']
    surface_beard = review_mode in ('surface-beard', 'surface-beard-only')
    fit=json.loads((folder/(stem+'.json')).read_text(encoding='utf-8'))
    params=np.array([fit['parameters'].get(name, 0.) for name in PARAM_NAMES])
    for obj in scene.objects:
        if obj.type!='MESH':
            continue
        matrix=obj.matrix_world.copy()
        inverse=matrix.inverted()
        points=np.array([tuple(matrix@v.co) for v in obj.data.vertices])
        result=deform(points,params,np.repeat(tag(obj),len(points)))
        if surface_beard and obj.name.lower().startswith('lower lip'):
            # Keep the lip seated on the new chin without opening the seam.
            result[:,1] -= .034
            result[:,2] -= .018
        for i,vertex in enumerate(obj.data.vertices):
            vertex.co=inverse@Vector(result[i])
        obj.data.update()
    if surface_beard:
        from surface_beard import install_surface_beard
        scene.cycles.samples = 10
        head = bpy.data.objects['01 | Head and neck sculpt']
        previous_materials = install_surface_beard(head, fit['parameters'])
        for obj in scene.objects:
            if obj.type == 'MESH' and tag(obj) == 'beard':
                obj.hide_render = True
                obj.hide_viewport = True
    place_camera(base,params)
    scene.render.filepath=str(folder/(stem+' render.png'))
    scene['Stage']='Solid jaw and surface beard review' if surface_beard else 'Staged orthographic landmark fit'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/(blend_name+'.blend')))
    if surface_beard:
        for name, view in data['views'].items():
            prefix = '' if name == 'commanding' else name+'_'
            values = np.array([fit['parameters'][prefix+parameter] for parameter in PARAM_NAMES[:5]])
            render_view(f'{stem} {name}.png',view,values)
        if review_mode == 'surface-beard-only':
            return
        for index, old_material in previous_materials:
            head.data.materials[index] = old_material
        return hidden_previews(str(folder/(stem+'.json')), str(source), str(folder/(stem+' no beard')))
    if review_mode == 'hide-beard':
        return hidden_previews(str(folder/(stem+'.json')), str(source), str(folder/(stem+' no beard')))
    bpy.ops.render.render(write_still=True)

    for name, view in data.get('views',{}).items():
        if name != 'commanding':
            values=np.array([fit['parameters'][f'{name}_{parameter}'] for parameter in PARAM_NAMES[:5]])
            render_view(f'{stem} {name}.png',view,values)

def hidden_previews(fit_path, input_path, destination):
    data = json.loads(Path(input_path).read_text(encoding='utf-8'))
    fit = json.loads(Path(fit_path).read_text(encoding='utf-8'))
    for obj in scene.objects:
        if obj.type == 'MESH' and tag(obj) == 'beard':
            obj.hide_render = True
    for name, view in data['views'].items():
        prefix = '' if name == 'commanding' else name+'_'
        values = np.array([fit['parameters'][prefix+parameter] for parameter in PARAM_NAMES[:5]])
        render_view(f'{destination} {name}.png',view,values)

action,*arguments=sys.argv[sys.argv.index('--')+1:]
{'collect':collect,'apply':apply,'previews':previews,'hidden-previews':hidden_previews}[action](*arguments)









