import { z } from 'zod';
import lawJson from '@undertaken/shared/data/law.json';
import type { District, GameState } from '@undertaken/shared';
import { upgrade } from '../vehicles/Garage';

export const lawData = z.object({
  levels: z.array(z.object({ id: z.string(), name: z.string(), from: z.number() })),
  raises: z.record(z.string(), z.number()),
  hoodShed: z.number(),
  decayPerDay: z.number(),
  discovery: z.object({ chance: z.number(), perLevel: z.number() }),
  arrest: z.object({ level: z.number(), evidence: z.number() }),
  watchedFrom: z.number(),
  searchPerLevel: z.number(),
  /** Dollars, for breaking curfew and trespassing: what being taken by the watch costs instead of the game. */
  fine: z.number(),
}).parse(lawJson);

/** Men who arrest rather than kill: beaten by one of them, Anselm wakes up fined, not dead. */
export const LAWFUL = new Set(['watchman', 'constable']);

/** Taken by the watch: the fine, the sack left behind, and the talk. Returns what was paid. */
export function takenByTheWatch(state: GameState): number {
  const paid = Math.min(state.money, lawData.fine);
  state.money -= paid;
  state.carrying = null;
  state.flags = state.flags.filter((flag) => flag !== 'alarm_raised');
  raise(state, 'st_ambrose', 'caught', state.hooded);
  return paid;
}

export const DISTRICTS: readonly District[] = ['old_quarter', 'st_ambrose', 'college_hill', 'docks'];

const WHERE: Record<string, District> = { old_quarter: 'old_quarter', kovar_parlor: 'old_quarter', kovar_house: 'old_quarter', st_ambrose: 'st_ambrose', ashcombe: 'college_hill', college_hill: 'college_hill', ashcombe_mansion: 'college_hill', docks: 'docks', moll_warehouse: 'docks', blackwater_hill: 'college_hill', ashworth_grounds: 'st_ambrose' };

export const districtOf = (location: string): District => WHERE[location] ?? 'old_quarter';

/** 0 to 5, Unnoticed to Pursued. */
export function levelOf(points: number): number {
  let level = 0;
  lawData.levels.forEach(({ from }, index) => {
    if (points >= from) level = index;
  });
  return level;
}

export const levelName = (points: number) => lawData.levels[levelOf(points)]!.name;

/** The highest level anywhere, since a description travels. */
export function worstLevel(state: GameState): number {
  return Math.max(...DISTRICTS.map((district) => levelOf(state.suspicion[district])));
}

export function raise(state: GameState, district: District, reason: string, hooded: boolean): void {
  const amount = lawData.raises[reason] ?? 0;
  state.suspicion[district] = Math.min(100, state.suspicion[district] + amount);
  if (hooded) state.hoodedSuspicion[district] += amount;
}

/** A description of a hooded figure doesn't fit a bareheaded student. Works once for each crime. */
export function shedHood(state: GameState, district: District): number {
  const shed = state.hoodedSuspicion[district] * lawData.hoodShed;
  state.suspicion[district] = Math.max(0, state.suspicion[district] - shed);
  state.hoodedSuspicion[district] = 0;
  return shed;
}

export function leaveEvidence(state: GameState, type: string, district: District, hooded: boolean, kind?: string): void {
  state.evidence.push({ id: `ev_${state.evidence.length + 1}`, type, district, discovered: false, hooded, ...(kind ? { kind } : {}) });
}

/** The body of a watchman or constable left in the open: found at first light, and traced to the shop. */
export function openMurder(state: GameState): boolean {
  return state.evidence.some((item) => item.type === 'body' && !item.discovered && !item.concealed && (item.kind === 'watchman' || item.kind === 'constable'));
}

/** Dragged out of sight: when it's found, no one can say when, or who. */
export function concealBody(state: GameState, kind: string): void {
  const body = [...state.evidence].reverse().find((item) => item.type === 'body' && item.kind === kind && !item.concealed);
  if (body) body.concealed = true;
}

/** Suspicion fades with quiet days. Evidence doesn't fade: it waits to be found, and finding it raises Suspicion. */
export function dawn(state: GameState, random: () => number): number {
  let found = 0;
  for (const district of DISTRICTS) {
    state.suspicion[district] = Math.max(0, state.suspicion[district] - lawData.decayPerDay);
    state.hoodedSuspicion[district] = Math.min(state.hoodedSuspicion[district], state.suspicion[district]);
  }
  for (const item of state.evidence) {
    if (item.discovered) continue;
    const { chance, perLevel } = lawData.discovery;
    if (random() > chance + levelOf(state.suspicion[item.district]) * perLevel) continue;
    item.discovered = true;
    found += 1;
    raise(state, item.district, 'evidence_found', item.hooded);
  }
  return found;
}

/** Hale needs both: belief and proof. */
export function arrestDue(state: GameState): boolean {
  const { level, evidence } = lawData.arrest;
  // A hidden body, found, is a mystery: it raises Suspicion but proves nothing against anyone.
  return worstLevel(state) >= level && state.evidence.filter((item) => item.discovered && !item.concealed).length >= evidence;
}

/** Whether a constable's check finds the body. No one searches a hearse at first: it takes more than Suspected for a man to lift the floor. */
export function checkFinds(state: GameState, roll: number): boolean {
  const { cargo, hidden } = state.hearse;
  if (!cargo) return false;
  return !hidden || roll < (worstLevel(state) - lawData.watchedFrom) * lawData.searchPerLevel * upgrade(state, 'searchFactor');
}
