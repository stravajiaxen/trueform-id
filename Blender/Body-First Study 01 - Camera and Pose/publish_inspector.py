"""Publish the body-first study with exact saved models and review images."""
import json
from pathlib import Path
from shutil import copyfile
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from inspector.manifest import publish

VIEWS = ("front", "right", "back")
states = {}
for id_, label, model, prefix in (
    ("pose", "Shared pose", "Shared pose - articulated hands.blend", "macro-baseline"),
    ("macro", "Macro fit", "Macro fit.blend", "macro-final"),
    ("segments", "Segments", "Segment fit.blend", "segment-final"),
    ("torso", "Torso and shoulders", "Torso fit.blend", "torso-final"),
    ("waist", "Waist and pelvis", "Waist and pelvis fit.blend", "waist-final"),
    ("arms", "Arms", "Arm fit.blend", "arm-final"),
    ("initial", "Staged regional fit", "Leg fit.blend", "leg-final"),
    ("final", "Joint body fit", "Joint body fit.blend", "joint-final"),
    ("feet", "Ankles and feet", "Foot fit.blend", "foot-final"),
    ("canonical", "Release 1 body", "Stage 4 review/Shoulder trial.blend", "Stage 4 review/trial-POSE"),
):
    renders = {view: f"{prefix}-{view}.png" for view in VIEWS}
    if (HERE / model).is_file() and all((HERE / path).is_file() for path in renders.values()):
        states[id_] = {"label": label, "blend": model, "renders": renders}

references = {}
artifacts = HERE / "inspector-references"
artifacts.mkdir(exist_ok=True)
for view in VIEWS:
    source = ROOT / "References" / f"Zoth Unarmored Body Study - {view.title()} 02.png"
    target = artifacts / f"{view}.png"
    if not target.exists() or target.read_bytes() != source.read_bytes():
        copyfile(source, target)
    references[view] = target.relative_to(HERE).as_posix()

metrics, parameters, landmarks, summary = [], [], [], {}
if "final" in states:
    data = json.loads((HERE / "joint-results.json").read_text(encoding="utf-8"))
    baseline = data["stages"]["regional_base"]
    final = data["stages"]["joint_fit"]
    for key in ("all", *VIEWS, "torso", "waist", "arm", "leg"):
        if key == "all":
            values = [mean(abs(row["width_error_px"]) for rows in stage["outlines"].values() for row in rows)
                      for stage in (baseline, final)]
        else:
            map_key = "width_mae_px" if key in VIEWS else "block_width_mae_px"
            values = [stage[map_key][key] for stage in (baseline, final)]
        metrics.append(dict(name=key, initial=values[0], optimized=values[1], unit="px",
                            kind="Mean outline-width error"))
    parameters = [
        dict(name=row["label"], initial=row["initial"], optimized=row["value"],
             lower=row["bounds"][0], upper=row["bounds"][1])
        for row in data["controls"]
    ]
    for view in VIEWS:
        for start, end in zip(baseline["outlines"][view], final["outlines"][view]):
            for side, suffix in enumerate(("left edge", "right edge")):
                y = start["y"]
                landmarks.append({
                    "kind": "horizontal_contour_sample", "view": view,
                    "label": f'{start["label"]}, {suffix}, row {y}',
                    "target": [start["target"][side], y], "initial": [start["actual"][side], y],
                    "final": [end["actual"][side], y],
                })
    summary = {
        "Outline rows": sum(len(rows) for rows in final["outlines"].values()),
        "Regional controls tested": len(data["controls"]),
        "Sole shifts (Blender units)": max(abs(x) for x in data["native_validation"][-1]["floor_delta_world"]),
        "Control-mesh crossings": data["native_validation"][-1]["crossing_pairs"],
    }

if "feet" in states:
    data = json.loads((HERE / "foot-results.json").read_text(encoding="utf-8"))
    baseline = data["stages"]["joint_base"]
    final = data["stages"]["foot_fit"]
    for metric in metrics:
        metric["name"] = "Joint body · " + metric["name"]
    foot_metrics = []
    for key in ("all", *VIEWS):
        values = [
            mean(stage["horizontal_mae_px"].values()) if key == "all" else stage["horizontal_mae_px"][key]
            for stage in (baseline, final)
        ]
        foot_metrics.append(dict(name=key, initial=values[0], optimized=values[1], unit="px",
                                 kind="Mean horizontal foot error"))
    metrics = foot_metrics + metrics
    parameters.extend(dict(name=row["label"], initial=row["initial"], optimized=row["value"],
                           lower=row["bounds"][0], upper=row["bounds"][1])
                      for row in data["controls"])
    for view in VIEWS:
        for start, end in zip(baseline["landmarks"][view], final["landmarks"][view]):
            landmarks.append(dict(kind=end["kind"], view=view, label=end["name"],
                                  target=end["target"], final=start["actual"], feet=end["actual"]))
    summary["Ankle and foot observations"] = sum(len(rows) for rows in final["landmarks"].values())
    summary["Foot support drift (Blender units)"] = max(
        abs(x) for x in data["native_validation"][-1]["floor_delta_world"]
    )

diagnostics = {
    label: name for label, name in (
        ("Ankle and foot comparison", "foot-comparison.jpg"),
        ("Ankle and foot landmarks", "foot-outline-review.jpg"),
        ("Joint fit comparison", "joint-comparison.jpg"),
        ("Knee and ankle alignment", "segment-alignment.jpg"),
        ("Torso and shoulders", "torso-comparison.jpg"),
        ("Waist and pelvis", "waist-comparison.jpg"),
        ("Upper arms and forearms", "arm-comparison.jpg"),
        ("Thighs and calves", "leg-comparison.jpg"),
    ) if (HERE / name).is_file()
}
has_feet = "feet" in states
manifest = {
    "schema_version": 1,
    "scope": "body",
    "name": "Zoth Full Body — Body-First Study 01",
    "description": "From fresh MPFB pose to a joint refinement of Zoth’s body against the unarmored artwork.",
    "algorithm": "Native MPFB shape keys with bounded, contact-checked regional refinement",
    "status": ("Ankle and foot fit saved" if has_feet else
               "Joint body fit saved" if "final" in states else "Regional stages available"),
    "landmark_grid": [768, 1024],
    "references": references,
    "model_cameras": {view: f"{view.title()} · camera 2" for view in VIEWS},
    "states": states,
    "default_state": next(reversed(states)),
    "state_roles": ({"initial": "final", "final_model": "feet"} if has_feet else
                    {role: key for role, key in (("initial", "initial"), ("final_model", "final"))
                     if key in states}),
    "metrics": metrics,
    "landmarks": landmarks,
    "parameters": parameters,
    "summary": summary,
    "diagnostics": diagnostics,
    "raw_result": ("foot-results.json" if has_feet else
                   "joint-results.json" if "final" in states else "leg-results.json"),
    "notes": [
        ("All stages use the same front, right and back cameras. The final comparison uses the joint body fit as its baseline."
         if has_feet else
         "All stages use the same front, right and back cameras. The joint comparison uses the staged regional fit as its baseline."),
        "The full-body scene carries the body-first head placeholder. The accepted Study 07 head remains a separate likeness benchmark.",
    ],
}
if "canonical" in states and has_feet:
    manifest["status"] = "Release 1 body accepted"
    manifest["state_roles"] = {"initial": "feet", "final_model": "canonical"}
    manifest["notes"][0] = "The accepted body adds Shoulder slope and cap at 1.0 to Foot fit. Earlier metrics describe their own stages."
    manifest["raw_result"] = "Stage 4 review/shoulder.json"
    before, after = [json.loads((HERE / f"Stage 4 review/{name}.json").read_text())["rows"]
                     for name in ("baseline", "shoulder")]
    for metric in metrics[:4]:
        metric["name"] = "Foot · " + metric["name"]
    def width(rows, key):
        return mean(abs(r["width_error_px"]) for view in VIEWS if key in ("all", view) for r in rows[view])
    manifest["metrics"] = [dict(name=k, initial=width(before, k), optimized=width(after, k),
                               unit="px", kind="Body outline width MAE") for k in ("all", *VIEWS)] + metrics
    parameters.append(dict(name="Shoulder slope and cap", initial=0., optimized=1., lower=0., upper=1.))
    diagnostics["Shoulder review"] = "Stage 4 review/Shoulders.jpg"
print(publish(HERE, manifest, artifact_root=ROOT / "Blender"))
