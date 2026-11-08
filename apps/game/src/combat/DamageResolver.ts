import { rules } from './CombatData';
import type { Attack } from './CombatData';
import type { CombatActor } from './CombatActor';
import { facing } from './HitDetection';

export type HitResult = 'dodged' | 'parried' | 'blocked' | 'guardBroken' | 'hit' | 'staggered' | 'knockedDown' | 'killed';

export interface HitOutcome {
  result: HitResult;
  damage: number;
  healed: number;
}

export interface HitModifiers {
  damageFactor: number;
  resolveFactor: number;
}

/** Applies one landed swing. Everything a hit can do, in one place. */
export function resolveHit(attacker: CombatActor, target: CombatActor, attack: Attack, modifiers: HitModifiers = { damageFactor: 1, resolveFactor: 1 }): HitOutcome {
  if (target.invulnerable) return { result: 'dodged', damage: 0, healed: 0 };

  const damage = attack.damage * modifiers.damageFactor;
  if (target.state === 'blocking' && facing(target, attacker)) {
    if (target.parrying) {
      target.stamina.spend(rules.parryCost);
      attacker.staggerNow();
      return { result: 'parried', damage: 0, healed: 0 };
    }
    const guarded = target.stamina.spend(target.weapon.blockCost);
    const share = target.stamina.exhausted || !guarded ? rules.exhaustedBlockDamageShare : rules.blockDamageShare;
    target.health.damage(damage * share);
    if (!target.health.alive) {
      target.die();
      return { result: 'killed', damage: damage * share, healed: 0 };
    }
    if (target.stamina.exhausted) {
      target.staggerNow();
      return { result: 'guardBroken', damage: damage * share, healed: 0 };
    }
    return { result: 'blocked', damage: damage * share, healed: 0 };
  }

  const wasStaggered = target.state === 'staggered';
  target.health.damage(damage);
  const healed = attacker.health.rally(damage, modifiers.resolveFactor);
  if (!target.health.alive) {
    target.die();
    return { result: 'killed', damage, healed };
  }
  target.stagger += attack.stagger;
  if (wasStaggered && attack.stagger >= target.poise * 0.5) {
    target.knockDown();
    return { result: 'knockedDown', damage, healed };
  }
  if (target.stagger >= target.poise) {
    target.staggerNow();
    return { result: 'staggered', damage, healed };
  }
  if (target.isPlayer) target.flinch();
  return { result: 'hit', damage, healed };
}
