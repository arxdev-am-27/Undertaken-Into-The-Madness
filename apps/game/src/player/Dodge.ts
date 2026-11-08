import { Config } from '../core/Config';

export type DodgeKind = 'forward' | 'back';

/** Speed falls from its peak to a stop, which gives the step its beat of recovery. Covers exactly `distance`. */
export function dodgeSpeed(kind: DodgeKind, time: number): number {
  const { duration, distance } = Config.player.dodge[kind];
  const progress = Math.min(time / duration, 1);
  return 1.5 * (distance / duration) * (1 - progress * progress);
}

/** Anselm's evasive step, with a press buffer. M3's combat adds i-frames and stamina on top of this. */
export class Dodge {
  kind: DodgeKind | null = null;
  /** True on the frame a new step begins. */
  started = false;
  velocityX = 0;
  velocityZ = 0;
  private directionX = 0;
  private directionZ = 0;
  private time = 0;
  private buffered = 0;

  /** True during the part of the move that hits pass through. */
  get invulnerable(): boolean {
    if (!this.kind) return false;
    const [from, to] = Config.player.dodge[this.kind].iFrames;
    return this.time >= from && this.time <= to;
  }

  /** `wantX`/`wantZ` is the world direction being pushed, or zero to step back from `heading`. `allowed` is asked once a step is about to start. */
  update(dt: number, pressed: boolean, wantX: number, wantZ: number, heading: number, allowed: () => boolean = () => true): void {
    this.started = false;
    this.buffered = pressed ? Config.player.dodge.bufferSeconds : Math.max(0, this.buffered - dt);

    if (this.kind) {
      this.time += dt;
      if (this.time >= Config.player.dodge[this.kind].duration) this.kind = null;
    }
    if (!this.kind && this.buffered > 0 && allowed()) this.begin(wantX, wantZ, heading);

    const speed = this.kind ? dodgeSpeed(this.kind, this.time) : 0;
    this.velocityX = this.directionX * speed;
    this.velocityZ = this.directionZ * speed;
  }

  private begin(wantX: number, wantZ: number, heading: number): void {
    const length = Math.hypot(wantX, wantZ);
    this.kind = length > 0.01 ? 'forward' : 'back';
    this.directionX = length > 0.01 ? wantX / length : -Math.sin(heading);
    this.directionZ = length > 0.01 ? wantZ / length : -Math.cos(heading);
    this.time = 0;
    this.buffered = 0;
    this.started = true;
  }
}
