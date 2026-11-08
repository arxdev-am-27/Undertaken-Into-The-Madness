"""The front parlor of Kovar & Sons: faded Victorian luxury, kept up for the customers who've stopped coming."""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env as E
import kit
from env import Env, empty

MATERIALS = ['mat_view', 'mat_paper', 'mat_boards', 'mat_plaster', 'mat_wood', 'mat_stone', 'mat_iron', 'mat_glass', 'mat_glow', 'mat_rug', 'mat_cloth', 'mat_sign_paper']
W, D, H = 6.3, 10.0, 3.6
lights = []


def wall(e, a, b, facing, openings=()):
    """A wall from a to b on the floor, with wainscot, dado rail and cornice. Openings are (s0, s1, z0, z1)."""
    a, b = Vector(a), Vector(b)
    length = (b - a).length
    along = (b - a).normalized()
    facing = Vector(facing)
    def at(s, z, d=0.0):
        return (a.x + along.x * s + facing.x * d, a.y + along.y * s + facing.y * d, z)
    xs = sorted({0.0, length, *[o[0] for o in openings], *[o[1] for o in openings]})
    for z0, z1, material, tile in ((0, .95, 'mat_wood', .9), (.95, H, 'mat_paper', 1.4)):
        zs = sorted({z0, z1, *[v for o in openings for v in (o[2], o[3]) if z0 < v < z1]})
        for i in range(len(xs) - 1):
            for j in range(len(zs) - 1):
                s0, s1, c, d = xs[i], xs[i + 1], zs[j], zs[j + 1]
                if any(o[0] <= s0 and s1 <= o[1] and o[2] <= c and d <= o[3] for o in openings):
                    continue
                e.quad(material, at(s0, c), at(s1, c), at(s1, d), at(s0, d), [(s0 / tile, c / tile), (s1 / tile, c / tile), (s1 / tile, d / tile), (s0 / tile, d / tile)], facing)

    def strip(z0, z1, depth, material='mat_wood'):
        spans = []
        cursor = 0.0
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
            e.quad(material, at(s0, z0), at(s1, z0), at(s1, z0, depth), at(s0, z0, depth), [(s0 / .8, 0), (s1 / .8, 0), (s1 / .8, .05), (s0 / .8, .05)], (0, 0, -1))

    strip(0, .22, .03)
    strip(.92, 1.0, .04)
    strip(H - .24, H, .16, 'mat_plaster')
    for k in range(int(length / 1.1)):
        s = .3 + k * 1.1
        if not any(o[0] - .9 < s < o[1] and o[2] < .9 for o in openings):
            for z0, z1 in ((.28, .86),):
                p = [at(s, z0, .012), at(s + .8, z0, .012), at(s + .8, z1, .012), at(s, z1, .012)]
                e.quad('mat_wood', *p, [(0, 0), (.8, 0), (.8, .6), (0, .6)], facing)


def sash(e, x0, x1, y, z0, z1, facing):
    fy = (0, 1, 0) if facing > 0 else (0, -1, 0)
    e.quad('mat_view', (x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), [(0, 0), (1, 0), (1, 1), (0, 1)], fy)
    # Glazing bars, so it reads as a window and not a picture.
    for i in (1, 2):
        bx = x0 + (x1 - x0) * i / 3
        e.box('mat_wood', (bx - .018, y, z0), (bx + .018, y + .03, z1), .5, 'xXY')
    for i in (1, 2, 3):
        bz = z0 + (z1 - z0) * i / 4
        e.box('mat_wood', (x0, y, bz - .014), (x1, y + .03, bz + .014), .5, 'zZY')
    for x in (x0 - .1, x1):
        e.box('mat_wood', (x, y, z0 - .1), (x + .1, y + facing * .08 if facing > 0 else y, z1 + .1), .8, 'xXZyY') if facing > 0 else None
    e.box('mat_wood', (x0 - .14, y, z1 + .05), (x1 + .14, y + .1, z1 + .2), .8, 'xXyYzZ')
    # Heavy drapes, tied back.
    for sx, sign in ((x0 - .1, 1), (x1 + .1, -1)):
        e.cylinder('mat_cloth', (sx + sign * .16, y + .1, .05), (sx + sign * .14, y + .1, 1.2), .17, .12, 6, False, .6)
        e.cylinder('mat_cloth', (sx + sign * .14, y + .1, 1.2), (sx + sign * .22, y + .1, z1 + .15), .12, .24, 6, False, .6)


def coffin(e, cx, cy, length, width, lid=True, yaw_x=False):
    def rx(dx, dy, z):
        return (cx + dx, cy + dy, z) if yaw_x else (cx + dy, cy + dx, z)

    shape = [(-length / 2, .30), (length * .12, .5), (length / 2, .34)]
    base, top = .62, 1.0
    outline = [(s[0], s[1] * width) for s in shape] + [(s[0], -s[1] * width) for s in reversed(shape)]
    n = len(outline)
    centre = Vector(rx(0, 0, 0))
    for i in range(n):
        a, b = outline[i], outline[(i + 1) % n]
        p = [Vector(rx(a[0], a[1], base)), Vector(rx(b[0], b[1], base)), Vector(rx(b[0], b[1], top)), Vector(rx(a[0], a[1], top))]
        e.quad('mat_wood', *p, [(0, 0), (1, 0), (1, .4), (0, .4)], ((p[0] + p[1]) / 2 - centre))
        lip = [Vector(rx(a[0] * 1.03, a[1] * 1.03, top)), Vector(rx(b[0] * 1.03, b[1] * 1.03, top)), Vector(rx(b[0] * .9, b[1] * .9, top + .1)), Vector(rx(a[0] * .9, a[1] * .9, top + .1))]
        e.quad('mat_wood', *lip, [(0, 0), (1, 0), (1, .2), (0, .2)], ((p[0] + p[1]) / 2 - centre) + Vector((0, 0, 1)))
        c = Vector(rx(0, 0, top + .16))
        e.quad('mat_wood', lip[2], lip[3], c, c, [(0, 0), (1, 0), (.5, .5), (.5, .5)], (0, 0, 1))
    for dx in (-length * .32, length * .32):
        for dy in (-width * .34, width * .34):
            e.cylinder('mat_wood', rx(dx, dy, 0), rx(dx, dy, base), .04, .03, 5, False)
        e.cylinder('mat_iron', rx(dx, -width * .54, .82), rx(dx + .22, -width * .54, .82), .012, .012, 4, False)
    lo, hi = Vector(rx(-length / 2, -width / 2, 0)), Vector(rx(length / 2, width / 2, top))
    e.collider((min(lo.x, hi.x), min(lo.y, hi.y), 0), (max(lo.x, hi.x), max(lo.y, hi.y), top))


def chair(e, x, y, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    def rot(dx, dy):
        return (x + dx * c - dy * s, y + dx * s + dy * c)
    w = .23
    for dx, dy in ((-w, -w), (w, -w), (-w, w), (w, w)):
        px, py = rot(dx, dy)
        e.cylinder('mat_wood', (px, py, 0), (px, py, .46), .022, .022, 4, False)
    p = [rot(-w, -w), rot(w, -w), rot(w, w), rot(-w, w)]
    e.quad('mat_cloth', *[(a, b, .47) for a, b in p], [(0, 0), (.5, 0), (.5, .5), (0, .5)], (0, 0, 1))
    a, b = rot(-w, w), rot(w, w)
    e.quad('mat_wood', (*a, .47), (*b, .47), (*b, 1.05), (*a, 1.05), [(0, 0), (.5, 0), (.5, .6), (0, .6)], (rot(0, 1)[0] - x, rot(0, 1)[1] - y, 0))
    e.quad('mat_wood', (*a, .47), (*b, .47), (*b, 1.05), (*a, 1.05), [(0, 0), (.5, 0), (.5, .6), (0, .6)], (x - rot(0, 1)[0], y - rot(0, 1)[1], 0))


def desk(e, x, y):
    """Tobias's desk, where the bills come to rest."""
    w, d = .85, .42
    e.box('mat_wood', (x - w, y - d, .72), (x + w, y + d, .78), .9)
    for sx in (-1, 1):
        e.box('mat_wood', (x + sx * w - (.5 if sx > 0 else 0), y - d + .03, 0), (x + sx * w + (0 if sx > 0 else .5), y + d - .03, .72), .9, 'xXyY')
    for z in (.1, .32, .54):
        e.box('mat_wood', (x + .38, y - d + .02, z), (x + .8, y - d + .03, z + .18), .6, 'y')
        e.cylinder('mat_iron', (x + .56, y - d, z + .09), (x + .62, y - d, z + .09), .008, .008, 4, False)
    # Heaps of paper, ledger and a brass oil lamp, the room's only warmth.
    for i, (dx, dy, a, b) in enumerate(((-.5, .0, .24, .17), (-.46, .1, .22, .16), (.1, .1, .2, .14), (.14, -.12, .19, .15))):
        z = .78 + i * .004
        e.quad('mat_sign_paper', (x + dx - a, y + dy - b, z), (x + dx + a, y + dy - b, z), (x + dx + a, y + dy + b, z), (x + dx - a, y + dy + b, z), [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0, 1))
    e.box('mat_cloth', (x - .22, y - .26, .78), (x + .1, y - .02, .83), .4, 'xXyYZ')
    lamp = (x + .55, y + .16)
    e.cylinder('mat_iron', (*lamp, .78), (*lamp, .82), .08, .06, 8, False)
    e.cylinder('mat_iron', (*lamp, .82), (*lamp, .96), .025, .025, 6, False)
    e.cylinder('mat_stone', (*lamp, .96), (*lamp, 1.04), .07, .08, 8, False)
    e.cylinder('mat_glass', (*lamp, 1.04), (*lamp, 1.3), .05, .035, 8, False)
    e.quad('mat_glow', (lamp[0] - .04, lamp[1] - .052, 1.06), (lamp[0] + .04, lamp[1] - .052, 1.06), (lamp[0] + .03, lamp[1] - .04, 1.28), (lamp[0] - .03, lamp[1] - .04, 1.28), [(.56, .2), (.69, .2), (.69, .8), (.56, .8)], (0, -1, 0))
    lights.append((Vector((lamp[0], lamp[1] - .22, 1.42)), 42, (1, .63, .26)))
    e.collider((x - w, y - d, 0), (x + w, y + d, .78))


def bier(e, cx, cy, length, width):
    """The draped stand a good casket is shown on."""
    e.tint = (.3, .28, .3)
    e.box('mat_cloth', (cx - width / 2 - .06, cy - length / 2 - .04, .5), (cx + width / 2 + .06, cy + length / 2 + .04, .62), .6, 'xXyYZ')
    for sx in (-1, 1):
        x = cx + sx * (width / 2 + .06)
        for i in range(7):
            y = cy - length / 2 + (i + .5) * length / 7
            dip = .05 if i % 2 else 0
            e.quad('mat_cloth', (x, y - length / 14, .16 + dip), (x, y + length / 14, .16 + dip), (x, y + length / 14, .54), (x, y - length / 14, .54), [(0, 0), (.3, 0), (.3, .4), (0, .4)], (sx, 0, 0))
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        e.cylinder('mat_wood', (cx + sx * width * .4, cy + sy * length * .42, 0), (cx + sx * width * .4, cy + sy * length * .42, .5), .05, .035, 6, False)
    e.tint = (1, 1, 1)


def brasswork(e, cx, cy, length, width):
    """Handles down both sides and a plate on the lid: what the money went on."""
    e.tint = (1.5, 1.15, .62)
    for sx in (-1, 1):
        x = cx + sx * (width * .53)
        for k in (-.3, 0, .3):
            y = cy + k * length
            e.cylinder('mat_iron', (x + sx * .04, y - .16, .78), (x + sx * .04, y + .16, .78), .012, .012, 4, False)
            for dy in (-.16, .16):
                e.cylinder('mat_iron', (x, y + dy, .8), (x + sx * .04, y + dy, .78), .01, .01, 4, False)
    e.box('mat_iron', (cx - .1, cy + .1, 1.075), (cx + .1, cy + .42, 1.09), .3, 'xXyYZ')
    e.tint = (1, 1, 1)


def open_casket(e, cx, cy, length, width):
    """The third casket stands open on its bier, quilted white gone yellow, the lid hinged back against the wall."""
    bier(e, cx, cy, length, width)
    e.tint = (.5, .34, .24)
    e.box('mat_wood', (cx - width * .5, cy - length / 2, .62), (cx + width * .5, cy + length / 2, .68), .7, 'xXyYZ')
    for sx, lo, hi in ((-1, cx - width * .5, cx - width * .44), (1, cx + width * .44, cx + width * .5)):
        e.box('mat_wood', (lo, cy - length / 2, .68), (hi, cy + length / 2, .98), .7, 'xXyYZ')
    for y, lo, hi in ((cy - length / 2, cy - length / 2, cy - length / 2 + .06), (0, cy + length / 2 - .06, cy + length / 2)):
        e.box('mat_wood', (cx - width * .5, lo, .68), (cx + width * .5, hi, .98), .7, 'xXyYZ')
    e.tint = (1.5, 1.42, 1.2)
    for i in range(6):
        y = cy - length / 2 + .08 + i * (length - .16) / 6
        e.box('mat_cloth', (cx - width * .43, y, .68), (cx + width * .43, y + (length - .16) / 6 - .012, .78), .4, 'xXyYZ')
    e.box('mat_cloth', (cx - .2, cy + length / 2 - .46, .78), (cx + .2, cy + length / 2 - .12, .86), .3, 'xXyYZ')
    e.tint = (.5, .34, .24)
    wall_x = cx - width * .5 - .05
    e.quad('mat_wood', (wall_x, cy - length / 2, .95), (wall_x, cy + length / 2, .95), (wall_x + .12, cy + length / 2, 1.8), (wall_x + .12, cy - length / 2, 1.8), [(0, 0), (2, 0), (2, 1), (0, 1)], (1, 0, .1))
    e.tint = (1, 1, 1)
    e.collider((cx - width / 2 - .08, cy - length / 2, 0), (cx + width / 2 + .08, cy + length / 2, .98))


def hanging_lamp(e, x, y, energy=210):
    """A glass gas lamp on a long stem, as in kovar_parlor_lamplit.jpg."""
    e.cylinder('mat_iron', (x, y, H), (x, y, H - .1), .05, .012, 6, False)
    e.cylinder('mat_iron', (x, y, H - .1), (x, y, H - .92), .012, .012, 4, False)
    e.tint = (1.5, 1.15, .62)
    e.cylinder('mat_iron', (x, y, H - .92), (x, y, H - 1.0), .03, .075, 8, False)
    e.tint = (1, 1, 1)
    e.cylinder('mat_glow', (x, y, H - 1.0), (x, y, H - 1.16), .075, .1, 8, False)
    e.cylinder('mat_glow', (x, y, H - 1.16), (x, y, H - 1.42), .1, .05, 8, True)
    q = [(.56, .2), (.69, .2), (.69, .8), (.56, .8)]
    for dx, dy, facing in ((.11, 0, (0, -1, 0)), (0, .11, (-1, 0, 0)), (-.11, 0, (0, 1, 0)), (0, -.11, (1, 0, 0))):
        ox, oy = facing[0] * .11, facing[1] * .11
        e.quad('mat_glow', (x + ox - dx, y + oy - dy, H - 1.42), (x + ox + dx, y + oy + dy, H - 1.42), (x + ox + dx, y + oy + dy, H - 1.02), (x + ox - dx, y + oy - dy, H - 1.02), q, facing)
    lights.append((Vector((x, y, H - 1.5)), energy, (1, .66, .34)))


def cabinet(e, x, y):
    """Glass-fronted, for the best china, on the back wall."""
    w = .85
    e.tint = (.62, .5, .4)
    e.box('mat_wood', (x - w, y - .4, 0), (x + w, y, .95), .7, 'xXyZ', collide=True)
    e.box('mat_wood', (x - w, y - .34, .95), (x + w, y, 1.95), .7, 'xXZ')
    e.box('mat_wood', (x - w - .04, y - .38, 1.95), (x + w + .04, y, 2.03), .7, 'xXyZ')
    e.tint = (1, 1, 1)
    for k in (-.5, .5):
        e.quad('mat_glass', (x + k * w - w * .46, y - .34, 1.0), (x + k * w + w * .46, y - .34, 1.0), (x + k * w + w * .46, y - .34, 1.9), (x + k * w - w * .46, y - .34, 1.9), [(.26, 0), (.49, 0), (.49, 1), (.26, 1)], (0, -1, 0))
    for z in (1.0, 1.42):
        for i in range(5):
            bx = x - .62 + i * .31
            e.tint = (1.5, 1.45, 1.35)
            e.cylinder('mat_plaster', (bx, y - .22, z), (bx, y - .22, z + .1), .05, .08, 6, True, .2)
            e.cylinder('mat_plaster', (bx, y - .22, z + .1), (bx, y - .22, z + .24), .08, .03, 6, True, .2)
    e.tint = (1, 1, 1)


def armchair(e, x, y, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    def at(dx, dy, z):
        return (x + dx * c - dy * s, y + dx * s + dy * c, z)
    e.tint = (.62, .3, .2)
    def block(x0, x1, y0, y1, z0, z1):
        for a, b, n in (((x0, y0), (x1, y0), (0, -1)), ((x1, y0), (x1, y1), (1, 0)), ((x1, y1), (x0, y1), (0, 1)), ((x0, y1), (x0, y0), (-1, 0))):
            e.quad('mat_cloth', at(*a, z0), at(*b, z0), at(*b, z1), at(*a, z1), [(0, 0), (.6, 0), (.6, .6), (0, .6)], (n[0] * c - n[1] * s, n[0] * s + n[1] * c, 0))
        e.quad('mat_cloth', at(x0, y0, z1), at(x1, y0, z1), at(x1, y1, z1), at(x0, y1, z1), [(0, 0), (.6, 0), (.6, .6), (0, .6)], (0, 0, 1))
    block(-.4, .4, -.4, .4, .14, .44)
    block(-.46, -.3, -.4, .4, .14, .68)
    block(.3, .46, -.4, .4, .14, .68)
    block(-.42, .42, .28, .46, .14, 1.02)
    e.tint = (1, 1, 1)
    e.collider((x - .5, y - .5, 0), (x + .5, y + .5, .7))


def coat_stand(e, x, y):
    e.cylinder('mat_wood', (x, y, 0), (x, y, 1.9), .03, .02, 6, False)
    for a in range(4):
        dx, dy = math.cos(a * 1.57 + .4) * .2, math.sin(a * 1.57 + .4) * .2
        e.cylinder('mat_wood', (x, y, .02), (x + dx, y + dy, 0), .02, .02, 4, False)
        e.cylinder('mat_iron', (x, y, 1.72), (x + dx * .9, y + dy * .9, 1.82), .01, .01, 4, False)
    e.tint = (.4, .36, .3)
    e.cylinder('mat_cloth', (x + .12, y, 1.72), (x + .16, y, .55), .1, .24, 6, False, .6)
    e.tint = (.18, .17, .18)
    e.cylinder('mat_cloth', (x, y + .1, 1.86), (x, y + .1, 1.88), .17, .17, 8, True, .4)
    e.cylinder('mat_cloth', (x, y + .1, 1.88), (x, y + .1, 2.02), .1, .09, 8, True, .4)
    e.tint = (1, 1, 1)
    e.collider((x - .16, y - .16, 0), (x + .16, y + .16, 1.9))


def build():
    e = Env(MATERIALS)
    floor_tile = 1.8
    e.quad('mat_boards', (-W, 0, 0), (W, 0, 0), (W, D, 0), (-W, D, 0), [(-W / floor_tile, 0), (W / floor_tile, 0), (W / floor_tile, D / floor_tile), (-W / floor_tile, D / floor_tile)], (0, 0, 1))
    e.tint = (.8, .76, .68)
    e.quad('mat_plaster', (-W, 0, H - .004), (W, 0, H - .004), (W, D, H - .004), (-W, D, H - .004), [(-W / 3, 0), (W / 3, 0), (W / 3, D / 3), (-W / 3, D / 3)], (0, 0, -1))
    e.tint = (1, 1, 1)
    e.quad('mat_rug', (-2.9, 2.4, .012), (2.3, 2.4, .012), (2.3, 7.6, .012), (-2.9, 7.6, .012), [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0, 1))

    # Street wall: the double doors between two tall curtained windows.
    door = (W - .95, W + .95, 0, 2.7)
    win_a = (1.1, 3.9, .9, 2.9)
    win_b = (2 * W - 3.9, 2 * W - 1.1, .9, 2.9)
    wall(e, (-W, 0), (W, 0), (0, 1, 0), (door, win_a, win_b))
    e.box('mat_wood', (-.92, -.08, 0), (.92, -.02, 2.7), .7, 'Y')
    for x in (-.45, .45):
        for z0, z1 in ((.3, 1.1), (1.25, 2.45)):
            e.box('mat_wood', (x - .32, -.02, z0), (x + .32, .0, z1), .7, 'Y')
    e.box('mat_wood', (-1.05, 0, 0), (-.93, .06, 2.82), .8, 'xXYZ')
    e.box('mat_wood', (.93, 0, 0), (1.05, .06, 2.82), .8, 'xXYZ')
    e.box('mat_wood', (-1.05, 0, 2.7), (1.05, .06, 2.84), .8, 'yYzZ')
    sash(e, -W + 1.1, -W + 3.9, -.12, .9, 2.9, 1)
    sash(e, W - 3.9, W - 1.1, -.12, .9, 2.9, 1)
    for x in (-W + 2.5, W - 2.5):
        lights.append((Vector((x, .7, 2.0)), 90, (.62, .72, .95)))

    # Back wall: the door to the hall stands open on the right, and the cellar door Tobias keeps people from.
    hall = (2 * W - 3.6, 2 * W - 2.0, 0, 2.5)
    cellar = (W - 1.2, W - .2, 0, 2.2)
    wall(e, (-W, D), (W, D), (0, -1, 0), (hall, cellar))
    hx0, hx1 = -W + hall[0], -W + hall[1]
    e.box('mat_paper', (hx0, D, 0), (hx1, D + 2.5, 2.5), 1.4, 'XxYz')
    e.quad('mat_boards', (hx0, D, 0), (hx1, D, 0), (hx1, D + 2.5, 0), (hx0, D + 2.5, 0), [(0, 0), (.8, 0), (.8, 1.4), (0, 1.4)], (0, 0, 1))
    e.quad('mat_plaster', (hx0, D, 2.5), (hx1, D, 2.5), (hx1, D + 2.5, 2.5), (hx0, D + 2.5, 2.5), [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0, -1))
    lights.append((Vector(((hx0 + hx1) / 2, D + 1.4, 2.1)), 60, (1, .66, .34)))
    for x in (hx0 - .1, hx1):
        e.box('mat_wood', (x, D - .05, 0), (x + .1, D + .02, 2.6), .7, 'xXyZ')
    e.box('mat_wood', (hx0 - .1, D - .05, 2.5), (hx1 + .1, D + .02, 2.6), .7, 'yZz')
    # The door itself, swung back against the hall wall.
    e.box('mat_wood', (hx1 - .04, D + .02, 0), (hx1 - .01, D + 1.5, 2.46), .7, 'xX')
    # Cellar door: old planks, iron straps, a bolt that gets used.
    x0, x1 = -1.2, -.2
    e.box('mat_wood', (x0, D + .02, 0), (x1, D + .06, 2.2), .55, 'y')
    for z in (.4, 1.15, 1.9):
        e.box('mat_iron', (x0 + .02, D - .012, z), (x1 - .02, D + .02, z + .07), .3, 'yZz')
    e.box('mat_iron', (x0 + .1, D - .03, 1.02), (x0 + .42, D + .02, 1.08), .3, 'yZz')
    e.cylinder('mat_iron', (x0 + .78, D, 1.02), (x0 + .78, D - .05, 1.02), .035, .02, 6, True)
    for x in (x0 - .1, x1):
        e.box('mat_wood', (x, D - .05, 0), (x + .1, D + .02, 2.3), .7, 'xXyZ')
    e.box('mat_wood', (x0 - .1, D - .05, 2.2), (x1 + .1, D + .02, 2.3), .7, 'yZz')

    # Side walls. East has the fireplace, with the mirror draped as custom demands.
    wall(e, (W, 0), (W, D), (-1, 0, 0))
    wall(e, (-W, 0), (-W, D), (1, 0, 0))
    fx = W
    fy = 2.2
    e.box('mat_stone', (fx - .42, 2.4 + fy, 0), (fx, 2.72 + fy, 1.3), .8, 'xyYZ')
    e.box('mat_stone', (fx - .42, 3.72 + fy, 0), (fx, 4.04 + fy, 1.3), .8, 'xyYZ')
    e.box('mat_stone', (fx - .5, 2.3 + fy, 1.3), (fx, 4.14 + fy, 1.42), .8)
    e.box('mat_stone', (fx - .42, 2.72 + fy, 1.05), (fx, 3.72 + fy, 1.3), .8, 'xz')
    e.quad('mat_iron', (fx - .05, 2.72 + fy, 0), (fx - .05, 3.72 + fy, 0), (fx - .05, 3.72 + fy, 1.05), (fx - .05, 2.72 + fy, 1.05), [(0, 0), (1, 0), (1, 1), (0, 1)], (-1, 0, 0))
    e.quad('mat_iron', (fx - .42, 2.72 + fy, .01), (fx - .05, 2.72 + fy, .01), (fx - .05, 3.72 + fy, .01), (fx - .42, 3.72 + fy, .01), [(0, 0), (.4, 0), (.4, 1), (0, 1)], (0, 0, 1))
    e.box('mat_cloth', (fx - .06, 2.5 + fy, 1.5), (fx - .02, 3.94 + fy, 2.85), .7, 'xyYZ')
    e.box('mat_wood', (fx - .24, 2.92 + fy, 1.42), (fx - .08, 3.52 + fy, 1.86), .5, 'xyYZ')
    e.cylinder('mat_stone', (fx - .25, 3.22 + fy, 1.66), (fx - .245, 3.22 + fy, 1.66), .13, .13, 10, True)
    lights.append((Vector((fx - .7, 3.22 + fy, .35)), 26, (1, .34, .12)))
    e.collider((fx - .5, 2.3 + fy, 0), (fx, 4.14 + fy, 1.42))
    armchair(e, W - 2.0, 4.5, .9)
    # On the mantel, in a card rack with the bills, a letter no one has thought to hide.
    e.box('mat_wood', (fx - .2, 3.68 + fy, 1.42), (fx - .1, 4.02 + fy, 1.6), .4, 'xZyY')
    e.quad('mat_sign_paper', (fx - .205, 3.72 + fy, 1.46), (fx - .205, 3.98 + fy, 1.46), (fx - .205, 3.98 + fy, 1.66), (fx - .205, 3.72 + fy, 1.66), [(0, 0), (.5, 0), (.5, .5), (0, .5)], (-1, 0, 0))

    # Sconces either side of the caskets, both burning now, and the two hanging lamps from the owner's image.
    for x, y in ((-W + .08, 1.5), (-W + .08, 8.5)):
        e.cylinder('mat_iron', (x, y, 1.9), (x + .2, y, 1.9), .015, .015, 4, False)
        e.cylinder('mat_stone', (x + .2, y, 1.9), (x + .2, y, 2.08), .05, .08, 6, False)
        e.quad('mat_glow', (x + .2, y - .05, 1.92), (x + .2, y + .05, 1.92), (x + .2, y + .04, 2.06), (x + .2, y - .04, 2.06), [(.56, .2), (.69, .2), (.69, .8), (.56, .8)], (1, 0, 0))
        lights.append((Vector((x + .55, y, 2.1)), 60, (1, .6, .24)))
    hanging_lamp(e, -2.8, 5.0)
    hanging_lamp(e, 2.2, 5.0)

    # The display caskets along the west wall, the business's last good stock, on their biers.
    for cy in (2.8, 5.0):
        bier(e, -W + 1.0, cy, 2.1, .78)
        coffin(e, -W + 1.0, cy, 2.1, .72, yaw_x=False)
        brasswork(e, -W + 1.0, cy, 2.1, .72)
    open_casket(e, -W + 1.0, 7.4, 2.1, .78)

    desk(e, 3.4, 7.3)
    chair(e, 3.4, 8.05, math.pi)
    chair(e, 2.8, 6.2, -.3)
    chair(e, -1.8, 1.3, .4)
    cabinet(e, -3.6, D - .02)
    # A wardrobe of good black, for the bereaved who come without.
    ax0, ax1 = -W + .1, -W + 1.5
    e.tint = (.5, .4, .32)
    e.box('mat_wood', (ax0, D - .62, 0), (ax1, D - .02, 2.2), .8, 'xXyZ', collide=True)
    e.tint = (1, 1, 1)
    coat_stand(e, W - .6, 1.0)
    # Notices on the east wall behind the desk, as the sheet shows them.
    for y0, y1, z0, z1 in ((7.4, 8.0, 1.5, 2.15), (8.15, 8.7, 1.6, 2.3), (8.85, 9.3, 1.45, 2.0)):
        e.quad('mat_sign_paper', (W - .012, y1, z0), (W - .012, y0, z0), (W - .012, y0, z1), (W - .012, y1, z1), [(0, 0), (1, 0), (1, 1), (0, 1)], (-1, 0, 0))

    # The tall clock.
    cx0 = 2.0
    e.box('mat_wood', (cx0, D - .32, 0), (cx0 + .52, D - .02, 2.1), .7, 'xXyZ')
    e.cylinder('mat_stone', (cx0 + .26, D - .325, 1.76), (cx0 + .26, D - .33, 1.76), .16, .15, 12, True)
    e.collider((cx0, D - .32, 0), (cx0 + .52, D, 2.1))
    # The door of the case stands open on a pendulum that ends in a crescent of steel.
    e.box('mat_iron', (cx0 + .08, D - .33, .3), (cx0 + .44, D - .325, 1.5), .4, 'y')
    e.cylinder('mat_stone', (cx0 + .26, D - .335, 1.45), (cx0 + .26, D - .335, .62), .008, .008, 4, False)
    arc = [(cx0 + .26 + math.sin(a) * .15, .62 - math.cos(a) * .06) for a in (-1.2, -.6, 0, .6, 1.2)]
    for (px0, z0), (px1, z1) in zip(arc, arc[1:]):
        e.quad('mat_stone', (px0, D - .34, z0), (px1, D - .34, z1), (px1, D - .34, z1 + .05), (px0, D - .34, z0 + .05), [(0, 0), (.2, 0), (.2, .1), (0, .1)], (0, -1, 0))

    # Above the cellar door, a pale bust, and the bird that won't leave it.
    bx, by = -.7, D - .16
    e.box('mat_wood', (bx - .3, D - .2, 2.42), (bx + .3, D, 2.47), .6, 'xXyzZ')
    e.cylinder('mat_plaster', (bx, by, 2.47), (bx, by, 2.62), .15, .12, 8, True, .5)
    e.cylinder('mat_plaster', (bx, by, 2.62), (bx, by, 2.76), .13, .06, 8, False, .5)
    e.cylinder('mat_plaster', (bx, by, 2.76), (bx, by, 3.0), .1, .095, 8, True, .5)
    e.tint = (.1, .1, .12)
    e.cylinder('mat_iron', (bx, by + .07, 3.03), (bx, by - .11, 3.13), .055, .03, 6, True, .3)
    e.cylinder('mat_iron', (bx, by - .11, 3.13), (bx, by - .17, 3.21), .045, .04, 6, True, .3)
    e.cylinder('mat_iron', (bx, by - .19, 3.22), (bx, by - .29, 3.2), .022, .003, 4, False, .3)
    e.cylinder('mat_iron', (bx, by + .07, 3.03), (bx, by + .2, 2.97), .045, .006, 4, False, .3)
    e.tint = (1, 1, 1)

    for lo, hi in (((-W - 1, -1, 0), (W + 1, 0, H)), ((-W - 1, D, 0), (hx0, D + 1, H)), ((hx1, D, 0), (W + 1, D + 1, H)), ((hx0, D + 2.5, 0), (hx1, D + 3, H)),
                   ((hx0 - .1, D, 0), (hx0, D + 2.5, H)), ((hx1, D, 0), (hx1 + .1, D + 2.5, H)), ((-W - 1, -1, 0), (-W, D + 1, H)), ((W, -1, 0), (W + 1, D + 1, H)), ((-W - 1, -1, -1), (W + 1, D + 4, 0))):
        e.collider(lo, hi)
    return e


def main():
    kit.reset_scene()
    textures = {'mat_paper': E.wallpaper(), 'mat_boards': E.boards(), 'mat_plaster': E.stone(), 'mat_wood': E.wood(), 'mat_stone': E.stone(), 'mat_iron': E.iron(), 'mat_glass': E.glass(), 'mat_rug': E.rug()}
    textures['mat_cloth'] = textures['mat_rug'] * .35
    materials = []
    for name in MATERIALS:
        if name == 'mat_view':
            image = E.view_image()
        elif name == 'mat_glow':
            image = bpy.data.images['env_glass']
        elif name == 'mat_sign_paper':
            image = bpy.data.images.load(os.path.join(kit.TEXTURES, 'paper_bills.png'))
            image.pack()
        else:
            image = E.save_rgb(f'env_{name[4:]}', textures[name])
        materials.append(E.plain_material(name, image))

    e = build()
    obj = e.finish('env_kovar_parlor', materials)
    print('TRIS env_kovar_parlor', sum(len(p.vertices) - 2 for p in obj.data.polygons), 'lights', len(lights))
    scene = bpy.context.scene
    world = bpy.data.worlds.new('dark')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.04, .05, .07, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = 1.2
    scene.world = world
    for i, (location, energy, colour) in enumerate(lights):
        data = bpy.data.lights.new(f'light_{i}', 'POINT')
        data.energy = energy
        data.color = colour
        data.shadow_soft_size = .1
        light = bpy.data.objects.new(f'light_{i}', data)
        light.location = location
        scene.collection.objects.link(light)
    E.bake_lightmap(obj, 'lm_kovar_parlor', size=2048, samples=int(os.environ.get('BAKE_SAMPLES', 64)), exposure=2.2)
    extras = e.collision_objects()
    extras.append(empty('SPAWN_player', (0, 1.4, 0)))
    extras.append(empty('INT_street_door', (0, .3, 0)))
    extras.append(empty('INT_cellar_door', (-.7, D - .25, 0)))
    extras.append(empty('INT_hall', (W - 2.8, D + 1.5, 0)))
    extras.append(empty('SPAWN_from_hall', (W - 2.8, D - .9, 0)))
    extras.append(empty('SPAWN_from_cellar', (-.7, D - 1.4, 0)))
    extras.append(empty('INT_tobias', (2.2, 7.0, 0)))
    extras.append(empty('INT_visitor', (.6, 5.6, 0)))
    extras.append(empty('INT_notices', (W - .5, 8.2, 0)))
    extras.append(empty('INT_desk_lamp', (3.4, 6.9, 1.6)))
    kit.export(obj, 'env_kovar_parlor', extra=extras, baked=True)
    kit.save_blend('env_kovar_parlor')


if __name__ == '__main__':
    main()
