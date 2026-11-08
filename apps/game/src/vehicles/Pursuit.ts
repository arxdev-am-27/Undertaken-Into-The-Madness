import { vehicleData } from './VehicleData';

export type PursuitResult = 'chasing' | 'escaped' | 'caught';

interface Crumb {
  x: number;
  z: number;
}

/** A mounted constable, who follows the hearse's own track. It keeps him on the road with no road graph, and fog is what shakes him. */
export class Pursuit {
  x = 0;
  z = 0;
  heading = 0;
  active = false;
  /** 0 to 1. Full means a hand on the collar. */
  caught = 0;
  private trail: Crumb[] = [];
  private unseen = 0;
  private sample = 0;

  /** Starts a little behind the hearse. */
  start(x: number, z: number): void {
    Object.assign(this, { x, z, active: true, caught: 0, unseen: 0, trail: [] });
  }

  stop(): void {
    this.active = false;
  }

  get distance(): number {
    const last = this.trail[this.trail.length - 1];
    return last ? Math.hypot(last.x - this.x, last.z - this.z) : Infinity;
  }

  update(dt: number, target: Crumb & { speed: number }, sightFactor: number): PursuitResult {
    if (!this.active) return 'escaped';
    const { speed, trailSeconds, catchDistance, catchSeconds, catchBelowSpeed, fadeSeconds, sight } = vehicleData.pursuit;
    this.sample -= dt;
    if (this.sample <= 0) {
      this.sample = trailSeconds / 4;
      this.trail.push({ x: target.x, z: target.z });
    }
    let budget = speed * dt;
    while (budget > 0 && this.trail.length > 0) {
      const crumb = this.trail[0]!;
      const dx = crumb.x - this.x;
      const dz = crumb.z - this.z;
      const length = Math.hypot(dx, dz);
      if (length <= budget) {
        this.x = crumb.x;
        this.z = crumb.z;
        budget -= length;
        this.trail.shift();
        continue;
      }
      this.x += (dx / length) * budget;
      this.z += (dz / length) * budget;
      this.heading = Math.atan2(dx, dz);
      budget = 0;
    }

    const gap = Math.hypot(target.x - this.x, target.z - this.z);
    if (gap < catchDistance && Math.abs(target.speed) < catchBelowSpeed) this.caught += dt / catchSeconds;
    else this.caught = Math.max(0, this.caught - dt / catchSeconds / 2);
    if (this.caught >= 1) return 'caught';
    this.unseen = gap > sight / sightFactor ? this.unseen + dt : 0;
    if (this.unseen >= fadeSeconds) {
      this.active = false;
      return 'escaped';
    }
    return 'chasing';
  }
}
