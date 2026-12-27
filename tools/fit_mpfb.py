"""Read MPFB relative keys, fit selected weights, verify the result and restore them."""
import csv
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

study = Path(sys.argv[-1]).resolve()
config = json.loads(study.read_text())
folder = study.parent
align = folder.parent / "Commanding Alignment"
sys.path.insert(0, str(align))
from optimize_head import project, SIZE, PARAM_NAMES

cal = json.loads((folder.parent / "MPFB Study" / "cameras.json").read_text())
scene = bpy.context.scene
obj = scene.objects[config["object"]]
keys = [obj.data.shape_keys.key_blocks[n] for n in config["controls"]]
start = np.array([k.value for k in keys])
samples = []
for view, points in config["vertices"].items():
    suffix = "" if view == "commanding" else " - " + view
    prefix = "" if view == "commanding" else view + "_"
    camera = np.array([cal["parameters"][prefix + name] for name in PARAM_NAMES[:5]])
    with (align / ("Optimization targets" + suffix + ".csv")).open(encoding="utf-8-sig") as file:
        labels = {r["landmark"]: r for r in csv.DictReader(file)}
    for name, index in points.items():
        row = labels[name]
        xy = [float(row["reference_" + axis]) for axis in "xy"]
        samples.append((view, name, index, xy, float(row["weight"]), camera))


def measure():
    mix = obj.shape_key_add(name="Temporary landmark sample", from_mix=True)
    try:
        return np.array([tuple(obj.matrix_world @ mix.data[r[2]].co) for r in samples])
    finally:
        obj.shape_key_remove(mix)


def predict(points):
    return np.array([project(p[None, :], cal["views"][r[0]], r[5])[0]
                     for p, r in zip(points, samples)])


def solve(matrix, error, weights, strength):
    # Cyclic coordinate descent in slider space, with a penalty for leaving the preset.
    a = matrix.reshape(-1, len(keys)) * weights[:, None]
    b = error.ravel() * weights
    delta = np.zeros_like(start)
    for _ in range(500):
        prev = delta.copy()
        for i, col in enumerate(a.T):
            grad = col @ (a @ delta - b) + strength * delta[i]
            delta[i] = np.clip(delta[i] - grad / (col @ col + strength), -start[i], 1-start[i])
        if np.max(np.abs(prev-delta)) < 1e-9:
            break
    return start + delta


anchor = measure()
before = predict(anchor)
goal = np.array([r[3] for r in samples])
basis = []
for key in keys:
    assert not key.vertex_group and not key.mute
    shift = np.array([tuple(obj.matrix_world.to_3x3() @
                       (key.data[i].co-key.relative_key.data[i].co))
                      for _, _, i, *_ in samples])
    basis.append(predict(anchor+shift)-before)
matrix = np.stack(basis, axis=-1)
weights = np.repeat(np.sqrt([r[4] for r in samples]), 2)
result = solve(matrix, goal-before, weights, config["penalty"])
after = before + matrix @ (result-start)
try:
    for key, value in zip(keys, result):
        key.value = float(value)
    bpy.context.view_layer.update()
    measured = []
    for point, sample in zip(measure(), samples):
        from mathutils import Vector
        uv = world_to_camera_view(scene, scene.objects[sample[0]], Vector(point))
        measured.append([uv.x * SIZE[0], (1-uv.y)*SIZE[1]])
    agreement = float(np.max(np.abs(after-measured)))
    assert agreement < .02, agreement
finally:
    for key, value in zip(keys, start):
        key.value = float(value)
summary = {"model": "Fixed camera, control vertices, no subdivision or silhouette scoring",
           "max_projection_difference_px": agreement,
           "sliders": {k.name: [float(x),float(y)] for k,x,y in zip(keys,start,result)},
           "errors_px": {}}
for label, pts in [("manual", before), ("pilot", after)]:
    err = np.linalg.norm(pts-goal,axis=1)
    summary["errors_px"][label] = {"mean": float(err.mean()), **{
        r[0]+" "+r[1]:float(e) for r,e in zip(samples,err)}}
print(json.dumps(summary,indent=2))
(folder/"Pilot results.json").write_text(json.dumps(summary,indent=2)+"\n")
