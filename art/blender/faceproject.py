"""Paints a character's face from the character sheet onto the MakeHuman head, as the old pipeline did for its own heads:
the sheet's front portrait is projected onto the face and its profile onto the sides (mirrored for the far side), each
through a thin-plate warp fitted to landmarks picked on the sheet and on face_fit.py's renders of the head. The result
is baked into the body's own UVs with CPU Cycles, over the MakeHuman skin tinted to the sheet's skin tone.
CPU only."""
import math
import os

import bpy
import numpy as np
from mathutils import Vector


def tps(model, sheet, smooth=1e-5):
    """A thin-plate spline from model coordinates (metres, 2D) to sheet pixels. Returns a function of an (n, 2) array."""
    model, sheet = np.asarray(model, float), np.asarray(sheet, float)
    centre, scale = model.mean(0), model.std() or 1.0
    p = (model - centre) / scale
    n = len(p)
    kernel = lambda d2: np.where(d2 > 0, d2 * np.log(np.maximum(d2, 1e-12)), 0.0)
    a = np.zeros((n + 3, n + 3))
    a[:n, :n] = kernel(((p[:, None] - p[None]) ** 2).sum(-1)) + np.eye(n) * smooth
    a[:n, n:] = np.hstack([np.ones((n, 1)), p])
    a[n:, :n] = a[:n, n:].T
    y = np.zeros((n + 3, 2))
    y[:n] = sheet
    w = np.linalg.solve(a, y)

    def warp(q):
        q = (np.asarray(q, float) - centre) / scale
        return kernel(((q[:, None] - p[None]) ** 2).sum(-1)) @ w[:n] + np.hstack([np.ones((len(q), 1)), q]) @ w[n:]
    return warp


def render_to_world(px, py, camera, view):
    """face_fit.py's render pixel to world (x, z) for the front view, (y, z) for the side view."""
    size, half, cz = camera['size'], camera['half'], camera['centre_z']
    u = (px - size / 2) / size * 2 * half
    z = cz + (size / 2 - py) / size * 2 * half
    return (u, z) if view == 'front' else (u + camera.get('target_y', 0.0), z)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def load_pixels(image):
    w, h = image.size
    pixels = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(pixels)
    return pixels.reshape(h, w, 4)[..., :3]          # row 0 is the bottom


def sample(pixels, sx, sy):
    """Sheet pixels (x right, y down) -> colours, nearest."""
    h, w = pixels.shape[:2]
    xi = np.clip(sx.astype(int), 0, w - 1)
    yi = np.clip((h - 1 - sy).astype(int), 0, h - 1)
    return pixels[yi, xi]


def srgb_to_linear(c):
    c = np.asarray(c, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def linear_to_srgb(c):
    c = np.asarray(c, float)
    return np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - .055)


def box_blur(a, r, axis):
    """Mean over a (2r+1) window along one axis, edges clamped. a is (h, w, ...)."""
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode='edge'), axis=axis)
    n = a.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
    lo = np.take(c, np.arange(0, n), axis=axis)
    return (hi - lo) / (2 * r + 1)


def gauss(a, sigma):
    """Three box passes per axis: close to a Gaussian, numpy only (no scipy in Blender's python)."""
    r = max(1, int(round(math.sqrt(12 * sigma * sigma / 3 + 1) / 2)))
    for axis in (0, 1):
        for _ in range(3):
            a = box_blur(a, r, axis)
    return a


def delight(pixels, boxes, target_srgb, sigma=9.0, clamp=(.18, 1.22), shade_sigma=4.0, shade_keep=.3, line_keep=.9,
            keep_regions=(), region_keep=.85, region_tint=(1.08, .88, .85), region_clamp=None, region_global=False):
    """Takes the portrait's painted lighting and skin hue out of the face boxes, keeping the drawn detail.

    Per channel, in linear light: detail = pixel / (local skin average), the average a Gaussian over skin pixels only,
    so the shadow side and the lit side each divide by their own level. Output = target skin x detail. Features darker
    than the skin (brows, lashes, nostrils, lip line) keep their ratio; hair and paper are not in the mask, so they
    don't pull the average. keep_regions: [(cx, cy, rx, ry)] ellipses in sheet pixels (y down), e.g. the lips, where
    the painting's own hue and volume against the skin are kept (region_keep of the shading, per channel).
    Returns (new pixels in stored sRGB, row 0 at the bottom; stats)."""
    h = pixels.shape[0]
    lin = srgb_to_linear(pixels)
    mean, spread = pixels.mean(2), pixels.max(2) - pixels.min(2)
    in_box = np.zeros(pixels.shape[:2], bool)
    for x0, y0, x1, y1 in boxes:            # boxes in sheet pixels, y down
        in_box[h - y1:h - y0, x0:x1] = True
    skin = in_box & (pixels[..., 0] - pixels[..., 2] > .03) & (mean > .16) & (mean < .85) & (spread > .06)
    m = skin.astype(float)
    local = gauss(lin * m[..., None], sigma) / np.maximum(gauss(m, sigma)[..., None], 1e-6)
    coverage = gauss(m, sigma)
    wide = gauss(lin * m[..., None], sigma * 4) / np.maximum(gauss(m, sigma * 4)[..., None], 1e-6)
    local = np.where(coverage[..., None] > .15, local, wide)     # deep in the hair, use the wider neighbourhood
    target = srgb_to_linear(np.asarray(target_srgb, float) / 255)
    ratio = lin / np.maximum(local, 1e-4)
    detail = np.clip(ratio, *clamp)
    # region_clamp: a wider range inside the keep regions, for features lighter than the skin that the clamp would cap
    # (a grey beard came out as beige stubble at 1.22).
    raw = np.clip(ratio, *region_clamp) if region_clamp else detail
    if region_global:
        # Flat-lit photos: inside the keep regions the photo's own colour is scaled by one gain, the skin's median to
        # the target. A local average there takes in a stubbly beard itself and tints it back to skin.
        median_skin = np.median(lin[skin], 0)
        raw = np.clip(lin / np.maximum(median_skin, 1e-4), *(region_clamp or clamp))
    detail = raw.mean(2, keepdims=True) * .75 + raw * .25         # mostly luminance: the painting's hue shifts go

    def split(d, keep):
        # Fine linework (lids, brow hairs, nostrils, lip line, creases) is kept; the painted modelling at cheek-hollow
        # scale is mostly dropped, since the head's own geometry shades it in 3D (painted too, it read as grime).
        shading = gauss(d, shade_sigma)
        lines = np.clip(d / np.maximum(shading, .05), .15, 1.3)
        return lines ** line_keep * shading ** keep
    detail = split(detail, shade_keep)
    if keep_regions:
        # The lips lost their colour and the lit lower lip to the steps above, and read as one thin line (owner,
        # 2026-11-16: "the lips a little more pronounced and detailed").
        w = pixels.shape[1]
        yy, xx = np.mgrid[0:h, 0:w]
        sheet_y = h - 1 - yy
        region = np.zeros((h, w))
        tint = np.ones((h, w, 3))
        for kr in keep_regions:
            # (cx, cy, rx, ry[, tint]): the lips take region_tint, a touch of rose; brows pass (1, 1, 1). A photo's
            # thick brows are as wide as the shading blur at photo scale, so without this they were flattened away.
            cx, cy, rx, ry = kr[:4]
            r = np.sqrt(((xx - cx) / rx) ** 2 + ((sheet_y - cy) / ry) ** 2)
            wgt = 1 - smoothstep(.55, 1.0, r)
            tint = np.where((wgt > region)[..., None], np.asarray(kr[4] if len(kr) > 4 else region_tint, float), tint)
            region = np.maximum(region, wgt)
        detail = detail * (1 - region[..., None]) + split(raw, region_keep) * tint * region[..., None]
    paper = (mean > .55) & (spread < .12)                          # left as it is, so the projection still sees it
    out = np.where((in_box & ~paper)[..., None], linear_to_srgb(target * detail), pixels)
    stats = {'skin_px': int(skin.sum()), 'sigma': sigma, 'clamp': list(clamp), 'shade_sigma': shade_sigma, 'shade_keep': shade_keep, 'line_keep': line_keep, 'keep_regions': [list(r) for r in keep_regions], 'region_keep': region_keep, 'region_tint': list(region_tint), 'target_srgb': list(target_srgb),
             'sheet_skin_median_srgb': [round(float(v) * 255) for v in np.median(pixels[skin], 0)]}
    return np.clip(out, 0, 1).astype(np.float32), stats


def compose_sheet(front_path, side_path, out_path, mirror_side=False, gap=16, fill=(.62, .6, .58)):
    """Two face photos (front, then profile) side by side as one 'sheet' for FaceProjection, the profile turned to
    face left like the painted sheets' (mirror_side when it faces right). Returns (path, side_x0, side_width): a
    profile pixel x maps to side_x0 + (side_width - 1 - x) when mirrored, else side_x0 + x."""
    imgs = []
    for path in (front_path, side_path):
        image = bpy.data.images.load(path, check_existing=True)
        imgs.append(load_pixels(image)[::-1])   # flipped so row 0 is the top
    front, side = imgs
    if mirror_side:
        side = side[:, ::-1]
    h = max(front.shape[0], side.shape[0])
    w = front.shape[1] + gap + side.shape[1]
    out = np.empty((h, w, 4), np.float32)
    out[..., :3], out[..., 3] = fill, 1
    out[:front.shape[0], :front.shape[1], :3] = front
    x0 = front.shape[1] + gap
    out[:side.shape[0], x0:, :3] = side
    image = bpy.data.images.new(os.path.basename(out_path), w, h)
    image.colorspace_settings.name = 'sRGB'
    image.pixels.foreach_set(out[::-1].ravel())
    image.filepath_raw = out_path
    image.file_format = 'PNG'
    image.save()
    return out_path, x0, side.shape[1]


def in_polygon(px, poly):
    """Even-odd test of points px (n, 2) against polygon poly (m, 2)."""
    x, y = px[:, 0], px[:, 1]
    inside = np.zeros(len(px), bool)
    for (x0, y0), (x1, y1) in zip(poly, np.roll(poly, -1, 0)):
        crosses = (y0 > y) != (y1 > y)
        at = x0 + (y - y0) * (x1 - x0) / np.where(y1 == y0, 1e-9, y1 - y0)
        inside ^= crosses & (x < at)
    return inside


class FaceProjection:
    def __init__(self, sheet_path, camera, front_pairs, side_pairs, front_box, side_box, front_yaw_deg, chin_z, jaw_z, hairline,
                 skin_srgb=None, delit_path=None, keep_regions=(), scale=1.0, delight_args=None, cut_polys=()):
        # scale: the portrait's size against the painted sheets these blurs were tuned on (eye to chin ~100 px). A
        # photo close-up at ~280 px passes ~2.8, so thick photographed brows aren't taken for hair and the de-lighting
        # works at the same size on the face.
        self.sheet = bpy.data.images.load(sheet_path, check_existing=True)
        self.sheet.colorspace_settings.name = 'sRGB'
        self.pixels = load_pixels(self.sheet)
        self.skin_srgb, self.delight_stats = skin_srgb, None
        # The portrait's hair: large dark areas (brows and lashes are thin, so their blurred darkness stays low). Where
        # the drawn hair hangs over the temples and sideburns, the projection gives way to the base skin; the hair
        # cards cover the scalp.
        dark = (self.pixels.mean(2) < .12).astype(float)   # near-black; the eye sockets' painted shadow is brown
        self.hair = smoothstep(.5, .75, gauss(dark, 5.0 * scale))
        if skin_srgb is not None:
            # One set skin tone for face and body: the portrait's lighting and hue are divided out first.
            delit, self.delight_stats = delight(self.pixels, [front_box, side_box], skin_srgb, keep_regions=keep_regions,
                                                sigma=9.0 * scale, shade_sigma=4.0 * scale, **(delight_args or {}))
            h, w = delit.shape[:2]
            image = bpy.data.images.new(self.sheet.name + '_delit', w, h)
            image.colorspace_settings.name = 'sRGB'
            image.pixels.foreach_set(np.dstack([delit, np.ones((h, w, 1), np.float32)]).ravel())
            if delit_path:
                image.filepath_raw = delit_path
                image.file_format = 'PNG'
                image.save()
            self.sheet, self.pixels = image, delit
        self.front = tps([render_to_world(*m, camera, 'front') for m, _ in front_pairs], [s for _, s in front_pairs])
        self.side = tps([render_to_world(*m, camera, 'side') for m, _ in side_pairs], [s for _, s in side_pairs])
        self.front_box, self.side_box = front_box, side_box
        a = math.radians(front_yaw_deg)
        self.front_dir = np.array([math.sin(a), -math.cos(a), 0.0])   # from the face toward the portrait's viewer
        self.chin_z, self.jaw_z = chin_z, jaw_z
        self.hairline = hairline     # [(y, z)]: the scalp starts above this, front to back
        self.cut_polys = [np.asarray(p, float) for p in cut_polys]   # sheet px no projection may take (a photo's collar)

    def weights(self, co, normals):
        """Per vertex: sheet pixels for both projections and how much each counts."""
        h, w = self.pixels.shape[:2]
        front_px = self.front(co[:, [0, 2]])
        side_px = self.side(co[:, [1, 2]])
        fc, sc = sample(self.pixels, *front_px.T), sample(self.pixels, *side_px.T)

        def background(c):   # the sheet's paper: pale and unsaturated
            return (c.mean(1) > .55) & (c.max(1) - c.min(1) < .12)

        def skin_like(c):
            return (c[:, 0] - c[:, 2] > .02) & (c.mean(1) > .04) & (c.mean(1) < .6)

        def inside(px, box):
            return (px[:, 0] > box[0]) & (px[:, 0] < box[2]) & (px[:, 1] > box[1]) & (px[:, 1] < box[3])

        wf_hair, ws_hair = 1 - sample(self.hair, *front_px.T), 1 - sample(self.hair, *side_px.T)
        facing = normals @ self.front_dir
        wf = smoothstep(.30, .62, facing) * inside(front_px, self.front_box) * ~background(fc) * (co[:, 2] > self.chin_z - .002)
        across = np.abs(normals[:, 0])
        ws = smoothstep(.25, .60, across) * inside(side_px, self.side_box) * ~background(sc)
        # Not down the neck: the sheet's collar and its shadow are there. Below the jaw only the chin itself keeps it;
        # the rest fades over 1.5 cm to the tinted base skin (a per-vertex colour test left a jagged band).
        chin = smoothstep(.045, .03, np.abs(co[:, 0])) * (co[:, 2] > self.chin_z - .002)
        neck = np.where(co[:, 2] < self.jaw_z, np.maximum(smoothstep(self.jaw_z - .015, self.jaw_z, co[:, 2]), chin), 1.0)
        wf, ws = wf * neck * wf_hair, ws * neck * ws_hair
        for poly in self.cut_polys:
            wf, ws = wf * ~in_polygon(front_px, poly), ws * ~in_polygon(side_px, poly)
        ys, zs = zip(*self.hairline)
        scalp = smoothstep(-.004, .012, co[:, 2] - np.interp(co[:, 1], ys, zs)) * (co[:, 2] > 1.5)
        wf, ws = wf * (1 - scalp), ws * (1 - scalp)   # above the hairline it's the dark scalp under the hair cards
        return front_px, side_px, wf, ws, scalp, fc, sc

    def apply(self, obj, base_image, hair_rgb, out_name, size, front_only=False, beard=None):
        """Bakes obj's projected face into a new image over base_image (tinted to the sheet's skin). Returns (image, stats)."""
        mesh = obj.data
        mw = obj.matrix_world
        co = np.array([tuple(mw @ v.co) for v in mesh.vertices])
        normals = np.array([tuple((mw.to_3x3() @ v.normal).normalized()) for v in mesh.vertices])
        front_px, side_px, wf, ws, scalp, fc, sc = self.weights(co, normals)
        if front_only:
            ws = ws * 0
            scalp = scalp * 0
        h, w = self.pixels.shape[:2]

        # The base skin tinted toward the sheet's skin: the median of front-projected cheek and forehead colour.
        skin_pick = (wf > .9) & (np.abs(co[:, 0]) > .02) & (co[:, 2] > self.chin_z + .03)
        stats = {'front_verts': int((wf > .01).sum()), 'side_verts': int((ws > .01).sum()), 'scalp_verts': int((scalp > .5).sum())}
        gain = np.ones(3)
        luma_gain = None
        if self.skin_srgb is not None and not front_only:
            # The set tone, so the neck, ears and body match the de-lit face exactly.
            sheet_skin = srgb_to_linear(np.asarray(self.skin_srgb, float) / 255)
            base = load_pixels(base_image)
            base_skin = srgb_to_linear(np.median(base[base.mean(2) > .1].reshape(-1, 3), 0))
            gain = np.clip(sheet_skin / np.maximum(base_skin, 1e-4), .03, 3)
            # The MakeHuman hands, knees and lips are redder than its median; tinted per channel they came out
            # orange beside the face. Like the face, the base keeps mostly its light and dark, not its hue.
            luma = np.array([.2126, .7152, .0722])
            lin_base = srgb_to_linear(base[base.mean(2) > .1].reshape(-1, 3))
            base_luma = float(np.median(lin_base @ luma))
            luma_gain = tuple(sheet_skin / max(base_luma, 1e-4))
            stats.update(skin_srgb=list(self.skin_srgb), base_skin=[round(float(x), 4) for x in base_skin], gain=[round(float(g), 3) for g in gain], delight=self.delight_stats)
        elif skin_pick.sum() > 20 and not front_only:
            # Image.pixels gives an 8-bit image's stored (sRGB) values; the shader works in linear, so compare there.
            # The 70th percentile, not the median: the portrait's painted shadow would otherwise darken the whole body.
            sheet_skin = srgb_to_linear(np.percentile(fc[skin_pick], 70, axis=0))
            base = load_pixels(base_image)
            base_skin = srgb_to_linear(np.median(base[base.mean(2) > .1].reshape(-1, 3), 0))
            gain = np.clip(sheet_skin / np.maximum(base_skin, 1e-4), .03, 3)
            stats.update(sheet_skin=[round(float(x), 4) for x in sheet_skin], base_skin=[round(float(x), 4) for x in base_skin], gain=[round(float(g), 3) for g in gain])

        for name, px in (('proj_front', front_px), ('proj_side', side_px)):
            layer = mesh.uv_layers.get(name) or mesh.uv_layers.new(name=name)
            uv = np.column_stack([px[:, 0] / w, 1 - px[:, 1] / h])
            loops = np.empty(len(mesh.loops), int)
            mesh.loops.foreach_get('vertex_index', loops)
            layer.data.foreach_set('uv', uv[loops].ravel())
        # beard: {'zone': fn(co) -> per-vertex 0..1, 'light'/'dark': linear rgb, 'cover', 'density', 'scale'}. The
        # photo's stubble mostly de-lights back to skin, so the facial hair is painted: a soft grey wash ('cover')
        # plus object-space speckle ('density') in two greys, inside the zone.
        bw = np.clip(beard['zone'](co), 0, 1) if beard else np.zeros(len(wf))
        stats['beard_verts'] = int((bw > .05).sum())
        attr = mesh.color_attributes.get('proj_w') or mesh.color_attributes.new('proj_w', 'FLOAT_COLOR', 'POINT')
        attr.data.foreach_set('color', np.column_stack([wf, ws, scalp, bw]).ravel())
        base_uv = next(l.name for l in mesh.uv_layers if not l.name.startswith('proj_'))
        mesh.uv_layers.active = mesh.uv_layers[base_uv]

        material = bpy.data.materials.new(f'{out_name}_bake')
        material.use_nodes = True
        nodes, links = material.node_tree.nodes, material.node_tree.links
        nodes.clear()

        def node(kind, **props):
            n = nodes.new(kind)
            for k, v in props.items():
                setattr(n, k, v)
            return n

        def texture(image, uv_name, extension='EXTEND'):
            uvmap = node('ShaderNodeUVMap', uv_map=uv_name)
            tex = node('ShaderNodeTexImage', image=image, extension=extension, interpolation='Cubic')
            links.new(uvmap.outputs['UV'], tex.inputs['Vector'])
            return tex.outputs['Color']

        def mix(a, b, factor):
            m = node('ShaderNodeMix', data_type='RGBA', blend_type='MIX')
            links.new(factor, m.inputs['Factor'])
            for socket, value in ((m.inputs['A'], a), (m.inputs['B'], b)):
                if isinstance(value, tuple):
                    socket.default_value = (*value, 1)
                else:
                    links.new(value, socket)
            return m.outputs['Result']

        def math_node(op, a, b=None):
            m = node('ShaderNodeMath', operation=op)
            for socket, value in zip(m.inputs, (a, b)):
                if value is None:
                    continue
                if isinstance(value, float):
                    socket.default_value = value
                else:
                    links.new(value, socket)
            return m.outputs[0]

        def node_value(v):
            n = node('ShaderNodeValue')
            n.outputs[0].default_value = v
            return n.outputs[0]

        base = texture(base_image, base_uv)
        tint = node('ShaderNodeVectorMath', operation='MULTIPLY')
        tint.inputs[1].default_value = tuple(gain)
        links.new(base, tint.inputs[0])
        tinted = tint.outputs[0]
        if luma_gain is not None:
            grey = node('ShaderNodeRGBToBW')
            links.new(base, grey.inputs['Color'])
            by_light = node('ShaderNodeVectorMath', operation='MULTIPLY')
            by_light.inputs[1].default_value = luma_gain
            links.new(grey.outputs['Val'], by_light.inputs[0])
            tinted = mix(tint.outputs[0], by_light.outputs[0], node_value(.8))
        weights = node('ShaderNodeAttribute', attribute_name='proj_w', attribute_type='GEOMETRY')
        split = node('ShaderNodeSeparateColor')
        links.new(weights.outputs['Color'], split.inputs['Color'])
        wf_s, ws_s, scalp_s = split.outputs['Red'], split.outputs['Green'], split.outputs['Blue']
        # The scalp per pixel from the surface position against the hairline (y -> z through a linear float curve),
        # not per vertex: the side of the head is coarse, and a per-vertex mask zigzagged along the triangles there.
        sep = node('ShaderNodeSeparateXYZ')
        links.new(node('ShaderNodeNewGeometry').outputs['Position'], sep.inputs['Vector'])
        Y0, Y1, Z0, Z1 = -.25, .25, 1.4, 2.0
        curve_node = node('ShaderNodeFloatCurve')
        curve = curve_node.mapping.curves[0]
        line = sorted(self.hairline)
        for k, (y, z) in enumerate(line):
            loc = ((y - Y0) / (Y1 - Y0), (z - Z0) / (Z1 - Z0))
            point = curve.points[k] if k < len(curve.points) else curve.points.new(*loc)
            point.location, point.handle_type = loc, 'VECTOR'
        curve_node.mapping.use_clip = False
        curve_node.mapping.update()
        y_norm = node('ShaderNodeMapRange', clamp=True)
        y_norm.inputs['From Min'].default_value, y_norm.inputs['From Max'].default_value = Y0, Y1
        links.new(sep.outputs['Y'], y_norm.inputs['Value'])
        links.new(y_norm.outputs['Result'], curve_node.inputs['Value'])
        z_line = math_node('ADD', Z0, math_node('MULTIPLY', curve_node.outputs['Value'], Z1 - Z0))
        above = node('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP', clamp=True)
        above.inputs['From Min'].default_value, above.inputs['From Max'].default_value = -.004, .012
        links.new(math_node('SUBTRACT', sep.outputs['Z'], z_line), above.inputs['Value'])
        scalp_px = math_node('MULTIPLY', above.outputs['Result'], math_node('GREATER_THAN', sep.outputs['Z'], 1.5))
        under = mix(tinted, tuple(hair_rgb), scalp_px)
        front_c = texture(self.sheet, 'proj_front')
        side_c = texture(self.sheet, 'proj_side')
        total = math_node('ADD', wf_s, ws_s)
        share = math_node('DIVIDE', wf_s, math_node('MAXIMUM', total, 1e-4))
        projected = mix(side_c, front_c, share)
        out = mix(under, projected, math_node('MULTIPLY', math_node('MINIMUM', total, 1.0), math_node('SUBTRACT', 1.0, scalp_px)))
        if beard:
            position = node('ShaderNodeNewGeometry').outputs['Position']

            def noise(scale, detail):
                n = node('ShaderNodeTexNoise', noise_dimensions='3D')
                n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = scale, detail
                links.new(position, n.inputs['Vector'])
                return n.outputs['Fac']

            def ramp(value, lo, hi):
                m = node('ShaderNodeMapRange', clamp=True)
                m.inputs['From Min'].default_value, m.inputs['From Max'].default_value = lo, hi
                links.new(value, m.inputs['Value'])
                return m.outputs['Result']

            scale = beard.get('scale', 900.0)
            speckle = ramp(noise(scale, 1.0), .48, .62)                 # single hairs ~1 mm
            patch = ramp(noise(scale / 12, 2.0), .35, .65)             # where the beard is thicker or thinner
            hair_c = mix(tuple(beard['dark']), tuple(beard['light']), ramp(noise(scale * .7, 0.0), .40, .60))
            bw_s = split.outputs['Alpha'] if 'Alpha' in split.outputs else weights.outputs['Alpha']
            amount = math_node('ADD', beard.get('cover', .3), math_node('MULTIPLY', speckle, beard.get('density', .7)))
            amount = math_node('MULTIPLY', amount, math_node('ADD', .55, math_node('MULTIPLY', patch, .45)))
            out = mix(out, hair_c, math_node('MINIMUM', math_node('MULTIPLY', amount, bw_s), 1.0))
        emit = node('ShaderNodeEmission')
        links.new(out, emit.inputs['Color'])
        output = node('ShaderNodeOutputMaterial')
        links.new(emit.outputs['Emission'], output.inputs['Surface'])
        target = bpy.data.images.new(out_name, size, size)
        target_node = node('ShaderNodeTexImage', image=target)
        nodes.active = target_node

        originals = list(mesh.materials)
        mesh.materials.clear()
        mesh.materials.append(material)
        scene = bpy.context.scene
        engine = scene.render.engine
        scene.render.engine = 'CYCLES'
        scene.cycles.device = 'CPU'
        scene.cycles.samples = 1
        scene.render.bake.margin = 12
        bpy.context.view_layer.objects.active = obj
        for other in bpy.context.view_layer.objects:
            other.select_set(other == obj)
        hidden = obj.hide_render
        obj.hide_render = False
        bpy.ops.object.bake(type='EMIT')
        obj.hide_render = hidden
        scene.render.engine = engine
        mesh.materials.clear()
        for m in originals:
            mesh.materials.append(m)
        bpy.data.materials.remove(material)
        return target, stats
