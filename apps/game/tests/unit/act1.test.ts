import { describe, expect, it } from 'vitest';
import { newGameState } from '../../src/core/State';
import { readSave } from '../../src/save/SaveManager';
import { examOpen, spend } from '../../src/systems/Days';
import { canBuy, buy, priceFor, sell } from '../../src/systems/Economy';
import { gradesFor, paperFor, prepared, wrongAnswer } from '../../src/systems/Exam';
import { checkFinds, levelOf, districtOf } from '../../src/systems/Law';
import { lectureFor, nextCall, payCall, received, seen, soil, societyData } from '../../src/systems/Society';
import { canFit, fit, handlingFor, upgrade } from '../../src/vehicles/Garage';
import { Hearse } from '../../src/vehicles/Hearse';
import { vehicleData } from '../../src/vehicles/VehicleData';
import { scripts } from '../../src/story/Dialogue';
import { missions, nextStep } from '../../src/story/Missions';
import type { Specimen } from '@undertaken/shared';

const state = () => newGameState('test', 1);
const body = (over: Partial<Specimen> = {}): Specimen => ({ id: 'a', name: 'A', type: 'whole', freshness: 0.9, condition: 0.8, age: 30, cause: 'Fall', traits: [], ...over });

describe('Standing and clothes', () => {
  it('only gets worse until he changes', () => {
    const now = state();
    soil(now, 2);
    soil(now, 1);
    expect(now.soiled).toBe(2);
  });

  it('costs Standing when the Hill sees it by daylight, once a day', () => {
    const now = state();
    soil(now, 2);
    const before = now.standing;
    expect(seen(now, 'college_hill')?.title).toContain('Blood');
    expect(now.standing).toBe(before + societyData.scandal[2]!.standing);
    expect(seen(now, 'ashcombe')).toBeNull();
    expect(now.standing).toBe(before + societyData.scandal[2]!.standing);
  });

  it('goes unseen in the Old Quarter, and after dark', () => {
    const now = state();
    soil(now, 1);
    expect(seen(now, 'old_quarter')).toBeNull();
    now.calendar.phase = 'night';
    expect(seen(now, 'college_hill')).toBeNull();
  });

  it('never drops below zero', () => {
    const now = state();
    now.standing = 1;
    soil(now, 2);
    seen(now, 'ashcombe');
    expect(now.standing).toBe(0);
  });
});

describe('Calls on Clara', () => {
  it('runs through her calls in order, then repeats', () => {
    const now = state();
    now.standing = 50;
    const scripted = societyData.calls.map(() => payCall(now));
    expect(scripted).toEqual(societyData.calls.map((call) => call.dialogue));
    expect(nextCall(now)).toBeNull();
    expect(payCall(now)).toBe(societyData.repeat.dialogue);
    expect(now.relations.clara).toBe(societyData.calls.length);
  });

  it('turns him away below the Standing a call needs', () => {
    const now = state();
    now.standing = societyData.calls[0]!.minStanding - 1;
    expect(received(now)).toBe(false);
    now.standing += 1;
    expect(received(now)).toBe(true);
  });

  it('counts a proper suit', () => {
    const plain = state();
    const dressed = state();
    dressed.inventory.push(societyData.suit.item);
    payCall(plain);
    payCall(dressed);
    expect(dressed.standing).toBe(plain.standing + societyData.suit.standing);
  });
});

describe('Exams', () => {
  it('sets the same paper for the same seed', () => {
    expect(paperFor(9, 2)).toEqual(paperFor(9, 2));
  });

  it('knows the paper only if he studied and slept', () => {
    expect(prepared({ studied: true, tired: false })).toBe(true);
    expect(prepared({ studied: true, tired: true })).toBe(false);
    expect(prepared({ studied: false, tired: false })).toBe(false);
    expect(gradesFor(true)).toBeGreaterThan(0);
    expect(gradesFor(false)).toBeLessThan(0);
  });

  it('writes down a wrong answer when he does not know it', () => {
    const { identify } = paperFor(4, 2);
    expect(wrongAnswer(identify)).not.toBe(identify.options[identify.answer]);
  });

  it('counts studying toward the next paper', () => {
    const now = state();
    spend(now, 'study');
    expect(now.studied).toBe(true);
  });

  it('opens late in a term that has one, until he sits it', () => {
    const now = state();
    expect(examOpen(now)).toBe(false);
    now.calendar = { day: 31, phase: 'morning', term: 2 };
    expect(examOpen(now)).toBe(true);
    now.examsSat.push(2);
    expect(examOpen(now)).toBe(false);
  });

  it('marks down a term whose exam was never sat', () => {
    const now = state();
    now.calendar = { day: 34, phase: 'night', term: 2 };
    now.tuitionPaid = true;
    now.grades = 60;
    spend(now, 'night');
    expect(now.calendar.term).toBe(3);
    expect(now.grades).toBeLessThan(60 - 3);
  });
});

describe('Buyers', () => {
  it('has Moll take what Wren refuses', () => {
    const spoiled = body({ freshness: 0.2 });
    expect(priceFor(spoiled, 'wren')).toBe(0);
    expect(priceFor(spoiled, 'moll')).toBeGreaterThan(0);
  });

  it('has Mr. Prosper take only the unmarked', () => {
    expect(priceFor(body(), 'masque')).toBe(0);
    expect(priceFor(body({ traits: ['unmarked'] }), 'masque')).toBeGreaterThan(priceFor(body({ traits: ['unmarked'] }), 'wren'));
  });

  it('takes Moll\'s cut from a sale to Wren once he has agreed to it', () => {
    const paying = state();
    const free = state();
    paying.flags.push('moll_cut');
    paying.specimens = [body()];
    free.specimens = [body()];
    expect(sell(paying, 'a', 'wren')).toBeLessThan(sell(free, 'a', 'wren'));
  });

  it('holds the runabout back until the law knows his name', () => {
    const now = state();
    now.money = 500;
    expect(canBuy(now, 'runabout')).toBe(false);
    now.flags.push('hale_met');
    expect(buy(now, 'runabout')).toBe(true);
    expect(canBuy(now, 'runabout')).toBe(false);
  });
});

describe('Garage', () => {
  it('charges for each part once', () => {
    const now = state();
    now.money = 100;
    expect(fit(now, 'batteries')).toBe(true);
    expect(canFit(now, 'batteries')).toBe(false);
    expect(now.money).toBeLessThan(100);
  });

  it('feeds the driving model', () => {
    const now = state();
    now.garage.push('batteries', 'wheels');
    expect(handlingFor(now).chargePerMetre).toBeLessThan(vehicleData.hearse.chargePerMetre);
    expect(handlingFor(now).grip).toBeGreaterThan(vehicleData.hearse.grip);
  });

  it('halves a constable\'s search with the deeper floor', () => {
    const now = state();
    now.suspicion.old_quarter = 95;
    now.hearse.cargo = true;
    now.hearse.hidden = true;
    const roll = 0.3;
    expect(checkFinds(now, roll)).toBe(true);
    now.garage.push('deep_floor');
    expect(upgrade(now, 'searchFactor')).toBe(0.5);
    expect(checkFinds(now, roll)).toBe(false);
  });

  it('leaves the runabout faster than the hearse and draining nothing', () => {
    const now = state();
    now.vehicle = 'runabout';
    const car = new Hearse();
    car.stats = handlingFor(now);
    car.place(0, 0, 0, 1);
    for (let i = 0; i < 300; i++) car.update(1 / 30, { throttle: 1, steer: 0, brake: false });
    expect(car.speed).toBeGreaterThan(vehicleData.hearse.topSpeed);
    expect(car.charge).toBe(1);
  });

  it('coasts while the engine is dead', () => {
    const car = new Hearse();
    car.stats = vehicleData.runabout;
    car.place(0, 0, 0, 1);
    car.stalled = 5;
    car.update(1 / 30, { throttle: 1, steer: 0, brake: false });
    expect(car.speed).toBe(0);
  });
});

describe('The Docks as a district', () => {
  it('keeps its own Suspicion', () => {
    expect(districtOf('docks')).toBe('docks');
    expect(districtOf('moll_warehouse')).toBe('docks');
    expect(districtOf('ashcombe_mansion')).toBe('college_hill');
    expect(levelOf(state().suspicion.docks)).toBe(0);
  });
});

describe('Lectures', () => {
  it('changes with the day', () => {
    expect(lectureFor(1)).not.toBe(lectureFor(2));
  });
});

describe('Saves from before Act I', () => {
  it('load, with everything new at its starting value', () => {
    const old = newGameState('0.1.0', 3) as unknown as Record<string, unknown> & { suspicion: Record<string, number>; hoodedSuspicion: Record<string, number> };
    for (const key of ['vehicle', 'garage', 'soiled', 'scandalDay', 'relations', 'examsSat']) delete old[key];
    delete old.suspicion.docks;
    delete old.hoodedSuspicion.docks;
    const file = readSave(JSON.stringify({ schemaVersion: 1, contentVersion: '0.1.0', savedAt: new Date().toISOString(), state: old }));
    expect(file.state.vehicle).toBe('hearse');
    expect(file.state.suspicion.docks).toBe(0);
    expect(file.state.relations).toEqual({ clara: 0, moll: 0, masque: 0 });
  });
});

describe('The story through Act I', () => {
  it('names a real conversation at every step', () => {
    for (const mission of missions) for (const step of mission.steps) if (step.dialogue) expect(scripts[step.dialogue], step.dialogue).toBeDefined();
    for (const call of societyData.calls) expect(scripts[call.dialogue], call.dialogue).toBeDefined();
  });

  it('runs from Fresh Material into the Act I finale, then ends', () => {
    const now = state();
    now.story = { mission: 'fresh_material', step: 3 };
    expect(nextStep(now)).toBe('The Premature Burial');
    expect(now.story).toEqual({ mission: 'the_premature_burial', step: 0 });
    now.story = { mission: 'the_premature_burial', step: 4 };
    expect(nextStep(now)).toBe('Sack-\'Em-Up Men');
    now.story = { mission: 'sack_em_up', step: 2 };
    expect(nextStep(now)).toBe('A Particular Heart');
    now.story = { mission: 'a_particular_heart', step: 1 };
    expect(nextStep(now)).toBeNull();
    expect(now.story).toBeNull();
  });

  it('offers all four ways out of the grave in Mission 06', () => {
    const choices = scripts.premature_burial!.nodes.d!.choices!;
    expect(choices.flatMap((choice) => choice.set)).toEqual(['premature_rescued', 'premature_reburied', 'premature_silenced', 'premature_sold']);
  });
});
