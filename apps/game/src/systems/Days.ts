import { z } from 'zod';
import { examData } from './Exam';
import actionsJson from '@undertaken/shared/data/actions.json';
import termsJson from '@undertaken/shared/data/terms.json';
import type { Calendar, GameState, Phase } from '@undertaken/shared';

const phase = z.enum(['morning', 'afternoon', 'evening', 'night']);

const actionSchema = z.object({
  label: z.string(),
  phases: z.number().default(0),
  toMorning: z.boolean().default(false),
  only: z.array(phase).optional(),
  grades: z.number().default(0),
  /** Counts toward the next paper. */
  prepares: z.boolean().default(false),
  insight: z.number().default(0),
  madness: z.number().default(0),
  attends: z.boolean().default(false),
  tires: z.boolean().default(false),
  rests: z.boolean().default(false),
});

const termsSchema = z.object({
  startDate: z.string(),
  startMoney: z.number(),
  startGrades: z.number(),
  lectureMissed: z.number(),
  freshnessLossPerPhase: z.number(),
  sleeplessMadness: z.number(),
  terms: z.array(z.object({ name: z.string(), tuition: z.number(), dueDay: z.number(), passingGrades: z.number(), examFrom: z.number().optional() })),
});

export const actionData = z.record(z.string(), actionSchema).parse(actionsJson);
export const termData = termsSchema.parse(termsJson);

export const PHASES: readonly Phase[] = ['morning', 'afternoon', 'evening', 'night'];

export type Failure = 'expelled_tuition' | 'expelled_grades';

export interface Spent {
  /** Lost by the time passing, for the player to be told. */
  madness: number;
  failure: Failure | null;
}

export const termFor = (calendar: Calendar) => termData.terms[Math.min(calendar.term, termData.terms.length) - 1]!;

export function canSpend(state: GameState, id: string): boolean {
  const { only } = actionData[id]!;
  return !only || only.includes(state.calendar.phase);
}

function nextPhase(state: GameState): void {
  const { calendar } = state;
  const index = PHASES.indexOf(calendar.phase);
  for (const specimen of state.specimens) {
    if (!specimen.preserved) specimen.freshness = Math.max(0, specimen.freshness - termData.freshnessLossPerPhase);
  }
  if (index < PHASES.length - 1) {
    calendar.phase = PHASES[index + 1]!;
    return;
  }
  calendar.phase = 'morning';
  calendar.day += 1;
  if (!state.attended) state.grades = Math.max(0, state.grades - termData.lectureMissed);
  state.attended = false;
}

/** Checked at every dawn. A term ends the night of its due day. */
function closeTerm(state: GameState): Failure | null {
  const term = termFor(state.calendar);
  if (state.calendar.day <= term.dueDay) return null;
  if (!state.tuitionPaid) return 'expelled_tuition';
  if (term.examFrom !== undefined && !state.examsSat.includes(state.calendar.term)) state.grades = Math.max(0, state.grades - examData.missed);
  if (state.grades < term.passingGrades) return 'expelled_grades';
  state.calendar.term += 1;
  state.tuitionPaid = false;
  return null;
}

/** The calendar only moves here, and only because the player chose something. */
export function spend(state: GameState, id: string): Spent {
  const action = actionData[id]!;
  const sleepless = action.tires && state.tired;
  let phases = action.phases;
  if (action.toMorning) phases = PHASES.length - PHASES.indexOf(state.calendar.phase);
  for (let i = 0; i < phases; i++) nextPhase(state);
  state.grades = Math.min(100, state.grades + action.grades);
  state.insight += action.insight;
  if (action.attends) state.attended = true;
  if (action.prepares) state.studied = true;
  if (action.tires) state.tired = true;
  if (action.rests) state.tired = false;
  return { madness: action.madness + (sleepless ? termData.sleeplessMadness : 0), failure: phases > 0 ? closeTerm(state) : null };
}

export function dateLine(calendar: Calendar): string {
  const date = new Date(`${termData.startDate}T12:00:00Z`);
  date.setUTCDate(date.getUTCDate() + calendar.day - 1);
  const text = date.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' });
  return `${text}, ${calendar.phase}`;
}

/** The exam hall is open for this term's paper, and he hasn't sat it. */
export function examOpen(state: GameState): boolean {
  const { examFrom, dueDay } = termFor(state.calendar);
  const { day, term } = state.calendar;
  return examFrom !== undefined && day >= examFrom && day <= dueDay && !state.examsSat.includes(term) && canSpend(state, 'exam');
}

/** Days left to pay, counting today. */
export function daysToPay(calendar: Calendar): number {
  return termFor(calendar).dueDay - calendar.day + 1;
}
