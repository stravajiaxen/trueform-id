"""Apply a JSON preset to an open MPFB project, then render named cameras."""
import json
import sys
from pathlib import Path
import bpy
from bl_ext.blender_org.mpfb.services import LocationService, TargetService

def apply_preset(obj, settings):
    keys = obj.data.shape_keys.key_blocks
    root = Path(LocationService.get_user_data()) / "targets"
    for name, amount in settings.get("adjust", {}).items():
        if not 0 <= amount <= 1:
            raise ValueError(name)
        keys[name].value = amount
    for name, amount in settings["targets"].items():
        path = (root / (name + ".target")).resolve()
        if root.resolve() not in path.parents or not 0 <= amount <= 1:
            raise ValueError(name)
        if path.stem in keys:
            raise ValueError("Already applied: " + name)
        key = TargetService.load_target(obj, str(path), weight=amount)
        print("Loaded", key.name, key.value)

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    preset = Path(args[0]).resolve()
    cfg = json.loads(preset.read_text(encoding="utf-8-sig"))
    draft = "--draft" in args
    scene = bpy.context.scene
    obj = scene.objects[cfg["object"]]
    apply_preset(obj, cfg)
    scene["Study"] = preset.stem
    obj.active_shape_key_index = 0
    out = preset.parent
    if draft:
        scene.render.resolution_percentage = 100
        scene.cycles.samples = 5
    else:
        dest = preset.with_suffix(".blend")
        if dest == Path(bpy.data.filepath).resolve():
            raise ValueError("Refusing to overwrite input")
        scene.render.filepath = "//" + cfg["views"][0] + ".png"
        bpy.ops.wm.save_as_mainfile(filepath=str(dest))
    for view in cfg["views"]:
        scene.camera = scene.objects[view]
        scene.render.filepath = str(out / (("draft-" if draft else "") + view + ".png"))
        bpy.ops.render.render(write_still=True)

if __name__ == "__main__":
    main()
