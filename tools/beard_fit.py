"""Barycentric coverage and independent strand generation on corresponding meshes."""
import numpy as np


def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)


def weights(tri,points):
    a,b,c=tri.transpose(1,0,2)
    u,v,w=b-a,c-a,points-a
    n=np.cross(u,v)
    def coeff(x,y):
        return (np.cross(x,y)*n).sum(1)/(n*n).sum(1)
    i,j=coeff(w,v),coeff(u,w)
    return np.stack([1-i-j,i,j],1)


def surface(tri,bary):
    a,b,c=tri.transpose(1,0,2)
    return np.einsum('ij,ijk->ik',bary,tri),unit(np.cross(b-a,c-a))


def fade(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)


def band_roots(vertices,faces,projection,coverage):
    """Sample by surface area inside a feathered, mirrored side-view annotation."""
    rng=np.random.default_rng(coverage['seed'])
    rows,left,right=np.asarray(coverage['band']).T
    def uv(points):
        q=points.copy()
        q[:,0]=-np.abs(q[:,0])
        return (q@projection[:3]+projection[3]).T
    x,y=uv(vertices)
    region=(x>left.min()-8)&(x<right.max()+8)&(y>rows.min()-8)&(y<rows.max()+8)
    faces=faces[region[faces].any(1)]
    a,b,c=vertices[faces].transpose(1,0,2)
    area=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2
    count=int(coverage['per_area']*area.sum())
    tri=faces[rng.choice(len(area),count,p=area/area.sum())]
    w=rng.dirichlet([1.,1.,1.],count)
    p,n=surface(vertices[tri],w)
    u,v=uv(p)
    distance=np.minimum.reduce([v-rows.min(),rows.max()-v,u-np.interp(v,rows,left),
                                np.interp(v,rows,right)-u])
    keep=(rng.random(count)<fade(distance/coverage['feather'])) & (np.abs(p[:,0])>coverage['min_width'])
    keep&=(n[:,0]*np.sign(p[:,0])>.08)&(n[:,1]<.72)
    return tri[keep],w[keep]


def grow(p,normal,chin,style):
    """Z up, negative Y forward. Dimensions follow mesh units."""
    rng=np.random.default_rng(style['seed'])
    x,y,z=(p-chin).T
    center=np.exp(-(x/style['width'])**2)*fade(1+y/style['depth'])
    low=fade(1-z/style['height'])
    n=len(p)
    length=style['side_length']+(style['chin_length']-style['side_length'])*center*low
    length*=rng.uniform(.67,1.12,n)
    drift=rng.normal(size=(n,3))*[.115,.10,.06]+style['growth']
    drift[:,0]-=x*style['convergence']
    drift[:,1]+=.25*center-.34*(1-low)
    drift=unit(drift+normal*style['lift'])
    # Inward convergence must not drive a strand back into a broad cheek.
    drift=unit(drift+normal*np.maximum(0,style['outward']-(drift*normal).sum(1,keepdims=True)))
    t=np.linspace(0,1,6)[None,:,None]
    waves=np.sin(6.3*t+rng.random((n,1,1))*6.28)*rng.normal(size=(n,1,3))*style['wave']
    direction=drift[:,None,:]+waves+style['volume']*(1-t)*normal[:,None,:]
    roots=p-style['embed']*normal
    points=roots[:,None,:]+length[:,None,None]*t*direction
    radius=rng.uniform(*style['radius'],(n,1))*np.array([.7,1,.85,.64,.38,.035])
    return points,radius
