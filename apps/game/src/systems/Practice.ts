import type { GameState } from '@undertaken/shared';

/**
 * Skills that grow with use, apart from the three tracks bought with Insight at the desk. Every blow that lands makes
 * the next one harder, every grave dug makes the next one quicker, every body carried makes the next one lighter,
 * and every roll out of a swing makes the next one cheaper. Pure, so the curve can be tested.
 */
export type Practised = 'melee' | 'digging' | 'carrying' | 'agility';

export const PRACTISED: readonly Practised[] = ['melee', 'digging', 'carrying', 'agility'];
export const MAX_LEVEL = 10;

export const PRACTICE_NAMES: Record<Practised, string> = { melee: 'Melee', digging: 'Digging', carrying: 'Carrying', agility: 'Agility' };

/** What each level is worth, said the way the notice says it. */
export const PRACTICE_GAINS: Record<Practised, string> = {
  melee: 'Your blows land harder.',
  digging: 'The earth comes away quicker.',
  carrying: 'A body weighs on you less.',
  agility: 'You roll clear for less breath.',
};

/** Experience a few common things are worth. */
export const XP = {
  strike: 4,
  kill: 25,
  execution: 35,
  /** Per second of digging or filling. */
  digSecond: 1,
  /** Per metre walked with a body over the shoulder. */
  carryMetre: 0.6,
  /** A dodge that rolls clear of a swing in progress, or any dodge in a fight. */
  dodge: 3,
};

/** Experience needed to reach `level` from nothing: the first comes quickly, the tenth takes a season of nights. */
export function needed(level: number): number {
  if (level <= 0) return 0;
  return Math.round(20 * level ** 1.6);
}

export function levelFor(xp: number): number {
  let level = 0;
  while (level < MAX_LEVEL && xp >= needed(level + 1)) level += 1;
  return level;
}

/** How far into the current level: 0 to 1, for the ledger's bars. */
export function progressFor(xp: number): number {
  const level = levelFor(xp);
  if (level >= MAX_LEVEL) return 1;
  const from = needed(level);
  return (xp - from) / (needed(level + 1) - from);
}

export function practice(state: GameState): Record<Practised, number> {
  state.practice ??= { melee: 0, digging: 0, carrying: 0, agility: 0 };
  return state.practice;
}

/** Adds experience. Returns the new level if this crossed into one. */
export function gain(state: GameState, skill: Practised, amount: number): number | null {
  const book = practice(state);
  const before = levelFor(book[skill]);
  book[skill] += amount;
  const after = levelFor(book[skill]);
  return after > before ? after : null;
}

export interface PracticeFactors {
  /** Multiplies damage dealt. */
  damage: number;
  /** Multiplies digging and filling speed. */
  dig: number;
  /** Multiplies walking speed under a body. */
  carry: number;
  /** Multiplies a dodge's stamina cost. */
  dodgeCost: number;
}

export function factors(state: GameState): PracticeFactors {
  const level = (skill: Practised) => levelFor(practice(state)[skill]);
  return {
    damage: 1 + 0.06 * level('melee'),
    dig: 1 + 0.08 * level('digging'),
    carry: 1 + 0.06 * level('carrying'),
    dodgeCost: 1 - 0.04 * level('agility'),
  };
}
