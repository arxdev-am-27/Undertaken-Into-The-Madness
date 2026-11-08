"""The Arx Labz logo sting: the logo, trapped in a test tube in the lab, slams the glass until it breaks out.

The logo comes from `logo_cutout.py`. Set ARX_LOGO to use another image with a transparent background.
Frames go to STING_OUT. Set STING_FRAMES to a list like 60,140 to render only those.
"""
import math
import os
import random

import bpy
from mathutils import Euler, Vector

OUT = os.environ.get('STING_OUT', '/tmp/sting')
LOGO = os.environ.get('ARX_LOGO', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'textures', 'arx_labz_logo_cut.png'))
SAMPLES = int(os.environ.get('STING_SAMPLES', 24))
WIDTH, HEIGHT = 960, 540
FPS = 24
TOTAL = 216
HITS = (52, 100, 148)
BREAK = HITS[-1]
TUBE_R, TUBE_H = .92, 4.2
rng = random.Random(1898)


def material(name, colour, roughness=.5, metallic=0.0, emit=None, strength=0.0, transmission=0.0, ior=1.45):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes['Principled BSDF']
    n.inputs['Base Color'].default_value = (*colour, 1)
    n.inputs['Roughness'].default_value = roughness
    n.inputs['Metallic'].default_value = metallic
    n.inputs['Transmission Weight'].default_value = transmission
    n.inputs['IOR'].default_value = ior
    if emit:
        n.inputs['Emission Color'].default_value = (*emit, 1)
        n.inputs['Emission Strength'].default_value = strength
    return m


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def lathe(name, profile, mat, segments=48):
    """Spins a profile of (radius, height) points around the vertical axis."""
    verts, faces = [], []
    for r, z in profile:
        for i in range(segments):
            a = math.tau * i / segments
            verts.append((math.cos(a) * r, math.sin(a) * r, z))
    for row in range(len(profile) - 1):
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((row * segments + i, row * segments + j, (row + 1) * segments + j, (row + 1) * segments + i))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.polygons.foreach_set('use_smooth', [True] * len(faces))
    mesh.update()
    mesh.materials.append(mat)
    return link(bpy.data.objects.new(name, mesh))


def box(name, size, location, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    obj.data.materials.append(mat)
    return obj


def text(name, body, size, location, mat, extrude=0.0, spacing=1.0):
    curve = bpy.data.curves.new(name, 'FONT')
    curve.body = body
    curve.size = size
    curve.extrude = extrude
    curve.bevel_depth = extrude * .25
    curve.align_x = 'CENTER'
    curve.align_y = 'CENTER'
    curve.space_character = spacing
    curve.materials.append(mat)
    obj = link(bpy.data.objects.new(name, curve))
    obj.location = location
    obj.rotation_euler = (math.pi / 2, 0, 0)
    return obj


def build_logo():
    """The real logo becomes a stack of cut-out layers, which reads as a solid slab. The stand-in is extruded type."""
    paint = material('mat_logo', (.02, .55, .75), .28, emit=(.05, .7, 1), strength=.5)
    if not os.path.exists(LOGO):
        return text('logo', 'ARX', 1.0, (0, 0, 0), paint, extrude=.09)
    image = bpy.data.images.load(LOGO)
    m = bpy.data.materials.new('mat_logo_image')
    m.use_nodes = True
    tree = m.node_tree
    bsdf = tree.nodes['Principled BSDF']
    node = tree.nodes.new('ShaderNodeTexImage')
    node.image = image
    tree.links.new(node.outputs['Color'], bsdf.inputs['Base Color'])
    tree.links.new(node.outputs['Alpha'], bsdf.inputs['Alpha'])
    tree.links.new(node.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 1.15
    m.blend_method = 'CLIP'
    aspect = image.size[0] / image.size[1]
    w = 2.1
    h = w / aspect
    root = bpy.data.objects.new('logo', None)
    link(root)
    for i in range(9):
        z = i * .018
        verts = [(-w / 2, -h / 2, z), (w / 2, -h / 2, z), (w / 2, h / 2, z), (-w / 2, h / 2, z)]
        mesh = bpy.data.meshes.new(f'logo_{i}')
        mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
        layer = mesh.uv_layers.new()
        for k, uv in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            layer.data[k].uv = uv
        mesh.materials.append(m)
        part = link(bpy.data.objects.new(f'logo_{i}', mesh))
        part.parent = root
    return root


def crack_lines(mat):
    """Three sets of jagged cracks that spread from where the logo strikes."""
    sets = []
    for hit, (start_angle, reach, count) in enumerate(((-.2, .9, 6), (.3, 1.3, 9), (-.1, 1.8, 14))):
        verts, edges = [], []
        centre_z = TUBE_H * .46
        for c in range(count):
            a = start_angle + c * math.tau / count
            angle = -math.pi / 2 + rng.uniform(-.1, .1)
            z = centre_z
            base = len(verts)
            verts.append(Vector((math.cos(angle) * (TUBE_R + .012), math.sin(angle) * (TUBE_R + .012), z)))
            steps = rng.randint(3, 6)
            for s in range(steps):
                angle += math.cos(a) * reach * rng.uniform(.5, 1.1) / steps / TUBE_R + rng.uniform(-.05, .05)
                z += math.sin(a) * reach * rng.uniform(.5, 1.1) / steps + rng.uniform(-.05, .05)
                verts.append(Vector((math.cos(angle) * (TUBE_R + .012), math.sin(angle) * (TUBE_R + .012), z)))
                edges.append((base + s, base + s + 1))
        mesh = bpy.data.meshes.new(f'crack_{hit}')
        mesh.from_pydata(verts, edges, [])
        curve = bpy.data.objects.new(f'crack_{hit}', mesh)
        link(curve)
        bpy.context.view_layer.objects.active = curve
        curve.select_set(True)
        bpy.ops.object.convert(target='CURVE')
        curve = bpy.context.object
        curve.data.bevel_depth = .007
        curve.data.materials.append(mat)
        curve.select_set(False)
        sets.append(curve)
    return sets


def shards(mat):
    """The tube's wall, already cut into pieces. Each flies its own arc once the glass goes."""
    pieces = []
    for i in range(110):
        angle = rng.uniform(0, math.tau)
        z = rng.uniform(.25, TUBE_H)
        size = rng.uniform(.12, .42)
        start = Vector((math.cos(angle) * TUBE_R, math.sin(angle) * TUBE_R, z))
        tangent = Vector((-math.sin(angle), math.cos(angle), 0))
        up = Vector((0, 0, 1))
        corners = [tangent * rng.uniform(-size, -size * .3) + up * rng.uniform(-size, size), tangent * rng.uniform(size * .3, size) + up * rng.uniform(-size, 0), tangent * rng.uniform(-size * .3, size * .5) + up * rng.uniform(size * .4, size)]
        mesh = bpy.data.meshes.new(f'shard_{i}')
        thick = Vector((math.cos(angle), math.sin(angle), 0)) * .03
        verts = [tuple(c) for c in corners] + [tuple(c + thick) for c in corners]
        mesh.from_pydata(verts, [], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)])
        mesh.materials.append(mat)
        obj = link(bpy.data.objects.new(f'shard_{i}', mesh))
        obj.location = start
        outward = Vector((math.cos(angle), math.sin(angle), rng.uniform(.0, .6)))
        # Most of the glass comes at the camera, since that's where the logo is going.
        outward.y -= rng.uniform(.3, 1.4)
        pieces.append((obj, start, outward * rng.uniform(3.5, 8), Euler((rng.uniform(-9, 9), rng.uniform(-9, 9), rng.uniform(-9, 9)))))
    return pieces


def scene_setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 24
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 94
    scene.view_settings.view_transform = 'Standard'   # The default tone curve dulls the logo's neon.
    world = bpy.data.worlds.new('lab')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.008, .012, .016, 1)
    scene.world = world
    return scene


def lamp(kind, location, energy, colour, size=1.0, aim=None):
    data = bpy.data.lights.new(f'lamp_{len(bpy.data.lights)}', kind)
    data.energy = energy
    data.color = colour
    if kind == 'AREA':
        data.size = size
    else:
        data.shadow_soft_size = size
    obj = link(bpy.data.objects.new(data.name, data))
    obj.location = location
    # Lights do their work unseen: a point light would otherwise show up as a white ball.
    obj.visible_camera = False
    obj.visible_transmission = False
    obj.visible_glossy = False
    if aim:
        obj.rotation_euler = (Vector(aim) - Vector(location)).to_track_quat('-Z', 'Y').to_euler()
    return obj


def main():
    scene = scene_setup()
    bench = box('bench', (16, 7, .4), (0, 0, -.2), material('mat_bench', (.035, .04, .045), .28, metallic=.4))
    wall = box('wall', (22, .3, 12), (0, 4.6, 4.8), material('mat_wall', (.05, .06, .07), .7))
    shelf = material('mat_shelf', (.06, .05, .045), .5)
    flask = material('mat_flask', (.3, .55, .5), .12, emit=(.1, .8, .55), strength=.35)
    for z in (2.4, 4.2):
        box(f'shelf_{z}', (15, .6, .1), (0, 4.2, z), shelf)
    for i in range(16):
        x = -6.8 + i * .92 + rng.uniform(-.2, .2)
        tall = rng.uniform(.4, 1.0)
        if abs(x) < 2.6:
            continue
        z = 2.45 if i % 2 else 4.25
        lathe(f'bottle_{i}', [(.0, z), (.26, z + .02), (.28, z + tall * .55), (.11, z + tall * .78), (.11, z + tall), (0, z + tall)], flask, 12).location = (x, 4.15, 0)

    glass = material('mat_glass', (.92, 1, .98), .02, transmission=1)
    profile = [(0, .10)] + [(math.sin(a) * TUBE_R, TUBE_R + .10 - math.cos(a) * TUBE_R) for a in [i * math.pi / 2 / 10 for i in range(1, 11)]] + [(TUBE_R, TUBE_H), (TUBE_R * 1.08, TUBE_H + .02), (TUBE_R * 1.08, TUBE_H + .08), (TUBE_R * .94, TUBE_H + .08), (TUBE_R * .94, TUBE_H)] + [(math.sin(a) * TUBE_R * .94, TUBE_R + .13 - math.cos(a) * TUBE_R * .94) for a in [i * math.pi / 2 / 10 for i in range(10, 0, -1)]] + [(0, .16)]
    tube = lathe('tube', profile, glass)
    fluid_mat = material('mat_fluid', (.2, .85, .75), .06, emit=(.03, .75, .6), strength=.42, transmission=.8, ior=1.33)
    level = TUBE_H * .8
    fluid = lathe('fluid', [(0, .17)] + [(math.sin(a) * TUBE_R * .92, TUBE_R + .15 - math.cos(a) * TUBE_R * .92) for a in [i * math.pi / 2 / 8 for i in range(1, 9)]] + [(TUBE_R * .92, level), (0, level)], fluid_mat)

    iron = material('mat_iron', (.08, .08, .09), .4, metallic=.9)
    box('stand_base', (2.4, 1.6, .12), (2.1, .6, .06), iron)
    lathe('stand_rod', [(.05, 0), (.05, 5.3), (0, 5.3)], iron, 10).location = (2.3, .6, 0)
    box('clamp_arm', (1.4, .08, .08), (1.65, .3, 3.7), iron)
    clamp = lathe('clamp', [(TUBE_R + .02, 3.62), (TUBE_R + .09, 3.62), (TUBE_R + .09, 3.78), (TUBE_R + .02, 3.78), (TUBE_R + .02, 3.62)], iron)

    logo = build_logo()
    cracks = crack_lines(material('mat_crack', (1, 1, 1), .3, emit=(.85, 1, 1), strength=2.2))
    pieces = shards(glass)

    bubble_mat = material('mat_bubble', (.8, 1, .95), .05, emit=(.4, 1, .85), strength=1.6)
    bubbles = []
    for i in range(26):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(.018, .05))
        b = bpy.context.object
        b.data.materials.append(bubble_mat)
        bubbles.append((b, rng.uniform(-.68, .68), rng.uniform(-.55, .55), rng.uniform(0, level), rng.uniform(.5, 1.1)))

    spray = []
    for i in range(46):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rng.uniform(.02, .07))
        b = bpy.context.object
        b.data.materials.append(fluid_mat)
        a = rng.uniform(0, math.tau)
        spray.append((b, Vector((math.cos(a) * .7, math.sin(a) * .7, rng.uniform(.8, 3))), Vector((math.cos(a) * rng.uniform(1, 5), -rng.uniform(1.5, 6), rng.uniform(0, 5)))))

    title_mat = material('mat_title', (.9, .95, 1), .4, emit=(.75, .95, 1), strength=0)
    # The logo says ARX, so the line under it doesn't repeat it.
    title = text('title', 'LABZ PRODUCTION 2026', .2, (0, -2.6, .78), title_mat, extrude=.012, spacing=1.25)

    lamp('AREA', (0, -2, 7), 180, (.8, .95, 1), 5, (0, 0, 2))
    lamp('POINT', (-4, -3, 3), 60, (.4, .8, 1), .4)
    lamp('AREA', (0, 3.6, 5.8), 70, (.3, .5, .6), 12, (0, 4.5, 3))
    glow = lamp('POINT', (0, 0, 1.6), 180, (.1, 1, .8), .9)
    flash = lamp('POINT', (0, -1.2, 2), 0, (.7, 1, 1), .6)

    camera_data = bpy.data.cameras.new('camera')
    camera_data.lens = 42
    camera = link(bpy.data.objects.new('camera', camera_data))
    scene.camera = camera

    os.makedirs(OUT, exist_ok=True)
    wanted = [int(x) for x in os.environ['STING_FRAMES'].split(',')] if os.environ.get('STING_FRAMES') else range(TOTAL)

    def ease(x):
        x = max(0.0, min(1.0, x))
        return x * x * (3 - 2 * x)

    for frame in wanted:
        t = frame / FPS
        shake = 0.0
        slam = 0.0
        for hit in HITS:
            age = frame - hit
            if 0 <= age < 14:
                shake = max(shake, math.exp(-age * .32) * (.05 + .035 * HITS.index(hit)))
            # Back up, then lunge at the glass.
            if -14 <= age < 0:
                slam = min(slam, .42 * ease((age + 14) / 10))
            elif 0 <= age < 3:
                slam = -.72
            elif 3 <= age < 16:
                slam = -.72 * (1 - ease((age - 3) / 13))
        broken = frame >= BREAK
        wobble = (math.sin(frame * 3.1), math.cos(frame * 2.3))

        for obj in (tube, fluid, clamp):
            obj.location = (wobble[0] * shake, 0, wobble[1] * shake * .4)
            obj.hide_render = broken and obj is not clamp
        for i, crack in enumerate(cracks):
            crack.hide_render = broken or frame < HITS[i]
            crack.location = tube.location

        age = frame - BREAK
        if not broken:
            logo.location = (math.sin(t * 1.1) * .10, -.12 + slam * .9 - .0, TUBE_H * .47 + math.sin(t * 1.7) * .1)
            logo.rotation_euler = (math.pi / 2 + slam * .32 + math.sin(t * 1.3) * .07, math.sin(t * .9) * .1, math.sin(t * .8) * .22 + slam * .1)
            scale = .68
        else:
            burst = ease(age / 14)
            settle = ease((age - 10) / 26)
            logo.location = (0, -1.4 - 1.0 * burst + .1 * settle, TUBE_H * .47 + .66 * settle + math.sin(t * 1.4) * .025)
            # It tumbles only a little: the logo is thin, and edge-on it would stop reading as the logo.
            logo.rotation_euler = (math.pi / 2 + (1 - settle) * -.38, 0, (1 - settle) * .5 * math.sin(age * .4))
            scale = .68 + .42 * burst
        logo.scale = (scale, scale, scale)

        for obj, start, velocity, spin in pieces:
            obj.hide_render = not broken
            if broken:
                s = age / FPS
                obj.location = Vector((start.x + velocity.x * s, start.y + velocity.y * s, max(.02, start.z + velocity.z * s - 4.9 * s * s)))
                obj.rotation_euler = (spin.x * s, spin.y * s, spin.z * s)
        for b, x, y, z, speed in bubbles:
            b.hide_render = broken
            b.location = (x + math.sin(t * 3 + z * 4) * .03, y, .3 + (z + t * speed) % (level - .35))
        for b, start, velocity in spray:
            b.hide_render = not broken or age > 34
            if broken:
                s = age / FPS
                b.location = (start.x + velocity.x * s, start.y + velocity.y * s, max(.03, start.z + velocity.z * s - 4.9 * s * s))

        glow.data.energy = (180 + 30 * math.sin(t * 7)) if not broken else 180 * (1 - ease(age / 22)) + 30
        flash.data.energy = 4200 * math.exp(-max(0, age) * .3) if broken else 0
        cue = ease((frame - 172) / 16)
        title_mat.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = cue * 3.6
        title.hide_render = cue <= 0

        push = ease((frame - BREAK + 8) / 30)
        camera.location = (math.sin(t * .35) * .22 + wobble[0] * shake * .5, -9.4 + 1.1 * ease(t / 6) - .9 * push, 2.15 + wobble[1] * shake * .5)
        camera.rotation_euler = (Vector((0, 0, 2.05)) - camera.location).to_track_quat('-Z', 'Y').to_euler()

        scene.render.filepath = os.path.join(OUT, f'{frame:04d}.jpg')
        bpy.ops.render.render(write_still=True)


main()
