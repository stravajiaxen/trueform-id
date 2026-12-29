import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from adapter import *
assert Path(bpy.data.filepath).resolve()==parent
sub.show_viewport=False
rest,pose=pair()
f=cage()
mat=maps()
pin=np.zeros(len(rest))
for i in range(5413,5771):
    if base[i,0]<-.055:
        j=np.argmin(((base-base[i]*[-1,1,1])**2).sum(1))
        pin[i]=pin[j]=1
np.savez(folder/'mesh.npz',rest=rest,pose=pose,base=base[:len(rest)],mask=mask[:len(rest)],faces=f,ear=pin,**mat)
print('scale',rest.max(0),pose.max(0),len(f))

