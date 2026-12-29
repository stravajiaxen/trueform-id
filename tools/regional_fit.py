"""Bilateral local least-squares fitting. No Blender, topology or character dependencies.

Coordinates are in rest space, symmetry plane x=0. The adapter supplies the
projected displacement per axis, including the current pose. Recompute
silhouette correspondences at every accepted step in the adapter.
"""
import numpy as np


def fields(points, centers, radii):
    def kernel(c):
        sq = (np.sum(points**2, 1)[:, None] + np.sum(c**2, 1) - 2 * points @ c.T)
        return np.exp(-np.maximum(0, sq) / (2*radii**2))
    left = kernel(centers)
    right = kernel(centers * [-1, 1, 1])
    return np.stack((left-right, left+right, left+right), axis=-1)


def propose(surface, influence, samples, active, settings):
    """Return a bounded rest displacement and a serializable field description.

    Samples are scalar residual constraints with rest positions and Jacobians.
    Inactive regions contribute preservation constraints near the active field.
    """
    centers, widths = [], []
    for s in samples:
        if s['region'] not in active or s['weight'] <= 0:
            continue
        p = np.array(s['point'])
        p[0] = abs(p[0])
        width = settings['radii'][s['region']]
        if all(np.linalg.norm(p-c) > .42*min(width,w) for c,w in zip(centers,widths)):
            centers.append(p)
            widths.append(width)
    if not centers:
        raise ValueError("No supported constraints in this pass")
    c, w = np.array(centers), np.array(widths)
    samples = [s for s in samples if s['weight'] > 0]
    xyz = np.array([s['point'] for s in samples])
    J = np.array([s['jacobian'] for s in samples])
    A = (fields(xyz,c,w)*J[:,None,:]).reshape(len(samples), -1)
    target = np.array([s['error'] if s['region'] in active else 0 for s in samples])
    weight = np.array([s['weight']*(1 if s['region'] in active else settings['protect'])
                       for s in samples])
    coeff = np.zeros(A.shape[1])
    for _ in range(4):
        robust = weight * np.minimum(1.,settings['huber_px']/np.maximum(abs(A@coeff-target),1e-8))
        At = A.T*robust
        coeff = np.linalg.solve(At@A + np.eye(A.shape[1])*settings['ridge']**2,At@target)
    coeff = coeff.reshape(-1,3)
    d = np.zeros_like(surface)
    use = influence > 0
    d[use] = np.einsum('ijk,jk->ik',fields(surface[use],c,w),coeff)*influence[use,None]
    factor = min(1.,settings['limit']/max(1e-12,np.linalg.norm(d,axis=1).max()))
    return d*factor, dict(centers=c, widths=w, coefficients=coeff*factor)


def constrain_area(reference, surface, delta, faces, influence, margin=.065):
    """Project towards the reference orientation. The caller still checks the actual cage."""
    def normals(v):
        a,b,c = v[faces].transpose(1,0,2)
        return np.cross(b-a,c-a)
    n = normals(reference)
    area = np.linalg.norm(n,axis=1)
    n /= np.maximum(area[:,None],1e-15)
    q = surface + delta
    for _ in range(50):
        now = normals(q)
        gap = margin*np.maximum(area,np.linalg.norm(now,axis=1)) - (now*n).sum(1)
        selection = gap > 1e-10
        if not selection.any():
            break
        i = faces[selection]
        t = q[i]
        grad = np.cross(t[:,[1,2,0]]-t[:,[2,0,1]],n[selection,None,:])
        grad *= influence[i,None]
        amount = gap[selection]/np.maximum((grad**2).sum((1,2)),1e-14)
        np.add.at(q,i,.6*grad*amount[:,None,None])
    return q-surface

