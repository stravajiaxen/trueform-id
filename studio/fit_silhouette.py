"""Fit body proportions, shared pose and regional anatomy in the calibrated body cameras."""
import sys
from pathlib import Path

import bpy
import numpy as np
from bl_ext.blender_org.mpfb.ui.model._modelsubpanels import _category_identifier
from bl_ext.blender_org.mpfb.ui.model.modelpanel import MODEL_PROPERTIES
from check_targets import crossings, normals
from silhouette import Silhouette, MaskView
from workflow import write

folder=Path(bpy.data.filepath).parent
sys.path.insert(0,str(folder))
from fit_macros import body,scene,skin,tris,project,pose_basis,assert_basis

specs=[
    ("torso","measure-shoulder-dist",False),("torso","torso-scale-depth",False),
    ("torso","measure-bust-circ",False),("torso","measure-waist-circ",False),
    ("hip","hip-scale-horiz",False),("hip","hip-scale-depth",False),
    ("arms","upperarm-scale-horiz",True),("arms","lowerarm-scale-horiz",True),
    ("legs","upperleg-scale-horiz",True),("legs","lowerleg-scale-horiz",True),
    ("legs","upperleg-scale-depth",True),("legs","lowerleg-scale-depth",True)]
props=[[_category_identifier(category,name+"-decr-incr",s)
        for s in (("left","right") if bilateral else ("unsided",))] for category,name,bilateral in specs]
for option in ("prune","refit","symmetry"):
    MODEL_PROPERTIES.set_value(option,option=="prune",entity_reference=scene)
body.select_set(True)
bpy.context.view_layer.objects.active=body
baseline_pose=pose_basis()
baseline=skin()[0]
base_hits=crossings(baseline,tris)
base_normals=normals(baseline,tris)
renderer=Silhouette(tris)
with np.load(folder/"silhouettes.npz") as data:
    views={s.split("-")[1]:MaskView(data[s],[768,1024]) for s in data.files if s.startswith("body-")}

def measure(points):
    return {v:obs.compare(renderer,project(v,points)) for v,obs in views.items()}

def set_value(i,value):
    for prop in props[i]:
        setattr(scene,prop,float(value))

start=np.array([getattr(scene,p[0]) for p in props])
values=start.copy()
initial=measure(baseline)
def cost(metrics,x):
    return sum(1-iou for iou,_ in metrics.values())/max(len(metrics),1)+.0005*np.sum((x-start)**2)
best=cost(initial,values)
for step in (.24,.12,.06):
    for i in range(len(props)):
        saved=values[i]
        chosen=saved
        for delta in (-step,step):
            candidate=np.clip(saved+delta,-.55,.55)
            set_value(i,candidate)
            values[i]=candidate
            points=skin()[0]
            metrics=measure(points)
            score=cost(metrics,values)
            if score>=best or np.any(np.sum(normals(points,tris)*base_normals,axis=1)<0):
                continue
            if not crossings(points,tris)-base_hits:
                best,chosen=score,candidate
        values[i]=chosen
        set_value(i,chosen)
assert_basis(baseline_pose)
from refine_body import refine
final_points=refine(folder,baseline,skin()[0],views,measure,props,[spec[1] for spec in specs])
final=measure(final_points)
write(folder/"silhouette-results.json",dict(body={v:dict(before=initial[v][0],after=final[v][0],
      grid=list(reversed(views[v].target.shape))) for v in views},
      width_pass_controls={spec[1]:float(x) for spec,x in zip(specs,values)},objective="Width pass, shared silhouette pose, regional anatomy, pose recheck and shoulder contour"))
np.savez_compressed(folder/"body-overlays.npz",**{v:np.stack([obs.target,initial[v][1],final[v][1]]) for v,obs in views.items()})
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"Silhouette fit.blend"))
