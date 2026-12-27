"""Render the fitted weights in memory only, starting from the manual study."""
import bpy
import json
from pathlib import Path

folder = Path(__file__).resolve().parent
scene = bpy.context.scene
model = scene.objects['Zoth MPFB']
result = json.loads((folder / 'Pilot results.json').read_text())
keys = model.data.shape_keys.key_blocks
scene.render.resolution_percentage = 100
scene.cycles.samples = 8
for name, (previous, fitted) in result['sliders'].items():
    assert abs(keys[name].value - previous) < 1e-5
    keys[name].value = fitted
for name in ['commanding', 'front', 'side']:
    scene.camera = scene.objects[name]
    scene.render.filepath = str(folder / ('pilot-' + name + '.png'))
    bpy.ops.render.render(write_still=True)
