import { z } from 'zod';
import vehiclesJson from '@undertaken/shared/data/vehicles.json';

const handling = z.object({
  topSpeed: z.number(),
  reverseSpeed: z.number(),
  acceleration: z.number(),
  braking: z.number(),
  drag: z.number(),
  turnRate: z.number(),
  turnFade: z.number(),
  grip: z.number(),
  chargePerMetre: z.number(),
  flatSpeed: z.number(),
  rechargePerPhase: z.number(),
  hideSeconds: z.number(),
  /** Chance each second that the engine dies, and how long it sulks. */
  stallPerSecond: z.number().default(0),
  stallSeconds: z.number().default(0),
});

export type Handling = z.infer<typeof handling>;

export const vehicleData = z.object({
  hearse: handling,
  runabout: handling,
  pursuit: z.object({
    speed: z.number(),
    trailSeconds: z.number(),
    catchDistance: z.number(),
    catchSeconds: z.number(),
    catchBelowSpeed: z.number(),
    fadeSeconds: z.number(),
    sight: z.number(),
  }),
  roadblock: z.object({ chance: z.number(), alwaysFromLevel: z.number(), stopDistance: z.number(), breakSpeed: z.number() }),
}).parse(vehiclesJson);
