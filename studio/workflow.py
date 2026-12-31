"""Run trusted study scripts against an isolated character snapshot."""
from pathlib import Path
import os, sys, json, shutil, subprocess

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
BODY = ROOT / "Blender/Body-First Study 01 - Camera and Pose"
VIEWS = ("front", "right", "back")
REGIONS = ("torso","waist","arm","leg","foot")
BLENDER = os.getenv("ZOTH_BLENDER") or shutil.which("blender") or r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"

def read(path):
    return json.loads(path.read_text(encoding="utf8"))

def write(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False), encoding="utf8")
    tmp.replace(path)

def run(folder, status):
    vision=ROOT/".trueform"/"vision-env"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    fresh=vision.is_file() and not (folder/"recipe.json").exists() and not (folder/"torso-observations.json").exists()
    def image_stage(stage,script):
        status(stage)
        with (folder/"run.log").open("ab") as log:
            subprocess.run([str(vision),str(SITE/script),str(folder)],stdout=log,stderr=subprocess.STDOUT,check=True)
    if fresh:
        image_stage("Extracting full silhouettes","reference_masks.py")
    for script in BODY.glob("*.py"):
        shutil.copyfile(script,folder/script.name)
    def execute(stage, script, source=None, args=()):
        status(stage)
        cmd=[BLENDER,"-b","-noaudio","--disable-autoexec"]
        if source:
            cmd.append(str(folder/source))
        cmd += ["--python-exit-code","1","-P",str(SITE/"paths.py"),"-P",str(folder/script)]
        if args:
            cmd += ["--",*map(str,args)]
        with (folder/"run.log").open("ab") as log:
            log.write(("\n"+stage+"\n").encode())
            subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True,cwd=folder)
    neutral="Neutral MPFB base.blend"
    if (BODY/neutral).exists():
        shutil.copyfile(BODY/neutral,folder/neutral)
    else:
        execute("Neutral rig","create_base.py")
    execute("Cameras and shared pose","fit_pose.py",neutral)
    hands="Shared pose - articulated hands.blend"
    if (folder/"fingers.json").exists():
        execute("Finger articulation","fit_hands.py","Shared pose.blend")
    elif fresh:
        execute("Relaxed hand preset","fit_hands.py","Shared pose.blend",["--relaxed"])
    else:
        shutil.copyfile(folder/"Shared pose.blend",folder/hands)
    execute("Global proportions","fit_macros.py",hands)
    execute("Segment lengths","fit_segments.py","Macro fit.blend")
    source="Segment fit.blend"
    if all((folder/(x+"-observations.json")).exists() for x in REGIONS):
        for stage,script,target in [
            ("Torso","torso","Torso"),("Waist","waist","Waist and pelvis"),
            ("Arms","arms","Arm"),("Legs","legs","Leg"),("Joint reconciliation","joint","Joint body"),
            ("Feet","feet","Foot")]:
            execute(stage,"fit_"+script+".py",source)
            source=target+" fit.blend"
    if (folder/"recipe.json").exists():
        execute("Shoulders, hands and editable facial controls",SITE/"assemble.py",source)
    else:
        if fresh and (folder/"silhouettes.npz").exists():
            execute("Full body silhouette fit",SITE/"fit_silhouette.py",source)
            source="Silhouette fit.blend"
        elif fresh:
            write(folder/"pose-shape-results.json",dict(broad_locked=False,review=["No usable body masks"]))
        execute("Head proportions and color", SITE/"finish.py", source)
        if fresh and (folder/"projection-mesh.npz").exists():
            image_stage("Projecting reference color","paint_reference.py")
            execute("Packing reference texture",SITE/"pack_texture.py","Character.blend")
    execute("Preparing 3D preview", ROOT/"inspector/export_mesh.py","Character.blend",[folder,"--sample-atlas"])
