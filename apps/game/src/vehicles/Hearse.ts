import { angleDelta, clamp } from '../core/Vec3';
import { vehicleData } from './VehicleData';
import type { Handling } from './VehicleData';

export interface DriveInput {
  /** -1 to 1. */
  throttle: number;
  steer: number;
  brake: boolean;
}

/** Arcade handling with weight: the nose turns first and the body's momentum follows. No suspension, no drivetrain. */
export class Hearse {
  x = 0;
  z = 0;
  heading = 0;
  /** Signed, along the nose. */
  speed = 0;
  /** World-space velocity, which lags the nose. */
  private vx = 0;
  private vz = 0;
  charge = 1;
  /** Hearse by default. The runabout and garage upgrades replace it. */
  stats: Handling = vehicleData.hearse;
  /** Seconds left of a dead engine. */
  stalled = 0;

  get flat(): boolean {
    return this.charge <= 0;
  }

  private get top(): number {
    return this.flat ? this.stats.flatSpeed : this.stats.topSpeed;
  }

  place(x: number, z: number, heading: number, charge: number): void {
    Object.assign(this, { x, z, heading, charge, speed: 0, vx: 0, vz: 0 });
  }

  update(dt: number, input: DriveInput): void {
    const { steer, brake } = input;
    let { throttle } = input;
    const { acceleration, braking, drag, turnRate, turnFade, grip, reverseSpeed, chargePerMetre, topSpeed } = this.stats;
    let { speed } = this;
    if (this.stalled > 0) {
      this.stalled = Math.max(0, this.stalled - dt);
      throttle = 0;
    }
    if (brake || (throttle !== 0 && Math.sign(throttle) !== Math.sign(speed) && Math.abs(speed) > 0.3)) {
      speed -= Math.sign(speed) * Math.min(Math.abs(speed), braking * dt);
    } else if (throttle !== 0) {
      speed += throttle * acceleration * dt;
    } else {
      speed -= Math.sign(speed) * Math.min(Math.abs(speed), drag * dt);
    }
    this.speed = clamp(speed, -reverseSpeed, this.top);

    // Steering needs rolling wheels, and bites less as speed builds.
    const pace = Math.abs(this.speed) / topSpeed;
    const authority = Math.min(1, Math.abs(this.speed) / 2.5) * (1 - pace * turnFade);
    this.heading += steer * turnRate * authority * Math.sign(this.speed || 1) * dt;

    const hold = 1 - Math.exp(-grip * dt);
    const wantedX = Math.sin(this.heading) * this.speed;
    const wantedZ = Math.cos(this.heading) * this.speed;
    this.vx += (wantedX - this.vx) * hold;
    this.vz += (wantedZ - this.vz) * hold;
    this.x += this.vx * dt;
    this.z += this.vz * dt;
    this.charge = Math.max(0, this.charge - Math.hypot(this.vx, this.vz) * dt * chargePerMetre);
  }

  /** A wall stops it dead and throws it back a little. */
  bump(): void {
    this.vx *= -0.3;
    this.vz *= -0.3;
    this.speed *= -0.3;
  }

  get drift(): number {
    return Math.abs(angleDelta(this.heading, Math.atan2(this.vx, this.vz)));
  }
}
