"""Renders Anselm's shovel poses, to hold beside the reference sheet. Run on chr_anselm.blend."""
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit

POSES = [('armed_idle', 1, 'idle'), ('guard', 1, 'guard'), ('attack_light', 1, 'light0'), ('attack_light', 9, 'light1'), ('attack_light', 13, 'light2'), ('attack_light', 16, 'light3'), ('attack_heavy', 12, 'heavy1'), ('attack_heavy', 24, 'heavy2'), ('attack_heavy', 21, 'heavy3'), ('dig', 12, 'dig1'), ('armed_run', 5, 'run')]
ANGLE = float(os.environ.get('REVIEW_ANGLE', -62))
CLOSE_HEAD = os.environ.get('REVIEW_HEAD') == '1'
CLOSE = {'light0': ((-.1, -.1), 1.0), 'guard': ((.1, -.34), 1.15), 'idle': ((.31, -.11), .86)}
rig = next(obj for obj in bpy.data.objects if obj.type == 'ARMATURE')
scene = bpy.context.scene
for track in rig.animation_data.nla_tracks:
    track.mute = True
bpy.data.objects['chr_anselm_cloak'].hide_render = os.environ.get('REVIEW_CLOAK') != '1'
if CLOSE_HEAD:
    track = rig.animation_data.nla_tracks['anselm_armed_idle']
    track.mute = False
    scene.frame_set(1)
    bpy.context.view_layer.update()
    kit.review('hood', 1.68, .30, {'front': 0, 'three_quarter': -40, 'side': -90, 'back': 180}, size=(600, 600))
    POSES = []
for name, frame, label in POSES:
    track = rig.animation_data.nla_tracks.get(f'anselm_{name}')
    if not track:
        print('missing', name)
        continue
    track.mute = False
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    kit.review(f'shovel_{label}', .95, 1.25, {'pose': ANGLE}, size=(700, 700))
    if label in CLOSE:
        kit.review(f'shovel_{label}_hands', CLOSE[label][1], .34, {'close': ANGLE}, size=(700, 700), target_xy=CLOSE[label][0])
    track.mute = True
