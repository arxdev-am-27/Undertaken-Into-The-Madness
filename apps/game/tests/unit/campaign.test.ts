import { describe, expect, it } from 'vitest';
import type { GameState, Specimen } from '@undertaken/shared';
import { newGameState } from '../../src/core/State';
import { canSpend, daysToPay, dateLine, spend, termData, termFor } from '../../src/systems/Days';
import { buy, canBuy, payTuition, priceFor, sell } from '../../src/systems/Economy';
import { nightFor } from '../../src/systems/NightGenerator';
import { arrestDue, dawn, lawData, leaveEvidence, levelName, levelOf, raise, shedHood } from '../../src/systems/Law';
import { learn, modifiers, nextSkill } from '../../src/systems/Skills';
import { Hearse } from '../../src/vehicles/Hearse';
import { Pursuit } from '../../src/vehicles/Pursuit';
import { check, roadblockFor } from '../../src/vehicles/Roadblock';
import { vehicleData } from '../../src/vehicles/VehicleData';

const state = (): GameState => newGameState('test', 1234);
const body = (over: Partial<Specimen> = {}): Specimen => ({ id: 'rusk', name: 'Ada Rusk', type: 'whole', freshness: 0.9, condition: 0.8, age: 31, cause: 'Fever', traits: [], ...over });

describe('calendar', () => {
  it('moves only by the fixed cost of each action', () => {
    const game = state();
    spend(game, 'lecture');
    expect(game.calendar.phase).toBe('afternoon');
    spend(game, 'study');
    expect(game.calendar.phase).toBe('evening');
  });

  it('rolls into the next morning after the night', () => {
    const game = state();
    game.calendar.phase = 'night';
    game.attended = true;
    spend(game, 'night');
    expect(game.calendar).toMatchObject({ day: 2, phase: 'morning' });
    expect(game.tired).toBe(true);
    expect(game.insight).toBe(1);
  });

  it('sleeping goes to morning, and sleeping off a night only costs the morning', () => {
    const game = state();
    game.calendar.phase = 'evening';
    spend(game, 'sleep');
    expect(game.calendar).toMatchObject({ day: 2, phase: 'morning' });
    game.tired = true;
    spend(game, 'sleep_in');
    expect(game.calendar).toMatchObject({ day: 2, phase: 'afternoon' });
    expect(game.tired).toBe(false);
  });

  it('wears on the mind when he goes out a second night without sleeping', () => {
    const game = state();
    game.calendar.phase = 'night';
    expect(spend(game, 'night').madness).toBe(0);
    game.calendar.phase = 'night';
    expect(spend(game, 'night').madness).toBe(termData.sleeplessMadness);
  });

  it('keeps some actions to their hours', () => {
    const game = state();
    expect(canSpend(game, 'lecture')).toBe(true);
    game.calendar.phase = 'night';
    expect(canSpend(game, 'lecture')).toBe(false);
  });

  it('marks a skipped day down, and an attended one not', () => {
    const game = state();
    const before = game.grades;
    spend(game, 'lecture');
    spend(game, 'sleep');
    expect(game.grades).toBe(before + 4);
    spend(game, 'sleep');
    expect(game.grades).toBe(before + 4 - termData.lectureMissed);
  });

  it('spoils bodies with every phase unless they are embalmed', () => {
    const game = state();
    game.specimens = [body(), body({ id: 'b', preserved: true })];
    spend(game, 'lecture');
    expect(game.specimens[0]!.freshness).toBeCloseTo(0.9 - termData.freshnessLossPerPhase);
    expect(game.specimens[1]!.freshness).toBe(0.9);
  });

  it('expels for an unpaid bill the morning after it was due', () => {
    const game = state();
    game.calendar.day = termFor(game.calendar).dueDay;
    game.calendar.phase = 'night';
    expect(spend(game, 'sleep').failure).toBe('expelled_tuition');
  });

  it('expels for failing grades at the end of a paid term, and moves on from a good one', () => {
    const game = state();
    game.calendar.day = termFor(game.calendar).dueDay;
    game.calendar.phase = 'night';
    game.tuitionPaid = true;
    game.grades = 10;
    expect(spend(game, 'sleep').failure).toBe('expelled_grades');

    const passed = state();
    passed.calendar.day = termFor(passed.calendar).dueDay;
    passed.calendar.phase = 'night';
    passed.tuitionPaid = true;
    expect(spend(passed, 'sleep').failure).toBeNull();
    expect(passed.calendar.term).toBe(2);
    expect(passed.tuitionPaid).toBe(false);
  });

  it('reads as an 1898 date and counts the days to pay', () => {
    const game = state();
    expect(dateLine(game.calendar)).toBe('Monday, October 3, morning');
    expect(daysToPay(game.calendar)).toBe(termFor(game.calendar).dueDay);
  });
});

describe('economy', () => {
  it('pays more for fresher, sounder bodies', () => {
    expect(priceFor(body({ freshness: 0.95 }), 'wren')).toBeGreaterThan(priceFor(body({ freshness: 0.6 }), 'wren'));
    expect(priceFor(body({ condition: 0.9 }), 'wren')).toBeGreaterThan(priceFor(body({ condition: 0.4 }), 'wren'));
  });

  it('refuses what has spoiled', () => {
    expect(priceFor(body({ freshness: 0.2 }), 'wren')).toBe(0);
  });

  it('adds the buyer\'s taste and the week\'s request', () => {
    const plain = priceFor(body(), 'wren');
    expect(priceFor(body({ traits: ['unmarked'] }), 'wren')).toBeGreaterThan(plain);
    expect(priceFor(body({ traits: ['young'] }), 'wren', { trait: 'young', bonus: 1.3 })).toBeGreaterThan(priceFor(body({ traits: ['young'] }), 'wren'));
  });

  it('one good body covers the first bill together with what Anselm has left', () => {
    const game = state();
    game.specimens = [body()];
    sell(game, 'rusk', 'wren');
    expect(game.specimens).toEqual([]);
    expect(game.money).toBeGreaterThanOrEqual(termFor(game.calendar).tuition);
    expect(payTuition(game)).toBe(true);
    expect(game.tuitionPaid).toBe(true);
    expect(payTuition(game)).toBe(false);
  });

  it('won\'t sell what Anselm can\'t afford or already owns', () => {
    const game = state();
    game.money = 10;
    expect(buy(game, 'pepperbox')).toBe(false);
    expect(buy(game, 'saw')).toBe(true);
    expect(game.money).toBe(1);
    game.money = 20;
    expect(canBuy(game, 'saw')).toBe(false);
  });
});

describe('skills', () => {
  it('spends Insight along a track, in order', () => {
    const game = state();
    game.insight = 3;
    expect(learn(game, 'body')).toBe(true);
    expect(learn(game, 'body')).toBe(true);
    expect(game.insight).toBe(0);
    expect(modifiers(game.skills)).toMatchObject({ stamina: 18, regen: 1.25 });
  });

  it('stops at what is built, and at what Anselm can afford', () => {
    const game = state();
    expect(learn(game, 'mind')).toBe(false);
    game.insight = 20;
    learn(game, 'mind');
    learn(game, 'mind');
    expect(nextSkill(game, 'mind')).toBeNull();
    expect(learn(game, 'mind')).toBe(false);
  });
});

describe('night shuffle', () => {
  it('gives the same night for the same seed, so a reload can\'t reroll it', () => {
    expect(nightFor(99, 4, [])).toEqual(nightFor(99, 4, []));
  });

  it('gives different nights across the calendar', () => {
    const fogs = new Set(Array.from({ length: 40 }, (_, day) => nightFor(99, day, []).fog.id));
    const firsts = new Set(Array.from({ length: 40 }, (_, day) => nightFor(99, day, []).notices[0]!.id));
    expect(fogs.size).toBe(3);
    expect(firsts.size).toBeGreaterThan(3);
  });

  it('doesn\'t offer graves already robbed', () => {
    const ids = nightFor(5, 2, ['rusk', 'pell', 'doane']).notices.map(({ id }) => id);
    expect(ids).toHaveLength(3);
    for (const id of ['rusk', 'pell', 'doane']) expect(ids).not.toContain(id);
  });
});

describe('suspicion and evidence', () => {
  it('climbs through named levels and stays per district', () => {
    const game = state();
    raise(game, 'st_ambrose', 'alarm', false);
    expect(levelOf(game.suspicion.st_ambrose)).toBe(1);
    expect(levelName(game.suspicion.st_ambrose)).toBe('Observed');
    expect(game.suspicion.old_quarter).toBe(0);
  });

  it('sheds a share of hooded Suspicion once, when the hood comes off', () => {
    const game = state();
    raise(game, 'st_ambrose', 'alarm', true);
    raise(game, 'st_ambrose', 'witness', false);
    const before = game.suspicion.st_ambrose;
    const shed = shedHood(game, 'st_ambrose');
    expect(shed).toBeCloseTo(16 * lawData.hoodShed);
    expect(game.suspicion.st_ambrose).toBeCloseTo(before - shed);
    expect(shedHood(game, 'st_ambrose')).toBe(0);
  });

  it('sheds nothing for a crime done bareheaded', () => {
    const game = state();
    raise(game, 'st_ambrose', 'alarm', false);
    expect(shedHood(game, 'st_ambrose')).toBe(0);
  });

  it('fades Suspicion with quiet days, but evidence stays until found and then counts', () => {
    const game = state();
    raise(game, 'st_ambrose', 'alarm', false);
    leaveEvidence(game, 'open_grave', 'st_ambrose', false);
    dawn(game, () => 1);
    expect(game.suspicion.st_ambrose).toBe(16 - lawData.decayPerDay);
    expect(game.evidence[0]!.discovered).toBe(false);
    dawn(game, () => 0);
    expect(game.evidence[0]!.discovered).toBe(true);
    expect(game.suspicion.st_ambrose).toBeGreaterThan(16 - lawData.decayPerDay * 2);
    expect(game.evidence).toHaveLength(1);
  });

  it('wants both belief and proof before an arrest', () => {
    const game = state();
    game.suspicion.old_quarter = 95;
    expect(arrestDue(game)).toBe(false);
    for (let i = 0; i < 3; i++) leaveEvidence(game, 'body', 'old_quarter', false);
    game.evidence.forEach((item) => {
      item.discovered = true;
    });
    expect(arrestDue(game)).toBe(true);
    game.suspicion.old_quarter = 10;
    expect(arrestDue(game)).toBe(false);
  });

  it('lets hidden cargo through a checkpoint, unless they are already looking hard', () => {
    const game = state();
    game.hearse.cargo = true;
    expect(check(game, 0.5)).toBe('found');
    game.hearse.hidden = true;
    expect(check(game, 0.05)).toBe('waved_through');
    game.suspicion.old_quarter = 72;
    expect(check(game, 0.05)).toBe('found');
    game.hearse.cargo = false;
    expect(check(game, 0)).toBe('waved_through');
  });

  it('blocks a road from Suspected up, and the same one for the whole phase', () => {
    const game = state();
    game.suspicion.st_ambrose = 35;
    expect(roadblockFor(game)).not.toBeNull();
    expect(roadblockFor(game)).toBe(roadblockFor(game));
  });
});

describe('hearse', () => {
  const drive = (hearse: Hearse, seconds: number, input: Partial<{ throttle: number; steer: number; brake: boolean }>) => {
    for (let t = 0; t < seconds; t += 1 / 30) hearse.update(1 / 30, { throttle: 0, steer: 0, brake: false, ...input });
  };

  it('gathers speed up to its limit, and rolls to a stop', () => {
    const hearse = new Hearse();
    drive(hearse, 1, { throttle: 1 });
    expect(hearse.speed).toBeGreaterThan(3);
    expect(hearse.speed).toBeLessThan(6);
    drive(hearse, 8, { throttle: 1 });
    expect(hearse.speed).toBe(vehicleData.hearse.topSpeed);
    drive(hearse, 12, {});
    expect(hearse.speed).toBe(0);
  });

  it('stops faster under the brake than by rolling', () => {
    const hearse = new Hearse();
    drive(hearse, 8, { throttle: 1 });
    drive(hearse, 1.5, { brake: true });
    expect(hearse.speed).toBe(0);
  });

  it('won\'t turn standing still, and turns less at top speed than at a walk', () => {
    const still = new Hearse();
    drive(still, 1, { steer: 1 });
    expect(still.heading).toBe(0);
    const slow = new Hearse();
    slow.speed = 3;
    slow.update(1 / 30, { throttle: 0, steer: 1, brake: false });
    const fast = new Hearse();
    fast.speed = vehicleData.hearse.topSpeed;
    fast.update(1 / 30, { throttle: 0, steer: 1, brake: false });
    expect(slow.heading).toBeGreaterThan(fast.heading);
  });

  it('carries its weight through a corner', () => {
    const hearse = new Hearse();
    drive(hearse, 6, { throttle: 1 });
    drive(hearse, 0.4, { throttle: 1, steer: 1 });
    expect(hearse.drift).toBeGreaterThan(0.05);
  });

  it('runs down its charge with distance, and crawls when flat', () => {
    const hearse = new Hearse();
    hearse.charge = 0.02;
    drive(hearse, 8, { throttle: 1 });
    expect(hearse.charge).toBe(0);
    drive(hearse, 3, { throttle: 1 });
    expect(hearse.speed).toBe(vehicleData.hearse.flatSpeed);
  });
});

describe('pursuit', () => {
  const race = (pursuit: Pursuit, seconds: number, speed: number) => {
    let x = 0;
    let result = 'chasing';
    for (let t = 0; t < seconds && result === 'chasing'; t += 1 / 30) {
      x += (speed / 30);
      result = pursuit.update(1 / 30, { x, z: 0, speed }, 1);
    }
    return result;
  };

  it('catches a hearse that stops', () => {
    const pursuit = new Pursuit();
    pursuit.start(-10, 0);
    expect(race(pursuit, 10, 0)).toBe('caught');
  });

  it('doesn\'t catch one at full speed: it only ever closes the gap', () => {
    const pursuit = new Pursuit();
    pursuit.start(-3, 0);
    expect(race(pursuit, 5, 13)).toBe('chasing');
    expect(pursuit.caught).toBe(0);
  });

  it('loses a hearse that gets far enough ahead for long enough', () => {
    const pursuit = new Pursuit();
    pursuit.start(-80, 0);
    expect(race(pursuit, 30, 13.5)).toBe('escaped');
    expect(pursuit.active).toBe(false);
  });

  it('loses sight sooner in thick fog', () => {
    const clear = new Pursuit();
    const thick = new Pursuit();
    clear.start(0, 0);
    thick.start(0, 0);
    for (let t = 0; t < 8; t += 1 / 30) {
      const x = 25 + t * 13.6;
      clear.update(1 / 30, { x, z: 0, speed: 13.6 }, 1);
      thick.update(1 / 30, { x, z: 0, speed: 13.6 }, 2);
    }
    expect(thick.active).toBe(false);
    expect(clear.active).toBe(true);
  });
});
