import bpy, math, os, bmesh
from mathutils import Vector
from pathlib import Path

root = Path.cwd()
output = root / "Blender"
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def material(name, color, roughness=.76):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    shader = m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Roughness'].default_value = roughness
    return m

skin = material('Olive umber clay', (.24, .19, .087))
ear_shadow = material('Ear recess', (.135, .079, .039))
beard = material('Charcoal beard', (.046, .031, .022))
crease = material('Deep facial creases', (.062, .035, .019))
scar = material('Healed scar', (.30, .135, .078))
ivory = material('Warm ivory', (.69, .50, .28))
eye = material('Eye whites', (.26, .19, .091), .38)
amber = material('Amber iris', (.65, .26, .029), .30)
pupil = material('Pupil', (.018, .011, .007), .30)

def finish(obj, name, mat):
    obj.name = name
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj

def oval(name, location, scale, mat=skin, angle=0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, location=location)
    obj = bpy.context.object
    obj.scale = scale
    obj.rotation_euler.y = angle
    return finish(obj, name, mat)

def tube(name, points, mat, sides=16):
    # Interpolate the center and two cross-section radii independently.
    samples = []
    for j in range(len(points)-1):
        a,b,c,d = [Vector(points[k]) for k in (max(0,j-1),j,j+1,min(len(points)-1,j+2))]
        for i in range(8):
            t = i/8
            samples.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    samples.append(Vector(points[-1]))
    vertices = []
    for i, p in enumerate(samples):
        tangent = (samples[min(i+1,len(samples)-1)].xyz - samples[max(i-1,0)].xyz).normalized()
        axis = Vector((0,1,0)).cross(tangent).normalized()
        if axis.length < .1:
            axis = Vector((1,0,0))
        depth = tangent.cross(axis).normalized()
        for j in range(sides):
            a = j * math.tau/sides
            vertices.append(p.xyz + axis*(math.cos(a)*max(.002,p[3])) + depth*(math.sin(a)*max(.002,p[4])))
    faces = [tuple(reversed(range(sides)))]
    for i in range(len(samples)-1):
        for j in range(sides):
            k = (j+1)%sides
            faces.append((i*sides+j,i*sides+k,(i+1)*sides+k,(i+1)*sides+j))
    faces.append(tuple((len(samples)-1)*sides+j for j in range(sides)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return finish(obj, name, mat)

def mirrored(points, side):
    return [(x*side,y,z,u,v) for x,y,z,u,v in points]

def fuse(parts, name, voxel):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    obj.name = name
    obj.data.remesh_voxel_size = voxel
    bpy.ops.object.voxel_remesh()
    modifier = obj.modifiers.new('Soften sculpt joins', 'SMOOTH')
    modifier.factor = .85
    modifier.iterations = 5
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj

def carve(base, cutter):
    bpy.context.view_layer.objects.active = base
    mod = base.modifiers.new('Carve socket', 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

# Front faces negative Y. The shoulder is omitted so the neck stays visible.
parts = [
    oval('Neck', (0,.40,1.10), (.85,.77,1.25)),
    oval('Skull dome', (0,.13,2.86), (1.03,.94,1.20)),
    oval('Lower cranium', (0,.22,2.33), (1.07,.83,.85)),
    oval('Jaw and chin', (0,-.45,1.91), (.90,.76,.53)),
    oval('Projecting chin', (0,-.88,1.80), (.66,.44,.31)),
    oval('Muzzle', (0,-.87,2.19), (.63,.42,.36)),
]
for side in [-1,1]:
    parts.extend([
        oval('Cheekbone', (.67*side,-.54,2.57), (.44,.46,.32), angle=-.32*side),
        oval('Jaw hinge', (.69*side,-.21,2.01), (.37,.56,.48), angle=.41*side),
        oval('Temple', (.76*side,-.30,2.97), (.26,.39,.44)),
        tube('Heavy brow ridge',mirrored([
            (.06,-.82,2.95,.15,.29),(.27,-.88,2.98,.18,.27),
            (.55,-.82,3.10,.19,.23),(.81,-.61,3.16,.14,.20),
            (.96,-.39,3.12,.065,.09)],side),skin),
        tube('Pointed ear',mirrored([
            (.86,.05,2.67,.26,.21),(1.11,.05,2.67,.32,.20),
            (1.36,.11,2.88,.25,.15),(1.65,.19,3.15,.14,.09),
            (1.86,.27,3.39,.008,.01)],side),skin),
    ])
parts.extend([
    oval('Flattened nose bridge', (0,-.88,2.79), (.24,.37,.40)),
    oval('Broad nose tip', (0,-1.12,2.56), (.36,.39,.21)),
])
for side in [-1,1]:
    parts.append(oval('Nose wing', (.265*side,-1.11,2.49), (.19,.29,.145)))
head = fuse(parts,'01 | Head and neck sculpt',.024)

for side in [-1,1]:
    carve(head,oval('Eye socket cutter',(.48*side,-.98,2.835),(.35,.26,.145),angle=-.22*side))
    carve(head,oval('Nostril cutter',(.236*side,-1.364,2.475),(.106,.12,.062),angle=-.31*side))
    carve(head,tube('Ear bowl cutter',mirrored([
        (1.04,-.13,2.64,.04,.10),(1.19,-.13,2.72,.15,.18),
        (1.39,-.02,2.91,.17,.15),(1.63,.11,3.14,.08,.095),
        (1.76,.19,3.28,.005,.025)],side),skin))

for side in [-1,1]:
    oval('Eye', (.47*side,-.84,2.831), (.242,.173,.108), eye, -.20*side)
    oval('Amber iris', (.431*side,-1.009,2.839), (.061,.019,.058), amber)
    oval('Pupil', (.431*side,-1.025,2.839), (.027,.008,.036), pupil)
    for lid in [
        [(.245,-.969,2.803,.019,.020),(.39,-1.003,2.866,.031,.025),(.57,-.981,2.903,.037,.027),(.702,-.9,2.885,.013,.014)],
        [(.245,-.969,2.803,.015,.016),(.39,-.994,2.778,.028,.028),(.58,-.963,2.799,.039,.029),(.702,-.9,2.885,.012,.012)],
    ]:
        tube('Sculpted eyelid',mirrored(lid,side),skin)
    tube('Inner ear fold',mirrored([
        (1.025,-.133,2.56,.045,.037),(1.17,-.087,2.63,.066,.041),
        (1.25,-.055,2.79,.044,.031),(1.52,.072,3.04,.021,.023)],side),skin)
    tube('Lower upward tusk',mirrored([
        (.50,-1.12,2.02,.155,.145),(.61,-1.19,2.13,.169,.147),
        (.73,-1.20,2.32,.124,.106),(.775,-1.17,2.51,.062,.058),
        (.735,-1.13,2.67,.003,.003)],side),ivory,24)
    tube('Downturned mouth corner',mirrored([
        (.55,-1.15,2.19,.017,.019),(.66,-1.085,2.16,.032,.023),
        (.76,-.973,2.09,.014,.018)],side),crease)
    tube('Upper lip',mirrored([
        (0,-1.255,2.255,.072,.062),(.21,-1.255,2.27,.065,.065),
        (.45,-1.18,2.24,.062,.06),(.64,-1.05,2.165,.036,.035)],side),skin)
    tube('Lower lip',mirrored([
        (0,-1.23,2.12,.08,.059),(.22,-1.245,2.124,.067,.055),
        (.43,-1.18,2.104,.060,.054),(.60,-1.08,2.068,.034,.033)],side),skin)
tube('Closed mouth line',[
    (-.59,-1.15,2.171,.015,.02),(-.32,-1.285,2.19,.019,.023),
    (0,-1.327,2.189,.02,.023),(.32,-1.285,2.19,.019,.023),
    (.59,-1.15,2.171,.015,.02)],crease)

beard_parts=[oval('Chin beard', (0,-.91,1.56), (.64,.48,.30), beard),
             oval('Under jaw beard', (0,-.50,1.55), (.68,.58,.28), beard)]
for side in [-1,1]:
    beard_parts.append(tube('Beard along jaw',mirrored([
        (.86,-.25,2.53,.051,.064),(.91,-.38,2.29,.11,.14),
        (.85,-.60,1.94,.17,.20),(.63,-.80,1.68,.19,.22),
        (.30,-.91,1.52,.18,.26)],side),beard))
    beard_parts.append(oval('Lower cheek beard',(.66*side,-.66,1.79),(.30,.37,.28),beard))
facial_hair=fuse(beard_parts,'02 | Beard mass',.019)

def surface_mark(name, obj, xz, mat, width, offset):
    points=[]
    # Project from the front so detail follows the sculpt surface.
    inverse=obj.matrix_world.inverted()
    for i in range(len(xz)-1):
        for step in range(8):
            t=step/8
            x=xz[i][0]*(1-t)+xz[i+1][0]*t
            z=xz[i][1]*(1-t)+xz[i+1][1]*t
            hit,loc,normal,_=obj.ray_cast(inverse@Vector((x,-4,z)),Vector((0,1,0)))
            if hit:
                p=obj.matrix_world@loc
                taper = min(1,.35+(i*8+step)*.24,.35+((len(xz)-1)*8-i*8-step)*.24)
                points.append((p.x,p.y-offset,p.z,width*taper,width*taper))
    if len(points)>2:
        tube(name,points,mat,8)

surface_mark('Diagonal healed forehead scar',head,[(-.35,3.79),(-.26,3.63),(-.30,3.50),(-.48,3.24),(-.54,3.12)],scar,.015,.002)
surface_mark('Scar continuation on cheek',head,[(-.53,2.73),(-.58,2.65),(-.65,2.56),(-.68,2.50)],scar,.010,.001)
for i in range(-8,9):
    x=i*.068
    top=1.77+abs(x)*.10
    bottom=1.31+abs(x)*.33
    surface_mark('Beard direction',facial_hair,[(x*1.12,top),(x*1.02,(top+bottom)/2),(x*.90,bottom)],ear_shadow,.009,.001)

scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.02
scene['Reference']='Commanding expression on Zoth Trueblood Orc Character Reference Sheet'
scene['Stage']='Editable first-pass sculpt. Eyes, lips, tusks and beard are separate for iteration.'
ref=bpy.data.images.load(str(root/'References'/'Zoth Trueblood Orc Character Reference Sheet.png'))
ref.pack()
ref.use_fake_user=True

def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

target=(0,-.10,2.15)
bpy.ops.object.camera_add(location=(6.9,-12,4.1))
camera=bpy.context.object
camera.name='Review camera'
aim(camera,target)
camera.data.type='ORTHO'
camera.data.ortho_scale=4.75
scene.camera=camera

def light(name, location, energy, color, size):
    bpy.ops.object.light_add(type='AREA', location=location)
    obj=bpy.context.object
    obj.name=name
    obj.data.energy=energy
    obj.data.color=color
    obj.data.shape='DISK'
    obj.data.size=size
    aim(obj,target)

light('Key',(-4,-6,7),850,(1,.84,.67),4)
light('Fill',(5,-3,4),500,(.67,.78,1),4)
light('Rim',(1,4,6),1050,(1,.72,.44),3)
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.085,.095,.12,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.45
scene.render.engine='CYCLES'
scene.cycles.samples=16
scene.cycles.use_denoising=True
scene.render.resolution_x=680
scene.render.resolution_y=760
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'

bpy.ops.object.select_all(action='DESELECT')
head.select_set(True)
bpy.context.view_layer.objects.active=head
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.overlay.show_extras=False
        space.overlay.show_floor=False
        space.overlay.show_axis_x=False
        space.overlay.show_axis_y=False
        space.shading.color_type='MATERIAL'
        space.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
        space.region_3d.view_location=target
        space.region_3d.view_distance=6.4
        space.region_3d.view_perspective='ORTHO'

scene.render.filepath=str(output/'Zoth Head - Commanding.png')
bpy.ops.wm.save_as_mainfile(filepath=str(output/'Zoth Head - Commanding.blend'))
bpy.ops.render.render(write_still=True)
camera.location=(0,-13,2.15)
aim(camera,target)
scene.render.filepath=str(output/'Zoth Head - Front.png')
bpy.ops.render.render(write_still=True)
