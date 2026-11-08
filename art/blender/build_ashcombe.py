"""Ashcombe College of Medicine: the stone corridor, the anatomy theatre, the bursar's window and Dr. Wren's office."""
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

MATERIALS = ['mat_view', 'mat_paper', 'mat_boards', 'mat_plaster', 'mat_wood', 'mat_stone', 'mat_iron', 'mat_glass', 'mat_glow', 'mat_cloth', 'mat_flagstone']
rng = random.Random(1824)
lights = []
HIGH = 3.8
PIT = (-10.0, 9.0)
PIT_R = 3.2
TIERS = 5


def corridor(e):
    x0, x1, y0, y1 = -1.5, 1.5, 0, 16
    R.slab(e, 'mat_flagstone', x0, x1, y0, y1, 0, tile=2.0)
    R.slab(e, 'mat_plaster', x0, x1, y0, y1, HIGH, up=False)
    panel = dict(lower='mat_wood', upper='mat_plaster', dado=1.2, tile=1.3)
    R.wall(e, (x0, y0), (x1, y0), HIGH, (0, 1, 0), [(.7, 2.3, 0, 2.6)], **panel)
    R.wall(e, (x1, y1), (x0, y1), HIGH, (0, -1, 0), [(.8, 2.2, 1.2, 3.2)], **panel)
    R.wall(e, (x0, y0), (x0, y1), HIGH, (1, 0, 0), [(8.0, 10.0, 0, 2.7)], **panel)
    R.wall(e, (x1, y0), (x1, y1), HIGH, (-1, 0, 0), [(3.2, 4.6, 1.0, 2.1), (11.4, 12.6, 0, 2.4)], **panel)
    # The great doors to the street.
    e.box('mat_wood', (-.8, -.06, 0), (.8, -.01, 2.6), .7, 'Y')
    e.box('mat_iron', (-.03, -.012, 0), (.03, -.008, 2.6), .3, 'Y')
    R.door_frame(e, 0, 0, 1.6, 2.6, True)
    e.collider((x0, -.3, 0), (x1, -.01, HIGH))
    R.door_frame(e, x0, 9, 2.0, 2.7, False)
    R.door_frame(e, x1, 12, 1.2, 2.4, False)
    # Great tall window at the corridor's end: the first clean light in the city.
    e.quad('mat_glass', (x1 - .8, y1, 1.2), (x0 + .8, y1, 1.2), (x0 + .8, y1, 3.2), (x1 - .8, y1, 3.2), [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (0, -1, 0))
    lights.append((Vector((0, y1 - .7, 2.2)), 50, (.72, .85, 1)))
    # The bursar's window, a brass grille and a counter.
    e.box('mat_wood', (x1 - .3, 3.1, .95), (x1, 4.7, 1.03), .7, 'xyYZ', collide=True)
    e.quad('mat_paper', (x1 + .4, 3.2, 1.0), (x1 + .4, 4.6, 1.0), (x1 + .4, 4.6, 2.1), (x1 + .4, 3.2, 2.1), [(0, 0), (1, 0), (1, 1), (0, 1)], (-1, 0, 0))
    for y in (3.2, 3.55, 3.9, 4.25, 4.6):
        e.cylinder('mat_iron', (x1, y, 1.2), (x1, y, 2.1), .012, .012, 4, False)
    e.box('mat_wood', (x1, 3.2, 1.0), (x1 + .4, 3.22, 2.1), .7, 'Y')
    e.box('mat_wood', (x1, 4.58, 1.0), (x1 + .4, 4.6, 2.1), .7, 'y')
    e.box('mat_wood', (x1, 3.2, 2.08), (x1 + .4, 4.6, 2.1), .7, 'z')
    e.box('mat_wood', (x1, 3.2, 1.0), (x1 + .4, 4.6, 1.02), .7, 'Z')
    lights.append((Vector((x1 + .2, 3.9, 1.8)), 6, (1, .66, .3)))
    for y in (3, 7, 12):
        e.cylinder('mat_iron', (0, y, HIGH), (0, y, 3.0), .012, .012, 4, False)
        e.cylinder('mat_glass', (0, y, 3.0), (0, y, 2.8), .12, .08, 6, True)
        lights.append((Vector((0, y, 2.7)), 60, (.81, .89, .95)))
    R.bookcase(e, x0, 4, 1.6, 2.2, rng, along_x=False)
    R.chair(e, 1.1, 8.6, -math.pi / 2)
    R.chair(e, 1.1, 9.4, -math.pi / 2)


def theatre(e):
    """A horseshoe of standing tiers around a small floor, lit from a skylight, as the old ones were."""
    cx, cy = PIT
    outer = PIT_R + TIERS * .7
    height = HIGH + 3
    sides = 16
    gap = .42  # Half the angle left open for the door.
    start, end = gap, math.tau - gap
    def at(r, a, z):
        return (cx + math.cos(a) * r, cy + math.sin(a) * r, z)
    R.slab(e, 'mat_boards', cx - PIT_R - .1, -1.5 + .01, cy - PIT_R, cy + PIT_R, 0)
    for i in range(sides):
        a0 = start + (end - start) * i / sides
        a1 = start + (end - start) * (i + 1) / sides
        for t in range(TIERS):
            r0, r1 = PIT_R + t * .7, PIT_R + (t + 1) * .7
            z = (t + 1) * .46
            e.quad('mat_boards', at(r0, a0, z), at(r1, a0, z), at(r1, a1, z), at(r0, a1, z), [(0, 0), (.4, 0), (.4, .7), (0, .7)], (0, 0, 1))
            e.quad('mat_wood', at(r0, a0, z - .46), at(r0, a1, z - .46), at(r0, a1, z), at(r0, a0, z), [(0, 0), (.7, 0), (.7, .4), (0, .4)], (cx - at(r0, (a0 + a1) / 2, 0)[0], cy - at(r0, (a0 + a1) / 2, 0)[1], 0))
            # Each row's leaning rail.
            for a in (a0, ):
                p = at(r0 + .08, a, z)
                e.cylinder('mat_iron', p, (p[0], p[1], z + .95), .012, .012, 4, False)
            e.cylinder('mat_wood', at(r0 + .08, a0, z + .95), at(r0 + .08, a1, z + .95), .02, .02, 4, False)
        e.quad('mat_paper', at(outer, a0, 0), at(outer, a1, 0), at(outer, a1, height), at(outer, a0, height), [(0, 0), (1, 0), (1, 2), (0, 2)], (cx - at(outer, (a0 + a1) / 2, 0)[0], cy - at(outer, (a0 + a1) / 2, 0)[1], 0))
        e.quad('mat_plaster', at(outer, a0, height), at(outer, a1, height), (cx, cy, height + 1.2), (cx, cy, height + 1.2), [(0, 0), (1, 0), (.5, 1), (.5, 1)], (0, 0, -1))
        mid = (a0 + a1) / 2
        p0 = at(PIT_R, mid - (a1 - a0) * .7, 0)
        p1 = at(PIT_R + .35, mid + (a1 - a0) * .7, 3)
        e.collider((min(p0[0], p1[0]), min(p0[1], p1[1]), 0), (max(p0[0], p1[0]), max(p0[1], p1[1]), 3))
    # The passage from the corridor, between the two arms of the horseshoe.
    px1 = -1.5
    px0 = cx + math.cos(gap) * PIT_R
    R.slab(e, 'mat_boards', px0 - .4, px1, 8.0, 10.0, 0)
    wood = dict(lower='mat_wood', upper='mat_plaster', dado=1.2)
    R.wall(e, (px0 - .4, 8.0), (px1, 8.0), HIGH, (0, 1, 0), **wood)
    R.wall(e, (px1, 10.0), (px0 - .4, 10.0), HIGH, (0, -1, 0), **wood)
    R.slab(e, 'mat_plaster', px0 - .4, px1, 8.0, 10.0, HIGH, up=False)
    # Close the arms' open ends, which face the passage.
    for a in (gap, -gap):
        for t in range(TIERS):
            z = (t + 1) * .46
            r0, r1 = PIT_R + t * .7, PIT_R + (t + 1) * .7
            e.quad('mat_wood', at(r0, a, 0), at(r1, a, 0), at(r1, a, z), at(r0, a, z), [(0, 0), (.7, 0), (.7, .5), (0, .5)], (0, -math.copysign(1, a), 0))
    # The dissecting table, and a bench for the demonstrator's instruments.
    e.box('mat_wood', (cx - 1.05, cy - .42, .8), (cx + 1.05, cy + .42, .88), .8)
    for dx in (-.8, .8):
        e.box('mat_wood', (cx + dx - .1, cy - .3, 0), (cx + dx + .1, cy + .3, .8), .7, 'xXyY')
    e.collider((cx - 1.05, cy - .42, 0), (cx + 1.05, cy + .42, .88))
    # A sheet, and the shape under it.
    e.box('mat_plaster', (cx - .85, cy - .24, .88), (cx + .85, cy + .24, 1.04), .5, 'xXyYZ')
    e.cylinder('mat_iron', (cx - .8, cy + .9, 0), (cx - .8, cy + .9, .78), .02, .02, 4, False)
    e.box('mat_wood', (cx - 1.1, cy + .7, .78), (cx - .5, cy + 1.1, .82), .6)
    e.collider((cx - 1.1, cy + .7, 0), (cx - .5, cy + 1.1, .82))
    # The demonstrator's lectern beside the table, as in the owner's theatre art.
    lx, ly = cx - 1.45, cy - 1.0
    e.box('mat_wood', (lx - .28, ly - .22, 0), (lx + .28, ly + .22, 1.02), .6, 'xXyYZ', collide=True)
    e.box('mat_wood', (lx - .34, ly - .3, 1.02), (lx + .34, ly + .26, 1.08), .6, 'xXyYzZ')
    e.box('mat_paper', (lx - .2, ly - .16, 1.081), (lx + .2, ly + .12, 1.095), .3, 'Z')
    # A ring of oil lamps hung over the table on chains.
    ring_z = 4.3
    for k in range(8):
        a = math.tau * k / 8
        x, y = cx + math.cos(a) * 1.5, cy + math.sin(a) * 1.5
        e.cylinder('mat_iron', (cx + math.cos(a) * 1.5, cy + math.sin(a) * 1.5, ring_z), (cx + math.cos(a + math.tau / 8) * 1.5, cy + math.sin(a + math.tau / 8) * 1.5, ring_z), .025, .025, 4, False)
        e.cylinder('mat_glass', (x, y, ring_z - .32), (x, y, ring_z - .05), .07, .05, 6, True)
        e.cylinder('mat_glow', (x, y, ring_z - .28), (x, y, ring_z - .12), .035, .03, 6, True)
    for k in range(3):
        a = math.tau * k / 3
        e.cylinder('mat_iron', (cx + math.cos(a) * 1.5, cy + math.sin(a) * 1.5, ring_z), (cx, cy, HIGH + 2.9), .01, .01, 3, False)
    lights.append((Vector((cx, cy, ring_z - .4)), 160, (1, .72, .4)))
    lights.append((Vector((cx, cy, 5.5)), 900, (.78, .88, 1)))
    lights.append((Vector((cx, cy, 2.2)), 90, (1, .78, .55)))
    lights.append((Vector((-3.2, 9, 2.6)), 40, (.81, .89, .95)))


def office(e):
    x0, x1, y0, y1 = 1.5, 7.5, 9.2, 15.2
    tall = 3.2
    R.slab(e, 'mat_boards', x0, x1, y0, y1, 0)
    R.slab(e, 'mat_plaster', x0, x1, y0, y1, tall, up=False)
    e.quad('mat_cloth', (x0 + 1.2, y0 + 1.2, .012), (x1 - 1, y0 + 1.2, .012), (x1 - 1, y1 - 1.3, .012), (x0 + 1.2, y1 - 1.3, .012), [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0, 1))
    R.wall(e, (x0, y0), (x1, y0), tall, (0, 1, 0))
    R.wall(e, (x1, y1), (x0, y1), tall, (0, -1, 0), [(2.2, 3.8, .9, 2.6)])
    R.wall(e, (x1, y0), (x1, y1), tall, (-1, 0, 0))
    R.wall(e, (x0, y0), (x0, y1), tall, (1, 0, 0), [(2.2, 3.4, 0, 2.4)])
    e.quad('mat_glass', (x1 - 2.2, y1, .9), (x1 - 3.8, y1, .9), (x1 - 3.8, y1, 2.6), (x1 - 2.2, y1, 2.6), [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (0, -1, 0))
    lights.append((Vector((x1 - 3, y1 - .7, 1.9)), 44, (.72, .85, 1)))
    lights.append((Vector((3.8, 12, 2.5)), 60, (1, .72, .42)))
    R.bookcase(e, x1, 11.0, 3.0, 2.7, rng, along_x=False, deep=-.26)
    R.bookcase(e, 3.6, y0, 2.6, 2.7, rng)
    # Wren's desk, squared to the door.
    dx, dy = 5.1, 12.2
    R.table(e, dx, dy, .4, .85)
    e.box('mat_wood', (dx - .4, dy - .85, .72), (dx + .4, dy + .85, .76), .8)
    R.chair(e, dx + .75, dy, math.pi / 2)
    R.chair(e, dx - .9, dy + .3, -math.pi / 2)
    e.box('mat_cloth', (dx - .22, dy - .2, .76), (dx + .08, dy + .18, .82), .3, 'xXyYZ')
    R.oil_lamp(e, dx, dy + .6, .76, lights, 26)
    # An articulated skeleton on its stand, and a glass dome with a gold beetle under it.
    sx, sy = x1 - .7, y1 - .7
    e.cylinder('mat_iron', (sx, sy, 0), (sx, sy, 1.75), .012, .012, 4, False)
    e.cylinder('mat_plaster', (sx, sy, 1.56), (sx, sy, 1.74), .09, .075, 6, True, .4)
    e.cylinder('mat_plaster', (sx, sy, 1.0), (sx, sy, 1.48), .13, .1, 6, False, .4)
    for side in (-1, 1):
        e.cylinder('mat_plaster', (sx + side * .16, sy, 1.42), (sx + side * .2, sy, .86), .02, .016, 4, False, .4)
        e.cylinder('mat_plaster', (sx + side * .09, sy, .94), (sx + side * .1, sy, .06), .024, .018, 4, False, .4)
    e.collider((sx - .22, sy - .22, 0), (sx + .22, sy + .22, 1.8))
    gx, gy = 2.0, 14.7
    e.box('mat_wood', (gx - .3, gy - .3, 0), (gx + .3, gy + .3, .9), .6, 'xXyYZ', collide=True)
    e.cylinder('mat_glass', (gx, gy, .9), (gx, gy, 1.18), .16, .12, 8, True, .4)
    e.tint = (1.0, .78, .3)
    e.cylinder('mat_iron', (gx - .05, gy, .92), (gx + .05, gy, .92), .03, .03, 6, True, .2)
    e.tint = (1, 1, 1)


def main():
    kit.reset_scene()
    textures = {'mat_paper': E.wallpaper(), 'mat_boards': E.boards(), 'mat_plaster': E.stone(), 'mat_wood': E.wood(), 'mat_stone': E.stone(), 'mat_iron': E.iron(), 'mat_glass': E.glass(), 'mat_flagstone': E.flagstone()}
    textures['mat_cloth'] = E.rug() * .35
    materials = []
    for name in MATERIALS:
        image = E.view_image() if name == 'mat_view' else bpy.data.images['env_glass'] if name == 'mat_glow' else E.save_rgb(f'env_{name[4:]}', textures[name])
        materials.append(E.plain_material(name, image))
    e = Env(MATERIALS)
    corridor(e)
    theatre(e)
    office(e)
    obj = e.finish('env_ashcombe', materials)
    cx, cy = PIT
    extras = [
        empty('SPAWN_player', (0, 1.0, 0)), empty('INT_exit', (0, .2, 0)),
        empty('INT_bursar', (.9, 3.9, 0)), empty('INT_lecture', (cx + 1.6, cy, 0)),
        empty('INT_wren', (3.9, 12.2, 0)), empty('SPAWN_wren', (5.85, 12.2, 0)),
        empty('SPAWN_theatre_wren', (cx - .4, cy - .9, 0)),
    ]
    R.bake_and_export(e, obj, 'env_ashcombe', lights, extras)


if __name__ == '__main__':
    main()
