"""Clara Ashcombe in a pale high-collared day dress. Her face and hair come from the main cast sheet."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character import Cast, build_character, portrait_map

build_character(Cast(
    name='clara',
    face_map=portrait_map(1459, 535, 577, 20, -1),
    scale=.93,
    jaw=.9, brow=.7, nose=.88,
    coat_hem=.92,
    coat_rx=[(.34, .23), (.60, .23), (.85, .205), (.95, .178), (1.02, .158), (1.12, .138), (1.25, .158), (1.36, .172), (1.44, .178), (1.50, .15), (1.55, .072)],
    coat_ry=[(.34, .17), (.60, .17), (.85, .15), (.95, .138), (1.02, .118), (1.12, .104), (1.25, .116), (1.36, .122), (1.44, .106), (1.50, .086), (1.55, .070)],
    torso_rx=[.128, .112, .118, .128, .134, .116, .062],
    torso_ry=[.098, .086, .094, .106, .098, .074, .056],
    hips=.08, thigh=.09,
    coat_gap=[(.34, .02), (.60, .02), (.85, .018), (1.02, .016), (1.12, .016), (1.25, .016), (1.36, .018), (1.44, .02), (1.50, .022), (1.55, .024)],
    skirt_hem=.07,
    skirt_rx=[(.07, .36), (.30, .31), (.60, .24), (.85, .175), (1.02, .145)],
    style='bun', tie='none', tame_highlight=False,
    palette={
        'hair_dark': '#3a2618', 'hair_light': '#7a5636',
        'coat': '#a8a59c', 'coat_dark': '#74736c', 'coat_worn': '#c6c1b4', 'lapel': '#b8b3a6', 'button': '#6c675c',
        'vest': '#b0aca0', 'vest_dark': '#7c7a70', 'vest_line': '#c6c1b4',
        'trousers': '#b7b1a4', 'trousers_dark': '#7f7c72', 'pinstripe': '#c8c3b6', 'boot': '#3b2c22', 'boot_light': '#5a463a',
        'tie': '#14110f', 'tie_light': '#2a2522',
    },
))
