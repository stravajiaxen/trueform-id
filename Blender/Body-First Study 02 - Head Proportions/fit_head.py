"""Fit head-only MPFB proportions or replay saved proportions on the accepted body."""

import gzip
import json
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "assets")]
from check_targets import crossings, normals
from experiment import Recorder, fingerprint, relative_artifact
from inspector.manifest import publish
from observations import error, region_view_components
from parameters import ShapeKeyBindings

BODY_DIR = HERE.parent / "Body-First Study 01 - Camera and Pose"
REPLAY = "--release1" in sys.argv
SOURCE = BODY_DIR / ("Stage 4 review/Shoulder trial.blend" if REPLAY else "Foot fit.blend")
PRESET = HERE / "release1-skull.json"
STUDY = HERE.parent / "Head Review 07 - Anatomy Refinement"
DONOR = STUDY / "Zoth review head.blend"
OUTPUT = Path(sys.argv[-2]).resolve()
TARGETS = Path(sys.argv[-1]).resolve()
VIEWS = ("front", "side", "commanding")
GRID = (501, 585)
SPECS = (
    ("Skull width", "head", "head-scale-horiz", "incr", "decr"),
    ("Skull height", "head", "head-scale-vert", "incr", "decr"),
    ("Skull depth", "head", "head-scale-depth", "incr", "decr"),
    ("Back of skull depth", "head", "head-back-scale-depth", "incr", "decr"),
    ("Forehead height", "forehead", "forehead-scale-vert", "incr", "decr"),
    ("Skull shape", "head", "head", "square", "round"),
)
POLICY = dict(camera_weights={"front": 1, "side": 1, "commanding": 0},
              region_weights={"crown": 2, "lid": 1},
              regularization=25)


def coordinates(vertices):
    points = np.empty((len(vertices), 3), np.float32)
    vertices.foreach_get("co", points.ravel())
    return points


def world_points():
    bpy.context.view_layer.update()
    mesh = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    transform = np.array(body.matrix_world)
    return coordinates(mesh.vertices) @ transform[:3, :3].T + transform[:3, 3]


def affine_projection(camera, grid):
    def pixels(point):
        q = world_to_camera_view(scene, camera, Vector(point))
        return np.array([grid[0] * q.x, grid[1] * (1 - q.y)])

    origin = pixels((0, 0, 0))
    return np.array([pixels(point) - origin for point in np.eye(3)]), origin


def project(points, projection):
    axes, origin = projection
    return points @ axes + origin


assert Path(bpy.data.filepath).resolve() == SOURCE
assert OUTPUT.parent == HERE and not OUTPUT.exists()
scene = bpy.context.scene
body = scene.objects["Body-first MPFB base"]
rig = scene.objects["MPFB pose rig"]
keys = body.data.shape_keys.key_blocks
fixed = {k.name: float(k.value) for k in keys if k.name != "Basis"}
basis = coordinates(keys["Basis"].data)
body_camera = scene.camera
body_cameras = {obj.name: (obj.matrix_world.copy(), obj.data.ortho_scale)
                for obj in scene.objects if obj.type == "CAMERA"}
bones = {b.name: (b.matrix_basis.copy(), b.bone.matrix_local.copy()) for b in rig.pose.bones}
rig_matrix = rig.matrix_world.copy()
body_matrix = body.matrix_world.copy()

# Keep the body, neck, and rig helpers outside the morph field. Taper the
# lower edge in rest coordinates so the posed head carries the same mask.
mask = np.clip((basis[:, 2] - 1.495) / .040, 0, 1)
mask = mask * mask * (3 - 2 * mask)
mask[13380:] = 0
baseline = world_points()
assert len(baseline) == 13380

with bpy.data.libraries.load(str(DONOR)) as (_, linked):
    linked.objects = ["Zoth MPFB", *VIEWS]
donor, *closeups = linked.objects
for obj in linked.objects:
    scene.collection.objects.link(obj)
bpy.context.view_layer.update()
donor_basis = coordinates(donor.data.shape_keys.key_blocks["Basis"].data)
assert len(donor_basis) == len(basis)
assert len(body.data.polygons) == len(donor.data.polygons)
assert all(tuple(a.vertices) == tuple(b.vertices)
           for a, b in zip(body.data.polygons, donor.data.polygons))

# A single similarity maps the common neutral skull into its posed body
# counterpart. Keep the transferred angle and scale. A separate eye-centering
# calibration below sets close-up pan once, before any slider is fitted.
anchors = (basis[:13380, 2] > 1.57) & (basis[:13380, 1] > -.12)
a, b = donor_basis[:13380][anchors].astype(float), baseline[anchors]
u, singular, vt = np.linalg.svd((a - a.mean(0)).T @ (b - b.mean(0)))
assert np.linalg.det(u @ vt) > 0
scale = singular.sum() / ((a - a.mean(0)) ** 2).sum()
rotation = (u @ vt).T
offset = b.mean(0) - scale * rotation @ a.mean(0)
registration = Matrix.Identity(4)
for i in range(3):
    registration[i] = [*(scale * rotation[i]), offset[i]]
donor_to_body = registration @ donor.matrix_world.inverted()
assert donor_to_body.to_scale().length > 0
camera_scale = donor_to_body.to_scale().x
for camera in closeups:
    original = camera.matrix_world.copy()
    camera.matrix_world = (donor_to_body @ original).normalized()
    camera.data.ortho_scale *= camera_scale
    camera.data.clip_start = .005
    camera.data.clip_end = 100
    camera.name = f"Head close-up · {camera.name}"
bpy.data.objects.remove(donor, do_unlink=True)
bpy.context.view_layer.update()

original_resolution = (scene.render.resolution_x, scene.render.resolution_y,
                       scene.render.resolution_percentage)
scene.render.resolution_x, scene.render.resolution_y = GRID
scene.render.resolution_percentage = 100
projections = {view: affine_projection(camera, GRID)
               for view, camera in zip(VIEWS, closeups)}
body_landmarks = json.loads((BODY_DIR / "landmarks.json").read_text())
scene.render.resolution_x, scene.render.resolution_y = body_landmarks["image_size"]
body_projections = {view: affine_projection(scene.objects[f"{view.title()} · camera 2"],
                                            body_landmarks["image_size"])
                    for view in body_landmarks["views"]}
body_targets = {view: picks["crown"][1] for view, picks in body_landmarks["views"].items()}

definitions, target_files = [], []
for label, category, stem, positive, negative in SPECS:
    bindings = {"positive": [f"{stem}-{positive}"], "negative": [f"{stem}-{negative}"]}
    for name in [*bindings["positive"], *bindings["negative"]]:
        path = TARGETS / category / f"{name}.target.gz"
        target_files.append(path)
        new_key = body.shape_key_add(name=f"Head study · {name}", from_mix=False)
        assert new_key.name == f"Head study · {name}"
        morphed = basis.copy()
        with gzip.open(path, "rt") as stream:
            for row in stream:
                if not row.strip() or row.startswith("#"):
                    continue
                index, x, z, depth = row.split()
                index = int(index)
                morphed[index] += .1 * mask[index] * np.array([float(x), -float(depth), float(z)])
        assert np.any(morphed != basis), name
        new_key.data.foreach_set("co", morphed.ravel())
    definitions.append(dict(id=label, name=label, active=True, initial=0.,
                            lower=-.8, upper=.8, unit="shape key weight",
                            relationship="signed_exclusive",
                            bindings={sign: [f"Head study · {n}" for n in names]
                                      for sign, names in bindings.items()}))
controls = ShapeKeyBindings(definitions, keys)

archive = json.loads((STUDY / "inspector.json").read_text(encoding="utf-8"))
observations = [{k: v for k, v in row.items() if k != "measurements"}
                for row in archive["observations"]]
crown_rows = [row for row in observations if row["kind"] == "crown_silhouette_sample"]
point_rows = [row for row in observations if row["kind"] == "image_landmark"]
assert all(0 <= row["vertex"] < len(baseline) for row in point_rows)
subdivision = body.modifiers.new("Head review subdivision", "SUBSURF")
subdivision.levels = subdivision.render_levels = 2
zero = world_points()
crown = np.flatnonzero(zero[:, 2] > np.quantile(baseline[:, 2], .96))
scene.render.resolution_x, scene.render.resolution_y = GRID
camera_pan = {}
for view, camera in zip(VIEWS, closeups):
    corners = [r for r in point_rows if r["view"] == view and r["label"].lower().startswith("outer canthus")]
    assert corners, view
    points = zero[[r["vertex"] for r in corners]]
    shift = np.mean([r["target"] for r in corners], axis=0) - project(points, projections[view]).mean(0)
    right_up = np.array(camera.matrix_world)[:3, :2].T
    slide = np.linalg.solve((right_up @ projections[view][0]).T, -shift)
    camera.location += Vector(slide @ right_up)
    bpy.context.view_layer.update()
    projections[view] = affine_projection(camera, GRID)
    camera_pan[view] = shift.tolist()
output_cameras = {view: {"matrix_world": np.array(camera.matrix_world).tolist(),
                         "ortho_scale": camera.data.ortho_scale, "pan_px": camera_pan[view]}
                  for view, camera in zip(VIEWS, closeups)}


def measure(points):
    pixels = {view: project(points, proj) for view, proj in projections.items()}
    values = {row["id"]: pixels[row["view"]][row["vertex"]].tolist() for row in point_rows}
    for row in crown_rows:
        x, y = pixels[row["view"]][crown].T
        near = np.abs(x - row["sample_x"]) <= 2.5
        assert near.any(), (row["id"], float(x.min()), float(x.max()))
        values[row["id"]] = float(y[near].min())
    body_y = {view: float(project(points[crown], proj)[:, 1].min())
              for view, proj in body_projections.items()}
    return values, body_y


measure(zero)
OUTPUT.mkdir()
rec = Recorder(OUTPUT, controls.ids, comparison_source="evaluated_surface")


def evaluate(values, phase, iteration=None, actual=None):
    if actual is None:
        controls.apply(values)
        actual = world_points()
    measurements, body_y = measure(actual)
    components = region_view_components(observations, measurements, POLICY)
    components["body crown"] = 20 * float(np.mean([(y - body_targets[v]) ** 2 for v, y in body_y.items()]))
    components["regularization"] = POLICY["regularization"] * float(values @ values)
    row = rec.score(values, sum(components.values()), components, phase, iteration=iteration,
                    source="evaluated_surface")
    return row, measurements, body_y


values = np.zeros(len(definitions))
initial, initial_measure, initial_body = evaluate(values, "initial")


def crown_framing(body_y):
    return all(abs(y - body_targets[v]) <= abs(initial_body[v] - body_targets[v]) + 5
               for v, y in body_y.items())


if REPLAY:
    assert fixed["Shoulder slope and cap"] == 1.0
    saved = json.loads(PRESET.read_text())
    assert set(saved) == set(controls.ids)
    values = np.array([saved[name] for name in controls.ids])
    assert np.all(np.abs(values) <= .8)
else:
    best = initial
    for iteration, step in enumerate((.4, .2, .1, .05, .025), 1):
        for _ in range(3):
            changed = False
            for i in range(len(values)):
                for sign in (-1, 1):
                    candidate = values.copy()
                    candidate[i] = np.clip(candidate[i] + sign * step, -.8, .8)
                    if candidate[i] == values[i]:
                        continue
                    row, _, body_y = evaluate(candidate, "search", iteration)
                    if row["value"] < best["value"] and crown_framing(body_y):
                        values, best, changed = candidate, row, True
            if not changed:
                break

subdivision.show_viewport = False
bpy.context.view_layer.update()
mesh = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
mesh.calc_loop_triangles()
faces = np.array([t.vertices[:] for t in mesh.loop_triangles])
faces = faces[(basis[faces, 2] > 1.47).any(axis=1)]
before_hits = crossings(baseline, faces)
before_normals = normals(baseline, faces)
fractions = (1.,) if REPLAY else (1., .85, .7, .5, .25)
for fraction in fractions:
    candidate = values * fraction
    controls.apply(candidate)
    posed = world_points()
    body_change = float(np.abs(posed[mask[:13380] == 0] - baseline[mask[:13380] == 0]).max())
    new_hits = len(crossings(posed, faces) - before_hits)
    flips = int(np.count_nonzero((normals(posed, faces) * before_normals).sum(axis=1) < 0))
    subdivision.show_viewport = True
    actual = world_points()
    final, final_measure, final_body = evaluate(candidate, "candidate verification", actual=actual)
    checks = {"protected body movement": body_change <= 1e-7,
              "new cage crossings": new_hits == 0, "cage normal reversals": flips == 0,
              "full-body crown framing": crown_framing(final_body),
              "improved objective": final["value"] < initial["value"]}
    validation = dict(body_max_delta=body_change, new_cage_crossings=new_hits,
                      cage_normal_reversals=flips, body_crown_framing=checks["full-body crown framing"])
    rec.validation(final, [dict(name=k, status="passed" if v else "failed")
                           for k, v in checks.items()], "candidate verification", **validation)
    if all(checks.values()):
        break
    subdivision.show_viewport = False
else:
    raise RuntimeError("No improving head candidate passed the body and cage checks")

controls.verify(candidate, fixed)
assert rig.matrix_world == rig_matrix and body.matrix_world == body_matrix
assert all(rig.pose.bones[name].matrix_basis == pose and rig.data.bones[name].matrix_local == rest
           for name, (pose, rest) in bones.items())
assert all(scene.objects[name].matrix_world == matrix and scene.objects[name].data.ortho_scale == scale
           for name, (matrix, scale) in body_cameras.items())
assert all(np.array_equal(coordinates(keys[name].data)[mask == 0], basis[mask == 0])
           for name in controls.names)
body.active_shape_key_index = 0
scene.camera = body_camera
(scene.render.resolution_x, scene.render.resolution_y,
 scene.render.resolution_percentage) = original_resolution
subdivision.levels = 1
bpy.context.preferences.filepaths.save_version = 0
controls.apply(np.zeros(len(definitions)))
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT / "Prepared body.blend"))
controls.apply(candidate)
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT / "Zoth body and head proportions.blend"))

metrics = []
for view in VIEWS:
    for label, rows in (("Crown samples", crown_rows),
                        ("Eye and nose landmarks", [r for r in point_rows if r["region"] in {"lid", "nose"}])):
        selected = [r for r in rows if r["view"] == view]
        metrics.append(dict(name=view, kind=label, unit="px",
                            initial=float(np.mean([error(r, initial_measure[r["id"]]) for r in selected])),
                            optimized=float(np.mean([error(r, final_measure[r["id"]]) for r in selected]))))
for row in observations:
    row["measurements"] = {"initial": initial_measure[row["id"]], "accepted_fit": final_measure[row["id"]]}

provenance = {key: dict(path=relative_artifact(OUTPUT, path), **fingerprint(path))
              for key, path in (("input_model", SOURCE), ("head_camera_model", DONOR),
                                ("head_landmarks", STUDY / "inspector.json"))}
provenance["targets"] = [dict(**fingerprint(path)) for path in target_files]
if REPLAY:
    provenance["preset"] = dict(path=relative_artifact(OUTPUT, PRESET), **fingerprint(PRESET))
summary = {"Initial objective": initial["value"], "Accepted objective": final["value"],
           "Evaluations": rec.evaluations, "Protected body max movement": body_change}
report = dict(summary=summary, parameters=controls.vector(candidate), validation=validation,
              body_crown=dict(initial=initial_body, accepted_fit=final_body, target=body_targets),
              head_metrics=metrics, head_cameras=output_cameras, registration_scale=scale,
              registration_rms=float(np.sqrt(np.mean(np.sum((a @ (scale * rotation).T + offset - b) ** 2, axis=1)))),
              provenance=provenance)
(OUTPUT / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
publish(OUTPUT, dict(
    schema_version=2, name="Zoth Full Body — Head Proportions" + (" (Release 1)" if REPLAY else ""),
    description="Skull-proportion pilot on the frozen body fit using Study 07 close-up landmarks.",
    status="Release 1 baseline" if REPLAY else "Proportion pilot",
    algorithm="Saved skull parameters on the accepted body" if REPLAY else "Bounded coordinate search on the evaluated posed mesh",
    references={v: relative_artifact(OUTPUT, STUDY / p) for v, p in archive["references"].items()},
    landmark_grid=list(GRID), states={
        "initial": rec.state(initial, "Body fit with generic head", blend="Prepared body.blend"),
        "accepted_fit": rec.state(final, "Head proportions", blend="Zoth body and head proportions.blend"),
    }, state_roles={"initial": "initial", "accepted_fit": "accepted_fit"}, default_state="accepted_fit",
    parameters=definitions, fixed_shape_keys=fixed, observations=observations, metrics=metrics,
    history_file="history.jsonl", raw_result="results.json", summary=summary, provenance=provenance,
    objective=dict(id="body-first-skull-proportions-v1", direction="minimize",
                   definition="Crown and eyelid landmark error in fixed registered head cameras, with a full-body crown term and weight regularization.",
                   components=[dict(id=key, unit="squared px loss") for key in final["components"]]),
    configuration={"objective_policy": POLICY, "head_cameras": output_cameras},
))
print(json.dumps(report, indent=2))
