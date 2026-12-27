"""Resolve native shape keys from MPFB. Link left and right orbital weights."""
from pathlib import Path
import json


class Group:
    def __init__(self, blocks):
        self.blocks = blocks
        self.name = blocks[0].name
        assert all(abs(b.value-self.value)<1e-6 and not b.mute for b in blocks)

    @property
    def value(self):
        return self.blocks[0].value

    @value.setter
    def value(self, x):
        for block in self.blocks:
            block.value = x


def controls(obj,folder,load=False):
    if load:
        import bl_ext.blender_org.mpfb as mpfb
        from bl_ext.blender_org.mpfb.services import TargetService
        root = Path(mpfb.__file__).parent/"data/targets"
    groups = []
    for prefix,ends in json.loads((folder/"native.json").read_text()).items():
        for end in ends:
            blocks = []
            for side in (["l-","r-"] if prefix.startswith("eye-") else [""]):
                name = side+prefix+"-"+end
                block = obj.data.shape_keys.key_blocks.get(name)
                if block is None and load:
                    path = root/("eyes" if side else prefix.split("-")[0])/(name+".target.gz")
                    block = TargetService.load_target(obj,str(path),name=name)
                assert block is not None, name
                blocks.append(block)
            groups.append(Group(blocks))
        assert groups[-1].value*groups[-2].value==0
    return groups


if __name__ == "__main__":
    import sys
    import bpy
    folder = Path(sys.argv[-1]).resolve()
    obj = bpy.context.scene.objects["Zoth MPFB"]
    groups = controls(obj,folder,True)
    print("Loaded",len(groups)//2,"native controls")
    obj.active_shape_key_index = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/"Native base.blend"))
