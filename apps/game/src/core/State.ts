import type { GameState } from '@undertaken/shared';
import { Config } from './Config';
import { termData } from '../systems/Days';

/** A new campaign. Everything a save restores starts here. */
export function newGameState(contentVersion: string, nightSeed: number): GameState {
  return {
    contentVersion,
    location: Config.startLocation,
    calendar: { day: 1, phase: 'morning', term: 1 },
    money: termData.startMoney,
    grades: termData.startGrades,
    standing: 10,
    insight: 0,
    skills: { body: 0, steel: 0, mind: 0 },
    tuitionPaid: false,
    attended: false,
    tired: false,
    madness: { value: 0, floor: 0 },
    inventory: [],
    shots: 0,
    nightSeed,
    robbed: [],
    target: null,
    carrying: null,
    specimens: [],
    hooded: false,
    openGraves: [],
    suspicion: { old_quarter: 0, st_ambrose: 0, college_hill: 0, docks: 0 },
    hoodedSuspicion: { old_quarter: 0, st_ambrose: 0, college_hill: 0, docks: 0 },
    evidence: [],
    missions: {},
    story: { mission: 'a_poor_welcome', step: 0 },
    flags: [],
    hearse: { charge: 1, hidden: false, cargo: false, at: 'home', plugged: true },
    vehicle: 'hearse',
    garage: [],
    soiled: 0,
    scandalDay: 0,
    relations: { clara: 0, moll: 0, masque: 0 },
    examsSat: [],
  };
}
