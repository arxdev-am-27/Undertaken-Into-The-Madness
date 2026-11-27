"""Stage 1 of the v2 cast pipeline, for any character with a config in cast_v2/<name>.py: the MakeHuman body shaped
by its SPEC, rigged and turned to the game rig's rest pose, the face painted from the owner's photo close-ups (front
and profile) through landmark warps, hair cards, review renders, and chr_<name>_v2_stage1.blend. The same steps as
build_anselm_v2.py (Anselm's approved build stays there). CPU only.

  blender -b --python build_human_v2.py -- <name>
"""
import importlib
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'cast_v2'))
import kit
import haircards
from faceproject import smoothstep, FaceProjection, compose_sheet, render_to_world
from human import HumanService, Log, add_parts, aim, bake_rest, empty_scene, joints, make_body, roll, scale_to, update

NAME = sys.argv[sys.argv.index('--') + 1]
cfg = importlib.import_module(NAME)
SPEC = cfg.SPEC
# Every head is built at Anselm's height so the head-space constants in haircards, faceproject and face_fit hold;
# the export stage scales the finished character by cfg.SCALE.
HEAD_TOP = 1.806
REST = {
    'upperarm': (.072, .006, -.253), 'lowerarm': (.052, -.048, -.288), 'hand': (.014, -.014, -.109),
    'thigh': (.010, -.014, -.410), 'calf': (.012, .020, -.415),
}
HAND_ACROSS = (.55, .84, 0)
TEXTURES = os.path.join(kit.ART, 'textures', f'{NAME}_v2')
os.makedirs(TEXTURES, exist_ok=True)

log = Log(f'{NAME}_v2')
empty_scene()
body = make_body(SPEC)
log.write('body', spec=SPEC, verts=len(body.data.vertices), config=f'art/blender/cast_v2/{NAME}.py')
factor = scale_to(body, HEAD_TOP)
log.write('scale', factor=round(factor, 4), head_top=HEAD_TOP, export_scale=getattr(cfg, 'SCALE', 1.0))

rig = HumanService.add_builtin_rig(body, 'game_engine')
parts = add_parts(body, SPEC)
meshes = [body, *parts.values()]
log.write('rig', rig='MPFB game_engine', bones=len(rig.data.bones), parts=sorted(parts))

bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='POSE')
pose = rig.pose.bones
for side, sx in (('l', 1), ('r', -1)):
    feet = {n: (pose[f'{n}_{side}'].tail - pose[f'{n}_{side}'].head).copy() for n in ('foot', 'ball')}
    for name in ('upperarm', 'lowerarm', 'hand', 'thigh', 'calf'):
        x, y, z = REST[name]
        aim(pose[f'{name}_{side}'], (sx * x, y, z))
    hand = pose[f'hand_{side}']
    across = pose[f'pinky_01_{side}'].head - pose[f'index_01_{side}'].head
    roll(hand, across, (sx * HAND_ACROSS[0], HAND_ACROSS[1], HAND_ACROSS[2]))
    for n, direction in feet.items():
        aim(pose[f'{n}_{side}'], direction)
bpy.ops.object.mode_set(mode='OBJECT')
update()
bake_rest(rig, meshes)
update()
arm = rig.data.bones['upperarm_l']
tilt = (arm.tail_local - arm.head_local).normalized().angle(Vector((0, 0, -1)))
log.write('repose', to_pose='game rig rest (arms ~16 deg, palms to thighs)', upperarm_tilt_deg=round(tilt * 57.2958, 1))

# The face: the photo close-ups side by side as one sheet, warped onto the head by the landmark pairs.
FIT_CAMERA = {'size': 800, 'half': .15, 'centre_z': 1.66, 'target_y': -.04}
photos = os.path.join(kit.ART, 'reference', 'Characters and Movement', cfg.FACE_DIR)
if not hasattr(cfg, 'MODEL_FRONT'):
    # The head's landmarks, followed by vertex from Toby's head to this spec (cast_v2/follow.py).
    import json
    marks = json.load(open(os.path.join(HERE, 'cast_v2', f'{NAME}_model.json')))
    cfg.MODEL_FRONT, cfg.MODEL_SIDE = [tuple(m) for m in marks['front']], [tuple(m) for m in marks['side']]
if getattr(cfg, 'SHEET', None):
    # Sheet mode: the character sheet's own front portrait and profile (facing left), in sheet pixels.
    sheet_path, sx = os.path.join(photos, cfg.SHEET), (lambda x: x)
    FACE_FILES = [cfg.SHEET]
else:
    sheet_path, side_x0, side_w = compose_sheet(os.path.join(photos, cfg.FRONT_PHOTO), os.path.join(photos, cfg.SIDE_PHOTO),
                                                os.path.join(TEXTURES, 'closeup_sheet.png'), mirror_side=cfg.MIRROR_SIDE)
    sx = (lambda x: side_x0 + side_w - 1 - x) if cfg.MIRROR_SIDE else (lambda x: side_x0 + x)
    FACE_FILES = [cfg.FRONT_PHOTO, cfg.SIDE_PHOTO]
FRONT = list(zip(cfg.MODEL_FRONT, cfg.PHOTO_FRONT))
SIDE = [(m, (sx(s[0]), s[1])) for m, s in zip(cfg.MODEL_SIDE, cfg.PHOTO_SIDE)]
chin_z = render_to_world(*FRONT[17][0], FIT_CAMERA, 'front')[1] - getattr(cfg, 'CHIN_DROP', 0)
jaw_z = render_to_world(*FRONT[18][0], FIT_CAMERA, 'front')[1] - getattr(cfg, 'JAW_DROP', 0)
keep = list(cfg.KEEP_FRONT) + [(sx(k[0]),) + tuple(k[1:]) for k in cfg.KEEP_SIDE]
x0, y0, x1, y1 = cfg.SIDE_BOX
side_box = (min(sx(x0), sx(x1)), y0, max(sx(x0), sx(x1)), y1)
paint_hairline = getattr(cfg, 'PAINT_HAIRLINE', cfg.HAIRLINE)
projection = FaceProjection(
    sheet_path, FIT_CAMERA, FRONT, SIDE, front_box=cfg.FRONT_BOX, side_box=side_box, front_yaw_deg=0, chin_z=chin_z,
    jaw_z=jaw_z, hairline=paint_hairline, skin_srgb=cfg.SKIN_SRGB, keep_regions=keep, scale=cfg.PHOTO_SCALE,
    delit_path=os.path.join(TEXTURES, 'closeup_delit.png'), delight_args=getattr(cfg, 'DELIGHT_ARGS', None),
    cut_polys=list(getattr(cfg, 'CUT_FRONT', [])) + [[(sx(x), y) for x, y in poly] for poly in getattr(cfg, 'CUT_SIDE', [])])
# The base skin: the MPFB skin's diffuse (the first 'diffuse' image in the file can be a suit's).
diffuse = [i for i in bpy.data.images if 'diffuse' in i.name.lower() and '/skins/' in i.filepath.replace('\\', '/')]
assert diffuse, [(i.name, i.filepath) for i in bpy.data.images]
print('BASE SKIN', diffuse[0].name)
beard = None
if getattr(cfg, 'BEARD', None):
    # The beard zone from the face landmarks (world x, z): moustache under the nose, the cheek line from the mouth
    # corner up to the sideburn, down the jaw and under the chin; the lips left clear.
    B = cfg.BEARD
    lm = [render_to_world(*m, FIT_CAMERA, 'front') for m in cfg.MODEL_FRONT]
    nose_z, mouth_z = lm[11][1], lm[16][1]
    corner_x = (abs(lm[14][0]) + abs(lm[15][0])) / 2
    edge_x = (abs(lm[20][0]) + abs(lm[21][0])) / 2
    lobe_z = lm[26][1]
    ear_y = render_to_world(*cfg.MODEL_SIDE[10], FIT_CAMERA, 'side')[0]   # the ear's front edge

    def beard_zone(co):
        x, y, z = np.abs(co[:, 0]), co[:, 1], co[:, 2]
        top = np.interp(x, [0, corner_x * .8, corner_x + .012, edge_x, edge_x + .03],
                        [nose_z - .004, nose_z - .006, mouth_z + B.get('cheek', .012), lobe_z + B.get('sideburn', .02), lobe_z + B.get('sideburn', .02)])
        w = smoothstep(top + .006, top - .004, z)                       # below the cheek line
        w *= smoothstep(jaw_z - B.get('under', .035), jaw_z - B.get('under', .035) + .012, z)   # down to the throat
        w *= smoothstep(ear_y + .004, ear_y - .006, y)                  # in front of the ear
        lips = ((co[:, 0] - lm[16][0]) / (corner_x * 1.05)) ** 2 + ((z - mouth_z) / B.get('lip_h', .009)) ** 2
        w *= smoothstep(.8, 1.25, lips)
        if B.get('moustache_only'):                                     # the lip above the mouth, out past its corners
            w *= smoothstep(mouth_z - .003, mouth_z + .003, z) * smoothstep(corner_x + B.get('reach', .012), corner_x + B.get('reach', .012) - .008, x)
        if B.get('clear_centre'):                                       # mutton chops: chin and lip shaved
            w *= smoothstep(corner_x - .004, corner_x + .010, x)
        return w * B.get('strength', 1.0)

    beard = dict(zone=beard_zone, **{k: B[k] for k in ('light', 'dark', 'cover', 'density', 'scale') if k in B})
skin, skin_stats = projection.apply(body, diffuse[0], cfg.HAIR_DARK, f'{NAME}_v2_skin_face', 2048, beard=beard)
skin.filepath_raw = os.path.join(TEXTURES, 'skin_face.png')
skin.file_format = 'PNG'
skin.save()

# The eyes: MPFB's brown iris toward a dark hazel-brown, the sclera dimmed and warmed (as Anselm's).
eyes = parts['eyes']
eye_node = next(n for n in eyes.active_material.node_tree.nodes if n.type == 'TEX_IMAGE' and n.name == 'diffuseTexture')
source = eye_node.image
w, h = source.size
pixels = np.empty(w * h * 4, np.float32)
source.pixels.foreach_get(pixels)
pixels = pixels.reshape(-1, 4)
iris = pixels[:, :3].mean(1) < .55
pixels[iris, :3] = pixels[iris, :3].mean(1, keepdims=True) * np.array(getattr(cfg, 'IRIS_TINT', (1.0, .78, .55)), np.float32) * .78
pixels[~iris, :3] *= (.58, .53, .47)
eye_image = bpy.data.images.new(f'{NAME}_v2_eyes', w, h)
eye_image.pixels.foreach_set(pixels.ravel())
eye_image.filepath_raw = os.path.join(TEXTURES, 'eyes.png')
eye_image.file_format = 'PNG'
eye_image.save()
eye_node.image = eye_image

painted = bpy.data.materials.new(f'{NAME}_skin_painted')
painted.use_nodes = True
bsdf = painted.node_tree.nodes['Principled BSDF']
tex = painted.node_tree.nodes.new('ShaderNodeTexImage')
tex.image = skin
painted.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = .62
body.data.materials.clear()
body.data.materials.append(painted)
log.write('face_paint', method='photo close-ups (front + profile) projected through thin-plate warps from landmarks, de-lit to the set skin tone, baked (Cycles CPU) into the MakeHuman UVs',
          photos=FACE_FILES, base_skin=diffuse[0].name, front_landmarks=len(FRONT), side_landmarks=len(SIDE),
          keep_regions=keep, chin_z=round(chin_z, 4), jaw_z=round(jaw_z, 4), skin=skin_stats, images=[f'textures/{NAME}_v2/skin_face.png (2048)', f'textures/{NAME}_v2/eyes.png'])

strands = haircards.strand_texture(os.path.join(TEXTURES, 'hair_strands.png'), colours=cfg.STRAND_COLOURS, root_fade=getattr(cfg, 'ROOT_FADE', 0.0))
hair_stats = {}
for key, layers in cfg.HAIR_LAYERS.items():
    hair, hair_stats[key] = haircards.build(f'{NAME}_{key}', body, rig, getattr(cfg, 'ROOTS', cfg.HAIRLINE), strands, layers, style=getattr(cfg, 'STYLE', haircards.Style()))
    hair.hide_render = key.endswith('_lod')
if getattr(cfg, 'BUN', None):
    # An updo's knot: hair cards wound round a small ellipsoid, joined into the hair (and a lighter one into the LOD).
    import combed
    B = cfg.BUN
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=B['centre'])
    knot = bpy.context.active_object
    knot.scale = B['radii']
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for key in list(cfg.HAIR_LAYERS):
        lod = key.endswith('_lod')
        layers = [dict(count=int(B.get('count', 160) * (.3 if lod else 1)), segments=3 if lod else 5, offset=.002, puff=.006,
                       width=(.03, .02) if lod else (.022, .014), length=1.0)]
        bun, bun_stats = haircards.build(f'{NAME}_{key}_knot', knot, rig, lambda c: True, strands, layers,
                                         style=combed.knot_style(B['centre'], B.get('length', .09)))
        hair_stats[key + '_knot'] = bun_stats
        hair = bpy.data.objects[f'{NAME}_{key}']
        bun.data.materials.clear()
        bun.data.materials.append(hair.data.materials[0])
        bpy.ops.object.select_all(action='DESELECT')
        hair.select_set(True)
        bun.select_set(True)
        bpy.context.view_layer.objects.active = hair
        bpy.ops.object.join()
    bpy.data.objects.remove(knot)
log.write('hair', hairline=cfg.HAIRLINE, roots=getattr(cfg, 'ROOTS_NOTE', None), layers=cfg.HAIR_LAYERS, colours=cfg.STRAND_COLOURS, result=hair_stats)

rig.hide_set(True)
kit.review(f'chr_{NAME}_v2_body', .91, .97, {'front': 0, 'three_quarter': 35, 'side': 90, 'back': 180})
kit.review(f'chr_{NAME}_v2_body_head', 1.67, .2, {'front': 0, 'three_quarter': 35, 'side': 90}, size=(600, 600))
log.write('review', images=[f'review/chr_{NAME}_v2_body_*.png', f'review/chr_{NAME}_v2_body_head_*.png'], engine='EEVEE (CPU)')
kit.save_blend(f'chr_{NAME}_v2_stage1')
print('STAGE1 DONE', NAME)
