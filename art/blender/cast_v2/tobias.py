"""Tobias "Toby" Kovar, Anselm's uncle: about 52, shorter and heavier, balding, with a grey stubble beard and a ruddy
nose and cheeks; light olive like every Kovary (owner, 2026-11-15), keeping the photo's ruddiness. Built from the owner's
photo close-ups (art/reference/Characters and Movement/Tobias, 2026-11-16) with build_human_v2.py."""
from mathutils import Vector

import haircards

SPEC = {
    'name': 'tobias',
    'age': 52,
    'gender': 1.0,
    'muscle': 0.4,
    'weight': 0.75,
    'proportions': 0.5,
    'height': 0.45,
    'race': {'caucasian': 1.0, 'african': 0.0, 'asian': 0.0},
    'skin': 'middleage_caucasian_male',
    'eyes': 'low-poly',
    'eye_color': 'brown',
    'eyebrows': 'eyebrow001',
    'eyelashes': 'eyelashes01',
    'hair': None,
    'clothes': ['male_elegantsuit01', 'shoes01'],
    'targets': {
        'head-fat-incr': 0.5,
        'head-round': 0.3,
        'head-age-incr': 0.8,
        'forehead-scale-vert-incr': 0.3,
        'nose-scale-horiz-incr': 0.4,
        'nose-volume-incr': 0.5,
        'nose-point-width-incr': 0.4,
        'nose-flaring-incr': 0.3,
        'nose-scale-vert-incr': 0.2,
        'nose-hump-incr': 0.3,
        'l-cheek-volume-incr': 0.4,
        'r-cheek-volume-incr': 0.4,
        'chin-width-incr': 0.3,
        'neck-double-incr': 0.4,
        'neck-scale-horiz-incr': 0.3,
        'mouth-scale-horiz-incr': 0.2,
        'eyebrows-trans-down': 0.2,
        'l-eye-bag-incr': 0.7,
        'r-eye-bag-incr': 0.7,
        'l-eye-eyefold-down': 0.4,
        'r-eye-eyefold-down': 0.4,
    },
}
SCALE = .975        # against Anselm, as the old build_tobias.py; built at Anselm's height, scaled at export

FACE_DIR = 'Tobias'
FRONT_PHOTO, SIDE_PHOTO = 'tobias_face_closeup_front.jpg', 'tobias_face_closeup_profile.jpg'
MIRROR_SIDE = False   # his profile faces left, like the renders
# face_fit.py render pixels of this head, followed by vertex from Anselm's (landmarks_follow.py), in faceproject's order
MODEL_FRONT = [
    (326.68, 351.02), (472.07, 351.02), (352, 350.77), (447.68, 350.77), (274.26, 352.03), (525.74, 352.03),
    (357.15, 319.16), (442.85, 319.16), (248.22, 326.17), (560.22, 321.78), (400, 469.22), (399.54, 494.83),
    (352.51, 473), (447.49, 473), (330.48, 543.35), (469.52, 543.35), (400, 544.18), (400, 647.76),
    (217.11, 577.29), (582.89, 577.29), (210.13, 362.38), (589.87, 362.38), (207.5, 266.32), (592.5, 266.32),
    (400, 179.85), (629.96, 319.23), (605.23, 464.75),
]
MODEL_SIDE = [
    (19.62, 459.36), (70.17, 479.19), (132.7, 353.51), (72.5, 527.93), (112.09, 538.54), (88.81, 558.3),
    (94.93, 626.41), (125.37, 652.82), (290.09, 567.13), (382.3, 319.23), (352.09, 371.73), (351.35, 478.1),
    (421.14, 372.21), (77.9, 316.24),
]
# The same features picked on the photos (2x grids). Under the beard the chin and jaw are estimated.
PHOTO_FRONT = [
    (232, 330), (400, 331), (270, 335), (347, 335), (200, 332), (430, 335), (267, 292), (360, 292), (175, 300),
    (460, 300), (320, 425), (320, 455), (272, 440), (367, 440), (245, 505), (395, 505), (320, 507), (320, 610),
    (168, 545), (472, 545), (145, 340), (492, 340), (150, 290), (488, 290), (320, 155), (512, 300), (502, 385),
]
PHOTO_SIDE = [
    (96, 375), (120, 405), (192, 302), (137, 460), (185, 470), (140, 475), (142, 530), (170, 565), (375, 525),
    (455, 280), (420, 350), (435, 430), (512, 330), (132, 245),
]
FRONT_BOX = (110, 60, 530, 585)       # front photo pixels
SIDE_BOX = (70, 60, 470, 590)         # profile photo pixels (before any mirroring)
PHOTO_SCALE = 2.8                     # eye to chin ~280 px
# Kept from the photo through the de-lighting: the brows (neutral), the lips (a touch of rose), and Toby's beard and
# his ruddy nose and cheeks (neutral: the photo's own colour against his skin).
KEEP_FRONT = [(221, 294, 55, 15, (1, 1, 1)), (412, 294, 55, 15, (1, 1, 1)), (320, 507, 66, 18),
              (320, 425, 48, 42, (1, 1, 1)), (252, 400, 46, 34, (1, 1, 1)), (388, 400, 46, 34, (1, 1, 1)),
              (320, 560, 170, 75, (1, 1, 1))]
KEEP_SIDE = [(205, 262, 60, 14, (1, 1, 1)), (160, 468, 26, 14), (110, 380, 40, 36, (1, 1, 1)), (290, 470, 150, 110, (1, 1, 1))]
# The profile's white collar and black stock below the beard (photo px): nothing projects from there.
CUT_SIDE = [[(290, 610), (330, 585), (410, 505), (480, 452), (682, 440), (682, 768), (290, 768)]]
CHIN_DROP, JAW_DROP = .006, .010      # the beard goes on under the jaw: the projection reaches below the chin

SKIN_SRGB = (176, 140, 105)           # the Kovary light olive
HAIR_DARK = (.055, .050, .046)        # the scalp under the cards: dark grey, not black
HAIR_HEX = ('#2f2a26', '#6b655e')     # dark grey and grey, for the export's hair tint
DELIGHT_ARGS = {'region_clamp': (.05, 2.4), 'region_global': True}   # his grey beard and ruddy nose as photographed
# His beard: short salt-and-pepper, full on the chin and jaw, lighter up the cheeks to the sideburns.
BEARD = {'light': (.42, .40, .37), 'dark': (.05, .045, .04), 'cover': .55, 'density': .8, 'scale': 900.0,
         'cheek': .014, 'sideburn': .022, 'under': .035, 'lip_h': .009}
STRAND_COLOURS = ('#3b3734', '#77716a', '#aaa49c')
# Bald on top and at the front; thin hair combed back from the crown, fuller over the ears and at the back.
HAIRLINE = [(-.20, 1.95), (-.06, 1.95), (-.035, 1.80), (0.0, 1.745), (.04, 1.67), (.08, 1.60), (.20, 1.60)]

# The cards root in a horseshoe: over and behind the ears and across the back, thin over the crown, none on the bald top.
ROOTS_NOTE = 'horseshoe: sides from y -.05 back above z 1.63, the back and crown from y .03, bald top in front of that'


def ROOTS(c):
    if c.z < 1.63:
        return False
    if c.y > .03:
        return True
    return c.y > -.05 and abs(c.x) > .062 and c.z < 1.77


class Style(haircards.Style):
    lengths = {'front': .05, 'crown': .07, 'side': .06, 'back': .08}
    nape_z, side_z = 1.60, 1.64
    spread, wave, flick = .10, .06, .01

    def comb(self, p):
        rel = p - self.centre
        side = max(-1.0, min(1.0, p.x / .05))
        return Vector((.15 * side, .9, -.5 - .3 * max(0.0, rel.y / .06)))   # straight back, falling at the back

    def blocked(self, p, jitter):
        if p.y < -.05 and p.z < 1.80 + jitter:
            return True
        return p.z < (self.nape_z if p.y > -.01 and abs(p.x) < .07 else self.side_z) + jitter


STYLE = Style()
HAIR_LAYERS = {
    'hair': [dict(count=150, segments=4, offset=.003, puff=.010, width=(.034, .024), length=.9),
             dict(count=190, segments=5, offset=.008, puff=.016, width=(.026, .016), length=1.0),
             dict(count=90, segments=5, offset=.013, puff=.020, width=(.022, .012), length=1.05)],
    'hair_lod': [dict(count=30, segments=3, offset=.004, puff=.01, width=(.05, .035), length=.9),
                 dict(count=40, segments=3, offset=.008, puff=.014, width=(.035, .02), length=1.0)],
}

# Stage 2: a dated charcoal frock coat to the knee, worn open over his belly; a dark olive wool waistcoat with a gold
# watch chain; white shirt and black stock; dark trousers; black shoes (no riding boots). The old model's palette.
OUTFIT = {
    'hem': .52, 'flare': .22, 'belt': False, 'pockets': False, 'boots': False, 'watch_chain': True,
    'opening': [.10, .09, .078, .071, .068, .07, .058],
    'materials': {
        'coat': ('Fabric030', (.075, .07, .066), dict(scale=5, roughness=1.0, normal=.7)),
        'trousers': ('Fabric031', (.07, .066, .062), dict(scale=5, normal=.6)),
        'shirt': ('Fabric001', (.92, .90, .86), dict(scale=4, normal=.5)),
        'waistcoat': ('Fabric030', (.12, .11, .06), dict(scale=6, roughness=.9, normal=.6)),
        'cravat': ('Fabric001', (.025, .022, .02), dict(scale=6, normal=.6)),
        'boots': ('Leather033A', (.06, .045, .035), dict(scale=3, roughness=.6)),
    },
    'wear': {'coat': dict(scuff_amount=.12, dirt_amount=.15), 'waistcoat': dict(scuff=1.2, scuff_amount=.15, scale=5.0)},
    'buttons': (.03, .025, .02),
    'chain': (.52, .36, .12),
}
# Stage 3: the old model's palette, a step lighter (the bake darkens), keyed by the stage-2 material names.
PALETTE = {'coat': '#3a3633', 'trousers': '#35312f', 'shirt': '#b8b2a6', 'waistcoat': '#403c29', 'cravat': '#1c1917',
           'boots': '#221c19'}
