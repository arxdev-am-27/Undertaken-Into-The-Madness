"""The back of Kovar & Sons: hall, study, embalming room, carriage house, and, set apart in the model, the attic and cellar reached by stairs."""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env as E
import kit
import rooms as R
from env import Env, empty

MATERIALS = ['mat_view', 'mat_paper', 'mat_boards', 'mat_plaster', 'mat_wood', 'mat_stone', 'mat_iron', 'mat_glass', 'mat_glow', 'mat_rug', 'mat_cloth', 'mat_sign_paper', 'mat_brick', 'mat_flagstone', 'mat_floral']
HIGH = 3.0
HW = 1.2     # Half the hall's width.
HL = 10.0    # The hall's length, and where the garage begins.
GAP = .16    # Wall thickness between rooms.
rng = random.Random(1878)
lights = []

# Attic and cellar sit off to the sides, because interaction only looks at plan position.
ATTIC_X = 26
CELLAR_X = -32


def hall(e):
    """Wider than it was: a man and a coffin can pass."""
    R.slab(e, 'mat_boards', -HW, HW, 0, HL, 0)
    R.slab(e, 'mat_plaster', -HW, HW, 0, HL, HIGH, up=False)
    R.wall(e, (-HW, 0), (HW, 0), HIGH, (0, 1, 0), [(.5, 1.9, 0, 2.2)])
    R.wall(e, (HW, HL), (-HW, HL), HIGH, (0, -1, 0), [(.2, 2.2, 0, 2.5)])
    R.wall(e, (-HW, 0), (-HW, HL), HIGH, (1, 0, 0), [(2.6, 3.8, 0, 2.3)])
    R.wall(e, (HW, 0), (HW, HL), HIGH, (-1, 0, 0), [(2.6, 3.8, 0, 2.3), (7.4, 9.2, 0, 2.4)])
    # The way back to the parlor stands open, and glows.
    e.box('mat_paper', (-.7, -1.4, 0), (.7, 0, 2.2), 1.4, 'XxYz')
    R.door_frame(e, 0, 0, 1.4, 2.2, True)
    e.collider((-HW, -1.7, 0), (HW, -1.4, 3))
    e.collider((-HW, -1.4, 0), (-.7, 0, 3))
    e.collider((.7, -1.4, 0), (HW, 0, 3))
    lights.append((Vector((0, -.7, 2.0)), 40, (1, .66, .34)))
    # Doorways through to the rooms, with their thickness showing.
    for x0, x1 in ((-HW - GAP, -HW), (HW, HW + GAP)):
        e.box('mat_wood', (x0, 2.6, 0), (x1, 2.6, 2.3), .7, 'Y')
        e.box('mat_wood', (x0, 3.8, 0), (x1, 3.8, 2.3), .7, 'y')
        e.box('mat_wood', (x0, 2.6, 2.3), (x1, 3.8, 2.3), .7, 'z')
    R.door_frame(e, -HW, 3.2, 1.2, 2.3, False)
    R.door_frame(e, HW, 3.2, 1.2, 2.3, False)
    e.box('mat_wood', (-1.0, HL, 0), (-1.0, HL + GAP, 2.5), .7, 'X')
    e.box('mat_wood', (1.0, HL, 0), (1.0, HL + GAP, 2.5), .7, 'x')
    e.box('mat_wood', (-1.0, HL, 2.5), (1.0, HL + GAP, 2.5), .7, 'z')
    e.quad('mat_stone', (-1.0, HL, .002), (1.0, HL, .002), (1.0, HL + GAP, .002), (-1.0, HL + GAP, .002), [(0, 0), (1, 0), (1, .1), (0, .1)], (0, 0, 1))
    R.door_frame(e, 0, HL, 2.0, 2.5, True)
    # Hall lamps, turned up: nobody should have to feel for the wall.
    for y in (2.4, 6.8):
        e.cylinder('mat_iron', (0, y, HIGH), (0, y, 2.5), .012, .012, 4, False)
        e.cylinder('mat_glow', (0, y, 2.5), (0, y, 2.25), .09, .06, 6, True)
        lights.append((Vector((0, y, 2.15)), 110, (1, .64, .3)))
    # Stairs up to the attic, climbing east.
    sx, sy0, sy1 = HW, 7.4, 9.2
    R.slab(e, 'mat_boards', sx, sx + .6, sy0, sy1, 0)
    for i in range(8):
        x = sx + .6 + i * .28
        z = .19 * (i + 1)
        e.box('mat_wood', (x, sy0, 0), (x + .28, sy1, z), .6, 'xZ')
    e.box('mat_paper', (sx, sy0 - .02, 0), (sx + 3, sy0, 3), 1.4, 'Y')
    e.box('mat_paper', (sx, sy1, 0), (sx + 3, sy1 + .02, 3), 1.4, 'y')
    e.quad('mat_plaster', (sx, sy0, 2.9), (sx + 3, sy0, 2.9), (sx + 3, sy1, 2.9), (sx, sy1, 2.9), [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0, -1))
    e.box('mat_wood', (sx + 2.9, sy0, 0), (sx + 3, sy1, 3), .7, 'x')
    lights.append((Vector((sx + 1.2, 8.3, 2.5)), 40, (1, .66, .34)))
    e.collider((sx + 1.3, sy0, 0), (sx + 3.2, sy1, 3))
    e.collider((sx, sy0 - .3, 0), (sx + 3.2, sy0, 3))
    e.collider((sx, sy1, 0), (sx + 3.2, sy1 + .3, 3))


def study(e):
    x0, x1, y0, y1 = -8.2, -HW - GAP, 0, 6.5
    R.slab(e, 'mat_boards', x0, x1, y0, y1, 0)
    R.slab(e, 'mat_plaster', x0, x1, y0, y1, HIGH, up=False)
    e.quad('mat_rug', (x0 + 1.4, y0 + 1.2, .012), (x1 - 1.4, y0 + 1.2, .012), (x1 - 1.4, y1 - 1.2, .012), (x0 + 1.4, y1 - 1.2, .012), [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0, 1))
    R.wall(e, (x0, y0), (x1, y0), HIGH, (0, 1, 0), [(2.4, 4.2, .9, 2.4)])
    R.wall(e, (x1, y1), (x0, y1), HIGH, (0, -1, 0))
    R.wall(e, (x0, y0), (x0, y1), HIGH, (1, 0, 0))
    R.wall(e, (x1, y0), (x1, y1), HIGH, (-1, 0, 0), [(2.6, 3.8, 0, 2.3)])
    e.quad('mat_glass', (x0 + 2.4, y0, .9), (x0 + 4.2, y0, .9), (x0 + 4.2, y0, 2.4), (x0 + 2.4, y0, 2.4), [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (0, 1, 0))
    lights.append((Vector((x0 + 3.3, y0 + .6, 1.8)), 70, (.55, .68, .95)))
    lights.append((Vector((-4.6, 3.4, 2.5)), 130, (1, .7, .4)))
    R.bookcase(e, -4.8, y1 - .28, 3.6, 2.3, rng)
    R.bookcase(e, x0, 3.4, 3.0, 2.3, rng, along_x=False)
    # Tobias's real desk, unlike the one the customers see: every bill he hasn't answered.
    dx, dy = -6.2, 1.8
    R.table(e, dx, dy, .75, .4)
    for i, (ax, ay) in enumerate(((-.4, .05), (-.1, -.1), (.3, .1))):
        z = .76 + i * .003
        e.quad('mat_sign_paper', (dx + ax - .2, dy + ay - .14, z), (dx + ax + .2, dy + ay - .14, z), (dx + ax + .2, dy + ay + .14, z), (dx + ax - .2, dy + ay + .14, z), [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0, 1))
    R.oil_lamp(e, dx + .5, dy + .22, .76, lights, 60)
    R.chair(e, dx, dy + .75, math.pi)


def embalming(e):
    x0, x1, y0, y1 = HW + GAP, 8.8, 0, 7
    R.slab(e, 'mat_flagstone', x0, x1, y0, y1, 0, tile=2.0)
    R.slab(e, 'mat_plaster', x0, x1, y0, y1, HIGH, up=False)
    tiles = dict(lower='mat_stone', upper='mat_plaster', dado=1.3)
    R.wall(e, (x0, y0), (x1, y0), HIGH, (0, 1, 0), [(2.8, 4.6, 1.4, 2.5)], **tiles)
    R.wall(e, (x1, y1), (x0, y1), HIGH, (0, -1, 0), **tiles)
    R.wall(e, (x1, y0), (x1, y1), HIGH, (-1, 0, 0), **tiles)
    R.wall(e, (x0, y0), (x0, y1), HIGH, (1, 0, 0), [(2.6, 3.8, 0, 2.3)], **tiles)
    e.quad('mat_glass', (x0 + 2.8, y0, 1.4), (x0 + 4.6, y0, 1.4), (x0 + 4.6, y0, 2.5), (x0 + 2.8, y0, 2.5), [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (0, 1, 0))
    lights.append((Vector((x0 + 3.7, y0 + .6, 2.0)), 70, (.55, .68, .95)))
    lights.append((Vector((2.4, 1.6, 2.5)), 70, (.8, .85, .95)))
    # The porcelain slab, tilted toward its drain, under one hard lamp.
    cx, cy = 5.0, 3.9
    e.box('mat_stone', (cx - 1.05, cy - .45, .82), (cx + 1.05, cy + .45, .9), .7)
    e.box('mat_stone', (cx - .22, cy - .22, 0), (cx + .22, cy + .22, .82), .7, 'xXyY')
    e.cylinder('mat_iron', (cx + 1.02, cy, .84), (cx + 1.02, cy, .9), .03, .03, 6, True)
    e.collider((cx - 1.05, cy - .45, 0), (cx + 1.05, cy + .45, .9))
    e.cylinder('mat_iron', (cx, cy, HIGH), (cx, cy, 2.2), .01, .01, 4, False)
    e.cylinder('mat_iron', (cx, cy, 2.2), (cx, cy, 2.04), .05, .22, 8, False, .4)
    lights.append((Vector((cx, cy, 1.95)), 130, (1, .78, .5)))
    # Cabinet of fluids along the east wall.
    e.box('mat_wood', (x1 - .42, 1.4, 0), (x1, 4.6, .9), .7, 'xyYZ', collide=True)
    for i in range(11):
        R.jar(e, x1 - .22, 1.6 + i * .27, .92, .055 + rng.uniform(-.008, .01), rng.uniform(.16, .26))
    e.box('mat_wood', (x1 - .28, 1.4, 1.7), (x1, 4.6, 1.74), .7, 'xyYzZ')
    for i in range(8):
        R.jar(e, x1 - .14, 1.7 + i * .36, 1.74, .05, rng.uniform(.14, .22))
    # Tobias's instruments on a side table.
    R.table(e, 2.7, y1 - .5, .8, .36)
    for i in range(3):
        e.box('mat_cloth', (2.3 + i * .25, y1 - .62, .76), (2.48 + i * .25, y1 - .42, .8 + i * .012), .3, 'xXyYZ')
    R.oil_lamp(e, 3.25, y1 - .4, .76, lights, 40)


def carriage(e):
    """The garage behind the house: room to walk round the hearse, and the street doors at the far end."""
    x0, x1, y0, y1 = -8.2, 8.8, HL + GAP, HL + 12
    tall = 4.2
    R.slab(e, 'mat_stone', x0, x1, y0, y1, 0, tile=2.4)
    R.slab(e, 'mat_boards', x0, x1, y0, y1, tall, up=False)
    plain = dict(lower='mat_brick', upper='mat_brick', dado=None, tile=1.2)
    R.wall(e, (x0, y0), (x1, y0), tall, (0, 1, 0), [(7.2, 9.2, 0, 2.5)], **plain)
    R.wall(e, (x1, y1), (x0, y1), tall, (0, -1, 0), **plain)
    R.wall(e, (x0, y0), (x0, y1), tall, (1, 0, 0), **plain)
    R.wall(e, (x1, y0), (x1, y1), tall, (-1, 0, 0), **plain)
    # The street doors, shut. There's a wicket in the left leaf for a man on foot.
    dw = 2.2
    for sx in (-dw, 0):
        e.box('mat_wood', (.2 + sx, y1 - .08, 0), (.2 + sx + dw - .02, y1, 3.3), .6, 'y')
    e.box('mat_iron', (-2.1, y1 - .12, 1.4), (2.5, y1 - .08, 1.5), .3, 'yzZ')
    e.box('mat_wood', (-1.5, y1 - .1, 0), (-.5, y1 - .08, 2.0), .5, 'y')
    for x in (-3.6, 0.2, 4.0):
        e.box('mat_wood', (x - .08, y0, 3.7), (x + .08, y1, 3.9), .8, 'xXz')
    # Dynamo and charging leads, the only new thing Tobias has bought in twenty years.
    gx, gy = 7.2, y0 + 7
    e.box('mat_wood', (gx - .6, gy - .5, 0), (gx + .6, gy + .5, .3), .7, 'xXyYZ', collide=True)
    e.cylinder('mat_iron', (gx - .45, gy, .68), (gx + .45, gy, .68), .34, .34, 10, True, .5)
    e.cylinder('mat_stone', (gx, gy, .3), (gx, gy, .4), .4, .4, 6, False)
    e.cylinder('mat_iron', (gx - .45, gy + .1, .9), (gx - 4.0, gy - .6, 1.5), .018, .018, 4, False)
    e.collider((gx - .6, gy - .5, 0), (gx + .6, gy + .5, 1.1))
    # Workbench, tools on the wall.
    bx0, bx1 = x0 + .1, x0 + .75
    e.box('mat_wood', (bx0, y0 + 2.4, .84), (bx1, y0 + 6, .92), .8)
    for y in (y0 + 2.5, y0 + 5.8):
        e.box('mat_wood', (bx0 + .05, y, 0), (bx1 - .05, y + .1, .84), .7, 'xXyY')
    e.collider((bx0, y0 + 2.4, 0), (bx1, y0 + 6, .92))
    for i in range(6):
        y = y0 + 2.8 + i * .5
        e.box('mat_iron', (x0 + .03, y, 1.3), (x0 + .05, y + .05, 1.9 - i * .05), .3, 'X')
    R.barrel(e, x0 + .8, y1 - 1.2)
    R.barrel(e, x0 + 1.6, y1 - .8)
    for x in (-3.4, 3.8):
        e.cylinder('mat_iron', (x, y0 + 6, tall), (x, y0 + 6, 3.0), .012, .012, 4, False)
        e.cylinder('mat_iron', (x, y0 + 6, 3.0), (x, y0 + 6, 2.86), .05, .24, 8, False, .4)
        e.cylinder('mat_glow', (x, y0 + 6, 2.84), (x, y0 + 6, 2.72), .05, .03, 6, True)
        lights.append((Vector((x, y0 + 6, 2.65)), 240, (1, .66, .3)))
    lights.append((Vector((x0 + 2, y0 + 3.5, 2.4)), 90, (1, .62, .26)))
    lights.append((Vector((0, y1 - 2, 3.0)), 120, (.75, .8, .95)))


def attic(e):
    """Anselm's room in the gable, from the owner's kovar_attic_bedroom.jpg, with the oval window the street sees: peeling paper, sloped ceiling, heavy rafters."""
    cx = ATTIC_X
    half = 4.3
    x0, x1, y0, y1 = cx - half, cx + half, 0, 9.2
    knee, ridge = 1.3, 3.7
    e.tint = (.8, .74, .7)
    R.slab(e, 'mat_boards', x0, x1, y0, y1, 0)
    paper = dict(lower='mat_floral', upper='mat_floral', dado=None, tile=1.4)
    R.wall(e, (x0, y0), (x0, y1), knee, (1, 0, 0), **paper)
    R.wall(e, (x1, y0), (x1, y1), knee, (-1, 0, 0), **paper)
    e.collider((x0 - .3, y0, 0), (x0, y1, 5))
    e.collider((x1, y0, 0), (x1 + .3, y1, 5))
    rise = ridge - knee
    for ax, facing in ((x0, 1), (x1, -1)):
        e.quad('mat_plaster', (ax, y0, knee), (ax, y1, knee), (cx, y1, ridge), (cx, y0, ridge), [(0, 0), (y1 / 1.6, 0), (y1 / 1.6, 2), (0, 2)], (facing * .5, 0, -1))
    # Rafters and collar ties. The plaster between them has gone the colour of old teeth.
    for y in (.5, 2.2, 3.9, 5.6, 7.3, 8.8):
        for ax in (x0, x1):
            e.cylinder('mat_wood', (ax, y, knee - .16), (cx, y, ridge - .1), .075, .075, 4, False, .8)
    e.cylinder('mat_wood', (cx - 1.2, 7.3, 2.9), (cx + 1.2, 7.3, 2.9), .08, .08, 4, False, .8)
    # The gable by the stairs.
    n = (0, 1, 0)
    span = (x1 - x0) / 1.4
    e.quad('mat_floral', (x0, y0, 0), (x1, y0, 0), (x1, y0, knee), (x0, y0, knee), [(0, 0), (span, 0), (span, .93), (0, .93)], n)
    e.quad('mat_floral', (x0, y0, knee), (x1, y0, knee), (cx, y0, ridge), (cx, y0, ridge), [(0, 0), (span, 0), (span / 2, 1.7), (span / 2, 1.7)], n)
    e.collider((x0, y0 - .3, 0), (x1, y0, 5))
    e.box('mat_wood', (cx - .9, .02, 0), (cx + .9, .08, 2.1), .7, 'Y')
    # The window gable: the oval sash that shows from the street.
    n = (0, -1, 0)
    oz, rx, rz = 2.0, 1.15, .62
    steps = 20
    ring = [(cx + rx * math.cos(math.tau * i / steps), oz + rz * math.sin(math.tau * i / steps)) for i in range(steps)]
    roof_at = lambda x: knee + rise * (1 - abs(x - cx) / half)
    # A solid papered gable, and the window set against it: the light in the glass is all that matters from inside.
    pts = [(x1, y1, knee), (x0, y1, knee), (cx, y1, ridge), (cx, y1, ridge)]
    e.quad('mat_floral', *pts, [((q[0] - x0) / 1.4, q[2] / 1.4) for q in pts], n)
    for i in range(steps):
        ia, ib = ring[i], ring[(i + 1) % steps]
        e.quad('mat_view', (cx, y1 - .02, oz), (ib[0], y1 - .02, ib[1]), (ia[0], y1 - .02, ia[1]), (cx, y1 - .02, oz), [(.5, .5), (.5 + (ib[0] - cx) / (2 * rx), .5 + (ib[1] - oz) / (2 * rz)), (.5 + (ia[0] - cx) / (2 * rx), .5 + (ia[1] - oz) / (2 * rz)), (.5, .5)], n)
        e.cylinder('mat_wood', (ia[0], y1 - .04, ia[1]), (ib[0], y1 - .04, ib[1]), .05, .05, 4, False, .8)
    e.box('mat_iron', (cx - rx, y1 - .06, oz - .018), (cx + rx, y1 - .02, oz + .018), .4, 'yzZ')
    e.box('mat_iron', (cx - .018, y1 - .06, oz - rz), (cx + .018, y1 - .02, oz + rz), .4, 'xXy')
    e.quad('mat_floral', (x1, y1, 0), (x0, y1, 0), (x0, y1, knee), (x1, y1, knee), [(span, 0), (0, 0), (0, .93), (span, .93)], n)
    e.collider((x0, y1, 0), (x1, y1 + .3, 5))
    lights.append((Vector((cx, y1 - .6, 2.0)), 120, (.62, .72, .95)))
    lights.append((Vector((cx, y1 - 3, 2.6)), 110, (.62, .72, .95)))
    # The iron bedstead on the right, under the slope.
    bx, by = cx + 3.5, 6.0
    e.box('mat_cloth', (bx - .44, by - 1.0, .4), (bx + .44, by + 1.0, .55), .6, 'xXyYZ')
    e.box('mat_rug', (bx - .46, by - 1.02, .42), (bx + .46, by + .3, .58), .9, 'xXyZ')
    e.box('mat_plaster', (bx - .35, by + .55, .55), (bx + .35, by + .9, .63), .5, 'xXyYZ')
    for sy, tall in ((-1.02, .8), (1.02, 1.0)):
        for sx in (-.44, .44):
            e.cylinder('mat_iron', (bx + sx, by + sy, 0), (bx + sx, by + sy, tall), .02, .02, 4, False)
        e.cylinder('mat_iron', (bx - .44, by + sy, tall - .03), (bx + .44, by + sy, tall - .03), .016, .016, 4, False)
        for i in range(5):
            sx = -.3 + i * .15
            e.cylinder('mat_iron', (bx + sx, by + sy, .45), (bx + sx, by + sy, tall - .03), .007, .007, 4, False)
    e.collider((bx - .46, by - 1.05, 0), (bx + .46, by + 1.05, .7))
    # The case from Vesz at the bed's foot.
    e.box('mat_wood', (bx - .36, by - 1.5, 0), (bx + .3, by - 1.12, .36), .5, 'xXyYZ', collide=True)
    for dx in (-.2, .14):
        e.box('mat_iron', (bx + dx - .02, by - 1.51, 0), (bx + dx + .02, by - 1.11, .37), .3, 'xXyYZ')
    # Washstand, jug and basin by the stairs.
    wx, wy = cx + 3.7, 1.7
    R.table(e, wx, wy, .32, .3, .8)
    e.cylinder('mat_stone', (wx, wy, .8), (wx, wy, .9), .1, .24, 8, False)
    e.cylinder('mat_stone', (wx - .02, wy + .02, .84), (wx - .02, wy + .02, 1.12), .09, .06, 6, True)
    e.box('mat_cloth', (cx + half - .03, 2.6, .95), (cx + half, 2.95, 1.28), .4, 'x')
    # The wardrobe beside the window.
    ax0, ax1, ay0, ay1 = cx + 1.0, cx + 2.4, .12, .82
    e.box('mat_wood', (ax0, ay0, 0), (ax1, ay1, 2.0), .9, 'xXyZ', collide=True)
    e.box('mat_wood', (ax0 - .03, ay0 - .03, 1.96), (ax1 + .03, ay1, 2.04), .9, 'xXyZ')
    for a, b in ((ax0 + .1, cx + 1.69), (cx + 1.71, ax1 - .1)):
        e.box('mat_wood', (a, ay1, .15), (b, ay1 + .02, 1.86), .5, 'Y')
    e.box('mat_iron', (cx + 1.68, ay1, 1.0), (cx + 1.71, ay1 + .05, 1.14), .2, 'xXYZ')
    e.box('mat_iron', (cx + 1.76, ay1, 1.0), (cx + 1.79, ay1 + .05, 1.14), .2, 'xXYZ')
    e.box('mat_wood', (cx + 1.3, .25, 2.04), (cx + 2.0, .7, 2.2), .5, 'xXyZ')
    # The desk along the left wall: Gray's, notes, the lamp on its bracket.
    R.table(e, cx - 3.5, 3.6, .42, 1.1)
    R.chair(e, cx - 2.8, 3.6, math.pi / 2)
    for i, (dy, tall) in enumerate(((.8, .24), (.56, .2), (.34, .22))):
        e.box('mat_cloth', (cx - 3.88, 3.6 + dy - .1, .76), (cx - 3.66, 3.6 + dy + .1, .76 + tall), .3, 'xXyYZ')
    e.quad('mat_sign_paper', (cx - 3.5, 3.2, .77), (cx - 3.5, 3.8, .77), (cx - 3.15, 3.8, .77), (cx - 3.15, 3.2, .77), [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0, 1))
    for i in range(2):
        R.jar(e, cx - 3.8, 2.95 + i * .16, .76, .05, .16)
    for y0_, y1_, z0, z1 in ((3.0, 3.5, 1.15, 1.75), (3.65, 4.05, 1.05, 1.6)):
        e.quad('mat_sign_paper', (x0 + .012, y0_, z0), (x0 + .012, y1_, z0), (x0 + .012, y1_, z1), (x0 + .012, y0_, z1), [(0, 0), (1, 0), (1, 1), (0, 1)], (1, 0, 0))
    lx, ly = x0 + .06, 2.7
    e.cylinder('mat_iron', (lx, ly, 1.46), (lx + .24, ly, 1.46), .012, .012, 4, False)
    e.cylinder('mat_iron', (lx + .24, ly, 1.46), (lx + .24, ly, 1.5), .05, .03, 6, False)
    e.cylinder('mat_glass', (lx + .24, ly, 1.5), (lx + .24, ly, 1.74), .08, .05, 6, True)
    lights.append((Vector((lx + .4, ly + .2, 1.7)), 170, (1, .66, .34)))
    lights.append((Vector((cx + .6, 3.2, 2.6)), 150, (1, .68, .4)))
    lights.append((Vector((cx + 1.6, 6.4, 2.2)), 90, (1, .68, .4)))
    e.tint = (1, 1, 1)


def cellar(e):
    cx = CELLAR_X
    x0, x1, y0, y1 = cx - 5.6, cx + 5.6, 0, 12.5
    tall = 2.7
    stone = dict(lower='mat_stone', upper='mat_stone', dado=None, tile=1.1)
    R.slab(e, 'mat_flagstone', x0, x1, y0, y1, 0, tile=2.2)
    R.slab(e, 'mat_boards', x0, x1, y0, y1, tall, up=False)
    R.wall(e, (x0, y0), (x1, y0), tall, (0, 1, 0), **stone)
    R.wall(e, (x1, y1), (x0, y1), tall, (0, -1, 0), **stone)
    R.wall(e, (x0, y0), (x0, y1), tall, (1, 0, 0), **stone)
    R.wall(e, (x1, y0), (x1, y1), tall, (-1, 0, 0), **stone)
    for y in (2, 4.5, 7, 9.5, 11.5):
        e.box('mat_wood', (x0, y - .1, tall - .2), (x1, y + .1, tall), .8, 'yYz')
    # Wooden stairs up to the parlor door.
    for i in range(6):
        y = .1 + i * .25
        e.box('mat_wood', (cx - .6, y, 2.1 - .3 * (i + 1)), (cx + .6, y + .25, 2.1 - .3 * i), .6, 'xXyZ')
    e.collider((cx - .7, 0, 0), (cx + .7, 1.3, 2.1))
    # Shelves of the parlor's dull stock: fluid, wax, coffin plates.
    for z in (.5, 1.1, 1.7):
        e.box('mat_wood', (x1 - .42, 1.2, z), (x1, 10.4, z + .04), .8, 'xyYzZ')
        for i in range(19):
            R.jar(e, x1 - .2, 1.45 + i * .46, z + .04, .06, rng.uniform(.14, .3))
    for y in (1.2, 4.4, 7.56, 10.36):
        e.box('mat_wood', (x1 - .42, y, 0), (x1 - .38, y + .04, 2.1), .7, 'xXyY')
    e.collider((x1 - .42, 1.2, 0), (x1, 10.4, 2.1))
    R.barrel(e, x0 + .6, 1.0)
    R.barrel(e, x0 + .6, 1.8)
    R.barrel(e, x0 + 1.4, 1.1)
    # Pine shells and a sheet over something on a trestle, where bodies wait for Dr. Wren.
    e.box('mat_wood', (x0 + .2, 3.2, 0), (x0 + 1.0, 5.3, .5), .7, 'xXyYZ', collide=True)
    e.box('mat_wood', (x0 + .25, 3.25, .5), (x0 + .95, 5.25, .9), .7, 'xXyYZ', collide=True)
    # The north end: old stone, then a stretch of newer brick where a doorway used to be.
    b0, b1 = cx - 1.5, cx + 1.5
    e.box('mat_brick', (b0, y1 - .04, 0), (b1, y1, 2.1), 1.1, 'y')
    e.box('mat_stone', (b0 - .12, y1 - .1, 0), (b0, y1, 2.25), .6, 'xXyZ')
    e.box('mat_stone', (b1, y1 - .1, 0), (b1 + .12, y1, 2.25), .6, 'xXyZ')
    e.box('mat_stone', (b0 - .12, y1 - .1, 2.1), (b1 + .12, y1, 2.25), .6, 'yz')
    lamp = (cx + .4, 4.5)
    e.cylinder('mat_iron', (cx - .6, 8.8, tall), (cx - .6, 8.8, 2.0), .012, .012, 4, False)
    e.cylinder('mat_glow', (cx - .6, 8.8, 2.0), (cx - .6, 8.8, 1.76), .08, .06, 6, True)
    lights.append((Vector((cx - .6, 8.8, 1.66)), 130, (1, .6, .24)))
    e.cylinder('mat_iron', (*lamp, tall), (*lamp, 2.0), .012, .012, 4, False)
    e.cylinder('mat_glow', (*lamp, 2.0), (*lamp, 1.76), .08, .06, 6, True)
    lights.append((Vector((*lamp, 1.66)), 140, (1, .6, .24)))
    lights.append((Vector((cx - 1, 1.6, 1.9)), 70, (1, .62, .3)))
    lights.append((Vector((cx, 11, 1.6)), 40, (.7, .75, .9)))


def build():
    e = Env(MATERIALS)
    hall(e)
    study(e)
    embalming(e)
    carriage(e)
    attic(e)
    cellar(e)
    return e


def main():
    kit.reset_scene()
    textures = {'mat_paper': E.wallpaper(), 'mat_boards': E.boards(), 'mat_plaster': E.stone(), 'mat_wood': E.wood(), 'mat_stone': E.stone(), 'mat_iron': E.iron(), 'mat_glass': E.glass(), 'mat_rug': E.rug(), 'mat_brick': E.brick(), 'mat_flagstone': E.flagstone(), 'mat_floral': E.floral()}
    textures['mat_cloth'] = textures['mat_rug'] * .35
    materials = []
    for name in MATERIALS:
        if name == 'mat_view':
            image = E.view_image()
        elif name == 'mat_glow':
            image = bpy.data.images['env_glass']
        elif name == 'mat_sign_paper':
            image = bpy.data.images.load(os.path.join(kit.TEXTURES, 'paper_bills.png'))
            image.pack()
        else:
            image = E.save_rgb(f'env_{name[4:]}', textures[name])
        materials.append(E.plain_material(name, image))
    e = build()
    obj = e.finish('env_kovar_house', materials)
    extras = [
        empty('SPAWN_player', (0, 1.5, 0)), empty('INT_to_parlor', (0, -.5, 0)),
        empty('INT_stairs_up', (HW + .9, 8.3, 0)), empty('SPAWN_attic', (ATTIC_X, 1.8, 0)), empty('INT_attic_stairs', (ATTIC_X, .5, 0)), empty('SPAWN_from_attic', (.2, 8.3, 0)),
        empty('SPAWN_cellar', (CELLAR_X, 2.4, 0)), empty('INT_cellar_stairs', (CELLAR_X, 1.2, 0)),
        empty('INT_embalm', (5.0, 3.2, 0)),
        empty('INT_bed', (ATTIC_X + 2.7, 5.9, 0)), empty('INT_attic_desk', (ATTIC_X - 2.6, 3.0, 0)), empty('INT_attic_study', (ATTIC_X - 2.6, 4.3, 0)), empty('INT_wardrobe', (ATTIC_X + 1.7, 1.5, 0)), empty('INT_study_desk', (-6.2, 2.4, 0)),
        empty('INT_garage', (-6.9, HL + 4.2, 0)), empty('SPAWN_vehicle', (0.4, HL + 6.4, 0)), empty('INT_vehicle', (-1.0, HL + 6.4, 0)), empty('INT_swap', (2.0, HL + 6.4, 0)), empty('SPAWN_carriage', (-2.4, HL + 6.4, 0)), empty('INT_garage_out', (-1.0, HL + 11.5, 0)), empty('SPAWN_from_street', (-1.0, HL + 10, 0)),
    ]
    R.bake_and_export(e, obj, 'env_kovar_house', lights, extras, ambient=1.2, size=2048, exposure=2.2)


if __name__ == '__main__':
    main()
