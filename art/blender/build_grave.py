"""The grave pieces the game swaps at runtime: a fresh mound, and the same plot dug open."""
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env as E
import kit
from env import Env

MATERIALS = ['mat_earth', 'mat_pit']
rng = random.Random(1898)
W, L = .62, 1.3


def lumpy(e, lo_x, hi_x, lo_y, hi_y, height, cells=(5, 7)):
    """A mound as a low grid: full at the middle, meeting the ground at the rim."""
    nx, ny = cells
    def z(i, j):
        u, v = i / nx * 2 - 1, j / ny * 2 - 1
        rim = max(0.0, 1 - u * u) * max(0.0, 1 - v ** 4)
        return height * rim ** .55 * (1 + (.14 * rng.random() if 0 < i < nx and 0 < j < ny else 0))
    heights = [[z(i, j) for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny):
            x0, x1 = lo_x + (hi_x - lo_x) * i / nx, lo_x + (hi_x - lo_x) * (i + 1) / nx
            y0, y1 = lo_y + (hi_y - lo_y) * j / ny, lo_y + (hi_y - lo_y) * (j + 1) / ny
            e.quad('mat_earth', (x0, y0, heights[i][j]), (x1, y0, heights[i + 1][j]), (x1, y1, heights[i + 1][j + 1]), (x0, y1, heights[i][j + 1]), [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], (0, 0, 1))


def mound():
    e = Env(MATERIALS)
    lumpy(e, -W, W, -L, L, .32)
    return e


def open_grave():
    """Flat ground can't hold a real hole, so a dark floor sits under a raised lip of dug earth."""
    e = Env(MATERIALS)
    rim = .22
    e.quad('mat_pit', (-W, -L, .03), (W, -L, .03), (W, L, .03), (-W, L, .03), [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0, 1))
    for (x0, y0, x1, y1), f in (((-W, -L - rim, W, -L), (0, 1, .4)), ((-W, L, W, L + rim), (0, -1, .4)), ((-W - rim, -L, -W, L), (1, 0, .4)), ((W, -L, W + rim, L), (-1, 0, .4))):
        e.quad('mat_earth', (x0, y0, .12), (x1, y0, .12), (x1, y1, .12), (x0, y1, .12), [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], (0, 0, 1))
    for a, b in (((-W, -L), (W, -L)), ((W, -L), (W, L)), ((W, L), (-W, L)), ((-W, L), (-W, -L))):
        mid = (0, 0, 1)
        e.quad('mat_earth', (*a, .12), (*b, .12), (*b, .03), (*a, .03), [(0, 0), (1, 0), (1, .2), (0, .2)], (-a[0] - b[0], -a[1] - b[1], .1))
    lumpy(e, W + rim, W + 1.3, -L, L, .46)
    return e


def main():
    kit.reset_scene()
    pit = E.np.broadcast_to(E.rgb('#0c0a08'), (64, 64, 3)).copy()
    materials = [E.plain_material('mat_earth', E.save_rgb('env_earth', E.earth())), E.plain_material('mat_pit', E.save_rgb('env_pit', pit))]
    first = mound().finish('grave_mound', materials)
    second = open_grave().finish('grave_open', materials)
    os.makedirs(kit.EXPORTS, exist_ok=True)
    kit.export(first, 'prop_grave', extra=[second])
    kit.save_blend('prop_grave')


main()
