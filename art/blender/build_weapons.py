"""Hand weapons from the owner's equipment sheets. Each stands along +Z with the grip at the origin, so a bone can hold it. Exported as one file."""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env as E
import kit
from env import Env

MATERIALS = ['mat_wood', 'mat_iron']
WOOD = (.75, .58, .44)
DARK = (.42, .32, .26)
STEEL = (1.5, 1.5, 1.55)
HANDS = -.14       # How far the butt sits below the grip.


def haft(e, length, radius=.018, end=.016, sides=8):
    e.tint = WOOD
    e.cylinder('mat_wood', (0, 0, HANDS), (0, 0, length), radius, end, sides, True, .6)


def club():
    """A turned nightstick with a corded grip and wrist loop."""
    e = Env(MATERIALS)
    e.tint = DARK
    rows = [(HANDS, .017), (HANDS + .02, .021), (.1, .019), (.34, .024), (.5, .029), (.56, .024), (.58, .012)]
    for (za, ra), (zb, rb) in zip(rows, rows[1:]):
        e.cylinder('mat_wood', (0, 0, za), (0, 0, zb), ra, rb, 10, False, .5)
    e.tint = (.3, .28, .25)
    for i in range(6):
        z = HANDS + .03 + i * .035
        e.cylinder('mat_iron', (0, 0, z), (0, 0, z + .014), .0215, .0215, 8, False, .3)
    return e


def saw():
    """A surgeon's capital saw: an open D-handle in dark wood, a long straight blade, a stiffened back."""
    e = Env(MATERIALS)
    e.tint = DARK
    # The grip and the frame of the D.
    e.cylinder('mat_wood', (0, 0, -.1), (0, 0, .06), .017, .02, 8, True, .4)
    e.cylinder('mat_wood', (0, 0, .06), (0, .08, .1), .016, .016, 6, False, .3)
    e.cylinder('mat_wood', (0, 0, -.1), (0, .08, -.06), .016, .016, 6, False, .3)
    e.cylinder('mat_wood', (0, .08, -.07), (0, .085, .12), .018, .018, 6, False, .3)
    # Blade, thin but with two faces.
    e.tint = STEEL
    blade = [(.065, .13), (.105, .13), (.105, .62), (.075, .62)]
    a, b, c, d = [(-.0012, y, z) for y, z in blade]
    e.quad('mat_iron', a, b, c, d, [(0, 0), (.3, 0), (.3, 1), (0, 1)], (-1, 0, 0))
    a, b, c, d = [(.0012, y, z) for y, z in blade]
    e.quad('mat_iron', d, c, b, a, [(0, 0), (.3, 0), (.3, 1), (0, 1)], (1, 0, 0))
    # Teeth along the cutting edge.
    e.tint = (1.1, 1.1, 1.15)
    for i in range(22):
        z = .14 + i * .0215
        tip = (0, .058, z + .011)
        e.quad('mat_iron', (-.0012, .066, z), (-.0012, .066, z + .021), tip, tip, [(0, 0), (.1, 0), (.1, .1), (0, .1)], (-1, 0, 0))
        e.quad('mat_iron', (.0012, .066, z + .021), (.0012, .066, z), tip, tip, [(0, 0), (.1, 0), (.1, .1), (0, .1)], (1, 0, 0))
    e.tint = (.5, .46, .4)
    e.box('mat_iron', (-.005, .1, .12), (.005, .112, .63), .4, 'xXyYzZ')
    return e


def pick():
    """A grave pick: long ash haft, a curved iron head with a point and an adze."""
    e = Env(MATERIALS)
    haft(e, .78, .019, .022)
    e.tint = (.42, .4, .38)
    head = [(.34, .0, .004), (.2, .022, .012), (.08, .034, .02), (0, .038, .026), (-.08, .034, .02), (-.2, .022, .012), (-.34, 0, .004)]
    z = .74
    for (ya, ca, wa), (yb, cb, wb) in zip(head, head[1:]):
        e.cylinder('mat_iron', (0, ya, z - ca * 2.4 + .05), (0, yb, z - cb * 2.4 + .05), max(wa, .006), max(wb, .006), 6, False, .3)
    e.cylinder('mat_iron', (0, 0, .69), (0, 0, .79), .03, .03, 8, True, .3)
    return e


def hammer():
    """A heavy dock hammer: short thick haft, a square iron head."""
    e = Env(MATERIALS)
    haft(e, .5, .022, .02)
    e.tint = (.42, .4, .38)
    e.cylinder('mat_iron', (0, -.1, .47), (0, .1, .47), .05, .05, 8, True, .3)
    e.cylinder('mat_iron', (0, -.12, .47), (0, -.1, .47), .04, .05, 8, True, .3)
    e.cylinder('mat_iron', (0, .1, .47), (0, .12, .47), .05, .04, 8, True, .3)
    return e


def pepperbox():
    """Four barrels in a cluster on a bag-shaped grip."""
    e = Env(MATERIALS)
    e.tint = DARK
    e.cylinder('mat_wood', (0, 0, -.1), (0, .02, .03), .022, .017, 8, True, .3)
    e.tint = (.6, .58, .55)
    e.cylinder('mat_iron', (0, .02, .03), (0, .02, .07), .03, .03, 8, False, .3)
    for dx, dy in ((-.016, -.016), (.016, -.016), (-.016, .016), (.016, .016)):
        e.cylinder('mat_iron', (dx, .02 + dy, .05), (dx, .02 + dy, .21), .015, .015, 8, True, .3)
    return e


def main():
    kit.reset_scene()
    materials = [E.plain_material('mat_wood', E.save_rgb('env_wood', E.wood())), E.plain_material('mat_iron', E.save_rgb('env_iron', E.iron()))]
    parts = [maker().finish(f'weapon_{maker.__name__}', materials) for maker in (club, saw, pick, hammer, pepperbox)]
    print('TRIS prop_weapons', {o.name: kit.tri_count(o) for o in parts})
    kit.export(parts[0], 'prop_weapons', extra=parts[1:])


if __name__ == '__main__':
    main()
