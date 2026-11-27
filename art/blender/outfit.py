"""Garments for MPFB characters: split the stock MakeHuman clothes into pieces, reshape them into period clothes and
give them photo materials. Everything here is plain mesh work and CPU rendering."""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector

TEXTURES = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures', 'ambientcg'))


def select_only(obj):
    for other in bpy.context.view_layer.objects:
        other.select_set(other == obj)
    bpy.context.view_layer.objects.active = obj


def uv_islands(mesh):
    """Faces grouped by connected UVs: separate cloth panels, even where the mesh itself is joined."""
    uv = mesh.loops.layers.uv.active
    parent = list(range(len(mesh.faces)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    mesh.faces.ensure_lookup_table()
    for edge in mesh.edges:
        faces = edge.link_faces
        if len(faces) != 2:
            continue
        a, b = faces

        def uvs(face):
            return {l.vert.index: tuple(round(c, 5) for c in l[uv].uv) for l in face.loops if l.vert in edge.verts}
        if uvs(a) == uvs(b):
            parent[find(a.index)] = find(b.index)
    groups = {}
    for face in mesh.faces:
        groups.setdefault(find(face.index), []).append(face.index)
    return list(groups.values())


def island_colors(obj, image):
    """Mean texture colour of each UV island, sampled at the face centres."""
    width, height = image.size
    pixels = np.array(image.pixels[:], dtype=np.float32).reshape(height, width, 4)
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    uv = mesh.loops.layers.uv.active
    mesh.faces.ensure_lookup_table()
    found = []
    for island in uv_islands(mesh):
        samples = []
        for i in island:
            face = mesh.faces[i]
            u = sum(l[uv].uv.x for l in face.loops) / len(face.loops)
            v = sum(l[uv].uv.y for l in face.loops) / len(face.loops)
            samples.append(pixels[min(height - 1, int(v * height)) % height, min(width - 1, int(u * width)) % width, :3])
        samples = np.array(samples)
        found.append((island, samples.mean(axis=0), samples.std(axis=0).mean()))
    mesh.free()
    return found


def separate(obj, faces, name):
    """Moves the given faces into a new object of their own (same modifiers, weights and parent)."""
    select_only(obj)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.object.mode_set(mode='OBJECT')
    chosen = set(faces)
    for poly in obj.data.polygons:
        poly.select = poly.index in chosen
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.separate(type='SELECTED')
    bpy.ops.object.mode_set(mode='OBJECT')
    new = [o for o in bpy.context.selected_objects if o != obj][0]
    new.name = new.data.name = name
    return new


def extend_hem(obj, z_hem, x_limit, z_bottom, rings, flare, centre=(0.0, 0.0)):
    """Drops the jacket hem to make a long coat: the bottom edge is extruded down in rings, flaring out from the hips.
    Returns the new verts by ring, for weighting and pinning."""
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    hem = [e for e in mesh.edges if e.is_boundary and all(v.co.z < z_hem and abs(v.co.x) < x_limit for v in e.verts)
           and abs((e.verts[0].co - e.verts[1].co).normalized().z) < .6]
    ring_verts = {v for e in hem for v in e.verts}
    origin = {v: v.co.copy() for v in ring_verts}
    edges, cx, cy, made_rings = hem, centre[0], centre[1], []
    for ring in range(1, rings + 1):
        t = ring / rings
        made = bmesh.ops.extrude_edge_only(mesh, edges=edges)['geom']
        new_verts = {g for g in made if isinstance(g, bmesh.types.BMVert)}
        edges = [g for g in made if isinstance(g, bmesh.types.BMEdge) and all(v in new_verts for v in g.verts)]
        for v in new_verts:
            source = next(o for e in v.link_edges for o in e.verts if o in ring_verts)
            origin[v] = start = origin[source]
            out = 1 + flare * t * t ** .5
            v.co = Vector((cx + (start.x - cx) * out, cy + (start.y - cy) * out, start.z + (z_bottom - start.z) * t))
        ring_verts = new_verts
        made_rings.append([v.index for v in new_verts])
    mesh.verts.index_update()
    made_rings = [[v.index for v in mesh.verts if v.index in set(r)] for r in made_rings]
    mesh.to_mesh(obj.data)
    mesh.free()
    obj.data.update()
    return len(hem)


def shell(obj, faces, offset, name, scale=1.0):
    """A copy of some faces pushed out along their normals: cuffs, boot shafts, a waistcoat over the shirt."""
    select_only(obj)
    data = obj.data.copy()
    copy = obj.copy()
    copy.data = data
    copy.name = data.name = name
    bpy.context.collection.objects.link(copy)
    mesh = bmesh.new()
    mesh.from_mesh(data)
    keep = set(faces)
    mesh.faces.ensure_lookup_table()
    bmesh.ops.delete(mesh, geom=[f for f in mesh.faces if f.index not in keep], context='FACES')
    mesh.normal_update()
    for v in mesh.verts:
        v.co += v.normal * (offset(v.co, v.normal) if callable(offset) else offset)
    mesh.to_mesh(data)
    mesh.free()
    return copy


def photo_material(name, asset, tint=(1, 1, 1), scale=4.0, roughness=1.0, normal=1.0):
    """A CC0 photo material, box-projected in object space so every garment has the same weave size."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    bsdf = nodes['Principled BSDF']
    coords = nodes.new('ShaderNodeTexCoord')
    mapping = nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (scale, scale, scale)
    links.new(coords.outputs['Object'], mapping.inputs['Vector'])

    def image(kind, colour):
        path = os.path.join(TEXTURES, asset, f'{asset}_1K-JPG_{kind}.jpg')
        if not os.path.exists(path):
            return None
        node = nodes.new('ShaderNodeTexImage')
        node.image = bpy.data.images.load(path, check_existing=True)
        node.image.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
        node.projection = 'BOX'
        node.projection_blend = .25
        links.new(mapping.outputs['Vector'], node.inputs['Vector'])
        return node
    colour = image('Color', True)
    multiply = nodes.new('ShaderNodeMix')
    multiply.data_type = 'RGBA'
    multiply.blend_type = 'MULTIPLY'
    multiply.inputs['Factor'].default_value = 1.0
    multiply.inputs[7].default_value = (*tint, 1)
    links.new(colour.outputs['Color'], multiply.inputs[6])
    ao = image('AmbientOcclusion', False)
    if ao:
        darken = nodes.new('ShaderNodeMix')
        darken.data_type = 'RGBA'
        darken.blend_type = 'MULTIPLY'
        darken.inputs['Factor'].default_value = .6
        links.new(multiply.outputs[2], darken.inputs[6])
        links.new(ao.outputs['Color'], darken.inputs[7])
        links.new(darken.outputs[2], bsdf.inputs['Base Color'])
    else:
        links.new(multiply.outputs[2], bsdf.inputs['Base Color'])
    rough = image('Roughness', False)
    if rough:
        gain = nodes.new('ShaderNodeMath')
        gain.operation = 'MULTIPLY'
        gain.use_clamp = True
        gain.inputs[1].default_value = roughness
        links.new(rough.outputs['Color'], gain.inputs[0])
        links.new(gain.outputs[0], bsdf.inputs['Roughness'])
    bump = image('NormalGL', False)
    if bump:
        normal_map = nodes.new('ShaderNodeNormalMap')
        normal_map.inputs['Strength'].default_value = normal
        links.new(bump.outputs['Color'], normal_map.inputs['Color'])
        links.new(normal_map.outputs['Normal'], bsdf.inputs['Normal'])
    material['photo'] = asset
    return material


def set_material(obj, material, faces=None):
    if faces is None:
        obj.data.materials.clear()
        obj.data.materials.append(material)
        return
    if material.name not in obj.data.materials:
        obj.data.materials.append(material)
    slot = list(obj.data.materials).index(material)
    chosen = set(faces)
    for poly in obj.data.polygons:
        if poly.index in chosen:
            poly.material_index = slot


def ray_y(obj, x, z):
    """Where the surface of obj is, seen from the front (−y) at (x, z)."""
    inverse = obj.matrix_world.inverted()
    hit, location, *_ = obj.ray_cast(inverse @ Vector((x, -2, z)), (inverse.to_3x3() @ Vector((0, 1, 0))).normalized())
    return (obj.matrix_world @ location).y if hit else None


def bind(obj, rig, bone):
    """Rigid to one bone: small props on clothes (buttons, the cravat knot)."""
    obj.vertex_groups.clear()
    group = obj.vertex_groups.new(name=bone)
    group.add(range(len(obj.data.vertices)), 1.0, 'REPLACE')
    obj.parent = rig
    modifier = obj.modifiers.new('rig', 'ARMATURE')
    modifier.object = rig


def delete_hidden(body, groups, threshold=.5, keep=None):
    """Removes body faces the clothes cover: they never show and they poke through when the body bends. `keep(co)`
    spares vertices whose cut edge would show (the neck above a loose collar)."""
    indices = [body.vertex_groups[g].index for g in groups if g in body.vertex_groups]
    mesh = bmesh.new()
    mesh.from_mesh(body.data)
    layer = mesh.verts.layers.deform.verify()
    hidden = [v for v in mesh.verts if any(v[layer].get(i, 0) > threshold for i in indices) and not (keep and keep(v.co))]
    bmesh.ops.delete(mesh, geom=hidden, context='VERTS')
    mesh.to_mesh(body.data)
    mesh.free()
    return len(hidden)


def cross_section(obj, z, x_side=None, band=.012):
    """Centre and half-widths of a mesh's slice at height z (one leg when x_side is ±1)."""
    points = [obj.matrix_world @ v.co for v in obj.data.vertices]
    points = [p for p in points if abs(p.z - z) < band and (x_side is None or p.x * x_side > 0)]
    if not points:
        return None
    xs, ys = [p.x for p in points], [p.y for p in points]
    return Vector(((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, z)), (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2


def loft(name, rings, sides=14, cap_bottom=False):
    """A tube through (centre, rx, ry) rings, bottom to top: boot shafts, sleeves, anything round."""
    mesh = bmesh.new()
    loops = []
    for centre, rx, ry in rings:
        loops.append([mesh.verts.new(centre + Vector((math.cos(a) * rx, math.sin(a) * ry, 0)))
                      for a in (2 * math.pi * i / sides for i in range(sides))])
    for lower, upper in zip(loops, loops[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            mesh.faces.new((lower[i], lower[j], upper[j], upper[i]))
    if cap_bottom:
        mesh.faces.new(list(reversed(loops[0])))
    mesh.normal_update()
    data = bpy.data.meshes.new(name)
    mesh.to_mesh(data)
    mesh.free()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return obj


def bind_by_height(obj, rig, bones_by_z):
    """Weights along height between bones: [(z, bone), ...] low to high, blended linearly between neighbours."""
    obj.vertex_groups.clear()
    groups = {bone: obj.vertex_groups.new(name=bone) for _, bone in bones_by_z}
    for v in obj.data.vertices:
        z = (obj.matrix_world @ v.co).z
        if z <= bones_by_z[0][0]:
            groups[bones_by_z[0][1]].add([v.index], 1.0, 'REPLACE')
            continue
        if z >= bones_by_z[-1][0]:
            groups[bones_by_z[-1][1]].add([v.index], 1.0, 'REPLACE')
            continue
        for (z0, b0), (z1, b1) in zip(bones_by_z, bones_by_z[1:]):
            if z0 <= z <= z1:
                t = (z - z0) / (z1 - z0)
                groups[b0].add([v.index], 1 - t, 'ADD')
                groups[b1].add([v.index], t, 'ADD')
                break
    obj.parent = rig
    modifier = obj.modifiers.new('rig', 'ARMATURE')
    modifier.object = rig


def world_bvh(obj):
    """A BVH of obj in world space (for clearance and placement rays)."""
    from mathutils.bvhtree import BVHTree
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    mesh.transform(obj.matrix_world)
    tree = BVHTree.FromBMesh(mesh)
    mesh.free()
    return tree


def on_surface(tree, x, z, from_back=False):
    """(point, normal) where a ray along y from the front (or back) first meets the surface at (x, z)."""
    start, ray = (Vector((x, 2, z)), Vector((0, -1, 0))) if from_back else (Vector((x, -2, z)), Vector((0, 1, 0)))
    hit, normal, _, _ = tree.ray_cast(start, ray)
    if hit is None:
        return None, None
    return hit, (-normal if normal.dot(ray) > 0 else normal)   # toward the side the ray came from, whatever the winding


def boundary_verts(mesh, test):
    return [v for v in mesh.verts if v.is_boundary and test(v.co)]


def add_wear(material, hem_z=None, dirt=(.035, .026, .018), dirt_amount=.55, scuff=1.35, scuff_amount=.3, scale=7.0):
    """Grime toward the hem and lighter worn patches, after the base colour: both get baked into the atlas."""
    nodes, links = material.node_tree.nodes, material.node_tree.links
    bsdf = nodes['Principled BSDF']
    source = bsdf.inputs['Base Color'].links[0].from_socket
    geometry = nodes.new('ShaderNodeNewGeometry')

    def noise(size, low, high):
        tex = nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = size
        tex.inputs['Detail'].default_value = 6
        links.new(geometry.outputs['Position'], tex.inputs['Vector'])
        ramp = nodes.new('ShaderNodeMapRange')
        ramp.inputs['From Min'].default_value, ramp.inputs['From Max'].default_value = low, high
        links.new(tex.outputs['Fac'], ramp.inputs['Value'])
        return ramp.outputs['Result']

    def multiply(a, b):
        m = nodes.new('ShaderNodeMath')
        m.operation = 'MULTIPLY'
        links.new(a, m.inputs[0])
        if isinstance(b, float):
            m.inputs[1].default_value = b
        else:
            links.new(b, m.inputs[1])
        return m.outputs[0]

    def mix(colour, factor, other):
        m = nodes.new('ShaderNodeMix')
        m.data_type = 'RGBA'
        links.new(factor, m.inputs['Factor'])
        links.new(colour, m.inputs[6])
        if isinstance(other, tuple):
            m.inputs[7].default_value = (*other, 1)
        else:
            links.new(other, m.inputs[7])
        return m.outputs[2]

    out = source
    if scuff_amount:
        lighter = nodes.new('ShaderNodeVectorMath')
        lighter.operation = 'SCALE'
        lighter.inputs['Scale'].default_value = scuff
        links.new(source, lighter.inputs[0])
        out = mix(out, multiply(noise(scale * 3.5, .55, .75), scuff_amount), lighter.outputs[0])
    if hem_z is not None:
        split = nodes.new('ShaderNodeSeparateXYZ')
        links.new(geometry.outputs['Position'], split.inputs[0])
        height = nodes.new('ShaderNodeMapRange')
        height.inputs['From Min'].default_value, height.inputs['From Max'].default_value = hem_z, hem_z + .4
        height.inputs['To Min'].default_value, height.inputs['To Max'].default_value = 1, 0
        links.new(split.outputs['Z'], height.inputs['Value'])
        out = mix(out, multiply(multiply(height.outputs['Result'], noise(scale, .3, .7)), dirt_amount), dirt)
    links.new(out, bsdf.inputs['Base Color'])
