"""St. Ambrose Churchyard: gate, fence, gravestones, mausolea, the watch-house and its bell. Shares the Old Quarter's coordinates, so the gate and spire line up."""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_old_quarter as Q
import env as E
import kit
from env import Env, empty

MATERIALS = ['mat_earth', 'mat_flagstone', 'mat_stone', 'mat_brick', 'mat_clapboard', 'mat_slate', 'mat_wood', 'mat_iron', 'mat_glass', 'mat_glow']
X0, X1, Y0, Y1 = -27.0, 31.0, 38.0, 96.0
rng = random.Random(1873)

# Fresh graves the night shuffle picks from. The head of each faces the path.
GRAVES = [(-20, 52), (-13, 60), (-21, 67), (-9, 72), (-17, 82), (17, 62), (24, 70), (15, 86)]
PATROL = [(4, 42), (-5, 50), (-14, 54), (-23, 62), (-14, 76), (-5, 88), (12, 90), (24, 82), (20, 64), (13, 52)]


def tilt(e, start, pivot, axis, angle):
    rotation = Matrix.Rotation(angle, 3, axis)
    for i in range(start, len(e.verts)):
        e.verts[i] = pivot + rotation @ (e.verts[i] - pivot)


def headstone(e, x, y, kind, facing=-1):
    """Three shapes in a shared silhouette family. Tilted a little, as old graves settle."""
    start = len(e.verts)
    e.tint = tuple(rng.uniform(.62, .86) for _ in range(3))
    w = rng.uniform(.34, .48)
    tall = rng.uniform(.8, 1.25)
    d = .07
    if kind == 0:
        e.box('mat_stone', (x - w, y - d, 0), (x + w, y + d, tall), .9, 'xXyY')
        cap = [(x - w, tall), (x - w * .55, tall + .16), (x + w * .55, tall + .16), (x + w, tall)]
        for yy, f in ((y - d, (0, -1, 0)), (y + d, (0, 1, 0))):
            e.quad('mat_stone', (cap[0][0], yy, cap[0][1]), (cap[3][0], yy, cap[3][1]), (cap[2][0], yy, cap[2][1]), (cap[1][0], yy, cap[1][1]), [(0, 0), (1, 0), (.8, .2), (.2, .2)], f)
        e.quad('mat_stone', (cap[1][0], y - d, cap[1][1]), (cap[2][0], y - d, cap[2][1]), (cap[2][0], y + d, cap[2][1]), (cap[1][0], y + d, cap[1][1]), [(0, 0), (1, 0), (1, .2), (0, .2)], (0, 0, 1))
    elif kind == 1:
        e.box('mat_stone', (x - .09, y - d, 0), (x + .09, y + d, tall + .3), .9, 'xXyYZ')
        e.box('mat_stone', (x - w * .8, y - d, tall - .14), (x + w * .8, y + d, tall + .04), .9, 'xXyYzZ')
    else:
        e.box('mat_stone', (x - w * .7, y - w * .7, 0), (x + w * .7, y + w * .7, .3), .9, 'xXyYZ')
        e.cylinder('mat_stone', (x, y, .3), (x, y, tall + .7), w * .52, .03, 4, False, .9)
    pivot = Vector((x, y, 0))
    tilt(e, start, pivot, 'X', rng.uniform(-.09, .09))
    tilt(e, start, pivot, 'Y', rng.uniform(-.06, .06))
    tilt(e, start, pivot, 'Z', rng.uniform(-.12, .12))
    e.tint = (1, 1, 1)
    e.collider((x - w, y - .12, 0), (x + w, y + .12, tall))


def wall_run(e, a, b, tall=1.5):
    lo = (min(a[0], b[0]) - .25, min(a[1], b[1]) - .25, 0)
    hi = (max(a[0], b[0]) + .25, max(a[1], b[1]) + .25, tall)
    e.box('mat_stone', lo, hi, 1.4, 'xXyYZ', collide=True)


def iron_run(e, x0, x1, y):
    e.box('mat_stone', (x0, y - .2, 0), (x1, y + .2, .5), 1.2, 'xXyYZ')
    for i in range(int((x1 - x0) / .4)):
        x = x0 + .2 + i * .4
        e.cylinder('mat_iron', (x, y, .5), (x, y, 2.4 + (.14 if i % 2 else 0)), .016, .008, 3, False)
    for z in (.95, 2.2):
        e.box('mat_iron', (x0, y - .018, z), (x1, y + .018, z + .04), .4, 'yYZ')
    e.collider((x0, y - .2, 0), (x1, y + .2, 3))


def boundary(e):
    wall_run(e, (X0, Y0), (X0, Y1))
    wall_run(e, (X1, Y0), (X1, Y1))
    wall_run(e, (X0, Y1), (X1, Y1), 2.0)
    iron_run(e, X0, -1.2, Y0)
    iron_run(e, 1.2, X1, Y0)
    for x in (-1.2, 1.2):
        e.box('mat_stone', (x - .24, Y0 - .24, 0), (x + .24, Y0 + .24, 2.9), 1.0, 'xXyY', collide=True)
        e.cylinder('mat_stone', (x, Y0, 2.9), (x, Y0, 3.4), .32, .02, 4, False)
    # The gate stands open inward, and the way back is through it.
    for sign in (-1, 1):
        x = sign * 1.1
        for i in range(6):
            e.cylinder('mat_iron', (x, Y0 + .2 + i * .22, .06), (x, Y0 + .2 + i * .22, 2.3), .016, .01, 3, False)
        e.box('mat_iron', (x - .02, Y0 + .1, .9), (x + .02, Y0 + 1.4, .94), .4, 'xXZ')
    e.collider((-3, Y0 - 1.4, 0), (3, Y0 - 1.0, 3))   # The street side of the gate is a door, not a walk.


def path(e):
    tile = 1.8
    def strip(x0, y0, x1, y1):
        e.quad('mat_flagstone', (x0, y0, .02), (x1, y0, .02), (x1, y1, .02), (x0, y1, .02), [(x0 / tile, y0 / tile), (x1 / tile, y0 / tile), (x1 / tile, y1 / tile), (x0 / tile, y1 / tile)], (0, 0, 1))
    strip(-1.1, Y0, 1.1, 50)
    strip(-4.5, 44, 12, 46.2)
    strip(-6.8, 44, -4.5, 92)
    strip(-6.8, 89.8, 13.5, 92)
    strip(11.5, 44, 13.5, 92)


def mausoleum(e, x, y, wide=3.0, deep=4.2):
    e.tint = (.7, .72, .74)
    e.box('mat_stone', (x - wide - .3, y - deep - .3, 0), (x + wide + .3, y + deep + .3, .3), 1.4, 'xXyYZ')
    e.box('mat_stone', (x - wide, y - deep, 0), (x + wide, y + deep, 3.4), 1.4, 'xXyY', collide=True)
    rise = 1.3
    uv = [(0, 0), (deep * 2 / 1.7, 0), (deep * 2 / 1.7, 2), (0, 2)]
    e.quad('mat_slate', (x - wide - .2, y - deep - .2, 3.4), (x - wide - .2, y + deep + .2, 3.4), (x, y + deep + .2, 3.4 + rise), (x, y - deep - .2, 3.4 + rise), uv, (-.5, 0, 1))
    e.quad('mat_slate', (x + wide + .2, y - deep - .2, 3.4), (x + wide + .2, y + deep + .2, 3.4), (x, y + deep + .2, 3.4 + rise), (x, y - deep - .2, 3.4 + rise), uv, (.5, 0, 1))
    for yy, f in ((y - deep, (0, -1, 0)), (y + deep, (0, 1, 0))):
        e.quad('mat_stone', (x - wide, yy, 3.4), (x + wide, yy, 3.4), (x, yy, 3.4 + rise), (x, yy, 3.4 + rise), [(0, 0), (2, 0), (1, 1), (1, 1)], f)
    e.box('mat_iron', (x - 1.0, y - deep - .03, .3), (x + 1.0, y - deep, 2.7), .6, 'y')
    for dx in (-1.25, 1.25):
        e.box('mat_stone', (dx + x - .2, y - deep - .36, .3), (dx + x + .2, y - deep, 3.0), 1, 'xXyZ')
    e.box('mat_stone', (x - 1.6, y - deep - .42, 2.9), (x + 1.6, y - deep, 3.25), 1, 'xXyYZ')
    e.tint = (1, 1, 1)


def watch_house(e, x, y):
    """The watchman's hut by the gate, with the alarm bell on a post beside it."""
    wide, deep, top = 2.2, 2.0, 2.7
    e.tint = (.74, .76, .72)
    e.box('mat_clapboard', (x - wide, y - deep, 0), (x + wide, y + deep, top), 1.2, 'xXyY', collide=True)
    uv = [(0, 0), (deep * 2 / 1.7, 0), (deep * 2 / 1.7, 1.6), (0, 1.6)]
    rise = 1.3
    e.quad('mat_slate', (x - wide - .3, y - deep - .3, top - .1), (x - wide - .3, y + deep + .3, top - .1), (x, y + deep + .3, top + rise), (x, y - deep - .3, top + rise), uv, (-.6, 0, 1))
    e.quad('mat_slate', (x + wide + .3, y - deep - .3, top - .1), (x + wide + .3, y + deep + .3, top - .1), (x, y + deep + .3, top + rise), (x, y - deep - .3, top + rise), uv, (.6, 0, 1))
    for yy, f in ((y - deep, (0, -1, 0)), (y + deep, (0, 1, 0))):
        e.quad('mat_clapboard', (x - wide, yy, top), (x + wide, yy, top), (x, yy, top + rise), (x, yy, top + rise), [(0, 0), (3, 0), (1.5, 1), (1.5, 1)], f)
    e.quad('mat_glass', (x - 1.5, y + deep + .02, 1.1), (x - .5, y + deep + .02, 1.1), (x - .5, y + deep + .02, 2.1), (x - 1.5, y + deep + .02, 2.1), [(.51, 0), (.74, 0), (.74, 1), (.51, 1)], (0, 1, 0))
    e.box('mat_wood', (x + .4, y + deep, 0), (x + 1.4, y + deep + .05, 2.2), .8, 'Y')
    e.tint = (1, 1, 1)
    Q.gaslight(Vector((x - 1.0, y + deep + .5, 1.7)), 30)

    bx, by = x - 3.4, y + 1.5
    e.cylinder('mat_wood', (bx, by, 0), (bx, by, 3.2), .09, .07, 5, False)
    e.box('mat_wood', (bx - .05, by - .7, 3.0), (bx + .05, by + .7, 3.12), .8, 'xXyYzZ')
    e.cylinder('mat_iron', (bx, by + .5, 2.42), (bx, by + .5, 2.94), .24, .1, 8, False)
    e.collider((bx - .12, by - .12, 0), (bx + .12, by + .12, 3))
    return bx, by


def lamp_post(e, x, y):
    e.cylinder('mat_iron', (x, y, 0), (x, y, .5), .10, .07, 6, False)
    e.cylinder('mat_iron', (x, y, .5), (x, y, 3.0), .055, .038, 6, False)
    w = .15
    q = [(.56, .2), (.69, .2), (.69, .8), (.56, .8)]
    for a, b, f in (((x - w, y - w), (x + w, y - w), (0, -1, 0)), ((x + w, y - w), (x + w, y + w), (1, 0, 0)), ((x + w, y + w), (x - w, y + w), (0, 1, 0)), ((x - w, y + w), (x - w, y - w), (-1, 0, 0))):
        e.quad('mat_glass', (*a, 3.0), (*b, 3.0), (*b, 3.45), (*a, 3.45), list(q), f)
    e.cylinder('mat_iron', (x, y, 3.45), (x, y, 3.7), .2, .03, 4, False)
    Q.gaslight(Vector((x + .3, y - .3, 3.3)), 70)
    e.collider((x - .1, y - .1, 0), (x + .1, y + .1, 3.4))


def poe_stones():
    """The named stones the player can read. The game's own data file says where they are, in game coordinates."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'packages', 'shared', 'data', 'curios.json')
    with open(path) as file:
        return [(-curio['x'], -curio['z']) for curio in json.load(file)['st_ambrose']]


def yard(e):
    named = poe_stones()
    taken = list(GRAVES) + named
    for x, y in named:
        headstone(e, x, y, 0)
    def clear(x, y):
        if not (X0 + 1.5 < x < X1 - 1.5 and Y0 + 3 < y < Y1 - 2):
            return False
        if -8 < x < 14 and y < 50 or -8 < x < 14 and y > 88:
            return False
        if -5.5 <= x <= 15 and 40 <= y <= 88:
            return False
        if 10.5 < x < 14.5 or -7.8 < x < -3.5:
            return False
        if -24 < x < -11 and 86 < y < 97:
            return False
        if 16 < x < 28 and 41 < y < 51:
            return False
        return all(math.hypot(x - a, (y - b) * .7) > 1.9 for a, b in taken)

    for gx, gy in GRAVES:
        headstone(e, gx, gy + 1.5, rng.randrange(3))
    for row in range(14):
        for column in range(16):
            x = X0 + 3 + column * 3.6 + rng.uniform(-.5, .5)
            y = Y0 + 4 + row * 3.9 + rng.uniform(-.5, .5)
            if rng.random() < .68 and clear(x, y):
                taken.append((x, y))
                headstone(e, x, y, 0 if rng.random() < .55 else rng.randrange(1, 3))


def build():
    e = Env(MATERIALS)
    tile = 4.0
    x0, x1, y0, y1 = X0 - 30, X1 + 30, Y0 - 6, Y1 + 30
    e.quad('mat_earth', (x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), [(x0 / tile, y0 / tile), (x1 / tile, y0 / tile), (x1 / tile, y1 / tile), (x0 / tile, y1 / tile)], (0, 0, 1))
    e.collider((x0, y0, -1), (x1, y1, 0))
    boundary(e)
    path(e)
    Q.church(e)
    e.collider((-1.4, 50.6, 0), (5.4, 57.4, 17))
    e.collider((-3.5, 57.4, 0), (7.5, 79, 11))
    mausoleum(e, -18, 90.5)
    mausoleum(e, 25.5, 84, 2.4, 3.4)
    bell = watch_house(e, 23, 46)
    for x, y in ((-3, 40.5), (10, 47.5), (-9, 66), (14.5, 74)):
        lamp_post(e, x, y)
    for x, y, tall in ((-9, 46, 11), (10, 41.5, 7), (-23, 44, 9), (-24, 76, 12), (28, 58, 11), (17.5, 91, 9), (-2, 93, 8), (22, 76, 8)):
        Q.yew(e, x, y, tall)
        e.collider((x - .5, y - .5, 0), (x + .5, y + .5, 3))
    yard(e)
    return e, bell


def main():
    kit.reset_scene()
    textures = {'mat_earth': E.earth(), 'mat_flagstone': E.flagstone(), 'mat_stone': E.stone(), 'mat_brick': E.brick(), 'mat_clapboard': E.clapboard(), 'mat_slate': E.slate(), 'mat_wood': E.wood(), 'mat_iron': E.iron(), 'mat_glass': E.glass()}
    materials = []
    for name in MATERIALS:
        if name == 'mat_glow':
            image = materials[-1].node_tree.nodes['Image Texture'].image
        else:
            image = E.save_rgb(f'env_{name[4:]}', textures[name])
        materials.append(E.plain_material(name, image))

    e, bell = build()
    obj = e.finish('env_st_ambrose', materials)
    print('TRIS env_st_ambrose', sum(len(p.vertices) - 2 for p in obj.data.polygons), 'colliders', len(e.colliders), 'lights', len(Q.lights))

    scene = bpy.context.scene
    world = bpy.data.worlds.new('night')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.26, .32, .42, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = 1.1
    scene.world = world
    for i, (location, energy, colour) in enumerate(Q.lights):
        data = bpy.data.lights.new(f'gas_{i}', 'POINT')
        data.energy = energy * 7
        data.color = colour
        data.shadow_soft_size = .14
        light = bpy.data.objects.new(f'gas_{i}', data)
        light.location = location
        scene.collection.objects.link(light)

    os.makedirs(kit.EXPORTS, exist_ok=True)
    E.bake_lightmap(obj, 'lm_st_ambrose', size=2048, samples=int(os.environ.get('BAKE_SAMPLES', 64)), exposure=1.0)

    extras = e.collision_objects()
    extras.append(empty('SPAWN_player', (0, Y0 + 1.6, 0)))
    extras.append(empty('INT_gate', (0, Y0 + .4, 0)))
    extras.append(empty('INT_bell', (bell[0], bell[1], 0)))
    for i, (x, y) in enumerate(GRAVES):
        extras.append(empty(f'INT_grave_{i + 1}', (x, y, 0)))
    for i, (x, y) in enumerate(PATROL):
        extras.append(empty(f'SPAWN_patrol_{i + 1}', (x, y, 0)))
    extras.append(empty('SPAWN_watch_house', (23, 49, 0)))
    extras.append(empty('SPAWN_rival', (-14, 62, 0)))
    kit.export(obj, 'env_st_ambrose', extra=extras, baked=True)
    kit.save_blend('env_st_ambrose')


main()
