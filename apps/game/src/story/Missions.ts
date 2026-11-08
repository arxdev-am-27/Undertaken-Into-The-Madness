import { z } from 'zod';
import missionsJson from '@undertaken/shared/data/missions.json';
import type { GameState } from '@undertaken/shared';

const stepSchema = z.object({
  objective: z.string().optional(),
  /** The signal that finishes this step. */
  until: z.string(),
  dialogue: z.string().optional(),
  flags: z.array(z.string()).default([]),
  madness: z.number().default(0),
  /** Finishing this step with nothing to show for it fails the mission. */
  needsBody: z.boolean().default(false),
});

const missionSchema = z.object({ id: z.string(), title: z.string(), steps: z.array(stepSchema) });

export const missions = z.array(missionSchema).parse(missionsJson);

export type Step = z.infer<typeof stepSchema>;

export function currentStep(state: GameState): Step | null {
  const { story } = state;
  if (!story) return null;
  return missions.find(({ id }) => id === story.mission)?.steps[story.step] ?? null;
}

/** Whether a station's use belongs to the story just now, instead of its everyday behaviour. */
export function wants(state: GameState, signal: string): boolean {
  return currentStep(state)?.until === signal;
}

/** Moves to the next step, or the next mission. Returns the title of a mission just begun. */
export function nextStep(state: GameState): string | null {
  const { story } = state;
  if (!story) return null;
  const index = missions.findIndex(({ id }) => id === story.mission);
  const mission = missions[index]!;
  if (story.step + 1 < mission.steps.length) {
    story.step += 1;
    return null;
  }
  state.missions[mission.id] = 'done';
  const following = missions[index + 1];
  if (!following) {
    state.story = null;
    return null;
  }
  state.story = { mission: following.id, step: 0 };
  state.missions[following.id] = 'active';
  return following.title;
}
