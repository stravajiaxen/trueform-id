from pathlib import Path
import sys,json
folder=Path(__file__).resolve().parent
cfg=json.loads((folder/'settings.json').read_text())
sys.path.insert(0,str(folder.parent/cfg['source']))
from transfer_common import *
dest=Path(bpy.data.filepath).parent
assert dest.parent==folder
def camera_data():
    return {o.name:(np.array(o.matrix_world),o.data.ortho_scale) for o in bpy.context.scene.objects if o.type=='CAMERA'}
def skeleton(obj):
    return np.array([[np.array(b.matrix_basis),np.array(b.bone.matrix_local)] for b in obj.pose.bones])
def state(obj,arm):
    obj.modifiers['Head review subdivision'].show_viewport=False
    arm.data.pose_position='REST'
    r=points(obj)
    arm.data.pose_position='POSE'
    p=points(obj)
    return r,p
def check():
    model=Path(bpy.data.filepath)
    values={k.name:k.value for k in keys}
    subs=read(dest/'final.json')
    assert subs['source_sha256']==digest(here/cfg['input'])
    cams=camera_data()
    bones=skeleton(rig)
    fitted=state(head,rig)
    faces=cage()
    for k in keys:
        if k.name.startswith('Regional · '): k.value=0
    reverted=state(head,rig)
    report={}
    for label,path in [('profile',here/cfg['input']),('release',source)]:
        bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
        sc=bpy.context.scene
        obj=sc.objects['Body-first MPFB base']
        arm=sc.objects['MPFB pose rig']
        original=state(obj,arm)
        assert np.allclose(skeleton(arm),bones,rtol=0,atol=1e-6)
        if label=='profile':
            assert all(values[k.name]==k.value for k in obj.data.shape_keys.key_blocks)
            assert all(np.max(abs(a-b))<1e-6 for a,b in zip(reverted,original))
        for name,(m,scale) in camera_data().items():
            assert np.allclose(m,cams[name][0],atol=1e-6,rtol=0) and scale==cams[name][1]
        report[label]=[geometry(p,q,faces) for p,q in zip(original,fitted)]
        print(label,report[label],flush=True)
    report.update(cameras=len(cams),bones=len(bones),sha256=digest(model))
    (dest/'checks.json').write_text(json.dumps(report,indent=2))
if '--verify' in sys.argv:
    check()
else:
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=501,585,100
    scene.render.engine='CYCLES'
    scene.cycles.samples=8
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
        lamp.energy=power;lamp.size=.42
        light=bpy.data.objects.new('Light',lamp)
        scene.collection.objects.link(light)
        light.location=center+Vector(offset)
        light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
    for v in views:
        scene.camera=scene.objects['Head close-up · '+v]
        scene.render.filepath=str(dest/f'{v}.png')
        bpy.ops.render.render(write_still=True)
