"""Fit fixed orthographic observations on the render-level MPFB surface."""
import bpy
import csv
import json
import sys
import numpy as np
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

out = Path(sys.argv[-1]).resolve()
root = out.parent
scene = bpy.context.scene
obj = scene.objects["Zoth MPFB"]
sub = obj.modifiers["Review subdivision"]
level = sub.levels
sub.levels = sub.render_levels
assert all(m.show_viewport == m.show_render for m in obj.modifiers)
native = (out/"native.json").exists()
prior_folder = root/("Silhouette Fit" if native else "Surface Fit")
profile_path = (prior_folder if native else out)/"profile.json"
baseline = root/"Surface Fit" if profile_path.exists() else out
with (baseline/"points.csv").open(encoding="utf-8-sig") as stream:
    rows = list(csv.DictReader(stream))
views = [r["view"] for r in rows]
cams = {v:scene.objects[v] for v in set(views)}
size = np.array([scene.render.resolution_x, scene.render.resolution_y])
assert tuple(size)==(501,585)
keys = [k for k in obj.data.shape_keys.key_blocks if k.name.startswith(
    ("Mandible_", "Masseter_", "Brow_", "Muzzle_", "Nose_"))]
assert len(keys)==18 and all(not k.mute for k in keys)
start = np.array([k.value for k in keys])
goal = np.array([[float(r["target_"+a]) for a in "xy"] for r in rows])
manual = np.array([[float(r["manual_"+a]) for a in "xy"] for r in rows])
weight = np.array([float(r["weight"])*(3 if r["view"]=="commanding" else 1) for r in rows])
inv = obj.matrix_world.inverted()

def evaluate(values):
    for k,x in zip(keys,values):
        k.value = float(x)
    bpy.context.view_layer.update()
    return obj.evaluated_get(bpy.context.evaluated_depsgraph_get())

def ray(surface, view, xy):
    cam = cams[view]
    assert cam.data.type == 'ORTHO'
    frame = np.array(cam.data.view_frame(scene=scene))
    u,v = xy/size
    x,y,z = frame.min(0)+np.ptp(frame,axis=0)*[u,1-v,0]
    transform = inv @ cam.matrix_world.normalized()
    ok,p,_,face = surface.ray_cast(transform @ Vector((x,y,0)),
                                  transform.to_3x3() @ Vector((0,0,-1)))
    if not ok:
        raise ValueError((view,xy))
    return p,face

def project(view,p):
    uv = world_to_camera_view(scene,cams[view],obj.matrix_world @ Vector(p))
    return size*[uv.x,1-uv.y]

surface = evaluate(start)
mesh = surface.data
mesh.calc_loop_triangles()
triangles = {}
for tri in mesh.loop_triangles:
    triangles.setdefault(tri.polygon_index,[]).append(tuple(tri.vertices))
anchors = []
for r,xy in zip(rows,manual):
    p,face = ray(surface,r["view"],xy)
    for ids in triangles[face]:
        verts = np.array([mesh.vertices[i].co for i in ids])
        ab = np.linalg.lstsq((verts[1:]-verts[0]).T,np.array(p)-verts[0],rcond=None)[0]
        bary = np.r_[1-ab.sum(),ab]
        if bary.min() >= -0.001:
            anchors.append((face,ids,bary))
            break
    else:
        raise ValueError(r)

# Audit the pilot's cage points against the first visible skin at their projections.
mix = obj.shape_key_add(name="Audit",from_mix=True)
pilot = json.loads((root/"Muzzle Study/pilot.json").read_text())
old = [(v,n,idx,mix.data[idx].co.copy()) for v,d in pilot["vertices"].items() for n,idx in d.items()]
obj.shape_key_remove(mix)
surface = evaluate(start)
audit = []
for v,n,idx,p in old:
    xy = project(v,p)
    hit,_ = ray(surface,v,xy)
    closest = surface.closest_point_on_mesh(p)[1]
    audit.append(dict(view=v,label=n,index=idx,xy=xy.tolist(),
                      nearest_shift_px=float(np.linalg.norm(project(v,closest)-xy)),
                      depth_gap_mm=1000*(obj.matrix_world.to_3x3() @ (hit-p)).length))

def measure(values, validate=False):
    s = evaluate(values)
    points = []
    for v,(face,ids,bary) in zip(views,anchors):
        assert set(ids).issubset(s.data.polygons[face].vertices)
        p = bary @ np.array([s.data.vertices[i].co for i in ids])
        xy = project(v,p)
        if validate:
            hit,_ = ray(s,v,xy)
            gaps.append(1000*(obj.matrix_world.to_3x3() @ (hit-Vector(p))).length)
        points.append(xy)
    return np.array(points)

before = measure(start)
reprojection = float(abs(before-manual).max())
assert reprojection < .02, reprojection
columns = []
for i,x in enumerate(start):
    test = start.copy()
    test[i] = float(x<.5)
    columns.append((measure(test)-before)/(test[i]-x))
matrix = np.stack(columns,axis=-1)
# Bounded ridge regression with Huber loss to reduce the leverage of uncertain outlines.
delta = np.zeros(len(start))
for step in range(60):
    errors = np.linalg.norm(before+matrix@delta-goal,axis=1)
    w = np.repeat(np.sqrt(weight*np.minimum(1,9/np.maximum(errors,1e-6))),2)
    A = matrix.reshape(-1,len(keys))*w[:,None]
    b = (goal-before).ravel()*w
    prev = delta.copy()
    for _ in range(100):
        last = delta.copy()
        for i,col in enumerate(A.T):
            penalty = 130.
            grad = col @ (A@delta-b)+penalty*delta[i]
            delta[i] = np.clip(delta[i]-grad/(col@col+penalty),-start[i],1-start[i])
        if max(abs(last-delta))<1e-8:
            break
    if max(abs(prev-delta))<1e-7:
        break
contours = {}
if profile_path.exists():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from profile_contours import Profile, optimize
    profile = Profile(cams["side"],scene,obj,profile_path)
    prior = json.loads((prior_folder/"results.json").read_text())
    initial = np.array([prior["sliders"][k.name][1] for k in keys])
    if native:
        from native_controls import controls
        extra = controls(obj,out)
        keys.extend(extra)
        start = np.r_[start,[k.value for k in extra]]
        initial = np.r_[initial,start[18:]]
        assert abs(measure(initial)-np.array([r["fit"] for r in prior["points"]])).max()<.02
        for i in range(18,len(keys)):
            test = start.copy()
            test[i] = float(start[i]<.5)
            columns.append((measure(test)-before)/(test[i]-start[i]))
        matrix = np.stack(columns,axis=-1)
    else:
        assert np.max(abs(initial-start-delta)) < .001
    delta,contours = optimize(profile,evaluate,initial,start,matrix,before-goal,weight,paired=18 if native else None)
    print({k:v["mae"] for k,v in contours.items()},flush=True)
gaps = []
if native:
    # Backtrack along signed slider values if a lip or nose anchor becomes hidden.
    from profile_contours import interpolate
    candidate = start+delta
    for fraction in (1., .9, .8, .7, .6, .5, .4, .3, .2, .1):
        fitted = interpolate(initial,candidate,fraction,18)
        gaps.clear()
        try:
            after = measure(fitted,True)
        except ValueError:
            continue
        if max(gaps)<.05:
            break
    else:
        raise ValueError("No visible update")
    print("Accepted fraction",fraction)
    delta = fitted-start
    contours = profile.report(profile.sample(evaluate(initial)),profile.sample(evaluate(fitted)))
else:
    after = measure(start+delta,True)
print("Visibility",[(r["feature"],g) for r,g in zip(rows,gaps) if g>.05])
assert max(gaps) < .05, "Fitted anchors occluded. Check the manual picks."
agreement = float(abs(after-before-matrix@delta).max())
assert agreement < .02, agreement
summary = dict(level=sub.render_levels,anchor_error_px=reprojection,prediction_error_px=agreement,
               pilot_audit=audit,sliders={},errors={},points=[])
if contours:
    summary["contours"] = contours
    summary["previous_errors"] = prior["errors"]
if native:
    summary["fraction"] = fraction
    summary["native_signed"] = {}
    for i,name in enumerate(json.loads((out/"native.json").read_text())):
        j = 18+2*i
        summary["native_signed"][name] = [float(t[j+1]-t[j]) for t in (start,fitted)]
        assert fitted[j]*fitted[j+1]==0
for k,x,d,col in zip(keys,start,delta,columns):
    summary["sliders"][k.name] = [float(x),float(x+d),float(np.linalg.norm(col,axis=1).max())]
for group in ["all",*dict.fromkeys(views)]:
    mask = np.array([group in ("all",v) for v in views])
    summary["errors"][group] = [float(np.linalg.norm((pts-goal)[mask],axis=1).mean()) for pts in (before,after)]
for r,xy,z,g,(face,ids,bary) in zip(rows,before,after,gaps,anchors):
    summary["points"].append(dict(**r,manual=xy.tolist(),fit=z.tolist(),depth_gap_mm=g,
                                  triangle=ids,barycentric=bary.tolist()))
(out/"results.json").write_text(json.dumps(summary,indent=2)+"\n")
print(summary["errors"],agreement,max(gaps))
sub.levels = level
scene.camera = cams["commanding"]
scene["Study"] = out.name
scene.render.filepath = "//commanding.png"
dest = out/("Zoth native.blend" if native else "Zoth silhouette.blend" if contours else "Zoth fitted.blend")
assert dest != Path(bpy.data.filepath).resolve()
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
