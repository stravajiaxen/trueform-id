"""Compare every binary slider combination against two undeformed controls.
Run in background Blender on an MPFB basemesh at 0.1 scale before applying the pack.
"""
import itertools
from pathlib import Path
import zipfile

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


def read_deltas(mesh, archive):
    offsets = []
    with zipfile.ZipFile(archive) as pack:
        for path in sorted(pack.namelist()):
            if not path.endswith(".target"):
                continue
            delta = np.zeros((len(mesh.vertices), 3))
            for row in pack.read(path).decode().splitlines():
                index, x, height, depth = map(float, row.split())
                delta[int(index)] = np.array([x, -depth, height]) * .1
            offsets.append(delta)
    assert offsets, "Empty pack"
    return np.array(offsets)


def normals(points, faces):
    a, b, c = points[faces].transpose(1, 0, 2)
    return np.cross(b - a, c - a)


def crossings(points, faces):
    tree = BVHTree.FromPolygons(points.tolist(), faces.tolist(), all_triangles=True)
    return {(i, j) for i, j in tree.overlap(tree)
            if i < j and not set(faces[i]).intersection(faces[j])}


def test(obj, archive):
    mesh = obj.data
    basis = np.array([v.co[:] for v in mesh.vertices])
    key = obj.shape_key_add(name="Measurement", from_mix=True)
    try:
        active = np.array([v.co[:] for v in key.data])
    finally:
        obj.shape_key_remove(key)
    mesh.calc_loop_triangles()
    faces = np.array([t.vertices[:] for t in mesh.loop_triangles if max(t.vertices) < 13380])
    offsets = read_deltas(mesh, archive)
    # Every moving triangle stays in this box over the full slider range.
    # Include static triangles whose boxes overlap it as potential collision partners.
    all_faces = faces
    affected = np.any(offsets != 0, axis=(0, 2))
    region = np.unique(all_faces[affected[all_faces].any(axis=1)])
    for label, start in [("Active character", active), ("Basis", basis)]:
        low = (start + np.minimum(offsets, 0).sum(axis=0))[region].min(axis=0)
        high = (start + np.maximum(offsets, 0).sum(axis=0))[region].max(axis=0)
        points = start[all_faces]
        faces = all_faces[((points.max(axis=1) >= low) & (points.min(axis=1) <= high)).all(axis=1)]
        before = crossings(start, faces)
        reference = normals(start, faces)
        for weights in itertools.product((0, 1), repeat=len(offsets)):
            result = start + np.einsum("i,ijk->jk", weights, offsets)
            flipped = np.where((normals(result, faces) * reference).sum(1) < 0)[0]
            hits = crossings(result, faces) - before
            assert not hits and not len(flipped), (label, weights, hits, flipped)
        print(label, 2**len(offsets), "combinations passed")


if __name__ == "__main__":
    import sys
    test(bpy.context.active_object, Path(sys.argv[-1]))
