import type { CombatActor } from './CombatActor';

interface Clip {
  name: string;
  loop: boolean;
  speed: number;
  /** Which swing this is, so a chained blow starts its clip again. */
  swing?: number;
}

/** How long each swing clip was keyed for, in seconds. Attacks with other timings play them faster or slower. */
const SWING_SECONDS: Record<string, number> = { attack_light: 0.8, attack_heavy: 1.35, enemy_light: 1.2, enemy_heavy: 1.8 };

/** The clip a fighter's state calls for, or null when ordinary movement should show. */
export function combatClip(actor: CombatActor): Clip | null {
  switch (actor.state) {
    case 'windup':
    case 'attacking':
    case 'recovery': {
      const name = `${actor.isPlayer ? 'attack' : 'enemy'}_${actor.attackKind}`;
      // Each blow of a chain comes a touch quicker than the one before.
      const quicken = actor.isPlayer ? 1 + 0.12 * Math.max(0, actor.combo - 1) : 1;
      return { name, loop: false, speed: (SWING_SECONDS[name]! / (actor.attack!.recoveryMs / 1000)) * quicken, swing: actor.swings };
    }
    case 'blocking':
      return { name: 'guard', loop: true, speed: 1 };
    case 'flinch':
      return { name: 'hit', loop: false, speed: 1 };
    case 'staggered':
      return { name: 'stagger', loop: false, speed: 1 };
    case 'knockedDown':
      return { name: 'down', loop: false, speed: 1 };
    case 'finishing':
      return { name: 'finisher', loop: false, speed: 1 };
    case 'finished':
      return { name: 'beaten', loop: false, speed: 1 };
    case 'dead':
      return { name: 'death', loop: false, speed: 1 };
    default:
      return null;
  }
}
