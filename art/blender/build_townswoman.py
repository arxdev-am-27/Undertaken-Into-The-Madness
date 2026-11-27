"""A townswoman of New Providence, after the Seamstress on the owner's townspersons_sheet.jpg: grey work shirt, weathered dark
brown skirt, her hair pinned up. A crowd model; her face from the sheet, which is small, so it reads at a distance."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character import Cast, build_character, portrait_map

build_character(Cast(
    name='townswoman',
    crowd_tris=2900,
    sheet='Townsfolk/townspersons_sheet.jpg',
    face_map=portrait_map(1038.5, 113.5, 128, 7.6, 1),
    scale=.9,
    jaw=.92, brow=.8, nose=.95,
    coat_hem=.92,
    coat_rx=[(.34, .23), (.60, .23), (.85, .205), (.95, .178), (1.02, .158), (1.12, .138), (1.25, .158), (1.36, .172), (1.44, .178), (1.50, .15), (1.55, .072)],
    coat_ry=[(.34, .17), (.60, .17), (.85, .15), (.95, .138), (1.02, .118), (1.12, .104), (1.25, .116), (1.36, .122), (1.44, .106), (1.50, .086), (1.55, .070)],
    torso_rx=[.128, .112, .118, .128, .134, .116, .062],
    torso_ry=[.098, .086, .094, .106, .098, .074, .056],
    hips=.08, thigh=.09,
    coat_gap=[(.34, .02), (.60, .02), (.85, .018), (1.02, .016), (1.12, .016), (1.25, .016), (1.36, .018), (1.44, .02), (1.50, .022), (1.55, .024)],
    skirt_hem=.06,
    skirt_rx=[(.06, .34), (.30, .30), (.60, .24), (.85, .18), (1.02, .15)],
    style='bun', tie='none', tame_highlight=False,
    palette={
        'hair_dark': '#3a3026', 'hair_light': '#6e604e',
        'coat': '#6b6a62', 'coat_dark': '#47463f', 'coat_worn': '#8a887e', 'lapel': '#5e5d56', 'button': '#3e3d38',
        'vest': '#5a554c', 'vest_dark': '#3a3630', 'vest_line': '#6e685d',
        'trousers': '#3a2c22', 'trousers_dark': '#231a14', 'pinstripe': '#4a3a2e', 'boot': '#1e1611', 'boot_light': '#3f2e23',
        'tie': '#3a2c22', 'tie_light': '#4a3a2e',
    },
))
