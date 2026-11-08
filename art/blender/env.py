"""Environment building blocks: world-scale tiled geometry, tiling textures, Cycles lightmap baking."""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import mix, rgb


TEXTURE = 1024
BEVEL = .022
BEVEL_ANGLE = math.radians(35)
SMOOTH_ANGLE = math.radians(42)


def radians_between(a, b):
    return a.angle(b, 0.0)


class Env:
    """Collects quads per material into one mesh, plus simple `COL_` collision boxes and empties."""

    def __init__(self, materials):
        self.names = materials
        self.verts, self.faces, self.uvs, self.mats, self.tints = [], [], [], [], []
        self.colliders = []
        self.lamps = []
        self.tint = (1, 1, 1)
        self.bevel = BEVEL
        self.segments = 1

    def quad(self, material, a, b, c, d, uv, facing=None):
        points = [Vector(p) for p in (a, b, c, d)]
        corners = list(uv)
        if material == 'mat_glass' and 'mat_view' in self.names:
            # Indoors a window shows the street outside, not a dark pane.
            material = 'mat_view'
            low, high = min(c[0] for c in corners), max(c[0] for c in corners)
            corners = [((c[0] - low) / max(high - low, 1e-6), c[1]) for c in corners]
        elif material == 'mat_glass' and corners[0][0] >= .5:
            material = 'mat_glow'   # The two lit window cells stay bright; dark panes take the baked light.
        if facing is not None:
            normal = (points[1] - points[0]).cross(points[3] - points[0])
            if normal.length < 1e-9:
                normal = (points[2] - points[1]).cross(points[3] - points[1])
            if normal.dot(Vector(facing)) < 0:
                points.reverse()
                corners.reverse()
        base = len(self.verts)
        self.verts.extend(points)
        self.faces.append((base, base + 1, base + 2, base + 3))
        self.uvs.append(corners)
        self.mats.append(self.names.index(material))
        self.tints.extend([self.tint] * 4)

    def box(self, material, lo, hi, tile=1.0, faces='xXyYzZ', collide=False):
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        def t(u, v):
            return (u / tile, v / tile)
        if 'x' in faces:
            self.quad(material, (x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1), [t(y0, z0), t(y1, z0), t(y1, z1), t(y0, z1)], (-1, 0, 0))
        if 'X' in faces:
            self.quad(material, (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), [t(y0, z0), t(y1, z0), t(y1, z1), t(y0, z1)], (1, 0, 0))
        if 'y' in faces:
            self.quad(material, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), [t(x0, z0), t(x1, z0), t(x1, z1), t(x0, z1)], (0, -1, 0))
        if 'Y' in faces:
            self.quad(material, (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1), [t(x0, z0), t(x1, z0), t(x1, z1), t(x0, z1)], (0, 1, 0))
        if 'z' in faces:
            self.quad(material, (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), [t(x0, y0), t(x1, y0), t(x1, y1), t(x0, y1)], (0, 0, -1))
        if 'Z' in faces:
            self.quad(material, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), [t(x0, y0), t(x1, y0), t(x1, y1), t(x0, y1)], (0, 0, 1))
        if collide:
            self.collider(lo, hi)

    def collider(self, lo, hi):
        self.colliders.append((tuple(lo), tuple(hi)))

    def cylinder(self, material, a, b, radius_a, radius_b=None, sides=6, caps=True, tile=1.0):
        a, b = Vector(a), Vector(b)
        radius_b = radius_a if radius_b is None else radius_b
        # Anything thick enough to catch the eye gets more sides, so posts and barrels don't read as boxes.
        widest = max(radius_a, radius_b)
        sides = max(sides, 18) if widest > .2 else max(sides, 12) if widest > .06 else max(sides, 8) if widest > .02 else sides
        axis = (b - a).normalized()
        side = axis.orthogonal().normalized()
        other = axis.cross(side)
        ring = lambda c, r: [c + (side * math.cos(math.tau * i / sides) + other * math.sin(math.tau * i / sides)) * r for i in range(sides)]
        ra, rb = ring(a, radius_a), ring(b, radius_b)
        length = (b - a).length
        for i in range(sides):
            n = (i + 1) % sides
            mid = (ra[i] + rb[n]) / 2
            self.quad(material, ra[i], ra[n], rb[n], rb[i], [(i / sides / tile, 0), ((i + 1) / sides / tile, 0), ((i + 1) / sides / tile, length / tile), (i / sides / tile, length / tile)], mid - (a + b) / 2)
        if caps and sides > 2:
            for points, facing in ((rb, axis), (ra, -axis)):
                centre = sum(points, Vector()) / sides
                for i in range(sides):
                    self.quad(material, centre, points[i], points[(i + 1) % sides], centre, [(0, 0), (.1, 0), (.1, .1), (0, 0)], facing)

    def finish(self, name, materials):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        layer = mesh.uv_layers.new(name='UVMap')
        loop = 0
        for corners in self.uvs:
            for corner in corners:
                layer.data[loop].uv = corner
                loop += 1
        for material in materials:
            mesh.materials.append(material)
        mesh.polygons.foreach_set('material_index', self.mats)
        mesh.polygons.foreach_set('use_smooth', [False] * len(self.faces))
        attribute = mesh.color_attributes.new('Col', 'BYTE_COLOR', 'POINT')
        colours = np.ones(len(self.verts) * 4, dtype=np.float32)
        colours[0::4], colours[1::4], colours[2::4] = zip(*self.tints)
        attribute.data.foreach_set('color', colours)
        mesh.update()
        self.soften(mesh)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def soften(self, mesh):
        """Takes the box off everything: hard edges get a small bevel, and shallow angles shade smooth. It's all baked, so it costs triangles and nothing at runtime."""
        if self.bevel <= 0:
            return
        flat = {self.names.index(name) for name in self.names if name.startswith('mat_sign') or name in ('mat_glass', 'mat_glow', 'mat_view', 'mat_leaves', 'mat_bark')}
        soft = bmesh.new()
        soft.from_mesh(mesh)
        bmesh.ops.remove_doubles(soft, verts=soft.verts, dist=.0015)
        soft.edges.ensure_lookup_table()
        wanted = []
        for edge in soft.edges:
            if len(edge.link_faces) != 2 or edge.calc_length() < self.bevel * 2.5:
                continue
            a, b = edge.link_faces
            if a.material_index in flat or b.material_index in flat:
                continue
            if radians_between(a.normal, b.normal) > BEVEL_ANGLE:
                wanted.append(edge)
        if wanted:
            bmesh.ops.bevel(soft, geom=wanted, offset=self.bevel, offset_type='OFFSET', segments=self.segments, profile=.5, affect='EDGES', clamp_overlap=True, loop_slide=True, material=-1)
        soft.to_mesh(mesh)
        soft.free()
        mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
        mesh.set_sharp_from_angle(angle=SMOOTH_ANGLE)
        mesh.update()

    def collision_objects(self):
        result = []
        for i, (lo, hi) in enumerate(self.colliders):
            mesh = bpy.data.meshes.new(f'COL_{i}')
            x0, y0, z0 = lo
            x1, y1, z1 = hi
            corners = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
            mesh.from_pydata(corners, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
            obj = bpy.data.objects.new(f'COL_{i}', mesh)
            bpy.context.scene.collection.objects.link(obj)
            result.append(obj)
        return result


def lamp_empties(e):
    """Where the lamps are, for the game's halos."""
    return [empty(f'LAMP_{i}', tuple(point)) for i, point in enumerate(e.lamps)]


def empty(name, location, yaw=0.0):
    obj = bpy.data.objects.new(name, None)
    obj.location = location
    obj.rotation_euler = (0, 0, yaw)
    bpy.context.scene.collection.objects.link(obj)
    return obj


class Facade:
    """A street-facing wall. Coordinates are s along the wall, z up, d into the building. Works on either side of the road."""

    def __init__(self, env, x, y0, y1, side, material, tile):
        self.env, self.x, self.y0, self.y1, self.side, self.material, self.tile = env, x, y0, y1, side, material, tile
        self.width = y1 - y0
        self.outward = (-side, 0, 0)

    def p(self, s, z, d=0.0):
        y = self.y1 - s if self.side > 0 else self.y0 + s
        return (self.x + self.side * d, y, z)

    def wall(self, z0, z1, openings):
        xs = sorted({0.0, self.width, *[o[0] for o in openings], *[o[1] for o in openings]})
        zs = sorted({z0, z1, *[v for o in openings for v in (o[2], o[3]) if z0 < v < z1]})
        t = self.tile
        for i in range(len(xs) - 1):
            for j in range(len(zs) - 1):
                a, b, c, d = xs[i], xs[i + 1], zs[j], zs[j + 1]
                if any(o[0] <= a and b <= o[1] and o[2] <= c and d <= o[3] for o in openings):
                    continue
                self.env.quad(self.material, self.p(a, c), self.p(b, c), self.p(b, d), self.p(a, d), [(a / t, c / t), (b / t, c / t), (b / t, d / t), (a / t, d / t)], self.outward)

    def block(self, material, s0, s1, z0, z1, d0, d1, tile=1.0):
        """A box in facade space, with its back face left off."""
        p = self.p
        e = self.env
        t = tile
        front = [p(s0, z0, d0), p(s1, z0, d0), p(s1, z1, d0), p(s0, z1, d0)]
        back = [p(s0, z0, d1), p(s1, z0, d1), p(s1, z1, d1), p(s0, z1, d1)]
        out = Vector(self.outward)
        along = Vector(p(1, 0)) - Vector(p(0, 0))
        e.quad(material, *front, [(s0 / t, z0 / t), (s1 / t, z0 / t), (s1 / t, z1 / t), (s0 / t, z1 / t)], out)
        depth = abs(d1 - d0)
        e.quad(material, front[3], front[2], back[2], back[3], [(s0 / t, 0), (s1 / t, 0), (s1 / t, depth / t), (s0 / t, depth / t)], (0, 0, 1))
        e.quad(material, front[0], front[1], back[1], back[0], [(s0 / t, 0), (s1 / t, 0), (s1 / t, depth / t), (s0 / t, depth / t)], (0, 0, -1))
        e.quad(material, front[0], front[3], back[3], back[0], [(z0 / t, 0), (z1 / t, 0), (z1 / t, depth / t), (z0 / t, depth / t)], -along)
        e.quad(material, front[1], front[2], back[2], back[1], [(z0 / t, 0), (z1 / t, 0), (z1 / t, depth / t), (z0 / t, depth / t)], along)

    def recess(self, material, o, depth):
        """Reveal faces around an opening."""
        s0, s1, z0, z1 = o
        p, e = self.p, self.env
        along = Vector(p(1, 0)) - Vector(p(0, 0))
        t = self.tile
        e.quad(material, p(s0, z0), p(s0, z1), p(s0, z1, depth), p(s0, z0, depth), [(0, z0 / t), (0, z1 / t), (depth / t, z1 / t), (depth / t, z0 / t)], along)
        e.quad(material, p(s1, z0), p(s1, z1), p(s1, z1, depth), p(s1, z0, depth), [(0, z0 / t), (0, z1 / t), (depth / t, z1 / t), (depth / t, z0 / t)], -along)
        e.quad(material, p(s0, z0), p(s1, z0), p(s1, z0, depth), p(s0, z0, depth), [(s0 / t, 0), (s1 / t, 0), (s1 / t, depth / t), (s0 / t, depth / t)], (0, 0, 1))
        e.quad(material, p(s0, z1), p(s1, z1), p(s1, z1, depth), p(s0, z1, depth), [(s0 / t, 0), (s1 / t, 0), (s1 / t, depth / t), (s0 / t, depth / t)], (0, 0, -1))

    def pane(self, material, o, depth, cell, cells=4):
        s0, s1, z0, z1 = o
        p = self.p
        u0, u1 = cell / cells, (cell + 1) / cells
        self.env.quad(material, p(s0, z0, depth), p(s1, z0, depth), p(s1, z1, depth), p(s0, z1, depth), [(u0, 0), (u1, 0), (u1, 1), (u0, 1)], self.outward)

    def window(self, o, cell, trim='mat_stone', frame='mat_wood', shutters=False, depth=.2):
        s0, s1, z0, z1 = o
        self.recess(self.material, o, depth)
        self.pane('mat_glass', o, depth, cell)
        self.block(trim, s0 - .09, s1 + .09, z0 - .07, z0, -.05, depth * .6, 1.0)
        self.block(trim, s0 - .12, s1 + .12, z1, z1 + .16, -.05, .02, 1.0)
        self.block(frame, s0 - .05, s0, z0, z1, -.02, .03, .6)
        self.block(frame, s1, s1 + .05, z0, z1, -.02, .03, .6)
        if shutters:
            w = (s1 - s0) * .46
            self.block(frame, s0 - w - .05, s0 - .05, z0, z1, -.03, .0, .6)
            self.block(frame, s1 + .05, s1 + w + .05, z0, z1, -.03, .0, .6)


def noise_tile(size, cells, seed, octaves=4):
    rng = np.random.default_rng(seed)
    total = np.zeros((size, size))
    amplitude, weight = 1.0, 0.0
    c = int(cells)
    for _ in range(octaves):
        grid = rng.random((c, c))
        coords = np.linspace(0, c, size, endpoint=False)
        i0 = coords.astype(int)
        f = coords - i0
        f = f * f * (3 - 2 * f)
        i1 = (i0 + 1) % c
        fx, fy = f[None, :], f[:, None]
        total += ((grid[i0][:, i0] * (1 - fx) + grid[i0][:, i1] * fx) * (1 - fy) + (grid[i1][:, i0] * (1 - fx) + grid[i1][:, i1] * fx) * fy) * amplitude
        weight += amplitude
        amplitude *= .5
        c = min(c * 2, size // 2)
    return total / weight


def voronoi_tile(size, cells, seed, jitter=.8):
    """Returns (edge distance 0..1, cell id noise 0..1) for a tiling cellular pattern."""
    rng = np.random.default_rng(seed)
    points = rng.random((cells, cells, 2)) * jitter + (1 - jitter) / 2
    shade = rng.random((cells, cells))
    coords = (np.arange(size) + .5) / size * cells
    gy, gx = np.meshgrid(coords, coords, indexing='ij')
    cy, cx = gy.astype(int), gx.astype(int)
    first, second = np.full((size, size), 9.0), np.full((size, size), 9.0)
    ids = np.zeros((size, size))
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ny, nx = (cy + dy) % cells, (cx + dx) % cells
            px = cx + dx + points[ny, nx, 0]
            py = cy + dy + points[ny, nx, 1]
            dist = np.hypot(gx - px, gy - py)
            nearer = dist < first
            second = np.where(nearer, first, np.minimum(second, dist))
            ids = np.where(nearer, shade[ny, nx], ids)
            first = np.where(nearer, dist, first)
    return np.clip(second - first, 0, 1), ids


# Where each surface's colour comes from in the owner's art: (image, crop). Textures keep their own pattern and take the art's colour and contrast.
LOCATIONS = os.path.join(kit.ART, 'reference', 'New Providence Locations')
KOVAR = os.path.join(LOCATIONS, 'Old Quarter', 'Kovar and Sons')
MATCHED = {
    'env_brick': (os.path.join(KOVAR, 'kovar_exterior.jpg'), (590, 120, 680, 250)),
    'env_cobble': (os.path.join(KOVAR, 'kovar_exterior.jpg'), (60, 560, 330, 740)),
    'env_flagstone': (os.path.join(KOVAR, 'kovar_exterior.jpg'), (1140, 610, 1330, 660)),
    'env_slate': (os.path.join(KOVAR, 'kovar_exterior.jpg'), (0, 25, 120, 80)),
    'env_stone': (os.path.join(KOVAR, 'kovar_exterior.jpg'), (1075, 40, 1115, 130)),
    'env_wood': (os.path.join(KOVAR, 'kovar_exterior.jpg'), (660, 560, 760, 610)),
    'env_boards': (os.path.join(KOVAR, 'kovar_attic_bedroom.jpg'), (480, 600, 820, 760)),
    'env_clapboard': (os.path.join(LOCATIONS, 'Merchants Row', 'merchants_row_street.jpg'), (400, 60, 470, 280)),
}

MATCHED_LEVEL = {'env_brick': .62, 'env_cobble': .7, 'env_flagstone': .7, 'env_wood': 1.35, 'env_boards': 1.6}

# Large plain walls show a texture's blotches, so these keep less of the crop's contrast.
MATCHED_CONTRAST = {'env_stone': .3, 'env_wood': .32, 'env_boards': .32}


def matched(name, pixels):
    """Carries the art's colour and contrast onto a texture, leaving its pattern alone."""
    if name not in MATCHED:
        return pixels
    path, (x0, y0, x1, y1) = MATCHED[name]
    image = bpy.data.images.load(path)
    w, h = image.size
    data = np.empty(w * h * 4, dtype=np.float32)
    image.pixels.foreach_get(data)
    bpy.data.images.remove(image)
    patch = data.reshape(h, w, 4)[::-1, :, :3][y0:y1, x0:x1].reshape(-1, 3)
    source = pixels.reshape(-1, 3)
    # Hue and contrast come from the art. Brightness stays near the texture's own, because every room's lighting was set against it.
    target = source.mean() * MATCHED_LEVEL.get(name, .85)
    gain = target / patch.mean()
    result = (pixels - source.mean(0)) * (patch.std(0) / np.maximum(source.std(0), 1e-3)) * gain * MATCHED_CONTRAST.get(name, .9) + patch.mean(0) * gain
    return np.clip(result, 0, 1)


def save_rgb(name, pixels):
    pixels = matched(name, pixels)
    size = pixels.shape[0]
    image = bpy.data.images.new(name, size, size, alpha=False)
    rgba = np.ones((size, size, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(pixels, 0, 1)[::-1]
    image.pixels.foreach_set(rgba.ravel())
    os.makedirs(kit.TEXTURES, exist_ok=True)
    image.filepath_raw = os.path.join(kit.TEXTURES, f'{name}.png')
    image.file_format = 'PNG'
    image.save()
    image.pack()
    return image


def brick(size=TEXTURE):
    courses, per = 16, 6
    h = size // courses
    w = size // per
    ys, xs = np.mgrid[0:size, 0:size]
    row = ys // h
    shift = (row % 2) * (w // 2)
    column = ((xs + shift) // w) % per
    rng = np.random.default_rng(4)
    tone = rng.random((courses + 1, per + 1))
    base = rgb('#7c5646')
    colour = base[None, None] * (.72 + tone[row, column] * .55)[..., None]
    colour = mix(colour, rgb('#3a2822'), (rng.random((courses + 1, per + 1)) > .86)[row, column].astype(float) * .7)
    colour = mix(colour, rgb('#73534a'), noise_tile(size, 40, 5, 2) * .25)
    gap_y = np.minimum(ys % h, h - ys % h)
    gap_x = np.minimum((xs + shift) % w, w - (xs + shift) % w)
    mortar = np.clip(2.6 - np.minimum(gap_y, gap_x), 0, 1)
    colour = mix(colour, rgb('#413c35'), mortar * .9)
    colour = mix(colour, colour * 1.18, np.clip(1 - gap_y / 4, 0, 1) * (ys % h > h / 2) * .6)
    soot = noise_tile(size, 5, 6)
    return mix(colour, rgb('#2a2422'), np.clip((soot - .52) * 2.2, 0, .32))


def clapboard(size=TEXTURE):
    boards = 10
    h = size // boards
    ys, xs = np.mgrid[0:size, 0:size]
    within = (ys % h) / h
    rng = np.random.default_rng(8)
    tone = rng.random(boards + 1)[ys // h]
    paint = np.broadcast_to(rgb('#8c9186'), (size, size, 3)) * (.88 + tone * .2)[..., None]
    grain = noise_tile(size, 16, 9, 3)
    paint = mix(paint, rgb('#4e4b43'), np.clip((grain - .55) * 3, 0, .35))
    peel = np.clip((noise_tile(size, 10, 10) - .68) * 12, 0, .85)
    paint = mix(paint, rgb('#4b3d2e'), peel)
    shade = (.62 + .55 * within)[..., None]
    paint = paint * shade
    return mix(paint, rgb('#16130f'), np.clip((.09 - within) * 18, 0, 1))


def slate(size=512):
    rows, per = 8, 8
    h = size // rows
    w = size // per
    ys, xs = np.mgrid[0:size, 0:size]
    row = ys // h
    shift = (row % 2) * (w // 2)
    column = ((xs + shift) // w) % per
    rng = np.random.default_rng(12)
    tone = rng.random((rows + 1, per + 1))
    colour = np.broadcast_to(rgb('#3b3f46'), (size, size, 3)) * (.68 + tone[row, column] * .55)[..., None]
    within = (ys % h) / h
    colour = colour * (.68 + .42 * within)[..., None]
    gap = np.minimum((xs + shift) % w, w - (xs + shift) % w)
    colour = mix(colour, rgb('#121316'), np.clip(2.4 - gap, 0, 1))
    colour = mix(colour, rgb('#121316'), np.clip((.05 - within) * 20, 0, 1))
    return mix(colour, rgb('#4d5245'), np.clip((noise_tile(size, 8, 13) - .62) * 4, 0, .35))


def cobble(size=TEXTURE):
    edge, ids = voronoi_tile(size, 17, 14)
    colour = np.broadcast_to(rgb('#565d56'), (size, size, 3)) * (.74 + ids * .46)[..., None]
    colour = mix(colour, rgb('#5c564c'), (ids > .86).astype(float) * .45)
    dome = np.clip(edge * 5, 0, 1)[..., None]
    colour = colour * (.68 + .42 * dome)
    colour = mix(colour, rgb('#1d1d19'), np.clip(1 - edge * 20, 0, 1))
    # Wet patches: darker stone with a thin cold shine along the crown of each cobble.
    wet = np.clip((noise_tile(size, 4, 15) - .46) * 4.5, 0, 1)
    colour = mix(colour, colour * .6 + rgb('#2f363e') * .28, wet * .85)
    return colour + (rgb('#8fa0ae') * (dome ** 8 * wet[..., None] * .16))


def flagstone(size=TEXTURE):
    rows, per = 3, 3
    h, w = size // rows, size // per
    ys, xs = np.mgrid[0:size, 0:size]
    row = ys // h
    shift = (row % 2) * (w // 3)
    column = ((xs + shift) // w) % per
    rng = np.random.default_rng(16)
    tone = rng.random((rows + 1, per + 1))
    colour = np.broadcast_to(rgb('#666a60'), (size, size, 3)) * (.78 + tone[row, column] * .38)[..., None]
    colour = mix(colour, rgb('#34332d'), np.clip((noise_tile(size, 14, 17, 5) - .54) * 2.5, 0, .35))
    gap = np.minimum(np.minimum(ys % h, h - ys % h), np.minimum((xs + shift) % w, w - (xs + shift) % w))
    return mix(colour, rgb('#191813'), np.clip(4 - gap, 0, 1))


def earth(size=512):
    """Churchyard ground: mud with worn patches of dead grass."""
    colour = np.broadcast_to(rgb('#3b3a2c'), (size, size, 3)).copy()
    colour = mix(colour, rgb('#454a30'), np.clip((noise_tile(size, 6, 41) - .46) * 4, 0, .8))
    colour = mix(colour, rgb('#2a2620'), np.clip((noise_tile(size, 11, 42) - .55) * 4, 0, .7))
    blades = np.clip((noise_tile(size, 90, 43, 2) - .55) * 6, 0, 1) * np.clip((noise_tile(size, 6, 41) - .42) * 5, 0, 1)
    return mix(colour, rgb('#5b5e3c'), blades * .5) * 1.5


def stone(size=256):
    colour = np.broadcast_to(rgb('#63625a'), (size, size, 3)).copy()
    colour = mix(colour, rgb('#3a3933'), np.clip((noise_tile(size, 7, 18, 5) - .52) * 2.2, 0, .45))
    return mix(colour, rgb('#7d7b6b'), np.clip((noise_tile(size, 30, 19, 3) - .62) * 4, 0, .22))


def wood(size=256):
    rough = noise_tile(size, 24, 20, 4)
    streak = rough[:, :1] * .75 + noise_tile(size, 5, 25, 4) * .25
    colour = mix(np.broadcast_to(rgb('#4a3626'), (size, size, 3)).copy(), rgb('#1f150e'), np.clip((.50 - streak) * 8, 0, .85))
    return mix(colour, rgb('#6f5540'), np.clip((streak - .52) * 7, 0, .7))


def wallpaper(size=TEXTURE):
    """Faded damask, water-stained, with paper lifting away from bare plaster."""
    ys, xs = np.mgrid[0:size, 0:size]
    u, v = xs / size * math.tau * 2, ys / size * math.tau * 2
    motif = np.sin(u) * np.sin(v) + .5 * np.sin(u * 2 + np.sin(v) * 1.5) * np.cos(v * 2)
    colour = mix(np.broadcast_to(rgb('#5a2f2a'), (size, size, 3)).copy(), rgb('#7a5b3e'), np.clip(motif * 1.6, 0, 1) * .7)
    colour = mix(colour, rgb('#322019'), np.clip((noise_tile(size, 5, 31) - .54) * 3, 0, .4))
    stain = np.repeat(noise_tile(size, 12, 32, 3)[:1, :], size, axis=0)
    colour = mix(colour, rgb('#2a1b14'), np.clip((stain - .58) * 6, 0, .5))
    lift = noise_tile(size, 7, 33, 5)
    peel = np.clip((lift - .70) * 16, 0, 1)
    colour = mix(colour, rgb('#8f8570'), peel)
    return mix(colour, rgb('#1b120d'), np.clip(1 - np.abs(lift - .70) * 90, 0, 1) * .6)


def floral(size=512):
    """Old rose-sprig paper gone grey-green, lifting in pale patches where the plaster shows."""
    rng = np.random.default_rng(1885)
    base = np.array([.34, .37, .31])
    image = np.ones((size, size, 3)) * base * (1 + .16 * noise_tile(size, 5, 31)[..., None])
    for row in range(8):
        for col in range(8):
            x = (col + (.5 if row % 2 else 0)) * size / 8
            y = row * size / 8
            for _ in range(6):
                px = int(x + rng.normal(0, size / 40)) % size
                py = int(y + rng.normal(0, size / 40)) % size
                r = int(rng.integers(3, 7))
                ink = np.array([.46, .30, .26]) if rng.random() < .4 else np.array([.20, .26, .19])
                yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
                mask = xx * xx + yy * yy <= r * r
                image[(py + yy) % size, (px + xx) % size] = np.where(mask[..., None], ink, image[(py + yy) % size, (px + xx) % size])
    peel = noise_tile(size, 6, 77) > .32
    image = np.where(peel[..., None], image * .45 + np.array([.42, .40, .34]) * .55, image)
    return np.clip(image, 0, 1)


def boards(size=TEXTURE):
    planks = 8
    w = size // planks
    ys, xs = np.mgrid[0:size, 0:size]
    plank = xs // w
    rng = np.random.default_rng(34)
    tone = rng.random(planks + 1)[plank]
    grain = noise_tile(size, 28, 35, 4)[:1, :] * .7 + noise_tile(size, 6, 36, 4) * .3
    colour = np.broadcast_to(rgb('#54402d'), (size, size, 3)) * (.7 + tone * .55)[..., None]
    colour = mix(colour, rgb('#241810'), np.clip((.5 - grain) * 5, 0, .6))
    colour = mix(colour, rgb('#120c08'), np.clip(3 - np.minimum(xs % w, w - xs % w), 0, 1))
    ends = ((ys + plank * 97) % size) < 3
    return mix(colour, rgb('#120c08'), ends.astype(float))


def rug(size=256):
    ys, xs = np.mgrid[0:size, 0:size] / size
    edge = np.minimum.reduce([xs, 1 - xs, ys, 1 - ys])
    colour = np.broadcast_to(rgb('#5a2320'), (size, size, 3)).copy()
    colour = mix(colour, rgb('#7a6a42'), ((edge > .06) & (edge < .09)).astype(float))
    colour = mix(colour, rgb('#2a1c26'), (edge < .06).astype(float) * .8)
    pattern = np.sin(xs * 60) * np.sin(ys * 60)
    colour = mix(colour, rgb('#7a3a2c'), (pattern > .45).astype(float) * .5)
    return mix(colour, rgb('#2c221c'), np.clip((noise_tile(size, 5, 37) - .46) * 3, 0, .7))


def iron(size=128):
    colour = np.broadcast_to(rgb('#1e2024'), (size, size, 3)).copy()
    return mix(colour, rgb('#4a3424'), np.clip((noise_tile(size, 8, 21) - .58) * 5, 0, .6))


def glass(size=512):
    """Four window cells across the texture: dark, curtained, gaslit, gaslit with a drawn blind."""
    cell = size // 4
    pixels = np.zeros((size, size, 3))
    for i, (top, bottom, curtain) in enumerate((('#2c363f', '#171c22', False), ('#2e3338', '#14181c', True), ('#f6d08a', '#c98d3f', False), ('#d3a260', '#8a5a2a', True))):
        v = np.linspace(0, 1, size)[:, None, None]
        block = rgb(top)[None, None] * (1 - v) + rgb(bottom)[None, None] * v
        block = np.repeat(block, cell, axis=1)
        block = block * (.86 + noise_tile(size, 6, 22 + i, 3)[:, :cell, None] * .3)
        if curtain:
            xs = np.linspace(0, 1, cell)
            folds = (np.sin(xs * 42) * .5 + .5)[None, :, None]
            drape = (np.abs(xs - .5) > .24)[None, :, None] * 1.0
            block = mix(block, block * (.45 + .3 * folds), drape[..., 0] * .9)
        pixels[:, i * cell:(i + 1) * cell] = block
    # Sashes and glazing bars, painted so every window costs one quad.
    bar = rgb('#16110d')
    ys, xs = np.mgrid[0:size, 0:size]
    within = (xs % cell) / cell
    pixels = mix(pixels, bar, (np.abs(within - .5) < .022).astype(float))
    for v in (.5, .26, .74):
        pixels = mix(pixels, bar, (np.abs(ys / size - v) < (.016 if v == .5 else .009)).astype(float))
    pixels = mix(pixels, bar, ((within < .05) | (within > .95) | (ys / size < .03) | (ys / size > .97)).astype(float))
    return pixels


def grass(size=512):
    """A kept lawn in late October: dark green going brown, with leaves fallen on it."""
    colour = np.broadcast_to(rgb('#2f3a22'), (size, size, 3)).copy()
    colour = mix(colour, rgb('#3e4a2a'), np.clip((noise_tile(size, 8, 81) - .45) * 3, 0, .7))
    blades = np.clip((noise_tile(size, 120, 82, 2) - .5) * 5, 0, 1)
    colour = mix(colour, rgb('#56603a'), blades * .45)
    fallen = np.clip((noise_tile(size, 40, 83, 2) - .72) * 9, 0, 1)
    return mix(colour, rgb('#7a5226'), fallen * .55) * 1.2


def hedge(size=256):
    """Clipped box hedge: small dark leaves, a little lighter on the tips."""
    colour = np.broadcast_to(rgb('#1d2a17'), (size, size, 3)).copy()
    colour = mix(colour, rgb('#33452a'), np.clip((noise_tile(size, 48, 84, 3) - .45) * 3, 0, .8))
    return mix(colour, rgb('#0e150c'), np.clip((noise_tile(size, 20, 85, 3) - .6) * 4, 0, .6)) * 1.3


def leaves(size=256):
    """Elm leaves turning: mostly yellow and rust, with gaps of shadow. Tinted per tree."""
    colour = np.broadcast_to(rgb('#8a6a2a'), (size, size, 3)).copy()
    colour = mix(colour, rgb('#a2541f'), np.clip((noise_tile(size, 12, 86, 3) - .5) * 3, 0, .7))
    colour = mix(colour, rgb('#c49a3a'), np.clip((noise_tile(size, 40, 87, 2) - .55) * 4, 0, .6))
    return mix(colour, rgb('#2a2014'), np.clip((noise_tile(size, 30, 88, 3) - .62) * 5, 0, .8))


def bark(size=256):
    """Furrowed elm bark, running up the trunk."""
    ys, xs = np.mgrid[0:size, 0:size]
    furrow = np.abs(np.sin(xs / size * math.tau * 9 + noise_tile(size, 6, 89, 3) * 5))
    colour = mix(np.broadcast_to(rgb('#4a4036'), (size, size, 3)).copy(), rgb('#1f1a15'), np.clip((.35 - furrow) * 3, 0, .8))
    return mix(colour, rgb('#6a5f50'), np.clip((noise_tile(size, 24, 90, 3) - .6) * 3, 0, .4))


def view_image():
    image = bpy.data.images.load(os.path.join(kit.TEXTURES, 'window_view.png'))
    image.pack()
    return image


def plain_material(name, image, double=False):
    material = kit.textured_material(name, image, roughness=.85)
    material.use_backface_culling = not double
    return material


def bake_lightmap(obj, name, size=1024, samples=96, exposure=1.0):
    """Bakes irradiance to a second UV set, `UVMap_LM`, and writes it as an sRGB image beside the exports."""
    scene = bpy.context.scene
    mesh = obj.data
    mesh.uv_layers.new(name='UVMap_LM')
    mesh.uv_layers.active_index = 1
    mesh.uv_layers[0].active_render = True
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    # Quads are built separately. Welding them makes each wall one island instead of hundreds.
    bpy.ops.mesh.remove_doubles(threshold=.0015)
    bpy.ops.mesh.select_all(action='SELECT')
    # A wide angle folds each bevel strip into the face beside it. On its own, a strip a couple of centimetres wide
    # gets less than a texel and a different colour from both neighbours, which flickers as a line along the edge.
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.004, area_weight=0, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode='OBJECT')

    target = bpy.data.images.new(f'{name}_raw', size, size, float_buffer=True, alpha=False)
    added = []
    for material in mesh.materials:
        node = material.node_tree.nodes.new('ShaderNodeTexImage')
        node.image = target
        material.node_tree.nodes.active = node
        added.append((material, node))

    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.bake.use_pass_direct = True
    scene.render.bake.use_pass_indirect = True
    scene.render.bake.use_pass_color = False
    scene.render.bake.margin = 12
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, uv_layer='UVMap_LM', use_clear=True, margin=12)

    for material, node in added:
        material.node_tree.nodes.remove(node)
    mesh.uv_layers.active_index = 0
    linear = np.empty(size * size * 4, dtype=np.float32)
    target.pixels.foreach_get(linear)
    linear = linear.reshape(size, size, 4)[..., :3]
    # Soften bake noise, then roll off highlights so the map stays in range for a mobile 8-bit texture.
    soft = sum(np.roll(np.roll(linear, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9
    keep = (linear.sum(axis=2, keepdims=True) > 0)
    linear = np.where(keep, soft, linear)
    # A little ambient keeps PS2-style shadows readable on a phone.
    linear = linear + np.array([.020, .025, .034])
    mapped = 1 - np.exp(-linear * exposure)
    encoded = np.where(mapped <= .0031308, mapped * 12.92, 1.055 * np.power(np.maximum(mapped, 1e-6), 1 / 2.4) - .055)
    output = bpy.data.images.new(name, size, size, alpha=False)
    rgba = np.ones((size, size, 4), dtype=np.float32)
    rgba[..., :3] = encoded
    output.pixels.foreach_set(rgba.ravel())
    path = os.path.join(kit.TEXTURES, f'{name}.png')
    output.filepath_raw = path
    output.file_format = 'PNG'
    output.save()
    output.pack()
    print('LIGHTMAP', path, 'mean', float(encoded.mean()))

    # glTF has no lightmap slot and drops UV sets no texture uses, so the map travels as the emissive
    # texture on UVMap_LM. The game moves it to the material's lightmap slot on load.
    for material in mesh.materials:
        nodes, links = material.node_tree.nodes, material.node_tree.links
        texture = nodes.new('ShaderNodeTexImage')
        texture.image = output
        coords = nodes.new('ShaderNodeUVMap')
        coords.uv_map = 'UVMap_LM'
        links.new(coords.outputs['UV'], texture.inputs['Vector'])
        shader = nodes['Principled BSDF']
        links.new(texture.outputs['Color'], shader.inputs['Emission Color'])
        shader.inputs['Emission Strength'].default_value = 1.0
