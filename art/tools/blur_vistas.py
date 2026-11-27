"""Turns raw captures of each zone (apps/game/tests/vistas.mjs) into the views hung in the fog at street ends: blurred hard,
greyed toward the fog, small. Usage: python3 art/tools/blur_vistas.py <raw-dir>"""
import os
import sys

from PIL import Image, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', 'apps', 'game', 'public', 'assets', 'vistas')
FOG = (126, 134, 142)

os.makedirs(OUT, exist_ok=True)
raw = sys.argv[1]
for name in sorted(os.listdir(raw)):
    if not name.endswith('.png'):
        continue
    image = Image.open(os.path.join(raw, name)).convert('RGB').resize((512, 320), Image.LANCZOS)
    image = image.filter(ImageFilter.GaussianBlur(5))
    image = ImageEnhance.Color(image).enhance(.6)
    image = Image.blend(image, Image.new('RGB', image.size, FOG), .35)
    image.save(os.path.join(OUT, name.replace('.png', '.jpg')), quality=78)
    print(name)
