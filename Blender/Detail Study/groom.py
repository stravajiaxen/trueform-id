"""Re-seed the original groom on the new jaw surface in the detail copy only."""
import bpy
import json
import runpy
from pathlib import Path

folder = Path(__file__).resolve().parent
path = folder / "Zoth detail fit.blend"
assert Path(bpy.data.filepath).resolve() == path
source = folder.parent / "Beard Study"
head = bpy.context.scene.objects["Zoth MPFB"]
old = bpy.data.objects["Zoth | beard"]
assert old.parent == head and old.type == "CURVES"
bpy.data.objects.remove(old, do_unlink=True)
settings = json.loads((source / "design.json").read_text())
runpy.run_path(str(source / "beard.py"), init_globals=dict(head=head, settings=settings))
assert len(bpy.data.objects["Zoth | beard"].data.curves) > 1000
bpy.ops.wm.save_as_mainfile(filepath=str(path))
