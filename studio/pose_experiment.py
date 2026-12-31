"""Prepare two matched synthetic body studies from a trusted local rig and its source run.

Run in Blender after paths.py with -- SOURCE_RUN NEW_DIRECTORY. Run the regular
fit_silhouette.py on each generated Segment fit.blend. No input file is saved.
"""
import shutil
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Quaternion
from bl_ext.blender_org.mpfb.ui.model._modelsubpanels import _category_identifier
from bl_ext.blender_org.mpfb.ui.model.modelpanel import MODEL_PROPERTIES
from workflow import read, write
from anatomy_controls import WIDTHS, MUSCLES
from silhouette import Silhouette

source,out=map(lambda p:Path(p).resolve(),sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(source))
from fit_macros import body,rig,scene,skin,tris,project,bone_for
from check_targets import crossings

renderer=Silhouette(tris)
bpy.context.view_layer.objects.active=body
body.select_set(True)
for option in ("prune","refit","symmetry"):
    MODEL_PROPERTIES.set_value(option,option=="prune",entity_reference=scene)
arms=[rig.pose.bones["upperarm01."+s] for s in ("L","R")]
poses=[(b.matrix_basis.to_quaternion(),(rig.matrix_world@b.matrix).to_quaternion()) for b in arms]
def pose(degrees):
    for b,(basis,frame),sign in zip(arms,poses,(-1,1)):
        b.rotation_mode="QUATERNION"
        b.rotation_quaternion=basis@frame.inverted()@Quaternion((0,1,0),sign*np.radians(degrees))@frame
    return skin()[0]

def project_marks(v):
    def head(bone):
        return [*project(v,np.asarray(rig.matrix_world@rig.pose.bones[bone].head)).tolist(),12.]
    marks={"neck":head("neck01")}
    for side in ("R",) if v=="right" else ("R","L"):
        for key,bone in bone_for.items():
            marks[key+"."+side]=head(bone+"."+side)
        marks["finger."+side]=head("finger3-2."+side)
    return marks

def rest():
    rig.data.pose_position="REST"
    try:
        return skin()[0]
    finally:
        rig.data.pose_position="POSE"
        bpy.context.view_layer.update()

truth=rest()
poses_to_test={"relaxed":0,"a-pose":25}
for name,deg in poses_to_test.items():
    folder=out/name
    folder.mkdir()
    points=pose(deg)
    targets={}
    marks={}
    for v in ("front","right","back"):
        xy=project(v,points)
        assert xy[:,0].min()>0 and xy[:,0].max()<768, (v,xy[:,0].min(),xy[:,0].max())
        targets["body-"+v]=renderer.render(xy,(1024,768))
        marks[v]=project_marks(v)
    np.savez_compressed(folder/"silhouettes.npz",**targets)
    np.savez_compressed(folder/"truth.npz",rest=truth,posed=points)
    write(folder/"landmarks.json",dict(image_size=[768,1024],views=marks))
    write(folder/"appearance.json",dict(body_image_transforms={v:[1.,0.,0.] for v in marks}))
    for f in ("macro-observations.json","segment-results.json","fit_macros.py","pose_solver.py"):
        shutil.copyfile(source/f,folder/f)

# Identical control reset. The test varies only arm abduction. Segment rig,
# all other pose channels and global proportions are carried across.
report=read(source/"pose-shape-results.json")
for label in [*report["shoulder_fit"]["controls"],*report.get("inner_contours",{})]:
    body.shape_key_remove(body.data.shape_keys.key_blocks[label])
for section,stem,bilateral in WIDTHS+[(section,stem,b) for _,section,stem,b in MUSCLES]:
    if section not in ("arms","legs"):
        continue
    for side in (("left","right") if bilateral else ("unsided",)):
        setattr(scene,_category_identifier(section,stem+"-decr-incr",side),0.)
for name,deg in poses_to_test.items():
    points=pose(deg)
    print(name,len(crossings(points,tris)),"starting crossings")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/name/"Segment fit.blend"),copy=True)
write(out/"experiment.json",dict(reference=bpy.data.filepath,source=str(source),additional_abduction_deg=poses_to_test,
      reset="Arm and leg widths, depths, circumferences, muscles and local shoulder keys",
      fixed_inputs="Same rest shape, starting rig, cameras, shared pose except arm abduction and exact projected landmarks",
      limitations="Synthetic study with known topology and calibrated cameras. The body fitter may refine pose and proportions."))
