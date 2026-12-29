"""Build the head-only print mesh from the open, finalized Study 07 scene."""

from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HEIGHT_MM = 101.6
NECK_CUT = 1.64
NECK_BASE = 0.55
VOXEL_MM = 0.32
BEARD_GRID = 0.010


def clip_and_cap(mesh, height, flat_finish=False, extension_base=None):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.bisect_plane(
        bm, geom=[*bm.verts, *bm.edges, *bm.faces],
        dist=0.000001, plane_co=(0, 0, height), plane_no=(0, 0, 1),
        clear_inner=True,
    )
    if flat_finish:
        bmesh.ops.dissolve_degenerate(bm, dist=0.00005, edges=list(bm.edges))
    rim = [edge for edge in bm.edges if edge.is_boundary
           and all(abs(v.co.z - height) < 0.0001 for v in edge.verts)]
    if extension_base is not None:
        boundary = {v for edge in rim for v in edge.verts}
        center = sum((v.co for v in boundary), Vector()) / len(boundary)
        bottom = {}
        for vertex in boundary:
            co = center.lerp(vertex.co, 0.93)
            co.z = extension_base
            bottom[vertex] = bm.verts.new(co)
        new_rim = []
        for edge in rim:
            a, b = edge.verts
            bm.faces.new((a, b, bottom[b], bottom[a]))
            new_rim.append(bm.edges.get((bottom[a], bottom[b])))
        rim = new_rim
    if flat_finish:
        boundary = {v for edge in rim for v in edge.verts}
        for vertex in boundary:
            vertex.co.z = height
        center = sum((v.co for v in boundary), Vector()) / len(boundary)
        ordered = sorted(boundary, key=lambda v: np.arctan2(v.co.y - center.y,
                                                              v.co.x - center.x))
        pairs = {frozenset(edge.verts) for edge in rim}
        assert len(pairs) == len(ordered) and all(
            frozenset((a, b)) in pairs for a, b in zip(ordered, ordered[1:] + ordered[:1])
        ), "The flat neck cut is not a single star-shaped section"
        hub = bm.verts.new(center)
        for edge in rim:
            bm.faces.new((*edge.verts, hub))
    else:
        bmesh.ops.holes_fill(bm, edges=rim)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()


def beard_surface(beard):
    # The densest part of the original groom defines the printable envelope.
    # Sum nearby strand samples so isolated flyaways do not become shells.
    position = beard.data.attributes["position"].data
    points = np.empty((len(position), 3), dtype=np.float32)
    position.foreach_get("vector", points.ravel())
    transform = np.asarray(beard.matrix_world)
    points = points @ transform[:3, :3].T + transform[:3, 3]
    origin = points.min(axis=0) - 7 * BEARD_GRID
    cells = np.rint((points - origin) / BEARD_GRID).astype(int)
    density = np.zeros(tuple(cells.max(axis=0) + 8), dtype=np.int32)
    np.add.at(density, tuple(cells.T), 1)
    for axis in range(3):
        density = sum(np.roll(density, step, axis=axis) for step in range(-2, 3))
    solid = density >= 20
    for axis in range(3):
        solid = np.logical_or.reduce([np.roll(solid, step, axis=axis) for step in range(-2, 3)])
    for axis in range(3):
        solid = np.logical_and.reduce([np.roll(solid, step, axis=axis) for step in range(-2, 3)])

    corners_by_direction = (
        (0, -1, ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))),
        (0, 1, ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))),
        (1, -1, ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
        (1, 1, ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0))),
        (2, -1, ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0))),
        (2, 1, ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))),
    )
    indices = {}
    faces = []
    for axis, direction, corners in corners_by_direction:
        for x, y, z in np.argwhere(solid & ~np.roll(solid, -direction, axis=axis)):
            faces.append([indices.setdefault((x+a, y+b, z+c), len(indices))
                          for a, b, c in corners])
    points = origin + (np.asarray(list(indices)) - 0.5) * BEARD_GRID
    return points, faces


def make_mesh(scene, name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def keep_largest_shell(bm):
    unseen = set(bm.verts)
    components = []
    while unseen:
        seed = unseen.pop()
        stack = [seed]
        component = [seed]
        while stack:
            vertex = stack.pop()
            for edge in vertex.link_edges:
                neighbor = edge.other_vert(vertex)
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    stack.append(neighbor)
                    component.append(neighbor)
        components.append(component)
    components.sort(key=len, reverse=True)
    print("Shell sizes before cleanup:", [len(component) for component in components], flush=True)
    bmesh.ops.delete(bm, geom=[v for part in components[1:] for v in part], context='VERTS')


def repair_crossings(bm):
    bm.verts.index_update()
    verts = list(bm.verts)
    # The cap is a coplanar fan with radial order checked at construction.
    faces = [tuple(v.index for v in face.verts) for face in bm.faces
             if any(v.co.z > 0.00001 for v in face.verts)]
    for attempt in range(12):
        tree = BVHTree.FromPolygons([v.co for v in verts], faces, all_triangles=True)
        hits = [(a, b) for a, b in tree.overlap(tree)
                if a < b and set(faces[a]).isdisjoint(faces[b])]
        print(f"Triangle intersections after {attempt} local repair passes: {len(hits)}",
              flush=True)
        if not hits:
            return
        affected = {verts[i] for pair in hits for fi in pair for i in faces[fi]}
        neighbors = {edge.other_vert(v) for v in affected for edge in v.link_edges}
        region = [v for v in affected | neighbors if v.co.z > 0.01]
        for _ in range(3):
            bmesh.ops.smooth_vert(bm, verts=region, factor=0.5,
                                  use_axis_x=True, use_axis_y=True, use_axis_z=True)
    raise ValueError("Non-adjacent triangle intersections remain after repair")


def main():
    destination = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    source = Path(bpy.data.filepath)
    blend_path = destination / "Zoth Study 07 - Head Print.blend"
    stl_path = destination / "Zoth Study 07 - Head Print.stl"
    if blend_path.exists() or stl_path.exists():
        raise FileExistsError("Use an output folder without an existing print variant.")
    destination.mkdir(parents=True, exist_ok=True)
    source_scene = bpy.context.scene
    head = source_scene.objects["Zoth MPFB"]
    subdivision = head.modifiers["Review subdivision"]
    subdivision.levels = subdivision.render_levels
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()

    scene = bpy.data.scenes.new("Zoth | Study 07 head print")
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 0.001
    scene.unit_settings.length_unit = 'MILLIMETERS'
    parts = []
    for name in ("Zoth MPFB", "Preview eye", "Preview eye.001",
                 "Mandibular tusk.R", "Mandibular tusk.L"):
        evaluated = source_scene.objects[name].evaluated_get(depsgraph)
        mesh = bpy.data.meshes.new_from_object(evaluated)
        mesh.transform(evaluated.matrix_world)
        if name == "Zoth MPFB":
            clip_and_cap(mesh, NECK_CUT, extension_base=NECK_BASE)
        obj = bpy.data.objects.new(name + " | baked", mesh)
        scene.collection.objects.link(obj)
        parts.append(obj)
    points, faces = beard_surface(source_scene.objects["Zoth | beard"])
    parts.append(make_mesh(scene, "Solid beard envelope", points, faces))

    bpy.context.window.scene = scene
    scale = HEIGHT_MM / (max(v.co.z for v in parts[0].data.vertices) - NECK_BASE)
    for part in parts:
        for vertex in part.data.vertices:
            vertex.co.z -= NECK_BASE
            vertex.co *= scale
        part.select_set(True)
    obj = parts[0]
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.join()
    obj.name = "Zoth | solid head print"
    obj.data.remesh_voxel_size = VOXEL_MM
    obj.data.use_remesh_preserve_volume = True
    bpy.ops.object.voxel_remesh()
    print("Voxel remesh complete", flush=True)

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    keep_largest_shell(bm)
    for _ in range(4):
        bmesh.ops.smooth_vert(bm, verts=list(bm.verts), factor=0.35,
                              use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(obj.data)
    bm.free()
    # Rebuild the surface after smoothing narrow creases between beard clumps.
    obj.data.remesh_voxel_size = VOXEL_MM
    bpy.ops.object.voxel_remesh()
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    keep_largest_shell(bm)
    bm.to_mesh(obj.data)
    bm.free()
    # Cut above the remeshed edge to restore a planar seating face.
    finish_cut = 0.90
    clip_and_cap(obj.data, finish_cut, flat_finish=True)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for vertex in bm.verts:
        vertex.co.z -= finish_cut
    top = max(v.co.z for v in bm.verts)
    for vertex in bm.verts:
        vertex.co *= HEIGHT_MM / top
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    repair_crossings(bm)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    assert all(v.is_manifold for v in bm.verts)
    assert all(f.calc_area() > 1e-9 for f in bm.faces)
    volume = bm.calc_volume(signed=True)
    assert volume > 0
    bm.verts.index_update()
    points = [v.co.copy() for v in bm.verts]
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    print(f"{len(points)} vertices, {len(faces)} triangles, volume {volume:.2f} mm³", flush=True)
    print("Envelope (mm):", [round(max(v[i] for v in points) - min(v[i] for v in points), 3)
                              for i in range(3)], flush=True)
    bm.to_mesh(obj.data)
    bm.free()
    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    obj["Source"] = source.name
    obj["Print height mm"] = HEIGHT_MM
    obj["Voxel size mm"] = VOXEL_MM
    bpy.ops.wm.stl_export(filepath=str(stl_path), export_selected_objects=True,
                         apply_modifiers=True, use_scene_unit=False,
                         forward_axis='Y', up_axis='Z')
    bpy.data.scenes.remove(source_scene)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))


if __name__ == "__main__":
    main()
