"""Imre, the Kovary villa's house steward: about 55, tall, thin and very correct, a long face, short grey hair combed
flat, a neat grey moustache; olive. From Prologue Cast/imre_sheet.jpg in sheet mode (build_human_v2.py)."""
import combed

SPEC = {
    'name': 'imre', 'age': 55, 'gender': 1.0, 'muscle': .35, 'weight': .3, 'proportions': .6, 'height': .8,
    'race': {'caucasian': 1.0, 'african': 0.0, 'asian': 0.0},
    'targets': {
        'head-oval': 0.4, 'head-scale-vert-incr': 0.4, 'head-fat-decr': 0.5, 'head-age-incr': 0.85,
        'l-cheek-volume-decr': 0.5, 'r-cheek-volume-decr': 0.5, 'l-cheek-bones-incr': 0.3, 'r-cheek-bones-incr': 0.3,
        'nose-scale-vert-incr': 0.5, 'nose-hump-incr': 0.3, 'nose-trans-down': 0.2, 'chin-height-incr': 0.3,
        'mouth-scale-horiz-incr': 0.2, 'l-eye-bag-incr': 0.6, 'r-eye-bag-incr': 0.6, 'eyebrows-trans-down': 0.2,
        'l-eye-eyefold-down': 0.4, 'r-eye-eyefold-down': 0.4, 'neck-scale-horiz-decr': 0.2,
    },
    'skin': 'middleage_caucasian_male', 'eyes': 'low-poly', 'eye_color': 'brown', 'eyebrows': 'eyebrow001',
    'eyelashes': 'eyelashes01', 'hair': None, 'clothes': ['male_elegantsuit01', 'shoes01'],
}
SCALE = 1.02
FACE_DIR, SHEET = 'Prologue Cast', 'imre_sheet.jpg'
PHOTO_FRONT = [
    (920, 183.3), (1000, 183.3), (939, 185), (981.7, 185), (901.7, 184), (1016.7, 184), (945, 165), (978.3, 165),
    (893.3, 168.3), (1030, 168.3), (961, 235), (961, 243.3), (943.3, 236.7), (980, 236.7), (933.3, 270), (990, 270),
    (961, 271.7), (961, 320), (900, 296.7), (1023.3, 296.7), (880, 190), (1045, 190), (883.3, 148), (1043.3, 148),
    (961, 90), (1056.7, 173.3), (1048.3, 233.3),
]
PHOTO_SIDE = [
    (1109.3, 226.7), (1130, 240), (1158.3, 183.3), (1135, 270), (1153.3, 273.3), (1135, 281.7), (1138.3, 303.3),
    (1153.3, 316.7), (1226, 290), (1276.7, 171.7), (1256.7, 203.3), (1261.7, 240), (1295, 200), (1130, 160),
]
FRONT_BOX, SIDE_BOX = (885, 100, 1040, 325), (1110, 100, 1300, 320)
PHOTO_SCALE = 1.35
KEEP_FRONT = [(918, 166, 22, 6, (1, 1, 1)), (1003, 166, 22, 6, (1, 1, 1)), (961, 276, 25, 5), (961, 258, 45, 10, (1, 1, 1))]
KEEP_SIDE = [(1140, 162, 12, 4, (1, 1, 1)), (1137, 277, 5, 7), (1145, 258, 18, 8, (1, 1, 1))]
CUT_FRONT = [[(870, 95), (905, 95), (888, 165), (870, 170)], [(1052, 95), (1017, 95), (1034, 165), (1052, 170)],
             [(880, 300), (905, 300), (925, 330), (880, 330)], [(1042, 300), (1017, 300), (997, 330), (1042, 330)]]
CUT_SIDE = [[(1180, 330), (1250, 305), (1330, 275), (1330, 335), (1180, 335)]]
SKIN_SRGB = (176, 140, 105)
HAIR_DARK = (.16, .155, .15)
HAIR_HEX = ('#6e6a65', '#a19c95')
DELIGHT_ARGS = {'region_clamp': (.05, 2.4), 'region_global': True}
BEARD = {'light': (.45, .43, .40), 'dark': (.14, .13, .12), 'cover': .9, 'density': .6, 'scale': 900.0,
         'moustache_only': True, 'reach': .016, 'lip_h': .008}
ROOT_FADE = .14                       # card roots fade into the painted scalp
STRAND_COLOURS = ('#6f6b66', '#9a958e', '#c2bdb5')
PAINT_HAIRLINE, HAIRLINE = combed.hairline()
STYLE = combed.style({'front': .10, 'crown': .09, 'side': .045, 'back': .045}, sideways=.25, gravity=.2, hold=.8)
HAIR_LAYERS = combed.layers(flat=True)
# A senior servant's black tailcoat (cut away in front, approximated by a short open coat), black waistcoat, white
# shirt and stiff collar, black bow tie, black trousers, polished shoes. White gloves come with the film props.
OUTFIT = {
    'hem': .60, 'flare': .10, 'belt': False, 'pockets': False, 'boots': False, 'watch_chain': False,
    'opening': [.20, .17, .10, .066, .064, .066, .058],
    'materials': {
        'coat': ('Fabric030', (.03, .028, .027), dict(scale=5, roughness=.85, normal=.5)),
        'trousers': ('Fabric031', (.035, .033, .032), dict(scale=6, normal=.5)),
        'shirt': ('Fabric001', (.94, .93, .90), dict(scale=4, normal=.4)),
        'waistcoat': ('Fabric030', (.035, .033, .032), dict(scale=6, roughness=.8, normal=.5)),
        'cravat': ('Fabric001', (.02, .02, .02), dict(scale=6, roughness=.5, normal=.4)),
        'boots': ('Leather033A', (.03, .028, .026), dict(scale=3, roughness=.3)),
    },
    'wear': {'coat': dict(scuff_amount=.04, dirt_amount=.04), 'waistcoat': dict(scuff=.4, scuff_amount=.04, scale=5.0)},
    'buttons': (.02, .02, .02),
}
PALETTE = {'coat': '#232120', 'trousers': '#262423', 'shirt': '#c2beb6', 'waistcoat': '#262423', 'cravat': '#1a1919',
           'boots': '#1a1715'}
