"""Rest-space placement for -Y facing meshes with Z up. All distances in model units."""
import numpy as np

def sphere_seat(helper,rim,factor,inset):
    """Use central upper and lower margins first, then additional rim samples."""
    radius=np.ptp(helper,axis=0).mean()*.5*factor
    x,z=rim[:2,[0,2]].mean(0)
    # Leave the outer surface of the lid in front of the globe.
    y=np.mean(rim[:,1]+np.sqrt(np.maximum(0,radius**2-(rim[:,0]-x)**2-(rim[:,2]-z)**2)))+inset
    return np.array([x,y,z]),radius


def seat_clearance(tree,center,radius,steps=48):
    # Ray depths under the lower lid, excluding the aperture and the back of the socket.
    margin=[]
    for x in np.linspace(-radius,radius,steps+1):
        for z in np.linspace(-radius,-.18*radius,steps//2):
            d=radius*radius-x*x-z*z
            if d<=0:continue
            hit=tree.ray_cast(center+[x,-3*radius,z],(0,1,0))[0]
            if hit and hit.y<center[1]:
                margin.append(center[1]-np.sqrt(d)-hit.y)
    if not margin:
        raise ValueError("No lower-lid surface in front of the globe")
    return min(margin)


def transfer_anchor(source_root,source_points,target_points,scale):
    return target_points.mean(0)+scale*(np.asarray(source_root)-source_points.mean(0))
