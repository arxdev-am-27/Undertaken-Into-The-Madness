"""The Kovary villa entrance hall at night, and the grounds outside (prologue Scene 3).

build(origin) puts the hall with its front door in the -y wall, centred on origin.x. Outside: the porch, the gravel
sweep and the police carriage with its two lamps. drive() puts the carriage drive below the library window (+x of
the library) and returns the lamp rig to animate.
"""
import math

import bpy
from mathutils import Vector

from sets.library import M, box, cylinder, material, srgb

scene = bpy.context.scene

H = {
    'marble': None,
    'cream': material('hall_cream', srgb('cbbf9f'), .7, grain=(4, 4, 4), bump=.01),
    'panel': material('hall_panel', srgb('6b5a44'), .5, grain=(1, 1, 14), bump=.02),
    'door': material('hall_door', srgb('3b2414'), .4, grain=(1, 1, 16), bump=.04),
    'stone': material('hall_stone', srgb('8a8478'), .85, grain=(6, 6, 6), bump=.15),
    'gravel': material('hall_gravel', srgb('6e675a'), .95, grain=(30, 30, 30), bump=.3),
    'grass': material('hall_grass', srgb('1e2a18'), .95, grain=(12, 12, 12), bump=.2),
    'carriage': material('hall_carriage', srgb('121214'), .35),
    'flame': material('hall_flame', srgb('ffd090'), .1, emit=srgb('ffb050'), strength=25),
    'night_glass': material('hall_night_glass', srgb('0c1420'), .05, emit=srgb('101c30'), strength=.3),
}


def marble():
    """Black-and-white chequered marble: a checker texture over a polished bsdf."""
    mat = bpy.data.materials.new('hall_marble')
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = .18
    coord = nodes.new('ShaderNodeTexCoord')
    checker = nodes.new('ShaderNodeTexChecker')
    checker.inputs['Scale'].default_value = 1.0
    checker.inputs['Color1'].default_value = (*srgb('d8d2c4'), 1)
    checker.inputs['Color2'].default_value = (*srgb('1a1816'), 1)
    mapping = nodes.new('ShaderNodeMapping')
    mapping.inputs['Rotation'].default_value = (0, 0, math.radians(45))
    mapping.inputs['Scale'].default_value = (1.4, 1.4, 1.4)
    links.new(coord.outputs['Object'], mapping.inputs['Vector'])
    links.new(mapping.outputs['Vector'], checker.inputs['Vector'])
    links.new(checker.outputs['Color'], bsdf.inputs['Base Color'])
    return mat


H['marble'] = marble()


def light(name, kind, loc, energy, colour, size=.1, aim=None):
    data = bpy.data.lights.new(name, kind)
    data.energy, data.color = energy, colour
    if kind == 'AREA':
        data.size = size
    else:
        data.shadow_soft_size = size
    obj = bpy.data.objects.new(name, data)
    obj.location = loc
    if aim is not None:
        obj.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(obj)
    return obj


def build(ox):
    """The hall centred on x=ox: 6 m wide (x), y from -4 (front door wall) to 4.5, 4.6 m high."""
    X0, X1, Y0, Y1, HT = ox - 3, ox + 3, -4.0, 4.5, 4.6
    DW, DH = .7, 2.75                      # door leaf width, door height
    marble_floor = box('hall_floor', (X0, Y0, -.05), (X1, Y1, 0), H['marble'])
    marble_floor.data.materials[0] = H['marble']
    box('hall_ceiling', (X0, Y0, HT), (X1, Y1, HT + .05), M['plaster'])
    box('hall_wall_back', (X0, Y1, 0), (X1, Y1 + .1, HT), H['cream'])
    box('hall_wall_l', (X0 - .1, Y0, 0), (X0, Y1, HT), H['cream'])
    box('hall_wall_r', (X1, Y0, 0), (X1 + .1, Y1, HT), H['cream'])
    # Front wall around the door opening, with a fanlight over it
    for lo, hi in [((X0, Y0 - .3, 0), (ox - DW, Y0, HT)), ((ox + DW, Y0 - .3, 0), (X1, Y0, HT)),
                   ((ox - DW, Y0 - .3, DH + .55), (ox + DW, Y0, HT))]:
        box('hall_wall_front', lo, hi, H['cream'])
    box('fanlight', (ox - DW, Y0 - .2, DH + .05), (ox + DW, Y0 - .15, DH + .5), H['night_glass'])
    box('door_frame_top', (ox - DW - .08, Y0 - .02, DH), (ox + DW + .08, Y0 + .06, DH + .08), H['panel'], .01)
    for x in (ox - DW - .08, ox + DW):
        box('door_frame', (x, Y0 - .02, 0), (x + .08, Y0 + .06, DH), H['panel'], .01)
    # Wainscot and a dado rail all round
    for lo, hi in [((X0, Y0, 0), (X0 + .03, Y1, 1.1)), ((X1 - .03, Y0, 0), (X1, Y1, 1.1)),
                   ((X0, Y1 - .03, 0), (X1, Y1, 1.1))]:
        box('hall_wainscot', lo, hi, H['panel'])
    box('hall_cornice', (X0, Y0, HT - .18), (X1, Y1, HT), M['plaster'], .03)

    # The two door leaves, each on a hinge empty so it can swing in (+y)
    leaves = {}
    for side, hinge_x, sign in (('l', ox - DW, 1), ('r', ox + DW, -1)):
        hinge = bpy.data.objects.new(f'door_hinge_{side}', None)
        hinge.location = (hinge_x, Y0 + .03, 0)
        scene.collection.objects.link(hinge)
        leaf = box(f'door_leaf_{side}', (0, -.03, 0), (DW, .03, DH), H['door'], .01)
        leaf.location = (sign * DW / 2, 0, DH / 2)
        leaf.parent = hinge
        for z in (.5, 1.6):
            panel = box(f'door_panel_{side}', (0, 0, 0), (DW - .2, .015, .8), H['panel'], .01)
            panel.parent = hinge
            panel.location = (sign * DW / 2, .035, z + .4)
        knob = cylinder(f'door_knob_{side}', (0, 0, 0), .03, .06, M['brass'], 12)
        knob.parent = hinge
        knob.location = (sign * (DW - .08), .07, 1.05)
        knob.rotation_euler = (math.pi / 2, 0, 0)
        leaves[side] = hinge

    # Staircase up the right side to a landing, with a banister
    for i in range(16):
        y = 1.0 + i * .2
        box('stair', (ox + 1.2, y, 0), (ox + 2.6, y + .22, .18 * (i + 1)), M['walnut'] if i % 2 else H['panel'], .005)
    box('landing', (ox + 1.2, 4.2, 2.8), (X1, Y1, 2.95), M['walnut'], .01)
    for i in range(0, 16, 2):
        y = 1.1 + i * .2
        cylinder('baluster', (ox + 1.22, y, .18 * (i + 1) + .45), .018, .9, M['walnut'], 10)
    rail = box('banister', (ox + 1.18, 1.0, 0), (ox + 1.26, 4.3, .06), M['walnut'], .01)
    rail.rotation_euler.x = math.atan2(2.88, 3.2)
    rail.location = (ox + 1.22, 2.6, 2.3)
    cylinder('newel', (ox + 1.22, 1.05, .6), .06, 1.2, M['walnut'], 12)

    # Console table and mirror on the left wall; a long-case clock; a runner rug to the door
    box('console', (X0 + .05, -1.0, .8), (X0 + .5, .6, .86), M['walnut'], .01)
    for y in (-.95, .55):
        box('console_leg', (X0 + .1, y, 0), (X0 + .16, y + .05, .8), M['walnut'], .005)
    box('mirror_frame', (X0 + .02, -.8, 1.2), (X0 + .06, .4, 2.5), M['brass'], .02)
    box('mirror', (X0 + .06, -.7, 1.3), (X0 + .065, .3, 2.4), material('mirror', (.8, .8, .82), .02, metal=1))
    box('clock', (X0 + .05, 2.2, 0), (X0 + .55, 2.7, 2.2), M['walnut'], .02)
    cylinder('clock_face', (X0 + .56, 2.45, 1.8), .16, .01, M['paper'], 24).rotation_euler = (0, math.pi / 2, 0)
    box('runner', (ox - .7, Y0 + .1, 0), (ox + .7, 3.0, .01), M['rug'], .003)

    # Chandelier: a brass ring of candle flames, and two sconces flanking the door
    cylinder('chandelier_rod', (ox, 0, HT - .45), .015, .9, M['brass'], 8)
    bpy.ops.mesh.primitive_torus_add(major_radius=.45, minor_radius=.025, location=(ox, 0, HT - .95))
    bpy.context.object.data.materials.append(M['brass'])
    for i in range(8):
        a = i / 8 * math.tau
        p = (ox + .45 * math.cos(a), .45 * math.sin(a), HT - .87)
        cylinder('candle', (p[0], p[1], p[2] - .02), .012, .12, M['paper'], 8)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.012, segments=8, ring_count=6, location=(p[0], p[1], p[2] + .07))
        bpy.context.object.data.materials.append(H['flame'])
    light('chandelier', 'POINT', (ox, 0, HT - .8), 260, (1.0, .7, .42), .45)
    for x in (ox - 1.3, ox + 1.3):
        cylinder('sconce', (x, Y0 + .1, 2.0), .05, .2, M['brass'], 12)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.015, segments=8, ring_count=6, location=(x, Y0 + .14, 2.18))
        bpy.context.object.data.materials.append(H['flame'])
        light('sconce', 'POINT', (x, Y0 + .2, 2.2), 30, (1.0, .66, .38), .05)
    light('hall_bounce', 'AREA', (ox, 2.0, HT - .2), 60, (.9, .8, .7), 3.0, aim=(ox, 0, 0))

    # Outside: porch, steps, gravel sweep, grass, and the police carriage with its lamps
    box('porch', (ox - 2.2, Y0 - 2.2, -.05), (ox + 2.2, Y0 - .3, 0), H['stone'])
    for i in range(3):
        box('porch_step', (ox - 2.2, Y0 - 2.2 - (i + 1) * .35, -.05 - (i + 1) * .16), (ox + 2.2, Y0 - 2.2 - i * .35, -(i + 1) * .16), H['stone'])
    box('sweep', (ox - 12, Y0 - 20, -.6), (ox + 12, Y0 - 3.2, -.5), H['gravel'])
    box('lawn', (ox - 60, Y0 - 60, -.7), (ox + 60, Y0 - 3.2, -.6), H['grass'])
    cx, cy = ox + .6, Y0 - 7.5
    box('carriage_body', (cx - 1.6, cy - .7, .3), (cx + 1.2, cy + .7, 1.9), H['carriage'], .08)
    for wx in (cx - 1.1, cx + .8):
        for wy in (cy - .75, cy + .75):
            w = cylinder('wheel', (wx, wy, .05), .5, .06, H['carriage'], 24)
            w.rotation_euler = (math.pi / 2, 0, 0)
    for lx in (cx - 1.65, cx + 1.25):
        box('carriage_lamp', (lx - .08, cy - .78, 1.55), (lx + .08, cy - .62, 1.8), H['flame'], .01)
        light('carriage_lamp', 'POINT', (lx, cy - .9, 1.68), 40, (1.0, .7, .4), .05)
    porch_light = light('porch_spill', 'AREA', (ox, Y0 - .5, 2.6), 40, (1.0, .7, .45), 1.2, aim=(ox, Y0 - 1.5, 0))
    return {'leaves': leaves, 'door_y': Y0, 'porch_light': porch_light}


def drive():
    """Below the library window: lawn, the gravel drive, and a carriage with two lamps to move along it."""
    box('drive_lawn', (3.2, -40, -3.4), (70, 60, -3.3), H['grass'])
    box('drive_gravel', (9.5, -40, -3.3), (13.5, 60, -3.28), H['gravel'])
    rig = bpy.data.objects.new('drive_carriage', None)
    scene.collection.objects.link(rig)
    body = box('drive_carriage_body', (-.7, -1.4, 0), (.7, 1.2, 1.6), H['carriage'], .08)
    body.parent = rig
    body.location.z = .3
    for x in (-.78, .78):
        lamp = box('drive_lamp', (-.07, -.07, -.1), (.07, .07, .1), H['flame'], .01)
        lamp.parent = rig
        lamp.location = (x, -1.45, 1.5)
        l = light('drive_lamp_light', 'POINT', (0, 0, 0), 60, (1.0, .7, .4), .05)
        l.parent = rig
        l.location = (x, -1.6, 1.5)
    return rig
