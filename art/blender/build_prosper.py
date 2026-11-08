"""Mr. Prosper, who calls on behalf of certain gentlemen: bowler, good black overcoat, no hurry. The face is the plainclothes portrait on the law sheet."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character import Cast, build_character, portrait_map

build_character(Cast(
    name='prosper',
    sheet='Law Enforcement/law_enforcement_sheet.png',
    face_map=portrait_map(1001, 631, 671, 20, -1),
    scale=1.0,
    jaw=1.0, brow=1.1, nose=1.1,
    coat_hem=.46,
    style='bowler', tie='long', tame_highlight=False,
    palette={
        'hair_dark': '#121214', 'hair_light': '#2a2a30',
        'coat': '#1d1e22', 'coat_dark': '#101114', 'coat_worn': '#3b3d44', 'lapel': '#17181b', 'button': '#2a2b30',
        'vest': '#3e3d3c', 'vest_dark': '#222221', 'vest_line': '#55534f',
        'trousers': '#242428', 'trousers_dark': '#141417', 'pinstripe': '#3a3a40', 'boot': '#101012', 'boot_light': '#2b2b30',
        'tie': '#3a1616', 'tie_light': '#5a2a2a',
    },
))
