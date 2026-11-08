"""The Old Quarter street: Kovar & Sons, its neighbours, and St. Ambrose's spire beyond the fence."""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env as E
import kit
from env import Env, Facade, empty

FACE = 5.4
ROAD = 3.6
KERB = .15
LENGTH = 38
PITCH = math.radians(52)

MATERIALS = ['mat_brick', 'mat_clapboard', 'mat_slate', 'mat_cobble', 'mat_flagstone', 'mat_stone', 'mat_wood', 'mat_iron', 'mat_glass', 'mat_glow', 'mat_sign_kovar', 'mat_sign_doors', 'mat_sign_stop', 'mat_sign_tram', 'mat_sign_chronicle', 'mat_sign_pub', 'mat_sign_hanging', 'mat_sign_ghost']
rng = random.Random(1898)
lights = []


def gaslight(location, energy=70, colour=(1.0, .62, .24)):
    lights.append((location, energy, colour))


def roof_along(e, x_front, x_back, y0, y1, z, side):
    """Ridge parallel to the street, with overhanging eaves and gable ends."""
    depth = abs(x_back - x_front)
    rise = depth / 2 * math.tan(PITCH)
    mid = (x_front + x_back) / 2
    over = .35
    front_eave = x_front - side * over
    back_eave = x_back + side * over
    drop = over * math.tan(PITCH)
    slope = math.hypot(depth / 2 + over, rise + drop)
    tile = 1.7
    span = y1 - y0
    uv = [(0, 0), (span / tile, 0), (span / tile, slope / tile), (0, slope / tile)]
    e.quad('mat_slate', (front_eave, y0 - .2, z - drop), (front_eave, y1 + .2, z - drop), (mid, y1 + .2, z + rise), (mid, y0 - .2, z + rise), uv, (-side * .6, 0, 1))
    e.quad('mat_slate', (back_eave, y0 - .2, z - drop), (back_eave, y1 + .2, z - drop), (mid, y1 + .2, z + rise), (mid, y0 - .2, z + rise), uv, (side * .6, 0, 1))
    for y, facing in ((y0, (0, -1, 0)), (y1, (0, 1, 0))):
        e.quad('mat_brick', (x_front, y, z), (x_back, y, z), (mid, y, z + rise), (mid, y, z + rise), [(0, 0), (depth / 1.2, 0), (depth / 2.4, rise / 1.2), (depth / 2.4, rise / 1.2)], facing)
    e.box('mat_stone', (mid - .08, y0 - .2, z + rise - .03), (mid + .08, y1 + .2, z + rise + .07), 1.0, 'xXyYZ')
    return mid, z + rise


def chimney(e, x, y, z, tall=1.8):
    e.box('mat_brick', (x - .5, y - .35, z - 1.2), (x + .5, y + .35, z + tall), 1.2, 'xXyYZ')
    e.box('mat_stone', (x - .56, y - .41, z + tall - .14), (x + .56, y + .41, z + tall + .02), 1.0, 'xXyYZ')
    for dx in (-.22, .22):
        e.cylinder('mat_stone', (x + dx, y, z + tall), (x + dx, y, z + tall + .42), .13, .10, 6, False)


def front_gable(e, f, s, width, base, tall, cell, material='mat_clapboard'):
    """A steep street-facing gable: the sheet's strongest silhouette."""
    side = f.side
    p = f.p
    half = width / 2
    t = f.tile
    e.quad(material, p(s - half, base), p(s + half, base), p(s, base + tall), p(s, base + tall), [(0, 0), (width / t, 0), (half / t, tall / t), (half / t, tall / t)], f.outward)
    back = 3.4
    slope = math.hypot(half + .25, tall + .3)
    uv = [(0, 0), (back / 1.7, 0), (back / 1.7, slope / 1.7), (0, slope / 1.7)]
    for sign in (-1, 1):
        e.quad('mat_slate', p(s, base + tall + .05, -.3), p(s, base + tall + .05, back), p(s + sign * (half + .25), base - .3, back), p(s + sign * (half + .25), base - .3, -.3), uv, (0, 0, 1))
        a, b = Vector(p(s, base + tall + .06, -.31)), Vector(p(s + sign * (half + .25), base - .3, -.31))
        down = Vector((0, 0, -.2))
        e.quad('mat_wood', a, b, b + down, a + down, [(0, 0), (2, 0), (2, .3), (0, .3)], f.outward)
    window = (s - .45, s + .45, base + .5, base + 1.9)
    e.quad(material, p(s - .6, base + .4, -.02), p(s + .6, base + .4, -.02), p(s + .6, base + 2.05, -.02), p(s - .6, base + 2.05, -.02), [(0, 0), (.6, 0), (.6, .8), (0, .8)], f.outward)
    e.quad('mat_glass', p(window[0], window[2], -.04), p(window[1], window[2], -.04), p(window[1], window[3], -.04), p(window[0], window[3], -.04), [(cell / 4, 0), ((cell + 1) / 4, 0), ((cell + 1) / 4, 1), (cell / 4, 1)], f.outward)
    f.block('mat_stone', window[0] - .1, window[1] + .1, window[2] - .06, window[2], -.12, -.02)
    f.block('mat_stone', window[0] - .12, window[1] + .12, window[3], window[3] + .12, -.12, -.02)
    e.cylinder('mat_iron', p(s, base + tall + .05), p(s, base + tall + .75), .03, .012, 4, False)


def terrace(e, side, y0, y1, floors, material, tile, tint, gables=0, lean=0.0, sign=None, shop=False, door_bay=0, depth=7.5, face=None):
    """One building. Its facade, windows and roof come from a few facts, so the street stays varied but consistent."""
    start = len(e.verts)
    e.tint = tint
    x = side * (FACE if face is None else face)
    f = Facade(e, x, y0, y1, side, material, tile)
    ground, storey = 3.3, 2.95
    top = ground + (floors - 1) * storey
    width = y1 - y0
    bays = max(2, int(width / 2.75))
    bay = width / bays
    trim = 'mat_stone' if material == 'mat_brick' else 'mat_wood'
    openings, jobs = [], []

    for floor in range(floors):
        base = 0.0 if floor == 0 else ground + (floor - 1) * storey
        for i in range(bays):
            mid = bay * (i + .5)
            if floor == 0:
                if i == door_bay:
                    o = (mid - .6, mid + .6, KERB, 2.5)
                    openings.append(o)
                    jobs.append(('door', o))
                elif shop:
                    o = (mid - 1.05, mid + 1.05, 1.0, 2.75)
                    openings.append(o)
                    jobs.append(('shop', o, 2 if rng.random() < .5 else 0))
                else:
                    o = (mid - .5, mid + .5, 1.15, 2.75)
                    openings.append(o)
                    jobs.append(('win', o, 0))
            else:
                o = (mid - .5, mid + .5, base + .85, base + 2.5)
                openings.append(o)
                roll = rng.random()
                jobs.append(('win', o, 3 if roll < .13 else 2 if roll < .22 else 1 if roll < .55 else 0))

    f.wall(0, top, openings)
    for job in jobs:
        if job[0] == 'win':
            f.window(job[1], job[2], trim, shutters=material == 'mat_clapboard' and rng.random() < .6)
            if job[2] >= 2:
                s = (job[1][0] + job[1][1]) / 2
                gaslight(Vector(f.p(s, (job[1][2] + job[1][3]) / 2, -.3)), 9)
        elif job[0] == 'shop':
            f.window(job[1], job[2], trim, depth=.18)
            f.block('mat_wood', job[1][0] - .12, job[1][1] + .12, .15, job[1][2] - .07, -.04, .0, .8)
            if job[2] == 2:
                s = (job[1][0] + job[1][1]) / 2
                gaslight(Vector(f.p(s, 1.9, -.4)), 16)
        else:
            o = job[1]
            f.recess(material, o, .28)
            f.block('mat_wood', o[0], o[1], o[2], o[3], .26, .30, .7)
            for a in (o[0] + .12, (o[0] + o[1]) / 2 + .04):
                b = a + .42
                f.block('mat_wood', a, b, o[2] + .2, o[2] + 1.0, .22, .26, .7)
                f.block('mat_wood', a, b, o[2] + 1.15, o[3] - .15, .22, .26, .7)
            f.block(trim, o[0] - .16, o[1] + .16, o[3], o[3] + .22, -.08, .02)
            f.block('mat_stone', o[0] - .1, o[1] + .1, 0.15, .3, -.28, .28, 1)

    # Stone quoins on the brick fronts, so a wall has corners and not just an end.
    if material == 'mat_brick':
        for s0, s1 in ((-.02, .4), (width - .4, width + .02)):
            for i in range(int(top / .6)):
                inset = .1 if i % 2 else 0
                a, b = (s0, s1 - inset) if s0 < 1 else (s0 + inset, s1)
                f.block('mat_stone', a, b, i * .6, i * .6 + .54, -.05, .0, 1)

    # Horizontal structure: plinth, belt courses and a bracketed cornice.
    f.block('mat_stone', 0, width, .15, .55, -.05, .0, 1.2)
    for floor in range(1, floors):
        z = ground + (floor - 1) * storey
        f.block(trim, 0, width, z - .05, z + .12, -.05, .0, 1.2)
    f.block(trim, -.05, width + .05, top - .1, top + .16, -.26, .02, 1.2)
    for i in range(int(width / .8)):
        s = .3 + i * .8
        f.block(trim, s, s + .16, top - .34, top - .1, -.2, .0, .5)
    if sign:
        material_sign, s0, s1 = sign
        z0, z1 = ground - .55, ground + .02
        f.block('mat_wood', s0 - .08, s1 + .08, z0 - .08, z1 + .08, -.08, .0, .8)
        p = f.p
        e.quad(material_sign, p(s0, z0, -.09), p(s1, z0, -.09), p(s1, z1, -.09), p(s0, z1, -.09), [(0, 0), (1, 0), (1, 1), (0, 1)], f.outward)

    x_back = x + side * depth
    for y, facing in ((y0, 'y'), (y1, 'Y')):
        lo = (min(x, x_back), y, 0)
        hi = (max(x, x_back), y, top)
        e.box(material, lo, hi, tile, facing)
    ridge_x, ridge_z = roof_along(e, x, x_back, y0, y1, top, side)
    chimney(e, ridge_x, y0 + .7, ridge_z)
    chimney(e, ridge_x, y1 - .7, ridge_z - .3, 1.3)
    if gables:
        for i in range(gables):
            front_gable(e, f, width * (i + .5) / gables, min(5.2, width / gables - .4), top + .1, 3.6, 2 if rng.random() < .3 else 1, material)

    drain = f.p(.5 if side > 0 else width - .5, 0, -.08)
    e.cylinder('mat_iron', drain, (drain[0], drain[1], top), .05, .05, 5, False)
    e.collider((min(x, x_back), y0, 0), (max(x, x_back), y1, top))
    e.tint = (1, 1, 1)

    if lean:
        # Old timber settling: the upper floors drift out over the street.
        for v in e.verts[start:]:
            v.x += -side * lean * max(0.0, v.z - 3) / 10


def lamp(e, x, y):
    e.tint = (1, 1, 1)
    z = KERB
    e.cylinder('mat_iron', (x, y, z), (x, y, z + .5), .10, .07, 6, False)
    e.cylinder('mat_iron', (x, y, z + .5), (x, y, z + 3.05), .055, .038, 6, False)
    e.cylinder('mat_iron', (x, y - .3, z + 2.78), (x, y + .3, z + 2.78), .012, .012, 4, False)   # lamplighter's ladder rest
    head = z + 3.05
    w = .17
    corners = [(x - w * .7, y - w * .7), (x + w * .7, y - w * .7), (x + w * .7, y + w * .7), (x - w * .7, y + w * .7)]
    upper = [(x - w, y - w), (x + w, y - w), (x + w, y + w), (x - w, y + w)]
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        c, d = upper[(i + 1) % 4], upper[i]
        facing = (a[0] + b[0] - 2 * x, a[1] + b[1] - 2 * y, 0)
        e.quad('mat_glass', (*a, head), (*b, head), (*c, head + .5), (*d, head + .5), [(.56, .2), (.69, .2), (.69, .8), (.56, .8)], facing)
    e.cylinder('mat_iron', (x, y, head + .5), (x, y, head + .78), .23, .03, 4, False)
    e.cylinder('mat_iron', (x, y, head + .78), (x, y, head + .92), .02, .02, 4, False)
    # Beside the lantern, out over the road: the glass and post are opaque to the bake.
    gaslight(Vector((x - math.copysign(.34, x), y, head + .2)), 130)
    e.lamps.append((x, y, head + .25))
    e.collider((x - .11, y - .11, 0), (x + .11, y + .11, 3.4))


def barrel(e, x, y, z=KERB):
    r = .3
    e.cylinder('mat_wood', (x, y, z), (x, y, z + .42), r * .84, r, 8, False, .8)
    e.cylinder('mat_wood', (x, y, z + .42), (x, y, z + .84), r, r * .84, 8, True, .8)
    e.cylinder('mat_iron', (x, y, z + .2), (x, y, z + .24), r * .95, r * .95, 8, False)
    e.cylinder('mat_iron', (x, y, z + .62), (x, y, z + .66), r * .95, r * .95, 8, False)
    e.collider((x - r, y - r, 0), (x + r, y + r, z + .84))


def crate(e, x, y, size=.7, z=KERB, collide=True):
    e.box('mat_wood', (x - size / 2, y - size / 2, z), (x + size / 2, y + size / 2, z + size), .6, 'xXyYZ')
    for dz in (.04, size - .1):
        e.box('mat_wood', (x - size / 2 - .012, y - size / 2 - .012, z + dz), (x + size / 2 + .012, y + size / 2 + .012, z + dz + .07), .5, 'xXyYZ')
    if collide:
        e.collider((x - size / 2, y - size / 2, 0), (x + size / 2, y + size / 2, z + size))


def oval(cx, cz, rx, rz, steps=20):
    return [(cx + rx * math.cos(math.tau * i / steps), cz + rz * math.sin(math.tau * i / steps)) for i in range(steps)]


def kovar_and_sons(e, x=FACE, dy=0.0):
    """From the owner's kovar_exterior_gable_garage.jpg: a dark shopfront, clapboard above, brick piers, a street gable with the attic's oval window, and a low stone garage alongside."""
    y0, y1 = -4.5 + dy, 8.0 + dy
    width = y1 - y0
    ground, eaves = 3.75, 6.75
    depth = 11.0
    x_back = x + depth
    pitch_rise = 4.5
    peak = eaves + pitch_rise
    shop_tint = (.30, .34, .40)
    soot = (.46, .46, .47)

    # Ground floor: dark painted timber, doors between two wide windows on stall risers.
    e.tint = shop_tint
    f = Facade(e, x, y0, y1, 1, 'mat_wood', .9)
    p = f.p
    mid = width / 2
    door = (mid - 1.15, mid + 1.15, KERB + .3, 3.0)
    shops = [(1.0, mid - 1.6, .95, 2.95), (mid + 1.6, width - 1.0, .95, 2.95)]
    f.wall(0, ground, [door, *shops])
    for k, o in enumerate(shops):
        s0, s1, z0, z1 = o
        f.window(o, 2 if k else 1, 'mat_wood', depth=.26)
        f.block('mat_wood', s0 - .1, s1 + .1, .15, z0 - .04, -.12, .0, .8)
        f.block('mat_wood', s0 + .12, (s0 + s1) / 2 - .06, .3, z0 - .16, -.16, -.12, .8)
        f.block('mat_wood', (s0 + s1) / 2 + .06, s1 - .12, .3, z0 - .16, -.16, -.12, .8)
        for i in range(1, 5):
            s = s0 + (s1 - s0) * i / 5
            f.block('mat_wood', s - .025, s + .025, z0, z1, .14, .22, .6)
        for z in (z0 + .66, z0 + 1.32):
            f.block('mat_wood', s0, s1, z, z + .05, .14, .22, .6)
    for s in (mid - 1.42, mid + 1.1):
        f.block('mat_wood', s, s + .32, .15, 3.02, -.14, .0, .8)
    # The doors: dark panels below, lettered glass above.
    s0, s1, z0, z1 = door
    f.recess('mat_wood', door, .5)
    f.block('mat_iron', s0 - .02, s1 + .02, z0 - .02, z1 + .02, .52, .55, .5)
    for a, b, u0, u1 in ((s0, mid - .01, 0, .5), (mid + .01, s1, .5, 1)):
        f.block('mat_wood', a, b, z0, z1 - .08, .46, .5, .7)
        f.block('mat_wood', a + .14, b - .14, z0 + .2, z0 + .72, .43, .46, .7)
        q = (a + .14, b - .14, z0 + .9, z1 - .24)
        e.quad('mat_sign_doors', p(q[0], q[2], .44), p(q[1], q[2], .44), p(q[1], q[3], .44), p(q[0], q[3], .44), [(u0, 0), (u1, 0), (u1, 1), (u0, 1)], f.outward)
    f.block('mat_iron', mid - .13, mid - .05, z0 + 1.0, z0 + 1.14, .4, .46, .3)
    f.block('mat_iron', mid + .05, mid + .13, z0 + 1.0, z0 + 1.14, .4, .46, .3)
    for i in range(2):
        z = KERB + .15 * (i + 1)
        lo, hi = Vector(p(s1 + .3 - i * .1, KERB, -.85 + i * .34)), Vector(p(s0 - .3 + i * .1, z, .3))
        e.box('mat_flagstone', (min(lo.x, hi.x), min(lo.y, hi.y), KERB), (max(lo.x, hi.x), max(lo.y, hi.y), z), .9, 'xyYZ', collide=True)

    # Fascia.
    e.tint = (.8, .8, .8)
    z0, z1 = 3.02, 3.72
    f.block('mat_wood', .5, width - .5, z0, z1, -.18, .0, .8)
    e.quad('mat_sign_kovar', p(.72, z0 + .04, -.19), p(width - .72, z0 + .04, -.19), p(width - .72, z1 - .04, -.19), p(.72, z1 - .04, -.19), [(0, 0), (1, 0), (1, 1), (0, 1)], f.outward)
    f.block('mat_wood', .3, width - .3, z1, z1 + .13, -.3, .0, 1.2)
    f.block('mat_wood', .3, width - .3, z0 - .09, z0, -.22, .0, 1.2)

    # Upper floor: grey clapboard and three six-over-six sashes.
    e.tint = (.74, .74, .72)
    u = Facade(e, x, y0, y1, 1, 'mat_clapboard', 1.2)
    sashes = [(s - .72, s + .72, ground + .6, ground + 2.5) for s in (2.9, mid, width - 2.9)]
    u.wall(ground, eaves, sashes)
    for o in sashes:
        u.window(o, 1, 'mat_stone', depth=.2)
        for i in (1, 2):
            s = o[0] + (o[1] - o[0]) * i / 3
            u.block('mat_wood', s - .018, s + .018, o[2], o[3], .15, .19, .5)
        u.block('mat_wood', o[0], o[1], (o[2] + o[3]) / 2 - .02, (o[2] + o[3]) / 2 + .02, .15, .19, .5)
        for i in (1, 3):
            z = o[2] + (o[3] - o[2]) * i / 4
            u.block('mat_wood', o[0], o[1], z - .012, z + .012, .15, .19, .5)
    u.block('mat_wood', 0, width, eaves - .32, eaves - .2, -.08, .0, 1.2)

    # Brick piers carry the corners from the pavement up into the gable.
    e.tint = soot
    b = Facade(e, x, y0, y1, 1, 'mat_brick', 1.2)
    for s in (0, width - .72):
        b.block('mat_brick', s, s + .72, 0, eaves, -.14, .02, 1.2)
        b.block('mat_stone', s - .04, s + .76, .15, .62, -.2, .0, 1)

    # The gable: brick, stone coping up both rakes, and the oval window of the attic.
    e.tint = soot
    ox, oz = mid, eaves + 1.62
    ring = oval(ox, oz, 1.15, .62)
    e.quad('mat_brick', p(0, eaves), p(width, eaves), p(mid, peak), p(mid, peak), [(0, eaves / 1.2), (width / 1.2, eaves / 1.2), (mid / 1.2, peak / 1.2), (mid / 1.2, peak / 1.2)], f.outward)
    # Stone ring and sash bars.
    for i in range(len(ring)):
        ia, ib = ring[i], ring[(i + 1) % len(ring)]
        a0, a1 = math.tau * i / len(ring), math.tau * (i + 1) / len(ring)
        oa = (ox + 1.42 * math.cos(a0), oz + .84 * math.sin(a0))
        ob = (ox + 1.42 * math.cos(a1), oz + .84 * math.sin(a1))
        e.quad('mat_stone', p(ia[0], ia[1], -.06), p(oa[0], oa[1], -.06), p(ob[0], ob[1], -.06), p(ib[0], ib[1], -.06), [(0, 0), (.3, 0), (.3, .3), (0, .3)], f.outward)
        e.quad('mat_glass', p(ox, oz, -.03), p(ia[0], ia[1], -.03), p(ib[0], ib[1], -.03), p(ox, oz, -.03), [(.31, .5), (.26, 0), (.49, 0), (.37, .5)], f.outward)
    f.block('mat_iron', ox - 1.15, ox + 1.15, oz - .018, oz + .018, -.05, -.03, .4)
    f.block('mat_iron', ox - .018, ox + .018, oz - .62, oz + .62, -.05, -.03, .4)
    gaslight(Vector(p(ox, oz, -.4)), 8, (.8, .85, 1))
    e.tint = (.4, .4, .41)
    for sign, foot in ((1, 0), (-1, width)):
        run = Vector(p(mid, peak)) - Vector(p(foot, eaves))
        for k in range(12):
            t0, t1 = k / 12, (k + 1) / 12
            a = (foot + (mid - foot) * t0, eaves + pitch_rise * t0)
            c = (foot + (mid - foot) * t1, eaves + pitch_rise * t1)
            e.quad('mat_stone', p(a[0], a[1] + .24, -.22), p(c[0], c[1] + .24, -.22), p(c[0], c[1] - .02, -.22), p(a[0], a[1] - .02, -.22), [(0, 0), (.4, 0), (.4, .2), (0, .2)], f.outward)
            e.quad('mat_stone', p(a[0], a[1] + .24, -.22), p(c[0], c[1] + .24, -.22), p(c[0], c[1] + .24, .1), p(a[0], a[1] + .24, .1), [(0, 0), (.4, 0), (.4, .2), (0, .2)], (0, 0, 1))
    f.block('mat_stone', -.1, width + .1, eaves - .16, eaves + .12, -.3, .02, 1.2)
    for i in range(16):
        f.block('mat_stone', .25 + i * .8, .47 + i * .8, eaves - .36, eaves - .16, -.24, .0, .5)

    # Slates back from the gable to the rear wall.
    e.tint = (1, 1, 1)
    slope = math.hypot(mid, pitch_rise)
    uv = [(0, 0), (depth / 1.7, 0), (depth / 1.7, slope / 1.7), (0, slope / 1.7)]
    over = .3
    e.quad('mat_slate', (x - over, y0 - over * .1, eaves - .1), (x_back, y0 - over * .1, eaves - .1), (x_back, y0 + mid, peak + .1), (x - over, y0 + mid, peak + .1), uv, (0, -.7, 1))
    e.quad('mat_slate', (x_back, y1 + over * .1, eaves - .1), (x - over, y1 + over * .1, eaves - .1), (x - over, y0 + mid, peak + .1), (x_back, y0 + mid, peak + .1), uv, (0, .7, 1))
    chimney(e, x + depth * .72, y0 + 1.6, peak - 2.6, 2.2)
    for yy, facing in ((y0, 'y'), (y1, 'Y')):
        e.box('mat_brick', (x, yy, 0), (x_back, yy, eaves), 1.2, facing)
    e.quad('mat_brick', (x_back, y1, eaves), (x_back, y0, eaves), (x_back, y0 + mid, peak), (x_back, y0 + mid, peak), [(0, 0), (8, 0), (4, 3), (4, 3)], (1, 0, 0))
    e.collider((x, y0, 0), (x_back, y1, peak - 1))

    # Lamps either side of the doors.
    q = (.56, .2), (.69, .2), (.69, .8), (.56, .8)
    for s in (door[0] - .36, door[1] + .36):
        e.cylinder('mat_iron', p(s, 2.72, 0), p(s, 2.72, -.24), .012, .012, 4, False)
        e.cylinder('mat_iron', p(s, 2.62, -.24), p(s, 2.96, -.24), .09, .12, 4, False)
        e.quad('mat_glass', p(s - .08, 2.64, -.34), p(s + .08, 2.64, -.34), p(s + .08, 2.94, -.34), p(s - .08, 2.94, -.34), list(q), f.outward)
        gaslight(Vector(p(s, 2.8, -.45)), 22)
        e.lamps.append(p(s, 2.8, -.45))

    # The lane side keeps its ghost sign and cellar gratings.
    out = (0, 1, 0)
    wall_y = y1
    e.tint = soot
    e.box('mat_stone', (x, wall_y, KERB), (x_back, wall_y + .05, KERB + .1), 1.2, 'YZ')
    for a in (x + 1.4, x + 4.4, x + 7.4):
        e.quad('mat_iron', (a + 1.0, wall_y + .012, KERB + .14), (a + .1, wall_y + .012, KERB + .14), (a + .1, wall_y + .012, KERB + .52), (a + 1.0, wall_y + .012, KERB + .52), [(0, 0), (.3, 0), (.3, .3), (0, .3)], out)
        for i in range(5):
            bx = a + .16 + i * .19
            e.cylinder('mat_iron', (bx, wall_y + .03, KERB + .14), (bx, wall_y + .03, KERB + .52), .009, .009, 4, False)
    e.quad('mat_sign_ghost', (x + 8.4, wall_y + .012, 3.2), (x + 1.7, wall_y + .012, 3.2), (x + 1.7, wall_y + .012, 4.4), (x + 8.4, wall_y + .012, 4.4), [(0, 0), (1, 0), (1, 1), (0, 1)], out)
    e.box('mat_flagstone', (x, y1, 0), (x_back, y1 + 3.5, KERB), 1.6, 'Z', collide=True)
    e.box('mat_brick', (x_back, y1, 0), (x_back + .3, y1 + 3.5, 5.2), 1.2, 'x', collide=True)
    crate(e, x + 6.9, wall_y + .5, .62)
    crate(e, x + 6.2, wall_y + .45, .52)

    garage(e, x, y0 - 6.5, y0)
    e.tint = (1, 1, 1)


def garage(e, x, y0, y1):
    """Low and stone, with a monopitch roof, big timber doors folded back and the dark bay behind them."""
    width = y1 - y0
    depth = 9.0
    high, low = 4.5, 3.5
    e.tint = (.66, .64, .6)
    f = Facade(e, x, y0, y1, 1, 'mat_stone', 1.4)
    p = f.p
    op = (.95, width - .95, KERB, 3.1)
    f.wall(0, high, [op])
    f.recess('mat_stone', op, .32)
    e.tint = (.5, .46, .42)
    f.block('mat_wood', op[0] - .22, op[1] + .22, op[3], op[3] + .3, -.08, .34, .8)
    e.tint = (.66, .64, .6)
    for s, sign in ((op[0], -1), (op[1], 1)):
        # A door folded back flat against the stone.
        e.tint = (.42, .36, .3)
        a, b = (s - 1.62, s - .02) if sign < 0 else (s + .02, s + 1.62)
        a, b = max(a, .02), min(b, width - .02)
        f.block('mat_wood', a, b, KERB, 3.0, -.1, -.01, .8)
        for z in (.55, 1.55, 2.55):
            f.block('mat_iron', a + .04, b - .04, z, z + .06, -.12, -.1, .4)
        e.tint = (.66, .64, .6)
    f.block('mat_stone', -.04, width + .04, high - .14, high + .08, -.3, .02, 1.2)
    # Inside, unlit: floor, walls, back and ceiling, so the hearse sits in the dark.
    e.tint = (.32, .3, .28)
    e.quad('mat_stone', (x, y0 + .2, KERB), (x + depth - .2, y0 + .2, KERB), (x + depth - .2, y1 - .2, KERB), (x, y1 - .2, KERB), [(0, 0), (4, 0), (4, 3), (0, 3)], (0, 0, 1))
    e.quad('mat_stone', (x + depth - .2, y0 + .2, KERB), (x + depth - .2, y1 - .2, KERB), (x + depth - .2, y1 - .2, 3.2), (x + depth - .2, y0 + .2, 3.2), [(0, 0), (3, 0), (3, 2), (0, 2)], (-1, 0, 0))
    e.quad('mat_stone', (x, y0 + .2, KERB), (x + depth - .2, y0 + .2, KERB), (x + depth - .2, y0 + .2, 3.2), (x, y0 + .2, 3.2), [(0, 0), (4, 0), (4, 2), (0, 2)], (0, 1, 0))
    e.quad('mat_stone', (x + depth - .2, y1 - .2, KERB), (x, y1 - .2, KERB), (x, y1 - .2, 3.2), (x + depth - .2, y1 - .2, 3.2), [(0, 0), (4, 0), (4, 2), (0, 2)], (0, -1, 0))
    e.quad('mat_wood', (x + depth - .2, y0 + .2, 3.2), (x, y0 + .2, 3.2), (x, y1 - .2, 3.2), (x + depth - .2, y1 - .2, 3.2), [(0, 0), (4, 0), (4, 3), (0, 3)], (0, 0, -1))
    gaslight(Vector((x + 3.8, (y0 + y1) / 2, 2.8)), 12)
    e.tint = (.66, .64, .6)
    e.box('mat_stone', (x, y0, 0), (x + depth, y0, low), 1.4, 'y')
    e.box('mat_stone', (x + depth, y0, 0), (x + depth, y1, low), 1.4, 'X')
    e.tint = (1, 1, 1)
    # The roof falls away from the street, under the main wall's flank.
    e.quad('mat_slate', (x - .3, y0 - .3, high + .1), (x + depth + .3, y0 - .3, low - .05), (x + depth + .3, y1, low - .05), (x - .3, y1, high + .1), [(0, 0), (6, 0), (6, 4), (0, 4)], (.15, 0, 1))
    e.collider((x, y0, 0), (x + depth, y0 + .2, high))
    e.collider((x, y1 - .2, 0), (x + depth, y1, high))
    e.collider((x + depth - .2, y0, 0), (x + depth, y1, high))
    # Front stone either side of the opening.
    e.collider((x - .02, y0, 0), (x + .32, y0 + .95, high))
    e.collider((x - .02, y1 - .95, 0), (x + .32, y1, high))
    e.collider((x, y0, op[3]), (x + .32, y1, high))
    e.collider((x, y0, 0), (x + depth, y1, KERB))


def scallops(e, a, b, z, drop, count, facing):
    """The fretted valance along a canopy's edge."""
    a, b = Vector(a), Vector(b)
    step = (b - a) / count
    for i in range(count):
        p0, p1 = a + step * i, a + step * (i + 1)
        mid = (p0 + p1) / 2
        e.quad('mat_wood', (*p0[:2], z), (*p1[:2], z), (*p1[:2], z - drop * .45), (*p0[:2], z - drop * .45), [(0, 0), (.3, 0), (.3, .2), (0, .2)], facing)
        e.quad('mat_wood', (*p0[:2], z - drop * .45), (*p1[:2], z - drop * .45), (*mid[:2], z - drop), (*mid[:2], z - drop), [(0, 0), (.3, 0), (.15, .2), (.15, .2)], facing)


def halt(e, x0, x1, y0, y1):
    """A proper streetcar halt, from photographs of the 1890s: a raised stone platform, iron columns with curved brackets, a hipped roof with a fretted valance, a ticket booth, benches and a timetable."""
    plat = .22
    e.tint = (.62, .62, .6)
    e.box('mat_flagstone', (x0 - .5, y0 - 1.2, 0), (x1 + .4, y1 + 1.2, plat), 1.4, 'xXyYZ', collide=True)
    e.tint = (.5, .5, .5)
    e.box('mat_stone', (x1 + .3, y0 - 1.2, plat), (x1 + .4, y1 + 1.2, plat + .03), 1, 'xXyYZ')
    tall = 3.05
    n = 4
    e.tint = (.2, .24, .22)
    cols = [(x, y0 + (y1 - y0) * i / (n - 1)) for x in (x0, x1) for i in range(n)]
    for x, y in cols:
        e.cylinder('mat_iron', (x, y, plat), (x, y, plat + .34), .1, .07, 12, False)
        e.cylinder('mat_iron', (x, y, plat + .34), (x, y, tall - .2), .05, .04, 10, False)
        e.cylinder('mat_iron', (x, y, tall - .22), (x, y, tall - .1), .05, .1, 10, False)
        e.collider((x - .08, y - .08, 0), (x + .08, y + .08, tall))
        for dx, dy in ((.5, 0), (-.5, 0)):
            points = [(x + dx * t, y + dy * t, tall - .1 - .5 * (1 - t) ** 2) for t in (0, .25, .5, .75, 1)]
            if abs(x + dx - (x0 + x1) / 2) > abs(x - (x0 + x1) / 2):
                for p, q in zip(points, points[1:]):
                    e.cylinder('mat_iron', p, q, .014, .014, 6, False)
    e.tint = (.34, .24, .18)
    for x in (x0, x1):
        e.box('mat_wood', (x - .06, y0 - .1, tall - .1), (x + .06, y1 + .1, tall + .08), .8, 'xXyYzZ')
    for y in (y0, y1):
        e.box('mat_wood', (x0 - .06, y - .06, tall - .1), (x1 + .06, y + .06, tall + .08), .8, 'xXyYzZ')
    # Roof, overhanging, hipped to a ridge.
    e.tint = (.5, .5, .52)
    over = .8
    xa, xb, ya, yb = x0 - over, x1 + over, y0 - over, y1 + over
    cx = (x0 + x1) / 2
    top = tall + 1.05
    r0, r1 = y0 + .6, y1 - .6
    e.quad('mat_slate', (xa, ya, tall + .08), (cx, r0, top), (cx, r1, top), (xa, yb, tall + .08), [(0, 0), (0, 2), (3, 2), (3, 0)], (-1, 0, 1.2))
    e.quad('mat_slate', (xb, yb, tall + .08), (cx, r1, top), (cx, r0, top), (xb, ya, tall + .08), [(0, 0), (0, 2), (3, 2), (3, 0)], (1, 0, 1.2))
    e.quad('mat_slate', (xa, ya, tall + .08), (xb, ya, tall + .08), (cx, r0, top), (cx, r0, top), [(0, 0), (3, 0), (1.5, 2), (1.5, 2)], (0, -1, 1.2))
    e.quad('mat_slate', (xb, yb, tall + .08), (xa, yb, tall + .08), (cx, r1, top), (cx, r1, top), [(0, 0), (3, 0), (1.5, 2), (1.5, 2)], (0, 1, 1.2))
    e.tint = (.56, .46, .34)
    scallops(e, (xa, ya), (xa, yb), tall + .08, .3, 22, (-1, 0, 0))
    scallops(e, (xb, ya), (xb, yb), tall + .08, .3, 22, (1, 0, 0))
    scallops(e, (xa, ya), (xb, ya), tall + .08, .3, 10, (0, -1, 0))
    scallops(e, (xa, yb), (xb, yb), tall + .08, .3, 10, (0, 1, 0))
    e.cylinder('mat_iron', (cx, r0, top), (cx, r1, top), .05, .05, 8, False)
    for y in (r0, r1):
        e.cylinder('mat_iron', (cx, y, top), (cx, y, top + .4), .03, .008, 8, False)
    # The name, hung under the eaves at both ends.
    e.tint = (1, 1, 1)
    for y, facing in ((y1 + .1, (0, 1, 0)), (y0 - .1, (0, -1, 0))):
        uv = [(1, 0), (0, 0), (0, 1), (1, 1)] if facing[1] > 0 else [(0, 0), (1, 0), (1, 1), (0, 1)]
        e.quad('mat_sign_stop', (x0 + .15, y, tall - .62), (x1 - .15, y, tall - .62), (x1 - .15, y, tall - .14), (x0 + .15, y, tall - .14), uv, facing)
    # The ticket booth: panelled, glazed, roofed by the canopy.
    e.tint = (.4, .28, .2)
    bx0, bx1, by0, by1 = x0 + .12, x0 + 1.5, y0 + .3, y0 + 1.9
    e.box('mat_wood', (bx0, by0, plat), (bx1, by1, plat + 1.0), .8, 'xXyYZ')
    e.box('mat_wood', (bx0, by0, plat + 2.25), (bx1, by1, tall - .1), .8, 'xXyYz')
    e.box('mat_wood', (bx0 - .03, by0 - .03, plat + .98), (bx1 + .03, by1 + .03, plat + 1.05), .8, 'xXyYzZ')
    for x, y in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
        e.box('mat_wood', (x - .05, y - .05, plat + 1), (x + .05, y + .05, plat + 2.25), .8, 'xXyY')
    e.tint = (1, 1, 1)
    e.quad('mat_glass', (bx1, by0 + .1, plat + 1.05), (bx1, by1 - .1, plat + 1.05), (bx1, by1 - .1, plat + 2.2), (bx1, by0 + .1, plat + 2.2), [(.76, 0), (.99, 0), (.99, 1), (.76, 1)], (1, 0, 0))
    e.quad('mat_glass', (bx0 + .1, by1, plat + 1.05), (bx1 - .1, by1, plat + 1.05), (bx1 - .1, by1, plat + 2.2), (bx0 + .1, by1, plat + 2.2), [(.76, 0), (.99, 0), (.99, 1), (.76, 1)], (0, 1, 0))
    gaslight(Vector(((bx0 + bx1) / 2, by1 + .7, 2.2)), 26)
    e.collider((bx0, by0, 0), (bx1, by1, tall))
    # Benches with iron ends.
    for y in (y0 + 2.6, y0 + 4.2):
        e.tint = (.42, .3, .2)
        e.box('mat_wood', (x0 + .1, y, plat + .42), (x0 + .52, y + 1.2, plat + .47), .7, 'xXyYzZ')
        e.box('mat_wood', (x0 + .08, y, plat + .55), (x0 + .13, y + 1.2, plat + .92), .7, 'xXyYzZ')
        e.tint = (.2, .24, .22)
        for dy in (.08, 1.12):
            e.box('mat_iron', (x0 + .08, y + dy - .02, plat), (x0 + .5, y + dy + .02, plat + .44), .4, 'xXyYZ')
        e.collider((x0 + .08, y, 0), (x0 + .52, y + 1.2, plat + .9))
    e.tint = (1, 1, 1)
    # A hanging lamp at each end.
    for y in (y0 + .4, y1 - .4):
        x = cx + .6
        e.cylinder('mat_iron', (x, y, tall - .1), (x, y, tall - .46), .01, .01, 6, False)
        e.cylinder('mat_glass', (x, y, tall - .46), (x, y, tall - .78), .12, .08, 8, True)
        gaslight(Vector((x, y, tall - .9)), 34)
        e.lamps.append((x, y, tall - .7))
    e.tint = (1, 1, 1)


def streetcar(e, cx, c0, c1):
    """An 1890s closed car, after photographs of New England lines: a saloon of arched windows, a clerestory, curved dashes on open end platforms, a truck under it and a pole to the wire. Nose towards +y."""
    half = 1.04
    deck = .92
    saloon0, saloon1 = c0 + 1.15, c1 - 1.15
    body = (.34, .1, .08)
    cream = (.82, .72, .54)
    # Lower panels, with a cream rail and a moulding.
    e.tint = body
    e.box('mat_wood', (cx - half, saloon0, deck), (cx + half, saloon1, 1.5), .9, 'xXyY')
    e.tint = cream
    for x, s in ((cx - half, -1), (cx + half, 1)):
        lo, hi = sorted((x, x + s * .03))
        e.box('mat_wood', (lo, saloon0, 1.48), (hi, saloon1, 1.56), .7, 'xXzZ')
        e.box('mat_wood', (lo, saloon0, deck), (hi, saloon1, deck + .08), .7, 'xXzZ')
    # Windows: posts, panes and arched heads.
    posts = 7
    step = (saloon1 - saloon0) / posts
    for x, facing in ((cx - half, (-1, 0, 0)), (cx + half, (1, 0, 0))):
        s = facing[0]
        for i in range(posts):
            y = saloon0 + i * step
            e.tint = (.28, .09, .07)
            lo, hi = sorted((x, x + s * .05))
            e.box('mat_wood', (lo - .02, y - .05, 1.56), (hi, y + .05, 2.36), .7, 'xXyY')
            e.tint = (1, 1, 1)
            a, b = (y + .06, y + step - .06)
            arch = [(a + (b - a) * (.5 - .5 * math.cos(math.pi * k / 6)), 2.18 + .14 * math.sin(math.pi * k / 6)) for k in range(7)]
            q = ((a, 1.58), (b, 1.58))
            e.quad('mat_glass', (x, a, 1.58), (x, b, 1.58), (x, b, 2.18), (x, a, 2.18), [(.76, 0), (.99, 0), (.99, 1), (.76, 1)], facing)
            for (p0, z0), (p1, z1) in zip(arch, arch[1:]):
                e.quad('mat_glass', (x, p0, 2.18), (x, p1, 2.18), (x, p1, z1), (x, p0, z0), [(.8, .2), (.95, .2), (.95, .9), (.8, .9)], facing)
                e.tint = (.28, .09, .07)
                e.quad('mat_wood', (x, p0, z0), (x, p1, z1), (x, p1, 2.38), (x, p0, 2.38), [(0, 0), (.2, 0), (.2, .2), (0, .2)], facing)
                e.tint = (1, 1, 1)
    # Letterboard and the name.
    e.tint = cream
    for x, s in ((cx - half - .02, -1), (cx + half + .02, 1)):
        lo, hi = sorted((x, x + s * .02))
        e.box('mat_wood', (lo, saloon0, 2.36), (hi, saloon1, 2.58), .8, 'xXzZyY')
    e.tint = (1, 1, 1)
    e.quad('mat_sign_tram', (cx + half + .045, saloon0 + .1, 2.38), (cx + half + .045, saloon1 - .1, 2.38), (cx + half + .045, saloon1 - .1, 2.56), (cx + half + .045, saloon0 + .1, 2.56), [(0, 0), (1, 0), (1, 1), (0, 1)], (1, 0, 0))
    e.quad('mat_sign_tram', (cx - half - .045, saloon1 - .1, 2.38), (cx - half - .045, saloon0 + .1, 2.38), (cx - half - .045, saloon0 + .1, 2.56), (cx - half - .045, saloon1 - .1, 2.56), [(0, 0), (1, 0), (1, 1), (0, 1)], (-1, 0, 0))
    # The roof: an arched section swept the car's length, hooded over the platforms, with the clerestory on top.
    section = [(-1.2, 2.58), (-1.14, 2.68), (-.92, 2.8), (-.62, 2.88), (.62, 2.88), (.92, 2.8), (1.14, 2.68), (1.2, 2.58)]
    r0, r1 = c0 + .05, c1 - .05
    e.tint = (.44, .42, .38)
    for (ax, az), (bx, bz) in zip(section, section[1:]):
        e.quad('mat_slate', (cx + ax, r0, az), (cx + bx, r0, bz), (cx + bx, r1, bz), (cx + ax, r1, az), [(0, 0), (1, 0), (1, 5), (0, 5)], (ax + bx, 0, 2))
    for y, facing in ((r0, (0, -1, 0)), (r1, (0, 1, 0))):
        for (ax, az), (bx, bz) in zip(section, section[1:]):
            e.quad('mat_wood', (cx + ax, y, 2.56), (cx + bx, y, 2.56), (cx + bx, y, bz), (cx + ax, y, az), [(0, 0), (.3, 0), (.3, .2), (0, .2)], facing)
    e.tint = (.3, .1, .08)
    y0_, y1_ = saloon0 + .1, saloon1 - .1
    for x, facing in ((cx - .6, (-1, 0, 0)), (cx + .6, (1, 0, 0))):
        e.quad('mat_wood', (x, y0_, 2.88), (x, y1_, 2.88), (x, y1_, 2.95), (x, y0_, 2.95), [(0, 0), (2, 0), (2, .1), (0, .1)], facing)
    e.tint = (1, 1, 1)
    for x, facing in ((cx - .6, (-1, 0, 0)), (cx + .6, (1, 0, 0))):
        e.quad('mat_glass', (x, y0_, 2.95), (x, y1_, 2.95), (x, y1_, 3.1), (x, y0_, 3.1), [(.76, 0), (.99, 0), (.99, 1), (.76, 1)], facing)
    e.tint = (.44, .42, .38)
    e.quad('mat_slate', (cx - .68, y0_ - .1, 3.1), (cx + .68, y0_ - .1, 3.1), (cx + .68, y1_ + .1, 3.1), (cx - .68, y1_ + .1, 3.1), [(0, 0), (1, 0), (1, 4), (0, 4)], (0, 0, 1))
    for y, facing in ((y0_ - .1, (0, -1, 0)), (y1_ + .1, (0, 1, 0))):
        e.quad('mat_wood', (cx - .68, y, 2.88), (cx + .68, y, 2.88), (cx + .68, y, 3.1), (cx - .68, y, 3.1), [(0, 0), (.6, 0), (.6, .1), (0, .1)], facing)
    # Curved dashes and open platforms at both ends.
    for sign, base in ((1, saloon1), (-1, saloon0)):
        tip = (c1 if sign > 0 else c0) - sign * .08
        curve = [(cx + half * math.cos(a), base + sign * (abs(tip - base) * (.55 + .45 * math.sin(a)))) for a in [math.pi * k / 12 for k in range(13)]]
        e.tint = (.2, .18, .16)
        for (ax, ay), (bx, by) in zip(curve, curve[1:]):
            e.quad('mat_wood', (cx, base, .82), (ax, ay, .82), (bx, by, .82), (cx, base, .82), [(0, 0), (.3, 0), (.3, .3), (0, 0)], (0, 0, 1))
            e.tint = body
            e.quad('mat_wood', (ax, ay, .5), (bx, by, .5), (bx, by, 1.42), (ax, ay, 1.42), [(0, 0), (.3, 0), (.3, .6), (0, .6)], (ax + bx - 2 * cx, ay + by - 2 * base, 0))
            e.tint = cream
            e.quad('mat_wood', (ax, ay, 1.42), (bx, by, 1.42), (bx, by, 1.5), (ax, ay, 1.5), [(0, 0), (.3, 0), (.3, .1), (0, .1)], (ax + bx - 2 * cx, ay + by - 2 * base, 0))
            e.tint = (.2, .18, .16)
        e.tint = (.5, .46, .36)
        for side in (-1, 1):
            e.cylinder('mat_iron', (cx + side * .9, tip - sign * .55, 1.5), (cx + side * .9, tip - sign * .55, 2.6), .02, .02, 8, False)
        e.tint = (1, 1, 1)
        e.cylinder('mat_stone', (cx, tip + sign * .02, 1.2), (cx, tip + sign * .14, 1.2), .12, .15, 12, True)
        e.tint = (.18, .17, .16)
        e.cylinder('mat_iron', (cx, tip + sign * .13, 1.2), (cx, tip + sign * .16, 1.2), .17, .17, 12, False)
        # The lifeguard fender.
        for k in range(6):
            x = cx - .75 + k * .3
            e.cylinder('mat_iron', (x, tip + sign * .05, .46), (x, tip + sign * .42, .18), .012, .012, 6, False)
        e.tint = (1, 1, 1)
        gaslight(Vector((cx, tip + sign * .5, 1.2)), 16, (1, .86, .62))
    # The truck: side frames, springs and four spoked wheels.
    e.tint = (.14, .13, .12)
    e.box('mat_iron', (cx - .95, saloon0 - .1, .62), (cx + .95, saloon1 + .1, .78), .6, 'xXyYzZ')
    mid = (c0 + c1) / 2
    for y in (mid - .95, mid + .95):
        for x in (cx - .72, cx + .72):
            e.cylinder('mat_iron', (x - .05, y, .34), (x + .05, y, .34), .34, .34, 18, True)
            e.cylinder('mat_iron', (x - .07, y, .34), (x + .07, y, .34), .1, .1, 12, True)
        e.cylinder('mat_iron', (cx - .8, y, .34), (cx + .8, y, .34), .04, .04, 8, False)
    for x in (cx - .78, cx + .78):
        e.box('mat_iron', (x - .05, mid - 1.3, .4), (x + .05, mid + 1.3, .52), .5, 'xXyYzZ')
        for y in (mid - .4, mid + .4):
            e.cylinder('mat_iron', (x, y, .52), (x, y, .62), .06, .06, 10, False)
    e.tint = (1, 1, 1)
    # The pole and wheel, up to the wire.
    e.tint = (.16, .15, .14)
    base = mid - .6
    e.cylinder('mat_iron', (cx, base, 3.1), (cx, base, 3.24), .09, .07, 10, False)
    e.cylinder('mat_iron', (cx, base, 3.22), (cx, base - 2.6, 4.98), .018, .012, 6, False)
    e.tint = (1, 1, 1)
    e.collider((cx - half, c0, 0), (cx + half, c1, 3.1))


def streetcar_stop(e):
    """The end of the Old Quarter line: the halt on the west side and the car on its rails, nose up the street."""
    halt(e, -5.0, -2.7, -36.0, -27.0)
    streetcar(e, 1.03, -37.4, -30.0)
    # Poles against the kerb and the wire overhead.
    e.tint = (.2, .22, .2)
    for side in (1, -1):
        for y in (-34, -14, 6, 26):
            if side < 0 and y == -34:
                continue
            x = side * (ROAD + .08)
            e.cylinder('mat_iron', (x, y, 0), (x, y, .9), .1, .075, 12, False)
            e.cylinder('mat_iron', (x, y, .9), (x, y, 5.3), .06, .05, 10, False)
            e.cylinder('mat_iron', (x, y, 5.3), (x, y, 5.5), .05, .03, 8, False)
            e.collider((x - .09, y - .09, 0), (x + .09, y + .09, 5.2))
    for y in (-34, -14, 6, 26):
        e.cylinder('mat_iron', (-ROAD, y, 5.05), (ROAD, y, 5.05), .012, .012, 6, False)
    e.cylinder('mat_iron', (1.03, -40, 5.0), (1.03, 40, 5.0), .008, .008, 4, False)
    e.tint = (1, 1, 1)


def church(e):
    """St. Ambrose, the Old Quarter's skyline. It stands beyond the fence, seen through fog."""
    e.tint = (.82, .84, .86)
    cx, cy = 2.0, 54.0
    e.box('mat_stone', (cx - 3.4, cy - 3.4, 0), (cx + 3.4, cy + 3.4, 17), 3.0, 'xXyY')
    for z in (6, 11.5):
        e.box('mat_stone', (cx - 3.55, cy - 3.55, z), (cx + 3.55, cy + 3.55, z + .35), 3.0, 'xXyZ')
    e.quad('mat_glass', (cx - .8, cy - 3.42, 12.6), (cx + .8, cy - 3.42, 12.6), (cx + .8, cy - 3.42, 16), (cx - .8, cy - 3.42, 16), [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (0, -1, 0))
    e.quad('mat_glass', (cx - .9, cy - 3.42, 2.4), (cx + .9, cy - 3.42, 2.4), (cx + .9, cy - 3.42, 6.8), (cx - .9, cy - 3.42, 6.8), [(.76, 0), (.99, 0), (.99, 1), (.76, 1)], (0, -1, 0))
    gaslight(Vector((cx, cy - 5, 4.5)), 120)
    e.cylinder('mat_slate', (cx, cy, 17), (cx, cy, 37), 3.6, .03, 8, False, 3.0)
    for dx in (-3.1, 3.1):
        for dy in (-3.1, 3.1):
            e.cylinder('mat_stone', (cx + dx, cy + dy, 16), (cx + dx, cy + dy, 21), .34, .02, 4, False)
    e.cylinder('mat_iron', (cx, cy, 36.5), (cx, cy, 38.5), .05, .02, 4, False)
    e.box('mat_iron', (cx - .5, cy - .03, 37.8), (cx + .5, cy + .03, 37.92), 1, 'xXyYzZ')
    # Nave running back from the tower.
    e.box('mat_stone', (cx - 5.5, cy + 3.4, 0), (cx + 5.5, cy + 25, 11), 3.0, 'xXyY')
    roof_along(e, cx - 5.5, cx + 5.5, cy + 3.4, cy + 25, 11, 1)
    e.tint = (1, 1, 1)


def yew(e, x, y, tall):
    e.tint = (.20, .27, .22)
    z, radius = 0.0, tall * .22
    e.cylinder('mat_wood', (x, y, 0), (x, y, 1.2), .25, .2, 5, False)
    for i in range(3):
        step = tall * .46
        e.cylinder('mat_stone', (x, y, z + .8), (x, y, z + .8 + step * 1.2), radius, radius * .22, 7, False, 2)
        z += step * .72
        radius *= .78
    e.tint = (1, 1, 1)


def warehouse_end(e):
    """Closes the street's southern end: a shut warehouse, so the view stops on a building and not a wall."""
    y = -38
    top = 8.2
    e.box('mat_brick', (-FACE, y - 1, 0), (FACE, y, top), 1.2, 'Y', collide=True)
    tile = 1.2
    e.quad('mat_brick', (-FACE, y, top), (FACE, y, top), (0, y, top + 3.8), (0, y, top + 3.8), [(0, 0), (FACE * 2 / tile, 0), (FACE / tile, 3.8 / tile), (FACE / tile, 3.8 / tile)], (0, 1, 0))
    e.box('mat_stone', (-FACE, y, 3.45), (FACE, y + .12, 3.65), 1.0, 'yYZ')
    e.box('mat_stone', (-FACE - .1, y, top - .1), (FACE + .1, y + .16, top + .1), 1.0, 'xXyYZ')
    e.box('mat_wood', (-1.5, y, KERB), (1.5, y + .08, 3.2), 1.0, 'Y')
    e.box('mat_stone', (-1.72, y, KERB), (-1.5, y + .14, 3.4), 1.0, 'xXY')
    e.box('mat_stone', (1.5, y, KERB), (1.72, y + .14, 3.4), 1.0, 'xXY')
    e.box('mat_stone', (-1.72, y, 3.2), (1.72, y + .14, 3.45), 1.0, 'YZ')
    e.box('mat_iron', (-.04, y + .08, KERB), (.04, y + .1, 3.2), 1.0, 'Y')
    for s in (-3.6, 0, 3.6):
        e.box('mat_wood', (s - .7, y, 4.6), (s + .7, y + .06, 6.9), 1.0, 'Y')
        e.box('mat_stone', (s - .82, y, 6.9), (s + .82, y + .14, 7.08), 1.0, 'YZ')
        e.box('mat_stone', (s - .8, y, 4.48), (s + .8, y + .14, 4.6), 1.0, 'YZ')


def st_ambrose_fence(e):
    y = 37.6
    x0, x1 = -FACE, FACE
    e.box('mat_stone', (x0, y - .2, 0), (x1, y + .2, .5), 1.2, 'xXyYZ')
    for i in range(int((x1 - x0) / .32)):
        x = x0 + .16 + i * .32
        e.cylinder('mat_iron', (x, y, .5), (x, y, 2.4 + (.14 if i % 2 else 0)), .016, .008, 3, False)
    for z in (.95, 2.2):
        e.box('mat_iron', (x0, y - .018, z), (x1, y + .018, z + .04), .4, 'yYZ')
    for x in (-1.2, 1.2):
        e.box('mat_stone', (x - .24, y - .24, 0), (x + .24, y + .24, 2.9), 1.0, 'xXyY')
        e.cylinder('mat_stone', (x, y, 2.9), (x, y, 3.4), .32, .02, 4, False)
    e.collider((x0 - 2, y - .2, 0), (x1 + 2, y + .2, 3))


def street(e, beyond=True):
    tile = 2.0
    y0, y1 = -LENGTH - 2, LENGTH + 3
    e.quad('mat_cobble', (-ROAD, y0, 0), (ROAD, y0, 0), (ROAD, y1, 0), (-ROAD, y1, 0), [(-ROAD / tile, y0 / tile), (ROAD / tile, y0 / tile), (ROAD / tile, y1 / tile), (-ROAD / tile, y1 / tile)], (0, 0, 1))
    for side in (-1, 1):
        x0, x1 = sorted((side * ROAD, side * FACE))
        e.box('mat_flagstone', (x0, y0, 0), (x1, y1, KERB), 1.6, 'Z')
        kerb_lo, kerb_hi = sorted((side * ROAD, side * (ROAD + .16)))
        e.box('mat_stone', (kerb_lo, y0, 0), (kerb_hi, y1, KERB + .002), 1.0, 'xXZ')
        e.box('mat_stone', (x0, y0, 0), (x1, y1, KERB), 1, '') 
        e.collider((x0, y0 - 2, 0), (x1, y1 + 2, KERB))
    # Ground everywhere, so nothing walkable can drop through the world.
    e.collider((-150, -150, -1), (150, 150, 0))
    for rail in (-1.5, -.55, .55, 1.5):   # the horse tram's two lines
        e.quad('mat_stone', (rail - .022, y0, .006), (rail + .022, y0, .006), (rail + .022, y1, .006), (rail - .022, y1, .006), [(0, 0), (.1, 0), (.1, 6), (0, 6)], (0, 0, 1))
    e.box('mat_flagstone', (ROAD + 1.8, 37.4, 0), (ROAD + 1.81, 37.41, .01), 1, '')
    # Beyond the fence: a ground plane under the church.
    if beyond:
        e.quad('mat_flagstone', (-30, 38, 0), (30, 38, 0), (30, 90, 0), (-30, 90, 0), [(-15, 19), (15, 19), (15, 45), (-15, 45)], (0, 0, 1))


def build():
    e = Env(MATERIALS)
    street(e)

    warm = (.96, .90, .86)
    cool = (.82, .86, .88)
    grey = (.72, .74, .76)
    terrace(e, 1, -38, -31, 3, 'mat_brick', 1.2, warm)
    terrace(e, 1, -31, -24, 2, 'mat_clapboard', 1.2, cool, gables=1, lean=.22)
    terrace(e, 1, -24, -11, 3, 'mat_brick', 1.2, (.86, .82, .80), shop=True, door_bay=2, sign=('mat_sign_chronicle', 1.4, 10.8))
    kovar_and_sons(e)
    terrace(e, 1, 11.5, 22, 3, 'mat_brick', 1.2, (.92, .84, .80), lean=.12)
    terrace(e, 1, 22, 38, 3, 'mat_clapboard', 1.2, grey, gables=2)

    terrace(e, -1, -38, -24, 3, 'mat_clapboard', 1.2, (.86, .90, .84), gables=2, lean=.18)
    terrace(e, -1, -24, -12, 3, 'mat_brick', 1.2, warm, shop=True, door_bay=1, sign=('mat_sign_pub', 1.0, 10.8))
    terrace(e, -1, -10.4, 2, 2, 'mat_clapboard', 1.2, (.78, .76, .72), gables=1, lean=.25)
    terrace(e, -1, 2, 14, 3, 'mat_brick', 1.2, (.86, .86, .84), gables=1)
    terrace(e, -1, 14, 25, 3, 'mat_brick', 1.2, (.82, .76, .72), shop=True, door_bay=1, lean=.1)
    terrace(e, -1, 25, 38, 2, 'mat_clapboard', 1.2, cool, gables=1, lean=.2)

    # Alley gap and the street's southern end.
    e.box('mat_flagstone', (-FACE - 7.5, -12, 0), (-FACE, -10.4, KERB), 1.6, 'Z', collide=True)
    e.box('mat_brick', (-FACE - 7.5, -12, 0), (-FACE - 7.3, -10.4, 7), 1.2, 'X', collide=True)
    warehouse_end(e)

    for y in (-23, -11.3, -4.5, 9.2, 20, 35):
        lamp(e, ROAD + .42, y)
    for y in (-25, -17, -1, 15, 30):
        lamp(e, -ROAD - .42, y)
    streetcar_stop(e)

    for x, y in ((-5.0, -18.6), (-5.0, -19.4), (4.9, -22.5), (-5.0, 11.2)):
        barrel(e, x, y)
    crate(e, 4.8, -21.4)
    crate(e, 4.9, -20.7, .55)
    crate(e, -4.9, 16.4)
    crate(e, -4.9, 16.4, .5, KERB + .7, False)

    st_ambrose_fence(e)
    church(e)
    for x, y, tall in ((-9, 46, 11), (11, 48, 13), (-13, 56, 14), (15, 60, 12), (-6, 42, 8), (9, 41, 7)):
        yew(e, x, y, tall)
    return e


def main():
    kit.reset_scene()
    textures = {
        'mat_brick': E.brick(), 'mat_clapboard': E.clapboard(), 'mat_slate': E.slate(), 'mat_cobble': E.cobble(),
        'mat_flagstone': E.flagstone(), 'mat_stone': E.stone(), 'mat_wood': E.wood(), 'mat_iron': E.iron(), 'mat_glass': E.glass(),
    }
    materials = []
    for name in MATERIALS:
        if name == 'mat_glow':
            image = materials[-1].node_tree.nodes['Image Texture'].image
        elif name in textures:
            image = E.save_rgb(f'env_{name[4:]}', textures[name])
        else:
            image = bpy.data.images.load(os.path.join(kit.TEXTURES, f'{name[4:]}.png'))
            image.pack()
        materials.append(E.plain_material(name, image))

    e = build()
    obj = e.finish('env_old_quarter', materials)
    print('TRIS env_old_quarter', sum(len(p.vertices) - 2 for p in obj.data.polygons), 'colliders', len(e.colliders), 'lights', len(lights))

    scene = bpy.context.scene
    world = bpy.data.worlds.new('dusk')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.30, .36, .46, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = 1.5
    scene.world = world
    for i, (location, energy, colour) in enumerate(lights):
        data = bpy.data.lights.new(f'gas_{i}', 'POINT')
        data.energy = energy * 7
        data.color = colour
        data.shadow_soft_size = .14
        light = bpy.data.objects.new(f'gas_{i}', data)
        light.location = location
        scene.collection.objects.link(light)

    os.makedirs(kit.EXPORTS, exist_ok=True)
    E.bake_lightmap(obj, 'lm_old_quarter', size=2048, samples=int(os.environ.get('BAKE_SAMPLES', 64)), exposure=.95)

    extras = e.collision_objects()
    extras.append(empty('SPAWN_player', (0, -30, 0), 0))
    extras.append(empty('INT_parlor_door', (FACE - .2, 1.75, KERB)))
    extras.append(empty('INT_garage_door', (FACE + .2, -7.75, KERB)))
    extras.append(empty('SPAWN_parked', (FACE + 3.9, -7.75, KERB)))
    extras.append(empty('INT_streetcar', (-.1, -31, 0)))
    extras.append(empty('INT_row', (3.3, -24, 0)))
    extras.extend(E.lamp_empties(e))
    kit.export(obj, 'env_old_quarter', extra=extras, baked=True)
    kit.save_blend('env_old_quarter')


if __name__ == '__main__':
    main()
