"""Characters on a MakeHuman body (MPFB2), in place of bodies lofted from tables in character.py. MPFB gives the anatomy;
this module shapes it from a spec, dresses it and fits it to the game's rig. CPU only: nothing here needs a GPU."""
import json
import math
import os
import time

import bpy
from mathutils import Matrix, Vector

from bl_ext.blender_org.mpfb.services.humanservice import HumanService
from bl_ext.blender_org.mpfb.services.locationservice import LocationService
from bl_ext.blender_org.mpfb.services.targetservice import TargetService

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
USER_DATA = LocationService.get_user_data()


def empty_scene():
    """kit.reset_scene() loads factory settings, which unloads MPFB, so clear the file instead."""
    bpy.ops.wm.read_homefile(use_empty=True, load_ui=False)


def age_value(years):
    """MPFB's age slider: 0 is 1 year, .1875 is 11, .5 is 25, 1 is 90."""
    if years <= 11:
        return (years - 1) / 10 * .1875
    if years <= 25:
        return .1875 + (years - 11) / 14 * .3125
    return .5 + (years - 25) / 65 * .5


def make_body(spec):
    macros = TargetService.get_default_macro_info_dict()
    macros.update({k: spec[k] for k in ('gender', 'muscle', 'weight', 'proportions', 'height') if k in spec})
    macros['age'] = age_value(spec['age'])
    macros['race'] = spec['race']
    body = HumanService.create_human(macro_detail_dict=macros)
    body.name = f"{spec['name']}_body"
    for target, weight in spec.get('targets', {}).items():
        path = TargetService.target_full_path(target)
        assert path, f'no MPFB target {target}'
        TargetService.load_target(body, path, weight=weight)
    return body


def scale_to(body, head_top):
    """Scales the body so the crown sits at the game rig's height, and applies it, before anything is fitted to it."""
    factor = head_top / top_of_head(body)
    body.scale = [s * factor for s in body.scale]
    bpy.context.view_layer.objects.active = body
    for obj in bpy.context.view_layer.objects:
        obj.select_set(obj == body)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return factor


ASSET_TYPES = {'eyes': 'Eyes', 'eyebrows': 'Eyebrows', 'eyelashes': 'Eyelashes', 'hair': 'Hair', 'clothes': 'Clothes'}


def add_parts(body, spec):
    """Skin, then the separate meshes MPFB fits to the face (eyes, brows, lashes, hair), rigged to the body's rig."""
    HumanService.set_character_skin(os.path.join(USER_DATA, 'skins', spec['skin'], spec['skin'] + '.mhmat'), body, skin_type='ENHANCED_SSS')
    parts = {}
    wanted = [(kind, spec[kind]) for kind in ('eyes', 'eyebrows', 'eyelashes', 'hair') if spec.get(kind)]
    wanted += [('clothes', name) for name in spec.get('clothes', ())]
    for kind, name in wanted:
        folder = os.path.join(USER_DATA, kind, name)
        mhclo = next(os.path.join(folder, f) for f in os.listdir(folder) if f.endswith('.mhclo'))
        parts[name if kind == 'clothes' else kind] = HumanService.add_mhclo_asset(mhclo, body, asset_type=ASSET_TYPES[kind], subdiv_levels=0, set_up_rigging=True)
    if spec.get('eye_color') and 'eyes' in parts:
        image = bpy.data.images.load(os.path.join(USER_DATA, 'eyes', 'materials', spec['eye_color'] + '_eye.png'))
        for node in parts['eyes'].active_material.node_tree.nodes:
            if node.type == 'TEX_IMAGE' and node.image and node.image.name.endswith('_eye.png'):
                node.image = image
    return parts


def update():
    bpy.context.view_layer.update()


def aim(bone, direction):
    """Turns a pose bone to point along `direction` (armature space) by the smallest turn, so the limb doesn't twist."""
    current = bone.matrix.to_3x3()
    turned = current.col[1].normalized().rotation_difference(Vector(direction).normalized()) @ current.to_quaternion()
    bone.matrix = Matrix.Translation(bone.head.copy()) @ turned.to_matrix().to_4x4()
    update()


def roll(bone, across_now, across_wanted):
    """Turns a pose bone about its own length so a direction across it (e.g. index to little finger) matches."""
    axis = bone.matrix.to_3x3().col[1].normalized()
    flat = lambda v: (Vector(v) - axis * Vector(v).dot(axis)).normalized()
    turn = flat(across_now).rotation_difference(flat(across_wanted))
    bone.matrix = Matrix.Translation(bone.head.copy()) @ (turn @ bone.matrix.to_3x3().to_quaternion()).to_matrix().to_4x4()
    update()


def bake_rest(rig, meshes):
    """Makes the current pose the rest pose: shape keys mixed down, helpers deleted, armatures applied, rig rest reset."""
    for obj in meshes:
        bpy.context.view_layer.objects.active = obj
        for other in bpy.context.view_layer.objects:
            other.select_set(other == obj)
        if obj.data.shape_keys:
            bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
        for modifier in list(obj.modifiers):
            if modifier.type == 'MASK':
                obj.modifiers.remove(modifier)
        if 'body' in obj.vertex_groups and 'HelperGeometry' in obj.vertex_groups:
            keep = obj.vertex_groups['body'].index
            import bmesh
            mesh = bmesh.new()
            mesh.from_mesh(obj.data)
            layer = mesh.verts.layers.deform.verify()
            bmesh.ops.delete(mesh, geom=[v for v in mesh.verts if v[layer].get(keep, 0) < .5], context='VERTS')
            mesh.to_mesh(obj.data)
            mesh.free()
        for modifier in list(obj.modifiers):
            if modifier.type == 'ARMATURE':
                bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.context.view_layer.objects.active = rig
    for other in bpy.context.view_layer.objects:
        other.select_set(other == rig)
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    for obj in meshes:
        modifier = obj.modifiers.new('rig', 'ARMATURE')
        modifier.object = rig


def joints(body):
    """Where MPFB's joint markers sit once the shape keys are mixed, as {name: Vector}."""
    masks = [m for m in body.modifiers if m.type == 'MASK' and m.show_viewport]
    for mask in masks:   # helpers, and the verts clothes hide
        mask.show_viewport = False
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = body.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    found = {}
    for group in body.vertex_groups:
        if not group.name.startswith('joint-'):
            continue
        points = [mesh.vertices[v.index].co for v in body.data.vertices if any(g.group == group.index for g in v.groups)]
        if points:
            found[group.name[6:]] = sum(points, Vector()) / len(points)
    evaluated.to_mesh_clear()
    for mask in masks:
        mask.show_viewport = True
    return found


def top_of_head(body):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = body.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    body_group = body.vertex_groups['body'].index
    top = max(mesh.vertices[v.index].co.z for v in body.data.vertices if any(g.group == body_group and g.weight > .5 for g in v.groups))
    evaluated.to_mesh_clear()
    return top


class Log:
    """The pipeline log, one JSON record per step, in Rembrandt's job-log shape."""

    def __init__(self, name):
        self.path = os.path.join(ROOT, 'art', 'pipeline', 'logs', f'{name}.jsonl')
        self.t = time.time()

    def write(self, event, **data):
        now = time.time()
        record = {'ts': round(now, 3), 'event': event, 'seconds': round(now - self.t, 2), **data}
        self.t = now
        with open(self.path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(record, default=lambda v: [round(x, 4) for x in v] if isinstance(v, Vector) else str(v)) + '\n')
