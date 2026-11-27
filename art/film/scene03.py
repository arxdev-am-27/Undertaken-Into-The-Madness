"""Prologue Scene 3, "The news": the library, then the entrance hall. Blocking, cameras and audio cues.

  blender -b --python scene03.py -- still <frame> [<frame>...]     review frames into renders/scene03_stills
  blender -b --python scene03.py -- preview [first last]           preview frames (resumable) into renders/scene03_preview

Preview: Cycles on CPU, 16 samples + OIDN, 640x360. The cue sheet for the audio mix is written next to the frames.
Known previs gaps: no lip sync or facial acting, no boots-on-desk beat, game cloth (no coat swing), the cap and tray
are stand-in props.
"""
import json
import math
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, 'art', 'blender')]
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['still', '120']

bpy.ops.wm.read_homefile(use_empty=True)
scene = bpy.context.scene

from human import Log  # noqa: E402
from lib.film import Actor, Shots, bone_empty, fcurves, head_point, heading, preview_settings  # noqa: E402
import sets.library as library  # noqa: E402  (builds the library at the origin)
from sets import hall  # noqa: E402
from sets.library import M, box, cylinder, material, srgb  # noqa: E402

log = Log('prologue')
OX = -30.0                       # the hall sits off to the side of the library
END = 1250
TILT, CRASH = 818, 856   # Dóra's tray tips; the china hits the marble

# See-through window glass for the shot of the drive
g = M['glass'].node_tree.nodes['Principled BSDF']
g.inputs['Transmission Weight'].default_value = 1.0
g.inputs['IOR'].default_value = 1.0
g.inputs['Roughness'].default_value = 0.0
g.inputs['Emission Strength'].default_value = 0.0

H = hall.build(OX)
carriage = hall.drive()

# ------------------------------------------------------------------ cast
anselm = Actor('anselm', hide=('cloak', 'shovel'))
dora = Actor('dora')
imre = Actor('imre')
racz = Actor('racz')
margit = Actor('margit')

# Library: Anselm in the armchair; Dóra brings the coffee
anselm.place(1, (0, 0, 0), 0)
anselm.clip('sit', 1)
arrive = dora.walk(20, [(-2.6, -2.3), (-.62, -.95)], then='idle')
dora.turn(arrive, 10, heading((.62, .95)))

# Hall: Imre opens the door to Captain Rácz; Anselm comes from the stairs; Dóra follows; Margit waits by the clock
racz.place(1, (OX - .35, -4.9, 0), 180)
racz.clip('idle', 1)
imre.place(1, (OX + .3, -3.35, 0), 0)
imre.clip('idle', 1)
imre.clip('reach', 434, once=True)
aside = imre.walk(462, [(OX + .3, -3.35), (OX + .95, -3.0)], then='idle')
imre.turn(aside, 12, -110)

anselm.hold(426)
stop = anselm.walk(427, [(OX - .25, 1.2), (OX - .3, -2.3)], then='idle')
anselm.turn(stop, 6, 0)
anselm.clip('worried', 690, blend=12)

dora.hold(426)
dora.place(427, (OX + .35, -.6, 0), 0)

margit.place(1, (OX - 1.9, 3.3, 0), 0)
margit.clip('idle', 1)
margit.hold(1049)
reach = margit.walk(1050, [(OX - 1.9, 3.3), (OX - 1.0, -1.4), (OX - .75, -2.25)], then='idle')
margit.turn(reach, 8, 90)
margit.clip('reach', reach + 4, once=True, blend=8)

# Both hands in front, forearms level: Dóra's tray and Rácz's cap (an arm overlay; the legs keep their clips)
HOLD = {'upperarm_L': (.18, -.3, -1), 'forearm_L': (-.35, -1, .12), 'hand_L': (-.2, -1, 0),
        'upperarm_R': (-.18, -.3, -1), 'forearm_R': (.35, -1, .12), 'hand_R': (.2, -1, 0)}
dora.overlay(dora.make_pose('hold', HOLD), 1, CRASH + 30)
racz.overlay(racz.make_pose('hold', HOLD), 1, END)

for actor in (anselm, dora, imre, racz, margit):
    actor.finish()

# The door: the left leaf swings in as Imre pulls it
hinge = H['leaves']['l']
for frame, angle in ((446, 0), (476, 92)):
    hinge.rotation_euler.z = math.radians(angle)
    hinge.keyframe_insert('rotation_euler', frame=frame)

# The carriage comes up the drive below the library window
for frame, y in ((331, 16.0), (426, 2.0)):
    carriage.location = (12.0 if frame == 331 else 11.3, y, -3.3)
    carriage.keyframe_insert('location', frame=frame)

# ------------------------------------------------------------------ props
silver = material('prop_silver', srgb('c8c8cc'), .25, metal=1)
china = material('prop_china', srgb('f2efe6'), .2)
navy = material('prop_navy', srgb('1c2440'), .7)

# Dóra's tray: coffee pot and two cups, between her palms
tray_point = bone_empty('dora_tray_point', dora, ['hand_L', 'hand_R'])
tray = box('tray', (-.21, -.15, -.008), (.21, .15, .008), silver, .004)
tray.parent = tray_point
tray.location = (0, -.04, .03)
pot = cylinder('coffee_pot', (0, 0, 0), .05, .16, silver, 20, .035)
pot.parent = tray
pot.location = (0, .07, .09)
cups = []
for x in (-.1, .1):
    saucer = cylinder('saucer', (0, 0, 0), .055, .01, china, 20)
    cup = cylinder('cup', (0, 0, 0), .035, .06, china, 20, .03)
    cup.parent = saucer
    cup.location = (0, 0, .035)
    saucer.parent = tray
    saucer.location = (x, -.06, .014)
    cups.append(saucer)

# The tray tips (her left, +x), the cups slide off and fall; the china breaks on the marble at CRASH
for frame, angle in ((TILT, 0), (TILT + 14, -34)):
    tray.rotation_euler.y = math.radians(angle)
    tray.keyframe_insert('rotation_euler', frame=frame)
for i, saucer in enumerate(cups):
    x0 = saucer.location.x
    for frame, loc in ((TILT + 6, (x0, -.06, .014)), (TILT + 16 + i * 2, (.3 + i * .05, -.06, .0)),
                       (CRASH - 1, (.55 + i * .1, -.06 + i * .05, -1.0))):
        saucer.location = loc
        saucer.keyframe_insert('location', frame=frame)
    for obj in [saucer] + list(saucer.children):
        for frame, hide in ((CRASH - 1, False), (CRASH, True)):
            obj.hide_render = hide
            obj.keyframe_insert('hide_render', frame=frame)
shards = []
for i in range(9):
    a = i * 2.4
    s = box(f'shard_{i}', (-.02, -.012, 0), (.02, .012, .006), china)
    s.location = (OX + .95 + .25 * math.cos(a) * (.4 + i * .07), -.6 + .2 * math.sin(a) * (.4 + i * .07), .004)
    s.rotation_euler.z = a * 1.7
    for frame, hide in ((CRASH - 1, True), (CRASH, False)):
        s.hide_render = hide
        s.keyframe_insert('hide_render', frame=frame)

# Rácz holds his cap in both hands
cap_point = bone_empty('racz_cap_point', racz, ['hand_L', 'hand_R'])
cap = cylinder('cap', (0, 0, 0), .11, .06, navy, 24, .1)
cap.parent = cap_point
cap.location = (0, -.07, .04)
cap.rotation_euler.x = math.radians(70)
peak = box('cap_peak', (-.08, -.0, -.004), (.08, .07, .004), material('prop_leather', srgb('0c0c0e'), .3))
peak.parent = cap
peak.location = (0, .1, -.03)

# ------------------------------------------------------------------ shots (one camera per shot)
heads = {a.name: head_point(a) for a in (anselm, dora, racz)}
shots = Shots(scene)
A = lambda x, y, z: (OX + x, y, z)  # noqa: E731  hall coordinates
shots.add('lib_wide', 1, [(1, (1.5, -3.0, 1.5), (-.6, -.3, .9)), (216, (1.3, -2.75, 1.45), (-.6, -.3, .9))], 30, heads['anselm'], 4)
shots.add('lib_anselm', 217, [(217, (.62, -1.5, 1.15), (-.05, 0, 1.02)), (330, (.55, -1.35, 1.14), (-.05, 0, 1.02))], 50, heads['anselm'], 2.8)
shots.add('lib_window', 331, [(331, (1.9, .1, 2.3), (6, 2, -.5)), (426, (1.85, .15, 2.28), (6, 2, -.5))], 35)
shots.add('hall_wide', 427, [(427, A(-2.4, 3.6, 2.6), A(0, -3.6, 1.2)), (672, A(-2.2, 3.2, 2.5), A(0, -3.6, 1.2))], 26)
shots.add('hall_close', 673, [(673, A(-.2, -3.6, 1.6), A(-.3, -2.3, 1.55)), (810, A(-.22, -3.25, 1.6), A(-.3, -2.3, 1.55))], 60, heads['anselm'], 2.0)
shots.add('hall_tray', 811, [(811, A(-1.9, -3.75, 1.35), A(.35, -.6, 1.05)), (880, A(-1.85, -3.65, 1.35), A(.35, -.6, 1.05))], 45, heads['dora'], 4)
shots.add('hall_few', 881, [(881, A(-.42, -3.4, 1.6), A(-.3, -2.3, 1.6)), (940, A(-.4, -3.3, 1.6), A(-.3, -2.3, 1.6))], 55, heads['anselm'], 2.8)
shots.add('hall_racz', 941, [(941, A(-.55, -1.75, 1.72), A(-.35, -4.9, 1.66)), (1040, A(-.53, -1.85, 1.72), A(-.35, -4.9, 1.66))], 50, heads['racz'], 2.8)
shots.add('hall_margit', 1041, [(1041, A(2.3, -1.0, 1.65), A(-.6, -2.1, 1.2)), (END, A(2.1, -1.1, 1.6), A(-.6, -2.1, 1.2))], 30, heads['anselm'], 5.6)
for obj in bpy.data.objects:
    if obj.type == 'CAMERA' and obj.animation_data:
        for fc in fcurves(obj.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = 'BEZIER'
                k.easing = 'EASE_IN_OUT'

scene.frame_start, scene.frame_end = 1, END
scene.view_settings.exposure = .6
preview_settings(scene)

# ------------------------------------------------------------------ audio cues (frames at 24 fps)
CUES = {
    'fps': 24, 'frames': END,
    'lines': [{'file': 'dora1.wav', 'frame': 130}, {'file': 'anselm1.wav', 'frame': 232},
              {'file': 'racz1.wav', 'frame': 520}, {'file': 'racz2.wav', 'frame': 690, 'gain': .3},
              {'file': 'anselm2.wav', 'frame': 896, 'gain': .7}, {'file': 'racz3.wav', 'frame': 952}],
    'hiss': {'from': 675, 'peak': 790, 'cut': CRASH},
    'crash': CRASH,
    'carriage': {'from': 331, 'to': 520},
    'room_tone': {'library': [1, 426], 'hall': [427, END]},
    'fade_out': [END - 30, END],
    'shots': shots.list,
}
log.write('scene03_blocking', shots=len(shots.list), frames=END, cast=['anselm', 'dora', 'imre', 'racz', 'margit'])


def render(path):
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


if args[0] == 'still':
    out = os.path.join(HERE, 'renders', 'scene03_stills')
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scene03.blend'))
    for f in (int(a) for a in args[1:]):
        scene.frame_set(f)
        t = time.time()
        render(os.path.join(out, f'{f:04d}.png'))
        print(f'STILL {f} {time.time() - t:.1f} s', flush=True)
elif args[0] == 'preview':
    out = os.path.join(HERE, 'renders', 'scene03_preview')
    os.makedirs(out, exist_ok=True)
    json.dump(CUES, open(os.path.join(out, 'cues.json'), 'w'), indent=1)
    first, last = (int(args[1]), int(args[2])) if len(args) > 2 else (1, END)
    t0, done = time.time(), 0
    for f in range(first, last + 1):
        path = os.path.join(out, f'{f:04d}.png')
        if os.path.exists(path):
            continue
        scene.frame_set(f)
        render(path)
        done += 1
        print(f'FRAME {f}', flush=True)
    log.write('scene03_preview', frames=done, seconds=round(time.time() - t0), engine='cycles cpu 16spp oidn 640x360')
    print('PREVIEW DONE', flush=True)
