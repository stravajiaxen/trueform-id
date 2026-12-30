"""Fit two camera passes around one shared pose on the neutral MPFB rig."""
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector
from bpy_extras.object_utils import world_to_camera_view
import numpy as np
from bl_ext.blender_org.mpfb.services import TargetService


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
from observations import error
from pose_solver import solve

ANNOTATIONS = json.loads((HERE / "landmarks.json").read_text())
WIDTH, HEIGHT = ANNOTATIONS["image_size"]
VIEWS = ANNOTATIONS["views"]

def reference_path(view):
    if ANNOTATIONS.get("local_references"):
        return HERE / f"body-{view}.png"
    return ROOT / "References" / f"Zoth Unarmored Body Study - {view.title()} 02.png"

YAW = {"front": 0, "right": -90, "back": 180}
AXES = tuple(Vector(v) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
scene = bpy.context.scene
body = bpy.data.objects["Body-first MPFB base"]
rig = bpy.data.objects["MPFB pose rig"]
assert Path(bpy.data.filepath).resolve() == HERE / "Neutral MPFB base.blend"
assert all(b.matrix_basis == Matrix.Identity(4) for b in rig.pose.bones)
macros = TargetService.get_macro_info_dict_from_basemesh(body)
key_values = {k.name: k.value for k in body.data.shape_keys.key_blocks}


def axes(view, settings):
    yaw, pitch, roll = map(math.radians, (YAW[view] + settings[0], settings[1], settings[2]))
    normal = np.array((math.sin(yaw)*math.cos(pitch), -math.cos(yaw)*math.cos(pitch), math.sin(pitch)))
    h = np.array((math.cos(yaw), math.sin(yaw), 0))
    v = np.cross(normal, h)
    return h*math.cos(roll) + v*math.sin(roll), v*math.cos(roll) - h*math.sin(roll), normal


def project(view, settings, points):
    h, v, _ = axes(view, settings)
    return points @ np.array([h, -v]).T * math.exp(settings[3]) + settings[4:6]


bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
mesh = body.evaluated_get(dg).data
skin = np.array([tuple(body.matrix_world @ v.co) for v in mesh.vertices])
stature = np.ptp(skin[:, 2])
bones = rig.data.bones


def extremum(points, axis, reverse=False):
    indices = np.argsort(points[:, axis])
    return np.mean(points[indices[-5:] if reverse else indices[:5]], axis=0)


def rest_head(bone):
    return rig.matrix_world @ bones[bone].head_local


def rest_tail(bone):
    return rig.matrix_world @ bones[bone].tail_local


anchors = {}


def anchor(name, bone, point=None):
    rest = rig.matrix_world @ bones[bone].matrix_local
    local = rest.inverted() @ (rest_head(bone) if point is None else Vector(point))
    anchors[name] = (bone, local)


anchor("crown", "head", extremum(skin, 2, True))
nose_skin = skin[(abs(skin[:, 0]) < .014) & (skin[:, 2] > skin[:, 2].max() - .12)
                 & (skin[:, 2] < skin[:, 2].max() - .060)]
anchor("nose", "head", extremum(nose_skin, 1))
anchor("neck", "neck01")
for side, sign in (("L", 1), ("R", -1)):
    for mark, bone in (
        ("shoulder", "upperarm01"), ("elbow", "lowerarm01"), ("wrist", "wrist"),
        ("knuckle", "finger3-1"), ("hip", "upperleg01"), ("knee", "lowerleg01"),
        ("ankle", "foot"), ("index", "finger2-1"), ("pinky", "finger5-1"),
    ):
        anchor(f"{mark}.{side}", f"{bone}.{side}")
    anchor(f"finger.{side}", f"finger3-3.{side}", rest_tail(f"finger3-3.{side}"))
    sole = skin[(skin[:, 0]*sign > .07) & (skin[:, 2] < skin[:, 2].min() + .038)]
    anchor(f"heel.{side}", f"foot.{side}", extremum(sole, 1, True))
    anchor(f"toe.{side}", f"foot.{side}", extremum(sole, 1))

# Angles use local bone axes or a named axis in the unposed character frame.
# Split arm and leg bones remain intact so subsequent MPFB refits can reuse them.
controls = {}


def channel(bone, label, axis, lo, hi, start, sigma, space="body"):
    axis = Vector(axis).normalized()
    if space == "body":
        axis = (rig.matrix_world @ bones[bone].matrix_local).to_3x3().inverted() @ axis
    controls.setdefault(bone, []).append((label, axis.normalized(), lo, hi, start, sigma))


for bone, angle in (("spine04", 6), ("spine01", 7), ("neck01", 9), ("head", 12)):
    for name, axis in zip(("pitch", "side bend", "yaw"), AXES):
        channel(bone, name, axis, -angle, angle, 0, angle*.44)
for side, sign in (("L", 1), ("R", -1)):
    upper = f"upperarm01.{side}"
    elbow = f"lowerarm01.{side}"
    wrist = f"wrist.{side}"
    hinge = (rest_head(elbow) - rest_head(upper)).cross(rest_head(wrist) - rest_head(elbow))
    channel(f"clavicle.{side}", "elevation", AXES[1]*sign, -7, 14, 2, 6)
    channel(upper, "lower arm to side", AXES[1]*sign, 8, 44, 28, 16)
    channel(upper, "front/back swing", AXES[0], -38, 35, 12, 19)
    channel(upper, "upper-arm roll", AXES[1], -55, 55, 0, 28, "local")
    channel(elbow, "elbow flexion from rest", hinge, -54, 15, -29, 21)
    channel(f"lowerarm02.{side}", "forearm twist", AXES[1], -78, 78, 0, 39, "local")
    for label, axis, limit in zip(("wrist bend", "wrist twist", "wrist tilt"), AXES, (28, 16, 25)):
        channel(wrist, label, axis, -limit, limit, 0, limit*.55, "local")
    thigh = f"upperleg01.{side}"
    channel(thigh, "hip flexion", AXES[0], -17, 15, -3, 8)
    channel(thigh, "hip abduction", -AXES[1]*sign, -7, 9, 0, 5)
    channel(thigh, "thigh roll", AXES[1], -17, 17, 0, 8, "local")
    channel(f"lowerleg01.{side}", "knee flexion", AXES[0], -4, 17, 3, 7)
    for label, axis, limit in zip(("ankle flexion", "foot roll", "toe-out"), AXES, (20, 9, 22)):
        channel(f"foot.{side}", label, axis, -limit, limit, sign*7 if label == "toe-out" else 0, limit*.5)

finger_curl = {}
for side in ("L", "R"):
    middle = rest_tail(f"finger3-3.{side}") - rest_head(f"finger3-1.{side}")
    across = rest_head(f"finger5-1.{side}") - rest_head(f"finger2-1.{side}")
    normal = middle.cross(across).normalized() * (1 if side == "L" else -1)
    for finger in range(2, 6):
        for part, amount in enumerate((12, 19, 11), 1):
            bone = f"finger{finger}-{part}.{side}"
            axis = (rest_tail(bone) - rest_head(bone)).cross(normal).normalized()
            local = (rig.matrix_world @ bones[bone].matrix_local).to_3x3().inverted() @ axis
            finger_curl[bone] = Quaternion(local.normalized(), math.radians(amount))

order = {}


def include(bone):
    if bone.name not in order:
        if bone.parent:
            include(bone.parent)
        parent = bone.parent.name if bone.parent else None
        local = bone.parent.matrix_local.inverted() @ bone.matrix_local if parent else bone.matrix_local.copy()
        order[bone.name] = (parent, local)


for bone, _ in anchors.values():
    include(bones[bone])

channels = [(bone, *row) for bone, rows in controls.items() for row in rows]
initial_angles = np.array([row[5] for row in channels])
sigmas = np.array([row[6] for row in channels])


def rotations(angles):
    result = {name: q.copy() for name, q in finger_curl.items()}
    for (bone, _, axis, *_), angle in zip(channels, angles):
        if bone not in result:
            result[bone] = Quaternion()
        result[bone] = result[bone] @ Quaternion(axis, math.radians(angle))
    return result


def points_for(angles=None):
    quats = rotations(angles) if angles is not None else {}
    matrices = {}
    for bone, (parent, local) in order.items():
        pose = (matrices[parent] if parent else rig.matrix_world) @ local
        if bone in quats:
            pose = pose @ quats[bone].to_matrix().to_4x4()
        matrices[bone] = pose
    return {mark: np.array(matrices[bone] @ point) for mark, (bone, point) in anchors.items()}


rest = points_for()
frame_scale = 982 / stature


def frame_initial(view):
    return np.array([0., 0., 0., math.log(frame_scale), WIDTH*.5, 994.])


def center(points, mark):
    return (points[mark+".L"] + points[mark+".R"])*.5


def frame_residual(view, settings, points, posed):
    p = lambda q: project(view, settings, q)
    marks = VIEWS[view]
    crown = p(points["crown"])
    neck = p(points["neck"])
    sole = p((center(points, "heel")+center(points, "toe"))*.5)
    hip = p(points["hip.R"] if view == "right" else center(points, "hip"))
    expected_hip_x = marks["hip.R"][0] if view == "right" else WIDTH*.5
    result = [(crown[1]-12)/8, (sole[1]-992)/8, (crown[0]-marks["crown"][0])/16,
              (neck[0]-marks["neck"][0])/16, (hip[0]-expected_hip_x)/22]
    if posed:
        result.extend((p(points["ankle.R"])[k]-marks["ankle.R"][k])/s for k, s in ((0, 20), (1, 45)))
        if view != "right":
            result.append((p(points["ankle.L"])[0]-marks["ankle.L"][0])/20)
    result.extend(settings[:3] / np.array([3., 2.5, 1.3]))
    result.append((settings[3]-math.log(frame_scale))/.075)
    return np.array(result)


def fit_cameras(points, prior=None):
    fitted = {}
    history = {}
    for view in VIEWS:
        initial = frame_initial(view) if prior is None else prior[view]
        fitted[view], history[view] = solve(
            lambda s: frame_residual(view, s, points, prior is not None), initial,
            [-9, -6, -3, math.log(frame_scale*.89), 320, 918],
            [9, 6, 3, math.log(frame_scale*1.12), 450, 1050],
            [.08, .08, .08, .0005, .1, .1], 22,
        )
    return fitted, history


pass_one, camera_one_cost = fit_cameras(rest)
segments = (("shoulder", "elbow"), ("elbow", "wrist"), ("wrist", "knuckle"),
            ("hip", "knee"), ("knee", "ankle"), ("heel", "toe"))


def unit(vector):
    return vector / max(np.linalg.norm(vector), 1e-9)


def pose_residual(angles):
    points = points_for(angles)
    residuals = []
    for view, targets in VIEWS.items():
        settings = pass_one[view]
        xy = {mark: project(view, settings, point) for mark, point in points.items()}
        for mark, (x, y, sigma) in targets.items():
            # Vertical mismatch can come from limb length. Give it less leverage
            # over articulation while the starting anatomy is frozen.
            residuals.extend((xy[mark] - (x, y)) / sigma * np.array([.74, .47]))
        for start, end in segments:
            for side in ("L", "R"):
                a, b = f"{start}.{side}", f"{end}.{side}"
                if a in targets and b in targets:
                    expected = np.array(targets[b][:2]) - targets[a][:2]
                    residuals.extend((unit(xy[b]-xy[a]) - unit(expected)) * 4.5)
    for side in ("L", "R"):
        for mark in ("heel", "toe"):
            target_z = rest[f"{mark}.{side}"][2]
            residuals.append((points[f"{mark}.{side}"][2] - target_z) / .008)
        across = unit(points[f"pinky.{side}"] - points[f"index.{side}"])
        residuals.extend((across - np.array([0, 1, 0])) * 1.25)
    # The right image hides the far limbs. A soft sagittal symmetry prior
    # limits depth drift without creating observations for occluded joints.
    for mark, sigma in (("elbow", .024), ("wrist", .016), ("knuckle", .016),
                        ("finger", .020), ("knee", .028), ("ankle", .024), ("toe", .025)):
        residuals.append((points[f"{mark}.L"][1] - points[f"{mark}.R"][1]) / sigma)
    residuals.extend((angles-initial_angles)/sigmas)
    return np.array(residuals)


angles, pose_cost = solve(pose_residual, initial_angles,
                          [row[3] for row in channels], [row[4] for row in channels],
                          [.10] * len(channels), 45)
posed = points_for(angles)
pass_two, camera_two_cost = fit_cameras(posed, pass_one)


def create_cameras(settings_by_view, stage):
    cameras = {}
    for view, settings in settings_by_view.items():
        h, v, normal = map(Vector, axes(view, settings))
        scale = math.exp(settings[3])
        aim = h*((WIDTH*.5-settings[4])/scale) + v*((settings[5]-HEIGHT*.5)/scale)
        camera = bpy.data.objects.new(f"{view.title()} · camera {stage}", bpy.data.cameras.new(view))
        scene.collection.objects.link(camera)
        camera.data.type = "ORTHO"
        camera.data.ortho_scale = HEIGHT / scale
        camera.matrix_world = Matrix((h, v, normal)).transposed().to_4x4()
        camera.location = aim + normal * 6
        image_path = reference_path(view)
        image = bpy.data.images.load(str(image_path), check_existing=True)
        image.filepath = bpy.path.relpath(str(image_path))
        image.pack()
        camera.data.show_background_images = True
        background = camera.data.background_images.new()
        background.image = image
        background.alpha = .45
        cameras[view] = camera
    bpy.context.view_layer.update()
    return cameras


create_cameras(pass_one, 1)
final_cameras = create_cameras(pass_two, 2)
for name, quat in rotations(angles).items():
    bone = rig.pose.bones[name]
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = quat
scene.render.resolution_x = WIDTH
scene.render.resolution_y = HEIGHT
bpy.context.view_layer.update()

# Independently check Blender's evaluated rig and native camera projection.
max_fk = 0
max_projection = 0
for mark, (bone, local) in anchors.items():
    actual = rig.matrix_world @ rig.pose.bones[bone].matrix @ local
    max_fk = max(max_fk, (actual-Vector(posed[mark])).length)
    for view, cam in final_cameras.items():
        q = world_to_camera_view(scene, cam, actual)
        xy = np.array([q.x*WIDTH, (1-q.y)*HEIGHT])
        max_projection = max(max_projection, float(np.linalg.norm(xy-project(view, pass_two[view], posed[mark]))))
assert max_fk < .0001 and max_projection < .10, (max_fk, max_projection)
assert macros == TargetService.get_macro_info_dict_from_basemesh(body)
assert key_values == {k.name: k.value for k in body.data.shape_keys.key_blocks}


def measurements(cameras, points):
    result = {}
    for view, targets in VIEWS.items():
        marks = {}
        for name, observation in targets.items():
            xy = project(view, cameras[view], points[name]).tolist()
            marks[name] = {"target": observation[:2], "projected": xy,
                           "error_px": error({"target": observation[:2]}, xy)}
        lens = [m["error_px"] for m in marks.values()]
        result[view] = {"mean_px": float(np.mean(lens)), "rms_px": float(np.sqrt(np.mean(np.square(lens)))),
                        "marks": marks}
    return result


scene.camera = final_cameras["front"]
scene["Study"] = "Body-first Study 01 · fixed starting macros · camera / pose / camera"
for obj in bpy.context.selected_objects:
    obj.select_set(False)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.region_3d.view_perspective = "CAMERA"

digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
results = {
    "blender": bpy.app.version_string,
    "references_sha256": {
        view: digest(reference_path(view))
        for view in VIEWS
    },
    "neutral_blend_sha256": digest(Path(bpy.data.filepath)),
    "macros_before_after": macros,
    "key_values_before_after": key_values,
    "camera_settings_order": ["yaw_offset_degrees", "pitch_deg", "roll_deg", "ln_pixels_per_unit", "origin_x", "origin_y"],
    "camera_pass_1": {view: values.tolist() for view, values in pass_one.items()},
    "camera_pass_2": {view: values.tolist() for view, values in pass_two.items()},
    "initial_camera_cost": camera_one_cost, "pose_cost": pose_cost, "review_camera_cost": camera_two_cost,
    "pose_channels_degrees": [
        {"bone": bone, "channel": label, "value": float(angle), "limits": [lo, hi]}
        for (bone, label, _, lo, hi, _, _), angle in zip(channels, angles)
    ],
    "local_pose_quaternions_wxyz": {name: list(q) for name, q in rotations(angles).items()},
    "stages": {"neutral_camera_1": measurements(pass_one, rest),
               "pose_camera_1": measurements(pass_one, posed),
               "pose_camera_2": measurements(pass_two, posed)},
    "foot_contact_proxy_displacement_world_z": {
        k: float(posed[k][2]-rest[k][2]) for k in posed if k.startswith(("heel.", "toe."))
    },
    "max_forward_kinematics_error_world": max_fk,
    "max_projection_error_px": max_projection,
}
(HERE / "fit-results.json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf-8")
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Shared pose.blend"))
print({name: {view: round(m["mean_px"], 1) for view, m in stage.items()}
       for name, stage in results["stages"].items()}, flush=True)
