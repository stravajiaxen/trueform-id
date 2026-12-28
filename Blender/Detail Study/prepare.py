"""Embed MPFB controls in a copy of Zoth orbital, retaining the saved pose."""
import json
from pathlib import Path

import bpy
import numpy as np
import bl_ext.blender_org.mpfb as mpfb
from bl_ext.blender_org.mpfb.services import LocationService, TargetService

folder = Path(__file__).resolve().parent
dest = folder / "Zoth detail controls.blend"
native = Path(mpfb.__file__).parent / "data/targets"
community = Path(LocationService.get_user_data()) / "targets"
selection = {
    "ears": ["ear-lobe-decr-incr", "ear-scale-vert-decr-incr", "ear-wing-decr-incr",
             "ear-rot-backward-forward", "ear-trans-backward-forward", "ear-trans-down-up"],
    "eyes": ["eye-height3-decr-incr", "eye-eyefold-down-up", "eye-eyefold-angle-down-up",
             "eye-eyefold-concave-convex", "eye-bag-height-decr-incr", "eye-bag-in-out",
             "eye-corner1-down-up", "eye-corner2-down-up", "eye-height1-decr-incr",
             "eye-height2-decr-incr"],
    "eyebrows": ["eyebrows-angle-down-up", "eyebrows-trans-down-up"],
    "cheek": ["cheek-inner-decr-incr", "cheek-volume-decr-incr", "cheek-trans-down-up",
              "cheek-bones-decr-incr"],
    "nose": ["nose-width3-decr-incr", "nose-volume-decr-incr", "nose-trans-backward-forward",
             "nose-flaring-decr-incr", "nose-scale-horiz-decr-incr"],
    "mouth": ["mouth-laugh-lines-in-out", "mouth-lowerlip-middle-down-up",
              "mouth-scale-vert-decr-incr", "mouth-trans-down-up"],
    "chin": ["chin-width-decr-incr"],
}
extras = ["ears/mindfront_ear_in", "ears/rehmanpolanski_ear_flatten",
          "ears/elvs_ear_flap_bottom_out", "cheek/elvs_chipmunk_cheeks_low_1"]


def skin():
    obj = bpy.context.scene.objects["Zoth MPFB"]
    bpy.context.view_layer.update()
    mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    coords = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", coords)
    return coords.reshape(-1, 3)


def prepare():
    assert Path(bpy.data.filepath).resolve() == folder.parent / "Orbit Study/Zoth orbital.blend"
    obj = bpy.context.scene.objects["Zoth MPFB"]
    keys = obj.data.shape_keys.key_blocks
    original = {k.name: k.value for k in keys}
    baseline = skin()
    catalog = json.loads((native / "target.json").read_text())
    controls = {}

    def load(name, path):
        if name not in keys:
            key = TargetService.load_target(obj, str(path), name=name, weight=0.)
            assert key.name == name and key.value == 0
        assert not keys[name].mute
        return keys[name].value

    for region, names in selection.items():
        categories = {c["name"]: c["opposites"] for c in catalog[region]["categories"] if c["name"] in names}
        for name in names:
            pair = {}
            for sign in ("negative", "positive"):
                blocks = [key for label, key in categories[name].items()
                          if label.startswith(sign + "-") and key]
                values = [load(k, native / region / (k + ".target.gz")) for k in blocks]
                assert len(values) in (1, 2) and max(values) - min(values) < 1e-6, name
                pair[sign] = blocks
            assert not all(keys[b[0]].value for b in pair.values()), name
            controls[name] = pair
    for path in extras:
        name = Path(path).name
        load(name, community / (path + ".target"))
        controls[name] = {"positive": [name]}

    added = set(keys.keys()) - original.keys()
    assert all(keys[n].value == v for n, v in original.items())
    assert np.array_equal(baseline, skin())
    bpy.data.texts.new("Detail controls.json").write(json.dumps(controls, indent=2))
    obj.active_shape_key_index = min(keys.find(n) for n in added)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest))
    bpy.ops.wm.open_mainfile(filepath=str(dest))
    keys = bpy.context.scene.objects["Zoth MPFB"].data.shape_keys.key_blocks
    assert all(keys[n].value == v for n, v in original.items())
    assert all(keys[n].value == 0 for n in added)
    assert np.array_equal(baseline, skin())
    print("Verified", len(controls), "controls,", len(added), "new keys")


if __name__ == "__main__":
    prepare()
