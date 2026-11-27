import { describe, expect, it } from 'vitest';
import { CombatActor, comboDamage } from '../../src/combat/CombatActor';
import { attacks, enemies, rules } from '../../src/combat/CombatData';
import { resolveHit } from '../../src/combat/DamageResolver';
import { AttackTurns, EnemyBrain } from '../../src/combat/EnemyBrain';
import { Health } from '../../src/combat/Health';
import { inArc } from '../../src/combat/HitDetection';
import { Stamina } from '../../src/combat/Stamina';
import { assistTarget, lockTarget } from '../../src/combat/CombatTargeting';

const player = () => new CombatActor({ id: 'player', health: 100, poise: 70, weapon: 'shovel', player: true });
const watchman = () => new CombatActor({ id: 'w', health: 80, poise: 60, weapon: 'club' });
const run = (actor: CombatActor, seconds: number) => {
  for (let t = 0; t < seconds; t += 1 / 60) actor.update(1 / 60, false);
};
const light = attacks['shovel_light']!;
const club = attacks['club_light']!;
const clubHeavy = attacks['club_heavy']!;

describe('Stamina', () => {
  it('pays for actions and waits before regenerating', () => {
    const stamina = new Stamina();
    expect(stamina.spend(25)).toBe(true);
    stamina.update(0.3, 'idle');
    expect(stamina.value).toBe(75);
    stamina.update(rules.regenDelaySeconds, 'idle');
    stamina.update(0.5, 'idle');
    expect(stamina.value).toBeCloseTo(75 + rules.regenIdle / 2);
  });

  it('regenerates fastest idle and slowest blocking', () => {
    expect(rules.regenIdle).toBeGreaterThan(rules.regenMoving);
    expect(rules.regenMoving).toBeGreaterThan(rules.regenBlocking);
  });

  it('exhausts at zero, refusing actions until the recovery ends', () => {
    const stamina = new Stamina();
    stamina.spend(100);
    expect(stamina.exhausted).toBe(true);
    expect(stamina.spend(1)).toBe(false);
    stamina.update(rules.exhaustedSeconds + 0.01, 'idle');
    expect(stamina.exhausted).toBe(false);
  });

  it('lets a last action overspend what is left', () => {
    const stamina = new Stamina();
    stamina.value = 5;
    expect(stamina.spend(25)).toBe(true);
    expect(stamina.value).toBe(0);
  });
});

describe('Resolve', () => {
  it('stores part of a wound and returns it for hitting back in time', () => {
    const health = new Health(100);
    health.damage(30);
    expect(health.recoverable).toBeCloseTo(30 * rules.rallyShare);
    const healed = health.rally(10);
    expect(healed).toBeCloseTo(10 * rules.rallyRate);
    expect(health.value).toBeCloseTo(70 + healed);
  });

  it('fades if the player backs off', () => {
    const health = new Health(100);
    health.damage(30);
    health.update(rules.rallyWindowSeconds);
    expect(health.recoverable).toBe(0);
  });

  it('heals more at high Madness, never past what was lost', () => {
    const calm = new Health(100);
    const mad = new Health(100);
    calm.damage(40);
    mad.damage(40);
    expect(mad.rally(10, 2)).toBeGreaterThan(calm.rally(10, 1));
    expect(mad.rally(1000, 2)).toBeLessThanOrEqual(40);
  });
});

describe('attack timing', () => {
  it('runs windup, active window, recovery, then idles', () => {
    const actor = player();
    actor.pressAttack('light');
    actor.update(1 / 60, false);
    expect(actor.state).toBe('windup');
    run(actor, (light.activeStartMs + 40) / 1000);
    expect(actor.state).toBe('attacking');
    run(actor, (light.activeEndMs - light.activeStartMs) / 1000);
    expect(actor.state).toBe('recovery');
    run(actor, light.recoveryMs / 1000);
    expect(actor.state).toBe('idle');
  });

  it('buffers a press during recovery but forgets a stale one', () => {
    const actor = player();
    actor.pressAttack('light');
    actor.update(1 / 60, false);
    run(actor, (light.recoveryMs - 100) / 1000);
    actor.pressAttack('heavy');
    run(actor, 0.14);
    expect(actor.attackKind).toBe('heavy');

    // Pressed while the blow is still landing, long before the chain can cut in: forgotten.
    const stale = player();
    stale.pressAttack('light');
    stale.update(1 / 60, false);
    run(stale, (light.activeStartMs + 10) / 1000);
    stale.pressAttack('heavy');
    run(stale, (light.recoveryMs - light.activeStartMs) / 1000 + 0.2);
    expect(stale.state).toBe('idle');
  });

  it('chains light blows: each one cuts into the last one\'s recovery, and the third lands hardest', () => {
    const actor = player();
    const combos: number[] = [];
    actor.pressAttack('light');
    actor.update(1 / 60, false);
    combos.push(actor.combo);
    for (let blow = 0; blow < 2; blow++) {
      // Press late in the swing, as a player mashing the button would.
      run(actor, (light.activeEndMs + 60) / 1000 - actor.attackTime / 1000);
      actor.pressAttack('light');
      const swings = actor.swings;
      for (let i = 0; i < 60 && actor.swings === swings; i++) actor.update(1 / 60, false);
      combos.push(actor.combo);
    }
    expect(combos).toEqual([1, 2, 3]);
    expect(comboDamage(actor)).toBeGreaterThan(comboDamage({ combo: 1 }));
    // A pause breaks the chain.
    run(actor, 2);
    actor.pressAttack('light');
    actor.update(1 / 60, false);
    expect(actor.combo).toBe(1);
  });

  it('commits: dodging is refused mid-swing but allowed in recovery', () => {
    const actor = player();
    actor.pressAttack('heavy');
    actor.update(1 / 60, false);
    expect(actor.beginDodge()).toBe(false);
    run(actor, 0.9);
    expect(actor.state).toBe('recovery');
    expect(actor.beginDodge()).toBe(true);
  });

  it('every attack window sits inside its timeline', () => {
    for (const attack of Object.values(attacks)) {
      expect(attack.activeStartMs).toBeGreaterThanOrEqual(attack.windupMs);
      expect(attack.activeEndMs).toBeGreaterThan(attack.activeStartMs);
      expect(attack.recoveryMs).toBeGreaterThan(attack.activeEndMs);
    }
  });

  it('enemy windups are slower than the player can read: at least 0.5 s', () => {
    for (const id of ['club_light', 'club_heavy', 'pick_light', 'pick_heavy']) expect(attacks[id]!.windupMs).toBeGreaterThanOrEqual(500);
  });
});

describe('resolveHit', () => {
  it('misses an invulnerable target', () => {
    const target = player();
    target.invulnerable = true;
    expect(resolveHit(watchman(), target, club).result).toBe('dodged');
    expect(target.health.value).toBe(100);
  });

  it('flinches the player but not an enemy with poise left', () => {
    const target = player();
    resolveHit(watchman(), target, club);
    expect(target.state).toBe('flinch');
    const enemy = watchman();
    enemy.state = 'windup';
    resolveHit(player(), enemy, light);
    expect(enemy.state).toBe('windup');
  });

  it('breaks poise into a stagger, then a heavy knocks down', () => {
    const enemy = watchman();
    const attacker = player();
    resolveHit(attacker, enemy, attacks['shovel_heavy']!);
    expect(enemy.state).toBe('staggered');
    expect(enemy.canBeFinished).toBe(true);
    expect(resolveHit(attacker, enemy, attacks['shovel_heavy']!).result).toBe('knockedDown');
  });

  it('a block takes a fraction of the damage and costs stamina', () => {
    const target = player();
    target.setBlock(true);
    run(target, 0.3);
    target.heading = 0;
    const attacker = watchman();
    attacker.z = 1.5;
    expect(resolveHit(attacker, target, club).result).toBe('blocked');
    expect(target.health.value).toBeCloseTo(100 - club.damage * rules.blockDamageShare);
    expect(target.stamina.value).toBeLessThan(100);
  });

  it('a block does nothing against a hit from behind', () => {
    const target = player();
    target.setBlock(true);
    run(target, 0.3);
    const attacker = watchman();
    attacker.z = -1.5;
    expect(resolveHit(attacker, target, club).result).toBe('hit');
  });

  it('a timed tap parries and staggers the attacker for free', () => {
    const target = player();
    target.setBlock(true);
    run(target, 0.1);
    const attacker = watchman();
    attacker.z = 1.5;
    expect(resolveHit(attacker, target, club).result).toBe('parried');
    expect(attacker.state).toBe('staggered');
    expect(target.health.value).toBe(100);
  });

  it('a block while out of stamina breaks the guard', () => {
    const target = player();
    target.setBlock(true);
    run(target, 0.3);
    target.stamina.value = 1;
    const attacker = watchman();
    attacker.z = 1.5;
    expect(resolveHit(attacker, target, club).result).toBe('guardBroken');
    expect(target.state).toBe('staggered');
  });

  it('kills, and hitting while wounded wins health back', () => {
    const attacker = player();
    attacker.health.damage(30);
    const enemy = watchman();
    enemy.health.value = 5;
    const outcome = resolveHit(attacker, enemy, light);
    expect(outcome.result).toBe('killed');
    expect(outcome.healed).toBeGreaterThan(0);
    expect(enemy.state).toBe('dead');
  });

  it('a skilled-enough player survives a few mistakes: five clubbings', () => {
    expect(club.damage * 5).toBeLessThan(100);
    expect(clubHeavy.damage * 2 + club.damage).toBeLessThan(100);
  });
});

describe('finisher', () => {
  it('only lands on a staggered or downed enemy and kills at the end', () => {
    const attacker = player();
    const enemy = watchman();
    expect(attacker.beginFinisher(enemy)).toBe(false);
    enemy.staggerNow();
    expect(attacker.beginFinisher(enemy)).toBe(true);
    expect(enemy.state).toBe('finished');
    let finished: CombatActor | null = null;
    for (let t = 0; t < rules.finisherSeconds + 0.1; t += 1 / 60) finished ??= attacker.update(1 / 60, false);
    expect(finished).toBe(enemy);
    expect(attacker.state).toBe('idle');
  });
});

describe('hit shapes and targeting', () => {
  it('needs both range and facing', () => {
    const attacker = { x: 0, z: 0, heading: 0 };
    expect(inArc(attacker, { x: 0, z: 2 }, 2.1, 110)).toBe(true);
    expect(inArc(attacker, { x: 0, z: 3 }, 2.1, 110)).toBe(false);
    expect(inArc(attacker, { x: 0, z: -1 }, 2.1, 110)).toBe(false);
  });

  it('assist picks the nearest enemy ahead and ignores the dead', () => {
    const hero = player();
    const near = watchman();
    near.z = 1.5;
    const far = watchman();
    far.z = 3;
    const behind = watchman();
    behind.z = -1;
    expect(assistTarget(hero, [far, behind, near])).toBe(near);
    near.die();
    expect(assistTarget(hero, [far, behind, near])).toBe(far);
    expect(lockTarget(hero, [far, behind])).toBe(behind);
  });
});

describe('EnemyBrain', () => {
  const brainFor = (id: 'watchman' | 'rival', bell: { x: number; z: number } | null = null) => {
    const definition = enemies[id]!;
    const actor = new CombatActor({ id, health: definition.health, poise: definition.poise, weapon: definition.weapon });
    const turns = new AttackTurns();
    return { actor, turns, brain: new EnemyBrain(actor, definition, turns, () => 0.2, bell, id === 'rival') };
  };

  it('waits out of sight, then chases and engages', () => {
    const { actor, brain } = brainFor('watchman');
    const hero = player();
    hero.z = 30;
    brain.update(0.1, hero, false);
    expect(brain.state).toBe('waiting');
    hero.z = 8;
    expect(brain.update(0.1, hero, false).moveZ).toBeGreaterThan(0);
    expect(brain.state).toBe('chasing');
    actor.z = 6;
    brain.update(0.1, hero, false);
    expect(brain.state).toBe('circling');
  });

  it('two enemies never swing at once', () => {
    const turns = new AttackTurns();
    const a = watchman();
    const b = watchman();
    expect(turns.claim(a)).toBe(true);
    expect(turns.claim(b)).toBe(false);
  });

  it('a watchman breaks and runs for the bell, then comes back', () => {
    const { actor, brain } = brainFor('watchman', { x: 10, z: 0 });
    const hero = player();
    hero.z = 2;
    brain.update(0.1, hero, false);
    actor.health.value = 10;
    const order = brain.update(0.1, hero, false);
    expect(brain.state).toBe('ringing');
    expect(order.moveX).toBeGreaterThan(0.9);
    actor.x = 9.5;
    brain.update(0.1, hero, false);
    expect(brain.rang).toBe(true);
    expect(brain.state).toBe('chasing');
  });

  it('a rival flees when wounded or when his partner falls, and is gone once clear', () => {
    const { actor, brain } = brainFor('rival');
    const hero = player();
    hero.z = 2;
    brain.update(0.1, hero, true);
    expect(brain.state).toBe('fleeing');
    actor.z = -30;
    brain.update(0.1, hero, true);
    expect(brain.state).toBe('gone');
  });
});
