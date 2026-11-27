import { z } from 'zod';
import type { GameState } from '@undertaken/shared';
import jobsJson from '@undertaken/shared/data/jobs.json';

const job = z.object({
  giver: z.enum(['tobias', 'wren', 'moll']),
  /** `collect` is done on foot at a place. `pickup` is the hearse: load up, then park at home. */
  kind: z.enum(['collect', 'pickup']),
  title: z.string(),
  brief: z.string(),
  pay: z.number(),
  location: z.string().optional(),
  x: z.number().optional(),
  z: z.number().optional(),
  /** Where the hearse stops for a pickup: a street district, game x and z. */
  stop: z.object({ location: z.string(), x: z.number(), z: z.number() }).optional(),
  prompt: z.string(),
  loaded: z.string().optional(),
  done: z.string(),
});

export const jobData = z.object({ offersPerVisit: z.number(), restDays: z.number(), jobs: z.record(z.string(), job) }).parse(jobsJson);

/** A few jobs from one giver, turning over with the days. A job just done rests a while. */
export function offersFor(state: Pick<GameState, 'calendar' | 'jobsDone'>, giver: string): string[] {
  const { day } = state.calendar;
  const free = Object.keys(jobData.jobs).filter((id) => {
    const last = state.jobsDone?.[id];
    return jobData.jobs[id]!.giver === giver && (last === undefined || day - last >= jobData.restDays);
  });
  return Array.from({ length: Math.min(jobData.offersPerVisit, free.length) }, (_, index) => free[(day + index) % free.length]!);
}

export function settle(state: GameState): { pay: number; line: string } | null {
  if (!state.job) return null;
  const { id } = state.job;
  const { pay, done } = jobData.jobs[id]!;
  state.money += pay;
  state.jobsDone = { ...state.jobsDone, [id]: state.calendar.day };
  state.job = null;
  return { pay, line: done };
}
