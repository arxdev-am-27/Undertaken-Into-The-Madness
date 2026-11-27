"""Dr. Matthias Kovary, Anselm's father, a surgeon: about 52, lean and upright, dark hair silvering at the temples and
swept back, a trimmed short beard and moustache; light olive like every Kovary. His son's face structure, older.
Built from his character sheet (Prologue Cast/matthias_sheet.jpg, front portrait and left-facing profile) in sheet
mode with build_human_v2.py; the head landmarks are followed from Toby's head (follow.sh)."""
from mathutils import Vector

import haircards

SPEC = {
    'name': 'matthias', 'age': 52, 'gender': 1.0, 'muscle': .5, 'weight': .42, 'proportions': .65, 'height': .6,
    'race': {'caucasian': 1.0, 'african': 0.0, 'asian': 0.0},
    'targets': {   # Anselm's sheet-fitted head (the same structure), aged
        'head-square': 0.35, 'head-oval': 0.15, 'head-fat-decr': 0.2, 'head-scale-vert-incr': 0.15,
        'head-age-incr': 0.85, 'l-cheek-bones-incr': 0.6, 'r-cheek-bones-incr': 0.6, 'l-cheek-volume-decr': 0.5,
        'r-cheek-volume-decr': 0.5, 'chin-bones-incr': 0.45, 'chin-width-incr': 0.3, 'chin-prominent-incr': 0.25,
        'nose-scale-vert-incr': 0.5, 'nose-trans-down': 0.2, 'nose-width1-incr': 0.25, 'nose-point-width-decr': 0.1,
        'nose-greek-incr': 0.3, 'mouth-scale-horiz-incr': 0.3, 'mouth-upperlip-volume-incr': 0.15,
        'mouth-lowerlip-volume-incr': 0.3, 'l-eye-push1-in': 0.5, 'r-eye-push1-in': 0.5, 'l-eye-height2-decr': 0.5,
        'r-eye-height2-decr': 0.5, 'l-eye-bag-incr': 0.6, 'r-eye-bag-incr': 0.6, 'eyebrows-trans-down': 0.35,
        'eyebrows-trans-forward': 0.4, 'forehead-nubian-incr': 0.3, 'nose-scale-depth-incr': 0.3,
        'l-eye-eyefold-down': 0.5, 'r-eye-eyefold-down': 0.5, 'torso-vshape-incr': 0.15,
    },
    'skin': 'middleage_caucasian_male', 'eyes': 'low-poly', 'eye_color': 'brown', 'eyebrows': 'eyebrow001',
    'eyelashes': 'eyelashes01', 'hair': None, 'clothes': ['male_elegantsuit01', 'shoes01'],
}
SCALE = .99

FACE_DIR = 'Prologue Cast'
SHEET = 'matthias_sheet.jpg'
# matthias_sheet.jpg pixels, in faceproject's order (front: pupils, inner and outer eye corners, inner and outer brows,
# nose tip, subnasale, nose wings, mouth corners, mouth, chin, jaw angles, face edge at the eyes, temples, hairline,
# ear top, ear lobe; side: nose tip, subnasale, eye, upper lip, mouth corner, lower lip, chin front, chin bottom, jaw
# angle, ear top, ear front, lobe, ear back, brow). Chin and jaw are estimated under the beard.
PHOTO_FRONT = [
    (930, 210.5), (1000, 210.5), (945.5, 211), (982.5, 211), (913.75, 210.5), (1016, 210.5), (952.5, 196), (976, 196),
    (904, 200), (1027.5, 199), (965, 257.5), (965, 265), (948.75, 260), (982.5, 260), (936, 286), (996, 286),
    (965, 287.5), (965, 333), (899, 306), (1031, 306), (891, 215), (1039, 215), (900.5, 179.5), (1030, 179.5),
    (965, 132), (1056, 207), (1042.5, 265),
]
PHOTO_SIDE = [
    (1099.3, 254), (1116.7, 266.7), (1141, 212), (1118, 281.7), (1133, 286.7), (1120, 293.3), (1123, 313), (1132, 332),
    (1205, 301.6), (1250, 198.3), (1233.3, 230), (1236.7, 261.7), (1268.3, 220), (1120, 198),
]
FRONT_BOX = (888, 142, 1042, 350)      # below the sheet's hairline: the scalp is painted, not projected
SIDE_BOX = (1095, 150, 1290, 345)
PHOTO_SCALE = 1.2                     # eye to chin ~122 px
KEEP_FRONT = [(928, 198, 24, 6, (1, 1, 1)), (1001, 198, 24, 6, (1, 1, 1)), (966, 288, 22, 6),
              (965, 315, 62, 34, (1, 1, 1)), (965, 276, 32, 8, (1, 1, 1))]
KEEP_SIDE = [(1133, 195, 14, 4, (1, 1, 1)), (1121, 287, 6, 8), (1168, 300, 48, 32, (1, 1, 1))]
CHIN_DROP, JAW_DROP = .006, .010

SKIN_SRGB = (176, 140, 105)           # the Kovary light olive
HAIR_DARK = (.012, .010, .009)
HAIR_HEX = ('#1e1b19', '#4a4643')
DELIGHT_ARGS = {'region_clamp': (.05, 2.4), 'region_global': True}
BEARD = {'light': (.085, .072, .062), 'dark': (.016, .013, .011), 'cover': .85, 'density': .8, 'scale': 900.0,
         'cheek': .004, 'sideburn': .02, 'under': .03, 'lip_h': .009}
ROOT_FADE = .14                       # card roots fade into the painted scalp
STRAND_COLOURS = ('#1d1a17', '#2f2b28', '#8a857f')
# A high forehead, the hair swept straight back.
# The painted scalp makes the soft hairline; the cards root ~1 cm behind it, so their root ends sit on dark paint.
PAINT_HAIRLINE = [(-.20, 1.74), (-.15, 1.742), (-.12, 1.73), (-.07, 1.695), (0.0, 1.672), (.04, 1.63), (.08, 1.59), (.20, 1.59)]
HAIRLINE = [(y, z + .012) for y, z in PAINT_HAIRLINE]
# The sheet's grey temple hair (front portrait): kept off the forehead.
CUT_FRONT = [[(875, 140), (907, 140), (900, 205), (875, 212)], [(1055, 140), (1023, 140), (1030, 205), (1055, 212)]]


class Style(haircards.Style):
    lengths = {'front': .13, 'crown': .12, 'side': .08, 'back': .08}
    spread, wave, flick = .08, .05, .0
    gravity, hold = .3, .5

    def comb(self, p):
        rel = p - self.centre
        side = max(-1.0, min(1.0, p.x / .05))
        back = min(1.0, max(0.0, rel.y / .06))
        return Vector((.3 * side, .9, -.2 - .45 * back))   # swept straight back, falling behind the crown

    def blocked(self, p, jitter):
        return p.z < (self.nape_z if p.y > -.01 and abs(p.x) < .07 else self.side_z) + jitter


STYLE = Style()
HAIR_LAYERS = {
    'hair': [dict(count=120, segments=5, offset=.003, puff=.012, width=(.040, .028), length=.85),
             dict(count=180, segments=6, offset=.007, puff=.020, width=(.028, .017), length=1.0)],
    'hair_lod': [dict(count=34, segments=3, offset=.003, puff=.006, width=(.062, .042), length=.85),
                 dict(count=60, segments=4, offset=.009, puff=.024, width=(.042, .02), length=1.0)],
}

# Stage 2: a well-cut black frock coat to just above the knee, a dark grey silk waistcoat with a gold watch chain,
# white shirt, dark silk cravat, charcoal striped trousers, polished black shoes.
OUTFIT = {
    'hem': .50, 'flare': .16, 'belt': False, 'pockets': True, 'boots': False, 'watch_chain': True,
    'opening': [.11, .095, .075, .066, .066, .068, .058],
    'materials': {
        'coat': ('Fabric030', (.035, .033, .032), dict(scale=5, roughness=.9, normal=.6)),
        'trousers': ('Fabric031', (.075, .072, .07), dict(scale=6, normal=.6)),
        'shirt': ('Fabric001', (.93, .91, .87), dict(scale=4, normal=.4)),
        'waistcoat': ('Fabric001', (.16, .155, .15), dict(scale=6, roughness=.55, normal=.4)),
        'cravat': ('Fabric001', (.03, .03, .035), dict(scale=6, roughness=.5, normal=.4)),
        'boots': ('Leather033A', (.03, .028, .026), dict(scale=3, roughness=.35)),
    },
    'wear': {'coat': dict(scuff_amount=.06, dirt_amount=.06), 'waistcoat': dict(scuff=.5, scuff_amount=.05, scale=5.0)},
    'buttons': (.02, .02, .02),
    'chain': (.62, .45, .16),
}
PALETTE = {'coat': '#252321', 'trousers': '#3a3836', 'shirt': '#bdb8ae', 'waistcoat': '#4a4846', 'cravat': '#1b1a1c',
           'boots': '#1a1715'}
