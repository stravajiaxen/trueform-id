"""Low-relief beard material on the solid jaw for the surface-beard review."""
import bpy
import numpy as np

# At the scene's 0.02 meter unit scale, this cap is 0.5 mm of shader relief.
# The normalized beard_chin_length control cannot extend the head silhouette.
MAX_BEARD_RELIEF = .025


def install_surface_beard(head, parameters):
    points = np.array([tuple(head.matrix_world @ vertex.co) for vertex in head.data.vertices])
    x, y, z = points.T
    lateral = abs(x)
    def falloff(value):
        t = np.clip(value, 0, 1)
        return t*t*(3-2*t)

    # Cheek hairline rises beside the ear, then follows the lower jaw forward.
    forward = falloff((-.22-y)/.76)
    side_top = 2.49-.68*forward
    sides = falloff((side_top-z)/.12)
    sides *= falloff((lateral-.59)/.19) * falloff((.05-y)/.16)
    sides *= falloff((z-1.26)/.19)
    # Continuity around the chin, with a feathered transition into bare skin.
    chin_top = 1.75+.10*falloff((lateral-.32)/.35)
    chin = falloff((chin_top-z)/.13) * falloff((-.53-y)/.28)
    chin *= falloff((z-1.20)/.16)
    mask = np.maximum(sides, chin)

    attr = head.data.attributes.new('Beard coverage', 'FLOAT', 'POINT')
    attr.data.foreach_set('value', mask)
    length = float(np.clip(parameters.get('beard_chin_length', 0.),0.,1.))
    relief = .004 + (MAX_BEARD_RELIEF-.004)*length
    head['Beard relief maximum (Blender units)'] = MAX_BEARD_RELIEF
    head['Beard relief (Blender units)'] = relief
    original = []
    for index, skin in enumerate(head.data.materials):
        if skin is None or not skin.use_nodes:
            continue
        original.append((index, skin))
        material = skin.copy()
        material.name = 'Skin with close-cropped beard texture'
        if material.node_tree.nodes.get('Principled BSDF') is None:
            continue
        nodes = material.node_tree.nodes
        links = material.node_tree.links
        shader = nodes['Principled BSDF']
        attr = nodes.new('ShaderNodeAttribute')
        attr.attribute_name = 'Beard coverage'
        texture = nodes.new('ShaderNodeTexCoord')
        stretched = nodes.new('ShaderNodeVectorMath')
        stretched.operation = 'MULTIPLY'
        stretched.inputs[1].default_value = (2.9,2.9,.72)
        links.new(texture.outputs['Object'],stretched.inputs[0])
        noise = nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 56
        noise.inputs['Detail'].default_value = 2.1
        links.new(stretched.outputs['Vector'],noise.inputs['Vector'])
        tones = nodes.new('ShaderNodeValToRGB')
        tones.color_ramp.elements[0].position = .22
        tones.color_ramp.elements[0].color = (.025,.017,.012,1)
        tones.color_ramp.elements[1].position = .76
        tones.color_ramp.elements[1].color = (.10,.064,.036,1)
        links.new(noise.outputs['Fac'],tones.inputs[0])
        blend = nodes.new('ShaderNodeMixRGB')
        blend.inputs[1].default_value = shader.inputs['Base Color'].default_value
        links.new(attr.outputs['Fac'],blend.inputs[0])
        links.new(tones.outputs['Color'],blend.inputs[2])
        links.new(blend.outputs[0],shader.inputs['Base Color'])
        bump = nodes.new('ShaderNodeBump')
        bump.inputs['Distance'].default_value = relief
        links.new(attr.outputs['Fac'],bump.inputs['Strength'])
        links.new(noise.outputs['Fac'],bump.inputs['Height'])
        links.new(bump.outputs['Normal'],shader.inputs['Normal'])
        head.data.materials[index] = material
    return original
