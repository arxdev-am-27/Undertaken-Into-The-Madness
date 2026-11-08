import { angleDelta } from '../core/Vec3';
import type { CombatActor } from './CombatActor';

/** Attack windows are arcs in front of the attacker. Weapon meshes never take part. */
export function inArc(attacker: Pick<CombatActor, 'x' | 'z' | 'heading'>, target: Pick<CombatActor, 'x' | 'z'>, range: number, arcDegrees: number): boolean {
  const dx = target.x - attacker.x;
  const dz = target.z - attacker.z;
  if (Math.hypot(dx, dz) > range) return false;
  return Math.abs(angleDelta(attacker.heading, Math.atan2(dx, dz))) <= ((arcDegrees / 2) * Math.PI) / 180;
}

/** Blocks and parries only work against hits from the front half. */
export function facing(defender: CombatActor, attacker: CombatActor): boolean {
  return Math.abs(angleDelta(defender.heading, Math.atan2(attacker.x - defender.x, attacker.z - defender.z))) <= Math.PI / 2;
}
