"""The Docks, from the owner's docks_waterfront.jpg: warehouses along the quay, cranes, a timber pier, and the steamship Margarita at her berth."""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_old_quarter as Q
import district as D
import kit
from build_old_quarter import barrel, crate, lamp, lights, terrace
from district import empty
from env import Env

MATERIALS = ['mat_brick', 'mat_clapboard', 'mat_slate', 'mat_cobble', 'mat_flagstone', 'mat_stone', 'mat_wood', 'mat_iron', 'mat_glass', 'mat_glow', 'mat_boards', 'mat_sign_margarita']
BACK = 9        # Warehouse fronts, west of the quay.
EDGE = 11       # The quay's edge, east of it.
Y0, Y1 = -44, 44
HULL_X = 24     # The ship's centreline.


def ground(e):
    tile = 2.0
    e.quad('mat_cobble', (-BACK, Y0, 0), (EDGE, Y0, 0), (EDGE, Y1, 0), (-BACK, Y1, 0), [(-BACK / tile, Y0 / tile), (EDGE / tile, Y0 / tile), (EDGE / tile, Y1 / tile), (-BACK / tile, Y1 / tile)], (0, 0, 1))
    e.collider((-40, Y0 - 4, -1), (EDGE, Y1 + 4, 0))
    e.tint = (.8, .8, .8)
    e.box('mat_stone', (EDGE - .3, Y0, -2.2), (EDGE, Y1, .1), 1.4, 'XZ')
    e.tint = (.32, .4, .44)
    e.quad('mat_slate', (EDGE, Y0 - 30, -1.9), (160, Y0 - 30, -1.9), (160, Y1 + 30, -1.9), (EDGE, Y1 + 30, -1.9), [(0, 0), (60, 0), (60, 60), (0, 60)], (0, 0, 1))
    e.tint = (1, 1, 1)
    # Nothing past the edge but water, except along the pier.
    e.collider((EDGE, Y0 - 4, 0), (EDGE + .5, -8.5, 3))
    e.collider((EDGE, 3.5, 0), (EDGE + .5, Y1 + 4, 3))
    e.collider((-BACK - 10, Y1, 0), (EDGE, Y1 + 4, 6))
    # Tram-gauge rails along the quay for the cargo trucks.
    e.tint = (.5, .5, .5)
    # South, the quay road carries on past the last warehouse into the fog: Wharf Lane, up to the Old Quarter.
    e.quad('mat_cobble', (-BACK, -76, 0), (EDGE, -76, 0), (EDGE, Y0, 0), (-BACK, Y0, 0), [(-BACK / tile, -76 / tile), (EDGE / tile, -76 / tile), (EDGE / tile, Y0 / tile), (-BACK / tile, Y0 / tile)], (0, 0, 1))
    e.collider((-40, -80, -1), (EDGE, Y0, 0))
    e.collider((EDGE, -80, 0), (EDGE + .5, Y0 - 4, 3))
    for x in (4.6, 6.0):
        e.quad('mat_stone', (x - .03, Y0, .006), (x + .03, Y0, .006), (x + .03, Y1, .006), (x - .03, Y1, .006), [(0, 0), (.1, 0), (.1, 8), (0, 8)], (0, 0, 1))
    e.tint = (1, 1, 1)


def pier(e):
    """Timber decking on piles, running out alongside the ship."""
    y0, y1 = -8.5, 3.5
    x1 = EDGE + 8
    e.tint = (.6, .54, .5)
    e.quad('mat_boards', (EDGE, y0, .02), (x1, y0, .02), (x1, y1, .02), (EDGE, y1, .02), [(0, 0), (6, 0), (6, 8), (0, 8)], (0, 0, 1))
    e.box('mat_wood', (EDGE, y0, -.3), (x1, y1, 0), 1.2, 'xXyYz')
    for x in range(EDGE + 2, x1 + 1, 3):
        for y in (y0 + .2, y1 - .2):
            e.cylinder('mat_wood', (x, y, -2), (x, y, .75), .2, .17, 8, True, .9)
    e.tint = (1, 1, 1)
    e.collider((EDGE, y0 - .3, -1), (x1 + .2, y0, 3))
    e.collider((EDGE, y1, -1), (x1 + .2, y1 + .3, 3))
    e.collider((x1, y0, -1), (x1 + .3, y1, 3))
    e.collider((EDGE, y0, -1), (x1, y1, 0))


def ship(e):
    """The Margarita: black hull, white upperworks, one tall funnel. Far enough off to live in the fog."""
    half, y0, y1 = 6.5, -34, 28
    stations = [(y0, .42), (y0 + 4, .86), (y0 + 14, 1), (y1 - 18, 1), (y1 - 8, .78), (y1 - 2, .4), (y1, .06)]
    deck = 6.0
    e.tint = (.14, .14, .15)
    for (ya, wa), (yb, wb) in zip(stations, stations[1:]):
        for side in (-1, 1):
            a, b = (HULL_X + side * half * wa, ya), (HULL_X + side * half * wb, yb)
            e.quad('mat_slate', (*a, -2), (*b, -2), (*b, deck), (*a, deck), [(0, 0), (4, 0), (4, 2), (0, 2)], (side, 0, 0))
    e.tint = (.45, .45, .44)
    for (ya, wa), (yb, wb) in zip(stations, stations[1:]):
        ax, bx = half * wa, half * wb
        e.quad('mat_boards', (HULL_X - ax, ya, deck), (HULL_X + ax, ya, deck), (HULL_X + bx, yb, deck), (HULL_X - bx, yb, deck), [(0, 0), (3, 0), (3, 3), (0, 3)], (0, 0, 1))
    e.tint = (.82, .8, .74)
    e.box('mat_clapboard', (HULL_X - 4.5, -12, deck), (HULL_X + 4.5, 8, deck + 3), 1.4, 'xXyYZ')
    e.box('mat_clapboard', (HULL_X - 3.4, -6, deck + 3), (HULL_X + 3.4, 3, deck + 5.2), 1.4, 'xXyYZ')
    e.tint = (.1, .1, .1)
    e.cylinder('mat_iron', (HULL_X, -1, deck + 5), (HULL_X + .4, -1.6, deck + 15), 1.5, 1.35, 12, False, 2)
    e.tint = (.32, .24, .18)
    e.cylinder('mat_wood', (HULL_X, -20, deck), (HULL_X, -21, deck + 21), .28, .12, 8, False, 3)
    e.cylinder('mat_wood', (HULL_X, 17, deck), (HULL_X, 18, deck + 19), .28, .12, 8, False, 3)
    e.tint = (.14, .14, .15)
    # Her name at the bow, on the side facing the quay. A rope down to the bollards.
    e.tint = (1, 1, 1)
    bow_y, stern_y = 12.5, 21.5
    near = HULL_X - half * .95
    e.quad('mat_sign_margarita', (near - .04, stern_y, 4.2), (near - .04, bow_y, 4.2), (near - .04, bow_y, 5.5), (near - .04, stern_y, 5.5), [(0, 0), (1, 0), (1, 1), (0, 1)], (-1, 0, 0))
    e.tint = (.3, .28, .24)
    for y in (-24, 12):
        e.cylinder('mat_iron', (EDGE - .6, y, 0), (EDGE - .6, y, .7), .2, .16, 8, True, .4)
        e.cylinder('mat_wood', (EDGE - .6, y, .55), (near, y + 3, 5.5), .03, .03, 4, False, 1)
        e.collider((EDGE - .8, y - .2, 0), (EDGE - .4, y + .2, .7))
    e.tint = (1, 1, 1)


def crane(e, x, y):
    e.tint = (.5, .46, .42)
    e.cylinder('mat_wood', (x, y, 0), (x, y, 7.5), .3, .22, 8, False, 2)
    e.box('mat_wood', (x - .8, y - .8, 0), (x + .8, y + .8, .4), .9, 'xXyYZ')
    e.cylinder('mat_wood', (x, y, 1.2), (x + 6, y, 9), .13, .08, 6, False, 2)
    e.cylinder('mat_iron', (x + 6, y, 9), (x + 6, y, 4.2), .012, .012, 3, False)
    e.cylinder('mat_iron', (x, y, 7.4), (x + 6, y, 9), .012, .012, 3, False)
    e.box('mat_wood', (x + 5.5, y - .5, 3.4), (x + 6.5, y + .5, 4.2), .7, 'xXyYzZ')
    e.tint = (1, 1, 1)
    e.collider((x - .8, y - .8, 0), (x + .8, y + .8, 7))


def boathouse(e, y):
    """The Ferryman's place, shut up. Act II opens it."""
    x = EDGE - 1.5
    e.tint = (.6, .6, .62)
    e.box('mat_clapboard', (x - 5, y - 3, 0), (x, y + 3, 3.4), 1.2, 'xXyYZ', collide=True)
    Q.roof_along(e, x - 5, x, y - 3, y + 3, 3.4, 1)
    e.tint = (1, 1, 1)


def build():
    e = Env(MATERIALS)
    ground(e)
    pier(e)
    ship(e)
    warm, soot = (.74, .7, .68), (.56, .56, .58)
    for y0, y1, tint, floors in ((-76, -62, soot, 3), (-62, -44, warm, 4), (-44, -26, warm, 3), (-26, -8, soot, 4), (-8, 12, warm, 4), (12, 30, soot, 3), (30, 44, warm, 3)):
        terrace(e, -1, y0, y1, floors, 'mat_brick', 1.2, tint, door_bay=1, depth=14, face=BACK)
    # Moll's door: chalk on the planks of the third warehouse.
    e.tint = (.8, .8, .78)
    e.quad('mat_stone', (-BACK + .03, 1.2, 1.2), (-BACK + .03, 1.65, 1.2), (-BACK + .03, 1.65, 1.5), (-BACK + .03, 1.2, 1.5), [(0, 0), (.2, 0), (.2, .2), (0, .2)], (1, 0, 0))
    e.tint = (1, 1, 1)
    crane(e, 8.5, -20)
    crane(e, 8.5, 16)
    boathouse(e, 34)
    for x, y in ((-7.5, -13), (-7.5, -13.8), (-6.8, -13.4), (8, 24), (8.2, 24.8), (-7.6, 22)):
        barrel(e, x, y, 0)
    for x, y, s in ((-7.2, -30, .8), (-7.2, -31, .8), (-6.4, -30.5, .7), (7.4, -4, .9), (8.4, -4, .9), (7.9, -5.1, .8), (-7.1, 8, .8)):
        crate(e, x, y, s, 0)
    crate(e, 7.9, -4.4, .7, .9, False)
    for y in (-34, -14, 6, 26):
        lamp(e, -BACK + 1.1, y)   # Against the warehouses: the quay itself is a working road.
    Q.gaslight(Vector((7, 0, 3.5)), 60)
    return e


def main():
    kit.reset_scene()
    e = build()
    extras = [
        empty('SPAWN_player', (-2, -40, 0)),
        empty('SPAWN_from_blackwater_hill', (2, -54, 0)), empty('SPAWN_walk_blackwater_hill', (-7, -54, 0)),
        empty('INT_moll', (-BACK + .35, 1.4, 0)), empty('SPAWN_from_moll', (-BACK + 2, 1.4, 0)),
        empty('SPAWN_hearse', (3, -36, 0)), empty('INT_hearse', (3, -34, 0)),
        empty('SPAWN_rival', (2, 12, 0)), empty('SPAWN_bruiser', (-3, 18, 0)),
        empty('INT_berth', (EDGE - .8, -2.5, 0)),
    ]
    D.finish(e, 'env_docks', MATERIALS, lights, extras, sky=(.30, .34, .40), sky_strength=1.4)


if __name__ == '__main__':
    main()
