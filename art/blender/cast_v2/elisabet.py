"""Elisabet Kovary, Anselm's mother: about 46, graceful and quick, bright teasing dark eyes and laugh lines, dark brown
hair in a soft 1898 pompadour with a knot; light olive like every Kovary. A plum wool travelling suit with modest
leg-of-mutton sleeves and an ivory high collar. From Prologue Cast/elisabet_sheet.jpg in sheet mode
(build_human_v2.py, then build_human_v2_dress.py). The hat, gloves and braid trim come with the film props."""
import combed

SPEC = {
    'name': 'elisabet', 'age': 46, 'gender': 0.0, 'muscle': .4, 'weight': .45, 'proportions': .65, 'height': .5,
    'race': {'caucasian': 1.0, 'african': 0.0, 'asian': 0.0},
    'targets': {
        'head-oval': 0.3, 'head-age-incr': 0.3, 'l-cheek-bones-incr': 0.3, 'r-cheek-bones-incr': 0.3,
        'l-cheek-volume-decr': 0.2, 'r-cheek-volume-decr': 0.2, 'nose-scale-vert-incr': 0.2,
        'mouth-upperlip-volume-incr': 0.3, 'mouth-lowerlip-volume-incr': 0.3, 'mouth-scale-horiz-incr': 0.2,
        'l-eye-bag-incr': 0.3, 'r-eye-bag-incr': 0.3,
    },
    'skin': 'middleage_caucasian_female', 'eyes': 'low-poly', 'eye_color': 'brown', 'eyebrows': 'eyebrow010',
    'eyelashes': 'eyelashes02', 'hair': None, 'clothes': ['shoes01'],
}
SCALE = .92
FACE_DIR, SHEET = 'Prologue Cast', 'elisabet_sheet.jpg'
PHOTO_FRONT = [
    (920, 204), (988.3, 204), (936.7, 206), (973.3, 206), (903.3, 204), (1003.3, 204), (943.3, 189.3), (968.3, 189.3),
    (898.3, 191.7), (1011.7, 191.7), (956, 241.7), (956, 250), (940.7, 244), (971, 244), (928.3, 272.7), (983.3, 272.7),
    (956, 273.3), (956, 316.7), (900, 291.7), (1011.7, 291.7), (890, 210), (1026.7, 210), (890, 176), (1028.3, 176),
    (956, 131.7), (1031.7, 200), (1026.7, 240),
]
PHOTO_SIDE = [
    (1115, 233.3), (1131.7, 240), (1155, 201.7), (1133.3, 260), (1150, 265), (1135, 270), (1138.3, 291.7),
    (1153.3, 305), (1211, 277), (1256.7, 201.7), (1236.7, 220), (1238.3, 243.3), (1268.3, 216.7), (1141.7, 176.7),
]
FRONT_BOX, SIDE_BOX = (893, 135, 1022, 318), (1112, 135, 1275, 315)
PHOTO_SCALE = 1.1
KEEP_FRONT = [(920, 192, 22, 6, (1, 1, 1)), (990, 192, 22, 6, (1, 1, 1)), (956, 273, 27, 7)]
KEEP_SIDE = [(1145, 178, 12, 4, (1, 1, 1)), (1137, 265, 5, 7)]
CUT_FRONT = [[(870, 130), (895, 130), (889, 210), (893, 260), (900, 292), (870, 300)],
             [(1040, 130), (1018, 130), (1027, 200), (1020, 250), (1013, 292), (1040, 300)]]
SKIN_SRGB = (176, 140, 105)
HAIR_DARK = (.02, .012, .008)
HAIR_HEX = ('#2a1d16', '#5a4232')
DELIGHT_ARGS = {'region_clamp': (.05, 2.4), 'region_global': True}
ROOT_FADE = .14                       # card roots fade into the painted scalp
STRAND_COLOURS = ('#2a1d16', '#3b2a20', '#5a4232')
PAINT_HAIRLINE, HAIRLINE = combed.hairline()
BUN = {'centre': (0.0, .075, 1.745), 'radii': (.05, .035, .045), 'count': 180, 'length': .10}
STYLE = combed.updo(BUN['centre'], {'front': .24, 'crown': .17, 'side': .19, 'back': .11}, pomp=.5)
HAIR_LAYERS = combed.layers(volume=1.8)    # the pompadour's fullness
SKIRT_X = .5
DRESS = {
    'sleeve_puff': .035, 'collar_top': 1.555, 'hem_z': .035, 'hem_rx': .30, 'hem_ry': .28, 'back': .045, 'gores': 12, 'folds': .04,
    'materials': {
        'coat': ('Fabric030', (.20, .05, .11), dict(scale=5, roughness=.9, normal=.5)),
        'waistcoat': ('Fabric030', (.20, .05, .11), dict(scale=5, roughness=.9, normal=.5)),
        'shirt': ('Fabric001', (.85, .80, .70), dict(scale=4, normal=.4)),
        'boots': ('Leather033A', (.04, .03, .026), dict(scale=3, roughness=.4)),
    },
    'wear': {'coat': dict(scuff_amount=.04, dirt_amount=.08)},
}
OUTFIT = {'hem': DRESS['hem_z']}       # the export's spring bones run to the hem
PALETTE = {'coat': '#4a2236', 'waistcoat': '#4a2236', 'shirt': '#c9bfae', 'boots': '#1e1816'}
