/**
 * How street traffic moves, kept free of the engine so it can be tested.
 *
 * The rules follow the way open-world games move ambient traffic: each vehicle rides a smooth curve,
 * eases into its speed and out of it, slows for a bend, and keeps a gap to whatever is ahead of it,
 * braking harder the closer that is. Horses walk in four beats and trot in two.
 */

export interface Point2 {
  x: number;
  z: number;
}

export interface RoutePoint extends Point2 {
  heading: number;
  /** 1 / radius of the bend here, 0 on a straight. */
  bend: number;
}

const ARC_STEPS = 8;

/** A path with its corners rounded off, measured in metres along it. */
export class Route {
  readonly points: Point2[];
  private readonly lengths: number[] = [0];
  private readonly bends: number[] = [];
  readonly closed: boolean;

  constructor(corners: Point2[], radius = 6) {
    const first = corners[0]!;
    const last = corners[corners.length - 1]!;
    this.closed = corners.length > 2 && Math.hypot(first.x - last.x, first.z - last.z) < 0.01;
    const ring = this.closed ? corners.slice(0, -1) : corners;
    const points: Point2[] = [];
    const bends: number[] = [];
    // Which corner each point belongs to, so a straight between two corners isn't taken for a bend.
    const owner: number[] = [];
    for (let i = 0; i < ring.length; i++) {
      const at = ring[i]!;
      const end = !this.closed && (i === 0 || i === ring.length - 1);
      if (end) {
        points.push(at);
        bends.push(0);
        owner.push(-1);
        continue;
      }
      const before = ring[(i - 1 + ring.length) % ring.length]!;
      const after = ring[(i + 1) % ring.length]!;
      const inX = at.x - before.x;
      const inZ = at.z - before.z;
      const outX = after.x - at.x;
      const outZ = after.z - at.z;
      const inLength = Math.hypot(inX, inZ);
      const outLength = Math.hypot(outX, outZ);
      const turn = Math.acos(Math.max(-1, Math.min(1, (inX * outX + inZ * outZ) / (inLength * outLength))));
      if (turn < 0.01) {
        points.push(at);
        bends.push(0);
        owner.push(-1);
        continue;
      }
      // The arc can't use more than half of either side.
      const cut = Math.min(radius * Math.tan(turn / 2), inLength / 2, outLength / 2);
      const r = cut / Math.tan(turn / 2);
      const from = { x: at.x - (inX / inLength) * cut, z: at.z - (inZ / inLength) * cut };
      const to = { x: at.x + (outX / outLength) * cut, z: at.z + (outZ / outLength) * cut };
      // A quadratic curve through the corner is close enough to a circle at these angles.
      for (let step = 0; step <= ARC_STEPS; step++) {
        const t = step / ARC_STEPS;
        const a = (1 - t) * (1 - t);
        const b = 2 * (1 - t) * t;
        const c = t * t;
        points.push({ x: a * from.x + b * at.x + c * to.x, z: a * from.z + b * at.z + c * to.z });
        bends.push(1 / r);
        owner.push(i);
      }
    }
    if (this.closed) {
      points.push(points[0]!);
      bends.push(bends[0]!);
      owner.push(owner[0]!);
    }
    this.points = points;
    // A segment bends only where both its ends lie on the same corner's arc.
    this.bends = points.map((_, i) => (i + 1 < points.length && owner[i]! >= 0 && owner[i] === owner[i + 1] ? bends[i]! : 0));
    for (let i = 1; i < points.length; i++) {
      this.lengths.push(this.lengths[i - 1]! + Math.hypot(points[i]!.x - points[i - 1]!.x, points[i]!.z - points[i - 1]!.z));
    }
  }

  get length(): number {
    return this.lengths[this.lengths.length - 1]!;
  }

  /** Where `distance` along the route lands. A loop wraps round; a line stops at its ends. */
  at(distance: number): RoutePoint {
    const total = this.length;
    const d = this.closed ? ((distance % total) + total) % total : Math.max(0, Math.min(total, distance));
    let low = 0;
    let high = this.lengths.length - 1;
    while (high - low > 1) {
      const middle = (low + high) >> 1;
      if (this.lengths[middle]! <= d) low = middle;
      else high = middle;
    }
    const a = this.points[low]!;
    const b = this.points[high]!;
    const span = this.lengths[high]! - this.lengths[low]!;
    const t = span > 0 ? (d - this.lengths[low]!) / span : 0;
    return {
      x: a.x + (b.x - a.x) * t,
      z: a.z + (b.z - a.z) * t,
      heading: Math.atan2(b.x - a.x, b.z - a.z),
      bend: this.bends[low]!,
    };
  }

  /** The tightest bend in the next `ahead` metres, so a driver slows before it, not in it. */
  bendAhead(distance: number, ahead: number): number {
    let worst = 0;
    for (let d = 0; d <= ahead; d += 2) worst = Math.max(worst, this.at(distance + d).bend);
    return worst;
  }
}

export interface Driving {
  /** Metres per second it likes to travel at. */
  cruise: number;
  /** Metres per second squared, speeding up. */
  accelerate: number;
  /** Metres per second squared, a firm stop. */
  brake: number;
  /** How hard it may lean into a bend: the most sideways pull, in metres per second squared. */
  grip: number;
}

export const HORSE: Driving = { cruise: 3.2, accelerate: 0.9, brake: 2.6, grip: 1.6 };
export const MOTORCAR: Driving = { cruise: 5.5, accelerate: 1.4, brake: 3.4, grip: 2.4 };
/** Keeps this far back from anything ahead, nose to tail, once stopped. */
export const STOP_GAP = 3.2;

/**
 * The speed to hold this frame. It eases toward the cruise, takes bends at a speed the grip allows,
 * and brakes to stop `STOP_GAP` short of anything `gap` metres ahead.
 */
export function nextSpeed(speed: number, drive: Driving, bend: number, gap: number, dt: number): number {
  let wanted = drive.cruise;
  if (bend > 0) wanted = Math.min(wanted, Math.sqrt(drive.grip / bend));
  if (Number.isFinite(gap)) {
    // Fast enough that braking now still stops in the room left.
    const room = Math.max(0, gap - STOP_GAP);
    wanted = Math.min(wanted, Math.sqrt(2 * drive.brake * 0.6 * room));
  }
  if (wanted > speed) return Math.min(wanted, speed + drive.accelerate * dt);
  return Math.max(wanted, speed - drive.brake * dt);
}

export interface Gait {
  /** Each leg's swing at the shoulder or hip, and its bend at the knee or hock, in radians: front left, front right, hind left, hind right. */
  upper: [number, number, number, number];
  lower: [number, number, number, number];
  /** Rise and fall of the body, in metres. */
  bob: number;
  /** The head's nod, in radians. */
  nod: number;
}

/** Above this the horse trots. */
export const TROT_FROM = 2.4;
const WALK_STRIDE = 1.7;
const TROT_STRIDE = 2.6;

/** How far through one full stride a horse at `speed` gets in `dt`. */
export function strideStep(speed: number, dt: number): number {
  return Math.abs(speed) * dt / (Math.abs(speed) >= TROT_FROM ? TROT_STRIDE : WALK_STRIDE);
}

/**
 * The legs at `phase` (0 to 1) of a stride. The walk is four beats, left hind, left fore, right hind, right fore,
 * with three feet down at any time. The trot moves diagonal pairs together.
 * A leg swings forward with its knee folded, and pushes back with it straight.
 */
export function gait(phase: number, speed: number): Gait {
  const moving = Math.min(1, Math.abs(speed) / 0.6);
  const trot = Math.abs(speed) >= TROT_FROM;
  // Front left, front right, hind left, hind right.
  const offsets = trot ? [0, 0.5, 0.5, 0] : [0.25, 0.75, 0, 0.5];
  const reach = (trot ? 0.5 : 0.38) * moving;
  const upper = [0, 0, 0, 0] as Gait['upper'];
  const lower = [0, 0, 0, 0] as Gait['lower'];
  offsets.forEach((offset, leg) => {
    const p = (((phase + offset) % 1) + 1) % 1;
    // A third of the stride in the air going forward, the rest on the ground pushing back.
    const air = trot ? 0.42 : 0.3;
    const front = leg < 2;
    if (p < air) {
      const t = p / air;
      upper[leg] = -reach + 2 * reach * (t * t * (3 - 2 * t));
      // The fore knee folds back; the hind hock folds forward.
      lower[leg] = (front ? 1 : -1) * Math.sin(t * Math.PI) * (trot ? 1.2 : 0.9) * moving;
    } else {
      const t = (p - air) / (1 - air);
      upper[leg] = reach - 2 * reach * t;
      lower[leg] = 0;
    }
  });
  const beats = trot ? 2 : 4;
  return {
    upper,
    lower,
    bob: Math.abs(Math.sin(phase * Math.PI * beats)) * (trot ? 0.05 : 0.018) * moving,
    nod: Math.sin(phase * Math.PI * 2 * (trot ? 2 : 2) + 0.6) * (trot ? 0.04 : 0.09) * moving,
  };
}
