"""Anselm Kovary on a MakeHuman body: the rebuild to replace build_anselm.py once it beats it side by side.
Stage 1: the body, face and hair, rigged, turned from MPFB's A-pose to the game rig's rest pose, and rendered
from the old model's review angles. CPU only."""
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
import haircards
from faceproject import FaceProjection, compose_sheet, render_to_world
from human import HumanService, Log, add_parts, aim, bake_rest, empty_scene, joints, make_body, roll, scale_to, update

# From the sheets: 20, tall and lean, an angular face, high cheekbones, a long straight nose, deep-set eyes.
# The head was fitted with face_fit.py against anselm_day_clothes_sheet.jpg's portrait and profile (2026-11-15, after
# the owner found v2's face unlike the sheet): squarer jaw, hollow cheeks, heavier brow, longer nose, older head.
SPEC = {
    'name': 'anselm', 'age': 20, 'gender': 1.0, 'muscle': .55, 'weight': .38, 'proportions': .7, 'height': .62,
    'race': {'caucasian': 1.0, 'african': 0.0, 'asian': 0.0},
    'targets': {
        'head-square': 0.35, 'head-oval': 0.15, 'head-fat-decr': 0.2, 'head-scale-vert-incr': 0.15,
        'head-age-incr': 0.45, 'l-cheek-bones-incr': 0.65, 'r-cheek-bones-incr': 0.65, 'l-cheek-volume-decr': 0.7,
        'r-cheek-volume-decr': 0.7, 'chin-bones-incr': 0.45, 'chin-width-incr': 0.3, 'chin-prominent-incr': 0.25,
        'chin-height-incr': 0.1, 'nose-scale-vert-incr': 0.6, 'nose-trans-down': 0.25, 'nose-width1-incr': 0.25,
        'nose-hump-incr': 0.2, 'nose-point-width-decr': 0.2, 'nose-greek-incr': 0.2, 'mouth-scale-horiz-incr': 0.35,
        'mouth-upperlip-volume-incr': 0.3, 'mouth-lowerlip-volume-incr': 0.4, 'mouth-cupidsbow-incr': 0.4,
        'mouth-philtrum-volume-incr': 0.3, 'mouth-scale-depth-incr': 0.15,   # fuller, defined lips (owner, 2026-11-16)
        'mouth-angles-down': 0.25, 'l-eye-push1-in': 0.55,
        'r-eye-push1-in': 0.55, 'l-eye-height2-decr': 0.6, 'r-eye-height2-decr': 0.6, 'l-eye-bag-incr': 0.4,
        'r-eye-bag-incr': 0.4, 'eyebrows-trans-down': 0.35, 'eyebrows-trans-forward': 0.45, 'eyebrows-angle-down': 0.25,
        'forehead-nubian-incr': 0.4, 'neck-scale-horiz-decr': 0.1, 'torso-vshape-incr': 0.2, 'nose-scale-depth-incr': 0.3,
        'chin-prognathism-incr': 0.2,
        'l-eye-eyefold-down': 0.6, 'r-eye-eyefold-down': 0.6, 'l-eye-scale-decr': 0.15, 'r-eye-scale-decr': 0.15,   # hooded, as on the sheet
    },
    'skin': 'young_caucasian_male', 'eyes': 'low-poly', 'eye_color': 'brown', 'eyebrows': 'eyebrow001', 'eyelashes': 'eyelashes01',
    'hair': None,                                   # his own hair cards are added by haircards.py
    'clothes': ['male_elegantsuit01', 'shoes01'],   # base meshes, fitted by MPFB, reshaped into the 1890s outfit in stage 2
}
# 2026-11-16, fitted to the owner's photo close-ups (face_width_fit.py, landmarks_follow.py and an overlay on the photo):
# the photo face is narrower at the cheeks and jaw. Eye-level width over eye-to-chin went from 1.19 to 1.02 (photo 1.03)
# with the eye spacing kept. A harder narrowing (head-fat-decr 1, cheek-volume-decr .7, chin-triangle .6) read gaunt and
# old, so it is eased. ANSELM_FACE=sheet keeps the approved sheet-fitted head.
FACE_SOURCE = os.environ.get('ANSELM_FACE', 'closeup')
if FACE_SOURCE == 'closeup':
    for k in ('head-square', 'chin-bones-incr', 'chin-width-incr'):
        SPEC['targets'].pop(k)
    SPEC['targets'].update({
        'head-fat-decr': 0.4, 'l-cheek-volume-decr': 0.35, 'r-cheek-volume-decr': 0.35, 'head-scale-horiz-decr': 0.75,
        'l-eye-trans-out': 0.95, 'r-eye-trans-out': 0.95,   # the narrowing pulls the eyes in with it
        'chin-triangle': 0.35, 'chin-width-decr': 0.4,
    })
HEAD_TOP = 1.806   # chin_z + head_h in character.py: the game rig's height

# The game rig's rest directions (character.py), for the character's left (+x); the right mirrors x.
REST = {
    'upperarm': (.072, .006, -.253), 'lowerarm': (.052, -.048, -.288), 'hand': (.014, -.014, -.109),
    'thigh': (.010, -.014, -.410), 'calf': (.012, .020, -.415),
}
HAND_ACROSS = (.55, .84, 0)  # index to little finger at rest: the palm faces the thigh, the index finger forward

log = Log('anselm_v2')
empty_scene()
body = make_body(SPEC)
log.write('body', spec=SPEC, verts=len(body.data.vertices))
factor = scale_to(body, HEAD_TOP)
log.write('scale', factor=round(factor, 4), head_top=HEAD_TOP, note='body only, applied before fitting parts (stage 1 scaled the parts twice)')

rig = HumanService.add_builtin_rig(body, 'game_engine')
parts = add_parts(body, SPEC)
meshes = [body, *parts.values()]
log.write('rig', rig='MPFB game_engine', bones=len(rig.data.bones), parts=sorted(parts),
          groups=sorted(g.name for g in body.vertex_groups if not g.name.startswith('joint-'))[:80])

before = {k: v.copy() for k, v in joints(body).items()}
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
    for n, direction in feet.items():   # feet stay flat on the ground, as they stood
        aim(pose[f'{n}_{side}'], direction)
bpy.ops.object.mode_set(mode='OBJECT')
update()
bake_rest(rig, meshes)
update()

after = {}
for name in ('upperarm_l', 'lowerarm_l', 'hand_l', 'thigh_l', 'calf_l', 'foot_l', 'head', 'neck_01', 'pelvis'):
    bone = rig.data.bones[name]
    after[name] = {'head': [round(c, 3) for c in rig.matrix_world @ bone.head_local], 'tail': [round(c, 3) for c in rig.matrix_world @ bone.tail_local]}
arm = rig.data.bones['upperarm_l']
tilt = (arm.tail_local - arm.head_local).normalized().angle(Vector((0, 0, -1)))
log.write('repose', from_pose='MPFB A-pose (arms ~41 deg)', to_pose='game rig rest (arms ~16 deg, palms to thighs)',
          upperarm_tilt_deg=round(tilt * 57.2958, 1), bones=after,
          before={k: before[k] for k in ('l-shoulder', 'l-elbow', 'l-hand', 'l-knee', 'l-ankle') if k in before})
print('REPOSE', round(tilt * 57.2958, 1), after)

# The face, painted from the sheet: landmarks on face_fit.py's 800 px renders of this head, paired with the same
# features in anselm_day_clothes_sheet.jpg (the near-front portrait, turned ~20 deg to his right, and the profile).
FIT_CAMERA = {'size': 800, 'half': .15, 'centre_z': 1.66, 'target_y': -.04}
FRONT = [
 ((311.25,365.6),(925.5,165.75)), ((487.5,365.6),(983.75,163)),
 ((350,365.6),(938.75,167)), ((448.75,365.6),(971.25,165)),
 ((275,365.6),(913,167)), ((525,365.6),(996.25,165)),
 ((356.25,337.5),(941.25,152)), ((443.75,337.5),(967.5,149.5)),
 ((243.75,336),(912.5,155)), ((562.5,336),(1002.5,150)),
 ((400,481.25),(950.5,200)), ((400,512.5),(953.75,206.25)),
 ((359.4,493.75),(939.5,202)), ((440.6,493.75),(966.25,202.5)),
 ((331.25,563.75),(935,227.5)), ((468.75,563.75),(973.75,226.25)), ((400,562.5),(955,225.5)),
 ((400,675),(958.75,266.25)),
 ((231.25,612.5),(921.25,230)), ((568.75,612.5),(1010,235)),
 ((209.4,381),(911.25,185)), ((590.6,381),(1020,180)),
 ((203,287.5),(910,135)), ((597,287.5),(1007.5,130)),
 ((400,177.5),(960,102.5)),
 ((631,340.6),(1042.5,147.5)), ((609,493.75),(1035,192.5)),
]
SIDE = [
 ((9.4,475),(1095.6,166)), ((53,500),(1109,173)), ((115.6,368.75),(1124,137)),
 ((50,540.6),(1109,182)), ((93.75,559.4),(1120,188)), ((62.5,581),(1112,193)),
 ((65.6,650),(1117,214)), ((93.75,681),(1127,222)), ((275,600),(1156,202)),
 ((368.75,340.6),(1195,125)), ((340.6,393.75),(1181,150)), ((340.6,503),(1184,169)), ((406,393.75),(1206,140)),
 ((60,335),(1104,126)),
]

SHEET_PATH = os.path.join(kit.ART, 'reference', 'Characters and Movement', 'Anselm', 'anselm_day_clothes_sheet.jpg')
HAIR_DARK = (.0070, .0044, .0030)   # '#140e0a' in linear
# The Kovarys are Mediterranean: light olive, not brown (owner, 2026-11-15). One set tone for face and body; the sheet's
# painted lighting is divided out of the portrait before it's projected (faceproject.delight).
SKIN_SRGB = (176, 140, 105)
TEXTURES = os.path.join(kit.ART, 'textures', 'anselm_v2')
# The lips on the sheet (cx, cy, rx, ry in sheet pixels, front then side): their own colour and volume are kept.
LIPS = [(954.5, 228, 25, 11), (1155, 203, 9, 10)]
# (y, z), front to back: the scalp above it is painted dark and the hair cards root there. A little under the sheet's
# hairline so no skin shows between the painted face and the hair.
HAIRLINE = [(-.20, 1.725), (-.15, 1.728), (-.12, 1.715), (-.07, 1.685), (0.0, 1.672), (.04, 1.63), (.08, 1.59), (.20, 1.59)]
# 2026-11-16: the owner's photo close-ups of Anselm (front and true profile, flat light; Gemini from a reference photo)
# dial the face in past the painted sheet. The same head landmarks, paired with the same features picked on the photos
# (2x grids). ANSELM_FACE=sheet rebuilds the approved sheet-painted face; the approved files are in
# art/archive/anselm_v2_approved_2026-11-16.
PHOTO_FRONT = [   # anselm_face_closeup_front.jpg pixels, in FRONT's order
 (234,331), (395,331), (265,336), (357.5,336), (202.5,334), (427.5,334), (265,302), (352.5,302), (182.5,307.5),
 (452.5,307.5), (317.5,430), (317.5,454), (280,440), (357.5,440), (257.5,506), (377.5,506), (317.5,506), (317.5,615),
 (207.5,554), (434,554), (172,340), (467,340), (176,290), (466,290), (317.5,162), (500,330), (485,440),
]
PHOTO_SIDE = [    # anselm_face_closeup_profile.jpg pixels (he faces right there), in SIDE's order
 (576,390), (540,411), (480,306), (539,452.5), (480,467.5), (536,475), (530,525), (500,562), (340,505), (210,305),
 (265,350), (255,425), (182,350), (545,265),
]
# The same landmarks on the photo-fitted head, followed vertex by vertex from FRONT and SIDE (landmarks_follow.py;
# body vertex ids front [1315, 8007, 62, 6887, 14, 6798, 181, 6957, 211, 6986, 297, 310, 322, 7084, 412, 7172, 509, 5171, 739, 7459, 5188, 11800, 5375, 11976, 251, 12012, 12328], side [7060, 7106, 11499, 7211, 10407, 7239, 11771, 11830, 7597, 12012, 12267, 12329, 12018, 6995]).
PHOTO_FIT_FRONT = [(324.32,373.73), (474.43,373.73), (345.82,374.98), (453.86,374.98), (281.03,374.98), (518.97,374.98), (357.14,346.91), (442.86,346.91), (262.58,345.42), (543.67,345.42), (400,490.36), (400.83,521.57), (364.38,502.86), (435.62,502.86), (339.76,572.71), (460.24,572.71), (400,571.47), (400,692.03), (260.74,598.02), (539.26,598.02), (235.74,390.33), (564.26,390.33), (230.81,297.04), (569.19,297.04), (400,187.25), (598,350.02), (578.96,496.26)]
PHOTO_FIT_SIDE = [(10.43,484.14), (53.96,509.1), (116.41,378.11), (50.95,549.59), (94.48,568.45), (63.42,591.16), (66.52,666.91), (94.62,698.21), (272.04,584.97), (369.04,350.02), (340.95,403.07), (339.71,509.5), (406.2,403.05), (60.93,344.42)]
os.makedirs(TEXTURES, exist_ok=True)
if FACE_SOURCE == 'closeup':
    FRONT = [(m, s) for m, (_, s) in zip(PHOTO_FIT_FRONT, FRONT)]
    SIDE = [(m, s) for m, (_, s) in zip(PHOTO_FIT_SIDE, SIDE)]
chin_z = render_to_world(*FRONT[17][0], FIT_CAMERA, 'front')[1]
jaw_z = render_to_world(*FRONT[18][0], FIT_CAMERA, 'front')[1]
if FACE_SOURCE == 'closeup':
    CLOSEUPS = os.path.join(kit.ART, 'reference', 'Characters and Movement', 'Anselm')
    SHEET_PATH, side_x0, side_w = compose_sheet(os.path.join(CLOSEUPS, 'anselm_face_closeup_front.jpg'),
                                                os.path.join(CLOSEUPS, 'anselm_face_closeup_profile.jpg'),
                                                os.path.join(TEXTURES, 'closeup_sheet.png'), mirror_side=True)
    sx = lambda x: side_x0 + side_w - 1 - x
    FRONT = [(m, s) for (m, _), s in zip(FRONT, PHOTO_FRONT)]
    SIDE = [(m, (sx(s[0]), s[1])) for (m, _), s in zip(SIDE, PHOTO_SIDE)]
    BROWS = [(223, 305, 52, 16, (1, 1, 1)), (402, 305, 56, 16, (1, 1, 1)), (sx(478), 268, 72, 14, (1, 1, 1))]
    LIPS = [(317.5, 513, 64, 22), (sx(520), 465, 22, 18)] + BROWS
    projection = FaceProjection(
        SHEET_PATH, FIT_CAMERA, FRONT, SIDE, front_box=(115, 130, 515, 630), side_box=(sx(600), 150, sx(170), 580),
        front_yaw_deg=0, chin_z=chin_z, jaw_z=jaw_z, hairline=HAIRLINE, skin_srgb=SKIN_SRGB, keep_regions=LIPS,
        scale=2.8, delit_path=os.path.join(TEXTURES, 'closeup_delit.png'))
else:
    projection = FaceProjection(
        SHEET_PATH, FIT_CAMERA, FRONT, SIDE, front_box=(872, 35, 1078, 300), side_box=(1086, 75, 1238, 248), front_yaw_deg=20,
        chin_z=chin_z, jaw_z=jaw_z, hairline=HAIRLINE, skin_srgb=SKIN_SRGB, keep_regions=LIPS,
        delit_path=os.path.join(TEXTURES, 'sheet_delit.png'))
skin, skin_stats = projection.apply(body, bpy.data.images['young_lightskinned_male_diffuse.png'], HAIR_DARK, 'anselm_v2_skin_face', 2048)
skin.filepath_raw = os.path.join(TEXTURES, 'skin_face.png')
skin.file_format = 'PNG'
skin.save()
# The eyes keep MPFB's brown iris, darkened toward the sheet's near-black eyes. (Projecting the sheet onto the eyeballs
# painted the lids on them.)
import numpy as np
eyes = parts['eyes']
eye_node = next(n for n in eyes.active_material.node_tree.nodes if n.type == 'TEX_IMAGE' and n.name == 'diffuseTexture')
source = eye_node.image
w, h = source.size
pixels = np.empty(w * h * 4, np.float32)
source.pixels.foreach_get(pixels)
pixels = pixels.reshape(-1, 4)
lum = pixels[:, :3].mean(1)
iris = lum < .55
# MPFB's 'brown' iris is red-brown and read as red eyes at game size: recoloured to a dark hazel-brown, keeping
# its own light and shade, then toward the sheet's near-black eyes.
pixels[iris, :3] = pixels[iris, :3].mean(1, keepdims=True) * np.array([1.0, .78, .55], np.float32) * .78
pixels[~iris, :3] *= (.58, .53, .47)  # the sclera dimmed and warmed: the sheet's eyes sit in shadow, never bright white
eye_image = bpy.data.images.new('anselm_v2_eyes', w, h)
eye_image.pixels.foreach_set(pixels.ravel())
eye_image.filepath_raw = os.path.join(TEXTURES, 'eyes.png')
eye_image.file_format = 'PNG'
eye_image.save()
eye_node.image = eye_image
eye_stats = {'source': source.name, 'recoloured_px': int(iris.sum()), 'iris': 'luminance x (1.0, .78, .55) x .78'}
# MPFB's skin node groups go: one plain material with the painted skin, as the game draws it.
painted = bpy.data.materials.new('anselm_skin_painted')
painted.use_nodes = True
bsdf = painted.node_tree.nodes['Principled BSDF']
tex = painted.node_tree.nodes.new('ShaderNodeTexImage')
tex.image = skin
painted.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = .62
body.data.materials.clear()
body.data.materials.append(painted)
log.write('face_paint', method='front portrait + mirrored profile projected through thin-plate warps from picked landmarks, baked (Cycles CPU, EMIT) into the MakeHuman UVs over the skin tinted to the sheet',
          sheet=os.path.basename(SHEET_PATH), face_source=FACE_SOURCE, front_landmarks=len(FRONT), side_landmarks=len(SIDE), skin=skin_stats, eyes=eye_stats,
          images=['textures/anselm_v2/skin_face.png (2048)', 'textures/anselm_v2/eyes.png'])

# Hair: medium length, wavy, tousled and near-black, parted a little to his left, loose locks over the forehead, over
# the tops of the ears and down to the collar. Hero cards, and a coarser set for the 6k cut (hidden here).
strands = haircards.strand_texture(os.path.join(TEXTURES, 'hair_strands.png'))
HAIR_LAYERS = {
    'anselm_hair': [dict(count=110, segments=5, offset=.004, puff=.014, width=(.042, .030), length=.8),
                    dict(count=170, segments=6, offset=.010, puff=.022, width=(.028, .017), length=1.0)],
    'anselm_hair_lod': [dict(count=34, segments=3, offset=.004, puff=.014, width=(.065, .045), length=.8),
                        dict(count=64, segments=4, offset=.010, puff=.03, width=(.045, .020), length=1.0)],
}
hair_stats = {}
for name, layers in HAIR_LAYERS.items():
    hair, hair_stats[name] = haircards.build(name, body, rig, HAIRLINE, strands, layers)
    hair.hide_render = name.endswith('_lod')
log.write('hair', method='haircards.py: roots farthest-point sampled on the scalp, grown along a combing field with gravity and per-strand waves, collided with the convex hull of the skull (ears and neck ignored), tapered ribbons with outward custom normals; strand atlas drawn in numpy',
          texture='textures/anselm_v2/hair_strands.png (512, RGBA)', hairline=HAIRLINE, layers=HAIR_LAYERS, result=hair_stats,
          iterations='5 test passes: sparse -> denser texture; ear wings (strands rode the ear surface) -> skull hull; blunt fringe -> swept locks; warm brown -> near-black')

rig.hide_set(True)
kit.review('chr_anselm_v2_body', .91, .97, {'front': 0, 'three_quarter': 35, 'side': 90, 'back': 180})
kit.review('chr_anselm_v2_body_head', 1.67, .2, {'front': 0, 'three_quarter': 35, 'side': 90}, size=(600, 600))
log.write('review', images=['review/chr_anselm_v2_body_*.png', 'review/chr_anselm_v2_body_head_*.png'], engine='EEVEE (CPU-rendered, no GPU)')
kit.save_blend('chr_anselm_v2_stage1')
