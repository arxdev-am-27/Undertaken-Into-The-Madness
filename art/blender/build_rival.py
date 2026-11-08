"""A man of Moll Garrity's crew: work jacket, waistcoat, corduroy. From the rival crew sheet."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character import Cast, build_character, portrait_map

build_character(Cast(
    name='rival',
    crowd_tris=2900,
    sheet='Rival Crew/rival_crew_member_sheet.jpg',
    face_map=portrait_map(83, 99, 149, 22),
    scale=.99,
    jaw=1.02, brow=1.2, nose=1.1,
    coat_hem=.82,
    coat_gap=[(.34, .10), (.60, .09), (.85, .08), (1.02, .07), (1.12, .07), (1.25, .08), (1.36, .08), (1.44, .07), (1.50, .056), (1.55, .046)],
    style='slick', tie='none', tame_highlight=False,
    palette={
        'hair_dark': '#231a12', 'hair_light': '#4a3726',
        'coat': '#312e28', 'coat_dark': '#1c1a16', 'coat_worn': '#5f5647', 'lapel': '#292620', 'button': '#2e2620',
        'vest': '#4b3623', 'vest_dark': '#2b1e13', 'vest_line': '#634a30',
        'trousers': '#4c4731', 'trousers_dark': '#2d2a1c', 'pinstripe': '#5c563c', 'boot': '#2a1c13', 'boot_light': '#52392a',
        'tie': '#14110f', 'tie_light': '#2a2522',
    },
))
