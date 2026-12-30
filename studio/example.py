"""Optional historical example. No imported character uses these files."""
import ast
from workflow import BODY, ROOT, VIEWS, read, write
from inputs import DETAIL, HEAD, validate

NAME="Zoth Trueblood"
SAMPLE=ROOT/"Blender/Texture Study 02/Fitted"
SCENE=SAMPLE/"Zoth - Olive.blend"

def example(folder):
    refs=ROOT/"References"
    for v in VIEWS:
        (folder/f"body-{v}.png").write_bytes((refs/f"Zoth Unarmored Body Study - {v.title()} 02.png").read_bytes())
    for v,src in [("front","Draft 02"),("right","Right Side 01")]:
        (folder/f"armor-{v}.png").write_bytes((refs/f"Zoth Upright Reference - {src}.png").read_bytes())
    for name in DETAIL[:-1]:
        (folder/name).write_bytes((BODY/name).read_bytes())
    tree=ast.parse((BODY/"fit_hands.py").read_text(encoding="utf8"))
    write(folder/"fingers.json",next(ast.literal_eval(node.value) for node in tree.body
        if isinstance(node,ast.Assign) and getattr(node.targets[0],"id","")=="observations"))
    marks={"body-"+v:p for v,p in read(BODY/"landmarks.json")["views"].items()}
    # Only the original 2D targets are imported. Never load the benchmark mesh.
    rows=read(ROOT/"Blender/Head Review 07 - Anatomy Refinement/inspector.json")["observations"]
    for v,labels in HEAD.items():
        which="side" if v=="right" else v
        (folder/f"head-{v}.png").write_bytes((ROOT/f"Blender/Commanding Alignment/Reference - {which}.png").read_bytes())
        targets={r["vertex"]:r["target"] for r in rows if r["view"]==which and r["kind"]=="image_landmark"}
        marks["head-"+v]={label:targets[idx] for label,idx in labels.items()}
    marks["head-front"]["skin sample"]=[242,135]
    validate(folder,marks)
    return marks

