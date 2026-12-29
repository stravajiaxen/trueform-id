from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from transfer_common import *
assert Path(bpy.data.filepath).resolve()==source
manifest=read(old/'inspector.json')
defs=manifest['parameters']
mapping=ShapeKeyBindings(defs,keys)
assert len(defs)==85
with bpy.data.libraries.load(str(old/'Zoth review head.blend')) as (_,lib):
    lib.objects=['Zoth MPFB']
donor=lib.objects[0]
dk=donor.data.shape_keys.key_blocks
assert len(donor.data.polygons)==len(head.data.polygons)
assert all(tuple(a.vertices)==tuple(b.vertices) for a,b in zip(donor.data.polygons,head.data.polygons))
offset=base-coords(dk[0].data)
print('offset spread',np.ptp(offset,axis=0),'jaw',base[[895,915,5165,5217]],mask[[895,915,5165,5217]],flush=True)
sub.show_viewport=False
p=points()
f=cage()
fixed={k.name:k.value for k in keys}
scale=read(r1/'results.json')['registration_scale']
extra=[]
for k in dk:
    n=k.name
    if n not in mapping.names and (not k.value or n.startswith(('$','Basis','head-','neck-'))):continue
    d=(coords(k.data)-coords(k.relative_key.data))*scale
    if abs(d*mask[:,None]).max()<1e-8:
        assert n not in mapping.names,n
        continue
    new=add(n,d)
    new.slider_max=k.slider_max
    if n not in mapping.names:extra.append(n)
    assert abs(coords(new.data)-base).max()>1e-8,n
print('extra',extra,flush=True)
assert not mapping.names-set(keys.keys())
print('restore',abs(points()-p).max(),[(k.name,k.value) for k in keys if k.name not in fixed and k.value],flush=True)
assert abs(points()-p).max()<1e-6
v=np.array([row['optimized'] for row in defs])
# Test the actual deformation path. Ear surfaces can rotate over 90 degrees
# between human and pointed forms without folding over at any step.
history=[]
def set_factor(value):
    for name in extra: keys[name].value=dk[name].value*value
    mapping.apply(v*value)
    return points()
raw=geometry(p,set_factor(1.),f)
prev=p
factor=0
for step in range(1,21):
    q=set_factor(step/20)
    status=geometry(prev,q,f)
    status['new']=len(crossings(q,f)-crossings(p,f))
    history.append(dict(factor=step/20,**status))
    if any(status.values()): break
    prev=q
    factor=step/20
assert factor>0
factor=min(factor,.70)
q=set_factor(factor)
status=geometry(p,q,f)
print('Path',history,'selected',factor,status,flush=True)
assert status['new']==status['protected']==0
mapping.verify(v*factor,fixed)
assert np.allclose(list(mapping.read().values()),v*factor)
for name in mapping.names|set(extra):
    assert np.array_equal(coords(keys[name].data)[mask==0],base[mask==0])
np.savez(here/'baseline.npz',p=p,f=f,donor_basis=coords(dk[0].data))
write('transfer.json',dict(controls=len(defs),endpoints=len(mapping.names),support=extra,factor=factor,checks=status,raw=raw,path=history,source=digest(source),donor=digest(old/'Zoth review head.blend'),fixed=fixed))
bpy.data.objects.remove(donor,do_unlink=True)
sub.show_viewport=True
save('Transferred.blend')
