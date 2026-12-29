"""Linearized lower-envelope fitting for affine cameras and measured mesh responses."""
import numpy as np


def continuity(rest, faces, ids, basis, min_length):
    """Jacobians of adjacent displacement and fractional edge stretch.

    Include edges crossing the fixed boundary. Clamp the denominator for
    small edges so that tiny features do not dominate the whole fit.
    """
    n = basis.shape[-1]
    pairs = np.stack([faces, np.roll(faces, 1, axis=1)], 2).reshape(-1, 2)
    i, j = np.unique(np.sort(pairs), axis=0).T
    field = np.zeros((*rest.shape, n))
    field[ids] = basis
    delta = field[i]-field[j]
    edge = rest[i]-rest[j]
    size = np.maximum(min_length, np.linalg.norm(edge, axis=1))
    strain = np.einsum('ij,ijk->ik', edge, delta)/size[:, None]**2
    diff = delta.reshape(-1, n)
    return diff[np.any(diff, axis=1)], strain[np.any(strain, axis=1)]


def envelope(xy, edges, samples, axis=0):
    """Intersect mesh edges with scan lines. Return depth and interpolation data."""
    u, v = xy[:, [axis, 1-axis]].T
    a, b = edges.T
    lo, hi = np.searchsorted(samples, u[edges]).T
    counts = abs(hi-lo)
    idx = np.repeat(np.arange(len(edges)), counts)
    row = np.arange(len(idx)) + (np.minimum(lo, hi)-counts.cumsum()+counts)[idx]
    i, j = a[idx], b[idx]
    t = (samples[row]-u[i])/(u[j]-u[i])
    values = v[i]+t*(v[j]-v[i])
    out = np.full(len(samples), np.inf)
    np.minimum.at(out, row, values)
    if not np.isfinite(out).all():
        raise ValueError('Outline does not cover the requested interval')
    winner = np.empty(len(samples), int)
    best = np.flatnonzero(values == out[row])
    winner[row[best]] = best
    return out, i[winner], j[winner], t[winner]


def blur(a, sigma):
    radius = int(np.ceil(3*sigma))
    kernel = np.exp(-.5*(np.arange(-radius, radius+1)/sigma)**2)
    return np.convolve(np.pad(a, radius, mode='edge'), kernel/kernel.sum(), mode='valid')


def curve_terms(xy, response, camera, curve, offset, turn, bend):
    """Use a robust tangent at the silhouette instead of nearly parallel edge slopes."""
    u, target = np.asarray(curve['samples']).T
    axis = curve['axis']
    v, i, j, t = envelope(xy[0], xy[1], u, axis)
    slope = np.gradient(blur(v, 2), u)
    normal = camera[:3, 1-axis]-slope[:, None]*camera[:3, axis]
    J = np.einsum('ij,ijk->ik', normal,
                  response[i]*(1-t[:, None, None])+response[j]*t[:, None, None])
    err = v-blur(target, 2)
    limit = curve.get('limit', False)
    if limit:
        J[err >= 0] = 0
        err = np.minimum(err, 0)
    block = np.column_stack([err, J])
    if curve.get('relative'):
        block -= (1-offset)*block.mean(0)
    terms = [block]
    if not limit and (turn or bend):
        if not np.allclose(np.diff(u), 1):
            raise ValueError('Derivative terms expect one sample per pixel')
        terms.extend([(block[16:]-block[:-16])*turn/16,
                      (block[24:]+block[:-24]-2*block[12:-12])*bend/144])
        if curve.get('relative'):
            # Compare broad arc depth as well as local curvature. A narrow
            # apex can otherwise hide between well fitted lateral slopes.
            for span in (25, 48):
                mid = block[span:-span]
                depth = block[2*span:]+block[:-2*span]-2*mid
                center = np.abs(u[span:-span]-u[target.argmin()]) < span
                terms.append(depth[center]*bend/80)
    return np.vstack(terms)*curve['weight'], err


def solve(objective, n, iterations=10):
    """Backtrack on actual contours, since the active edges change at each step."""
    c = np.zeros(n)
    terms = objective(c)
    for _ in range(iterations):
        r, J = terms[:, 0], terms[:, 1:]
        step = np.linalg.solve(J.T@J, -J.T@r)
        for factor in (1., .5, .25, .125, .0625):
            trial = c+factor*step
            updated = objective(trial)
            if updated is not None and np.linalg.norm(updated[:, 0]) < np.linalg.norm(r):
                c, terms = trial, updated
                break
        else:
            break
    return c
