"""Dora, the young housemaid: about 17, slim and lively, mischievous dark eyes, full cheeks, a dusting of freckles,
thick dark hair pinned up under a white frilled cap; olive. A black maid's dress, white collar and cuffs, a white bib
apron with shoulder straps. About 5 ft 4 in. From Prologue Cast/dora_sheet.jpg in sheet mode (build_human_v2.py,
build_human_v2_dress.py)."""
import combed

SPEC = {
    'name': 'dora', 'age': 17, 'gender': 0.0, 'muscle': .45, 'weight': .48, 'proportions': .6, 'height': .4,
    'race': {'caucasian': 1.0, 'african': 0.0, 'asian': 0.0},
    'targets': {
        'head-round': 0.3, 'l-cheek-volume-incr': 0.4, 'r-cheek-volume-incr': 0.4, 'mouth-lowerlip-volume-incr': 0.4,
        'mouth-upperlip-volume-incr': 0.3, 'nose-scale-horiz-incr': 0.2, 'eyebrows-trans-down': 0.1,
    },
    'skin': 'young_caucasian_female', 'eyes': 'low-poly', 'eye_color': 'brown', 'eyebrows': 'eyebrow010',
    'eyelashes': 'eyelashes02', 'hair': None, 'clothes': ['shoes01'],
}
SCALE = .90                            # about 5 ft 4 in against Anselm's 5 ft 11
FACE_DIR, SHEET = 'Prologue Cast', 'dora_sheet.jpg'
PHOTO_FRONT = [
    (945, 228.3), (1020, 228.3), (965, 230), (1001.7, 230), (928.3, 228.3), (1038.3, 228.3), (970, 210), (998.3, 210),
    (918.3, 215), (1046.7, 213.3), (983.3, 268.3), (983.3, 276.7), (966.7, 270.7), (1001, 270.7), (955, 300.7),
    (1011.7, 300.7), (983.3, 301.7), (983.3, 345), (925, 323.3), (1041.7, 323.3), (909, 236.7), (1056.7, 236.7),
    (911.7, 199), (1053.3, 199), (983.3, 150), (1067, 233), (1061.7, 275),
]
PHOTO_SIDE = [
    (1133.3, 258.3), (1150, 266.7), (1173.3, 226.7), (1145, 283.3), (1166.7, 290), (1148.3, 296.7), (1153.3, 320),
    (1171.7, 331.7), (1225.3, 302), (1265, 230), (1250, 246.7), (1253.3, 268.3), (1275, 243.3), (1155, 201.7),
]
FRONT_BOX, SIDE_BOX = (912, 160, 1055, 345), (1135, 160, 1275, 340)
PHOTO_SCALE = 1.15
KEEP_FRONT = [(945, 212, 25, 6, (1, 1, 1)), (1022, 212, 25, 6, (1, 1, 1)), (983, 302, 28, 8)]
KEEP_SIDE = [(1162, 203, 12, 4, (1, 1, 1)), (1150, 290, 5, 8)]
CUT_FRONT = [[(905, 150), (925, 150), (912, 225), (905, 230)], [(1065, 150), (1040, 150), (1055, 225), (1065, 230)]]
SKIN_SRGB = (176, 140, 105)
HAIR_DARK = (.01, .008, .007)
HAIR_HEX = ('#141110', '#3a302a')
DELIGHT_ARGS = {'region_clamp': (.05, 2.4), 'region_global': True}
ROOT_FADE = .14                       # card roots fade into the painted scalp
STRAND_COLOURS = ('#141110', '#231d19', '#3a302a')
PAINT_HAIRLINE, HAIRLINE = combed.hairline()
BUN = {'centre': (0.0, .078, 1.71), 'radii': (.045, .032, .04), 'count': 160, 'length': .09}
STYLE = combed.updo(BUN['centre'], {'front': .22, 'crown': .17, 'side': .17, 'back': .10}, pomp=.3)
HAIR_LAYERS = combed.layers()
SKIRT_X = .5
DRESS = {
    'collar_top': 1.53, 'hem_z': .26, 'hem_rx': .24, 'hem_ry': .22, 'stockings': True, 'back': .02, 'gores': 12, 'folds': .035,
    'apron': {'bottom': .33, 'half_angle': 65, 'bib': True, 'bib_top': 1.36, 'bib_half': .07, 'straps': True, 'strap_w': .035},
    'cap': {'centre': (0.0, .025, 1.822), 'radius': .09, 'tilt_deg': -25, 'dome': .03},
    'materials': {
        'coat': ('Fabric030', (.028, .026, .025), dict(scale=5, roughness=1.0, normal=.6)),
        'waistcoat': ('Fabric030', (.028, .026, .025), dict(scale=5, roughness=1.0, normal=.6)),
        'shirt': ('Fabric001', (.93, .92, .89), dict(scale=4, normal=.5)),
        'boots': ('Leather033A', (.03, .028, .026), dict(scale=3, roughness=.45)),
    },
    'wear': {'coat': dict(scuff_amount=.05, dirt_amount=.1)},
}
OUTFIT = {'hem': DRESS['hem_z']}
PALETTE = {'coat': '#1f1d1c', 'waistcoat': '#1f1d1c', 'shirt': '#cfccc5', 'boots': '#1a1715'}
