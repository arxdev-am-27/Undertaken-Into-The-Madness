"""Head-shape fitting against a character sheet: builds the MPFB head from a spec (JSON), renders it in clay from the
front and the side, orthographic at a known scale, and sets each beside the sheet's portrait scaled to the same
eye-to-chin height, with an overlay. CPU only. Usage:
  blender -b --online-mode --python face_fit.py -- spec.json out_prefix"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from human import add_parts, empty_scene, make_body, scale_to

args = sys.argv[sys.argv.index('--') + 1:]
spec = json.load(open(args[0]))
out = args[1]
HEAD_TOP, SIZE, HALF, CENTRE_Z, TARGET_Y = 1.806, 800, .15, 1.66, -.04

empty_scene()
body = make_body(spec)
scale_to(body, HEAD_TOP)
add_parts(body, {**spec, 'hair': None, 'clothes': []})
clay = bpy.data.materials.new('clay')
clay.use_nodes = True
clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.55, .5, .46, 1)
clay.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .7
body.data.materials.clear()
body.data.materials.append(clay)
for mod in body.modifiers:
    if mod.type == 'MASK':
        mod.show_render = mod.show_viewport = True

kit.REVIEW_DIR = os.path.dirname(os.path.abspath(out))
kit.review(os.path.basename(out), CENTRE_Z, HALF, {'front': 0, 'side': 90}, size=(SIZE, SIZE), target_xy=(0, TARGET_Y))
# world (x or y, z) -> render pixel, for landmark picking: px = SIZE/2 + u/(2*HALF)*SIZE, py = SIZE/2 - (z-CENTRE_Z)/(2*HALF)*SIZE
depsgraph = bpy.context.evaluated_depsgraph_get()
eyes = next(o for o in bpy.data.objects if o.name.endswith('low-poly'))
ev = [eyes.matrix_world @ v.co for v in eyes.data.vertices]
eye_l = sum((v for v in ev if v.x > 0), Vector()) / len([v for v in ev if v.x > 0])
mesh = body.evaluated_get(depsgraph).to_mesh()
mid = [(v.co.copy(), v.normal.copy()) for v in mesh.vertices if abs(v.co.x) < .004 and 1.48 < v.co.z < 1.64 and v.co.y < -.04]
chin = min(mid, key=lambda p: p[1].z)[0]   # the most downward-facing point on the centre line under the face
nose = min(((v.co.copy()) for v in mesh.vertices if abs(v.co.x) < .004 and 1.6 < v.co.z < 1.7), key=lambda c: c.y)
body.evaluated_get(depsgraph).to_mesh_clear()
json.dump({'size': SIZE, 'half': HALF, 'centre_z': CENTRE_Z, 'target_y': TARGET_Y, 'eye_l': list(eye_l), 'chin': list(chin), 'nose': list(nose)}, open(out + '_camera.json', 'w'))
print('LANDMARKS eye', eye_l, 'chin', chin, 'nose', nose)
