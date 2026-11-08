"""Dr. Silas Wren, Demonstrator of Anatomy: spare and exact, in a long dark coat, with round spectacles."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character import Cast, build_character

# The portrait faces the viewer, so one half of it serves both sides of the head.
FACE_MAP = [
    ((0, .84), (1449, 72)), ((0, .72), (1449, 92)), ((0, .565), (1450, 122)), ((0, .515), (1450, 133)),
    ((0, .345), (1449, 161)), ((0, .29), (1449, 168)), ((0, .195), (1449, 185)), ((0, .145), (1449, 192)),
    ((0, .07), (1448, 208)), ((0, .02), (1448, 216)),
    ((.139, .515), (1473, 133)), ((.062, .512), (1463, 134)), ((.232, .525), (1484, 133)),
    ((.139, .542), (1473, 128.5)), ((.139, .49), (1473, 138)),
    ((.155, .595), (1476, 120)), ((.06, .560), (1460, 124)), ((.262, .585), (1492, 122)),
    ((.075, .315), (1458, 166)), ((.117, .195), (1466, 186)), ((.29, .42), (1489, 152)),
    ((.39, .66), (1497, 104)), ((.43, .16), (1483, 196)), ((.22, .07), (1467, 211)),
    ((.49, .45), (1500, 150)), ((.22, .74), (1477, 84)),
]

build_character(Cast(
    name='wren',
    face_map=FACE_MAP,
    scale=1.0,
    head_width=[(0, .024), (.04, .034), (.10, .044), (.18, .051), (.30, .056), (.45, .060), (.60, .065), (.75, .067), (.88, .057), (.96, .036), (1, .010)],
    nose=1.2, jaw=.96, brow=1.15,
    coat_hem=.44,
    style='slick', tie='bow', tame_highlight=False,
    palette={
        'hair_dark': '#231d19', 'hair_light': '#5c5047', 'chain': '#a88a4e',
        'coat': '#2c2a29', 'coat_dark': '#191716', 'coat_worn': '#4e4843', 'lapel': '#1f1d1c', 'button': '#3a3430',
        'vest': '#4a3a28', 'vest_dark': '#2a2017', 'vest_line': '#6b5539',
        'trousers': '#34302d', 'trousers_dark': '#201d1b', 'pinstripe': '#4b4641', 'boot': '#1c1411', 'boot_light': '#3f2c22',
        'tie': '#121011', 'tie_light': '#2a2425',
    },
))
