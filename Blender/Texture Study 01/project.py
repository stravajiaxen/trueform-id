"""Project Zoth's five views into the existing MPFB UV layout."""
from geometry import *
from scipy.interpolate import RBFInterpolator
from PIL import ImageDraw
import os
S=int(os.getenv('SIZE','3072'))
def ramp(a): return np.clip(a,0,1)
def source(j,name):
    portrait=j>=3
    path=art/('Reference - '+('front' if j==3 else 'side')+'.png') if portrait else d.parents[1]/'References'/('Zoth Unarmored Body Study - '+name.split()[0]+' 02.png')
    im=Image.open(path).convert('RGB')
    rgb=np.asarray(im,dtype='f')
    h,w=rgb.shape[:2]
    y,x=np.mgrid[:h,:w].astype('f')
    r,g,b=rgb.transpose(2,0,1)
    valid=ramp((r-b-12)/18)*ramp((r-48)/34)*ramp((237-r)/24)
    mask=Image.new('L',(w,h),255)
    draw=ImageDraw.Draw(mask)
    if j==3:
        for a in [208,302]: draw.ellipse((a-19,205,a+19,216),fill=0)
        for a in [192,316]: draw.ellipse((a-14,272,a+14,333),fill=0)
        draw.polygon([(133,231),(156,225),(178,302),(214,349),(284,349),(325,318),(345,224),(360,243),(362,440),(135,440)],fill=0)

        anchors=[[250,63,250,57],[145,150,144,149],[346,149,353,149],[95,151,98,154],[394,145,398,153],[146,260,141,260],[353,260,355,259],[211,212,209,210],[300,211,302,211],[254,264,256,262],[255,306,254,302],[196,275,193,276],[312,274,315,275],[252,358,253,345]]
    elif j==4:
        draw.ellipse((313,198,347,213),fill=0)
        draw.ellipse((309,268,347,331),fill=0)
        draw.polygon([(210,310),(224,190),(246,211),(262,275),(314,334),(405,355),(450,477),(203,440)],fill=0)
        anchors=[[228,56,230,57],[105,158,101,146],[198,266,201,272],[163,205,164,202],[330,204,335,208],[378,192,377,201],[395,249,393,255],[384,295,383,304],[350,273,336,273],[380,329,386,328],[110,223,117,222]]
    else:
        valid*=ramp((919-y)/24)

    valid*=np.asarray(mask)/255
    if portrait:
        valid=np.maximum(valid,0)
        if j==3:
            brow=(abs(y-(182+.43*(80-abs(x-254))))<11)&(abs(x-254)>18)&(abs(x-254)<85)
        else:
            brow=(abs(y-(177+.38*(x-302)))<10)&(x>299)&(x<368)
        valid[brow]=1
    if not portrait:
        # Suppress bright rim pixels from silhouette mismatches.
        valid*=ramp((nd.distance_transform_edt((r-b)>24)-2)/6)
    # Estimate broad illumination from skin pixels only.
    blur=lambda v:nd.gaussian_filter(v,13 if portrait else 10)
    low=blur(g*valid)/np.maximum(blur(valid),.001)
    ref=np.array([151,106,70],dtype='f')
    base=np.median(rgb[valid>.93],axis=0)
    color=ref+(rgb-base)*.81-((low-base[1])*.66)[:,:,None]*[1.12,1,.78]
    color=np.clip(color,[83,48,27],[202,154,115])
    if portrait:
        if j==3:
            feather=nd.gaussian_filter(brow.astype('f'),2)
            color+=feather[:,:,None]*(np.minimum(color,rgb*1.06)-color)
        else:
            valid*=1-ramp((x-264)/31)*ramp((y-130)/29)*ramp((245-y)/31)

        a=np.asarray(anchors)
        delta=RBFInterpolator(a[:,:2],a[:,2:]-a[:,:2],smoothing=12)(np.stack([x,y],2).reshape(-1,2)).reshape(h,w,2)
    else:
        color=np.clip(color,[108,70,42],[181,132,91])
        delta=np.zeros((h,w,2))
        if j==1:
            delta[:,:,0]=22*ramp((y-375)/110)*ramp((630-y)/55)
            # Only apply the hand offset on the arm, handled below.
    A=data[name].astype('f')
    axis=-A[2,:3]/np.linalg.norm(A[2,:3])
    return A,axis,np.load(d/f'z{j}.npy'),delta,valid,color
views=[source(j,c) for j,c in enumerate(cams)]
def sample(im,x,y):
    return nd.map_coordinates(im,[y,x],order=1,mode='constant')
def accumulate(P,N):
    X,Y,Z=P.T
    face=ramp((Z-1.438)/.065)
    out=np.zeros_like(P)
    weight=np.zeros(len(P),'f')
    for j,(A,axis,z,delta,valid,color) in enumerate(views):
        h,w=z.shape
        flip=np.where(X<0,-1,1) if j in (1,4) else 1
        dot=N[:,0]*axis[0]*flip+N[:,1]*axis[1]+N[:,2]*axis[2]
        region=face if j>=3 else (1-face if j!=2 else 1-face*ramp((-Y+.03)/.08))
        sel=np.flatnonzero((dot>.12)&(region>0))
        if not len(sel):continue
        pts=P[sel].copy()
        if j in (1,4):pts[:,0]=abs(pts[:,0])
        x,y=project(A,pts,w,h).T
        v=sample(z,x,y)
        dz=abs(v-pts@axis)
        vis=ramp(1-dz/(.011 if j<3 else .006))
        dx=sample(delta[:,:,0],x,y)
        if j==1:
            arm=pts[:,0]>.225
            dx*=arm
            vis*=arm|(y<439)|(y>609)|(x<334)|(x>430)
        y+=sample(delta[:,:,1],x,y)
        x+=dx
        q=vis*region[sel]*dot[sel]**2*sample(valid,x,y)
        if j==4:q*=1-.93*ramp((-pts[:,1]-.09)/.032)
        for i in range(3):out[sel,i]+=sample(color[:,:,i],x,y)*q
        weight[sel]+=q
    hand=(abs(X)>.225)&(Z<.92)
    out[hand]=.64*out[hand]+.36*weight[hand,None]*[151,106,70]
    return out,weight
atlas=np.zeros((S,S,5),'f')
for y,x,k,b in raster((uv*[1,-1]+[0,1])*S-.5,S,S):
    P,N=[np.einsum('ijk,ij->ik',a[f[k]],b) for a in (p,n)]
    out,weight=accumulate(P,N)
    X,Y,Z=P.T
    shorts=(abs(X)<.225)&(Z<1.046-.024*ramp(-Y/.12))&(Z>.692+.012*np.cos(X*29))
    weight[shorts]=0
    out[shorts]=0
    atlas[y,x,:3]=out
    atlas[y,x,3]=weight
    atlas[y,x,4]=1+shorts.astype('f')
print('samples complete',flush=True)
W=atlas[:,:,3]
skin=atlas[:,:,4]==1
print('weighted coverage',np.mean(W[skin]>.1),flush=True)
Image.fromarray((ramp(W)*255).astype('uint8')).save(d/'Confidence.png')
# Diffuse reliable neighbourhood colors within UV islands, fade large gaps to palette.
small=atlas[::4,::4,:4].copy()
small[atlas[::4,::4,4]!=1]=0
small=nd.gaussian_filter(small,(4,4,0))
paint=np.zeros((S,S,3),np.uint8)
for i,base in enumerate([151,106,70]):
    fill=(small[:,:,i]+base*.085)/(small[:,:,3]+.085)
    fill=nd.zoom(fill,4,order=1)
    val=(atlas[:,:,i]+fill*.055)/(W+.055)
    paint[:,:,i]=np.clip(val,0,255)
paint[atlas[:,:,4]==2]=[54,50,52]
empty=atlas[:,:,4]==0
near=nd.distance_transform_edt(empty,return_distances=False,return_indices=True)
paint[empty]=paint[near[0][empty],near[1][empty]]
Image.fromarray(paint).save(d/'Zoth Skin.png')