"""Generic v2 stage 2: a 19th-century day outfit from MakeHuman's CC0 suit and shoes, after build_human_v2.py.
Usage: blender -b --python build_human_v2_outfit.py -- <name>. cast_v2/<name>.py's OUTFIT dict sets the coat length,
waistcoat, boots or shoes, watch chain and the materials; the defaults are the first hero's (build_anselm_v2_outfit.py)."""
import importlib
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
import outfit
from human import Log

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = sys.argv[sys.argv.index('--') + 1]
sys.path.insert(0, os.path.join(HERE, 'cast_v2'))
cfg = importlib.import_module(NAME)
DEFAULTS = {
    'hem': .40, 'flare': .32, 'belt': True, 'pockets': True, 'boots': True, 'watch_chain': False,
    'opening': [.15, .125, .098, .09, .082, .07, .058],   # coat_edge half-widths at z .40 .70 .95 1.10 1.25 1.40 1.50
    'materials': {
        'coat': ('Fabric030', (.27, .23, .19), dict(scale=5, roughness=1.1, normal=.8)),
        'trousers': ('Fabric031', (.22, .20, .18), dict(scale=5, normal=.6)),
        'shirt': ('Fabric001', (.92, .88, .80), dict(scale=4, normal=.5)),
        'waistcoat': ('Leather014', (.70, .53, .40), dict(scale=3, roughness=.9)),
        'cravat': ('Fabric001', (.36, .33, .28), dict(scale=6, normal=.6)),
        'boots': ('Leather033A', (.40, .35, .31), dict(scale=3, roughness=.85)),
    },
    'wear': {'coat': dict(scuff_amount=.25), 'waistcoat': dict(scuff=1.5, scuff_amount=.45, scale=5.0),
             'boots': dict(hem_z=.0, dirt_amount=.4, scuff_amount=.3)},
    'buttons': (.025, .018, .013),
}
OUT = {**DEFAULTS, **getattr(cfg, 'OUTFIT', {})}
OUT['materials'] = {**DEFAULTS['materials'], **getattr(cfg, 'OUTFIT', {}).get('materials', {})}
log = Log(f'{NAME}_v2')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, f'chr_{NAME}_v2_stage1.blend'))
O = bpy.data.objects
body, rig = O[f'{NAME}_body'], O[f'{NAME}_body.rig']
suit, shoes = O[f'{NAME}_body.male_elegantsuit01'], O[f'{NAME}_body.shoes01']

# 1. The suit is two loose parts: the jacket (with the shirt front and tie joined in) and the trousers.
mesh = bmesh.new()
mesh.from_mesh(suit.data)
mesh.faces.ensure_lookup_table()
lower = [f.index for f in mesh.faces if f.calc_center_median().z < .87]
mesh.free()
trousers = outfit.separate(suit, lower, f'{NAME}_trousers')
coat = suit
coat.name = coat.data.name = f'{NAME}_coat'

# 2. Within the jacket, UV islands by texture colour: dark wool is the coat, light is the shirt. The tie shares the
#    shirt front's island, so it isn't cut out: the waistcoat and cravat cover it.
image = next(n.image for n in coat.active_material.node_tree.nodes if n.type == 'TEX_IMAGE')
islands = outfit.island_colors(coat, image)
shirt_faces = [f for faces, colour, spread in islands if colour.mean() > .45 for f in faces]
shirt = outfit.separate(coat, shirt_faces, f'{NAME}_shirt')
log.write('split', source='male_elegantsuit01', method='loose parts, then UV islands by mean texture colour', islands=len(islands),
          coat_faces=len(coat.data.polygons), shirt_faces=len(shirt.data.polygons), trouser_faces=len(trousers.data.polygons),
          note='the tie is in the shirt-front island; left in place under the waistcoat and cravat')

# 3. The coat: the jacket hem dropped to mid-calf, flaring a little, as on the sheet.
HEM = OUT['hem']
hem_edges = outfit.extend_hem(coat, z_hem=.93, x_limit=.25, z_bottom=HEM, rings=6, flare=OUT['flare'], centre=(0, .01))
log.write('coat', method='extrude jacket hem in rings', hem_edges=hem_edges, hem_to=HEM, rings=6, flare=OUT['flare'], faces=len(coat.data.polygons))

# 4. Open the coat, as on the sheet: from the collar to the hem the fronts hang apart and the waistcoat shows. Faces
#    inside the opening go (only the outer layer: the trousers' waistband sits inside the jacket), the cut edge is
#    snapped to a clean line and turned in to give the cloth a thickness.
def coat_edge(z):
    """Half-width of the opening at height z: narrow under the collar, wider toward the hem."""
    return float(np.interp(z, [.40, .70, .95, 1.10, 1.25, 1.40, 1.50], OUT['opening']))


OPEN_TOP = 1.50
body_tree = outfit.world_bvh(body)
mesh = bmesh.new()
mesh.from_mesh(coat.data)
mesh.faces.ensure_lookup_table()
cut = []
for f in mesh.faces:
    c = f.calc_center_median()
    if c.z < OPEN_TOP and c.y < -.05 and abs(c.x) < coat_edge(c.z):
        # The suit jacket's fronts overlap and carry a closure strip; only the trousers' waistband hugs the body.
        hit, _, _, distance = body_tree.ray_cast(c, Vector((0, 1, 0)), .02)
        if not (.87 < c.z < .965 and hit is not None):
            cut.append(f)
bmesh.ops.delete(mesh, geom=cut, context='FACES')
edge_verts = outfit.boundary_verts(mesh, lambda co: co.y < -.05 and HEM + .005 < co.z < OPEN_TOP + .01 and abs(co.x) < coat_edge(co.z) + .03)
for v in edge_verts:
    v.co.x = math.copysign(coat_edge(v.co.z), v.co.x)
edges = [e for e in mesh.edges if e.is_boundary and all(v in set(edge_verts) for v in e.verts)]
turned = bmesh.ops.extrude_edge_only(mesh, edges=edges)
for v in [g for g in turned['geom'] if isinstance(g, bmesh.types.BMVert)]:
    v.co += Vector((math.copysign(-.004, v.co.x), .008, 0))     # the facing turns in behind the edge
mesh.to_mesh(coat.data)
mesh.free()
log.write('coat_open', method='delete front faces inside the opening except the trouser waistband (within 2 cm of the body, under the waistcoat point), snap the cut to the line, extrude the edge inward as the cloth thickness',
          removed_faces=len(cut), edge_verts=len(edge_verts), opening={z: round(coat_edge(z), 3) for z in (.4, .7, 1.0, 1.25, 1.5)})

mesh = bmesh.new()
mesh.from_mesh(coat.data)
inner = [f.index for f in mesh.faces if f.calc_center_median().y < -.05 and .87 < f.calc_center_median().z < .97
         and abs(f.calc_center_median().x) < coat_edge(f.calc_center_median().z) - .012]
mesh.free()
waistband = outfit.separate(coat, inner, f'{NAME}_waistband')
outfit.select_only(trousers)
waistband.select_set(True)
bpy.ops.object.join()
log.write('waistband', faces=len(inner), note='the suit trousers\' top, inside the jacket, now shows in the opening: moved to the trousers')

# Lapels: the fronts folded back from the collar to the break at z 1.24, a raised flap of the coat.
def lapel_width(z):
    return float(np.interp(z, [1.20, 1.26, 1.40, 1.46, 1.49], [0, .03, .066, .062, .05]))


mesh = bmesh.new()
mesh.from_mesh(coat.data)
lapel_faces = [f.index for f in mesh.faces if f.calc_center_median().y < -.05 and 1.20 < f.calc_center_median().z < 1.49
               and coat_edge(f.calc_center_median().z) < abs(f.calc_center_median().x) < coat_edge(f.calc_center_median().z) + lapel_width(f.calc_center_median().z)]
mesh.free()
def lapel_lift(co, normal):     # the fold stands off the coat at the opening and lies flat at the lapel's outer edge
    t = (abs(co.x) - coat_edge(co.z)) / max(lapel_width(co.z), .01)
    return .011 - .008 * min(1.0, max(0.0, t))


lapels = outfit.shell(coat, lapel_faces, lapel_lift, f'{NAME}_lapels')
mesh = bmesh.new()
mesh.from_mesh(lapels.data)
for v in outfit.boundary_verts(mesh, lambda co: abs(co.x) > coat_edge(co.z) + .008):
    v.co.x = math.copysign(coat_edge(v.co.z) + lapel_width(v.co.z), v.co.x)
mesh.to_mesh(lapels.data)
mesh.free()

# The back: a half-belt across the waist with two buttons, above the vent.
mesh = bmesh.new()
mesh.from_mesh(coat.data)
belt_faces = [f.index for f in mesh.faces if 1.035 < f.calc_center_median().z < 1.09 and abs(f.calc_center_median().x) < .105 and f.normal.y > .4] if OUT['belt'] else []
mesh.free()
belt = outfit.shell(coat, belt_faces, .005, f'{NAME}_belt') if belt_faces else None
if belt:
    mesh = bmesh.new()
    mesh.from_mesh(belt.data)
    for v in outfit.boundary_verts(mesh, lambda co: True):
        if abs(v.co.x) > .09:
            v.co.x = math.copysign(.105, v.co.x)
        else:
            v.co.z = 1.035 if v.co.z < 1.062 else 1.09
    mesh.to_mesh(belt.data)
    mesh.free()
outfit.select_only(coat)
for piece in (lapels, belt):
    if piece:
        piece.select_set(True)
bpy.ops.object.join()
log.write('coat_details', lapels_faces=len(lapel_faces), lapel='raised shell, 1.1 cm at the roll to 3 mm at the edge, break z 1.20, up to 6.6 cm wide', belt_faces=len(belt_faces), belt='half-belt z 1.035-1.09, |x|<.105')


def button(location, normal, radius, buttons):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=5, radius=radius, location=location + normal * radius * .3)
    obj = bpy.context.active_object
    obj.scale.z = .4
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(normal)
    buttons.append(obj)


tree = outfit.world_bvh(coat)
coat_flaps = []
for x in ((-.155, .155) if OUT['pockets'] else ()):           # hip pockets with flaps, as on the sheet's front and side views
    hit, normal = outfit.on_surface(tree, x, .93)
    if hit is None:
        continue
    bpy.ops.mesh.primitive_cube_add(size=1, location=hit + normal * .004)
    flap = bpy.context.active_object
    flap.scale = (.13, .045, .006)
    flap.rotation_mode = 'QUATERNION'
    flap.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(normal)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.bevel(offset=.003, segments=2)
    bpy.ops.object.mode_set(mode='OBJECT')
    coat_flaps.append(flap)
if coat_flaps:
    outfit.select_only(coat)
    for flap in coat_flaps:
        flap.select_set(True)
    bpy.ops.object.join()
log.write('coat_pockets', flaps=len(coat_flaps), size_m=[.13, .045], z=.93)
buttons = []
tree = outfit.world_bvh(coat)
for z in (1.215, 1.115, 1.015):         # on his left front, by the edge
    hit, normal = outfit.on_surface(tree, coat_edge(z) + .022, z)
    if hit:
        button(hit, normal, .0085, buttons)
for x in ((-.088, .088) if OUT['belt'] else ()):                 # on the belt
    hit, normal = outfit.on_surface(tree, x, 1.0625, from_back=True)
    if hit:
        button(hit, normal, .0085, buttons)

# 5. The waistcoat and shirt front, made from the torso (the suit's shirt is only a strip in the jacket's V; the open
#    coat shows much more). Single-breasted leather: a V neck, six buttons, pointed fronts, welt pockets with flaps.
#    Each vertex sits 1.2 cm off the body unless the coat is closer, so it never pokes through.
assert body.matrix_world.is_identity
mesh = bmesh.new()
mesh.from_mesh(shirt.data)
bmesh.ops.delete(mesh, geom=[f for f in mesh.faces if f.calc_center_median().z < 1.40 and abs(f.calc_center_median().x) < .2], context='FACES')
mesh.to_mesh(shirt.data)
mesh.free()
arm_groups = {g.index for g in body.vertex_groups if g.name.startswith(('upperarm', 'lowerarm', 'clavicle'))}


def torso_faces(z_low, z_high, half_width, max_normal_y):
    mesh = bmesh.new()
    mesh.from_mesh(body.data)
    layer = mesh.verts.layers.deform.verify()
    keep = []
    for f in mesh.faces:
        c = f.calc_center_median()
        arm = sum(w for v in f.verts for g, w in v[layer].items() if g in arm_groups) / len(f.verts)
        if z_low < c.z < z_high and abs(c.x) < half_width and f.normal.y < max_normal_y and arm < .3:
            keep.append(f.index)
    mesh.free()
    return keep


def neck_v(x):
    return min(1.47, 1.30 + 2.6 * abs(x))


def points(x):     # the waistcoat's hem: two points either side of the centre, higher at the sides
    return .955 - .055 * max(0.0, 1 - abs(abs(x) - .025) / .07)


coat_tree = outfit.world_bvh(coat)


def clear_of_coat(base, gap=.006, least=.004):
    def offset(co, normal):
        hit, _, _, distance = coat_tree.ray_cast(co, normal, base + gap)
        return base if hit is None else max(least, min(base, distance - gap))
    return offset


def trim(obj, keep_above, keep_below):
    """Deletes faces outside [keep_below(x), keep_above(x)] in z, then snaps the cut edges onto those lines."""
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    bmesh.ops.delete(mesh, geom=[f for f in mesh.faces if not keep_below(f.calc_center_median().x) < f.calc_center_median().z < keep_above(f.calc_center_median().x)], context='FACES')
    for v in outfit.boundary_verts(mesh, lambda co: co.y < -.02 and abs(co.x) < .15):
        top, bottom = keep_above(v.co.x), keep_below(v.co.x)
        if abs(v.co.z - top) < .03:
            v.co.z = top
        elif abs(v.co.z - bottom) < .03:
            v.co.z = bottom
    mesh.to_mesh(obj.data)
    mesh.free()


shirt_front = outfit.shell(body, [i for i in torso_faces(1.18, 1.49, .10, 0.0) if body.data.polygons[i].center.z > neck_v(body.data.polygons[i].center.x) - .025], .004, f'{NAME}_shirtfront')
waistcoat = outfit.shell(body, torso_faces(.86, 1.50, .19, .4), 0.0, f'{NAME}_waistcoat')
trim(waistcoat, neck_v, points)
mesh = bmesh.new()
mesh.from_mesh(waistcoat.data)
mesh.normal_update()
offset = clear_of_coat(.012, least=.007)   # always above the shirt front (4 mm)
for v in mesh.verts:
    v.co += v.normal * offset(v.co, v.normal)
mesh.to_mesh(waistcoat.data)
mesh.free()
# Leather the coat covers never shows, and pokes through where the coat lies close: it goes.
mesh = bmesh.new()
mesh.from_mesh(waistcoat.data)
hidden = []
for f in mesh.faces:
    c, n = f.calc_center_median(), f.normal
    if abs(c.x) > coat_edge(c.z) + .02 or c.y > -.06:
        hit, _, _, _ = coat_tree.ray_cast(c - n * .01, n, .06)
        if hit is not None:
            hidden.append(f)
bmesh.ops.delete(mesh, geom=hidden, context='FACES')
mesh.to_mesh(waistcoat.data)
mesh.free()
for obj in (shirt_front, waistcoat):
    for modifier in [m for m in obj.modifiers if m.type == 'MASK']:
        obj.modifiers.remove(modifier)

# The trousers' waistband under the waistcoat would show over its points: trim it to the hem.
mesh = bmesh.new()
mesh.from_mesh(trousers.data)
under = [f for f in mesh.faces if f.calc_center_median().z > max(.87, points(f.calc_center_median().x) - .008)
         and f.calc_center_median().y < -.04 and abs(f.calc_center_median().x) < .17]
bmesh.ops.delete(mesh, geom=under, context='FACES')
mesh.to_mesh(trousers.data)
mesh.free()
log.write('waistband_trim', faces=len(under))

# The suit trousers' front stops at z .87, so with the waistband trimmed the opening showed the inside of the coat
# below the waistcoat's points. A thin trouser front from the body fills it; the waistcoat (12 mm out) covers its top.
trouser_front = outfit.shell(body, torso_faces(.83, .99, .15, -.2), .006, f'{NAME}_trouserfront')
trim(trouser_front, lambda x: points(x) + .012, lambda x: .83)
for modifier in [m for m in trouser_front.modifiers if m.type == 'MASK']:
    trouser_front.modifiers.remove(modifier)
front_faces = len(trouser_front.data.polygons)
outfit.select_only(trousers)
trouser_front.select_set(True)
bpy.ops.object.join()
log.write('trouser_front', faces=front_faces, method='body shell 6 mm out, z .83 to 12 mm above the waistcoat hem, joined into the trousers',
          note='a black gap showed under the waistcoat points in the stage-3 review')

# The V's edge is a rolled collar; the flaps and the buttons sit on the leather.
vest_tree = outfit.world_bvh(waistcoat)
flaps = []
for x, z, w, h in ((-.068, .995, .042, .013), (.068, .995, .042, .013), (.066, 1.205, .036, .010)):
    hit, normal = outfit.on_surface(vest_tree, x, z)
    if hit is None:
        continue
    bpy.ops.mesh.primitive_cube_add(size=1, location=hit + normal * .002)
    flap = bpy.context.active_object
    flap.scale = (w, h, .003)
    flap.rotation_mode = 'QUATERNION'
    flap.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(normal)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    flaps.append(flap)
collar_faces = []
mesh = bmesh.new()
mesh.from_mesh(waistcoat.data)
for f in mesh.faces:
    c = f.calc_center_median()
    if c.y < -.05 and 0 < neck_v(c.x) - c.z < .016 and abs(c.x) < .075:
        collar_faces.append(f.index)
mesh.free()
roll = outfit.shell(waistcoat, collar_faces, .003, f'{NAME}_vest_collar')
outfit.select_only(waistcoat)
for piece in (roll, *flaps):
    piece.select_set(True)
bpy.ops.object.join()
for z in (1.285, 1.228, 1.171, 1.114, 1.057, 1.0):
    hit, normal = outfit.on_surface(vest_tree, .003, z)
    if hit:
        button(hit, normal, .0055, buttons)
outfit.select_only(buttons[0])
for b in buttons:
    b.select_set(True)
bpy.ops.object.join()
button_obj = bpy.context.active_object
button_obj.name = button_obj.data.name = f'{NAME}_buttons'
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
outfit.bind(button_obj, rig, 'spine_02')
log.write('waistcoat', method='torso faces of the body (arms excluded by weight), V neck z=1.30+2.6|x| and pointed hem snapped, offset 1.2 cm or 6 mm inside the coat by ray, rolled collar shell, 3 welt-pocket flaps, 6 buttons',
          faces=len(waistcoat.data.polygons), hidden_faces_removed=len(hidden), shirt_front_faces=len(shirt_front.data.polygons), buttons=len(buttons), pocket_flaps=len(flaps))

# 6. Cravat: a knot at the throat and two short ends over the waistcoat.
neck_centre, neck_rx, neck_ry = outfit.cross_section(shirt, 1.53, band=.01)
neck_rx, neck_ry = neck_rx + .006, neck_ry + .006
front = outfit.ray_y(shirt, 0.0, 1.475) or (neck_centre.y - neck_ry)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=.019, location=(0, front - .009, 1.476))
knot = bpy.context.active_object
knot.scale = (1.45, .6, .9)   # a loose, full knot
ends = []
for side in (-1, 1):
    y = min(filter(None, (outfit.ray_y(o, side * .014, 1.41) for o in (waistcoat, shirt_front, shirt))), default=front)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(side * .016, y - .007, 1.418))
    end = bpy.context.active_object
    end.scale = (.034, .006, .07)   # broad soft ends, tucked into the waistcoat
    end.rotation_euler = (-.12, side * -.16, 0)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.subdivide(number_cuts=2)
    bpy.ops.object.mode_set(mode='OBJECT')
    for v in end.data.vertices:   # taper toward the bottom, flare the tip
        if v.co.z < 0:
            v.co.x *= 1 + (-v.co.z) * .8
    ends.append(end)
outfit.select_only(knot)
for piece in ends:
    piece.select_set(True)
bpy.ops.object.join()
cravat = bpy.context.active_object
cravat.name = cravat.data.name = f'{NAME}_cravat'
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.object.shade_smooth()
outfit.bind(cravat, rig, 'neck_01')
log.write('cravat', method='squashed sphere knot, tapered boxes placed by raycast (a band round the neck read as a brace and was dropped)', neck_radius=[round(neck_rx, 3), round(neck_ry, 3)], faces=len(cravat.data.polygons))

# 7. Boots: a lofted shaft per leg, from the shoe's ankle to below the knee, snug round the trouser leg, which is
#    tucked in (the trouser faces inside are removed). shoes01 is the foot.
BOOT_TOP = .47
boot_parts = []
for side, name in (((1, 'l'), (-1, 'r')) if OUT['boots'] else ()):
    calf = rig.data.bones[f'calf_{name}']
    top, bottom = rig.matrix_world @ calf.head_local, rig.matrix_world @ calf.tail_local
    rings = []
    # (height, half-width across, half-depth front to back): ankle, calf swell, below the knee, the turned-out top
    for z, rx, ry in ((.10, .047, .056), (.16, .050, .058), (.25, .058, .066), (.33, .062, .070), (.40, .060, .067),
                      (BOOT_TOP - .015, .060, .066), (BOOT_TOP, .066, .072)):
        t = (top.z - z) / (top.z - bottom.z)
        centre = top.lerp(bottom, t)
        centre.z = z
        rings.append((centre + Vector((0, .006, 0)), rx, ry))
    shaft = outfit.loft(f'boot_{name}', rings, sides=14)
    outfit.bind_by_height(shaft, rig, [(.14, f'foot_{name}'), (.22, f'calf_{name}')])
    boot_parts.append(shaft)
boots = None
if boot_parts:
    mesh = bmesh.new()
    mesh.from_mesh(trousers.data)
    mesh.faces.ensure_lookup_table()
    bmesh.ops.delete(mesh, geom=[f for f in mesh.faces if f.calc_center_median().z < BOOT_TOP - .05], context='FACES')
    mesh.to_mesh(trousers.data)
    mesh.free()
    outfit.select_only(boot_parts[0])
    boot_parts[1].select_set(True)
    bpy.ops.object.join()
    boots = bpy.context.active_object
    boots.name = boots.data.name = f'{NAME}_boots'
log.write('boots', method='lofted shafts along the calf bone, fixed boot profile, top flared; trousers below z .42 removed; shoes01 for the foot',
          top=BOOT_TOP if boots else None, faces=len(boots.data.polygons) if boots else 0, shoes_only=boots is None)

# 8. Sleeve cuffs: the last 8 cm of each sleeve, pushed out, as a turned-back cuff.
mesh = bmesh.new()
mesh.from_mesh(coat.data)
cuff_faces = [f.index for f in mesh.faces if f.calc_center_median().z < 1.0 and abs(f.calc_center_median().x) > .25]
mesh.free()
cuffs = outfit.shell(coat, cuff_faces, .006, f'{NAME}_cuffs')
log.write('cuffs', faces=len(cuffs.data.polygons))

# 8b. A watch chain: a gold curve from the left waist pocket, sagging across to a waistcoat buttonhole.
chain = None
if OUT['watch_chain']:
    vest_tree = outfit.world_bvh(waistcoat)
    pts = []
    for t in np.linspace(0, 1, 16):
        x = -.068 + t * .066
        z = 1.03 + t * .09 - .035 * math.sin(math.pi * t)      # the sag
        hit, normal = outfit.on_surface(vest_tree, x, z)
        if hit:
            pts.append(hit + normal * .004)
    if len(pts) > 3:
        curve = bpy.data.curves.new(f'{NAME}_chain', 'CURVE')
        curve.dimensions, curve.bevel_depth, curve.bevel_resolution = '3D', .0026, 1
        spline = curve.splines.new('POLY')
        spline.points.add(len(pts) - 1)
        for p, co in zip(spline.points, pts):
            p.co = (*co, 1)
        chain = bpy.data.objects.new(f'{NAME}_chain', curve)
        bpy.context.collection.objects.link(chain)
        outfit.select_only(chain)
        bpy.ops.object.convert(target='MESH')
        chain = bpy.context.active_object
        outfit.bind(chain, rig, 'spine_02')
    log.write('watch_chain', points=len(pts), note='polyline on the waistcoat surface, 1.8 mm bevel, gold')

# 9. Materials: CC0 photo fabrics, box-projected, tinted toward the sheet's colours.
M = {key: outfit.photo_material(f'{NAME}_{key}', photo, tint=tint, **kw) for key, (photo, tint, kw) in OUT['materials'].items()}
outfit.add_wear(M['coat'], hem_z=HEM, **OUT['wear'].get('coat', {}))                # mud toward the hem, worn patches
for key in ('waistcoat', 'boots'):
    if key in OUT['wear']:
        outfit.add_wear(M[key], **OUT['wear'][key])
for obj, key in ((coat, 'coat'), (cuffs, 'coat'), (trousers, 'trousers'), (shirt, 'shirt'), (shirt_front, 'shirt'), (waistcoat, 'waistcoat'),
                 (cravat, 'cravat'), (boots, 'boots'), (shoes, 'boots')):
    if obj:
        outfit.set_material(obj, M[key])
horn = bpy.data.materials.new(f'{NAME}_buttons')
horn.use_nodes = True
bsdf = horn.node_tree.nodes['Principled BSDF']
bsdf.inputs['Base Color'].default_value = (*OUT['buttons'], 1)
bsdf.inputs['Roughness'].default_value = .45
outfit.set_material(button_obj, horn)
if chain:
    gold = bpy.data.materials.new(f'{NAME}_chain')
    gold.use_nodes = True
    g = gold.node_tree.nodes['Principled BSDF']
    g.inputs['Base Color'].default_value = (*OUT.get('chain', (.52, .36, .12)), 1)
    g.inputs['Metallic'].default_value, g.inputs['Roughness'].default_value = 1.0, .35
    outfit.set_material(chain, gold)
for obj in (coat, cuffs, trousers, shirt, shirt_front, waistcoat, boots, shoes):
    if not obj:
        continue
    outfit.select_only(obj)
    bpy.ops.object.shade_smooth()
log.write('materials', source='ambientCG CC0 1K', mapping='object-space box projection (baked to UVs in stage 3)',
          assets={k: m['photo'] for k, m in M.items()})

# 10. The body under the clothes goes: it never shows and pokes through when he moves.
removed = outfit.delete_hidden(body, ['Delete.male_elegantsuit01', 'Delete.shoes01'], keep=lambda co: co.z > 1.49)   # the suit's cut showed as teeth above the collar
log.write('hide_body', removed_verts=removed, body_verts=len(body.data.vertices))

rig.hide_set(True)
counts = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'}
log.write('triangles', per_object=counts, total=sum(counts.values()))
print('TRIS', counts, sum(counts.values()))
kit.review(f'chr_{NAME}_v2_dressed', .91, .97, {'front': 0, 'three_quarter': 35, 'side': 90, 'back': 180})
kit.review(f'chr_{NAME}_v2_dressed_bust', 1.45, .42, {'front': 0, 'three_quarter': 35}, size=(700, 700))
log.write('review', images=[f'review/chr_{NAME}_v2_dressed_*.png'], engine='EEVEE (CPU)')

kit.save_blend(f'chr_{NAME}_v2_stage2')
