"""Install only this deterministic pack and prepare a separate study file."""
from pathlib import Path
import zipfile
import bpy
from bl_ext.blender_org.mpfb.services import LocationService,TargetService

out = Path(__file__).resolve().parent
root = Path(LocationService.get_user_data()).resolve()
obj = bpy.context.scene.objects["Zoth MPFB"]
with zipfile.ZipFile(out.parents[1]/"assets/lower_face/MakeOrc-LowerFace.zip") as pack:
    for name in pack.namelist():
        dest = (root/name).resolve()
        assert root in dest.parents and (name.startswith("targets/MakeOrc/") or name=="packs/makeorc_lowerface.json")
        data = pack.read(name)
        if dest.exists() and dest.read_bytes()!=data:
            raise FileExistsError(dest)
        if not dest.exists():
            dest.parent.mkdir(exist_ok=True,parents=True)
            dest.write_bytes(data)
        if name.endswith(".target"):
            assert dest.stem not in obj.data.shape_keys.key_blocks
            key = TargetService.load_target(obj,str(dest),weight=0.)
            assert key.name==dest.stem
obj.active_shape_key_index = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out/"Chin base.blend"))
