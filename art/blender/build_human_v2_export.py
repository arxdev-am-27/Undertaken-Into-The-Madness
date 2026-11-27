"""Generic v2 stage 3 (from build_anselm_v2_export.py): decimation, the game rig and weights, the clothes baked to one atlas on CPU Cycles, simple
materials the game can show, the clips, and the export. Opens stage 2. CPU only.

Writes two files, so the budget question can be seen rather than argued:
  chr_<name>_v2.glb        the hero mesh
  chr_<name>_v2_lod6k.glb  the same model cut to the Art Bible's 6,000 triangles
Usage: blender -b --python build_human_v2_export.py -- <name>. cast_v2/<name>.py gives SCALE, HAIR_HEX, PALETTE
(keyed by the stage-2 material roles) and OUTFIT['hem'].
"""
import importlib
import math
import os
import sys

import bpy
import mathutils
import mathutils.kdtree
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit
from character import Cast, Model, add_actions, attach_cloak, attach_shovel
from human import ROOT, Log

NAME = sys.argv[sys.argv.index('--') + 1]
sys.path.insert(0, os.path.join(HERE, 'cast_v2'))
cfg = importlib.import_module(NAME)
STAGE2 = os.path.join(HERE, f'chr_{NAME}_v2_stage2.blend')
TEXTURES = os.path.join(ROOT, 'art', 'textures', f'{NAME}_v2')
ATLAS = 2048
BAKE_SAMPLES = 48
HAIR = cfg.HAIR_HEX     # brows and lashes: dark and light
# Collapse ratios per mesh for the hero cut; the face keeps the most.
DECIMATE = {f'{NAME}_body': .55, f'{NAME}_coat': .32, f'{NAME}_body.shoes01': .3,
            f'{NAME}_cuffs': .35, f'{NAME}_shirt': .6, f'{NAME}_trousers': .8}
CLOTHES = [f'{NAME}_{k}' for k in ('coat', 'cuffs', 'shirt', 'shirtfront', 'trousers', 'waistcoat', 'cravat', 'boots', 'body.shoes01', 'buttons', 'chain')]
LOD_TRIS = 5800
# Mean colour each photo material is matched to before baking: the old model's palette, a step lighter, since the
# baked shade darkens it again. The weave, folds and wear stay; only the overall colour is set.
PALETTE = {f'{NAME}_{role}': hex_ for role, hex_ in cfg.PALETTE.items()}

log = Log(f'{NAME}_v2')
bpy.ops.wm.open_mainfile(filepath=STAGE2)
os.makedirs(TEXTURES, exist_ok=True)
objects = bpy.data.objects
mpfb = objects[f'{NAME}_body.rig']
BROWS = next(n for n in objects.keys() if n.startswith(f'{NAME}_body.eyebrow'))     # eyebrow001 (men) / eyebrow010 (women)
LASHES = next(n for n in objects.keys() if n.startswith(f'{NAME}_body.eyelashes'))
CLOTHES = [n for n in CLOTHES if n in objects]   # boots, chain: only where the outfit has them
meshes = [o for o in objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
HERO = getattr(cfg, 'HOLDS_SHOVEL', False)
c = Cast(name=NAME, face_map=[], scale=getattr(cfg, 'SCALE', 1.0), holds_shovel=HERO, coat_hem=getattr(cfg, 'OUTFIT', {}).get('hem', .40))


def tris(obj):
    return kit.tri_count(obj)


def activate(obj):
    bpy.context.view_layer.objects.active = obj
    for other in bpy.context.view_layer.objects:
        other.select_set(other == obj)


def decimate(obj, ratio):
    activate(obj)
    cut = obj.modifiers.new('cut', 'DECIMATE')
    cut.ratio = ratio
    cut.use_symmetry = True
    cut.symmetry_axis = 'X'
    bpy.ops.object.modifier_move_to_index(modifier='cut', index=0)
    bpy.ops.object.modifier_apply(modifier='cut')


# 1. Decimate -------------------------------------------------------------------------------------------------------
before = {o.name: tris(o) for o in meshes}
for name, ratio in DECIMATE.items():
    if name in objects:   # dresses have no shirt or trousers
        decimate(objects[name], ratio)
after = {o.name: tris(o) for o in meshes}
log.write('decimate', method='collapse, x-symmetric', ratios=DECIMATE, before=sum(before.values()), after=sum(after.values()), per_mesh=after)
print('TRIS', sum(before.values()), '->', sum(after.values()), after)

# 2. The game rig, on MPFB's rest joints ----------------------------------------------------------------------------
B = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in mpfb.data.bones}
head_, tail_ = (lambda n: B[n][0]), (lambda n: B[n][1])
mean = lambda points: sum(points, Vector()) / len(points)
table = Model(c).bones()   # names, parents, the weapon and spring bones; the body's own bones are replaced below
place = {
    'hips': (head_('pelvis'), head_('spine_01')),
    'spine': (head_('spine_01'), head_('spine_02')),
    'chest': (head_('spine_02'), head_('neck_01')),
    'neck': (head_('neck_01'), head_('head')),
    'head': (head_('head'), tail_('head')),
}
for s, S in (('l', 'L'), ('r', 'R')):
    knuckles = mean([head_(f'{f}_01_{s}') for f in ('index', 'middle', 'ring', 'pinky')])
    middles = mean([head_(f'{f}_02_{s}') for f in ('index', 'middle', 'ring', 'pinky')])
    tips = mean([tail_(f'{f}_03_{s}') for f in ('index', 'middle', 'ring', 'pinky')])
    place.update({
        f'clavicle_{S}': (head_(f'clavicle_{s}'), head_(f'upperarm_{s}')),
        f'upperarm_{S}': (head_(f'upperarm_{s}'), head_(f'lowerarm_{s}')),
        f'forearm_{S}': (head_(f'lowerarm_{s}'), head_(f'hand_{s}')),
        f'hand_{S}': (head_(f'hand_{s}'), knuckles),
        f'fingers_{S}': (knuckles, middles),
        f'fingertips_{S}': (middles, tips),
        f'thumb_{S}': (head_(f'thumb_01_{s}'), tail_(f'thumb_03_{s}')),
        f'thigh_{S}': (head_(f'thigh_{s}'), head_(f'calf_{s}')),
        f'shin_{S}': (head_(f'calf_{s}'), head_(f'foot_{s}')),
        f'foot_{S}': (head_(f'foot_{s}'), tail_(f'ball_{s}')),
    })
for name, (h, t) in place.items():
    table[name] = (tuple(h), tuple(t), table[name][2])

armature = bpy.data.armatures.new(f'{NAME}_rig')
rig = bpy.data.objects.new(f'{NAME}_rig', armature)
bpy.context.scene.collection.objects.link(rig)
activate(rig)
bpy.ops.object.mode_set(mode='EDIT')
for name, (h, t, _) in table.items():
    bone = armature.edit_bones.new(name)
    bone.head, bone.tail = h, t
    bone.roll = 0
for name, (_, _, parent) in table.items():
    if parent:
        armature.edit_bones[name].parent = armature.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')
log.write('game_rig', bones=len(table), source='MPFB game_engine rest joints, names and parents from character.Model.bones()',
          placed={k: [list(map(lambda x: round(x, 3), v[0])), list(map(lambda x: round(x, 3), v[1]))] for k, v in place.items() if k.endswith('_L') or '_' not in k})

# 3. Weights: MPFB groups renamed and merged into the game bones; the coat skirt goes to the spring bones -------------
RENAME = {'Root': 'root', 'pelvis': 'hips', 'spine_01': 'spine', 'spine_02': 'chest', 'spine_03': 'chest', 'neck_01': 'neck', 'head': 'head'}
for s, S in (('l', 'L'), ('r', 'R')):
    RENAME.update({f'clavicle_{s}': f'clavicle_{S}', f'upperarm_{s}': f'upperarm_{S}', f'lowerarm_{s}': f'forearm_{S}', f'hand_{s}': f'hand_{S}',
                   f'thigh_{s}': f'thigh_{S}', f'calf_{s}': f'shin_{S}', f'foot_{s}': f'foot_{S}', f'ball_{s}': f'foot_{S}'})
    for f in ('index', 'middle', 'ring', 'pinky'):
        RENAME.update({f'{f}_01_{s}': f'fingers_{S}', f'{f}_02_{s}': f'fingertips_{S}', f'{f}_03_{s}': f'fingertips_{S}'})
    for i in (1, 2, 3):
        RENAME[f'thumb_0{i}_{s}'] = f'thumb_{S}'
model = Model(c)
moved = {}
front_fixed = {}
filled = {}
for obj in meshes:
    names = {g.index: RENAME.get(g.name) for g in obj.vertex_groups}
    table_ = []
    for v in obj.data.vertices:
        weights = {}
        for g in v.groups:
            target = names[g.group]
            if target and g.weight > 0:
                weights[target] = weights.get(target, 0) + g.weight
        if obj.name in tuple(f'{NAME}_{k}' for k in ('coat', 'waistcoat', 'shirtfront', 'cravat', 'buttons', 'chain')) \
                and v.co.y < -.04 and abs(v.co.x) < .19 and v.co.z > .95:
            # The coat front and lapels picked up arm weights from the nearest MPFB bones at rest; with the arms forward
            # (seated, on armrests, swinging the shovel) they dragged the lapel out and pushed the front through the
            # waistcoat. The torso alone carries them.
            t = min(1.0, max(0.0, (abs(v.co.x) - .13) / .06))
            keep = t * t * (3 - 2 * t)      # all stripped inside |x| .13, blending back to MPFB's by .19 (the armpit)
            for bone in list(weights):
                if bone.startswith(('upperarm', 'forearm', 'hand', 'finger', 'thumb')):
                    weights[bone] *= keep
                elif bone.startswith('clavicle'):
                    weights[bone] *= .3 + .7 * keep
            if not weights:
                weights = {'chest': 1.0}
            front_fixed[obj.name] = front_fixed.get(obj.name, 0) + 1
        if obj.name == f'{NAME}_coat' and v.co.z < 1.02 and abs(v.co.x) < getattr(cfg, 'SKIRT_X', .3):
            for bone in list(weights):     # the skirt follows the legs loosely rather than splitting between them
                if bone.startswith('thigh'):
                    weights[bone] *= .16
                elif bone.startswith('shin') or bone.startswith('foot'):
                    weights[bone] *= .03
            if sum(weights.values()) > 0:
                weights = model.spring_share('coat', tuple(v.co), weights)
        top = sorted(weights.items(), key=lambda kv: -kv[1])[:4]
        total = sum(w for _, w in top)
        table_.append([(n, w / total) for n, w in top if total and w / total > .01])
    lost = sum(1 for w in table_ if not w)
    if lost and lost < len(table_):
        # Unweighted vertices stay at the standing rest pose while the rest of the mesh moves, so the triangles that
        # join them stretch into flaps (the 'plank' on the seated coat). Each takes its nearest weighted neighbour's.
        tree = mathutils.kdtree.KDTree(len(table_) - lost)
        for i, w in enumerate(table_):
            if w:
                tree.insert(obj.data.vertices[i].co, i)
        tree.balance()
        for i, w in enumerate(table_):
            if not w:
                table_[i] = table_[tree.find(obj.data.vertices[i].co)[1]]
        filled[obj.name] = lost
        lost = 0
    for group in list(obj.vertex_groups):
        obj.vertex_groups.remove(group)
    groups = {}
    for i, weights in enumerate(table_):
        for n, w in weights:
            groups.setdefault(n, obj.vertex_groups.new(name=n)).add([i], w, 'REPLACE')
    for modifier in obj.modifiers:
        if modifier.type == 'ARMATURE':
            modifier.object = rig
    obj.parent = rig
    moved[obj.name] = {'groups': sorted(groups), 'unweighted_verts': lost}
bpy.data.objects.remove(mpfb)
log.write('front_weights', verts=front_fixed, unweighted_filled_from_nearest=filled, rule='front y<-.04, z>.95: arm/hand weights x0 inside |x| .13 smoothstep to x1 at .19, clavicle x.3 to x1', reason='seated film shot: lapel stuck out, coat front cut through the waistcoat')
log.write('weights', method='MPFB weights renamed/merged to game bones (rest poses coincide, so deformation is unchanged); coat skirt below z 1.02: thigh x.16, shin x.03, then character.Model.spring_share', meshes=moved)

# 4. Bake the clothes into one atlas (CPU Cycles) --------------------------------------------------------------------
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = BAKE_SAMPLES
scene.render.bake.margin = 8
for light in [o for o in objects if o.type == 'LIGHT']:
    light.hide_render = True
world = bpy.data.worlds.new('bake_sky')
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 1.0
previous_world = scene.world
scene.world = world

clothes = [objects[n] for n in CLOTHES]


def linear(hex_):
    return np.array([int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32) ** 2.2


def image_mean(image, colour):
    px = np.array(image.pixels[:], dtype=np.float32).reshape(-1, 4)[:, :3]
    return (px ** 2.2 if colour else px).mean(0)


matched = {}
for material in {m for o in clothes for m in o.data.materials if m}:
    if material.name not in PALETTE:
        continue
    nodes, links = material.node_tree.nodes, material.node_tree.links
    tint = next(n for n in nodes if n.type == 'MIX' and n.blend_type == 'MULTIPLY' and n.inputs[6].is_linked and n.inputs[6].links[0].from_node.type == 'TEX_IMAGE')
    mean_colour = image_mean(tint.inputs[6].links[0].from_node.image, True)
    ao = next((n for n in nodes if n.type == 'TEX_IMAGE' and 'AmbientOcclusion' in n.image.name), None)
    ao_factor = .4 + .6 * float(image_mean(ao.image, False).mean()) if ao else 1.0
    gain = linear(PALETTE[material.name]) / np.maximum(mean_colour * ao_factor, 1e-4)
    tint.inputs[7].default_value = (1, 1, 1, 1)
    scale = nodes.new('ShaderNodeVectorMath')
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = tuple(float(g) for g in gain)
    for link in list(tint.outputs[2].links):
        links.new(scale.outputs[0], link.to_socket)
    links.new(tint.outputs[2], scale.inputs[0])
    matched[material.name] = {'target': PALETTE[material.name], 'texture_mean_linear': [round(float(x), 4) for x in mean_colour], 'gain': [round(float(g), 3) for g in gain]}
log.write('palette_match', note='photo texture mean x gain = old palette colour (linear), replacing the hand-guessed stage-2 tints', materials=matched)
for obj in clothes:
    obj.data.uv_layers.active = obj.data.uv_layers.new(name='bake')
activate(clothes[0])
for obj in clothes:
    obj.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=.003, scale_to_bounds=False)
bpy.ops.uv.pack_islands(margin=.003, rotate=True)
bpy.ops.object.mode_set(mode='OBJECT')

images = {k: bpy.data.images.new(f'{NAME}_v2_clothes_{k}', ATLAS, ATLAS, float_buffer=True) for k in ('colour', 'lit')}
targets = []
for material in {m for o in clothes for m in o.data.materials if m}:
    node = material.node_tree.nodes.new('ShaderNodeTexImage')
    material.node_tree.nodes.active = node
    targets.append(node)


def bake(kind, passes):
    for node in targets:
        node.image = images[kind]
    started = __import__('time').time()
    bpy.ops.object.bake(type='DIFFUSE', pass_filter=passes, use_clear=True, margin=8, target='IMAGE_TEXTURES')
    return round(__import__('time').time() - started, 1)


seconds_colour = bake('colour', {'COLOR'})
seconds_lit = bake('lit', {'COLOR', 'DIRECT', 'INDIRECT'})
colour = np.array(images['colour'].pixels[:], dtype=np.float32).reshape(ATLAS, ATLAS, 4)[..., :3]
lit = np.array(images['lit'].pixels[:], dtype=np.float32).reshape(ATLAS, ATLAS, 4)[..., :3]
# Under an even white sky, lit / colour is how open each texel is: weave relief, folds and the shade under the coat.
shade = np.clip(lit.sum(-1) / np.maximum(colour.sum(-1), 1e-4), 0, 1.0)[..., None]
final = colour * (.32 + .68 * shade)
final = np.where(final > .0031308, 1.055 * np.power(np.maximum(final, 1e-8), 1 / 2.4) - .055, final * 12.92)   # linear -> sRGB
atlas = bpy.data.images.new(f'chr_{NAME}_v2_clothes', ATLAS, ATLAS)
atlas.pixels.foreach_set(np.concatenate([np.clip(final, 0, 1), np.ones((ATLAS, ATLAS, 1), np.float32)], -1).ravel())
atlas.filepath_raw = os.path.join(TEXTURES, 'clothes.jpg')
atlas.file_format = 'JPEG'
atlas.save()
scene.world = previous_world
for light in [o for o in objects if o.type == 'LIGHT']:
    light.hide_render = False   # the bake hid them; the first review rendered without them
log.write('bake', engine='Cycles CPU', device='CPU', threads=os.cpu_count(), atlas=ATLAS, samples=BAKE_SAMPLES,
          passes=['diffuse colour (1 pass)', 'diffuse direct+indirect under uniform white sky'], combine='colour * (.32 + .68 * lit/colour)',
          seconds={'colour': seconds_colour, 'lit': seconds_lit}, out=f'art/textures/{NAME}_v2/clothes.jpg', uv='smart project 62 deg, packed together across 9 meshes')


# 5. Materials the game can show: one image each, alpha-tested where needed ------------------------------------------
def image_file(source, name, size, fmt, tint=None):
    """A copy of `source` at `size`, optionally recoloured, saved under art/textures/<name>_v2."""
    copy = source.copy()
    copy.scale(size, size)
    if tint is not None:
        px = np.array(copy.pixels[:], dtype=np.float32).reshape(size, size, 4)
        px[..., :3] = tint(px[..., :3])
        copy.pixels.foreach_set(px.ravel())
    copy.name = name
    copy.filepath_raw = os.path.join(TEXTURES, f'{name}.{fmt.lower().replace("jpeg", "jpg")}')
    copy.file_format = fmt
    copy.save()
    return copy


def flat_material(name, image, roughness=.8, alpha=False, culled=True):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.use_backface_culling = culled
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes['Principled BSDF']
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Specular IOR Level'].default_value = .25
    texture = nodes.new('ShaderNodeTexImage')
    texture.image = image
    links.new(texture.outputs['Color'], shader.inputs['Base Color'])
    if alpha:
        cut = nodes.new('ShaderNodeMath')
        cut.operation = 'ROUND'   # glTF exports this as alphaMode MASK, cutoff .5
        links.new(texture.outputs['Alpha'], cut.inputs[0])
        links.new(cut.outputs[0], shader.inputs['Alpha'])
        material.surface_render_method = 'DITHERED'
    return material


def assign(obj, material):
    obj.data.materials.clear()
    obj.data.materials.append(material)
    for polygon in obj.data.polygons:
        polygon.material_index = 0


def first_image(obj, ending=''):
    for material in obj.data.materials:
        for node in material.node_tree.nodes:
            if node.type == 'TEX_IMAGE' and node.image and node.image.name.endswith(ending) and 'normal' not in node.image.name.lower():
                return node.image
    raise LookupError(obj.name)


def hair_tint(rgb):
    """The MakeHuman hair recoloured to the character's: its light and shade mapped onto the palette's dark and light browns."""
    lum = rgb @ np.array([.2126, .7152, .0722], np.float32)
    lum = (lum - lum.min()) / max(1e-4, np.percentile(lum, 98) - lum.min())
    dark, light = (np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32) ** 2.2 for h in HAIR)
    return np.clip(dark + (light - dark) * np.clip(lum, 0, 1)[..., None] ** .8, 0, 1) ** (1 / 2.2)


body = objects[f'{NAME}_body']
skin_source = bpy.data.images[f'{NAME}_v2_skin_face']   # stage 1's bake: the sheet's face over the tinted MPFB skin
assign(body, flat_material(f'mat_{NAME}_skin', image_file(skin_source, 'skin', 1024, 'JPEG'), roughness=.62))
assign(objects[f'{NAME}_body.low-poly'], flat_material(f'mat_{NAME}_eyes', image_file(bpy.data.images[f'{NAME}_v2_eyes'], 'eyes', 256, 'JPEG'), roughness=.25))
for key, name, size in ((BROWS, 'brows', 256), (LASHES, 'lashes', 256)):
    obj = objects[key]
    source = first_image(obj)
    assign(obj, flat_material(f'mat_{NAME}_{name}', image_file(source, name, size, 'PNG', tint=hair_tint), roughness=.7, alpha=True, culled=False))
# The hair cards already carry the near-black strand atlas from haircards.py: no tint. Both card sets share it.
hair, hair_lod = objects[f'{NAME}_hair'], objects[f'{NAME}_hair_lod']
hair_material = flat_material(f'mat_{NAME}_hair', image_file(first_image(hair), 'hair', 512, 'PNG'), roughness=.75, alpha=True, culled=False)
assign(hair, hair_material)
assign(hair_lod, hair_material)
clothes_material = flat_material(f'mat_{NAME}_clothes', atlas, roughness=.85, culled=False)
for obj in clothes:
    for layer in [l for l in obj.data.uv_layers if l.name != 'bake']:
        obj.data.uv_layers.remove(layer)
    assign(obj, clothes_material)
activate(clothes[0])
for obj in clothes:
    obj.select_set(True)
bpy.ops.object.join()
dressed = bpy.context.view_layer.objects.active
dressed.name = f'chr_{NAME}_v2_clothes'
for obj in [body, objects[f'{NAME}_body.low-poly'], objects[BROWS], objects[LASHES]]:
    activate(obj)
    bpy.ops.object.shade_smooth()   # (not the hair cards: their custom normals point outward from the head)
for obj, name in ((body, f'chr_{NAME}_v2_body'), (hair, f'chr_{NAME}_v2_hair'), (hair_lod, f'chr_{NAME}_v2_hair_lod'), (objects[f'{NAME}_body.low-poly'], f'chr_{NAME}_v2_eyes'),
                  (objects[BROWS], f'chr_{NAME}_v2_brows'), (objects[LASHES], f'chr_{NAME}_v2_lashes')):
    obj.name = name
hair_lod.hide_render = True
parts = [o for o in objects if o.type == 'MESH' and o.parent == rig and o != hair_lod]
log.write('materials', note='one base-colour image per material, as retroMaterials.convert() uses; hair/brows/lashes alpha-tested (ROUND -> glTF MASK)',
          images={'skin': 1024, 'eyes': 256, 'hair': 512, 'brows': 256, 'lashes': 256, 'clothes': ATLAS}, hair_tint=HAIR, meshes=[o.name for o in parts])

# 6. The shovel, the cloak and the clips ---------------------------------------------------------------------------
started = __import__('time').time()
held = [attach_shovel(rig), attach_cloak(rig, c)] if HERO else []
add_actions(rig, NAME, c, HERO)
rig.scale = (c.scale,) * 3
clips = sorted(a.name for a in bpy.data.actions)
log.write('actions', source='character.add_actions (same clips and IK as the old model)', clips=len(clips), seconds_inner=round(__import__('time').time() - started, 1), names=clips)

# 7. Export: the hero mesh, then the same model cut to the Art Bible budget ---------------------------------------
for track in rig.animation_data.nla_tracks:
    track.mute = False


def strip_vertex_colours(objects):
    """Shading is baked into the textures; any colour attribute left would ship as COLOR_0 and multiply the colour.
    proj_w (the face projection's weights, copied into the body shells) tinted the face red and green and blacked out
    the hands in the first glb comparison video."""
    stripped = {}
    for o in objects:
        if o.type == 'MESH' and len(o.data.color_attributes):
            stripped[o.name] = [a.name for a in o.data.color_attributes]
            while len(o.data.color_attributes):
                o.data.color_attributes.remove(o.data.color_attributes[0])
    return stripped


total = sum(tris(o) for o in parts)
log.write('strip_vertex_colours', removed=strip_vertex_colours(parts + held))
path = kit.export(dressed, f'chr_{NAME}_v2', extra=[rig, *[o for o in parts if o != dressed], *held], animated=True)
log.write('export', file=f'art/exports/chr_{NAME}_v2.glb', kb=os.path.getsize(path) // 1024, tris=total, tris_with_props=total + sum(tris(o) for o in held),
          per_mesh={o.name: tris(o) for o in parts + held})
kit.save_blend(f'chr_{NAME}_v2')


def review(tag):
    for track in rig.animation_data.nla_tracks:
        track.mute = True
    for bone in rig.pose.bones:
        bone.rotation_quaternion = (1, 0, 0, 0)
        bone.location = (0, 0, 0)
    for obj in held:
        obj.hide_render = True   # the game hides the shovel and cloak until they're wanted
    scene.frame_set(1)
    kit.review(f'chr_{NAME}_{tag}', .91, .97, {'front': 0, 'three_quarter': 35, 'side': 90, 'back': 180})
    kit.review(f'chr_{NAME}_{tag}_head', 1.67 * c.scale, .2, {'front': 0, 'three_quarter': 35, 'side': 90}, size=(600, 600))
    rig.animation_data.nla_tracks[f'{NAME}_walk'].mute = False
    scene.frame_set(7)
    kit.review(f'chr_{NAME}_{tag}_pose', .91, .97, {'walk': 40, 'walk_side': 90})
    for track in rig.animation_data.nla_tracks:
        track.mute = False


review('v2')
log.write('review', images=[f'review/chr_{NAME}_v2_{{front,three_quarter,side,back}}.png', f'review/chr_{NAME}_v2_head_*.png', f'review/chr_{NAME}_v2_pose_*.png'], engine='EEVEE on CPU')

# The budget cut: the same UVs and weights, so the atlas and clips carry over unchanged. The hair swaps to the
# low-card set built beside it in stage 1 (decimating cards tears them).
parts = [hair_lod if o == hair else o for o in parts]
hair.hide_render, hair_lod.hide_render = True, False
FIXED = (f'chr_{NAME}_v2_eyes', f'chr_{NAME}_v2_brows', f'chr_{NAME}_v2_lashes', f'chr_{NAME}_v2_hair_lod')
fixed = sum(tris(o) for o in parts if o.name in FIXED)
body_tris = tris(objects[f'chr_{NAME}_v2_body'])
rest = sum(tris(o) for o in parts if o.name not in FIXED and o != body)
share = (LOD_TRIS - fixed) / (rest + 1.25 * body_tris)
for obj in parts:
    if obj.name not in FIXED:
        decimate(obj, share * (1.25 if obj.name == f'chr_{NAME}_v2_body' else 1.0))
lod_total = sum(tris(o) for o in parts)
log.write('strip_vertex_colours', lod=True, removed=strip_vertex_colours(parts + held))
path = kit.export(dressed, f'chr_{NAME}_v2_lod6k', extra=[rig, *[o for o in parts if o != dressed], *held], animated=True)
log.write('export_lod', file=f'art/exports/chr_{NAME}_v2_lod6k.glb', kb=os.path.getsize(path) // 1024, tris=lod_total, per_mesh={o.name: tris(o) for o in parts},
          note='Art Bible budget 4,000-6,000; body kept 1.25x its share for the face; hair swapped to the LOD card set', share=round(share, 3))
review('v2_lod6k')
print('DONE hero', total, 'lod', lod_total)
