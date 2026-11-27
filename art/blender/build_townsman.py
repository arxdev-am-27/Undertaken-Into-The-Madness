"""A townsman of New Providence, after Carriage Driver A on the owner's carriage_drivers_sheet.jpg: flat cap, dark charcoal coat,
wool waistcoat, canvas trousers. A crowd model; his face from the sheet's close-up."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character import Cast, build_character, portrait_map

build_character(Cast(
    name='townsman',
    crowd_tris=2900,
    sheet='Townsfolk/carriage_drivers_sheet.jpg',
    face_map=portrait_map(67.5, 263, 292.5, 15, 1),
    scale=.97,
    jaw=1.1, brow=1.15, nose=1.1,
    coat_hem=.82,
    style='flat_cap', tie='none', tame_highlight=False,
    palette={
        'hair_dark': '#151210', 'hair_light': '#2a2420',
        'coat': '#2f302f', 'coat_dark': '#1b1c1b', 'coat_worn': '#4a4a46', 'lapel': '#262726', 'button': '#1e1e1c',
        'vest': '#3a3632', 'vest_dark': '#22201d', 'vest_line': '#4d4842',
        'trousers': '#5a5440', 'trousers_dark': '#3a3628', 'pinstripe': '#5f5946', 'boot': '#1e1611', 'boot_light': '#3f2e23',
        'tie': '#3d4a58', 'tie_light': '#56677a',
    },
))
