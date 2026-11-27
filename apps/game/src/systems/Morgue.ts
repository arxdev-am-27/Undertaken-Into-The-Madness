import { z } from 'zod';
import morgueJson from '@undertaken/shared/data/morgue.json';
import type { GameState, Specimen } from '@undertaken/shared';

const body = z.object({
  name: z.string(),
  age: z.number(),
  cause: z.string(),
  specimen: z.object({ type: z.string(), freshness: z.number(), condition: z.number(), traits: z.array(z.string()) }),
});

export const morgueData = z.object({
  price: z.number(),
  line: z.string(),
  closed: z.string(),
  short: z.string(),
  done: z.string(),
  bodies: z.array(body),
}).parse(morgueJson);

export type MorgueResult = { ok: true; specimen: Specimen; line: string } | { ok: false; line: string };

/**
 * The City Morgue on Hill Road: the unclaimed dead, by arrangement with the night attendant. Cheaper and safer than
 * a churchyard, and poorer stock. One a night, after dark, cash first, and the attendant talks a little.
 */
export function buyFromMorgue(state: GameState, random: () => number): MorgueResult {
  if (state.calendar.phase !== 'night') return { ok: false, line: morgueData.closed };
  const tonight = `morgue_day_${state.calendar.day}`;
  if (state.flags.includes(tonight)) return { ok: false, line: morgueData.done };
  if (state.money < morgueData.price) return { ok: false, line: morgueData.short };
  const pick = morgueData.bodies[Math.floor(random() * morgueData.bodies.length)]!;
  const specimen: Specimen = { id: `morgue_${state.calendar.day}`, name: pick.name, age: pick.age, cause: pick.cause, ...pick.specimen };
  state.money -= morgueData.price;
  state.flags.push(tonight);
  state.specimens.push(specimen);
  state.hearse.cargo = true;
  state.hearse.hidden = false;
  return { ok: true, specimen, line: `${morgueData.line} ${pick.name}, ${pick.age}. ${pick.cause}.` };
}
