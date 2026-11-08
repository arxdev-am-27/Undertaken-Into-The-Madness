"""Interior kit: panelled walls with openings, and the furniture the back rooms share."""
import math

from mathutils import Vector

THICK = .3


def wall(e, a, b, height, facing, openings=(), lower='mat_wood', upper='mat_paper', dado=.95, tile=1.4):
    """A wall from a to b. Openings are (s0, s1, z0, z1) along it. Door gaps, from the floor up, stay out of the collider."""
    a, b = Vector(a), Vector(b)
    length = (b - a).length
    along = (b - a).normalized()
    facing = Vector(facing)

    def at(s, z, d=0.0):
        return (a.x + along.x * s + facing.x * d, a.y + along.y * s + facing.y * d, z)

    xs = sorted({0.0, length, *[o[0] for o in openings], *[o[1] for o in openings]})
    bands = ((0, dado, lower, .9), (dado, height, upper, tile)) if dado else ((0, height, upper, tile),)
    for z0, z1, material, scale in bands:
        zs = sorted({z0, z1, *[v for o in openings for v in (o[2], o[3]) if z0 < v < z1]})
        for i in range(len(xs) - 1):
            for j in range(len(zs) - 1):
                s0, s1, c, d = xs[i], xs[i + 1], zs[j], zs[j + 1]
                if any(o[0] <= s0 and s1 <= o[1] and o[2] <= c and d <= o[3] for o in openings):
                    continue
                e.quad(material, at(s0, c), at(s1, c), at(s1, d), at(s0, d), [(s0 / scale, c / scale), (s1 / scale, c / scale), (s1 / scale, d / scale), (s0 / scale, d / scale)], facing)

    def strip(z0, z1, depth, material):
        cursor = 0.0
        spans = []
        for o in sorted(openings):
            if o[2] < z1 and o[3] > z0:
                if o[0] > cursor:
                    spans.append((cursor, o[0]))
                cursor = o[1]
        if cursor < length:
            spans.append((cursor, length))
        for s0, s1 in spans:
            e.quad(material, at(s0, z1, depth), at(s1, z1, depth), at(s1, z0, depth), at(s0, z0, depth), [(s0 / .8, 0), (s1 / .8, 0), (s1 / .8, .2), (s0 / .8, .2)], facing)
            e.quad(material, at(s0, z1), at(s1, z1), at(s1, z1, depth), at(s0, z1, depth), [(s0 / .8, 0), (s1 / .8, 0), (s1 / .8, .05), (s0 / .8, .05)], (0, 0, 1))

    strip(0, .2, .03, lower)
    if dado:
        strip(dado - .03, dado + .05, .04, lower)
    strip(height - .18, height, .1, 'mat_plaster')

    # The collider runs behind the wall, gaps left at doors.
    gaps = sorted(o for o in openings if o[2] < .1)
    cursor = 0.0
    spans = []
    for o in gaps:
        if o[0] > cursor:
            spans.append((cursor, o[0]))
        cursor = o[1]
    if cursor < length:
        spans.append((cursor, length))
    for s0, s1 in spans:
        p0, p1 = Vector(at(s0, 0, -THICK)), Vector(at(s1, 0, 0))
        e.collider((min(p0.x, p1.x), min(p0.y, p1.y), 0), (max(p0.x, p1.x), max(p0.y, p1.y), height))


def slab(e, material, x0, x1, y0, y1, z, up=True, tile=1.8):
    # A ceiling welded to the tops of the walls bakes black, so it hangs a hair below them.
    z = z if up else z - .004
    e.quad(material, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), [(x0 / tile, y0 / tile), (x1 / tile, y0 / tile), (x1 / tile, y1 / tile), (x0 / tile, y1 / tile)], (0, 0, 1 if up else -1))
    if up:
        e.collider((x0 - .3, y0 - .3, z - .3), (x1 + .3, y1 + .3, z))


def door_frame(e, cx, cy, width, tall, along_x):
    """Trim around a doorway."""
    t, d = .09, .05
    if along_x:
        e.box('mat_wood', (cx - width / 2 - t, cy - d, 0), (cx - width / 2, cy + d, tall + t), .7, 'xXyYZ')
        e.box('mat_wood', (cx + width / 2, cy - d, 0), (cx + width / 2 + t, cy + d, tall + t), .7, 'xXyYZ')
        e.box('mat_wood', (cx - width / 2, cy - d, tall), (cx + width / 2, cy + d, tall + t), .7, 'yYzZ')
    else:
        e.box('mat_wood', (cx - d, cy - width / 2 - t, 0), (cx + d, cy - width / 2, tall + t), .7, 'xXyYZ')
        e.box('mat_wood', (cx - d, cy + width / 2, 0), (cx + d, cy + width / 2 + t, tall + t), .7, 'xXyYZ')
        e.box('mat_wood', (cx - d, cy - width / 2, tall), (cx + d, cy + width / 2, tall + t), .7, 'xXzZ')


def table(e, x, y, w, d, tall=.76, top='mat_wood', solid=True):
    e.box(top, (x - w, y - d, tall - .05), (x + w, y + d, tall), .9)
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = x + sx * (w - .06), y + sy * (d - .06)
            e.box('mat_wood', (px - .03, py - .03, 0), (px + .03, py + .03, tall - .05), .7, 'xXyY')
    if solid:
        e.collider((x - w, y - d, 0), (x + w, y + d, tall))


def bookcase(e, x, y, width, tall, rng, along_x=True, deep=.26):
    """Shelves of spines against a wall, with `y` (or `x`) at the wall and the shelves running along it."""
    def box(u0, u1, v0, v1, z0, z1, material='mat_wood', faces='xXyYzZ', tile=.7):
        if along_x:
            e.box(material, (u0, v0, z0), (u1, v1, z1), tile, faces)
        else:
            e.box(material, (v0, u0, z0), (v1, u1, z1), tile, faces)

    u0, u1 = (x - width / 2, x + width / 2) if along_x else (y - width / 2, y + width / 2)
    v0, v1 = (y, y + deep) if along_x else (x, x + deep)
    v0, v1 = min(v0, v1), max(v0, v1)
    box(u0, u1, v0, v1, tall - .04, tall, faces='xXyYZ')
    for side in (u0, u1 - .04):
        box(side, side + .04, v0, v1, 0, tall, faces='xXyY')
    shelves = int(tall / .36)
    for i in range(shelves):
        z = .08 + i * .36
        box(u0, u1, v0, v1, z, z + .03, faces='yYzZ')
        u = u0 + .06
        while u < u1 - .08:
            w = rng.uniform(.03, .07)
            h = rng.uniform(.2, .3)
            e.tint = tuple(rng.uniform(.5, 1) for _ in range(3))
            box(u, u + w, v0 + .03, v1 - .03, z + .03, z + .03 + h, 'mat_cloth', 'xXyYZ', .3)
            u += w + rng.uniform(.002, .02)
        e.tint = (1, 1, 1)
    if along_x:
        e.collider((u0, v0, 0), (u1, v1, tall))
    else:
        e.collider((v0, u0, 0), (v1, u1, tall))


def jar(e, x, y, z, radius=.06, tall=.2):
    e.cylinder('mat_glass', (x, y, z), (x, y, z + tall), radius, radius, 6, True, .4)
    e.cylinder('mat_iron', (x, y, z + tall), (x, y, z + tall + .02), radius * .8, radius * .8, 6, True, .3)


def barrel(e, x, y, z=0, tall=.9, radius=.33):
    e.cylinder('mat_wood', (x, y, z), (x, y, z + tall * .5), radius * .85, radius, 8, False, .6)
    e.cylinder('mat_wood', (x, y, z + tall * .5), (x, y, z + tall), radius, radius * .85, 8, True, .6)
    for h in (.2, .8):
        e.cylinder('mat_iron', (x, y, z + tall * h - .02), (x, y, z + tall * h + .02), radius * 1.02, radius * 1.02, 8, False, .3)
    e.collider((x - radius, y - radius, z), (x + radius, y + radius, z + tall))


def chair(e, x, y, yaw):
    c, s = math.cos(yaw), math.sin(yaw)

    def rot(dx, dy):
        return (x + dx * c - dy * s, y + dx * s + dy * c)

    w = .22
    for dx, dy in ((-w, -w), (w, -w), (-w, w), (w, w)):
        px, py = rot(dx, dy)
        e.cylinder('mat_wood', (px, py, 0), (px, py, .46), .02, .02, 4, False)
    p = [rot(-w, -w), rot(w, -w), rot(w, w), rot(-w, w)]
    e.quad('mat_cloth', *[(a, b, .47) for a, b in p], [(0, 0), (.5, 0), (.5, .5), (0, .5)], (0, 0, 1))
    a, b = rot(-w, w), rot(w, w)
    e.quad('mat_wood', (*a, .47), (*b, .47), (*b, 1.02), (*a, 1.02), [(0, 0), (.5, 0), (.5, .6), (0, .6)], (rot(0, 1)[0] - x, rot(0, 1)[1] - y, 0))
    e.quad('mat_wood', (*a, .47), (*b, .47), (*b, 1.02), (*a, 1.02), [(0, 0), (.5, 0), (.5, .6), (0, .6)], (x - rot(0, 1)[0], y - rot(0, 1)[1], 0))


def oil_lamp(e, x, y, z, lights, energy=40):
    e.cylinder('mat_iron', (x, y, z), (x, y, z + .05), .07, .05, 6, False)
    e.cylinder('mat_glass', (x, y, z + .05), (x, y, z + .28), .05, .035, 6, False)
    e.quad('mat_glow', (x - .03, y - .05, z + .07), (x + .03, y - .05, z + .07), (x + .02, y - .04, z + .25), (x - .02, y - .04, z + .25), [(.56, .2), (.69, .2), (.69, .8), (.56, .8)], (0, -1, 0))
    lights.append((Vector((x, y - .22, z + .42)), energy, (1, .63, .26)))


def bake_and_export(e, obj, name, lights, extras, ambient=.4, size=2048, exposure=1.9):
    """The shared end of every interior: a dark world, point lights, a lightmap, then the export."""
    import os

    import bpy

    import env as E
    import kit

    print('TRIS', name, sum(len(p.vertices) - 2 for p in obj.data.polygons), 'lights', len(lights))
    scene = bpy.context.scene
    world = bpy.data.worlds.new('dark')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.04, .05, .07, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = ambient
    scene.world = world
    for i, (location, energy, colour) in enumerate(lights):
        data = bpy.data.lights.new(f'light_{i}', 'POINT')
        data.energy = energy
        data.color = colour
        data.shadow_soft_size = .1
        light = bpy.data.objects.new(f'light_{i}', data)
        light.location = location
        scene.collection.objects.link(light)
    E.bake_lightmap(obj, f'lm_{name[4:]}', size=size, samples=int(os.environ.get('BAKE_SAMPLES', 64)), exposure=exposure)
    kit.export(obj, name, extra=e.collision_objects() + extras, baked=True)
    kit.save_blend(name)
