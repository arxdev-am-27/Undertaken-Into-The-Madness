"""Prologue Scene 3 test shot: the villa library at night, Anselm in the armchair.

Builds the set around the approved v2 Anselm, then either times one 1080p frame in
EEVEE and Cycles (CPU only) or renders the push-in shot as frames.

  blender -b --python scene03_test.py -- time
  blender -b --python scene03_test.py -- shot <engine> <first> <last> [scale%]
"""
import math
import os
import random
import sys
import time

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'art', 'blender'))
from human import Log  # noqa: E402

OUT = os.path.join(HERE, 'renders')
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['time']
log = Log('prologue')
rng = random.Random(3)

bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'art', 'blender', 'chr_anselm_v2.blend'))
scene = bpy.context.scene
for obj in list(scene.objects):
    if obj.type in {'LIGHT', 'CAMERA'}:
        bpy.data.objects.remove(obj)
for name in ('chr_anselm_cloak', 'chr_anselm_shovel', 'chr_anselm_v2_hair_lod'):
    if name in bpy.data.objects:
        bpy.data.objects[name].hide_render = True
        bpy.data.objects[name].hide_viewport = True
for mat in bpy.data.materials:
    mat.use_backface_culling = False

rig = bpy.data.objects['anselm_rig']
rig.animation_data_create()
rig.animation_data.action = bpy.data.actions['anselm_sit']
if hasattr(rig.animation_data, 'action_slot') and rig.animation_data.action_slot is None:
    slots = bpy.data.actions['anselm_sit'].slots
    if len(slots):
        rig.animation_data.action_slot = slots[0]


# ---------------------------------------------------------------- materials
def material(name, colour, rough=.6, metal=0., emit=None, strength=0., grain=None, bump=0.):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*colour, 1)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if emit:
        bsdf.inputs['Emission Color'].default_value = (*emit, 1)
        bsdf.inputs['Emission Strength'].default_value = strength
    if grain:
        # Wood grain or leather mottling: stretched noise into a colour ramp.
        coord = nodes.new('ShaderNodeTexCoord')
        mapping = nodes.new('ShaderNodeMapping')
        mapping.inputs['Scale'].default_value = grain
        noise = nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 6
        noise.inputs['Detail'].default_value = 8
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = (*[c * .55 for c in colour], 1)
        ramp.color_ramp.elements[1].color = (*[min(1, c * 1.35) for c in colour], 1)
        links.new(coord.outputs['Object'], mapping.inputs['Vector'])
        links.new(mapping.outputs['Vector'], noise.inputs['Vector'])
        links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
        links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
        if bump:
            b = nodes.new('ShaderNodeBump')
            b.inputs['Strength'].default_value = bump
            links.new(noise.outputs['Fac'], b.inputs['Height'])
            links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


M = {
    'walnut': material('set_walnut', srgb('5a3a24'), .45, grain=(1, 1, 18), bump=.05),
    'panel': material('set_panel', srgb('3e2818'), .5, grain=(1, 1, 14), bump=.03),
    'wall': material('set_wall', srgb('2f3d32'), .85, grain=(3, 3, 3), bump=.02),
    'plaster': material('set_plaster', srgb('b8ad98'), .9),
    'floor': material('set_floor', srgb('4a3020'), .35, grain=(1, 12, 1), bump=.03),
    'rug': material('set_rug', srgb('6e2420'), .95, grain=(8, 8, 8), bump=.1),
    'leather': material('set_leather', srgb('3a1e14'), .4, grain=(9, 9, 9), bump=.15),
    'brass': material('set_brass', srgb('b08a48'), .3, metal=1),
    'velvet': material('set_velvet', srgb('5a1418'), .8, grain=(2, 2, 20), bump=.2),
    'glass': material('set_glass', srgb('1c2a3c'), .05, emit=srgb('203850'), strength=.15),
    'chimney': material('set_chimney', srgb('ffd8a0'), .1, emit=srgb('ffb060'), strength=12),
    'paper': material('set_paper', srgb('d8ccb0'), .9),
    'ink': material('set_ink', srgb('101014'), .2),
}
BOOK_COLOURS = ['4a1c18', '22301e', '1c2638', '5a4428', '3a2a1e', '2c1c2a', '6a5030', '1e1e1e', '503018']
BOOKS = [material(f'set_book_{i}', srgb(h), .55, grain=(1, 1, 30), bump=.05) for i, h in enumerate(BOOK_COLOURS)]


# ---------------------------------------------------------------- geometry
def box(name, lo, hi, mat, bevel=0.):
    lo, hi = Vector(lo), Vector(hi)
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * (hi.x - lo.x), v.co.y * (hi.y - lo.y), v.co.z * (hi.z - lo.z)))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (lo + hi) / 2
    obj.data.materials.append(mat)
    scene.collection.objects.link(obj)
    if bevel:
        mod = obj.modifiers.new('bevel', 'BEVEL')
        mod.width, mod.segments = bevel, 3
        mod.limit_method = 'ANGLE'
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def cylinder(name, centre, radius, depth, mat, verts=32, radius2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=radius, radius2=radius if radius2 is None else radius2,
                                    depth=depth, location=centre)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj


X0, X1, Y0, Y1, H = -3.2, 3.0, -3.0, 3.5, 3.6

# Room shell
box('floor', (X0, Y0, -.05), (X1, Y1, 0), M['floor'])
box('ceiling', (X0, Y0, H), (X1, Y1, H + .05), M['plaster'])
for name, lo, hi in [('wall_back', (X0, Y1, 0), (X1, Y1 + .1, H)),
                     ('wall_left', (X0 - .1, Y0, 0), (X0, Y1, H)),
                     ('wall_front', (X0, Y0 - .1, 0), (X1, Y0, H))]:
    box(name, lo, hi, M['wall'])
# Right wall in four pieces around the window opening (y .2..1.6, z .9..2.6)
WY0, WY1, WZ0, WZ1 = .2, 1.6, .9, 2.6
for lo, hi in [((X1, Y0, 0), (X1 + .1, WY0, H)), ((X1, WY1, 0), (X1 + .1, Y1, H)),
               ((X1, WY0, 0), (X1 + .1, WY1, WZ0)), ((X1, WY0, WZ1), (X1 + .1, WY1, H))]:
    box('wall_right', lo, hi, M['wall'])

# Wainscot panelling to 1 m, with rails, plus crown moulding
for lo, hi in [((X0, Y0, 0), (X0 + .03, Y1, 1.0)), ((X0, Y0 + .0, 0), (X1, Y0 + .03, 1.0)),
               ((X1 - .03, Y0, 0), (X1, WY0, 1.0)), ((X1 - .03, WY1, 0), (X1, Y1, 1.0))]:
    box('wainscot', lo, hi, M['panel'])
for lo, hi in [((X0, Y0, .95), (X0 + .06, Y1, 1.02)), ((X1 - .06, Y0, .95), (X1, WY0, 1.02)),
               ((X1 - .06, WY1, .95), (X1, Y1, 1.02))]:
    box('rail', lo, hi, M['walnut'], .01)
for lo, hi in [((X0, Y0, H - .14), (X0 + .1, Y1, H)), ((X1 - .1, Y0, H - .14), (X1, Y1, H)),
               ((X0, Y1 - .1, H - .14), (X1, Y1, H))]:
    box('crown', lo, hi, M['walnut'], .03)
for y in [-2.4, -1.4, -.4, 2.0, 3.0]:
    box('stile', (X1 - .045, y, .05), (X1 - .02, y + .05, .93), M['walnut'], .005)

# Window: frame, mullions, sill, glass
glass = box('window_glass', (X1 + .03, WY0, WZ0), (X1 + .04, WY1, WZ1), M['glass'])
glass.visible_shadow = False  # let the moon through
box('sill', (X1 - .12, WY0 - .08, WZ0 - .05), (X1 + .05, WY1 + .08, WZ0), M['walnut'], .01)
for y in [WY0, (WY0 + WY1) / 2, WY1]:
    box('mullion', (X1 - .02, y - .025, WZ0), (X1 + .03, y + .025, WZ1), M['walnut'], .005)
for z in [WZ0, WZ0 + (WZ1 - WZ0) / 3, WZ0 + 2 * (WZ1 - WZ0) / 3, WZ1]:
    box('transom', (X1 - .02, WY0, z - .02), (X1 + .03, WY1, z + .02), M['walnut'], .005)

# Velvet curtains, gathered: a wavy curtain mesh each side of the window
def curtain(name, y_centre, width):
    bm = bmesh.new()
    cols, rows = 24, 2
    grid = []
    for r in range(rows):
        z = .02 if r == 0 else H - .2
        row = []
        for c in range(cols + 1):
            t = c / cols
            y = y_centre - width / 2 + t * width
            x = X1 - .12 - .05 * math.sin(t * math.tau * 4)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for c in range(cols):
        bm.faces.new((grid[0][c], grid[0][c + 1], grid[1][c + 1], grid[1][c]))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(M['velvet'])
    for p in obj.data.polygons:
        p.use_smooth = True
    mod = obj.modifiers.new('thick', 'SOLIDIFY')
    mod.thickness = .02
    scene.collection.objects.link(obj)


curtain('curtain_l', WY0 - .25, .55)
curtain('curtain_r', WY1 + .25, .55)
box('curtain_rod', (X1 - .16, WY0 - .6, H - .24), (X1 - .13, WY1 + .6, H - .2), M['brass'], .01)

# Bookcases along the back wall, with procedurally sized books in one mesh per colour
CASE_X0, CASE_X1, CASE_Y = -3.1, 2.1, Y1 - .38
box('case_back', (CASE_X0, Y1 - .05, 0), (CASE_X1, Y1, 3.2), M['panel'])
box('case_top', (CASE_X0 - .05, CASE_Y - .04, 3.2), (CASE_X1 + .05, Y1, 3.3), M['walnut'], .02)
box('case_plinth', (CASE_X0, CASE_Y, 0), (CASE_X1, Y1, .12), M['walnut'], .01)
shelves = [.12, .62, 1.08, 1.52, 1.96, 2.4, 2.82]
for z in shelves:
    box('shelf', (CASE_X0, CASE_Y, z - .03), (CASE_X1, Y1, z), M['walnut'], .005)
bays = [CASE_X0 + i * (CASE_X1 - CASE_X0) / 6 for i in range(7)]
for x in bays:
    box('upright', (x - .03, CASE_Y - .02, 0), (x + .03, Y1, 3.2), M['walnut'], .008)

book_bms = [bmesh.new() for _ in BOOKS]
book_count = 0
for b0, b1 in zip(bays, bays[1:]):
    for s0, s1 in zip(shelves, shelves[1:] + [3.2]):
        x = b0 + .035
        while x < b1 - .07:
            if rng.random() < .05:          # gaps and the odd leaning volume
                x += rng.uniform(.06, .2)
                continue
            w = rng.uniform(.025, .07)
            h = min(rng.uniform(.18, .34), s1 - s0 - .04)
            d = rng.uniform(.15, .24)
            bm = book_bms[rng.randrange(len(BOOKS))]
            front = CASE_Y + rng.uniform(.0, .04)
            geom = bmesh.ops.create_cube(bm, size=1)['verts']
            for v in geom:
                v.co = Vector((x + w / 2 + v.co.x * w, front + d / 2 + v.co.y * d, s0 + h / 2 + v.co.z * h))
            x += w + rng.uniform(.0, .006)
            book_count += 1
for i, bm in enumerate(book_bms):
    mesh = bpy.data.meshes.new(f'books_{i}')
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f'books_{i}', mesh)
    obj.data.materials.append(BOOKS[i])
    mod = obj.modifiers.new('bevel', 'BEVEL')
    mod.width, mod.segments = .004, 2
    scene.collection.objects.link(obj)

# Rug
box('rug', (-2.0, -2.0, 0), (1.8, 1.6, .012), M['rug'], .004)

# Armchair: seat ~.42, arms ~.6 at x +-.3, back behind him at y ~.25
CH = M['leather']
box('chair_seat', (-.3, -.42, .25), (.3, .28, .42), CH, .05)
box('chair_base', (-.34, -.44, .06), (.34, .38, .26), CH, .03)
box('chair_arm_l', (.26, -.46, .25), (.42, .34, .58), CH, .06)
box('chair_arm_r', (-.42, -.46, .25), (-.26, .34, .58), CH, .06)
box('chair_back', (-.38, .24, .3), (.38, .42, 1.1), CH, .07)
for x in (-.36, .36):
    for y in (-.4, .34):
        cylinder('chair_leg', (x, y, .03), .025, .06, M['walnut'], 12, .02)
# Brass studs along the arm fronts
for x in (.34, -.34):
    for z in [.3 + i * .05 for i in range(6)]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.008, segments=8, ring_count=6, location=(x + (.085 if x > 0 else -.085), -.46, z))
        bpy.context.object.data.materials.append(M['brass'])

# Desk to his right (-x) with lamp, papers, an inkwell and an open book
DX0, DX1, DY0, DY1, DZ = -1.6, -.6, -.4, .5, .76
box('desk_top', (DX0, DY0, DZ - .04), (DX1, DY1, DZ), M['walnut'], .01)
box('desk_ped_l', (DX0 + .02, DY0 + .04, .05), (DX0 + .38, DY1 - .02, DZ - .04), M['walnut'], .01)
box('desk_ped_r', (DX1 - .38, DY0 + .04, .05), (DX1 - .02, DY1 - .02, DZ - .04), M['walnut'], .01)
for z in (.2, .42, .6):
    for x0 in (DX0 + .04, DX1 - .36):
        box('drawer', (x0, DY0 + .02, z - .08), (x0 + .32, DY0 + .05, z + .08), M['panel'], .008)
        cylinder('knob', (x0 + .16, DY0 + .015, z), .012, .02, M['brass'], 10).rotation_euler = (math.pi / 2, 0, 0)
box('blotter', (-1.35, -.25, DZ), (-.85, .15, DZ + .004), M['leather'])
for i in range(5):
    p = box('paper', (0, 0, 0), (.21, .29, .0015), M['paper'])
    p.location = (-1.1 + rng.uniform(-.12, .12), -.05 + rng.uniform(-.1, .1), DZ + .005 + i * .0016)
    p.rotation_euler.z = rng.uniform(-.3, .3)
cylinder('inkwell', (-1.42, .22, DZ + .03), .03, .06, M['ink'], 16)
box('open_book_l', (-1.5, -.32, DZ), (-1.33, -.08, DZ + .025), M['paper'], .01).rotation_euler.y = .06
box('open_book_r', (-1.33, -.32, DZ), (-1.16, -.08, DZ + .025), M['paper'], .01).rotation_euler.y = -.06

# Oil lamp at (-.75, .25): brass foot, font, glowing chimney, warm light
LX, LY = -.78, .25
cylinder('lamp_foot', (LX, LY, DZ + .015), .07, .03, M['brass'], 24, .05)
cylinder('lamp_stem', (LX, LY, DZ + .09), .02, .13, M['brass'], 16)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.07, location=(LX, LY, DZ + .2))
bpy.context.object.scale.z = .7
bpy.context.object.data.materials.append(M['brass'])
bpy.ops.object.shade_smooth()
cylinder('lamp_chimney', (LX, LY, DZ + .33), .035, .2, M['chimney'], 24, .025)
lamp = bpy.data.lights.new('lamp', 'POINT')
lamp.energy, lamp.shadow_soft_size = 55, .04
lamp.color = (1.0, .62, .3)
lo = bpy.data.objects.new('lamp', lamp)
lo.location = (LX, LY, DZ + .33)
scene.collection.objects.link(lo)

# A low fire glow off-camera left, and a cool bounce so the shadows aren't black
for name, energy, loc, colour, size in [('fire_glow', 120, (-2.8, -1.6, .5), (1.0, .45, .18), .6),
                                        ('bounce', 25, (1.5, -2.5, 2.8), (.55, .65, 1.0), 2.0)]:
    l = bpy.data.lights.new(name, 'AREA')
    l.energy, l.color, l.size = energy, colour, size
    o = bpy.data.objects.new(name, l)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, 1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(o)

# Moonlight through the window
moon = bpy.data.lights.new('moon', 'SUN')
moon.energy, moon.color, moon.angle = 3.6, (.5, .65, 1.0), math.radians(1.5)
mo = bpy.data.objects.new('moon', moon)
mo.rotation_euler = (math.radians(76), 0, math.radians(100))  # in through the window, onto his left side
scene.collection.objects.link(mo)

world = bpy.data.worlds.new('night')
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (.012, .018, .035, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 1.0
scene.world = world

# Camera: a slow push-in from his front-left toward the face
cam_data = bpy.data.cameras.new('shot')
cam_data.lens = 40
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 2.8
cam = bpy.data.objects.new('shot', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
target = Vector((-.12, .05, .98))
focus = bpy.data.objects.new('focus', None)
focus.location = (-.006, -.06, 1.15)
scene.collection.objects.link(focus)
cam_data.dof.focus_object = focus
start, end = Vector((1.05, -2.45, 1.2)), Vector((.72, -1.75, 1.17))
for frame, pos in [(1, start), (120, end)]:
    cam.location = pos
    cam.rotation_euler = (target - pos).to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert('location', frame=frame)
    cam.keyframe_insert('rotation_euler', frame=frame)
scene.frame_start, scene.frame_end = 1, 120
scene.render.fps = 24
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = .6
scene.render.image_settings.file_format = 'PNG'

log.write('scene03_set_built', books=book_count, objects=len(scene.objects))


def setup(engine):
    if engine == 'eevee':
        scene.render.engine = 'BLENDER_EEVEE'
        e = scene.eevee
        e.taa_render_samples = 64
        if hasattr(e, 'use_raytracing'):
            e.use_raytracing = True
        if hasattr(e, 'use_shadows'):
            e.use_shadows = True
    else:
        scene.render.engine = 'CYCLES'
        c = scene.cycles
        c.device = 'CPU'
        c.samples = int(os.environ.get('SAMPLES', 128))
        c.use_adaptive_sampling = True
        c.adaptive_threshold = .02
        c.use_denoising = True
        c.denoiser = 'OPENIMAGEDENOISE'
        c.max_bounces = 6
        scene.render.threads_mode = 'AUTO'
        scene.render.use_persistent_data = True


def render(path):
    scene.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    return round(time.time() - t, 1)


if args[0] == 'time':
    scene.frame_set(60)
    for engine in os.environ.get('ENGINES', 'eevee cycles').split():
        setup(engine)
        seconds = render(os.path.join(OUT, f'scene03_still_{engine}.png'))
        print(f'TIMING {engine} {seconds} s', flush=True)
        log.write('scene03_frame_time', engine=engine, seconds_per_frame=seconds, resolution='1920x1080',
                  samples=scene.eevee.taa_render_samples if engine == 'eevee' else scene.cycles.samples, device='CPU')
elif args[0] == 'shot':
    engine, first, last = args[1], int(args[2]), int(args[3])
    scale = int(args[4]) if len(args) > 4 else 100
    setup(engine)
    scene.render.resolution_percentage = scale
    os.makedirs(os.path.join(OUT, f'scene03_{engine}'), exist_ok=True)
    t = time.time()
    for f in range(first, last + 1):
        scene.frame_set(f)
        render(os.path.join(OUT, f'scene03_{engine}', f'{f:04d}.png'))
        print(f'FRAME {f}', flush=True)
    log.write('scene03_shot', engine=engine, frames=last - first + 1, scale=scale, seconds=round(time.time() - t, 1))
