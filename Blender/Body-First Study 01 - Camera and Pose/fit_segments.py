"""Fit native length and alignment sliders, then recheck the grounded pose."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Euler
import numpy as np
from bl_ext.blender_org.mpfb.services import RigService, TargetService
from bl_ext.blender_org.mpfb.ui.model._modelsubpanels import _category_identifier
from bl_ext.blender_org.mpfb.ui.model.modelpanel import MODEL_PROPERTIES

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fit_macros import (
    assert_basis, body, inspect, pose_basis, project, rig, robust, saved_cameras,
    scene, skin, supports,
)
from pose_solver import solve

SOURCE = HERE / "Macro fit.blend"
assert Path(bpy.data.filepath).resolve() == SOURCE

# Bounds on opposed MPFB sliders. The objective scores their combined effect
# against the same observations used in the macro study.
SPECS = (
    ("upper-arm length", "arms", "measure-upperarm-length-decr-incr", False, .45),
    ("forearm length", "arms", "measure-lowerarm-length-decr-incr", False, .45),
    ("thigh length", "legs", "measure-upperleg-height-decr-incr", False, .65),
    ("lower-leg length", "legs", "measure-lowerleg-height-decr-incr", False, .60),
    ("leg valgus", "legs", "leg-valgus-decr-incr", True, .46),
    ("foot height", "feet", "foot-scale-vert-decr-incr", True, .55),
    ("nape-to-waist distance", "torso", "measure-napetowaist-dist-decr-incr", False, .55),
)
channels = [
    [_category_identifier(section, name, side)
     for side in (("left", "right") if bilateral else ("unsided",))]
    for _, section, name, bilateral, _ in SPECS
]
bounds = np.array([limit for *_, limit in SPECS])
macro_values = TargetService.get_macro_info_dict_from_basemesh(body)
macro_keys = {k.name: k.value for k in body.data.shape_keys.key_blocks if k.name.startswith("$md")}
baseline_pose = pose_basis()
fixed_digits = {name: matrix for name, matrix in baseline_pose.items()
                if name.startswith(("finger", "metacarpal", "wrist"))}
root_z = rig.location.z

for option in ("refit", "prune", "symmetry"):
    MODEL_PROPERTIES.set_value(option, option == "prune", entity_reference=scene)
body.select_set(True)
bpy.context.view_layer.objects.active = body

baseline_skin, _ = skin()
floor_z = float(np.min(supports(baseline_skin)))
foot_groups = {}
for side, sign in (("R", -1), ("L", 1)):
    sole = np.flatnonzero((baseline_skin[:, 0]*sign > .055)
                          & (baseline_skin[:, 2] < floor_z+.037))
    depth = baseline_skin[sole, 1]
    heel = sole[depth >= np.quantile(depth, .73)]
    forefoot = sole[depth <= np.quantile(depth, .47)]
    foot_groups[side] = (heel, forefoot)

chains = {
    "upper_arm": ("upperarm01", "lowerarm01"), "forearm": ("lowerarm01", "wrist"),
    "thigh": ("upperleg01", "lowerleg01"), "lower_leg": ("lowerleg01", "foot"),
}


def lengths():
    return {
        f"{segment}.{side}": float((rig.matrix_world.to_3x3() @ (
            rig.data.bones[f"{last}.{side}"].head_local
            - rig.data.bones[f"{first}.{side}"].head_local
        )).length)
        for segment, (first, last) in chains.items() for side in ("L", "R")
    }


def clearance(points):
    values = {}
    for side, support in zip(("R", "L"), supports(points)):
        heel, forefoot = foot_groups[side]
        values[side] = {"minimum": float(support-floor_z),
                        "heel": float(points[heel, 2].min()-floor_z),
                        "forefoot": float(points[forefoot, 2].min()-floor_z)}
    return values


def ground():
    # Change only rigid vertical placement. The camera and local pose stay fixed.
    points, _ = skin()
    correction = floor_z - supports(points).min()
    rig.location.z += correction
    return points + np.array([0, 0, correction])


def set_lengths(values):
    rig.location.z = root_z
    for props, value in zip(channels, values):
        for prop in props:
            effective = float(value) if abs(value) >= .001 else 0.0
            setattr(scene, prop, effective)
            assert abs(getattr(scene, prop)-effective) < 1e-5, (prop, effective)
    rig.data.pose_position = "REST"
    try:
        RigService.refit_existing_armature(rig, body)
    finally:
        rig.data.pose_position = "POSE"
    return ground()


def evidence(points=None):
    if points is None:
        points, _ = skin()
    report, outlines, joints, _ = inspect()
    report["foot_clearance_world"] = clearance(points)
    report["root_world_z"] = float(rig.location.z)
    report["bone_segment_lengths_world"] = lengths()
    report["crown_y"] = {view: float(project(view, points)[:, 1].min())
                         for view in report["joints"]}
    report["hand_landmarks"] = {}
    for view in report["joints"]:
        side_names = ("R",) if view == "right" else ("L", "R")
        report["hand_landmarks"][view] = {
            f"{name}.{side}": project(
                view, np.array(rig.matrix_world @ rig.pose.bones[f"{bone}.{side}"].tail)
            ).tolist()
            for side in side_names
            for name, bone in (("middle_tip", "finger3-3"), ("thumb_tip", "finger1-3"))
        }
    return report, outlines, joints


start, _, _ = evidence(baseline_skin)
trace = []


def residual(report, outlines, joints):
    # Compare the original annotations for joint centers while preserving the
    # macro fit's silhouette, crown framing and established fingers.
    crown = [(y-start["crown_y"][view])/5.0 for view, y in report["crown_y"].items()]
    feet = [value/(.0035 if key == "minimum" else .0065)
            for side in report["foot_clearance_world"].values() for key, value in side.items()]
    hands = [
        (p-q)/13
        for view, marks in report["hand_landmarks"].items() for mark, point in marks.items()
        for p, q in zip(point, start["hand_landmarks"][view][mark])
    ]
    return np.r_[robust(joints), robust(outlines)*.33, crown, feet, hands]


def length_objective(values):
    points = set_lengths(values)
    report, outlines, joints = evidence(points)
    score = np.r_[residual(report, outlines, joints), values/bounds*.65]
    trace.append({"values": values.tolist(), "cost": float(score @ score)})
    return score


zeros = np.zeros(len(SPECS))
length_objective(zeros)
assert_basis(baseline_pose)
solutions = []
for seed in (zeros, np.array([0, 0, -.20, .18, 0, .15, 0])):
    values, costs = solve(length_objective, seed, -bounds, bounds, [.045]*len(SPECS), 15)
    solutions.append((costs[-1], values, costs))
_, values, length_cost = min(solutions, key=lambda trial: trial[0])
values = np.round(values, 6)
values[abs(values)<.001] = 0
after_length, _, _ = evidence(set_lengths(values))
assert_basis(baseline_pose)

# Recheck the shared rig with small angular corrections after changing lengths.
# Keep the entire wrist and finger sub-pose, all segment weights, and all cameras.
limits = {"spine04": (3, 3, 3), "spine01": (4, 3, 3)}
for side in ("L", "R"):
    for name, limit in {
        "upperarm01": (6, 6, 5), "lowerarm01": (8, 6, 5),
        "upperleg01": (9, 6, 5), "lowerleg01": (9, 3, 3), "foot": (10, 6, 7),
    }.items():
        limits[f"{name}.{side}"] = limit

rest_angles = {name: rig.pose.bones[name].matrix_basis.to_quaternion() for name in limits}
pose_frames = {name: (rig.matrix_world @ rig.pose.bones[name].matrix).to_quaternion() for name in limits}
pose_bounds = np.concatenate(list(limits.values()))


def place(angles):
    for (name, original), offset in zip(rest_angles.items(), angles.reshape((-1, 3))):
        bone = rig.pose.bones[name]
        delta = Euler(np.radians(offset)).to_quaternion()
        frame = pose_frames[name]
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = original @ frame.inverted() @ delta @ frame
    return ground()


def pose_objective(angles):
    report, outlines, joints = evidence(place(angles))
    return np.r_[residual(report, outlines, joints), angles/(pose_bounds*.59)]


offsets, pose_cost = solve(pose_objective, np.zeros(len(pose_bounds)), -pose_bounds, pose_bounds,
                           [.40]*len(pose_bounds), 18)
final, _, _ = evidence(place(offsets))
assert_basis(fixed_digits)
assert macro_values == TargetService.get_macro_info_dict_from_basemesh(body)
assert macro_keys == {k.name: k.value for k in body.data.shape_keys.key_blocks if k.name.startswith("$md")}
for view, (matrix, scale) in saved_cameras.items():
    camera = bpy.data.objects[f"{view.title()} · camera 2"]
    assert camera.matrix_world == matrix and camera.data.ortho_scale == scale
assert min(v["minimum"] for v in final["foot_clearance_world"].values()) > -1e-5
assert max(v["minimum"] for v in final["foot_clearance_world"].values()) < .006

skin_sub = body.modifiers.new("Verify level-one support", "SUBSURF")
skin_sub.levels = 1
subdivided, _ = skin()
body.modifiers.remove(skin_sub)
bpy.context.view_layer.update()

result = {
    "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    "source_macro_values": macro_values,
    "camera_matrices": {v: [list(row) for row in m] for v, (m, _) in saved_cameras.items()},
    "camera_scales": {v: scale for v, (_, scale) in saved_cameras.items()},
    "ground_plane_z": floor_z,
    "subdivided_foot_clearance_world": (supports(subdivided)-floor_z).tolist(),
    "controls": [
        {"label": label, "section": section, "name": name, "bilateral": bilateral,
         "value": float(value), "bound": bound}
        for (label, section, name, bilateral, bound), value in zip(SPECS, values)
    ],
    "stages": {"macro_baseline": start, "lengths": after_length, "shared_pose": final},
    "length_cost": length_cost,
    "length_trials": trace,
    "pose_cost": pose_cost,
    "pose_offsets_world_degrees": {name: offset.tolist()
                                   for name, offset in zip(limits, offsets.reshape((-1, 3)))},
    "pose_quaternions_wxyz": {
        bone.name: list(bone.matrix_basis.to_quaternion()) for bone in rig.pose.bones
    },
    "final_keys": {k.name: k.value for k in body.data.shape_keys.key_blocks if abs(k.value)>1e-6},
}
(HERE / "segment-results.json").write_text(
    json.dumps(result, indent=2, default=lambda scalar: scalar.item())+"\n", encoding="utf-8"
)
scene["Study"] = "Body-first Study 01 · segments and shared stance · locked macros and cameras"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Segment fit.blend"))
print("Regional segment controls", values.round(4), flush=True)
for stage, report in result["stages"].items():
    print(stage, report["joint_mean_error_px"], report["foot_clearance_world"], flush=True)
