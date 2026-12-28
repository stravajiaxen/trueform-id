"""Create a fresh MPFB character with the bundled default deform rig."""
import json
from pathlib import Path

import bpy
from bl_ext.blender_org.mpfb.services import HumanService, TargetService


HERE = Path(__file__).resolve().parent


def create_base():
    for obj in list(bpy.context.scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    macros = TargetService.get_default_macro_info_dict()
    macros["gender"] = 1.0
    body = HumanService.create_human(macro_detail_dict=macros)
    body.name = "Body-first MPFB base"
    rig = HumanService.add_builtin_rig(body, "default", import_weights=True)
    rig.name = "MPFB pose rig"
    rig.show_in_front = True
    rig.data.display_type = "STICK"
    bpy.context.view_layer.update()
    return body, rig


if __name__ == "__main__":
    body, rig = create_base()
    bones = {
        bone.name: {
            "parent": bone.parent.name if bone.parent else None,
            "head": list(rig.matrix_world @ bone.head_local),
            "tail": list(rig.matrix_world @ bone.tail_local),
            "axes": [list(axis) for axis in bone.matrix_local.to_3x3().transposed()],
        }
        for bone in rig.data.bones
    }
    (HERE / "rest-rig.json").write_text(json.dumps(bones, indent=2) + "\n", encoding="utf-8")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Neutral MPFB base.blend"))
