"""The side-by-side video: the old Anselm and both v2 exports, imported from the .glb files the game loads,
playing the same clips under the same light. EEVEE on CPU. Frames go to UNDERTAKEN_FRAMES; ffmpeg adds labels.

  blender -b --python render_anselm_compare.py -- [first_frame last_frame]
"""
import math
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit

EXPORTS = os.path.join(HERE, '..', 'exports')
FRAMES = os.environ.get('UNDERTAKEN_FRAMES', os.path.join(HERE, 'review', 'compare_frames'))
FPS = 24
# (file, x in the turntable and walk shots, x in the close-up or None to hide it there)
MODELS = [('chr_anselm', -1.25, -.30), ('chr_anselm_v2_lod6k', 0.0, .30), ('chr_anselm_v2', 1.25, None)]
SEGMENTS = [('turn', 8.0, 'idle'), ('walk', 6.0, 'walk'), ('heads', 6.0, 'idle')]

kit.reset_scene()
scene = bpy.context.scene
rigs = []
for name, x, near_x in MODELS:
    before = set(bpy.data.objects)
    actions = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=os.path.join(EXPORTS, f'{name}.glb'))
    new = [o for o in bpy.data.objects if o not in before]
    for obj in new:
        if obj.type == 'MESH' and (obj.name.startswith('Icosphere') or 'shovel' in obj.name or 'cloak' in obj.name):
            obj.hide_render = True
    rig = next(o for o in new if o.type == 'ARMATURE')
    clips = {a.name.split('.')[0].replace('anselm_', '', 1): a for a in bpy.data.actions if a not in actions}
    for track in rig.animation_data.nla_tracks:
        track.mute = True
    rig.rotation_mode = 'XYZ'   # the importer leaves quaternions, which would ignore rotation_euler
    rigs.append((rig, x, near_x, clips))

floor = bpy.data.meshes.new('floor')
floor.from_pydata([(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [], [(0, 1, 2, 3)])
floor_obj = bpy.data.objects.new('floor', floor)
scene.collection.objects.link(floor_obj)
ground = bpy.data.materials.new('floor')
ground.diffuse_color = (.035, .032, .03, 1)
ground.use_nodes = True
ground.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.035, .032, .03, 1)
ground.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9
floor.materials.append(ground)

kit.review('compare_setup', 1, 1, {})   # makes the world, the three suns and the camera, renders nothing
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.eevee.taa_render_samples = 12
camera = scene.camera
camera.data.type = 'PERSP'
camera.data.lens = 50
os.makedirs(FRAMES, exist_ok=True)


def look(eye, target):
    camera.location = eye
    camera.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()


def pose(clip, t):
    """Every rig plays `clip` at `t` seconds, looped."""
    for rig, _, _, clips in rigs:
        action = clips.get(clip)
        rig.animation_data.action = action
        if action and action.slots:
            rig.animation_data.action_slot = action.slots[0]
    start, end = rigs[0][3][clip].frame_range
    scene.frame_set(int(start + (t * FPS) % (end - start)))


total = sum(round(s * FPS) for _, s, _ in SEGMENTS)
first, last = (int(a) for a in sys.argv[sys.argv.index('--') + 1:][:2]) if '--' in sys.argv else (0, total - 1)
frame = 0
started = time.time()
for segment, seconds, clip in SEGMENTS:
    count = round(seconds * FPS)
    for i in range(count):
        if first <= frame <= last:
            u = i / count
            t = i / FPS
            for rig, x, near_x, _ in rigs:
                if segment == 'heads':
                    rig.location = (near_x if near_x is not None else 50, 0, 0)
                    rig.rotation_euler = (0, 0, math.radians(-38 * math.sin(u * math.tau)))
                else:
                    rig.location = (x, 0, 0)
                    yaw = 360 * u if segment == 'turn' else -62
                    rig.rotation_euler = (0, 0, math.radians(yaw))
            if segment == 'heads':
                camera.data.lens = 85
                look((0, -3.1, 1.70), (0, 0, 1.69))
            else:
                camera.data.lens = 50
                look((0, -6.4, 1.15), (0, 0, .93))
            pose(clip, t)
            scene.render.filepath = os.path.join(FRAMES, f'{frame:04d}.png')
            bpy.ops.render.render(write_still=True)
        frame += 1
print('RENDERED', first, last, round(time.time() - started, 1), 's')
