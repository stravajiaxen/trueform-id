import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from adapter import *
"""Measure the posed response of the existing regional basis at review subdivision."""
from regional_fit import fields
prior=np.load(folder/'mesh.npz')
cfg=read(folder/'evidence.json')
assert Path(bpy.data.filepath).resolve()==parent
x,y,z=base[:13380].T
# Bound the scalp in the neutral mesh. Keep ears, face, throat and the shoulder girdle fixed.
rear=smooth((y+.044)/.052)*smooth((.075-abs(x))/.031)
upper=smooth((z-1.583)/.055)*smooth((y+.155)/.041)
common=(1-prior['ear'])*np.maximum(rear,upper)
sub.levels=1
sub.show_viewport=True
attr=head.data.attributes.new('Review pinna','FLOAT','POINT')
attr.data.foreach_set('value',np.pad(prior['ear'],(0,len(base)-13380)).astype('f'))
origin=points()
mesh=head.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
edges=np.empty((len(mesh.edges),2),np.int32)
mesh.edges.foreach_get('vertices',edges.ravel())
ear=np.empty(len(origin),'f')
mesh.attributes[attr.name].data.foreach_get('value',ear)
use=(origin[:,2]>1.448)&(ear<.15)
ids=np.flatnonzero(use)
edges=np.searchsorted(ids,edges[use[edges].all(1)])
head.data.attributes.remove(attr)
k=head.shape_key_add(name='Probe',from_mix=False)
k.value=1
# Symmetric kernels spaced over the editable band in template coordinates.
centers=[]
for i in np.argsort(-z):
    if x[i]<0 or z[i]<1.476 or common[i]<.16:continue
    if all(np.linalg.norm(base[i]-c)>.029 for c in centers):centers.append(base[i])
widths=np.array([.030 if c[2]>1.62 else .044 for c in centers])
print('Basis',len(centers),len(ids),flush=True)
for band in ('locked','transition'):
    lo,hi=cfg[band]
    influence=common*smooth((z-lo)/(hi-lo))
    active=np.flatnonzero(influence>0)
    mat=fields(base[active],np.array(centers),widths)
    basis=np.zeros((len(active),3,len(centers)*3))
    for j in range(3):
        basis[:,j,j::3]=mat[:,:,j]*influence[active,None]
    basis=basis[:,:,np.abs(basis).max(axis=(0,1))>1e-6]
    response=[]
    for delta in basis.transpose(2,0,1):
        q=base.copy()
        q[active]+=.01*delta
        k.data.foreach_set('co',q.astype('f').ravel())
        head.data.update()
        response.append((points()[ids]-origin[ids])/.01)
    response=np.stack(response,axis=-1)
    print(band,basis.shape,response.shape,np.abs(response).max(),flush=True)
    np.savez(folder/(band+'.npz'),A=response,edges=edges,p=origin[ids],basis=basis,active=active,influence=influence)

