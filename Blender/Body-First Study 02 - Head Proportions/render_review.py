"""Render the saved head states without changing their Blender files."""

import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from inspector.manifest import publish
from parameters import ShapeKeyBindings

folder = Path(sys.argv[-1]).resolve()
manifest = json.loads((folder / "inspector.json").read_text(encoding="utf-8"))
for state_id, state in manifest["states"].items():
    bpy.ops.wm.open_mainfile(filepath=str(folder / state["blend"]), use_scripts=False)
    scene = bpy.context.scene
    skin = scene.objects["Body-first MPFB base"]
    controls = ShapeKeyBindings(manifest["parameters"], skin.data.shape_keys.key_blocks)
    controls.verify(state["parameters"], manifest["fixed_shape_keys"])
    clay = bpy.data.materials.new("Head review clay")
    clay.use_nodes = True
    shader = clay.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (.38, .29, .23, 1)
    shader.inputs["Roughness"].default_value = .72
    scene.view_layers[0].material_override = clay
    for poly in skin.data.polygons:
        poly.use_smooth = True

    scene.render.engine = "CYCLES"
    scene.cycles.samples = 14
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = manifest["landmark_grid"]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.world = bpy.data.worlds.new("Head review background")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.20, .20, .20, 1)
    center = Vector((0, 0, 1.62))
    for name, offset, energy, size in (
        ("Key", (-.38, -.45, .45), 29, .55),
        ("Fill", (.42, -.25, .08), 14, .55),
        ("Rim", (.20, .42, .35), 25, .45),
    ):
        lamp = bpy.data.lights.new(name, "AREA")
        lamp.energy, lamp.shape, lamp.size = energy, "DISK", size
        obj = bpy.data.objects.new(name, lamp)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(offset)
        obj.rotation_euler = (center - obj.location).to_track_quat("-Z", "Y").to_euler()
    for view in manifest["references"]:
        camera = scene.objects[f"Head close-up · {view}"]
        scene.camera = camera
        filename = f"{state_id}-{view}.png"
        scene.render.filepath = str(folder / filename)
        bpy.ops.render.render(write_still=True)
        state.setdefault("renders", {})[view] = filename

publish(folder, manifest)
