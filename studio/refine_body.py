"""Shared-pose and regional-shape refinement against the calibrated body masks."""
import numpy as np
import bpy
from mathutils import Euler, Quaternion, Vector
from bl_ext.blender_org.mpfb.services import RigService
from bl_ext.blender_org.mpfb.ui.model._modelsubpanels import _category_identifier
from check_targets import normals,crossings
from workflow import read, write
from body_evidence import view_weights, BodyEvidence, regional_review

from anatomy_controls import MUSCLES, FEET, structural_controls


def refine(folder,baseline,wide,views,measure,width_props,width_names):
    from fit_macros import (rig,scene,skin,project,tris,original,bone_for,supports,cameras,saved_cameras,
                            body, initial, set_macros, macro_names, lower, upper)
    weights=view_weights(views)
    transforms=read(folder/"appearance.json").get("body_image_transforms",{})
    evidence={v:BodyEvidence(obs,original[v],transforms.get(v,[1,0,0]),v) for v,obs in views.items()}
    mirror={}
    knee_sigma={}
    if "front" in views and "back" in views:
        # Input preparation registers these masks by crown, pelvis and floor.
        front,rear=views["front"].target,views["back"].target[:,::-1]
        if front.shape==rear.shape:
            mirror["iou"]=np.count_nonzero(front&rear)/max(1,np.count_nonzero(front|rear))
            for side in ("L","R"):
                key="knee."+side
                if not all(key in original[v] for v in ("front","back")):
                    continue
                f,b=(original[v][key] for v in ("front","back"))
                delta=float(np.linalg.norm(np.array(f[:2])-[768-b[0],b[1]]))
                mirror[key]=dict(disagreement_px=delta)
                for v,p in (("front",f),("back",b)):
                    knee_sigma[v,key]=max(p[2],delta/2)
    def uncertainty(v,key):
        return max(1,knee_sigma.get((v,key),original[v][key][2]))
    hand=read(folder/"hand-fit-results.json") if (folder/"hand-fit-results.json").exists() else {}
    curl={s:0. for s in ("L","R")}
    axes=hand.get("curl_axes",{}) if hand.get("method")=="Relaxed hand preset" else {}
    digit_base={n:rig.pose.bones[n].matrix_basis.to_quaternion() for n in axes}
    def set_curl(side,value):
        curl[side]=value
        for name,axis in axes.items():
            if name.endswith("."+side):
                fraction=.62 if "-3." in name else 1.
                rig.pose.bones[name].rotation_quaternion=digit_base[name]@Quaternion(Vector(axis),np.radians(value*fraction))
    # Joint measurements stay in original calibrated body-image coordinates.
    joints={v:[(key,bone_for[key.split(".")[0]]+"."+key.split(".")[1],np.array(pt[:2]))
               for key,pt in original[v].items() if "." in key and key.split(".")[0] in bone_for] for v in views}
    def pins(v):
        return [[k,*project(v,np.asarray(rig.matrix_world@rig.pose.bones[b].head)).tolist(),*pt.tolist()] for k,b,pt in joints[v]]
    floor=supports(wide)
    rig_origin=rig.location.copy()
    original_hits=crossings(baseline,tris)
    original_normals=normals(baseline,tris)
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
    def measurement(points,details=False):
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
            if not weights[v] and not details:
                continue
            points2=pins(v)
            offsets=np.array([row[1:3] for row in points2])-np.array([row[3:5] for row in points2]) if points2 else np.zeros((1,2))
            neck=project(v,np.asarray(rig.matrix_world@rig.pose.bones["neck01"].head))
            directional=evidence[v].measure(pred,neck[1],details)
            sigma=np.array([uncertainty(v,p[0]) for p in points2])
            distances=np.linalg.norm(offsets,axis=1)/sigma if points2 else np.array([0.])
            if details:
                for kind in ("shoulder","hip"):
                    members=[p for p in points2 if p[0].startswith(kind+".")]
                    if members:
                        directional[kind+"_level_error_px"]=float(np.mean([p[2]-p[4] for p in members])/evidence[v].source_scale)
            info[v]=dict(iou=iou,regions=regions,joint_rms_px=float(np.sqrt(np.mean(np.sum(offsets**2,axis=1)))),pins=points2,
                         joint_sigma=float(np.mean(distances)),joint_excess=float(np.mean(np.maximum(distances-2.5,0)**2)),
                         directional=directional,neck_offset=(neck-original[v]["neck"][:2]).tolist())
        return info

    muscle_props=[[_category_identifier(section,name+"-decr-incr",s) for s in (("left","right") if bilateral else ("unsided",))]
                  for _,section,name,bilateral in MUSCLES]
    broad_count=len(width_props)+len(muscle_props)
    foot_props=[[_category_identifier(section,name+"-decr-incr",side)
                 for side in ("left","right")] for _,section,name,_ in FEET]
    props=width_props+muscle_props+foot_props
    names=width_names+[label for label,*_ in MUSCLES+FEET]
    initial_shape=np.array([getattr(scene,p[0]) for p in props])
    shape=initial_shape.copy()
    def set_shape(i,value):
        shape[i]=value
        for prop in props[i]:
            setattr(scene,prop,float(value))

    stages={}
    saved={}
    def record(key,label,points):
        stages[key]=dict(label=label,views=measurement(points,True),angles_deg={k:q.tolist() for k,q in angles.items() if np.any(q)},
                         root_shift_m=shift.tolist(),controls={k:float(x) for k,x in zip(names,shape)})
        saved[key]=points.astype("f")
    record("segment","Segment fit",baseline)
    # This stage predates the local width pass.
    stages["segment"]["controls"]={}
    record("width","Widths and depths",wide)
    def score(info):
        loss=0.
        for v,m in info.items():
            d=m["directional"]
            h=d.get("head_error",{})
            hand_loss=np.mean([1-x for x in d["hands"].values()]) if d["hands"] else 0.
            gap=sum(min(60,abs(g["error_px"])*evidence[v].source_scale) for g in d["gaps"].values())
            loss+=weights[v]*(.78*(1-m["iou"])+.22*(1-np.mean(list(m["regions"].values())))+
                .0009*abs(h.get("axis",0))+.00045*sum(abs(h.get(k,0)) for k in ("height","center","width"))+
                .075*hand_loss+.005*d["contour_cost"]+.00010*gap)
        joint_term=sum(weights[v]*(m["joint_sigma"]+3*m["joint_excess"]) for v,m in info.items())
        return (loss+.012*joint_term+.000002*sum(a@a for a in angles.values())+
                .000025*sum(angles[n]@angles[n] for n in ("neck01","head"))+.12*(shift@shift)+
                .0003*np.sum((shape-initial_shape)**2)+.000003*sum(x*x for x in curl.values()))
    best=score(stages["width"]["views"]) if views else 0
    fine_lock=None
    def preserves_lock(info):
        if fine_lock is None:
            return True
        for v,m in info.items():
            if not weights[v]:
                continue
            head=m["directional"].get("head")
            if not head or abs(head["axis"]-fine_lock[v]["axis"])>3:
                return False
            if max(abs(head[k]-fine_lock[v][k]) for k in ("width","height","center"))>5:
                return False
            if m["joint_excess"]>1e-8:
                return False
        return True
    def accept(points,check_rest=False):
        nonlocal best
        if np.max(np.abs(supports(points)-floor))>.0035:
            return False
        info=measurement(points)
        value=score(info)
        if value>=best-1e-7 or not preserves_lock(info) or any(m["iou"]<stages["width"]["views"][v]["iou"]-.008 for v,m in info.items() if weights[v]):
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

    def shape_pass(indices,steps):
        for step in steps:
            for i in indices:
                old=shape[i];chosen=old
                for sign in (-1,1):
                    candidate=np.clip(old+sign*step,-.75,.75)
                    set_shape(i,candidate)
                    if accept(skin()[0],True):
                        chosen=candidate
                set_shape(i,chosen)
    # Try paired shape directions in addition to scalar steps. Search both
    # signs and use the same measured objective, geometry and floor guards.
    coupled=[
        {"Upper arms":1,"upperarm-scale-vert":1,"upperarm-scale-depth":-.5},
        {"measure-upperarm-circ":1,"upperarm-scale-vert":-1},
        {"Forearms":1,"lowerarm-scale-vert":1,"lowerarm-scale-depth":-.5},
        {"Thighs":1,"upperleg-scale-depth":-1},
        {"measure-thigh-circ":1,"measure-knee-circ":-1,"upperleg-scale-depth":-1},
        {"Calves":1,"lowerleg-scale-horiz":-.6},
        {"measure-calf-circ":1,"lowerleg-scale-horiz":-1,"lowerleg-scale-depth":-1},
        {"Deltoids":1,"Upper back":1,"measure-shoulder-dist":-.5}]
    def group_pass(step,pose=False):
        groups=[(d,{}) for d in coupled]
        if pose:
            # Small counterrotations let the elbow and clavicle move without
            # dragging the wrist as far as a single-bone proposal would.
            groups += [({"measure-upperarm-circ":1},{"upperarm01":6,"lowerarm01":-10}),
                       ({"upperarm-scale-vert":1},{"upperarm01":-6,"lowerarm01":10}),
                       ({"Deltoids":1,"Upper back":1},{"clavicle":10,"upperarm01":-10}),
                       ({"measure-shoulder-dist":1},{"upperarm01":8,"lowerarm01":-10})]
        for group,rotations in groups:
            indices={names.index(k):w for k,w in group.items()}
            axes={k+"."+side:factor*sign for k,factor in rotations.items()
                  for side,sign in (("L",1),("R",-1))}
            old={i:shape[i] for i in indices}
            start={k:angles[k][1] for k in axes}
            def apply(delta):
                for i,w in indices.items():
                    set_shape(i,np.clip(old[i]+w*delta,-.75,.75))
                for k,w in axes.items():
                    angles[k][1]=np.clip(start[k]+w*delta,-12,12)
                return place() if axes else skin()[0]
            chosen=0.
            for delta in (-step,step):
                if accept(apply(delta),True):
                    chosen=delta
            apply(chosen)

    structural=structural_controls(read(folder/"segment-results.json")["controls"])
    structural_props=[[_category_identifier(c["section"],c["name"],s) for s in
                       (("left","right") if c["bilateral"] else ("unsided",))] for c in structural]
    macros=initial.copy()
    def snapshot():
        return (macros.copy(),shape.copy(),[getattr(scene,p[0]) for p in structural_props],
                {n:a.copy() for n,a in angles.items()},shift.copy(),curl.copy(),
                rig.data.copy(),rig.location.copy(),{b.name:b.matrix_basis.copy() for b in rig.pose.bones},
                skin()[0])

    def restore(state):
        macro_values,shape_values,lengths,bone_angles,translation,digits,armature,location,pose,mesh=state
        for i,value in enumerate(shape_values):
            set_shape(i,value)
        for ps,value in zip(structural_props,lengths):
            for p in ps:
                setattr(scene,p,value)
        macros[:]=macro_values
        set_macros(macros)
        angles.update(bone_angles)
        shift[:]=translation
        for side,value in digits.items():
            set_curl(side,value)
        # Re-fitting joints after restoring widths can give different pivots.
        # Restore the saved rest rig and local pose verbatim.
        replaced=rig.data
        rig.data=armature
        if not replaced.users:
            name=replaced.name
            bpy.data.armatures.remove(replaced)
            armature.name=name
        rig.location=location
        bpy.context.view_layer.update()
        for name,matrix in pose.items():
            rig.pose.bones[name].matrix_basis=matrix
        restored=skin()[0]
        if np.max(np.abs(restored-mesh))>1e-5:
            raise RuntimeError("Restoring the cycle changed the saved mesh")
        return restored

    def validate_cycle(state,old_score):
        nonlocal best
        points=skin()[0]
        rest=rest_points()
        current_score=score(measurement(points))
        for mesh,ref,hits in ((points,original_normals,original_hits),(rest,rest_normals,rest_hits)):
            if np.any(np.sum(normals(mesh,tris)*ref,axis=1)<0) or crossings(mesh,tris)-hits:
                reason="geometry"
                break
        else:
            reason=("contact" if np.max(abs(supports(points)-floor))>.0035 else
                    "regression" if current_score>old_score+1e-7 else None)
        if reason:
            restore(state)
            best=old_score
        else:
            best=current_score
            bpy.data.armatures.remove(state[6])
        return reason
    def structure_pass(step):
        for i in range(len(macros)):
            old=chosen=macros[i]
            for sign in (-1,1):
                macros[i]=np.clip(old+sign*step/2,lower[i],upper[i])
                set_macros(macros)
                if accept(place(),True):
                    chosen=macros[i]
            macros[i]=chosen
            set_macros(macros)
        for c,ps in zip(structural,structural_props):
            old=chosen=getattr(scene,ps[0])
            def set_structure(value):
                for p in ps:
                    setattr(scene,p,float(value))
                rig.data.pose_position="REST"
                try:
                    RigService.refit_existing_armature(rig,body)
                finally:
                    rig.data.pose_position="POSE"
            for sign in (-1,1):
                value=np.clip(old+sign*step,-c["bound"],c["bound"])
                set_structure(value)
                if accept(place(),True):
                    chosen=value
            set_structure(chosen)
        place()

    cycles=[]
    failures=[]
    grid_px=max((1/min(obs.scale) for obs in views.values()),default=1.)
    # Area fraction of a one-grid-pixel change along 1% of the observed boundary.
    def boundary_step(mask):
        padded=np.pad(mask,1)
        perimeter=np.count_nonzero(padded[1:]!=padded[:-1])+np.count_nonzero(padded[:,1:]!=padded[:,:-1])
        return .01*perimeter/max(1,np.count_nonzero(mask))
    epsilon=max(.0001,sum(weights[v]*boundary_step(obs.target) for v,obs in views.items()))
    shoulder_report={"status":"Broad fit requires review"}
    if views:
        for cycle,step in enumerate((.12,.06,.03,.015),1):
            before=best
            state=snapshot()
            prior_angles={n:a.copy() for n,a in angles.items()}
            prior_structure=np.array([getattr(scene,p[0]) for p in structural_props]+list(macros))
            # A refit can shift pivots even when all slider proposals lose.
            # Validate that change separately, before it can invalidate every
            # coarse pose proposal and consume the largest pose steps.
            structure_state=snapshot()
            structure_pass(step)
            refit_rejection=validate_cycle(structure_state,before)
            pose_pass((4,2,1) if cycle==1 else (2/cycle,1/cycle))
            shape_pass(range(broad_count),(step,))
            group_pass(step,pose=True)
            points=place()
            rejected=validate_cycle(state,before)
            points=skin()[0]
            record("broad"+str(cycle),"Broad cycle "+str(cycle),points)
            bpy.context.preferences.filepaths.save_version=0
            bpy.ops.wm.save_as_mainfile(filepath=str(folder/f"Broad cycle {cycle}.blend"),copy=True)
            stage=stages["broad"+str(cycle)]
            current=stage["views"]
            structure=np.array([getattr(scene,p[0]) for p in structural_props]+list(macros))
            stage["controls"].update(zip([c["label"] for c in structural]+list(macro_names),structure.tolist()))
            failures=[]
            if rejected:
                failures.append("Restored previous broad checkpoint after "+rejected)
            if len(weights)<2 or "right" not in weights:
                failures.append("Insufficient independent viewing directions")
            for v,m in current.items():
                if not weights[v]:
                    continue
                d=m["directional"]
                h=d.get("head_error")
                sigma=original[v]["neck"][2]
                if not h or abs(h["axis"])>8 or max(abs(h[k]) for k in ("height","width","center"))>sigma:
                    failures.append(v+" head scale or axis")
                if np.linalg.norm(m["neck_offset"])>2*sigma:
                    failures.append(v+" neck placement")
                for p in m["pins"]:
                    if np.linalg.norm(np.subtract(p[1:3],p[3:5]))>2.5*uncertainty(v,p[0]):
                        failures.append(v+" "+p[0]+" alignment")
                for p in m["pins"]:
                    if p[0].startswith("knee."):
                        side=p[0][-1]
                        rows=[r["center_px"] for r in d["rows"] if r["limb"]=="knee-ankle."+side]
                        if len(rows)>1 and abs(rows[-1]-rows[0])*evidence[v].source_scale>uncertainty(v,p[0]):
                            failures.append(v+" shin centerline "+side)
            if max(supports(points))-min(supports(points))>.0035:
                failures.append("Foot contact")
            if (np.max(abs(structure-prior_structure))>.035 or
                max(np.max(abs(a-prior_angles[n])) for n,a in angles.items())>1.5):
                failures.append("Structural controls still moving")
            saturated=[c["label"] for c,ps in zip(structural,structural_props)
                       if abs(getattr(scene,ps[0]))>=c["bound"]-.001]
            decision=rejected or ("locked" if not failures else "converged" if before-best<=epsilon else "cap" if cycle==4 else "continue")
            cycles.append(dict(phase="broad",cycle=cycle,gain=before-best,decision=decision,
                               refit_rollback=refit_rejection,review=list(failures),saturated=saturated))
            print("Broad cycle",cycle,decision,round(before-best,5),failures,flush=True)
            if decision!="continue":
                break
    else:
        failures.append("No usable body silhouettes")
    if views and not failures:
        fine_lock={v:m["directional"]["head"] for v,m in current.items()}
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(folder/"Broad lock.blend"),copy=True)
        for cycle,step in enumerate((.12,.06,.03),1):
            before=best
            state=snapshot()
            shape_pass(range(len(props)),(step,))
            group_pass(step)
            for side in curl:
                if not axes or not any(side in e.visible_hands for e in evidence.values()):
                    continue
                old=chosen=curl[side]
                for delta in (-1,1):
                    trial=np.clip(old+delta*step*120,-14,48)
                    set_curl(side,trial)
                    if accept(skin()[0],True):
                        chosen=trial
                set_curl(side,chosen)
            rejected=validate_cycle(state,before)
            record("fine"+str(cycle),"Fine contour cycle "+str(cycle),skin()[0])
            bpy.ops.wm.save_as_mainfile(filepath=str(folder/f"Fine cycle {cycle}.blend"),copy=True)
            decision=rejected or ("converged" if before-best<=epsilon else "cap" if cycle==3 else "continue")
            cycles.append(dict(phase="fine",cycle=cycle,gain=before-best,decision=decision))
            if decision!="continue":
                break
    if views:
        if failures:
            # A local anatomy preview on the frozen review skeleton. This
            # leaves the structural review and portrait gate in force.
            state=snapshot()
            before=best
            limb_indices=[i for i,name in enumerate(names) if name in
                          ("Upper arms","Forearms","Thighs","Calves","Deltoids","Upper back","measure-upperarm-circ",
                           "measure-calf-circ","measure-thigh-circ","measure-knee-circ") or
                          name.startswith(("upperarm-scale","lowerarm-scale","upperleg-scale","lowerleg-scale"))]
            for step in (.24,.15,.09,.045):
                group_pass(step)
                shape_pass(limb_indices,(step,))
            rejected=validate_cycle(state,before)
            cycles.append(dict(phase="limb contour preview",cycle=1,gain=before-best,
                               decision=rejected or "review"))
        from shoulder_fit import fit_shoulders,fit_inner_contours
        def valid_geometry(posed, unposed):
            return (not np.any(np.sum(normals(posed,tris)*original_normals,axis=1)<0)
                    and not crossings(posed,tris)-original_hits
                    and not np.any(np.sum(normals(unposed,tris)*rest_normals,axis=1)<0)
                    and not crossings(unposed,tris)-rest_hits
                    and preserves_lock(measurement(posed)))
        record("muscle","Regional volume",skin()[0])
        inner=fit_inner_contours(folder,rest_points,measure,valid_geometry)
        inner_values={k:v["value"] for k,v in inner.items()}
        record("reconciled","Before shoulder contour",skin()[0])
        stages["reconciled"]["controls"].update(inner_values)
        controls,shoulder_report=fit_shoulders(folder,rest_points,measure,valid_geometry)
        record("shoulders","Trapezius and deltoid contour",skin()[0])
        stages["shoulders"]["controls"].update(inner_values)
        stages["shoulders"]["controls"].update(controls)
    final=skin()[0]
    in_rest=rest_points()
    for view,(matrix,scale) in saved_cameras.items():
        assert cameras[view].matrix_world==matrix and cameras[view].data.ortho_scale==scale
    regional=regional_review(stages["shoulders"]["views"],weights,evidence) if views else ["Missing masks"]
    if shoulder_report.get("after_px"):
        for v,err in shoulder_report["after_px"].items():
            if err>2*grid_px or shoulder_report["after_angle_error_deg"].get(v,0)>6:
                regional.append(v+" shoulder contour")
    else:
        regional.append("Shoulder contour unavailable")
    report=dict(regional_review=regional,body_ready=not failures and not regional,
        stages=stages,cycles=cycles,broad_locked=not failures,review=failures,
        view_weights=weights,mirror=mirror,convergence_tolerance=epsilon,curl_offsets_deg=curl,
        shoulder_fit=shoulder_report,inner_contours=inner if views else {},checks=dict(
        new_posed_crossings=len(crossings(final,tris)-original_hits),
        new_rest_crossings=len(crossings(in_rest,tris)-rest_hits),
        rest_normal_reversals=int(np.count_nonzero(np.sum(normals(in_rest,tris)*rest_normals,axis=1)<0)),
        posed_normal_reversals=int(np.count_nonzero(np.sum(normals(final,tris)*original_normals,axis=1)<0)),
        foot_height_change_mm=((supports(final)-floor)*1000).tolist()),
        limits=dict(bone_axis_degrees=12,root_xy_m=.045,foot_height_drift_m=.0035,
                    head_axis_deg=8,joint_sigma=2.5,structural_delta=.035,stable_axis_deg=1.5,
                    broad_cycles=4,fine_cycles=3,grid_pixel_calibrated_px=grid_px,
                    regional_mae_grid=2,gap_grid=4,min_visible=.8,min_band_iou=.80,min_hand_iou=.70,
                    shoulder_angle_deg=6,shape_bound=.75),
        objective="Direction-weighted silhouette, regional, head, hand and limb errors with uncertainty-weighted joints and pose priors")
    write(folder/"pose-shape-results.json",report)
    np.savez_compressed(folder/"body-stages.npz",**saved)
    np.savez_compressed(folder/"body-rest.npz",points=in_rest.astype("f"))
    return final
