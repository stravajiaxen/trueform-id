"""Show one control per row, keeping the others at their study values."""
import bpy
from pathlib import Path

s = bpy.context.scene
keys = bpy.context.active_object.data.shape_keys.key_blocks
out = Path(__file__).resolve().parent
s.render.resolution_percentage = 150
s.cycles.samples = 5
s.render.use_persistent_data = True
s.render.use_border = True
s.render.use_crop_to_border = True
for name, view, left, bottom in [
    ('Nose_bridge_breadth', 'front', .27, .488),
    ('Nose_tip_projection', 'side', .424, .43),
    ('Nose_tip_lift', 'commanding', .495, .413),
    ('Nose_wing_flare', 'front', .27, .435),
    ('Muzzle_projection', 'side', .427, .37),
    ('Muzzle_width', 'front', .27, .38),
    ('Muzzle_side_fullness', 'commanding', .477, .354),
    ('Muzzle_cheek_fold', 'commanding', .45, .371),
]:
    s.camera = s.objects[view]
    s.render.border_min_x, s.render.border_max_x = left, left+.48
    s.render.border_min_y, s.render.border_max_y = bottom, bottom+.214
    key = keys[name]
    original = key.value
    try:
        for i in (0, 50, 100):
            key.value = i/100
            s.render.filepath = str(out / f'{name}-{i}.png')
            bpy.ops.render.render(write_still=True)
    finally:
        key.value = original
