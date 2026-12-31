"""Background Blender probe on an image-only Character.blend. Never saves the scene."""
from pathlib import Path
import sys
import bpy
import numpy as np
from bl_ext.blender_org.mpfb.ui.model._modelsubpanels import _category_identifier
from bl_ext.blender_org.mpfb.ui.model.modelpanel import MODEL_PROPERTIES
from bl_ext.blender_org.mpfb.services import RigService
from anatomy_controls import WIDTHS, MUSCLES, FEET, structural_controls
from workflow import read, write
from silhouette import Silhouette

folder=Path(bpy.data.filepath).parent
sys.path.insert(0,str(folder))
from fit_macros import (body,scene,rig,skin,project,tris,macro_names,initial,
                        lower,upper,set_macros,bone_for)

for option in ("prune","refit","symmetry"):
    MODEL_PROPERTIES.set_value(option,option=="prune",entity_reference=scene)
body.select_set(True)
bpy.context.view_layer.objects.active=body
renderer=Silhouette(tris)
views=("front","right","back")
def capture():
    posed=skin()[0]
    joints={b+"."+s:np.array(rig.matrix_world@rig.pose.bones[b+"."+s].head)
            for b in bone_for.values() for s in ("L","R")}
    rig.data.pose_position="REST"
    try:
        rest=skin()[0]
    finally:
        rig.data.pose_position="POSE"
        bpy.context.view_layer.update()
    return posed,rest,joints

def masks(p):
    return {v:renderer.render(project(v,p),(1024,768)) for v in views}

base,rest,joints=capture()
images=masks(base)
summary={}
arrays={}
def probe(label,kind,apply,start,bounds,step):
    trials=[]
    for sign in (-1,1):
        value=float(np.clip(start+sign*step,*bounds))
        if abs(value-start)<1e-6:
            continue
        apply(value)
        posed,unposed,pins=capture()
        index=str(len(arrays)//2)
        arrays[index+"_posed"]=(posed-base).astype("f")
        arrays[index+"_rest"]=(unposed-rest).astype("f")
        d=np.linalg.norm(posed-base,axis=1)*1000
        shift={k:float(np.linalg.norm(pins[k]-p)*1000) for k,p in joints.items()}
        projections={}
        for v,mask in masks(posed).items():
            width=mask.sum(axis=1)-images[v].sum(axis=1)
            projections[v]=dict(pixels_changed=int(np.sum(mask!=images[v])),
                                width_delta_by_row=width.tolist())
        trials.append(dict(value=value,delta_index=index,moved_vertices=int((d>.01).sum()),
                    peak_mm=float(d.max()),rest_peak_mm=float(1000*np.linalg.norm(unposed-rest,axis=1).max()),
                    joint_shift_mm=shift,projections=projections))
        apply(start)
        drift=float(np.max(abs(skin()[0]-base)))
        if drift>1e-5:
            raise RuntimeError(f"{label} restoration drift {drift}")
    summary[label]=dict(kind=kind,start=float(start),bounds=list(map(float,bounds)),trials=trials)

def native(label,section,name,bilateral,bound,kind):
    ids=[_category_identifier(section,name,s) for s in (("left","right") if bilateral else ("unsided",))]
    start=getattr(scene,ids[0])
    assert all(abs(getattr(scene,k)-start)<1e-5 for k in ids)
    def change(value):
        for k in ids:
            setattr(scene,k,float(value))
    probe(label,kind,change,start,(-bound,bound),.20)

# Preserve actual armature pivots when probing temporary structural refits.
original_rig=rig.data
def refit(apply):
    def change(value):
        previous=rig.data
        rig.data=original_rig.copy()
        if previous!=original_rig and not previous.users:
            bpy.data.armatures.remove(previous)
        apply(value)
    return change

def structural(label,apply,start,bounds,step):
    def assign(value):
        if value==start:
            temp=rig.data
            apply(start)
            rig.data=original_rig
            if temp!=original_rig and not temp.users:
                bpy.data.armatures.remove(temp)
        else:
            refit(apply)(value)
    probe(label,"structure",assign,start,bounds,step)

for category,name,bilateral in WIDTHS:
    native(name,category,name+"-decr-incr",bilateral,.75,"width/depth")
for label,category,name,bilateral in MUSCLES+FEET:
    native(label,category,name+"-decr-incr",bilateral,.75,"regional")
for segment in ("upperarm","lowerarm"):
    native(segment+"-scale-horiz","arms",segment+"-scale-horiz-decr-incr",True,.75,"retired")
keys=body.data.shape_keys.key_blocks
report=read(folder/"pose-shape-results.json")
for label in report.get("inner_contours",{}):
    key=keys[label]
    probe(label,"medial contour",lambda x:setattr(key,"value",x),key.value,(-1,1),.25)
for label in report["shoulder_fit"].get("controls",{}):
    key=keys[label]
    probe(label,"shoulder",lambda x:setattr(key,"value",x),key.value,(0,1),.25)
for key in list(keys):
    if key.name.startswith("Head study · "):
        probe(key.name,"portrait target",lambda x:setattr(key,"value",x),key.value,(0,.8),.2)
# Structural proposals always refit the skeleton. Compare like with like
# and keep the initial pivot shift separate from the slider's response.
saved=base
saved_pins=joints
rig.data=original_rig.copy()
rig.data.pose_position="REST"
try:
    RigService.refit_existing_armature(rig,body)
finally:
    rig.data.pose_position="POSE"
original_rig=rig.data
base,rest,joints=capture()
images=masks(base)
refit_delta=dict(peak_mm=float(np.linalg.norm(base-saved,axis=1).max()*1000),
                 joint_shift_mm={k:float(np.linalg.norm(joints[k]-v)*1000) for k,v in saved_pins.items()})
for c in structural_controls(read(folder/"segment-results.json")["controls"]):
    ids=[_category_identifier(c["section"],c["name"],s)
         for s in (("left","right") if c["bilateral"] else ("unsided",))]
    def update(value):
        for k in ids:
            setattr(scene,k,float(value))
        rig.data.pose_position="REST"
        try:
            RigService.refit_existing_armature(rig,body)
        finally:
            rig.data.pose_position="POSE"
    structural(c["label"],update,getattr(scene,ids[0]),(-c["bound"],c["bound"]),.08)
for i,label in enumerate(macro_names):
    def update(value):
        values=initial.copy()
        values[i]=value
        set_macros(values)
    structural(label,update,initial[i],(lower[i],upper[i]),.05)
write(folder/"control-audit.json",dict(source=Path(bpy.data.filepath).name,structural_refit=refit_delta,
      grid=[768,1024],delta_unit="m",controls=summary))
np.savez_compressed(folder/"control-deltas.npz",**arrays)
print("Measured",len(summary),"control responses")
