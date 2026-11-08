import { z } from 'zod';
import obituariesJson from '@undertaken/shared/data/obituaries.json';
import stealthJson from '@undertaken/shared/data/stealth.json';

const noticeSchema = z.object({
  id: z.string(),
  name: z.string(),
  age: z.number(),
  cause: z.string(),
  grave: z.number(),
  where: z.string(),
  text: z.string(),
  specimen: z.object({ type: z.string(), freshness: z.number(), condition: z.number(), traits: z.array(z.string()) }),
});

const stealthSchema = z.object({
  digSeconds: z.number(),
  fillSeconds: z.number(),
  digCycleSeconds: z.number(),
  carrySpeed: z.number(),
  crouchSpeed: z.number(),
  noise: z.object({ crouch: z.number(), walk: z.number(), run: z.number(), dodge: z.number(), dig: z.number(), fill: z.number(), fight: z.number(), sackDrop: z.number(), gunshot: z.number() }),
  sight: z.object({ coneDegrees: z.number(), lanternOpen: z.number(), lanternShut: z.number(), crouched: z.number(), running: z.number(), agitated: z.number() }),
  awareness: z.object({ gainPerSecond: z.number(), lossPerSecond: z.number(), investigateAt: z.number() }),
  hood: z.object({ sight: z.number(), sprintDrain: z.number() }),
  searchSeconds: z.number(),
  loseSightSeconds: z.number(),
  patrolPauseSeconds: z.number(),
});

export type Notice = z.infer<typeof noticeSchema>;
export const notices = z.object({ notices: z.array(noticeSchema) }).parse(obituariesJson).notices;
export const stealth = stealthSchema.parse(stealthJson);

export function noticeFor(id: string | null): Notice | null {
  return notices.find((notice) => notice.id === id) ?? null;
}
