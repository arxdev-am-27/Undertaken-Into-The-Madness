import { z } from 'zod';
import type { GameState } from '@undertaken/shared';
import examsJson from '@undertaken/shared/data/exams.json';

const pick = z.object({ prompt: z.string(), options: z.array(z.string()), answer: z.number() });
const order = z.object({ prompt: z.string(), steps: z.array(z.string()) });

export const examData = z.object({
  /** Grades for a perfect paper. */
  worth: z.number(),
  /** Lost for sitting a paper unprepared. */
  failed: z.number(),
  /** Lost at the end of a term whose exam was never sat. */
  missed: z.number(),
  papers: z.object({ identify: z.array(pick), dissect: z.array(order), diagnose: z.array(pick) }),
}).parse(examsJson);

export interface Paper {
  identify: z.infer<typeof pick>;
  dissect: z.infer<typeof order>;
  diagnose: z.infer<typeof pick>;
}

/** One question of each kind, chosen by the seed so a reload sits the same paper. */
export function paperFor(seed: number, term: number): Paper {
  const at = <T>(items: readonly T[], salt: number) => items[Math.abs(Math.imul(seed + term, 2654435761 + salt)) % items.length]!;
  const { identify, dissect, diagnose } = examData.papers;
  return { identify: at(identify, 3), dissect: at(dissect, 5), diagnose: at(diagnose, 7) };
}

/** He studied and he slept. Anselm either knows the paper or he doesn't: the player's part is the preparing. */
export function prepared(state: Pick<GameState, 'studied' | 'tired'>): boolean {
  return state.studied === true && !state.tired;
}

/** What a paper does to his Grades. */
export function gradesFor(ready: boolean): number {
  return ready ? examData.worth : -examData.failed;
}

/** The first answer on the page that's wrong. */
export function wrongAnswer(question: Paper['identify']): string {
  return question.options.find((_, index) => index !== question.answer)!;
}
