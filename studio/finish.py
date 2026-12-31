"""Body-first two-view head pass on a generated, unarmored MPFB candidate."""
import sys
from pathlib import Path
import bpy
import numpy as np
from bl_ext.blender_org.mpfb.services import LocationService
from head_proportions import build_controls, search, SPECS
from check_targets import crossings, normals
from parameters import ShapeKeyBindings
from workflow import read, write
from portrait import Portrait, MASK_WEIGHT
from silhouette import Silhouette
import struct

folder = Path(bpy.data.filepath).parent
sys.path.insert(0, str(folder))
from fit_macros import body, rig, skin, project, tris

job = read(folder/"appearance.json")
doc=read(folder/"character.json")
body_report=read(folder/"pose-shape-results.json") if (folder/"pose-shape-results.json").exists() else {}
body_ready=body_report.get("body_ready",body_report.get("broad_locked",True))
if "broad_locked" in body_report and not (folder/"body-rest.npz").exists():
    rig.data.pose_position="REST"
    try:
        np.savez_compressed(folder/"body-rest.npz",points=skin()[0].astype("f"))
    finally:
        rig.data.pose_position="POSE"
        bpy.context.view_layer.update()
if doc.get("features",{}).get("ears"):
    for v,labels in {"front":{"5416":"ear tip · image left","12015":"ear tip · image right"},
                     "right":{"5416":"ear tip"}}.items():
        job["head"][v].update({k:doc["marks"]["head-"+v][name] for k,name in labels.items()})
keys = body.data.shape_keys.key_blocks
basis = np.empty((len(keys["Basis"].data), 3), np.float32)
keys["Basis"].data.foreach_get("co", basis.ravel())
# Derive the taper in the basis mesh's coordinate system, before posing.
# Rig joints have moved with the fitted macros, while Basis is unchanged.
neck = min(basis[i,2] for i in (5165,895,424)) - .045
mask = np.clip((basis[:,2]-neck)/.040, 0, 1)
mask = mask*mask*(3-2*mask)
mask[13380:] = 0
base = skin()[0]
face = (
    ("Nose depth","nose","nose-scale-depth","incr","decr"),
    ("Nose width","nose","nose-scale-horiz","incr","decr"),
    ("Nose position","nose","nose-trans","up","down"),
    ("Mouth width","mouth","mouth-scale-horiz","incr","decr"),
    ("Mouth projection","mouth","mouth-trans","forward","backward"),
    ("Mouth position","mouth","mouth-trans","up","down"),
    ("Jaw drop","chin","chin-jaw-drop","incr","decr"),
    ("Chin width","chin","chin-width","incr","decr"),
    ("Chin projection","chin","chin-prognathism","incr","decr"))
if doc.get("features",{}).get("ears"):
    face+=tuple((side+" pointed ear","ears",side+"-ear-shape","pointed","round") for side in ("l","r"))
portrait_specs=SPECS[3:] if "broad_locked" in body_report else SPECS
definitions, files = build_controls(body,basis,mask,Path(LocationService.get_mpfb_data("targets")),portrait_specs+face)
# A unilateral profile observation constrains the common ear attachment.
# Reserve the final two indices for pointed-ear shape priors.
ear_indices=[]
if "broad_locked" in body_report:
    targets=Path(LocationService.get_mpfb_data("targets"))
    for label,positive,negative in [("Ear height","up","down"),("Ear position","forward","backward")]:
        if label=="Ear position" and "5455" not in job["head"].get("right",{}):
            continue
        pair,paths=build_controls(body,basis,mask,targets,[
            (label,"ears",side+"-ear-trans",positive,negative) for side in ("l","r")])
        files.extend(paths)
        for sign in ("positive","negative"):
            pair[0]["bindings"][sign]+=pair[1]["bindings"][sign]
        index=len(definitions)-(2 if doc.get("features",{}).get("ears") else 0)
        ear_indices.append(index)
        definitions.insert(index,pair[0])
controls = ShapeKeyBindings(definitions,keys)
initial_crown = {v:project(v,base)[:,1].min() for v in ("front","right","back")}

head_tris=tris[(base[tris,2].min(axis=1)>base[5165,2]-.04)]
head_edges=np.unique(np.sort(head_tris[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0)
portraits={}
mask_file=folder/"silhouettes.npz"
if mask_file.exists():
    renderer=Silhouette(tris)
    with np.load(mask_file) as masks:
        for view,marks in job["head"].items():
            slot="head-"+view
            if slot in masks:
                with (folder/(slot+".png")).open("rb") as img:
                    img.seek(16)
                    size=struct.unpack(">II",img.read(8))
                portraits[view]=Portrait(base,marks,view,masks[slot],size,renderer)

def outline_errors(points,view,marks,contour):
    projected=points[:,[0 if view=="front" else 1,2]].copy()
    projected[:,1]*=-1
    if view=="right":
        projected[:,0]*=-1
    top=projected[:,1].min()
    crown=[np.median(projected[projected[:,1]<top+.002,0]),top]
    source=np.vstack(([projected[int(i)] for i in marks],crown))
    target=np.array([p[:2] for p in marks.values()]+[contour["crown"]])
    center=source.mean(axis=0)
    centered=source-center
    scale=np.sum(centered*(target-target.mean(axis=0)))/max(np.sum(centered**2),1e-10)
    unit=max(1,np.ptp(target[:,1])*.035)
    def camera(xy):
        return (xy-center)*scale+target.mean(axis=0)
    errors=list(((camera(source)-target)/unit).ravel())
    a,b=camera(projected[head_edges]).transpose(1,0,2)
    for y,left,right in contour["rows"]:
        hit=(a[:,1]>y)!=(b[:,1]>y)
        if hit.any():
            first,last=a[hit],b[hit]
            xs=first[:,0]+(y-first[:,1])*(last[:,0]-first[:,0])/(last[:,1]-first[:,1])
            errors.extend(((xs.min()-left)/unit*.40,(xs.max()-right)/unit*.40))
        else:
            errors.extend((3.,3.))
    return errors

def errors(x,include_features=True):
    controls.apply(x)
    points = skin()[0]
    residuals = []
    for view, marks in job["head"].items():
        if view in portraits:
            terms=portraits[view].residual(points)
            if include_features and view=="right" and "5455" in marks and ear_indices:
                i=portraits[view].ids.index(5455)*2
                sigma=marks["5455"][2] if len(marks["5455"])>2 else portraits[view].unit
                for j in (i,i+1):
                    terms[j]*=min(3.,portraits[view].unit/max(sigma,1))
            residuals.extend(terms if include_features else terms[-1:])
            continue
        contour=job.get("contours",{}).get("head-"+view,{})
        if contour.get("rows"):
            residuals.extend(outline_errors(points,view,marks,contour))
            continue
        ids = list(map(int,marks))
        target = np.asarray([p[:2] for p in marks.values()],float)
        xy = points[ids][:,[0 if view=="front" else 1,2]].copy()
        xy[:,1] *= -1
        # Fit an orthographic scale and translation independently per close-up.
        xy -= xy.mean(axis=0)
        target -= target.mean(axis=0)
        if xy[:,0] @ target[:,0] < 0:
            xy[:,0] *= -1
        scale = (xy*target).sum()/(xy*xy).sum()
        residuals.extend(((xy*scale-target)/max(np.ptp(target[:,1])*.04,1)).ravel())
    if doc.get("features",{}).get("ears"):
        residuals.extend((x[-2:]-.65)*5)
    residuals.extend((project(v,points)[:,1].min()-y)/4 for v,y in initial_crown.items())
    return np.r_[residuals,x*1.2]

n = len(definitions)
before_hits = crossings(base,tris)
before_normals = normals(base,tris)
def geometry_changes(points):
    return (len(crossings(points,tris)-before_hits),
            int(((normals(points,tris)*before_normals).sum(axis=1)<0).sum()))

def score(values, stage, iteration,include_features=True):
    residual = errors(values,include_features)
    return {"value":float(residual @ residual)}, None, residual[-n-3:-n]
initial = score(np.zeros(n),"initial",0)[0]
framed = lambda crown: np.max(abs(crown)) <= 1.25
def feasible_search(start,include_features=True):
    first=score(start,"initial",0,include_features)[0]
    lowest=first["value"]
    def checked(values,stage,iteration):
        nonlocal lowest
        row,info,crown=score(values,stage,iteration,include_features)
        if row["value"]<lowest and framed(crown):
            if any(geometry_changes(skin()[0])):
                row={"value":float("inf")}
            else:
                lowest=row["value"]
        return row,info,crown
    return search(start,first,checked,framed)

seed=np.zeros(n)
coarse_metrics={}
head_stages={"headbase":base.astype("f")}
def evidence(portrait,points):
    xy=portrait.project(points)
    rms=float(np.sqrt(np.mean(np.sum((xy[portrait.ids]-portrait.target)**2,axis=1))))
    return dict(iou=portrait.mask.compare(renderer,xy)[0],landmark_rms_px=rms)
if body_ready and set(portraits)==set(job["head"]):
    coarse,_=feasible_search(seed.copy(),False)
    controls.apply(coarse)
    points=skin()[0]
    head_stages["outline"]=points.astype("f")
    coarse_metrics={v:evidence(obs,points) for v,obs in portraits.items()}
    if score(coarse,"seed",0)[0]["value"]<initial["value"]:
        seed=coarse
if body_ready:
    x,best = feasible_search(seed) if portraits or job.get("contours") else search(seed,initial,score,framed)
else:
    x=seed
def body_reprojection(points):
    from body_evidence import skull
    from silhouette import MaskView
    measurements={}
    with np.load(mask_file) as masks:
        for view in initial_crown:
            slot="body-"+view
            if slot not in masks:
                continue
            obs=MaskView(masks[slot],[768,1024])
            neck_y=project(view,np.asarray(rig.matrix_world@rig.pose.bones["neck01"].head))[1]
            models=[obs.compare(renderer,project(view,p))[1] for p in (base,points)]
            sizes=[skull(m,neck_y,obs.scale) for m in models]
            if all(sizes):
                measurements[view]={k:sizes[1][k]-sizes[0][k] for k in sizes[0]}
                measurements[view]["neck_boundary_delta_m"]=float(np.max(np.linalg.norm((points-base)[(mask[:len(base)]>0)&(mask[:len(base)]<1)],axis=1),initial=0))
    return measurements
# A gated run may display a separate, uncommitted attachment preview.
ear_preview={}
if not body_ready and ear_indices and "right" in portraits and "5455" in job["head"]["right"]:
    def located(values):
        controls.apply(values)
        return float(np.linalg.norm(portraits["right"].project(skin()[0])[5455]-job["head"]["right"]["5455"][:2]))
    trial=np.zeros(n)
    lowest=initial["value"]
    before=located(trial)
    for step in (.4,.2,.1,.05,.025):
        for i in ear_indices:
            old=trial.copy()
            for sign in (-1,1):
                candidate=old.copy()
                candidate[i]=np.clip(old[i]+sign*step,-.8,.8)
                proposal,_,crown=score(candidate,"ear preview",0)
                if proposal["value"]<lowest and framed(crown) and not any(geometry_changes(skin()[0])):
                    lowest,trial=proposal["value"],candidate
    after=located(trial)
    probe=skin()[0]
    if after<before and np.max(abs(probe[mask[:len(base)]==0]-base[mask[:len(base)]==0]))<1e-6:
        head_stages["earpreview"]=probe.astype("f")
        ear_preview=dict(before_px=before,after_px=after,controls=controls.vector(trial),applied=False)
    controls.apply(x)
for gain in (1.,.75,.5,.25,0.):
    row,_,crown=score(x*gain,"verify",0)
    fitted=skin()[0]
    hits,flips=geometry_changes(fitted)
    reprojection=body_reprojection(fitted) if mask_file.exists() and "broad_locked" in body_report else {}
    stable=all(abs(m["axis"])<=3 and max(abs(m[k]) for k in ("width","height","center"))<=5
               and m["neck_boundary_delta_m"]<=.004 for m in reprojection.values())
    if stable and not hits and not flips and framed(crown) and row["value"] <= initial["value"]+1e-6:
        x*=gain
        break
else:
    raise ValueError("No valid head candidate")
costs=[initial["value"],row["value"]]
controls.verify(x)
protected = mask[:len(base)] == 0
change = float(np.abs(fitted[protected]-base[protected]).max())
assert change < 1e-5, change
if mask_file.exists():
    if body_ready:
        head_stages["likeness"]=fitted.astype("f")
    np.savez_compressed(folder/"head-stages.npz",**head_stages)
    from projection_geometry import export_projection
    export_projection(folder,body,rig,skin,tris,project,portraits,job)
    metrics=read(folder/"silhouette-results.json")
    metrics["head"]={}
    layers={}
    for view,portrait in portraits.items():
        after,projected=portrait.mask.compare(renderer,portrait.project(fitted))
        metrics["head"][view]=dict(before=portrait.before[0],after=after,grid=list(reversed(projected.shape)))
        metrics["head"][view]["landmark_rms_px"]=evidence(portrait,fitted)["landmark_rms_px"]
        if view in coarse_metrics:
            metrics["head"][view]["silhouette_only"]=coarse_metrics[view]
        layers[view]=np.stack([portrait.mask.target,portrait.before[1],projected])
    metrics["head_objective"]=f"{MASK_WEIGHT} × (1 - IoU) per view + facial point error + crown and slider penalties"
    write(folder/"silhouette-results.json",metrics)
    np.savez_compressed(folder/"head-overlays.npz",**layers)
mat = bpy.data.materials.new("Reference skin")
mat.diffuse_color = tuple(job["linear_rgb"])+ (1.,)
mat.use_nodes=True
shader=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
shader.inputs["Base Color"].default_value=mat.diffuse_color
shader.inputs["Roughness"].default_value=.64
body.data.materials.clear()
body.data.materials.append(mat)
if "body_rgb" in job:
    colors=body.data.color_attributes.new(name="Trueform skin",type="FLOAT_COLOR",domain="POINT")
    rgba=np.ones((len(mask),4),dtype=np.float32)
    rgba[:,:3]=np.outer(mask,job["linear_rgb"])+np.outer(1-mask,job["body_rgb"])
    colors.data.foreach_set("color",rgba.ravel())
    node=mat.node_tree.nodes.new("ShaderNodeVertexColor")
    node.layer_name=colors.name
    mat.node_tree.links.new(node.outputs["Color"],shader.inputs["Base Color"])
from features import attachments
summary=attachments(body,rig,doc,folder) if body_ready else {}
observations={view: {"marks":len(marks),"full_mask":view in portraits,"outline_rows":0 if view in portraits else len(job.get("contours",{}).get("head-"+view,{}).get("rows",[]))}
              for view,marks in job["head"].items()}
write(folder/"head-results.json",dict(controls=controls.vector(x),costs=costs,features=summary,
      body_reprojection=reprojection,ear_preview=ear_preview,status="Fitted" if body_ready else "Deferred pending body review",
      new_crossings=hits,normal_reversals=flips,gain=gain,
      protected_max_delta=change,linear_rgb=job["linear_rgb"],observations=observations,
      method="Body checkpoint only" if not body_ready else "Full portrait masks and landmarks in locked close-up cameras" if portraits else "Two-view landmarks, silhouette rows and sampled skin" if any(v["outline_rows"] for v in observations.values())
             else "Two-view proportions and sampled skin base"))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"Character.blend"))

