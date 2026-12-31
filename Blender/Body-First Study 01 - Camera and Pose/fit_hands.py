"""Refine the fingers and thumbs with the saved body pose and cameras fixed."""
import json
import math
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Quaternion, Vector
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pose_solver import solve

SOURCE = HERE / "Shared pose.blend"
assert Path(bpy.data.filepath).resolve() == SOURCE
scene = bpy.context.scene
rig = bpy.data.objects["MPFB pose rig"]
bones = rig.pose.bones
cameras = {v: bpy.data.objects[f"{v.title()} · camera 2"] for v in ("front", "right", "back")}

# Pixel picks on the 768x1024 unarmored views. Oblique and overlapping tips
# are lower-confidence. Only the near hand contributes profile observations.
# The format is (bone landmark, subject side, x, y, uncertainty).
observations = {
    "front": [
        ("middle_tip", "R", 232, 585, 7), ("middle_tip", "L", 536, 585, 7),
        ("middle_pip", "R", 207, 555, 10), ("middle_pip", "L", 558, 555, 10),
        ("thumb_tip", "R", 239, 554, 6), ("thumb_tip", "L", 530, 554, 6),
    ],
    "right": [
        ("index_tip", "R", 410, 582, 8), ("middle_tip", "R", 397, 591, 7),
        ("ring_tip", "R", 382, 586, 8), ("little_tip", "R", 371, 574, 10),
        ("middle_pip", "R", 393, 554, 10), ("ring_pip", "R", 378, 553, 12),
    ],
    "back": [
        ("middle_tip", "L", 227, 575, 8), ("middle_tip", "R", 538, 575, 8),
        ("middle_pip", "L", 207, 551, 10), ("middle_pip", "R", 557, 551, 10),
        ("thumb_tip", "L", 237, 542, 7), ("thumb_tip", "R", 529, 542, 7),
    ],
}
if (HERE / "fingers.json").is_file():
    observations = json.loads((HERE / "fingers.json").read_text())
relaxed = "--relaxed" in sys.argv
if relaxed:
    observations = {}
finger_names = ("index", "middle", "ring", "little")
sites = {"thumb_tip": ("finger1-3", True)}
for finger, name in enumerate(finger_names, 2):
    sites[f"{name}_pip"] = (f"finger{finger}-2", False)
    sites[f"{name}_tip"] = (f"finger{finger}-3", True)


def project(view, world):
    q = world_to_camera_view(scene, cameras[view], world)
    return np.array([q.x*768, (1-q.y)*1024])


def world_site(side, mark):
    name, is_tip = sites[mark]
    bone = bones[f"{name}.{side}"]
    return rig.matrix_world @ (bone.tail if is_tip else bone.head)


def measure():
    result = {}
    for view, marks in observations.items():
        rows = []
        for mark, side, x, y, sigma in marks:
            xy = project(view, world_site(side, mark))
            target = np.array([x, y])
            rows.append({"landmark": mark, "side": side, "target": target.tolist(),
                         "projected": xy.tolist(), "error_px": float(np.linalg.norm(xy-target)),
                         "uncertainty_px": sigma})
        result[view] = {"mean_px": float(np.mean([row["error_px"] for row in rows])), "marks": rows}
    return result


bpy.context.view_layer.update()
before = measure()
macro_keys = {key.name: key.value for key in bpy.data.objects["Body-first MPFB base"].data.shape_keys.key_blocks}
camera_matrices = {name: camera.matrix_world.copy() for name, camera in cameras.items()}
fixed_bones = {bone.name: bone.matrix_basis.copy() for bone in bones if not bone.name.startswith("finger")}


def rest(name, side):
    return rig.data.bones[f"{name}.{side}"]


local = {}
palm = {}
for side in ("L", "R"):
    wrist = rest("wrist", side)
    long = rest("finger3-1", side).head_local - wrist.head_local
    across = rest("finger5-1", side).head_local - rest("finger2-1", side).head_local
    normal = long.cross(across).normalized()
    wrist_pose = bones[wrist.name].matrix.to_3x3() @ wrist.matrix_local.to_3x3().inverted()
    # The visible fingers curve toward the thigh in the frontal references.
    inward = Vector((-1 if side == "L" else 1, 0, 0))
    if (rig.matrix_world.to_3x3() @ wrist_pose @ normal).dot(inward) < 0:
        normal.negate()
    palm[side] = normal
    for digit in range(1, 6):
        for phalanx in range(1, 4):
            bone = rest(f"finger{digit}-{phalanx}", side)
            local[bone.name] = bone.parent.matrix_local.inverted() @ bone.matrix_local


def axis(bone, direction):
    long = bone.tail_local - bone.head_local
    return (bone.matrix_local.to_3x3().inverted() @ long.cross(direction)).normalized()


channels = {}
for side in ("L", "R"):
    for digit, name in enumerate(finger_names, 2):
        mcp = rest(f"finger{digit}-1", side)
        pip = rest(f"finger{digit}-2", side)
        dip = rest(f"finger{digit}-3", side)
        channels[(side, name, "base flexion")] = [(mcp.name, axis(mcp, palm[side]), 1)]
        channels[(side, name, "knuckle flexion")] = [
            (pip.name, axis(pip, palm[side]), 1), (dip.name, axis(dip, palm[side]), .62)
        ]
        channels[(side, name, "spread")] = [
            (mcp.name, (mcp.matrix_local.to_3x3().inverted() @ palm[side]).normalized(), 1)
        ]
    thumb = rest("finger1-1", side)
    toward_fingers = rest("finger3-1", side).head_local - thumb.head_local
    channels[(side, "thumb", "opposition")] = [(thumb.name, axis(thumb, toward_fingers), 1)]
    channels[(side, "thumb", "palm flexion")] = [(thumb.name, axis(thumb, palm[side]), 1)]
    channels[(side, "thumb", "joint flexion")] = [
        (bone.name, axis(bone, toward_fingers), fraction)
        for bone, fraction in ((rest("finger1-2", side), 1), (rest("finger1-3", side), .78))
    ]

limits = {
    "base flexion": (-8., 65., 15., 18.),
    "knuckle flexion": (0., 78., 29., 20.),
    "spread": (-15., 15., 0., 9.),
    "opposition": (-12., 55., 22., 18.),
    "palm flexion": (-15., 38., 10., 14.),
    "joint flexion": (0., 70., 21., 18.),
}


def rotations(values):
    result = {name: Quaternion() for name in local}
    for key, value in zip(channels, values):
        for name, direction, fraction in channels[key]:
            result[name] = result[name] @ Quaternion(direction, math.radians(value*fraction))
    return result


def hands(values):
    quats = rotations(values)
    matrices = {}
    for name, transform in local.items():
        parent = bones[name].parent.name
        world_parent = matrices[parent] if parent in matrices else rig.matrix_world @ bones[parent].matrix
        matrices[name] = world_parent @ transform @ quats[name].to_matrix().to_4x4()
    return matrices


low, high, start, sigma = map(np.array, zip(*(limits[key[2]] for key in channels)))
indices = {key: i for i, key in enumerate(channels)}


def residual(values):
    matrices = hands(values)
    result = []
    for view, marks in observations.items():
        for mark, side, x, y, uncertainty in marks:
            name, is_tip = sites[mark]
            name = f"{name}.{side}"
            world = matrices[name] @ Vector((0, bones[name].length if is_tip else 0, 0))
            result.extend((project(view, world) - (x, y)) / uncertainty)
    result.extend((values-start)/sigma * .64)
    for _, finger, act in list(channels)[len(channels)//2:]:
        result.append((values[indices["L", finger, act]] - values[indices["R", finger, act]])/19)
    for side in ("L", "R"):
        for act in ("base flexion", "knuckle flexion"):
            for first, second in zip(finger_names, finger_names[1:]):
                result.append((values[indices[side, first, act]] - values[indices[side, second, act]])/24)
    return np.array(result)


if relaxed:
    start = start * .45
values, cost = (start, []) if relaxed else solve(residual, start, low, high, [.12]*len(start), 36)
matrices = hands(values)
for name, quat in rotations(values).items():
    bones[name].rotation_mode = "QUATERNION"
    bones[name].rotation_quaternion = quat
bpy.context.view_layer.update()
after = measure()
assert all(bones[name].matrix_basis == matrix for name, matrix in fixed_bones.items())
assert all(cameras[name].matrix_world == matrix for name, matrix in camera_matrices.items())
assert macro_keys == {k.name: k.value for k in bpy.data.objects["Body-first MPFB base"].data.shape_keys.key_blocks}
max_fk_error = max((rig.matrix_world @ bones[name].matrix.translation - m.translation).length
                   for name, m in matrices.items())
assert max_fk_error < .0001, max_fk_error
if not relaxed:
    assert sum(v["mean_px"] for v in after.values()) < sum(v["mean_px"] for v in before.values())
report = {
    "method": "Relaxed hand preset" if relaxed else "Observed finger articulation",
    "curl_axes": {name: list(direction) for key, entries in channels.items()
                  if key[2] in ("knuckle flexion", "base flexion", "joint flexion")
                  for name, direction, _ in entries},
    "before": before,
    "after": after,
    "solver_cost": cost,
    "max_fk_error_world": max_fk_error,
    "channels_degrees": [
        {"side": side, "digit": finger, "channel": act, "value": float(value),
         "bounds": [float(lo), float(hi)]}
        for (side, finger, act), value, lo, hi in zip(channels, values, low, high)
    ],
    "local_pose_quaternions_wxyz": {name: list(quat) for name, quat in rotations(values).items()},
}
(HERE / "hand-fit-results.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
scene["Study"] = "Body-first Study 01 · shared pose with articulated fingers"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Shared pose - articulated hands.blend"))
print({view: (round(before[view]["mean_px"], 1), round(after[view]["mean_px"], 1))
       for view in observations}, flush=True)
