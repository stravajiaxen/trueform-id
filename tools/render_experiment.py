"""Render retained experiment states without saving or changing their blends.

blender -b --python-exit-code 1 -P tools/render_experiment.py -- <run> [role ...]
Defaults to initial and accepted_fit. Each successfully rendered view is
published; existing declared renders are reused.
"""
import json
import sys
from pathlib import Path
import bpy

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from inspector.manifest import publish, validate

args=sys.argv[sys.argv.index('--')+1:]
folder=Path(args[0]).resolve()
folder.relative_to(root/'Blender')
manifest=json.loads((folder/'inspector.json').read_text())
validate(manifest)
assert manifest['schema_version']==2
preview='--preview' in args
roles=[a for a in args[1:] if a!='--preview'] or ['initial','accepted_fit']
for sid in dict.fromkeys(manifest['state_roles'].get(role,role) for role in roles):
    state=manifest['states'][sid]
    if not state.get('blend'):
        raise ValueError('No saved geometry for '+sid)
    blend=(folder/state['blend']).resolve()
    blend.relative_to(root/'Blender')
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    scene=bpy.context.scene
    render=manifest['provenance']['render']
    assert [scene.render.resolution_x,scene.render.resolution_y]==render['resolution']
    assert scene.render.resolution_percentage==render['percentage']
    assert [scene.render.pixel_aspect_x,scene.render.pixel_aspect_y]==render['pixel_aspect']
    if preview:
        scene.render.resolution_percentage=100
        state['render_resolution']=[scene.render.resolution_x,scene.render.resolution_y]
    else:
        state['render_resolution']=[int(scene.render.resolution_x*scene.render.resolution_percentage/100),int(scene.render.resolution_y*scene.render.resolution_percentage/100)]
    # Current orbital adapter supplies shape-key bindings; later model families
    # can provide their own verification without changing the manifest format.
    keys=scene.objects['Zoth MPFB'].data.shape_keys.key_blocks
    for p in manifest['parameters']:
        value=state['parameters'][p['id']]
        for sign,names in p['bindings'].items():
            expected=max(0.,value if sign=='positive' else -value)
            for name in names:
                assert abs(keys[name].value-expected)<1e-5,(sid,name)
    for name,value in manifest.get('fixed_shape_keys',{}).items():
        assert abs(keys[name].value-value)<1e-5,(sid,name)
    scene.render.use_persistent_data=True
    renders=state.setdefault('renders',{})
    for view in manifest['references']:
        if view in renders and (folder/renders[view]).is_file():
            continue
        path=folder/(sid+'-'+view+'.png')
        if path.exists(): raise ValueError('Undeclared render exists; refusing overwrite: '+str(path))
        scene.camera=scene.objects[view]
        camera=manifest['provenance']['cameras'][view]
        assert all(abs(a-b)<1e-6 for row,ref in zip(scene.camera.matrix_world,camera['matrix_world']) for a,b in zip(row,ref))
        assert scene.camera.data.type==camera['projection']
        assert all(abs(getattr(scene.camera.data,k)-camera[k])<1e-6 for k in ('ortho_scale','shift_x','shift_y'))
        scene.render.image_settings.file_format='PNG'
        scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        if not path.is_file(): raise ValueError('Render unavailable: '+str(path))
        renders[view]=path.name
        publish(folder,manifest,artifact_root=root/'Blender')
