import { angleDelta } from '../core/Vec3';
import { stealth } from './StealthData';

export interface Posture {
  lanternOpen: boolean;
  crouched: boolean;
  running: boolean;
  hooded: boolean;
  /** Stealth down from Agitated up. */
  agitated: boolean;
}

/** How far away the player can be picked out. Each hiding habit multiplies in. */
export function sightRange(base: number, posture: Posture, fog = 1): number {
  const { sight } = stealth;
  return base
    * (posture.lanternOpen ? sight.lanternOpen : sight.lanternShut)
    * (posture.crouched ? sight.crouched : 1)
    * (posture.running ? sight.running : 1)
    * (posture.hooded ? stealth.hood.sight : 1)
    * (posture.agitated ? sight.agitated : 1)
    / fog;
}

export function inSightCone(fromX: number, fromZ: number, heading: number, toX: number, toZ: number, range: number): boolean {
  const dx = toX - fromX;
  const dz = toZ - fromZ;
  if (Math.hypot(dx, dz) > range) return false;
  return Math.abs(angleDelta(heading, Math.atan2(dx, dz))) <= ((stealth.sight.coneDegrees / 2) * Math.PI) / 180;
}

/** Rises while the player is seen, faster up close, and fades when they're not. 1 means spotted. */
export class Awareness {
  level = 0;

  update(dt: number, seen: boolean, distance: number, range: number): void {
    const { gainPerSecond, lossPerSecond } = stealth.awareness;
    if (seen) this.level = Math.min(1, this.level + dt * gainPerSecond * (1.6 - (distance / range) * 1.2));
    else this.level = Math.max(0, this.level - dt * lossPerSecond);
  }
}
