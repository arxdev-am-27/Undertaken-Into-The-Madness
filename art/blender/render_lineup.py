"""The cast lineup: several v2 characters from their game .glb files standing in a row on their idle clip, turning
together through 360 degrees. EEVEE on CPU, 1280x720, resumable (skips frames already written). Name labels are added
afterwards from labels.json (screen x of each character).

  LINEUP=halmos,racz,... LINEUP_FRAMES=dir blender -b --python render_lineup.py
"""
import json
import math
import os

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
import sys
sys.path.insert(0, HERE)
import kit

NAMES = os.environ['LINEUP'].split(',')
FRAMES = os.environ['LINEUP_FRAMES']
FPS, SPACING = 24, .78
KEYS = [(1.0, 0), (9.0, 360), (1.0, 360)]
kit.reset_scene()
scene = bpy.context.scene
rigs = []
for k, name in enumerate(NAMES):
    x = (k - (len(NAMES) - 1) / 2) * SPACING
    before, actions = set(bpy.data.objects), set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', 'exports', f'chr_{name}_v2.glb'))
    new = [o for o in bpy.data.objects if o not in before]
    for obj in new:
        if obj.type == 'MESH' and (obj.name.startswith('Icosphere') or 'shovel' in obj.name or 'cloak' in obj.name):
            obj.hide_render = True
    rig = next(o for o in new if o.type == 'ARMATURE')
    clips = {a.name.split('.')[0].split('_', 1)[-1]: a for a in bpy.data.actions if a not in actions}
    for track in rig.animation_data.nla_tracks:
        track.mute = True
    idle = clips.get('idle')
    if idle:
        rig.animation_data.action = idle
        if idle.slots:
            rig.animation_data.action_slot = idle.slots[0]
    rig.rotation_mode = 'XYZ'
    rig.location = (x, 0, 0)
    rigs.append(rig)
kit.review('lineup_setup', 1, 1, {})
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.eevee.taa_render_samples = 16
camera = scene.camera
camera.data.type, camera.data.lens = 'PERSP', 41
eye, target = Vector((0, -7.4, 1.0)), Vector((0, 0, .88))
camera.location = eye
camera.rotation_euler = (target - eye).to_track_quat('-Z', 'Y').to_euler()
scene.frame_set(0)
os.makedirs(FRAMES, exist_ok=True)
labels = []
for name, rig in zip(NAMES, rigs):
    p = world_to_camera_view(scene, camera, Vector((rig.location.x, 0, -.02)))
    labels.append({'name': name, 'x': round(p.x * 1280), 'y': round((1 - p.y) * 720)})
json.dump(labels, open(os.path.join(FRAMES, 'labels.json'), 'w'))


def ease(u):
    return .5 - .5 * math.cos(math.pi * u)


yaws, yaw = [], 0
for seconds, end in KEYS:
    count = round(seconds * FPS)
    yaws += [yaw + (end - yaw) * ease((i + 1) / count) for i in range(count)]
    yaw = end
LAST = int(os.environ.get('LINEUP_LAST', len(yaws) - 1))   # a short test run
for frame, yaw in enumerate(yaws):
    out = os.path.join(FRAMES, f'{frame:04d}.png')
    if frame > LAST or os.path.exists(out):
        continue
    for rig in rigs:
        rig.rotation_euler = (0, 0, math.radians(yaw))
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
print('LINEUP DONE', len(yaws))
