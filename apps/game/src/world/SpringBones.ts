export interface Point {
  x: number;
  y: number;
  z: number;
}

/** A capsule the cloth can't pass through. */
export interface Collider {
  a: Point;
  b: Point;
  radius: number;
}

export interface SpringSettings {
  /** Swings a second. Heavy cloth is slow: too high and it wobbles like jelly. */
  hz: number;
  /** 0 swings for ever, 1 settles with no overshoot. Must stay under 1. */
  damping: number;
  /** How far it hangs behind a moving body, in seconds of that body's travel. */
  trail: number;
  /** Metres per second squared. */
  gravity: number;
  /** How much the wind moves it. */
  wind: number;
  /** The furthest the tip may stray from its resting place, as a share of the bone's length. */
  reach: number;
}

/** How quickly the body's speed is forgotten, per second, so the trail doesn't twitch with every footfall. */
const TRAIL_EASE = 8;

function closestOnSegment({ a, b }: Collider, p: Point): Point {
  const abX = b.x - a.x;
  const abY = b.y - a.y;
  const abZ = b.z - a.z;
  const lengthSquared = abX * abX + abY * abY + abZ * abZ;
  const t = lengthSquared === 0 ? 0 : Math.min(1, Math.max(0, ((p.x - a.x) * abX + (p.y - a.y) * abY + (p.z - a.z) * abZ) / lengthSquared));
  return { x: a.x + abX * t, y: a.y + abY * t, z: a.z + abZ * t };
}

/**
 * One swinging tip. Only the tip moves: the head is wherever the skeleton puts it, and the distance between them never changes.
 * The spring is solved exactly over whatever time passed, so uneven frames, which every phone has, can't shake it.
 */
export class SpringJoint {
  tail: Point = { x: 0, y: 0, z: 0 };
  private target: Point = { x: 0, y: 0, z: 0 };
  private velocity: Point = { x: 0, y: 0, z: 0 };
  private body: Point = { x: 0, y: 0, z: 0 };
  private lastRest: Point = { x: 0, y: 0, z: 0 };

  constructor(readonly length: number, private readonly settings: SpringSettings) {}

  /** The furthest the tip may stray from rest, in metres. */
  get limit(): number {
    return this.length * this.settings.reach;
  }

  reset(tail: Point): void {
    this.tail = { ...tail };
    this.target = { ...tail };
    this.lastRest = { ...tail };
    this.velocity = { x: 0, y: 0, z: 0 };
    this.body = { x: 0, y: 0, z: 0 };
  }

  /** `rest` is where the tip would be with no lag. `wind` is a world direction scaled by its strength. */
  step(dt: number, head: Point, rest: Point, colliders: readonly Collider[], wind: Point): void {
    const { hz, damping, trail, gravity, wind: catches } = this.settings;
    const { tail, target: lastTarget, velocity, body, lastRest } = this;
    const omega = 2 * Math.PI * hz;
    const pressed = 1 / (omega * omega);

    const ease = 1 - Math.exp(-TRAIL_EASE * dt);
    const nextBody = {
      x: body.x + ((rest.x - lastRest.x) / dt - body.x) * ease,
      y: body.y + ((rest.y - lastRest.y) / dt - body.y) * ease,
      z: body.z + ((rest.z - lastRest.z) / dt - body.z) * ease,
    };
    const target = {
      x: rest.x - nextBody.x * trail + wind.x * catches * pressed,
      y: rest.y - nextBody.y * trail - gravity * pressed,
      z: rest.z - nextBody.z * trail + wind.z * catches * pressed,
    };

    // A damped spring chasing a target moving at a steady speed has an exact answer, good for any dt.
    const decay = omega * damping;
    const swing = omega * Math.sqrt(1 - damping * damping);
    const fade = Math.exp(-decay * dt);
    const cos = Math.cos(swing * dt);
    const sin = Math.sin(swing * dt);
    const offsetKeeps = fade * (cos + (decay / swing) * sin);
    const offsetFromSpeed = (fade * sin) / swing;
    const speedKeeps = fade * (cos - (decay / swing) * sin);
    const speedFromOffset = -fade * sin * (omega * omega) / swing;
    const solved = (axis: 'x' | 'y' | 'z') => {
      const moved = (target[axis] - lastTarget[axis]) / dt;
      const offset = tail[axis] - lastTarget[axis];
      const speed = velocity[axis] - moved;
      return {
        at: target[axis] + offsetKeeps * offset + offsetFromSpeed * speed,
        speed: moved + speedKeeps * speed + speedFromOffset * offset,
      };
    };
    const x = solved('x');
    const y = solved('y');
    const z = solved('z');
    const free = { x: x.at, y: y.at, z: z.at };
    const next = { ...free };

    for (const collider of colliders) {
      const near = closestOnSegment(collider, next);
      const dx = next.x - near.x;
      const dy = next.y - near.y;
      const dz = next.z - near.z;
      const distance = Math.hypot(dx, dy, dz);
      if (distance >= collider.radius) continue;
      // Dead centre has no way out, so it picks one.
      const out = distance === 0 ? 0 : collider.radius / distance;
      next.x = near.x + (distance === 0 ? collider.radius : dx * out);
      next.y = near.y + dy * out;
      next.z = near.z + dz * out;
    }

    const strayX = next.x - rest.x;
    const strayY = next.y - rest.y;
    const strayZ = next.z - rest.z;
    const stray = Math.hypot(strayX, strayY, strayZ);
    const { limit } = this;
    if (stray > limit) {
      next.x = rest.x + (strayX / stray) * limit;
      next.y = rest.y + (strayY / stray) * limit;
      next.z = rest.z + (strayZ / stray) * limit;
    }

    const dx = next.x - head.x;
    const dy = next.y - head.y;
    const dz = next.z - head.z;
    const scale = this.length / (Math.hypot(dx, dy, dz) || 1);
    const done = { x: head.x + dx * scale, y: head.y + dy * scale, z: head.z + dz * scale };
    // Whatever the body or the limit took off the tip comes off its speed too, so it stops rather than bouncing.
    this.velocity = {
      x: x.speed + (done.x - free.x) / dt,
      y: y.speed + (done.y - free.y) / dt,
      z: z.speed + (done.z - free.z) / dt,
    };
    this.tail = done;
    this.target = target;
    this.lastRest = { ...rest };
    this.body = nextBody;
  }
}

/** Slow gusts, so a figure standing still outdoors is never quite still. */
export function windAt(time: number, strength: number): Point {
  const gust = 0.6 + 0.4 * Math.sin(time * 0.7) * Math.sin(time * 1.9 + 1);
  const flutter = 1 + 0.35 * Math.sin(time * 5.3) * Math.sin(time * 3.1);
  return { x: strength * gust * flutter, y: 0, z: strength * 0.45 * gust * Math.sin(time * 0.4) };
}
