"""Moll's heavy: a broad dock labourer in a patched wool coat and flat cap. From the rival bruiser sheet."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character import Cast, build_character, portrait_map

build_character(Cast(
    name='bruiser',
    crowd_tris=2900,
    sheet='Rival Crew/rival_bruiser_sheet.jpg',
    face_map=portrait_map(1293, 94, 153, 28),
    scale=1.05,
    head_width=[(0, .030), (.04, .044), (.10, .056), (.18, .064), (.30, .068), (.45, .070), (.60, .070), (.75, .070), (.88, .060), (.96, .038), (1, .010)],
    jaw=1.12, brow=1.5, nose=1.3,
    coat_hem=.40,
    coat_rx=[(.34, .30), (.60, .275), (.85, .25), (1.02, .235), (1.12, .235), (1.25, .25), (1.36, .262), (1.44, .262), (1.50, .22), (1.55, .10)],
    coat_ry=[(.34, .21), (.60, .20), (.85, .185), (1.02, .172), (1.12, .165), (1.25, .16), (1.36, .152), (1.44, .134), (1.50, .108), (1.55, .092)],
    torso_rx=[.190, .196, .200, .205, .205, .170, .088],
    torso_ry=[.135, .138, .138, .135, .122, .096, .076],
    torso_front=.02,
    hips=.102, thigh=.118,
    style='flat_cap', tie='none', tame_highlight=False,
    palette={
        'hair_dark': '#33322c', 'hair_light': '#55534a',
        'coat': '#2f2c24', 'coat_dark': '#1b1914', 'coat_worn': '#5e583f', 'lapel': '#27241d', 'button': '#2c2820',
        'vest': '#23211d', 'vest_dark': '#141310', 'vest_line': '#34312a',
        'trousers': '#322e27', 'trousers_dark': '#1d1b16', 'pinstripe': '#3e392f', 'boot': '#1c1610', 'boot_light': '#3d3025',
        'tie': '#14110f', 'tie_light': '#2a2522',
    },
))
