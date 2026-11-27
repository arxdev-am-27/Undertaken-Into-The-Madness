"""Generic v2 stage 2 for women's 1890s dresses, after build_human_v2.py (the men's suits are build_human_v2_outfit.py).
Usage: blender -b --python build_human_v2_dress.py -- <name>. cast_v2/<name>.py's DRESS dict sets the skirt, sleeves,
collar, apron, cap and the materials. MPFB has no long dresses, so every part is made here:

  bodice      the body's torso and arms (to the wrist) pushed out to sit on the skin; leg-of-mutton puff optional
  collar      a high standing collar from the neck faces; cuffs at the wrists; both white unless set
  skirt       a gored bell, fitted at the waist and hips to the body's own slices (not an ellipse, so nothing pokes
              through), opening to the hem with folds that deepen toward the floor and a turned-up hem
  apron/bib   panels over the skirt front and the bodice, with straps over the shoulders (maids, housekeeper)
  cap         a frilled maid's cap on the crown

Every part keeps the body's weights (the shells) or copies them from the nearest hip and thigh (the skirt). The parts
are named as the suit's so build_human_v2_export.py handles them unchanged: skirt = coat (its lower part goes to the
coat spring bones), bodice = waistcoat, collar+cuffs+cap = cuffs, apron = shirtfront. CPU only."""
import importlib
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector, kdtree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
import outfit
from human import Log

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = sys.argv[sys.argv.index('--') + 1]
sys.path.insert(0, os.path.join(HERE, 'cast_v2'))
cfg = importlib.import_module(NAME)

DEFAULTS = {
    'fit': .006,               # bodice off the skin
    'sleeve_puff': 0.0,        # leg-of-mutton: extra at the shoulder, gone by the elbow
    'collar_top': 1.545, 'collar': True, 'cuffs': True,
    'hem_z': .035, 'hem_rx': .30, 'hem_ry': .29, 'back': .035,   # the hem's half-widths and the extra length behind
    'gores': 14, 'folds': .05,
    'apron': None,             # {'bottom': z, 'half_angle': deg, 'bib': bool, 'bib_top': z, 'bib_half': m, 'straps': bool}
    'cap': False,
    'materials': {
        'coat': ('Fabric030', (.03, .028, .027), dict(scale=5, roughness=.9, normal=.5)),       # skirt
        'waistcoat': ('Fabric030', (.03, .028, .027), dict(scale=5, roughness=.9, normal=.5)),  # bodice
        'shirt': ('Fabric001', (.92, .90, .86), dict(scale=4, normal=.4)),                      # collar, cuffs, apron, cap
        'boots': ('Leather033A', (.03, .028, .026), dict(scale=3, roughness=.4)),
    },
    'wear': {'coat': dict(scuff_amount=.05, dirt_amount=.12)},
}
D = {**DEFAULTS, **getattr(cfg, 'DRESS', {})}
D['materials'] = {**DEFAULTS['materials'], **getattr(cfg, 'DRESS', {}).get('materials', {})}
log = Log(f'{NAME}_v2')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, f'chr_{NAME}_v2_stage1.blend'))
O = bpy.data.objects
body, rig = O[f'{NAME}_body'], O[f'{NAME}_body.rig']
shoes = O.get(f'{NAME}_body.shoes01')


def smooth(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# The body's vertices and the weights that pick its parts.
V = body.data.vertices
co = np.array([tuple(body.matrix_world @ v.co) for v in V])
group_of = {g.index: g.name for g in body.vertex_groups}
W = {}
for v in V:
    for g in v.groups:
        W.setdefault(group_of[g.group], np.zeros(len(V)))[v.index] = g.weight


def weight(*prefixes):
    out = np.zeros(len(V))
    for name, w in W.items():
        if name.startswith(prefixes):
            out += w
    return out


hand = weight('hand_', 'index_', 'middle_', 'ring_', 'pinky_', 'thumb_')
arm = weight('upperarm_', 'lowerarm_')
upper = weight('upperarm_')
head = weight('head', 'neck_')
legs = weight('thigh_', 'calf_', 'foot_', 'ball_')
torso = (arm < .1) & (hand < .1)
face_v = [list(p.vertices) for p in body.data.polygons]
face_c = np.array([co[f].mean(0) for f in face_v])


def face_mean(values):
    return np.array([values[f].mean() for f in face_v])


f_hand, f_arm, f_head = face_mean(hand), face_mean(arm), face_mean(head)


def slice_xy(z, band=.008, mask=torso):
    return co[(np.abs(co[:, 2] - z) < band) & mask]


# 1. The waist: the narrowest torso slice between z 1.00 and 1.20.
widths = [(np.ptp(slice_xy(z)[:, 0]), z) for z in np.arange(1.0, 1.20, .005) if len(slice_xy(z)) > 8]
WAIST = min(widths)[1]
HIP = WAIST - .17
log.write('dress_measure', waist_z=round(float(WAIST), 3), waist_width=round(float(min(widths)[0]), 3), hip_z=round(float(HIP), 3))

# 2. The collar (white): a standing band round the neck up to collar_top.
neck_base = 1.49
white, collar_faces = [], []
if D['collar']:
    neck_pts = slice_xy(D['collar_top'] - .03, mask=np.ones(len(V), bool))
    neck_c = neck_pts[:, :2].mean(0) if len(neck_pts) else np.array([0.0, -.01])
    collar_faces = [i for i, c in enumerate(face_c) if neck_base - .02 < c[2] < D['collar_top'] and f_hand[i] < .1
                    and math.hypot(c[0] - neck_c[0], c[1] - neck_c[1]) < D.get('collar_reach', .066)
                    and not (c[1] < -.02 and c[2] > D['collar_top'] - .03 and f_head[i] > .9)]
    white.append(outfit.shell(body, collar_faces, D['fit'] + .004, f'{NAME}_collar'))

# 3. The bodice: torso faces from just under the waist up to the collar (or the neck), and the arms to the wrist.
collar_set = set(collar_faces)
bodice_faces = [i for i, c in enumerate(face_c)
                if i not in collar_set and f_hand[i] < .3 and ((WAIST - .05 < c[2] < neck_base and f_head[i] < .5)
                    or (neck_base <= c[2] < D['collar_top'] and f_head[i] < .35) or (f_arm[i] > .5 and c[2] > .6))]
tree = kdtree.KDTree(len(V))
for i, p in enumerate(co):
    tree.insert(p, i)
tree.balance()
shoulder_z = float(np.percentile(co[upper > .5][:, 2], 95)) if (upper > .5).any() else 1.42
elbow_z = float(np.percentile(co[upper > .5][:, 2], 5)) if (upper > .5).any() else 1.12
offsets = D['fit'] + D['sleeve_puff'] * upper * smooth(elbow_z, shoulder_z - .02, co[:, 2]) * smooth(shoulder_z + .03, shoulder_z - .03, co[:, 2])


def bodice_offset(p, n):
    return float(offsets[tree.find(p)[1]])


bodice = outfit.shell(body, bodice_faces, bodice_offset, f'{NAME}_waistcoat')
log.write('bodice', faces=len(bodice_faces), fit=D['fit'], sleeve_puff=D['sleeve_puff'], shoulder_z=round(shoulder_z, 3), elbow_z=round(elbow_z, 3))

# 3b. Cuffs (white): the last 6 cm of sleeve.
if D['cuffs']:
    wrists = [(rig.matrix_world @ rig.data.bones[f'hand_{s}'].head_local) for s in 'lr']
    cuff_faces = [i for i, c in enumerate(face_c) if f_hand[i] < .3 and f_arm[i] > .3
                  and min((Vector(c) - w).length for w in wrists) < .065]
    white.append(outfit.shell(body, cuff_faces, D['fit'] + D['sleeve_puff'] * 0 + .005, f'{NAME}_cuffs_part'))

# 4. The skirt: rings from the waist to the hem. Down to the hips each ring follows the body's own slice (sector by
#    sector) plus a margin; below, it opens toward the hem ellipse, with gores folding deeper toward the floor.
SIDES = 96
angles = np.linspace(0, 2 * math.pi, SIDES, endpoint=False)
waist_slice = slice_xy(WAIST)
centre = np.array([(waist_slice[:, 0].max() + waist_slice[:, 0].min()) / 2, (waist_slice[:, 1].max() + waist_slice[:, 1].min()) / 2])


def body_profile(z, band=.012):
    pts = co[(np.abs(co[:, 2] - z) < band) & (hand < .1) & (arm < .1)]
    rel = pts[:, :2] - centre
    a = np.arctan2(rel[:, 1], rel[:, 0]) % (2 * math.pi)
    r = np.hypot(rel[:, 0], rel[:, 1])
    out = np.zeros(SIDES)
    for k, ang in enumerate(angles):
        d = np.abs((a - ang + math.pi) % (2 * math.pi) - math.pi)
        near = r[d < math.radians(7)]
        out[k] = near.max() if len(near) else np.nan
    good = ~np.isnan(out)
    out = np.interp(np.arange(SIDES), np.arange(SIDES)[good], out[good], period=SIDES)
    return np.convolve(np.concatenate([out[-2:], out, out[:2]]), np.ones(5) / 5, 'valid')   # a little smoothing


top_z = WAIST + .025
hip_profile = body_profile(HIP) + .022
ring_z = list(np.linspace(top_z, HIP, 7)) + list(HIP - (HIP - D['hem_z']) * np.linspace(0, 1, 26)[1:] ** 1.15)
hem_ellipse = 1 / np.sqrt((np.cos(angles) / D['hem_rx']) ** 2 + (np.sin(angles) / D['hem_ry']) ** 2)
rng = np.random.default_rng(7)
phase2 = rng.uniform(0, 2 * math.pi)
rings = []
for z in ring_z:
    if z >= HIP:
        t_up = (z - HIP) / (top_z - HIP)
        profile = body_profile(z) + .012 + .010 * (1 - t_up)
        shift = 0.0
    else:
        t = (HIP - z) / (HIP - D['hem_z'])
        profile = hip_profile + (hem_ellipse - hip_profile) * t ** 1.1
        shift = D['back'] * t                                   # fuller and longer behind
        fold = D['folds'] * t * (np.sin(D['gores'] * angles) + .4 * np.sin((D['gores'] + 5) * angles + phase2))
        profile = profile * (1 + fold)
    xs = centre[0] + np.cos(angles) * profile
    ys = centre[1] + np.sin(angles) * profile + shift * np.clip(np.sin(angles), 0, 1)
    zs = np.full(SIDES, z) - (shift * .5 * np.clip(np.sin(angles), 0, 1) if z < HIP else 0)   # the train dips a touch
    rings.append(np.column_stack([xs, ys, zs]))
# The turned-up hem: a ring 6 mm inside and 3 cm up, facing in, so the skirt has a thickness at the floor.
hem = rings[-1]
inner = hem.copy()
inner[:, :2] = centre + (hem[:, :2] - centre) * (1 - .006 / np.hypot(*(hem[:, :2] - centre).T))[:, None]
inner[:, 2] += .03
mesh = bmesh.new()
loops = [[mesh.verts.new(p) for p in ring] for ring in rings + [inner]]
for lower, upper_ in zip(loops[1:], loops):          # rings run top to bottom; faces wound to face outward
    for i in range(SIDES):
        j = (i + 1) % SIDES
        mesh.faces.new((upper_[i], upper_[j], lower[j], lower[i]))
mesh.normal_update()
skirt_data = bpy.data.meshes.new(f'{NAME}_coat')
mesh.to_mesh(skirt_data)
mesh.free()
skirt = O.new(f'{NAME}_coat', skirt_data)
bpy.context.collection.objects.link(skirt)
outfit.select_only(skirt)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')
# Weights: each skirt vertex takes the groups of the body vertex nearest a point pulled in to the hips and thighs.
for name in W:
    skirt.vertex_groups.new(name=name)
for v in skirt.data.vertices:
    p = np.array(v.co)
    q = Vector((centre[0] + (p[0] - centre[0]) * .55, centre[1] + (p[1] - centre[1]) * .55, max(p[2], .80)))
    i = tree.find(q)[1]
    for name, w in W.items():
        if w[i] > 0:
            skirt.vertex_groups[name].add([v.index], float(w[i]), 'REPLACE')
skirt.parent = rig
skirt.modifiers.new('rig', 'ARMATURE').object = rig
log.write('skirt', rings=len(rings), sides=SIDES, top_z=round(float(top_z), 3), hip_z=round(float(HIP), 3), hem_z=D['hem_z'],
          hem_half_widths=[D['hem_rx'], D['hem_ry']], back=D['back'], gores=D['gores'], folds=D['folds'],
          method='body-slice rings (96 sectors, max radius per 14 deg sector) + margin to the hips, then toward the hem ellipse; gores as two sine harmonics growing to the hem; turned-up hem ring; weights from the nearest hip/thigh body vertex')

# 5. Apron, bib and straps (white).
aprons = []
A = D['apron']
if A:
    half = math.radians(A.get('half_angle', 60))
    front = -math.pi / 2                                    # the body faces -y
    def in_front(p):
        a = math.atan2(p.y - centre[1], p.x - centre[0])
        return abs((a - front + math.pi) % (2 * math.pi) - math.pi) < half
    sk = skirt.data
    panel = [p.index for p in sk.polygons if p.center.z > A.get('bottom', .15) and p.center.z < WAIST + .01
             and in_front(p.center) and p.index < len(sk.polygons) - SIDES]
    aprons.append(outfit.shell(skirt, panel, .007, f'{NAME}_apron'))
    bd = bodice.data
    if A.get('bib'):
        bib = [p.index for p in bd.polygons if p.center.y < -.02 and abs(p.center.x) < A.get('bib_half', .075)
               and WAIST - .04 < p.center.z < A.get('bib_top', 1.36)]
        aprons.append(outfit.shell(bodice, bib, .004, f'{NAME}_bib'))
    if A.get('straps'):
        w0 = A.get('bib_half', .075)
        straps = [p.index for p in bd.polygons if w0 - .012 < abs(p.center.x) < w0 + A.get('strap_w', .035)
                  and p.center.z > A.get('bib_top', 1.36) - .02 and f_arm.mean() >= 0
                  and not (p.center.y > -.02 and p.center.z < 1.22)]
        aprons.append(outfit.shell(bodice, straps, .008, f'{NAME}_straps'))
    log.write('apron', panel_faces=len(panel), bib=bool(A.get('bib')), straps=bool(A.get('straps')), spec=A)

# 6. The cap: a frilled disc on the crown, bound to the head.
if D['cap']:
    C = D['cap'] if isinstance(D['cap'], dict) else {}
    cx, cy, cz = C.get('centre', (0.0, .015, 1.80))
    r0, n = C.get('radius', .062), 18
    mesh = bmesh.new()
    dome = C.get('dome', .018)
    top = mesh.verts.new((cx, cy, cz + dome))
    k = 64
    rim = []
    for i in range(k):
        a = 2 * math.pi * i / k
        r = r0 * (1 + .07 * math.sin(n * a))
        rim.append(mesh.verts.new((cx + r * math.cos(a), cy + r * math.sin(a) * .9, cz + .004 * math.sin(n * a))))
    mid = [mesh.verts.new((cx + .55 * (v.co.x - cx), cy + .55 * (v.co.y - cy), cz + dome * .7)) for v in rim]
    for i in range(k):
        j = (i + 1) % k
        mesh.faces.new((rim[i], rim[j], mid[j], mid[i]))
        mesh.faces.new((mid[i], mid[j], top))
    tilt = C.get('tilt_deg', -18)
    bmesh.ops.rotate(mesh, verts=mesh.verts, cent=(cx, cy, cz), matrix=__import__('mathutils').Matrix.Rotation(math.radians(tilt), 3, 'X'))
    mesh.normal_update()
    data = bpy.data.meshes.new(f'{NAME}_cap')
    mesh.to_mesh(data)
    mesh.free()
    cap = O.new(f'{NAME}_cap', data)
    bpy.context.collection.objects.link(cap)
    outfit.bind(cap, rig, 'head')
    white.append(cap)
    log.write('cap', centre=[cx, cy, cz], radius=r0, frills=n, tilt_deg=tilt)


def join(parts, name):
    parts = [p for p in parts if p]
    if not parts:
        return None
    outfit.select_only(parts[0])
    for p in parts[1:]:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = obj.data.name = name
    return obj


stockings = None
if D.get('stockings'):
    # Black stockings where the legs show under a mid-calf hem: the leg faces from the shoe to under the hem.
    leg_faces = [i for i, c in enumerate(face_c) if .06 < c[2] < D['hem_z'] + .08 and f_hand[i] < .1 and f_arm[i] < .1]
    stockings = outfit.shell(body, leg_faces, .0015, f'{NAME}_boots')
    covered_legs = set(leg_faces)
    log.write('stockings', faces=len(leg_faces))
cuffs = join(white, f'{NAME}_cuffs')
apron = join(aprons, f'{NAME}_shirtfront')

# 7. Materials: CC0 photo fabrics, box-projected, tinted to the sheet.
M = {key: outfit.photo_material(f'{NAME}_{key}', photo, tint=tint, **kw) for key, (photo, tint, kw) in D['materials'].items()}
outfit.add_wear(M['coat'], hem_z=D['hem_z'], **D['wear'].get('coat', {}))
for obj, key in ((skirt, 'coat'), (bodice, 'waistcoat'), (cuffs, 'shirt'), (apron, 'shirt'), (shoes, 'boots'), (stockings, 'stockings' if 'stockings' in M else 'boots')):
    if obj:
        outfit.set_material(obj, M[key])
        outfit.select_only(obj)
        bpy.ops.object.shade_smooth()
log.write('materials', source='ambientCG CC0 1K', assets={k: v[0] for k, v in D['materials'].items()})

# 8. The body under the dress goes: the torso and arms the bodice copies, the neck under the collar, and the legs
#    above the ankle (they never show under a floor-length skirt and would poke through it as she walks).
covered = set(bodice_faces) | {i for i, c in enumerate(face_c) if D['hem_z'] + .06 < c[2] < WAIST and f_hand[i] < .1 and f_arm[i] < .1}
covered |= set(collar_faces)
if stockings:
    covered |= covered_legs
mesh = bmesh.new()
mesh.from_mesh(body.data)
mesh.faces.ensure_lookup_table()
bmesh.ops.delete(mesh, geom=[mesh.faces[i] for i in covered], context='FACES')
mesh.to_mesh(body.data)
mesh.free()
log.write('hide_body', removed_faces=len(covered))

rig.hide_set(True)
counts = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH' and o.visible_get()}
log.write('triangles', per_object=counts, total=sum(counts.values()))
print('TRIS', counts, sum(counts.values()))
kit.review(f'chr_{NAME}_v2_dressed', .91, .97, {'front': 0, 'three_quarter': 35, 'side': 90, 'back': 180})
kit.review(f'chr_{NAME}_v2_dressed_bust', 1.45, .42, {'front': 0, 'three_quarter': 35}, size=(700, 700))
log.write('review', images=[f'review/chr_{NAME}_v2_dressed_*.png'], engine='EEVEE (CPU)')
kit.save_blend(f'chr_{NAME}_v2_stage2')
print('DRESS DONE', NAME)
