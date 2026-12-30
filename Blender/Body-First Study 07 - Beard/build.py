from pathlib import Path
import sys
work=Path(__file__).resolve().parent
sys.path.insert(0,str(work.parent/'Body-First Study 06 - Eyes and Tusks'))
from attach import *
model=work/'Unarmored Zoth.blend'

from beard_fit import weights,surface,grow
assert Path(bpy.data.filepath)==result
recipe=read(work/'recipe.json')
old=dict(np.load(work/'donor.npz'))
state=sub.levels,sub.show_viewport
sub.show_viewport=True
sub.levels=2
rig.data.pose_position='REST'
p,f=mesh(head)
assert p.shape==old['skin'].shape
# Preserve the donor's diagonal when the two quad tessellations differ.
tri=old['faces']
tri=tri[(old['skin'][tri,2]>.55).all(1)]
tree=bvh(old['skin'],tri)
ids=[]
hits=[]
for root in old['roots']:
    pt,_,i,d=tree.find_nearest(root)
    assert d<.001
    ids.append(i)
    hits.append(pt)
faces=tri[ids]
bary=weights(old['skin'][faces].astype(float),np.array(hits))
assert np.isfinite(bary).all()
approx,_=surface(p[faces],bary)
tree=bvh(p,f[(p[f,2]>1.43).any(1)])
hits=[tree.find_nearest(x) for x in approx]
assert max(x[3] for x in hits)<.0005
roots=np.array([x[0] for x in hits])
norm=np.array([x[1] for x in hits])
cov=recipe['coverage']
chin=roots[roots[:,2]<roots[:,2].min()+cov['chin_band']].mean(0)
chin[0]=0
print('bounds',roots.min(0),roots.max(0),'chin',chin,flush=True)
if 'band' in cov:
    from beard_fit import band_roots
    rig.data.pose_position='POSE'
    bpy.context.view_layer.update()
    deform=rig.pose.bones['head'].matrix@rig.data.bones['head'].matrix_local.inverted()
    proj=np.array(deform).T@maps()['side']
    rig.data.pose_position='REST'
    bpy.context.view_layer.update()
    extra,w=band_roots(p,f,proj,cov)
    added,n=surface(p[extra],w)
    print('added',len(extra),flush=True)
    faces=np.vstack([faces,extra])
    bary=np.vstack([bary,w])
    roots=np.vstack([roots,added])
    norm=np.vstack([norm,n])
points7,radii=grow(roots,norm,chin,recipe['style'])
keep=np.random.default_rng(cov['seed']).random(len(roots))<cov['density']
for name in recipe['obstacles']:
    v,t=body_coords(scene.objects[name])
    obstacle=bvh(v,t)
    near=np.flatnonzero(keep&(((points7>v.min(0)-.01)&(points7<v.max(0)+.01)).all(2).any(1)))
    for i in near:
        for pt in points7[i]:
            hit,n,_,d=obstacle.find_nearest(pt)
            if d<recipe['clearance'] or (Vector(pt)-hit).dot(n)<0:
                keep[i]=False
                break
if '--export-groom' in sys.argv:
    # Capture the population before trimming. The growth RNG consumes one
    # row per candidate, even for a strand later removed at an obstacle.
    target=Path(sys.argv[sys.argv.index('--export-groom')+1])
    with target.open('xb') as stream:
        np.savez(stream,roots=roots,norm=norm,chin=chin,keep=keep)
    print('Exported groom recipe',len(roots),int(keep.sum()),flush=True)
    sys.exit(0)
points7,radii=points7[keep],radii[keep]
print('retained',len(points7),flush=True)
hair=bpy.data.hair_curves.new('Beard | tapered strands')
hair.add_curves([6]*len(points7))
hair.attributes['position'].data.foreach_set('vector',points7.astype('f').ravel())
hair.attributes.new('radius','FLOAT','POINT').data.foreach_set('value',radii.astype('f').ravel())
obj=bpy.data.objects.new('Beard',hair)
scene.collection.objects.link(obj)
bind(obj,'head',Matrix.Identity(4))
with bpy.data.libraries.load(str(donor),link=False) as (_,out):
    out.materials=[recipe['material']]
hair.materials.append(out.materials[0])
obj['recipe']=json.dumps(recipe)
rig.data.pose_position='POSE'
sub.levels,sub.show_viewport=state
bpy.context.view_layer.update()
np.savez(work/'anchors.npz',roots=roots[keep],norm=norm[keep],faces=faces[keep],weights=bary[keep])
bpy.ops.wm.save_as_mainfile(filepath=str(model),copy=True)
