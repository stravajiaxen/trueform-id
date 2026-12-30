"""Lock the portrait framing on the incoming body, then measure shape with fixed cameras."""
import numpy as np
from silhouette import MaskView

MASK_WEIGHT=200.

class Portrait:
    def __init__(self,base,marks,view,mask,image_size,renderer):
        h,w=mask.shape
        self.mask=MaskView(mask,image_size)
        self.renderer=renderer
        self.axes=np.array([[1,0,0] if view=="front" else [0,-1,0],[0,0,-1]],float)
        self.ids=list(map(int,marks))
        observed=np.array([p[:2] for p in marks.values()])
        top=np.flatnonzero(mask.any(axis=1))[0]
        crown=np.array([np.median(np.flatnonzero(mask[top])),top])*np.array(image_size)/[w,h]
        target=np.vstack([observed,crown])
        raw=base@self.axes.T
        crest=raw[:,1].min()
        source=np.vstack([raw[self.ids],[np.median(raw[raw[:,1]<crest+.002,0]),crest]])
        self.unit=max(2,np.ptp(target[:,1])*.035)
        centered=source-source.mean(axis=0)
        self.scale=np.sum(centered*(target-target.mean(axis=0)))/max(np.sum(centered**2),1e-9)
        self.offset=target.mean(axis=0)-self.scale*source.mean(axis=0)
        self.target=observed
        # Adjust framing once using both observed points and the full foreground.
        def frame_cost():
            xy=self.project(base)
            return np.sum(((xy[self.ids]-observed)/self.unit)**2)+MASK_WEIGHT*(1-self.mask.compare(renderer,xy)[0])
        best=frame_cost()
        for fraction in (.025,.012,.006):
            for axis in range(3):
                saved_scale,saved_offset=self.scale,self.offset.copy()
                chosen=(saved_scale,saved_offset)
                for sign in (-1,1):
                    self.scale,self.offset=saved_scale,saved_offset.copy()
                    if axis==2:
                        self.scale*=1+sign*fraction
                        self.offset+=(saved_scale-self.scale)*source.mean(axis=0)
                    else:
                        self.offset[axis]+=sign*fraction*image_size[axis]
                    score=frame_cost()
                    if score<best:
                        best,chosen=score,(self.scale,self.offset.copy())
                self.scale,self.offset=chosen
        self.before=self.mask.compare(renderer,self.project(base))
    def project(self,points):
        return (points@self.axes.T)*self.scale+self.offset
    def residual(self,points):
        xy=self.project(points)
        iou,_=self.mask.compare(self.renderer,xy)
        return [*((xy[self.ids]-self.target)/self.unit).ravel(),np.sqrt(MASK_WEIGHT*(1-iou))]
