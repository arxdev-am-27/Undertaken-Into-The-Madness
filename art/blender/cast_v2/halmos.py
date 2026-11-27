"""Advocate Benedek Halmos, the family lawyer: about 62, thin, precise and tired, a high forehead, thinning grey hair
combed back, grey mutton-chop whiskers; olive, pale from indoor work. From Prologue Cast/halmos_sheet.jpg in sheet
mode (build_human_v2.py). The pince-nez is a film prop."""
import combed

SPEC = {
    'name': 'halmos', 'age': 62, 'gender': 1.0, 'muscle': .3, 'weight': .35, 'proportions': .55, 'height': .5,
    'race': {'caucasian': 1.0, 'african': 0.0, 'asian': 0.0},
    'targets': {
        'head-oval': 0.3, 'head-scale-vert-incr': 0.25, 'head-age-incr': 1.0, 'forehead-scale-vert-incr': 0.5,
        'l-cheek-volume-decr': 0.4, 'r-cheek-volume-decr': 0.4, 'nose-scale-vert-incr': 0.4, 'nose-hump-incr': 0.2,
        'nose-point-width-incr': 0.3, 'mouth-scale-horiz-incr': 0.3, 'mouth-angles-down': 0.4, 'l-eye-bag-incr': 0.8,
        'r-eye-bag-incr': 0.8, 'l-eye-eyefold-down': 0.7, 'r-eye-eyefold-down': 0.7, 'neck-double-incr': 0.2,
    },
    'skin': 'old_caucasian_male', 'eyes': 'low-poly', 'eye_color': 'brown', 'eyebrows': 'eyebrow001',
    'eyelashes': 'eyelashes01', 'hair': None, 'clothes': ['male_elegantsuit01', 'shoes01'],
}
SCALE = .97
FACE_DIR, SHEET = 'Prologue Cast', 'halmos_sheet.jpg'
PHOTO_FRONT = [
    (941.7, 206.7), (1020, 206.7), (961.7, 208.3), (1001.7, 208.3), (923.3, 208.3), (1038.3, 208.3), (970, 188.3),
    (993.3, 188.3), (916.7, 190), (1045, 190), (981, 256.7), (981, 266.7), (963.3, 258.3), (1000, 258.3), (950, 295),
    (1015, 295), (981, 294), (981, 340), (913.3, 310), (1050, 310), (895, 213.3), (1066.7, 213.3), (901.7, 171.7),
    (1060, 171.7), (981, 95), (1075, 200), (1071.7, 256.7),
]
PHOTO_SIDE = [
    (1128.3, 256.7), (1148.3, 263.3), (1176.7, 205), (1151.7, 283.3), (1175, 290), (1155, 296.7), (1158.3, 320),
    (1176.7, 338.3), (1243, 306), (1290, 193.3), (1273.3, 223.3), (1275, 258.3), (1306.7, 223.3), (1150, 186.7),
]
FRONT_BOX, SIDE_BOX = (895, 100, 1068, 345), (1125, 100, 1320, 340)
PHOTO_SCALE = 1.3
KEEP_FRONT = [(943, 190, 25, 6, (1, 1, 1)), (1019, 190, 25, 6, (1, 1, 1)), (981, 296, 28, 5),
              (915, 300, 25, 40, (1, 1, 1)), (1048, 300, 25, 40, (1, 1, 1))]
KEEP_SIDE = [(1160, 188, 12, 4, (1, 1, 1)), (1153, 292, 5, 6), (1225, 300, 40, 40, (1, 1, 1))]
CUT_FRONT = [[(865, 95), (905, 95), (898, 200), (865, 205)], [(1097, 95), (1057, 95), (1064, 200), (1097, 205)]]
CUT_SIDE = [[(1195, 350), (1250, 330), (1330, 290), (1330, 350)]]
SKIN_SRGB = (180, 146, 112)           # olive, a shade paler from indoor work
HAIR_DARK = (.17, .165, .16)
HAIR_HEX = ('#77736d', '#aaa59e')
DELIGHT_ARGS = {'region_clamp': (.05, 2.4), 'region_global': True}
BEARD = {'light': (.42, .41, .39), 'dark': (.12, .115, .11), 'cover': .75, 'density': .7, 'scale': 900.0,
         'cheek': .016, 'sideburn': .03, 'under': .03, 'lip_h': .009, 'clear_centre': True}
ROOT_FADE = .14                       # card roots fade into the painted scalp
STRAND_COLOURS = ('#77736d', '#a39e97', '#c9c4bc')
PAINT_HAIRLINE, HAIRLINE = combed.hairline(raise_front=.018)
STYLE = combed.style({'front': .08, 'crown': .10, 'side': .05, 'back': .06}, gravity=.2, hold=.8)
HAIR_LAYERS = combed.layers(.8, flat=True)
# A black frock coat, old-fashioned and a little shiny at the elbows; dark waistcoat, high collar, black cravat, grey
# trousers, black shoes.
OUTFIT = {
    'hem': .50, 'flare': .14, 'belt': False, 'pockets': False, 'boots': False, 'watch_chain': False,
    'opening': [.11, .095, .075, .066, .066, .068, .058],
    'materials': {
        'coat': ('Fabric030', (.035, .033, .032), dict(scale=5, roughness=.7, normal=.5)),
        'trousers': ('Fabric031', (.16, .155, .15), dict(scale=6, normal=.6)),
        'shirt': ('Fabric001', (.9, .88, .83), dict(scale=4, normal=.4)),
        'waistcoat': ('Fabric030', (.05, .045, .042), dict(scale=6, roughness=.8, normal=.5)),
        'cravat': ('Fabric001', (.02, .02, .02), dict(scale=6, normal=.4)),
        'boots': ('Leather033A', (.03, .028, .026), dict(scale=3, roughness=.45)),
    },
    'wear': {'coat': dict(scuff_amount=.15, dirt_amount=.08), 'waistcoat': dict(scuff=.8, scuff_amount=.1, scale=5.0)},
    'buttons': (.02, .02, .02),
}
PALETTE = {'coat': '#252321', 'trousers': '#4a4846', 'shirt': '#b8b2a6', 'waistcoat': '#2b2826', 'cravat': '#1a1919',
           'boots': '#1a1715'}
