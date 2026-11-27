import { z } from 'zod';
import lecturesJson from '@undertaken/shared/data/lectures.json';
import socialJson from '@undertaken/shared/data/social.json';
import type { GameState } from '@undertaken/shared';

const callSchema = z.object({ id: z.string(), dialogue: z.string(), minStanding: z.number(), standing: z.number(), clara: z.number() });

export const societyData = z.object({
  where: z.array(z.string()),
  scandal: z.array(z.object({ standing: z.number(), title: z.string().optional(), line: z.string() })),
  suit: z.object({ item: z.string(), standing: z.number() }),
  calls: z.array(callSchema),
  repeat: z.object({ dialogue: z.string(), standing: z.number() }),
}).parse(socialJson);

const question = z.object({ ask: z.string(), right: z.string(), wrong: z.string(), praise: z.string(), scorn: z.string() });
export const lectures = z.array(z.object({ title: z.string(), note: z.string(), lines: z.array(z.string()).length(3), question })).parse(lecturesJson);

export type Lecture = (typeof lectures)[number];

export type Call = z.infer<typeof callSchema>;

/** Today's lecture: its subject, a line for the ledger, and what Dr. Wren says. */
export const lectureFor = (day: number): Lecture => lectures[(day - 1) % lectures.length]!;

export function changeStanding(state: GameState, amount: number): void {
  state.standing = Math.max(0, Math.min(100, state.standing + amount));
}

/** Clothes only get worse until he changes them. */
export function soil(state: GameState, level: number): void {
  state.soiled = Math.max(state.soiled, level);
}

/** Being seen on the Hill by daylight in what he wore last night. Once a day, whatever he does next. */
export function seen(state: GameState, location: string): { title: string; line: string } | null {
  if (state.soiled === 0 || state.calendar.phase === 'night' || !societyData.where.includes(location)) return null;
  if (state.scandalDay === state.calendar.day) return null;
  state.scandalDay = state.calendar.day;
  const scandal = societyData.scandal[state.soiled]!;
  changeStanding(state, scandal.standing);
  return { title: scandal.title!, line: scandal.line };
}

const made = (call: Call) => `call_${call.id}`;

/** The next call she will receive him for, or null if she won't see him yet. */
export function nextCall(state: GameState): Call | null {
  return societyData.calls.find((call) => !state.flags.includes(made(call))) ?? null;
}

export function received(state: GameState): boolean {
  const call = nextCall(state);
  return !call || state.standing >= call.minStanding;
}

/** Marks a call as paid, and returns the script to play. */
export function payCall(state: GameState): string {
  const call = nextCall(state);
  const bonus = state.inventory.includes(societyData.suit.item) ? societyData.suit.standing : 0;
  if (!call) {
    changeStanding(state, societyData.repeat.standing + bonus);
    return societyData.repeat.dialogue;
  }
  state.flags.push(made(call));
  changeStanding(state, call.standing + bonus);
  state.relations.clara += call.clara;
  return call.dialogue;
}
