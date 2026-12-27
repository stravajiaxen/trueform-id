"""Show one brow control per row, keeping the other four at their study values."""
import bpy
from pathlib import Path

s = bpy.context.scene
keys = bpy.context.active_object.data.shape_keys.key_blocks
out = Path(__file__).resolve().parent
s.render.resolution_percentage = 175
s.cycles.samples = 6
s.render.use_border = True
s.render.use_crop_to_border = True
for name, view, left, bottom in [
    ('ridge_projection', 'side', .425, .535),
    ('upper_fullness', 'commanding', .49, .56),
    ('outer_sweep', 'front', .27, .56),
    ('inner_press', 'commanding', .455, .55),
    ('center_furrow', 'front', .27, .578),
]:
    s.camera = s.objects[view]
    s.render.border_min_x, s.render.border_max_x = left, left+.48
    s.render.border_min_y, s.render.border_max_y = bottom, bottom+.214
    key = keys['Brow_'+name]
    original = key.value
    try:
        for i in (0, 50, 100):
            key.value = i/100
            s.render.filepath = str(out / f'{name}-{i}.png')
            bpy.ops.render.render(write_still=True)
    finally:
        key.value = original
