"""Evaluate the native MPFB model in a macro / pose / macro sequence."""
import json
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Vector
import numpy as np
from bl_ext.blender_org.mpfb.entities.objectproperties import HumanObjectProperties
from bl_ext.blender_org.mpfb.services import RigService, TargetService


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pose_solver import solve

scene = bpy.context.scene
body = bpy.data.objects["Body-first MPFB base"]
rig = bpy.data.objects["MPFB pose rig"]
config = json.loads((HERE / "macro-observations.json").read_text())
original = json.loads((HERE / "landmarks.json").read_text())["views"]
outline = config["outline_rows"]
revised = config["knee_ankle_review"]
width, height = config["image_size"]
cameras = {view: bpy.data.objects[f"{view.title()} · camera 2"] for view in outline}
saved_cameras = {view: (cam.matrix_world.copy(), cam.data.ortho_scale) for view, cam in cameras.items()}
camera_origins, camera_axes = {}, {}
for view, camera in cameras.items():
    def pixel(point):
        q = world_to_camera_view(scene, camera, Vector(point))
        return np.array([q.x*width, (1-q.y)*height])

    camera_origins[view] = pixel((0, 0, 0))
    camera_axes[view] = np.array([pixel(axis)-camera_origins[view] for axis in np.eye(3)])


def project(view, world):
    return world @ camera_axes[view] + camera_origins[view]


def skin():
    bpy.context.view_layer.update()
    mesh = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    points = np.empty((len(mesh.vertices), 3), dtype=np.float32)
    mesh.vertices.foreach_get("co", points.ravel())
    transform = np.array(body.matrix_world)
    return points @ transform[:3, :3].T + transform[:3, 3], mesh


baseline, mesh = skin()
mesh.calc_loop_triangles()
tris = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
mesh.loop_triangles.foreach_get("vertices", tris.ravel())
macro_names = ("muscle", "weight", "proportions", "height")
initial_macros = TargetService.get_macro_info_dict_from_basemesh(body)
initial = np.array([initial_macros[name] for name in macro_names])
fingers = {
    bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones
    if bone.name.startswith(("finger", "metacarpal"))
}
non_macro_keys = {
    key.name: key.value for key in body.data.shape_keys.key_blocks if not key.name.startswith("$md")
}


def pose_basis():
    return {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}


def assert_basis(expected):
    assert all(np.allclose(np.array(rig.pose.bones[name].matrix_basis), np.array(matrix), atol=2e-6)
               for name, matrix in expected.items())


def set_macros(values):
    for name, value in zip(macro_names, values):
        HumanObjectProperties.set_value(name, float(value), entity_reference=body)
    TargetService.reapply_macro_details(body, remove_zero_weight_targets=False)
    # Re-seat the native joints on the new anatomy in rest position. Local
    # pose rotations are carried through the refit and independently checked.
    rig.data.pose_position = "REST"
    try:
        RigService.refit_existing_armature(rig, body)
    finally:
        rig.data.pose_position = "POSE"


def row_spans(triangles, y):
    """Union projected skin cross-sections along one image scanline."""
    near = triangles[(triangles[:, :, 1].min(axis=1) < y) & (triangles[:, :, 1].max(axis=1) > y)]
    if not len(near):
        raise ValueError(f"No skin at reference row {y}")
    nxt = near[:, [1, 2, 0]]
    crosses = (near[:, :, 1] < y) != (nxt[:, :, 1] < y)
    delta = nxt - near
    x = np.full(crosses.shape, np.nan)
    x[crosses] = near[:, :, 0][crosses] + (
        (y-near[:, :, 1][crosses]) * delta[:, :, 0][crosses] / delta[:, :, 1][crosses]
    )
    starts = np.nanmin(x, axis=1)
    ends = np.nanmax(x, axis=1)
    order = np.argsort(starts)
    starts, ends = starts[order], ends[order]
    splits = np.r_[0, np.flatnonzero(starts[1:] > np.maximum.accumulate(ends)[:-1]+.35)+1]
    return np.column_stack((starts[splits], np.maximum.reduceat(ends, splits)))


bone_for = {"shoulder": "upperarm01", "elbow": "lowerarm01", "wrist": "wrist",
            "hip": "upperleg01", "knee": "lowerleg01", "ankle": "foot"}


def supports(points):
    return np.array([points[points[:, 0]*side > .055, 2].min() for side in (-1, 1)])


baseline_feet = supports(baseline)


def inspect():
    points, _ = skin()
    outline_report, joint_report = {}, {}
    spans_residual, joint_residual, stature_residual = [], [], []
    for view, rows in outline.items():
        xy = project(view, points)
        triangles = xy[tris]
        spans_by_y = {y: row_spans(triangles, y+.031) for y in sorted({row[1] for row in rows})}
        records = []
        for label, y, left, right, uncertainty, selection in rows:
            spans = spans_by_y[y]
            if selection == "span":
                a, b = spans[0, 0], spans[-1, 1]
            else:
                center = (left+right)*.5
                index = np.argmin(np.abs(spans.mean(axis=1)-center))
                a, b = spans[index]
            target_width = right-left
            measured_width = b-a
            width_error = measured_width-target_width
            center_error = (a+b-left-right)*.5
            spans_residual.extend((width_error/(uncertainty*1.35), center_error/(uncertainty*1.9)))
            records.append({"label": label, "y": y, "target": [left, right], "projected": [a, b],
                            "target_width": target_width, "width_error": width_error,
                            "center_error": center_error, "selected_merged_interval": bool(
                                selection == "interval" and measured_width > target_width*1.7
                            )})
        outline_report[view] = records
        joint_report[view] = []
        for name, target in (original[view] | revised[view]).items():
            if "." not in name:
                continue
            mark, side = name.split(".")
            if mark not in bone_for:
                continue
            bone = rig.pose.bones[f"{bone_for[mark]}.{side}"]
            actual = project(view, np.array(rig.matrix_world @ bone.head))
            residual = actual - target[:2]
            joint_residual.extend(residual / target[2])
            joint_report[view].append({"mark": name, "target": target[:2], "projected": actual.tolist(),
                                       "error_px": float(np.linalg.norm(residual))})
        stature_residual.extend(((xy[:, 1].min()-12)/7, (xy[:, 1].max()-994)/8))
    stature_residual.extend((supports(points)-baseline_feet)/.012)
    report = {"outline": outline_report, "joints": joint_report,
              "crown_to_sole_world": float(np.ptp(points[:, 2])),
              "sole_delta_from_initial_world": (supports(points)-baseline_feet).tolist()}
    report["outline_width_mae_px"] = {
        view: float(np.mean([abs(r["width_error"]) for r in rows]))
        for view, rows in outline_report.items()
    }
    report["joint_mean_error_px"] = {
        view: float(np.mean([r["error_px"] for r in rows])) for view, rows in joint_report.items()
    }
    return report, np.array(spans_residual), np.array(joint_residual), np.array(stature_residual)


def robust(vector):
    return np.sign(vector) * np.sqrt(2*(np.sqrt(1+np.square(vector))-1))


lower = np.array([.0, .0, .0, .37])
upper = np.array([1., 1., 1., .63])


def macro_pass(start, stage):
    fixed = pose_basis()
    cache = {}
    trace = []

    def assess(values):
        key = tuple(np.round(values, 5))
        if key not in cache:
            set_macros(key)
            report, spans, joints, stature = inspect()
            penalties = np.r_[robust(spans), robust(joints)*.38, stature*1.15,
                              (np.array(key)-initial)*.85]
            cache[key] = float(penalties @ penalties)
            trace.append({"values": list(key), "objective": cache[key],
                          "width_mae_px": report["outline_width_mae_px"]})
        return cache[key]

    current = np.array(start)
    score = assess(current)
    # Cross muscle and weight before the local sweep. Their macro components
    # are interpolated jointly, so a one-axis start can miss a useful basin.
    for muscle in (.15, .5, .78, 1.):
        for weight in (.40, .58, .74, .88, 1.):
            trial = np.array(start)
            trial[:2] = (muscle, weight)
            trial_score = assess(trial)
            if trial_score < score:
                score, current = trial_score, trial
    # Coarse-to-fine coordinate search works across native stack cutoffs.
    for step in (.24, .13, .068, .035, .017):
        for _ in range(2):
            old = score
            for n in range(len(current)):
                candidates = []
                for sign in (-1, 1):
                    trial = current.copy()
                    trial[n] = np.clip(current[n]+sign*step, lower[n], upper[n])
                    candidates.append((assess(trial), trial))
                trial_score, trial = min(candidates, key=lambda item: item[0])
                if trial_score < score - 1e-5:
                    score, current = trial_score, trial
            if old-score < 1e-5:
                break
        print(stage, step, current.round(4), round(score, 3), flush=True)
    current = np.round(current, 5)
    set_macros(current)
    assert_basis(fixed)
    return current, trace


def pose_pass():
    # Small corrections around the fitted stance. Hand orientations remain
    # on their original local finger and wrist channels.
    controls = {"spine04": (5, 4, 3), "spine01": (5, 4, 3), "neck01": (5, 4, 3)}
    limits_by_joint = {
        "clavicle": (5, 7, 4), "upperarm01": (10, 9, 8), "lowerarm01": (10, 6, 8),
        "upperleg01": (7, 5, 5), "lowerleg01": (7, 3, 3), "foot": (8, 5, 7),
    }
    for side in ("L", "R"):
        controls.update({f"{name}.{side}": bounds for name, bounds in limits_by_joint.items()})
    start = {name: rig.pose.bones[name].matrix_basis.to_quaternion() for name in controls}
    bounds = np.concatenate(list(controls.values()))
    # Express perturbations in the current unscaled character frame so X is
    # sagittal flexion and Z vertical yaw, irrespective of local bone rolls.
    frames = {
        name: (rig.matrix_world @ rig.pose.bones[name].matrix).to_quaternion()
        for name in controls
    }

    def place(values):
        for (name, quat), angles in zip(start.items(), values.reshape((-1, 3))):
            bone = rig.pose.bones[name]
            delta = Euler(np.radians(angles)).to_quaternion()
            frame = frames[name]
            bone.rotation_mode = "QUATERNION"
            bone.rotation_quaternion = quat @ frame.inverted() @ delta @ frame

    def objective(values):
        place(values)
        _, spans, joints, stature = inspect()
        paired = []
        for region in ("wrist", "elbow", "ankle"):
            p = [rig.matrix_world @ rig.pose.bones[f"{bone_for[region]}.{side}"].head
                 for side in ("L", "R")]
            paired.append((p[0].y-p[1].y)/.026)
        return np.r_[robust(spans)*.47, robust(joints)*.88, stature*1.25,
                     values/(bounds*.58), paired]

    values, trace = solve(objective, np.zeros(len(bounds)), -bounds, bounds, [.42]*len(bounds), 14)
    place(values)
    bpy.context.view_layer.update()
    return {name: angles.tolist() for name, angles in zip(controls, values.reshape((-1, 3)))}, trace


def snapshot():
    evidence, *_ = inspect()
    evidence["macros"] = TargetService.get_macro_info_dict_from_basemesh(body)
    evidence["pose_quaternions_wxyz"] = {
        bone.name: list(bone.matrix_basis.to_quaternion()) for bone in rig.pose.bones
    }
    return evidence


if __name__ == "__main__":
    assert Path(bpy.data.filepath).resolve() == HERE / "Shared pose - articulated hands.blend"
    stages = {"initial": snapshot()}
    base_pose = pose_basis()
    first, first_trace = macro_pass(initial, "macro 1")
    assert_basis(base_pose)
    stages["macro_1"] = snapshot()
    pose_offsets, pose_trace = pose_pass()
    assert_basis(fingers)
    stages["pose"] = snapshot()
    assert stages["pose"]["macros"] == stages["macro_1"]["macros"]
    revised_pose = pose_basis()
    second, second_trace = macro_pass(first, "macro 2")
    assert_basis(revised_pose)
    stages["macro_2"] = snapshot()
    for view, (matrix, scale) in saved_cameras.items():
        assert cameras[view].matrix_world == matrix and cameras[view].data.ortho_scale == scale
    assert non_macro_keys == {
        key.name: key.value for key in body.data.shape_keys.key_blocks if not key.name.startswith("$md")
    }
    recheck = {}
    initial_by_view = stages["initial"]["joints"]
    for view, rows in initial_by_view.items():
        recheck[view] = []
        for row in rows:
            name = row["mark"]
            if name in revised[view]:
                old = original[view][name][:2]
                old_error = np.linalg.norm(np.array(row["projected"])-old)
                recheck[view].append({**row, "original": old, "original_error_px": float(old_error)})

    result = {
        "macro_names": macro_names, "macro_bounds": dict(zip(macro_names, zip(lower, upper))),
        "camera_matrices": {v: [list(row) for row in m] for v, (m, _) in saved_cameras.items()},
        "camera_scales": {v: scale for v, (_, scale) in saved_cameras.items()},
        "knee_ankle_recheck": recheck,
        "stages": stages, "macro_1_trials": first_trace, "pose_cost": pose_trace,
        "pose_offsets_world_degrees": pose_offsets, "macro_2_trials": second_trace,
    }
    (HERE / "macro-results.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    scene["Study"] = "Body-first Study 01 · macros / shared pose / macros · locked cameras"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Macro fit.blend"))
    for stage, evidence in stages.items():
        print(stage, {n: round(evidence["macros"][n], 4) for n in macro_names},
              evidence["outline_width_mae_px"], evidence["joint_mean_error_px"], flush=True)
