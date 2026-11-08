"""Moll Garrity: dark jacket, waistcoat, long sea-green skirt, tools at her belt. From her sheet."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character import Cast, build_character, portrait_map

build_character(Cast(
    name='moll',
    sheet='Rival Crew/moll_garrity_sheet.jpg',
    face_map=portrait_map(184, 398, 450, 24),
    scale=.95,
    jaw=.92, brow=.8, nose=.9,
    coat_hem=.86,
    coat_rx=[(.34, .23), (.60, .23), (.85, .205), (.95, .178), (1.02, .158), (1.12, .138), (1.25, .158), (1.36, .172), (1.44, .178), (1.50, .15), (1.55, .072)],
    coat_ry=[(.34, .17), (.60, .17), (.85, .15), (.95, .138), (1.02, .118), (1.12, .104), (1.25, .116), (1.36, .122), (1.44, .106), (1.50, .086), (1.55, .070)],
    torso_rx=[.128, .112, .118, .128, .134, .116, .062],
    torso_ry=[.098, .086, .094, .106, .098, .074, .056],
    hips=.08, thigh=.09,
    coat_gap=[(.34, .10), (.60, .09), (.85, .07), (1.02, .058), (1.12, .05), (1.25, .056), (1.36, .062), (1.44, .058), (1.50, .05), (1.55, .042)],
    skirt_hem=.09,
    style='bun', tie='none', tame_highlight=False,
    palette={
        'hair_dark': '#2e2015', 'hair_light': '#5a3f28',
        'coat': '#272520', 'coat_dark': '#161512', 'coat_worn': '#4e4a40', 'lapel': '#1f1d19', 'button': '#2a2622',
        'vest': '#4e3b28', 'vest_dark': '#2c2116', 'vest_line': '#655038',
        'trousers': '#203a3a', 'trousers_dark': '#122322', 'pinstripe': '#274444', 'boot': '#2a2018', 'boot_light': '#4a392c',
        'tie': '#14110f', 'tie_light': '#2a2522',
    },
))
