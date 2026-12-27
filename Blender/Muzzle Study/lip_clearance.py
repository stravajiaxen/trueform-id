"""Local correction for overlapping lip corners on the Zoth brow study only."""
import bpy
import gzip
from pathlib import Path
from mathutils import Vector
import bl_ext.blender_org.mpfb as mpfb

obj = bpy.context.active_object
paths = sorted((Path(mpfb.__file__).parent /
                'data/targets/expression/units').glob('*/mouth-open.target.gz'))
assert len(paths) == 3
key = obj.shape_key_add(name='Zoth lip corner clearance', from_mix=False)
for path in paths:
    with gzip.open(path, 'rt') as stream:
        for line in stream:
            if not line[0].isdigit():
                continue
            index, x, height, depth = map(float, line.split())
            i = int(index)
            vertex = obj.data.vertices[i].co
            t = min(1., max(0., (abs(vertex.x)*10-.032)/.082))
            weight = t*t*(3-2*t)
            key.data[i].co += Vector((x,-depth,height)) * (.1 * weight / len(paths))
key.value = .078
obj.active_shape_key_index = 0
