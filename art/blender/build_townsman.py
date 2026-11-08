"""A townsman of New Providence in a short overcoat and a bowler, for the streets. A crowd model, its face from a student on the benches in ashcombe_anatomy_theater.jpg."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character import Cast, build_character, portrait_map

build_character(Cast(
    name='townsman',
    crowd_tris=2900,
    sheet='../New Providence Locations/College Hill/Ashcombe College/ashcombe_anatomy_theater.jpg',
    face_map=portrait_map(321, 165, 170.6, 2.6),
    scale=1.0,
    jaw=1.05, brow=1.15, nose=1.1,
    coat_hem=.62,
    style='bowler', tie='long', tame_highlight=False,
    palette={
        'hair_dark': '#1f1813', 'hair_light': '#3d3128',
        'coat': '#3a3430', 'coat_dark': '#221e1b', 'coat_worn': '#5b524a', 'lapel': '#2e2925', 'button': '#2b2622',
        'vest': '#463c33', 'vest_dark': '#29231d', 'vest_line': '#5e5145',
        'trousers': '#34302c', 'trousers_dark': '#201d1a', 'pinstripe': '#433e39', 'boot': '#1e1611', 'boot_light': '#3f2e23',
        'tie': '#1a1412', 'tie_light': '#332824',
    },
))
