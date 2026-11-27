"""Blackwater Hill, from the owner's blackwater_street.jpg: a broad avenue of mansions behind iron railings and gardens,
Gothic brownstone, Second Empire with mansard and tower, and Queen Anne with a corner turret, under elms and electric
light. The avenue runs north from the Old Quarter toward the asylum road, and Harbour Road drops west to the Docks.
Each street end runs on into fog, where the next zone is loaded."""
import math
import os
import random
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_old_quarter as Q
import district as D
import kit
from build_college_hill import electric_lamp, elm
from build_old_quarter import KERB, chimney, front_gable, lights, roof_along, terrace
from district import empty
from env import Env, Facade

MATERIALS = ['mat_brick', 'mat_clapboard', 'mat_slate', 'mat_cobble', 'mat_flagstone', 'mat_stone', 'mat_wood', 'mat_iron', 'mat_glass', 'mat_glow', 'mat_grass', 'mat_hedge', 'mat_leaves', 'mat_bark']
rng = random.Random(1874)

ROAD = 4.5            # Half the avenue's carriageway: a rich man's road is wide.
WALK = 3.0            # Pavement.
RAIL = ROAD + WALK    # The garden railings stand at the back of the pavement.
FRONT = 21.0          # Where the mansions' fronts stand, behind their gardens.
SOUTH, NORTH = -84.0, 84.0
HARBOUR = (-34.0, -24.0)   # Harbour Road, kerb line to kerb line, leaving west.
HARBOUR_END = -96.0
EDGE_SOUTH, EDGE_NORTH, EDGE_WEST = -62.0, 62.0, -66.0


def place(e, build, quarter, offset):
    """As in the Old Quarter: build facing -x in a sub-Env, turn by quarter turns, move into place."""
    sub = Env(MATERIALS)
    sub.bevel = e.bevel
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


# ---------------------------------------------------------------- the mansions

STYLES = {
    # Brownstone Gothic: dark stone, steep gables, tall narrow windows.
    'gothic': dict(material='mat_stone', tint=(.62, .48, .40), trim=(.78, .66, .55), floors=3, storey=3.7, gables=2, tower=False, turret=False, mansard=False),
    # Second Empire: cream stone with red brick bands, a mansard roof with dormers, and a tower over the door.
    'empire': dict(material='mat_stone', tint=(.92, .86, .72), trim=(.70, .36, .28), floors=2, storey=4.0, gables=0, tower=True, turret=False, mansard=True),
    # Queen Anne: red brick over a stone ground floor, a round corner turret and a gable.
    'queen': dict(material='mat_brick', tint=(.86, .58, .48), trim=(.80, .78, .72), floors=3, storey=3.5, gables=1, tower=False, turret=True, mansard=False),
}


def mansion(e, side, y0, y1, style, seed):
    """One mansion facing the avenue across its garden. `side` is +1 on the east of the avenue, -1 on the west."""
    s = STYLES[style]
    local = random.Random(seed)
    x = side * FRONT
    width = y1 - y0
    depth = 15.0
    plinth = 1.1
    top = plinth + s['floors'] * s['storey']
    mid = width / 2
    trim = 'mat_stone'
    e.tint = s['tint']
    f = Facade(e, x, y0, y1, side, s['material'], 1.2 if s['material'] == 'mat_brick' else 1.6)
    bays = max(3, int(width / 3.4)) | 1   # odd, so the door is central
    bay = width / bays
    door = (mid - .85, mid + .85, plinth, plinth + 3.1)
    openings = [door]
    windows = []
    for floor in range(s['floors']):
        base = plinth + floor * s['storey']
        for i in range(bays):
            centre = bay * (i + .5)
            if floor == 0 and i == bays // 2:
                continue
            tall = 2.5 if floor == 0 else 2.2
            o = (centre - .5, centre + .5, base + .7, base + .7 + tall)
            openings.append(o)
            windows.append((o, 1 if local.random() < .5 else (2 if local.random() < .35 else 0)))
    # Basement windows in the plinth, and the plinth itself in darker stone.
    f.wall(0, top, openings + [(bay * (i + .5) - .4, bay * (i + .5) + .4, .25, .85) for i in range(bays) if i != bays // 2])
    for i in range(bays):
        if i == bays // 2:
            continue
        o = (bay * (i + .5) - .4, bay * (i + .5) + .4, .25, .85)
        f.recess(s['material'], o, .25)
        f.pane('mat_glass', o, .25, 0)
    for o, cell in windows:
        f.window(o, cell, trim, depth=.24)
        e.tint = s['trim']
        # A carved hood over every window, and for the Gothic house a pointed one.
        f.block(trim, o[0] - .16, o[1] + .16, o[3], o[3] + .22, -.12, .02, .8)
        if style == 'gothic':
            sc = (o[0] + o[1]) / 2
            p = f.p
            e.quad(trim, p(o[0] - .16, o[3] + .22, -.12), p(o[1] + .16, o[3] + .22, -.12), p(sc, o[3] + .75, -.12), p(sc, o[3] + .75, -.12), [(0, 0), (1, 0), (.5, .5), (.5, .5)], f.outward)
        e.tint = s['tint']
    e.tint = s['trim']
    f.block(trim, -.06, width + .06, plinth - .1, plinth + .12, -.16, .0, 1.2)
    for floor in range(1, s['floors']):
        z = plinth + floor * s['storey']
        f.block(trim, -.05, width + .05, z - .08, z + .12, -.1, .0, 1.2)
    # Quoins and a deep bracketed cornice.
    for s0, s1 in ((-.02, .5), (width - .5, width + .02)):
        for i in range(int(top / .7)):
            inset = .14 if i % 2 else 0
            a, b = (s0, s1 - inset) if s0 < 1 else (s0 + inset, s1)
            f.block(trim, a, b, i * .7, i * .7 + .64, -.06, .0, 1)
    f.block(trim, -.12, width + .12, top - .1, top + .22, -.42, .02, 1.2)
    for i in range(int(width / .9)):
        f.block(trim, .3 + i * .9, .48 + i * .9, top - .46, top - .1, -.34, .0, .5)
    # The door: a deep stone porch on two columns, panelled double leaves, a fanlight, and a stair down to the path.
    e.tint = (.26, .18, .13)
    f.recess(s['material'], door, .5)
    f.block('mat_wood', door[0], door[1], door[2], door[3] - .55, .46, .5, .6)
    f.pane('mat_glass', (door[0] + .1, door[1] - .1, door[3] - .5, door[3] - .06), .48, 2)
    for a in (door[0] + .1, mid + .05):
        f.block('mat_wood', a, a + .7, door[2] + .25, door[2] + 1.15, .42, .46, .5)
        f.block('mat_wood', a, a + .7, door[2] + 1.3, door[3] - .7, .42, .46, .5)
    e.tint = s['trim']
    for c in (door[0] - .55, door[1] + .55):
        e.cylinder('mat_stone', f.p(c, plinth, -1.7), f.p(c, plinth + 3.3, -1.7), .2, .17, 10, False, .6)
        e.collider(f.p(c - .2, 0, -1.9), f.p(c + .2, plinth + 3.3, -1.5))
    f.block(trim, door[0] - .85, door[1] + .85, plinth + 3.3, plinth + 3.75, -2.0, .0, .8)
    e.tint = s['trim']
    steps = 6
    rise = (plinth - KERB) / steps
    for k in range(steps):
        z = KERB + rise * (k + 1)
        f.block('mat_stone', mid - 1.5, mid + 1.5, 0, z, -2.0 - .3 * (steps - k), -1.9, .8)
    f.block('mat_stone', mid - 1.5, mid + 1.5, 0, plinth, -1.95, .0, .8)
    e.collider(f.p(mid - 1.5, 0, -2.0 - .3 * steps), f.p(mid + 1.5, plinth, 0))
    # Side and back walls.
    e.tint = s['tint']
    x_back = x + side * depth
    for y, facing in ((y0, 'y'), (y1, 'Y')):
        e.box(s['material'], (min(x, x_back), y, 0), (max(x, x_back), y, top), 1.4, facing)
    e.box(s['material'], (min(x_back, x_back), y0, 0), (x_back, y1, top), 1.4, 'X' if side > 0 else 'x')
    e.tint = (1, 1, 1)
    # Roofs.
    if s['mansard']:
        mansard(e, f, x, x_back, y0, y1, top, side, local)
    else:
        ridge_x, ridge_z = roof_along(e, x, x_back, y0, y1, top, side)
        chimney(e, ridge_x, y0 + 1.4, ridge_z, 2.4)
        chimney(e, ridge_x, y1 - 1.4, ridge_z - .4, 2.0)
        e.tint = s['tint']
        for i in range(s['gables']):
            gs = width * (i + .5) / max(1, s['gables'])
            if s['gables'] == 1:
                gs = width * .3
            front_gable(e, f, gs, min(5.6, width / max(1, s['gables']) - .6), top + .1, 4.6 if style == 'gothic' else 3.8, 1 + i % 2, s['material'])
        e.tint = (1, 1, 1)
    if s['tower']:
        tower(e, f, mid, top, side, s)
    if s['turret']:
        turret(e, f, width - 1.6, top, side, s)
    e.collider((min(x, x_back), y0, 0), (max(x, x_back), y1, top))


def mansard(e, f, x, x_back, y0, y1, top, side, local):
    """The Second Empire roof: a steep slated lower slope with dormers, a shallow top, iron cresting."""
    tall, inset = 3.4, .9
    front_in = x + side * inset
    back_in = x_back - side * inset
    p0, p1 = (x - side * .2, top), (front_in, top + tall)
    e.tint = (.62, .6, .62)
    slope = math.hypot(inset + .2, tall)
    width = y1 - y0
    for a, b, facing in (((x - side * .2, y0, top), (x - side * .2, y1, top), (-side, 0, .3)),):
        e.quad('mat_slate', a, b, (front_in, y1 - inset, top + tall), (front_in, y0 + inset, top + tall), [(0, 0), (width / 1.6, 0), (width / 1.6, slope / 1.6), (0, slope / 1.6)], facing)
    e.quad('mat_slate', (x_back + side * .2, y1, top), (x_back + side * .2, y0, top), (back_in, y0 + inset, top + tall), (back_in, y1 - inset, top + tall), [(0, 0), (width / 1.6, 0), (width / 1.6, slope / 1.6), (0, slope / 1.6)], (side, 0, .3))
    for y, yi, facing in ((y0, y0 + inset, (0, -1, .3)), (y1, y1 - inset, (0, 1, .3))):
        e.quad('mat_slate', (x - side * .2, y, top), (x_back + side * .2, y, top), (back_in, yi, top + tall), (front_in, yi, top + tall), [(0, 0), (8, 0), (8, 2), (0, 2)], facing)
    e.quad('mat_slate', (front_in, y0 + inset, top + tall), (front_in, y1 - inset, top + tall), (back_in, y1 - inset, top + tall + .5), (back_in, y0 + inset, top + tall + .5), [(0, 0), (6, 0), (6, 6), (0, 6)], (0, 0, 1))
    e.tint = (.2, .2, .2)
    for i in range(int((width - 2 * inset) / .3)):
        y = y0 + inset + .15 + i * .3
        e.cylinder('mat_iron', (front_in, y, top + tall), (front_in, y, top + tall + .45), .012, .006, 3, False)
    # Dormers on the lower slope.
    e.tint = (.92, .86, .72)
    count = max(2, int(width / 4))
    for i in range(count):
        s = width * (i + .5) / count
        dz = top + .7
        f.block('mat_stone', s - .65, s + .65, dz, dz + 1.9, -.0, .5, .8)
        e.tint = (1, 1, 1)
        f.pane('mat_glass', (s - .42, s + .42, dz + .2, dz + 1.6), -.01, 1 if local.random() < .5 else 0)
        e.tint = (.70, .36, .28)
        f.block('mat_stone', s - .8, s + .8, dz + 1.9, dz + 2.2, -.12, .55, .8)
        e.tint = (.92, .86, .72)
    e.tint = (1, 1, 1)


def tower(e, f, s, top, side, style):
    """A square tower over the door, a floor above the roof, with its own steep mansard cap."""
    half, extra = 2.0, 4.6
    e.tint = style['tint']
    f.block(style['material'], s - half, s + half, top - .2, top + extra, -.25, 4.0, 1.4)
    e.tint = (1, 1, 1)
    for k, (a, b) in enumerate(((s - 1.2, s - .2), (s + .2, s + 1.2))):
        f.pane('mat_glass', (a, b, top + 1.4, top + 3.6), -.26, 1 + k)
    e.tint = (.62, .6, .62)
    p = f.p
    base, peak = top + extra, top + extra + 3.4
    corners = [p(s - half - .2, base, -.45), p(s + half + .2, base, -.45), p(s + half + .2, base, 4.2), p(s - half - .2, base, 4.2)]
    apex = [p(s - .9, peak, .9), p(s + .9, peak, .9), p(s + .9, peak, 2.9), p(s - .9, peak, 2.9)]
    for i in range(4):
        e.quad('mat_slate', corners[i], corners[(i + 1) % 4], apex[(i + 1) % 4], apex[i], [(0, 0), (3, 0), (3, 2), (0, 2)])
    e.quad('mat_slate', *apex, [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0, 1))
    e.tint = (.2, .2, .2)
    e.cylinder('mat_iron', p(s, peak, 1.9), p(s, peak + 1.4, 1.9), .03, .01, 4, False)
    e.tint = (1, 1, 1)


def turret(e, f, s, top, side, style):
    """A round turret on the corner, standing proud of the front, with a tall witch's-hat roof."""
    r = 1.8
    centre = Vector(f.p(s, 0, -.6))
    e.tint = style['tint']
    e.cylinder(style['material'], (centre.x, centre.y, 1.1), (centre.x, centre.y, top + 1.5), r, r, 14, False, 1.2)
    e.tint = (1, 1, 1)
    # Three windows a floor, on the side of the turret that faces the street.
    toward = math.pi if side > 0 else 0.0
    for floor in range(3):
        z = 2.0 + floor * 3.5
        for k in (-1, 0, 1):
            a = toward + k * .7
            n = Vector((math.cos(a), math.sin(a), 0))
            tangent = Vector((-math.sin(a), math.cos(a), 0)) * .36
            at = Vector((centre.x, centre.y, z)) + n * (r + .02)
            e.quad('mat_glass', at - tangent, at + tangent, at + tangent + Vector((0, 0, 1.9)), at - tangent + Vector((0, 0, 1.9)), [(.25, 0), (.5, 0), (.5, 1), (.25, 1)], tuple(n))
    e.tint = (.62, .6, .62)
    e.cylinder('mat_slate', (centre.x, centre.y, top + 1.5), (centre.x, centre.y, top + 7.0), r + .3, .02, 14, False, 1.2)
    e.tint = (.2, .2, .2)
    e.cylinder('mat_iron', (centre.x, centre.y, top + 7.0), (centre.x, centre.y, top + 8.0), .03, .01, 4, False)
    e.tint = (1, 1, 1)
    e.collider((centre.x - r, centre.y - r, 0), (centre.x + r, centre.y + r, top + 1.5))


def garden(e, side, y0, y1, seed):
    """Lawn, a gravel path to the door, clipped hedges, shrubs in pots, and a low wall with iron railings on the pavement."""
    local = random.Random(seed)
    x0, x1 = sorted((side * RAIL, side * FRONT))
    mid = (y0 + y1) / 2
    e.tint = (.82, .9, .74)
    e.quad('mat_grass', (x0, y0, .03), (x1, y0, .03), (x1, y1, .03), (x0, y1, .03), [(x0 / 2, y0 / 2), (x1 / 2, y0 / 2), (x1 / 2, y1 / 2), (x0 / 2, y1 / 2)], (0, 0, 1))
    e.tint = (.86, .8, .7)
    e.box('mat_flagstone', (x0, mid - 1.2, 0), (x1, mid + 1.2, .06), 1.2, 'Z')
    e.tint = (1, 1, 1)
    for y in (y0 + .6, y1 - .6):
        e.box('mat_hedge', (x0 + .4, y - .4, 0), (x1 - 1.2, y + .4, 1.3), 1.0, 'xXyYZ', collide=True)
    for k in range(4):
        sx = x0 + (x1 - x0) * (.25 + .18 * k)
        for y in (mid - 2.1, mid + 2.1):
            e.cylinder('mat_hedge', (sx, y, 0), (sx, y, .9 + .2 * (k % 2)), .45, .3, 8, True, .8)
    # The low wall and its railings, broken at the gate.
    e.tint = (.74, .7, .64)
    rx = side * RAIL
    for a, b in ((y0, mid - 1.4), (mid + 1.4, y1)):
        e.box('mat_stone', (rx - .2, a, 0), (rx + .2, b, .55), 1.0, 'xXyYZ', collide=False)
        e.collider((rx - .25, a, 0), (rx + .25, b, 1.5))
        e.tint = (.16, .16, .16)
        for i in range(int((b - a) / .18)):
            y = a + .09 + i * .18
            e.cylinder('mat_iron', (rx, y, .55), (rx, y, 1.45 + (.08 if i % 3 == 0 else 0)), .011, .006, 3, False)
        for z in (.75, 1.35):
            e.cylinder('mat_iron', (rx, a, z), (rx, b, z), .014, .014, 4, False)
        e.tint = (.74, .7, .64)
    for y in (mid - 1.6, mid + 1.6):
        e.box('mat_stone', (rx - .3, y - .3, 0), (rx + .3, y + .3, 2.0), 1.0, 'xXyYZ', collide=True)
        e.cylinder('mat_stone', (rx, y, 2.0), (rx, y, 2.35), .34, .05, 6, False)
    e.tint = (1, 1, 1)
    if local.random() < .7:
        elm(e, side * (RAIL + 3.2), y0 + 3 + local.random() * 3, 11 + local.random() * 3, seed, detail=False)


def avenue(e):
    """The carriageway, the broad pavements, Harbour Road leaving west, and ground under everything."""
    Q.roadway(e, -ROAD, SOUTH, ROAD, NORTH)
    lo, hi = HARBOUR
    Q.roadway(e, HARBOUR_END, lo + 1.8, -ROAD, hi - 1.8)
    for side in (1, -1):
        x0, x1 = sorted((side * ROAD, side * RAIL))
        kerb = 'x' if side > 0 else 'X'
        if side > 0:
            Q.pavement(e, x0, SOUTH, x1, NORTH, kerb)
        else:
            Q.pavement(e, x0, SOUTH, x1, lo + 1.8, kerb + 'Y')
            Q.pavement(e, x0, hi - 1.8, x1, NORTH, kerb + 'y')
    Q.pavement(e, HARBOUR_END, lo, -RAIL, lo + 1.8, 'Y')
    Q.pavement(e, HARBOUR_END, hi - 1.8, -RAIL, hi, 'y')
    e.collider((-160, -160, -1), (160, 160, 0))
    e.tint = (.5, .52, .46)
    for x0, y0, x1, y1 in ((RAIL, SOUTH, 60, NORTH), (-60, hi, -RAIL, NORTH), (-60, SOUTH, -RAIL, lo), (HARBOUR_END, hi, -60, NORTH), (HARBOUR_END, SOUTH, -60, lo)):
        e.quad('mat_grass', (x0, y0, -.01), (x1, y0, -.01), (x1, y1, -.01), (x0, y1, -.01), [(x0 / 3, y0 / 3), (x1 / 3, y0 / 3), (x1 / 3, y1 / 3), (x0 / 3, y1 / 3)], (0, 0, 1))
    e.tint = (1, 1, 1)


def harbour_road(far):
    """Down to the water: plain brick and stone on both sides, the warehouses of the Docks beyond the fog."""
    tints = ((.86, .82, .80), (.72, .74, .76), (.82, .76, .72))

    def row(sub, s0, s1, seed):
        local = random.Random(seed)
        s = s0
        while s < s1 - 4:
            w = min(local.uniform(8, 12), s1 - s)
            terrace(sub, 1, s, s + w, local.randint(2, 3), local.choice(('mat_brick', 'mat_stone')), 1.2, local.choice(tints), gables=local.randint(0, 1), face=0)
            s += w
    lo, hi = HARBOUR
    # Turned a quarter one way, a front's s runs along +x; the other way, along -x. Both rows run west to the fog.
    place(far, lambda sub: row(sub, HARBOUR_END + 6, -RAIL - 2, 71), -1, (0, lo, 0))
    place(far, lambda sub: row(sub, RAIL + 2, -HARBOUR_END - 6, 73), 1, (0, hi, 0))


def build():
    e = Env(MATERIALS)
    far = Env(MATERIALS)
    far.bevel = 0
    avenue(e)
    east = [(-80, -58, 'empire'), (-56, -34, 'gothic'), (-32, -10, 'queen'), (-8, 14, 'gothic'), (16, 38, 'empire'), (40, 62, 'queen')]
    west = [(-80, -58, 'queen'), (-56, -36, 'empire'), (-22, 0, 'gothic'), (2, 24, 'queen'), (26, 48, 'empire'), (50, 72, 'gothic')]
    for side, plan in ((1, east), (-1, west)):
        for i, (y0, y1, style) in enumerate(plan):
            target = e if abs((y0 + y1) / 2) < 50 else far
            mansion(target, side, y0, y1, style, 300 + i * 7 + side)
            garden(target, side, y0, y1, 400 + i * 7 + side)
    harbour_road(far)
    for y in range(int(SOUTH) + 6, int(NORTH), 16):
        for side in (1, -1):
            if side < 0 and HARBOUR[0] - 2 < y < HARBOUR[1] + 2:
                continue
            electric_lamp(e, side * (ROAD + .55), y + (0 if side > 0 else 8))
    for x in (-20, -36, -52):
        electric_lamp(e, x, HARBOUR[0] + 1.8 - .5)
    return e, far


def main():
    kit.reset_scene()
    e, far = build()
    lo, hi = HARBOUR
    lane = (lo + hi) / 2
    extras = [
        empty('SPAWN_player', (1.9, EDGE_SOUTH + 4, 0)),
        # Arrivals from each neighbour: on the road at the reins, on the pavement on foot.
        empty('SPAWN_from_old_quarter', (2.2, EDGE_SOUTH + 4, 0)), empty('SPAWN_walk_old_quarter', (ROAD + 1.4, EDGE_SOUTH + 4, KERB)),
        empty('SPAWN_from_docks', (EDGE_WEST + 4, lane + 1.6, 0)), empty('SPAWN_walk_docks', (EDGE_WEST + 4, hi - .9, KERB)),
        empty('SPAWN_from_ashworth_grounds', (-2.2, EDGE_NORTH - 4, 0)), empty('SPAWN_walk_ashworth_grounds', (-ROAD - 1.4, EDGE_NORTH - 4, KERB)),
        empty('INT_masque', (FRONT - 3.6, -21, KERB)),
    ]
    D.finish(e, 'env_blackwater_hill', MATERIALS, lights, extras, sky=(.42, .48, .56), sky_strength=2.0, also=[far])


if __name__ == '__main__':
    main()
