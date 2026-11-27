import { describe, expect, it } from 'vitest';
import { newGameState } from '../../src/core/State';
import { MAX_LEVEL, XP, factors, gain, levelFor, needed, progressFor } from '../../src/systems/Practice';
import { lootFor } from '../../src/combat/Bodies';
import { arrestDue, concealBody, lawData, leaveEvidence, openMurder, takenByTheWatch } from '../../src/systems/Law';

describe('practice: better at what he does', () => {
  it('levels quickly at first and slowly later, up to ten', () => {
    expect(levelFor(0)).toBe(0);
    expect(levelFor(needed(1))).toBe(1);
    expect(needed(2) - needed(1)).toBeLessThan(needed(10) - needed(9));
    expect(levelFor(1e9)).toBe(MAX_LEVEL);
    expect(progressFor(needed(3) + (needed(4) - needed(3)) / 2)).toBeCloseTo(0.5);
  });

  it('turns kills and blows into harder blows, digging into quicker digging, carrying into lighter loads', () => {
    const state = newGameState('t', 1);
    const before = factors(state);
    expect(before).toEqual({ damage: 1, dig: 1, carry: 1, dodgeCost: 1 });
    // A kill is worth more than a blow, and a first kill is a first level.
    expect(gain(state, 'melee', XP.kill)).toBe(1);
    expect(gain(state, 'melee', XP.strike)).toBeNull();
    gain(state, 'digging', 200);
    gain(state, 'carrying', 120);
    gain(state, 'agility', 60);
    const after = factors(state);
    expect(after.damage).toBeGreaterThan(1);
    expect(after.dig).toBeGreaterThan(1);
    expect(after.carry).toBeGreaterThan(1);
    expect(after.dodgeCost).toBeLessThan(1);
  });
});

describe('bodies and the law', () => {
  it('turns out a man\'s pockets by who he was', () => {
    const roll = () => 0.5;
    expect(lootFor('rival', roll).money).toBeGreaterThan(lootFor('watchman', roll).money);
    expect(lootFor('nobody', roll).money).toBe(0);
  });

  it('brings the police for a watchman left in the open, and not for one dragged out of sight', () => {
    const state = newGameState('t', 1);
    leaveEvidence(state, 'body', 'st_ambrose', false, 'watchman');
    expect(openMurder(state)).toBe(true);
    concealBody(state, 'watchman');
    expect(openMurder(state)).toBe(false);
    // Found later, a hidden body proves nothing against him.
    state.evidence[0]!.discovered = true;
    state.suspicion.st_ambrose = 100;
    expect(arrestDue(state)).toBe(false);
    // A rival's body is the rival's business: no charge for that one.
    leaveEvidence(state, 'body', 'docks', false, 'rival');
    expect(openMurder(state)).toBe(false);
  });

  it('fines him for curfew and trespass when the watch takes him, and the night goes on without the sack', () => {
    const state = newGameState('t', 1);
    state.money = 40;
    state.carrying = { id: 's', name: 'x', type: 'common', freshness: 1, condition: 1, age: 30, cause: 'c', traits: [] };
    expect(takenByTheWatch(state)).toBe(lawData.fine);
    expect(lawData.fine).toBe(15);
    expect(state.money).toBe(25);
    expect(state.carrying).toBeNull();
    state.money = 6;
    expect(takenByTheWatch(state)).toBe(6);
    expect(state.money).toBe(0);
  });
});

describe('the City Morgue', () => {
  it('sells one unclaimed body a night, for cash, after dark, into the hearse', async () => {
    const { buyFromMorgue, morgueData } = await import('../../src/systems/Morgue');
    const state = newGameState('t', 1);
    state.money = 30;
    state.calendar.phase = 'afternoon';
    expect(buyFromMorgue(state, () => 0).ok).toBe(false);
    state.calendar.phase = 'night';
    const bought = buyFromMorgue(state, () => 0);
    expect(bought.ok).toBe(true);
    expect(state.money).toBe(30 - morgueData.price);
    expect(state.specimens).toHaveLength(1);
    expect(state.hearse.cargo).toBe(true);
    expect(buyFromMorgue(state, () => 0).ok).toBe(false);
    state.calendar.day += 1;
    state.money = 2;
    expect(buyFromMorgue(state, () => 0).ok).toBe(false);
  });
});
