"""Margit, the Kovary villa's housekeeper: about 60, sturdy, kind and unsentimental, grey hair in a tight bun, heavy-
lidded watchful eyes; olive, weathered. A plain high-necked black wool dress, small white collar and cuffs, a long
white work apron. From Prologue Cast/margit_sheet.jpg in sheet mode (build_human_v2.py, build_human_v2_dress.py).
The chatelaine of keys comes with the film props."""
import combed

SPEC = {
    'name': 'margit', 'age': 60, 'gender': 0.0, 'muscle': .45, 'weight': .6, 'proportions': .5, 'height': .4,
    'race': {'caucasian': 1.0, 'african': 0.0, 'asian': 0.0},
    'targets': {
        'head-age-incr': 0.9, 'head-square': 0.2, 'l-cheek-volume-decr': 0.2, 'r-cheek-volume-decr': 0.2,
        'mouth-angles-down': 0.4, 'l-eye-bag-incr': 0.7, 'r-eye-bag-incr': 0.7, 'l-eye-eyefold-down': 0.6,
        'r-eye-eyefold-down': 0.6, 'nose-scale-vert-incr': 0.3, 'nose-hump-incr': 0.2,
    },
    'skin': 'old_caucasian_female', 'eyes': 'low-poly', 'eye_color': 'brown', 'eyebrows': 'eyebrow010',
    'eyelashes': 'eyelashes02', 'hair': None, 'clothes': ['shoes01'],
}
SCALE = .91
FACE_DIR, SHEET = 'Prologue Cast', 'margit_sheet.jpg'
PHOTO_FRONT = [
    (986.7, 193.3), (1056.7, 193.3), (1005, 195), (1041, 195), (971.7, 193.3), (1071.7, 193.3), (1010, 175),
    (1036.7, 175), (965, 178.3), (1081.7, 178.3), (1023.3, 233.3), (1023.3, 243.3), (1006.7, 235), (1040, 235),
    (996.7, 265), (1051.7, 265), (1023.3, 265), (1023.3, 310), (965, 286.7), (1081.7, 286.7), (950, 200), (1098.3, 200),
    (948.3, 164), (1100, 164), (1023.3, 121.7), (1106.7, 186.7), (1101.7, 243.3),
]
PHOTO_SIDE = [
    (1141.7, 230), (1160, 236.7), (1181.7, 195), (1160, 253.3), (1176.7, 258.3), (1161.7, 263.3), (1165, 286.7),
    (1180, 298.3), (1237.7, 270.3), (1280, 188.3), (1261.7, 213.3), (1265, 240), (1291.7, 213.3), (1166.7, 173.3),
]
FRONT_BOX, SIDE_BOX = (955, 128, 1093, 312), (1138, 125, 1290, 305)
PHOTO_SCALE = 1.15
KEEP_FRONT = [(987, 178, 22, 6, (1, 1, 1)), (1059, 178, 22, 6, (1, 1, 1)), (1023, 265, 27, 5)]
KEEP_SIDE = [(1170, 175, 12, 4, (1, 1, 1)), (1163, 258, 5, 6)]
CUT_FRONT = [[(935, 120), (960, 120), (950, 195), (935, 200)], [(1112, 120), (1087, 120), (1097, 195), (1112, 200)]]
SKIN_SRGB = (174, 138, 104)           # olive, weathered
HAIR_DARK = (.15, .145, .14)
HAIR_HEX = ('#6f6b66', '#a8a39c')
DELIGHT_ARGS = {'region_clamp': (.05, 2.4), 'region_global': True}
ROOT_FADE = .14                       # card roots fade into the painted scalp
STRAND_COLOURS = ('#6f6b66', '#8f8a84', '#b3aea7')
PAINT_HAIRLINE, HAIRLINE = combed.hairline()
BUN = {'centre': (0.0, .078, 1.70), 'radii': (.036, .028, .034), 'count': 140, 'length': .08}
STYLE = combed.updo(BUN['centre'], {'front': .22, 'crown': .17, 'side': .16, 'back': .09})
HAIR_LAYERS = combed.layers(flat=True)
SKIRT_X = .5
DRESS = {
    'collar_top': 1.53, 'hem_z': .11, 'hem_rx': .29, 'hem_ry': .27, 'back': .03, 'gores': 12, 'folds': .035,
    'apron': {'bottom': .27, 'half_angle': 55},
    'materials': {
        'coat': ('Fabric030', (.028, .026, .025), dict(scale=5, roughness=1.0, normal=.6)),
        'waistcoat': ('Fabric030', (.028, .026, .025), dict(scale=5, roughness=1.0, normal=.6)),
        'shirt': ('Fabric001', (.90, .89, .85), dict(scale=4, normal=.5)),
        'boots': ('Leather033A', (.03, .028, .026), dict(scale=3, roughness=.5)),
    },
    'wear': {'coat': dict(scuff_amount=.08, dirt_amount=.15)},
}
OUTFIT = {'hem': DRESS['hem_z']}
PALETTE = {'coat': '#1f1d1c', 'waistcoat': '#1f1d1c', 'shirt': '#c8c4bb', 'boots': '#1a1715'}
