"""Render isolated slider sweeps from the saved study, without changing it."""
import bpy
from pathlib import Path
s = bpy.context.scene
h = bpy.context.active_object
keys = h.data.shape_keys.key_blocks
out = Path(__file__).resolve().parent
s.render.resolution_percentage = 150
s.cycles.samples = 7
s.render.use_border = True
s.render.use_crop_to_border = True
s.render.border_min_y, s.render.border_max_y = .265, .62
for view, name, left in [('side','Mandible_rear_reach',.284), ('commanding','Masseter_fullness',.132), ('front','Mandible_angle_width',.172)]:
    s.camera = s.objects[view]
    s.render.border_min_x, s.render.border_max_x = left, left+.664
    key = keys[name]
    original = key.value
    for i in (0,50,100):
        key.value = i/100
        s.render.filepath = str(out / f'{view}-{i}.png')
        bpy.ops.render.render(write_still=True)
    key.value = original
