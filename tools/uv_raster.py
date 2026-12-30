"""Barycentric samples at integer pixel centers, in bounded batches."""
import numpy as np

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
