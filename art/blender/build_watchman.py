"""A cemetery watchman in a long weathered coat and flat cap, from the law enforcement sheet."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character import Cast, build_character, portrait_map

build_character(Cast(
    name='watchman',
    crowd_tris=2900,
    sheet='Law Enforcement/law_enforcement_sheet.png',
    face_map=portrait_map(632, 88, 141, 23.5),
    scale=.985,
    jaw=1.04, brow=1.3, nose=1.15,
    coat_hem=.42,
    style='flat_cap', tie='none', tame_highlight=False,
    palette={
        'hair_dark': '#26231f', 'hair_light': '#47423a',
        'coat': '#3d3026', 'coat_dark': '#231b15', 'coat_worn': '#6d5a46', 'lapel': '#30261e', 'button': '#2e2620',
        'vest': '#4a3626', 'vest_dark': '#2a1e15', 'vest_line': '#634a34',
        'trousers': '#38322b', 'trousers_dark': '#221e1a', 'pinstripe': '#453e36', 'boot': '#241a13', 'boot_light': '#4a3627',
        'tie': '#14110f', 'tie_light': '#2a2522',
    },
))
