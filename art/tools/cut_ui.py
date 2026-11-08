"""Cuts the HUD's buttons, medallions and compass out of the owner's UI sheets. Run from the repo root: python3 art/tools/cut_ui.py"""
import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROUND = 'art/reference/UI/ui_hud_sheet_round_buttons.png'
SQUARE = 'art/reference/UI/ui_hud_sheet_square_buttons.png'
MIXED = 'art/reference/UI/ui_hud_sheet_mixed.png'
OUT = 'apps/game/public/ui'
SIZE = 160
GRID = 132 / 198      # Sheet pixels per pixel of the preview the positions were read from.
VIEW = 1536 / 1100    # Sheet pixels per pixel of the 1100-wide view.

# name: (view x, view y, x and y nudge in preview pixels, ring radius in preview pixels)
BUTTONS = {
    'walk': (83, 317, -1, 6, 88), 'sprint': (181, 317, 3, 10, 86), 'crouch': (271, 317, 1, 10, 83), 'look': (355, 317, -2, 10, 88),
    'lock': (571, 317, 0, 7, 88), 'fist': (667, 317, 3, 6, 88), 'exit': (762, 317, 0, 9, 83), 'lamps': (855, 317, 2, 7, 87),
    'map': (432, 513, 4, 2, 80), 'journal': (528, 513, 1, 3, 81), 'bag': (623, 513, 1, 3, 81), 'alert': (718, 513, -3, 2, 80), 'gear': (432, 627, -5, 1, 78),
    'pause': (510, 627, -1, -1, 74), 'hand': (590, 627, 3, 0, 74), 'ok': (669, 627, 13, 0, 74), 'cancel': (758, 627, 2, 0, 73),
}
MEDALS = {'heart': (72, 56, -1, -2, 69), 'brain': (72, 120, 2, 1, 69), 'eye': (72, 186, 0, 1, 69)}
# Icons from the other sheets, lifted off their plates onto a blank ring.
ICONS = {'swords': (SQUARE, 115, 357, 25), 'axe': (SQUARE, 257, 357, 25), 'wheel': (SQUARE, 460, 362, 32), 'lantern': (MIXED, 81, 673, 25)}


def disc(size, radius):
    scale = 4
    mask = Image.new('L', (size * scale, size * scale), 0)
    c = size * scale / 2
    r = radius * scale
    ImageDraw.Draw(mask).ellipse((c - r, c - r, c + r, c + r), fill=255)
    return mask.resize((size, size), Image.LANCZOS)


def cut(sheet, x, y, dx, dy, radius):
    cx, cy = x * VIEW + dx * GRID, y * VIEW + dy * GRID
    r = (radius + 5) * GRID
    piece = sheet.crop((round(cx - r), round(cy - r), round(cx + r), round(cy + r))).convert('RGBA').resize((SIZE, SIZE), Image.LANCZOS)
    piece.putalpha(disc(SIZE, SIZE / 2 - 1))
    return piece


def blank(ring):
    """A button with its face wiped: the ring stays and the inside is its own dark plate."""
    face = Image.new('RGBA', (SIZE, SIZE), (27, 23, 20, 255))
    inner = disc(SIZE, SIZE * .385).filter(ImageFilter.GaussianBlur(1.5))
    out = ring.copy()
    out.paste(face, (0, 0), inner)
    return out


def lifted(path, x, y, half):
    sheet = Image.open(path).convert('RGB')
    cx, cy, r = x * VIEW, y * VIEW, half * VIEW
    grey = sheet.crop((round(cx - r), round(cy - r), round(cx + r), round(cy + r))).convert('L')
    # Icons are pale on a dark plate, so brightness is the shape.
    alpha = grey.point(lambda v: 0 if v < 62 else min(255, (v - 62) * 4))
    tint = Image.new('RGBA', grey.size, (214, 198, 170, 255))
    tint.putalpha(alpha)
    return tint


def main():
    os.makedirs(OUT, exist_ok=True)
    sheet = Image.open(ROUND).convert('RGB')
    made = {}
    for name, spec in {**BUTTONS, **MEDALS}.items():
        made[name] = cut(sheet, *spec)
        made[name].save(f'{OUT}/{name}.png', optimize=True)
    empty = blank(made['cancel'])
    for name, (path, x, y, half) in ICONS.items():
        icon = lifted(path, x, y, half).resize((round(SIZE * .54), round(SIZE * .54)), Image.LANCZOS)
        button = empty.copy()
        at = (SIZE - icon.width) // 2
        button.alpha_composite(icon, (at, at))
        button.save(f'{OUT}/{name}.png', optimize=True)
    # Two chevrons for the weapon swap, in the same ink.
    swap = empty.copy()
    draw = ImageDraw.Draw(swap)
    for sign in (-1, 1):
        x = SIZE / 2 + sign * 14
        draw.line([(x, SIZE / 2 - 24), (x + sign * 24, SIZE / 2), (x, SIZE / 2 + 24)], fill=(214, 198, 170, 255), width=9, joint='curve')
    swap.save(f'{OUT}/slots.png', optimize=True)
    # Pressed: the sheet's orange glow, added in the game with a filter, so there's one image per button.
    mixed = Image.open(MIXED).convert('RGBA')
    cx, cy, r = 808 * VIEW, 118 * VIEW, 111 * VIEW
    compass = mixed.crop((round(cx - r), round(cy - r), round(cx + r), round(cy + r))).resize((320, 320), Image.LANCZOS)
    compass.putalpha(disc(320, 158))
    compass.save(f'{OUT}/compass.png', optimize=True)
    print(sum(os.path.getsize(f'{OUT}/{f}') for f in os.listdir(OUT)) // 1024, 'KB', len(os.listdir(OUT)), 'files')


if __name__ == '__main__':
    main()
