from pathlib import Path
import sys,numpy as np
from PIL import Image
d=Path(__file__).resolve().parent
art=d.parent/'Commanding Alignment'
sys.path.append(str(art/'.fit_deps'))
from scipy import ndimage as nd
data=np.load(d/'mesh.npz')
p,n,f,uv=[data[k] for k in ['p','n','f','uv']]
cams=data.files[4:]
def raster(t,w,h):
    # Integer pixel centres, bounded batches of barycentric samples.
    lo=np.maximum(np.ceil(t.min(1)).astype(int),0)
    hi=np.minimum(np.floor(t.max(1)).astype(int),[w-1,h-1])
    size=(hi-lo+1).clip(0)
    count=size.prod(1)
    for ids in np.array_split(np.flatnonzero(count),max(1,int(count.sum()/300000))):
        c=count[ids]
        k=np.repeat(ids,c)
        q=np.arange(len(k))-np.repeat(c.cumsum()-c,c)
        x,y=lo[k].T
        x+=q%size[k,0]
        y+=q//size[k,0]
        a,b,g=t[k].transpose(1,2,0)
        u,v=b-a
        i,j=g-a
        r,s=x-a[0],y-a[1]
        det=u*j-v*i
        with np.errstate(invalid='ignore',divide='ignore'):
            l=(r*j-s*i)/det
            m=(s*u-r*v)/det
        ok=(l>=0)&(m>=0)&(l+m<=1)
        yield y[ok],x[ok],k[ok],np.stack([1-l-m,l,m],1)[ok].astype('f')
def project(a,pts,w,h):
    return (pts@a[:2,:3].T+a[:2,3]+[1,-1])*[w/2,-h/2]-.5
def depth(a,w,h):
    z=np.full((h,w),-10.,'f')
    axis=-a[2,:3]/np.linalg.norm(a[2,:3])
    t=project(a,p,w,h)[f]
    dist=p@axis
    for y,x,k,b in raster(t,w,h):
        np.maximum.at(z,(y,x),(b*dist[f[k]]).sum(1))
    return z,axis
if __name__=='__main__':
    for j,name in enumerate(cams):
        w,h=(501,585) if j>2 else (768,1024)
        z,axis=depth(data[name],w,h)
        np.save(d/f'z{j}.npy',z)
        if j>2:
            im=Image.open(d.parent/'Body-First Study 07 - Beard'/('front.png' if j==3 else 'side.png')).resize((w,h))
            im.save(d/f'check{j}.png')
    a=np.zeros((1024,1024),np.uint8)
    for y,x,k,b in raster((uv*[1,-1]+[0,1])*1024-.5,1024,1024):
        np.add.at(a,(y,x),1)
    print(np.unique(a,return_counts=True))
    Image.fromarray(a.clip(0,2)*120).resize((512,512)).save(d/'uv.png')
