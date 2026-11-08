"""The Kovar electric hearse, and a mounted constable. The sheet has no vehicles, so the hearse follows the GDD: black, glass-sided, silent, bought on credit."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env as E
import kit
from env import Env, empty

MATERIALS = ['mat_wood', 'mat_iron', 'mat_stone', 'mat_glass', 'mat_cloth', 'mat_glow']
BLACK = (.34, .33, .36)
BRASS = (1.0, .78, .42)
RED = (.62, .2, .14)      # Mahogany and running gear.
LENGTH, WIDTH = 4.4, 1.5
MAT_OBJECTS = []


def wheel(radius):
    """A tall carriage wheel with red spokes, axle along X, centred on its own origin so the game can spin it."""
    e = Env(MATERIALS)
    n = 24
    rim = []
    p = lambda a, r, x: (x, math.cos(a) * r, math.sin(a) * r)
    e.tint = (.10, .08, .07)
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        for x, f in ((-.045, -1), (.045, 1)):
            e.quad('mat_wood', p(a0, radius * .88, x), p(a1, radius * .88, x), p(a1, radius, x), p(a0, radius, x), [(0, 0), (.3, 0), (.3, .1), (0, .1)], (f, 0, 0))
        e.quad('mat_wood', p(a0, radius, -.045), p(a1, radius, -.045), p(a1, radius, .045), p(a0, radius, .045), [(0, 0), (.3, 0), (.3, .1), (0, .1)], (0, math.cos(a0), math.sin(a0)))
        e.quad('mat_wood', p(a1, radius * .88, -.045), p(a0, radius * .88, -.045), p(a0, radius * .88, .045), p(a1, radius * .88, .045), [(0, 0), (.3, 0), (.3, .1), (0, .1)], (0, -math.cos(a0), -math.sin(a0)))
    e.tint = RED
    for i in range(14):
        a = math.tau * i / 14
        e.cylinder('mat_wood', (0, math.cos(a) * radius * .14, math.sin(a) * radius * .14), (0, math.cos(a) * radius * .88, math.sin(a) * radius * .88), .026, .016, 6, False, .5)
    e.cylinder('mat_wood', (-.06, 0, 0), (.06, 0, 0), radius * .2, radius * .2, 12, True, .3)
    e.tint = BRASS
    e.cylinder('mat_wood', (-.11, 0, 0), (.11, 0, 0), radius * .1, radius * .08, 10, True, .3)
    e.tint = (1, 1, 1)
    return e


def fender(e, x0, x1, cy, cz, radius, a0, a1):
    """A curved mudguard over a wheel, both faces, in black lacquer."""
    n = 10
    for i in range(n):
        p, q = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        at = lambda a, x: (x, cy + math.cos(a) * radius, cz + math.sin(a) * radius)
        up = (0, math.cos(p), math.sin(p))
        e.quad('mat_wood', at(p, x0), at(p, x1), at(q, x1), at(q, x0), [(0, 0), (.5, 0), (.5, .3), (0, .3)], up)
        e.quad('mat_wood', at(p, x1), at(p, x0), at(q, x0), at(q, x1), [(0, 0), (.5, 0), (.5, .3), (0, .3)], (0, -up[1], -up[2]))


def hearse_body():
    """The Kovar hearse, from kovar_carriage_house_hearse.jpg: a tall mahogany-framed glass cabin on black lacquered panels, a tufted seat ahead of it, brass lamps on the dash."""
    e = Env(MATERIALS)
    L, W = LENGTH, WIDTH
    floor, belt, roof = .82, 1.22, 2.3
    y0, y1 = -L / 2, L / 2
    cab = y1 - 1.55          # Cabin behind, driver's seat and dash ahead.
    half = W / 2
    # Black lower body, tucked under at the sill as a coach body is.
    e.tint = BLACK
    for sign in (-1, 1):
        rows = [(floor - .14, half - .16), (floor, half - .04), (floor + .12, half), (belt, half)]
        for (za, wa), (zb, wb) in zip(rows, rows[1:]):
            e.quad('mat_wood', (sign * wa, y0, za), (sign * wa, cab, za), (sign * wb, cab, zb), (sign * wb, y0, zb), [(0, 0), (2, 0), (2, .5), (0, .5)], (sign, 0, 0))
    e.box('mat_wood', (-half + .16, y0, floor - .14), (half - .16, cab, floor), .9, 'yYz')
    e.box('mat_wood', (-half, y0, floor), (half, y0 + .02, belt), .9, 'y')
    # Raised door panels and their mouldings, in red line.
    e.tint = RED
    for sign in (-1, 1):
        for a, b in ((y0 + .14, (y0 + cab) / 2 - .05), ((y0 + cab) / 2 + .05, cab - .14)):
            x = sign * (half + .006)
            for lo, hi in (((a, belt - .06), (b, belt - .03)), ((a, floor + .1), (b, floor + .13))):
                e.quad('mat_wood', (x, lo[0], lo[1]), (x, hi[0], lo[1]), (x, hi[0], hi[1]), (x, lo[0], hi[1]), [(0, 0), (1, 0), (1, .1), (0, .1)], (sign, 0, 0))
            for s in (a, b - .03):
                e.quad('mat_wood', (x, s, floor + .1), (x, s + .03, floor + .1), (x, s + .03, belt - .03), (x, s, belt - .03), [(0, 0), (.1, 0), (.1, 1), (0, 1)], (sign, 0, 0))
        e.cylinder('mat_iron', (sign * (half + .03), (y0 + cab) / 2 + .2, belt - .1), (sign * (half + .03), (y0 + cab) / 2 + .32, belt - .1), .014, .014, 6, True, .2)
    # The cabin's frame: pillars, belt rail, cant rail.
    e.tint = RED
    pillars = (y0, y0 + (cab - y0) * .37, y0 + (cab - y0) * .72, cab)
    for x in (-half, half):
        for y in pillars:
            e.box('mat_wood', (x - .045, y - .045, belt), (x + .045, y + .045, roof), .6, 'xXyY')
        e.box('mat_wood', (x - .05, y0, belt - .03), (x + .05, cab, belt + .05), .7, 'xXyYZ')
        e.box('mat_wood', (x - .05, y0, roof - .09), (x + .05, cab, roof), .7, 'xXyYz')
    e.box('mat_wood', (-half, cab - .05, belt - .03), (half, cab + .05, belt + .05), .7, 'yYZ')
    e.box('mat_wood', (-half, cab - .05, roof - .09), (half, cab + .05, roof), .7, 'yYz')
    e.box('mat_wood', (-half, y0 - .05, belt - .03), (half, y0 + .05, belt + .05), .7, 'yYZ')
    e.box('mat_wood', (-half, y0 - .05, roof - .09), (half, y0 + .05, roof), .7, 'yYz')
    # Glass, with drawn curtains at the corners of each light.
    e.tint = (1, 1, 1)
    for x, f in ((-half, -1), (half, 1)):
        for a, b in zip(pillars, pillars[1:]):
            e.quad('mat_glass', (x, a, belt + .05), (x, b, belt + .05), (x, b, roof - .09), (x, a, roof - .09), [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (f, 0, 0))
    e.quad('mat_glass', (-half, y0, belt + .05), (half, y0, belt + .05), (half, y0, roof - .09), (-half, y0, roof - .09), [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (0, -1, 0))
    e.quad('mat_glass', (-half, cab, belt + .05), (half, cab, belt + .05), (half, cab, roof - .09), (-half, cab, roof - .09), [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (0, 1, 0))
    e.tint = (.48, .42, .3)
    for x, f in ((-half + .01, -1), (half - .01, 1)):
        for a, b in zip(pillars, pillars[1:]):
            for s, t in ((a + .03, a + .22), (b - .22, b - .03)):
                e.quad('mat_cloth', (x, s, belt + .08), (x, t, belt + .08), (x, t, roof - .1), (x, s, roof - .1), [(0, 0), (.4, 0), (.4, 1), (0, 1)], (f, 0, 0))
    for s, t in ((-half + .05, -half + .36), (half - .36, half - .05)):
        e.quad('mat_cloth', (s, cab - .01, belt + .08), (t, cab - .01, belt + .08), (t, cab - .01, roof - .1), (s, cab - .01, roof - .1), [(0, 0), (.4, 0), (.4, 1), (0, 1)], (0, 1, 0))
    # A low curved roof, a shade proud of the frame.
    e.tint = (.09, .08, .08)
    crown = [(-half - .07, roof), (-half + .1, roof + .08), (-half * .45, roof + .13), (half * .45, roof + .13), (half - .1, roof + .08), (half + .07, roof)]
    for (ax, az), (bx, bz) in zip(crown, crown[1:]):
        e.quad('mat_cloth', (ax, y0 - .08, az), (bx, y0 - .08, bz), (bx, cab + .08, bz), (ax, cab + .08, az), [(0, 0), (.6, 0), (.6, 2), (0, 2)], (0, 0, 1))
    for y, f in ((y0 - .08, -1), (cab + .08, 1)):
        for (ax, az), (bx, bz) in zip(crown, crown[1:]):
            e.quad('mat_wood', (ax, y, roof - .01), (bx, y, roof - .01), (bx, y, bz), (ax, y, az), [(0, 0), (.5, 0), (.5, .1), (0, .1)], (0, f, 0))
    e.tint = RED
    e.box('mat_wood', (-half - .07, y0 - .08, roof - .02), (half + .07, cab + .08, roof + .01), .7, 'xXyYz')
    # The driver's box: a black well, red rail, tufted seat, curved dash.
    e.tint = BLACK
    e.box('mat_wood', (-half, cab + .05, floor - .06), (half, y1 - .3, floor + .34), .8, 'xXyYZ')
    dash = [(y1 - .3, floor + .34), (y1 - .26, floor + .46), (y1 - .2, floor + .6), (y1 - .17, floor + .74)]
    for (ya, za), (yb, zb) in zip(dash, dash[1:]):
        for s, t in ((-half, half),):
            e.quad('mat_wood', (s, ya, za), (t, ya, za), (t, yb, zb), (s, yb, zb), [(0, 0), (1, 0), (1, .3), (0, .3)], (0, 1, .4))
            e.quad('mat_wood', (t, ya, za), (s, ya, za), (s, yb, zb), (t, yb, zb), [(0, 0), (1, 0), (1, .3), (0, .3)], (0, -1, -.4))
    e.tint = (.2, .2, .13)
    e.box('mat_cloth', (-half + .08, cab + .1, floor + .34), (half - .08, cab + .78, floor + .5), .4, 'xXyYZ')
    e.box('mat_cloth', (-half + .08, cab + .06, floor + .34), (half - .08, cab + .16, belt + .4), .4, 'xXyYZ')
    e.tint = RED
    for x in (-half, half):
        e.box('mat_wood', (x - .03, cab + .1, floor + .44), (x + .03, cab + .9, floor + .5), .6, 'xXyYZ')
    # Fenders over all four wheels.
    e.tint = (.08, .08, .08)
    for sign in (-1, 1):
        a, b = sorted((sign * (half + .02), sign * (half + .2)))
        fender(e, a, b, y0 + .72, .62, .68, math.radians(15), math.radians(170))
        fender(e, a, b, y1 - .75, .5, .56, math.radians(10), math.radians(165))
    # Brass lamps and their brackets on the dash.
    for x in (-half - .06, half + .06):
        e.tint = BRASS
        e.cylinder('mat_iron', (x, y1 - .3, floor + .48), (x, y1 - .3, floor + .72), .075, .085, 10, True, .3)
        e.cylinder('mat_iron', (x, y1 - .3, floor + .72), (x, y1 - .3, floor + .84), .05, .02, 8, True, .3)
        e.cylinder('mat_iron', (x, y1 - .22, floor + .6), (x, y1 - .13, floor + .6), .07, .1, 10, False, .3)
        e.tint = (1, 1, 1)
        e.quad('mat_glow', (x - .08, y1 - .13, floor + .52), (x + .08, y1 - .13, floor + .52), (x + .08, y1 - .13, floor + .68), (x - .08, y1 - .13, floor + .68), [(.56, .2), (.69, .2), (.69, .8), (.56, .8)], (0, 1, 0))
    e.tint = BLACK
    e.cylinder('mat_iron', (0, y1 - .5, floor + .4), (.12, y1 - .85, floor + .86), .014, .014, 6, False)
    # Two small red lamps at the back, a late-century nod to the carriage laws.
    for x in (-W / 2 + .12, W / 2 - .12):
        e.tint = (1, .25, .15)
        e.quad('mat_glow', (x - .05, y0 - .06, floor + .1), (x + .05, y0 - .06, floor + .1), (x + .05, y0 - .06, floor + .24), (x - .05, y0 - .06, floor + .24), [(.56, .2), (.69, .2), (.69, .8), (.56, .8)], (0, -1, 0))
    # Leaf springs, in the red of the running gear, and the axles.
    e.tint = RED
    for y, r in ((y0 + .72, .62), (y1 - .75, .5)):
        e.cylinder('mat_iron', (-half - .08, y, r), (half + .08, y, r), .022, .022, 6, False)
        for sign in (-1, 1):
            arc = [(sign * (half - .22), y + math.sin(t) * .5, r + .08 + (1 - math.cos(t)) * .36) for t in [-.9, -.45, 0, .45, .9]]
            for p, q in zip(arc, arc[1:]):
                e.cylinder('mat_iron', p, q, .026, .026, 6, False, .3)
    e.tint = (.1, .09, .08)
    e.box('mat_iron', (-.35, -.8, .42), (.35, .5, .66), .5, 'xXyYzZ')
    e.tint = (1, 1, 1)
    return e


def runabout_body():
    """A two-seat gasoline runabout: a sprung buggy with an engine under the seat, tiller steering, one brass lamp."""
    e = Env(MATERIALS)
    W, L = 1.2, 2.7
    y0, y1 = -L / 2, L / 2
    e.tint = (.24, .1, .08)
    e.box('mat_wood', (-W / 2, y0, .62), (W / 2, y1 - .25, .74), .8, 'xXyYzZ')
    e.box('mat_wood', (-W / 2, y0, .74), (W / 2, y0 + 1.15, 1.08), .8, 'xXyYZ')
    # The dash curves up at the front.
    e.box('mat_wood', (-W / 2, y1 - .36, .74), (W / 2, y1 - .28, 1.1), .6, 'xXyYZ')
    e.tint = (.1, .09, .08)
    e.box('mat_cloth', (-W / 2 + .06, y0 + .35, 1.08), (W / 2 - .06, y0 + 1.05, 1.2), .5, 'xXyYZ')
    e.box('mat_cloth', (-W / 2 + .06, y0 + .25, 1.08), (W / 2 - .06, y0 + .38, 1.62), .5, 'xXyYZ')
    # A folded hood behind the seat, in black leather.
    e.cylinder('mat_cloth', (-W / 2 + .08, y0 + .2, 1.5), (W / 2 - .08, y0 + .2, 1.5), .14, .14, 10, True, .5)
    # Engine and tank: the part everyone can hear.
    e.tint = BRASS
    e.cylinder('mat_iron', (0, y0 + .15, .78), (0, y0 + .8, .78), .12, .12, 10, True, .4)
    e.cylinder('mat_iron', (-.3, y1 - .3, 1.05), (-.3, y1 - .15, 1.05), .1, .13, 10, True, .3)
    e.cylinder('mat_iron', (.1, y0 + 1.2, 1.0), (.25, y0 + 1.55, 1.35), .016, .016, 4, False)
    e.cylinder('mat_iron', (.25, y0 + 1.55, 1.35), (.05, y0 + 1.55, 1.38), .016, .016, 4, False)
    e.tint = (1, 1, 1)
    return e


COATS = {'bay': (.2, .13, .09), 'black': (.07, .065, .065), 'grey': (.42, .41, .39)}
HORSE_COAT = COATS['bay']
HORSE_DARK = (.07, .06, .055)     # Mane, tail, lower legs and hooves.
LEATHER = (.09, .07, .06)


def coat(name):
    global HORSE_COAT
    HORSE_COAT = COATS[name]


def hide(size=256):
    """A short coat, close to plain, so the tint gives the colour. A little dapple and a sheen along the grain."""
    n = E.noise_tile(size, 9, 61, 4)
    fine = E.noise_tile(size, 64, 62, 2)
    v = .62 + (n - .5) * .22 + (fine - .5) * .08
    return np.stack([v, v * .97, v * .94], axis=-1)


def loft(e, material, sections, sides=12, caps=(True, True)):
    """A tube through vertical ellipses (y, z, half width, half height), each one facing along Y. Bodies and necks."""
    rings = []
    for y, z, rx, rz in sections:
        rings.append([(rx * math.cos(math.tau * k / sides), y, z + rz * math.sin(math.tau * k / sides)) for k in range(sides)])
    length = 0.0
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        step = abs(sections[i + 1][0] - sections[i][0]) + abs(sections[i + 1][1] - sections[i][1])
        for k in range(sides):
            n = (k + 1) % sides
            out = (math.cos(math.tau * (k + .5) / sides), 0, math.sin(math.tau * (k + .5) / sides))
            e.quad(material, a[k], a[n], b[n], b[k], [(k / sides, length), ((k + 1) / sides, length), ((k + 1) / sides, length + step), (k / sides, length + step)], out)
        length += step
    for ring, cap, facing in ((rings[0], caps[0], (0, -1, 0)), (rings[-1], caps[1], (0, 1, 0))):
        if not cap:
            continue
        centre = tuple(sum(p[i] for p in ring) / sides for i in range(3))
        for k in range(sides):
            e.quad(material, centre, ring[k], ring[(k + 1) % sides], centre, [(0, 0), (.1, 0), (.1, .1), (0, 0)], facing)


def pivot(obj, point):
    """Moves an object's origin to `point` without moving its geometry, so the game can turn it about there."""
    obj.data.transform(Matrix.Translation(-Vector(point)))
    obj.location = point


def horse_body(e):
    """A light carriage horse, about fifteen hands: barrel, deep chest, rounded quarters and a tail. The neck and legs are their own pieces."""
    e.tint = HORSE_COAT
    loft(e, 'mat_cloth', [
        (-.99, 1.22, .05, .07), (-.93, 1.2, .2, .24), (-.8, 1.17, .28, .32), (-.56, 1.16, .31, .35), (-.26, 1.13, .32, .37),
        (.05, 1.14, .33, .37), (.34, 1.19, .3, .36), (.57, 1.25, .26, .34), (.73, 1.31, .19, .27), (.82, 1.37, .08, .12),
    ], 14)
    e.tint = HORSE_DARK
    # The tail: a thick dock, then hair falling nearly to the hocks.
    e.cylinder('mat_cloth', (0, -.95, 1.32), (0, -1.06, 1.08), .06, .07, 8, True, .5)
    e.cylinder('mat_cloth', (0, -1.06, 1.08), (0, -1.1, .62), .07, .035, 8, True, .5)


def horse_neck():
    """Neck and head, turning at the withers so the head can nod with the stride."""
    e = Env(MATERIALS)
    e.tint = HORSE_COAT
    loft(e, 'mat_cloth', [(.48, 1.4, .2, .3), (.66, 1.58, .155, .26), (.82, 1.76, .12, .2), (.96, 1.92, .1, .145), (1.05, 2.02, .085, .1)], 12, (False, False))
    loft(e, 'mat_cloth', [(1.0, 2.05, .07, .07), (1.1, 2.0, .1, .12), (1.24, 1.88, .088, .105), (1.37, 1.77, .078, .092), (1.47, 1.69, .074, .085), (1.53, 1.64, .066, .072), (1.57, 1.61, .04, .045)], 12)
    for x in (-1, 1):
        e.cylinder('mat_cloth', (x * .05, 1.06, 2.08), (x * .065, 1.02, 2.24), .028, .006, 6, True, .3)
        # Dark eyes under the brow.
        e.tint = HORSE_DARK
        e.cylinder('mat_cloth', (x * .085, 1.2, 1.94), (x * .1, 1.2, 1.94), .022, .022, 6, True, .2)
        e.tint = HORSE_COAT
    e.tint = HORSE_DARK
    crest = [(1.06, 2.12), (.95, 2.0), (.82, 1.86), (.68, 1.72), (.54, 1.58), (.46, 1.5)]
    for (ya, za), (yb, zb) in zip(crest, crest[1:]):
        e.box('mat_cloth', (-.025, min(ya, yb), min(za, zb) - .08), (.025, max(ya, yb), max(za, zb) + .03), .4, 'xXyYzZ')
    e.cylinder('mat_cloth', (0, 1.1, 2.1), (0, 1.18, 1.98), .04, .02, 6, True, .3)
    # The bridle, blinkers and bit.
    e.tint = LEATHER
    for x in (-1, 1):
        e.box('mat_cloth', (x * .1 - .012, 1.12, 1.9), (x * .1 + .012, 1.24, 2.0), .3, 'xXyYzZ')
        e.cylinder('mat_cloth', (x * .09, 1.05, 2.04), (x * .07, 1.47, 1.68), .01, .01, 4, False)
    e.cylinder('mat_cloth', (-.1, 1.36, 1.8), (.1, 1.36, 1.8), .01, .01, 4, False)
    e.tint = BRASS
    e.cylinder('mat_cloth', (-.075, 1.47, 1.66), (.075, 1.47, 1.66), .012, .012, 6, True)
    e.tint = (1, 1, 1)
    obj = e.finish('neck', MAT_OBJECTS)
    pivot(obj, (0, .52, 1.45))
    return obj


def collar(e):
    """A collar and hames at the base of the neck, the pad on the back, and the girth under the belly."""
    e.tint = LEATHER
    sides = 12
    ring = [(math.cos(math.tau * k / sides) * .23, .6 + math.sin(math.tau * k / sides) * -.04, 1.5 + math.sin(math.tau * k / sides) * .33) for k in range(sides)]
    for k in range(sides):
        e.cylinder('mat_cloth', ring[k], ring[(k + 1) % sides], .05, .05, 8, False, .3)
    e.tint = BRASS
    for x in (-1, 1):
        e.cylinder('mat_cloth', (x * .26, .62, 1.3), (x * .2, .6, 1.86), .015, .012, 6, True)
    e.tint = LEATHER
    e.box('mat_cloth', (-.2, .02, 1.48), (.2, .32, 1.56), .4, 'xXyYzZ')
    ring = [(math.cos(math.tau * k / sides) * .335, .2, 1.14 + math.sin(math.tau * k / sides) * .38) for k in range(sides)]
    for k in range(sides):
        e.cylinder('mat_cloth', ring[k], ring[(k + 1) % sides], .018, .018, 6, False, .3)


def saddle(e):
    """A plain English saddle and girth, with irons hanging."""
    e.tint = LEATHER
    loft(e, 'mat_cloth', [(-.3, 1.49, .2, .08), (-.15, 1.48, .24, .1), (.12, 1.5, .24, .1), (.28, 1.56, .14, .1)], 10)
    sides = 12
    ring = [(math.cos(math.tau * k / sides) * .335, .12, 1.14 + math.sin(math.tau * k / sides) * .38) for k in range(sides)]
    for k in range(sides):
        e.cylinder('mat_cloth', ring[k], ring[(k + 1) % sides], .02, .02, 6, False, .3)
    for x in (-1, 1):
        e.cylinder('mat_cloth', (x * .25, 0, 1.47), (x * .34, .02, .92), .012, .012, 4, False)
        e.tint = (.5, .5, .52)
        e.box('mat_cloth', (x * .34 - .05, -.02, .86), (x * .34 + .05, .06, .9), .3, 'xXyYzZ')
        e.tint = LEATHER


def leg_parts(front, side):
    """The upper leg turns at the shoulder or hip; the lower at the knee or hock. Each centred on its own joint."""
    upper = Env(MATERIALS)
    lower = Env(MATERIALS)
    upper.tint = HORSE_COAT
    if front:
        upper.cylinder('mat_cloth', (0, .05, .14), (0, 0, -.5), .1, .062, 10, True, .6)
        upper.cylinder('mat_cloth', (0, 0, -.46), (0, 0, -.56), .062, .062, 10, True, .3)
        drop, knee = .52, (0, 0, -.52)
    else:
        upper.cylinder('mat_cloth', (0, .06, .12), (0, -.08, -.5), .14, .072, 10, True, .6)
        upper.cylinder('mat_cloth', (0, -.09, -.48), (0, -.11, -.6), .066, .058, 10, True, .3)
        drop, knee = .57, (0, -.1, -.57)
    lower.tint = HORSE_COAT
    lower.cylinder('mat_cloth', (0, 0, 0), (0, 0, -.2), .047, .042, 8, True, .5)
    lower.tint = HORSE_DARK
    reach = 1.12 - drop
    lower.cylinder('mat_cloth', (0, 0, -.2), (0, 0, -reach + .2), .042, .042, 8, True, .5)
    lower.cylinder('mat_cloth', (0, 0, -reach + .2), (0, .02, -reach + .12), .056, .052, 8, True, .3)
    lower.cylinder('mat_cloth', (0, .02, -reach + .12), (0, .05, -reach + .06), .042, .046, 8, True, .3)
    lower.tint = (.04, .035, .03)
    lower.cylinder('mat_cloth', (0, .05, -reach + .06), (0, .07, -reach), .05, .066, 10, True, .3)
    lower.tint = (1, 1, 1)
    name = ('f' if front else 'r') + ('l' if side > 0 else 'r')
    top = upper.finish(f'leg_{name}', MAT_OBJECTS)
    shin = lower.finish(f'shin_{name}', MAT_OBJECTS)
    shin.parent = top
    shin.location = knee
    top.location = (side * (.16 if front else .17), .5 if front else -.66, 1.12)
    return [top, shin]


def carriage_body():
    """The running gear, the box seat and the shafts. The cabin hangs on its springs as a piece of its own."""
    e = Env(MATERIALS)
    y_front, y_rear = -2.2, -3.6
    # Perch and axles, in the red of the running gear.
    e.tint = RED
    e.cylinder('mat_wood', (0, y_front + .2, .55), (0, y_rear - .1, .62), .04, .04, 6, False)
    for y, r in ((y_front, .44), (y_rear, .56)):
        e.cylinder('mat_wood', (-.78, y, r), (.78, y, r), .025, .025, 6, False)
        for sign in (-1, 1):
            arc = [(sign * .5, y + math.sin(t) * .32, r + .12 + (1 - math.cos(t)) * .22) for t in [-.9, -.45, 0, .45, .9]]
            for p, q in zip(arc, arc[1:]):
                e.cylinder('mat_wood', p, q, .02, .02, 6, False, .3)
    # Shafts from the front axle to the collar, one each side of the horse.
    e.tint = (.12, .09, .07)
    for x in (-1, 1):
        e.cylinder('mat_wood', (x * .5, y_front + .1, .72), (x * .42, -.6, 1.12), .03, .028, 6, False)
        e.cylinder('mat_wood', (x * .42, -.6, 1.12), (x * .37, .62, 1.32), .028, .022, 6, True)
    e.box('mat_wood', (-.52, y_front + .02, .66), (.52, y_front + .12, .76), .5, 'xXyYzZ')
    # The driver's box: a tall black seat with a footboard sloping down in front.
    e.tint = (.1, .09, .09)
    e.box('mat_wood', (-.55, -2.05, .95), (.55, -1.7, 1.42), .8, 'xXyYZ')
    e.tint = (.22, .14, .1)
    e.box('mat_wood', (-.5, -2.02, 1.42), (.5, -1.72, 1.5), .4, 'xXyYZ')
    e.box('mat_wood', (-.5, -2.05, 1.5), (.5, -1.98, 1.78), .4, 'xXyYZ')
    e.tint = (.1, .09, .09)
    board = [(-1.7, 1.25), (-1.45, 1.05), (-1.3, .9)]
    for (ya, za), (yb, zb) in zip(board, board[1:]):
        e.quad('mat_wood', (-.5, ya, za), (.5, ya, za), (.5, yb, zb), (-.5, yb, zb), [(0, 0), (1, 0), (1, .3), (0, .3)], (0, .3, 1))
        e.quad('mat_wood', (.5, ya, za - .03), (-.5, ya, za - .03), (-.5, yb, zb - .03), (.5, yb, zb - .03), [(0, 0), (1, 0), (1, .3), (0, .3)], (0, -.3, -1))
    # Reins from the bit, over the collar, to the driver's hands.
    e.tint = LEATHER
    for x in (-1, 1):
        e.cylinder('mat_wood', (x * .075, 1.47, 1.66), (x * .2, .62, 1.86), .008, .008, 4, False)
        e.cylinder('mat_wood', (x * .2, .62, 1.86), (x * .12, -1.62, 1.66), .008, .008, 4, False)
    e.tint = (1, 1, 1)
    return e


def cabin():
    """A closed brougham: bowed glass front, a door each side, lamps at the front corners, and a low rounded roof."""
    e = Env(MATERIALS)
    y0, y1 = -3.95, -2.15
    floor, belt, roof = .82, 1.3, 1.92
    half = .64
    e.tint = (.08, .075, .08)
    for sign in (-1, 1):
        rows = [(floor - .16, half - .14), (floor, half - .03), (floor + .1, half), (belt, half)]
        for (za, wa), (zb, wb) in zip(rows, rows[1:]):
            e.quad('mat_wood', (sign * wa, y0, za), (sign * wa, y1, za), (sign * wb, y1, zb), (sign * wb, y0, zb), [(0, 0), (2, 0), (2, .5), (0, .5)], (sign, 0, 0))
        e.box('mat_wood', (sign * half - .045, y0, belt), (sign * half + .045, y0 + .08, roof), .5, 'xXyY')
        e.box('mat_wood', (sign * half - .045, y1 - .08, belt), (sign * half + .045, y1, roof), .5, 'xXyY')
        e.box('mat_wood', (sign * half - .045, (y0 + y1) / 2 - .04, belt), (sign * half + .045, (y0 + y1) / 2 + .04, roof), .5, 'xXyY')
        e.box('mat_wood', (sign * half - .05, y0, roof - .08), (sign * half + .05, y1, roof), .5, 'xXyYz')
    e.box('mat_wood', (-half + .14, y0, floor - .16), (half - .14, y1, floor), .8, 'yYz')
    e.box('mat_wood', (-half, y0, floor), (half, y0 + .03, belt), .8, 'y')
    e.box('mat_wood', (-half, y1 - .03, floor - .1), (half, y1, belt), .8, 'Y')
    # A thin red line round each door.
    e.tint = RED
    for sign in (-1, 1):
        x = sign * (half + .006)
        a, b = (y0 + y1) / 2 + .06, y1 - .14
        for lo, hi in (((a, belt - .06), (b, belt - .03)), ((a, floor + .08), (b, floor + .11))):
            e.quad('mat_wood', (x, lo[0], lo[1]), (x, hi[0], lo[1]), (x, hi[0], hi[1]), (x, lo[0], hi[1]), [(0, 0), (1, 0), (1, .1), (0, .1)], (sign, 0, 0))
        e.tint = BRASS
        e.cylinder('mat_wood', (sign * (half + .03), y1 - .3, belt - .14), (sign * (half + .03), y1 - .2, belt - .14), .014, .014, 6, True, .2)
        e.tint = RED
    e.tint = (1, 1, 1)
    for x, f in ((-half, -1), (half, 1)):
        for a, b in (((y0 + .08, (y0 + y1) / 2 - .04)), (((y0 + y1) / 2 + .04, y1 - .08))):
            e.quad('mat_glass', (x, a, belt + .04), (x, b, belt + .04), (x, b, roof - .1), (x, a, roof - .1), [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (f, 0, 0))
    e.quad('mat_glass', (-half, y1, belt + .04), (half, y1, belt + .04), (half, y1, roof - .1), (-half, y1, roof - .1), [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (0, 1, 0))
    e.tint = (.07, .065, .07)
    e.box('mat_wood', (-half, y0 - .02, belt), (half, y0, roof), .8, 'y')
    crown = [(-half - .06, roof), (-half + .1, roof + .07), (-half * .4, roof + .12), (half * .4, roof + .12), (half - .1, roof + .07), (half + .06, roof)]
    for (ax, az), (bx, bz) in zip(crown, crown[1:]):
        e.quad('mat_wood', (ax, y0 - .07, az), (bx, y0 - .07, bz), (bx, y1 + .07, bz), (ax, y1 + .07, az), [(0, 0), (.6, 0), (.6, 2), (0, 2)], (0, 0, 1))
    for y, f in ((y0 - .07, -1), (y1 + .07, 1)):
        for (ax, az), (bx, bz) in zip(crown, crown[1:]):
            e.quad('mat_wood', (ax, y, roof - .01), (bx, y, roof - .01), (bx, y, bz), (ax, y, az), [(0, 0), (.5, 0), (.5, .1), (0, .1)], (0, f, 0))
    for x in (-half - .07, half + .07):
        e.tint = BRASS
        e.cylinder('mat_wood', (x, y1 - .05, belt + .1), (x, y1 - .05, belt + .34), .06, .07, 10, True, .3)
        e.cylinder('mat_wood', (x, y1 - .05, belt + .34), (x, y1 - .05, belt + .44), .045, .015, 8, True, .3)
        e.tint = (1, 1, 1)
        e.quad('mat_glow', (x - .06, y1 + .02, belt + .14), (x + .06, y1 + .02, belt + .14), (x + .06, y1 + .02, belt + .3), (x - .06, y1 + .02, belt + .3), [(.56, .2), (.69, .2), (.69, .8), (.56, .8)], (0, 1, 0))
    e.tint = (1, 1, 1)
    obj = e.finish('cabin', MAT_OBJECTS)
    pivot(obj, (0, (y0 + y1) / 2, floor - .1))
    return obj


def van_body():
    """A tradesman's delivery van: a tall boxed body with a sign board, a seat up front, and the shafts."""
    e = carriage_body()
    e.tint = (.32, .27, .2)
    y0, y1 = -4.0, -2.05
    e.box('mat_wood', (-.7, y0, .8), (.7, y1, 2.25), .8, 'xXyYZ')
    e.tint = (.2, .15, .1)
    e.box('mat_wood', (-.78, y0 - .06, 2.25), (.78, y1 + .1, 2.34), .8, 'xXyYzZ')
    for x in (-.705, .705):
        for y in (y0 + .1, (y0 + y1) / 2, y1 - .1):
            e.box('mat_wood', (x - .02, y - .04, .8), (x + .02, y + .04, 2.25), .5, 'xXyY')
    e.tint = (1, 1, 1)
    return e


def horse_pieces(body_env, name, seat=None):
    """Finishes a horse-drawn model: its body, the neck and four jointed legs, and where a person sits."""
    obj = body_env.finish(name, MAT_OBJECTS)
    parts = [horse_neck()]
    for front in (True, False):
        for side in (1, -1):
            parts += leg_parts(front, side)
    if seat:
        parts.append(empty(*seat))
    return obj, parts


def main():
    kit.reset_scene()
    glass = E.glass()
    images = {'mat_wood': E.wood(), 'mat_iron': E.iron(), 'mat_stone': E.stone(), 'mat_glass': glass, 'mat_cloth': hide()}
    materials = []
    for name in MATERIALS:
        image = bpy.data.images['env_glass'] if name == 'mat_glow' else E.save_rgb(f'env_{name[4:]}', images[name])
        materials.append(E.plain_material(name, image))

    body = hearse_body().finish('hearse_body', materials)
    wheels = []
    for name, x, y, r in (('wheel_fl', 1, 1, .5), ('wheel_fr', -1, 1, .5), ('wheel_rl', 1, -1, .62), ('wheel_rr', -1, -1, .62)):
        obj = wheel(r).finish(name, materials)
        obj.location = (x * (WIDTH / 2 + .1), y * (LENGTH / 2 - .75 if y > 0 else LENGTH / 2 - .72), r)
        wheels.append(obj)
    print('TRIS prop_hearse', sum(kit.tri_count(o) for o in [body, *wheels]))
    kit.export(body, 'prop_hearse', extra=wheels)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in [body, *wheels]:
        bpy.data.objects.remove(obj)

    car = runabout_body().finish('runabout_body', materials)
    wheels = []
    for name, x, y, r in (('wheel_fl', 1, 1, .42), ('wheel_fr', -1, 1, .42), ('wheel_rl', 1, -1, .46), ('wheel_rr', -1, -1, .46)):
        obj = wheel(r).finish(name, materials)
        obj.location = (x * .68, y * .92, r)
        wheels.append(obj)
    print('TRIS prop_runabout', sum(kit.tri_count(o) for o in [car, *wheels]))
    wheels.append(empty('seat_driver', (0, -.85, .73)))
    kit.export(car, 'prop_runabout', extra=wheels)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in [car, *wheels]:
        bpy.data.objects.remove(obj)

    global MAT_OBJECTS
    MAT_OBJECTS = materials

    def ship(obj, parts, name):
        bpy.ops.object.select_all(action='DESELECT')
        print(f'TRIS {name}', sum(kit.tri_count(o) for o in [obj, *parts] if o.type == 'MESH'))
        everything = list({id(item): item for item in [obj, *parts, *[child for part in parts for child in part.children]]}.values())
        kit.export(obj, name, extra=everything[1:])
        for item in everything:
            bpy.data.objects.remove(item)

    # A mounted constable's horse, with the rider left to the game: he sits it in his own clothes.
    for name, hair in (('prop_mounted', 'black'), ('prop_rider', 'bay')):
        coat(hair)
        e = Env(MATERIALS)
        horse_body(e)
        saddle(e)
        obj, parts = horse_pieces(e, f'{name}_body', ('seat_rider', (0, .02, 1.2)))
        ship(obj, parts, name)

    coat('grey')
    e = van_body()
    horse_body(e)
    collar(e)
    obj, parts = horse_pieces(e, 'van_body', ('seat_driver', (0, -1.84, 1.03)))
    for wname, x, y, r in (('wheel_fl', .72, -2.2, .44), ('wheel_fr', -.72, -2.2, .44), ('wheel_rl', .8, -3.6, .56), ('wheel_rr', -.8, -3.6, .56)):
        wheel_obj = wheel(r).finish(wname, materials)
        wheel_obj.location = (x, y, r)
        parts.append(wheel_obj)
    ship(obj, parts, 'prop_van')

    coat('black')
    e = carriage_body()
    horse_body(e)
    collar(e)
    obj, parts = horse_pieces(e, 'carriage_body', ('seat_driver', (0, -1.84, 1.03)))
    parts.append(cabin())
    for wname, x, y, r in (('wheel_fl', .72, -2.2, .44), ('wheel_fr', -.72, -2.2, .44), ('wheel_rl', .76, -3.6, .56), ('wheel_rr', -.76, -3.6, .56)):
        wheel_obj = wheel(r).finish(wname, materials)
        wheel_obj.location = (x, y, r)
        parts.append(wheel_obj)
    ship(obj, parts, 'prop_carriage')


if __name__ == '__main__':
    main()
