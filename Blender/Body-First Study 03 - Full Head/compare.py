from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from transfer_common import *
from mathutils import Matrix
from observations import error
from collections import defaultdict
archive=read(ref/'inspector.json')
rows=archive['observations']
prior=np.load(here/'baseline.npz')
data=read(here/'transfer.json')
assert data['source']==digest(source)
facial=ShapeKeyBindings(read(old/'inspector.json')['parameters'],keys)
fitted=facial.read()
assert len(fitted)==85
for n,value in data['fixed'].items():
    if not n.startswith('Head study · '):assert keys[n].value==value,n
def append(path,name):
    with bpy.data.libraries.load(str(path)) as (_,lib):
        lib.objects=[name]
    obj=lib.objects[0]
    scene.collection.objects.link(obj)
    return obj
# Compare both skins with the exact similarity used to place the close-up cameras.
donor=append(ref/'Zoth review head.blend','Zoth MPFB')
donor.modifiers['Review subdivision'].levels=2
tagname='profile' if '--profile' in sys.argv else 'fit'
stages={tagname:head,'study07':donor}
assert keys['Facial cage clearance'].value==1
for tag,path in [('skull',source),('transfer',here/'Transferred.blend'),('orbit',here/'Full head.blend')]:
    o=append(path,head.name)
    scene.collection.objects.link(o.parent)
    stages[tag]=o
    o.modifiers['Head review subdivision'].levels=2
skull=stages['skull']
ss=skull.modifiers['Head review subdivision']
ss.show_viewport=False
sub.show_viewport=False
bpy.context.view_layer.update()
assert all(np.allclose(b.matrix_basis,skull.parent.pose.bones[b.name].matrix_basis,atol=1e-6) and np.allclose(b.bone.matrix_local,skull.parent.data.bones[b.name].matrix_local,atol=1e-6) for b in rig.pose.bones)
assert np.allclose(skull.matrix_world,head.matrix_world)
assert np.allclose(points(skull),prior['p'],atol=1e-6)
checks={}
for mode in ['REST','POSE']:
    rig.data.pose_position=skull.parent.data.pose_position=mode
    left,right=points(skull),points()
    ck=geometry(left,right,prior['f'])
    checks[mode]=ck
    normals0=normals(left,prior['f'])
    indices=(normals0*normals(right,prior['f'])).sum(1)<0
    ck['rotation_vertices']=prior['f'][indices].tolist()
    ratio=lambda pts:np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1)
    ck['min_area_ratio']=float((ratio(right[prior['f']])/np.maximum(1e-15,ratio(left[prior['f']]))).min())
    print('CHECK',mode,ck,flush=True)
    assert ck['protected']<1e-6 and not ck['new'] and not ck['flips']
    if mode=='POSE':
        mesh=head.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        allfaces=np.array([t.vertices[:] for t in mesh.loop_triangles])
        ck['all_new']=len(crossings(right,allfaces)-crossings(left,allfaces))
for n in keys.keys():
    if n.startswith('Head study · '):skull.data.shape_keys.key_blocks[n].value=0.
anchors=(base[:13380,2]>1.57)&(base[:13380,1]>-.12)
a,b=prior['donor_basis'][:13380][anchors],points(skull)[anchors]
u,s,vt=np.linalg.svd((a-a.mean(0)).T@(b-b.mean(0)))
scale=s.sum()/np.sum((a-a.mean(0))**2)
assert abs(scale-read(r1/'results.json')['registration_scale'])<1e-5
rot=scale*(u@vt).T
T=np.eye(4);T[:3,:3]=rot;T[:3,3]=b.mean(0)-rot@a.mean(0)
donor.matrix_world=head.matrix_world@Matrix(T)
for n in keys.keys():
    if n.startswith('Head study · '):skull.data.shape_keys.key_blocks[n].value=data['fixed'][n]
ss.show_viewport=sub.show_viewport=True
sub.levels=2
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=501,585,100
cams={v:scene.objects['Head close-up · '+v] for v in views}
donorcams={}
for view,c in cams.items():
    clone=c.copy()
    scene.collection.objects.link(clone)
    dx,dy=read(r1/'results.json')['head_cameras'][view]['pan_px']
    clone.location+=c.matrix_world.to_3x3()@Vector((dx,-dy,0))*(c.data.ortho_scale/585)
    donorcams[view]=clone
bpy.context.view_layer.update()
def project(p,v,cameras):
    def uv(x):
        q=world_to_camera_view(scene,cameras[v],Vector(x))
        return np.array([501*q.x,585*(1-q.y)])
    origin=uv([0,0,0])
    return p@np.array([uv(x)-origin for x in np.eye(3)])+origin
def stats(m):
    bins=defaultdict(list)
    for o in rows:
        e=error(o,m[o['id']])
        v=o['view']
        group=o['region']
        bins[group].append(e)
        bins[v+'/'+group].append(e)
        if o['kind']=='image_landmark':
            bins[v].append(e)
            bins['all'].append(e)
    return {n:float(np.mean(arr)) for n,arr in bins.items()}
results={}
measurements={}
for tag,o in stages.items():
    q=points(o)
    t=np.array(o.matrix_world)
    q=q@t[:3,:3].T+t[:3,3]
    m={}
    for v in views:
        xy=project(q,v,donorcams if tag=="study07" else cams)
        for row in rows:
            if row['view']!=v:continue
            if row['kind']=='image_landmark':val=xy[row['vertex']].tolist()
            else:
                ix=np.abs(xy[:,0]-row['sample_x'])<=2.5
                val=float(xy[ix,1].min())
            m[row['id']]=val
    results[tag]=stats(m)
    measurements[tag]=m
    print(tag,results[tag]['all'],flush=True)
results['archived07']=stats({r['id']:r['measurements']['review_model'] for r in rows})
print('reference replay',results['study07']['all'],results['archived07']['all'],flush=True)
assert abs(results['study07']['all']-results['archived07']['all'])<.05
assert checks['POSE']['all_new']==0
write('profile-comparison.json' if tagname=='profile' else 'comparison.json',dict(metrics=results,checks=checks,controls=fitted,registration=T,measurements=measurements))
if '--check-only' in sys.argv:sys.exit(0)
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
for o in stages.values():
    o.data.materials.clear()
    o.data.materials.append(mat)
    for poly in o.data.polygons:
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
for tag in [tagname,'study07','skull']:
    for k,o in stages.items():o.hide_render=k!=tag
    if "--fit-only" in sys.argv and tag!=tagname: continue
    if "--reference-only" in sys.argv and tag!="study07": continue
    for v,cam in (donorcams if tag=="study07" else cams).items():
        scene.camera=cam
        scene.render.filepath=str(here/f'{tag}-{v}.png')
        bpy.ops.render.render(write_still=True)

