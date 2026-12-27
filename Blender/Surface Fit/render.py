"""Reopen the fitted file, verify the saved weights and render all calibrated views."""
from pathlib import Path
import json
import bpy

folder = Path(bpy.data.filepath).resolve().parent
scene = bpy.context.scene
result = json.loads((folder/"results.json").read_text())
keys = scene.objects["Zoth MPFB"].data.shape_keys.key_blocks
for name, (_, value, _) in result["sliders"].items():
    assert abs(keys[name].value-value)<1e-5
scene.render.use_persistent_data = True
for view in ["commanding","front","side"]:
    scene.camera = scene.objects[view]
    scene.render.filepath = str(folder/(view+".png"))
    bpy.ops.render.render(write_still=True)
