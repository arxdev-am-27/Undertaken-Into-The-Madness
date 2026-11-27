import { z } from 'zod';
import type { GameState } from '@undertaken/shared';

const specimen = z.object({
  id: z.string(),
  name: z.string(),
  type: z.string(),
  freshness: z.number(),
  condition: z.number(),
  age: z.number(),
  cause: z.string(),
  traits: z.array(z.string()),
  preserved: z.boolean().optional(),
});

const districts = <T extends z.ZodType>(value: T) => z.object({ old_quarter: value, st_ambrose: value, college_hill: value, docks: value });

const gameState = z.object({
  contentVersion: z.string(),
  location: z.string(),
  calendar: z.object({ day: z.number().int().positive(), phase: z.enum(['morning', 'afternoon', 'evening', 'night']), term: z.number().int().positive() }),
  money: z.number(),
  grades: z.number(),
  standing: z.number(),
  insight: z.number(),
  practice: z.object({ melee: z.number(), digging: z.number(), carrying: z.number(), agility: z.number() }).optional(),
  skills: z.object({ body: z.number(), steel: z.number(), mind: z.number() }),
  tuitionPaid: z.boolean(),
  attended: z.boolean(),
  tired: z.boolean(),
  madness: z.object({ value: z.number(), floor: z.number() }),
  inventory: z.array(z.string()),
  shots: z.number(),
  nightSeed: z.number(),
  robbed: z.array(z.string()),
  target: z.string().nullable(),
  carrying: specimen.nullable(),
  specimens: z.array(specimen),
  hooded: z.boolean(),
  job: z.object({ id: z.string(), loaded: z.boolean() }).nullable().optional(),
  jobsDone: z.record(z.string(), z.number()).optional(),
  /** Studied since the last paper. */
  studied: z.boolean().optional(),
  /** The hour on the clock face. It moves the sky, never the calendar. */
  hour: z.number().optional(),
  openGraves: z.array(z.number()),
  suspicion: districts(z.number()),
  hoodedSuspicion: districts(z.number()),
  evidence: z.array(z.object({ id: z.string(), type: z.string(), district: z.enum(['old_quarter', 'st_ambrose', 'college_hill', 'docks']), discovered: z.boolean(), hooded: z.boolean(), kind: z.string().optional(), concealed: z.boolean().optional() })),
  missions: z.record(z.string(), z.enum(['locked', 'active', 'done'])),
  story: z.object({ mission: z.string(), step: z.number() }).nullable(),
  flags: z.array(z.string()),
  hearse: z.object({ charge: z.number(), hidden: z.boolean(), cargo: z.boolean(), at: z.string(), plugged: z.boolean().optional(), spot: z.object({ location: z.string(), x: z.number(), z: z.number(), heading: z.number() }).optional() }),
  vehicle: z.enum(['hearse', 'runabout']),
  garage: z.array(z.string()),
  soiled: z.number(),
  scandalDay: z.number(),
  relations: z.object({ clara: z.number(), moll: z.number(), masque: z.number() }),
  examsSat: z.array(z.number()),
});

export const SCHEMA_VERSION = 2;

export const saveFile = z.object({
  schemaVersion: z.number().int(),
  contentVersion: z.string(),
  savedAt: z.string(),
  state: gameState,
});

export type SaveFile = Omit<z.infer<typeof saveFile>, 'state'> & { state: GameState };

/** One step per schema version, each taking a file from version `key` to `key + 1`. */
export const migrations: Record<number, (file: Record<string, unknown>) => Record<string, unknown>> = {
  // Act I: the Docks as a district, and Standing's clothes, relations, the garage and exams.
  1: (file) => {
    const state = file.state as Record<string, unknown> & { suspicion: Record<string, number>; hoodedSuspicion: Record<string, number> };
    return {
      ...file,
      state: {
        ...state,
        suspicion: { ...state.suspicion, docks: 0 },
        hoodedSuspicion: { ...state.hoodedSuspicion, docks: 0 },
        vehicle: 'hearse',
        garage: [],
        soiled: 0,
        scandalDay: 0,
        relations: { clara: 0, moll: 0, masque: 0 },
        examsSat: [],
      },
    };
  },
};
