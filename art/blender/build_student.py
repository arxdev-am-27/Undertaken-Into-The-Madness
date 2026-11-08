"""An Ashcombe student in tweed and a flat cap, from the students on the benches in ashcombe_anatomy_theater.jpg. A crowd model: the faces there are small."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character import Cast, build_character, portrait_map

build_character(Cast(
    name='student',
    crowd_tris=2900,
    sheet='../New Providence Locations/College Hill/Ashcombe College/ashcombe_anatomy_theater.jpg',
    face_map=portrait_map(371.5, 165.5, 171, 2.6),
    scale=.97,
    jaw=.96, brow=1.05, nose=1.0,
    coat_hem=.86,
    coat_gap=[(.34, .10), (.60, .09), (.85, .08), (1.02, .07), (1.12, .07), (1.25, .08), (1.36, .08), (1.44, .07), (1.50, .056), (1.55, .046)],
    style='flat_cap', tie='long', tame_highlight=False,
    palette={
        'hair_dark': '#2b2017', 'hair_light': '#4f3c2b',
        'coat': '#4a4a42', 'coat_dark': '#2c2c27', 'coat_worn': '#6c6a5c', 'lapel': '#3c3c35', 'button': '#2e2a24',
        'vest': '#5a4a36', 'vest_dark': '#33291d', 'vest_line': '#76624a',
        'trousers': '#3e3d37', 'trousers_dark': '#262521', 'pinstripe': '#4f4d45', 'boot': '#2a1d14', 'boot_light': '#54392a',
        'tie': '#2a1814', 'tie_light': '#4a2a22',
    },
))
