"""Fit stock ankle and foot controls on the frozen joint body fit."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from bl_ext.blender_org.mpfb.services import TargetService
from bl_ext.blender_org.mpfb.ui.model._modelsubpanels import _category_identifier
from bl_ext.blender_org.mpfb.ui.model.modelpanel import MODEL_PROPERTIES

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "assets")]
from check_targets import crossings
from fit_macros import assert_basis, body, pose_basis, project, rig, robust, row_spans, saved_cameras, scene, skin, supports, tris
from pose_solver import solve

SOURCE = HERE / "Joint body fit.blend"
assert Path(bpy.data.filepath).resolve() == SOURCE
views = json.loads((HERE / "foot-observations.json").read_text())["views"]
ground = json.loads((HERE / "segment-results.json").read_text())["ground_plane_z"]
SPECS = (
    ("foot width", "feet", "foot-scale-horiz-decr-incr", ("left", "right"), -.45, 1.),
    ("foot depth", "feet", "foot-scale-depth-decr-incr", ("left", "right"), -.45, 1.),
    ("ankle circumference", "feet", "measure-ankle-circ-decr-incr", ("unsided",), -.45, .75),
    ("foot front/back position", "feet", "foot-trans-backward-forward", ("left", "right"), -.22, .22),
    ("left sole trim", "feet", "foot-trans-down-up", ("left",), -.09, .09),
    ("right sole trim", "feet", "foot-trans-down-up", ("right",), -.09, .09),
)
channels = [[_category_identifier(section, name, side) for side in sides]
            for _, section, name, sides, _, _ in SPECS]
low, high = (np.array(v) for v in zip(*(row[-2:] for row in SPECS)))
keys = {k.name: k.value for k in body.data.shape_keys.key_blocks}
macros = TargetService.get_macro_info_dict_from_basemesh(body)
pose = pose_basis()
rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
root = rig.matrix_world.copy()
body_transform = body.matrix_world.copy()
for option in ("prune", "refit", "symmetry"):
    MODEL_PROPERTIES.set_value(option, option == "prune", entity_reference=scene)
body.select_set(True)
bpy.context.view_layer.objects.active = body
assert all(abs(getattr(scene, p)) < 1e-6 for group in channels for p in group)

baseline, _ = skin()
frontal_y = project("front", baseline)[:, 1]
support = supports(baseline)
lower_faces = tris[frontal_y[tris].max(axis=1) > 857]
protected = frontal_y < 873
foot_faces = {}
foot_points = {}
for side, sign in (("R", -1), ("L", 1)):
    right = baseline[:, 0]*sign > .055
    foot_faces[side] = lower_faces[right[lower_faces].all(axis=1)]
    foot_points[side] = right & (frontal_y > 936)

helpers = ("joint-l-ankle", "joint-r-ankle", "joint-l-knee", "joint-r-knee")
group_ids = {body.vertex_groups[name].index: name for name in helpers}
helper_vertices = {name: [] for name in helpers}
for v in body.data.vertices:
    for group in v.groups:
        if group.group in group_ids:
            helper_vertices[group_ids[group.group]].append(v.index)


def helper_positions():
    key = body.shape_key_add(name="Temporary foot helper reading", from_mix=True)
    try:
        return np.array([np.mean([body.matrix_world @ key.data[i].co for i in ids], axis=0)
                         for ids in helper_vertices.values()])
    finally:
        body.shape_key_remove(key)


def apply(values):
    for props, value in zip(channels, values):
        effective = float(value) if abs(value) >= .001 else 0.
        for prop in props:
            setattr(scene, prop, effective)
            assert abs(getattr(scene, prop)-effective) < 1e-5, (prop, effective)


def measurements(points):
    records = {}
    for view, config in views.items():
        xy = project(view, points)
        rows = []
        for side, (x, y, sigma) in config["ankles"].items():
            joint = rig.matrix_world @ rig.pose.bones[f"foot.{side}"].head
            rows.append({"name": f"Ankle center {side}", "kind": "image_landmark", "target": [x, y],
                         "actual": project(view, np.array(joint)).tolist(), "uncertainty": sigma,
                         "diagnostic": True})
        for name, side, y, left, right, sigma in config["rows"]:
            spans = row_spans(xy[foot_faces[side]], y+.031)
            for edge, x, predicted in (("left edge", left, spans[0, 0]), ("right edge", right, spans[-1, 1])):
                rows.append({"name": f"{name} {side}, {edge}, row {y}", "kind": "horizontal_contour_sample",
                             "target": [x, y], "actual": [predicted, y], "uncertainty": sigma})
        foot = xy[foot_points["R"]]
        for name, (x, y, sigma) in config.get("endpoints", {}).items():
            index = np.argmin(foot[:, 0]) if name == "heel" else np.argmax(foot[:, 0])
            rows.append({"name": f"Right {name} outline end", "kind": "image_landmark",
                         "target": [x, y], "actual": foot[index].tolist(), "uncertainty": sigma})
        records[view] = rows
    return records


original_helpers = helper_positions()
zero = np.zeros(len(SPECS))
skin_deltas, helper_deltas = [], []
for index, spec in enumerate(SPECS):
    endpoints, joints = [], []
    for value in (-1., 1.):
        trial = zero.copy()
        trial[index] = value
        apply(trial)
        endpoints.append(skin()[0]-baseline)
        joints.append(helper_positions()-original_helpers)
    skin_deltas.append(endpoints)
    helper_deltas.append(joints)
    print("Sampled", spec[0], flush=True)
apply(zero)
assert np.max(np.abs(skin()[0]-baseline)) < 1e-6
skin_deltas = np.array(skin_deltas)
helper_deltas = np.array(helper_deltas)
initial_measurements = measurements(baseline)


def predict(values):
    factors = np.stack((np.maximum(-values, 0), np.maximum(values, 0)), axis=1)
    points = baseline + np.einsum("ij,ijab->ab", factors, skin_deltas)
    helpers_delta = np.einsum("ij,ijab->ab", factors, helper_deltas)
    return points, helpers_delta


def objective(points, helper_delta, values):
    fit = []
    for rows in measurements(points).values():
        active = [r for r in rows if not r.get("diagnostic")]
        for row in active:
            dx, dy = np.array(row["actual"])-row["target"]
            weight = np.sqrt(12/len(active))/row["uncertainty"]
            # Sandals obscure the vertical placement of the ends more
            # than their heel-to-toe span.
            fit.extend((dx*weight, dy*weight*.40))
    protected_motion = np.max(np.linalg.norm((points-baseline)[protected], axis=1))
    return np.r_[robust(np.array(fit)), (supports(points)-support)/.00016,
                 helper_delta.ravel()/.005, protected_motion/.002,
                 values*np.array([.23, .23, .28, .58, 1., 1.])]


def residual(values):
    return objective(*predict(values), values)


trials = []
for seed in (zero, np.array([.65, .70, .28, .02, 0., 0.])):
    values, cost = solve(residual, seed, low, high, [.022]*len(seed), 18)
    trials.append((cost[-1], values, cost))
_, values, history = min(trials, key=lambda trial: trial[0])
baseline_cost = float(residual(zero) @ residual(zero))
original_crossings = crossings(baseline, lower_faces)
checks = []
accepted = None
for fraction in (1., .9, .8, .65, .5, .32):
    blended = np.round(values*fraction, 6)
    # Restore each sole to the staged floor with the stock vertical slider.
    # The skeletal toe and ankle joints stay in their saved locations.
    for index, side in ((4, 1), (5, 0)):
        p = predict(blended)[0]
        probe = blended.copy()
        direction = .008 if probe[index] <= high[index]-.008 else -.008
        probe[index] += direction
        slope = (supports(predict(probe)[0])[side]-supports(p)[side])/direction
        if abs(slope) > 1e-5:
            blended[index] = np.clip(blended[index] + (support[side]-supports(p)[side])/slope,
                                     low[index], high[index])
    blended = np.round(blended, 6)
    blended[abs(blended)<.001] = 0
    apply(blended)
    evaluated, _ = skin()
    predicted, _ = predict(blended)
    native_error = float(np.max(np.linalg.norm(evaluated-predicted, axis=1)))
    helper_delta = helper_positions()-original_helpers
    updated = crossings(evaluated, lower_faces)
    floor_delta = supports(evaluated)-support
    residuals = objective(evaluated, helper_delta, blended)
    cost = float(residuals @ residuals)
    checks.append({
        "fraction": fraction, "cost": cost, "floor_delta_world": floor_delta.tolist(),
        "native_prediction_error_world": native_error, "crossing_pairs": len(updated),
        "new_crossing_pairs": len(updated-original_crossings),
    })
    if (cost < baseline_cost and native_error < .00005 and np.max(np.abs(floor_delta)) < .00027
            and len(updated) <= len(original_crossings)
            and np.max(np.linalg.norm(helper_delta, axis=1)) < .009):
        accepted = blended
        break
assert accepted is not None, checks
assert macros == TargetService.get_macro_info_dict_from_basemesh(body)
assert all(body.data.shape_keys.key_blocks[name].value == value for name, value in keys.items())
assert_basis(pose)
assert all(rig.data.bones[name].matrix_local == matrix for name, matrix in rest.items())
assert rig.matrix_world == root and body.matrix_world == body_transform
for view, (matrix, scale) in saved_cameras.items():
    camera = bpy.data.objects[f"{view.title()} · camera 2"]
    assert camera.matrix_world == matrix and camera.data.ortho_scale == scale

review = body.modifiers.new("Verify review sole contact", "SUBSURF")
review.levels = 1
review_skin, _ = skin()
body.modifiers.remove(review)
bpy.context.view_layer.update()


def evidence(points, records):
    return {
        "landmarks": records,
        "horizontal_mae_px": {
            view: float(np.mean([abs(row["actual"][0]-row["target"][0])
                                 for row in rows if not row.get("diagnostic")]))
            for view, rows in records.items()
        },
        "sole_clearance_world": (supports(points)-ground).tolist(),
    }


result = {
    "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    "source_macro_values": macros,
    "camera_matrices": {v: [list(row) for row in m] for v, (m, _) in saved_cameras.items()},
    "camera_scales": {v: scale for v, (_, scale) in saved_cameras.items()},
    "root_world_z": float(rig.location.z),
    "pose_quaternions_wxyz": {b.name: list(b.matrix_basis.to_quaternion()) for b in rig.pose.bones},
    "final_keys": {k.name: k.value for k in body.data.shape_keys.key_blocks if abs(k.value)>1e-6},
    "controls": [
        {"label": label, "name": name, "sides": sides, "initial": 0., "value": float(value), "bounds": [lo, hi]}
        for (label, _, name, sides, lo, hi), value in zip(SPECS, accepted)
    ],
    "stages": {"joint_base": evidence(baseline, initial_measurements),
               "foot_fit": evidence(evaluated, measurements(evaluated))},
    "helper_deltas_world": dict(zip(helpers, helper_delta.tolist())),
    "protected_skin_peak_world": float(np.max(np.linalg.norm((evaluated-baseline)[protected], axis=1))),
    "subdivided_sole_clearance_world": (supports(review_skin)-ground).tolist(),
    "baseline_crossing_pairs": len(original_crossings),
    "optimization_cost": history,
    "baseline_cost": baseline_cost,
    "native_validation": checks,
}
(HERE / "foot-results.json").write_text(
    json.dumps(result, indent=2, default=lambda scalar: scalar.item())+"\n", encoding="utf-8"
)
scene["Study"] = "Body-first Study 01 · ankle and foot proportions · frozen body and pose"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Foot fit.blend"))
print("Native foot values", accepted, flush=True)
print({name: state["horizontal_mae_px"] for name, state in result["stages"].items()}, flush=True)
