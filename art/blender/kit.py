"""Shared helpers for the asset build scripts: mesh lofting, texture painting, export, review renders."""
import math
import os

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
EXPORTS = os.path.join(ART, 'exports')
TEXTURES = os.path.join(HERE, 'textures')
REVIEW_DIR = os.environ.get('UNDERTAKEN_REVIEW_DIR', os.path.join(HERE, 'review'))


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def ellipse(cx, cy, z, rx, ry, count, power=2.0, start=math.pi, sweep=math.tau):
    """Superellipse ring at height z, counter-clockwise from above. Angle 0 points at -Y, the character's front."""
    points = []
    closed = abs(sweep - math.tau) < 1e-6
    steps = count if closed else count - 1
    for i in range(count):
        a = start + sweep * i / steps
        s, c = math.sin(a), math.cos(a)
        x = math.copysign(abs(s) ** (2 / power), s) * rx
        y = -math.copysign(abs(c) ** (2 / power), c) * ry
        points.append(Vector((cx + x, cy + y, z)))
    return points


def rings_along(path, radii, count, side=None):
    """Rings around a polyline. `radii` holds a radius, or (side, other) for a flattened section."""
    points = [Vector(p) for p in path]
    rings = []
    up = Vector(side) if side else None
    for i, p in enumerate(points):
        ahead = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
        t = ahead.normalized()
        s = (up if up else t.orthogonal()).copy()
        s = (s - t * s.dot(t)).normalized()
        up = s
        w = t.cross(s)
        r = radii[i]
        ra, rb = r if isinstance(r, (tuple, list)) else (r, r)
        rings.append([p + s * (ra * math.cos(math.tau * j / count)) + w * (rb * math.sin(math.tau * j / count)) for j in range(count)])
    return rings


class Builder:
    """Accumulates parts into one mesh, so a character is a single draw call."""

    def __init__(self):
        self.verts = []
        self.faces = []
        self.uvs = []
        self.flat = []
        self.tags = []
        self.tag = ''

    def _add_face(self, indices, uvs, flat):
        self.faces.append(tuple(indices))
        self.uvs.append(tuple(uvs))
        self.flat.append(flat)

    def loft(self, rings, rect=(0, 0, 1, 1), closed=True, cap_start=False, cap_end=False, flat=False, outward=True, us=None, vs=None, pad=0.006):
        """Skins rings of equal length into quads, with UVs filling `rect`. Closed parts are turned outward by signed volume."""
        rows, cols = len(rings), len(rings[0])
        base = len(self.verts)
        first_face = len(self.faces)
        for ring in rings:
            self.verts.extend(Vector(p) for p in ring)
        self.tags.extend([self.tag] * (rows * cols))

        def uv(ring_i, col):
            column = col / (cols if closed else cols - 1)
            row = ring_i / (rows - 1)
            if us:
                column = us[col % len(us)] if col < len(us) else 1.0
            if vs:
                row = vs[ring_i]
            u0, v0, u1, v1 = rect
            return (u0 + pad + (u1 - u0 - 2 * pad) * column, v0 + pad + (v1 - v0 - 2 * pad) * row)

        span = cols if closed else cols - 1
        for r in range(rows - 1):
            for c in range(span):
                n = (c + 1) % cols
                a, b = base + r * cols + c, base + r * cols + n
                d, e = base + (r + 1) * cols + c, base + (r + 1) * cols + n
                self._add_face((a, b, e, d), (uv(r, c), uv(r, c + 1), uv(r + 1, c + 1), uv(r + 1, c)), flat)

        for capped, r in ((cap_start, 0), (cap_end, rows - 1)):
            if not capped:
                continue
            centre = len(self.verts)
            self.verts.append(sum((Vector(p) for p in rings[r]), Vector()) / cols)
            self.tags.append(self.tag)
            mid = uv(r, cols // 2)
            for c in range(span):
                n = (c + 1) % cols
                a, b = base + r * cols + c, base + r * cols + n
                self._add_face((centre, b, a) if r == 0 else (centre, a, b), (mid, mid, mid), flat)

        if outward and closed:
            self._orient(first_face)

    def _orient(self, first_face):
        # Measured from the part's own centre, because open-ended tubes give a meaningless sign from the world origin.
        used = {i for face in self.faces[first_face:] for i in face}
        centre = sum((self.verts[i] for i in used), Vector()) / len(used)
        volume = 0.0
        for face in self.faces[first_face:]:
            a = self.verts[face[0]] - centre
            for i in range(1, len(face) - 1):
                volume += a.dot((self.verts[face[i]] - centre).cross(self.verts[face[i + 1]] - centre))
        if volume < 0:
            for i in range(first_face, len(self.faces)):
                self.faces[i] = self.faces[i][::-1]
                self.uvs[i] = self.uvs[i][::-1]

    def object(self, name, material, sharp_degrees=50):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        layer = mesh.uv_layers.new(name='UVMap')
        loop = 0
        for corners in self.uvs:
            for corner in corners:
                layer.data[loop].uv = corner
                loop += 1
        mesh.polygons.foreach_set('use_smooth', [not f for f in self.flat])
        mesh.set_sharp_from_angle(angle=math.radians(sharp_degrees))
        mesh.materials.append(material)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def tri_count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def vertex_shade(obj, reach=0.24, rays=40, floor=0.42):
    """Bakes ambient occlusion and a soft overhead light into vertex colours, the way PS2 models were lit."""
    mesh = obj.data
    tree = BVHTree.FromPolygons([tuple(v.co) for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons], epsilon=1e-6)
    golden = math.pi * (3 - math.sqrt(5))
    sphere = []
    for i in range(rays * 2):
        z = 1 - (i + .5) / rays
        radius = math.sqrt(max(0.0, 1 - z * z))
        sphere.append(Vector((math.cos(golden * i) * radius, math.sin(golden * i) * radius, z)))
    shade = []
    for vertex in mesh.vertices:
        normal = vertex.normal
        origin = vertex.co + normal * 0.002
        open_rays = total = 0.0
        for direction in sphere:
            weight = direction.dot(normal)
            if weight <= 0.05:
                continue
            total += weight
            hit, *_ = tree.ray_cast(origin, direction, reach)
            if hit is None:
                open_rays += weight
        occlusion = open_rays / total if total else 1.0
        overhead = 0.86 + 0.14 * normal.z
        shade.append(max(floor, occlusion ** .9) * overhead)
    attribute = mesh.color_attributes.new('Col', 'BYTE_COLOR', 'POINT')
    colours = np.ones(len(shade) * 4, dtype=np.float32)
    colours[0::4] = colours[1::4] = colours[2::4] = shade
    attribute.data.foreach_set('color', colours)
    mesh.color_attributes.active_color_index = 0
    return attribute


def show_vertex_shading(material):
    """Multiplies the base colour by the vertex colours for review renders. Export sees the plain material."""
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes['Principled BSDF']
    texture = next(n for n in nodes if n.type == 'TEX_IMAGE')
    attribute = nodes.new('ShaderNodeVertexColor')
    attribute.layer_name = 'Col'
    multiply = nodes.new('ShaderNodeMix')
    multiply.data_type = 'RGBA'
    multiply.blend_type = 'MULTIPLY'
    multiply.inputs['Factor'].default_value = 1.0
    links.new(texture.outputs['Color'], multiply.inputs['A'])
    links.new(attribute.outputs['Color'], multiply.inputs['B'])
    links.new(multiply.outputs['Result'], shader.inputs['Base Color'])


def fbm(height, width, scale, seed=0, octaves=4):
    """Fractal value noise in 0..1, tiling horizontally so cylinders have no seam."""
    rng = np.random.default_rng(seed)
    total = np.zeros((height, width))
    amplitude, weight = 1.0, 0.0
    cells = float(scale)
    for _ in range(octaves):
        gx, gy = max(2, int(cells)), max(2, int(cells * height / width))
        grid = rng.random((gy + 1, gx))
        xs = np.linspace(0, gx, width, endpoint=False)
        ys = np.linspace(0, gy, height, endpoint=False)
        x0, y0 = xs.astype(int), ys.astype(int)
        fx, fy = (xs - x0)[None, :], (ys - y0)[:, None]
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        x1 = (x0 + 1) % gx
        top = grid[y0][:, x0] * (1 - fx) + grid[y0][:, x1] * fx
        bottom = grid[y0 + 1][:, x0] * (1 - fx) + grid[y0 + 1][:, x1] * fx
        total += (top * (1 - fy) + bottom * fy) * amplitude
        weight += amplitude
        amplitude *= 0.5
        cells *= 2
    return total / weight


def rgb(hex_colour):
    h = hex_colour.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def mix(base, other, amount):
    amount = np.clip(amount, 0, 1)
    if amount.ndim == 2:
        amount = amount[..., None]
    return base * (1 - amount) + other * amount


class Atlas:
    """A square texture painted in rectangles. Paints at twice the shipping size, then box-filters down."""

    def __init__(self, size):
        self.size = size
        self.paint = np.zeros((size * 2, size * 2, 3))

    def region(self, rect):
        u0, v0, u1, v1 = rect
        s = self.paint.shape[0]
        return (s - round(v1 * s), s - round(v0 * s), round(u0 * s), round(u1 * s))

    def shape(self, rect):
        t, b, l, r = self.region(rect)
        return b - t, r - l

    def put(self, rect, pixels):
        """Row 0 of `pixels` is the top of the rect, which is v1 in UV space."""
        t, b, l, r = self.region(rect)
        self.paint[t:b, l:r] = np.clip(pixels, 0, 1)

    def image(self, name):
        s = self.size
        small = self.paint.reshape(s, 2, s, 2, 3).mean(axis=(1, 3))
        os.makedirs(TEXTURES, exist_ok=True)
        image = bpy.data.images.new(name, s, s, alpha=False)
        rgba = np.ones((s, s, 4), dtype=np.float32)
        rgba[..., :3] = small[::-1]
        image.pixels.foreach_set(rgba.ravel())
        path = os.path.join(TEXTURES, f'{name}.png')
        image.filepath_raw = path
        image.file_format = 'PNG'
        image.save()
        image.pack()
        return image


def textured_material(name, image, roughness=0.8, metallic=0.0):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.use_backface_culling = True
    nodes = material.node_tree.nodes
    shader = nodes['Principled BSDF']
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Metallic'].default_value = metallic
    texture = nodes.new('ShaderNodeTexImage')
    texture.image = image
    material.node_tree.links.new(texture.outputs['Color'], shader.inputs['Base Color'])
    return material


def apply_transforms(obj):
    obj.data.transform(obj.matrix_world)
    obj.matrix_world.identity()


def export(obj, name, extra=(), animated=False, baked=False):
    """`baked` locations are lit by their lightmap alone, so they ship without normals, and with JPEG images, which are a third the size."""
    if not animated:
        apply_transforms(obj)
    os.makedirs(EXPORTS, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for item in (obj, *extra):
        item.select_set(True)
    bpy.context.view_layer.objects.active = obj
    path = os.path.join(EXPORTS, f'{name}.glb')
    options = {'export_animation_mode': 'ACTIONS', 'export_skins': True, 'export_force_sampling': True} if animated else {}
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=False, export_yup=True,
                              export_animations=animated, export_cameras=False, export_lights=False,
                              export_vertex_color='ACTIVE', **options, **({'export_normals': False, 'export_image_format': 'JPEG', 'export_jpeg_quality': 92} if baked else {}))
    return path


def save_blend(name):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, f'{name}.blend'), compress=True)


def _sun(name, energy, angles, colour):
    light = bpy.data.lights.new(name, 'SUN')
    light.energy = energy
    light.color = colour
    obj = bpy.data.objects.new(name, light)
    obj.rotation_euler = [math.radians(a) for a in angles]
    bpy.context.scene.collection.objects.link(obj)


def review(name, target_z, half_height, views, size=(700, 900), target_xy=(0, 0)):
    """Renders orthographic review shots. Backface culling stays on, matching the game."""
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 16
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Standard'

    if scene.camera is None:
        world = bpy.data.worlds.new('review')
        world.use_nodes = True
        world.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.045, 0.04, 1)
        world.node_tree.nodes['Background'].inputs[1].default_value = 1.0
        scene.world = world
        _sun('key', 2.6, (55, 0, -30), (1.0, 0.95, 0.88))
        _sun('fill', 0.9, (70, 0, 50), (0.85, 0.9, 1.0))
        _sun('rim', 1.5, (110, 0, 180), (1.0, 0.95, 0.9))
        camera = bpy.data.cameras.new('review')
        camera.type = 'ORTHO'
        scene.camera = bpy.data.objects.new('review', camera)
        scene.collection.objects.link(scene.camera)
    obj = scene.camera
    obj.data.ortho_scale = half_height * 2 * max(1.0, size[0] / size[1])
    os.makedirs(REVIEW_DIR, exist_ok=True)
    for view, yaw in views.items():
        a = math.radians(yaw)
        direction = Vector((math.sin(a), -math.cos(a), 0))
        obj.location = direction * 5 + Vector((target_xy[0], target_xy[1], target_z))
        obj.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(REVIEW_DIR, f'{name}_{view}.png')
        bpy.ops.render.render(write_still=True)
