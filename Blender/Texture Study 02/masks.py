from pathlib import Path
import numpy as np,sys
from PIL import Image
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'Texture Study 01'))
from geometry import raster,uv,p,f,nd
src=np.asarray(Image.open(root.parent/'Texture Study 01'/'Zoth Skin.png').convert('RGB'))
skin=~np.all(src==[54,50,52],axis=2)
h,w=skin.shape
head=np.full((h,w),-1,'f')
for y,x,k,b in raster((uv*[1,-1]+[0,1])*[w,h]-.5,w,h):
    z=(p[f[k],2]*b).sum(1)
    head[y,x]=np.clip((z-1.40)/.145,0,1)
empty=head<0
near=nd.distance_transform_edt(empty,return_distances=False,return_indices=True)
head[empty]=head[near[0][empty],near[1][empty]]
np.savez_compressed(root/'masks.npz',skin=skin,head=head)
