"""Shared character builder: one body system, clothing, skeleton and animation set for the human cast."""
import math
import os
import random
import sys
from dataclasses import dataclass, field

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import armed
import kit
from kit import Atlas, Builder, ellipse, fbm, mix, rgb

SHEET = os.path.join(kit.ART, 'reference', 'Characters and Movement', 'Main Cast', 'undertaken_style_and_character_sheet.png')

# Atlas layout as (u0, v0, u1, v1).
HEAD = (0.0, 0.5, 0.5, 1.0)
COAT = (0.0, 0.0, 0.5, 0.5)
HAIR = (0.5, 0.75, 0.75, 1.0)
TORSO = (0.5, 0.5, 0.75, 0.75)
SLEEVE = (0.5, 0.25, 0.75, 0.5)
LEGS = (0.75, 0.25, 1.0, 0.5)
BOOT = (0.5, 0.0, 0.75, 0.25)
LAPEL = (0.75, 0.125, 1.0, 0.25)
SKIN = (0.75, 0.0, 0.875, 0.125)
FINGER = (0.875, 0.0, 1.0, 0.125)
PALM = (0.875, 0.75, 1.0, 0.875)
LINING = (0.75, 0.875, 0.875, 1.0)
SHIRT = (0.875, 0.875, 1.0, 1.0)
TIE = (0.75, 0.75, 0.875, 0.875)
LEATHER_DARK = (0.75, 0.5, 1.0, 0.75)

SUPER = 2.4
WEAPON_REST = Vector((.7, 0, 1.05))


def table(pairs):
    xs, ys = zip(*pairs)
    return lambda v: float(np.interp(v, xs, ys))


def smooth(pairs):
    """Interpolates a table with cosine easing, which reads rounder than straight segments on a face."""
    xs, ys = zip(*pairs)

    def at(v):
        i = int(np.clip(np.searchsorted(xs, v) - 1, 0, len(xs) - 2))
        t = max(0.0, min(1.0, (v - xs[i]) / (xs[i + 1] - xs[i])))
        return ys[i] + (ys[i + 1] - ys[i]) * (1 - math.cos(t * math.pi)) / 2

    return at


def bump(x, h, cx, ch, sx, sh):
    return math.exp(-(((abs(x) - cx) / sx) ** 2) - (((h - ch) / sh) ** 2))


@dataclass
class Cast:
    name: str
    face_map: list
    scale: float = 1.0
    holds_shovel: bool = False
    chin_z: float = 1.560
    head_h: float = 0.246
    head_width: list = field(default_factory=lambda: [(0, .020), (.04, .032), (.10, .043), (.18, .052), (.30, .057), (.45, .061), (.60, .066), (.75, .068), (.88, .058), (.96, .037), (1, .010)])
    head_front: list = field(default_factory=lambda: [(0, .068), (.05, .081), (.11, .082), (.16, .078), (.21, .083), (.27, .081), (.34, .079), (.50, .079), (.59, .087), (.72, .086), (.86, .068), (.95, .040), (1, .010)])
    head_back: list = field(default_factory=lambda: [(0, .030), (.10, .040), (.20, .058), (.35, .084), (.50, .098), (.70, .103), (.85, .088), (.95, .055), (1, .010)])
    nose: float = 1.0
    jaw: float = 1.0
    brow: float = 1.0
    coat_hem: float = .34
    coat_rx: list = field(default_factory=lambda: [(.34, .285), (.60, .250), (.85, .200), (1.02, .162), (1.12, .152), (1.25, .178), (1.36, .205), (1.44, .212), (1.50, .182), (1.55, .085)])
    coat_ry: list = field(default_factory=lambda: [(.34, .185), (.60, .165), (.85, .140), (1.02, .118), (1.12, .116), (1.25, .124), (1.36, .128), (1.44, .116), (1.50, .094), (1.55, .080)])
    coat_gap: list = field(default_factory=lambda: [(.34, .088), (.60, .074), (.85, .060), (1.02, .050), (1.12, .050), (1.25, .062), (1.36, .074), (1.44, .068), (1.50, .056), (1.55, .046)])
    torso_rx: list = field(default_factory=lambda: [.150, .132, .138, .150, .155, .135, .070])
    torso_ry: list = field(default_factory=lambda: [.105, .096, .102, .112, .104, .080, .062])
    torso_front: float = 0.0
    hips: float = .082
    thigh: float = .098
    style: str = 'tousled'
    tie: str = 'long'
    tame_highlight: bool = True
    moustache: bool = False
    # Which sheet the face comes from, under `Characters and Movement`. The main cast sheet if empty.
    sheet: str = ''
    # Common enemies are cut down to this many triangles. 0 keeps the full mesh, for key characters.
    crowd_tris: int = 0
    # A long skirt from the waist down to this height, in place of legs. 0 means trousers.
    skirt_hem: float = 0.0
    skirt_rx: list = field(default_factory=lambda: [(.08, .31), (.30, .27), (.60, .215), (.85, .17), (1.02, .15)])
    palette: dict = field(default_factory=dict)


FACE_UV = [
    (0, .72), (0, .565), (0, .515), (0, .345), (0, .29), (0, .195), (0, .145), (0, .07), (0, .02),
    (.139, .515), (.062, .512), (.232, .525), (.139, .542), (.139, .49),
    (.155, .595), (.06, .560), (.262, .585), (.075, .315), (.117, .195), (.29, .42),
    (.39, .66), (.43, .16), (.22, .07), (.49, .45), (.22, .74),
]


def portrait_map(cx, eye_y, mouth_y, eye_dx, side=1):
    """A face map from four measurements of a portrait: the nose line, the eyes, the mouth and how far an eye sits from the nose line.
    `side` picks the half of the face to mirror: +1 is the half to the right of the nose in the image."""
    down = (mouth_y - eye_y) / (.515 - .195)
    # The texture wraps round the head and a portrait is flat, so the far cheek crowds up toward the ear.
    wrap = lambda u: .29 * math.sin(u / .30)
    across = eye_dx / wrap(.139)
    return [((u, v), (cx + side * wrap(u) * across, eye_y + (.515 - v) * down)) for u, v in FACE_UV]


def smooth_step(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


COAT_TAILS = {'fl': (1, -1), 'fr': (-1, -1), 'bl': (1, 1), 'br': (-1, 1)}
HAIR_SIDES = {'f': (0, -1), 'l': (1, 0), 'r': (-1, 0), 'b': (0, 1)}
CLOAK_COLUMNS = {'l': .25, 'm': 0, 'r': -.25}
CLOAK_HEIGHTS = (1.34, 1.04, .72, .36)


def spring_bones(c):
    """Bones named `sp_` have no animation. The game swings them, so coat tails, cloak and hair lag and settle."""
    table_ = {}
    low = c.skirt_hem or c.coat_hem
    top, mid = .98, (.98 + low) / 2
    for name, (sx, sy) in COAT_TAILS.items():
        at = lambda z, flare: (sx * .15 * flare, sy * .17 * flare, z)
        table_[f'sp_coat_{name}_1'] = (at(top, 1), at(mid, 1.1), 'hips')
        table_[f'sp_coat_{name}_2'] = (at(mid, 1.1), at(low, 1.22), f'sp_coat_{name}_1')
    chin = c.chin_z
    for name, (sx, sy) in HAIR_SIDES.items():
        table_[f'sp_hair_{name}'] = ((sx * .05, sy * .05, chin + .25), (sx * .115, sy * .115, chin + .11), 'head')
    if c.holds_shovel:
        table_['sp_hood'] = ((0, .02, chin + c.head_h - .02), (0, .05, chin + c.head_h + .06), 'head')
        for side, suffix in ((1, 'L'), (-1, 'R')):
            table_[f'sp_cape_{suffix}'] = ((side * .20, -.02, 1.42), (side * .34, -.03, 1.17), 'chest')
        for name, x in CLOAK_COLUMNS.items():
            for i in range(3):
                table_[f'sp_cloak_{name}_{i + 1}'] = ((x, .23, CLOAK_HEIGHTS[i]), (x * 1.08, .25 + i * .012, CLOAK_HEIGHTS[i + 1]), f'sp_cloak_{name}_{i}' if i else 'chest')
    return table_


def hand_frame(c, side):
    """A hand at rest: `across` runs index to little finger, `back` out of the back of the hand, `down` toward the fingertips."""
    extra = .022 if c.style == 'balding' else 0
    wrist = Vector((side * (.296 + extra), -.036, .884))
    down = Vector((side * .05, -.05, -1)).normalized()
    across = Vector((side * .55, .84, 0))
    across = (across - down * across.dot(down)).normalized()
    back = across.cross(down).normalized()
    if back.dot(Vector((side, 0, 0))) < 0:
        back = -back
    return wrist, across, back, down


class Model:
    def __init__(self, c):
        self.c = c
        self.b = Builder()
        self.width = smooth(c.head_width)
        self.front = smooth(c.head_front)
        self.back = smooth(c.head_back)
        self.nose = smooth([(.27, 0), (.31, .012), (.345, .023), (.40, .017), (.50, .007), (.57, 0)])
        self.rx = table(c.coat_rx)
        self.ry = table(c.coat_ry)
        self.gap = table(c.coat_gap)
        self.coat_y = table([(.34, .020), (.85, .012), (1.25, .004), (1.55, .012)])
        self.rng = random.Random(1898)

    # Head ---------------------------------------------------------------------------------

    def head_point(self, theta, h, offset=0.0):
        c = self.c
        s_, c_ = math.sin(theta), math.cos(theta)
        jaw = 1 + (c.jaw - 1) * max(0.0, 1 - h / .34)
        x = math.copysign(abs(s_) ** (2 / SUPER), s_) * (self.width(h) * jaw + offset)
        depth = (self.front(h) if c_ > 0 else self.back(h)) + offset
        y = -math.copysign(abs(c_) ** (2 / SUPER), c_) * depth
        if c_ > 0:
            a = abs(x)
            nose_width = .0085 + .0065 * (1 - abs(h - .345) * 4)
            relief = self.nose(h) * c.nose * math.exp(-((x / nose_width) ** 2))
            relief += .0048 * bump(x, h, .0145, .318, .0065, .022)                     # nostril wings
            relief -= .0075 * bump(x, h, .030, .515, .018, .046)                       # eye sockets
            relief += .0040 * c.brow * bump(x, h, .028, .585, .026, .026)              # brow ridge
            relief += .0060 * bump(x, h, .049, .420, .014, .050)                       # cheekbones
            relief -= .0048 * bump(x, h, .040, .300, .014, .075)                       # hollow cheeks
            relief += .0036 * math.exp(-((x / .021) ** 2) - ((h - .222) / .018) ** 2)  # upper lip
            relief += .0034 * math.exp(-((x / .018) ** 2) - ((h - .172) / .018) ** 2)  # lower lip
            relief -= .0022 * math.exp(-((x / .026) ** 2) - ((h - .197) / .007) ** 2)  # mouth line
            relief -= .0032 * math.exp(-((x / .022) ** 2) - ((h - .135) / .016) ** 2)  # chin crease
            relief += .0030 * math.exp(-((x / .015) ** 2) - ((h - .075) / .030) ** 2)  # chin
            relief += .0022 * bump(x, h, .0, .275, .004, .022) * (a < .004)            # philtrum
            y -= relief * c_
        return Vector((x, y - .012, c.chin_z + h * c.head_h))

    def add_head(self):
        b = self.b
        b.tag = 'head'
        rows = [0, .03, .075, .125, .155, .185, .21, .245, .29, .33, .37, .43, .485, .54, .585, .66, .78, 1]
        if self.c.style == 'balding':
            rows = sorted(rows + [.88, .95])
        count = 26
        thetas = [math.pi * math.copysign(abs(-1 + 2 * i / count) ** 1.6, -1 + 2 * i / count) for i in range(count)]
        rings = [[self.head_point(a, h) for a in thetas] for h in rows]
        b.loft(rings, HEAD, cap_start=True, cap_end=True, us=[abs(a) / math.pi for a in thetas], vs=rows)

        c = self.c
        b.tag = 'neck'
        neck = [(0, .016, c.chin_z - .09), (0, .012, c.chin_z - .03), (0, .004, c.chin_z + .04)]
        widen = 1.16 if c.style == 'balding' else 1.0
        b.loft(kit.rings_along(neck, [(.058 * widen, .060 * widen), (.054 * widen, .056 * widen), (.052 * widen, .054 * widen)], 8, side=(1, 0, 0)), SKIN)

        b.tag = 'head'
        for side in (1, -1):
            rings = []
            for h, reach, tall in ((.31, .004, .012), (.40, .012, .026), (.50, .016, .028), (.56, .010, .014)):
                centre = self.head_point(side * math.radians(96), h) - Vector((side * (.014 if self.c.style in ('slick', 'helmet') else 0), 0, 0))
                rings.append([centre + Vector((side * .006, .0, -tall * .15)), centre + Vector((side * (.006 + reach * .4), -.012, 0)),
                              centre + Vector((side * (.006 + reach), .002, 0)), centre + Vector((side * (.006 + reach * .4), .014, 0))])
            b.loft(rings, SKIN, cap_start=True, cap_end=True)

    def hair_offset(self, h):
        t = max(0.0, min(1.0, (h - .55) / .35))
        return .005 + .011 * t * t * (3 - 2 * t)

    def lock(self, theta0, h0, theta1, h1, width, wave=0.0, flick=.004):
        """A wavy strand with a crescent section, lying along the hair volume and lifting at its tip."""
        c = self.c
        path = []
        steps = 5
        for i in range(steps):
            t = i / (steps - 1)
            eased = t * t * (3 - 2 * t)
            theta = theta0 + (theta1 - theta0) * eased + wave * math.sin(t * math.pi * 2.2)
            h = h0 + (h1 - h0) * t
            path.append(self.head_point(theta, h, self.hair_offset(h) + .001 + flick * t * t))
        axis = Vector((0, -.012, c.chin_z + c.head_h * .62))
        rings = []
        for i, point in enumerate(path):
            along = (path[min(i + 1, steps - 1)] - path[max(i - 1, 0)]).normalized()
            out = point - axis
            out = (out - along * out.dot(along)).normalized()
            across = along.cross(out).normalized()
            half = width * (.8, 1.0, .95, .7, .22)[i]
            rings.append([point + across * half - out * .002, point + out * half * .42, point - across * half - out * .002])
        strip = self.rng.uniform(0, .8)
        u0, v0, u1, v1 = HAIR
        self.b.loft(rings, (u0 + (u1 - u0) * strip, v0, u0 + (u1 - u0) * (strip + .2), v1), cap_start=True, cap_end=True)

    def add_hair(self):
        self.b.tag = 'hair'
        {'balding': self.add_balding_hair, 'slick': self.add_slick_hair, 'helmet': self.add_helmet, 'flat_cap': self.add_flat_cap, 'bowler': self.add_bowler, 'bun': self.add_bun}.get(self.c.style, self.add_tousled_hair)()
        if self.c.moustache:
            self.add_moustache()

    def add_tousled_hair(self):
        rng = self.rng
        edge = table([(.26, 136), (.34, 122), (.42, 108), (.50, 96), (.58, 82), (.66, 68), (.74, 52), (.80, 34), (.84, 14), (.88, .8), (1, .8)])
        rows = [.26, .42, .58, .70, .80, .86, .93, 1.0]
        count = 15
        rings = []
        for h in rows:
            start = math.radians(edge(h))
            rings.append([self.head_point(start + (math.tau - 2 * start) * i / (count - 1), min(h, .995), self.hair_offset(h)) for i in range(count)])
        self.b.loft(rings, HAIR, closed=False, outward=False)

        rad = math.radians
        for side in (1, -1):
            part = side * rad(2)
            for i in range(6):
                a1 = rad(50 + i * 9 + rng.uniform(-4, 4))
                self.lock(part, .905 - i * .012, side * a1, .80 - i * .058 + rng.uniform(-.015, .015), rng.uniform(.013, .018), wave=-side * rad(rng.uniform(4, 8)), flick=rng.uniform(.004, .012))
            for i in range(8):
                a0 = rad(10 + i * 13.5 + rng.uniform(-3, 3))
                a1 = rad(70 + i * 8 + rng.uniform(-7, 7))
                self.lock(side * a0, .94 - i * .004, side * a1, rng.uniform(.40, .60), rng.uniform(.014, .020), wave=side * rad(rng.uniform(-15, 15)), flick=rng.uniform(.006, .020))
            for a0, a1, end in ((10, 34, .72), (24, 50, .66), (36, 66, .60)):
                self.lock(side * rad(a0), .875, side * rad(a1 + rng.uniform(-4, 4)), end + rng.uniform(-.02, .02), rng.uniform(.006, .009), wave=side * rad(rng.uniform(6, 14)), flick=.010)
        for i in range(8):
            a0 = rad(rng.uniform(25, 335))
            self.lock(a0, .985, a0 + rad(rng.uniform(-30, 30)), rng.uniform(.74, .86), rng.uniform(.012, .017), wave=rad(rng.uniform(-10, 10)), flick=rng.uniform(.010, .022))
        for i in range(11):
            a0 = rad(112 + i * 13.5)
            self.lock(a0 + rad(rng.uniform(-4, 4)), .985, a0 + rad(rng.uniform(-9, 9)), rng.uniform(.17, .30), rng.uniform(.021, .027), wave=rad(rng.uniform(-9, 9)), flick=rng.uniform(.003, .010))

    def add_balding_hair(self):
        """A horseshoe of hair around a bald crown, running into mutton chops and a heavy moustache."""
        rng, b = self.rng, self.b
        rad = math.radians
        rows = [.20, .34, .48, .60, .72, .78]
        edge = table([(.20, 118), (.34, 104), (.48, 86), (.60, 80), (.72, 96), (.78, 128)])
        count = 12
        rings = []
        for h in rows:
            start = rad(edge(h))
            rings.append([self.head_point(start + (math.tau - 2 * start) * i / (count - 1), h, .004 + .004 * (h < .7)) for i in range(count)])
        b.loft(rings, HAIR, closed=False, outward=False)
        for side in (1, -1):
            for i in range(6):
                a = rad(82 + i * 14 + rng.uniform(-4, 4))
                self.lock(side * a, .76 - i * .01, side * (a + rad(rng.uniform(-8, 10))), rng.uniform(.40, .54), rng.uniform(.024, .031), wave=side * rad(rng.uniform(-10, 10)), flick=rng.uniform(.006, .016))
            # Mutton chops: a solid patch following the jaw from ear to chin, with rough locks over its edge.
            patch = []
            for h, a0, a1 in ((.46, 70, 100), (.36, 62, 102), (.26, 50, 100), (.17, 36, 92), (.10, 24, 74), (.055, 16, 50)):
                ring = [self.head_point(side * rad(a0 + (a1 - a0) * i / 3), h, .0045) for i in range(4)]
                patch.append(ring if side > 0 else ring[::-1])
            b.loft(patch[::-1], HAIR, closed=False, outward=False)
            for a0, h0, a1, h1 in ((72, .40, 52, .11), (64, .30, 34, .07)):
                self.lock(side * rad(a0), h0, side * rad(a1), h1, rng.uniform(.015, .019), wave=side * rad(rng.uniform(-6, 6)), flick=.006)
        for i in range(8):
            a = rad(130 + i * 14)
            self.lock(a, .76, a + rad(rng.uniform(-8, 8)), rng.uniform(.20, .32), rng.uniform(.020, .026), wave=rad(rng.uniform(-8, 8)), flick=.005)

        self.add_moustache()

    def add_moustache(self):
        """Two drooping wedges over the mouth."""
        rad = math.radians
        self.b.tag = 'head'
        for side in (1, -1):
            path = [self.head_point(side * rad(a), h, off) for a, h, off in ((2, .262, .004), (14, .252, .007), (26, .222, .007), (34, .182, .006), (38, .150, .004))]
            self.b.loft(kit.rings_along(path, [(.008, .005), (.015, .0065), (.0135, .006), (.009, .0045), (.002, .002)], 4, side=(0, 0, 1)), HAIR, cap_start=True, cap_end=True)

    def add_slick_hair(self):
        """Thin hair combed back from a high parting, close to the skull."""
        b = self.b
        edge = table([(0, .86), (30, .84), (55, .74), (80, .60), (100, .50), (130, .32), (180, .24)])
        count = 20
        thetas = [-math.pi + math.tau * i / count for i in range(count)]
        rings = []
        for t in (0, .22, .5, .8, 1):
            heights = [edge(abs(math.degrees(a))) + (.995 - edge(abs(math.degrees(a)))) * t for a in thetas]
            rings.append([self.head_point(a, h, .002 + .006 * min(1, t * 3)) for a, h in zip(thetas, heights)])
        b.loft(rings, HAIR, closed=True, cap_end=True)

    def add_helmet(self):
        """A constable's tall helmet with a stiff brim, close-cut hair below it, and the moustache."""
        c, b = self.c, self.b
        self.add_cropped_hair()

        centre_y = .018
        def ring(z, rx, ry, dy=0.0):
            return [Vector((math.cos(a) * rx, centre_y + dy + math.sin(a) * ry, z)) for a in (math.tau * i / 14 for i in range(14))]
        base = c.chin_z + c.head_h * .60
        crown = [(-.012, .124, .140, -.004), (.002, .124, .140, -.004), (.006, .092, .110, 0), (.012, .088, .106, 0), (.07, .086, .103, 0), (.115, .080, .096, 0), (.140, .062, .074, 0), (.152, .032, .040, 0), (.156, .006, .008, 0)]
        b.loft([ring(base + dz, rx, ry, dy) for dz, rx, ry, dy in crown], HAIR, cap_start=True, cap_end=True)
        # The badge, on the front of the dome.
        badge = [Vector((0, centre_y - .104, base + .05)), Vector((0, centre_y - .109, base + .05))]
        b.loft(kit.rings_along([tuple(badge[0]), tuple(badge[1])], [.017, .014], 6, side=(1, 0, 0)), SHIRT, cap_end=True)
        self.add_moustache()

    def add_cropped_hair(self):
        """Close-cut hair for under a hat."""
        rad = math.radians
        rows = [.26, .40, .54, .66]
        edge = table([(.26, 120), (.40, 100), (.54, 92), (.66, 92)])
        count = 12
        rings = []
        for h in rows:
            start = rad(edge(h))
            rings.append([self.head_point(start + (math.tau - 2 * start) * i / (count - 1), h, .004) for i in range(count)])
        self.b.loft(rings, HAIR, closed=False, outward=False)

    def peak(self, base, inner, outer, centre_y, drop, sweep=70):
        """A short brim across the front of a hat, folded so it has an underside."""
        arc = [math.radians(-90 + a) for a in np.linspace(-sweep, sweep, 7)]
        at = lambda r, y, z: [Vector((math.cos(a) * r[0], centre_y + y + math.sin(a) * r[1], z)) for a in arc]
        rows = [at(inner, 0, base), at(outer, 0, base - drop), at(outer, 0, base - drop - .008), at(inner, 0, base - .012)]
        self.b.loft(rows, LAPEL, closed=False, outward=False)

    def add_flat_cap(self):
        """A working man's cap: a full soft crown pulled down at the front, on a short stiff peak."""
        c, b = self.c, self.b
        self.add_cropped_hair()
        centre_y = .012
        ring = lambda z, rx, ry, dy=0.0: [Vector((math.cos(a) * rx, centre_y + dy + math.sin(a) * ry, z)) for a in (math.tau * i / 14 for i in range(14))]
        base = c.chin_z + c.head_h * .68
        crown = [(-.012, .082, .098, 0), (.004, .086, .102, 0), (.022, .098, .114, -.006), (.040, .104, .122, -.012), (.052, .100, .116, -.012), (.060, .082, .096, -.010), (.0635, .050, .060, -.008), (.064, 0, 0, -.006)]
        b.loft([ring(base + dz, rx, ry, dy) for dz, rx, ry, dy in crown], LAPEL, cap_start=True, cap_end=True)
        self.peak(base + .004, (.082, .094), (.090, .142), centre_y, .018)

    def add_bowler(self):
        """A hard felt bowler with a curled brim."""
        c, b = self.c, self.b
        self.add_cropped_hair()
        centre_y = .010
        ring = lambda z, rx, ry: [Vector((math.cos(a) * rx, centre_y + math.sin(a) * ry, z)) for a in (math.tau * i / 16 for i in range(16))]
        base = c.chin_z + c.head_h * .66
        crown = [(-.004, .130, .146), (.006, .133, .149), (.008, .092, .108), (.03, .090, .106), (.075, .088, .102), (.105, .074, .086), (.122, .048, .056), (.13, .008, .010)]
        b.loft([ring(base + dz, rx, ry) for dz, rx, ry in crown], LAPEL, cap_start=True, cap_end=True)

    def add_bun(self):
        """Hair drawn back and pinned up behind."""
        c = self.c
        self.add_slick_hair()
        top = c.chin_z + c.head_h
        path = [(0, .062, top - .036), (0, .082, top + .002), (0, .082, top + .032), (0, .074, top + .058)]
        self.b.loft(kit.rings_along(path, [.020, .050, .046, .012], 8, side=(1, 0, 0)), HAIR, cap_start=True, cap_end=True)

    # Clothing -----------------------------------------------------------------------------

    def fold(self, theta, z):
        """Cloth hanging from the waist breaks into soft pleats that grow toward the hem."""
        grow = max(0.0, min(1.0, (1.04 - z) / .55))
        return grow * (.0095 * math.sin(theta * 7 + 1.1) + .0055 * math.sin(theta * 13 + .4) + .004 * math.sin(theta * 3 - .7))

    def coat_theta(self, z, x):
        return math.asin(min(1.0, (x / self.rx(z)) ** (SUPER / 2)))

    def coat_point(self, z, theta, offset=0.0, pleats=True):
        s_, c_ = math.sin(theta), math.cos(theta)
        extra = offset + (self.fold(theta, z) if pleats else 0.0)
        x = math.copysign(abs(s_) ** (2 / SUPER), s_) * (self.rx(z) + extra)
        y = -math.copysign(abs(c_) ** (2 / SUPER), c_) * (self.ry(z) + extra)
        if c_ > 0 and self.c.torso_front:
            y -= self.c.torso_front * math.exp(-((z - 1.08) / .17) ** 2) * c_
        return Vector((x, y + self.coat_y(z), z + (.008 * math.sin(theta * 5) if z < self.c.coat_hem + .01 else 0)))

    def add_coat(self):
        b, c = self.b, self.c
        b.tag = 'coat'
        hem = c.coat_hem
        rows = sorted({hem, hem + .13} | {z for z in (.60, .73, .85, .95, 1.02, 1.12, 1.25, 1.36, 1.44, 1.50, 1.55) if z > hem + .15})
        columns = 24
        vs = [(z - .34) / 1.21 for z in rows]
        rings = []
        for z in rows:
            start = self.coat_theta(z, self.gap(z))
            sweep = math.tau - 2 * start
            ring = [self.coat_point(z, start, -.012)]
            ring += [self.coat_point(z, start + sweep * i / (columns - 1)) for i in range(columns)]
            ring.append(self.coat_point(z, start + sweep, -.012))
            rings.append(ring)
        # Mirrored UVs: u runs from the front edge (0) to the centre of the back (1), so both halves share the detail.
        fold_us = [0.0] + [1 - abs(2 * i / (columns - 1) - 1) for i in range(columns)] + [0.0]
        b.loft(rings, COAT, closed=False, outward=False, vs=vs, us=fold_us)

        low = [z for z in rows if z <= 1.12]
        for side in (1, -1):
            strip = []
            for z in low:
                start = self.coat_theta(z, self.gap(z))
                ring = [self.coat_point(z, start + a, -.010) for a in np.linspace(0, math.radians(75), 4)]
                strip.append([Vector((p.x * side, p.y, p.z)) for p in (ring[::-1] if side > 0 else ring)])
            b.loft(strip, LINING, closed=False, outward=False)

        width = table([(1.04, .002), (1.20, .046), (1.34, .094), (1.375, .108), (1.39, .068), (1.46, .066), (1.53, .044)])
        rows2 = [1.04, 1.12, 1.20, 1.28, 1.34, 1.375, 1.39, 1.42, 1.46, 1.50, 1.53]
        rings = []
        for z in rows2:
            gap = self.gap(z)
            rings.append([self.coat_point(z, self.coat_theta(z, gap + s * width(z)), lift) for s, lift in ((0, 0.0), (0, .016), (.5, .022), (1, .018), (1, -.002))])
        b.loft(rings, LAPEL, closed=False, outward=False)
        b.loft([[Vector((-p.x, p.y, p.z)) for p in reversed(r)] for r in rings], LAPEL, closed=False, outward=False)

        rings = []
        for z, lift in ((1.50, .008), (1.545, .012), (1.578, .003)):
            radius = table([(1.50, .080), (1.545, .068), (1.578, .062)])(z) * (1.16 if c.style == 'balding' else 1)
            rings.append(ellipse(0, .012, z, radius + lift, radius + lift, 12, 2.2, math.radians(36), math.tau - math.radians(72)))
        b.loft(rings, LAPEL, closed=False, outward=False)

        # Hip pocket flaps and a chest welt, standing proud of the cloth so they catch light.
        for side in (1, -1):
            for z0, z1, a0, a1 in ((.925, .985, 44, 76), (1.30, 1.325, 58, 74)):
                rings = []
                for z in (z0, z1):
                    ring = [self.coat_point(z, math.radians(a0 + (a1 - a0) * i / 2), .011, pleats=False) for i in range(3)]
                    rings.append([Vector((p.x * side, p.y, p.z)) for p in (ring if side > 0 else ring[::-1])])
                b.loft(rings, (.12, .18, .22, .24), closed=False, outward=False)

    def add_skirt(self):
        """A long full skirt, pleated toward the hem. It's tagged as coat, so the coat-tail bones swing it."""
        b, c = self.b, self.c
        b.tag = 'coat'
        width = table(c.skirt_rx)
        rows = [c.skirt_hem, .22, .36, .52, .68, .82, .94, 1.04]
        columns = 18
        rings = []
        for z in rows:
            ring = []
            for i in range(columns):
                theta = math.tau * i / columns
                radius = width(z) + self.fold(theta, z) * 1.8
                ring.append(Vector((math.cos(theta) * radius, math.sin(theta) * radius * .84 + .006, z)))
            rings.append(ring)
        b.loft(rings, LEGS, vs=[(z - rows[0]) / (rows[-1] - rows[0]) for z in rows], cap_start=False)

    def add_torso(self):
        b, c = self.b, self.c
        b.tag = 'torso'
        heights = [.90, 1.08, 1.20, 1.32, 1.42, 1.50, 1.54]
        count = 12
        rings = []
        for z, rx, ry in zip(heights, c.torso_rx, c.torso_ry):
            ring = ellipse(0, .008, z, rx, ry, count, 2.4)
            for p in ring:
                if p.y < .008:
                    p.y -= c.torso_front * math.exp(-((z - 1.08) / .17) ** 2)
            rings.append(ring)
        # u is 0 at the front centre and 1 at the spine, packed so the visible front gets most of the texels.
        us = [(1 - abs(1 - 2 * i / count)) for i in range(count)]
        us = [(1 - u) ** 1.7 for u in us]
        b.loft(rings, TORSO, vs=[(z - .90) / .64 for z in heights], us=us, cap_start=True)

        b.tag = 'neck'
        collar_r = 1.16 if c.style == 'balding' else 1.0
        rings = [ellipse(0, .006, z, r * collar_r, r * collar_r, 10, 2.2, math.radians(4), math.tau - math.radians(8)) for z, r in ((1.525, .064), (1.578, .058))]
        b.loft(rings, SHIRT, closed=False, outward=False)
        for side in (1, -1):
            wing = [[(side * .006, -.066, 1.580), (side * .040, -.056, 1.584)], [(side * .012, -.080, 1.545), (side * .054, -.062, 1.552)], [(side * .040, -.088, 1.515), (side * .064, -.066, 1.535)]]
            b.loft([[Vector(p) for p in (r if side > 0 else r[::-1])] for r in wing], SHIRT, closed=False, outward=False)

        b.tag = 'tie'
        if c.tie == 'none':
            pass
        elif c.tie == 'long':
            knot = [(0, -.074, 1.522), (0, -.080, 1.537), (0, -.078, 1.552)]
            b.loft(kit.rings_along(knot, [(.012, .009), (.019, .012), (.013, .009)], 6, side=(1, 0, 0)), TIE, cap_start=True, cap_end=True)
            blade = [(0, -.092, 1.372), (0, -.105, 1.39), (0, -.103, 1.43), (0, -.090, 1.48), (0, -.076, 1.53)]
            b.loft(kit.rings_along(blade, [(.018, .003), (.018, .003), (.017, .003), (.014, .003), (.011, .003)], 6, side=(1, 0, 0)), TIE, cap_start=True)
        else:
            knot = [(0, -.083, 1.525), (0, -.092, 1.532), (0, -.083, 1.540)]
            b.loft(kit.rings_along(knot, [.010, .015, .010], 6, side=(1, 0, 0)), TIE, cap_start=True, cap_end=True)
            for side in (1, -1):
                wing = [(side * .006, -.092, 1.532), (side * .040, -.088, 1.534), (side * .072, -.074, 1.522)]
                b.loft(kit.rings_along(wing, [(.016, .006), (.026, .008), (.022, .006)], 4, side=(0, 0, 1)), TIE, cap_start=True, cap_end=True)

    def arm_path(self, side):
        path = [(.170, .006, 1.425), (.190, .006, 1.412), (.208, .006, 1.375), (.222, .008, 1.29), (.244, .012, 1.170), (.268, -.004, 1.04), (.285, -.024, .925), (.286, -.025, .920), (.295, -.034, .865), (.296, -.035, .860)]
        extra = .022 if self.c.style == 'balding' else 0
        return [(side * (x + extra), y, z) for x, y, z in path]

    def add_arms(self):
        b = self.b
        radii = [.028, .048, .058, .062, .059, .055, .051, .059, .059, .028]
        vs = [i / 9 for i in range(10)]
        for side in (1, -1):
            b.tag = f'arm_{"L" if side > 0 else "R"}'
            path = self.arm_path(side)
            b.loft(kit.rings_along(path, radii, 9, side=(0, 1, 0)), SLEEVE, cap_end=True, vs=vs)
            # A line of white shirt cuff shows past the coat sleeve.
            cuff = [Vector(path[7]), Vector(path[8]) + (Vector(path[8]) - Vector(path[7])).normalized() * .012]
            b.loft(kit.rings_along([tuple(p) for p in cuff], [.040, .040], 7, side=(0, 1, 0)), SHIRT, cap_end=True)
            b.tag = f'hand_{"L" if side > 0 else "R"}'
            self.add_hand(side)

    def add_hand(self, side):
        """Built in hand space: a runs index to little finger, n out of the back of the hand, c toward the fingertips."""
        b = self.b
        tag = 'L' if side > 0 else 'R'
        wrist, across, back, down = hand_frame(self.c, side)

        def at(a, n, c):
            return wrist + across * a + back * n + down * c

        sections = [(0, .029, .021, 0), (.046, .040, .019, .001), (.082, .044, .0155, .002), (.100, .0435, .0135, .003), (.110, .040, .0095, .002)]
        rings = []
        for c, half, thick, lift in sections:
            ring = []
            for i in range(8):
                angle = math.tau * i / 8
                s_, c_ = math.sin(angle), math.cos(angle)
                ring.append(at(math.copysign(abs(s_) ** .75, s_) * half, lift + math.copysign(abs(c_) ** .75, c_) * thick, c))
            rings.append(ring)
        b.loft(rings, PALM, cap_end=True, vs=[c / .110 for c, *_ in sections])

        def finger(base, length, curl, radius):
            a, n, c = base
            path = [at(a, n - .002, c - .014)]
            for portion, angle in zip((.46, .30, .24), curl):
                n -= math.sin(angle) * length * portion
                c += math.cos(angle) * length * portion
                path.append(at(a, n, c))
            b.loft(kit.rings_along(path, [radius, radius * .96, radius * .88, radius * .68], 5, side=tuple(back)), FINGER, cap_end=True, vs=[0, .47, .76, 1])

        b.tag = f'finger_{tag}'
        finger((-.0315, .002, .106), .076, (.24, .62, .96), .0096)
        finger((-.0108, .004, .111), .084, (.28, .72, 1.08), .0100)
        finger((.0102, .003, .108), .078, (.34, .82, 1.18), .0095)
        finger((.0300, .000, .100), .060, (.42, .94, 1.30), .0082)
        b.tag = f'thumb_{tag}'
        thumb = [at(-.024, -.006, .016), at(-.040, -.014, .042), at(-.047, -.020, .072), at(-.045, -.022, .096), at(-.040, -.022, .116)]
        b.loft(kit.rings_along(thumb, [.0175, .0165, .0125, .0108, .0078], 5, side=tuple(back)), FINGER, cap_end=True, vs=[.1, .3, .55, .78, 1])

    def add_legs(self):
        b, c = self.b, self.c
        path = [(c.hips, .008, .94), (c.hips + .004, .004, .78), (c.hips + .010, -.006, .52), (c.hips + .016, .008, .30), (c.hips + .020, .012, .135), (c.hips + .020, .012, .105)]
        radii = [c.thigh, c.thigh * .92, .071, .066, .064, .062]
        for side in (1, -1):
            b.tag = f'leg_{"L" if side > 0 else "R"}'
            b.loft(kit.rings_along([(side * x, y, z) for x, y, z in path], radii, 8, side=(1, 0, 0)), LEGS, cap_end=True, vs=[i / 5 for i in range(6)])

    def add_boots(self):
        b, c = self.b, self.c

        def turned(side, x, y, z):
            a = math.radians(8)
            return Vector((side * (c.hips + .023 + x * math.cos(a) - y * math.sin(a)), .012 + x * math.sin(a) + y * math.cos(a), z))

        for side in (1, -1):
            b.tag = f'foot_{"L" if side > 0 else "R"}'
            shape = [(.098, .014, .070, .022), (.088, .037, .092, .012), (.048, .047, .118, .012), (-.010, .049, .108, .012), (-.060, .051, .088, .012), (-.110, .054, .074, .012), (-.150, .052, .068, .012), (-.176, .038, .058, .012), (-.188, .014, .044, .016)]
            rings = []
            for y, half, top, bottom in shape:
                mid, tall = (top + bottom) / 2, (top - bottom) / 2
                rings.append([turned(side, math.sin(a) * half, y, mid + math.copysign(abs(math.cos(a)) ** .75, math.cos(a)) * tall) for a in (math.tau * i / 10 for i in range(10))])
            b.loft(rings, BOOT, cap_start=True, cap_end=True)
            shaft = [turned(side, 0, .025, z) for z in (.075, .125, .165)]
            b.loft(kit.rings_along(shaft, [(.050, .062), (.049, .060), (.052, .062)], 8, side=(1, 0, 0)), BOOT, cap_end=True)
            outline = ((-.040, .104), (.040, .104), (.052, .05), (.056, -.08), (.056, -.15), (.022, -.197), (-.022, -.197), (-.056, -.15), (-.056, -.08), (-.052, .05))
            b.loft([[turned(side, x, y, z) for x, y in outline] for z in (.0, .014)], LINING, cap_start=True, cap_end=True)
            # A raised heel block, separate from the sole.
            heel = ((-.040, .104), (.040, .104), (.046, .03), (-.046, .03))
            b.loft([[turned(side, x, y, z) for x, y in heel] for z in (-.0001, .024)], LINING, cap_start=True, cap_end=True)

    def build(self):
        self.add_boots()
        if self.c.skirt_hem:
            self.add_skirt()
        else:
            self.add_legs()
        self.add_torso()
        self.add_coat()
        self.add_arms()
        self.add_head()
        self.add_hair()
        return self.b

    # Skeleton -----------------------------------------------------------------------------

    def bones(self):
        c = self.c
        chin = c.chin_z
        extra = .022 if c.style == 'balding' else 0
        table_ = {
            'root': ((0, 0, 0), (0, 0, .12), None),
            'hips': ((0, .008, .94), (0, .008, 1.06), 'root'),
            'spine': ((0, .008, 1.06), (0, .006, 1.22), 'hips'),
            'chest': ((0, .006, 1.22), (0, .008, 1.46), 'spine'),
            'neck': ((0, .010, 1.50), (0, .002, chin + .03), 'chest'),
            'head': ((0, .002, chin + .03), (0, -.012, chin + c.head_h), 'neck'),
        }
        table_['weapon'] = (tuple(WEAPON_REST), tuple(WEAPON_REST + Vector((0, 0, .2))), 'root')

        def point(side, a, n, along):
            wrist_, across, back, down = hand_frame(c, side)
            return wrist_ + across * a + back * n + down * along

        table_.update(spring_bones(c))

        for side, suffix in ((1, 'L'), (-1, 'R')):
            shoulder = (side * (.172 + extra), .006, 1.425)
            elbow = (side * (.244 + extra), .012, 1.172)
            wrist = (side * (.296 + extra), -.036, .884)
            hand = (side * (.310 + extra), -.050, .775)
            hip = (side * c.hips, .008, .93)
            knee = (side * (c.hips + .010), -.006, .52)
            ankle = (side * (c.hips + .022), .014, .105)
            toe = (side * (c.hips + .030), -.150, .040)
            table_.update({
                f'clavicle_{suffix}': ((side * .03, .008, 1.455), shoulder, 'chest'),
                f'upperarm_{suffix}': (shoulder, elbow, f'clavicle_{suffix}'),
                f'forearm_{suffix}': (elbow, wrist, f'upperarm_{suffix}'),
                f'hand_{suffix}': (wrist, hand, f'forearm_{suffix}'),
                f'fingers_{suffix}': (tuple(point(side, 0, .002, .105)), tuple(point(side, 0, -.006, .142)), f'hand_{suffix}'),
                f'fingertips_{suffix}': (tuple(point(side, 0, -.008, .142)), tuple(point(side, 0, -.040, .178)), f'fingers_{suffix}'),
                f'thumb_{suffix}': (tuple(point(side, -.024, -.006, .016)), tuple(point(side, -.045, -.020, .080)), f'hand_{suffix}'),
                f'thigh_{suffix}': (hip, knee, 'hips'),
                f'shin_{suffix}': (knee, ankle, f'thigh_{suffix}'),
                f'foot_{suffix}': (ankle, toe, f'shin_{suffix}'),
            })
        return table_

    def spring_share(self, tag, point, weights):
        """Hands the loose parts of a mesh over to the spring bones, leaving what's near the body where it was."""
        c = self.c
        total = sum(weights.values())
        body = {name: w / total for name, w in weights.items()}
        x, y, z = point
        if tag == 'coat' and z < 1.02:
            depth = max(0.0, min(1.0, (.98 - z) / (.98 - (c.skirt_hem or c.coat_hem))))
            share = smooth_step(depth / .32)
            lower = smooth_step((depth - .35) / .3)
            near = {name: 1 / ((x - sx * .17) ** 2 + (y - sy * .19) ** 2 + .004) ** 2 for name, (sx, sy) in COAT_TAILS.items()}
            pair = sorted(near.items(), key=lambda kv: -kv[1])[:2]
            sum_near = sum(w for _, w in pair)
            result = {name: w * (1 - share) for name, w in body.items()}
            for name, w in pair:
                result[f'sp_coat_{name}_1'] = share * (1 - lower) * w / sum_near
                result[f'sp_coat_{name}_2'] = share * lower * w / sum_near
            return result
        if tag == 'hair':
            share = smooth_step((c.chin_z + .23 - z) / .15) * .9
            if share <= 0:
                return body
            sides = {name: max(0.0, sx * x + sy * y) ** 2 + 1e-6 for name, (sx, sy) in HAIR_SIDES.items()}
            sum_sides = sum(sides.values())
            result = {name: w * (1 - share) for name, w in body.items()}
            result.update({f'sp_hair_{name}': share * w / sum_sides for name, w in sides.items()})
            return result
        return body

    def rig(self, obj):
        bones = self.bones()
        armature = bpy.data.armatures.new(f'{self.c.name}_rig')
        rig = bpy.data.objects.new(f'{self.c.name}_rig', armature)
        bpy.context.scene.collection.objects.link(rig)
        bpy.context.view_layer.objects.active = rig
        rig.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        for name, (head, tail, _) in bones.items():
            bone = armature.edit_bones.new(name)
            bone.head, bone.tail = head, tail
            bone.roll = 0
        for name, (_, _, parent) in bones.items():
            if parent:
                armature.edit_bones[name].parent = armature.edit_bones[parent]
        bpy.ops.object.mode_set(mode='OBJECT')

        def candidates(tag):
            limbs = {'L', 'R'}
            if tag in ('head', 'hair'):
                return ['head']
            if tag == 'neck':
                return ['neck', 'head', 'chest']
            if tag == 'tie':
                return ['chest', 'neck', 'spine']
            if tag == 'torso':
                return ['hips', 'spine', 'chest', 'neck']
            if tag == 'coat':
                return ['hips', 'spine', 'chest', 'neck', 'clavicle_L', 'clavicle_R', 'upperarm_L', 'upperarm_R', 'thigh_L', 'thigh_R']
            kind, side = tag.split('_')
            assert side in limbs
            if kind == 'finger':
                return ['finger']
            return {'thumb': [f'thumb_{side}', f'hand_{side}'],
                    'arm': [f'clavicle_{side}', f'upperarm_{side}', f'forearm_{side}', 'chest'],
                    'hand': [f'hand_{side}', f'forearm_{side}'],
                    'leg': ['hips', f'thigh_{side}', f'shin_{side}'],
                    'foot': [f'foot_{side}', f'shin_{side}']}[kind]

        groups = {name: obj.vertex_groups.new(name=name) for name in bones}
        segments = {name: (np.array(h, dtype=float), np.array(t, dtype=float)) for name, (h, t, _) in bones.items()}

        def distance(point, name):
            a, b_ = segments[name]
            ab = b_ - a
            t = np.clip(np.dot(point - a, ab) / np.dot(ab, ab), 0, 1)
            return float(np.linalg.norm(point - (a + ab * t)))

        def finger_weights(point, side):
            # The two bones run down the middle of the hand, so distance along the finger decides, not distance to the bone.
            wrist_, _, _, down_ = hand_frame(self.c, 1 if side == 'L' else -1)
            along = float(np.dot(point - np.array(wrist_), np.array(down_)))
            knuckle = min(1.0, max(0.0, (along - .094) / .024))
            middle = min(1.0, max(0.0, (along - .136) / .020))
            return {f'hand_{side}': 1 - knuckle, f'fingers_{side}': knuckle * (1 - middle), f'fingertips_{side}': knuckle * middle}

        for i, tag in enumerate(self.b.tags):
            point = np.array(obj.data.vertices[i].co)
            if tag.startswith('finger_'):
                for name, w in finger_weights(point, tag[-1]).items():
                    if w > .01:
                        groups[name].add([i], w, 'REPLACE')
                continue
            names = candidates(tag)
            weights = {}
            for name in names:
                d = distance(point, name) + .012
                w = 1 / d ** 4
                if tag == 'coat' and name.startswith('thigh'):
                    w *= .16   # The skirt follows the legs loosely rather than splitting between them.
                if tag == 'coat' and name.startswith('upperarm'):
                    w *= .4
                weights[name] = w
            weights = self.spring_share(tag, point, weights)
            top = sorted(weights.items(), key=lambda kv: -kv[1])[:4]
            total = sum(w for _, w in top)
            for name, w in top:
                if w / total > .01:
                    groups[name].add([i], w / total, 'REPLACE')

        modifier = obj.modifiers.new('rig', 'ARMATURE')
        modifier.object = rig
        obj.parent = rig
        return rig


# Animation ------------------------------------------------------------------------------

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
MOVED_BONES = ('hips', 'weapon')


def apply_pose(rig, pose, offset=None):
    """`pose` maps bone name to a list of (axis, angle). Forward is -Y, so +X rotation swings limbs backward."""
    for bone in rig.pose.bones:
        rest = bone.bone.matrix_local.to_quaternion()
        q = Quaternion()
        for axis, angle in pose.get(bone.name, ()):
            q = Quaternion(axis, angle) @ q
        bone.rotation_mode = 'QUATERNION'
        bone.rotation_quaternion = rest.inverted() @ q @ rest
        bone.location = rest.inverted() @ (offset or Vector()) if bone.name == 'hips' else Vector()


def key_pose(rig, frame):
    for bone in rig.pose.bones:
        if bone.name.startswith('sp_'):
            continue
        bone.keyframe_insert('rotation_quaternion', frame=frame)
        if bone.name in MOVED_BONES:
            bone.keyframe_insert('location', frame=frame)


def set_pose(rig, frame, pose, offset=None):
    apply_pose(rig, pose, offset)
    key_pose(rig, frame)


def stand(t, breath=1.0):
    """A relaxed stance that's never quite still. Frequencies are whole numbers so loops close."""
    wave = math.sin(t * math.tau)
    shift = math.sin(t * math.tau + .6)
    look = math.sin(t * math.tau) * .6 + math.sin(t * math.tau * 3 + 1) * .25
    arm = math.sin(t * math.tau - .7)
    return {
        'spine': [(X, .012 * wave * breath), (Y, .012 * shift)],
        'chest': [(X, -.022 * wave * breath), (Y, -.022 * shift), (Z, .02 * look)],
        'neck': [(Z, .04 * look)],
        'head': [(X, .018 * wave * breath + .012 * math.sin(t * math.tau * 2)), (Z, .07 * look), (Y, .012 * shift)],
        'clavicle_L': [(Y, -.016 * wave)], 'clavicle_R': [(Y, .016 * wave)],
        'upperarm_L': [(X, .03 + .016 * arm), (Y, .07)], 'upperarm_R': [(X, .01 - .016 * arm), (Y, -.07)],
        'forearm_L': [(X, -.20 - .025 * arm)], 'forearm_R': [(X, -.25 + .025 * arm)],
        'hand_L': [(X, -.16)], 'hand_R': [(X, -.20)],
    }


def idle_pose(t):
    """The weight rolls from foot to foot, and the unloaded knee softens."""
    pose = stand(t)
    shift = math.sin(t * math.tau + .6)
    pose['hips'] = [(Y, .022 * shift)]
    soft_l, soft_r = max(0.0, -shift), max(0.0, shift)
    pose['thigh_L'] = [(X, -.05 * soft_l)]
    pose['shin_L'] = [(X, .10 * soft_l)]
    pose['foot_L'] = [(X, -.05 * soft_l)]
    pose['thigh_R'] = [(X, -.05 * soft_r)]
    pose['shin_R'] = [(X, .10 * soft_r)]
    pose['foot_R'] = [(X, -.05 * soft_r)]
    return pose, Vector((.014 * shift, 0, -.006 * abs(shift)))


def walk_pose(t, stride, knee, lean, swing, bob, elbow, drive=1.0):
    """Left foot lands at t=0. Hips turn with the legs, shoulders turn against them, and arms and hands trail a beat behind."""
    c, s = math.cos(t * math.tau), math.sin(t * math.tau)
    pose = {
        'hips': [(Z, -.10 * c * drive), (Y, -.045 * s * drive)],
        'spine': [(X, lean), (Z, .06 * c * drive), (Y, .03 * s * drive)],
        'chest': [(X, .02 + lean * .3), (Z, .14 * c * drive), (Y, .03 * s * drive)],
        'neck': [(Z, -.04 * c * drive)],
        'head': [(X, -lean * .75 + .015 * math.cos(t * math.tau * 2)), (Z, -.06 * c * drive), (Y, -.02 * s * drive)],
        'clavicle_L': [(Z, .05 * c * drive)], 'clavicle_R': [(Z, .05 * c * drive)],
    }
    for side, suffix, phase in ((1, 'L', 0.0), (-1, 'R', .5)):
        p = (t + phase) % 1
        angle = p * math.tau
        thigh = -stride * math.cos(angle)
        bend = knee * max(0.0, math.sin((p - .5) * math.tau)) ** 1.2 + .06
        toe_off = .55 * math.exp(-(((p - .47) / .09) ** 2))
        heel = -.28 * math.exp(-((min(p, 1 - p) / .07) ** 2))
        pose[f'thigh_{suffix}'] = [(X, thigh)]
        pose[f'shin_{suffix}'] = [(X, bend)]
        pose[f'foot_{suffix}'] = [(X, -(thigh + bend) * .75 + toe_off + heel)]
        pose[f'upperarm_{suffix}'] = [(X, swing * math.cos(angle - .25)), (Y, -side * .07)]
        pose[f'forearm_{suffix}'] = [(X, -elbow - .22 * max(0.0, math.cos(angle - .75)))]
        pose[f'hand_{suffix}'] = [(X, -.16 - .12 * math.cos(angle - 1.1))]
    drop = Vector((.016 * s * drive, 0, -bob * (1 - abs(math.cos(t * math.tau)))))
    return pose, drop


def add_actions(rig, prefix, c, shovel=False):
    frames = 24
    hands = {'L': hand_frame(c, 1), 'R': hand_frame(c, -1)}

    def track_action(action):
        track = rig.animation_data.nla_tracks.new()
        track.name = action.name
        track.strips.new(action.name, 1, action)
        rig.animation_data.action = None

    def record(name, seconds, step, loop, solve):
        """Solves each frame first and keys it afterward, so a half-keyed pose can't feed back into the solve."""
        length = round(seconds * frames)
        rig.animation_data_create()
        rig.animation_data.action = None
        rig.animation_data.use_nla = False
        taken = []
        for frame in range(0, length + 1, step):
            solve(0.0 if loop and frame == length else frame / length)
            armed.update()
            taken.append((frame, {bone.name: (bone.rotation_quaternion.copy(), bone.location.copy()) for bone in rig.pose.bones}))
        rig.animation_data.use_nla = True
        action = bpy.data.actions.new(f'{prefix}_{name}')
        action.use_fake_user = True
        rig.animation_data.action = action
        for frame, pose in taken:
            for bone in rig.pose.bones:
                bone.rotation_quaternion, bone.location = pose[bone.name]
            key_pose(rig, frame + 1)
        track_action(action)

    def clip(name, seconds, pose_at, step=2, loop=True, held=False):
        if held and shovel:
            def solve(t):
                result = pose_at(t, seconds * t)
                pose, offset = result if isinstance(result, tuple) else (result, None)
                armed.close_fist(pose, hands, 'L')
                apply_pose(rig, pose, offset)
                armed.update()
                armed.follow_left_hand(rig, hands)
            record(name, seconds, step, loop, solve)
            return
        action = bpy.data.actions.new(f'{prefix}_{name}')
        action.use_fake_user = True
        rig.animation_data_create()
        rig.animation_data.action = action
        length = round(seconds * frames)
        for frame in range(0, length + 1, step):
            t = frame / length
            result = pose_at(0.0 if loop and frame == length else t, seconds * t)
            pose, offset = result if isinstance(result, tuple) else (result, None)
            set_pose(rig, frame + 1, pose, offset)
        track_action(action)

    ease = armed.ease
    key = armed.key

    clip('idle', 6.0, lambda t, s: idle_pose(t), step=4)
    clip('walk', 1.0, lambda t, s: walk_pose(t, .42, .98, .05, .38, .024, .26))
    clip('run', .66, lambda t, s: walk_pose(t, .74, 1.5, .22, .66, .036, 1.2, 1.5))

    def talk(t, s):
        pose = stand(t, .7)
        w1, w2, w3 = math.sin(t * math.tau * 2), math.sin(t * math.tau * 3 + 1), math.sin(t * math.tau * 5 + 2)
        pose['upperarm_R'] = [(X, -.34 - .10 * w1), (Y, -.12 - .05 * w2)]
        pose['forearm_R'] = [(X, -1.05 - .26 * w2)]
        pose['hand_R'] = [(X, -.3 * w1), (Y, .2 * w3)]
        pose['upperarm_L'] = [(X, -.05 - .05 * w2), (Y, .09)]
        pose['forearm_L'] = [(X, -.42 - .18 * w1)]
        pose['chest'] += [(Z, .05 * w1), (X, .025 * w3)]
        pose['head'] = [(X, .06 * w2 + .02 * w3), (Z, .08 * w1), (Y, .03 * w2)]
        return pose, Vector((.01 * math.sin(t * math.tau), 0, 0))

    clip('talk', 4.0, talk, step=3)

    def worried(t, s):
        pose = stand(t, 1.3)
        pose['head'] = [(X, .30 + .03 * math.sin(t * math.tau * 2))]
        pose['chest'] = [(X, .10)]
        pose['upperarm_L'] = pose['upperarm_R'] = [(X, -.12)]
        pose['forearm_L'] = [(X, -1.25), (Z, -.3)]
        pose['forearm_R'] = [(X, -1.25), (Z, .3)]
        return pose

    clip('worried', 4.0, worried, step=3)

    def proud(t, s):
        pose = stand(t, .6)
        pose['spine'] = [(X, -.05)]
        pose['chest'] = [(X, -.05)]
        pose['head'] = [(X, -.10 + .012 * math.sin(t * math.tau))]
        pose['upperarm_R'] = pose['upperarm_L'] = [(X, .10)]
        pose['forearm_R'] = pose['forearm_L'] = [(X, -.18)]
        return pose

    clip('proud', 4.0, proud, step=4)

    def reach(t, s):
        k = ease(t / .45)
        pose = stand(t * .4, .5)
        pose['chest'] = [(X, .05 * k), (Z, .10 * k)]
        pose['upperarm_R'] = [(X, -1.05 * k), (Y, .12 * k)]
        pose['forearm_R'] = [(X, -.34 * k - .1)]
        pose['head'] = [(X, .06 * k)]
        return pose

    clip('reach', 2.0, reach, step=2, loop=False)

    def block(t, s):
        k = ease(t / .25)
        pose = stand(t * .4, .5)
        pose['spine'] = [(X, .08 * k)]
        pose['upperarm_L'] = [(X, -1.2 * k), (Y, -.15 * k)]
        pose['forearm_L'] = [(X, -.22 * k - .1)]
        pose['hand_L'] = [(X, .5 * k)]
        pose['head'] = [(Z, -.25 * k)]
        return pose

    clip('block', 2.0, block, step=2, loop=False)

    def carry(t, s):
        pose, drop = walk_pose(t, .34, .85, .05, .28, .018, .20)
        pose['upperarm_R'] = [(X, .03), (Y, .05)]
        pose['forearm_R'] = [(X, -.08)]
        return pose, drop

    clip('walk_carry', 1.1, carry)

    def dodge_forward(t, s):
        # A plain somersault: duck, tuck, roll once over on the ground, then stand up.
        turn = ease((t - .10) / .56)
        tuck = ease((t - .03) / .16) * (1 - ease((t - .60) / .36))
        pose = stand(t * .3, .4)
        pose['hips'] = [(X, turn * math.tau)]
        pose['spine'] = [(X, .55 * tuck)]
        pose['chest'] = [(X, .42 * tuck)]
        pose['head'] = [(X, .40 * tuck)]
        for suffix, reach_, knee_ in (('L', 1.95, 2.25), ('R', 1.75, 2.1)):
            pose[f'thigh_{suffix}'] = [(X, -reach_ * tuck)]
            pose[f'shin_{suffix}'] = [(X, knee_ * tuck)]
            pose[f'foot_{suffix}'] = [(X, .35 * tuck)]
            pose[f'upperarm_{suffix}'] = [(X, -.95 * tuck), (Y, (.1 if suffix == 'L' else -.1))]
            pose[f'forearm_{suffix}'] = [(X, -1.35 * tuck - .15)]
        return pose, Vector((0, 0, -.54 * tuck))

    clip('dodge_forward', .85, dodge_forward, step=1, loop=False, held=True)

    def dodge_back(t, s):
        # A startled hop backward, arms up, and a stumble to recover.
        k = ease(t / .2) * (1 - ease((t - .55) / .45))
        pose = stand(t * .3, .4)
        pose['spine'] = [(X, -.20 * k)]
        pose['chest'] = [(X, .10 * k)]
        pose['head'] = [(X, .20 * k)]
        pose['thigh_L'] = [(X, -.55 * k)]
        pose['shin_L'] = [(X, .80 * k)]
        pose['foot_L'] = [(X, -.25 * k)]
        pose['thigh_R'] = [(X, .22 * k)]
        pose['shin_R'] = [(X, .55 * k)]
        pose['foot_R'] = [(X, -.35 * k)]
        pose['upperarm_L'] = [(X, -.85 * k), (Y, .15 * k)]
        pose['forearm_L'] = [(X, -.95 * k - .1)]
        pose['upperarm_R'] = [(X, -.70 * k), (Y, -.15 * k)]
        pose['forearm_R'] = [(X, -1.05 * k - .1)]
        return pose, Vector((0, 0, -.14 * k))

    clip('dodge_back', .5, dodge_back, step=1, loop=False, held=True)

    def swing(a, weight):
        """`a` above zero is wound up, below zero is the follow-through. Both hands stay on the haft."""
        up, down = max(a, 0.0), max(-a, 0.0)
        pose = stand(.2, .3)
        pose['hips'] = [(Z, -.20 * up + .22 * down)]
        pose['spine'] = [(X, .08 - .14 * up + .34 * down * weight), (Z, -.20 * up + .14 * down)]
        pose['chest'] = [(X, .04 + .10 * down), (Z, -.42 * up + .34 * down)]
        pose['head'] = [(Z, .34 * up - .22 * down), (X, -.10 * down)]
        high = 1.2 + .9 * weight
        pose['upperarm_R'] = [(X, -.38 - high * up - .85 * down), (Y, -.12 * up), (Z, .28)]
        pose['forearm_R'] = [(X, -.70 - .95 * up - .15 * down)]
        pose['upperarm_L'] = [(X, -.42 - high * up - .85 * down), (Y, .08), (Z, -.46)]
        pose['forearm_L'] = [(X, -.80 - .95 * up - .15 * down)]
        pose['hand_R'] = [(X, -.3 * up + .3 * down)]
        pose['thigh_L'] = [(X, -.16 - .46 * down * weight + .08 * up)]
        pose['shin_L'] = [(X, .26 + .24 * down)]
        pose['foot_L'] = [(X, .10 + .2 * down)]
        pose['thigh_R'] = [(X, .10 + .34 * down + .10 * up)]
        pose['shin_R'] = [(X, .22 + .14 * up)]
        pose['foot_R'] = [(X, -.26 - .1 * down)]
        return pose, Vector((0, 0, -.05 - .10 * down * weight - .04 * up))

    for name, seconds, strike, weight in (('attack_light', .8, .375, .7), ('attack_heavy', 1.35, .53, 1.2), ('enemy_light', 1.2, .54, .7), ('enemy_heavy', 1.8, .61, 1.2)):
        def attack(t, s, strike=strike, weight=weight):
            return swing(key(t, [(0, 0), (strike * .8, 1), (strike, 1.06), (strike + .11, -1), (strike + .2, -1), (1, 0)]), weight)
        clip(name, seconds, attack, step=1, loop=False)

    def guard(t, s):
        wave = math.sin(t * math.tau)
        pose = stand(t, .6)
        pose['spine'] = [(X, .16)]
        pose['chest'] = [(X, .06 + .012 * wave)]
        pose['head'] = [(X, -.14)]
        # The haft goes across the chest, one fist at each end.
        pose['upperarm_R'] = [(X, -.72), (Y, -.16)]
        pose['forearm_R'] = [(X, -1.18)]
        pose['hand_R'] = [(Y, -1.42)]
        pose['upperarm_L'] = [(X, -.72), (Y, .16)]
        pose['forearm_L'] = [(X, -1.18)]
        for suffix, ahead in (('L', -.34), ('R', .12)):
            pose[f'thigh_{suffix}'] = [(X, ahead)]
            pose[f'shin_{suffix}'] = [(X, .40)]
            pose[f'foot_{suffix}'] = [(X, -.08 - ahead * .4)]
        return pose, Vector((0, 0, -.07 - .004 * wave))

    clip('guard', 2.0, guard, step=4)

    def hit(t, s):
        k = key(t, [(0, 0), (.22, 1), (1, 0)])
        pose = stand(.3, .3)
        pose['spine'] = [(X, -.22 * k), (Z, .14 * k)]
        pose['chest'] = [(X, -.18 * k), (Z, .18 * k)]
        pose['head'] = [(X, -.30 * k), (Z, -.2 * k)]
        pose['upperarm_R'] = [(X, -.3 * k), (Y, -.2 * k)]
        pose['upperarm_L'] = [(X, .2 * k), (Y, .3 * k)]
        return pose, Vector((0, 0, -.03 * k))

    clip('hit', .4, hit, step=1, loop=False, held=True)

    def stagger(t, s):
        k = key(t, [(0, 0), (.14, 1), (.8, .9), (1, 0)])
        sway = math.sin(t * math.tau * 2) * k
        pose = stand(.3, .3)
        pose['hips'] = [(Y, .10 * sway)]
        pose['spine'] = [(X, .22 * k), (Y, -.08 * sway)]
        pose['chest'] = [(X, .20 * k), (Z, .14 * sway)]
        pose['head'] = [(X, .55 * k), (Z, -.22 * sway)]
        pose['upperarm_R'] = [(X, .10 * k), (Y, -.24 * k)]
        pose['upperarm_L'] = [(X, .04 * k), (Y, .30 * k)]
        pose['forearm_R'] = pose['forearm_L'] = [(X, -.12)]
        for suffix, bend in (('L', 1.0 + .5 * sway), ('R', 1.0 - .5 * sway)):
            pose[f'thigh_{suffix}'] = [(X, -.30 * k * bend)]
            pose[f'shin_{suffix}'] = [(X, .62 * k * bend)]
            pose[f'foot_{suffix}'] = [(X, -.32 * k * bend)]
        return pose, Vector((.04 * sway, 0, -.13 * k))

    clip('stagger', 1.6, stagger, step=2, loop=False, held=True)

    def fall_back(fall):
        pose = stand(.3, .2)
        pose['hips'] = [(X, -1.5 * fall)]
        pose['head'] = [(X, .35 * fall)]
        pose['upperarm_R'] = [(X, .2 * fall), (Y, -.7 * fall)]
        pose['upperarm_L'] = [(X, .2 * fall), (Y, .7 * fall)]
        pose['thigh_L'] = [(X, -.34 * fall)]
        pose['shin_L'] = [(X, .50 * fall)]
        pose['thigh_R'] = [(X, -.1 * fall)]
        pose['shin_R'] = [(X, .16 * fall)]
        return pose, Vector((0, 0, -.82 * fall))

    clip('down', 2.4, lambda t, s: fall_back(key(t, [(0, 0), (.2, 1), (.72, 1), (1, 0)])), step=2, loop=False, held=True)
    clip('death', 1.6, lambda t, s: fall_back(key(t, [(0, 0), (.35, 1), (1, 1)])), step=2, loop=False, held=True)

    def finisher(t, s):
        a = key(t, [(0, 0), (.32, 1), (.42, 1.08), (.5, -1.1), (.62, -1.1), (.7, .4), (.74, -1.1), (1, 0)])
        return swing(a, 1.4)

    clip('finisher', 1.4, finisher, step=1, loop=False)

    def beaten(t, s):
        knees = key(t, [(0, 0), (.3, 1), (1, 1)])
        fall = key(t, [(0, 0), (.55, 0), (.85, 1), (1, 1)])
        pose = stand(.3, .2)
        pose['hips'] = [(X, 1.5 * fall)]
        pose['spine'] = [(X, .22 * knees)]
        pose['head'] = [(X, .6 * knees)]
        pose['upperarm_R'] = pose['upperarm_L'] = [(X, .14 * knees)]
        for suffix in 'LR':
            pose[f'thigh_{suffix}'] = [(X, -.30 * knees * (1 - fall))]
            pose[f'shin_{suffix}'] = [(X, 1.5 * knees * (1 - fall))]
            pose[f'foot_{suffix}'] = [(X, .6 * knees * (1 - fall))]
        return pose, Vector((0, 0, -.42 * knees - .42 * fall))

    clip('beaten', 1.4, beaten, step=1, loop=False)

    def exhausted(t, s):
        wave = math.sin(t * math.tau * 2)
        pose = stand(t, .3)
        pose['spine'] = [(X, .62 + .03 * wave)]
        pose['chest'] = [(X, .32 + .05 * wave)]
        pose['head'] = [(X, -.42)]
        pose['upperarm_R'] = pose['upperarm_L'] = [(X, -.34)]
        pose['forearm_R'] = pose['forearm_L'] = [(X, -.16)]
        for suffix in 'LR':
            pose[f'thigh_{suffix}'] = [(X, -.5)]
            pose[f'shin_{suffix}'] = [(X, .62)]
            pose[f'foot_{suffix}'] = [(X, -.14)]
        return pose, Vector((0, 0, -.11 - .008 * wave))

    clip('exhausted', 1.6, exhausted, step=2, held=True)

    def crouched(t, stride=0.0):
        pose = stand(t, .6)
        pose['spine'] = [(X, .42)]
        pose['chest'] = [(X, .16)]
        pose['head'] = [(X, -.42)]
        for suffix, phase in (('L', 0.0), ('R', .5)):
            swing_ = stride * math.cos((t + phase) * math.tau)
            pose[f'thigh_{suffix}'] = [(X, -.95 - swing_)]
            pose[f'shin_{suffix}'] = [(X, 1.28 + .34 * stride * max(0.0, math.sin((t + phase) * math.tau)))]
            pose[f'foot_{suffix}'] = [(X, -.33 + swing_ * .7)]
        pose['upperarm_R'] = [(X, -.26), (Y, -.08)]
        pose['forearm_R'] = [(X, -.72)]
        pose['upperarm_L'] = [(X, -.16 + stride * .3 * math.cos(t * math.tau)), (Y, .08)]
        pose['forearm_L'] = [(X, -.62)]
        return pose, Vector((0, 0, -.27 - .012 * abs(math.sin(t * math.tau))))

    clip('crouch_idle', 3.0, lambda t, s: crouched(t), step=4, held=True)
    clip('crouch_walk', 1.3, lambda t, s: crouched(t, .34), held=True)

    def dig(t, s):
        drive = key(t, [(0, 0), (.3, 1), (.42, 1), (.75, 0), (1, 0)])
        lift = key(t, [(.42, 0), (.72, 1), (.84, 1), (1, 0)])
        pose = stand(t, .4)
        pose['spine'] = [(X, .34 + .34 * drive - .10 * lift), (Z, -.16 * lift)]
        pose['chest'] = [(X, .16 + .10 * drive), (Z, -.28 * lift)]
        pose['head'] = [(X, -.1), (Z, .2 * lift)]
        pose['upperarm_R'] = [(X, -.34 + .34 * drive - .72 * lift), (Y, -.14)]
        pose['forearm_R'] = [(X, -.82 - .2 * lift)]
        pose['upperarm_L'] = [(X, -.72 + .3 * drive - .46 * lift), (Y, .16)]
        pose['forearm_L'] = [(X, -.9 + .3 * drive)]
        pose['thigh_L'] = [(X, -.52 * drive - .2)]
        pose['shin_L'] = [(X, .72 * drive + .24)]
        pose['foot_L'] = [(X, -.2 * drive)]
        pose['thigh_R'] = [(X, .26)]
        pose['shin_R'] = [(X, .22 + .2 * drive)]
        pose['foot_R'] = [(X, -.36)]
        return pose, Vector((0, 0, -.06 - .11 * drive))

    clip('dig', 1.8, dig, step=2)

    def carry_pose(t, s, stride=.30):
        pose, drop = walk_pose(t, stride, .86, .28, .05, .022, .3, .6)
        pose['chest'] += [(X, .08)]
        pose['upperarm_R'] = [(X, -1.9), (Y, -.26)]
        pose['forearm_R'] = [(X, -1.9)]
        pose['upperarm_L'] = [(X, -.1), (Y, .1)]
        return pose, drop

    clip('carry_walk', 1.25, carry_pose, held=True)

    def carry_idle(t, s):
        pose, drop = idle_pose(t)
        pose['spine'] = [(X, .26)]
        pose['chest'] += [(X, .06)]
        pose['upperarm_R'] = [(X, -1.9), (Y, -.26)]
        pose['forearm_R'] = [(X, -1.9)]
        return pose, drop

    clip('carry_idle', 4.0, carry_idle, step=4, held=True)

    # An unhurried pace for people with nowhere to be: shorter steps than Anselm's walk, about 1.5 m a second.
    clip('stroll', 1.15, lambda t, s: walk_pose(t, .27, .72, .03, .22, .016, .22, .8))

    def seated(t, spread=0.0, forward=1.5):
        """Sitting on a bench or a box. The root stays on the floor, and the seat is .47 m up."""
        pose = stand(t, .8)
        pose['spine'] = [(X, .04)]
        for suffix, side in (('L', 1), ('R', -1)):
            pose[f'thigh_{suffix}'] = [(X, -forward), (Y, -side * spread)]
            pose[f'shin_{suffix}'] = [(X, forward - .08)]
            pose[f'foot_{suffix}'] = [(X, .02)]
        return pose

    def sit(t, s):
        pose = seated(t)
        pose['upperarm_L'] = [(X, -.28), (Y, .1)]
        pose['forearm_L'] = [(X, -.95)]
        pose['upperarm_R'] = [(X, -.26), (Y, -.1)]
        pose['forearm_R'] = [(X, -.9)]
        return pose, Vector((0, .06, -.47))

    clip('sit', 6.0, sit, step=4)

    def sit_write(t, s):
        """Bent over a desk, the right hand writing, the left holding the page."""
        pose = seated(t)
        scrawl = math.sin(t * math.tau * 6)
        pose['spine'] = [(X, .2)]
        pose['chest'] = [(X, .14)]
        pose['neck'] = [(X, .12)]
        pose['head'] = [(X, .32 + .02 * math.sin(t * math.tau * 2)), (Z, .05 * math.sin(t * math.tau))]
        pose['upperarm_R'] = [(X, -.62 - .04 * scrawl), (Y, -.18)]
        pose['forearm_R'] = [(X, -1.25), (Z, .25)]
        pose['hand_R'] = [(X, -.1 + .12 * scrawl), (Y, .1 * math.sin(t * math.tau * 3))]
        pose['upperarm_L'] = [(X, -.55), (Y, .2)]
        pose['forearm_L'] = [(X, -1.35), (Z, -.3)]
        return pose, Vector((0, .06, -.47))

    clip('sit_write', 6.0, sit_write, step=2)

    def sit_reins(t, s):
        """A driver on the box, reins in both hands, rocked by the road."""
        pose = seated(t, .08, 1.35)
        rock = math.sin(t * math.tau * 2)
        pose['spine'] = [(X, .1 + .02 * rock)]
        pose['upperarm_L'] = [(X, -.5 + .03 * rock), (Y, .12)]
        pose['upperarm_R'] = [(X, -.5 + .03 * rock), (Y, -.12)]
        pose['forearm_L'] = pose['forearm_R'] = [(X, -1.05)]
        pose['hand_L'] = pose['hand_R'] = [(X, .15)]
        return pose, Vector((0, .06, -.47 + .01 * abs(rock)))

    clip('sit_reins', 2.0, sit_reins, step=2)

    def ride(t, s):
        """Astride a walking horse: legs round its barrel, heels down, the body going with the motion."""
        pose = seated(t, .42, .85)
        rock = math.sin(t * math.tau * 2)
        for suffix in ('L', 'R'):
            pose[f'shin_{suffix}'] = [(X, .95)]
            pose[f'foot_{suffix}'] = [(X, -.2)]
        pose['spine'] = [(X, .06 + .03 * rock)]
        pose['upperarm_L'] = [(X, -.42), (Y, .1)]
        pose['upperarm_R'] = [(X, -.42), (Y, -.1)]
        pose['forearm_L'] = pose['forearm_R'] = [(X, -1.1)]
        return pose, Vector((0, .02, -.6 + .015 * abs(rock)))

    clip('ride', 2.0, ride, step=2)

    def lecture(t, s):
        """A demonstrator at the table: an open hand to the class, then down to the subject."""
        pose = stand(t, .6)
        w = math.sin(t * math.tau)
        point = key(t, [(0, 0), (.15, 1), (.45, 1), (.6, 0), (1, 0)])
        down = key(t, [(.55, 0), (.7, 1), (.9, 1), (1, 0)])
        pose['upperarm_R'] = [(X, -.2 - .75 * point - .45 * down), (Y, -.15 - .35 * point)]
        pose['forearm_R'] = [(X, -.5 - .3 * point - .6 * down)]
        pose['hand_R'] = [(X, -.2 + .3 * point), (Y, .3 * point)]
        pose['upperarm_L'] = [(X, -.1 - .3 * down), (Y, .1)]
        pose['forearm_L'] = [(X, -.6 - .5 * down)]
        pose['chest'] += [(X, .1 * down), (Z, .12 * point)]
        pose['head'] = [(X, .25 * down - .04 * point), (Z, .15 * point + .05 * w)]
        return pose

    clip('lecture', 8.0, lecture, step=3)

    if not shovel:
        return

    # These replace the plain swings above with ones solved from the shovel's position.
    def replace(name):
        for track in list(rig.animation_data.nla_tracks):
            if track.name == f'{prefix}_{name}':
                rig.animation_data.nla_tracks.remove(track)
        action = bpy.data.actions.get(f'{prefix}_{name}')
        if action:
            bpy.data.actions.remove(action)

    for name, (seconds, step, loop, frame) in armed.swing_clips(stand).items():
        replace(name)
        record(name, seconds, step, loop, lambda t, frame=frame: armed.solve_frame(rig, hands, *frame(t), apply_pose))
    for name, (seconds, step, loop, frame, grips, feet) in armed.carry_clips(stand, idle_pose, walk_pose).items():
        record(name, seconds, step, loop, lambda t, frame=frame, grips=grips, feet=feet: armed.solve_frame(rig, hands, *frame(t), apply_pose, feet=feet, hands=grips))


# Painting -------------------------------------------------------------------------------


def thin_plate_warp(destination, source, query):
    def kernel(r2):
        return np.where(r2 > 0, r2 * np.log(np.maximum(r2, 1e-12)) * 0.5, 0.0)

    n = len(destination)
    d2 = ((destination[:, None] - destination[None, :]) ** 2).sum(-1)
    p = np.hstack([np.ones((n, 1)), destination])
    a = np.zeros((n + 3, n + 3))
    a[:n, :n] = kernel(d2) + np.eye(n) * 1e-3
    a[:n, n:] = p
    a[n:, :n] = p.T
    y = np.zeros((n + 3, 2))
    y[:n] = source
    w = np.linalg.solve(a, y)
    q2 = ((query[:, None] - destination[None, :]) ** 2).sum(-1)
    return kernel(q2) @ w[:n] + np.hstack([np.ones((len(query), 1)), query]) @ w[n:]


def load_sheet(c):
    path = os.path.join(kit.ART, 'reference', 'Characters and Movement', c.sheet) if c.sheet else SHEET
    image = bpy.data.images.load(path)
    w, h = image.size
    pixels = np.empty(w * h * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    return pixels.reshape(h, w, 4)[::-1, :, :3].astype(np.float64)


def sample(image, xs, ys):
    h, w = image.shape[:2]
    xs, ys = np.clip(xs, 0, w - 1.001), np.clip(ys, 0, h - 1.001)
    x0, y0 = xs.astype(int), ys.astype(int)
    fx, fy = (xs - x0)[..., None], (ys - y0)[..., None]
    top = image[y0, x0] * (1 - fx) + image[y0, x0 + 1] * fx
    bottom = image[y0 + 1, x0] * (1 - fx) + image[y0 + 1, x0 + 1] * fx
    return top * (1 - fy) + bottom * fy


def blur(image, radius):
    result = image
    for axis in (0, 1):
        total = sum(np.roll(result, i, axis=axis) for i in range(-radius, radius + 1))
        result = total / (2 * radius + 1)
    return result


def cloth(shape, base, dark, weave, seed):
    h, w = shape
    out = np.broadcast_to(rgb(base), (h, w, 3)).copy()
    out = mix(out, rgb(dark), np.clip((.53 - fbm(h, w, 12, seed=seed, octaves=3)) * 3.5, 0, .55))
    # A fine diagonal twill reads as cloth, even at game distance.
    ys, xs = np.mgrid[0:h, 0:w]
    twill = np.sin((xs + ys) * math.tau / weave) * .5 + .5
    return mix(out, out * .78, twill * .55)


def settle_skin(colour):
    """The game brightens this texture so dark cloth reads, which would clip skin to salmon pink. Every skin area goes through this, so they match."""
    return mix(colour, colour.mean(axis=-1, keepdims=True), .18) * .76


def paint_face(atlas, c, sheet):
    h, w = atlas.shape(HEAD)
    us, vs = np.meshgrid((np.arange(w) + .5) / w, 1 - (np.arange(h) + .5) / h)
    query = np.column_stack([us.ravel(), vs.ravel()])
    mapped = thin_plate_warp(np.array([p[0] for p in c.face_map], float), np.array([p[1] for p in c.face_map], float), query).reshape(h, w, 2)
    face = sample(sheet, mapped[..., 0], mapped[..., 1])
    # The whole face decides the skin colour, so everything painted from it matches. A single cheek sample ran too red.
    skin_tone = np.median(face[(vs > .22) & (vs < .74) & (us < .42)], axis=0)

    if c.sheet:
        # New sheets have pale backdrops, which a flat portrait lets show past the jaw. Beards stay: they're darker than skin.
        pale = np.clip((face.mean(axis=2) / skin_tone.mean() - 1.12) * 8, 0, 1) * np.clip((us - .17) * 14, 0, 1)
        face = mix(face, np.broadcast_to(skin_tone * .86, face.shape), blur(pale[..., None], 3)[..., 0])

    if c.tame_highlight:
        level = skin_tone.mean()
        brightness = face.mean(axis=2, keepdims=True)
        tamed = face * ((level + (brightness - level) * .3) / brightness)
        region = np.clip((.56 - vs) * 18, 0, 1) * np.clip((vs - .34) * 18, 0, 1) * np.clip((us - .07) * 18, 0, 1) * np.clip((.46 - us) * 12, 0, 1)
        face = mix(face, np.where(brightness > level, tamed, face), region)

    # The portrait is small, so sharpen it and add skin grain to hold up on the head.
    face = np.clip(face + (face - blur(face, 5)) * (1.1 if c.tame_highlight else .55), 0, 1)
    grain = fbm(h, w, 150, seed=91, octaves=2) - .5
    face = np.clip(face * (1 + grain[..., None] * .22), 0, 1)

    behind = np.clip((us - .40) / .13, 0, 1)
    if c.style in ('helmet', 'flat_cap', 'bowler'):
        # The portrait's helmet brim falls across this band. The brim on the model hides what's left.
        band = np.clip((vs - .60) / .05, 0, 1)
        face = mix(face, np.broadcast_to(skin_tone * .7, face.shape), band)
    if c.style == 'balding':
        crown = np.clip((vs - .58) / .20, 0, 1)
        crown = crown * crown * (3 - 2 * crown)
        scalp = mix(np.broadcast_to(skin_tone, face.shape).copy(), skin_tone * .84, fbm(h, w, 8, seed=92) * .6)
        face = mix(face, scalp * (1 + grain[..., None] * .22), np.maximum(crown, behind))
    else:
        face = mix(face, np.broadcast_to(skin_tone * .8, face.shape), behind)
    atlas.put(HEAD, settle_skin(face))
    return settle_skin(skin_tone)


def paint(c, sheet):
    p = c.palette
    atlas = Atlas(512)
    skin_tone = paint_face(atlas, c, sheet)

    h, w = atlas.shape(HAIR)
    strands = np.tile(fbm(1, w, 64, seed=11, octaves=3), (h, 1))
    atlas.put(HAIR, mix(np.broadcast_to(rgb(p['hair_dark']), (h, w, 3)).copy(), rgb(p['hair_light']), np.clip((strands - .46) * 4, 0, .8)))

    # Coat: u = 0 at the front edge, 1 at the centre of the back, mirrored onto both sides.
    h, w = atlas.shape(COAT)
    zs = (.34 + (1 - (np.arange(h) + .5) / h) * 1.21)[:, None]
    us = ((np.arange(w) + .5) / w)[None, :]
    coat = cloth((h, w), p['coat'], p['coat_dark'], 6, 21)
    pleat = np.tile(fbm(1, w, 16, seed=26, octaves=2), (h, 1))
    drape = np.clip((1.10 - zs) * 2.2, 0, 1)
    coat = mix(coat, rgb('#14110f'), np.clip((.52 - pleat) * 4.5, 0, .55) * drape)
    coat = mix(coat, rgb(p['coat_worn']), np.clip((pleat - .56) * 4.5, 0, .28) * drape)
    coat = mix(coat, rgb(p['coat_worn']), np.clip((fbm(h, w, 180, seed=23, octaves=2) - .64) * 9, 0, .42))
    scuffs = np.clip((fbm(h, w, 9, seed=27, octaves=3) - .56) * 5, 0, 1)
    coat = mix(coat, rgb(p['coat_worn']), scuffs * .16)
    coat = mix(coat, rgb('#4f3522'), np.clip((fbm(h, w, 14, seed=24) - .58) * 4, 0, .45) * np.clip((.78 - zs) * 2.4, 0, 1))
    coat = mix(coat, rgb(p['coat_worn']), np.clip(1 - us * 30, 0, 1) * (.30 + .45 * fbm(h, w, 40, seed=25)))
    coat = mix(coat, rgb(p['coat_worn']), np.clip(1 - np.abs(zs - c.coat_hem) * 26, 0, 1) * .55)
    seam = rgb('#100d0b')
    stitch = rgb(p['coat_worn'])
    coat = mix(coat, seam, np.exp(-(((us - .995) / .006) ** 2)) * (zs >= .90) * .8)
    coat = mix(coat, seam, np.exp(-(((us - .985) / .010) ** 2)) * (zs < .90))
    coat = mix(coat, seam, np.exp(-(((us - .58) / .004) ** 2)) * .6)
    coat = mix(coat, seam, np.exp(-(((us - .31) / .003) ** 2)) * (zs > 1.1) * .5)
    coat = mix(coat, seam, np.exp(-(((zs - 1.09) / .0045) ** 2)) * .75)
    coat = mix(coat, stitch, np.exp(-(((zs - 1.098) / .002) ** 2)) * .4)

    def button(u, z, radius=.0095):
        nonlocal coat
        d = np.sqrt(((us - u) * 1.15) ** 2 + ((zs - z) / 1.21) ** 2)
        coat = mix(coat, rgb('#120e0b'), np.clip((radius * 1.4 - d) * 900, 0, 1))
        coat = mix(coat, rgb(p['button']), np.clip((radius - d) * 900, 0, 1))

    for z in (.74, .84, .94, 1.04, 1.14):
        button(.022, z)
    button(.915, 1.10, .0075)
    atlas.put(COAT, coat)

    # Waistcoat, shirt and trouser top on the torso, with u packed toward the front.
    h, w = atlas.shape(TORSO)
    zs = (.90 + (1 - (np.arange(h) + .5) / h) * .64)[:, None]
    us = ((np.arange(w) + .5) / w)[None, :]
    across = us ** (1 / 1.7)
    vest = cloth((h, w), p['vest'], p['vest_dark'], 5, 31)
    grid = (np.sin(us ** .59 * 150) > .86) | (np.sin(zs * 190) > .9)
    vest = mix(vest, rgb(p['vest_line']), grid.astype(float) * .4)
    shirt = mix(np.broadcast_to(rgb('#bdb3a1'), (h, w, 3)).copy(), rgb('#8f8676'), fbm(h, w, 12, seed=32) * .7)
    vee = np.clip((np.clip((zs - 1.38) * .42, 0, 1) - across) * 90, 0, 1)
    torso = mix(vest, shirt, vee)
    torso = mix(torso, rgb('#17100a'), np.exp(-((np.abs(across - np.clip((zs - 1.38) * .42, 0, 1)) / .006) ** 2)) * (zs > 1.38) * .7)
    trouser = cloth((h, w), p['trousers'], p['trousers_dark'], 5, 33)
    below = (zs < (.955 + across * .18)).astype(float)
    torso = mix(torso, trouser, below)
    torso = mix(torso, rgb('#17100a'), np.exp(-((np.abs(zs - (.955 + across * .18)) / .004) ** 2)) * .8)
    for z in (1.03, 1.09, 1.15, 1.21, 1.27, 1.33):
        d = np.sqrt(((us ** .59) * .9) ** 2 + ((zs - z) * .55) ** 2)
        torso = mix(torso, rgb('#17100a'), np.clip((.0095 - d) * 900, 0, 1))
        torso = mix(torso, rgb(p['button']), np.clip((.0068 - d) * 900, 0, 1))
    pocket = (np.abs(zs - 1.06) < .004) & (across > .18) & (across < .36)
    torso = mix(torso, rgb('#17100a'), pocket.astype(float) * .8)
    if p.get('chain'):
        droop = 1.135 - .035 * np.sin(np.clip(across / .34, 0, 1) * math.pi)
        links = (np.sin(across * 260) > -.2).astype(float)
        torso = mix(torso, rgb(p['chain']), np.clip(1.6 - np.abs(zs - droop) * 150, 0, 1) * (across < .36) * links)
    atlas.put(TORSO, torso)

    h, w = atlas.shape(SLEEVE)
    vs = ((np.arange(h) + .5) / h)[:, None]
    us = ((np.arange(w) + .5) / w)[None, :]
    sleeve = cloth((h, w), p['coat'], p['coat_dark'], 6, 41)
    sleeve = mix(sleeve, rgb(p['coat_worn']), np.clip((fbm(h, w, 100, seed=42, octaves=2) - .69) * 9, 0, .28))
    wrinkle = np.exp(-(((vs - .55) / .08) ** 2)) * (np.sin(vs * 95 + us * 5) * .5 + .5)
    sleeve = mix(sleeve, rgb('#14110f'), wrinkle * .45)
    cuff = ((vs < .23) & (vs > .10)).astype(float)
    sleeve = mix(sleeve, rgb(p['coat_dark']), cuff * .5)
    sleeve = mix(sleeve, rgb(p['coat_worn']), np.exp(-(((vs - .23) / .01) ** 2)) * .7)
    for v in (.13, .165, .20):
        d = np.sqrt((((us - .75) * .9) ** 2) + (((vs - v) * .5) ** 2))
        sleeve = mix(sleeve, rgb(p['button']), np.clip((.016 - d) * 500, 0, 1))
    atlas.put(SLEEVE, sleeve)

    h, w = atlas.shape(LEGS)
    us = ((np.arange(w) + .5) / w)[None, :]
    legs = cloth((h, w), p['trousers'], p['trousers_dark'], 5, 51)
    legs = mix(legs, legs * 1.3, np.exp(-(((np.minimum(us, 1 - us)) / .03) ** 2)) * .6)
    if p.get('pinstripe'):
        legs = mix(legs, rgb(p['pinstripe']), (np.sin(us * 140) > .94).astype(float) * .4)
    atlas.put(LEGS, legs)

    h, w = atlas.shape(BOOT)
    vs = ((np.arange(h) + .5) / h)[:, None]
    us = ((np.arange(w) + .5) / w)[None, :]
    leather = mix(np.broadcast_to(rgb(p['boot']), (h, w, 3)).copy(), rgb('#1a0f09'), np.clip((.54 - fbm(h, w, 12, seed=61)) * 4, 0, .7))
    leather = mix(leather, rgb(p['boot_light']), np.clip((fbm(h, w, 8, seed=62) - .6) * 5, 0, .45) * (.4 + .6 * vs))
    # Lace eyelets down the top of the boot and a welt seam.
    laces = (np.abs(us - .25) < .05) * (np.sin(vs * 80) > .1) * (vs > .3)
    leather = mix(leather, rgb('#0e0806'), laces.astype(float) * .85)
    leather = mix(leather, rgb('#0e0806'), np.exp(-(((us - .75) / .01) ** 2)) * .4)
    atlas.put(BOOT, leather)

    h, w = atlas.shape(LAPEL)
    lapel = cloth((h, w), p['lapel'], '#191614', 5, 71)
    across_l = ((np.arange(w) + .5) / w)[None, :]
    lapel = mix(lapel, rgb(p['coat_worn']), np.exp(-(((across_l - .74) / .05) ** 2)) * .75)
    atlas.put(LAPEL, lapel)

    h, w = atlas.shape(SKIN)
    atlas.put(SKIN, mix(np.broadcast_to(skin_tone, (h, w, 3)).copy(), skin_tone * .7, fbm(h, w, 14, seed=81) * .5))

    hand_tone = np.clip(skin_tone * np.array([1.05, 1.0, .98]), 0, 1)
    crease = hand_tone * .6
    h, w = atlas.shape(FINGER)
    us = ((np.arange(w) + .5) / w)[None, :]
    vs = (1 - (np.arange(h) + .5) / h)[:, None]
    backness = np.cos(us * math.tau) * .5 + .5
    fingers = mix(np.broadcast_to(hand_tone, (h, w, 3)).copy(), hand_tone * .68, fbm(h, w, 12, seed=84) * .55)
    fingers = fingers * (.80 + .20 * backness)[..., None]
    fingers = mix(fingers, hand_tone * np.array([1.0, .84, .8]), np.clip((vs - .72) * 3, 0, .6))
    for joint in (.47, .76):
        fingers = mix(fingers, crease, np.exp(-(((vs - joint) / .014) ** 2)) * backness * .45)
        fingers = mix(fingers, fingers * 1.25, np.exp(-(((vs - joint - .05) / .03) ** 2)) * backness * .5)
    nail = np.clip((np.abs(us - .5) - .35) * 22, 0, 1) * np.clip((vs - .87) * 26, 0, 1)
    fingers = mix(fingers, hand_tone * np.array([1.06, 1.0, 1.0]), nail * .7)
    atlas.put(FINGER, fingers)

    h, w = atlas.shape(PALM)
    us = ((np.arange(w) + .5) / w)[None, :]
    vs = (1 - (np.arange(h) + .5) / h)[:, None]
    backness = np.cos(us * math.tau) * .5 + .5
    palm = mix(np.broadcast_to(hand_tone, (h, w, 3)).copy(), hand_tone * .7, fbm(h, w, 10, seed=85) * .5)
    palm = palm * (.82 + .18 * backness)[..., None]
    tendons = np.sin(np.minimum(us, 1 - us) * 56) * .5 + .5
    palm = mix(palm, palm * 1.16, tendons * backness * np.clip((vs - .25) * 2, 0, 1) * .5)
    knuckles = np.exp(-(((vs - .90) / .05) ** 2))
    palm = mix(palm, palm * 1.28, knuckles * tendons * backness)
    palm = mix(palm, crease, knuckles * (1 - tendons) * backness * .35)
    palm = mix(palm, crease * .8, np.clip((.16 - vs) * 7, 0, .75))
    atlas.put(PALM, palm)

    h, w = atlas.shape(LINING)
    atlas.put(LINING, np.broadcast_to(rgb('#1c1613'), (h, w, 3)).copy())
    h, w = atlas.shape(SHIRT)
    atlas.put(SHIRT, mix(np.broadcast_to(rgb('#c9bfad'), (h, w, 3)).copy(), rgb('#94897a'), fbm(h, w, 10, seed=82) * .6))
    h, w = atlas.shape(TIE)
    atlas.put(TIE, mix(np.broadcast_to(rgb(p['tie']), (h, w, 3)).copy(), rgb(p['tie_light']), fbm(h, w, 10, seed=83) * .7))
    return atlas


def attach_shovel(rig):
    """The shovel is part of the character, skinned whole to the `weapon` bone, so the game shows exactly what's posed here."""
    import build_shovel
    material = kit.textured_material('mat_shovel', build_shovel.paint().image('prop_shovel'), roughness=0.55)
    obj = build_shovel.build().object('chr_anselm_shovel', material, sharp_degrees=55)
    for vertex in obj.data.vertices:
        vertex.co += WEAPON_REST
    group = obj.vertex_groups.new(name='weapon')
    group.add(range(len(obj.data.vertices)), 1.0, 'REPLACE')
    obj.modifiers.new('rig', 'ARMATURE').object = rig
    obj.parent = rig
    return obj


def attach_cloak(rig, c):
    """The hooded cloak, worn over the coat: heavy cloth in deep folds, a cowl round the neck and a ragged hem."""
    verts, faces, uvs, weights = [], [], [], []
    rng = random.Random(1898)
    columns = 25

    def sheet(rows, uv_top, uv_bottom, weigh):
        """A grid of points, open at the front. Each row runs around the body."""
        base = len(verts)
        for r, row in enumerate(rows):
            for i, point in enumerate(row):
                verts.append(point)
                uvs.append((i / (columns - 1), uv_top + (uv_bottom - uv_top) * r / (len(rows) - 1)))
                weights.append(weigh(point))
        for r in range(len(rows) - 1):
            for i in range(columns - 1):
                a = base + r * columns + i
                faces.append((a, a + 1, a + columns + 1, a + columns))

    def ring(z, width, depth, front, y=0.0, folds=0.0, count=7, hem=None, grow=1.0):
        """`front` is the half-angle of the opening. Angles run from the front of the body, round the back."""
        points = []
        for i in range(columns):
            angle = math.radians(front + (360 - 2 * front) * i / (columns - 1))
            fold = 1 + folds * math.sin(angle * count + z * 1.4) + folds * .5 * math.sin(angle * count * 2.3 + 1)
            drop = hem[i] if hem else 0.0
            points.append(Vector((math.sin(angle) * width * fold * grow, y - math.cos(angle) * depth * fold * grow, z - drop)))
        return points

    def hood_weight(point):
        k = smooth_step((point.z - c.chin_z + .01) / .07)
        tip = smooth_step((point.z - c.chin_z - c.head_h - .02) / .03) * smooth_step((point.y + .02) / .05)
        return {'head': k * (1 - tip), 'sp_hood': k * tip, 'neck': (1 - k) * .6, 'chest': (1 - k) * .4}

    def cape_weight(point):
        side = 'L' if point.x > 0 else 'R'
        loose = smooth_step((1.40 - point.z) / .16)
        arm = smooth_step((abs(point.x) - .10) / .16)
        return {'chest': 1 - loose * (.3 + .6 * arm), f'sp_cape_{side}': loose * (.3 + .6 * arm)}

    def back_weight(point):
        result = {'chest': 1 - smooth_step((1.34 - point.z) / .14)}
        loose = 1 - result['chest']
        position = max(0.0, min(2.999, (CLOAK_HEIGHTS[0] - point.z) / (CLOAK_HEIGHTS[0] - CLOAK_HEIGHTS[3]) * 3))
        row, part = int(position), position - int(position)
        spread = {name: 1 / ((point.x - x) ** 2 + .006) ** 2 for name, x in CLOAK_COLUMNS.items()}
        pair = sorted(spread.items(), key=lambda kv: -kv[1])[:2]
        total = sum(w for _, w in pair)
        for name, w in pair:
            result[f'sp_cloak_{name}_{row + 1}'] = loose * (1 - part * .5) * w / total
            if row < 2:
                result[f'sp_cloak_{name}_{row + 2}'] = loose * part * .5 * w / total
        return result

    chin = c.chin_z
    # Fitted to the head and hair: the cloth rests on the crown and falls close past the ears, with the cowl loose at the neck.
    top = chin + c.head_h
    hood = [(chin - .06, .150, .138, 14, .002), (chin + .01, .116, .120, 26, .012), (chin + .08, .120, .134, 31, .014), (chin + .15, .121, .142, 35, .010), (top - .040, .114, .140, 42, .006), (top - .006, .092, .120, 56, .006), (top + .020, .058, .082, 84, .014), (top + .030, .018, .028, 125, .026)]
    sheet([ring(z, w, d, f, y, folds=.016 if r < 2 else 0, count=5) for r, (z, w, d, f, y) in enumerate(hood)], .56, .92, hood_weight)
    sheet([ring(z, w, d, f, y, grow=.955) for z, w, d, f, y in hood], .975, .985, hood_weight)
    ragged = [rng.uniform(.0, .075) for _ in range(columns)]
    # Fitted, after anselm_night_hooded_cloak_sheet.jpg: it falls close from the shoulders like clothing, not out like a tent
    # (the owner's note on v0.4.0). Wide enough at arm height for the arms, shallow front to back, shallow folds.
    sheet([ring(1.525, .160, .130, 20, folds=.008), ring(1.46, .240, .160, 30, folds=.018, count=9), ring(1.39, .290, .180, 36, folds=.025, count=9), ring(1.29, .315, .192, 38, folds=.032, count=9), ring(1.19, .330, .200, 40, folds=.036, count=9, hem=ragged)], .30, .55, cape_weight)
    tatter = [rng.uniform(.0, .12) * (1.6 if rng.random() < .2 else 1) for _ in range(columns)]
    sheet([ring(z, w, d, f, y, folds=a, count=8, hem=tatter if r == 6 else None) for r, (z, w, d, f, y, a) in enumerate([(1.43, .27, .160, 64, .012, .006), (1.24, .325, .190, 60, .020, .02), (1.04, .335, .200, 58, .024, .026), (.84, .340, .208, 56, .026, .03), (.64, .345, .214, 54, .028, .034), (.46, .350, .222, 52, .030, .036), (.34, .352, .228, 51, .030, .038)])], 0, .28, back_weight)

    mesh = bpy.data.meshes.new('chr_anselm_cloak')
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    layer = mesh.uv_layers.new(name='UVMap')
    for loop in mesh.loops:
        layer.data[loop.index].uv = uvs[loop.vertex_index]
    mesh.polygons.foreach_set('use_smooth', [True] * len(faces))
    mesh.update()

    cloth_atlas = Atlas(256)
    size = cloth_atlas.shape((0, 0, 1, 1))[0]
    colour = np.broadcast_to(rgb('#2b2723'), (size, size, 3)).copy()
    colour = mix(colour, rgb('#191614'), np.clip((fbm(size, size, 9, seed=71) - .46) * 3, 0, .7))
    colour = mix(colour, rgb('#4d4235'), np.clip((fbm(size, size, 7, seed=72) - .58) * 4, 0, .5) * np.linspace(1, .2, size)[:, None])
    # Deep shadow down each fold, worn pale along the crests, and the hood's lining nearly black.
    folds = np.sin(np.linspace(0, 1, size)[None, :] * math.tau * 8 + fbm(size, size, 5, seed=73) * 3) * .5 + .5
    colour = colour * (.62 + .50 * folds)[..., None]
    grime = (np.linspace(0, 1, size)[:, None] ** 3) * np.clip((fbm(size, size, 12, seed=74) - .4) * 3, 0, 1)
    colour = mix(colour, rgb('#3a2f22'), grime * .7)
    colour[:round(size * .05)] = rgb('#070605')
    cloth_atlas.put((0, 0, 1, 1), colour)
    material = kit.textured_material('mat_cloak', cloth_atlas.image('chr_anselm_cloak'), roughness=.9)
    material.use_backface_culling = False
    mesh.materials.append(material)

    obj = bpy.data.objects.new('chr_anselm_cloak', mesh)
    bpy.context.scene.collection.objects.link(obj)
    groups = {}
    for i, weight in enumerate(weights):
        total = sum(weight.values())
        for name, w in weight.items():
            if w / total > .01:
                groups.setdefault(name, obj.vertex_groups.new(name=name)).add([i], w / total, 'REPLACE')
    obj.modifiers.new('rig', 'ARMATURE').object = rig
    obj.parent = rig
    print('TRIS chr_anselm_cloak', len(faces) * 2)
    return obj


def build_character(c):
    kit.reset_scene()
    sheet = load_sheet(c)
    model = Model(c)
    builder = model.build()

    material = kit.textured_material(f'mat_{c.name}', paint(c, sheet).image(f'chr_{c.name}'), roughness=0.85)
    obj = builder.object(f'chr_{c.name}', material, sharp_degrees=62)
    print(f'TRIS chr_{c.name}', kit.tri_count(obj))
    kit.vertex_shade(obj)
    rig = model.rig(obj)
    if c.crowd_tris:
        before = kit.tri_count(obj)
        cut = obj.modifiers.new('crowd', 'DECIMATE')
        cut.ratio = c.crowd_tris / before
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_move_to_index(modifier='crowd', index=0)
        bpy.ops.object.modifier_apply(modifier='crowd')
        print(f'TRIS chr_{c.name} cut to', kit.tri_count(obj))
    held = [attach_shovel(rig), attach_cloak(rig, c)] if c.holds_shovel else []
    add_actions(rig, c.name, c, c.holds_shovel)
    rig.scale = (c.scale,) * 3
    kit.export(obj, f'chr_{c.name}', extra=[rig, *held], animated=True)
    kit.save_blend(f'chr_{c.name}')

    kit.show_vertex_shading(material)
    for track in rig.animation_data.nla_tracks:
        track.mute = True
    for bone in rig.pose.bones:
        bone.rotation_quaternion = Quaternion()
        bone.location = Vector()
    bpy.context.scene.frame_set(1)
    kit.review(f'chr_{c.name}', .91 * c.scale, .97, {'front': 0, 'three_quarter': 35, 'side': 90, 'back': 180})
    kit.review(f'chr_{c.name}_head', 1.67 * c.scale, .2, {'near': 40 if c.style == 'tousled' else -40, 'front': 0, 'three_quarter': -35 if c.style == 'tousled' else 35, 'back': 180}, size=(600, 600))
    track = rig.animation_data.nla_tracks[f'{c.name}_walk']
    track.mute = False
    bpy.context.scene.frame_set(7)
    kit.review(f'chr_{c.name}_pose', .91 * c.scale, .97, {'walk': 40, 'walk_side': 90})
    # The seated and street clips, side on, when asked for.
    if os.environ.get('UNDERTAKEN_CLIP_REVIEW'):
        for name in ('stroll', 'sit', 'sit_write', 'sit_reins', 'ride', 'lecture'):
            for item in rig.animation_data.nla_tracks:
                item.mute = item.name != f'{c.name}_{name}'
            bpy.context.scene.frame_set(9)
            kit.review(f'chr_{c.name}_{name}', .75 * c.scale, 1.0, {'side': 90, 'front': 0})
