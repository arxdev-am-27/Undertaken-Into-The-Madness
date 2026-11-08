"""Grave shovel, the player's starting weapon. Blade down, origin at the lead hand's grip, concave face toward -Y."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Atlas, Builder, fbm, mix, rgb

GRIP_TOP = 0.34

STEEL = (0.0, 0.0, 0.5, 1.0)
SOCKET = (0.5, 0.5, 0.75, 1.0)
WOOD = (0.75, 0.0, 1.0, 1.0)
CAP = (0.5, 0.0, 0.75, 0.5)

BLADE_TOP = -0.62
TIP = -1.02
HALF_WIDTHS = [0.010, 0.062, 0.098, 0.118, 0.128, 0.131, 0.132, 0.131]
BLADE_ROWS = [0.0, 0.06, 0.14, 0.25, 0.42, 0.62, 0.84, 1.0]
COLUMNS = 6
THICKNESS = 0.005
DISH = 0.030
CANT = 0.045


def blade_ring(row):
    t = BLADE_ROWS[row]
    half = HALF_WIDTHS[row]
    z = TIP + (BLADE_TOP - TIP) * t
    lean = -CANT * (1 - t)
    front, back = [], []
    for c in range(COLUMNS + 1):
        s = -1 + 2 * c / COLUMNS
        x = s * half
        # The top edge dips into the socket, leaving the outer corners highest.
        rise = 0.016 * abs(s) ** 1.5 * max(0.0, (t - 0.8) / 0.2)
        y = lean - DISH * (s * s) * min(1.0, t * 3)
        front.append((x, y - THICKNESS / 2, z + rise))
        rib = 0.014 * max(0.0, 1 - abs(s) * 2.4) * max(0.0, (t - 0.25) / 0.75)
        back.append((x, y + THICKNESS / 2 + rib, z + rise))
    return front + back[::-1]


def build():
    b = Builder()
    b.loft([blade_ring(r) for r in range(len(BLADE_ROWS))], STEEL, cap_start=True, cap_end=True)

    # The socket starts as a flattened spine down the blade's back and rounds into the collar.
    socket_path = [(0, 0.000, -0.86), (0, 0.006, -0.77), (0, 0.012, -0.68), (0, 0.012, -0.60), (0, 0.008, -0.53), (0, 0.003, -0.46), (0, 0, -0.39), (0, 0, -0.31)]
    socket_radii = [(0.004, 0.003), (0.012, 0.005), (0.020, 0.009), (0.027, 0.014), (0.029, 0.021), (0.028, 0.026), (0.0275, 0.0275), (0.0275, 0.0275)]
    b.loft(kit.rings_along(socket_path, socket_radii, 8, side=(1, 0, 0)), SOCKET, cap_start=True, cap_end=True)

    shaft = [(0, 0, -0.33), (0, 0, -0.20), (0, 0, 0.10), (0, 0, GRIP_TOP - 0.25), (0, 0, GRIP_TOP - 0.24)]
    b.loft(kit.rings_along(shaft, [0.0245, 0.0235, 0.0225, 0.0225, 0.0225], 7), WOOD, cap_start=True, cap_end=True)

    grip = [(0, 0, GRIP_TOP - 0.25), (0, 0, GRIP_TOP - 0.235), (0, 0, GRIP_TOP - 0.05), (0, 0, GRIP_TOP - 0.012), (0, 0, GRIP_TOP)]
    b.loft(kit.rings_along(grip, [0.0225, 0.0295, 0.0305, 0.030, 0.025], 7), WOOD, cap_start=True, cap_end=True)

    ring = [(0, 0, GRIP_TOP - 0.256), (0, 0, GRIP_TOP - 0.24)]
    b.loft(kit.rings_along(ring, [0.0305, 0.0305], 7), CAP, cap_start=True, cap_end=True, flat=True)
    return b


def paint():
    atlas = Atlas(256)
    h, w = atlas.shape(STEEL)
    steel = np.broadcast_to(rgb('#3d3d3c'), (h, w, 3)).copy()
    steel = mix(steel, rgb('#2a2928'), np.clip((0.54 - fbm(h, w, 8, seed=1)) * 3, 0, 0.55))
    hammered = fbm(h, w, 70, seed=2, octaves=2)
    steel = mix(steel, rgb('#74736f'), np.clip((hammered - 0.54) * 4, 0, 0.35))
    steel = mix(steel, rgb('#4f2f1b'), np.clip((fbm(h, w, 11, seed=3) - 0.62) * 5, 0, 0.4))

    # The ring runs across one face and back across the other, so the blade's edges fall at
    # u = 0, 0.5 and 1. Row 0 of the array is the shoulder; the digging tip is the last row.
    u = np.linspace(0, 1, w)[None, :]
    edge = np.clip(1 - np.minimum.reduce([u, np.abs(u - 0.5), 1 - u]) * 28, 0, 1)
    tip = np.linspace(0, 1, h)[:, None] ** 4
    worn = np.clip(edge * 1.2 + tip * 0.7, 0, 1) * (0.6 + 0.4 * fbm(h, w, 30, seed=7))
    steel = mix(steel, rgb('#c6c4bd'), worn)
    atlas.put(STEEL, steel)

    h, w = atlas.shape(SOCKET)
    socket = mix(np.broadcast_to(rgb('#62625f'), (h, w, 3)).copy(), rgb('#2c2b29'), np.clip((0.54 - fbm(h, w, 9, seed=4)) * 3, 0, 0.5))
    atlas.put(SOCKET, socket)

    h, w = atlas.shape(WOOD)
    wood = np.broadcast_to(rgb('#7a5a3a'), (h, w, 3)).copy()
    grain = fbm(h, w, 40, seed=5, octaves=3)
    grain = np.tile(grain.mean(axis=0, keepdims=True), (h, 1)) * 0.7 + fbm(h, w, 14, seed=6) * 0.3
    wood = mix(wood, rgb('#3e2a1a'), np.clip((0.56 - grain) * 5, 0, 0.8))
    wood = mix(wood, rgb('#a58258'), np.clip((grain - 0.6) * 4, 0, 0.5))
    atlas.put(WOOD, wood)

    h, w = atlas.shape(CAP)
    atlas.put(CAP, np.broadcast_to(rgb('#3a3936'), (h, w, 3)).copy())
    return atlas


def main():
    kit.reset_scene()
    material = kit.textured_material('mat_shovel', paint().image('prop_shovel'), roughness=0.55)
    obj = build().object('prop_shovel', material, sharp_degrees=55)
    print('TRIS prop_shovel', kit.tri_count(obj))
    kit.export(obj, 'prop_shovel')
    kit.save_blend('prop_shovel')
    obj.rotation_euler = (0, math.radians(12), 0)
    kit.review('prop_shovel', -0.34, 0.78, {'front': 25, 'back': 205, 'side': 95})


if __name__ == '__main__':
    main()
