import { Matrix, Quaternion, Vector3 } from '@babylonjs/core/Maths/math.vector';
import type { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import type { Scene } from '@babylonjs/core/scene';
import { SpringJoint, windAt } from './SpringBones';
import type { Collider, Point, SpringSettings } from './SpringBones';

/** The spring is exact at any step, so this only stops a long stall from counting as a burst of speed. */
const LONGEST_STEP = 1 / 4;
/** Further than this in a frame is a teleport, not movement. */
const JUMP = 2.5;

const GROUPS: [RegExp, number, SpringSettings][] = [
  [/^sp_coat_.._1/, 0.24, { hz: 1.6, damping: 0.68, trail: 0.012, gravity: 0.3, wind: 0.5, reach: 0.3 }],
  [/^sp_coat_.._2/, 0.26, { hz: 1.4, damping: 0.65, trail: 0.02, gravity: 0.3, wind: 0.5, reach: 0.4 }],
  [/^sp_hair/, 0.15, { hz: 2.2, damping: 0.55, trail: 0.01, gravity: 0.2, wind: 0.5, reach: 0.45 }],
  [/^sp_hood/, 0.1, { hz: 2.4, damping: 0.7, trail: 0.008, gravity: 0.3, wind: 0.2, reach: 0.25 }],
  [/^sp_cape/, 0.27, { hz: 1.5, damping: 0.68, trail: 0.014, gravity: 0.3, wind: 0.5, reach: 0.35 }],
  [/^sp_cloak_._1/, 0.3, { hz: 1.5, damping: 0.72, trail: 0.01, gravity: 0.3, wind: 0.3, reach: 0.22 }],
  [/^sp_cloak_._2/, 0.32, { hz: 1.3, damping: 0.68, trail: 0.014, gravity: 0.3, wind: 0.4, reach: 0.3 }],
  [/^sp_cloak_._3/, 0.36, { hz: 1.2, damping: 0.65, trail: 0.02, gravity: 0.3, wind: 0.5, reach: 0.38 }],
];

const BODY: [string, string, number][] = [
  ['thigh_L', 'shin_L', 0.12],
  ['thigh_R', 'shin_R', 0.12],
  ['shin_L', 'foot_L', 0.1],
  ['shin_R', 'foot_R', 0.1],
  ['hips', 'chest', 0.2],
];

interface Link {
  node: TransformNode;
  parent: TransformNode;
  rest: Quaternion;
  joint: SpringJoint;
  stray: number;
}

const toPoint = ({ x, y, z }: Vector3): Point => ({ x, y, z });

/** Swings a character's `sp_` bones after the animation has posed the rest, and keeps them clear of the body. */
export class ClothRig {
  private readonly links: Link[] = [];
  private readonly chain: TransformNode[] = [];
  private readonly colliders: Collider[] = [];
  private readonly bodyNodes: [TransformNode, TransformNode, number][] = [];
  private readonly mirror: TransformNode;
  private fresh = true;
  private time = 0;
  /** The largest swing last frame, in metres at the tip. For tests. */
  swing = 0;

  /** Every piece's stray from rest, in metres, and how much of its limit that is. For tests. */
  strays(): { name: string; stray: number; limit: number }[] {
    return this.links.map(({ node, joint, stray }) => ({ name: node.name, stray, limit: joint.limit }));
  }

  constructor(private readonly scene: Scene, root: TransformNode, mirror: TransformNode) {
    this.mirror = mirror;
    const nodes = root.getDescendants(false, (node) => node.name.startsWith('sp_')) as TransformNode[];
    const depth = (node: TransformNode) => {
      let count = 0;
      for (let at = node.parent; at; at = at.parent) count++;
      return count;
    };
    for (const node of nodes.sort((a, b) => depth(a) - depth(b))) {
      const group = GROUPS.find(([pattern]) => pattern.test(node.name));
      if (!group || !node.rotationQuaternion) continue;
      this.links.push({ node, parent: node.parent as TransformNode, rest: node.rotationQuaternion.clone(), joint: new SpringJoint(group[1], group[2]), stray: 0 });
    }
    const named = (name: string) => root.getDescendants(false, (node) => node.name === name)[0] as TransformNode | undefined;
    for (const [from, to, radius] of BODY) {
      const a = named(from);
      const b = named(to);
      if (a && b) this.bodyNodes.push([a, b, radius]);
    }
    // Every node above a spring bone, top first, so world matrices can be brought up to date after the animation.
    const wanted = new Set<TransformNode>();
    for (const start of [...this.links.map((link) => link.parent), ...this.bodyNodes.flatMap(([a, b]) => [a, b])]) {
      for (let at: TransformNode | null = start; at; at = at.parent as TransformNode | null) wanted.add(at);
    }
    this.chain = [...wanted].sort((a, b) => depth(a) - depth(b));
  }

  get active(): boolean {
    return this.links.length > 0;
  }

  update(dt: number): void {
    const step = Math.min(dt, LONGEST_STEP);
    if (step <= 0) return;
    this.time += step;
    for (const node of this.chain) node.computeWorldMatrix(true);
    this.colliders.length = 0;
    for (const [a, b, radius] of this.bodyNodes) this.colliders.push({ a: toPoint(a.absolutePosition), b: toPoint(b.absolutePosition), radius });

    const strength = (this.scene.metadata as { wind?: number } | null)?.wind ?? 0;
    const wind = windAt(this.time, strength);
    const rootWorld = this.mirror.getWorldMatrix();
    const toInner = rootWorld.clone().invert();
    const parentInner = new Matrix();
    const parentRotation = new Quaternion();
    const scratchScale = new Vector3();
    const scratchPosition = new Vector3();
    this.swing = 0;

    for (const link of this.links) {
      const { node, parent, rest, joint } = link;
      parent.getWorldMatrix().multiplyToRef(toInner, parentInner);
      parentInner.decompose(scratchScale, parentRotation, scratchPosition);

      // The maths runs inside the model's mirrored root, where rotations stay clean. Only the tips live in the world.
      const headInner = Vector3.TransformCoordinates(node.position, parentInner);
      const posed = parentRotation.multiply(rest);
      const along = new Vector3(0, 1, 0).rotateByQuaternionToRef(posed, new Vector3());
      const restInner = headInner.add(along.scale(joint.length));
      const head = toPoint(Vector3.TransformCoordinates(headInner, rootWorld));
      const restTail = toPoint(Vector3.TransformCoordinates(restInner, rootWorld));

      if (this.fresh || Math.hypot(joint.tail.x - restTail.x, joint.tail.y - restTail.y, joint.tail.z - restTail.z) > JUMP) joint.reset(restTail);
      joint.step(step, head, restTail, this.colliders, wind);
      link.stray = Math.hypot(joint.tail.x - restTail.x, joint.tail.y - restTail.y, joint.tail.z - restTail.z);
      this.swing = Math.max(this.swing, link.stray);

      const tipInner = Vector3.TransformCoordinates(new Vector3(joint.tail.x, joint.tail.y, joint.tail.z), toInner);
      const wanted = tipInner.subtract(headInner).normalize();
      const turn = new Quaternion();
      Quaternion.FromUnitVectorsToRef(along.normalize(), wanted, turn);
      const inverse = Quaternion.Inverse(parentRotation);
      node.rotationQuaternion!.copyFrom(inverse.multiply(turn.multiply(posed)));
      node.computeWorldMatrix(true);
    }
    this.fresh = false;
  }
}
