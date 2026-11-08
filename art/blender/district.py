"""What every outdoor district shares: materials from the owner's art, a dusk sky, gas or electric lamps, a bake and an export."""
import os

import bpy

import env as E
import kit
from env import empty  # noqa: F401  (district scripts take it from here)


def materials_for(names):
    made = {'mat_brick': E.brick, 'mat_clapboard': E.clapboard, 'mat_slate': E.slate, 'mat_cobble': E.cobble, 'mat_flagstone': E.flagstone, 'mat_stone': E.stone, 'mat_plaster': E.stone, 'mat_wood': E.wood, 'mat_iron': E.iron, 'mat_glass': E.glass, 'mat_boards': E.boards, 'mat_paper': E.wallpaper, 'mat_floral': E.floral, 'mat_rug': E.rug, 'mat_cloth': lambda: E.rug() * .35, 'mat_grass': E.grass, 'mat_hedge': E.hedge, 'mat_leaves': E.leaves, 'mat_bark': E.bark}
    materials = []
    for name in names:
        if name == 'mat_view':
            image = E.view_image()
        elif name == 'mat_glow':
            image = bpy.data.images['env_glass']
        elif name in made:
            image = E.save_rgb(f'env_{name[4:]}', made[name]())
        else:
            image = bpy.data.images.load(os.path.join(kit.TEXTURES, f'{name[4:]}.png'))
            image.pack()
        materials.append(E.plain_material(name, image))
    return materials


def finish(e, name, names, lights, extras, sky=(.30, .36, .46), sky_strength=1.5, exposure=.95, size=2048, also=()):
    """`also` are further Envs joined into the same mesh, each softened by its own settings: far scenery can skip the bevel."""
    for other in also:
        e.colliders.extend(other.colliders)
        e.lamps.extend(other.lamps)
    extras = [*extras, *E.lamp_empties(e)]
    made = materials_for(names)
    obj = e.finish(name, made)
    for i, other in enumerate(also):
        part = other.finish(f'{name}_part{i}', made)
        bpy.ops.object.select_all(action='DESELECT')
        part.select_set(True)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.join()
    print('TRIS', name, sum(len(p.vertices) - 2 for p in obj.data.polygons), 'colliders', len(e.colliders), 'lights', len(lights))
    scene = bpy.context.scene
    world = bpy.data.worlds.new('dusk')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (*sky, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = sky_strength
    scene.world = world
    for i, (location, energy, colour) in enumerate(lights):
        data = bpy.data.lights.new(f'lamp_{i}', 'POINT')
        data.energy = energy * 7
        data.color = colour
        data.shadow_soft_size = .14
        light = bpy.data.objects.new(f'lamp_{i}', data)
        light.location = location
        scene.collection.objects.link(light)
    E.bake_lightmap(obj, f'lm_{name[4:]}', size=size, samples=int(os.environ.get('BAKE_SAMPLES', 64)), exposure=exposure)
    kit.export(obj, name, extra=e.collision_objects() + extras, baked=True)
    kit.save_blend(name)
