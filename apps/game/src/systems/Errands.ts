import { z } from 'zod';
import type { GameState } from '@undertaken/shared';
import errandsJson from '@undertaken/shared/data/errands.json';

const errandSchema = z.object({
  title: z.string(),
  giver: z.string(),
  asked: z.string(),
  fetched: z.string(),
  cost: z.number().int().nonnegative(),
  reward: z.string(),
  flags: z.object({ met: z.string(), asked: z.string(), fetched: z.string(), done: z.string() }),
});

/** Favours asked by people on the way, outside the story. Their progress lives in the save's flags. */
export const errands = z.record(z.string(), errandSchema).parse(errandsJson);

export type ErrandStage = 'unmet' | 'met' | 'asked' | 'fetched' | 'done';

export function errandStage(state: GameState, id: string): ErrandStage {
  const { flags } = errands[id]!;
  const has = (flag: string) => state.flags.includes(flag);
  if (has(flags.done)) return 'done';
  if (has(flags.fetched)) return 'fetched';
  if (has(flags.asked)) return 'asked';
  if (has(flags.met)) return 'met';
  return 'unmet';
}

const mark = (state: GameState, flag: string) => {
  if (!state.flags.includes(flag)) state.flags.push(flag);
};

export function meet(state: GameState, id: string): void {
  mark(state, errands[id]!.flags.met);
}

/** Pays for what was pawned. False if he hasn't the money, or wasn't asked. */
export function redeem(state: GameState, id: string): boolean {
  const errand = errands[id]!;
  if (errandStage(state, id) !== 'asked' || state.money < errand.cost) return false;
  state.money -= errand.cost;
  mark(state, errand.flags.fetched);
  return true;
}

/** Hands it back, and takes the reward. */
export function complete(state: GameState, id: string): boolean {
  const errand = errands[id]!;
  if (errandStage(state, id) !== 'fetched') return false;
  mark(state, errand.flags.done);
  if (!state.inventory.includes(errand.reward)) state.inventory.push(errand.reward);
  return true;
}

/** What the ledger says about errands in hand. */
export function errandNotes(state: GameState): string[] {
  return Object.keys(errands).flatMap((id) => {
    const stage = errandStage(state, id);
    const errand = errands[id]!;
    if (stage === 'asked') return [`${errand.title}: ${errand.asked}`];
    if (stage === 'fetched') return [`${errand.title}: ${errand.fetched}`];
    return [];
  });
}
