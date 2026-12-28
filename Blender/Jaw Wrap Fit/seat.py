"""Translate each tusk with its commissure and re-seed the beard on the fitted skin."""
from pathlib import Path
import bpy,json,runpy,sys
from mathutils import Vector

folder=Path(__file__).resolve().parent
extended="--extended-wrap" in sys.argv
if extended:
    folder=folder.parent/"Extended Wrap Fit"
path=folder/("Zoth extended wrap.blend" if extended else "Zoth jaw fit.blend")
shift_name="extended_wrap_shift" if extended else "jaw_fit_shift"
assert Path(bpy.data.filepath).resolve()==path
head=bpy.data.objects["Zoth MPFB"]
keys=head.data.shape_keys.key_blocks
changes=json.loads((folder/"results.json").read_text())["sliders"]
teeth=bpy.data.collections["Zoth | lower tusks"].objects
assert len(teeth)==2
for tooth in teeth:
    assert tooth.parent==head and shift_name not in tooth
    ids=(500,501) if tooth.location.x<0 else (7249,7250)
    delta=Vector((0,0,0))
    for name,(old,new) in changes.items():
        key=keys[name]
        assert abs(key.value-new)<1e-5
        for i in ids:
            delta+=(key.data[i].co-key.relative_key.data[i].co)*((new-old)/len(ids))
    tooth.location+=delta
    tooth[shift_name]=list(delta)
    print(tooth.name,delta)
source=folder.parent/"Beard Study"
old=bpy.data.objects["Zoth | beard"]
assert old.parent==head
bpy.data.objects.remove(old,do_unlink=True)
runpy.run_path(str(source/"beard.py"),init_globals=dict(head=head,settings=json.loads((source/"design.json").read_text())))
bpy.ops.wm.save_as_mainfile(filepath=str(path))
