"""Shared-pose and regional-shape refinement against the calibrated body masks."""
import numpy as np
import bpy
from mathutils import Euler
from bl_ext.blender_org.mpfb.ui.model._modelsubpanels import _category_identifier
from check_targets import normals,crossings
from workflow import write

MUSCLES=[
    ("Chest","torso","torso-muscle-pectoral",False),("Upper back","torso","torso-muscle-dorsi",False),
    ("Deltoids","arms","upperarm-shoulder-muscle",True),("Upper arms","arms","upperarm-muscle",True),
    ("Forearms","arms","lowerarm-muscle",True),("Abdomen","stomach","stomach-tone",False),
    ("Pelvis tone","pelvis","pelvis-tone",False),("Glutes","buttocks","buttocks-volume",False),("Thighs","legs","upperleg-muscle",True),
    ("Calves","legs","lowerleg-muscle",True)]


def refine(folder,baseline,wide,views,measure,width_props,width_names):
    from fit_macros import rig,scene,skin,project,tris,original,bone_for,supports,cameras,saved_cameras
    # Joint measurements stay in original calibrated body-image coordinates.
    joints={v:[(key,rig.pose.bones[bone_for[key.split(".")[0]]+"."+key.split(".")[1]],np.array(pt[:2]))
               for key,pt in original[v].items() if "." in key and key.split(".")[0] in bone_for] for v in views}
    def pins(v):
        return [[k,*project(v,np.asarray(rig.matrix_world@b.head)).tolist(),*pt.tolist()] for k,b,pt in joints[v]]
    floor=supports(wide)
    rig_origin=rig.location.copy()
    original_hits=crossings(wide,tris)
    original_normals=normals(wide,tris)
    def rest_points():
        rig.data.pose_position="REST"
        try:
            return skin()[0]
        finally:
            rig.data.pose_position="POSE"
            bpy.context.view_layer.update()
    rest=rest_points()
    rest_hits=crossings(rest,tris)
    rest_normals=normals(rest,tris)
    poses={}
    angles={}
    frames={}
    for name in ["spine01","spine04","neck01","head"]+[b+"."+s for b in ("clavicle","upperarm01","lowerarm01","wrist","upperleg01","lowerleg01","foot") for s in ("L","R")]:
        bone=rig.pose.bones[name]
        poses[name]=bone.matrix_basis.to_quaternion()
        frames[name]=(rig.matrix_world@bone.matrix).to_quaternion()
        angles[name]=np.zeros(3)
    shift=np.zeros(2)
    def place():
        for name,offset in angles.items():
            bone=rig.pose.bones[name]
            bone.rotation_mode="QUATERNION"
            bone.rotation_quaternion=poses[name]@frames[name].inverted()@Euler(np.radians(offset)).to_quaternion()@frames[name]
        rig.location=rig_origin
        rig.location.x+=float(shift[0])
        rig.location.y+=float(shift[1])
        points=skin()[0]
        rig.location.z+=float(floor.min()-supports(points).min())
        return skin()[0]

    bounds={}
    for v,obs in views.items():
        # Partition the visible silhouette at reference hip and knee heights.
        heights=original[v]
        cuts=[round(np.mean([p[1] for k,p in heights.items() if k.split(".")[0]==joint])*obs.scale[1])
              if any(k.split(".")[0]==joint for k in heights) else round(len(obs.target)*fraction)
              for joint,fraction in (("hip",.53),("knee",.76))]
        bounds[v]=np.clip([0,*cuts,len(obs.target)],0,len(obs.target)).astype(int)
    def measurement(points):
        measured=measure(points)
        info={}
        for v,(iou,pred) in measured.items():
            target=views[v].target
            regions={}
            for name,lo,hi in zip(("Upper body","Thigh band","Lower legs and feet"),bounds[v],bounds[v][1:]):
                a,b=target[lo:hi],pred[lo:hi]
                union=np.count_nonzero(a|b)
                if union:
                    regions[name]=np.count_nonzero(a&b)/union
            points2=pins(v)
            offsets=np.array([row[1:3] for row in points2])-np.array([row[3:5] for row in points2]) if points2 else np.zeros((1,2))
            info[v]=dict(iou=iou,regions=regions,joint_rms_px=float(np.sqrt(np.mean(np.sum(offsets**2,axis=1)))),pins=points2)
        return info

    muscle_props=[[_category_identifier(section,name+"-decr-incr",s) for s in (("left","right") if bilateral else ("unsided",))]
                  for _,section,name,bilateral in MUSCLES]
    props=width_props+muscle_props
    names=width_names+[label for label,*_ in MUSCLES]
    initial_shape=np.array([getattr(scene,p[0]) for p in props])
    shape=initial_shape.copy()
    def set_shape(i,value):
        shape[i]=value
        for prop in props[i]:
            setattr(scene,prop,float(value))

    stages={}
    saved={}
    def record(key,label,points):
        stages[key]=dict(label=label,views=measurement(points),angles_deg={k:q.tolist() for k,q in angles.items() if np.any(q)},
                         root_shift_m=shift.tolist(),controls={k:float(x) for k,x in zip(names,shape)})
        saved[key]=points.astype("f")
    record("segment","Segment fit",baseline)
    # This stage predates the local width pass.
    stages["segment"]["controls"]={}
    record("width","Widths and depths",wide)
    def score(info):
        overlap=np.mean([.78*(1-m["iou"])+.22*(1-np.mean(list(m["regions"].values()))) for m in info.values()])
        joints_loss=np.mean([min(m["joint_rms_px"],120)/1024 for m in info.values()])
        return overlap+.12*joints_loss+.000002*sum(a@a for a in angles.values())+.12*(shift@shift)+.0003*np.sum((shape-initial_shape)**2)
    best=score(stages["width"]["views"]) if views else 0
    def accept(points,check_rest=False):
        nonlocal best
        if np.max(np.abs(supports(points)-floor))>.0035:
            return False
        info=measurement(points)
        value=score(info)
        if value>=best-1e-7 or any(m["iou"]<stages["width"]["views"][v]["iou"]-.008 for v,m in info.items()):
            return False
        if np.any(np.sum(normals(points,tris)*original_normals,axis=1)<0) or crossings(points,tris)-original_hits:
            return False
        if check_rest:
            points=rest_points()
            if np.any(np.sum(normals(points,tris)*rest_normals,axis=1)<0) or crossings(points,tris)-rest_hits:
                return False
        best=value
        return True

    def pose_pass(steps):
        channels=[[(name,ax,1)] for name in ("spine01","spine04","neck01","head") for ax in (0,1)]
        for name in ("upperleg01","lowerleg01","foot","upperarm01","lowerarm01","clavicle","wrist"):
            axes=(0,1,2) if name in ("foot","upperarm01","wrist") else (0,1)
            for ax in axes:
                channels.append([(name+".L",ax,1),(name+".R",ax,1 if ax==0 else -1)])
                channels.extend([[(name+"."+side,ax,1)] for side in ("L","R")])
        for step in steps:
            for axis in (0,1):
                old=shift[axis];chosen=old
                for sign in (-1,1):
                    shift[axis]=np.clip(old+sign*step*.003,-.045,.045)
                    if accept(place()):
                        chosen=shift[axis]
                shift[axis]=chosen
            for channel in channels:
                old=[angles[k][ax] for k,ax,_ in channel]
                chosen=old
                for sign in (-1,1):
                    trial=[float(np.clip(x+sign*m*step,-12,12)) for x,(_,_,m) in zip(old,channel)]
                    for x,(k,ax,_) in zip(trial,channel):
                        angles[k][ax]=x
                    if accept(place()):
                        chosen=trial
                for x,(k,ax,_) in zip(chosen,channel):
                    angles[k][ax]=x
        return place()

    if views:
        record("pose","Shared pose",pose_pass((4,2,1)))
        # Isolated anatomical blocks followed by a smaller shared sweep.
        for step in (.24,.12,.06):
            for i in list(range(len(width_props),len(props)))+list(range(len(width_props))):
                old=shape[i];chosen=old
                for sign in (-1,1):
                    candidate=np.clip(old+sign*step,-.75,.75)
                    set_shape(i,candidate)
                    if accept(skin()[0],True):
                        chosen=candidate
                set_shape(i,chosen)
        record("muscle","Regional anatomy",skin()[0])
        record("reconciled","Pose recheck",pose_pass((1.5,.75)))
        from shoulder_fit import fit_shoulders
        def valid_geometry(posed, unposed):
            return (not np.any(np.sum(normals(posed,tris)*original_normals,axis=1)<0)
                    and not crossings(posed,tris)-original_hits
                    and not np.any(np.sum(normals(unposed,tris)*rest_normals,axis=1)<0)
                    and not crossings(unposed,tris)-rest_hits)
        controls,shoulder_report=fit_shoulders(folder,rest_points,measure,valid_geometry)
        record("shoulders","Trapezius and deltoid contour",skin()[0])
        stages["shoulders"]["controls"].update(controls)
    else:
        shoulder_report={"status":"No body masks"}
    final=skin()[0]
    in_rest=rest_points()
    for view,(matrix,scale) in saved_cameras.items():
        assert cameras[view].matrix_world==matrix and cameras[view].data.ortho_scale==scale
    report=dict(stages=stages,shoulder_fit=shoulder_report,checks=dict(
        new_posed_crossings=len(crossings(final,tris)-original_hits),
        new_rest_crossings=len(crossings(in_rest,tris)-rest_hits),
        rest_normal_reversals=int(np.count_nonzero(np.sum(normals(in_rest,tris)*rest_normals,axis=1)<0)),
        posed_normal_reversals=int(np.count_nonzero(np.sum(normals(final,tris)*original_normals,axis=1)<0)),
        foot_height_change_mm=((supports(final)-floor)*1000).tolist()),
        limits=dict(bone_axis_degrees=12,root_xy_m=.045,foot_height_drift_m=.0035),
        objective="Whole-mask and three regional overlaps, joint reprojection and bounded parameter-change penalties")
    write(folder/"pose-shape-results.json",report)
    np.savez_compressed(folder/"body-stages.npz",**saved)
    return final
