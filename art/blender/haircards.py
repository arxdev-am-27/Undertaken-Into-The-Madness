"""Hair cards grown on a MakeHuman scalp, for hair like the character sheets': medium length, wavy, tousled.

Roots are spread evenly over the scalp. Each strand starts along a combing field (a parting, a fringe brushed forward
and down, the sides down over the ears, the back to the collar), then bends under gravity and a per-strand wave, and
is kept outside the head by the nearest point on the body. Every strand becomes a tapered ribbon textured with a
strand atlas drawn here in numpy (alpha-tested in the game as glTF MASK). Two layers: wide inner cards that hide the
scalp, narrow outer locks that give the shape. CPU only."""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

COLUMNS = 4


def srgb(hex_colour):
    return np.array([int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def strand_texture(path, colours=('#0c0907', '#28201b', '#4e443c'), size=512, strands=200, seed=7, root_fade=0.0):
    """A 4-column atlas of strand clumps, root at the top of each column, as an RGBA PNG (sRGB)."""
    rng = np.random.default_rng(seed)
    dark, mid, light = (srgb(c) for c in colours)
    rgba = np.zeros((size, size, 4), np.float32)
    col_w = size // COLUMNS
    rows = np.arange(size)
    v = rows / size
    for k in range(COLUMNS):
        x0 = k * col_w
        alpha = np.zeros((size, col_w), np.float32)
        colour = np.zeros((size, col_w, 3), np.float32)
        for _ in range(strands):
            root = rng.uniform(.08, .92) * col_w
            end = rng.uniform(.55, 1.0) if k < 3 else rng.uniform(.35, .75)
            amp, freq, phase = rng.uniform(1, 3.5), rng.uniform(.6, 1.8), rng.uniform(0, 2 * math.pi)   # smoother (2026-11-16)
            centre = root + (col_w / 2 - root) * rng.uniform(.2, .7) * v + amp * np.sin(2 * math.pi * freq * v + phase)
            width = rng.uniform(1.8, 4.0) * np.clip(1 - .65 * v / end, .25, 1)
            alive = (v < end).astype(np.float32)
            shade = rng.uniform(0, 1) ** 1.4
            tone = dark + (mid - dark) * shade
            sheen = np.exp(-((v - rng.uniform(.25, .45)) / .08) ** 2)[:, None] * (light - mid) * rng.uniform(.2, .9)
            strand_rgb = (tone[None] * (.7 + .3 * np.clip(v / .2, 0, 1))[:, None]) + sheen
            for dx in range(-3, 4):
                xi = np.floor(centre).astype(int) + dx
                cover = np.clip(width / 2 + .5 - np.abs(xi + .5 - centre), 0, 1) * alive
                ok = (xi >= 0) & (xi < col_w)
                r, c = rows[ok], xi[ok]
                a = cover[ok]
                new = a > alpha[r, c] * .7
                colour[r[new], c[new]] = strand_rgb[ok][new]
                alpha[r, c] = np.maximum(alpha[r, c], a)
        root_band = np.clip(1 - v / .05, 0, 1)[:, None] * np.ones((1, col_w))   # the root end is solid: no gaps at the scalp
        root_band[:, :int(col_w * .06)] = 0
        root_band[:, -int(col_w * .06):] = 0
        alpha = np.maximum(alpha, root_band)
        if root_fade:   # roots fade in over the painted scalp instead of ending in a hard edge (no stair steps)
            t = np.clip(v / root_fade, 0, 1)
            alpha *= (t * t * (3 - 2 * t))[:, None]
        colour[root_band > alpha * .99] = dark
        rgba[:, x0:x0 + col_w, :3] = colour
        rgba[:, x0:x0 + col_w, 3] = alpha
    image = bpy.data.images.new(os.path.splitext(os.path.basename(path))[0], size, size, alpha=True)
    image.pixels.foreach_set(rgba[::-1].ravel())     # Blender's row 0 is the bottom
    image.filepath_raw = path
    image.file_format = 'PNG'
    image.save()
    return image


def scalp_points(body, hairline, count, seed, top_z=1.58, ear=(.082, 1.705)):
    """`count` points spread evenly (farthest-point) over the scalp: above the hairline [(y, z)], not on the ears.
    hairline may instead be a function of a face centre (Vector) returning True where hair roots, for patterns a
    front-to-back line can't draw (a balding crown)."""
    rng = np.random.default_rng(seed)
    mw = body.matrix_world
    mesh = bmesh.new()
    mesh.from_mesh(body.data)
    mesh.transform(mw)
    bmesh.ops.triangulate(mesh, faces=mesh.faces)
    if callable(hairline):
        rooted = hairline
    else:
        ys, zs = zip(*hairline)
        rooted = lambda c: c.z > np.interp(c.y, ys, zs) + .004
    tris, areas = [], []
    for f in mesh.faces:
        c = f.calc_center_median()
        if c.z > top_z and rooted(c) and not (abs(c.x) > ear[0] and c.z < ear[1]):
            tris.append([tuple(v.co) for v in f.verts])
            areas.append(f.calc_area())
    mesh.free()
    tris, areas = np.array(tris), np.array(areas)
    pick = rng.choice(len(tris), 40 * count, p=areas / areas.sum())
    a, b = rng.uniform(size=(2, len(pick)))
    flip = a + b > 1
    a[flip], b[flip] = 1 - a[flip], 1 - b[flip]
    t = tris[pick]
    candidates = t[:, 0] + (t[:, 1] - t[:, 0]) * a[:, None] + (t[:, 2] - t[:, 0]) * b[:, None]
    chosen = [int(rng.integers(len(candidates)))]
    distance = np.linalg.norm(candidates - candidates[chosen[0]], axis=1)
    for _ in range(count - 1):
        chosen.append(int(distance.argmax()))
        distance = np.minimum(distance, np.linalg.norm(candidates - candidates[chosen[-1]], axis=1))
    return candidates[chosen], float(areas.sum())


class Style:
    """Where the hair goes, in world metres, for a head facing -y."""
    centre = Vector((0, -.05, 1.70))
    part_x = .012                 # the parting, a little to his left
    lengths = {'front': .10, 'crown': .13, 'side': .095, 'back': .10}
    nape_z, side_z = 1.58, 1.615
    # How unruly: random turn at the root (radians), sideways wave, tips flicking out. Lowered on 2026-11-16 when the
    # owner asked for smoother hair (was .35, .22, .12).
    spread, wave, flick = .27, .14, .05
    gravity, hold = 1.0, 0.0      # pull down along the strand; how hard the comb keeps steering it (pomade)

    def comb(self, p):
        rel = p - self.centre
        s = max(-1.0, min(1.0, (p.x - self.part_x) / .018))   # a soft parting: strands right at it fall forward over it
        front = min(1.0, max(0.0, (-rel.y - .03) / .06))
        back = min(1.0, max(0.0, rel.y / .06))
        return Vector((s * (.9 - .2 * front + .35 * back), -.5 * front + .5 * back, -.35 - .5 * back))

    def length(self, p):
        rel = p - self.centre
        if rel.y < -.06:
            return self.lengths['front']
        if rel.y > .03:
            return self.lengths['back']
        return self.lengths['side'] if abs(p.x) > .055 else self.lengths['crown']

    def blocked(self, p, jitter):
        """True where hair must not hang: over the eyes and face, below the collar."""
        if p.y < -.06:
            ax = abs(p.x)
            limit = 1.718 if ax < .05 else 1.695 if ax < .068 else 1.655   # loose locks over the forehead, not a fringe
            if p.z < limit + jitter:
                return True
        return p.z < (self.nape_z if p.y > -.01 and abs(p.x) < .07 else self.side_z) + jitter


def grow(root, bvh, style, rng, offset, puff, length_scale, steps=22):
    """One strand from `root`: a list of (point, surface normal)."""
    loc, nrm, _, _ = bvh.find_nearest(root)
    direction = style.comb(root)
    direction -= nrm * direction.dot(nrm)
    direction.rotate(__import__('mathutils').Quaternion(nrm, rng.normal(0, style.spread)))
    direction.normalize()
    length = style.length(root) * length_scale * rng.uniform(.8, 1.2)
    step = length / steps
    amp, freq, phase = rng.uniform(.5, 1.1), rng.uniform(1.2, 2.6), rng.uniform(0, 2 * math.pi)
    jitter = rng.uniform(-.02, .012)
    p = root - nrm * .002                            # roots sink into the scalp, so card edges don't show
    points = [(p.copy(), nrm.copy())]
    for i in range(1, steps + 1):
        t = i / steps
        across = nrm.cross(direction).normalized()
        direction = direction + Vector((0, 0, -1)) * (.10 + .35 * t) * getattr(style, 'gravity', 1.0) + across * amp * style.wave * math.cos(2 * math.pi * freq * t + phase)
        hold = getattr(style, 'hold', 0.0)
        if hold:                                   # combed, pomaded hair keeps following the comb along its length
            combed = style.comb(p)
            direction += (combed - nrm * combed.dot(nrm)).normalized() * hold
        if t > .75:
            direction += nrm * style.flick                     # tips flick out: tousled, not combed flat
        direction.normalize()
        p = p + direction * step
        loc, nrm, _, _ = bvh.find_nearest(p)
        want = offset + puff * t
        out = (p - loc).dot(nrm)
        slack = getattr(style, 'slack', .012)
        if out > want + slack:                     # hair follows the skull rather than standing off it
            p = p - nrm * (out - want - slack) * .6
            direction = (direction - nrm * max(0.0, direction.dot(nrm)) * .5).normalized()
        elif out < want:
            p = p + nrm * (want - out)
            inward = direction.dot(nrm)
            if inward < 0:
                direction = (direction - nrm * inward).normalized()
        if style.blocked(p, jitter):
            break
        points.append((p.copy(), nrm.copy()))
    return points


def resample(points, segments):
    pts = np.array([tuple(p) for p, _ in points])
    nrms = np.array([tuple(n) for _, n in points])
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    at = np.linspace(0, arc[-1], segments + 1)
    out_p = np.column_stack([np.interp(at, arc, pts[:, k]) for k in range(3)])
    out_n = np.column_stack([np.interp(at, arc, nrms[:, k]) for k in range(3)])
    return out_p, out_n / np.linalg.norm(out_n, axis=1, keepdims=True)


def skull_hull(body, bottom=1.575):
    """The convex hull of the head above the jaw, without the face below the brow: hair falls over the ears and away
    from the neck as real hair does, instead of catching on every bump of the head mesh."""
    mw = body.matrix_world
    hull = bmesh.new()
    for v in body.data.vertices:
        p = mw @ v.co
        if p.z > bottom and abs(p.x) < .13 and not (p.z < 1.70 and p.y < -.10):
            hull.verts.new(p)
    bmesh.ops.convex_hull(hull, input=hull.verts)
    hull.normal_update()
    tree = BVHTree.FromBMesh(hull)
    hull.free()
    return tree


def build(name, body, rig, hairline, image, layers, style=None, seed=3, bone='head'):
    """Hair cards as one mesh bound to `bone`. layers: [{count, segments, offset, puff, width:(root, tip), length}]."""
    style = style or Style()
    rng = np.random.default_rng(seed)
    bvh = skull_hull(body)
    mesh = bmesh.new()
    uv = mesh.loops.layers.uv.new('UVMap')
    normals = []
    stats = []
    for li, layer in enumerate(layers):
        roots, area = scalp_points(body, hairline, layer['count'], seed + li)
        cards = 0
        for root in roots:
            points = grow(Vector(root), bvh, style, rng, layer['offset'], layer['puff'], layer['length'])
            if len(points) < 4:
                continue
            segments = layer['segments']
            pts, nrms = resample(points, segments)
            column = int(rng.integers(COLUMNS - 1)) if li == 0 else int(rng.integers(COLUMNS))
            u0, u1 = (column + .04) / COLUMNS, (column + .96) / COLUMNS
            w0, w1 = layer['width']
            w0 *= rng.uniform(.8, 1.2)
            verts = []
            for i in range(segments + 1):
                t = i / segments
                tangent = Vector(pts[min(i + 1, segments)] - pts[max(i - 1, 0)]).normalized()
                side = tangent.cross(Vector(nrms[i])).normalized()
                half = (w0 + (w1 - w0) * t) / 2
                centre = Vector(pts[i])
                outward = (centre - style.centre).normalized()
                pair = [mesh.verts.new(centre - side * half), mesh.verts.new(centre + side * half)]
                normals += [outward, outward]
                verts.append((pair, t))
            for i in range(segments):
                (a, ta), (b, tb) = verts[i], verts[i + 1]
                face = mesh.faces.new((a[0], a[1], b[1], b[0]))
                for loop, (u, v) in zip(face.loops, ((u0, 1 - ta), (u1, 1 - ta), (u1, 1 - tb), (u0, 1 - tb))):
                    loop[uv].uv = (u, v)
            cards += 1
        stats.append({'layer': li, 'roots': len(roots), 'cards': cards, 'scalp_m2': round(area, 4)})
    data = bpy.data.meshes.new(name)
    mesh.to_mesh(data)
    mesh.free()
    data.normals_split_custom_set_from_vertices([tuple(n) for n in normals])   # lit like a mass of hair, not flat cards
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    for poly in data.polygons:
        poly.use_smooth = True
    group = obj.vertex_groups.new(name=bone)
    group.add(list(range(len(data.vertices))), 1.0, 'REPLACE')
    modifier = obj.modifiers.new('rig', 'ARMATURE')
    modifier.object = rig
    material = bpy.data.materials.new(f'{name}_mat')
    material.use_nodes = True
    material.use_backface_culling = False
    material.surface_render_method = 'DITHERED'
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes['Principled BSDF']
    texture = nodes.new('ShaderNodeTexImage')
    texture.image = image
    links.new(texture.outputs['Color'], shader.inputs['Base Color'])
    links.new(texture.outputs['Alpha'], shader.inputs['Alpha'])
    shader.inputs['Roughness'].default_value = .75
    shader.inputs['Specular IOR Level'].default_value = .2
    data.materials.append(material)
    tris = sum(len(p.vertices) - 2 for p in data.polygons)
    return obj, {'layers': stats, 'tris': tris}
