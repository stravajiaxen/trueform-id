"""Joint local refinement from the previous render-level fit."""
import bpy, json, sys
import numpy as np
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0,str(Path(__file__).resolve().parent))
from native_controls import controls, Group
from profile_contours import Profile, optimize
out = Path(sys.argv[-1]).resolve()
root = out.parent
prior = root/"Native Fit"
base = json.loads((prior/"results.json").read_text())
refined = "Jaw_chin_breadth" in bpy.context.scene.objects["Zoth MPFB"].data.shape_keys.key_blocks
inputs = root/"Chin Fit" if refined else out
targets = json.loads((inputs/"targets.json").read_text())
scene = bpy.context.scene
obj = scene.objects["Zoth MPFB"]
sub = obj.modifiers["Review subdivision"]
level = sub.levels
sub.levels = sub.render_levels
keys = [k for k in obj.data.shape_keys.key_blocks if k.name.startswith(
    ("Mandible_", "Masseter_", "Brow_", "Muzzle_", "Nose_", "Chin_", "Helix_", "Lip_", "Ear_", "Jaw_"))]
assert len(keys)==(39 if refined else 29)
blocks = obj.data.shape_keys.key_blocks
keys.append(Group([blocks[s+"-ear-trans-up"] for s in ("l","r")]))
paired = len(keys)
keys.extend(controls(obj,prior))
start = np.array([k.value for k in keys])
profile = Profile(scene.objects["side"],scene,obj,root/"Silhouette Fit/profile.json")


def evaluate(t):
    for k,x in zip(keys,t):
        k.value = float(x)
    bpy.context.view_layer.update()
    return obj.evaluated_get(bpy.context.evaluated_depsgraph_get())


def project(view,p):
    uv = world_to_camera_view(scene,scene.objects[view],obj.matrix_world @ Vector(p))
    return np.array([501*uv.x,585*(1-uv.y)])


# Original skin vertices survive the helper mask and two subdivision levels.
rings = [[449,453,462,468,7221,7213,7209],
         [476,481,487,493,7242,7236,7231],
         [447,451,450,455,7210,7211,7207],
         [478,484,490,496,7245,7239,7233]]
rows = base["points"]
def measure(t):
    vertices = evaluate(t).data.vertices
    points,goals,weights,labels = [],[],[],[]
    def add(name,p,g,w):
        labels.append(name)
        points.append(p)
        goals.append(g)
        weights.append(w)
    for r in rows:
        p = np.array(r["barycentric"])@np.array([vertices[i].co for i in r["triangle"]])
        w = float(r["weight"])*(3 if r["view"]=="commanding" else 1)
        if "lower jaw" in r["feature"].lower():
            w *= .15
        add(r["view"]+" "+r["feature"],project(r["view"],p),[float(r["target_"+k]) for k in "xy"],w)
    for view,chin in targets["chin"].items():
        # Inferior symphysis, anterior to the throat.
        add(view+" chin",project(view,vertices[747].co),chin["point"],3.5)
        for j,goal in enumerate(targets["ears"][view]):
            add(view+" ear "+str(j),project(view,vertices[[5416,12015][j]].co),goal,
                {"front":2.2,"side":5.,"commanding":(1.45 if j==0 else 0.)}[view])
    for view,lip in targets["lips"].items():
        def p(i):
            return project(view,vertices[i].co)[1]
        top,bottom,upper,lower = np.array([[p(i) for i in ids] for ids in rings])
        seam = (top+bottom)/2
        for name,vals,w in [("seam",seam,1.6),("opening",bottom-top,6.),
                            ("upper",top-upper,1.1),("lower",lower-bottom,1.1)]:
            for i,val in enumerate(vals):
                add(view+" "+name+" "+str(i),[val,0],[lip[name][i],0],w)
        sag = .5*(p(500)+p(7249))-seam[3]
        add(view+" curve",[sag,0],[lip["curve"],0],3.)
    return np.array(points),np.array(goals),np.array(weights),labels


before,goal,weight,labels = measure(start)
if not refined:
    assert abs(before[:len(rows)]-np.array([r["fit"] for r in rows])).max()<.02
columns = []
for i,x in enumerate(start):
    test = start.copy()
    test[i] = float(x<.5)
    columns.append((measure(test)[0]-before)/(test[i]-x))
matrix = np.stack(columns,axis=-1)
delta,contours = optimize(profile,evaluate,start,start,matrix,before-goal,weight,paired,iterations=3)
fit = start+delta
assert abs(measure(fit)[0]-before-matrix@delta).max()<.02
if refined:
    from profile_contours import interpolate
    sys.path.insert(0,str(root.parent/"assets"))
    from check_targets import crossings,normals
    def mix(t):
        evaluate(t)
        temp = obj.shape_key_add(name="Inspect",from_mix=True)
        points = np.array([v.co[:] for v in temp.data])
        obj.shape_key_remove(temp)
        return points
    obj.data.calc_loop_triangles()
    faces=np.array([tri.vertices[:] for tri in obj.data.loop_triangles if max(tri.vertices)<13380])
    a=mix(start)
    old=crossings(a,faces)
    lip=np.array([k.name.startswith(("Lip_","mouth-","Muzzle_")) for k in keys])
    # Ear and jaw changes can also cause a collision. Try smaller steps there
    # if damping the oral targets alone fails, preserving paired key exclusivity.
    steps=[1.,.85,.7,.55,.4,.25,.1,0.]
    for outside,factor in [(1.,f) for f in steps]+[(a,f) for a in steps[1:-1] for f in (a,.5*a,0.)]:

        t=interpolate(start,fit,outside,paired)
        t[lip]=interpolate(start,fit,factor,paired)[lip]
        b=mix(t)
        if crossings(b,faces)-old or ((normals(a,faces)*normals(b,faces)).sum(axis=1)<0).any():
            continue
        # Check that the front upper lip is not hidden by the opposing lip.
        r=next(r for r in rows if r["view"]=="front" and r["feature"]=="Upper lip seam")
        surf=evaluate(t)
        pt=Vector(np.array(r["barycentric"])@np.array([surf.data.vertices[i].co for i in r["triangle"]]))
        direction=(obj.matrix_world.inverted()@scene.objects["front"].matrix_world).to_3x3()@Vector((0,0,-1))
        hit=surf.ray_cast(pt-direction*3,direction)[1]
        if (obj.matrix_world.to_3x3()@(hit-pt)).length<.00005:
            fit=t
            break
    else:
        raise ValueError("No valid mouth configuration")
    print("Oral step",factor)
    contours=profile.report(profile.sample(evaluate(start)),profile.sample(evaluate(fit)))
after = measure(fit)[0]

summary = dict(contours=contours,previous_errors=base["errors"],errors={},sliders={},measurements=[])
if refined:
    del summary["previous_errors"]
    summary["oral_step"]=factor
    summary["other_step"]=outside
for view in ["all","commanding","front","side"]:
    mask = np.array([view in ("all",r["view"]) for r in rows])
    summary["errors"][view] = [float(np.linalg.norm((p-goal)[:len(rows)][mask],axis=1).mean()) for p in (before,after)]
for i,name in enumerate(labels):
    summary["measurements"].append([name,goal[i].tolist(),before[i].tolist(),after[i].tolist()])
for k,x,y in zip(keys,start,fit):
    for block in getattr(k,"blocks",[k]):
        summary["sliders"][block.name]=[float(x),float(y),None]
print(summary["errors"],flush=True)
print([(k.name,round(float(x),3)) for k,x in zip(keys[18:29],fit[18:29])])
for r in summary["measurements"][52:60]:
    print(r)
(out/"results.json").write_text(json.dumps(summary,indent=2)+"\n")
sub.levels = level
scene.camera = scene.objects["commanding"]
scene["Study"] = out.name
scene.render.filepath = "//commanding.png"
bpy.ops.wm.save_as_mainfile(filepath=str(out/("Zoth fitted.blend" if refined else "Zoth chin.blend")))
