"""Round the cranial vault and seat the tusks at the actual commissures."""
import bpy, json, math, runpy, sys
from pathlib import Path
import numpy as np
from mathutils import Vector
folder=Path(__file__).resolve().parent
cfg=json.loads((folder/"design.json").read_text())
scene=bpy.context.scene
obj=scene.objects["Zoth MPFB"]
def mix():
    tmp=obj.shape_key_add(name="Measure",from_mix=True)
    a=np.array([tuple(v.co) for v in tmp.data])
    obj.shape_key_remove(tmp)
    return a

def smooth(t):
    t=max(0.,min(1.,t))
    return t*t*(3-2*t)

if "Rounded vault" not in obj.data.shape_keys.key_blocks:
    pts=mix()
    key=obj.shape_key_add(name="Rounded vault",from_mix=False)
    center=np.array([0.,-.043,.765])
    radii=np.array([.091,.104,.108])
    for i,(x,y,z) in enumerate(pts[:13380]):
        if z<.752 or obj.data.vertices[i].co.z<.72:
            continue
        v=pts[i]-center
        strength=smooth((z-.752)/.088)*smooth((obj.data.vertices[i].co.z-.72)/.08)
        offset=v*(1/np.linalg.norm(v/radii)-1)
        key.data[i].co+=Vector(strength*offset)
    key.value=cfg["crown"]
if "final" in sys.argv:
    # Start from the clean saved skin. Rebuild surface attachments at fitted positions.
    values=json.loads((folder/"results.json").read_text())["sliders"]
    for name,(start,value,_) in values.items():
        key=obj.data.shape_keys.key_blocks[name]
        assert abs(key.value-start)<1e-5
        key.value=value
    bpy.context.view_layer.update()
pts=mix()
corner=np.mean([np.abs(pts[i]) for i in (500,501,7249,7250)],axis=0)
angle=math.radians(cfg["turn"])
rings=[]
for t,r in zip([-.29,-.20,-.10,0,.17,.35,.53,.70,.86,.97,1],
               [.0045,.0085,.0108,.0114,.0107,.0091,.0071,.0048,.0027,.0012,.00032]):
    bow=cfg["bow"]*4*t*(1-t) if t>0 else .014*t
    x=corner[0]+.002+cfg["spread"]*t+math.sin(angle)*bow
    d=corner[1]+.004+cfg["reach"]*t+math.cos(angle)*bow+min(0,t)*.045
    rings.append([x,d,corner[2]+cfg["length"]*t,r,r*.83])
design=dict(rings=rings,tilt=[52,47,35,16,7,5,6,10,13,17,20],socket=cfg["socket"],
            socket_x=corner[0]+.004,socket_z=corner[2]-.010)
tusks=runpy.run_path(str(folder.parent/"Tusk Study/tusks.py"),init_globals=dict(study_folder=folder,design=design))
draft="draft" in sys.argv
final="final" in sys.argv
if "hair" in sys.argv or final:
    runpy.run_path(str(folder/"beard.py"),init_globals=dict(head=obj,settings=cfg))
scene.camera=scene.objects["commanding"]
scene.render.use_persistent_data=True
if draft:
    scene.render.resolution_percentage=100
    scene.cycles.samples=4
else:
    name="Zoth bearded" if final else "Before fit"
    scene["Study"]=name
    scene.render.filepath="//commanding.png"
    (folder/(name+".json")).write_text(json.dumps(dict(corner=corner.tolist(),tips=tusks["tips"],**design),indent=2)+"\n")
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/(name+".blend")))
if draft or final:
    for v in ("commanding","side","front"):
        scene.camera=scene.objects[v]
        scene.render.filepath=str(folder/(("draft-" if draft else "")+v+".png"))
        bpy.ops.render.render(write_still=True)
