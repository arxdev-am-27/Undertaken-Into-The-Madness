"""Merchants Row, from the owner's merchants_row_street.jpg: painted fascias, delivery wagons, washing lines, and masts at the far end of the fog."""
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_old_quarter as Q
import district as D
import kit
from build_old_quarter import FACE, KERB, barrel, crate, lamp, lights, street, terrace
from district import empty
import env as E
from env import Env

MATERIALS = ['mat_brick', 'mat_clapboard', 'mat_slate', 'mat_cobble', 'mat_flagstone', 'mat_stone', 'mat_wood', 'mat_iron', 'mat_glass', 'mat_glow', 'mat_sign_macintyre', 'mat_sign_vance', 'mat_sign_hobb', 'mat_sign_pruitt', 'mat_sign_marsh']


def wagon(e, x, y):
    """Where a delivery van stands at the kerb. The van and its horse are a prop the game places, so the horse can move."""
    e.collider((x - .8, y - 1.05, 0), (x + .8, y + 1.0, 2.3))
    e.collider((x - .35, y + 1.0, 0), (x + .35, y + 4.6, 2.2))


def handcart(e, x, y):
    e.tint = (.5, .42, .34)
    e.box('mat_wood', (x - .55, y - .9, .7), (x + .55, y + .9, .92), .6, 'xXyYZ', collide=True)
    for side in (-1, 1):
        e.cylinder('mat_iron', (x + side * .6 - .03, y, .46), (x + side * .6 + .03, y, .46), .46, .46, 12, True, .4)
    e.tint = (.95, .55, .25)
    for i in range(9):
        e.cylinder('mat_stone', (x - .35 + (i % 3) * .35, y - .55 + (i // 3) * .55, .92), (x - .35 + (i % 3) * .35, y - .55 + (i // 3) * .55, 1.06), .1, .1, 6, True, .3)
    e.tint = (1, 1, 1)


def washing(e, y, x0, x1, z):
    """A line across the street, with a day's shirts on it."""
    e.tint = (.5, .5, .5)
    e.cylinder('mat_iron', (x0, y, z), (x1, y, z), .008, .008, 3, False)
    for i in range(7):
        x = x0 + (x1 - x0) * (i + 1) / 8
        wide = .22 + (i % 3) * .05
        e.quad('mat_clapboard', (x - wide, y, z - .8), (x + wide, y, z - .8), (x + wide, y, z), (x - wide, y, z), [(0, 0), (.3, 0), (.3, .6), (0, .6)], (0, 1, 0))
        e.quad('mat_clapboard', (x + wide, y, z - .8), (x - wide, y, z - .8), (x - wide, y, z), (x + wide, y, z), [(0, 0), (.3, 0), (.3, .6), (0, .6)], (0, -1, 0))
    e.tint = (1, 1, 1)


def build():
    e = Env(MATERIALS)
    street(e)
    warm, cool, grey = (.96, .90, .86), (.82, .86, .88), (.72, .74, .76)
    terrace(e, 1, -38, -24, 3, 'mat_brick', 1.2, warm, shop=True, door_bay=1, sign=('mat_sign_macintyre', 1.0, 12.8))
    terrace(e, 1, -24, -8, 3, 'mat_clapboard', 1.2, cool, shop=True, door_bay=2, sign=('mat_sign_vance', 1.4, 14.4))
    terrace(e, 1, -8, 8, 3, 'mat_brick', 1.2, (.86, .82, .80), shop=True, door_bay=2, sign=('mat_sign_hobb', 2.0, 13.8))
    terrace(e, 1, 8, 24, 3, 'mat_clapboard', 1.2, grey, lean=.12)
    terrace(e, 1, 24, 38, 3, 'mat_brick', 1.2, warm, gables=1)
    terrace(e, -1, -38, -22, 3, 'mat_clapboard', 1.2, (.86, .90, .84), gables=2, lean=.16)
    terrace(e, -1, -22, -6, 3, 'mat_brick', 1.2, warm, shop=True, door_bay=2, sign=('mat_sign_pruitt', 1.4, 14.4))
    terrace(e, -1, -6, 10, 3, 'mat_brick', 1.2, (.82, .76, .72), shop=True, door_bay=2, sign=('mat_sign_marsh', 2.0, 13.8))
    terrace(e, -1, 10, 26, 3, 'mat_clapboard', 1.2, cool, lean=.2)
    terrace(e, -1, 26, 38, 3, 'mat_brick', 1.2, grey)
    Q.warehouse_end(e)
    # The north end stays open: the street runs down to the water, masts in the fog.
    e.tint = (.5, .5, .52)
    e.box('mat_stone', (-FACE, 40, 0), (FACE, 40.4, 1.1), 1.2, 'xXyYZ', collide=True)
    for x, tall in ((-4, 24), (3, 26), (9, 21), (-11, 20)):
        e.cylinder('mat_wood', (x, 62, 0), (x, 62, tall), .22, .08, 6, False, 3)
        e.cylinder('mat_wood', (x - 4, 62, tall * .72), (x + 4, 62, tall * .72), .07, .05, 4, False, 3)
    e.tint = (1, 1, 1)
    for side in (-1, 1):
        for y in (-30, -12, 6, 24):
            lamp(e, side * (Q.ROAD + .42), y + (2 if side > 0 else -3))
    wagon(e, 2.6, -6)
    wagon(e, -2.4, 18)
    handcart(e, -2.8, -17)
    for y in (-26.5, -27.2, -28):
        crate(e, 4.9, y)
    crate(e, 4.9, -27.2, .55, KERB + .7, False)
    for x, y in ((-5, 11), (-5, 11.8), (4.9, 22), (4.9, 22.8)):
        barrel(e, x, y)
    washing(e, -14, -FACE, FACE, 7.6)
    washing(e, 12, -FACE, FACE, 7.1)
    return e


def main():
    kit.reset_scene()
    e = build()
    extras = [
        empty('SPAWN_player', (0, -34, 0)), empty('INT_exit', (0, -37, 0)),
        empty('SPAWN_van_0', (2.6, -3, 0)), empty('SPAWN_van_1', (-2.4, 21, 0)),
        empty('INT_tailor', (FACE - .3, -14.8, KERB)), empty('INT_gunsmith', (FACE - .3, 0, KERB)),
        empty('INT_medical', (-FACE + .3, -14, KERB)), empty('INT_auction', (-FACE + .3, 2, KERB)),
    ]
    D.finish(e, 'env_merchants_row', MATERIALS, lights, extras, size=1536)


if __name__ == '__main__':
    main()
