"""Shared helpers for the prologue film: cast, performance (clips on the NLA), walking, props, shots and rendering.

Characters come from the game builds (art/blender/chr_<name>_v2.blend) with their 34 clips. A model faces -y at
rotation 0, so a heading of h degrees turns it to face (sin h, -cos h).
"""
import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BLEND = os.path.join(ROOT, 'art', 'blender')
SKIP = {'fill', 'key', 'rim', 'review'}
FPS = 24


def heading(direction):
    """Degrees that turn a model to face along a 2D direction."""
    return math.degrees(math.atan2(direction[0], -direction[1]))


class Actor:
    def __init__(self, name, hide=()):
        path = os.path.join(BLEND, f'chr_{name}_v2.blend')
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.objects = [n for n in src.objects if n not in SKIP]
            dst.actions = [n for n in src.actions if n.startswith(f'{name}_')]
        col = bpy.data.collections.new(f'cast_{name}')
        bpy.context.scene.collection.children.link(col)
        self.name, self.objects, self.rig = name, list(dst.objects), None
        for obj in self.objects:
            col.objects.link(obj)
            if obj.type == 'ARMATURE':
                self.rig = obj
            if obj.name.endswith('_hair_lod') or any(h in obj.name for h in hide):
                obj.hide_render = obj.hide_viewport = True
            for slot in getattr(obj, 'material_slots', []):
                if slot.material:
                    slot.material.use_backface_culling = False
        self.rig.animation_data_create()
        self.rig.animation_data.action = None
        self.segments, self.overlays = [], []

    def action(self, clip):
        return bpy.data.actions[f'{self.name}_{clip}']

    # ------------------------------------------------------------ placement (object keys, linear; cuts jump)
    def place(self, frame, pos, facing):
        rig = self.rig
        rig.location = Vector(pos)
        rig.rotation_euler = (0, 0, math.radians(facing))
        rig.keyframe_insert('location', frame=frame)
        rig.keyframe_insert('rotation_euler', frame=frame)

    def cut_to(self, frame, pos, facing):
        """Jump to a new spot on a cut: hold the old spot until the frame before."""
        self.hold(frame - 1)
        self.place(frame, pos, facing)

    def hold(self, frame):
        rig = self.rig
        scene = bpy.context.scene
        keep = scene.frame_current
        scene.frame_set(frame)
        loc, rot = rig.location.copy(), rig.rotation_euler.copy()
        scene.frame_set(keep)
        rig.location, rig.rotation_euler = loc, rot
        rig.keyframe_insert('location', frame=frame)
        rig.keyframe_insert('rotation_euler', frame=frame)

    def turn(self, start, frames, facing):
        self.hold(start)
        loc = self.rig.location.copy()
        self.place(start + frames, loc, facing)

    # ------------------------------------------------------------ performance
    def clip(self, clip, start, once=False, blend=6):
        """Play a clip from a frame on (looping, or once and then hold its last pose) until the next clip blends in."""
        self.segments.append((clip, start, once, blend))

    def stride(self, clip):
        """Ground speed (m/s) of an in-place walk cycle: how fast the planted foot slides back."""
        rig, scene = self.rig, bpy.context.scene
        act = self.action(clip)
        keep = rig.animation_data.action            # the object keys placed so far
        keep_slot = getattr(rig.animation_data, 'action_slot', None)
        rig.animation_data.action = act
        if getattr(rig.animation_data, 'action_slot', 1) is None and len(act.slots):
            rig.animation_data.action_slot = act.slots[0]
        f0, f1 = (int(f) for f in act.frame_range)
        samples = []
        for f in range(f0, f1):
            scene.frame_set(f)
            p = rig.matrix_world @ rig.pose.bones['foot_L'].head
            samples.append((f, p.y, p.z))
        rig.animation_data.action = keep
        if keep is not None and keep_slot is not None:
            rig.animation_data.action_slot = keep_slot
        floor = min(z for _, _, z in samples)
        best, run = [], []
        for f, y, z in samples:
            if z < floor + .015:
                run.append((f, y))
                best = max(best, run, key=len)
            else:
                run = []
        if len(best) < 3:
            return 1.2
        speed = abs(best[-1][1] - best[0][1]) / (best[-1][0] - best[0][0]) * FPS
        return speed if .3 < speed < 2.5 else 1.2

    def walk(self, start, points, clip='walk', then='idle', speed=None):
        """Walk a path of (x, y) points from a frame; returns the arrival frame. Plays `then` on arrival."""
        speed = speed or self.stride(clip)
        self.clip(clip, start)
        frame = start
        prev = Vector((*points[0], 0))
        first_heading = heading(Vector(points[1]) - Vector(points[0]))
        self.place(frame, prev, first_heading)
        for p in points[1:]:
            p = Vector((*p, 0))
            frame += max(1, round((p - prev).length / speed * FPS))
            self.place(frame, p, heading(p - prev))
            prev = p
        self.clip(then, frame - 3)
        return frame

    def make_pose(self, name, directions):
        """A one-key pose action from bone directions in the model's own space (it faces -y, its left is +x).

        directions: {bone: (x, y, z)}, set in order, parents first. Used as an overlay on the arms only."""
        rig, ad = self.rig, self.rig.animation_data
        keep = ad.action
        keep_slot = getattr(ad, 'action_slot', None)
        act = bpy.data.actions.new(f'{self.name}_{name}')
        ad.action = act
        for bone, d in directions.items():
            pb = rig.pose.bones[bone]
            rest = pb.bone.matrix_local.to_3x3()
            q = (rest @ Vector((0, 1, 0))).rotation_difference(Vector(d).normalized())
            head = pb.head.copy()
            m = (q.to_matrix() @ rest).to_4x4()
            m.translation = head
            pb.matrix = m
            bpy.context.view_layer.update()
            path = 'rotation_quaternion' if pb.rotation_mode == 'QUATERNION' else 'rotation_euler'
            pb.keyframe_insert(path, frame=1)
        for pb in rig.pose.bones:
            pb.matrix_basis.identity()
        ad.action = keep
        if keep is not None and keep_slot is not None:
            ad.action_slot = keep_slot
        return act

    def overlay(self, action, start, end, blend=8):
        """Hold a pose action over whatever clip plays below, from start to end, fading in and out."""
        self.overlays.append((action, start, end, blend))

    def finish(self):
        """Lay the clips on NLA tracks, one track each so every clip blends over the last; transforms go linear."""
        ad = self.rig.animation_data
        for i, (clip, start, once, blend) in enumerate(self.segments):
            act = self.action(clip)
            track = ad.nla_tracks.new()
            track.name = f'{i:02d}_{clip}'
            strip = track.strips.new(f'{i:02d}_{clip}', int(start), act)
            if hasattr(strip, 'action_slot') and strip.action_slot is None and len(act.slots):
                strip.action_slot = act.slots[0]
            length = act.frame_range[1] - act.frame_range[0]
            if not once:
                nxt = self.segments[i + 1][1] + self.segments[i + 1][3] if i + 1 < len(self.segments) else 4000
                strip.repeat = max(1.0, (nxt - start) / length)
            strip.blend_in = 0 if i == 0 else blend
            strip.extrapolation = 'HOLD' if i == 0 else 'HOLD_FORWARD'
        for i, (act, start, end, blend) in enumerate(self.overlays):
            track = ad.nla_tracks.new()
            track.name = f'over_{i}_{act.name}'
            strip = track.strips.new(track.name, int(start), act)
            if hasattr(strip, 'action_slot') and strip.action_slot is None and len(act.slots):
                strip.action_slot = act.slots[0]
            strip.action_frame_start, strip.action_frame_end = 1, 2
            strip.repeat = max(1.0, end - start)
            strip.blend_in = strip.blend_out = blend
            strip.extrapolation = 'NOTHING'
        if ad.action:
            for fc in fcurves(ad.action):
                for k in fc.keyframe_points:
                    k.interpolation = 'LINEAR'


def fcurves(action):
    """F-curves of an action, for both the old flat and the slotted (layered) action layouts."""
    if hasattr(action, 'fcurves') and len(action.fcurves):
        return list(action.fcurves)
    out = []
    for layer in getattr(action, 'layers', []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def bone_empty(name, actor, bones, head_tail=.8, rotate=True):
    """An empty that follows the mean of some bones (e.g. both palms) and turns with the character."""
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    for i, bone in enumerate(bones):
        c = e.constraints.new('COPY_LOCATION')
        c.target, c.subtarget, c.head_tail = actor.rig, bone, head_tail
        c.influence = 1 / (i + 1)
    if rotate:
        c = e.constraints.new('COPY_ROTATION')
        c.target = actor.rig
    return e


def head_point(actor):
    return bone_empty(f'{actor.name}_head_point', actor, ['head'], head_tail=.45, rotate=False)


class Shots:
    """One camera per shot, switched by timeline markers."""

    def __init__(self, scene):
        self.scene, self.list = scene, []

    def add(self, name, start, keys, lens=40, focus=None, fstop=2.8):
        """keys: [(frame, position, target)], targets are points or objects."""
        data = bpy.data.cameras.new(name)
        data.lens = lens
        data.clip_start = .05
        data.dof.use_dof = focus is not None
        data.dof.aperture_fstop = fstop
        if focus is not None:
            data.dof.focus_object = focus
        cam = bpy.data.objects.new(name, data)
        self.scene.collection.objects.link(cam)
        for frame, pos, target in keys:
            t = target.matrix_world.translation if hasattr(target, 'matrix_world') else Vector(target)
            cam.location = Vector(pos)
            cam.rotation_euler = (t - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
            cam.keyframe_insert('location', frame=frame)
            cam.keyframe_insert('rotation_euler', frame=frame)
        marker = self.scene.timeline_markers.new(name, frame=start)
        marker.camera = cam
        if self.scene.camera is None:
            self.scene.camera = cam
        self.list.append((name, start))
        return cam


def preview_settings(scene, samples=16, scale=33):
    scene.render.engine = 'CYCLES'
    c = scene.cycles
    c.device = 'CPU'
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = .05
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 4
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.resolution_percentage = scale
    scene.render.fps = FPS
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.image_settings.file_format = 'PNG'
