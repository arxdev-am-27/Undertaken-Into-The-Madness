"""Anselm with the shovel, posed from the reference sheet.

A pose names where the shovel is. Both hands then reach their grip points on the haft, and in a fighting stance
the feet stay planted, so the body moves between them. See "Anselm and the Shovel" in the Art Bible.
"""
import math
from dataclasses import dataclass

import bpy
from mathutils import Matrix, Quaternion, Vector

# Grip points along the shovel, measured from its origin, with + toward the butt.
LEAD_GRIP = -.27
REAR_GRIP = .27
FORWARD_FOOT = Vector((.09, -.36, .105))
REAR_FOOT = Vector((-.13, .34, .105))
FORWARD_TOE = -.25
REAR_TOE = -.78
PALM = (0, -.040, .098)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def key(t, points):
    """Eased value through (time, value) pairs."""
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0))
    return points[-1][1]


def key_vector(t, points):
    return Vector(tuple(key(t, [(at, value[axis]) for at, value in points]) for axis in range(3)))


@dataclass
class Shovel:
    """`angle` tips the haft in the plane it swings through: 0 is level with the butt behind, below 0 raises the blade, above 0 drops it."""
    anchor: Vector
    angle: float
    grip: float = LEAD_GRIP
    rear: float | None = REAR_GRIP
    turn: float = 0.0
    face: Vector | None = None
    direction: Vector | None = None

    @property
    def to_butt(self):
        if self.direction:
            return self.direction.normalized()
        return Quaternion((0, 0, 1), self.turn) @ Vector((0, math.cos(self.angle), math.sin(self.angle)))

    @property
    def scoop(self):
        """The way the dished face of the blade looks. Swung, it leads with an edge like an axe. Digging passes its own."""
        return self.face or Quaternion((0, 0, 1), self.turn) @ Vector((-1, 0, 0))

    def point(self, grip):
        return self.anchor + self.to_butt * (grip - self.grip)


def update():
    bpy.context.view_layer.update()


def turn_bone_to(bone, head, tail):
    """Aims a bone with the smallest possible turn, so limbs don't twist."""
    current = bone.matrix.to_3x3()
    wanted = (tail - head).normalized()
    turned = current.to_quaternion().copy()
    turned = current.col[1].normalized().rotation_difference(wanted) @ turned
    bone.matrix = Matrix.Translation(head) @ turned.to_matrix().to_4x4()
    update()


def two_bone(head, target, first, second, bend):
    """Where the joint goes, given the limb's root, its goal and a direction to bend in."""
    to_target = target - head
    reach = min(to_target.length, (first + second) * .998)
    along = to_target.normalized()
    a = (first * first - second * second + reach * reach) / (2 * reach)
    h = math.sqrt(max(0.0, first * first - a * a))
    side = (bend - along * bend.dot(along)).normalized()
    return head + along * a + side * h, head + along * reach


def plant_foot(rig, suffix, ankle, toe):
    pose = rig.pose.bones
    thigh, shin, foot = pose[f'thigh_{suffix}'], pose[f'shin_{suffix}'], pose[f'foot_{suffix}']
    forward = Quaternion((0, 0, 1), toe) @ Vector((0, -1, 0))
    knee, end = two_bone(thigh.head.copy(), ankle, thigh.bone.length, shin.bone.length, forward + Vector((0, 0, .1)))
    turn_bone_to(thigh, thigh.head.copy(), knee)
    turn_bone_to(shin, knee, end)
    foot.matrix = Matrix.Translation(end) @ (Quaternion((0, 0, 1), toe).to_matrix() @ foot.bone.matrix_local.to_3x3()).to_4x4()
    update()


def place_shovel(rig, shovel):
    bone = rig.pose.bones['weapon']
    origin = shovel.anchor - shovel.to_butt * shovel.grip
    z = shovel.to_butt.normalized()
    y = -(shovel.scoop - z * shovel.scoop.dot(z)).normalized()
    x = y.cross(z)
    held = Matrix((x, y, z)).transposed().to_4x4()
    rest = bone.bone.matrix_local
    bone.matrix = Matrix.Translation(origin) @ held @ Matrix.Translation(-rest.translation) @ rest
    update()


def grip_hand(rig, frames, suffix, target, to_butt):
    """Closes one fist on the haft: the haft lies along the knuckles, with the thumb on the blade's side."""
    pose = rig.pose.bones
    upper, fore, hand = pose[f'upperarm_{suffix}'], pose[f'forearm_{suffix}'], pose[f'hand_{suffix}']
    shoulder = upper.head.copy()
    wrist0, across0, back0, down0 = frames[suffix]
    side = 1 if suffix == 'L' else -1
    elbow_out = Vector((side * .55, .15, -.8))
    handed = across0.cross(back0).dot(down0)
    start = Matrix((across0, back0, down0)).transposed()
    palm = across0 * PALM[0] + back0 * PALM[1] + down0 * PALM[2]
    # The wrist follows the forearm, and the forearm follows the wrist, so solve it twice.
    forearm_from = shoulder
    for _ in range(2):
        arrives = (target - forearm_from).normalized()
        fingers = (arrives - to_butt * arrives.dot(to_butt)).normalized()
        back = fingers.cross(to_butt).normalized() * (1 if handed > 0 else -1)
        turn = Matrix((to_butt, back, fingers)).transposed() @ start.inverted()
        elbow, end = two_bone(shoulder, target - turn @ palm, upper.bone.length, fore.bone.length, elbow_out)
        forearm_from = elbow
    turn_bone_to(upper, shoulder, elbow)
    turn_bone_to(fore, elbow, end)
    hand.matrix = Matrix.Translation(end) @ (turn @ hand.bone.matrix_local.to_3x3()).to_4x4()
    update()


ARM_BONES = tuple(f'{bone}_{side}' for bone in ('upperarm', 'forearm', 'hand') for side in 'LR')
READY = Vector((-.07, -.38, 1.00))
SWING_TURN = .3
IDLE_HOLD = Vector((.31, -.11, .86))
IDLE_TILT = Vector((-.40, .76, .52))


def close_fist(pose, frames, suffix, amount=1.0):
    """Curls the fingers into the palm and folds the thumb over them."""
    _, across, back, down = frames[suffix]
    curl = back.cross(down).normalized()
    pose[f'fingers_{suffix}'] = [(curl, .95 * amount)]
    pose[f'fingertips_{suffix}'] = [(curl, .55 * amount)]
    pose[f'thumb_{suffix}'] = [(curl, .5 * amount)]


def fighting_body(stand, t, turn=-.72, lean=.08, bend=.06, twist=-.14, drop=.10, push=0.0, sway=0.0):
    """Side-on and low, with the left foot toward the enemy and the head still looking at him."""
    pose = stand(t, .5)
    for bone in ARM_BONES:
        pose.pop(bone, None)
    look = -(turn + twist)
    pose['hips'] = [(Z_AXIS, turn), (X_AXIS, lean)]
    pose['spine'] = [(Z_AXIS, twist * .5), (X_AXIS, bend * .5)]
    pose['chest'] = [(Z_AXIS, twist * .5), (X_AXIS, bend * .5)]
    pose['neck'] = [(Z_AXIS, look * .5)]
    pose['head'] = [(Z_AXIS, look * .5), (X_AXIS, -(lean + bend) * .7 + .02 * math.sin(t * math.tau))]
    return pose, Vector((sway, -push, -drop))


X_AXIS, Z_AXIS = Vector((1, 0, 0)), Vector((0, 0, 1))


def solve_frame(rig, frames, pose, offset, shovel, apply_pose, feet=True, hands='LR'):
    for suffix in hands:
        close_fist(pose, frames, suffix)
    apply_pose(rig, pose, offset)
    update()
    if feet:
        plant_foot(rig, 'L', FORWARD_FOOT, FORWARD_TOE)
        plant_foot(rig, 'R', REAR_FOOT, REAR_TOE)
    place_shovel(rig, shovel)
    to_butt = shovel.to_butt
    if 'L' in hands:
        grip_hand(rig, frames, 'L', shovel.point(shovel.grip), to_butt)
    if 'R' in hands:
        grip_hand(rig, frames, 'R', shovel.point(shovel.rear), to_butt)


def follow_left_hand(rig, frames):
    """In clips that aren't about the shovel it simply stays in the left fist."""
    wrist0, across0, back0, down0 = frames['L']
    hand = rig.pose.bones['hand_L']
    turn = hand.matrix.to_3x3() @ hand.bone.matrix_local.to_3x3().inverted()
    palm = across0 * PALM[0] + back0 * PALM[1] + down0 * PALM[2]
    held = hand.head + turn @ palm
    place_shovel(rig, Shovel(held, 0, grip=.12, rear=None, direction=turn @ IDLE_TILT, face=turn @ Vector((.7, .3, .1))))


def swing_clips(stand):
    """Each is (seconds, step, loop, frame): `frame(t)` gives the pose, its offset and the shovel."""

    def light(t):
        angle = key(t, [(0, 0), (.30, -.62), (.375, -.66), (.47, .72), (.6, .62), (1, 0)])
        anchor = key_vector(t, [(0, READY), (.30, (-.07, -.30, 1.24)), (.375, (-.07, -.32, 1.26)), (.47, (-.07, -.44, .90)), (.6, (-.05, -.50, .84)), (1, READY)])
        body = fighting_body(stand, t * .3, turn=key(t, [(0, -.72), (.3, -.86), (.47, -.56), (1, -.72)]), lean=key(t, [(0, .08), (.3, -.02), (.47, .26), (.6, .30), (1, .08)]), drop=key(t, [(0, .10), (.47, .13), (1, .10)]), push=key(t, [(0, 0), (.47, .10), (.6, .12), (1, 0)]))
        return *body, Shovel(anchor, angle, turn=SWING_TURN)

    def heavy(t):
        angle = key(t, [(0, 0), (.40, -2.35), (.50, -2.42), (.60, .78), (.76, .72), (1, 0)])
        anchor = key_vector(t, [(0, READY), (.40, (-.09, .02, 1.36)), (.50, (-.09, .04, 1.40)), (.60, (-.07, -.56, .62)), (.76, (-.07, -.56, .60)), (1, READY)])
        body = fighting_body(stand, t * .3, turn=key(t, [(0, -.72), (.42, -1.0), (.6, -.5), (1, -.72)]), lean=key(t, [(0, .08), (.42, -.10), (.6, .55), (.76, .55), (1, .08)]), bend=key(t, [(0, .06), (.6, .22), (1, .06)]), drop=key(t, [(0, .10), (.42, .06), (.6, .22), (1, .10)]), push=key(t, [(0, 0), (.42, -.06), (.6, .22), (.76, .22), (1, 0)]))
        return *body, Shovel(anchor, angle, turn=SWING_TURN)

    def finisher(t):
        angle = key(t, [(0, 0), (.30, -2.3), (.42, -2.42), (.50, .85), (.62, .85), (.70, -.6), (.76, .85), (1, 0)])
        anchor = key_vector(t, [(0, READY), (.30, (-.09, .02, 1.36)), (.42, (-.09, .04, 1.40)), (.50, (-.07, -.54, .58)), (.62, (-.07, -.54, .58)), (.70, (-.07, -.34, 1.10)), (.76, (-.07, -.54, .56)), (1, READY)])
        body = fighting_body(stand, t * .3, turn=key(t, [(0, -.72), (.42, -1.0), (.5, -.5), (1, -.72)]), lean=key(t, [(0, .08), (.42, -.10), (.5, .58), (.70, .30), (.76, .60), (1, .08)]), bend=.2, drop=key(t, [(0, .10), (.5, .24), (1, .10)]), push=key(t, [(0, 0), (.5, .20), (.9, .20), (1, 0)]))
        return *body, Shovel(anchor, angle, turn=SWING_TURN)

    def guard(t):
        wave = math.sin(t * math.tau)
        anchor = Vector((.13, -.32, 1.26 + .006 * wave))
        body = fighting_body(stand, t, turn=-.46, lean=.06, twist=-.06, drop=.11 + .005 * wave)
        return *body, Shovel(anchor, -1.45, rear=.03)

    def dig(t):
        angle = key(t, [(0, .95), (.3, 1.30), (.45, 1.0), (.72, .30), (.84, .18), (1, .95)])
        anchor = key_vector(t, [(0, (.03, -.40, .78)), (.3, (.03, -.44, .50)), (.45, (.03, -.42, .60)), (.72, (.01, -.30, 1.02)), (.84, (-.05, -.22, 1.08)), (1, (.03, -.40, .78))])
        body = fighting_body(stand, t, turn=key(t, [(0, -.4), (.72, -.55), (.84, -.2), (1, -.4)]), lean=key(t, [(0, .30), (.3, .62), (.45, .50), (.72, .15), (.84, .10), (1, .30)]), drop=key(t, [(0, .10), (.3, .22), (.72, .08), (1, .10)]))
        return *body, Shovel(anchor, angle, face=Vector((0, -math.sin(angle), math.cos(angle))))

    return {
        'attack_light': (.8, 1, False, light),
        'attack_heavy': (1.35, 1, False, heavy),
        'finisher': (1.4, 1, False, finisher),
        'guard': (2.0, 4, True, guard),
        'dig': (1.8, 2, True, dig),
    }


def carry_clips(stand, idle_pose, walk_pose):
    """Off guard he carries it low in the left hand. At a run he takes it across the chest."""

    def idle(t):
        pose, offset = idle_pose(t)
        for bone in ('upperarm_L', 'forearm_L', 'hand_L'):
            pose.pop(bone, None)
        anchor = IDLE_HOLD + Vector((offset.x * .6, 0, offset.z + .004 * math.sin(t * math.tau)))
        return pose, offset, Shovel(anchor, 0, grip=.12, rear=None, direction=IDLE_TILT, face=Vector((.8, .3, .2)))

    def walk(t):
        pose, drop = walk_pose(t, .42, .98, .06, .30, .024, .30)
        for bone in ('upperarm_L', 'forearm_L', 'hand_L'):
            pose.pop(bone, None)
        sway = math.cos(t * math.tau)
        anchor = IDLE_HOLD + Vector((drop.x, .03 * sway, drop.z))
        return pose, drop, Shovel(anchor, 0, grip=.12, rear=None, direction=IDLE_TILT + Vector((0, -.05 * sway, 0)), face=Vector((.8, .3, .2)))

    def run(t):
        pose, drop = walk_pose(t, .74, 1.5, .24, .2, .036, 1.0, 1.1)
        for bone in ARM_BONES:
            pose.pop(bone, None)
        bob = Vector((0, 0, drop.z * 1.2))
        lead = Vector((.20, -.34, 1.20)) + bob + Vector((0, .03 * math.cos(t * math.tau * 2), 0))
        return pose, drop, Shovel(lead, 0, direction=Vector((-.74, .14, -.60)), face=Vector((.3, -.9, .3)))

    return {
        'armed_idle': (6.0, 4, True, idle, 'L', False),
        'armed_walk': (1.0, 2, True, walk, 'L', False),
        'armed_run': (.66, 2, True, run, 'LR', False),
    }
