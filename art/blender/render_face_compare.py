"""The face comparison: the approved Anselm v2 head (the sheet-painted face, archived 2026-11-16) beside the new head
fitted to the owner's photo close-ups, both imported from the .glb files the game loads, turning together from the
front to a right-facing profile and back. EEVEE on CPU. Frames go to UNDERTAKEN_FRAMES with yaws.json beside them;
the photo panel and labels are added afterwards (PIL and ffmpeg).

  blender -b --python render_face_compare.py -- [first_frame last_frame]

Other characters: COMPARE_OLD / COMPARE_NEW (glb paths), COMPARE_Z (the eye height to frame, default 1.655) and
COMPARE_VIEW=body for a full-length 360-degree turn instead of the head.
"""
import json
import math
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit

ART = os.path.join(HERE, '..')
FRAMES = os.environ.get('UNDERTAKEN_FRAMES', os.path.join(HERE, 'review', 'face_compare_frames'))
FPS = 24
VIEW = os.environ.get('COMPARE_VIEW', 'face')
SPREAD = .25 if VIEW == 'face' else .45
MODELS = [(os.environ.get('COMPARE_OLD', os.path.join(ART, 'archive', 'anselm_v2_approved_2026-11-16', 'chr_anselm_v2.glb')), -SPREAD),
          (os.environ.get('COMPARE_NEW', os.path.join(ART, 'exports', 'chr_anselm_v2.glb')), SPREAD)]
EYE_Z = float(os.environ.get('COMPARE_Z', 1.655))
# (seconds, yaw at the end) from a yaw of 0: hold the front, turn to the profile, hold, turn back, hold
KEYS = [(1.5, 0), (2.0, 90), (2.0, 90), (2.0, 0), (1.0, 0)] if VIEW == 'face' else [(1.0, 0), (8.0, 360), (1.0, 360)]

kit.reset_scene()
scene = bpy.context.scene
rigs = []
for path, x in MODELS:
    before = set(bpy.data.objects)
    actions = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for obj in new:
        if obj.type == 'MESH' and (obj.name.startswith('Icosphere') or 'shovel' in obj.name or 'cloak' in obj.name):
            obj.hide_render = True
    rig = next(o for o in new if o.type == 'ARMATURE')
    clips = {a.name.split('.')[0].split('_', 1)[-1]: a for a in bpy.data.actions if a not in actions}   # '<name>_idle' -> 'idle'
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

kit.review('face_compare_setup', 1, 1, {})   # the world, the three suns and the camera; renders nothing
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.eevee.taa_render_samples = 16
camera = scene.camera
camera.data.type = 'PERSP'
if VIEW == 'face':
    camera.data.lens = 70
    eye, target = Vector((0, -1.75, EYE_Z + .025)), Vector((0, 0, EYE_Z))
else:
    camera.data.lens = 50
    eye, target = Vector((0, -4.6, 1.05)), Vector((0, 0, .9))
camera.location = eye
camera.rotation_euler = (target - eye).to_track_quat('-Z', 'Y').to_euler()
scene.frame_set(int(rigs[0].animation_data.action.frame_range[0]) if rigs[0].animation_data.action else 0)
os.makedirs(FRAMES, exist_ok=True)


def ease(u):
    return .5 - .5 * math.cos(math.pi * u)


yaws = []
yaw = 0
for seconds, end in KEYS:
    count = round(seconds * FPS)
    yaws += [yaw + (end - yaw) * ease((i + 1) / count) for i in range(count)]
    yaw = end
first, last = (int(a) for a in sys.argv[sys.argv.index('--') + 1:][:2]) if '--' in sys.argv else (0, len(yaws) - 1)
json.dump(yaws, open(os.path.join(FRAMES, 'yaws.json'), 'w'))
started = time.time()
for frame, yaw in enumerate(yaws):
    if not first <= frame <= last:
        continue
    if os.path.exists(os.path.join(FRAMES, f'{frame:04d}.png')) and os.environ.get('COMPARE_RESUME'):
        continue   # resumable: a restarted run skips the frames already written
    for rig in rigs:
        rig.rotation_euler = (0, 0, math.radians(yaw))
    scene.render.filepath = os.path.join(FRAMES, f'{frame:04d}.png')
    bpy.ops.render.render(write_still=True)
print('RENDERED', first, last, round(time.time() - started, 1), 's')
