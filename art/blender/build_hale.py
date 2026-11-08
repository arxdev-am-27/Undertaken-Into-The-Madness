"""Inspector Cornelius Hale in his plain dark suit and overcoat, from the law enforcement sheet."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character import Cast, build_character, portrait_map

build_character(Cast(
    name='hale',
    sheet='Law Enforcement/law_enforcement_sheet.png',
    face_map=portrait_map(1458, 614, 668, 19),
    scale=1.0,
    jaw=1.04, brow=1.25, nose=1.1,
    coat_hem=.48,
    style='slick', tie='long', tame_highlight=False,
    palette={
        'hair_dark': '#16120f', 'hair_light': '#2f2822',
        'coat': '#322b25', 'coat_dark': '#1c1815', 'coat_worn': '#54493e', 'lapel': '#282320', 'button': '#2b2622',
        'vest': '#2a2622', 'vest_dark': '#191613', 'vest_line': '#3f3932',
        'trousers': '#201d1b', 'trousers_dark': '#131110', 'pinstripe': '#2e2a27', 'boot': '#141110', 'boot_light': '#2e2926',
        'tie': '#14110f', 'tie_light': '#2a2522',
    },
))
