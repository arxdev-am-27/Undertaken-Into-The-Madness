"""Moll Garrity's warehouse, from docks_moll_warehouse.jpg: brick and crates, block and tackle, a hatch in the floor, and the ledger on a table of packing cases."""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import district as D
import env as E
import kit
import rooms as R
from district import empty
from env import Env

MATERIALS = ['mat_view', 'mat_brick', 'mat_boards', 'mat_wood', 'mat_stone', 'mat_iron', 'mat_glass', 'mat_glow', 'mat_flagstone', 'mat_rug', 'mat_plaster']
rng = random.Random(1879)
lights = []
X0, X1, Y0, Y1, TALL = -7, 7, 0, 15, 5.2


def stack(e, x, y, rows=2):
    for z in range(rows):
        size = 1.1 - z * .12
        e.box('mat_wood', (x - size / 2, y - size / 2, z * 1.1 if z == 0 else 1.1 + (z - 1) * .98), (x + size / 2, y + size / 2, (z + 1) * 1.1 if z == 0 else 1.1 + z * .98), .6, 'xXyYZ', collide=z == 0)
    e.collider((x - .55, y - .55, 0), (x + .55, y + .55, rows))


def build():
    e = Env(MATERIALS)
    plain = dict(lower='mat_brick', upper='mat_brick', dado=None, tile=1.2)
    e.tint = (.7, .68, .66)
    R.slab(e, 'mat_boards', X0, X1, Y0, Y1, 0)
    R.slab(e, 'mat_boards', X0, X1, Y0, Y1, TALL, up=False)
    R.wall(e, (X0, Y0), (X1, Y0), TALL, (0, 1, 0), [(6.3, 7.7, 0, 2.5)], **plain)
    R.wall(e, (X1, Y1), (X0, Y1), TALL, (0, -1, 0), **plain)
    R.wall(e, (X0, Y0), (X0, Y1), TALL, (1, 0, 0), **plain)
    R.wall(e, (X1, Y0), (X1, Y1), TALL, (-1, 0, 0), **plain)
    e.box('mat_wood', (-.75, -.08, 0), (.75, -.01, 2.5), .6, 'Y')
    e.collider((-.8, -.3, 0), (.8, -.01, 3))
    for y in (3, 7, 11):
        e.box('mat_wood', (X0, y - .18, TALL - .36), (X1, y + .18, TALL), .9, 'yYz')
        for x in (-4, 4):
            e.cylinder('mat_wood', (x, y, 0), (x, y, TALL - .36), .16, .16, 8, False, 1.2)
            e.collider((x - .16, y - .16, 0), (x + .16, y + .16, TALL))
    # Stacks down both walls, the crew's stock on the left and honest cargo on the right.
    for x, y, rows in ((-5.8, 2, 3), (-5.8, 3.3, 2), (-5.8, 8.6, 3), (-5.8, 9.9, 2), (-5.8, 12.6, 3), (5.8, 2.4, 2), (5.8, 5.5, 3), (5.8, 6.8, 2), (5.8, 12.4, 3), (4.6, 12.4, 2)):
        stack(e, x, y, rows)
    for x, y in ((5.9, 9), (5.9, 9.8), (5.2, 9.4)):
        R.barrel(e, x, y)
    # The hatch, with its ring, and the tackle hanging over it.
    hx, hy = 2.6, 9.6
    e.tint = (.5, .46, .42)
    e.box('mat_wood', (hx - .9, hy - .9, 0), (hx + .9, hy + .9, .03), .5, 'xXyYZ')
    for s in (-.9, .9):
        e.box('mat_iron', (hx - .92, hy + s - .04, 0), (hx + .92, hy + s + .04, .05), .3, 'xXyYZ')
    e.cylinder('mat_iron', (hx - .12, hy, .05), (hx + .12, hy, .05), .03, .03, 6, True)
    e.tint = (.7, .68, .66)
    e.cylinder('mat_iron', (hx, hy, TALL - .36), (hx, hy, 2.6), .016, .016, 3, False)
    e.cylinder('mat_wood', (hx, hy, 2.75), (hx, hy, 2.5), .13, .13, 8, True, .5)
    e.cylinder('mat_iron', (hx, hy, 2.5), (hx, hy, 2.1), .012, .012, 3, False)
    # Moll's table: packing cases, a plank, the ledger and a lamp.
    tx, ty = -1.6, 11.5
    for dx in (-.85, .85):
        e.box('mat_wood', (tx + dx - .35, ty - .4, 0), (tx + dx + .35, ty + .4, .72), .6, 'xXyYZ')
    e.box('mat_wood', (tx - 1.3, ty - .5, .72), (tx + 1.3, ty + .5, .8), .7, 'xXyYzZ')
    e.collider((tx - 1.3, ty - .5, 0), (tx + 1.3, ty + .5, .8))
    e.box('mat_rug', (tx - .25, ty - .18, .8), (tx + .25, ty + .18, .84), .3, 'xXyYZ')
    R.oil_lamp(e, tx + .85, ty + .2, .8, lights, 120)
    # Light through the high windows, and gas on the beams.
    for y in (3.5, 8, 12.5):
        e.quad('mat_glass', (X1 - .02, y + .8, 3.1), (X1 - .02, y - .8, 3.1), (X1 - .02, y - .8, 4.4), (X1 - .02, y + .8, 4.4), [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (-1, 0, 0))
        lights.append((Vector((X1 - .8, y, 3.7)), 150, (.55, .66, .9)))
    for x, y in ((-2, 5), (2, 5), (0, 10)):
        e.cylinder('mat_iron', (x, y, TALL - .36), (x, y, 3.4), .012, .012, 4, False)
        e.cylinder('mat_glass', (x, y, 3.4), (x, y, 3.1), .1, .08, 6, True)
        lights.append((Vector((x, y, 2.95)), 260, (1, .62, .28)))
    e.tint = (1, 1, 1)
    return e


def main():
    kit.reset_scene()
    e = build()
    obj = e.finish('env_moll_warehouse', D.materials_for(MATERIALS))
    extras = [
        empty('SPAWN_player', (0, 1.2, 0)), empty('INT_exit', (0, .4, 0)),
        empty('SPAWN_moll', (-1.6, 12.4, 0)), empty('INT_moll', (-1.6, 10.6, 0)),
        empty('SPAWN_dunn', (.9, 11.9, 0)),
    ]
    R.bake_and_export(e, obj, 'env_moll_warehouse', lights, extras)


if __name__ == '__main__':
    main()
