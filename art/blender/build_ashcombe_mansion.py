"""The drawing room at the Ashcombe house, with the ballroom seen through its arch, from ashcombe_mansion_ballroom.jpg. Electric light, silent and even, per GDD §6."""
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

MATERIALS = ['mat_view', 'mat_floral', 'mat_boards', 'mat_wood', 'mat_stone', 'mat_iron', 'mat_glass', 'mat_glow', 'mat_rug', 'mat_plaster', 'mat_cloth', 'mat_paper']
rng = random.Random(1880)
lights = []
HIGH = 4.0
EL = (.96, .92, .84)


def chandelier(e, x, y, z):
    e.cylinder('mat_iron', (x, y, HIGH), (x, y, z), .015, .015, 4, False)
    for i in range(8):
        a = math.tau * i / 8
        px, py = x + math.cos(a) * .5, y + math.sin(a) * .5
        e.cylinder('mat_iron', (x, y, z), (px, py, z - .08), .012, .012, 3, False)
        e.cylinder('mat_glow', (px, py, z - .08), (px, py, z + .1), .04, .05, 6, True, .3)
    lights.append((Vector((x, y, z - .3)), 1100, EL))


def sofa(e, x, y, yaw_x):
    w, d = 1.0, .42
    e.tint = (.46, .5, .56)
    lo = (x - (d if yaw_x else w), y - (w if yaw_x else d), 0)
    hi = (x + (d if yaw_x else w), y + (w if yaw_x else d), .44)
    e.box('mat_rug', lo, hi, .6, 'xXyYZ', collide=True)
    if yaw_x:
        e.box('mat_rug', (x - d if yaw_x > 0 else x + d - .16, y - w, .44), (x - d + .16 if yaw_x > 0 else x + d, y + w, .9), .6, 'xXyYZ')
    else:
        e.box('mat_rug', (x - w, y + d - .16, .44), (x + w, y + d, .9), .6, 'xXyYZ')
    e.tint = (1, .98, .92)


def build():
    e = Env(MATERIALS)
    x0, x1, y0, y1 = -6, 6, 0, 10
    paper = dict(lower='mat_wood', upper='mat_floral', dado=1.0, tile=1.4)
    e.tint = (1, .98, .92)
    R.slab(e, 'mat_boards', x0, x1, y0, y1, 0)
    R.slab(e, 'mat_stone', x0, x1, y0, y1, HIGH, up=False)
    e.tint = (.5, .52, .58)
    e.quad('mat_rug', (x0 + 1.4, 1.6, .012), (x1 - 1.4, 1.6, .012), (x1 - 1.4, 8.4, .012), (x0 + 1.4, 8.4, .012), [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0, 1))
    e.tint = (1, .98, .92)
    R.wall(e, (x0, y0), (x1, y0), HIGH, (0, 1, 0), [(5.3, 6.7, 0, 2.5)], **paper)
    R.wall(e, (x1, y1), (x0, y1), HIGH, (0, -1, 0), [(4.4, 7.6, 0, 3.2)], **paper)
    R.wall(e, (x0, y0), (x0, y1), HIGH, (1, 0, 0), [(1.6, 3.2, .7, 3.3), (6.8, 8.4, .7, 3.3)], **paper)
    R.wall(e, (x1, y0), (x1, y1), HIGH, (-1, 0, 0), **paper)
    for a, b in ((1.6, 3.2), (6.8, 8.4)):
        e.quad('mat_glass', (x0, a, .7), (x0, b, .7), (x0, b, 3.3), (x0, a, 3.3), [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (1, 0, 0))
        lights.append((Vector((x0 + .7, (a + b) / 2, 2.2)), 200, (.72, .8, .95)))
    e.box('mat_wood', (-.75, -.08, 0), (.75, -.01, 2.5), .6, 'Y')
    e.collider((-.8, -.3, 0), (.8, -.01, 3))
    # The ballroom beyond the arch, for looking at and not for walking in, yet.
    e.collider((-1.6, y1 - .1, 0), (1.6, y1 + .2, 3.2))
    R.slab(e, 'mat_boards', -7, 7, y1, y1 + 12, 0)
    R.slab(e, 'mat_stone', -7, 7, y1, y1 + 12, 5, up=False)
    for a, b, n in (((-7, y1 + 12), (7, y1 + 12), (0, -1, 0)),):
        e.box('mat_floral', (a[0], a[1], 0), (b[0], b[1] + .1, 5), 1.4, 'y')
    e.box('mat_floral', (-7, y1, 0), (-6.9, y1 + 12, 5), 1.4, 'X')
    e.box('mat_floral', (6.9, y1, 0), (7, y1 + 12, 5), 1.4, 'x')
    lights.append((Vector((0, y1 + 6, 4)), 900, EL))
    chandelier(e, 0, 5, 3.2)
    for x, y in ((-5.8, .4), (5.8, .4), (5.8, 9.6), (-5.8, 9.6)):
        e.cylinder('mat_glow', (x, y, 2.3), (x, y, 2.5), .05, .06, 6, True, .3)
        lights.append((Vector((x * .88, y + (.5 if y < 5 else -.5), 2.4)), 140, EL))
    sofa(e, -2.4, 7.0, 0)
    sofa(e, 2.6, 4.6, -1)
    R.table(e, -.2, 4.7, .5, .36, .46)
    R.chair(e, -2.6, 3.6, -math.pi / 2)
    R.bookcase(e, 3, y0, 2.4, 2.3, rng)
    e.cylinder('mat_stone', (-.3, 4.7, .46), (-.3, 4.7, .54), .06, .09, 8, True, .3)
    # A piano by the windows, the lid shut.
    e.box('mat_wood', (-5.6, 4.2, .3), (-3.9, 6.2, 1.0), .5, 'xXyYZ', collide=True)
    e.tint = (1, 1, 1)
    return e


def main():
    kit.reset_scene()
    e = build()
    obj = e.finish('env_ashcombe_mansion', D.materials_for(MATERIALS))
    extras = [
        empty('SPAWN_player', (0, 1.3, 0)), empty('INT_exit', (0, .4, 0)),
        empty('SPAWN_clara', (-2.4, 6.4, 0)), empty('INT_clara', (-1.9, 5.2, 0)),
    ]
    R.bake_and_export(e, obj, 'env_ashcombe_mansion', lights, extras, ambient=1.0)


if __name__ == '__main__':
    main()
