"""Compare complete orthographic mesh projections and foreground masks at pixel centers."""
import numpy as np


class Silhouette:
    def __init__(self, faces):
        self.faces=np.asarray(faces,dtype=int)
        directed=np.concatenate((faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]))
        self.edges,self.index=np.unique(np.sort(directed,axis=1),return_inverse=True,axis=0)
        self.sign=np.where(directed[:,0]<directed[:,1],1,-1)

    def render(self,xy,shape):
        """Scan convert the oriented boundary of all projected front-facing triangles."""
        height,width=shape
        a,b,c=xy[self.faces].transpose(1,0,2)
        ab,ac=b-a,c-a
        front=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]>0
        weights=np.bincount(self.index.ravel(),weights=self.sign*np.tile(front,3),minlength=len(self.edges))
        ids=np.flatnonzero(weights)
        top,bot=xy[self.edges[ids]].transpose(1,0,2)
        dy=bot[:,1]-top[:,1]
        start=np.ceil(np.minimum(top[:,1],bot[:,1])-.5).astype(int).clip(0,height)
        stop=np.ceil(np.maximum(top[:,1],bot[:,1])-.5).astype(int).clip(0,height)
        count=stop-start
        k=np.repeat(np.arange(len(ids)),count)
        y=np.arange(len(k))+np.repeat(start-count.cumsum()+count,count)
        x=top[k,0]+(y+.5-top[k,1])*(bot[k,0]-top[k,0])/dy[k]
        column=np.ceil(x-.5).astype(int).clip(0,width)
        steps=np.bincount(y*(width+1)+column,weights=(np.sign(dy)*weights[ids])[k],
                          minlength=height*(width+1)).reshape(height,width+1)
        return np.cumsum(steps[:,:width],axis=1)!=0


class MaskView:
    def __init__(self,mask,image_size,long_edge=384):
        h,w=mask.shape
        ratio=min(1,long_edge/max(w,h))
        width,height=max(1,round(w*ratio)),max(1,round(h*ratio))
        x=((np.arange(width)+.5)*w/width).astype(int)
        y=((np.arange(height)+.5)*h/height).astype(int)
        self.target=mask[np.ix_(y,x)].astype(bool)
        self.scale=np.array([width,height])/image_size

    def compare(self,renderer,xy):
        projected=renderer.render(xy*self.scale,self.target.shape)
        intersection=np.count_nonzero(self.target & projected)
        union=np.count_nonzero(self.target | projected)
        return intersection/max(1,union),projected
