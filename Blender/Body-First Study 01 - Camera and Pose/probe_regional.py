"""Characterize existing MPFB regional controls on the saved macro candidate."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from bl_ext.blender_org.mpfb.services import RigService, TargetService
from bl_ext.blender_org.mpfb.ui.model._modelsubpanels import _category_identifier
from bl_ext.blender_org.mpfb.ui.model.modelpanel import MODEL_PROPERTIES

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fit_macros import assert_basis, body, inspect, pose_basis, rig, saved_cameras, scene, skin

assert Path(bpy.data.filepath).resolve() == HERE / "Macro fit.blend"

TRIALS = (
    ("upper girdle", "neck", "neck-scale-horiz-decr-incr", False),
    ("upper girdle", "neck", "neck-back-scale-depth-decr-incr", False),
    ("upper girdle", "torso", "measure-shoulder-dist-decr-incr", False),
    ("upper girdle", "arms", "upperarm-shoulder-muscle-decr-incr", True),
    ("torso", "torso", "torso-muscle-pectoral-decr-incr", False),
    ("torso", "torso", "torso-muscle-dorsi-decr-incr", False),
    ("torso", "torso", "torso-scale-depth-decr-incr", False),
    ("torso", "torso", "torso-vshape-decr-incr", False),
    ("torso and pelvis", "torso", "measure-waist-circ-decr-incr", False),
    ("torso and pelvis", "stomach", "stomach-tone-decr-incr", False),
    ("torso and pelvis", "hip", "hip-scale-depth-decr-incr", False),
    ("arms", "arms", "upperarm-muscle-decr-incr", True),
    ("arms", "arms", "lowerarm-muscle-decr-incr", True),
    ("arms", "arms", "measure-lowerarm-length-decr-incr", False),
    ("legs", "legs", "upperleg-muscle-decr-incr", True),
    ("legs", "legs", "lowerleg-muscle-decr-incr", True),
    ("legs", "legs", "lowerleg-scale-horiz-decr-incr", True),
    ("legs", "legs", "measure-calf-circ-decr-incr", False),
    ("legs", "legs", "measure-upperleg-height-decr-incr", False),
    ("legs", "legs", "measure-lowerleg-height-decr-incr", False),
)


def refit():
    rig.data.pose_position = "REST"
    try:
        RigService.refit_existing_armature(rig, body)
    finally:
        rig.data.pose_position = "POSE"
    bpy.context.view_layer.update()


def outline_response(report, baseline):
    response = []
    for view, rows in report["outline"].items():
        for row, base in zip(rows, baseline["outline"][view]):
            a, b = row["projected"]
            c, d = base["projected"]
            response.append({
                "view": view, "label": row["label"], "y": row["y"],
                "width_change_px": b-a-d+c,
                "error_change_px": abs(row["width_error"])-abs(base["width_error"]),
                "interval_may_be_merged": row["selected_merged_interval"] or base["selected_merged_interval"],
            })
    return response


def limb_lengths():
    chains = {
        "upper_arm": ("upperarm01", "lowerarm01"),
        "forearm": ("lowerarm01", "wrist"),
        "thigh": ("upperleg01", "lowerleg01"),
        "lower_leg": ("lowerleg01", "foot"),
    }
    def length(chain, side):
        a, b = (rig.data.bones[f"{bone}.{side}"].head_local for bone in chain)
        return (rig.matrix_world.to_3x3() @ (b-a)).length

    return {label: np.mean([length(chain, side) for side in ("L", "R")])
            for label, chain in chains.items()}


macros = TargetService.get_macro_info_dict_from_basemesh(body)
pose = pose_basis()
for option in ("refit", "prune", "symmetry"):
    MODEL_PROPERTIES.set_value(option, False, entity_reference=scene)
body.select_set(True)
bpy.context.view_layer.objects.active = body
start_skin, _ = skin()
refit()
baseline_skin, _ = skin()
roundtrip = float(np.max(np.linalg.norm(start_skin-baseline_skin, axis=1)))
assert roundtrip < 1e-4, roundtrip
baseline = inspect()[0]
baseline_lengths = limb_lengths()
stature = np.ptp(baseline_skin[:, 2])
head = baseline_skin[:, 2] >= baseline_skin[:, 2].max() - stature*.13
trials = []
for region, section, label, bilateral in TRIALS:
    sides = ("left", "right") if bilateral else ("unsided",)
    ids = [_category_identifier(section, label, side) for side in sides]
    starting = [getattr(scene, prop) for prop in ids]
    assert np.allclose(starting, 0), (label, starting)
    samples = []
    for value in (-1, -.5, .5, 1):
        for prop in ids:
            setattr(scene, prop, value)
            assert abs(getattr(scene, prop)-value) < .001, (prop, value)
        refit()
        deformed, _ = skin()
        report = inspect()[0]
        lengths = limb_lengths()
        movement = np.linalg.norm(deformed-baseline_skin, axis=1)
        joint_response = [
            {"view": view, "mark": row["mark"], "xy_change_px": [
                a-b for a, b in zip(row["projected"], base["projected"])
            ]}
            for view, rows in report["joints"].items()
            for row, base in zip(rows, baseline["joints"][view])
        ]
        samples.append({
            "value": value, "outline_response": outline_response(report, baseline),
            "joint_response": joint_response,
            "length_change_per_1000_stature": {
                name: (length-baseline_lengths[name])/stature*1000
                for name, length in lengths.items()
            },
            "foot_support_shift_per_1000_stature": [
                delta/stature*1000 for delta in report["sole_delta_from_initial_world"]
            ],
            "head_band_peak_per_1000_stature": float(movement[head].max()/stature*1000),
            "skin_peak_per_1000_stature": float(movement.max()/stature*1000),
        })
    for prop, value in zip(ids, starting):
        setattr(scene, prop, value)
    refit()
    restored, _ = skin()
    drift = float(np.max(np.linalg.norm(restored-baseline_skin, axis=1)))
    assert drift < 1e-4, (label, drift)
    assert_basis(pose)
    trials.append({"region": region, "section": section, "slider": label,
                   "bilateral": bilateral, "reset_peak_world": drift, "samples": samples})
    print(label, "complete", flush=True)

assert macros == TargetService.get_macro_info_dict_from_basemesh(body)
for view, (matrix, scale) in saved_cameras.items():
    camera = bpy.data.objects[f"{view.title()} · camera 2"]
    assert camera.matrix_world == matrix and camera.data.ortho_scale == scale

pairs = []
by_label = {trial["slider"]: trial for trial in trials}
for first, second in (
    ("measure-shoulder-dist-decr-incr", "upperarm-shoulder-muscle-decr-incr"),
    ("torso-scale-depth-decr-incr", "torso-muscle-pectoral-decr-incr"),
    ("measure-lowerleg-height-decr-incr", "measure-calf-circ-decr-incr"),
    ("lowerarm-muscle-decr-incr", "lowerleg-scale-horiz-decr-incr"),
):
    controls = []
    for label in (first, second):
        trial = by_label[label]
        sides = ("left", "right") if trial["bilateral"] else ("unsided",)
        controls.extend(_category_identifier(trial["section"], label, side) for side in sides)
    for prop in controls:
        setattr(scene, prop, .5)
    refit()
    combined = outline_response(inspect()[0], baseline)
    single_a, single_b = (
        next(sample for sample in by_label[label]["samples"] if sample["value"] == .5)["outline_response"]
        for label in (first, second)
    )
    for row, a, b in zip(combined, single_a, single_b):
        row["departure_from_sum_px"] = (
            row["width_change_px"] - a["width_change_px"] - b["width_change_px"]
        )
    pairs.append({"sliders": [first, second], "values": [.5, .5], "outline_response": combined})
    for prop in controls:
        setattr(scene, prop, 0)
    refit()
    assert np.max(np.linalg.norm(skin()[0]-baseline_skin, axis=1)) < 1e-4
    assert_basis(pose)

result = {"source": "Macro fit.blend", "macro_values": macros, "roundtrip_peak_world": roundtrip,
          "baseline_outline": baseline["outline"], "trials": trials, "paired_trials": pairs}
(HERE / "regional-probes.json").write_text(
    json.dumps(result, indent=2, default=lambda scalar: scalar.item())+"\n", encoding="utf-8"
)
