"""Bake the visible reference colors into the fitted character's existing UV layout."""
import sys
from pathlib import Path
from contextlib import nullcontext

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.interpolate import RBFInterpolator

from workflow import ROOT,read,write
sys.path.insert(0,str(ROOT/"tools"))
from uv_raster import raster

SIZE=2048


def sample(im,x,y):
    return ndimage.map_coordinates(im,[y,x],order=1,mode="constant",prefilter=False)


def intervals(row):
    edges=np.flatnonzero(np.diff(np.r_[0,row,0].astype(int)))
    return edges.reshape(-1,2)


def registration(model,target,pins):
    """Match spans along each row, then correct internal features from corresponding landmarks."""
    h,w=target.shape
    yy,xx=np.indices((h,w),dtype="f")
    dx=np.zeros_like(xx)
    a=np.flatnonzero(model.any(axis=1))
    b=np.flatnonzero(target.any(axis=1))
    if len(a)<2 or len(b)<2:
        return xx,yy
    # Endpoints anchor scale; observed facial and joint heights place internal details.
    pairs=[(a[0],b[0]),(a[-1],b[-1])]
    pairs.extend((y,v) for _,y,_,v in pins if a[0]<y<a[-1] and b[0]<v<b[-1])
    pairs.sort()
    ys,ts=np.array(pairs).T
    knots,starts,counts=np.unique(ys.round(),return_index=True,return_counts=True)
    dest=np.maximum.accumulate(np.add.reduceat(ts,starts)/counts)
    row_y=np.interp(np.arange(h),knots,dest)
    for y in a:
        ref=intervals(target[int(np.clip(round(row_y[y]),0,h-1))])
        src=intervals(model[y])
        if not len(ref):
            continue
        for j,(l,r) in enumerate(src):
            best=j if len(ref)==len(src) else np.argmin(abs(ref.mean(axis=1)-(l+r)*.5))
            ll,rr=ref[best]
            if len(ref)!=len(src) and rr-ll>1.7*(r-l):
                continue
            dx[y,l:r]=np.clip(np.linspace(ll-l,rr-r,r-l),-w*.09,w*.09)
    weight=cv2.GaussianBlur(model.astype("f"),(0,0),2)
    xx+=cv2.GaussianBlur(dx,(0,0),2)/np.maximum(.05,weight)
    yy[:]=row_y[:,None]
    if len(pins)>=3:
        coords=pins[:,:2]
        delta=pins[:,2:]-np.column_stack([sample(img,*coords.T) for img in (xx,yy)])
        anchors=np.array([[0,0],[w-1,0],[0,h-1],[w-1,h-1],[w/2,0],[w/2,h-1]])
        fit=RBFInterpolator(np.vstack((coords,anchors))/h,np.vstack((delta,np.zeros((6,2)))),
                            kernel="thin_plate_spline",smoothing=.0002)
        gy,gx=np.mgrid[0:h:complex(0,65),0:w:complex(0,65)]
        correction=fit(np.column_stack((gx.ravel(),gy.ravel()))/h).reshape(65,65,2)
        adjust=cv2.resize(correction.astype("f"),(w,h))
        xx+=adjust[:,:,0].clip(-.05*w,.05*w)
        yy+=adjust[:,:,1].clip(-.05*h,.05*h)
    return xx,yy


def portrait_registration(model,target,pins):
    """Use a smooth 2D warp across the face, including the eye and mouth openings."""
    h,w=model.shape
    a=np.flatnonzero(model.any(axis=1))
    b=np.flatnonzero(target.any(axis=1))
    pairs=list(pins)
    for t in np.linspace(.04,.98,15):
        y=int(a[0]+t*(a[-1]-a[0]))
        v=int(b[0]+t*(b[-1]-b[0]))
        src,dst=np.flatnonzero(model[y]),np.flatnonzero(target[v])
        if len(src) and len(dst):
            pairs.extend(((src[0],y,dst[0],v),(src[-1],y,dst[-1],v)))
    pairs=np.asarray(pairs)
    xy,delta=pairs[:,:2],pairs[:,2:]-pairs[:,:2]
    fit=RBFInterpolator(xy/h,delta,kernel="thin_plate_spline",smoothing=.00012)
    gy,gx=np.mgrid[0:h:65j,0:w:65j]
    shift=cv2.resize(fit(np.column_stack((gx.ravel(),gy.ravel()))/h).reshape(65,65,2).astype("f"),(w,h))
    yy,xx=np.indices((h,w),dtype="f")
    return xx+shift[:,:,0],yy+shift[:,:,1]


def eye_observations(rgb,slot,xy,detector):
    import mediapipe as mp
    if detector is None:
        return rgb,np.empty((0,4))
    result=detector.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(rgb)))
    if not result.face_landmarks:
        return rgb,np.empty((0,4))
    h,w=rgb.shape[:2]
    pts=np.array([(p.x*w,p.y*h) for p in result.face_landmarks[0]])
    eyelids=[([63,1,44],[133,159,145],[33,160,159,158,133,153,145,144])]
    if slot=="head-front":
        eyelids.append(([6847,6785,6828],[362,386,374],[263,387,386,385,362,380,374,373]))
    erased=np.zeros((h,w),"uint8")
    pairs=[]
    for verts,indices,outline in eyelids:
        pairs.extend(np.column_stack((xy[verts],pts[indices])))
        cv2.fillPoly(erased,[pts[outline].round().astype("int32")],255)
    erased=cv2.dilate(erased,np.ones((3,3),"uint8"))
    return cv2.inpaint(rgb,erased,3,cv2.INPAINT_TELEA),np.asarray(pairs)


def warp_rear(rgb, rear, front):
    """Pull rear pixels into mirrored front coordinates with one smooth interior field."""
    target=front[:,::-1].astype(bool)
    h,w=target.shape
    pairs=[]
    for y in range(0,h,max(4,h//70)):
        src,dst=intervals(rear[y]),intervals(target[y])
        if len(src)!=len(dst):
            continue
        for (a,b),(l,r) in zip(src,dst):
            if min(b-a,r-l)<4 or max(abs(a-l),abs(b-r))>.06*w:
                continue
            pairs.extend([(l,y,a-l),(r-1,y,b-r)])
    yy,xx=np.indices((h,w),dtype="f")
    field=np.zeros_like(xx)
    if len(pairs)>=6:
        pairs.extend([(x,y,0) for x in (0,w-1) for y in (0,h//2,h-1)])
        p=np.array(pairs)
        fit=RBFInterpolator(p[:,:2]/h,p[:,2],smoothing=.00004,kernel="thin_plate_spline")
        gy,gx=np.mgrid[0:h-1:97j,0:w-1:73j]
        field=cv2.resize(fit(np.column_stack((gx.ravel(),gy.ravel()))/h).reshape(gx.shape).astype("f"),(w,h),interpolation=cv2.INTER_CUBIC)
        # Preserve ordering along each row and bound the local stretch.
        field/=max(1.,float(np.abs(np.diff(field,axis=1)).max())/.65)
    mx=xx+field
    warped=cv2.remap(rear.astype("uint8"),mx,yy,cv2.INTER_NEAREST)
    def iou(mask):
        return np.count_nonzero(mask & target)/max(1,np.count_nonzero(mask | target))
    before,after=iou(rear),iou(warped)
    if after<before:
        mx=xx
        warped=rear
    # Warp valid pixels along with the artwork so background stays excluded.
    return cv2.remap(rgb,mx,yy,cv2.INTER_LINEAR),warped,mx,dict(before=before,after=iou(warped),min_horizontal_scale=float(np.diff(mx,axis=1).min()))


def source(folder,slot,data,mask,detector,front=None):
    h,w=mask.shape
    with Image.open(folder/(slot+".png")) as image:
        size=image.size
        rgb=np.asarray(image.convert("RGB").resize((w,h),Image.Resampling.LANCZOS))
    camera=data[slot].copy()*np.array([w/size[0],h/size[1]])[:,None]
    axis=np.cross(camera[1,:3],camera[0,:3])
    axis/=np.linalg.norm(axis)
    points,faces=data["p"],data["f"]
    xy=points@camera[:,:3].T+camera[:,3]
    depth=np.full((h,w),-1e4,"f")
    zp=points@axis
    for y,x,k,b in raster(xy[faces]-.5,w,h):
        np.maximum.at(depth,(y,x),np.sum(b*zp[faces[k]],axis=1))
    pins=data[slot+"-pins"]*np.array([w/size[0],h/size[1]]*2)
    if slot=="body-back" and front is not None and front.shape==mask.shape:
        rgb,mask,mx,report=warp_rear(rgb,mask,front)
        for pin in pins:
            row=mx[int(np.clip(round(pin[3]),0,h-1))]
            pin[2]=np.interp(pin[2],row,np.arange(w))
        Image.fromarray(rgb).save(folder/"registered-rear.png")
        write(folder/"rear-warp-results.json",report)
    if slot.startswith("head"):
        rgb,extra=eye_observations(rgb,slot,xy,detector)
        xx,yy=portrait_registration(depth>-1e3,mask.astype(bool),np.vstack((pins,extra)))
    else:
        xx,yy=registration(depth>-1e3,mask.astype(bool),pins)
    color=cv2.remap(rgb,xx,yy,cv2.INTER_LINEAR)
    distance=cv2.distanceTransform(mask.astype("uint8"),cv2.DIST_L2,3)
    valid=cv2.remap(np.clip((distance-1)/4,0,1),xx,yy,cv2.INTER_LINEAR)
    return camera,axis,depth,color,valid


def main(folder):
    import mediapipe as mp
    from download_models import MODEL_DIR
    data=dict(np.load(folder/"projection-mesh.npz"))
    model=MODEL_DIR/"face_landmarker.task"
    eye_detector=nullcontext(None)
    if model.is_file():
        opts=mp.tasks.vision.FaceLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_buffer=model.read_bytes()))
        eye_detector=mp.tasks.vision.FaceLandmarker.create_from_options(opts)
    with np.load(folder/"silhouettes.npz") as masks, eye_detector as detector:
        views={s:source(folder,s,data,masks[s],detector,masks.get("body-front") if s=="body-back" else None) for s in masks if s in data}
    faces=data["f"]
    used=np.zeros((SIZE,SIZE),bool)
    weights=np.zeros((SIZE,SIZE),"f")
    atlas=np.zeros((SIZE,SIZE,3),"f")
    coverage={s:0 for s in views}
    for y,x,k,b in raster((data["uv"]*[1,-1]+[0,1])*SIZE-.5,SIZE,SIZE):
        p,n=[np.einsum("ijk,ij->ik",a[faces[k]],b) for a in (data["p"],data["n"])]
        used[y,x]=True
        high=np.clip((p[:,2]-data["chin"]+.012)/.045,0,1)
        for s,(cam,axis,depth,color,valid) in views.items():
            u,v=(p@cam[:,:3].T+cam[:,3]-.5).T
            facing=np.maximum(0,n@axis)
            # Nearest depth preserves the silhouette discontinuity at occlusion boundaries.
            nearest=ndimage.map_coordinates(depth,[v,u],order=0,mode="constant",cval=-1e4)
            visible=np.clip(1-abs(nearest-p@axis)/(.006*data["height"]),0,1)
            q=facing**2*visible*sample(valid,u,v)
            if s.startswith("head"):
                q*=high*4
            elif s!="body-back" and s.replace("body","head") in views:
                q*=1-.96*high
            coverage[s]+=int(np.count_nonzero(q>.02))
            weights[y,x]+=q
            for ch in range(3):
                atlas[y,x,ch]+=q*sample(color[:,:,ch],u,v)
    reliable=weights>.025
    if not np.any(reliable):
        raise ValueError("No visible foreground texels for reference projection")
    atlas/=np.maximum(weights[:,:,None],.00001)
    near=ndimage.distance_transform_edt(~reliable,return_distances=False,return_indices=True)
    fill=atlas[tuple(near)]
    blend=np.clip(weights/.08,0,1)[:,:,None]
    paint=np.rint(atlas*blend+fill*(1-blend)).clip(0,255).astype("uint8")
    Image.fromarray(paint).save(folder/"reference-color.png")
    write(folder/"texture-results.json",dict(atlas_size=SIZE,direct_coverage=float((reliable&used).sum()/used.sum()),
          source_texels=coverage,method="Depth-tested, facing-weighted UV projection with silhouette and landmark registration"))
    for kind in ("body","head"):
        path=folder/(kind+"-overlays.npz")
        if not path.exists():
            continue
        with np.load(path) as panels:
            for view,(ref,before,after) in panels.items():
                for stage,pred in (("before",before),("after",after)):
                    rgb=np.full((*ref.shape,3),[28,34,39],"uint8")
                    rgb[ref|pred]=[204,113,58]
                    rgb[pred]=[62,163,207]
                    rgb[pred&ref]=[200,214,213]
                    Image.fromarray(rgb).save(folder/f"{kind}-{view}-{stage}.png")
    if (folder/"body-stages.npz").is_file():
        from inspection_assets import build_inspection
        build_inspection(folder,data)


if __name__=="__main__":
    main(Path(sys.argv[1]))
