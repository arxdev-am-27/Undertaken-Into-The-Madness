"""Shared bits for the prologue cast configs: a combed, pomaded 1890s hairstyle (hair swept back, optionally to one
side) and its card layers. The painted scalp makes the hairline; the cards root ~1 cm behind it."""
from mathutils import Vector

import haircards


def style(lengths, sideways=0.0, gravity=.3, hold=.5):
    class Combed(haircards.Style):
        spread, wave, flick = .08, .05, .0

        def comb(self, p):
            rel = p - self.centre
            side = max(-1.0, min(1.0, p.x / .05))
            back = min(1.0, max(0.0, rel.y / .06))
            return Vector((.3 * side + sideways * (1 - back), .9, -.2 - .45 * back))

        def blocked(self, p, jitter):
            return p.z < (self.nape_z if p.y > -.01 and abs(p.x) < .07 else self.side_z) + jitter

    Combed.lengths, Combed.gravity, Combed.hold = lengths, gravity, hold
    return Combed()


def layers(scale=1.0, flat=False, volume=1.0):
    if flat:   # short pomaded hair: thin cards lying close to the scalp
        return {
            'hair': [dict(count=int(170 * scale), segments=5, offset=.002, puff=.004, width=(.030, .022), length=.9),
                     dict(count=int(240 * scale), segments=5, offset=.005, puff=.008, width=(.022, .014), length=1.0)],
            'hair_lod': [dict(count=40, segments=3, offset=.002, puff=.004, width=(.05, .036), length=.9),
                         dict(count=60, segments=3, offset=.006, puff=.010, width=(.036, .02), length=1.0)],
        }
    return {
        'hair': [dict(count=int(120 * scale), segments=5, offset=.003, puff=.012 * volume, width=(.040, .028), length=.85),
                 dict(count=int(180 * scale), segments=6, offset=.007, puff=.020 * volume, width=(.028, .017), length=1.0)],
        'hair_lod': [dict(count=34, segments=3, offset=.003, puff=.012, width=(.062, .042), length=.85),
                     dict(count=60, segments=4, offset=.009, puff=.024, width=(.042, .02), length=1.0)],
    }


def hairline(raise_front=0.0):
    paint = [(-.20, 1.74 + raise_front), (-.15, 1.742 + raise_front), (-.12, 1.73 + raise_front),
             (-.07, 1.695 + raise_front * .6), (0.0, 1.672), (.04, 1.63), (.08, 1.59), (.20, 1.59)]
    return paint, [(y, z + .012) for y, z in paint]


def updo(bun, lengths, gravity=.0, hold=.9, pomp=0.0):
    """Hair drawn up and back from the face to a knot at `bun` (world x, y, z): every strand is combed toward the knot
    and stops at it. pomp lifts the front into a soft pompadour (the comb rises before it turns back)."""
    bun = Vector(bun)

    class Updo(haircards.Style):
        spread, wave, flick = .06, .04, .0

        def comb(self, p):
            rel = p - self.centre
            front = min(1.0, max(0.0, (-rel.y - .03) / .06))
            to = (bun + Vector((0, 0, .05 * front)) - p)     # the front is drawn back over the top, not down into it
            d = to.length
            to.normalize()
            return to + Vector((0, 0, pomp * front)) if d > 1e-6 else Vector((0, 1, 0))

        def blocked(self, p, jitter):
            return (p - bun).length < .028 or p.z < self.side_z + jitter

    Updo.lengths, Updo.gravity, Updo.hold = lengths, gravity, hold
    Updo.slack = .004             # drawn tight over the crown: no strand stands off it
    return Updo()


def knot_style(centre, length=.09):
    """Strands wound round the knot (axis front to back), for build_human_v2.py's BUN."""
    c = Vector(centre)

    class Knot(haircards.Style):
        spread, wave, flick = .05, .03, .0
        gravity, hold = 0.0, .9

        def comb(self, p):
            return Vector((0, 1, 0)).cross(p - c).normalized()

        def length(self, p):
            return length

        def blocked(self, p, jitter):
            return False

    Knot.centre = c
    return Knot()
