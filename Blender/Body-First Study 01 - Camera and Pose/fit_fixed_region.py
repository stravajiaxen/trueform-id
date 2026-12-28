"""Fit one block of stock MPFB controls on a frozen grounded rig."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from bl_ext.blender_org.mpfb.services import LocationService, TargetService
from bl_ext.blender_org.mpfb.ui.model._modelsubpanels import _category_identifier
from bl_ext.blender_org.mpfb.ui.model.modelpanel import MODEL_PROPERTIES

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "assets"))
from check_targets import crossings
from fit_macros import (
    assert_basis, body, pose_basis, project, rig, robust, row_spans,
    saved_cameras, scene, skin, supports, tris,
)
from pose_solver import solve

waist = FIT_REGION == "waist"
arms = FIT_REGION == "arm"
legs = FIT_REGION == "leg"
joint = FIT_REGION == "joint"
assert FIT_REGION in ("torso", "waist", "arm", "leg", "joint")
SOURCE = HERE / {
    "torso": "Segment fit.blend", "waist": "Torso fit.blend", "arm": "Waist and pelvis fit.blend",
    "leg": "Arm fit.blend",
    "joint": "Leg fit.blend",
}[FIT_REGION]
assert Path(bpy.data.filepath).resolve() == SOURCE
config_data = json.loads((HERE / f"{'leg' if joint else FIT_REGION}-observations.json").read_text())
config = config_data["views"]
shorts_weight = config_data.get("shorts_relative_weight", 1.)
blocks = {}
block_weights = {}
if joint:
    config = {view: [] for view in config}
    for block in ("torso", "waist", "arm", "leg"):
        data = json.loads((HERE / f"{block}-observations.json").read_text())["views"]
        for view, rows in data.items():
            config[view].extend(rows)
            block_weights[view, block] = np.sqrt(14 / len(rows))
            for label, y, *_ in rows:
                blocks[view, label, y] = block
output_scene = {
    "torso": "Torso fit.blend", "waist": "Waist and pelvis fit.blend", "arm": "Arm fit.blend",
    "leg": "Leg fit.blend",
    "joint": "Joint body fit.blend",
}[FIT_REGION]
macro_rows = json.loads((HERE / "macro-observations.json").read_text())["outline_rows"]
ground = json.loads((HERE / "segment-results.json").read_text())["ground_plane_z"]
macros = TargetService.get_macro_info_dict_from_basemesh(body)
frozen_keys = {k.name: k.value for k in body.data.shape_keys.key_blocks}
frozen_pose = pose_basis()
frozen_rig_matrix = rig.matrix_world.copy()
frozen_body_matrix = body.matrix_world.copy()
frozen_skeleton = {bone.name: bone.matrix_local.copy() for bone in rig.data.bones}

# Use native opposed targets. Set conservative bounds on broad controls
# that would otherwise let the skin slide substantially off the fixed joints.
TORSO_SPECS = (
    ("pectoral muscle", "torso", "torso-muscle-pectoral-decr-incr", False, -.45, 1.),
    ("dorsal muscle", "torso", "torso-muscle-dorsi-decr-incr", False, -.60, .60),
    ("torso depth", "torso", "torso-scale-depth-decr-incr", False, -.50, .90),
    ("shoulder distance", "torso", "measure-shoulder-dist-decr-incr", False, -.34, .34),
    ("deltoid muscle", "arms", "upperarm-shoulder-muscle-decr-incr", True, -.70, .75),
    ("neck width", "neck", "neck-scale-horiz-decr-incr", False, -.65, .70),
    ("neck depth", "neck", "neck-scale-depth-decr-incr", False, -.65, .70),
    ("nape depth", "neck", "neck-back-scale-depth-decr-incr", False, -.65, .70),
    ("neck height", "neck", "neck-scale-vert-decr-incr", False, -.30, .30),
    ("V-shape", "torso", "torso-vshape-decr-incr", False, -.35, .35),
    ("chest circumference", "torso", "measure-bust-circ-decr-incr", False, -.48, .60),
)
WAIST_SPECS = (
    ("waist circumference", "torso", "measure-waist-circ-decr-incr", False, -.70, .70),
    ("stomach tone", "stomach", "stomach-tone-decr-incr", False, -.80, .80),
    ("hip width", "hip", "hip-scale-horiz-decr-incr", False, -.65, .75),
    ("hip depth", "hip", "hip-scale-depth-decr-incr", False, -.60, .75),
    ("hip circumference", "torso", "measure-hips-circ-decr-incr", False, -.65, .80),
    ("glute volume", "buttocks", "buttocks-volume-decr-incr", False, -.70, .85),
    ("pelvis tone", "pelvis", "pelvis-tone-decr-incr", False, -.70, .70),
    ("hip front/back offset", "hip", "hip-trans-backward-forward", False, -.30, .30),
)
ARM_SPECS = (
    ("upper-arm muscle", "arms", "upperarm-muscle-decr-incr", True, -.65, 1.),
    ("upper-arm width", "arms", "upperarm-scale-horiz-decr-incr", True, -.55, .65),
    ("upper-arm depth", "arms", "upperarm-scale-depth-decr-incr", True, -.55, .75),
    ("upper-arm circumference", "arms", "measure-upperarm-circ-decr-incr", False, -.5, .65),
    ("forearm muscle", "arms", "lowerarm-muscle-decr-incr", True, -.60, 1.),
    ("forearm width", "arms", "lowerarm-scale-horiz-decr-incr", True, -.50, .80),
    ("forearm depth", "arms", "lowerarm-scale-depth-decr-incr", True, -.55, .75),
)
LEG_SPECS = (
    ("thigh muscle", "legs", "upperleg-muscle-decr-incr", True, -.80, .85),
    ("thigh width", "legs", "upperleg-scale-horiz-decr-incr", True, -.72, .65),
    ("thigh depth", "legs", "upperleg-scale-depth-decr-incr", True, -.60, .75),
    ("thigh circumference", "legs", "measure-thigh-circ-decr-incr", False, -.65, .70),
    ("calf muscle", "legs", "lowerleg-muscle-decr-incr", True, -.65, 1.),
    ("calf width", "legs", "lowerleg-scale-horiz-decr-incr", True, -.65, .65),
    ("calf depth", "legs", "lowerleg-scale-depth-decr-incr", True, -.55, .75),
    ("calf circumference", "legs", "measure-calf-circ-decr-incr", False, -.55, .65),
)
SPECS = {
    "torso": TORSO_SPECS, "waist": WAIST_SPECS, "arm": ARM_SPECS, "leg": LEG_SPECS,
    "joint": TORSO_SPECS + WAIST_SPECS + ARM_SPECS + LEG_SPECS,
}[FIT_REGION]
channels = [
    [_category_identifier(section, name, side)
     for side in (("left", "right") if bilateral else ("unsided",))]
    for _, section, name, bilateral, _, _ in SPECS
]
lower, upper = (np.array(b) for b in zip(*(spec[-2:] for spec in SPECS)))
for option in ("prune", "refit", "symmetry"):
    MODEL_PROPERTIES.set_value(option, option == "prune", entity_reference=scene)
body.select_set(True)
bpy.context.view_layer.objects.active = body
initial_values = np.array([getattr(scene, props[0]) for props in channels])
assert all(np.allclose([getattr(scene, prop) for prop in props], value, atol=1e-6)
           for props, value in zip(channels, initial_values))
if joint:
    target_data = json.loads(Path(LocationService.get_mpfb_data("targets/target.json")).read_text())
    active_targets = {
        target for _, section, name, _, _, _ in SPECS
        for cat in target_data[section]["categories"] if cat["name"] == name
        for target in cat["targets"]
    }
    frozen_keys = {key: weight for key, weight in frozen_keys.items() if key not in active_targets}
    lower = np.maximum(lower, initial_values-.22)
    upper = np.minimum(upper, initial_values+.22)
else:
    assert np.max(np.abs(initial_values)) < 1e-6

base_skin, base_mesh = skin()
base_floor = supports(base_skin)
stature = np.ptp(base_skin[:, 2])
frontal_y = project("front", base_skin)[:, 1]
head = frontal_y < 108
hands = ((np.abs(base_skin[:, 0]) > .24) & (frontal_y > 468) & (frontal_y < 590))
protected_torso = frontal_y < 323
limb_faces = {}
limb_membership = {}
for limb, enabled, names in (
    ("arm", arms or joint, ("upperarm01", "upperarm02", "lowerarm01", "lowerarm02", "wrist")),
    ("leg", legs or joint, ("upperleg01", "upperleg02", "lowerleg01", "lowerleg02", "foot")),
):
    for side in (("L", "R") if enabled else ()):
        group_ids = {body.vertex_groups[f"{bone}.{side}"].index for bone in names}
        membership = np.array([
            sum(g.weight for g in vertex.groups if g.group in group_ids)
            for vertex in base_mesh.vertices
        ])
        limb_membership[side] = membership
        # Keep boundary triangles with at least two vertices driven by the
        # limb chain, isolating the near side in the overlapping profile.
        label = f"{limb}.{side}"
        limb_faces[label] = tris[((membership[tris] >= .44).sum(axis=1) >= 2)]
        assert len(limb_faces[label]) > 100
if arms or legs:
    protected_torso = np.maximum(limb_membership["L"], limb_membership["R"]) < .10
    if arms:
        protected_torso |= frontal_y < 209
    else:
        protected_torso |= (frontal_y < 523) | (frontal_y > 939)
elif joint:
    protected_torso = (frontal_y < 108) | (frontal_y > 939)

helper_groups = ("joint-l-shoulder", "joint-r-shoulder", "joint-l-elbow", "joint-r-elbow",
                 "joint-l-hand", "joint-r-hand", "joint-neck", "joint-head",
                 "joint-l-upper-leg", "joint-r-upper-leg")
if legs or joint:
    helper_groups += ("joint-l-knee", "joint-r-knee", "joint-l-ankle", "joint-r-ankle")
helper_ids = {name: [] for name in helper_groups}
group_index = {body.vertex_groups[name].index: name for name in helper_groups}
for vertex in body.data.vertices:
    for membership in vertex.groups:
        if membership.group in group_index:
            helper_ids[group_index[membership.group]].append(vertex.index)


def helper_centers():
    # These rest helpers show how far the native joints would migrate on
    # a refit. The pose and the rest rig are intentionally held fixed here.
    key = body.shape_key_add(name="Temporary helper reading", from_mix=True)
    try:
        return np.array([
            np.mean([body.matrix_world @ key.data[index].co for index in ids], axis=0)
            for ids in helper_ids.values()
        ])
    finally:
        body.shape_key_remove(key)


def apply(values):
    for props, value in zip(channels, values):
        effective = float(value) if abs(value) >= .001 else 0.
        for prop in props:
            setattr(scene, prop, effective)
            assert abs(getattr(scene, prop)-effective) < 1e-5, (prop, effective)


base_helpers = helper_centers()
zeros = np.zeros(len(SPECS))
if joint:
    apply(zeros)
    neutral_skin, _ = skin()
    neutral_helpers = helper_centers()
else:
    neutral_skin, neutral_helpers = base_skin, base_helpers
skin_deltas = []
helper_deltas = []
for index, spec in enumerate(SPECS):
    endpoints, helpers = [], []
    for value in (-1., 1.):
        weights = np.zeros(len(SPECS))
        weights[index] = value
        apply(weights)
        points, _ = skin()
        endpoints.append(points-neutral_skin)
        helpers.append(helper_centers()-neutral_helpers)
    skin_deltas.append(endpoints)
    helper_deltas.append(helpers)
    print("Sampled", spec[0], flush=True)
apply(initial_values)
restored, _ = skin()
assert np.max(np.abs(restored-base_skin)) < 1e-6
skin_deltas = np.asarray(skin_deltas)
helper_deltas = np.asarray(helper_deltas)

# Keep adjacent silhouettes near the accepted segment fit. Outlines below
# the shoulders are guards unless explicitly annotated in the torso fit.
guard_labels = {"waist", "abdomen and arm depth", "pelvis under shorts",
                "upper arm L", "upper arm R", "forearm L", "forearm R"}
if joint:
    guards = {view: [] for view in config}
elif arms or legs:
    upper_contours = json.loads((HERE / "torso-observations.json").read_text())["views"]
    waist_contours = json.loads((HERE / "waist-observations.json").read_text())["views"]
    if arms:
        guards = {
            view: [row for row in upper_contours[view] if row[1] <= 210] + waist_contours[view]
            + [row for row in macro_rows[view] if row[1] >= 645]
            for view in config
        }
    else:
        # Arm motion is checked in 3D by the protected-vertex guard. Its
        # unobstructed endpoint bands also supply easy-to-review edge checks.
        guards = {
            view: [row for row in upper_contours[view] if row[1] <= 210]
            + [row for row in waist_contours[view] if row[1] <= 510]
            + [row for row in macro_rows[view] if row[0].startswith("forearm")]
            for view in config
        }
elif waist:
    upper_contours = json.loads((HERE / "torso-observations.json").read_text())["views"]
    guard_labels = {"forearm L", "forearm R", "thigh L", "thigh R", "calf L", "calf R",
                    "thigh depth", "calf depth"}
    guards = {view: upper_contours[view] + [row for row in rows if row[0] in guard_labels]
              for view, rows in macro_rows.items()}
else:
    guards = {view: [row for row in rows if row[0] in guard_labels]
              for view, rows in macro_rows.items()}
row_cache = {}
for view in config:
    baseline_triangles = project(view, base_skin)[tris]
    triangle_min = baseline_triangles[:, :, 1].min(axis=1)
    triangle_max = baseline_triangles[:, :, 1].max(axis=1)
    row_cache[view] = {
        y: tris[(triangle_min < y+55) & (triangle_max > y-55)]
        for y in {row[1] for row in config[view]+guards[view]}
    }


def outlines(points, rows_by_view, full=False):
    result = {}
    for view, rows in rows_by_view.items():
        xy = project(view, points)
        result[view] = []
        for label, y, left, right, uncertainty, selection, *covered in rows:
            faces = limb_faces.get(selection, tris if full else row_cache[view][y])
            segments = row_spans(xy[faces], y+.031)
            if selection == "span" or selection in limb_faces:
                a, b = segments[0, 0], segments[-1, 1]
            elif selection == "core":
                centers = segments.mean(axis=1)
                central = segments[(centers >= left) & (centers <= right)]
                a, b = (central[0, 0], central[-1, 1]) if len(central) else segments[
                    np.argmin(np.abs(centers-(left+right)*.5))
                ]
            else:
                center = (left+right)*.5
                a, b = segments[np.argmin(np.abs(segments.mean(axis=1)-center))]
            result[view].append({
                "label": label, "y": y, "target": [left, right], "actual": [a, b],
                "width_error_px": b-a-right+left,
                "uncertainty_px": uncertainty,
                "shorts": bool(covered and covered[0]),
                "block": blocks.get((view, label, y), FIT_REGION),
                "merged": bool(selection == "interval" and b-a > (right-left)*1.7),
            })
    return result


base_guards = outlines(base_skin, guards)


def predict(values):
    coefficients = np.stack((np.maximum(-values, 0), np.maximum(values, 0)), axis=1)
    skin_delta = np.einsum("ij,ijab->ab", coefficients, skin_deltas)
    helper_delta = np.einsum("ij,ijab->ab", coefficients, helper_deltas)
    return neutral_skin + skin_delta, neutral_helpers + helper_delta - base_helpers


def penalties(points, helper_delta, values):
    rows = outlines(points, config)
    guards_now = outlines(points, guards)
    fit_terms, guard_terms = [], []
    for view, records in rows.items():
        # Balance the three views and score both depth or width and placement.
        for row in records:
            edge = np.array(row["actual"]) - row["target"]
            sigma = row["uncertainty_px"]
            priority = np.sqrt(shorts_weight) if row["shorts"] else 1.
            if joint:
                priority *= block_weights[view, row["block"]]
            fit_terms.extend(((edge[1]-edge[0])/(sigma*1.35)*priority,
                              np.mean(edge)/(sigma*1.45)*priority))
        for row, baseline in zip(guards_now[view], base_guards[view]):
            delta = np.array(row["actual"])-baseline["actual"]
            is_waist = row["label"] == "waist"
            guard_terms.extend(delta/(3.7 if is_waist else 6.7))
    delta = points-base_skin
    head_peak = np.max(np.linalg.norm(delta[head], axis=1))
    hand_peak = np.max(np.linalg.norm(delta[hands], axis=1))
    torso_peak = ([np.max(np.linalg.norm(delta[protected_torso], axis=1))/(.0024 if legs or joint else .0036)]
                  if waist or arms or legs or joint else [])
    # Penalties preserve local skin alignment around the frozen rig and limit
    # transfer to the head, hands and original ground contact.
    return np.r_[robust(np.array(fit_terms)),
                 robust(np.array(guard_terms))*.66,
                 helper_delta.ravel()/.0036,
                 head_peak/.005, hand_peak/.005, torso_peak,
                 (supports(points)-base_floor)/(.00012 if legs or joint else .00024),
                 (values-initial_values)*(.92 if joint else .44)]


def residual(values):
    return penalties(*predict(values), values)


def evaluate(values):
    points, helper_delta = predict(values)
    p = penalties(points, helper_delta, values)
    return float(p @ p)


seed = {
    "torso": [.52, -.17, .43, -.04, -.11, .27, .14, .15, 0., -.10, .10],
    "waist": [.04, -.25, .35, .24, .18, .25, .03, 0.],
    "arm": [.30, .24, .18, .05, .65, .20, .10],
    "leg": [-.18, -.14, .18, -.05, .70, -.18, .06, .12], "joint": [],
}[FIT_REGION]
seeds = (initial_values,) if joint else (zeros, np.array(seed))
solutions = []
for seed in seeds:
    values, costs = solve(residual, seed, lower, upper, [.020 if joint else .025]*len(SPECS),
                         10 if joint else 13)
    solutions.append((costs[-1], values, costs))
    print("Solved stock", FIT_REGION, "controls, objective", round(costs[-1], 4), flush=True)
_, values, costs = min(solutions, key=lambda result: result[0])
face_rows = frontal_y[tris]
band = {"torso": (82, 370), "waist": (295, 590), "arm": (192, 556), "leg": (495, 1007),
        "joint": (82, 1007)}[FIT_REGION]
region_faces = tris[(face_rows.max(axis=1) > band[0]) & (face_rows.min(axis=1) < band[1])]
initial_crossings = crossings(base_skin, region_faces)
collision_search = None


def outline_means(rows):
    view_means = {view: float(np.mean([abs(row["width_error_px"]) for row in records]))
                  for view, records in rows.items()}
    grouped = {}
    for records in rows.values():
        for row in records:
            grouped.setdefault(row["block"], []).append(abs(row["width_error_px"]))
    return view_means, {block: float(np.mean(values)) for block, values in grouped.items()}


if joint:
    baseline_widths, baseline_blocks = outline_means(outlines(base_skin, config))

    def acceptable_joint(points):
        view_widths, block_widths = outline_means(outlines(points, config))
        return (all(error <= baseline_widths[view]+.35 for view, error in view_widths.items())
                and all(error <= baseline_blocks[block]+.55 for block, error in block_widths.items()))

    def feasible_joint(values):
        points, helpers = predict(values)
        if (np.max(np.abs(supports(points)-base_floor)) >= .00015
                or np.max(np.linalg.norm((points-base_skin)[protected_torso], axis=1)) >= .003
                or not acceptable_joint(points)
                or len(crossings(points, region_faces)) > len(initial_crossings)):
            return float("inf")
        p = penalties(points, helpers, values)
        return float(p @ p)

    joint_start = evaluate(initial_values)
    candidate = initial_values.copy()
    score = joint_start
    for fraction in (1., .8, .6, .42, .28, .15):
        trial = initial_values + fraction*(values-initial_values)
        cost = feasible_joint(trial)
        if cost < score:
            score, candidate = cost, trial
    if score >= joint_start-.2:
        # Contact checks can be discontinuous even when the underlying
        # stock shape deltas add linearly. Try small feasible coordinate steps
        # against the same whole-body objective if the joint step is blocked.
        for i in range(len(candidate)):
            for delta in (-.045, .045):
                trial = candidate.copy()
                trial[i] = np.clip(trial[i]+delta, lower[i], upper[i])
                if evaluate(trial) >= score:
                    continue
                cost = feasible_joint(trial)
                if cost < score:
                    score, candidate = cost, trial
    values = candidate
    collision_search = {"baseline_eval": joint_start, "constrained_cost": score}
    print("Contact-checked joint refinement", collision_search, flush=True)

if arms or legs:
    # Find a useful point in the stock limb range without increasing
    # intersections or moving the previously fitted body and feet.
    unconstrained_cost = evaluate(values)
    distal, _ = solve(lambda v: residual(np.r_[np.zeros(4), v]), values[4:],
                      lower[4:], upper[4:], [.025]*(len(values)-4), 13)
    cache = {}

    def feasible(candidate):
        candidate = np.round(np.clip(candidate, lower, upper), 6)
        candidate[abs(candidate)<.001] = 0
        key = tuple(candidate)
        if key not in cache:
            points, helpers = predict(candidate)
            p = penalties(points, helpers, candidate)
            ground_ok = np.max(np.abs(supports(points)-base_floor)) < (.00015 if legs else .00028)
            guard_ok = (not legs or
                        np.max(np.linalg.norm((points-base_skin)[protected_torso], axis=1)) < .0035)
            if ground_ok and guard_ok and len(crossings(points, region_faces)) <= len(initial_crossings):
                cache[key] = float(p @ p)
            else:
                cache[key] = float("inf")
        return cache[key], candidate

    candidates = [zeros]
    for lower_scale in (1., .75, .5, .25, 0.):
        for upper_scale in (1., .75, .50, .25, .12, 0.):
            candidates.append(np.r_[values[:4]*upper_scale, distal*lower_scale])
    cost, feasible_values = min(map(feasible, candidates), key=lambda item: item[0])
    for step in (.24, .12, .055):
        for i in range(len(feasible_values)):
            for sign in (-1, 1):
                candidate = feasible_values.copy()
                candidate[i] += sign * step
                trial_cost, trial = feasible(candidate)
                if trial_cost < cost-1e-5:
                    cost, feasible_values = trial_cost, trial
    if cost >= evaluate(zeros):
        raise RuntimeError("No stock limb setting improved the fit within the support and contact limits")
    values = feasible_values
    collision_search = {"unconstrained_cost": unconstrained_cost, "constrained_cost": cost,
                        "candidates_checked": len(cache)}
    print("Contact-constrained", FIT_REGION, "controls", values, collision_search, flush=True)

# Protect the existing footing and anatomical alignment as hard gates
# before accepting any solution on the native evaluated mesh.
accepted = None
validation = []
for step in (1., .94, .88, .8, .7, .55):
    candidate = np.round(initial_values+(values-initial_values)*step, 6)
    candidate[abs(candidate)<.001] = 0
    apply(candidate)
    actual_skin, _ = skin()
    predicted_skin, _ = predict(candidate)
    helper_delta = helper_centers()-base_helpers
    native_error = float(np.max(np.linalg.norm(actual_skin-predicted_skin, axis=1)))
    floor_change = supports(actual_skin)-base_floor
    helper_peak = float(np.max(np.linalg.norm(helper_delta, axis=1)))
    delta = actual_skin-base_skin
    objective = penalties(actual_skin, helper_delta, candidate)
    cost = float(objective @ objective)
    current_crossings = crossings(actual_skin, region_faces)
    torso_peak = float(np.max(np.linalg.norm(delta[protected_torso], axis=1)))
    test = {"step": step, "cost": cost, "native_prediction_error_world": native_error,
            "floor_delta_world": floor_change.tolist(), "helper_peak_world": helper_peak}
    test["crossing_pairs"] = len(current_crossings)
    test["new_crossing_pairs"] = len(current_crossings-initial_crossings)
    test["protected_torso_peak_world"] = torso_peak
    validation.append(test)
    if (native_error < .00005 and np.max(np.abs(floor_change)) < (.00015 if legs or joint else .00028)
            and helper_peak < .008 and cost < evaluate(initial_values)
            and (not (waist or arms) or torso_peak < .0042)
            and (not legs or torso_peak < .0035)
            and (not joint or (torso_peak < .003 and acceptable_joint(actual_skin)))
            and len(current_crossings) <= len(initial_crossings)):
        accepted = candidate
        break
assert accepted is not None, validation

assert macros == TargetService.get_macro_info_dict_from_basemesh(body)
assert all(body.data.shape_keys.key_blocks[k].value == v for k, v in frozen_keys.items())
assert_basis(frozen_pose)
assert rig.matrix_world == frozen_rig_matrix and body.matrix_world == frozen_body_matrix
assert all(rig.data.bones[name].matrix_local == matrix for name, matrix in frozen_skeleton.items())
for view, (matrix, scale) in saved_cameras.items():
    camera = bpy.data.objects[f"{view.title()} · camera 2"]
    assert camera.matrix_world == matrix and camera.data.ortho_scale == scale

actual_outlines = outlines(actual_skin, config, full=True)
base_outlines = outlines(base_skin, config, full=True)
assert actual_outlines == outlines(actual_skin, config)
sub = body.modifiers.new("Verify level-one support", "SUBSURF")
sub.levels = 1
review_skin, _ = skin()
body.modifiers.remove(sub)
bpy.context.view_layer.update()

def evidence(points, rows):
    view_widths, block_widths = outline_means(rows)
    return {
        "outlines": rows, "guards": outlines(points, guards, full=True),
        "width_mae_px": view_widths, "block_width_mae_px": block_widths,
        "floor_clearance_world": (supports(points)-ground).tolist(),
    }


result = {
    "region": FIT_REGION, "shorts_relative_weight": shorts_weight,
    "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    "source_macro_values": macros,
    "camera_matrices": {v: [list(row) for row in m] for v, (m, _) in saved_cameras.items()},
    "camera_scales": {v: scale for v, (_, scale) in saved_cameras.items()},
    "root_world_z": float(rig.location.z),
    "pose_quaternions_wxyz": {
        bone.name: list(bone.matrix_basis.to_quaternion()) for bone in rig.pose.bones
    },
    "final_keys": {k.name: k.value for k in body.data.shape_keys.key_blocks if abs(k.value)>1e-6},
    "controls": [
        {"label": label, "section": section, "name": name, "bilateral": bilateral,
         "value": float(value), "initial": float(start), "bounds": [float(lo), float(hi)]}
        for (label, section, name, bilateral, _, _), value, start, lo, hi
        in zip(SPECS, accepted, initial_values, lower, upper)
    ],
    "stages": {
        {"torso": "segment_base", "waist": "torso_base", "arm": "waist_base",
         "leg": "arm_base", "joint": "regional_base"}[FIT_REGION]:
            evidence(base_skin, base_outlines),
        f"{FIT_REGION}_fit": evidence(actual_skin, actual_outlines),
    },
    "limb_mask_triangle_counts": {name: len(faces) for name, faces in limb_faces.items()},
    "helper_deltas_world": dict(zip(helper_groups, helper_delta.tolist())),
    "head_skin_peak_world": float(np.max(np.linalg.norm(delta[head], axis=1))),
    "hand_skin_peak_world": float(np.max(np.linalg.norm(delta[hands], axis=1))),
    "stature_world": float(stature),
    "subdivided_sole_clearance_world": (supports(review_skin)-ground).tolist(),
    "optimization_cost": costs,
    "baseline_crossing_pairs": len(initial_crossings),
    "collision_search": collision_search,
    "native_validation": validation,
}
(HERE / f"{FIT_REGION}-results.json").write_text(
    json.dumps(result, indent=2, default=lambda scalar: scalar.item())+"\n", encoding="utf-8"
)
scene["Study"] = {
    "torso": "Body-first Study 01 · torso and girdle · frozen segment fit and pose",
    "waist": "Body-first Study 01 · waist, abdomen, pelvis · frozen torso and pose",
    "arm": "Body-first Study 01 · upper arms and forearms · frozen torso, pelvis and pose",
    "leg": "Body-first Study 01 · thighs and calves · frozen torso, pelvis, arms and pose",
    "joint": "Body-first Study 01 · whole-body regional refinement · frozen macros, lengths and pose",
}[FIT_REGION]
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / output_scene))
print("Native", FIT_REGION, "values", accepted, flush=True)
print({name: state["width_mae_px"] for name, state in result["stages"].items()}, flush=True)
