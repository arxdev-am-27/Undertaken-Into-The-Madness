"""Face-width fitting against a photo close-up: builds the MPFB head for each spec variant and measures the face's
silhouette half-width (ahead of the ears) at eye level, the temples and the jaw, over the pupil distance, so a head
can be narrowed toward a photo without moving its eyes. CPU only, no renders. Usage:
  blender -b --online-mode --python face_width_fit.py -- base_spec.json variants.json out.json
variants.json: [{"label": ..., "targets": {name: value or null to drop}}, ...]"""
import json
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from human import add_parts, empty_scene, make_body, scale_to

args = sys.argv[sys.argv.index('--') + 1:]
base = json.load(open(args[0]))
variants = json.load(open(args[1]))
PX = .3 / 800   # face_fit.py's render scale, metres per pixel


def measure(spec):
    empty_scene()
    body = make_body(spec)
    scale_to(body, 1.806)
    add_parts(body, {**spec, 'hair': None, 'clothes': []})
    dg = bpy.context.evaluated_depsgraph_get()
    mesh = body.evaluated_get(dg).to_mesh()
    mw = np.array(body.matrix_world)
    co = np.array([tuple(v.co) for v in mesh.vertices]) @ mw[:3, :3].T + mw[:3, 3]
    nz = np.array([v.normal.z for v in mesh.vertices])
    body.evaluated_get(dg).to_mesh_clear()
    head = co[co[:, 2] > 1.45]
    # As face_fit.py: the eye centre from the eyes proxy, the chin as the most downward-facing centre-line point.
    eyes = next(o for o in bpy.data.objects if o.name.endswith('low-poly'))
    ec = np.array([tuple(eyes.matrix_world @ v.co) for v in eyes.data.vertices])
    pd = float(ec[ec[:, 0] > 0][:, 0].mean() - ec[ec[:, 0] < 0][:, 0].mean())
    eye_z = float(ec[:, 2].mean())
    on_mid = (np.abs(co[:, 0]) < .004) & (co[:, 2] > 1.48) & (co[:, 2] < 1.64) & (co[:, 1] < -.04)
    chin_z = float(co[on_mid][nz[on_mid].argmin()][2])
    def half(z, ymax):
        s = head[(np.abs(head[:, 2] - z) < .003) & (head[:, 1] < ymax)]
        return float(np.abs(s[:, 0]).max())
    ev = eye_z - chin_z
    levels = {'eye': (eye_z - .0058, -.07), 'temple': (eye_z + .0293, -.07), 'jaw': (eye_z - .798 * ev, 0.0)}
    out = {k: round(2 * half(z, y) / pd, 4) for k, (z, y) in levels.items()}
    out['eye_chin'] = round(ev / pd, 4)
    out['pd'] = round(pd, 4)
    out['eye_z'], out['chin_z'] = round(eye_z, 4), round(chin_z, 4)
    return out


results = []
for v in variants:
    spec = json.loads(json.dumps(base))
    for k, val in v.get('targets', {}).items():
        if val is None:
            spec['targets'].pop(k, None)
        else:
            spec['targets'][k] = val
    r = measure(spec)
    results.append({'label': v['label'], **r})
    print('FIT', json.dumps(results[-1]), flush=True)
json.dump(results, open(args[2], 'w'), indent=1)
