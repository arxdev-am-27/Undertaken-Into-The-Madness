"""Cuts the Arx Labz logo out of its concrete wall, for the logo sting. Run with plain Python and Pillow.

Whatever is dark or grey and touches the edge of the picture is wall. That also takes the corner watermark. Closing the
mask afterward puts back the logo's own black outlines, which would otherwise be eaten with the wall.
"""
import colorsys
import os
import sys
from collections import deque

from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, '..', 'reference', 'Studio', 'arx_labz_logo.png')
OUTPUT = os.path.join(HERE, 'textures', 'arx_labz_logo_cut.png')
SCALE = 3


def is_wall(red, green, blue):
    _, saturation, value = colorsys.rgb_to_hsv(red / 255, green / 255, blue / 255)
    return value < .34 or saturation < .32


def main():
    picture = Image.open(SOURCE).convert('RGB')
    width, height = picture.size
    pixels = picture.load()
    wall = bytearray(width * height)
    queue = deque()
    for x in range(width):
        queue.extend(((x, 0), (x, height - 1)))
    for y in range(height):
        queue.extend(((0, y), (width - 1, y)))
    while queue:
        x, y = queue.popleft()
        if not (0 <= x < width and 0 <= y < height) or wall[y * width + x] or not is_wall(*pixels[x, y]):
            continue
        wall[y * width + x] = 1
        queue.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))

    mask = Image.new('L', picture.size)
    mask.putdata([0 if wall[i] else 255 for i in range(width * height)])
    # Keep only the logo itself: loose spray flecks fall away, and thin outlines close up.
    mask = mask.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    mask = mask.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(5))

    big = (width * SCALE, height * SCALE)
    colour = picture.resize(big, Image.LANCZOS)
    alpha = mask.resize(big, Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))
    colour.putalpha(alpha)
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    colour.save(OUTPUT)


if __name__ == '__main__':
    sys.exit(main())
