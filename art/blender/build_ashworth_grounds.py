"""Ashworth Grounds, from the owner's ashworth_exterior.jpg: the asylum road out of Blackwater Hill, a long iron fence with its
gate, and behind it the Kirkbride asylum in red brick on a stone base, a central block with a cupola and wings stepping
back either side, a water tower, outbuildings, dead trees, rough grass and a potter's field. The gate stays shut until
Anselm has business inside."""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_old_quarter as Q
import district as D
import kit
from build_old_quarter import chimney, lights
from district import empty
from env import Env

MATERIALS = ['mat_brick', 'mat_clapboard', 'mat_slate', 'mat_cobble', 'mat_flagstone', 'mat_stone', 'mat_wood', 'mat_iron', 'mat_glass', 'mat_glow', 'mat_grass', 'mat_hedge', 'mat_leaves', 'mat_bark']
rng = random.Random(1843)

ROAD = 3.0
SOUTH, NORTH = -84.0, 70.0
FENCE_Y = -6.0
GATE = 4.0           # Half the gate's width.
EDGE_SOUTH = -62.0
BRICK = (.80, .52, .44)
STONE = (.66, .64, .6)


def gaslight(location, energy=60):
    lights.append((location, energy, (1.0, .62, .24)))


def ground(e):
    """Rough grass everywhere, a gravel road up to the gate and on to the doors, and worn paths."""
    e.tint = (.62, .6, .46)
    e.quad('mat_grass', (-160, SOUTH - 10, 0), (160, SOUTH - 10, 0), (160, NORTH + 40, 0), (-160, NORTH + 40, 0), [(-80, -45), (80, -45), (80, 55), (-80, 55)], (0, 0, 1))
    e.tint = (.74, .7, .64)
    e.quad('mat_flagstone', (-ROAD, SOUTH, .02), (ROAD, SOUTH, .02), (ROAD, 18, .02), (-ROAD, 18, .02), [(-1, SOUTH / 2), (1, SOUTH / 2), (1, 9), (-1, 9)], (0, 0, 1))
    e.tint = (.66, .6, .5)
    for a, b in (((-ROAD, 0), (-26, 12)), ((ROAD, 2), (30, 16)), ((-10, 18), (-40, 30))):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        d = Vector((b[0] - a[0], b[1] - a[1], 0))
        n = Vector((-d.y, d.x, 0)).normalized() * .7
        e.quad('mat_flagstone', (a[0] - n.x, a[1] - n.y, .015), (a[0] + n.x, a[1] + n.y, .015), (b[0] + n.x, b[1] + n.y, .015), (b[0] - n.x, b[1] - n.y, .015), [(0, 0), (1, 0), (1, d.length / 2), (0, d.length / 2)], (0, 0, 1))
    e.tint = (1, 1, 1)
    e.collider((-170, SOUTH - 20, -1), (170, NORTH + 50, 0))


def fence(e):
    """Iron railings on a low stone kerb, round the grounds, broken by the gate on the road."""
    e.tint = (.14, .14, .14)

    def run(a, b):
        d = Vector((b[0] - a[0], b[1] - a[1], 0))
        n = int(d.length / .22)
        for i in range(n + 1):
            p = Vector((a[0], a[1], 0)) + d * (i / n)
            e.cylinder('mat_iron', (p.x, p.y, .3), (p.x, p.y, 2.5 + (.12 if i % 2 else 0)), .014, .006, 3, False)
        for z in (.55, 2.25):
            e.cylinder('mat_iron', (a[0], a[1], z), (b[0], b[1], z), .018, .018, 4, False)
        e.tint = STONE
        lo = (min(a[0], b[0]) - .2, min(a[1], b[1]) - .2, 0)
        hi = (max(a[0], b[0]) + .2, max(a[1], b[1]) + .2, .3)
        e.box('mat_stone', lo, hi, 1.0, 'xXyYZ')
        e.collider(lo, (hi[0], hi[1], 2.6))
        e.tint = (.14, .14, .14)
        for i in range(0, n + 1, 14):
            p = Vector((a[0], a[1], 0)) + d * (i / n)
            e.box('mat_iron', (p.x - .08, p.y - .08, .3), (p.x + .08, p.y + .08, 2.7), .4, 'xXyYZ')
    run((-70, FENCE_Y), (-GATE - .4, FENCE_Y))
    run((GATE + .4, FENCE_Y), (70, FENCE_Y))
    run((-70, FENCE_Y), (-70, 64))
    run((70, FENCE_Y), (70, 64))
    run((-70, 64), (70, 64))
    # The gate: two stone piers with lamps, and two tall leaves of iron, shut and chained.
    e.tint = STONE
    for x in (-GATE - .4, GATE + .4):
        e.box('mat_stone', (x - .5, FENCE_Y - .5, 0), (x + .5, FENCE_Y + .5, 3.4), 1.0, 'xXyYZ', collide=True)
        e.box('mat_stone', (x - .62, FENCE_Y - .62, 3.4), (x + .62, FENCE_Y + .62, 3.62), 1.0, 'xXyYzZ')
        e.cylinder('mat_glass', (x, FENCE_Y, 3.62), (x, FENCE_Y, 4.05), .14, .18, 6, True, .4)
        gaslight(Vector((x, FENCE_Y - .4, 3.8)), 45)
        e.lamps.append((x, FENCE_Y, 3.85))
    e.tint = (.12, .12, .12)
    for i in range(int(2 * GATE / .16)):
        x = -GATE + .08 + i * .16
        arch = 3.0 + .5 * math.cos((x / GATE) * math.pi / 2)
        e.cylinder('mat_iron', (x, FENCE_Y, .1), (x, FENCE_Y, arch), .013, .007, 3, False)
    for z in (.4, 1.6, 2.8):
        e.cylinder('mat_iron', (-GATE, FENCE_Y, z), (GATE, FENCE_Y, z), .02, .02, 4, False)
    for k in range(16):
        a, b = -GATE + 2 * GATE * k / 16, -GATE + 2 * GATE * (k + 1) / 16
        za, zb = 3.0 + .5 * math.cos((a / GATE) * math.pi / 2), 3.0 + .5 * math.cos((b / GATE) * math.pi / 2)
        e.cylinder('mat_iron', (a, FENCE_Y, za), (b, FENCE_Y, zb), .025, .025, 4, False)
    e.collider((-GATE, FENCE_Y - .15, 0), (GATE, FENCE_Y + .15, 3.4))
    e.tint = (1, 1, 1)


def asylum_wing(e, x0, x1, y_front, floors, depth=13.0, door=False, cupola=False):
    """A wing of the asylum facing south across the grounds."""
    local = random.Random(int(x0 * 13 + y_front))
    storey, base = 3.6, 1.2
    top = base + floors * storey
    width = x1 - x0
    # Build the front as a facade along x by hand: s along x, z up, d north into the building.
    p = lambda s, z, d=0.0: (x0 + s, y_front + d, z)
    out = (0, -1, 0)
    bays = max(3, int(width / 2.6))
    bay = width / bays
    door_bay = bays // 2 if door else -1
    e.tint = STONE
    e.quad('mat_stone', p(0, 0), p(width, 0), p(width, base), p(0, base), [(0, 0), (width / 1.4, 0), (width / 1.4, base / 1.4), (0, base / 1.4)], out)
    e.tint = BRICK
    opens = []
    for fl in range(floors):
        zb = base + fl * storey
        for i in range(bays):
            c = bay * (i + .5)
            if fl == 0 and i == door_bay:
                opens.append((c - 1.0, c + 1.0, base, base + 3.2))
                continue
            opens.append((c - .45, c + .45, zb + .8, zb + 3.0))
    xs = sorted({0.0, width, *[o[0] for o in opens], *[o[1] for o in opens]})
    zs = sorted({base, top, *[v for o in opens for v in (o[2], o[3])]})
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            a, b, c, d = xs[i], xs[i + 1], zs[j], zs[j + 1]
            if any(o[0] <= a and b <= o[1] and o[2] <= c and d <= o[3] for o in opens):
                continue
            e.quad('mat_brick', p(a, c), p(b, c), p(b, d), p(a, d), [(a / 1.2, c / 1.2), (b / 1.2, c / 1.2), (b / 1.2, d / 1.2), (a / 1.2, d / 1.2)], out)
    for o in opens:
        s0, s1, z0, z1 = o
        lit = local.random() < .1
        e.tint = (1, 1, 1)
        u = .5 if lit else .25
        e.quad('mat_glass', p(s0, z0, .22), p(s1, z0, .22), p(s1, z1, .22), p(s0, z1, .22), [(u, 0), (u + .24, 0), (u + .24, 1), (u, 1)], out)
        e.tint = BRICK
        e.quad('mat_brick', p(s0, z0), p(s0, z1), p(s0, z1, .22), p(s0, z0, .22), [(0, 0), (1, 0), (1, .2), (0, .2)], (1, 0, 0))
        e.quad('mat_brick', p(s1, z1), p(s1, z0), p(s1, z0, .22), p(s1, z1, .22), [(0, 0), (1, 0), (1, .2), (0, .2)], (-1, 0, 0))
        e.quad('mat_brick', p(s0, z1), p(s1, z1), p(s1, z1, .22), p(s0, z1, .22), [(0, 0), (1, 0), (1, .2), (0, .2)], (0, 0, -1))
        e.tint = STONE
        e.box('mat_stone', (x0 + s0 - .1, y_front - .08, z0 - .1), (x0 + s1 + .1, y_front + .02, z0), .8, 'yYxXZ')
        e.box('mat_stone', (x0 + s0 - .14, y_front - .1, z1), (x0 + s1 + .14, y_front + .02, z1 + .26), .8, 'yYxXZz')
        # Bars on every window: this is an asylum.
        e.tint = (.14, .14, .14)
        if z1 - z0 < 3:
            for k in range(1, 4):
                bx = x0 + s0 + (s1 - s0) * k / 4
                e.cylinder('mat_iron', (bx, y_front + .05, z0), (bx, y_front + .05, z1), .011, .011, 3, False)
        e.tint = BRICK
    e.tint = STONE
    for fl in range(1, floors):
        z = base + fl * storey
        e.box('mat_stone', (x0 - .05, y_front - .1, z - .06), (x1 + .05, y_front, z + .12), 1.2, 'yxXZz')
    e.box('mat_stone', (x0 - .15, y_front - .35, top - .1), (x1 + .15, y_front + .02, top + .2), 1.2, 'yxXZz')
    e.tint = BRICK
    e.box('mat_brick', (x0, y_front, 0), (x1, y_front + depth, top), 1.2, 'xXY')
    e.tint = (1, 1, 1)
    # A hipped slate roof along the wing.
    rise = depth * .45
    over = .4
    e.tint = (.55, .55, .58)
    ridge0, ridge1 = (x0 + depth / 2, y_front + depth / 2, top + rise), (x1 - depth / 2, y_front + depth / 2, top + rise)
    e.quad('mat_slate', (x0 - over, y_front - over, top), (x1 + over, y_front - over, top), ridge1, ridge0, [(0, 0), (width / 1.7, 0), (width / 1.7, 4), (0, 4)], (0, -1, 1))
    e.quad('mat_slate', (x1 + over, y_front + depth + over, top), (x0 - over, y_front + depth + over, top), ridge0, ridge1, [(0, 0), (width / 1.7, 0), (width / 1.7, 4), (0, 4)], (0, 1, 1))
    e.quad('mat_slate', (x0 - over, y_front + depth + over, top), (x0 - over, y_front - over, top), ridge0, ridge0, [(0, 0), (4, 0), (2, 3), (2, 3)], (-1, 0, 1))
    e.quad('mat_slate', (x1 + over, y_front - over, top), (x1 + over, y_front + depth + over, top), ridge1, ridge1, [(0, 0), (4, 0), (2, 3), (2, 3)], (1, 0, 1))
    e.tint = (1, 1, 1)
    for k in range(max(1, int(width / 12))):
        chimney(e, x0 + width * (k + .5) / max(1, int(width / 12)), y_front + depth / 2 + 1, top + rise - .6, 2.6)
    if cupola:
        cx = (x0 + x1) / 2
        cy = y_front + depth / 2
        e.tint = (.9, .88, .84)
        e.cylinder('mat_wood', (cx, cy, top + rise - .4), (cx, cy, top + rise + 2.6), 1.4, 1.3, 8, False, .8)
        e.tint = (1, 1, 1)
        for k in range(8):
            a = k * math.tau / 8
            n = Vector((math.cos(a), math.sin(a), 0))
            t = Vector((-n.y, n.x, 0)) * .3
            at = Vector((cx, cy, top + rise + .7)) + n * 1.36
            e.quad('mat_glass', at - t, at + t, at + t + Vector((0, 0, 1.3)), at - t + Vector((0, 0, 1.3)), [(.25, 0), (.5, 0), (.5, 1), (.25, 1)], tuple(n))
        e.tint = (.5, .52, .55)
        e.cylinder('mat_slate', (cx, cy, top + rise + 2.6), (cx, cy, top + rise + 5.2), 1.7, .05, 8, False, .8)
        e.tint = (.2, .2, .2)
        e.cylinder('mat_iron', (cx, cy, top + rise + 5.2), (cx, cy, top + rise + 6.6), .04, .01, 4, False)
        e.tint = (1, 1, 1)
    if door:
        c = x0 + width / 2
        e.tint = (.22, .16, .12)
        e.box('mat_wood', (c - 1.0, y_front + .3, base), (c + 1.0, y_front + .35, base + 3.2), .6, 'y')
        e.tint = STONE
        for k in range(5):
            e.box('mat_stone', (c - 2.2, y_front - 1.5 + k * .3, 0), (c + 2.2, y_front, base * (k + 1) / 5), .8, 'xXyYZ')
        e.tint = (1, 1, 1)
        gaslight(Vector((c, y_front - 1.0, base + 3.4)), 40)
        e.lamps.append((c, y_front - .6, base + 3.4))
    e.collider((x0, y_front, 0), (x1, y_front + depth, top))


def water_tower(e, x, y):
    e.tint = (.3, .28, .26)
    for dx, dy in ((-2, -2), (2, -2), (2, 2), (-2, 2)):
        e.cylinder('mat_iron', (x + dx * 1.3, y + dy * 1.3, 0), (x + dx * .7, y + dy * .7, 14), .1, .08, 5, False)
    e.tint = (.42, .36, .3)
    e.cylinder('mat_wood', (x, y, 14), (x, y, 19), 2.6, 2.6, 12, False, 1.0)
    e.tint = (.38, .36, .36)
    e.cylinder('mat_slate', (x, y, 19), (x, y, 21.5), 2.9, .05, 12, False, 1.0)
    e.tint = (1, 1, 1)
    e.collider((x - 2.8, y - 2.8, 0), (x + 2.8, y + 2.8, 14))


def dead_tree(e, x, y, tall, seed):
    """Bare branches: forks and forks again, no leaves."""
    local = random.Random(seed)
    e.tint = (.36, .32, .28)

    def limb(a, direction, length, radius, depth):
        b = a + direction * length
        e.cylinder('mat_bark', tuple(a), tuple(b), radius, radius * .7, 5, False, .6)
        if depth == 0 or radius < .03:
            return
        for _ in range(2 if depth > 1 else 3):
            turn = Vector((local.uniform(-.8, .8), local.uniform(-.8, .8), local.uniform(.2, .9))).normalized()
            limb(b, (direction * .5 + turn).normalized(), length * local.uniform(.55, .75), radius * .65, depth - 1)
    limb(Vector((x, y, 0)), Vector((0, 0, 1)), tall * .4, .28, 4)
    e.collider((x - .3, y - .3, 0), (x + .3, y + .3, 3))
    e.tint = (1, 1, 1)


def potters_field(e, x0, y0, cols, rows):
    """Unmarked dead, numbered: rows of plain wooden crosses and stakes in the rough grass."""
    e.tint = (.44, .38, .32)
    for r in range(rows):
        for c in range(cols):
            x, y = x0 + c * 1.8 + rng.uniform(-.2, .2), y0 + r * 2.4 + rng.uniform(-.2, .2)
            lean = rng.uniform(-.12, .12)
            if rng.random() < .6:
                e.box('mat_wood', (x - .05, y - .05, 0), (x + .05 + lean * .3, y + .05, 1.0), .5, 'xXyYZ')
                e.box('mat_wood', (x - .3, y - .04, .6), (x + .3, y + .04, .7), .5, 'xXyYzZ')
            else:
                e.box('mat_wood', (x - .06, y - .03, 0), (x + .06, y + .03, .55), .5, 'xXyYZ')
            e.tint = (.5, .44, .36)
            e.box('mat_flagstone', (x - .45, y + .1, 0), (x + .45, y + 1.9, .06), 1.0, 'Z')
            e.tint = (.44, .38, .32)
    e.tint = (1, 1, 1)


def build():
    e = Env(MATERIALS)
    far = Env(MATERIALS)
    far.bevel = 0
    ground(e)
    fence(e)
    # The Kirkbride plan: a central administration block with the cupola, and wards stepping back either side.
    asylum_wing(e, -12, 12, 26, 4, depth=16, door=True, cupola=True)
    asylum_wing(far, 12, 34, 30, 3)
    asylum_wing(far, -34, -12, 30, 3)
    asylum_wing(far, 34, 54, 36, 3)
    asylum_wing(far, -54, -34, 36, 3)
    water_tower(far, 58, 48)
    for x, y, tall, seed in ((22, 4, 10, 1), (-30, 6, 12, 2), (46, 14, 9, 3), (-48, -20, 11, 4), (16, -30, 9, 5), (-14, -46, 10, 6), (30, -60, 12, 7)):
        dead_tree(e if abs(x) < 35 else far, x, y, tall, seed)
    potters_field(e, -42, -40, 9, 6)
    for y in (-70, -50, -30, -12):
        Q.lamp(e, -ROAD - .6, y)
    return e, far


def main():
    kit.reset_scene()
    e, far = build()
    extras = [
        empty('SPAWN_player', (1.4, EDGE_SOUTH + 4, 0)),
        empty('SPAWN_from_blackwater_hill', (1.4, EDGE_SOUTH + 4, 0)), empty('SPAWN_walk_blackwater_hill', (-1.6, EDGE_SOUTH + 4, 0)),
        empty('INT_gate', (0, FENCE_Y - 1.2, 0)),
    ]
    D.finish(e, 'env_ashworth_grounds', MATERIALS, lights, extras, sky=(.36, .38, .42), sky_strength=1.6, also=[far])


if __name__ == '__main__':
    main()
