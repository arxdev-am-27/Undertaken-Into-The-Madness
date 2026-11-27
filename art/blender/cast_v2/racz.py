"""Captain Lorant Racz, Royal Police of Varenna: about 45, broad-shouldered and formal, a kind tired face, short dark
hair greying at the sides, a full dark moustache; olive. Dark navy tunic with a standing collar, a row of brass
buttons and red piping. From Prologue Cast/racz_sheet.jpg in sheet mode (build_human_v2.py)."""
import combed

SPEC = {
    'name': 'racz', 'age': 45, 'gender': 1.0, 'muscle': .7, 'weight': .6, 'proportions': .6, 'height': .6,
    'race': {'caucasian': 1.0, 'african': 0.0, 'asian': 0.0},
    'targets': {
        'head-square': 0.4, 'head-fat-incr': 0.2, 'head-age-incr': 0.6, 'l-cheek-bones-incr': 0.3,
        'r-cheek-bones-incr': 0.3, 'chin-width-incr': 0.4, 'chin-bones-incr': 0.3, 'nose-scale-horiz-incr': 0.3,
        'nose-volume-incr': 0.3, 'nose-hump-incr': 0.2, 'mouth-scale-horiz-incr': 0.2, 'l-eye-bag-incr': 0.6,
        'r-eye-bag-incr': 0.6, 'eyebrows-trans-down': 0.3, 'l-eye-eyefold-down': 0.4, 'r-eye-eyefold-down': 0.4,
        'neck-scale-horiz-incr': 0.4, 'torso-vshape-incr': 0.3,
    },
    'skin': 'middleage_caucasian_male', 'eyes': 'low-poly', 'eye_color': 'brown', 'eyebrows': 'eyebrow001',
    'eyelashes': 'eyelashes01', 'hair': None, 'clothes': ['male_elegantsuit01', 'shoes01'],
}
SCALE = 1.0
FACE_DIR, SHEET = 'Prologue Cast', 'racz_sheet.jpg'
PHOTO_FRONT = [
    (958.3, 171.7), (1028.3, 171.7), (975, 174), (1011.7, 174), (943.3, 172.7), (1043.3, 172.7), (983.3, 153.3),
    (1006.7, 153.3), (936.7, 158.3), (1053.3, 158.3), (996, 210), (996, 218.3), (978.3, 211.7), (1013.3, 211.7),
    (976.7, 245), (1016.7, 245), (996, 243.3), (996, 288.3), (940, 263.3), (1052, 263.3), (925, 178.3), (1067, 178.3),
    (930, 143.3), (1062, 143.3), (996, 86.7), (1083.7, 163.3), (1070.3, 221.7),
]
PHOTO_SIDE = [
    (1140, 211.7), (1156.7, 218.3), (1181.7, 173.3), (1156.7, 241.7), (1173.3, 245), (1158.3, 250), (1160, 270),
    (1173.3, 283.3), (1242.7, 258.7), (1280, 160), (1268.3, 190), (1270, 216.7), (1298.3, 190), (1160, 153.3),
]
FRONT_BOX, SIDE_BOX = (925, 95, 1067, 295), (1135, 95, 1305, 300)
PHOTO_SCALE = 1.15
KEEP_FRONT = [(960, 155, 24, 7, (1, 1, 1)), (1031, 155, 24, 7, (1, 1, 1)), (996, 248, 18, 5), (996, 230, 40, 12, (1, 1, 1))]
KEEP_SIDE = [(1170, 155, 12, 5, (1, 1, 1)), (1158, 247, 5, 6), (1165, 232, 15, 10, (1, 1, 1))]
# The temple hair and the tunic's standing collar (front and profile) stay off the skin.
CUT_FRONT = [[(900, 90), (935, 90), (928, 165), (900, 170)], [(1092, 90), (1057, 90), (1064, 165), (1092, 170)],
             [(900, 258), (935, 258), (960, 290), (996, 300), (1032, 290), (1057, 258), (1095, 258), (1095, 330), (900, 330)]]
CUT_SIDE = [[(1190, 320), (1210, 300), (1310, 258), (1330, 258), (1330, 330), (1190, 330)]]
SKIN_SRGB = (176, 140, 105)
HAIR_DARK = (.02, .018, .016)
HAIR_HEX = ('#1f1c1a', '#4f4b47')
DELIGHT_ARGS = {'region_clamp': (.05, 2.4), 'region_global': True}
BEARD = {'light': (.05, .042, .036), 'dark': (.012, .01, .009), 'cover': .95, 'density': .5, 'scale': 900.0,
         'moustache_only': True, 'reach': .012, 'lip_h': .008}
ROOT_FADE = .14                       # card roots fade into the painted scalp
STRAND_COLOURS = ('#1f1c1a', '#2c2825', '#6f6b66')
PAINT_HAIRLINE, HAIRLINE = combed.hairline()
STYLE = combed.style({'front': .09, 'crown': .08, 'side': .04, 'back': .04}, sideways=.2, gravity=.2, hold=.8)
HAIR_LAYERS = combed.layers(flat=True)
# The uniform: a closed dark navy tunic to the upper thigh with brass buttons, dark navy trousers, black leather belt,
# polished black boots. The red piping and stripe, collar badges and the cap come with the film pass.
OUTFIT = {
    'hem': .80, 'flare': .06, 'belt': True, 'pockets': False, 'boots': True, 'watch_chain': False,
    'opening': [.02, .02, .015, .012, .012, .02, .03],
    'materials': {
        'coat': ('Fabric030', (.022, .028, .055), dict(scale=5, roughness=.9, normal=.5)),
        'trousers': ('Fabric031', (.022, .026, .05), dict(scale=6, normal=.5)),
        'shirt': ('Fabric001', (.9, .88, .84), dict(scale=4, normal=.4)),
        'waistcoat': ('Fabric030', (.022, .028, .055), dict(scale=6, roughness=.9, normal=.5)),
        'cravat': ('Fabric001', (.022, .028, .055), dict(scale=6, normal=.4)),
        'boots': ('Leather033A', (.025, .022, .02), dict(scale=3, roughness=.3)),
    },
    'wear': {'coat': dict(scuff_amount=.05, dirt_amount=.05), 'boots': dict(hem_z=.0, dirt_amount=.08, scuff_amount=.06)},
    'buttons': (.62, .46, .16),
}
PALETTE = {'coat': '#1f2433', 'trousers': '#1f2330', 'shirt': '#bdb8ae', 'waistcoat': '#1f2433', 'cravat': '#1f2433',
           'boots': '#1a1715'}
