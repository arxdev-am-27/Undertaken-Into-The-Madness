import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import type { ISceneLoaderAsyncResult } from '@babylonjs/core/Loading/sceneLoader';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { AssetManager } from '../core/AssetManager';
import { angleDelta, damp } from '../core/Vec3';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import { CharacterModel } from './CharacterModel';
import { useLitMaterials } from './retroMaterials';
import { HORSE, MOTORCAR, Route, gait, nextSpeed, strideStep } from './traffic';
import type { Driving, Point2 } from './traffic';

export type { Point2 } from './traffic';

export interface Plan {
  /** Driven round and round. Close a loop by repeating its first corner. */
  lanes: Point2[][];
  /** Walked back and forth. */
  walks: Point2[][];
  /** Standing at the kerb, horse and all. Heading is the way the horse faces. */
  parked?: { file: string; x: number; z: number; heading: number }[];
}

const VEHICLES = ['prop_carriage.glb', 'prop_rider.glb', 'prop_runabout.glb'];
const PARKED: Driving = { cruise: 0, accelerate: 1, brake: 1, grip: 1 };
const DRIVING: Record<string, Driving> = { 'prop_carriage.glb': HORSE, 'prop_rider.glb': { ...HORSE, cruise: 3.6 }, 'prop_runabout.glb': MOTORCAR };
/** Nose to tail, for keeping a gap. */
const LENGTH: Record<string, number> = { 'prop_carriage.glb': 6, 'prop_rider.glb': 2.6, 'prop_runabout.glb': 2.8 };
/** Townsfolk, students among them. Cloth tints keep two copies of one model from reading as twins. */
/** Who walks the streets: working men and women from the owner's townsfolk sheets, and students from the college. */
export const TOWNSFOLK: [string, [number, number, number]][] = [['chr_townsman.glb', [1, 1, 1]], ['chr_townswoman.glb', [1, 1, 1]], ['chr_student.glb', [1, 1, 1]], ['chr_townsman.glb', [.86, .84, .8]], ['chr_townswoman.glb', [.84, .8, .74]], ['chr_carter.glb', [1, 1, 1]]];
/** The stroll clip covers this many metres a second at normal speed. */
export const STROLL_PACE = 1.5;
/** Half a lane either side of a vehicle's line. */
const LANE_HALF = 1.5;
const STRUCK = 2.3;
const LOOK_AHEAD = 26;

/** One loop turning round at each end of a straight street, keeping to the right both ways. */
export function streetPlan(x: number, from: number, to: number, walks: [number, number, number][]): Plan {
  return {
    lanes: [[{ x, z: from }, { x, z: to }, { x: -x, z: to }, { x: -x, z: from }, { x, z: from }]],
    walks: walks.map(([wx, a, b]) => [{ x: wx, z: a }, { x: wx, z: b }]),
  };
}

/** The Old Quarter ring, in game space, driven both ways on the right. */
export function ringPlan(): Plan {
  const loop = (x: number, z: number): Point2[] => [{ x, z }, { x: -x, z }, { x: -x, z: -z }, { x, z: -z }, { x, z }];
  return { lanes: [loop(68, 48), loop(72, 52).reverse()], walks: [] };
}

interface Legs {
  upper: (TransformNode | null)[];
  lower: (TransformNode | null)[];
  neck: TransformNode | null;
}

interface Vehicle {
  holder: TransformNode;
  body: TransformNode;
  /** Null when parked. */
  route: Route | null;
  drive: Driving;
  length: number;
  along: number;
  speed: number;
  heading: number;
  stride: number;
  horse: Legs | null;
  wheels: { node: TransformNode; radius: number }[];
  cabin: TransformNode | null;
  sway: { roll: number; pitch: number };
  people: CharacterModel[];
}

interface Walker {
  model: CharacterModel;
  a: Point2;
  b: Point2;
  /** 0 at a, 1 at b. */
  t: number;
  forward: boolean;
  speed: number;
  pace: number;
  heading: number;
  side: number;
  /** Seconds left standing still. */
  pause: number;
  until: number;
}

/** Deterministic per day, so a reload shows the same street. */
export function random(seed: number): () => number {
  let s = Math.abs(Math.floor(seed)) % 233280;
  return () => {
    s = (s * 9301 + 49297) % 233280;
    return s / 233280;
  };
}

/** Finds a node by its exact name inside one loaded model. */
export function part(model: ISceneLoaderAsyncResult, name: string): TransformNode | null {
  const node = model.transformNodes.find((item) => item.name === name) ?? model.meshes.find((mesh) => mesh.name === name) ?? null;
  return node ? turnable(node) : null;
}

/**
 * glTF nodes load with a quaternion, and while one is set Babylon ignores `rotation`: legs, wheels and necks
 * driven through `rotation.x` stood still up to v0.4.0. This swaps the quaternion for the same Euler angles.
 */
export function turnable<T extends TransformNode>(node: T): T {
  if (node.rotationQuaternion) {
    node.rotation.copyFrom(node.rotationQuaternion.toEulerAngles());
    node.rotationQuaternion = null;
  }
  return node;
}

/** People and traffic. Scenery that gets out of the way: none of it collides with walls, and it keeps to fixed lines. */
export class StreetLife implements GameSystem {
  private readonly vehicles: Vehicle[] = [];
  private readonly walkers: Walker[] = [];
  private unsubscribe: (() => void) | null = null;
  private player: Point2 | null = null;

  private constructor(private readonly other?: () => Point2, private readonly struck?: () => void) {}

  static async load(scene: Scene, assets: AssetManager, state: GameState, plan: Plan, other?: () => Point2, struck?: () => void): Promise<StreetLife> {
    const life = new StreetLife(other, struck);
    const { phase } = state.calendar;
    const night = phase === 'night';
    const weak = scene.getEngine().getRenderHeight() < 420;
    const seed = state.calendar.day;
    const roll = random(seed * 31 + phase.length);
    const routes = plan.lanes.map((lane) => new Route(lane, 2.6));
    // Vans parked in the street take the place of one moving vehicle, to keep the draw calls in budget.
    const count = routes.length === 0 ? 0 : night ? 1 : Math.max(1, (weak ? 2 : 3) - (plan.parked?.length ? 1 : 0));
    for (let i = 0; i < count; i++) {
      // A gasoline car is a rare sight, and not every day.
      const file = VEHICLES[(seed + i) % (seed % 3 === 0 ? 3 : 2)]!;
      const route = routes[i % routes.length]!;
      const share = Math.ceil(count / routes.length);
      await life.addVehicle(scene, assets, file, route, (route.length / share) * Math.floor(i / routes.length) + roll() * 4, roll);
    }
    for (const { file, x, z, heading } of plan.parked ?? []) {
      await life.addVehicle(scene, assets, file, null, 0, roll);
      const parked = life.vehicles[life.vehicles.length - 1]!;
      parked.holder.position.set(x, 0, z);
      parked.heading = heading;
      parked.holder.rotation.y = heading + Math.PI;
    }
    const people = plan.walks.length === 0 ? 0 : night ? 1 : phase === 'evening' ? 2 : weak ? 2 : 4;
    for (let i = 0; i < people; i++) {
      const [file, tint] = TOWNSFOLK[(seed + i) % TOWNSFOLK.length]!;
      await life.addWalker(scene, assets, file, tint, plan.walks[i % plan.walks.length]!, i, roll);
    }
    return life;
  }

  private async addVehicle(scene: Scene, assets: AssetManager, file: string, route: Route | null, along: number, roll: () => number): Promise<void> {
    const model = await assets.loadModel(file, scene);
    useLitMaterials(model.meshes, scene);
    const holder = new TransformNode(`street_${this.vehicles.length}`, scene);
    const body = new TransformNode(`street_body_${this.vehicles.length}`, scene);
    body.parent = holder;
    model.meshes[0]!.parent = body;
    for (const mesh of model.meshes) {
      mesh.isPickable = false;
      if (mesh.material instanceof StandardMaterial) {
        mesh.material.emissiveColor = new Color3(.12, .12, .12);
        if (mesh.material.diffuseTexture) mesh.material.diffuseTexture.level = 1.7;
      }
    }
    const corners = ['fl', 'fr', 'rl', 'rr'];
    const legs: Legs = { upper: corners.map((c) => part(model, `leg_${c}`)), lower: corners.map((c) => part(model, `shin_${c}`)), neck: part(model, 'neck') };
    const wheels = corners.map((c) => part(model, `wheel_${c}`)).filter((node): node is TransformNode => node !== null).map((node) => {
      const { min, max } = node.getHierarchyBoundingVectors(true);
      return { node, radius: Math.max(0.2, (max.y - min.y) / 2) };
    });
    const drive = route ? DRIVING[file]! : PARKED;
    const vehicle: Vehicle = {
      holder,
      body,
      route,
      drive: { ...drive, cruise: drive.cruise * (0.88 + roll() * 0.2) },
      length: LENGTH[file] ?? 6,
      along,
      speed: 0,
      heading: route ? route.at(along).heading : 0,
      stride: roll(),
      horse: legs.upper.some(Boolean) ? legs : null,
      wheels,
      cabin: part(model, 'cabin'),
      sway: { roll: 0, pitch: 0 },
      people: [],
    };
    // The driver on the box, or the rider in the saddle: townsfolk sitting where the model says.
    for (const [seat, clip] of [['seat_driver', 'sit_reins'], ['seat_rider', 'ride']] as const) {
      const at = part(model, seat);
      if (!at) continue;
      holder.computeWorldMatrix(true);
      body.computeWorldMatrix(true);
      at.computeWorldMatrix(true);
      const where = at.getAbsolutePosition().clone();
      // Carters drive; the odd rider is a townsman.
      const person = await CharacterModel.load(seat === 'seat_driver' ? 'chr_carter.glb' : roll() < 0.5 ? 'chr_townsman.glb' : 'chr_carter.glb', `${holder.name}_${seat}`, scene, assets, false);
      person.root.parent = body;
      person.root.position = new Vector3(where.x, where.y, where.z);
      // Vehicles are built facing -z, people facing +z.
      person.root.rotation.y = Math.PI;
      person.play(clip, true, 1);
      vehicle.people.push(person);
    }
    this.vehicles.push(vehicle);
  }

  private async addWalker(scene: Scene, assets: AssetManager, file: string, tint: [number, number, number], path: Point2[], index: number, roll: () => number): Promise<void> {
    const model = await CharacterModel.load(file, `passer_${index}`, scene, assets);
    if (tint.some((value) => value !== 1)) {
      for (const mesh of model.root.getChildMeshes()) {
        if (mesh.name !== 'blob_shadow' && mesh.material instanceof StandardMaterial) mesh.material.diffuseColor = new Color3(...tint);
      }
    }
    const [a, b] = [path[0]!, path[1]!];
    const forward = index % 2 === 0;
    const pace = 1.15 + roll() * 0.35;
    const sign = forward ? 1 : -1;
    this.walkers.push({ model, a, b, t: 0.1 + roll() * 0.8, forward, speed: pace, pace, heading: Math.atan2((b.x - a.x) * sign, (b.z - a.z) * sign), side: 0.35, pause: 0, until: 4 + roll() * 10 });
  }

  init(_state: GameState, bus: EventBus): void {
    this.unsubscribe = bus.on('player:moved', ({ position }) => {
      this.player = { x: position.x, z: position.z };
    });
  }

  update(dt: number): void {
    if (dt <= 0) return;
    const person = this.other?.() ?? this.player;
    for (const vehicle of this.vehicles) {
      if (vehicle.route) this.drive(vehicle, vehicle.route, person, dt);
      else this.idle(vehicle, dt);
    }
    for (const walker of this.walkers) this.walk(walker, dt);
  }

  /** Metres to the nearest thing in this vehicle's lane ahead: the next vehicle on its route, another crossing it, or a person in the road. */
  private gapAhead(vehicle: Vehicle, person: Point2 | null): number {
    let gap = Infinity;
    const total = vehicle.route!.length;
    for (const other of this.vehicles) {
      if (other === vehicle) continue;
      if (!vehicle.route) continue;
      if (other.route === vehicle.route) {
        const ahead = (((other.along - vehicle.along) % total) + total) % total;
        if (ahead > 0) gap = Math.min(gap, ahead - (other.length + vehicle.length) / 2 + 1);
      } else {
        gap = Math.min(gap, this.inLane(vehicle, other.holder.position.x, other.holder.position.z) - other.length / 2);
      }
    }
    if (person) gap = Math.min(gap, this.inLane(vehicle, person.x, person.z));
    return gap;
  }

  /** How far ahead along the lane a point is, if it stands in the lane at all. */
  private inLane(vehicle: Vehicle, x: number, z: number): number {
    const front = vehicle.length / 2;
    for (let d = 0; d <= LOOK_AHEAD; d += 1) {
      const at = vehicle.route!.at(vehicle.along + d);
      if (Math.hypot(at.x - x, at.z - z) < LANE_HALF) return Math.max(0, d - front);
    }
    return Infinity;
  }

  /** A horse left standing: weight on three legs, a toss of the head now and then. */
  private idle(vehicle: Vehicle, dt: number): void {
    vehicle.stride += dt;
    const t = vehicle.stride;
    if (!vehicle.horse) return;
    const toss = Math.max(0, Math.sin(t * 0.7) - 0.85) * 4;
    if (vehicle.horse.neck) vehicle.horse.neck.rotation.x = 0.12 + Math.sin(t * 0.4) * 0.05 - toss * 0.15;
    // A hind hoof rests on its toe, and changes over now and then.
    const rest = Math.sin(t * 0.13) > 0 ? 2 : 3;
    vehicle.horse.upper.forEach((leg, i) => {
      if (leg) leg.rotation.x = i === rest ? -0.08 : 0;
    });
    vehicle.horse.lower.forEach((leg, i) => {
      if (leg) leg.rotation.x = i === rest ? -0.35 : 0;
    });
  }

  private drive(vehicle: Vehicle, route: Route, person: Point2 | null, dt: number): void {
    const before = vehicle.speed;
    const bend = route.bendAhead(vehicle.along, 10);
    vehicle.speed = nextSpeed(vehicle.speed, vehicle.drive, bend, this.gapAhead(vehicle, person), dt);
    const moved = vehicle.speed * dt;
    vehicle.along += moved;
    const at = route.at(vehicle.along);
    // The body follows its front wheels round a bend instead of snapping to each new heading.
    vehicle.heading += angleDelta(vehicle.heading, at.heading) * damp(6, dt);
    vehicle.holder.position.set(at.x, 0, at.z);
    // Models are built facing -z here, and heading 0 is +z.
    vehicle.holder.rotation.y = vehicle.heading + Math.PI;
    if (person && Math.hypot(person.x - at.x, person.z - at.z) < STRUCK && vehicle.speed > 1) this.struck?.();

    for (const wheel of vehicle.wheels) wheel.node.rotation.x += moved / wheel.radius;
    if (vehicle.horse) {
      vehicle.stride = (vehicle.stride + strideStep(vehicle.speed, dt)) % 1;
      const pose = gait(vehicle.stride, vehicle.speed);
      vehicle.horse.upper.forEach((leg, i) => {
        if (leg) leg.rotation.x = pose.upper[i]!;
      });
      vehicle.horse.lower.forEach((leg, i) => {
        if (leg) leg.rotation.x = pose.lower[i]!;
      });
      if (vehicle.horse.neck) vehicle.horse.neck.rotation.x = pose.nod;
      vehicle.body.position.y = pose.bob;
    }
    // A sprung cabin leans out of a bend and rocks back as the horse takes up the pull.
    const pull = (vehicle.speed - before) / dt;
    const turning = Math.sign(angleDelta(at.heading, route.at(vehicle.along + 2).heading));
    const lean = vehicle.speed * vehicle.speed * at.bend * turning;
    vehicle.sway.roll += (Math.max(-0.06, Math.min(0.06, lean * 0.03)) - vehicle.sway.roll) * damp(3, dt);
    vehicle.sway.pitch += (Math.max(-0.04, Math.min(0.04, -pull * 0.02)) - vehicle.sway.pitch) * damp(3, dt);
    if (vehicle.cabin) {
      vehicle.cabin.rotation.z = vehicle.sway.roll + Math.sin(vehicle.along * 1.7) * 0.006 * Math.min(1, vehicle.speed);
      vehicle.cabin.rotation.x = vehicle.sway.pitch;
    }
  }

  private walk(walker: Walker, dt: number): void {
    const { a, b } = walker;
    const length = Math.hypot(b.x - a.x, b.z - a.z);
    const sign = walker.forward ? 1 : -1;
    const along = Math.atan2((b.x - a.x) * sign, (b.z - a.z) * sign);
    let wanted = walker.pace;

    walker.until -= dt;
    if (walker.pause > 0) {
      walker.pause -= dt;
      wanted = 0;
    } else if (walker.until <= 0) {
      // Now and then someone stops: a shop window, a watch looked at.
      walker.pause = 2 + ((walker.t * 97) % 1) * 4;
      walker.until = 9 + ((walker.t * 131) % 1) * 14;
    }

    const x = a.x + (b.x - a.x) * walker.t;
    const z = a.z + (b.z - a.z) * walker.t;
    // Keep to the right, and step round the man in the black coat rather than through him.
    let side = 0.35;
    if (this.player) {
      const dx = this.player.x - x;
      const dz = this.player.z - z;
      const ahead = dx * Math.sin(along) + dz * Math.cos(along);
      const across = dx * Math.cos(along) - dz * Math.sin(along);
      if (ahead > -0.5 && ahead < 3 && Math.abs(across - walker.side) < 1.1) {
        side = across > walker.side ? -0.9 : 0.9;
        wanted = ahead < 1.1 ? 0 : Math.min(wanted, 0.8);
      }
    }
    walker.side += (side - walker.side) * damp(2.5, dt);
    walker.speed += (wanted - walker.speed) * damp(wanted > walker.speed ? 2.5 : 5, dt);

    // At the end of the walk, slow, turn round and come back.
    const left = walker.forward ? (1 - walker.t) * length : walker.t * length;
    if (left < 0.6) {
      walker.speed = Math.min(walker.speed, 0.3);
      if (left <= 0.05) walker.forward = !walker.forward;
    }
    walker.t = Math.max(0, Math.min(1, walker.t + (walker.speed * dt * sign) / length));
    if (walker.speed > 0.05) walker.heading += angleDelta(walker.heading, along) * damp(5, dt);

    // Right of travel is (cos h, -sin h) on this game's axes.
    walker.model.root.position.set(x + Math.cos(along) * walker.side, 0.15, z - Math.sin(along) * walker.side);
    walker.model.root.rotation.y = walker.heading;
    if (walker.speed < 0.15) walker.model.play('idle');
    else walker.model.play('stroll', true, Math.max(0.4, walker.speed / STROLL_PACE));
  }

  dispose(): void {
    this.unsubscribe?.();
    this.unsubscribe = null;
  }
}
