"""Moves face-projection landmarks from one head spec to another. Each model landmark (a pixel in face_fit.py's 800 px
front or side render) is tied to the body vertex under it on the old head (the front-most vertex for the front view,
the outer-most on his left for the side view); MakeHuman's topology doesn't change with targets, so the same vertex
on the new head gives the new pixel. CPU only, no renders. Usage:
  blender -b --online-mode --python landmarks_follow.py -- old_spec.json new_spec.json landmarks.json out.json
landmarks.json: {"front": [[px, py], ...], "side": [[px, py], ...]}"""
import json
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from human import empty_scene, make_body, scale_to

args = sys.argv[sys.argv.index('--') + 1:]
old_spec, new_spec, marks = (json.load(open(a)) for a in args[:3])
SIZE, HALF, CZ, TY = 800, .15, 1.66, -.04


def verts(spec):
    empty_scene()
    body = make_body(spec)
    scale_to(body, 1.806)
    dg = bpy.context.evaluated_depsgraph_get()
    mesh = body.evaluated_get(dg).to_mesh()
    mw = np.array(body.matrix_world)
    co = np.array([tuple(v.co) for v in mesh.vertices]) @ mw[:3, :3].T + mw[:3, 3]
    body.evaluated_get(dg).to_mesh_clear()
    return co


def to_world(px, py):
    return (px - SIZE / 2) / SIZE * 2 * HALF, CZ + (SIZE / 2 - py) / SIZE * 2 * HALF


def to_px(u, z):
    return SIZE / 2 + u / (2 * HALF) * SIZE, SIZE / 2 - (z - CZ) / (2 * HALF) * SIZE


a, b = verts(old_spec), verts(new_spec)
head = np.where(a[:, 2] > 1.45)[0]
out, ties = {}, {}
for view in ('front', 'side'):
    out[view], ties[view] = [], []
    for px, py in marks[view]:
        u, z = to_world(px, py)
        if view == 'front':
            d = np.hypot(a[head, 0] - u, a[head, 2] - z)
            depth = a[head, 1]                     # front-most: smallest y
        else:
            d = np.hypot(a[head, 1] - (u + TY), a[head, 2] - z)
            depth = -a[head, 0]                    # his left side, seen from +x: largest x
        near = head[d < max(.003, d.min() + .001)]
        i = near[np.argmin(depth[np.isin(head, near)])]
        # The vertex's offset from the picked point is kept, so a point between vertices stays between them.
        if view == 'front':
            nu, nz = b[i, 0] + (u - a[i, 0]), b[i, 2] + (z - a[i, 2])
        else:
            nu, nz = b[i, 1] - TY + (u + TY - a[i, 1]), b[i, 2] + (z - a[i, 2])
        q = to_px(nu, nz)
        out[view].append([round(q[0], 2), round(q[1], 2)])
        ties[view].append(int(i))
json.dump({**out, 'vertices': ties}, open(args[3], 'w'), indent=1)
print('FOLLOW', json.dumps(out))
