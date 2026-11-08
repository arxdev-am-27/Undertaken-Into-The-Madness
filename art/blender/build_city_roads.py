"""The roads of New Providence, for driving: a ring around the Old Quarter and a loop up College Hill, with two ways to reach the college."""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env as E
import build_old_quarter as Q
import kit
import rooms as R
from env import Env, empty

MATERIALS = ['mat_brick', 'mat_clapboard', 'mat_slate', 'mat_cobble', 'mat_flagstone', 'mat_stone', 'mat_wood', 'mat_iron', 'mat_glass', 'mat_glow', 'mat_earth', 'mat_sign_kovar', 'mat_sign_doors', 'mat_sign_ghost']
rng = random.Random(1898)
lights = []
HALF = 4.5
RX, RY = 70, 50      # The Old Quarter ring.
CX, CY = 130, 26     # The College Hill loop.
WARM = (1, .62, .24)
COLD = (.78, .88, 1)
ROADS = [
    (-RX - HALF, -RY - HALF, RX + HALF, -RY + HALF), (-RX - HALF, RY - HALF, RX + HALF, RY + HALF),
    (-RX - HALF, -RY + HALF, -RX + HALF, RY - HALF), (RX - HALF, -RY + HALF, RX + HALF, RY - HALF),
    (RX + HALF, CY - HALF, CX + HALF, CY + HALF), (RX + HALF, -CY - HALF, CX + HALF, -CY + HALF),
    (CX - HALF, -CY + HALF, CX + HALF, CY - HALF),
]


def ground(e):
    for x0, y0, x1, y1 in ROADS:
        e.quad('mat_cobble', (x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), [(x0 / 2.4, y0 / 2.4), (x1 / 2.4, y0 / 2.4), (x1 / 2.4, y1 / 2.4), (x0 / 2.4, y1 / 2.4)], (0, 0, 1))
    # Yards and waste ground behind everything, a little below the road edge.
    for x0, y0, x1, y1 in ((-110, -90, 170, -RY - HALF), (-110, RY + HALF, 170, 90), (-110, -RY - HALF, -RX - HALF, RY + HALF), (-RX + HALF, -RY + HALF, RX - HALF, RY - HALF),
                           (RX + HALF, CY + HALF, 170, RY + HALF), (RX + HALF, -RY - HALF, 170, -CY - HALF), (RX + HALF, -CY + HALF, CX - HALF, CY - HALF), (CX + HALF, -CY - HALF, 170, CY + HALF)):
        e.quad('mat_earth', (x0, y0, -.02), (x1, y0, -.02), (x1, y1, -.02), (x0, y1, -.02), [(x0 / 3, y0 / 3), (x1 / 3, y0 / 3), (x1 / 3, y1 / 3), (x0 / 3, y1 / 3)], (0, 0, 1))
    e.collider((-112, -92, -1), (172, 92, -.02))
    e.collider((-112, -92, -1), (172, 92, 0))


def building(e, a, b, facing, depth, tall, material, lit):
    """One street front from a to b on the plan. `facing` points at the road."""
    a, b = Vector((*a, 0)), Vector((*b, 0))
    facing = Vector((*facing, 0))
    along = (b - a).normalized()
    width = (b - a).length
    back = -facing * depth
    corners = [a, b, b + back, a + back]
    tile = 1.2
    for p, q, n in ((a, b, facing), (b, b + back, along), (b + back, a + back, -facing), (a + back, a, -along)):
        length = (q - p).length
        e.quad(material, (p.x, p.y, 0), (q.x, q.y, 0), (q.x, q.y, tall), (p.x, p.y, tall), [(0, 0), (length / tile, 0), (length / tile, tall / tile), (0, tall / tile)], tuple(n))
    # A plain gabled roof running along the street.
    rise = depth * .38
    ridge_a, ridge_b = a + back / 2, b + back / 2
    slope = math.hypot(depth / 2, rise)
    for p, q, n in ((a, b, facing), (b + back, a + back, -facing)):
        e.quad('mat_slate', (p.x, p.y, tall), (q.x, q.y, tall), ((ridge_b if q is b else ridge_a).x, (ridge_b if q is b else ridge_a).y, tall + rise), ((ridge_a if p is a else ridge_b).x, (ridge_a if p is a else ridge_b).y, tall + rise), [(0, 0), (width / 1.7, 0), (width / 1.7, slope / 1.7), (0, slope / 1.7)], (n.x * .6, n.y * .6, 1))
    for p, q, ridge, n in ((a, a + back, ridge_a, -along), (b, b + back, ridge_b, along)):
        e.quad(material, (p.x, p.y, tall), (q.x, q.y, tall), (ridge.x, ridge.y, tall + rise), (ridge.x, ridge.y, tall + rise), [(0, 0), (depth / tile, 0), (depth / 2 / tile, rise / tile), (depth / 2 / tile, rise / tile)], tuple(n))
    # Windows, two or three to a floor. Hardly any lit: it's a poor quarter.
    columns = max(2, int(width / 2.6))
    floors = max(1, int(tall / 3))
    for f in range(floors):
        for c in range(columns):
            s = (c + .5) / columns * width
            z0, z1 = 1.2 + f * 3, 2.6 + f * 3
            w = .55
            cell = 2 if rng.random() < lit else 1
            u0, u1 = cell / 4, (cell + 1) / 4
            p0 = a + along * (s - w) + facing * .02
            p1 = a + along * (s + w) + facing * .02
            e.quad('mat_glass', (p0.x, p0.y, z0), (p1.x, p1.y, z0), (p1.x, p1.y, z1), (p0.x, p0.y, z1), [(u0, 0), (u1, 0), (u1, 1), (u0, 1)], tuple(facing))
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    e.collider((min(xs), min(ys), 0), (max(xs), max(ys), tall))


def row(e, a, b, facing, gap=None, material=None, lit=.14, tall=(6, 10)):
    """Buildings along a line. `gap` is an (s0, s1) stretch left open."""
    a, b = Vector(a), Vector(b)
    length = (b - a).length
    along = (b - a).normalized()
    s = 0.0
    while s < length - 4:
        w = min(rng.uniform(8, 13), length - s)
        if gap and s + w > gap[0] and s < gap[1]:
            s = gap[1]
            continue
        p, q = a + along * s, a + along * (s + w - .1)
        kind = material or rng.choice(('mat_brick', 'mat_brick', 'mat_clapboard'))
        building(e, tuple(p), tuple(q), facing, rng.uniform(8, 11), rng.uniform(*tall), kind, lit)
        s += w


def lamp(e, x, y, colour, energy=340):
    e.cylinder('mat_iron', (x, y, 0), (x, y, 3.2), .05, .035, 5, False, .5)
    e.cylinder('mat_iron', (x, y, 3.2), (x, y, 3.3), .12, .16, 6, False, .3)
    e.cylinder('mat_glass', (x, y, 3.3), (x, y, 3.65), .15, .17, 4, False, .4)
    e.quad('mat_glow', (x - .1, y - .13, 3.32), (x + .1, y - .13, 3.32), (x + .1, y - .13, 3.62), (x - .1, y - .13, 3.62), [(.56, .2), (.69, .2), (.69, .8), (.56, .8)], (0, -1, 0))
    e.quad('mat_glow', (x - .1, y + .13, 3.32), (x + .1, y + .13, 3.32), (x + .1, y + .13, 3.62), (x - .1, y + .13, 3.62), [(.56, .2), (.69, .2), (.69, .8), (.56, .8)], (0, 1, 0))
    e.cylinder('mat_iron', (x, y, 3.65), (x, y, 3.85), .2, .03, 4, False, .4)
    lights.append((Vector((x, y, 3.4)), energy, colour))
    e.lamps.append((x, y, 3.5))
    e.collider((x - .12, y - .12, 0), (x + .12, y + .12, 3.4))


def churchyard(e):
    """The north side of the ring is St. Ambrose's fence, with the spire over it."""
    y = RY + HALF + .4
    x0, x1 = -32, 32
    for i in range(int(x1 - x0) * 2):
        x = x0 + i * .5
        if abs(x) < 2:
            continue
        e.cylinder('mat_iron', (x, y, 0), (x, y, 2.1), .02, .02, 4, False, .4)
    for z in (.3, 1.9):
        e.cylinder('mat_iron', (x0, y, z), (-2, y, z), .02, .02, 4, False, .4)
        e.cylinder('mat_iron', (2, y, z), (x1, y, z), .02, .02, 4, False, .4)
    e.box('mat_stone', (-2.5, y - .3, 0), (-1.9, y + .3, 2.9), .9, 'xXyYZ')
    e.box('mat_stone', (1.9, y - .3, 0), (2.5, y + .3, 2.9), .9, 'xXyYZ')
    e.collider((x0, y - .2, 0), (x1, y + .2, 2.2))
    # Stones glimpsed in the fog past the fence, and the church.
    for i in range(26):
        x, yy = rng.uniform(-30, 30), rng.uniform(y + 2, y + 24)
        e.box('mat_stone', (x - .35, yy - .08, 0), (x + .35, yy + .08, rng.uniform(.7, 1.2)), .9, 'xXyYZ')
    cx, cy = 14, y + 36
    e.box('mat_stone', (cx - 3, cy - 3, 0), (cx + 3, cy + 3, 16), 1.5, 'xXyY')
    for a, b in (((cx - 3, cy - 3), (cx + 3, cy - 3)), ((cx + 3, cy - 3), (cx + 3, cy + 3)), ((cx + 3, cy + 3), (cx - 3, cy + 3)), ((cx - 3, cy + 3), (cx - 3, cy - 3))):
        e.quad('mat_slate', (*a, 16), (*b, 16), (cx, cy, 30), (cx, cy, 30), [(0, 0), (1, 0), (.5, 2), (.5, 2)], (a[0] + b[0] - 2 * cx, a[1] + b[1] - 2 * cy, .4))


def college(e):
    """Ashcombe's front, in the only clean stone in the city, and electric light."""
    x = CX + HALF + 2
    e.box('mat_stone', (x, -24, 0), (x + 16, 24, 14), 1.4, 'xyYZ', collide=True)
    for f in range(3):
        for i in range(10):
            y = -21 + i * 4.6
            z0, z1 = 1.6 + f * 4.2, 4.6 + f * 4.2
            e.quad('mat_glass', (x - .02, y, z0), (x - .02, y + 2.2, z0), (x - .02, y + 2.2, z1), (x - .02, y, z1), [(.5, 0), (.75, 0), (.75, 1), (.5, 1)] if rng.random() < .25 else [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (-1, 0, 0))
    e.box('mat_stone', (x - 2.4, -5, 0), (x, -3.4, 9), 1.2, 'xXyYZ', collide=True)
    e.box('mat_stone', (x - 2.4, 3.4, 0), (x, 5, 9), 1.2, 'xXyYZ', collide=True)
    e.box('mat_stone', (x - 2.8, -6, 9), (x, 6, 10.6), 1.2, 'xyYzZ')
    e.box('mat_wood', (x - .05, -2, 0), (x, 2, 4.4), .8, 'x')


def barrier(side):
    """A constable's trestle across one road, separate so the game can place it or not."""
    e = Env(MATERIALS)
    y = CY if side == 'n' else -CY
    x = 100
    e.tint = (.6, .5, .4)
    for dy in (-HALF + .4, HALF - .4):
        for dx in (-.5, .5):
            e.cylinder('mat_wood', (x + dx, y + dy, 0), (x, y + dy, 1.05), .05, .05, 4, False, .6)
    e.tint = (.8, .76, .68)
    e.box('mat_wood', (x - .07, y - HALF + .2, 1.0), (x + .07, y + HALF - .2, 1.2), .6, 'xXyYzZ')
    e.tint = (1, 1, 1)
    return e


def main():
    kit.reset_scene()
    tex = {'mat_brick': E.brick(), 'mat_clapboard': E.clapboard(), 'mat_slate': E.slate(), 'mat_cobble': E.cobble(), 'mat_flagstone': E.flagstone(), 'mat_stone': E.stone(), 'mat_wood': E.wood(), 'mat_iron': E.iron(), 'mat_glass': E.glass(), 'mat_earth': E.earth()}
    materials = []
    for name in MATERIALS:
        if name.startswith('mat_sign'):
            image = bpy.data.images.load(os.path.join(kit.TEXTURES, f'{name[4:]}.png'))
            image.pack()
        else:
            image = bpy.data.images['env_glass'] if name == 'mat_glow' else E.save_rgb(f'env_{name[4:]}', tex[name])
        materials.append(E.plain_material(name, image))

    e = Env(MATERIALS)
    ground(e)
    off = HALF + 1.4
    # Old Quarter ring: both sides of every road, with gaps at the stops and the corners.
    row(e, (-RX + off, RY - off), (RX - off, RY - off), (0, 1))
    row(e, (-RX + off, -RY + off), (RX - off, -RY + off), (0, -1))
    # A gap on the inner side of the west road for Kovar & Sons and its garage.
    row(e, (-RX + off, -RY + off + 12), (-RX + off, RY - off - 12), (-1, 0), gap=(RY - off - 12 - 15, RY - off - 12 + 15))
    row(e, (RX - off, -RY + off + 12), (RX - off, RY - off - 12), (1, 0))
    row(e, (-RX - off - 2, RY + off), (-34, RY + off), (0, -1))
    row(e, (34, RY + off), (RX + off, RY + off), (0, -1))
    row(e, (-RX - off, -RY - off), (RX + off, -RY - off), (0, 1))
    row(e, (-RX - off, -RY - off), (-RX - off, RY + off), (1, 0))
    row(e, (RX + off, RY + off), (RX + off, CY + off), (-1, 0), lit=.1)
    row(e, (RX + off, -CY - off), (RX + off, -RY - off), (-1, 0), lit=.1)
    # College Hill: fewer houses, better kept, more lit.
    row(e, (RX + off, CY + off), (CX + off, CY + off), (0, -1), material='mat_brick', lit=.4, tall=(8, 12))
    row(e, (RX + off, -CY - off), (CX + off, -CY - off), (0, 1), material='mat_brick', lit=.4, tall=(8, 12))
    row(e, (RX + off, CY - off), (CX - off, CY - off), (0, 1), material='mat_brick', lit=.4, tall=(8, 12))
    row(e, (RX + off, -CY + off), (CX - off, -CY + off), (0, -1), material='mat_brick', lit=.4, tall=(8, 12))
    row(e, (CX - off, -CY + off), (CX - off, CY - off), (1, 0), material='mat_brick', lit=.4, tall=(8, 12))
    churchyard(e)
    college(e)

    # The same frontage the player walks past, so the hearse pulls up outside the shop.
    Q.kovar_and_sons(e, x=-RX + off)
    lights.extend((location, energy * 7, colour) for location, energy, colour in Q.lights)

    for i in range(7):
        s = -60 + i * 20
        lamp(e, s, RY - HALF - .6, WARM)
        lamp(e, s + 10, -RY + HALF + .6, WARM)
    for i in range(4):
        s = -30 + i * 20
        lamp(e, -RX + HALF + .6, s, WARM)
        lamp(e, RX - HALF - .6, s + 8, WARM)
    for s in (82, 104, 122):
        lamp(e, s, CY - HALF - .6, COLD, 420)
        lamp(e, s, -CY + HALF + .6, COLD, 420)
    for s in (-14, 2, 16):
        lamp(e, CX + HALF + .8, s, COLD, 420)

    obj = e.finish('env_city_roads', materials)
    gates = [barrier(side).finish(f'barrier_{side}', materials) for side in 'ns']
    extras = [
        *gates,
        empty('SPAWN_docks', (-30, -RY, 0)), empty('SPAWN_home', (-RX + 2, -7.75, 0)), empty('SPAWN_ambrose', (0, RY, 0)), empty('SPAWN_college', (CX, 0, 0)),
        empty('INT_barrier_n', (100, CY, 0)), empty('INT_barrier_s', (100, -CY, 0)),
        *E.lamp_empties(e),
    ]
    R.bake_and_export(e, obj, 'env_city_roads', lights, extras, ambient=7, size=2048, exposure=1.5)


if __name__ == '__main__':
    main()
