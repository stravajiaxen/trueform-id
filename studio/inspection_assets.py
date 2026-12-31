"""Build camera-matched clay layers and shared-topology stage meshes for fit inspection."""
import numpy as np
from PIL import Image
from workflow import ROOT,read,write
import sys
sys.path.insert(0,str(ROOT/"tools"))
from uv_raster import raster
from inputs import HEAD, fields
from silhouette import MaskView,Silhouette


def clay(points,faces,camera,size):
    width,height=size
    xy=points@camera[:,:3].T+camera[:,3]
    toward=np.cross(camera[1,:3],camera[0,:3])
    toward/=np.linalg.norm(toward)
    normal=np.cross(points[faces[:,1]]-points[faces[:,0]],points[faces[:,2]]-points[faces[:,0]])
    vertex_normals=np.zeros_like(points)
    for corner in faces.T:
        np.add.at(vertex_normals,corner,normal)
    vertex_normals/=np.maximum(np.linalg.norm(vertex_normals,axis=1,keepdims=True),1e-9)
    light=toward+.5*camera[0,:3]/np.linalg.norm(camera[0,:3])+[0,0,.7]
    light/=np.linalg.norm(light)
    diffuse=np.clip(vertex_normals@light,0,1)
    depth=points@toward
    zbuffer=np.full((height,width),-np.inf)
    rgba=np.zeros((height,width,4),"uint8")
    triangles=xy[faces]-.5
    for y,x,k,b in raster(triangles,width,height):
        np.maximum.at(zbuffer,(y,x),np.sum(b*depth[faces[k]],axis=1))
    for y,x,k,b in raster(triangles,width,height):
        visible=np.abs(np.sum(b*depth[faces[k]],axis=1)-zbuffer[y,x])<1e-6
        value=np.sum(diffuse[faces[k[visible]]]*b[visible],axis=1)
        rgba[y[visible],x[visible],:3]=np.array([201,213,220])*(.43+.57*value[:,None])
        rgba[y[visible],x[visible],3]=255
    return Image.fromarray(rgba)


def build_inspection(folder,geometry):
    reports=read(folder/"pose-shape-results.json")
    appearance=read(folder/"appearance.json")
    face_labels={v:{str(i):label for label,i in mapping.items()} for v,mapping in HEAD.items()}
    head_labels={"earpreview":"Ear placement preview (not applied)","headbase":"Head baseline","outline":"Outline only","likeness":"Facial fit"}
    faces=geometry["f"].astype("<u4")
    renderer=Silhouette(faces.astype(int))
    meta=dict(groups={},faces=len(faces),vertices=len(geometry["p"]),views={},checks=reports["checks"])
    meta["body_review"]={k:reports[k] for k in ("broad_locked","body_ready","regional_review","review","mirror","cycles","view_weights") if k in reports}
    detection=read(folder/"detection-results.json") if (folder/"detection-results.json").exists() else {}
    doc=read(folder/"character.json")
    meta["observations"]={}
    with np.load(folder/"silhouettes.npz") as masks,(folder/"inspection.bin").open("wb") as binary:
        binary.write(faces.tobytes())
        for kind in ("body","head"):
            stage_list=[]
            slots=[key for key in masks if key.startswith(kind+"-") and key in geometry]
            if not slots:
                continue
            for slot in slots:
                with Image.open(folder/(slot+".png")) as im:
                    meta["views"][slot]=list(im.size)
                Image.fromarray((255*masks[slot]).astype("uint8")).save(folder/("inspect-"+slot+"-mask.png"))
                def save_edge(mask,name,color):
                    from scipy.ndimage import binary_erosion
                    pixels=np.zeros((*mask.shape,4),np.uint8)
                    pixels[mask.astype(bool)^binary_erosion(mask,iterations=2)]=color
                    Image.fromarray(pixels).save(folder/f"inspect-{slot}-{name}.png")
                save_edge(masks[slot],"edge",(255,183,73,255))
                if slot=="body-front" and "body-back" in masks:
                    save_edge(masks["body-back"][:,::-1],"mirror",(122,228,234,255))
                observed=doc.get("marks",{}).get(slot,{})
                candidates=detection.get("marks",{}).get(slot,{})
                scale,dx,dy=appearance.get("body_image_transforms",{}).get(slot.split("-")[1],[1,0,0]) if kind=="body" else (1,0,0)
                observations={}
                for label in sorted(set(fields(slot))|observed.keys()):
                    p=observed.get(label)
                    if p is None:
                        observations[label]=dict(source="Unavailable")
                        continue
                    if label in detection.get("manual",{}).get(slot,[]) or p!=candidates.get(label):
                        origin="Manual"
                    elif label in ("crown","floor") or "edge" in label and kind=="body" or label=="nose tip" and any("silhouette" in n for n in detection.get("notes",{}).get(slot,[])):
                        origin="Silhouette"
                    elif label=="neck" or label.startswith(("finger.","knuckle.")):
                        origin="Estimated from detected joints"
                    else:
                        origin="Detected"
                    observations[label]=dict(source=origin,xy=[p[0]*scale+dx,p[1]*scale+dy],
                                             sigma=(p[2]*scale if len(p)>2 else 14))
                meta["observations"][slot]=observations
            with np.load(folder/(kind+"-stages.npz")) as states:
                for key in states.files:
                    points=states[key].astype("<f4")
                    source=reports["stages"].get(key,{})
                    stage=dict(id=key,label=source.get("label",head_labels.get(key,key)),offset=binary.tell(),views={},
                               controls=source.get("controls",{}),angles=source.get("angles_deg",{}),
                               shift=source.get("root_shift_m",[]))
                    if key=="likeness":
                        stage["controls"]=read(folder/"head-results.json")["controls"]
                    binary.write(points.tobytes())
                    for slot in slots:
                        view=slot.split("-")[1]
                        size=np.array(meta["views"][slot])
                        draw_size=np.maximum(1,np.rint(size*min(1,768/max(size))).astype(int))
                        camera=geometry[slot]
                        img=clay(points,faces,camera*(draw_size/size)[:,None],draw_size)
                        img.save(folder/f"inspect-{slot}-{key}.png")
                        obs=MaskView(masks[slot],size)
                        xy=points@camera[:,:3].T+camera[:,3]
                        iou=obs.compare(renderer,xy)[0]
                        if kind=="body":
                            info=source["views"][view]
                            pins=info["pins"];regions=info["regions"]
                        else:
                            pins=[[face_labels[view].get(idx,idx),*xy[int(idx)].tolist(),*target[:2]]
                                  for idx,target in appearance["head"][view].items()]
                            regions={}
                        error=np.asarray([np.subtract(pin[1:3],pin[3:5]) for pin in pins])
                        stage["views"][slot]=dict(iou=iou,pins=pins,regions=regions,
                            rms=float(np.sqrt(np.mean(np.sum(error**2,axis=1)))) if pins else None)
                        if kind=="body":
                            stage["views"][slot]["directional"]=info.get("directional",{})
                        profile_field={"reconciled":"before_px","shoulders":"after_px"}.get(key)
                        profile=reports.get("shoulder_fit",{}).get(profile_field,{})
                        if kind=="body" and view in profile:
                            stage["views"][slot]["shoulder_error_px"]=profile[view]
                            angle_field=profile_field.replace("_px","_angle_error_deg")
                            angles=reports["shoulder_fit"].get(angle_field,{})
                            if view in angles:
                                stage["views"][slot]["shoulder_angle_error_deg"]=angles[view]
                    if key=="earpreview":
                        stage["controls"]=read(folder/"head-results.json")["ear_preview"]["controls"]
                    stage_list.append(stage)
            meta["groups"][kind]=stage_list
        if (folder/"body-rest.npz").exists() and meta["groups"].get("body"):
            with np.load(folder/"body-rest.npz") as state:
                meta["groups"]["body"][-1]["rest_offset"]=binary.tell()
                binary.write(state["points"].astype("<f4").tobytes())
    write(folder/"inspection.json",meta)
