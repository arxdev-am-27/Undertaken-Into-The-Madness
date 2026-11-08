"""Anselm Kovary in the reference sheet's coat."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character import Cast, build_character

# Where each feature sits on the head's texture (u = angle from the nose / 180°, v = chin to crown),
# paired with where it sits in the clean three-quarter portrait, in sheet pixels.
FACE_MAP = [
    ((0, .84), (568, 114)), ((0, .72), (568, 130)), ((0, .565), (565, 155)), ((0, .515), (564, 164)),
    ((0, .345), (567, 191)), ((0, .29), (562, 198)), ((0, .195), (558.5, 212)), ((0, .145), (557, 220)),
    ((0, .07), (552, 235)), ((0, .02), (550, 243)),
    ((.139, .515), (536, 162.5)), ((.062, .512), (548, 164)), ((.232, .525), (526, 162)),
    ((.139, .542), (536, 157.5)), ((.139, .49), (536, 168)),
    ((.155, .595), (540, 151)), ((.06, .560), (559, 156)), ((.262, .585), (521, 155)),
    ((.075, .315), (551, 194)), ((.117, .195), (537, 212)), ((.29, .42), (516, 176)),
    ((.39, .66), (510, 146)), ((.43, .16), (496, 208)), ((.22, .07), (518, 232)),
    ((.49, .45), (492, 172)), ((.22, .74), (526, 128)),
]

build_character(Cast(
    name='anselm',
    holds_shovel=True,
    face_map=FACE_MAP,
    palette={
        'hair_dark': '#140e0a', 'hair_light': '#3d2d22',
        'coat': '#3d3835', 'coat_dark': '#231f1d', 'coat_worn': '#6e6256', 'lapel': '#2f2b28', 'button': '#6d5c46',
        'vest': '#54412c', 'vest_dark': '#30231a', 'vest_line': '#7a6141',
        'trousers': '#43342a', 'trousers_dark': '#2a2019', 'boot': '#4a2b1b', 'boot_light': '#7b4d31',
        'tie': '#1f1a19', 'tie_light': '#3b2424',
    },
))
