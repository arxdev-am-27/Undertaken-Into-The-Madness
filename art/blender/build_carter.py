"""A carter for the box of New Providence's carts and carriages, after Carriage Driver B on the owner's 1794175491004.jpg
sheet: dark brown coat, leather gloves, a distressed hat. A crowd model; his face from the sheet's close-up."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character import Cast, build_character, portrait_map

build_character(Cast(
    name='carter',
    crowd_tris=2900,
    sheet='Townsfolk/carriage_drivers_sheet.jpg',
    face_map=portrait_map(772.75, 267, 295, 15, 1),
    scale=1.0,
    jaw=1.08, brow=1.2, nose=1.12,
    coat_hem=.70,
    style='bowler', tie='none', tame_highlight=False,
    palette={
        'hair_dark': '#2a2622', 'hair_light': '#6a645c',
        'coat': '#4a3426', 'coat_dark': '#2c1f17', 'coat_worn': '#6a4e3a', 'lapel': '#3e2c20', 'button': '#2a1e16',
        'vest': '#3c3a34', 'vest_dark': '#24231f', 'vest_line': '#4f4c44',
        'trousers': '#3b3d36', 'trousers_dark': '#25261f', 'pinstripe': '#45473f', 'boot': '#1e1611', 'boot_light': '#3f2e23',
        'tie': '#3a3a36', 'tie_light': '#4a4a46',
    },
))
