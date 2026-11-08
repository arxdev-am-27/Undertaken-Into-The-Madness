"""Paints the sky's tileable cloud map and the distant skyline. Run from the repo root: python3 art/tools/paint_sky.py"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

OUT = 'apps/game/public/sky'
rng = random.Random(1898)


def clouds(size=256):
    """Tileable value noise, several octaves. Red is broad cloud, green is fine wisps."""
    def layer(cells, seed):
        r = random.Random(seed)
        grid = [[r.random() for _ in range(cells)] for _ in range(cells)]
        def at(u, v):
            x, y = u * cells, v * cells
            x0, y0 = int(x) % cells, int(y) % cells
            fx, fy = x - int(x), y - int(y)
            fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
            a = grid[y0][x0] + (grid[y0][(x0 + 1) % cells] - grid[y0][x0]) * fx
            b = grid[(y0 + 1) % cells][x0] + (grid[(y0 + 1) % cells][(x0 + 1) % cells] - grid[(y0 + 1) % cells][x0]) * fx
            return a + (b - a) * fy
        return at
    broad = [(layer(4 * 2 ** i, 7 + i), .5 ** i) for i in range(4)]
    fine = [(layer(16 * 2 ** i, 40 + i), .5 ** i) for i in range(3)]
    image = Image.new('RGB', (size, size))
    px = image.load()
    for y in range(size):
        for x in range(size):
            u, v = x / size, y / size
            a = sum(f(u, v) * w for f, w in broad) / sum(w for _, w in broad)
            b = sum(f(u, v) * w for f, w in fine) / sum(w for _, w in fine)
            px[x, y] = (int(a * 255), int(b * 255), 0)
    image.save(f'{OUT}/clouds.png', optimize=True)


def skyline(width=2048, height=256):
    """White on clear: rooflines, spires, chimneys and masts. The game tints it to sit in the fog."""
    scale = 2
    image = Image.new('L', (width * scale, height * scale), 0)
    d = ImageDraw.Draw(image)
    W, H = width * scale, height * scale
    x = 0
    while x < W:
        w = rng.randint(50, 150) * scale
        top = H - rng.randint(50, 110) * scale
        roof = rng.choice(('gable', 'gable', 'flat', 'mansard'))
        d.rectangle((x, top, x + w, H), fill=255)
        if roof == 'gable':
            d.polygon([(x - 4, top), (x + w + 4, top), (x + w // 2, top - w * .55)], fill=255)
        elif roof == 'mansard':
            d.polygon([(x, top), (x + w, top), (x + w - 12, top - 26), (x + 12, top - 26)], fill=255)
        for _ in range(rng.randint(1, 3)):
            cx = x + rng.randint(8, max(9, w - 8))
            tall = rng.randint(18, 44) * scale
            d.rectangle((cx - 7, top - tall, cx + 7, top + 10), fill=255)
            d.rectangle((cx - 10, top - tall - 5, cx + 10, top - tall), fill=255)
        x += w + rng.randint(-6, 14)
    # The city's spires: tall, thin, and spaced so one is usually in view.
    for i in range(9):
        cx = int(W * (i + .3 + rng.random() * .4) / 9)
        base = rng.randint(30, 50) * scale
        body = rng.randint(120, 170) * scale
        tower = H - body
        d.rectangle((cx - base // 2, tower, cx + base // 2, H), fill=255)
        tip = max(6, tower - rng.randint(60, 130) * scale)
        d.polygon([(cx - base // 2 - 4, tower), (cx + base // 2 + 4, tower), (cx, tip)], fill=255)
        d.rectangle((cx - 2, tip - 18, cx + 2, tip + 8), fill=255)
        d.rectangle((cx - 9, tip - 12, cx + 9, tip - 8), fill=255)
    for i in range(4):
        cx = rng.randint(0, W)
        for k in (-40, 40):
            d.line((cx + k, H, cx + k, H - 170 * scale), fill=255, width=4)
            d.line((cx + k - 26, H - 130 * scale, cx + k + 26, H - 130 * scale), fill=255, width=3)
    image = image.resize((width, height), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.6))
    out = Image.new('LA', (width, height), 255)
    out.putalpha(image)
    out.save(f'{OUT}/skyline.png', optimize=True)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    clouds()
    skyline()
    print({f: os.path.getsize(f'{OUT}/{f}') // 1024 for f in os.listdir(OUT)})
