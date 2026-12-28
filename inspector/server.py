"""Read-only local artifact API for Zoth Inspector. Python 3.8+, no dependencies."""
import argparse, hashlib, json, math, mimetypes, os, re, subprocess, threading, sys
from datetime import datetime
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import quote, unquote, urlsplit
try:
    from .manifest import validate as validate_manifest
except ImportError:
    from manifest import validate as validate_manifest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT))
from tools.observations import overlay_record
BLENDER = ROOT / "Blender"
CACHE = HERE / ".cache"
VIEWS = ("commanding", "front", "side")
SCHEMA_PROTOCOL = 3  # launcher compatibility, independent of manifest version
# Explicit mappings established from the study comparison/render scripts and README.
# (saved fit, baseline folder, baseline prefix, purpose, algorithm)
LEGACY = {
 "Surface Fit": ("Zoth fitted.blend","Muzzle Study","","Fit 18 controls to tracked surface landmarks.","Bounded robust least squares"),
 "Silhouette Fit": ("Zoth silhouette.blend","Muzzle Study","","Joint surface landmarks and profile contours; baseline is manual preset.","Bounded iterative contour fit"),
 "Native Fit": ("Zoth native.blend","Muzzle Study","","Add native signed MPFB controls to joint contour fit; baseline is manual preset.","Bounded iterative contour fit"),
 "Chin Fit": ("Zoth chin.blend","Native Fit","","Fit chin, lip rows and ear tips with new controls.","Bounded feature / contour fit"),
 "Tusk Study": ("Zoth fitted.blend","Contour Study","","Fit oral geometry before adding separate tusks.","Bounded feature / contour fit"),
 "Beard Study": ("Zoth bearded.blend","Tusk Study","tusks-","Refine oral geometry and rebuild beard/tusk attachments. Metrics describe the skin fit.","Bounded feature / contour fit"),
 "Orbit Study": ("Zoth orbital.blend","Beard Study","","Fit eyelids, brow creases, cheeks and ear rims.","Robust bounded coordinate descent"),
 "Detail Study": ("Zoth detail fit.blend","Orbit Study","","Refine orbital, ear and lower-face controls.","Robust bounded coordinate descent"),
 "Jaw Wrap Fit": ("Zoth jaw fit.blend","Detail Study","","Fit jaw width and mouth corner wrap; seat tusks afterward.","Robust bounded coordinate descent"),
 "Extended Wrap Fit": ("Zoth extended wrap.blend","Jaw Wrap Fit","","Extend mouth corner wrap bound from 1 to 2; verify skin and tusk contact.","Robust bounded coordinate descent"),
}
def safe(path, root=None):
    root=BLENDER if root is None else root
    p = Path(path).resolve()
    p.relative_to(root.resolve())
    return p
def file_url(path):
    try:
        p = safe(path)
        if p.is_file(): return "/artifact/" + quote(p.relative_to(BLENDER.resolve()).as_posix(), safe="/")
    except (ValueError,OSError): pass
    return None
def read(path):
    return json.loads(safe(path).read_text(encoding="utf-8-sig"))
def num(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def pair(v):
    return isinstance(v,list) and len(v)>=2 and all(num(x) for x in v[:2])
def images(folder,prefix=""):
    return {v:file_url(folder/(prefix+v+".png")) for v in VIEWS}
def manifest_path(folder,p):
    if not isinstance(p,str): return None
    try: return safe(folder/p)
    except (ValueError,OSError): return None
def manifest_url(folder,p):
    path=manifest_path(folder,p)
    return file_url(path) if path else None
def discover():
    parents={p.parent for p in BLENDER.rglob("results.json")}
    parents.update(p.parent for p in BLENDER.rglob("inspector.json"))
    parents={p for p in parents if p.resolve()==p.absolute() and not any(part.startswith("_verification-") for part in p.relative_to(BLENDER).parts)}
    return sorted(parents,key=lambda p: (p.name.casefold(),str(p)))
def history(folder):
    log=folder/"fit.log"
    if not log.is_file(): return []
    log=safe(log)
    rows=[]
    for line in log.read_text(encoding="utf-8",errors="replace").splitlines():
        m=re.match(r"^(Step|Profile iteration)\s+(\d+)\s+([\d.eE+-]+)\s*$",line)
        if m:
            try:
                val=float(m[3])
                if math.isfinite(val): rows.append(dict(iteration=int(m[2]),value=val,phase=m[1]))
            except ValueError: pass
    return rows
def normalize(folder):
    ident=folder.relative_to(BLENDER).as_posix()
    fp=folder/"results.json"
    mf=folder/"inspector.json"
    raw=read(fp) if fp.exists() else {}
    m=read(mf) if mf.exists() else {}
    if not isinstance(raw,dict) or not isinstance(m,dict): raise ValueError("Expected JSON object")
    if m and m.get("schema_version") not in (1,2): raise ValueError("Unsupported inspector manifest version")
    v2=m.get('schema_version')==2
    events=[]
    if v2:
        validate_manifest(m)
        journal=safe(folder/m['history_file'])
        events=[json.loads(line) for line in journal.read_text(encoding='utf-8').splitlines() if line.strip()]
    if m:
        if not isinstance(m.get("states",{}),dict): raise ValueError("Manifest states must be an object")
        for key,entry in m.get("states",{}).items():
            if not isinstance(entry,dict): raise ValueError("Invalid state "+key)
        if "default_state" in m and m["default_state"] not in m.get("states",{}): raise ValueError("Default state not found")

    name=folder.name
    legacy=LEGACY.get(name) if folder.parent==BLENDER else None
    ref=BLENDER/"Commanding Alignment"
    refs={v:file_url(ref/("Commanding crop.png" if v=="commanding" else "Reference - "+v+".png")) for v in VIEWS} if legacy else {}
    states={}
    models={}
    notes=[]
    if legacy:
        model,base,prefix,desc,algo=legacy
        states={"initial":{"label":"Recorded baseline","images":images(BLENDER/base,prefix)},
                "fit":{"label":"Saved fitted result","images":images(folder)}}
        models["fit"]=folder/model
        if name=="Tusk Study":
            states["final"]={"label":"Final with tusks","images":images(folder,"tusks-")}
            models["final"]=folder/"Zoth with tusks.blend"
        if name in ("Silhouette Fit","Native Fit"):
            prev="Surface Fit" if name=="Silhouette Fit" else "Silhouette Fit"
            states["previous"]={"label":"Previous optimization","images":images(BLENDER/prev)}
        if name=="Beard Study": notes.append("Baseline render includes earlier attachments; reported coordinates describe the skin. Saved final includes rebuilt attachments.")
        notes.append("Historical files do not distinguish the global numerical best from the accepted saved fit.")
    else:
        desc="Study artifacts discovered on disk."
        algo=None
        states={"fit":{"label":"Discovered renders (state unspecified)","images":images(folder)}}
        if not m: notes.append("No legacy mapping. Add inspector.json to identify references, model state and objective precisely.")
    # Optional versioned manifest overrides legacy paths/metadata, without mutating results.
    if m:
        name=m.get("name",name); desc=m.get("description",desc); algo=m.get("algorithm",algo)
        notes.extend(n for n in m.get("notes",[]) if isinstance(n,str))
        if "references" in m: refs={v:manifest_url(folder,p) for v,p in m["references"].items()}
        if "states" in m:
            states={};models={}
            for state,s in m["states"].items():
                states[state]={**s,"label":s.get("label",state),"images":{v:manifest_url(folder,p) for v,p in s.get("renders",{}).items()},"iteration":s.get("iteration")}
                states[state].pop('blend',None)
                states[state].pop('renders',None)
                if s.get("blend"): models[state]=manifest_path(folder,s["blend"])
    params=[]
    for key,v in raw.get("sliders",{}).items():
        if not pair(v): continue
        # Surface / profile first 18 and paired native keys, and orbit family use explicit [0,1].
        # Feature fitter also constrains weights via profile optimizer; recorded unchanged keys may not be active.
        bounds=(0,2 if name=="Extended Wrap Fit" and key=="Mouth_corner_wrap" else 1) if legacy else (None,None)
        params.append(dict(name=key,initial=v[0],optimized=v[1],lower=bounds[0],upper=bounds[1],bounds_source="legacy fitter code" if legacy else None))
    if "parameters" in m: params=m["parameters"]
    metrics=[]
    for key,v in raw.get("errors",{}).items():
        if pair(v): metrics.append(dict(name=key,initial=v[0],optimized=v[1],unit="px" if legacy else None,kind="Recorded mean error"))
    for key,v in raw.get("contours",{}).items():
        if isinstance(v,dict) and pair(v.get("mae")): metrics.append(dict(name="contour "+key,initial=v["mae"][0],optimized=v["mae"][1],unit="px",kind="Contour MAE"))
    if "metrics" in m: metrics=m["metrics"]
    landmarks=[]
    contours=[]
    for r in raw.get("points",[]):
        try: landmarks.append(dict(view=r["view"],label=r["feature"],target=[float(r["target_x"]),float(r["target_y"])],initial=r["manual"],fit=r["fit"]))
        except (KeyError,ValueError,TypeError): pass
    for r in raw.get("measurements",[]):
        if isinstance(r,list) and len(r)>=4 and isinstance(r[0],str):
            view,_,label=r[0].partition(" ")
            # Feature fitter stored scalar lip measurements as [value, 0].
            if view in VIEWS and label.split(' ')[0] not in ('seam','opening','upper','lower','curve') and all(pair(x) for x in r[1:4]): landmarks.append(dict(view=view,label=label,target=r[1],initial=r[2],fit=r[3]))
    for r in raw.get("observations",[]):
        if isinstance(r,list) and len(r)>=7 and all(pair(x) for x in r[4:7]): landmarks.append(dict(view=r[1],label=r[0]+": "+r[2],target=r[4],initial=r[5],fit=r[6]))
    if "landmarks" in m: landmarks=m["landmarks"]
    if v2:
        landmarks=[overlay_record(o) for o in m.get('observations',[]) if o['kind']=='image_landmark']
        contours=[overlay_record(o) for o in m.get('observations',[]) if o['kind'] in ('horizontal_contour_sample','crown_silhouette_sample')]
    # Newer fitters report by anatomical group. Derive view-level descriptive
    # distances from recorded coordinates, not from objective weights.
    if legacy and "observations" in raw:
        for v in VIEWS:
            rows=[r for r in landmarks if r["view"]==v]
            if rows:
                means=[sum(math.hypot(r[k][0]-r["target"][0],r[k][1]-r["target"][1]) for r in rows)/len(rows) for k in ("initial","fit")]
                metrics.append(dict(name=v,initial=means[0],optimized=means[1],unit="px",kind="Derived unweighted observation mean",derived=True))

    diagnostics=[{"name":p.stem,"url":file_url(p)} for p in folder.glob("*.png") if p.stem in ("Comparison","Details","Landmarks","Contours","Ears","Jaw","Muzzle","Tusk detail","Mouth","Chin estimate","Face detail")]
    for label, path in m.get("diagnostics",{}).items():
        url=manifest_url(folder,path)
        if url: diagnostics.append(dict(name=label,url=url))
    default=m.get("default_state","fit" if "fit" in states else "best" if "best" in states else next(iter(states),None))
    trace=m.get('history',history(folder))
    if v2:
        # Chart shows the actual accepted solver-step sequence. Full unfiltered
        # evaluations and validation events remain separately available.
        trace=[dict(iteration=e['iteration'],evaluation=e['evaluation'],value=e['value'],phase=e['phase'],components=e['components']) for e in events if e['kind']=='objective_evaluation' and e['phase']=='accepted_step']
    scope="body" if m.get("scope")=="body" else "head"
    raw_url=manifest_url(folder,m["raw_result"]) if "raw_result" in m else file_url(fp)
    return dict(id=ident,name=name,description=desc,algorithm=algo,scope=scope,model_cameras=m.get("model_cameras",{}),date=m.get('started_at') or datetime.fromtimestamp((fp if fp.exists() else mf).stat().st_mtime).isoformat(),date_source='recorded run start' if m.get('started_at') else 'artifact modification time',status=m.get("status","Artifacts available" if any(any(s["images"].values()) for s in states.values()) else "Partial"),references=refs,states=states,default_state=default,views=list(dict.fromkeys(list(refs)+[v for s in states.values() for v in s["images"]])),metrics=metrics,parameters=params,history=trace,events=events,state_roles=m.get('state_roles',{}),objective=m.get("objective"),summary=m.get("summary",{}),landmarks=landmarks,contours=contours,grid=m.get("landmark_grid",[501,585] if legacy else None),diagnostics=diagnostics,notes=notes,raw=raw,manifest=m,models={k:str(p) for k,p in models.items() if p and p.is_file()},raw_url=raw_url)
def list_studies():
    out=[]
    for folder in discover():
        try:
            d=normalize(folder)
            state=d["states"].get(d["default_state"],{})
            out.append(dict(id=d["id"],name=d["name"],description=d["description"],algorithm=d["algorithm"],scope=d["scope"],date=d["date"],status=d["status"],thumbnail=next((p for p in state.get("images",{}).values() if p),None),metric=next((r for r in d["metrics"] if r["name"]=="all"),None)))
        except Exception as e:
            out.append(dict(id=folder.relative_to(BLENDER).as_posix(),name=folder.name,status="Unreadable",error=str(e),date=""))
    return sorted(out,key=lambda x:x["date"],reverse=True)
def get_study(ident):
    folder=safe(BLENDER/ident)
    if not (folder/"results.json").is_file() and not (folder/"inspector.json").is_file(): raise FileNotFoundError(ident)
    return normalize(folder)
def find_blender():
    import shutil
    options=[os.environ.get("ZOTH_BLENDER"),shutil.which("blender"),r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe",r"C:\Program Files\Blender Foundation\Blender\blender.exe"]
    return next((str(p) for p in options if p and Path(p).is_file()),None)
LOCK=threading.Lock()
JOBS={}
def model_job(d,state,start=False):
    path=d["models"].get(state)
    if not path: return {"status":"unavailable","message":"No verified saved Blender model for this state."}
    source=safe(path)
    stat=source.stat()
    key=hashlib.sha256((str(source)+str(stat.st_mtime_ns)+str(stat.st_size)+str((HERE/"export_mesh.py").stat().st_mtime_ns)).encode()).hexdigest()[:24]
    dest=CACHE/key
    meta=dest/"mesh.json"
    with LOCK:
        if meta.is_file() and (dest/"mesh.bin").is_file():
            return {"status":"ready","metadata":"/mesh/"+key+"/mesh.json","mesh":"/mesh/"+key+"/mesh.bin"}
        if key in JOBS: return JOBS[key]
        if not start: return {"status":"not_exported"}
        exe=find_blender()
        if not exe: return {"status":"error","message":"Blender executable not found. Set ZOTH_BLENDER."}
        JOBS[key]={"status":"exporting"}
        def work():
            try:
                dest.mkdir(parents=True,exist_ok=True)
                r=subprocess.run([exe,"--factory-startup","--disable-autoexec","-b",str(source),"--python-exit-code","1","-P",str(HERE/"export_mesh.py"),"--",str(dest)],capture_output=True,timeout=240)
                if r.returncode or not meta.exists(): raise RuntimeError((r.stdout+r.stderr).decode(errors="replace")[-2500:])
                with LOCK: JOBS.pop(key,None)
            except Exception as e:
                with LOCK: JOBS[key]={"status":"error","message":str(e)}
        threading.Thread(target=work,daemon=True).start()
        return JOBS[key]
class Handler(BaseHTTPRequestHandler):
    def send_json(self,obj,code=200):
        data=json.dumps(obj,allow_nan=False).encode()
        self.send_response(code);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(data)
    def serve_file(self,p):
        if not p.is_file(): raise FileNotFoundError(str(p))
        self.send_response(200);self.send_header("Content-Type",mimetypes.guess_type(str(p))[0] or "application/octet-stream");self.send_header("Content-Length",str(p.stat().st_size));self.send_header("X-Content-Type-Options","nosniff");self.end_headers()
        import shutil
        with p.open("rb") as f: shutil.copyfileobj(f,self.wfile)
    def do_GET(self):
        path=unquote(urlsplit(self.path).path)
        try:
            if path=="/api/health": return self.send_json({"service":"trueform-inspector","protocol":SCHEMA_PROTOCOL,"manifest_versions":[1,2]})
            if path=="/api/studies": return self.send_json(list_studies())
            if path.startswith("/api/study/"):
                d=get_study(path[len("/api/study/"):]); d["models"]=list(d["models"]);return self.send_json(d)
            if path.startswith("/api/model/"):
                ident,state=path[len("/api/model/"):].rsplit("/",1)
                return self.send_json(model_job(get_study(ident),state,start=True))
            if path.startswith("/artifact/"):
                p=safe(BLENDER/path[len("/artifact/"):])
                if p.suffix.lower() not in (".png",".jpg",".jpeg",".webp",".json",".jsonl",".csv",".glb"): raise ValueError("Unsupported artifact type")
                return self.serve_file(p)
            if path.startswith("/mesh/"):
                p=safe(CACHE/path[len("/mesh/"):],CACHE)
                if p.name not in ("mesh.json","mesh.bin"): raise ValueError("Unsupported mesh artifact")
                return self.serve_file(p)
            if path in ("/","/index.html","/app.js","/style.css","/viewer.js"): return self.serve_file(HERE/("index.html" if path=="/" else path[1:]))
            raise FileNotFoundError(path)
        except (FileNotFoundError,ValueError) as e: self.send_json({"error":str(e)},404)
        except (BrokenPipeError,ConnectionResetError): pass
        except Exception as e: self.send_json({"error":str(e)},500)
def main():
    global BLENDER,CACHE
    parser=argparse.ArgumentParser();parser.add_argument("--artifacts",type=Path,default=BLENDER);parser.add_argument("--port",type=int,default=8765);parser.add_argument("--cache",type=Path,default=CACHE);parser.add_argument("--open",action="store_true",help="Open the default browser after startup");args=parser.parse_args()
    BLENDER=args.artifacts.resolve();CACHE=args.cache.resolve()
    server=ThreadingHTTPServer(("127.0.0.1",args.port),Handler)
    print("Zoth Inspector: http://127.0.0.1:%d"%args.port,flush=True)
    if args.open:
        import webbrowser
        threading.Timer(.25,webbrowser.open,args=("http://127.0.0.1:%d/"%args.port,)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: server.server_close()
if __name__=="__main__": main()

