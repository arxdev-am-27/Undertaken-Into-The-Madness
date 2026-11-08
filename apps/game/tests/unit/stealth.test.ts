import { describe, expect, it } from 'vitest';
import { CombatActor } from '../../src/combat/CombatActor';
import { enemies } from '../../src/combat/CombatData';
import { AttackTurns, EnemyBrain } from '../../src/combat/EnemyBrain';
import { GraveDig } from '../../src/stealth/GraveDig';
import { Awareness, inSightCone, sightRange } from '../../src/stealth/Perception';
import { notices, noticeFor, stealth } from '../../src/stealth/StealthData';

const open = { lanternOpen: true, crouched: false, running: false, hooded: false, agitated: false };
const dt = 1 / 30;

describe('GraveDig', () => {
  const finish = (dig: GraveDig) => {
    let strokes = 0;
    for (let i = 0; i < 2000 && (dig.stage === 'digging' || dig.stage === 'filling'); i++) if (dig.work(dt)) strokes++;
    return strokes;
  };

  it('does nothing until digging starts', () => {
    const dig = new GraveDig();
    expect(dig.work(1)).toBe(false);
    expect(dig.progress).toBe(0);
  });

  it('takes its full time, makes noise throughout, and reaches the coffin', () => {
    const dig = new GraveDig();
    dig.startDigging();
    const strokes = finish(dig);
    expect(dig.stage).toBe('open');
    expect(strokes).toBeGreaterThanOrEqual(Math.floor(stealth.digSeconds / stealth.digCycleSeconds) - 1);
  });

  it('shows open ground only once the mound is broken', () => {
    const dig = new GraveDig();
    dig.startDigging();
    dig.work(stealth.digSeconds * 0.3);
    expect(dig.broken).toBe(false);
    dig.work(stealth.digSeconds * 0.3);
    expect(dig.broken).toBe(true);
  });

  it('keeps progress through an interruption', () => {
    const dig = new GraveDig();
    dig.startDigging();
    dig.work(5);
    const { progress } = dig;
    dig.startDigging();
    expect(dig.progress).toBe(progress);
  });

  it('goes from open to emptied to filled, and only in that order', () => {
    const dig = new GraveDig();
    expect(dig.takeBody()).toBe(false);
    expect(dig.startFilling()).toBe(false);
    dig.startDigging();
    finish(dig);
    expect(dig.takeBody()).toBe(true);
    expect(dig.startFilling()).toBe(true);
    finish(dig);
    expect(dig.stage).toBe('filled');
    expect(dig.broken).toBe(false);
  });
});

describe('Perception', () => {
  it('a shuttered lantern and a crouch each cut the distance at which Anselm is seen', () => {
    const base = sightRange(13, open);
    expect(sightRange(13, { ...open, lanternOpen: false })).toBeLessThan(base);
    expect(sightRange(13, { ...open, crouched: true })).toBeLessThan(base);
    expect(sightRange(13, { ...open, lanternOpen: false, crouched: true })).toBeLessThan(base * 0.5);
    expect(sightRange(13, { ...open, running: true })).toBeGreaterThan(base);
  });

  it('the hood makes him harder to see', () => {
    expect(sightRange(13, { ...open, hooded: true })).toBeCloseTo(sightRange(13, open) * stealth.hood.sight);
  });

  it('Madness costs stealth, and fog shortens sight', () => {
    expect(sightRange(13, { ...open, agitated: true })).toBeGreaterThan(sightRange(13, open));
    expect(sightRange(13, open, 1.5)).toBeLessThan(sightRange(13, open));
  });

  it('sees in front, not behind', () => {
    expect(inSightCone(0, 0, 0, 0, 5, 10)).toBe(true);
    expect(inSightCone(0, 0, 0, 0, -5, 10)).toBe(false);
    expect(inSightCone(0, 0, 0, 0, 12, 10)).toBe(false);
  });

  it('awareness builds faster up close and fades when out of sight', () => {
    const near = new Awareness();
    const far = new Awareness();
    near.update(0.2, true, 1, 10);
    far.update(0.2, true, 9, 10);
    expect(near.level).toBeGreaterThan(far.level);
    near.update(10, false, 1, 10);
    expect(near.level).toBe(0);
  });
});

describe('watchman patrol', () => {
  const route = [{ x: 5, z: 0 }, { x: 5, z: 5 }];
  const setup = () => {
    const definition = enemies['watchman']!;
    const actor = new CombatActor({ id: 'watchman', health: definition.health, poise: definition.poise, weapon: definition.weapon });
    return { actor, brain: new EnemyBrain(actor, definition, new AttackTurns(), () => 0.3, null, false, route) };
  };
  const hero = () => {
    const actor = new CombatActor({ id: 'player', health: 100, poise: 70, weapon: 'shovel', player: true });
    actor.x = 30;
    return actor;
  };
  const unseen = { seen: false, range: 10 };

  it('walks its route and pauses at each point', () => {
    const { actor, brain } = setup();
    const order = brain.update(dt, hero(), false, unseen);
    expect(brain.state).toBe('patrolling');
    expect(order.moveX).toBeGreaterThan(0.9);
    actor.x = 5;
    expect(brain.update(dt, hero(), false, unseen).speed).toBe(0);
    let moved = false;
    for (let i = 0; i < 200 && !moved; i++) moved = brain.update(dt, hero(), false, unseen).speed > 0;
    expect(moved).toBe(true);
  });

  it('goes to look at a noise, finds nothing, and returns to the round', () => {
    const { actor, brain } = setup();
    brain.hear({ x: -6, z: 0 });
    expect(brain.state).toBe('investigating');
    expect(brain.update(dt, hero(), false, unseen).moveX).toBeLessThan(-0.9);
    actor.x = -6;
    for (let i = 0; i < 200; i++) brain.update(dt, hero(), false, unseen);
    expect(brain.state).toBe('patrolling');
  });

  it('spots a player who stays in sight, but not at a glance', () => {
    const { brain } = setup();
    const player = hero();
    player.x = 4;
    brain.update(dt, player, false, { seen: true, range: 10 });
    expect(brain.state).toBe('patrolling');
    for (let i = 0; i < 90 && brain.state !== 'chasing'; i++) brain.update(dt, player, false, { seen: true, range: 10 });
    expect(brain.state).toBe('chasing');
  });

  it('gives up a chase once the player has been out of sight for a while', () => {
    const { brain } = setup();
    brain.alert();
    const player = hero();
    player.x = 40;
    for (let t = 0; t < stealth.loseSightSeconds + 1; t += dt) brain.update(dt, player, false, unseen);
    expect(brain.state).toBe('investigating');
  });

  it('a hit brings him straight into the fight', () => {
    const { brain } = setup();
    brain.alert();
    expect(brain.state).toBe('chasing');
  });
});

describe('obituaries', () => {
  it('every notice points at a real grave, each its own, with a named specimen', () => {
    expect(new Set(notices.map(({ grave }) => grave)).size).toBe(notices.length);
    for (const notice of notices) {
      expect(notice.grave).toBeGreaterThanOrEqual(1);
      expect(notice.grave).toBeLessThanOrEqual(8);
      expect(notice.specimen.freshness).toBeLessThanOrEqual(1);
    }
    expect(noticeFor(notices[0]!.id)).toBe(notices[0]);
    expect(noticeFor(null)).toBeNull();
  });
});
