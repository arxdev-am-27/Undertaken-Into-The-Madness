import { angleDelta } from '../core/Vec3';
import type { CombatActor } from './CombatActor';

const ASSIST_RANGE = 3.4;
const ASSIST_CONE = 1.3;
const LOCK_RANGE = 14;

function distance(from: CombatActor, to: CombatActor): number {
  return Math.hypot(to.x - from.x, to.z - from.z);
}

const fighting = (actor: CombatActor) => actor.state !== 'dead' && actor.state !== 'finished';

/** Touch assist: the closest enemy roughly in front, so a swing doesn't need aiming by thumb. */
export function assistTarget(player: CombatActor, enemies: CombatActor[]): CombatActor | null {
  let best: CombatActor | null = null;
  let bestScore = Infinity;
  for (const enemy of enemies) {
    if (!fighting(enemy)) continue;
    const away = distance(player, enemy);
    const off = Math.abs(angleDelta(player.heading, Math.atan2(enemy.x - player.x, enemy.z - player.z)));
    if (away > ASSIST_RANGE || off > ASSIST_CONE) continue;
    const score = away + off;
    if (score < bestScore) {
      best = enemy;
      bestScore = score;
    }
  }
  return best;
}

export function lockTarget(player: CombatActor, enemies: CombatActor[]): CombatActor | null {
  let best: CombatActor | null = null;
  let bestDistance = LOCK_RANGE;
  for (const enemy of enemies) {
    const away = distance(player, enemy);
    if (fighting(enemy) && away < bestDistance) {
      best = enemy;
      bestDistance = away;
    }
  }
  return best;
}
