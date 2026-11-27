"""College Hill above the fog.

Ashcombe College from ashcombe_college_exterior.jpg: red brick and sandstone Collegiate Gothic, a clock tower with
turrets and a spire, the double stair to a pointed-arch door, and a forecourt with a round hedged garden behind
railings. Behind the college lies its green, modelled on Brown University's Main Green in Providence: lawns under
elms, crossing paths, a Georgian hall with a cupola facing the college across the grass (after University Hall), a
Doric temple front (after Manning Hall) and plain brick halls. The way in is a pair of iron gates off the street,
after the Van Wickle Gates.

Across the road the Ashcombe house stands in a walled garden with a conservatory, between neighbouring villas. At the
top of the line the street ends at a stone lookout over the city. Electric lamps, per GDD §6.

Nothing here shares a plane with anything else: a facing laid flush on a wall flickers as the camera moves.
"""
import math
import os
import random
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_old_quarter as Q
import district as D
import kit
from build_old_quarter import FACE, KERB, chimney, front_gable, lights, roof_along, street, terrace
from district import empty
from env import Env, Facade

MATERIALS = ['mat_sign_stop', 'mat_sign_tram', 'mat_sign_college', 'mat_brick', 'mat_clapboard', 'mat_slate', 'mat_cobble', 'mat_flagstone', 'mat_stone', 'mat_wood', 'mat_iron', 'mat_glass', 'mat_glow', 'mat_sign_clock', 'mat_grass', 'mat_hedge', 'mat_leaves', 'mat_bark']
ELECTRIC = (.82, .9, 1)
HOUSE_X = 15
RED = (1.6, .86, .68)        # The college's red brick.
SAND = (1.08, 1.0, .86)      # Its sandstone dressings.
GRAVEL = (1.15, 1.1, 1.0)
WHITE = (1.25, 1.22, 1.15)   # Painted trim and the temple's stone.

# The college, set back behind its forecourt.
FRONT = 17.5                 # Main front.
WING = 16.3                  # The gabled wings stand forward of it.
TOWER = 16.0                 # And the tower further still.
BACK = 29.5                  # Its garden front, on the green.
COLLEGE_Y = 21.0             # Half its length.
EAVES = 11.6
PASSAGE = (21.4, 25.2)       # The way through to the green, north of the college.
GREEN = (BACK, 69.5, -21.0, 25.2)
rng = random.Random(1898)


# ---------------------------------------------------------------- shared pieces

def place(e, build, quarter, offset):
    """Builds a piece facing -x at the origin in its own Env, turns it by `quarter` right angles and moves it to `offset`."""
    sub = Env(MATERIALS)
    first_light = len(lights)
    build(sub)
    turn = Matrix.Rotation(quarter * math.pi / 2, 3, 'Z')
    move = Vector(offset)
    base = len(e.verts)
    e.verts.extend(turn @ Vector(v) + move for v in sub.verts)
    e.faces.extend(tuple(i + base for i in face) for face in sub.faces)
    e.uvs.extend(sub.uvs)
    e.mats.extend(sub.mats)
    e.tints.extend(sub.tints)
    for lo, hi in sub.colliders:
        a, b = turn @ Vector(lo) + move, turn @ Vector(hi) + move
        e.collider((min(a.x, b.x), min(a.y, b.y), min(a.z, b.z)), (max(a.x, b.x), max(a.y, b.y), max(a.z, b.z)))
    e.lamps.extend(tuple(turn @ Vector(p) + move) for p in sub.lamps)
    for i in range(first_light, len(lights)):
        location, energy, colour = lights[i]
        lights[i] = (turn @ Vector(location) + move, energy, colour)


def electric_lamp(e, x, y, z=KERB, double=False):
    """Iron column, white glass globe. No flame in it, which is the point of it."""
    e.tint = (1, 1, 1)
    e.cylinder('mat_iron', (x, y, z), (x, y, z + .6), .13, .07, 8, False)
    e.cylinder('mat_iron', (x, y, z + .6), (x, y, z + 3.5), .05, .035, 8, False)
    heads = [(x - .45, y), (x + .45, y)] if double else [(x, y)]
    if double:
        e.cylinder('mat_iron', (x - .45, y, z + 3.4), (x + .45, y, z + 3.4), .02, .02, 4, False)
    for hx, hy in heads:
        e.cylinder('mat_glow', (hx, hy, z + 3.5), (hx, hy, z + 3.62), .1, .17, 8, False, .3)
        e.cylinder('mat_glow', (hx, hy, z + 3.62), (hx, hy, z + 3.9), .17, .1, 8, True, .3)
        lights.append((Vector((hx, hy, z + 3.7)), 150, ELECTRIC))
        e.lamps.append((hx, hy, z + 3.7))
    e.collider((x - .13, y - .13, 0), (x + .13, y + .13, 3.6))


def elm(e, x, y, tall=13.0, seed=0, tint=(1, 1, 1), detail=True):
    """An American elm: a straight trunk forking into a vase of limbs, each limb splitting again and again toward
    a wide crown. Late October, so the leaves hang in loose clumps at the ends and the branches show between them."""
    r = random.Random(seed)
    e.tint = (.82, .8, .78)
    fork = tall * .36
    e.cylinder('mat_bark', (x, y, -.05), (x, y, .6), .62, .44, 9, False, 1.5)
    e.cylinder('mat_bark', (x, y, .6), (x, y, fork), .44, .32, 9, False, 1.5)
    ends = []
    limbs = 5 if detail else 4
    for i in range(limbs):
        a = math.tau * i / limbs + r.uniform(-.3, .3)
        spread = tall * r.uniform(.2, .28)
        top = Vector((x + math.cos(a) * spread, y + math.sin(a) * spread, tall * r.uniform(.66, .76)))
        mid = Vector((x + math.cos(a) * spread * .4, y + math.sin(a) * spread * .4, fork + (top.z - fork) * .5))
        e.cylinder('mat_bark', (x, y, fork - .3), tuple(mid), .28, .19, 7, False, 1.2)
        e.cylinder('mat_bark', tuple(mid), tuple(top), .19, .11, 6, False, 1.2)
        # Each limb splits into branches arching out and over, the elm's fountain shape.
        for j in range(3 if detail else 2):
            b = a + r.uniform(-.9, .9)
            reach = tall * r.uniform(.14, .22)
            tip = top + Vector((math.cos(b) * reach, math.sin(b) * reach, tall * r.uniform(.08, .2)))
            e.cylinder('mat_bark', tuple(top), tuple(tip), .1, .04, 5, False, .8)
            ends.append(tip)
    e.tint = tint
    for tip in ends:
        if r.random() < (.85 if detail else .6):
            leaf_clump(e, tip + Vector((r.uniform(-.4, .4), r.uniform(-.4, .4), r.uniform(-.5, .1))), r.uniform(1.0, 1.6), r)
    e.tint = (1, 1, 1)
    e.collider((x - .5, y - .5, 0), (x + .5, y + .5, 4))


SPHERE = None


def puff():
    """A unit ball of 32 triangles: an octahedron split once and pushed out round."""
    global SPHERE
    if SPHERE is None:
        corners = [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((-1, 0, 0)), Vector((0, -1, 0))]
        tris = []
        for top in (Vector((0, 0, 1)), Vector((0, 0, -1))):
            for i in range(4):
                a, b = corners[i], corners[(i + 1) % 4]
                if top.z < 0:
                    a, b = b, a
                ab, bt, ta = ((a + b) / 2).normalized(), ((b + top) / 2).normalized(), ((top + a) / 2).normalized()
                tris += [(a, ab, ta), (ab, b, bt), (ta, bt, top), (ab, bt, ta)]
        SPHERE = tris
    return SPHERE


def leaf_clump(e, centre, size, r):
    """A soft, lumpy mass of leaves, a little flattened, every point nudged so no two are the same shape."""
    jitter = {}
    def at(v):
        key = (round(v.x, 3), round(v.y, 3), round(v.z, 3))
        if key not in jitter:
            jitter[key] = r.uniform(.78, 1.18)
        p = v * size * jitter[key]
        return centre + Vector((p.x, p.y, p.z * .72))
    for a, b, c in puff():
        pa, pb, pc = at(a), at(b), at(c)
        facing = (pa + pb + pc) / 3 - centre
        e.quad('mat_leaves', pa, pb, pc, pc, [(0, 0), (1, 0), (.5, 1), (.5, 1)], tuple(facing))


def hedge_line(e, a, b, tall=.9, thick=.55):
    e.tint = (1, 1, 1)
    (x0, y0), (x1, y1) = a, b
    lo = (min(x0, x1) - thick / 2, min(y0, y1) - thick / 2, 0)
    hi = (max(x0, x1) + thick / 2, max(y0, y1) + thick / 2, KERB + tall)
    e.box('mat_hedge', lo, hi, .8, 'xXyYZ', collide=True)


def hedge_ring(e, cx, cy, radius, tall=.9, gaps=(), steps=20):
    """A round clipped hedge, as round the garden in the college forecourt."""
    inner, outer = radius - .28, radius + .28
    z0, z1 = 0, KERB + tall
    for i in range(steps):
        a0, a1 = math.tau * i / steps, math.tau * (i + 1) / steps
        middle = (a0 + a1) / 2
        if any(abs(math.atan2(math.sin(middle - g), math.cos(middle - g))) < .25 for g in gaps):
            continue
        at = lambda a, r: (cx + math.cos(a) * r, cy + math.sin(a) * r)
        a, b, c, d = at(a0, inner), at(a1, inner), at(a1, outer), at(a0, outer)
        out = (math.cos(middle), math.sin(middle), 0)
        e.tint = (1, 1, 1)
        e.quad('mat_hedge', (*d, z0), (*c, z0), (*c, z1), (*d, z1), [(0, 0), (1, 0), (1, 1), (0, 1)], out)
        e.quad('mat_hedge', (*a, z0), (*b, z0), (*b, z1), (*a, z1), [(0, 0), (1, 0), (1, 1), (0, 1)], (-out[0], -out[1], 0))
        e.quad('mat_hedge', (*a, z1), (*b, z1), (*c, z1), (*d, z1), [(0, 0), (1, 0), (1, .5), (0, .5)], (0, 0, 1))
        mid = at(middle, radius)
        e.collider((mid[0] - .4, mid[1] - .4, 0), (mid[0] + .4, mid[1] + .4, 1))


def railing(e, x, y0, y1, tall=1.9):
    """Iron railings on a low stone kerb, along x = `x`."""
    e.tint = (.3, .3, .32)
    for i in range(int((y1 - y0) / .26)):
        y = y0 + .13 + i * .26
        e.cylinder('mat_iron', (x, y, KERB + .3), (x, y, KERB + tall + (.12 if i % 2 else 0)), .015, .008, 3, False)
    for z in (KERB + .5, KERB + tall - .2):
        e.box('mat_iron', (x - .02, y0, z), (x + .02, y1, z + .04), .4, 'xXZ')
    e.tint = SAND
    e.box('mat_stone', (x - .18, y0, 0), (x + .18, y1, KERB + .3), 1.2, 'xXZ')
    e.collider((x - .2, y0, 0), (x + .2, y1, 2))
    e.tint = (1, 1, 1)


def railing_x(e, y, x0, x1, tall=1.9):
    """The same, along y = `y`."""
    e.tint = (.3, .3, .32)
    for i in range(int((x1 - x0) / .26)):
        x = x0 + .13 + i * .26
        e.cylinder('mat_iron', (x, y, KERB + .3), (x, y, KERB + tall + (.12 if i % 2 else 0)), .015, .008, 3, False)
    for z in (KERB + .5, KERB + tall - .2):
        e.box('mat_iron', (x0, y - .02, z), (x1, y + .02, z + .04), .4, 'yYZ')
    e.tint = SAND
    e.box('mat_stone', (x0, y - .18, 0), (x1, y + .18, KERB + .3), 1.2, 'yYZ')
    e.collider((x0, y - .2, 0), (x1, y + .2, 2))
    e.tint = (1, 1, 1)


def pier(e, x, y, tall=2.8, lamp=False, wide=.32, brick=False):
    """A gate pier: brick or stone, a stone cap and, on the grander ones, a lamp."""
    e.tint = RED if brick else SAND
    e.box('mat_brick' if brick else 'mat_stone', (x - wide, y - wide, 0), (x + wide, y + wide, tall), 1.2, 'xXyY', collide=True)
    e.tint = SAND
    e.box('mat_stone', (x - wide - .08, y - wide - .08, tall), (x + wide + .08, y + wide + .08, tall + .22), 1.0, 'xXyYzZ')
    e.box('mat_stone', (x - wide * .6, y - wide * .6, tall + .22), (x + wide * .6, y + wide * .6, tall + .5), 1.0, 'xXyYZ')
    e.tint = (1, 1, 1)
    if lamp:
        e.cylinder('mat_glow', (x, y, tall + .5), (x, y, tall + .62), .1, .2, 8, False, .3)
        e.cylinder('mat_glow', (x, y, tall + .62), (x, y, tall + .98), .2, .1, 8, True, .3)
        lights.append((Vector((x, y, tall + .8)), 110, ELECTRIC))
        e.lamps.append((x, y, tall + .8))


def bench(e, x, y, along_x=True, back=1):
    """A park bench on a path or pavement at kerb height: wooden slats on cast-iron ends. `back` says which side its back is on."""
    start = len(e.verts)
    e.tint = (1, 1, 1)
    half = .8
    if along_x:
        for dx in (-half + .1, half - .1):
            e.box('mat_iron', (x + dx - .03, y - .22, 0), (x + dx + .03, y + .22, .44), .4, 'xXyYZ')
            e.box('mat_iron', (x + dx - .03, y + back * .14 - .05, .47), (x + dx + .03, y + back * .14 + .05, .85), .4, 'xXyYZ')
        e.box('mat_wood', (x - half, y - .22, .44), (x + half, y + .22, .48), .6, 'xXyYzZ')
        e.box('mat_wood', (x - half, y + back * .2 - .02, .56), (x + half, y + back * .2 + .02, .84), .6, 'xXyYzZ')
        e.collider((x - half, y - .22, 0), (x + half, y + .22, .5))
    else:
        for dy in (-half + .1, half - .1):
            e.box('mat_iron', (x - .22, y + dy - .03, 0), (x + .22, y + dy + .03, .44), .4, 'xXyYZ')
            e.box('mat_iron', (x + back * .14 - .05, y + dy - .03, .47), (x + back * .14 + .05, y + dy + .03, .85), .4, 'xXyYZ')
        e.box('mat_wood', (x - .22, y - half, .44), (x + .22, y + half, .48), .6, 'xXyYzZ')
        e.box('mat_wood', (x + back * .2 - .02, y - half, .56), (x + back * .2 + .02, y + half, .84), .6, 'xXyYzZ')
        e.collider((x - .22, y - half, 0), (x + .22, y + half, .5))
    for v in e.verts[start:]:
        v.z += KERB


def lawn(e, x0, x1, y0, y1, z=KERB + .04):
    """Grass set a little proud of the paths round it, so the two never share a plane."""
    e.tint = (1, 1, 1)
    e.box('mat_grass', (x0, y0, 0), (x1, y1, z), 3.0, 'xXyYZ')


def ground(e, x0, x1, y0, y1, tint=GRAVEL, z=KERB, material='mat_flagstone', tile=1.6):
    e.tint = tint
    e.box(material, (x0, y0, 0), (x1, y1, z), tile, 'Z')
    e.collider((x0, y0, 0), (x1, y1, z))
    e.tint = (1, 1, 1)


# ---------------------------------------------------------------- the college

def arch_top(s0, s1, z1):
    """Where a pointed window's opening has to reach: just over the point of its arch."""
    return z1 + (s1 - s0) / 2 * 1.1 + .02


def pointed(f, s0, s1, z0, z1, cell, depth=.24, trim='mat_stone', mullion=True):
    """A pointed Gothic window, set in an opening cut from z0 to `arch_top`: sandstone sill, jambs and hood, a mullion, glass."""
    e = f.env
    p = f.p
    t = f.tile
    half = (s1 - s0) / 2
    mid = s0 + half
    apex = z1 + half * 1.1
    top = arch_top(s0, s1, z1)
    f.recess(f.material, (s0, s1, z0, z1), depth)
    f.pane('mat_glass', (s0, s1, z0, z1), depth, cell)
    u0, u1 = cell / 4, (cell + 1) / 4
    # Glass in the point of the arch, and the wall either side of it, back up to the cut.
    e.quad('mat_glass', p(s0, z1, depth), p(s1, z1, depth), p(mid, apex, depth), p(mid, apex, depth), [(u0, .7), (u1, .7), ((u0 + u1) / 2, 1), ((u0 + u1) / 2, 1)], f.outward)
    e.quad(f.material, p(s0, z1), p(mid, apex), p(mid, top), p(s0, top), [(s0 / t, z1 / t), (mid / t, apex / t), (mid / t, top / t), (s0 / t, top / t)], f.outward)
    e.quad(f.material, p(mid, apex), p(s1, z1), p(s1, top), p(mid, top), [(mid / t, apex / t), (s1 / t, z1 / t), (s1 / t, top / t), (mid / t, top / t)], f.outward)
    for a, za, b, zb in ((s0, z1, mid, apex), (mid, apex, s1, z1)):
        e.quad(f.material, p(a, za), p(b, zb), p(b, zb, depth), p(a, za, depth), [(0, 0), (1, 0), (1, .2), (0, .2)], (0, 0, -1))
    before = e.tint
    e.tint = SAND
    f.block(trim, s0 - .12, s1 + .12, z0 - .1, z0, -.06, depth * .7, 1.0)
    f.block(trim, s0 - .12, s0, z0, z1, -.04, .02, 1.0)
    f.block(trim, s1, s1 + .12, z0, z1, -.04, .02, 1.0)
    for a, za, b, zb in ((s0 - .16, z1, mid, apex + .14), (mid, apex + .14, s1 + .16, z1)):
        e.quad(trim, p(a, za, -.06), p(b, zb, -.06), p(b, zb + .14, -.06), p(a, za + .14, -.06), [(0, 0), (1, 0), (1, .1), (0, .1)], f.outward)
    if mullion:
        f.block(trim, mid - .05, mid + .05, z0, z1 + half * .4, depth - .08, depth - .02, .6)
        f.block(trim, s0, s1, z0 + (z1 - z0) * .62, z0 + (z1 - z0) * .62 + .08, depth - .08, depth - .02, .6)
    e.tint = before


def arched_door(f, s0, s1, z0, z1, cut):
    """A pointed doorway with an oak door set deep in it, and the arch stepped back in sandstone. `cut` is the top of the wall's opening."""
    e = f.env
    p = f.p
    half = (s1 - s0) / 2
    mid = s0 + half
    apex = z1 + half * 1.1
    e.tint = SAND
    f.recess('mat_stone', (s0, s1, z0, z1), .7)
    e.tint = (.55, .4, .3)
    f.block('mat_wood', s0, s1, z0, z1, .66, .7, .8)
    e.quad('mat_wood', p(s0, z1, .68), p(s1, z1, .68), p(mid, apex, .68), p(mid, apex, .68), [(0, 0), (1, 0), (.5, .5), (.5, .5)], f.outward)
    for a, za, b, zb in ((s0, z1, mid, apex), (mid, apex, s1, z1)):
        e.quad('mat_stone', p(a, za), p(b, zb), p(b, zb, .68), p(a, za, .68), [(0, 0), (1, 0), (1, .5), (0, .5)], (0, 0, -1))
    e.tint = RED
    e.quad('mat_brick', p(s0, z1), p(mid, apex), p(mid, cut), p(s0, cut), [(0, 0), (1, 0), (1, .3), (0, .3)], f.outward)
    e.quad('mat_brick', p(mid, apex), p(s1, z1), p(s1, cut), p(mid, cut), [(0, 0), (1, 0), (1, .3), (0, .3)], f.outward)
    e.tint = SAND
    for k in range(3):
        w = .1 + k * .14
        d = -.04 * (k + 1)
        for a, za, b, zb in ((s0 - w, z1, mid, apex + w), (mid, apex + w, s1 + w, z1)):
            e.quad('mat_stone', p(a, za, d), p(b, zb, d), p(b, zb + .14, d), p(a, za + .14, d), [(0, 0), (1, 0), (1, .1), (0, .1)], f.outward)
        f.block('mat_stone', s0 - w - .14, s0 - w, z0, z1, d, 0, 1.0)
        f.block('mat_stone', s1 + w, s1 + w + .14, z0, z1, d, 0, 1.0)
    e.tint = (1, 1, 1)


def gothic_front(e, x, y0, y1, side, floors_at, bay=3.0, door=None, cells=None, buttresses=True):
    """One stretch of brick wall in storeys of pointed windows, with sandstone bands and buttresses between the bays."""
    e.tint = RED
    f = Facade(e, x, y0, y1, side, 'mat_brick', 1.2)
    width = y1 - y0
    bays = max(1, int(width / bay))
    step = width / bays
    openings = []
    windows = []
    for i in range(bays):
        mid = step * (i + .5)
        for z0, z1, w in floors_at:
            if door is not None and i == door and z0 < 2:
                continue
            half = w / 2
            openings.append((mid - half, mid + half, z0, arch_top(mid - half, mid + half, z1)))
            windows.append((mid - half, mid + half, z0, z1))
    door_at = None
    if door is not None:
        mid = step * (door + .5)
        door_at = (mid - 1.0, mid + 1.0, KERB, 3.2)
        openings.append((door_at[0], door_at[1], door_at[2], door_at[3] + 1.2))
    f.wall(0, EAVES, openings)
    for s0, s1, z0, z1 in windows:
        cell = (cells or (lambda: 2 if rng.random() < .35 else 0))()
        e.tint = RED
        pointed(f, s0, s1, z0, z1, cell)
    if door_at:
        arched_door(f, *door_at, door_at[3] + 1.2)
    e.tint = SAND
    f.block('mat_stone', 0, width, 0, .7, -.06, .0, 1.2)
    for z in (4.15, 7.95):
        f.block('mat_stone', -.02, width + .02, z, z + .2, -.08, .0, 1.2)
    f.block('mat_stone', -.04, width + .04, EAVES - .3, EAVES + .1, -.2, .02, 1.2)
    if buttresses:
        for i in range(1, bays):
            s = step * i
            e.tint = RED
            f.block('mat_brick', s - .22, s + .22, 0, EAVES - 1.5, -.42, .0, 1.2)
            e.tint = SAND
            f.block('mat_stone', s - .26, s + .26, EAVES - 1.5, EAVES - 1.2, -.46, .0, 1.0)
            f.block('mat_stone', s - .26, s + .26, 3.9, 4.1, -.5, .0, 1.0)
    e.tint = (1, 1, 1)
    return f


def gable_end(e, f, s0, s1, base, tall):
    """A steep brick gable on a wall, with a stone coping and a finial."""
    p = f.p
    t = f.tile
    mid = (s0 + s1) / 2
    e.tint = RED
    e.quad('mat_brick', p(s0, base), p(s1, base), p(mid, base + tall), p(mid, base + tall), [(s0 / t, base / t), (s1 / t, base / t), (mid / t, (base + tall) / t), (mid / t, (base + tall) / t)], f.outward)
    e.tint = SAND
    for a, b in ((s0 - .25, mid), (s1 + .25, mid)):
        e.quad('mat_stone', p(a, base - .1, -.12), p(b, base + tall + .25, -.12), p(b, base + tall + .25, .3), p(a, base - .1, .3), [(0, 0), (2, 0), (2, .3), (0, .3)], (0, 0, 1))
    e.cylinder('mat_stone', p(mid, base + tall + .2, 0), p(mid, base + tall + 1.1, 0), .12, .03, 6, False)
    e.tint = (1, 1, 1)


def roof_across(e, y0, y1, x_front, x_back, z):
    """A roof whose ridge runs back from the street, over a gabled wing."""
    span = y1 - y0
    rise = span / 2 * math.tan(Q.PITCH)
    mid = (y0 + y1) / 2
    over = .35
    drop = over * math.tan(Q.PITCH)
    slope = math.hypot(span / 2 + over, rise + drop)
    depth = abs(x_back - x_front)
    uv = [(0, 0), (depth / 1.7, 0), (depth / 1.7, slope / 1.7), (0, slope / 1.7)]
    e.tint = (.8, .8, .85)
    e.quad('mat_slate', (x_front - .3, y0 - over, z - drop), (x_back, y0 - over, z - drop), (x_back, mid, z + rise), (x_front - .3, mid, z + rise), uv, (0, -.6, 1))
    e.quad('mat_slate', (x_front - .3, y1 + over, z - drop), (x_back, y1 + over, z - drop), (x_back, mid, z + rise), (x_front - .3, mid, z + rise), uv, (0, .6, 1))
    e.tint = (1, 1, 1)


def turret(e, x, y, z0, z1, radius=.7):
    """An octagonal corner turret with a slate candle-snuffer cap and an iron finial."""
    e.tint = RED
    e.cylinder('mat_brick', (x, y, z0), (x, y, z1), radius, radius, 8, False, 1.2)
    e.tint = SAND
    e.cylinder('mat_stone', (x, y, z1), (x, y, z1 + .35), radius + .1, radius + .1, 8, True, 1.0)
    e.tint = (.8, .8, .85)
    e.cylinder('mat_slate', (x, y, z1 + .35), (x, y, z1 + 4.2), radius + .05, .02, 8, False, 1.0)
    e.tint = (.3, .3, .32)
    e.cylinder('mat_iron', (x, y, z1 + 4.1), (x, y, z1 + 5.0), .025, .01, 4, False)
    e.tint = (1, 1, 1)


def tower(e):
    """The clock tower: the entrance arch and the college's name at its foot, a great window, the clock, a belfry, turrets and a spire."""
    y0, y1 = -4.0, 4.0
    x = TOWER
    depth = 9.0
    tall = 24.0
    e.tint = RED
    f = Facade(e, x, y0, y1, 1, 'mat_brick', 1.2)
    door = (2.8, 5.2, 1.55, 4.4)
    door_cut = door[3] + 1.4
    great = (3.0, 5.0, 6.6, 10.2)
    belfry = [(1.6, 3.2, 20.6, 22.4), (4.8, 6.4, 20.6, 22.4)]
    f.wall(0, tall, [(door[0], door[1], door[2], door_cut), (great[0], great[1], great[2], arch_top(*great[:2], great[3])), *[(a, b, c, arch_top(a, b, d)) for a, b, c, d in belfry]])
    e.tint = RED
    pointed(f, *great, 0)
    for a, b, c, d in belfry:
        e.tint = RED
        pointed(f, a, b, c, d, 1, mullion=False)
    arched_door(f, *door, door_cut)
    # The college's name in the band over the arch, set out from the stone behind it.
    e.tint = SAND
    f.block('mat_stone', .3, 7.7, 5.2, 6.05, -.05, .0, 1.0)
    e.tint = (1, 1, 1)
    p = f.p
    e.quad('mat_sign_college', p(.5, 5.35, -.08), p(7.5, 5.35, -.08), p(7.5, 5.9, -.08), p(.5, 5.9, -.08), [(0, 0), (1, 0), (1, 1), (0, 1)], f.outward)
    e.tint = SAND
    for z in (11.8, 18.6, tall - .4):
        f.block('mat_stone', -.1, 8.1, z, z + .3, -.12, .0, 1.0)
    # The clock, in a stone frame.
    e.tint = (1, 1, 1)
    e.quad('mat_sign_clock', p(2.4, 14.2, -.08), p(5.6, 14.2, -.08), p(5.6, 17.4, -.08), p(2.4, 17.4, -.08), [(0, 0), (1, 0), (1, 1), (0, 1)], f.outward)
    e.tint = SAND
    f.block('mat_stone', 2.2, 5.8, 13.95, 14.2, -.12, .0, 1.0)
    f.block('mat_stone', 2.2, 5.8, 17.4, 17.65, -.12, .0, 1.0)
    f.block('mat_stone', 2.2, 2.4, 14.2, 17.4, -.12, .0, 1.0)
    f.block('mat_stone', 5.6, 5.8, 14.2, 17.4, -.12, .0, 1.0)
    # Sides and back, plain brick.
    e.tint = RED
    for y, facing in ((y0, 'y'), (y1, 'Y')):
        e.box('mat_brick', (x, y, 0), (x + depth, y, tall), 1.2, facing)
    e.box('mat_brick', (x + depth, y0, EAVES), (x + depth, y1, tall), 1.2, 'X')
    e.collider((x, y0, 0), (x + depth, y1, tall))
    for cx, cy in ((x - .1, y0 - .1), (x - .1, y1 + .1), (x + depth + .1, y0 - .1), (x + depth + .1, y1 + .1)):
        turret(e, cx, cy, tall - 6, tall + 1.2)
    # A parapet, then the spire.
    e.tint = SAND
    e.box('mat_stone', (x - .2, y0 - .2, tall), (x + depth + .2, y1 + .2, tall + .9), 1.0, 'xXyY')
    e.tint = (.8, .8, .85)
    cx, cy = x + depth / 2, 0
    rise = 11.0
    corners = [(x + .4, y0 + .4), (x + depth - .4, y0 + .4), (x + depth - .4, y1 - .4), (x + .4, y1 - .4)]
    tip = (cx, cy, tall + rise)
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        e.quad('mat_slate', (*a, tall + .4), (*b, tall + .4), tip, tip, [(0, 0), (3, 0), (1.5, 5), (1.5, 5)], ((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy, .4))
    e.tint = (.3, .3, .32)
    e.cylinder('mat_iron', tip, (cx, cy, tall + rise + 1.6), .04, .015, 4, False)
    e.cylinder('mat_iron', (cx - .35, cy, tall + rise + 1.1), (cx + .35, cy, tall + rise + 1.1), .015, .015, 4, False)
    e.tint = (1, 1, 1)


def stair(e, x, y, side):
    """One flight of the double stair, climbing along the front to the landing at the door."""
    for i in range(7):
        step = .2 * (i + 1)
        y0, y1 = sorted((y, y + side * (3.4 - i * .4)))
        e.tint = SAND
        e.box('mat_flagstone', (x - 2.2, y0, KERB), (x, y1, KERB + step), 1.2, 'xyYZ', collide=True)
    # An iron balustrade along the outer edge, falling with the steps.
    e.tint = (.25, .25, .27)
    far = y + side * 3.4
    e.cylinder('mat_iron', (x - 2.15, y, KERB + 1.4 + .95), (x - 2.15, far, KERB + .2 + .95), .03, .03, 6, False)
    for k in range(9):
        t = k / 8
        yy = y + side * 3.4 * t
        zz = KERB + 1.4 - 1.2 * t
        e.cylinder('mat_iron', (x - 2.15, yy, zz), (x - 2.15, yy, zz + .95), .014, .014, 4, False)
    e.tint = SAND
    e.box('mat_stone', (x - 2.35, far - .2, 0), (x - 1.95, far + .2, 1.1), 1.0, 'xXyYZ', collide=True)
    e.tint = (1, 1, 1)


def college(e):
    floors = [(1.4, 3.3, 1.3), (5.0, 7.3, 1.3), (8.6, 10.3, 1.1)]
    gothic_front(e, FRONT, -15.0, -4.0, 1, floors)
    gothic_front(e, FRONT, 4.0, 15.0, 1, floors)
    for y0, y1 in ((-COLLEGE_Y, -15.0), (15.0, COLLEGE_Y)):
        f = gothic_front(e, WING, y0, y1, 1, [(1.4, 3.3, 1.2), (5.0, 9.6, 2.4)], bay=6.0, buttresses=False)
        gable_end(e, f, 0, y1 - y0, EAVES, 6.2)
        roof_across(e, y0, y1, WING, BACK, EAVES)
        # Short returns where the wing stands forward of the main front.
        e.tint = RED
        inner = y1 if y0 < 0 else y0
        e.box('mat_brick', (WING, inner, 0), (FRONT, inner, EAVES), 1.2, 'Y' if y0 < 0 else 'y')
        e.tint = (1, 1, 1)
        e.collider((WING, y0, 0), (BACK, y1, EAVES))
        outer = y0 if y0 < 0 else y1
        turret(e, WING - .1, outer, EAVES - 2, EAVES + 4.5, .55)
    # The ends of the building, facing the passages north and south.
    e.tint = RED
    for y, facing in ((-COLLEGE_Y, 'y'), (COLLEGE_Y, 'Y')):
        e.box('mat_brick', (WING, y, 0), (BACK, y, EAVES), 1.2, facing)
    e.tint = (1, 1, 1)
    e.collider((FRONT, -15, 0), (BACK, 15, EAVES))
    # The long roof over the main range, with dormers, chimneys and iron cresting.
    e.tint = (.8, .8, .85)
    ridge_x, ridge_z = roof_along(e, FRONT, BACK, -15.0, 15.0, EAVES, 1)
    for y in (-11.5, -7.5, 7.5, 11.5):
        f = Facade(e, FRONT + .9, y - 1, y + 1, 1, 'mat_brick', 1.2)
        e.tint = RED
        front_gable(e, f, 1.0, 1.6, EAVES + .4, 2.2, 0, 'mat_brick')
    for y in (-13.5, 13.5):
        e.tint = RED
        chimney(e, ridge_x + 1.5, y, ridge_z, 2.2)
    e.tint = (.25, .25, .27)
    e.box('mat_iron', (ridge_x - .02, -15, ridge_z + .08), (ridge_x + .02, 15, ridge_z + .11), .4, 'xXZ')
    for i in range(60):
        y = -15 + .5 * i
        e.cylinder('mat_iron', (ridge_x, y, ridge_z + .1), (ridge_x, y, ridge_z + .45), .012, .004, 3, False)
    e.tint = (1, 1, 1)
    tower(e)
    # The double stair up to the landing before the door.
    e.tint = SAND
    e.box('mat_flagstone', (TOWER - 2.2, -1.6, KERB), (TOWER, 1.6, 1.55), 1.2, 'xyYZ', collide=True)
    e.tint = (.25, .2, .18)
    e.box('mat_wood', (TOWER - 2.25, -.6, KERB), (TOWER - 2.24, .6, 1.2), .8, 'x')
    e.tint = (1, 1, 1)
    stair(e, TOWER, -1.6, -1)
    stair(e, TOWER, 1.6, 1)
    # The garden front, on the green: the same windows, no stair, a plain door.
    gothic_front(e, BACK, -COLLEGE_Y, COLLEGE_Y, -1, floors, bay=3.5, door=6)


def forecourt(e):
    """The front garden behind the railings: a carriage drive round a hedged circle, lawns, and two elms."""
    ground(e, FACE, FRONT, -COLLEGE_Y, COLLEGE_Y)
    cx, cy = 10.6, 0
    e.tint = (1, 1, 1)
    e.cylinder('mat_grass', (cx, cy, 0), (cx, cy, KERB + .05), 2.62, 2.62, 20, True, 3.0)
    hedge_ring(e, cx, cy, 2.9, gaps=(math.pi,))
    e.tint = SAND
    e.cylinder('mat_stone', (cx, cy, 0), (cx, cy, KERB + .5), 1.0, 1.1, 14, True)
    e.cylinder('mat_stone', (cx, cy, KERB + .5), (cx, cy, KERB + 1.3), .18, .22, 8, False)
    e.cylinder('mat_stone', (cx, cy, KERB + 1.3), (cx, cy, KERB + 1.55), .5, .3, 10, True)
    e.collider((cx - 1.1, cy - 1.1, 0), (cx + 1.1, cy + 1.1, 1.6))
    e.tint = (1, 1, 1)
    for y0, y1 in ((-COLLEGE_Y + .8, -8.0), (8.0, COLLEGE_Y - .8)):
        lawn(e, 6.4, WING - 1.2, y0, y1)
        hedge_line(e, (6.4, y0), (WING - 1.2, y0), .55, .4)
        hedge_line(e, (6.4, y1), (WING - 1.2, y1), .55, .4)
        hedge_line(e, (6.4, y0), (6.4, y1), .55, .4)
    elm(e, 9.0, -15.5, 12.0, 3, (.95, .92, .8))
    elm(e, 9.5, 15.0, 12.5, 4, (1.0, .85, .7))
    # The railings along the street, with the drive's two gateways and a gate for walkers.
    gates = [(-7.0, -3.4), (-1.0, 1.0), (3.4, 7.0)]
    edges = [-COLLEGE_Y, *[v for g in gates for v in g], COLLEGE_Y]
    for a, b in zip(edges[::2], edges[1::2]):
        railing(e, FACE + .25, a, b)
    for a, b in gates:
        pier(e, FACE + .25, a, 2.6, lamp=True, brick=True)
        pier(e, FACE + .25, b, 2.6, lamp=True, brick=True)
    railing_x(e, -COLLEGE_Y - .1, FACE + .6, WING)
    railing_x(e, COLLEGE_Y + .1, FACE + .6, WING)


def passage(e):
    """The way through to the green: tall brick piers and iron gates standing open, after the Van Wickle Gates."""
    y0, y1 = PASSAGE
    ground(e, FACE, BACK, COLLEGE_Y, y1)
    ground(e, WING, BACK, -COLLEGE_Y - .6, -COLLEGE_Y)
    mid = (y0 + y1) / 2
    for y in (y0 + .3, y1 - .3):
        pier(e, FACE + .3, y, 4.2, lamp=True, wide=.45, brick=True)
    e.tint = (.22, .22, .24)
    for y in (y0 + .82, y1 - .82):
        for i in range(8):
            x = FACE + .8 + i * .22
            e.cylinder('mat_iron', (x, y, KERB), (x, y, KERB + 3.1 + .25 * math.sin(i / 7 * math.pi)), .016, .01, 3, False)
        e.box('mat_iron', (FACE + .75, y - .02, KERB + .4), (FACE + 2.4, y + .02, KERB + .46), .4, 'yYZ')
        e.box('mat_iron', (FACE + .75, y - .02, KERB + 2.6), (FACE + 2.4, y + .02, KERB + 2.66), .4, 'yYZ')
    r = (y1 - y0) / 2 - .3
    for k in range(12):
        a0, a1 = math.pi * k / 12, math.pi * (k + 1) / 12
        e.cylinder('mat_iron', (FACE + .3, mid - math.cos(a0) * r, 4.75 + math.sin(a0)), (FACE + .3, mid - math.cos(a1) * r, 4.75 + math.sin(a1)), .03, .03, 4, False)
    e.tint = RED
    e.box('mat_brick', (FACE + .75, y1 + .05, 0), (BACK - .05, y1 + .45, 3.0), 1.2, 'xXyYZ', collide=True)
    e.box('mat_brick', (FACE + .75, -COLLEGE_Y - .6, 0), (BACK - .05, -COLLEGE_Y - .2, 3.0), 1.2, 'xXyYZ', collide=True)
    e.tint = SAND
    e.box('mat_stone', (FACE + .75, y1, 3.0), (BACK - .05, y1 + .5, 3.2), 1.0, 'xXyYzZ')
    e.tint = (1, 1, 1)


# ---------------------------------------------------------------- the green

def georgian(width, floors, tint, door_bay, pavilion=False, cupola=False):
    """A Georgian hall in red brick with white trim, built facing -x at x = 0. University Hall when it has its pavilion and cupola."""
    def build(e):
        terrace(e, 1, 0, width, floors, 'mat_brick', 1.2, tint, door_bay=door_bay, depth=12, face=0)
        top = 3.3 + (floors - 1) * 2.95
        mid = width / 2
        if pavilion:
            # A pedimented centre stepped forward, its own windows on it.
            e.tint = tint
            f = Facade(e, -.6, mid - 4.2, mid + 4.2, 1, 'mat_brick', 1.2)
            rows = [(3.3 + k * 2.95 + .85, 3.3 + k * 2.95 + 2.5) for k in range(floors - 1)]
            openings = [(s - .5, s + .5, a, b) for a, b in rows for s in (1.4, 4.2, 7.0)]
            openings.append((3.3, 5.1, KERB, 3.3))
            f.wall(0, top, openings)
            for o in openings[:-1]:
                f.window(o, 0 if rng.random() < .7 else 2, 'mat_stone')
            e.box('mat_brick', (-.6, mid - 4.2, 0), (0, mid - 4.2, top), 1.2, 'y')
            e.box('mat_brick', (-.6, mid + 4.2, 0), (0, mid + 4.2, top), 1.2, 'Y')
            e.collider((-.6, mid - 4.2, 0), (0, mid + 4.2, top))
            e.tint = WHITE
            e.box('mat_stone', (-.75, mid - 4.6, top - .1), (-.55, mid + 4.6, top + .12), 1.0, 'xyYzZ')
            e.quad('mat_stone', (-.66, mid - 4.4, top + .12), (-.66, mid + 4.4, top + .12), (-.66, mid, top + 2.6), (-.66, mid, top + 2.6), [(0, 0), (4, 0), (2, 1.3), (2, 1.3)], (-1, 0, 0))
            for a, b in ((mid - 4.6, mid), (mid + 4.6, mid)):
                e.quad('mat_stone', (-.8, a, top + .1), (-.8, b, top + 2.75), (.2, b, top + 2.75), (.2, a, top + .1), [(0, 0), (3, 0), (3, .3), (0, .3)], (0, 0, 1))
            e.tint = (1, 1, 1)
            e.cylinder('mat_glass', (-.68, mid, top + 1.1), (-.7, mid, top + 1.1), .45, .45, 12, True)
            # The door: white pilasters and a cornice, the door itself deep in shadow.
            e.tint = (.35, .26, .2)
            f.recess('mat_brick', (3.3, 5.1, KERB, 3.3), .3)
            f.block('mat_wood', 3.3, 5.1, KERB, 3.3, .28, .3, .8)
            e.tint = WHITE
            for y in (mid - 1.15, mid + 1.15):
                e.box('mat_stone', (-.8, y - .18, KERB), (-.62, y + .18, 3.3), 1.0, 'xyYZ')
            e.box('mat_stone', (-.84, mid - 1.45, 3.3), (-.62, mid + 1.45, 3.58), 1.0, 'xyYzZ')
            e.tint = (1, 1, 1)
        if cupola:
            # The belfry on the ridge: a square base, an octagonal drum with louvres, a dome and a vane.
            rz = top + 6.0 * math.tan(Q.PITCH)
            cx, cy = 6.0, mid
            e.tint = WHITE
            e.box('mat_wood', (cx - 1.4, cy - 1.4, rz - 1.5), (cx + 1.4, cy + 1.4, rz + .6), 1.0, 'xXyYZ')
            e.cylinder('mat_wood', (cx, cy, rz + .6), (cx, cy, rz + 2.8), 1.1, 1.1, 8, False, 1.0)
            e.tint = (.3, .28, .26)
            for i in range(8):
                a = math.tau * (i + .5) / 8
                px, py = cx + math.cos(a) * 1.13, cy + math.sin(a) * 1.13
                dx, dy = -math.sin(a) * .25, math.cos(a) * .25
                e.quad('mat_wood', (px + dx, py + dy, rz + 1.0), (px - dx, py - dy, rz + 1.0), (px - dx, py - dy, rz + 2.4), (px + dx, py + dy, rz + 2.4), [(0, 0), (1, 0), (1, 1), (0, 1)], (math.cos(a), math.sin(a), 0))
            e.tint = WHITE
            e.cylinder('mat_wood', (cx, cy, rz + 2.8), (cx, cy, rz + 3.0), 1.3, 1.3, 8, True, 1.0)
            e.tint = (.55, .62, .55)
            e.cylinder('mat_slate', (cx, cy, rz + 3.0), (cx, cy, rz + 3.9), 1.05, .55, 10, False, 1.0)
            e.cylinder('mat_slate', (cx, cy, rz + 3.9), (cx, cy, rz + 4.4), .55, .05, 10, False, 1.0)
            e.tint = (.25, .25, .27)
            e.cylinder('mat_iron', (cx, cy, rz + 4.3), (cx, cy, rz + 5.6), .03, .012, 4, False)
            e.cylinder('mat_iron', (cx, cy - .5, rz + 5.2), (cx, cy + .5, rz + 5.2), .015, .015, 4, False)
            e.tint = (1, 1, 1)
    return build


def temple(e):
    """A Doric temple front, after Manning Hall: four columns on a stepped base, a plain frieze and a low pediment, all in white. Built facing -x."""
    width, depth, tall = 12.0, 16.0, 9.0
    e.tint = WHITE
    e.box('mat_stone', (0, 0, 0), (depth, width, 1.2), 1.4, 'xyYZ', collide=True)
    for i in range(4):
        e.box('mat_stone', (-1.6 + i * .4, .2, 0), (-1.2 + i * .4, width - .2, 1.2 - i * .3), 1.4, 'xyYZ', collide=True)
    e.box('mat_stone', (2.2, .3, 1.2), (depth, width - .3, tall), 1.4, 'xyY', collide=True)
    for i in range(4):
        y = 1.2 + i * (width - 2.4) / 3
        e.cylinder('mat_stone', (.6, y, 1.2), (.6, y, tall - .3), .55, .46, 16, False, 1.4)
        e.box('mat_stone', (-.05, y - .7, tall - .3), (1.25, y + .7, tall - .02), 1.0, 'xXyYzZ')
        e.collider((.1, y - .6, 0), (1.1, y + .6, tall))
    e.box('mat_stone', (-.1, -.1, tall), (depth, width + .1, tall + 1.4), 1.4, 'xyYzZ')
    rise = 2.4
    e.quad('mat_stone', (-.12, -.2, tall + 1.4), (-.12, width + .2, tall + 1.4), (-.12, width / 2, tall + 1.4 + rise), (-.12, width / 2, tall + 1.4 + rise), [(0, 0), (6, 0), (3, 1.2), (3, 1.2)], (-1, 0, 0))
    e.tint = (.8, .8, .85)
    for a in (-.3, width + .3):
        e.quad('mat_slate', (-.3, a, tall + 1.36), (depth, a, tall + 1.36), (depth, width / 2, tall + 1.4 + rise), (-.3, width / 2, tall + 1.4 + rise), [(0, 0), (8, 0), (8, 3), (0, 3)], (0, -.5 if a < 1 else .5, 1))
    e.tint = (.45, .34, .26)
    e.box('mat_wood', (2.16, width / 2 - 1.1, 1.2), (2.18, width / 2 + 1.1, 5.2), .8, 'x')
    e.tint = (1, 1, 1)


def green(e):
    """The college green: lawns crossed by paths, elms, benches, electric lamps, and a sundial where the paths meet."""
    x0, x1, y0, y1 = GREEN
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    ground(e, x0, x1, y0, y1, GRAVEL, KERB)
    lawn(e, x0 + 3, mx - 1.4, y0 + 3, my - 1.4)
    lawn(e, mx + 1.4, x1 - 3, y0 + 3, my - 1.4)
    lawn(e, x0 + 3, mx - 1.4, my + 1.4, y1 - 3)
    lawn(e, mx + 1.4, x1 - 3, my + 1.4, y1 - 3)
    e.tint = SAND
    e.cylinder('mat_stone', (mx, my, 0), (mx, my, KERB + .3), .7, .7, 12, True)
    e.cylinder('mat_stone', (mx, my, KERB + .3), (mx, my, KERB + 1.1), .22, .26, 8, False)
    e.cylinder('mat_stone', (mx, my, KERB + 1.1), (mx, my, KERB + 1.2), .45, .45, 12, True)
    e.tint = (.55, .42, .25)
    e.quad('mat_iron', (mx - .3, my, KERB + 1.2), (mx + .3, my, KERB + 1.2), (mx - .2, my, KERB + 1.55), (mx - .2, my, KERB + 1.55), [(0, 0), (1, 0), (0, 1), (0, 1)], (0, 1, 0))
    e.quad('mat_iron', (mx + .3, my, KERB + 1.2), (mx - .3, my, KERB + 1.2), (mx - .2, my, KERB + 1.55), (mx - .2, my, KERB + 1.55), [(0, 0), (1, 0), (0, 1), (0, 1)], (0, -1, 0))
    e.tint = (1, 1, 1)
    e.collider((mx - .7, my - .7, 0), (mx + .7, my + .7, 1.2))
    tints = [(1.0, .9, .7), (.95, .82, .62), (1.05, .95, .75), (.9, .85, .7)]
    for i, (x, y) in enumerate(((36, -14), (43, -6), (36, 9), (42, 17), (57, -15), (63, -7), (57, 10), (64, 18), (46, -16), (53, 19))):
        elm(e, x, y, 13 + (i % 3), 10 + i, tints[i % 4])
    path0, path1 = my - 1.4, my + 1.4
    for x, y, along, back in ((44, path0 - .35, True, -1), (55, path0 - .35, True, -1), (44, path1 + .35, True, 1), (55, path1 + .35, True, 1), (mx - 1.75, -8, False, -1), (mx + 1.75, 12, False, 1)):
        bench(e, x, y, along, back)
    for x, y in ((x0 + 6, path0 - .3), (x1 - 6, path1 + .3), (mx - 1.7, y0 + 5), (mx + 1.7, y1 - 5)):
        electric_lamp(e, x, y, KERB, double=True)


def green_buildings(e):
    """The halls round the green, each built facing -x and turned into place."""
    x0, x1, y0, y1 = GREEN
    width = x1 - x0
    my = (y0 + y1) / 2
    # North: a plain four-storey hall of rooms, facing south across the grass.
    place(e, georgian(width, 4, (1.2, .78, .66), door_bay=6), 1, (x1, y1, 0))
    # East: University Hall, facing the college across the green, with lower wings to the corners.
    place(e, georgian(30.0, 4, (1.22, .76, .62), door_bay=99, pavilion=True, cupola=True), 0, (x1, my - 15, 0))
    place(e, georgian(y1 - (my + 15) - .3, 2, (1.1, .74, .62), door_bay=99), 0, (x1 + .3, my + 15 + .15, 0))
    place(e, georgian((my - 15) - y0 - .3, 2, (1.1, .74, .62), door_bay=99), 0, (x1 + .3, y0 + .15, 0))
    # South: the temple between two brick halls, facing north.
    mid = (x0 + x1) / 2
    place(e, temple, -1, (mid - 6, y0, 0))
    place(e, georgian(mid - 6.3 - x0, 3, (1.18, .8, .68), door_bay=2), -1, (x0, y0, 0))
    place(e, georgian(x1 - (mid + 6.3), 3, (1.15, .76, .64), door_bay=2), -1, (mid + 6.3, y0, 0))


# ---------------------------------------------------------------- across the road

def house(e):
    """The Ashcombe house: stone, deep-set, and a good way back from the road, behind lawns and two elms."""
    terrace(e, -1, -15, 15, 3, 'mat_stone', 1.8, (.96, .94, .9), depth=11, face=HOUSE_X, door_bay=2)
    e.tint = (.9, .9, .9)
    for y in (-2.4, -.9, .9, 2.4):
        e.cylinder('mat_stone', (-HOUSE_X + 2.4, y, KERB), (-HOUSE_X + 2.4, y, 4.4), .26, .2, 10, False, 1.6)
    e.box('mat_stone', (-HOUSE_X - .02, -3, 4.4), (-HOUSE_X + 2.8, 3, 5), 1.6, 'XyYzZ')
    for i in range(3):
        e.box('mat_flagstone', (-HOUSE_X - .02, -3 - .3 * (2 - i), KERB), (-HOUSE_X + 3.6 - i * .4, 3 + .3 * (2 - i), KERB + .17 * (i + 1)), 1.4, 'XyYZ', collide=True)
    e.box('mat_flagstone', (-HOUSE_X, -40, 0), (-FACE, 42, KERB), 1.6, 'Z', collide=True)
    for y0, y1 in ((-16, -4.5), (4.5, 16)):
        lawn(e, -HOUSE_X + 1.2, -FACE - 1.2, y0, y1)
    e.tint = (.3, .3, .32)
    for y in [v * .55 for v in range(-44, 44)]:
        if abs(y) < 2.2:
            continue
        e.cylinder('mat_iron', (-FACE - .1, y, KERB), (-FACE - .1, y, KERB + 1.9), .016, .012, 3, False)
    e.box('mat_iron', (-FACE - .12, -24.2, KERB + 1.6), (-FACE - .08, -2.2, KERB + 1.66), .4, 'xXzZ')
    e.box('mat_iron', (-FACE - .12, 2.2, KERB + 1.6), (-FACE - .08, 24.2, KERB + 1.66), .4, 'xXzZ')
    e.tint = (.8, .8, .78)
    for y in (-2.35, 2.35):
        e.box('mat_stone', (-FACE - .3, y - .25, 0), (-FACE + .1, y + .25, 2.7), 1.2, 'xXyYZ', collide=True)
    e.tint = (1, 1, 1)
    e.collider((-FACE - .15, -24.2, 0), (-FACE - .05, -2.2, 2))
    e.collider((-FACE - .15, 2.2, 0), (-FACE - .05, 24.2, 2))
    e.collider((-HOUSE_X, 15, 0), (-FACE - .15, 15.2, 3))
    e.collider((-HOUSE_X, -15.2, 0), (-FACE - .15, -15, 3))
    elm(e, -10.5, -10.5, 11.5, 21, (.95, .85, .65))
    elm(e, -10.5, 11, 12.5, 22, (1.0, .9, .7))


def house_garden(e):
    """Behind the house: a walled garden, a glass conservatory and the trees over the wall."""
    back = -HOUSE_X - 11
    far = -50.0
    ground(e, far, back, -24.2, 24.2, (.9, .9, .85))
    lawn(e, far + 3, back - 13, -20, -3)
    lawn(e, far + 3, back - 13, 3, 20)
    e.tint = RED
    for y in (-24.2, 24.2):
        e.box('mat_brick', (far, y - .2, 0), (-FACE - .2, y + .2, 2.8), 1.2, 'xXyYZ', collide=True)
    e.box('mat_brick', (far - .4, -24.4, 0), (far, 24.4, 2.8), 1.2, 'xXyYZ', collide=True)
    e.tint = (1, 1, 1)
    cx0, cx1, cy0, cy1 = back - 12, back - .2, -5.0, 5.0
    e.tint = WHITE
    e.box('mat_stone', (cx0, cy0, 0), (cx1, cy1, .7), 1.0, 'xyYZ', collide=True)
    for x in [cx0 + i * 1.18 for i in range(11)]:
        e.box('mat_iron', (x - .04, cy0 - .04, .7), (x + .04, cy0 - .01, 3.2), .4, 'xXyY')
        e.box('mat_iron', (x - .04, cy1 + .01, .7), (x + .04, cy1 + .04, 3.2), .4, 'xXyY')
    e.tint = (1, 1, 1)
    for y, f in ((cy0, -1), (cy1, 1)):
        e.quad('mat_glass', (cx0, y, .7), (cx1, y, .7), (cx1, y, 3.2), (cx0, y, 3.2), [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (0, f, 0))
    e.quad('mat_glass', (cx0, cy0, .7), (cx0, cy1, .7), (cx0, cy1, 3.2), (cx0, cy0, 3.2), [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (-1, 0, 0))
    arc = [(cy0 + (cy1 - cy0) * (1 - math.cos(a)) / 2, 3.2 + math.sin(a) * 1.8) for a in [i * math.pi / 8 for i in range(9)]]
    for (ya, za), (yb, zb) in zip(arc, arc[1:]):
        e.quad('mat_glass', (cx0, ya, za), (cx1, ya, za), (cx1, yb, zb), (cx0, yb, zb), [(.26, 0), (.49, 0), (.49, .3), (.26, .3)], (0, (ya + yb) / 2 - (cy0 + cy1) / 2, 1))
    e.collider((cx0, cy0, 0), (cx1, cy1, 3.2))
    for i, y in enumerate((-16, 14)):
        elm(e, far + 4, y, 13 + i % 2, 30 + i, (.9, .82, .6), False)
    elm(e, back - 18, -15, 11, 40, (1.0, .9, .7))
    elm(e, back - 18, 15, 12, 41, (.95, .85, .62))


def villas(e):
    """Neighbours either side of the Ashcombes: stone villas behind lawns and railings."""
    for y0, y1, tint in ((25.0, 37.5, (.9, .88, .84)), (-37.5, -25.0, (.86, .84, .8))):
        terrace(e, -1, y0, y1, 3, 'mat_stone', 1.8, tint, depth=10, face=11.5, door_bay=1, gables=1)
        lawn(e, -11.3, -FACE - .8, y0 + .5, y1 - .5)
    railing(e, -FACE - .2, 24.8, 37.8)
    railing(e, -FACE - .2, -37.8, -24.8)
    # Walls closing the gaps behind and beyond the villas.
    e.tint = RED
    for y in (37.9, -37.9):
        e.box('mat_brick', (-50, y - .2, 0), (-FACE - .4, y + .2, 2.8), 1.2, 'xXyYZ', collide=True)
    e.tint = (1, 1, 1)


def lookout(e):
    """The top of the line: the street ends at a stone balustrade, and below it the hill falls away into the city's fog."""
    y = 40.0
    e.tint = SAND
    e.box('mat_stone', (-FACE - 1, y - .3, 0), (FACE + 1, y + .3, .35), 1.2, 'xXyYZ')
    for i in range(int((2 * FACE + 2) / .32)):
        x = -FACE - .84 + i * .32
        e.cylinder('mat_stone', (x, y, .35), (x, y, .62), .07, .1, 6, False)
        e.cylinder('mat_stone', (x, y, .62), (x, y, .92), .1, .06, 6, False)
    e.box('mat_stone', (-FACE - 1, y - .25, .92), (FACE + 1, y + .25, 1.08), 1.2, 'xXyYzZ')
    for x in (-FACE - .8, -2.0, 2.0, FACE + .8):
        e.box('mat_stone', (x - .3, y - .32, 0), (x + .3, y + .32, 1.3), 1.0, 'xXyYZ')
        e.cylinder('mat_stone', (x, y, 1.3), (x, y, 1.75), .26, .12, 8, True)
    e.collider((-FACE - 1.2, y - .3, 0), (FACE + 1.2, y + .3, 3))
    e.tint = RED
    for x0, x1 in ((-FACE - 1, -FACE - .02), (FACE + .02, FACE + 1)):
        e.box('mat_brick', (x0, 38.2, 0), (x1, y - .32, 2.0), 1.2, 'xXyYZ', collide=True)
    e.tint = (1, 1, 1)
    bench(e, -3.6, y - 1.2, True, 1)
    bench(e, 3.6, y - 1.2, True, 1)
    # The hillside falling away, with trees whose tops show above the balustrade.
    e.tint = (.9, .9, .85)
    steps = [(y + .35, -.02), (y + 6, -2.5), (y + 18, -9), (y + 40, -18), (y + 80, -26)]
    for (ya, za), (yb, zb) in zip(steps, steps[1:]):
        e.quad('mat_grass', (-60, ya, za), (60, ya, za), (60, yb, zb), (-60, yb, zb), [(-20, ya / 3), (20, ya / 3), (20, yb / 3), (-20, yb / 3)], (0, 0, 1))
    e.tint = (1, 1, 1)
    for i, (x, yy, z) in enumerate(((-8, 46, -3.5), (6, 47, -3.9), (-14, 53, -6.5), (12, 54, -7.0))):
        elm_on(e, x, yy, z, 11 + i % 3, 60 + i, detail=False)
    # Roofs of the town below, going into the fog.
    for i in range(14):
        x = -50 + i * 7.5 + rng.uniform(-1.5, 1.5)
        yy = 70 + rng.uniform(0, 30)
        base = -20 + (yy - 70) * -.15
        tall = rng.uniform(6, 12)
        e.tint = (.7, .7, .72)
        e.box('mat_brick', (x, yy, base), (x + 6, yy + 6, base + tall), 2.0, 'xXyY')
        e.tint = (.6, .6, .65)
        e.quad('mat_slate', (x - .2, yy - .2, base + tall), (x + 6.2, yy - .2, base + tall), (x + 6.2, yy + 3, base + tall + 3), (x - .2, yy + 3, base + tall + 3), [(0, 0), (3, 0), (3, 2), (0, 2)], (0, -1, 1))
        e.quad('mat_slate', (x - .2, yy + 6.2, base + tall), (x + 6.2, yy + 6.2, base + tall), (x + 6.2, yy + 3, base + tall + 3), (x - .2, yy + 3, base + tall + 3), [(0, 0), (3, 0), (3, 2), (0, 2)], (0, 1, 1))
    e.tint = (1, 1, 1)


def elm_on(e, x, y, z, tall, seed, tint=(.95, .85, .65), detail=True):
    """An elm standing on lower or farther ground, out of reach, so it needs no collider."""
    start = len(e.verts)
    first = len(e.colliders)
    elm(e, x, y, tall, seed, tint, detail)
    for v in e.verts[start:]:
        v.z += z
    del e.colliders[first:]


def far_trees(e):
    """A ring of elms well back, so the fog has shapes in it in every direction."""
    for i in range(10):
        a = math.tau * (i + .5) / 10
        x, y = 30 + math.cos(a) * 75, math.sin(a) * 65
        if -12 < x < 12 and y > 30:
            continue
        elm_on(e, x, y, 0, 15 + i % 4, 80 + i, detail=False)


# ---------------------------------------------------------------- assembly

def build():
    e = Env(MATERIALS)
    far = Env(MATERIALS)
    # Distant parts don't need their edges rounded: no one gets close to them, and it halves their triangles.
    far.bevel = 0
    street(e, beyond=False)
    forecourt(e)
    college(e)
    passage(e)
    house(e)
    villas(e)
    lookout(e)
    green(e)
    green_buildings(far)
    house_garden(far)
    far_trees(far)
    terrace(e, 1, 25.8, 38, 3, 'mat_brick', 1.2, (.9, .86, .82))
    terrace(e, 1, -38, -22.2, 3, 'mat_brick', 1.2, (.9, .86, .82))
    Q.warehouse_end(e)
    Q.halt(e, -5.15, -4.05, 26.0, 35.0)
    Q.street_on(e, far, 41, 76, 71, lamps=False)
    for k, y in enumerate((47, 61, 73)):
        electric_lamp(e, (1 if k % 2 else -1) * (Q.ROAD + .42), y)
    Q.streetcar(e, 1.03, 28.0, 35.4)
    for y in (-30, -16, 16, 30):
        electric_lamp(e, Q.ROAD + .42, y)
    for y in (-26, -8, 8, 24):
        electric_lamp(e, -Q.ROAD - .42, y)
    return e, far


def main():
    kit.reset_scene()
    e, far = build()
    extras = [
        empty('SPAWN_player', (-2.4, 28, 0)), empty('INT_omnibus', (-.1, 33, 0)),
        empty('SPAWN_from_merchants_row', (-1.8, 54, 0)), empty('SPAWN_walk_merchants_row', (-4.5, 54, KERB)),
        empty('INT_college', (TOWER - 1.0, 0, 1.55)), empty('SPAWN_college', (TOWER - 1.1, 5.9, KERB)),
        empty('INT_mansion', (-HOUSE_X + .4, 0, .6)), empty('SPAWN_mansion', (-HOUSE_X + 5, 0, KERB)),
        empty('INT_garden_door', (BACK + .6, 1.75, KERB)), empty('SPAWN_green', (BACK + 2.5, 1.75, KERB)),
        empty('SPAWN_student', (40.5, 4.4, KERB)),
    ]
    D.finish(e, 'env_college_hill', MATERIALS, lights, extras, sky=(.4, .46, .54), sky_strength=2.0, also=[far])


if __name__ == '__main__':
    main()
