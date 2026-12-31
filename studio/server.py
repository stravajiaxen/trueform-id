"""Single-user Trueform site. All mutable files live outside the study tree."""
import io, time, threading, uuid, json, zipfile, re, shutil, sys, webbrowser, subprocess, urllib.request, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
import mimetypes
from workflow import ROOT, SITE, read, write, run, BODY, REGIONS
from inputs import SLOTS, ANATOMY, EXTRAS, TRAITS, DETAIL, fields, unpack, save_image, prepare, validate
from download_models import MODEL_DIR, MODELS
from example import SAMPLE, SCENE, NAME, example
from inputs import PACK, traits, pending_refinements, validate_pack

HOME=ROOT/".trueform"/"characters"
LOCK=threading.RLock()
POOL=ThreadPoolExecutor(1)
RUNNING=("Queued","Running")
VISION_PYTHON=ROOT/".trueform"/"vision-env"/("Scripts/python.exe" if os.name=="nt" else "bin/python")

def vision_ready():
    return VISION_PYTHON.is_file() and all((MODEL_DIR/(m+".task")).is_file() for m in MODELS.values())

def detect_inputs(out,folder,slots):
    snap=read(out/"character.json")
    with (out/"run.log").open("ab") as log:
        subprocess.run([str(VISION_PYTHON),str(SITE/"detect.py"),str(out),*slots],stderr=log,stdout=log,
                       check=True,timeout=180,env=dict(os.environ,MPLCONFIGDIR=str(ROOT/".trueform"/"mpl")))
    report=read(out/"detection-results.json")
    with LOCK:
        draft=read(folder/"character.json")
        for slot,p in report["marks"].items():
            if draft.get("revisions",{}).get(slot)==snap.get("revisions",{}).get(slot):
                draft.setdefault("suggestions",{})[slot]=p
        write(folder/"character.json",draft)
    for slot,p in report["marks"].items():
        report.setdefault("manual",{})[slot]=list(snap["marks"].get(slot,{}))
        snap["marks"][slot]={**p,**snap["marks"].get(slot,{})}
    write(out/"detection-results.json",report)
    write(out/"character.json",snap)
    for slot in slots:
        view=slot.split("-")[1]
        if slot.startswith("body"):
            needed=["crown","neck","hip.R","ankle.R"]
            if view!="right":
                needed+=["hip.L","ankle.L"]
            if not (out/"macro-observations.json").exists():
                needed+=EXTRAS
        else:
            needed=["skin sample"] if view=="front" else []
            if any(snap["features"].get(k) for k in ("beard","tusks")):
                needed+=fields(slot) if view=="front" else ["outer eye","mouth corner","chin edge"]
        missing=[key for key in needed if key not in snap["marks"][slot]]
        if missing:
            raise ValueError(f"Review {slot} and mark: "+", ".join(missing))
    prepare(out,snap["marks"],report["contours"])
def uid():
    return uuid.uuid4().hex[:12]

def create(name="New character",archive=None,demo=False):
    folder=HOME/uid()
    folder.mkdir(parents=True)
    info,marks={},{}
    if demo:
        marks=example(folder)
    if archive:
        info,marks=unpack(folder,archive)
    doc=dict(id=folder.name,name=str(info.get("name",name)).strip()[:80] or "Untitled",
             use_saved=info.get("use_saved",True) is True,
             profile=str(info.get("profile",""))[:512],marks=marks,features=traits(info),demo=demo,runs=[],current=None)
    write(folder/"character.json",doc)
    return folder

def start(folder,doc):
    state=describe(folder)
    if state["missing"]:
        raise ValueError("Prepare "+state["missing"][0])
    if any(r["status"] in RUNNING for r in state["history"]):
        raise ValueError("Already running")
    rid=uid()
    out=folder/rid
    out.mkdir()
    if state["refined"]:
        validate_pack(folder)
    for name in DETAIL+(list(PACK) if state["refined"] else [])+[k+".png" for k in SLOTS]+["character.json"]:
        if (folder/name).exists():
            shutil.copyfile(folder/name,out/name)
    slots=[k for k in ANATOMY if any(p not in doc["marks"].get(k,{}) for p in state["labels"][k])]
    if not slots:
        prepare(out,doc["marks"])
    job=dict(id=rid,status="Queued",stage="Waiting for Blender",parent=doc["current"],
             features=traits(doc),refined=state["refined"],
             regional=all((out/(x+"-observations.json")).exists() for x in REGIONS))
    write(out/"status.json",job)
    doc["runs"].insert(0,rid)
    write(folder/"character.json",doc)
    def worker():
        def status(stage,state="Running"):
            with LOCK:
                job.update(stage=stage,status=state)
                write(out/"status.json",job)
        try:
            if slots:
                status("Detecting reference features")
                detect_inputs(out,folder,slots)
            run(out,status)
            report=out/"pose-shape-results.json"
            broad_pending=report.exists() and read(report).get("broad_locked") is False
            regional_pending=report.exists() and read(report).get("regional_review")
            status("Review the broad body · fine anatomy and portrait deferred" if broad_pending
                   else "Review regional anatomy · portrait deferred" if regional_pending
                   else "Review the unarmored candidate","Ready")
        except Exception as e:
            with (out/"run.log").open("a",encoding="utf8") as log:
                print(str(e),file=log)
            status(str(e) if isinstance(e,ValueError) else job["stage"],"Failed")
    POOL.submit(worker)

def describe(folder):
    doc=read(folder/"character.json")
    detailed=(folder/"macro-observations.json").is_file()
    images=[k for k in SLOTS if (folder/(k+".png")).is_file()]
    doc["features"]=traits(doc)
    labels={k:fields(k,detailed,doc["features"]) for k in SLOTS}
    automatic=vision_ready()
    missing=[]
    for k in ANATOMY:
        required=labels[k]
        if automatic:
            required=[label for trait,views in TRAITS.items() if doc["features"][trait] and k.startswith("head-")
                      for label in views[k.split("-")[1]]]
        if k not in images or any(p not in doc["marks"].get(k,{}) for p in required):
            missing.append(k)
    history=[]
    for rid in doc["runs"]:
        out=folder/rid
        job=read(out/"status.json")
        job["reports"]=sorted(p.name for p in out.glob("*results.json"))
        job["inspection"]=(out/"inspection.json").is_file()
        history.append(job)
    packed=(folder/"recipe.json").exists()
    doc["use_saved"]=doc.get("use_saved",True)
    return dict(**doc,images=images,labels=labels,missing=missing,history=history,automatic=automatic,
                packed=packed,refined=packed and doc["use_saved"] and not pending_refinements(folder,doc),
                approved=doc["demo"] and (HOME.parent/"approved/mesh.json").is_file(),
                regional=all((folder/(x+"-observations.json")).exists() for x in REGIONS),
                detailed=detailed)

def bundle(folder,doc):
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("character.json",json.dumps(dict(name=doc["name"],profile=doc["profile"],
                   use_saved=doc.get("use_saved",True),features=traits(doc))))
        z.writestr("marks.json",json.dumps(doc["marks"]))
        for name in DETAIL+list(PACK)+[k+".png" for k in SLOTS]:
            if (folder/name).exists():
                z.write(folder/name,name)
    return stream.getvalue()

def change(folder,action,data):
    doc=read(folder/"character.json")
    if action=="fit":
        start(folder,doc)
    elif action in SLOTS:
        save_image(folder,action,data)
        doc.setdefault("revisions",{})[action]=uid()
        doc.get("suggestions",{}).pop(action,None)
        doc["marks"].pop(action,None)
        if not action.startswith("armor-"):
            for name in list(PACK)+(DETAIL if action.startswith("body-") else []):
                if (folder/name).exists():
                    (folder/name).unlink()
    elif action=="edit":
        info=json.loads(data)
        if "features" in info:
            doc["features"]=traits(info)
        if "use_saved" in info:
            doc["use_saved"]=info["use_saved"] is True
        if "name" in info:
            doc["name"]=str(info["name"]).strip()[:80] or "Untitled"
            doc["profile"]=str(info.get("profile",""))[:512]
        if "marks" in info:
            validate(folder,info["marks"])
            for slot in SLOTS:
                if slot.startswith("armor"):
                    continue
                for key in fields(slot,(folder/"macro-observations.json").is_file(),traits(doc)):
                    if doc["marks"].get(slot,{}).get(key)!=info["marks"].get(slot,{}).get(key):
                        doc["use_saved"]=False
            doc["marks"]=info["marks"]
    elif action=="accept":
        rid=json.loads(data)["run"]
        if rid not in doc["runs"] or read(folder/rid/"status.json")["status"]!="Ready":
            raise ValueError("Choose a completed fit")
        doc["current"]=rid
        write(folder/rid/"decision.json",dict(action="accepted",time=time.time()))
    else:
        raise ValueError("Unknown action")
    write(folder/"character.json",doc)
    return describe(folder)

def lookup(path,body):
    if path=="/characters":
        return [describe(f.parent) for f in sorted(HOME.glob("*/character.json"),
                                                   key=lambda p:p.stat().st_mtime,reverse=True)]
    if body is not None and path in ("/new","/import"):
        return describe(create(archive=body) if path=="/import" else create(body.decode()))
    match=re.fullmatch(r"/c/([0-9a-f]{12})/([a-zA-Z0-9./-]+)",path)
    if not match:
        raise FileNotFoundError
    folder=HOME/match[1]
    item=match[2]
    doc=read(folder/"character.json")
    if body is not None:
        return change(folder,item,body)
    if item=="inputs.zip":
        return bundle(folder,doc)
    if item=="preview.png" and doc["demo"]:
        return SAMPLE/"Front body.png"
    if item in [k+".png" for k in SLOTS]:
        return folder/item
    rid,_,name=item.partition("/")
    if doc["demo"] and rid=="approved" and name in ("mesh.json","mesh.bin","Character.blend"):
        return SCENE if name=="Character.blend" else HOME.parent/"approved"/name
    if rid in doc["runs"] and (name in ("run.log","mesh.json","mesh.bin","Character.blend","character.json",
                                        "landmarks.json","appearance.json","mesh.uv","reference-color.png","inspection.json","inspection.bin") or
            re.fullmatch(r"(body|head)-(front|right|back)\.png",name) or
            re.fullmatch(r"inspect-(body|head)-(front|right|back)-(segment|width|pose|muscle|reconciled|shoulders|headbase|earpreview|outline|likeness|mask|edge|mirror|broad[1-4]|fine[1-3])\.png",name) or
            re.fullmatch(r"(body|head)-(front|right|back)-(before|after)\.png",name) or re.fullmatch("[a-z-]+results.json",name)):
        return folder/rid/name
    raise FileNotFoundError

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.handle_request(False)
    def do_POST(self):
        self.handle_request(True)
    def handle_request(self,post):
        host="127.0.0.1:"+str(self.server.server_port)
        if self.headers.get("Host")!=host or post and (
                self.headers.get("Origin")!="http://"+host or self.headers.get("X-Trueform")!="1"):
            return self.send_error(403)
        path=urlsplit(self.path).path
        source=None
        code=200
        try:
            length=int(self.headers.get("Content-Length",0))
            if not 0<=length<=100_000_000:
                raise ValueError("Upload limit is 100 MB")
            body=self.rfile.read(length) if post else None
            static={"/":SITE/"index.html","/app.js":SITE/"app.js","/fit-review.js":SITE/"fit-review.js","/style.css":SITE/"style.css",
                    "/favicon.ico":SITE/"mark.svg",
                    "/viewer.js":ROOT/"inspector/viewer.js"}
            with LOCK:
                result=static.get(path) or lookup(path,body)
            mime="application/json"
            if isinstance(result,bytes):
                mime="application/zip"
                data=result
            elif hasattr(result,"open"):
                mime=mimetypes.guess_type(result.name)[0] or "application/octet-stream"
                if result.suffix==".log":
                    mime="text/plain"
                source=result.open("rb")
                length=result.stat().st_size
            else:
                data=json.dumps(result,allow_nan=False).encode()
        except Exception as e:
            code=404 if isinstance(e,FileNotFoundError) else 400
            mime="application/json"
            data=json.dumps({"error":str(e) or "Invalid input"}).encode()
        self.send_response(code)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(length if source else len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'")
        self.end_headers()
        if source:
            with source:
                shutil.copyfileobj(source,self.wfile)
        else:
            self.wfile.write(data)

def boot():
    HOME.mkdir(parents=True,exist_ok=True)
    for p in HOME.glob("*/*/status.json"):
        row=read(p)
        if row["status"] in RUNNING:
            write(p,dict(row,status="Interrupted"))
    if not list(HOME.glob("*/character.json")) and (SAMPLE/"Front body.png").exists():
        try:
            create(NAME,demo=True)
        except (OSError,KeyError,ValueError) as error:
            print("Optional local example unavailable:",error)

if __name__=="__main__":
    try:
        http=ThreadingHTTPServer(("127.0.0.1",8766),Handler)
    except OSError:
        if "--open" in sys.argv:
            with urllib.request.urlopen("http://127.0.0.1:8766/characters",timeout=2) as response:
                if isinstance(json.load(response),list):
                    webbrowser.open("http://127.0.0.1:8766/")
                    sys.exit(0)
        raise
    boot()
    inspector=None
    try:
        with urllib.request.urlopen("http://127.0.0.1:8765/api/health",timeout=2) as response:
            if json.load(response).get("service")!="trueform-inspector":
                print("Port 8765 is occupied. Original study links unavailable.")
    except OSError:
        inspector=subprocess.Popen([sys.executable,str(ROOT/"inspector/server.py")])
    print("Trueform ID   http://127.0.0.1:8766/",flush=True)
    if "--open" in sys.argv:
        webbrowser.open("http://127.0.0.1:8766/")
    try:
        http.serve_forever()
    finally:
        if inspector:
            inspector.terminate()
