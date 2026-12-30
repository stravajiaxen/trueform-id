"""Translate original-image annotations into the existing fitters' coordinate grid."""
import io, zipfile, json, math, sys
from PIL import Image, ImageOps
import numpy as np
from workflow import ROOT, VIEWS, REGIONS, read, write

sys.path.insert(0,str(ROOT/"tools"))
from skin_fit import patches

SLOTS = [f"{kind}-{v}" for kind in ("body","armor","head") for v in VIEWS]
ANATOMY = ["body-"+v for v in VIEWS]+["head-front","head-right"]
HEAD = {
    "front": {"outer eye · image left":18,"outer eye · image right":6802,
              "nose wing · image left":288,"mouth corner · image left":424,
              "jaw angle · image left":895,"chin edge · image left":5165},
    "right": {"outer eye":18,"nose tip":297,"ear canal":5455,
              "mouth corner":424,"jaw angle":895,"chin edge":5165}}
# The orthographic pose solver tracks visible joints in subject space.
def visible_joints(view):
    center=["crown","neck"] if view=="back" else ["crown","nose","neck"]
    sides={"front":"RL","right":"R","back":"LR"}[view]
    limb=["shoulder","elbow","wrist","knuckle","finger","hip","knee","ankle"]
    if view!="front":
        limb.append("heel")
    if view!="back":
        limb.append("toe")
    return center+[mark+"."+side for mark in limb for side in sides]
JOINTS={v:visible_joints(v) for v in VIEWS}
EXTRAS = ["floor","shoulders · left edge","shoulders · right edge",
          "waist · left edge","waist · right edge","hips · left edge","hips · right edge"]
DETAIL = [r+"-observations.json" for r in (*REGIONS,"macro")]+["fingers.json"]
FILES = DETAIL+["character.json","landmarks.json","head.json","marks.json"]
PACK=("recipe.json","morphs.bin","groom.bin","albedo.png")
TRAITS={
    "ears": {"front":["ear tip · image left","ear tip · image right"],"right":["ear tip"]},
    "tusks":{"front":["tusk tip · image left","tusk tip · image right"],"right":["tusk tip","tusk base"]},
    "beard":{"front":["beard tip","beard color"],"right":["beard start","beard tip"]}}

def traits(info):
    selected=info.get("features",{})
    if not isinstance(selected,dict) or any(k not in TRAITS or type(v)!=bool for k,v in selected.items()):
        raise ValueError("Expected boolean features for ears, tusks and beard")
    return {k:selected.get(k,False) for k in TRAITS}

def validate_pack(folder):
    """Check the portable data contract before starting a long Blender job."""
    spec=read(folder/"recipe.json")
    if spec.get("version")!=1 or not 0<len(spec["layers"])<=600:
        raise ValueError("Unsupported refinement recipe")
    if spec.get("vertices")!=19158:
        raise ValueError("Expected an MPFB base mesh")
    count=0
    names=set(spec["base"])
    for layer in spec["layers"]:
        n=layer["count"]
        if type(n)!=int or not 0<=n<=spec["vertices"] or layer["name"] in names:
            raise ValueError("Invalid refinement layer")
        if layer["feature"] not in (None,*TRAITS):
            raise ValueError("Unknown feature on refinement layer")
        count+=n
        names.add(layer["name"])
    if (folder/"morphs.bin").stat().st_size!=16*count:
        raise ValueError("Incomplete morph data")
    if "groom" in spec:
        path=folder/"groom.bin"
        if not path.exists() or not 0<path.stat().st_size<=300000*48 or path.stat().st_size%48:
            raise ValueError("Expected groom.bin with six float64 values per root")
        if any(type(i)!=int or not 0<=i<path.stat().st_size//48 for i in spec["groom"].get("excluded",[])):
            raise ValueError("Invalid strand index")
    for item in spec["attachments"]:
        if item["feature"] not in (None,*TRAITS) or len(item["faces"])!=len(item["slots"]):
            raise ValueError("Invalid attachment")
        if any(type(i)!=int or i<0 or i>=len(item["materials"]) for i in item["slots"]):
            raise ValueError("Unknown material slot")
        if any(len(face)<3 or any(type(i)!=int or not 0<=i<len(item["vertices"]) for i in face)
               for face in item["faces"]):
            raise ValueError("Invalid attachment face")

def pending_refinements(folder,doc):
    if not (folder/"recipe.json").is_file():
        return False
    recipe=read(folder/"recipe.json")
    selected=traits(doc)
    available={row["feature"] for row in recipe["layers"]+recipe["attachments"]}
    if "groom" in recipe:
        available.add("beard")
    return any(v and k not in available for k,v in selected.items())

def fields(slot, detailed=False,features=None):
    kind,v=slot.split("-")
    if slot=="head-back":
        return []
    if kind=="armor":
        return ["crown","ear","floor"]
    if kind=="head":
        return list(HEAD[v]) + (["skin sample"] if v=="front" else []) + [
            label for k in TRAITS if (features or {}).get(k) for label in TRAITS[k][v]]
    return JOINTS[v]+([] if detailed else EXTRAS)

def save_image(folder,key,data):
    with Image.open(io.BytesIO(data),formats=("PNG","JPEG","WEBP")) as image:
        if image.width*image.height>20000000 or min(image.size)<32:
            raise ValueError("Use a 32 px or larger image under 20 megapixels")
        ImageOps.exif_transpose(image).convert("RGB").save(folder/(key+".png"))

def validate(folder, marks):
    for k,picks in marks.items():
        if k not in SLOTS or not isinstance(picks,dict):
            raise ValueError("Invalid view")
        with Image.open(folder/(k+".png")) as im:
            for key,p in picks.items():
                if key not in fields(k,False,TRAITS)+["ear","wrist.R","floor"] or not isinstance(p,list) or len(p) not in (2,3):
                    raise ValueError("Unexpected landmark in "+k)
                if not all(type(i) in (float,int) and math.isfinite(i) for i in p) or not (
                        0<=p[0]<im.width and 0<=p[1]<im.height and (len(p)==2 or p[2]>0)):
                    raise ValueError("Check "+k+" "+key+" coordinates")

def unpack(folder, data):
    entries={}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if len(archive.infolist())>40 or sum(f.file_size for f in archive.infolist())>100_000_000:
            raise ValueError("Archive exceeds 40 entries or 100 MB expanded")
        for f in archive.infolist():
            if f.is_dir():
                continue
            name=f.filename.lower().replace("-side.","-right.")
            stem,_,ext=name.rpartition(".")
            if name in entries:
                raise ValueError("Duplicate ZIP entry")
            if name in PACK:
                if name=="albedo.png":
                    save_image(folder,"albedo",archive.read(f))
                elif name=="recipe.json":
                    recipe=json.loads(archive.read(f))
                    if recipe.get("version")!=1 or len(recipe["layers"])>600:
                        raise ValueError("Unsupported refinement pack")
                    write(folder/name,recipe)
                else:
                    (folder/name).write_bytes(archive.read(f))
                entries[name]=True
                continue
            if name in FILES and f.file_size<2_000_000:
                entries[name]=json.loads(archive.read(f))
            elif stem in SLOTS and ext in ("png","jpg","jpeg","webp"):
                save_image(folder,stem,archive.read(f))
                name=stem+".png"
            else:
                raise ValueError("Unexpected ZIP entry: "+name)
            if name in entries and ext!="json":
                raise ValueError("Duplicate image")
            if ext!="json":
                entries[name]=True
    if any(k in entries for k in PACK) and not all(k in entries for k in
            ["recipe.json","albedo.png","morphs.bin",*DETAIL]):
        raise ValueError("A refinement pack needs its texture, controls and full body observations")
    marks=entries.get("marks.json",{})
    for kind,key in [("body","landmarks.json"),("head","head.json")]:
        if key in entries:
            for v,p in entries[key]["views"].items():
                marks[kind+"-"+v]=p
    validate(folder,marks)
    for key in DETAIL:
        if key in entries:
            write(folder/key,entries[key])
    if "recipe.json" in entries:
        validate_pack(folder)
    return entries.get("character.json",{}),marks

def appearance(folder,marks,contours):
    x,y=map(round,marks["head-front"]["skin sample"][:2])
    with Image.open(folder/"head-front.png") as img:
        box=[max(0,x-6),max(0,y-6),min(img.width,x+7),min(img.height,y+7)]
    rgb=patches(folder/"head-front.png",[box])[0]/255
    linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    head={}
    for v,labels in HEAD.items():
        p=marks["head-"+v]
        head[v]={str(idx):p[k] for k,idx in labels.items() if k in p}
        heights=[q[1] for q in head[v].values()]
        if contours.get("head-"+v,{}).get("rows"):
            heights.append(contours["head-"+v]["crown"][1])
        if len(heights)<2 or np.ptp(heights)<5:
            raise ValueError("Check head landmarks in "+v)
    write(folder/"appearance.json",dict(head=head,linear_rgb=linear.tolist(),contours=contours))

def prepare(folder,marks,contours=None):
    validate(folder,marks)
    appearance(folder,marks,contours or {})
    detailed=(folder/"macro-observations.json").exists()
    views,rows,transforms={},{},{}
    for v in VIEWS:
        p=marks["body-"+v]
        path=folder/f"body-{v}.png"
        if detailed:
            with Image.open(path) as im:
                if im.size!=(768,1024):
                    raise ValueError("Prepared observations need 768 × 1024 body images")
            views[v]={k:[*p[k][:2],p[k][2] if len(p[k])==3 else 14] for k in JOINTS[v] if k in p}
            continue
        height=p["floor"][1]-p["crown"][1]
        if height<32:
            raise ValueError("Place floor below crown in "+v)
        scale=980/height
        cx=p["hip.R"][0] if v=="right" else (p["hip.R"][0]+p["hip.L"][0])/2
        dx,dy=384-scale*cx,12-scale*p["crown"][1]
        transforms[v]=[scale,dx,dy]
        def point(key):
            x,y,*sigma=p[key]
            return [x*scale+dx,y*scale+dy,max(1,sigma[0]*scale) if sigma else 14]
        views[v]={k:point(k) for k in JOINTS[v] if k in p}
        rows[v]=[]
        for name in ("shoulders","waist","hips"):
            l,y,_=point(name+" · left edge")
            r,z,_=point(name+" · right edge")
            if r<=l or abs(y-z)>35 or not 60<(y+z)/2<920:
                raise ValueError("Mark opposite edges at the same height for "+v+" "+name)
            rows[v].append([name,round((y+z)/2),l,r,12,"span" if name=="shoulders" else "interval"])
        path.rename(folder/f"original-{v}.png")
        with Image.open(folder/f"original-{v}.png") as im:
            im.transform((768,1024),Image.AFFINE,(1/scale,0,-dx/scale,0,1/scale,-dy/scale),
                         Image.BICUBIC).save(path)
    if not detailed:
        write(folder/"macro-observations.json",dict(image_size=[768,1024],outline_rows=rows,
              knee_ankle_review={v:{} for v in VIEWS}))
    write(folder/"landmarks.json",dict(image_size=[768,1024],local_references=True,views=views))
    # Use matched, normalized body patches. Reject outliers such as clothing.
    job=read(folder/"appearance.json")
    job["body_image_transforms"]=transforms
    samples=[]
    for v in VIEWS:
        p=views[v]
        for a,b in [("neck","hip.R"),("shoulder.R","elbow.R"),("elbow.R","wrist.R"),
                    ("knee.R","ankle.R"),("knee.L","ankle.L")]:
            if a not in p or b not in p:
                continue
            x,y=np.mean([p[a][:2],p[b][:2]],axis=0).round().astype(int)
            if 6<=x<762 and 6<=y<1018:
                rgb=patches(folder/f"body-{v}.png",[(x-6,y-6,x+7,y+7)])[0]/255
                samples.append(np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4))
    if samples:
        job["body_rgb"]=np.median(samples,axis=0).tolist()
    write(folder/"appearance.json",job)
