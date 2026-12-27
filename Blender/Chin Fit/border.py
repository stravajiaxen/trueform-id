"""Add a border around the commanding view without changing the saved calibration."""
import bpy
from pathlib import Path
s=bpy.context.scene
s.camera=s.objects["commanding"]
s.camera.data.ortho_scale *= 1.10
s.render.resolution_percentage=220
s.render.filepath=str(Path(__file__).resolve().parent/"Full ear.png")
bpy.ops.render.render(write_still=True)
