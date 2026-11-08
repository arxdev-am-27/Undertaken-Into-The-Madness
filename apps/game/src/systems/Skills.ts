import { z } from 'zod';
import skillsJson from '@undertaken/shared/data/skills.json';
import type { GameState, SkillTrack } from '@undertaken/shared';

const skillSchema = z.object({
  name: z.string(),
  line: z.string(),
  stamina: z.number().optional(),
  regen: z.number().optional(),
  parryWindow: z.number().optional(),
  heavyRecovery: z.number().optional(),
  madnessGain: z.number().optional(),
  resolveWindow: z.number().optional(),
});

export const skillData = z.object({
  open: z.number(),
  costs: z.array(z.number()),
  tracks: z.record(z.enum(['body', 'steel', 'mind']), z.array(skillSchema)),
}).parse(skillsJson);

export const TRACKS: readonly SkillTrack[] = ['body', 'steel', 'mind'];

export interface SkillModifiers {
  stamina: number;
  regen: number;
  parryWindow: number;
  heavyRecovery: number;
  madnessGain: number;
  resolveWindow: number;
}

/** The next skill on a track, if it's built yet. */
export function nextSkill(state: GameState, track: SkillTrack) {
  const rank = state.skills[track];
  return rank < skillData.open ? { ...skillData.tracks[track][rank]!, cost: skillData.costs[rank]! } : null;
}

export function learn(state: GameState, track: SkillTrack): boolean {
  const next = nextSkill(state, track);
  if (!next || state.insight < next.cost) return false;
  state.insight -= next.cost;
  state.skills[track] += 1;
  return true;
}

/** Flat changes to stamina, combat and Madness. Nothing here branches. */
export function modifiers(skills: GameState['skills']): SkillModifiers {
  const result: SkillModifiers = { stamina: 0, regen: 1, parryWindow: 1, heavyRecovery: 1, madnessGain: 1, resolveWindow: 1 };
  for (const track of TRACKS) {
    for (const skill of skillData.tracks[track].slice(0, skills[track])) {
      result.stamina += skill.stamina ?? 0;
      result.regen *= skill.regen ?? 1;
      result.parryWindow *= skill.parryWindow ?? 1;
      result.heavyRecovery *= skill.heavyRecovery ?? 1;
      result.madnessGain *= skill.madnessGain ?? 1;
      result.resolveWindow *= skill.resolveWindow ?? 1;
    }
  }
  return result;
}
